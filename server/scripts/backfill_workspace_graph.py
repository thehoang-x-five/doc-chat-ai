"""Queue workspace-scoped Graph RAG enrichment for existing document versions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, select
from sqlalchemy.orm import joinedload, sessionmaker

from app.core.config import settings
from app.db.models import Document, DocumentStatus, DocumentVersion, Job, JobStatus, JobType
from app.queue.tasks.enrichment import process_enrichment
from app.services.core.rag.status import has_completed_workspace_graph
from app.storage.object_store import ObjectStore


def _sync_database_url() -> str:
    url = settings.database_url
    return url.replace("postgresql+asyncpg://", "postgresql://")


def enqueue_backfill(
    workspace_id: UUID | None,
    document_id: UUID | None,
    limit: int | None,
    dry_run: bool,
    force: bool = False,
) -> int:
    engine = create_engine(_sync_database_url(), pool_pre_ping=True)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    queued = 0
    pending_dispatch: list[tuple[str, str, dict]] = []
    storage = ObjectStore()

    with session_factory() as session:
        stmt = (
            select(DocumentVersion)
            .join(Document, Document.id == DocumentVersion.document_id)
            .options(joinedload(DocumentVersion.document))
            .where(
                Document.status.in_([
                    DocumentStatus.READY_BASIC,
                    DocumentStatus.READY_ENRICHED,
                ]),
                DocumentVersion.structured_json_key.is_not(None),
            )
            .order_by(DocumentVersion.document_id, DocumentVersion.version.desc())
        )
        if workspace_id is not None:
            stmt = stmt.where(Document.workspace_id == workspace_id)
        if document_id is not None:
            stmt = stmt.where(Document.id == document_id)

        versions = session.execute(stmt).unique().scalars().all()
        latest_versions: list[DocumentVersion] = []
        seen_documents: set[UUID] = set()
        for version in versions:
            if version.document_id in seen_documents:
                continue
            seen_documents.add(version.document_id)
            latest_versions.append(version)

        for version in latest_versions:
            if limit is not None and queued >= limit:
                break
            if not force:
                try:
                    structured = json.loads(
                        storage.download(version.structured_json_key).decode("utf-8")
                    )
                    if has_completed_workspace_graph(
                        structured,
                        str(version.document.workspace_id),
                    ):
                        continue
                except Exception as exc:
                    print(
                        f"warning: could not inspect graph marker for "
                        f"version={version.id}: {exc}"
                    )

            active_job = session.execute(
                select(Job.id).where(
                    Job.document_version_id == version.id,
                    Job.type == JobType.ENRICHMENT,
                    Job.status.in_([JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING]),
                )
            ).scalar_one_or_none()
            if active_job is not None:
                continue

            if dry_run:
                print(
                    f"would enqueue workspace={version.document.workspace_id} "
                    f"document={version.document_id} version={version.id}"
                )
                queued += 1
                continue

            job = Job(
                workspace_id=version.document.workspace_id,
                created_by=version.document.created_by,
                document_version_id=version.id,
                type=JobType.ENRICHMENT,
                status=JobStatus.QUEUED,
                config_json={
                    "strict_neo4j": False,
                    "graph_namespace_backfill": True,
                },
            )
            session.add(job)
            session.flush()
            pending_dispatch.append(
                (str(job.id), str(version.id), dict(job.config_json or {}))
            )
            queued += 1

        if dry_run:
            session.rollback()
        else:
            session.commit()

    if not dry_run:
        dispatch_errors: list[tuple[str, str]] = []
        for job_id, version_id, config in pending_dispatch:
            try:
                process_enrichment.delay(job_id, version_id, config)
            except Exception as exc:
                dispatch_errors.append((job_id, str(exc)))

        if dispatch_errors:
            with session_factory() as session:
                for job_id, error in dispatch_errors:
                    job = session.get(Job, UUID(job_id))
                    if job is not None:
                        job.status = JobStatus.ERROR
                        job.step = "dispatch_failed"
                        job.error_message = error[:1000]
                session.commit()

    engine.dispose()
    return queued


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=UUID)
    parser.add_argument("--document", type=UUID)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--enqueue", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    count = enqueue_backfill(
        workspace_id=args.workspace,
        document_id=args.document,
        limit=args.limit,
        dry_run=not args.enqueue,
        force=args.force,
    )
    action = "queued" if args.enqueue else "matched"
    print(f"Graph workspace backfill {action}: {count}")


if __name__ == "__main__":
    main()
