"""Celery worker entrypoint for durable study transformations."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timezone
from uuid import UUID

from celery import shared_task
from celery.utils.log import get_task_logger
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.models import StudyArtifact, User
from app.services.study.study_artifact_export_service import StudyArtifactExportService
from app.services.study.study_ai_scope import study_user_ai_scope
from app.services.study.study_transformation_service import StudyTransformationService
from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager

logger = get_task_logger(__name__)


def _task_session_factory():
    database_url = settings.database_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(
        database_url,
        echo=settings.debug,
        pool_pre_ping=True,
        poolclass=NullPool,
    )
    return engine, async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )


@shared_task(
    bind=True,
    name="app.queue.tasks.study.process_study_transformation",
    acks_late=True,
    reject_on_worker_lost=True,
)
def process_study_transformation(self, run_id: str) -> dict:
    return asyncio.run(_process_study_transformation(UUID(run_id), self.request.id))


async def _process_study_transformation(run_id: UUID, celery_task_id: str | None) -> dict:
    # asyncio.run() creates a new loop for every Celery job. Keep asyncpg
    # connections local to that loop instead of reusing the global pool.
    database_url = settings.database_url.replace("postgresql://", "postgresql+asyncpg://")
    task_engine = create_async_engine(
        database_url,
        echo=settings.debug,
        pool_pre_ping=True,
        poolclass=NullPool,
    )
    task_session = async_sessionmaker(
        bind=task_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    lock_connection = await task_engine.connect()
    lock_key = int.from_bytes(
        hashlib.sha256(f"study-run:{run_id}".encode()).digest()[:8],
        byteorder="big",
        signed=True,
    )
    try:
        acquired = bool(await lock_connection.scalar(
            text("SELECT pg_try_advisory_lock(:lock_key)"),
            {"lock_key": lock_key},
        ))
    except Exception:
        await lock_connection.close()
        await task_engine.dispose()
        raise
    if not acquired:
        await lock_connection.close()
        await task_engine.dispose()
        return {"status": "already_running", "run_id": str(run_id)}

    try:
        async with task_session() as db:
            service = StudyTransformationService(db)
            run = await service._get_any_run(run_id)
            if not run:
                raise ValueError("Transformation run not found")
            if run.status in service.TERMINAL_STATUSES:
                return {"status": str(run.status).lower(), "run_id": str(run_id)}
            if celery_task_id and run.celery_task_id != celery_task_id:
                run.celery_task_id = celery_task_id
                await db.commit()

            user_result = await db.execute(select(User).where(User.id == run.created_by))
            user = user_result.scalar_one_or_none()
            if not user or not user.is_active:
                error = ValueError("Transformation owner is unavailable")
                await service.mark_failed(run_id, error)
                raise error

            try:
                async with study_user_ai_scope(db, user):
                    result = await service.execute(run_id)
                return {"status": "completed", "run_id": str(run_id), "result": result}
            except Exception as exc:
                logger.exception("Transformation run %s failed", run_id)
                await service.mark_failed(run_id, exc)
                raise
    finally:
        try:
            await lock_connection.execute(
                text("SELECT pg_advisory_unlock(:lock_key)"),
                {"lock_key": lock_key},
            )
        finally:
            await lock_connection.close()
        try:
            # Prefork tasks run in a new asyncio loop; do not retain HTTP pools
            # owned by this loop for the next Celery job.
            await get_cloudcode_manager().close()
        except Exception as exc:
            logger.warning("Study provider cleanup failed: %s", type(exc).__name__)
        finally:
            await task_engine.dispose()


EXPORT_QUEUE_LEASE_SECONDS = 5 * 60
EXPORT_RENDER_LEASE_SECONDS = 30 * 60


def _export_lock_key(artifact_id: UUID) -> int:
    return int.from_bytes(
        hashlib.sha256(f"study-export:{artifact_id}".encode()).digest()[:8],
        byteorder="big",
        signed=True,
    )


@shared_task(
    bind=True,
    name="app.queue.tasks.study.render_study_artifact_export",
    acks_late=True,
    reject_on_worker_lost=True,
    max_retries=2,
)
def render_study_artifact_export(self, artifact_id: str, user_id: str) -> dict:
    will_retry = self.request.retries < self.max_retries
    try:
        return asyncio.run(
            _render_study_artifact_export(
                UUID(artifact_id),
                UUID(user_id),
                self.request.id,
                will_retry=will_retry,
                retry_count=self.request.retries,
            )
        )
    except Exception as exc:
        if will_retry and not isinstance(exc, ValueError):
            raise self.retry(exc=exc, countdown=15 * (self.request.retries + 1))
        raise


async def _render_study_artifact_export(
    artifact_id: UUID,
    user_id: UUID,
    celery_task_id: str | None,
    *,
    will_retry: bool = False,
    retry_count: int = 0,
) -> dict:
    engine, session_factory = _task_session_factory()
    extension = "md"
    lock_connection = None
    acquired = False
    claimed = False
    try:
        lock_connection = await engine.connect()
        acquired = bool(await lock_connection.scalar(
            text("SELECT pg_try_advisory_lock(:lock_key)"),
            {"lock_key": _export_lock_key(artifact_id)},
        ))
        if not acquired:
            return {"status": "already_running", "artifact_id": str(artifact_id)}

        async with session_factory() as db:
            result = await db.execute(
                select(StudyArtifact).where(
                    StudyArtifact.id == artifact_id,
                    StudyArtifact.created_by == user_id,
                ).with_for_update()
            )
            artifact = result.scalar_one_or_none()
            if not artifact:
                raise ValueError("Study artifact not found")
            extension = "mp3" if artifact.artifact_type == "audio_script" else "mp4"

            meta = dict(artifact.meta_json or {})
            jobs = dict(meta.get("export_jobs") or {})
            job = dict(jobs.get(extension) or {})
            if not job or (job.get("task_id") and job["task_id"] != celery_task_id):
                return {"status": "superseded", "artifact_id": str(artifact_id)}
            if job.get("status") not in {"queued", "processing"}:
                return {"status": job.get("status"), "artifact_id": str(artifact_id)}
            jobs[extension] = {
                **job,
                "status": "processing",
                "progress": 10,
                "stage": "rendering_media",
                "task_id": celery_task_id,
                "error": None,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            meta["export_jobs"] = jobs
            artifact.meta_json = meta
            await db.commit()
            claimed = True

            service = StudyArtifactExportService()
            rendered = await service.render(artifact)
            key = service.cache_key(artifact, rendered.extension)
            await db.refresh(artifact, with_for_update=True)
            meta = dict(artifact.meta_json or {})
            jobs = dict(meta.get("export_jobs") or {})
            if dict(jobs.get(extension) or {}).get("task_id") != celery_task_id:
                return {"status": "superseded", "artifact_id": str(artifact_id)}
            await asyncio.to_thread(service.store.upload, key, rendered.data, rendered.media_type)
            assets = dict(meta.get("export_assets") or {})
            assets[rendered.extension] = {
                "key": key,
                "content_type": rendered.media_type,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "policy_version": getattr(rendered, "policy_version", None),
            }
            jobs = dict(meta.get("export_jobs") or {})
            jobs[rendered.extension] = {
                **dict(jobs.get(rendered.extension) or {}),
                "status": "completed",
                "progress": 100,
                "stage": "completed",
                "error": None,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            meta["export_assets"] = assets
            meta["export_jobs"] = jobs
            artifact.meta_json = meta
            await db.commit()
            return {"status": "completed", "artifact_id": str(artifact_id), "extension": rendered.extension}
    except Exception as exc:
        logger.exception("Study artifact export %s failed", artifact_id)
        if not claimed:
            raise
        will_retry = will_retry and not isinstance(exc, ValueError)
        async with session_factory() as db:
            result = await db.execute(
                select(StudyArtifact).where(
                    StudyArtifact.id == artifact_id,
                    StudyArtifact.created_by == user_id,
                ).with_for_update()
            )
            artifact = result.scalar_one_or_none()
            if artifact:
                meta = dict(artifact.meta_json or {})
                jobs = dict(meta.get("export_jobs") or {})
                if dict(jobs.get(extension) or {}).get("task_id") != celery_task_id:
                    raise
                jobs[extension] = {
                    **dict(jobs.get(extension) or {}),
                    "status": "queued" if will_retry else "failed",
                    "progress": 5 if will_retry else 0,
                    "stage": "retrying" if will_retry else "failed",
                    "retry_count": retry_count + 1 if will_retry else retry_count,
                    "error": None if will_retry else str(exc)[:500] if isinstance(exc, ValueError) else "Media export failed after retries.",
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
                meta["export_jobs"] = jobs
                artifact.meta_json = meta
                await db.commit()
        raise
    finally:
        try:
            if lock_connection is not None:
                try:
                    if acquired:
                        await lock_connection.execute(
                            text("SELECT pg_advisory_unlock(:lock_key)"),
                            {"lock_key": _export_lock_key(artifact_id)},
                        )
                finally:
                    await lock_connection.close()
        finally:
            await engine.dispose()
