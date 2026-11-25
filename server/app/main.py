"""
FastAPI OCR Service - Main application
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings
from app.core.jobs import job_store
from app.api.v1 import rag
from app.api.v1 import api_router
from app.middleware.logging import RequestLoggingMiddleware, setup_logging
from app.middleware.error_handler import setup_error_handlers

# Configure structured logging
setup_logging(
    level="DEBUG" if settings.APP_ENV == "dev" else "INFO",
    json_format=settings.APP_ENV == "prod",
)
logger = logging.getLogger(__name__)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    if (
        settings.APP_ENV.lower() in {"prod", "production"}
        and settings.MALWARE_SCAN_MODE.lower() != "required"
    ):
        raise RuntimeError(
            "Production requires MALWARE_SCAN_MODE=required and a reachable ClamAV daemon"
        )
    if settings.APP_ENV.lower() in {"prod", "production"}:
        from app.services.documents.malware_scanner import ensure_scanner_available

        await asyncio.to_thread(ensure_scanner_available)
    logger.info("Starting OCR Service...")
    from app.services.conversation.execution_exporter import get_exporter
    get_exporter()
    logger.info(f"Storage directory: {settings.STORAGE_DIR}")
    logger.info(f"Default parser: {settings.DEFAULT_PARSER}")
    
    # Create storage directory
    settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Initialize API Key Manager (enhanced with quota tracking)
    try:
        from app.services.auth.api_key_service import get_key_manager
        key_manager = get_key_manager()
        stats = key_manager.get_stats()
        logger.info(f"API Key Manager initialized: {stats}")
    except Exception as e:
        logger.warning(f"Could not initialize API Key Manager: {e}")
    
    # Initialize Cloud Code Manager and load accounts
    try:
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import init_cloudcode_manager
        cloudcode_manager = await init_cloudcode_manager()
        accounts = cloudcode_manager.list_accounts()
        logger.info(f"Cloud Code Manager initialized with {len(accounts)} accounts")
        for acc in accounts:
            best_model = acc.get_best_available_model()
            logger.info(f"  - {acc.email} ({acc.name}): best model = {best_model}")
    except Exception as e:
        logger.warning(f"Could not initialize Cloud Code Manager: {e}")
    
    # Start Health Monitor for periodic provider health checks
    try:
        from app.services.infrastructure.health_monitor import start_health_monitor
        from app.api.v1.health import set_startup_time
        set_startup_time()
        await start_health_monitor(interval=60)
        logger.info("Health Monitor started")
    except Exception as e:
        logger.warning(f"Could not start Health Monitor: {e}")
    
    # Register all services to ServiceRegistry for dependency injection
    try:
        from app.services.core.service_registry import register_all_services
        register_all_services()
        logger.info("ServiceRegistry: All services registered successfully")
    except Exception as e:
        logger.warning(f"Could not register services: {e}")
    
    # Keep async services on the application loop. A temporary thread loop
    # would leave loop-bound locks and LightRAG workers unusable.
    async def _background_prewarm():
        """Load heavy services without blocking request handling."""
        
        # 1. Pre-warm EmbeddingService (sentence-transformers model)
        try:
            from app.services.core.embedding_service import get_embedding_service
            logger.info("🔥 [Background] Pre-warming EmbeddingService...")
            emb_service = get_embedding_service()
            await asyncio.to_thread(emb_service.ensure_model_loaded)
            logger.info("✅ [Background] EmbeddingService pre-warmed successfully")
        except Exception as e:
            logger.warning(f"⚠️ [Background] EmbeddingService pre-warm failed: {e}")

        # Build semantic route vectors after the shared embedding model is
        # resident. IntentDetector then only performs a fast query embedding.
        try:
            from app.services.conversation.semantic_router import get_semantic_router

            semantic_router = await asyncio.to_thread(get_semantic_router, language="vi")
            if not semantic_router._initialized:
                raise RuntimeError("local route embeddings are unavailable")
            probe = await asyncio.to_thread(semantic_router.classify, "Could you implement this behavior for me?")
            if probe is None or probe.route_name != "code_generation":
                raise RuntimeError("local route classification probe failed")
            logger.info("[Background] Semantic router pre-warmed successfully")
        except Exception as e:
            logger.warning("[Background] Semantic router pre-warm failed: %s", e)
        
        # 3. Pre-warm the cached cross-encoder outside request handling.
        try:
            from app.services.core.reranker_service import get_reranker_service

            reranker = get_reranker_service()
            if settings.ENABLE_RERANKING:
                loaded = await reranker.warmup()
                if not loaded:
                    raise RuntimeError(reranker._load_error or "model unavailable")
                logger.info("[Background] Reranker pre-warmed successfully")
        except Exception as e:
            logger.warning("[Background] Reranker pre-warm failed: %s", e)

        # 4. Pre-warm RAGService
        try:
            from app.db.session import AsyncSessionLocal
            from app.db.models import Workspace
            from app.services.core.rag import RAGService
            from sqlalchemy import select
            
            logger.info("🔥 [Background] Pre-warming RAGService...")
            
            async with AsyncSessionLocal() as session:
                rag_service = await RAGService.get_instance(session)
                logger.info("✅ [Background] RAGService pre-warmed successfully")

                prewarm_count = int(settings.GRAPH_RAG_PREWARM_WORKSPACES)
                if prewarm_count:
                    result = await session.execute(
                        select(Workspace.id)
                        .order_by(Workspace.created_at.desc())
                        .limit(prewarm_count)
                    )
                    workspace_ids = list(result.scalars())
                    for workspace_id in workspace_ids:
                        await rag_service.warm_workspace_graph(workspace_id)
                    logger.info(
                        "[Background] Pre-warmed %d workspace Graph RAG pipeline(s)",
                        len(workspace_ids),
                    )
        except Exception as e:
            logger.warning(f"⚠️ [Background] RAGService pre-warm failed: {e}")
            logger.warning("First chat request will be slow due to cold start")
        
        logger.info("🎉 [Background] All pre-warming complete!")
    
    prewarm_task = asyncio.create_task(_background_prewarm(), name="service-prewarm")

    async def _reconcile_interrupted_agent_runs():
        from app.db.session import AsyncSessionLocal
        from app.services.agentic.persistence import AgentRunRepository

        while True:
            try:
                cutoff = datetime.now(timezone.utc) - timedelta(
                    seconds=settings.AGENTIC_STALE_RUN_SECONDS
                )
                async with AsyncSessionLocal() as session:
                    from app.services.agentic.actor_wait import reconcile_waits
                    await reconcile_waits(session)
                    count = await AgentRunRepository(session).reconcile_stale_runs(
                        cutoff=cutoff
                    )
                if count:
                    logger.warning("Terminalized %d interrupted agent run(s)", count)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("Agent run reconciliation failed: %s", exc)
            await asyncio.sleep(settings.AGENTIC_RECONCILE_INTERVAL_SECONDS)

    agent_reconcile_task = asyncio.create_task(
        _reconcile_interrupted_agent_runs(),
        name="agent-run-reconciler",
    )

    async def _dispatch_agent_outbox():
        from app.services.agentic.outbox_dispatcher import WorkflowOutboxDispatcher

        dispatcher = WorkflowOutboxDispatcher()
        while True:
            try:
                await dispatcher.dispatch_once()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("Agent outbox dispatch failed: %s", exc)
            await asyncio.sleep(settings.AGENTIC_OUTBOX_DISPATCH_INTERVAL_SECONDS)

    agent_outbox_task = asyncio.create_task(
        _dispatch_agent_outbox(),
        name="agent-outbox-dispatcher",
    )

    async def _dispatch_pending_study_runs():
        from app.db.session import AsyncSessionLocal
        from app.services.study.study_transformation_service import StudyTransformationService

        while True:
            try:
                async with AsyncSessionLocal() as session:
                    count = await StudyTransformationService(session).dispatch_pending()
                if count:
                    logger.info("Dispatched %d pending Study transformation(s)", count)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("Study dispatch reconciliation failed: %s", exc)
            await asyncio.sleep(settings.STUDY_DISPATCH_INTERVAL_SECONDS)

    study_dispatch_task = asyncio.create_task(
        _dispatch_pending_study_runs(),
        name="study-dispatch-reconciler",
    )

    async def _dispatch_pending_ingestion_jobs():
        from app.db.session import AsyncSessionLocal
        from app.services.documents.ingestion_dispatcher import IngestionJobDispatcher

        while True:
            try:
                async with AsyncSessionLocal() as session:
                    count = await IngestionJobDispatcher(session).dispatch_pending()
                if count:
                    logger.info("Dispatched %d pending ingestion job(s)", count)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("Ingestion dispatch reconciliation failed: %s", exc)
            await asyncio.sleep(settings.INGESTION_DISPATCH_INTERVAL_SECONDS)

    ingestion_dispatch_task = asyncio.create_task(
        _dispatch_pending_ingestion_jobs(),
        name="ingestion-dispatch-reconciler",
    )
    
    yield
    
    # Stop Health Monitor
    try:
        from app.services.infrastructure.health_monitor import stop_health_monitor
        await stop_health_monitor()
        logger.info("Health Monitor stopped")
    except Exception:
        pass

    if not prewarm_task.done():
        prewarm_task.cancel()
    agent_reconcile_task.cancel()
    agent_outbox_task.cancel()
    study_dispatch_task.cancel()
    ingestion_dispatch_task.cancel()
    await asyncio.gather(
        prewarm_task,
        agent_reconcile_task,
        agent_outbox_task,
        study_dispatch_task,
        ingestion_dispatch_task,
        return_exceptions=True,
    )

    try:
        from app.services.search.hybrid_retriever_service import HybridRetriever

        await HybridRetriever.drain_background_graph_tasks(timeout=5.0)
    except Exception as exc:
        logger.warning("Graph background task cleanup failed: %s", exc)

    try:
        from app.services.core.rag import RAGService

        await RAGService.shutdown()
    except Exception as exc:
        logger.warning("RAG shutdown failed: %s", exc)

    try:
        from app.services.infrastructure.redis_manager import RedisManager

        await RedisManager.close()
    except Exception as exc:
        logger.warning("Redis shutdown failed: %s", exc)

    try:
        from app.db.session import async_engine, engine
        from sqlalchemy.ext.asyncio import close_all_sessions

        # Services may retain a borrowed request/background session even after
        # their tasks have stopped. Close every tracked AsyncSession before
        # disposing the pool so checked-out connections are returned cleanly.
        await close_all_sessions()
        await async_engine.dispose()
        await asyncio.to_thread(engine.dispose)
    except Exception as exc:
        logger.warning("Database engine shutdown failed: %s", exc)
    
    logger.info("Shutting down OCR Service...")
    from app.services.conversation.execution_exporter import close_exporter
    await asyncio.to_thread(close_exporter)
    # Cleanup jobs
    job_store.cleanup_all()


app = FastAPI(
    title="RAG-Anything OCR Service",
    description="""
## OCR and Document Processing Service with RAG Capabilities

### Features
- **OCR Processing**: Extract text from PDF, images, and documents using Docling
- **Document Conversion**: Convert documents to TXT, MD, JSON, PDF, DOCX, HTML, RTF
- **RAG Pipeline**: Retrieval-Augmented Generation for intelligent Q&A
- **Multi-Provider AI**: Cloud Code (Claude/Gemini), Cloudflare Workers AI, Gemini and Groq
- **Smart Model Selection**: Auto-select best model based on quota and request type

### Authentication
All protected endpoints require JWT Bearer token in Authorization header.

### Rate Limiting
- Default: 100 requests/minute per user
- Auth endpoints: 10 requests/minute
- Upload endpoints: 20 requests/minute

### API Versioning
Current version: v1 (prefix: /api/v1)
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=[
        {"name": "Health", "description": "Health check and monitoring endpoints"},
        {"name": "Auth", "description": "Authentication and authorization"},
        {"name": "Workspaces", "description": "Workspace management"},
        {"name": "Documents", "description": "Document upload and management"},
        {"name": "Jobs", "description": "Background job management"},
        {"name": "Chat", "description": "Conversation and RAG queries"},
        {"name": "Models", "description": "AI model listing and selection"},
        {"name": "Cloud Code", "description": "Cloud Code account management"},
        {"name": "Analytics", "description": "Usage analytics and statistics"},
        {"name": "OCR", "description": "OCR processing endpoints"},
        {"name": "Convert", "description": "Document conversion endpoints"},
        {"name": "RAG", "description": "RAG pipeline endpoints"},
    ],
)

# Request logging middleware (added first = innermost)
app.add_middleware(RequestLoggingMiddleware)

# Rate limiting middleware
from slowapi import _rate_limit_exceeded_handler  # noqa: E402
from slowapi.errors import RateLimitExceeded  # noqa: E402
from slowapi.middleware import SlowAPIMiddleware  # noqa: E402

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS middleware (added LAST = outermost in Starlette)
# This ensures ALL responses (including error 500) get CORS headers
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Set up global error handlers
setup_error_handlers(app, debug=settings.APP_ENV == "dev")

# Include routers
app.include_router(api_router, prefix="/api/v1")  # Include all v1 API routes

# OAuth for adding Google accounts (no Antigravity needed)
from app.api.v1 import oauth  # noqa: E402
app.include_router(oauth.router, prefix="/api/v1", tags=["OAuth"])

# RAG is always enabled
app.include_router(rag.router, prefix="/api/rag", tags=["RAG"])


@app.get("/api/health")
async def health_check():
    """Public liveness summary without provider, account or quota metadata."""
    return {
        "ok": True,
        "version": "1.0.0",
        "parserDefault": settings.DEFAULT_PARSER,
        "enableRag": True,  # RAG is always enabled
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.APP_ENV == "dev"
    )
