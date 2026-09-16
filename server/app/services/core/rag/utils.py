"""
RAG Service Utilities.
"""
import logging
from typing import Any
from app.services.core.rag.types import Citation, RAGResponse, PolicyEvaluationResult

logger = logging.getLogger(__name__)

def convert_to_response(result: Any, pattern: str, ai_manager=None) -> RAGResponse:
    """Convert arbitrary result to RAGResponse."""
    if isinstance(result, RAGResponse):
        return result
    
    # Default values
    answer = ""
    citations = []
    metadata = {}
    policy_eval = PolicyEvaluationResult()
    
    provider = "unknown"
    model = "unknown"

    def _get_value(obj: Any, *keys: str, default: Any = None) -> Any:
        """Read a value from dict-like or object-like results."""
        if obj is None:
            return default
        if isinstance(obj, dict):
            for key in keys:
                if key in obj:
                    return obj.get(key)
            metadata = obj.get("metadata")
            if isinstance(metadata, dict):
                for key in keys:
                    if key in metadata:
                        return metadata.get(key)
            return default
        for key in keys:
            if hasattr(obj, key):
                return getattr(obj, key)
        metadata = getattr(obj, "metadata", None)
        if isinstance(metadata, dict):
            for key in keys:
                if key in metadata:
                    return metadata.get(key)
        return default

    def _citation_from_doc(doc: Any) -> Citation | None:
        """Convert retrieved document/chunk dictionaries into RAG citations."""
        if doc is None:
            return None

        metadata = doc.get("metadata", {}) if isinstance(doc, dict) else getattr(doc, "metadata", {}) or {}
        if not isinstance(metadata, dict):
            metadata = {}

        content = (
            _get_value(doc, "content", "page_content", "text", default="")
            or metadata.get("content")
            or ""
        )
        chunk_id = (
            _get_value(doc, "chunk_id", "id", default=None)
            or metadata.get("chunk_id")
            or metadata.get("id")
        )
        document_id = (
            _get_value(doc, "document_id", default=None)
            or metadata.get("document_id")
            or metadata.get("doc_id")
        )
        document_title = (
            _get_value(doc, "document_title", "title", "source", default="")
            or metadata.get("document_title")
            or metadata.get("filename")
            or metadata.get("source")
            or ""
        )
        score = _get_value(doc, "score", "relevance_score", default=None)
        if score is None:
            score = metadata.get("score") or metadata.get("relevance_score") or 0.0

        page = (
            _get_value(doc, "page", "page_number", "page_start", default=None)
            or metadata.get("page")
            or metadata.get("page_number")
            or metadata.get("page_start")
        )
        page_end = _get_value(doc, "page_end", default=None) or metadata.get("page_end")
        source_metadata = _get_value(doc, "source_metadata", default={}) or {}
        if not isinstance(source_metadata, dict):
            source_metadata = {}
        provenance = (
            _get_value(doc, "provenance", default=None)
            or source_metadata.get("provenance")
            or metadata.get("provenance")
            or []
        )

        if not chunk_id and not content:
            return None

        return Citation(
            chunk_id=str(chunk_id or ""),
            content=str(content or ""),
            score=float(score or 0.0),
            document_id=document_id,
            document_title=str(document_title or ""),
            page=page,
            page_end=page_end,
            provenance=[dict(item) for item in provenance if isinstance(item, dict)],
            quote=str(content or "")[:500],
        )

    def extract_citations(obj: Any) -> list[Citation]:
        """Extract citations from RAG pattern results, including AdaptiveRAG documents_used."""
        raw_items = _get_value(obj, "citations", "sources", "documents_used", "documents", "selected_chunks", "final_documents", default=None)

        if raw_items is None and isinstance(obj, dict):
            nested = obj.get("result") or obj.get("response") or obj.get("final_result")
            if nested is not None and nested is not obj:
                return extract_citations(nested)

        if raw_items is None:
            nested = _get_value(obj, "result", "response", "final_result", default=None)
            if nested is not None and nested is not obj:
                return extract_citations(nested)

        if not raw_items:
            return []
        if not isinstance(raw_items, list):
            raw_items = [raw_items]

        extracted: list[Citation] = []
        seen: set[str] = set()
        for item in raw_items:
            if isinstance(item, Citation):
                citation = item
            else:
                citation = _citation_from_doc(item)
            if not citation:
                continue
            key = citation.chunk_id or f"{citation.document_id}:{citation.content[:80]}"
            if key in seen:
                continue
            seen.add(key)
            extracted.append(citation)
        return extracted

    # Helper function để extract answer từ nested objects
    def extract_answer(obj: Any) -> str:
        """Recursively extract answer text from various result types."""
        if obj is None:
            return ""
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            # Check selected chunks for CORAGResult-like dict
            if "selected_chunks" in obj:
                chunks = obj["selected_chunks"]
                if isinstance(chunks, list):
                    return "\n\n".join(
                        c.get("content", str(c)) if isinstance(c, dict) else getattr(c, "content", str(c))
                        for c in chunks
                    )
            # Check final documents for CorrectedRetrievalResult-like dict
            if "final_documents" in obj:
                docs = obj["final_documents"]
                if isinstance(docs, list):
                    return "\n\n".join(
                        d.get("content", str(d)) if isinstance(d, dict) else getattr(d, "content", str(d))
                        for d in docs
                    )
            # Try common answer keys
            for key in ['answer', 'response', 'final_response', 'result', 'output', 'content', 'text']:
                if key in obj:
                    val = obj[key]
                    # Recursively extract if value is also complex
                    extracted = extract_answer(val)
                    if extracted and isinstance(extracted, str) and len(extracted) > 10:
                        return extracted
            return ""

        # Handle dataclass/object with attributes
        # Check selected chunks for CORAGResult
        if hasattr(obj, "selected_chunks"):
            chunks = getattr(obj, "selected_chunks")
            if isinstance(chunks, list):
                return "\n\n".join(getattr(c, "content", str(c)) for c in chunks)
        # Check final documents for CorrectedRetrievalResult
        if hasattr(obj, "final_documents"):
            docs = getattr(obj, "final_documents")
            if isinstance(docs, list):
                return "\n\n".join(getattr(d, "content", str(d)) for d in docs)

        for attr in ['response', 'answer', 'final_response', 'result', 'output', 'content', 'text']:
            if hasattr(obj, attr):
                val = getattr(obj, attr, None)
                if val:
                    extracted = extract_answer(val)
                    if extracted and isinstance(extracted, str) and len(extracted) > 10:
                        return extracted
        return ""

    # Helper function để extract provider/model
    def extract_provider_model(obj: Any) -> tuple[str, str]:
        """Extract provider and model from result."""
        prov, mod = "unknown", "unknown"
        if isinstance(obj, dict):
            prov = obj.get("provider", "unknown")
            mod = obj.get("model", "unknown")
            # Check nested result
            if prov == "unknown" and "result" in obj:
                nested = obj.get("result")
                if isinstance(nested, dict):
                    prov = nested.get("provider", prov)
                    mod = nested.get("model", mod)
                elif hasattr(nested, 'provider'):
                    prov = getattr(nested, 'provider', prov)
                    mod = getattr(nested, 'model', mod)
        elif hasattr(obj, 'provider'):
            prov = getattr(obj, 'provider', 'unknown')
            mod = getattr(obj, 'model', 'unknown')
        return prov, mod
    
    if isinstance(result, dict):
        # Extract answer recursively
        answer = extract_answer(result)
        
        # If still no answer, try to get from metadata
        if not answer:
            meta_result = result.get("metadata", {})
            if isinstance(meta_result, dict) and "answer" in meta_result:
                answer = str(meta_result["answer"])
        
        # Extract provider & model
        provider, model = extract_provider_model(result)
            
        # Populate metadata (exclude raw result to avoid duplication)
        safe_keys = ['patterns', 'strategy', 'success', 'latency_ms', 
                     'confidence_score', 'decision_reasoning']
        metadata = {k: v for k, v in result.items() 
                   if k in safe_keys and v is not None}
        citations = extract_citations(result)
            
    elif isinstance(result, str):
        answer = result
    else:
        # Handle dataclass objects or other objects
        answer = extract_answer(result)
        provider, model = extract_provider_model(result)
        
        # Build metadata from specific attributes only
        for attr_name in ['confidence_score', 'retrieval_used', 'retrieval_strategy']:
            if hasattr(result, attr_name):
                val = getattr(result, attr_name, None)
                if val is not None:
                    metadata[attr_name] = val
        citations = extract_citations(result)
    
    # Final validation - ensure answer is a clean string
    if not isinstance(answer, str) or not answer:
        logger.warning(f"Could not extract answer from {type(result).__name__}, using fallback")
        answer = ""
    
    # Fallback: Lấy model từ AI manager nếu không tìm thấy trong result
    if (provider == "unknown" or model == "unknown") and ai_manager:
        available = ai_manager._get_available_providers()
        if available:
            provider = available[0]  # First available provider có priority cao nhất
            if provider in ai_manager.providers:
                provider_instance = ai_manager.providers[provider]
                model = getattr(provider_instance, 'model', 'unknown')
        
    return RAGResponse(
        answer=answer,
        pattern=pattern,
        provider=provider,
        model=model,
        metadata=metadata,
        policy_evaluation=policy_eval,
        citations=citations,
    )
