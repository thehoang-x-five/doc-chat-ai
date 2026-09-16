"""
Health check endpoints.
Provides comprehensive health monitoring for all system components.
"""
import asyncio
import time
from datetime import datetime
from app.utils.time import utc_now
from typing import Dict, List, Optional, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.core.config import settings
from app.db.models import User


router = APIRouter(tags=["Health"])


# =============================================================================
# SCHEMAS
# =============================================================================

class ComponentHealth(BaseModel):
    """Health status of a single component."""
    name: str
    status: str = Field(..., description="healthy, degraded, unhealthy")
    latency_ms: Optional[float] = None
    message: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ProviderHealthInfo(BaseModel):
    """Health info for an AI provider."""
    name: str
    status: str
    available: bool
    consecutive_failures: int = 0
    total_requests: int = 0
    total_failures: int = 0
    avg_latency_ms: float = 0
    quota: Optional[float] = None


class HealthResponse(BaseModel):
    """Basic health check response."""
    status: str
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=utc_now)


class DetailedHealthResponse(BaseModel):
    """Detailed health check response with all components."""
    status: str
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=utc_now)
    uptime_seconds: Optional[float] = None
    components: List[ComponentHealth] = []
    providers: List[ProviderHealthInfo] = []


class ReadinessResponse(BaseModel):
    """Readiness probe response."""
    ready: bool
    checks: Dict[str, bool] = {}


class LivenessResponse(BaseModel):
    """Liveness probe response."""
    alive: bool


# =============================================================================
# STARTUP TIME TRACKING
# =============================================================================

_startup_time: Optional[float] = None


def set_startup_time():
    """Set startup time (call from app startup)."""
    global _startup_time
    _startup_time = time.time()


def get_uptime() -> Optional[float]:
    """Get uptime in seconds."""
    if _startup_time:
        return time.time() - _startup_time
    return None


# =============================================================================
# HEALTH CHECK FUNCTIONS
# =============================================================================

async def check_database(db: AsyncSession) -> ComponentHealth:
    """Check database connectivity."""
    start = time.time()
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
        latency = (time.time() - start) * 1000
        return ComponentHealth(
            name="database",
            status="healthy",
            latency_ms=round(latency, 2),
            message="PostgreSQL connection OK",
        )
    except Exception as e:
        return ComponentHealth(
            name="database",
            status="unhealthy",
            message=f"Database error: {str(e)[:100]}",
        )


async def check_redis() -> ComponentHealth:
    """Check bounded cache Redis connectivity."""
    start = time.time()
    try:
        import redis.asyncio as redis
        
        r = redis.from_url(settings.cache_redis_url or settings.redis_url)
        await r.ping()
        await r.aclose()
        
        latency = (time.time() - start) * 1000
        return ComponentHealth(
            name="redis_cache",
            status="healthy",
            latency_ms=round(latency, 2),
            message="Redis cache connection OK",
        )
    except Exception as e:
        return ComponentHealth(
            name="redis_cache",
            status="unhealthy",
            message=f"Redis cache error: {str(e)[:100]}",
        )


async def check_celery_broker() -> ComponentHealth:
    """Check the durable Celery broker independently from cache Redis."""
    start = time.time()
    try:
        import redis.asyncio as redis

        broker_url = settings.celery_broker_url or settings.redis_url
        client = redis.from_url(broker_url)
        await client.ping()
        await client.aclose()
        return ComponentHealth(
            name="celery_broker",
            status="healthy",
            latency_ms=round((time.time() - start) * 1000, 2),
            message="Celery broker connection OK",
        )
    except Exception as exc:
        return ComponentHealth(
            name="celery_broker",
            status="unhealthy",
            message=f"Celery broker error: {str(exc)[:100]}",
        )


async def check_minio() -> ComponentHealth:
    """Check MinIO/S3 connectivity."""
    start = time.time()
    try:
        from app.storage.object_store import ObjectStore
        
        storage = ObjectStore()
        # Try to check if bucket exists
        storage.ensure_bucket()
        
        latency = (time.time() - start) * 1000
        return ComponentHealth(
            name="minio",
            status="healthy",
            latency_ms=round(latency, 2),
            message="MinIO connection OK",
            details={"bucket": storage.bucket},
        )
    except Exception as e:
        return ComponentHealth(
            name="minio",
            status="unhealthy",
            message=f"MinIO error: {str(e)[:100]}",
        )


async def check_celery() -> ComponentHealth:
    """Check Celery worker connectivity."""
    start = time.time()
    try:
        from app.queue.celery_app import celery_app
        
        # Celery inspect is synchronous and may wait on network replies.
        replies = await asyncio.to_thread(
            lambda: celery_app.control.inspect(timeout=2.0).ping()
        )
        
        latency = (time.time() - start) * 1000
        
        if replies:
            worker_count = len(replies)
            return ComponentHealth(
                name="celery",
                status="healthy",
                latency_ms=round(latency, 2),
                message=f"{worker_count} worker(s) active",
                details={"workers": list(replies.keys())},
            )
        else:
            return ComponentHealth(
                name="celery",
                status="degraded",
                latency_ms=round(latency, 2),
                message="No active workers found",
            )
    except Exception as e:
        return ComponentHealth(
            name="celery",
            status="unhealthy",
            message=f"Celery error: {str(e)[:100]}",
        )


async def check_rag_cache() -> ComponentHealth:
    """Expose semantic RAG cache status instead of failing silently."""
    start = time.time()
    try:
        from app.services.search.rag_cache_service import RAGCache

        status = RAGCache.get_status()
        latency = (time.time() - start) * 1000
        available = bool(status.get("available"))
        return ComponentHealth(
            name="rag_cache",
            status="healthy" if available else "degraded",
            latency_ms=round(latency, 2),
            message=status.get("message"),
            details=status,
        )
    except Exception as e:
        return ComponentHealth(
            name="rag_cache",
            status="unhealthy",
            message=f"RAG cache health error: {str(e)[:100]}",
        )


async def check_evaluation_service() -> ComponentHealth:
    """Expose RAGAS/evaluation availability explicitly."""
    start = time.time()
    try:
        from app.services.quality.evaluation_service import EvaluationService

        status = EvaluationService.get_status()
        latency = (time.time() - start) * 1000
        available = bool(status.get("available"))
        return ComponentHealth(
            name="evaluation_service",
            status="healthy" if available else "degraded",
            latency_ms=round(latency, 2),
            message=status.get("message"),
            details=status,
        )
    except Exception as e:
        return ComponentHealth(
            name="evaluation_service",
            status="unhealthy",
            message=f"Evaluation health error: {str(e)[:100]}",
        )


async def check_timeline_service(db: AsyncSession) -> ComponentHealth:
    """Check timeline feature flag and DB path."""
    start = time.time()
    if not settings.ENABLE_TIMELINE_SERVICE:
        return ComponentHealth(
            name="timeline_service",
            status="disabled",
            message="Timeline service is disabled by configuration",
            details={"enabled": False},
        )

    try:
        await db.execute(text("SELECT id FROM chunks LIMIT 1"))
        latency = (time.time() - start) * 1000
        return ComponentHealth(
            name="timeline_service",
            status="healthy",
            latency_ms=round(latency, 2),
            message="Timeline service is enabled and chunks table is reachable",
            details={
                "enabled": True,
                "depth_before": settings.TIMELINE_DEPTH_BEFORE,
                "depth_after": settings.TIMELINE_DEPTH_AFTER,
                "same_document": settings.TIMELINE_SAME_DOCUMENT,
            },
        )
    except Exception as e:
        return ComponentHealth(
            name="timeline_service",
            status="unhealthy",
            message=f"Timeline service error: {str(e)[:100]}",
            details={"enabled": True},
        )



async def get_provider_health_info(
    cloudcode_accounts: Optional[List[Any]] = None,
) -> List[ProviderHealthInfo]:
    """Get health info for all AI providers."""
    providers = []
    
    # Get RAG service provider health
    try:
        from app.services.infrastructure.ai_providers.manager import manager as ai_manager
        health_data = await ai_manager.get_provider_status()
        
        for name, data in health_data.items():
            providers.append(ProviderHealthInfo(
                name=name,
                status="healthy" if data.available else "unhealthy",
                available=data.available,
                consecutive_failures=0, # Not exposed in status object directly usually
                total_requests=0,
                total_failures=0,
                avg_latency_ms=data.response_time_ms or 0,
            ))
    except Exception as e:
        # logger.error(f"Failed to get provider health: {e}")
        pass
    
    # Get Cloud Code provider health
    try:
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager
        manager = get_cloudcode_manager()
        stats = manager.get_statistics(accounts=cloudcode_accounts)
        
        existing_cloudcode = next((p for p in providers if p.name == "cloudcode"), None)
        if existing_cloudcode:
            existing_cloudcode.status = "healthy" if stats.get("total_accounts", 0) > 0 else "unavailable"
            existing_cloudcode.available = stats.get("total_accounts", 0) > 0
            existing_cloudcode.quota = stats.get("avg_claude_quota")
        else:
            providers.append(ProviderHealthInfo(
                name="cloudcode",
                status="healthy" if stats.get("total_accounts", 0) > 0 else "unavailable",
                available=stats.get("total_accounts", 0) > 0,
                total_requests=0,
                quota=stats.get("avg_claude_quota"),
            ))
    except Exception:
        pass
    
    # Check other providers availability (Config check)
    # ... (Keep existing checks for config if needed, but AI Manager handles them mostly)
    
    return providers


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Basic health check endpoint.
    Returns 200 if the API is running.
    """
    return HealthResponse(status="healthy")


@router.get("/health/detailed", response_model=DetailedHealthResponse)
async def detailed_health_check(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Detailed health check with all component statuses.
    
    Checks:
    - Database (PostgreSQL)
    - Redis
    - MinIO/S3
    - Celery workers
    - AI providers
    """
    # Run all checks concurrently
    db_health, redis_health, broker_health, minio_health = await asyncio.gather(
        check_database(db),
        check_redis(),
        check_celery_broker(),
        check_minio(),
        return_exceptions=True,
    )
    
    # Handle exceptions
    components = []
    for health in [db_health, redis_health, broker_health, minio_health]:
        if isinstance(health, Exception):
            components.append(ComponentHealth(
                name="unknown",
                status="unhealthy",
                message=str(health)[:100],
            ))
        else:
            components.append(health)
    
    # Check Celery (sync operation, run in thread)
    try:
        celery_health = await check_celery()
        components.append(celery_health)
    except Exception as e:
        components.append(ComponentHealth(
            name="celery",
            status="unhealthy",
            message=str(e)[:100],
        ))
    
    # Optional/product surface checks: do not let optional services fail silently.
    for optional_check in [
        check_rag_cache(),
        check_evaluation_service(),
        check_timeline_service(db),
    ]:
        try:
            components.append(await optional_check)
        except Exception as e:
            components.append(ComponentHealth(
                name="optional_component",
                status="unhealthy",
                message=str(e)[:100],
            ))

    # Get provider health
    visible_accounts = []
    try:
        from app.api.v1.cloudcode import _visible_cloudcode_accounts
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager

        cloudcode_manager = get_cloudcode_manager()
        visible_accounts, _, _ = await _visible_cloudcode_accounts(
            cloudcode_manager.list_accounts(), user, db
        )
    except Exception:
        pass
    providers = await get_provider_health_info(visible_accounts)
    
    # Determine overall status
    statuses = [c.status for c in components]
    if "unhealthy" in statuses:
        overall_status = "unhealthy"
    elif "degraded" in statuses:
        overall_status = "degraded"
    else:
        overall_status = "healthy"
    
    return DetailedHealthResponse(
        status=overall_status,
        uptime_seconds=get_uptime(),
        components=components,
        providers=providers,
    )


@router.get("/health/ready", response_model=ReadinessResponse)
async def readiness_probe(db: AsyncSession = Depends(get_db)):
    """
    Kubernetes readiness probe.
    Returns ready=true if all critical components are healthy.
    """
    checks = {}
    
    # Check database
    db_health = await check_database(db)
    checks["database"] = db_health.status == "healthy"
    
    # Check Redis
    redis_health = await check_redis()
    checks["redis_cache"] = redis_health.status == "healthy"

    broker_health = await check_celery_broker()
    checks["celery_broker"] = broker_health.status == "healthy"

    # Product-visible optional checks. Disabled timeline is explicit and allowed;
    # degraded/unhealthy optional features make readiness false so they are not hidden.
    rag_cache_health = await check_rag_cache()
    evaluation_health = await check_evaluation_service()
    timeline_health = await check_timeline_service(db)
    checks["rag_cache"] = rag_cache_health.status == "healthy"
    checks["evaluation_service"] = evaluation_health.status == "healthy"
    checks["timeline_service"] = timeline_health.status in {"healthy", "disabled"}
    
    # All critical and enabled product-surface checks must pass
    ready = all(checks.values())
    
    return ReadinessResponse(ready=ready, checks=checks)


@router.get("/health/live", response_model=LivenessResponse)
async def liveness_probe():
    """
    Kubernetes liveness probe.
    Returns alive=true if the process is running.
    """
    return LivenessResponse(alive=True)


@router.get("/health/providers")
async def provider_health(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get health status of all AI providers.
    
    Returns detailed information about:
    - Cloud Code accounts and quotas
    - DeepSeek, Gemini, Groq availability
    - Request statistics and latency
    - Health monitor status
    """
    # Scope CloudCode health and counters to accounts visible to this user.
    cloudcode_stats = None
    try:
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager
        manager = get_cloudcode_manager()
        from app.api.v1.cloudcode import _visible_cloudcode_accounts
        visible, _, _ = await _visible_cloudcode_accounts(manager.list_accounts(), user, db)
        providers = await get_provider_health_info(visible)
        scoped = manager.get_statistics(accounts=visible)
        cloudcode_stats = {
            "total_accounts": scoped.get("total_accounts", 0),
            "available_accounts": scoped.get("available_accounts", 0),
            "total_requests": scoped.get("total_requests", 0),
            "total_failures": scoped.get("total_failures", 0),
        }
    except Exception:
        providers = await get_provider_health_info([])
    
    # Get health monitor status
    monitor_status = None
    try:
        from app.services.infrastructure.health_monitor import get_health_monitor
        monitor = get_health_monitor()
        monitor_status = monitor.get_status()
    except Exception:
        pass
    
    return {
        "providers": [p.model_dump() for p in providers],
        "cloudcode_details": cloudcode_stats,
        "health_monitor": monitor_status,
        "timestamp": utc_now().isoformat(),
    }


@router.get("/health/monitor/{provider}")
async def provider_health_history(
    provider: str,
    limit: int = 20,
    _user: User = Depends(get_current_user),
):
    """
    Get health check history for a specific provider.
    
    Args:
        provider: Provider name (cloudcode, deepseek, gemini, groq)
        limit: Number of history entries to return
    """
    try:
        from app.services.infrastructure.health_monitor import get_health_monitor
        monitor = get_health_monitor()
        history = monitor.get_history(provider, limit)
        return {
            "provider": provider,
            "history": history,
            "count": len(history),
        }
    except Exception as e:
        return {
            "provider": provider,
            "error": str(e),
            "history": [],
        }
