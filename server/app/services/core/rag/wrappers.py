"""
RAG Service Wrappers.
Factory functions to create wrappers for LLM, Vision, Embedding, and Retrieval.
"""
import logging
import base64
from typing import Any, Callable
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.core.rag.response_validation import validate_internal_llm_answer
from app.services.rag_patterns.pipeline.resilience import async_retry

logger = logging.getLogger(__name__)


def create_llm_wrapper(
    ai_manager: Any,
    generate_answer_func: Callable,
    default_model: str | None = None,
    fallback_models: list[str] | None = None,
) -> Callable:
    """
    Create LLM wrapper for RAGAnything and Patterns.
    Adapts AIProviderManager.generate_completion(messages, model) to the
    RAG wrapper interface that takes (prompt, system_prompt, history, documents).
    """
    @async_retry(max_attempts=3, base_delay=1.0, max_delay=30.0)
    async def llm_func(
        prompt: str,
        system_prompt: str | None = None,
        history_messages: list[dict] | None = None,
        documents: list[Any] | None = None,
        **kwargs,
    ) -> str:
        """LLM wrapper implementing the RAGAnything interface."""
        
        # 1. Extract context from kwargs (injected by Orchestrator)
        orchestrator_context = kwargs.get("context", {}) or {}
        if isinstance(orchestrator_context, dict):
            memory_context = orchestrator_context.get("memory_context", "")
            conversation_history = orchestrator_context.get("conversation_history")
        else:
            memory_context = ""
            conversation_history = None

        # 2. Format documents into string
        doc_context = ""
        if documents:
            doc_parts = []
            for d in documents:
                if hasattr(d, 'page_content'):
                    doc_parts.append(d.page_content)
                elif isinstance(d, dict):
                    doc_parts.append(str(d.get('content', d)))
                else:
                    doc_parts.append(str(d))
            doc_context = "\n\n".join(doc_parts)
        
        # 3. Combine contexts
        full_context = ""
        if memory_context:
            full_context += f"[Memory Context]\n{memory_context}\n\n"
        if doc_context:
            full_context += f"[Retrieved Documents]\n{doc_context}\n\n"
        
        # Fallback to history from args if not in context
        final_history = history_messages or conversation_history
            
        # 4. Build messages list for AIProviderManager.generate_completion
        messages = []
        
        # System prompt
        sys_content = system_prompt or "You are a helpful AI assistant. Answer based on the provided context."
        if full_context:
            sys_content += f"\n\nContext:\n{full_context}"
        messages.append({"role": "system", "content": sys_content})
        
        # Conversation history
        if final_history:
            for msg in final_history:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if role and content:
                    messages.append({"role": role, "content": content})
        
        # User question
        messages.append({"role": "user", "content": prompt})
        
        # 5. Call AIProviderManager.generate_completion(messages, model)
        #    Returns: (response_text, provider_name, model_name)
        requested_model = kwargs.get("model")
        model_candidates = [requested_model] if requested_model else [
            default_model,
            *(fallback_models or []),
        ]
        model_candidates = list(dict.fromkeys(m for m in model_candidates if m))
        if not model_candidates:
            model_candidates = [None]

        last_error: Exception | None = None
        for candidate in model_candidates:
            try:
                answer, provider, model = await generate_answer_func(
                    messages=messages,
                    model=candidate,
                )
                validated_answer = validate_internal_llm_answer(answer)
                logger.debug(f"RAG LLM via {provider} ({model})")
                return validated_answer
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "RAG LLM model %s failed%s: %s",
                    candidate or "auto",
                    "; trying internal fallback" if not requested_model else "",
                    exc,
                )
                if requested_model:
                    break

        logger.error("LLM wrapper generate failed: %s", last_error)
        if last_error is not None:
            raise last_error
        raise RuntimeError("No RAG LLM model candidate is configured")

    return llm_func

def create_vision_wrapper(generate_answer_func: Callable) -> Callable:
    """
    Create Vision wrapper for RAGAnything.
    Adapts AIProviderManager.generate_completion(messages, model) interface.
    """
    # Fallback chain for Vision models
    VISION_MODELS = [
        "gemini-pro-agent",
        "gemini-2.5-pro",
        "gemini-2.5-flash",
        None,
    ]

    def as_image_data_url(value: str) -> str:
        if value.startswith("data:image/"):
            return value
        mime_type = "image/png"
        try:
            header = base64.b64decode(value[:64], validate=False)[:12]
            if header.startswith(b"\xff\xd8\xff"):
                mime_type = "image/jpeg"
            elif header.startswith((b"GIF87a", b"GIF89a")):
                mime_type = "image/gif"
            elif header.startswith(b"RIFF") and header[8:12] == b"WEBP":
                mime_type = "image/webp"
            elif header.startswith((b"II*\x00", b"MM\x00*")):
                mime_type = "image/tiff"
        except Exception:
            pass
        return f"data:{mime_type};base64,{value}"

    @async_retry(max_attempts=3, base_delay=1.5, max_delay=30.0)
    async def vision_func(
        prompt: str,
        system_prompt: str | None = None,
        history_messages: list[dict] | None = None,
        image_data: str | None = None,
        messages: list[dict] | None = None,
        **kwargs,
    ) -> str:
        """Vision wrapper implementing the RAGAnything interface."""
        built_messages = list(history_messages or [])
        if system_prompt:
            built_messages.append({"role": "system", "content": system_prompt})

        if messages:
            built_messages.extend(messages)
        elif image_data:
            built_messages.append(
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": as_image_data_url(image_data)},
                        },
                    ],
                }
            )
        else:
            built_messages.append({"role": "user", "content": prompt})

        if not messages and not image_data:
            answer, _, _ = await generate_answer_func(
                messages=built_messages,
                model=kwargs.get("model"),
            )
            return answer

        # Case 2: Vision processing
        last_error = None
        for vision_model in VISION_MODELS:
            try:
                answer, provider, model = await generate_answer_func(
                    messages=built_messages,
                    model=vision_model,
                )
                logger.debug(f"RAG Vision via {provider} ({model})")
                return answer
            except Exception as e:
                last_error = e
                continue

        logger.error(f"All vision models failed: {last_error}")
        if last_error is not None:
            raise last_error
        raise RuntimeError("No vision model is configured")

    return vision_func

def create_embedding_wrapper(embedding_service: Any):
    """
    Create Embedding wrapper for RAGAnything.
    """
    from lightrag.utils import EmbeddingFunc

    @async_retry(max_attempts=3, base_delay=0.5, max_delay=15.0)
    async def embed_texts(texts: list[str]):
        import numpy as np

        if embedding_service is None:
            # Dummy embedding for testing
            return np.asarray([[0.0] * 768 for _ in texts], dtype=np.float32)
        # embed_text() returns (vector, model_info) — unpack only vector
        embeddings, _ = embedding_service.embed_batch(texts)
        return np.asarray(embeddings, dtype=np.float32)

    embedding_dim = 768 if embedding_service is None else embedding_service.dimension

    return EmbeddingFunc(
        embedding_dim=embedding_dim,
        max_token_size=8192,
        func=embed_texts,
    )

def create_retriever_wrapper(session: AsyncSession, embedding_service: Any) -> Callable:
    """
    Create Retriever wrapper for RAGAnything and Patterns.
    """
    async def retrieve_func(
        query: str,
        top_k: int = 5,
        **kwargs
    ) -> list:
        """
        Retrieval function implementing the standard interface.
        """
        # Workspace ID is mandatory
        workspace_id = kwargs.get("workspace_id")
        if workspace_id is None:
            logger.warning("No workspace_id for retrieval")
            return []
        
        if session is None:
            logger.warning("No database session for retrieval")
            return []
        
        try:
            # FIX: Use Real RetrieverService
            from app.services.core.retriever_service import RetrieverService
            
            retriever = RetrieverService(
                session=session,
                embedding_service=embedding_service,
            )
            
            document_ids = kwargs.get("document_ids")
            min_score = kwargs.get("min_score", 0.0)
            
            results = await retriever.search(
                query=query,
                workspace_id=workspace_id,
                top_k=top_k,
                min_score=min_score,
                document_ids=document_ids,
            )
            
            # Format for patterns
            documents = []
            for r in results:
                documents.append({
                    "content": r.content,
                    "score": r.score,
                    "metadata": {
                        "chunk_id": str(r.chunk_id),
                        "document_id": str(r.document_id),
                        "document_title": r.document_title,
                        "page_start": r.page_start,
                        "page_end": r.page_end,
                        "section_title": r.section_title,
                    }
                })
            
            logger.debug(f"Retrieved {len(documents)} chunks for: {query[:50]}...")
            return documents
            
        except Exception as e:
            logger.error(f"Retriever wrapper error: {e}")
            return []
        
    return retrieve_func
