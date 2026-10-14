"""
Indexing task for RAG pipeline.
"""
import hashlib
from uuid import UUID
from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)


# Module-level engine cache to avoid creating a new engine per task call
_sync_engine = None


def _index_lock_key(document_version_id: str) -> int:
    digest = hashlib.sha256(document_version_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") & 0x7FFFFFFFFFFFFFFF


def _document_version_for_update_stmt(document_version_id: UUID):
    """Lock only the version row while eagerly loading its optional parent."""
    from sqlalchemy import select
    from sqlalchemy.orm import joinedload

    from app.db.models import DocumentVersion

    return (
        select(DocumentVersion)
        .options(joinedload(DocumentVersion.document))
        .where(DocumentVersion.id == document_version_id)
        .with_for_update(of=DocumentVersion)
    )


def _make_sync_session():
    """Create a synchronous SQLAlchemy session factory, reusing the engine."""
    global _sync_engine
    from sqlalchemy.orm import sessionmaker
    
    if _sync_engine is None:
        from app.core.config import settings
        from sqlalchemy import create_engine
        
        db_url = settings.database_url
        if "asyncpg" in db_url:
            db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
        _sync_engine = create_engine(db_url, echo=False, pool_pre_ping=True)
    
    return sessionmaker(bind=_sync_engine, autocommit=False, autoflush=False)


@shared_task(
    bind=True,
    name="app.queue.tasks.index.process_index",
    queue="index",
    max_retries=3,
    default_retry_delay=60,
)
def process_index(self, job_id: str, document_version_id: str, config: dict = None):
    """
    Index a document version for RAG.
    
    Args:
        job_id: Job UUID string
        document_version_id: DocumentVersion UUID string
        config: Optional configuration dict
    """
    from app.core.config import settings
    from app.services.analytics.job_service import JobService
    from app.services.documents.chunking_service import ChunkingService
    from app.services.core.embedding_service import get_embedding_service
    from app.db.models import Chunk, Document, DocumentVersion
    from app.storage.object_store import ObjectStore
    from sqlalchemy import func, select, update
    from sqlalchemy.orm import joinedload
    import json
    
    SyncSession = _make_sync_session()
    lock_connection = None
    
    logger.info(f"Starting INDEX job {job_id} for document version {document_version_id}")
    config = config or {}
    
    try:
        if _sync_engine.dialect.name == "postgresql":
            from sqlalchemy import text

            lock_connection = _sync_engine.connect()
            lock_connection.execute(
                text("SELECT pg_advisory_lock(:lock_key)"),
                {"lock_key": _index_lock_key(document_version_id)},
            )
        with SyncSession() as session:
            job_service = JobService(session)
            
            # Update job status to RUNNING
            job_service.update_status_sync(
                UUID(job_id),
                status="RUNNING",
                step="initializing",
                progress=0
            )
            session.commit()
            
            # Get document version WITH its parent document (needed to set READY)
            result = session.execute(
                _document_version_for_update_stmt(UUID(document_version_id))
            )
            doc_version = result.unique().scalar_one_or_none()
            
            if not doc_version:
                raise ValueError(f"Document version {document_version_id} not found")

            # A published version is immutable. Celery redelivery after a worker
            # crash must not delete/recreate chunks because Citation rows point
            # at their stable IDs with ON DELETE CASCADE.
            existing_chunk_count = session.scalar(
                select(func.count(Chunk.id)).where(
                    Chunk.document_version_id == doc_version.id
                )
            ) or 0
            if existing_chunk_count:
                multimodal_stats = {}
                graph_completed = False
                if settings.ENABLE_NATIVE_MULTIMODAL_RAG:
                    from app.services.documents.multimodal_index_service import (
                        ensure_index_capability,
                        index_multimodal_assets,
                        set_index_capability,
                    )
                    from app.services.core.rag.status import (
                        has_completed_workspace_graph,
                    )

                    storage = ObjectStore()
                    structured_json = {}
                    if doc_version.structured_json_key:
                        try:
                            structured_json = json.loads(
                                storage.download(doc_version.structured_json_key).decode("utf-8")
                            )
                        except Exception as exc:
                            logger.warning(
                                "Could not load canonical blocks for multimodal backfill %s: %s",
                                document_version_id,
                                exc,
                            )
                    published_chunks = list(
                        session.execute(
                            select(Chunk)
                            .where(Chunk.document_version_id == doc_version.id)
                            .order_by(Chunk.chunk_index)
                        ).scalars()
                    )
                    multimodal_stats = index_multimodal_assets(
                        session,
                        document_version_id=doc_version.id,
                        content_list=structured_json.get("content_list") or [],
                        chunks=published_chunks,
                        storage=storage,
                    )
                    if has_completed_workspace_graph(
                        structured_json,
                        str(doc_version.document.workspace_id),
                    ):
                        graph_completed = True
                        set_index_capability(
                            session,
                            doc_version.id,
                            "graph",
                            "ready",
                            details={"reconciled_from": "structured_graph_marker"},
                        )
                    else:
                        ensure_index_capability(
                            session,
                            doc_version.id,
                            "graph",
                            "pending"
                            if settings.ENABLE_RAGANYTHING_PARSING
                            else "not_applicable",
                        )
                if (
                    config.get("multimodal_backfill")
                    and doc_version.document
                ):
                    # This maintenance job never dispatches Graph enrichment.
                    # Existing chunks are already a complete searchable basic index,
                    # so do not leave the document waiting in INDEXING forever.
                    next_status = "READY_ENRICHED" if graph_completed else "READY_BASIC"
                    next_progress = 100
                    next_step = (
                        f"Reused {existing_chunk_count} chunks; multimodal backfill complete"
                    )
                elif doc_version.document:
                    prior_index_exists = bool(
                        session.execute(
                            select(Chunk.id)
                            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
                            .where(
                                DocumentVersion.document_id == doc_version.document_id,
                                DocumentVersion.id != doc_version.id,
                            )
                            .limit(1)
                        ).scalar_one_or_none()
                    )
                    strict_enrichment_pending = (
                        settings.STRICT_NEO4J
                        and settings.ENABLE_RAGANYTHING_PARSING
                        and not graph_completed
                        and bool(
                            doc_version.extracted_md_key
                            or doc_version.extracted_text_key
                        )
                    )
                    if graph_completed:
                        next_status = "READY_ENRICHED"
                        next_progress = 100
                        next_step = (
                            f"Reused {existing_chunk_count} chunks; graph enrichment already complete"
                        )
                    elif strict_enrichment_pending and not prior_index_exists:
                        next_status = "INDEXING"
                        next_progress = 95
                        next_step = (
                            f"Reused {existing_chunk_count} chunks; waiting for strict Neo4j enrichment"
                        )
                    else:
                        next_status = "READY_BASIC"
                        next_progress = 100
                        next_step = f"Reused {existing_chunk_count} immutable chunks"
                if doc_version.document:
                    status_guard = ["CANCELED", "DELETED"]
                    if not graph_completed:
                        status_guard.append("READY_ENRICHED")
                    session.execute(
                        update(Document)
                        .where(
                            Document.id == doc_version.document_id,
                            Document.status.notin_(status_guard),
                            doc_version.version
                            == select(func.max(DocumentVersion.version))
                            .where(DocumentVersion.document_id == doc_version.document_id)
                            .scalar_subquery(),
                        )
                        .values(
                            status=next_status,
                            processing_progress=next_progress,
                            processing_step=next_step,
                        )
                    )
                job_service.update_status_sync(
                    UUID(job_id),
                    status="DONE",
                    step="already_published",
                    progress=100,
                )
                is_latest = doc_version.version == session.scalar(
                    select(func.max(DocumentVersion.version)).where(
                        DocumentVersion.document_id == doc_version.document_id
                    )
                )
                if is_latest and next_status in {"READY_BASIC", "READY_ENRICHED"}:
                    from app.services.notifications.notification_service import notify_terminal_job_sync
                    notify_terminal_job_sync(session, job_service.get_sync(UUID(job_id)))
                session.commit()
                logger.info(
                    "INDEX job %s reused immutable version %s with %s chunks",
                    job_id,
                    document_version_id,
                    existing_chunk_count,
                )
                return {
                    "status": "success",
                    "job_id": job_id,
                    "chunks": existing_chunk_count,
                    "idempotent": True,
                    "multimodal": multimodal_stats,
                }
            
            # Load extracted text
            job_service.update_status_sync(
                UUID(job_id),
                step="loading",
                progress=10
            )
            session.commit()
            
            storage = ObjectStore()
            
            # Prefer Markdown text for Semantic Chunking if available
            text_key = doc_version.extracted_md_key or doc_version.extracted_text_key
            
            if not text_key:
                raise ValueError("No extracted text or markdown available. Run OCR first.")
            
            text_content = storage.download(text_key).decode("utf-8")
            structured_json = {}
            if doc_version.structured_json_key:
                try:
                    structured_json = json.loads(
                        storage.download(doc_version.structured_json_key).decode("utf-8")
                    )
                except Exception as exc:
                    logger.warning(
                        "Failed to load structured_json for %s: %s",
                        document_version_id,
                        exc,
                    )
            
            # Chunk text
            job_service.update_status_sync(
                UUID(job_id),
                step="chunking",
                progress=25
            )
            session.commit()
            
            chunk_size = config.get("chunk_size", 512)
            chunk_overlap = config.get("chunk_overlap", 50)
            embedding_service = get_embedding_service()
            tokenizer, detokenizer, tokenizer_name = (
                embedding_service.get_tokenizer_functions()
            )
            model_max_tokens = embedding_service.get_max_input_tokens()
            effective_chunk_size = max(32, min(chunk_size, model_max_tokens - 2))
            effective_overlap = min(
                chunk_overlap,
                max(0, effective_chunk_size // 4),
            )
            if effective_chunk_size != chunk_size:
                logger.info(
                    "Clamped chunk_size from %s to %s for embedding model max_seq_length=%s",
                    chunk_size,
                    effective_chunk_size,
                    model_max_tokens,
                )

            chunking_service = ChunkingService(
                chunk_size=effective_chunk_size,
                chunk_overlap=effective_overlap,
                tokenizer=tokenizer,
                detokenizer=detokenizer,
                tokenizer_name=tokenizer_name,
            )
            
            content_list = structured_json.get("content_list") or []
            for block in content_list:
                if not isinstance(block, dict):
                    continue
                source_metadata = block.setdefault("source_metadata", {})
                if not isinstance(source_metadata, dict):
                    source_metadata = {}
                    block["source_metadata"] = source_metadata
                source_metadata.update(
                    {
                        "document_id": str(doc_version.document_id),
                        "document_version_id": str(doc_version.id),
                        "document_title": (
                            doc_version.document.title if doc_version.document else None
                        ),
                    }
                )
            use_structure_aware = (
                config.get("chunking_strategy")
                or getattr(chunking_service, "strategy", None)
                or "structure_aware"
            ) == "structure_aware"

            if use_structure_aware and content_list:
                text_chunks = chunking_service.chunk_content_list(
                    content_list,
                    fallback_text=text_content,
                )
                logger.info(
                    "Created %s chunks (structure-aware canonical content_list)",
                    len(text_chunks),
                )
            else:
                text_chunks = chunking_service.chunk_by_sentences(text_content)
                logger.info(
                    "Created %s chunks (LlamaIndex SentenceSplitter)",
                    len(text_chunks),
                )
            
            if not text_chunks:
                raise ValueError(
                    f"No chunks generated for {document_version_id}; refusing to publish an empty index"
                )
            
            # Generate embeddings
            job_service.update_status_sync(
                UUID(job_id),
                step="embedding",
                progress=50
            )
            session.commit()
            
            chunk_texts = [c.content for c in text_chunks]
            # embed_batch returns (List[List[float]], EmbeddingModelInfo)
            embeddings, model_info = embedding_service.embed_batch(chunk_texts)
            if len(embeddings) != len(text_chunks):
                raise ValueError(
                    "Embedding cardinality mismatch: "
                    f"expected {len(text_chunks)}, received {len(embeddings)}"
                )
            logger.info(
                "Embedding %s chunks with %s/%s (dim=%s)",
                len(chunk_texts),
                model_info.provider,
                model_info.name,
                model_info.dimension,
            )
            
            # Store chunks with embeddings
            job_service.update_status_sync(
                UUID(job_id),
                step="storing",
                progress=75
            )
            session.commit()

            # Publish this new version atomically. The version row lock and the
            # immutable-version check above make Celery redelivery idempotent.
            persisted_chunks = []
            for i, (text_chunk, embedding) in enumerate(zip(text_chunks, embeddings)):
                chunk = Chunk(
                    document_version_id=UUID(document_version_id),
                    chunk_index=text_chunk.metadata.chunk_index,
                    content=text_chunk.content,
                    token_count=text_chunk.token_count,
                    page_start=text_chunk.metadata.page_start,
                    page_end=text_chunk.metadata.page_end,
                    bbox_json=text_chunk.metadata.bbox_json,
                    section_title=text_chunk.metadata.section_title,
                    section_path=text_chunk.metadata.section_path,
                    timestamp_start=text_chunk.metadata.timestamp_start,
                    timestamp_end=text_chunk.metadata.timestamp_end,
                    parser=text_chunk.metadata.parser,
                    source_metadata=text_chunk.metadata.source_metadata,
                    hash=text_chunk.hash,
                    chunk_type=text_chunk.metadata.chunk_type,
                )
                
                # Set embedding if pgvector is available
                if hasattr(Chunk, 'embedding'):
                    chunk.embedding = embedding
                
                session.add(chunk)
                persisted_chunks.append(chunk)

            session.flush()
            multimodal_stats = {}
            graph_completed = False
            if settings.ENABLE_NATIVE_MULTIMODAL_RAG:
                from app.services.documents.multimodal_index_service import (
                    ensure_index_capability,
                    index_multimodal_assets,
                    set_index_capability,
                )
                from app.services.core.rag.status import (
                    has_completed_workspace_graph,
                )

                multimodal_stats = index_multimodal_assets(
                    session,
                    document_version_id=doc_version.id,
                    content_list=content_list,
                    chunks=persisted_chunks,
                    storage=storage,
                )
                try:
                    latest_structured_json = json.loads(
                        storage.download(doc_version.structured_json_key).decode("utf-8")
                    )
                except Exception:
                    latest_structured_json = structured_json
                graph_completed = has_completed_workspace_graph(
                    latest_structured_json,
                    str(doc_version.document.workspace_id),
                )
                if graph_completed:
                    graph_capability = set_index_capability(
                        session,
                        doc_version.id,
                        "graph",
                        "ready",
                        details={"reconciled_from": "structured_graph_marker"},
                    )
                else:
                    graph_capability = ensure_index_capability(
                        session,
                        doc_version.id,
                        "graph",
                        "pending"
                        if settings.ENABLE_RAGANYTHING_PARSING
                        else "not_applicable",
                    )
                    graph_completed = graph_capability.status == "ready"
            
            prior_index_exists = bool(
                session.execute(
                    select(Chunk.id)
                    .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
                    .where(
                        DocumentVersion.document_id == doc_version.document_id,
                        DocumentVersion.id != doc_version.id,
                    )
                    .limit(1)
                ).scalar_one_or_none()
            )

            strict_enrichment_pending = (
                settings.STRICT_NEO4J
                and settings.ENABLE_RAGANYTHING_PARSING
                and not graph_completed
                and bool(text_content.strip())
            )

            # Update document status after indexing. A newly published version
            # is only READY_ENRICHED after its own enrichment task succeeds.
            if doc_version.document:
                if graph_completed:
                    next_status = "READY_ENRICHED"
                    next_progress = 100
                    next_step = (
                        f"Indexed {len(text_chunks)} chunks; graph enrichment complete"
                    )
                elif strict_enrichment_pending:
                    if prior_index_exists:
                        next_status = "READY_BASIC"
                        next_progress = 100
                        next_step = (
                            f"Indexed {len(text_chunks)} chunks; current version is searchable "
                            "while graph enrichment is pending"
                        )
                    else:
                        next_status = "INDEXING"
                        next_progress = 95
                        next_step = (
                            f"Indexed {len(text_chunks)} chunks, waiting for strict Neo4j enrichment"
                        )
                else:
                    next_status = "READY_BASIC"
                    next_progress = 100
                    next_step = f"Indexed {len(text_chunks)} chunks"
                status_guard = ["CANCELED", "DELETED"]
                if not graph_completed:
                    status_guard.append("READY_ENRICHED")
                session.execute(
                    update(Document)
                    .where(
                        Document.id == doc_version.document_id,
                        Document.status.notin_(status_guard),
                        doc_version.version
                        == select(func.max(DocumentVersion.version))
                        .where(DocumentVersion.document_id == doc_version.document_id)
                        .scalar_subquery(),
                    )
                    .values(
                        status=next_status,
                        processing_progress=next_progress,
                        processing_step=next_step,
                    )
                )
            # Publish chunks, document state and terminal job state in one commit.
            job_service.update_status_sync(
                UUID(job_id),
                status="DONE",
                step="completed",
                progress=100
            )
            is_latest = doc_version.version == session.scalar(
                select(func.max(DocumentVersion.version)).where(
                    DocumentVersion.document_id == doc_version.document_id
                )
            )
            if is_latest and next_status in {"READY_BASIC", "READY_ENRICHED"}:
                from app.services.notifications.notification_service import notify_terminal_job_sync
                notify_terminal_job_sync(session, job_service.get_sync(UUID(job_id)))
            session.commit()
            
            logger.info(f"INDEX job {job_id} completed: {len(text_chunks)} chunks indexed")
            return {
                "status": "success",
                "job_id": job_id,
                "chunks": len(text_chunks),
                "multimodal": multimodal_stats,
            }
            
    except Exception as e:
        logger.error(f"INDEX job {job_id} failed: {e}", exc_info=True)
        
        try:
            from app.services.analytics.job_service import JobService
            from app.db.models import DocumentVersion
            from sqlalchemy import select
            from sqlalchemy.orm import joinedload
            
            ErrSession = _make_sync_session()
            with ErrSession() as session:
                # Mark job as ERROR
                job_service = JobService(session)
                terminal_failure = self.request.retries >= self.max_retries
                job = job_service.update_status_sync(
                    UUID(job_id),
                    status="ERROR" if terminal_failure else "RETRYING",
                    error_message=str(e)
                )
                if terminal_failure:
                    from app.services.notifications.notification_service import notify_terminal_job_sync
                    notify_terminal_job_sync(session, job)
                
                # Preserve the previously published version on reindex failure.
                result = session.execute(
                    select(DocumentVersion)
                    .options(joinedload(DocumentVersion.document))
                    .where(DocumentVersion.id == UUID(document_version_id))
                )
                dv = result.unique().scalar_one_or_none()
                latest_version = (
                    session.scalar(
                        select(func.max(DocumentVersion.version)).where(
                            DocumentVersion.document_id == dv.document_id
                        )
                    )
                    if dv
                    else None
                )
                if dv and dv.document and dv.version == latest_version:
                    prior_index_exists = bool(
                        session.execute(
                            select(Chunk.id)
                            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
                            .where(
                                DocumentVersion.document_id == dv.document_id,
                                DocumentVersion.id != dv.id,
                            )
                            .limit(1)
                        ).scalar_one_or_none()
                    )
                    if not prior_index_exists and terminal_failure:
                        dv.document.status = "FAILED"
                    elif not prior_index_exists:
                        dv.document.status = "INDEXING"
                    dv.document.processing_step = (
                        f"Index error: {str(e)[:80]}" if terminal_failure
                        else "Index retrying..."
                    )
                
                session.commit()
        except Exception:
            pass
        
        raise self.retry(exc=e)
    finally:
        if lock_connection is not None:
            try:
                from sqlalchemy import text

                lock_connection.execute(
                    text("SELECT pg_advisory_unlock(:lock_key)"),
                    {"lock_key": _index_lock_key(document_version_id)},
                )
            finally:
                lock_connection.close()
