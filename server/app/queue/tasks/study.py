"""Celery worker entrypoint for durable study transformations."""

from __future__ import annotations

import asyncio
from uuid import UUID

from celery import shared_task
from celery.utils.log import get_task_logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.models import User
from app.services.study.study_ai_scope import study_user_ai_scope
from app.services.study.study_transformation_service import StudyTransformationService

logger = get_task_logger(__name__)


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

    try:
        async with task_session() as db:
            service = StudyTransformationService(db)
            run = await service._get_any_run(run_id)
            if not run:
                raise ValueError("Transformation run not found")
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
        await task_engine.dispose()
