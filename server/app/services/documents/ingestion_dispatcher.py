"""Durable at-least-once dispatcher for committed document jobs."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Job, JobStatus, JobType


class IngestionJobDispatcher:
    """Re-publish committed jobs that were lost between commit and Celery send."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _task_for(job_type: str):
        if job_type == JobType.OCR:
            from app.queue.tasks.ocr import process_ocr

            return process_ocr
        if job_type == JobType.INDEX:
            from app.queue.tasks.index import process_index

            return process_index
        if job_type == JobType.ENRICHMENT:
            from app.queue.tasks.enrichment import process_enrichment

            return process_enrichment
        return None

    async def dispatch_pending(self, *, limit: int = 25) -> int:
        now = datetime.now(timezone.utc)
        stale_before = now - timedelta(
            seconds=settings.INGESTION_DISPATCH_STALE_SECONDS
        )
        rows = list(
            (
                await self.session.execute(
                    select(Job)
                    .where(
                        Job.type.in_([JobType.OCR, JobType.INDEX, JobType.ENRICHMENT]),
                        Job.status == JobStatus.QUEUED,
                        or_(
                            Job.celery_task_id.is_(None),
                            Job.updated_at.is_(None),
                            Job.updated_at < stale_before,
                        ),
                    )
                    .order_by(Job.created_at)
                    .with_for_update(skip_locked=True)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )

        dispatched = 0
        for job in rows:
            task = self._task_for(job.type)
            if task is None:
                continue
            if job.document_version_id is None:
                metadata = dict(job.runtime_metadata_json or {})
                metadata.update(
                    {
                        "terminal_reason": "missing_document_version",
                        "terminalized_at": now.isoformat(),
                    }
                )
                job.runtime_metadata_json = metadata
                job.status = JobStatus.ERROR
                job.step = "invalid_payload"
                job.error_message = "Document version is missing; this ingestion job cannot be replayed."
                job.finished_at = now
                job.updated_at = now
                continue
            metadata = dict(job.runtime_metadata_json or {})
            dispatch_attempt = int(metadata.get("dispatch_attempt", 0)) + 1
            task_id = f"ingestion-{job.id}-{dispatch_attempt}"
            try:
                result = task.apply_async(
                    args=[
                        str(job.id),
                        str(job.document_version_id),
                        dict(job.config_json or {}),
                    ],
                    task_id=task_id,
                )
            except Exception as exc:
                metadata.update({
                    "dispatch_attempt": dispatch_attempt,
                    "last_dispatch_error": str(exc)[:1000],
                    "last_dispatch_error_at": now.isoformat(),
                })
                job.runtime_metadata_json = metadata
                job.step = "dispatch_pending"
                job.updated_at = now
                continue
            metadata.update(
                {
                    "dispatch_attempt": dispatch_attempt,
                    "last_dispatched_at": now.isoformat(),
                    "last_dispatch_error": None,
                }
            )
            job.runtime_metadata_json = metadata
            job.celery_task_id = result.id
            job.step = "dispatched"
            job.updated_at = now
            dispatched += 1

        await self.session.commit()
        return dispatched
