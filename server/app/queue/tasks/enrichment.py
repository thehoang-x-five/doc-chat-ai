"""
Enrichment task — Async RAG-Anything Knowledge Graph enrichment.

This task was extracted from ocr.py Stage 2 to run as a separate
Celery task on the 'enrichment' queue, enabling parallel execution
with the Index worker.

Flow:
  1. Load structured.json from MinIO (has content_list)
  2. Initialize RAGAnything pipeline
  3. Call rag_pipeline.insert_content_list(content_list)
  4. Update document status → READY_ENRICHED
"""
from uuid import UUID
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from celery import shared_task
from celery.utils.log import get_task_logger
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import sessionmaker, joinedload

logger = get_task_logger(__name__)

# Module-level sync engine cache
_sync_engine = None
_SyncSession = None
_worker_event_loop = None


def _acquire_enrichment_lock(job_id: str):
    """Acquire an execution-scoped Redis lock for an enrichment job."""
    import secrets
    import redis
    from app.core.config import settings

    client = redis.Redis.from_url(
        settings.celery_broker_url or settings.redis_url,
        decode_responses=True,
    )
    token = secrets.token_hex(16)
    key = f"enrichment:execution:{job_id}"
    if not client.set(key, token, nx=True, ex=3900):
        return None
    return client, key, token


def _release_enrichment_lock(lock) -> None:
    if not lock:
        return
    client, key, token = lock
    try:
        client.eval(
            "if redis.call('get', KEYS[1]) == ARGV[1] then "
            "return redis.call('del', KEYS[1]) else return 0 end",
            1,
            key,
            token,
        )
    except Exception as exc:
        logger.warning("[Enrichment] Failed to release execution lock: %s", exc)


def _get_sync_session():
    """Get or create module-level cached sync session factory."""
    global _sync_engine, _SyncSession
    if _SyncSession is None:
        from app.core.config import settings
        db_url = settings.database_url
        if "asyncpg" in db_url:
            db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
        _sync_engine = create_engine(db_url, echo=False, pool_pre_ping=True)
        _SyncSession = sessionmaker(bind=_sync_engine, autocommit=False, autoflush=False)
    return _SyncSession()


def _get_worker_event_loop():
    """Reuse one asyncio loop per Celery worker process for LightRAG shared locks."""
    global _worker_event_loop
    import asyncio

    if _worker_event_loop is None or _worker_event_loop.is_closed():
        _worker_event_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_worker_event_loop)
    return _worker_event_loop


def _materialize_image_assets(
    content_list,
    storage,
    cache_dir: Path,
):
    """Resolve MinIO-backed image items to local files for the vision worker."""
    hydrated = [dict(item) if isinstance(item, dict) else item for item in content_list]
    for item in hydrated:
        if not isinstance(item, dict) or item.get("type") != "image":
            continue
        current_path = str(item.get("img_path") or "").strip()
        if current_path and Path(current_path).is_file():
            continue
        object_key = str(item.get("image_object_key") or "").strip()
        if not object_key:
            continue
        suffix = Path(object_key).suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"}:
            suffix = ".png"
        filename = hashlib.sha256(object_key.encode("utf-8")).hexdigest() + suffix
        destination = cache_dir / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.is_file():
            storage.download_to_file(object_key, destination)
        item["img_path"] = str(destination)
    return hydrated


def _process_enrichment_impl(self, job_id: str, document_version_id: str, config: dict = None):
    """
    Enrich a document using RAG-Anything Knowledge Graph.

    Reads the structured.json and content_list stored by the OCR task,
    then calls RAGAnything.insert_content_list() to build the KG.

    Args:
        job_id: Enrichment Job UUID string
        document_version_id: DocumentVersion UUID string
        config: Optional configuration dict
    """
    from app.core.config import settings
    from app.db.models import (
        DocumentVersion,
        GraphChunkMapping,
        Job,
        JobStatus,
        DocumentStatus,
    )
    from app.storage.object_store import ObjectStore
    import json

    logger.info(f"[Enrichment] Starting job {job_id} for version {document_version_id}")
    config = config or {}
    strict_neo4j = bool(config.get("strict_neo4j", settings.STRICT_NEO4J))
    graph_namespace_backfill = bool(config.get("graph_namespace_backfill"))
    require_graph_success = strict_neo4j or graph_namespace_backfill

    try:
        with _get_sync_session() as session:
            # Mark job RUNNING
            job = session.execute(
                select(Job).where(Job.id == UUID(job_id))
            ).scalar_one_or_none()

            if job and job.status == JobStatus.DONE:
                logger.info("[Enrichment] Job %s is already complete; skipping.", job_id)
                return {"status": "already_completed", "job_id": job_id}
            if job and job.status == JobStatus.CANCELED:
                logger.info("[Enrichment] Job %s was canceled; skipping.", job_id)
                return {"status": "canceled", "job_id": job_id}

            if job:
                job.status = JobStatus.RUNNING
                job.step = "initializing"
                job.progress = 0
                job.error_message = None
                job.started_at = job.started_at or datetime.now(timezone.utc)
                job.finished_at = None
                session.commit()

            # Load document version
            result = session.execute(
                select(DocumentVersion)
                .options(joinedload(DocumentVersion.document))
                .where(DocumentVersion.id == UUID(document_version_id))
            )
            doc_version = result.unique().scalar_one_or_none()

            if not doc_version:
                raise ValueError(f"Document version {document_version_id} not found")

            def update_progress(progress: int, job_step: str, document_step: str) -> None:
                if job:
                    job.step = job_step
                    job.progress = progress
                if doc_version.document:
                    doc_version.document.processing_progress = progress
                    doc_version.document.processing_step = document_step
                session.commit()

            # Check if document was canceled/deleted
            if doc_version.document and doc_version.document.status in [
                "CANCELED", "DELETED"
            ]:
                logger.info(f"Document was {doc_version.document.status}. Aborting enrichment.")
                if job:
                    job.status = JobStatus.DONE
                    job.step = "canceled"
                    job.progress = 100
                    job.finished_at = datetime.now(timezone.utc)
                    session.commit()
                return {"status": "canceled"}

            # Update progress
            update_progress(10, "loading_content", "Graph enrichment: loading content")

            # Load structured.json from MinIO
            storage = ObjectStore()
            json_key = doc_version.structured_json_key
            if not json_key:
                raise ValueError("No structured_json_key — OCR must run first")

            structured_json = json.loads(
                storage.download(json_key).decode("utf-8")
            )

            # Load markdown text for the main text content
            md_key = doc_version.extracted_md_key or doc_version.extracted_text_key
            markdown_text = ""
            if md_key:
                markdown_text = storage.download(md_key).decode("utf-8")

            if not markdown_text.strip():
                logger.info("[Enrichment] No text content to enrich, marking done.")
                if doc_version.document:
                    doc_version.document.processing_progress = 100
                    doc_version.document.processing_step = "Graph enrichment skipped: no text content"
                if job:
                    job.status = JobStatus.DONE
                    job.step = "skipped_no_content"
                    job.progress = 100
                    job.error_message = None
                    job.finished_at = datetime.now(timezone.utc)
                    session.commit()
                return {"status": "skipped", "reason": "no_content"}

            # Reuse canonical content_list from normalize.py (stored in structured.json)
            update_progress(
                20,
                "building_content_list",
                "Graph enrichment: preparing structured content",
            )

            content_list = structured_json.get("content_list")
            if not content_list:
                # Fallback: build content_list manually if normalize.py didn't store it
                logger.warning("[Enrichment] No content_list in structured.json, rebuilding manually")
                content_list = [{"type": "text", "text": markdown_text, "page_idx": 0}]

                for img in structured_json.get("images", []):
                    content_list.append({
                        "type": "image",
                        "img_path": img.get("image_path") or img.get("path"),
                        "image_object_key": img.get("image_object_key") or img.get("object_key"),
                        "image_caption": img.get("caption", ""),
                        "image_footnote": img.get("footnote", ""),
                        "page_idx": img.get("page_idx", 0),
                    })

                for tbl in structured_json.get("tables", []):
                    content_list.append({
                        "type": "table",
                        "img_path": tbl.get("image_path") or tbl.get("path"),
                        "table_caption": tbl.get("caption", ""),
                        "table_body": tbl.get("markdown") or tbl.get("text", ""),
                        "table_footnote": tbl.get("footnote", ""),
                        "page_idx": tbl.get("page_idx", 0),
                    })

                for eq in structured_json.get("equations", []):
                    content_list.append({
                        "type": "equation",
                        "text": eq.get("latex") or eq.get("text", ""),
                        "text_format": eq.get("format", "latex"),
                        "page_idx": eq.get("page_idx", 0),
                    })
            else:
                logger.info(f"[Enrichment] Reusing canonical content_list ({len(content_list)} items)")

            content_list = _materialize_image_assets(
                content_list,
                storage,
                Path(settings.STORAGE_DIR)
                / "extracted_assets"
                / str(doc_version.document.workspace_id)
                / str(doc_version.document_id)
                / f"v{doc_version.version}",
            )

            # Run RAG-Anything enrichment
            enrichment_success = False
            enrichment_error = None
            rag_pipeline = None
            rag_doc_id = None
            rag_status = {}
            graph_backend = "disabled"
            update_progress(30, "enriching", "Graph enrichment: initializing graph pipeline")

            try:
                from app.services.core.rag.factory import initialize_raganything
                from app.services.core.embedding_service import get_embedding_service
                from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager

                loop = _get_worker_event_loop()

                workspace_id_str = (
                    str(doc_version.document.workspace_id)
                    if doc_version.document
                    else None
                )
                if not workspace_id_str:
                    raise ValueError("Document workspace is required for Graph RAG enrichment")

                working_dir = (
                    settings.STORAGE_DIR
                    / "rag_storage"
                    / "workspaces"
                    / workspace_id_str
                )
                ai_manager = get_ai_provider_manager()

                try:
                    embedding_service = get_embedding_service()
                except Exception:
                    embedding_service = None

                rag_pipeline = loop.run_until_complete(
                    initialize_raganything(
                        working_dir=working_dir,
                        parser="auto",
                        parse_method="auto",
                        ai_manager=ai_manager,
                        embedding_service=embedding_service,
                        workspace_id=workspace_id_str,
                    )
                )

                if rag_pipeline and hasattr(rag_pipeline, "insert_content_list"):
                    file_ref = f"{workspace_id_str}/{doc_version.document_id}"

                    update_progress(
                        50,
                        "inserting_knowledge_graph",
                        "Graph enrichment: building knowledge graph",
                    )

                    graph_backend = getattr(
                        rag_pipeline,
                        "_graph_backend",
                        "disabled" if getattr(rag_pipeline, "lightrag", None) is None else "unknown",
                    )
                    if strict_neo4j and graph_backend != "neo4j":
                        raise RuntimeError(
                            f"STRICT_NEO4J requires Neo4j but graph backend resolved to {graph_backend}"
                        )

                    # Reprocessing a version must replace, not duplicate, its KG data.
                    # Clear canonical mappings as they will be rebuilt lazily from
                    # structured LightRAG evidence after the index job is available.
                    session.execute(
                        delete(GraphChunkMapping).where(
                            GraphChunkMapping.workspace_id == doc_version.document.workspace_id,
                            GraphChunkMapping.document_id == doc_version.document_id,
                        )
                    )
                    session.commit()
                    loop.run_until_complete(
                        rag_pipeline._ensure_lightrag_initialized(validate_parser=False)
                    )
                    version_ids = session.execute(
                        select(DocumentVersion.id).where(
                            DocumentVersion.document_id == doc_version.document_id
                        )
                    ).scalars().all()
                    for version_id in version_ids:
                        try:
                            loop.run_until_complete(
                                rag_pipeline.lightrag.adelete_by_doc_id(str(version_id))
                            )
                        except Exception as delete_exc:
                            logger.info(
                                "[Enrichment] No scoped KG data to replace for version %s (%s)",
                                version_id,
                                delete_exc,
                            )

                    enrichment_result = loop.run_until_complete(
                        rag_pipeline.insert_content_list(
                            content_list=content_list,
                            file_path=file_ref,
                            doc_id=str(doc_version.id),
                        )
                    )

                    rag_doc_id = (
                        enrichment_result.document_id
                        if enrichment_result
                        else None
                    )
                    if rag_doc_id and hasattr(rag_pipeline, "get_document_processing_status"):
                        rag_status = loop.run_until_complete(
                            rag_pipeline.get_document_processing_status(rag_doc_id)
                        )

                    if require_graph_success:
                        from app.services.core.rag.status import graph_processing_error

                        processing_error = graph_processing_error(
                            rag_status,
                            document_id=rag_doc_id,
                        )
                        if processing_error:
                            raise RuntimeError(processing_error)

                    # Store the RAGAnything doc_id back into structured.json
                    structured_json["raganything_doc_id"] = rag_doc_id
                    structured_json["graph_backend"] = graph_backend
                    structured_json["graph_workspace"] = workspace_id_str
                    structured_json["graph_namespace_version"] = 1
                    structured_json["raganything_status"] = rag_status
                    storage.upload(
                        json_key,
                        json.dumps(structured_json).encode("utf-8"),
                        content_type="application/json",
                    )

                    logger.info(
                        f"[Enrichment] RAGAnything OK (doc_id={rag_doc_id}, graph_backend={graph_backend})"
                    )
                    enrichment_success = True
                else:
                    if strict_neo4j:
                        raise RuntimeError(
                            "STRICT_NEO4J requires RAGPipeline.insert_content_list but it is unavailable"
                        )
                    logger.warning(
                        "[Enrichment] RAGPipeline missing insert_content_list, "
                        "skipping enrichment"
                    )
            except ImportError as e:
                enrichment_error = (
                    f"STRICT_NEO4J requires RAGAnything/Neo4j but imports failed: {e}"
                    if strict_neo4j
                    else f"RAGAnything not available: {e}"
                )
                logger.warning(f"[Enrichment] RAGAnything not available: {e}")
            except Exception as e:
                enrichment_error = (
                    f"STRICT_NEO4J enrichment failed: {e}"
                    if strict_neo4j
                    else str(e)
                )
                logger.error(
                    f"[Enrichment] RAGAnything enrichment failed: {e}",
                    exc_info=True,
                )
                if require_graph_success and rag_pipeline is not None and rag_doc_id:
                    try:
                        loop.run_until_complete(
                            rag_pipeline.lightrag.adelete_by_doc_id(str(rag_doc_id))
                        )
                    except Exception as cleanup_exc:
                        logger.warning(
                            "[Enrichment] Failed to clean partial Graph data for %s: %s",
                            rag_doc_id,
                            cleanup_exc,
                        )

                    failed_status = dict(rag_status or {})
                    failed_status.setdefault("exists", False)
                    failed_status.setdefault("fully_processed", False)
                    failed_status.setdefault("status", "failed")
                    failed_status.setdefault("error", enrichment_error)
                    structured_json["raganything_doc_id"] = rag_doc_id
                    structured_json["graph_backend"] = graph_backend
                    structured_json["graph_workspace"] = workspace_id_str
                    structured_json["graph_namespace_version"] = 1
                    structured_json["raganything_status"] = failed_status
                    storage.upload(
                        json_key,
                        json.dumps(structured_json).encode("utf-8"),
                        content_type="application/json",
                    )
                # The document remains searchable through Vector and BM25;
                # the Graph job itself is retried and never reported as successful.
            finally:
                if rag_pipeline is not None:
                    try:
                        _get_worker_event_loop().run_until_complete(
                            rag_pipeline.finalize_storages()
                        )
                    except Exception as finalize_exc:
                        logger.warning(
                            "[Enrichment] Storage finalization failed: %s",
                            finalize_exc,
                        )

            # Only upgrade to READY_ENRICHED if enrichment actually succeeded
            if enrichment_success and doc_version.document:
                doc_version.document.status = DocumentStatus.READY_ENRICHED
                doc_version.document.processing_progress = 100
                doc_version.document.processing_step = "Enrichment complete"
            elif doc_version.document:
                if strict_neo4j:
                    enrichment_error = enrichment_error or "STRICT_NEO4J enrichment failed"
                # Leave at READY_BASIC — still searchable via Vector+BM25
                logger.info(
                    "[Enrichment] Enrichment did not succeed, "
                    "document stays at READY_BASIC"
                )
                doc_version.document.status = DocumentStatus.READY_BASIC
                doc_version.document.processing_progress = 100
                doc_version.document.processing_step = (
                    enrichment_error[:500]
                    if strict_neo4j and enrichment_error
                    else "Enrichment skipped/failed"
                )
            session.commit()

            # Mark job done
            if job:
                job.status = JobStatus.ERROR if enrichment_error else JobStatus.DONE
                job.step = "enrichment_failed" if enrichment_error else "completed"
                job.progress = 100
                job.error_message = enrichment_error
                job.finished_at = datetime.now(timezone.utc)
                session.commit()

            if enrichment_error:
                raise RuntimeError(enrichment_error)

            logger.info(f"[Enrichment] Job {job_id} completed successfully")
            return {"status": "success", "job_id": job_id}

    except Exception as e:
        logger.error(f"[Enrichment] Job {job_id} failed: {e}", exc_info=True)
        current_retries = getattr(getattr(self, "request", None), "retries", 0)
        max_retries = getattr(self, "max_retries", 0)
        will_retry = current_retries < max_retries

        try:
            with _get_sync_session() as session:
                job = session.execute(
                    select(Job).where(Job.id == UUID(job_id))
                ).scalar_one_or_none()
                if job:
                    job.status = (
                        JobStatus.RETRYING if will_retry else JobStatus.ERROR
                    )
                    job.step = "retrying_enrichment" if will_retry else "enrichment_failed"
                    job.error_message = str(e)
                    job.finished_at = None if will_retry else datetime.now(timezone.utc)
                dv = session.execute(
                    select(DocumentVersion)
                    .options(joinedload(DocumentVersion.document))
                    .where(DocumentVersion.id == UUID(document_version_id))
                ).unique().scalar_one_or_none()
                if dv and dv.document and strict_neo4j:
                    # Vector/BM25 indexing is already complete at this point.
                    # Graph enrichment is additive, so a provider outage must
                    # not make an otherwise searchable upload look corrupted.
                    dv.document.status = DocumentStatus.READY_BASIC
                    dv.document.processing_progress = 5 if will_retry else 100
                    dv.document.processing_step = (
                        f"Graph enrichment retrying ({current_retries + 1}/{max_retries})"
                        if will_retry
                        else f"Basic index ready; graph enrichment failed: {str(e)[:120]}"
                    )
                session.commit()
        except Exception:
            pass

        if will_retry:
            raise self.retry(exc=e)
        raise


@shared_task(
    bind=True,
    name="app.queue.tasks.enrichment.process_enrichment",
    queue="enrichment",
    max_retries=2,
    default_retry_delay=120,
)
def process_enrichment(self, job_id: str, document_version_id: str, config: dict = None):
    try:
        execution_lock = _acquire_enrichment_lock(job_id)
    except Exception as exc:
        # The database terminal-state guard still protects completed jobs when
        # Redis is briefly unavailable.
        logger.warning("[Enrichment] Execution lock unavailable: %s", exc)
        execution_lock = (None, None, None)

    if execution_lock is None:
        logger.info("[Enrichment] Job %s is already running; skipping duplicate delivery.", job_id)
        return {"status": "already_running", "job_id": job_id}

    try:
        return _process_enrichment_impl(self, job_id, document_version_id, config)
    finally:
        if execution_lock[0] is not None:
            _release_enrichment_lock(execution_lock)


@shared_task(
    bind=True,
    name="app.queue.tasks.enrichment.delete_document_graph",
    queue="enrichment",
    max_retries=2,
    default_retry_delay=60,
)
def delete_document_graph(self, workspace_id: str, document_version_ids: list[str]):
    """Delete every document version from its isolated Graph RAG index."""
    from app.core.config import settings
    from app.services.core.embedding_service import get_embedding_service
    from app.services.core.rag.factory import initialize_raganything
    from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager

    loop = _get_worker_event_loop()
    pipeline = None
    try:
        workspace_uuid = str(UUID(workspace_id))
        pipeline = loop.run_until_complete(
            initialize_raganything(
                working_dir=(
                    settings.STORAGE_DIR
                    / "rag_storage"
                    / "workspaces"
                    / workspace_uuid
                ),
                parser="auto",
                parse_method="auto",
                ai_manager=get_ai_provider_manager(),
                embedding_service=get_embedding_service(),
                workspace_id=workspace_uuid,
            )
        )
        loop.run_until_complete(
            pipeline._ensure_lightrag_initialized(validate_parser=False)
        )
        deleted = 0
        for version_id in document_version_ids:
            try:
                loop.run_until_complete(
                    pipeline.lightrag.adelete_by_doc_id(str(UUID(version_id)))
                )
                deleted += 1
            except Exception as exc:
                logger.info(
                    "[Graph cleanup] Version %s had no graph data (%s)",
                    version_id,
                    exc,
                )
        return {"status": "success", "deleted_versions": deleted}
    except Exception as exc:
        logger.exception("[Graph cleanup] Failed for workspace %s", workspace_id)
        raise self.retry(exc=exc)
    finally:
        if pipeline is not None:
            try:
                loop.run_until_complete(pipeline.finalize_storages())
            except Exception as exc:
                logger.warning("[Graph cleanup] Storage finalization failed: %s", exc)
