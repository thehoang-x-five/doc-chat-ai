"""
Unified RAG Service.
Main entry point for all RAG operations.
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from collections import OrderedDict
from typing import Any, Optional, AsyncGenerator
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.config import settings
from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager
from app.services.core.rag.types import RAGResponse
from app.services.core.rag.factory import (
    graph_workspace_lock_key,
    initialize_raganything,
    initialize_patterns,
    initialize_orchestration
)
from app.services.core.rag.utils import convert_to_response
from app.services.core.rag.wrappers import create_llm_wrapper, create_retriever_wrapper

logger = logging.getLogger(__name__)


class GraphPublicationUnavailable(RuntimeError):
    """The active graph is fenced while a non-transactional publish is unresolved."""


@asynccontextmanager
async def _workspace_graph_read_lock(workspace_id: Any):
    """Block graph reads while a worker atomically publishes one document."""
    from app.db.session import async_engine

    if async_engine.dialect.name != "postgresql":
        yield
        return
    key = graph_workspace_lock_key(str(workspace_id))
    async with async_engine.connect() as connection:
        await connection.execute(
            text("SELECT pg_advisory_lock_shared(:lock_key)"), {"lock_key": key}
        )
        try:
            result = await connection.execute(
                text(
                    "SELECT status, publishing_job_id FROM workspace_graph_publications "
                    "WHERE workspace_id = :workspace_id"
                ),
                {"workspace_id": UUID(str(workspace_id))},
            )
            fence = result.first()
            if fence is not None and fence.status != "stable":
                raise GraphPublicationUnavailable(
                    "Workspace graph publication is not stable "
                    f"(status={fence.status}, job={fence.publishing_job_id})"
                )
            yield
        finally:
            await connection.execute(
                text("SELECT pg_advisory_unlock_shared(:lock_key)"), {"lock_key": key}
            )

class RAGService:
    """
    Unified RAG Service.
    Manages RAGAnything, Patterns, and Orchestration.
    """
    _instance: Optional["RAGService"] = None
    _lock: asyncio.Lock = asyncio.Lock()
    _initialized: bool = False
    _FINALIZE_TIMEOUT_SECONDS = 5.0

    def __new__(cls) -> "RAGService":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_init_done"):
            return
        self._init_done = True
        
        self._raganything = None
        self._patterns = {} # Stores all pattern services
        
        self._pattern_registry = None
        self._query_analyzer = None
        self._pattern_orchestrator = None
        self._legacy_initialized = False
        self._legacy_init_lock = asyncio.Lock()
        
        self._session: AsyncSession | None = None
        self._ai_manager = None
        self._embedding_service = None
        
        self._working_dir: Path = settings.STORAGE_DIR / "rag_storage"
        self._parser: str = getattr(settings, "DEFAULT_PARSER", "auto")
        self._parse_method: str = getattr(settings, "DEFAULT_PARSE_METHOD", "auto")
        self._workspace_graph_pipelines: OrderedDict[str, Any] = OrderedDict()
        self._workspace_graph_locks: dict[str, asyncio.Lock] = {}

    @classmethod
    async def get_instance(cls, session: AsyncSession | None = None) -> "RAGService":
        instance = cls()
        async with cls._lock:
            if not cls._initialized:
                if session is None:
                    raise ValueError("Database session required for first initialization")
                await instance._initialize(session)
                cls._initialized = True
            elif session is not None:
                instance._session = session
        return instance

    async def _ensure_valid_session(self) -> bool:
        if self._session is None:
            return False
        try:
            if not self._session.is_active:
                logger.warning("Session inactive, rolling back...")
                await self._session.rollback()
            return True
        except Exception as e:
            logger.error(f"Session check error: {e}")
            return False

    async def _initialize(self, session: AsyncSession) -> None:
        """Initialize dependencies shared by Graph and legacy RAG paths."""
        logger.info("Initializing RAG Service core dependencies...")
        self._session = session
        
        # 1. AI Manager
        if not self._ai_manager:
            self._ai_manager = get_ai_provider_manager()

        # 2. Embedding Service
        if self._embedding_service is None:
            try:
                from app.services.core.embedding_service import get_embedding_service
                self._embedding_service = get_embedding_service()
            except Exception:
                logger.warning("EmbeddingService failed to init, using defaults")

        logger.info("RAG Service core initialized successfully")

    async def _ensure_legacy_initialized(self) -> None:
        """Load the legacy pattern pipeline only for explicit legacy callers."""
        if self._legacy_initialized:
            return

        async with self._legacy_init_lock:
            if self._legacy_initialized:
                return
            try:
                logger.info("Lazy-initializing legacy RAG pattern pipeline...")
                self._raganything = await initialize_raganything(
                    working_dir=self._working_dir,
                    parser=self._parser,
                    parse_method=self._parse_method,
                    ai_manager=self._ai_manager,
                    embedding_service=self._embedding_service,
                )
                self._patterns = await initialize_patterns(
                    raganything_instance=self._raganything,
                    embedding_service=self._embedding_service,
                    wrappers={"vision_func": None},
                )
                (
                    self._pattern_registry,
                    self._query_analyzer,
                    self._pattern_orchestrator,
                ) = initialize_orchestration(self._patterns)
                self._legacy_initialized = True
                logger.info("Legacy RAG pattern pipeline initialized successfully")
            except Exception as exc:
                logger.error("Legacy RAG pipeline initialization failed: %s", exc)
                raise

    # =========================================================================
    # Public API
    # =========================================================================

    async def query(
        self,
        question: str,
        pattern: str = "auto",
        context: dict | None = None,
        **kwargs,
    ) -> RAGResponse:
        """Main query method."""
        await self._ensure_valid_session()
        await self._ensure_legacy_initialized()
        
        # Inject dependencies into kwargs/context for Orchestrator/Wrappers
        if "workspace_id" in kwargs:
            # Ensure workspace_id is passed correctly
            pass
            
        # Default Wrapper injection (if not provided)
        # Orchestrator might use them
        if "generate_func" not in kwargs and self._ai_manager:
            bound_generate = self._ai_manager.generate_completion
            kwargs["generate_func"] = create_llm_wrapper(self._ai_manager, bound_generate)
            
        if "retrieve_func" not in kwargs:
            # Create Real Retriever
            kwargs["retrieve_func"] = create_retriever_wrapper(
                self._session, 
                self._embedding_service
            )

        # Simplify Query Rewriting (Step-Back) - Keep basic logic or improve
        # For now, let's keep it minimal to focus on architecture
        
        try:
            # Map "hybrid" to "hybrid_rag" pattern service
            used_pattern = pattern
            orchestrate_patterns = None
            
            if pattern == "auto":
                # Let orchestrator decide
                pass
            elif pattern == "hybrid":
                orchestrate_patterns = ["hybrid_rag"] # Matches name in factory/hybrid.py
                used_pattern = "hybrid"
            else:
                # Map old names to service keys
                # corrective -> corrective_rag
                key = f"{pattern}_rag" if not pattern.endswith("rag") and pattern != "coral" and pattern != "reveal" else pattern
                if pattern == "semantic":
                    key = "semantic_highlight"
                
                # Check if key exists in services
                if key not in self._patterns and pattern in self._patterns:
                    key = pattern
                
                orchestrate_patterns = [key]

            # 1. Analyze Query
            characteristics = self._query_analyzer.analyze(question, context)
            
            # 2. Recommend Patterns (if not manually specified)
            recommended_patterns = orchestrate_patterns
            if not recommended_patterns:
                 recommended_patterns = self._query_analyzer.recommend_patterns(characteristics)
            
            # 3. Select Strategy
            strategy = self._pattern_orchestrator.select_optimal_strategy(
                characteristics,
                recommended_patterns,
            )
            
            # 4. Execute via Orchestrator
            result_obj = await self._pattern_orchestrator.orchestrate(
                query=question,
                pattern_services=self._patterns,
                strategy=strategy, 
                patterns=recommended_patterns, # If hybrid/auto, uses recommended
                context=context,
                **kwargs
            )

            # Convert result
            # Orhcestrator returns specific result object
            # We need to extract info
            
            # The orchestrator returns an OrchestrationResult for the main RAG flow.
            
            final_result = result_obj.final_result
            executed_patterns = result_obj.patterns_executed
            
            if pattern == "auto" and executed_patterns:
                used_pattern = f"auto({executed_patterns[0]})"
                
            response = convert_to_response(final_result, used_pattern, self._ai_manager)
            return response

        except Exception as e:
            logger.error(f"Query failed: {e}")
            if self._session:
                 await self._session.rollback()
            raise

    async def query_stream(
        self,
        question: str,
        pattern: str = "auto",
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream query response.
        Prioritizes REAL streaming from pattern if available.
        """
        await self._ensure_valid_session()
        await self._ensure_legacy_initialized()
        
        # 1. Setup Retriever (Shared)
        # We create a retriever wrapper to pass to patterns that need it (like Hybrid)
        # This allows Hybrid pattern to do Vector Search + Stream Gen
        retriever_wrapper = create_retriever_wrapper(
            self._session, 
            self._embedding_service
        )
        kwargs["retriever"] = retriever_wrapper
        
        # 2. Determine Pattern Service
        target_pattern_key = "hybrid"  # Registry key created by initialize_patterns.
        
        if pattern != "auto":
             # Normalize pattern name logic (copied from query)
             key = f"{pattern}_rag" if not pattern.endswith("rag") and pattern not in ["coral", "reveal"] else pattern
             if pattern == "semantic":
                 key = "semantic_highlight"
             
             if key in self._patterns:
                 target_pattern_key = key
             elif pattern in self._patterns:
                 target_pattern_key = pattern
        
        # 3. Try Pattern Streaming
        if target_pattern_key in self._patterns:
            service = self._patterns[target_pattern_key]
            if hasattr(service, 'query_stream'):
                logger.info(f"Delegating streaming to {target_pattern_key}")
                try:
                    async for chunk in service.query_stream(question, **kwargs):
                        yield chunk
                    return
                except Exception as e:
                    logger.error(f"Streaming failed in {target_pattern_key}: {e}")
                    # Fallback to simulated
            else:
                logger.warning(f"Pattern {target_pattern_key} does not support query_stream, falling back")
        
        # 4. Fallback to Simulated Streaming (Chunking)
        # This handles cases where pattern doesn't support streaming or it failed
        logger.info("Falling back to simulated streaming (chunking)")
        
        # Run query once to get full text
        response = await self.query(question, pattern, **kwargs)
        text = response.answer
        
        # Simulate streaming with small chunks
        chunk_size = 5  # Small chunks for smoother feel
        for i in range(0, len(text), chunk_size):
            yield text[i:i+chunk_size]
            await asyncio.sleep(0.01)  # Minimal delay
            
        # Yield Citations (if any)
        if hasattr(response, 'citations') and response.citations:
            citations_data = [
                {
                    "chunk_id": str(c.chunk_id) if hasattr(c, 'chunk_id') else '',
                    "document_id": str(c.document_id) if hasattr(c, 'document_id') else '',
                    "document_title": c.document_title if hasattr(c, 'document_title') else "",
                    "content": c.content if hasattr(c, 'content') else "",
                    "page": c.page if hasattr(c, 'page') else None,
                    "page_end": c.page_end if hasattr(c, 'page_end') else None,
                    "provenance": c.provenance if hasattr(c, 'provenance') else [],
                    "score": c.score if hasattr(c, 'score') else 0.0,
                }
                for c in response.citations
            ]
            yield {"citations": citations_data}


    async def graph_query(
        self,
        question: str,
        workspace_id: Any, # UUID
        mode: str = "hybrid",
        **kwargs
    ) -> str:
        """
        Direct access to Graph RAG query (RAGAnything).
        Used by HybridRetriever and other components requiring direct graph access.
        """
        async with _workspace_graph_read_lock(workspace_id):
            pipeline = await self._get_workspace_graph_pipeline(workspace_id)
            try:
                response = await pipeline.aquery(
                    query=question,
                    mode=mode,
                    **kwargs
                )
                return response
            except Exception as e:
                logger.error(f"Graph query failed: {e}")
                return ""

    async def graph_query_data(
        self,
        question: str,
        workspace_id: Any,
        mode: str = "hybrid",
        **kwargs,
    ) -> dict[str, Any]:
        """Return workspace-scoped structured graph evidence without final generation."""
        async with _workspace_graph_read_lock(workspace_id):
            pipeline = await self._get_workspace_graph_pipeline(workspace_id)
            try:
                return await pipeline.aquery_data(query=question, mode=mode, **kwargs)
            except Exception as exc:
                logger.error(
                    "Workspace Graph RAG data query failed (workspace=%s): %s",
                    workspace_id,
                    exc,
                )
                raise

    async def warm_workspace_graph(self, workspace_id: Any) -> None:
        """Initialize one workspace Graph RAG pipeline before user traffic.

        Constructing the pipeline alone is insufficient because LightRAG opens
        its stores lazily on the first query. Complete that work during pre-warm
        so request handlers do not own storage worker startup.
        """
        pipeline = await self._get_workspace_graph_pipeline(workspace_id)
        result = await pipeline._ensure_lightrag_initialized(validate_parser=False)
        if not result.get("success"):
            raise RuntimeError(
                result.get("error") or f"Graph RAG pre-warm failed for workspace {workspace_id}"
            )

    @staticmethod
    async def _finalize_pipeline(pipeline: Any) -> None:
        """Stop LightRAG priority workers and then finalize persistent stores."""
        lightrag = getattr(pipeline, "lightrag", None)
        if lightrag is not None:
            for function_name in ("embedding_func", "llm_model_func"):
                function = getattr(lightrag, function_name, None)
                shutdown = getattr(function, "shutdown", None)
                if not callable(shutdown):
                    shutdown = getattr(getattr(function, "func", None), "shutdown", None)
                if callable(shutdown):
                    try:
                        await asyncio.wait_for(shutdown(), timeout=RAGService._FINALIZE_TIMEOUT_SECONDS)
                    except Exception as exc:
                        logger.warning("Failed to stop LightRAG %s workers: %s", function_name, exc)
        await asyncio.wait_for(pipeline.finalize_storages(), timeout=RAGService._FINALIZE_TIMEOUT_SECONDS)

    async def _get_workspace_graph_pipeline(self, workspace_id: Any) -> Any:
        """Get or initialize an LRU-cached, isolated LightRAG pipeline."""
        workspace_key = str(UUID(str(workspace_id)))
        cached = self._workspace_graph_pipelines.get(workspace_key)
        if cached is not None:
            self._workspace_graph_pipelines.move_to_end(workspace_key)
            return cached

        lock = self._workspace_graph_locks.setdefault(workspace_key, asyncio.Lock())
        async with lock:
            cached = self._workspace_graph_pipelines.get(workspace_key)
            if cached is not None:
                self._workspace_graph_pipelines.move_to_end(workspace_key)
                return cached

            working_dir = self._working_dir / "workspaces" / workspace_key
            pipeline = await initialize_raganything(
                working_dir=working_dir,
                parser=self._parser,
                parse_method=self._parse_method,
                ai_manager=self._ai_manager,
                embedding_service=self._embedding_service,
                workspace_id=workspace_key,
            )
            self._workspace_graph_pipelines[workspace_key] = pipeline
            self._workspace_graph_pipelines.move_to_end(workspace_key)

            cache_size = int(getattr(settings, "GRAPH_RAG_WORKSPACE_CACHE_SIZE", 8))
            while len(self._workspace_graph_pipelines) > cache_size:
                evicted_key, evicted = self._workspace_graph_pipelines.popitem(last=False)
                self._workspace_graph_locks.pop(evicted_key, None)
                try:
                    await self._finalize_pipeline(evicted)
                except Exception as exc:
                    logger.warning(
                        "Failed to finalize evicted Graph RAG workspace %s: %s",
                        evicted_key,
                        exc,
                    )

            logger.info("Initialized isolated Graph RAG workspace %s", workspace_key)
            return pipeline

    @classmethod
    async def shutdown(cls) -> None:
        """Finalize Graph stores and reset loop-bound singleton state."""
        instance = cls._instance
        if instance is None:
            cls._lock = asyncio.Lock()
            cls._initialized = False
            return

        pipelines = [instance._raganything, *instance._workspace_graph_pipelines.values()]
        seen: set[int] = set()
        for pipeline in pipelines:
            if pipeline is None or id(pipeline) in seen:
                continue
            seen.add(id(pipeline))
            try:
                await instance._finalize_pipeline(pipeline)
            except Exception as exc:
                logger.warning("Failed to finalize RAG storage during shutdown: %s", exc)

        instance._workspace_graph_pipelines.clear()
        instance._workspace_graph_locks.clear()
        instance._session = None
        cls._instance = None
        cls._initialized = False
        cls._lock = asyncio.Lock()

    async def _generate_answer_with_fallback(
        self,
        question: str,
        context: str = "",
        max_tokens: int = 1024,
        **kwargs,
    ) -> tuple[str, str, str]:
        """
        Backward-compatible direct LLM helper for Memori extraction services.

        Older Memori modules use this helper for structured JSON extraction where
        running the full RAG query pipeline is unnecessary.
        """
        await self._ensure_valid_session()

        if not self._ai_manager:
            self._ai_manager = get_ai_provider_manager()

        messages = [
            {
                "role": "system",
                "content": "You are a precise information extraction assistant. Return only the requested structured output.",
            },
            {
                "role": "user",
                "content": f"CONTEXT:\n{context}\n\nREQUEST:\n{question}" if context else question,
            },
        ]

        return await self._ai_manager.generate_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=kwargs.pop("temperature", 0.1),
            **kwargs,
        )

    # =========================================================================
    # Pattern-Specific Facades (Backward Compatibility)
    # =========================================================================
    
    async def query_with_corrective_rag(self, question: str, documents: list[Any], **kwargs):
        await self._ensure_legacy_initialized()
        return await self._patterns["corrective_rag"].query(question, documents, **kwargs)

    async def query_with_self_rag(self, question: str, documents: list[Any], **kwargs):
        await self._ensure_legacy_initialized()
        return await self._patterns["self_rag"].query(question, documents, **kwargs)

    async def query_with_adaptive_rag(self, question: str, documents: list[Any], **kwargs):
        await self._ensure_legacy_initialized()
        return await self._patterns["adaptive_rag"].query(question, documents, **kwargs)

    async def query_with_corag(self, question: str, documents: list[Any], **kwargs):
        await self._ensure_legacy_initialized()
        return await self._patterns["corag"].query(question, documents, **kwargs)
        
    async def query_with_coral(self, user_message: str, conversation_id: str, **kwargs):
        await self._ensure_legacy_initialized()
        # Fix DEFAULT RETRIEVER here
        retrieve_func = kwargs.get("retrieve_func")
        if retrieve_func is None:
             kwargs["retrieve_func"] = create_retriever_wrapper(self._session, self._embedding_service)
        
        if "generate_func" not in kwargs:
             # Default generate func
             bound_generate = self._ai_manager.generate_completion
             kwargs["generate_func"] = create_llm_wrapper(self._ai_manager, bound_generate)

        return await self._patterns["coral"].process_turn(
            user_message=user_message,
            conversation_id=conversation_id,
            **kwargs
        )
