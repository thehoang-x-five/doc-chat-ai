"""Queue idempotent native multimodal indexing for published document versions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from uuid import UUID

SERVER_ROOT = Path(__file__).resolve().parents[1]
if str(SERVER_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVER_ROOT))

from sqlalchemy import create_engine, func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.db.models import (  # noqa: E402
    Chunk,
    Document,
    DocumentIndexCapability,
    DocumentStatus,
    DocumentVersion,
    Job,
    JobStatus,
    JobType,
)
from app.services.core.embedding_service import get_embedding_service  # noqa: E402


REQUIRED_CAPABILITIES = {"text", "visual", "table", "temporal", "graph"}


def _sync_url() -> str:
    return settings.database_url.replace(
        "postgresql+asyncpg://", "postgresql://"
    )


def _candidate_versions(
    session: Session,
    limit: int | None,
    document_id: UUID | None = None,
) -> list[DocumentVersion]:
    latest_version = (
        select(func.max(DocumentVersion.version))
        .where(DocumentVersion.document_id == Document.id)
        .correlate(Document)
        .scalar_subquery()
    )
    statement = (
        select(DocumentVersion)
        .join(Document, Document.id == DocumentVersion.document_id)
        .where(
            Document.status.in_(
                (
                    DocumentStatus.READY,
                    DocumentStatus.READY_BASIC,
                    DocumentStatus.READY_ENRICHED,
                )
            ),
            DocumentVersion.version == latest_version,
            select(func.count(Chunk.id))
            .where(Chunk.document_version_id == DocumentVersion.id)
            .correlate(DocumentVersion)
            .scalar_subquery()
            > 0,
        )
        .order_by(DocumentVersion.created_at)
    )
    if document_id is not None:
        statement = statement.where(Document.id == document_id)
    if limit:
        statement = statement.limit(limit)
    return list(session.execute(statement).scalars())


def _repair_stuck_backfill_documents(session: Session) -> int:
    """Repair documents left in INDEXING by the pre-fix maintenance path."""
    candidates = list(
        session.execute(
            select(Document)
            .join(DocumentVersion, DocumentVersion.document_id == Document.id)
            .join(Job, Job.document_version_id == DocumentVersion.id)
            .where(
                Document.status == DocumentStatus.INDEXING,
                Job.type == JobType.INDEX,
                Job.status == JobStatus.DONE,
                Job.config_json["multimodal_backfill"].as_boolean().is_(True),
                select(func.count(Chunk.id))
                .where(Chunk.document_version_id == DocumentVersion.id)
                .correlate(DocumentVersion)
                .scalar_subquery()
                > 0,
            )
            .distinct()
        ).scalars()
    )
    repaired = 0
    for document in candidates:
        active_pipeline_job = session.execute(
            select(Job.id)
            .join(DocumentVersion, Job.document_version_id == DocumentVersion.id)
            .where(
                DocumentVersion.document_id == document.id,
                Job.type.in_((JobType.OCR, JobType.ENRICHMENT)),
                Job.status.in_(
                    (JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING)
                ),
            )
            .limit(1)
        ).scalar_one_or_none()
        if active_pipeline_job is not None:
            continue
        document.status = DocumentStatus.READY_BASIC
        document.processing_progress = 100
        document.processing_step = "Basic and multimodal indexes ready"
        repaired += 1
    return repaired


def queue_backfill(
    *,
    dry_run: bool = False,
    limit: int | None = None,
    force: bool = False,
    document_id: UUID | None = None,
) -> dict:
    engine = create_engine(_sync_url(), pool_pre_ping=True)
    expected_models = {
        "visual": settings.MULTIMODAL_VISUAL_MODEL,
        "table": get_embedding_service().get_model_info().name,
    }
    queued: list[tuple[str, str]] = []
    skipped = 0
    repaired = 0
    with Session(engine) as session:
        if not dry_run:
            repaired = _repair_stuck_backfill_documents(session)
        for version in _candidate_versions(session, limit, document_id):
            capability_rows = list(
                session.execute(
                    select(DocumentIndexCapability).where(
                        DocumentIndexCapability.document_version_id == version.id
                    )
                ).scalars()
            )
            existing = {row.capability for row in capability_rows}
            by_capability = {row.capability: row for row in capability_rows}
            channels_ready = all(
                by_capability.get(capability) is not None
                and by_capability[capability].status in {"ready", "not_applicable"}
                for capability in ("text", "visual", "table", "temporal")
            )
            models_current = all(
                by_capability.get(capability) is not None
                and by_capability[capability].model_name == model_name
                for capability, model_name in expected_models.items()
                if by_capability.get(capability) is not None
                and by_capability[capability].status != "not_applicable"
            )
            if not force and (
                REQUIRED_CAPABILITIES.issubset(existing)
                and channels_ready
                and models_current
            ):
                skipped += 1
                continue
            active_job = session.execute(
                select(Job.id).where(
                    Job.document_version_id == version.id,
                    Job.type == JobType.INDEX,
                    Job.status.in_(
                        (JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING)
                    ),
                ).limit(1)
            ).scalar_one_or_none()
            if active_job is not None:
                skipped += 1
                continue
            if dry_run:
                queued.append(("dry-run", str(version.id)))
                continue
            job = Job(
                workspace_id=version.document.workspace_id,
                created_by=version.document.created_by,
                document_version_id=version.id,
                type=JobType.INDEX,
                status=JobStatus.QUEUED,
                progress=0,
                step="multimodal_backfill_queued",
                config_json={"multimodal_backfill": True},
            )
            session.add(job)
            session.flush()
            queued.append((str(job.id), str(version.id)))
        if not dry_run:
            session.commit()

    if not dry_run:
        from app.queue.tasks.index import process_index

        for job_id, version_id in queued:
            process_index.apply_async(
                args=(job_id, version_id, {"multimodal_backfill": True}),
                queue="index",
            )
    engine.dispose()
    return {
        "queued": len(queued),
        "skipped": skipped,
        "repaired": repaired,
        "dry_run": dry_run,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--document", type=UUID)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    print(
        queue_backfill(
            dry_run=args.dry_run,
            limit=args.limit,
            force=args.force,
            document_id=args.document,
        )
    )


if __name__ == "__main__":
    main()
