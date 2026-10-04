import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.api.v1.documents import confirm_presigned_upload_url
from app.api.v1.workspaces import upload_document_to_workspace
from app.core.config import settings
from app.db.models import (
    Chunk,
    Document,
    DocumentIndexCapability,
    DocumentStatus,
    DocumentVersion,
    Job,
)
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentResponse,
    DocumentVersionResponse,
)
from app.queue.tasks.index import _document_version_for_update_stmt
from app.services.documents.document_service import (
    DocumentService,
    DuplicateDocumentError,
)
from app.services.documents.ingestion_dispatcher import IngestionJobDispatcher


@pytest.mark.asyncio
async def test_form_upload_duplicate_is_cleaned_up_and_reported():
    duplicate_id = uuid4()
    session = MagicMock()
    session.add = MagicMock()
    session.flush = AsyncMock()
    session.delete = AsyncMock()
    session.get = AsyncMock(
        return_value=SimpleNamespace(id=duplicate_id, title="existing.pdf")
    )
    query_result = MagicMock()
    query_result.scalar_one_or_none.return_value = SimpleNamespace(
        document_id=duplicate_id
    )
    session.execute = AsyncMock(return_value=query_result)

    storage = MagicMock()
    service = DocumentService(session, storage=storage)
    service.workspace_service = SimpleNamespace(
        check_permission=AsyncMock(return_value=True)
    )
    upload = UploadFile(
        filename="duplicate.pdf",
        file=BytesIO(b"%PDF-1.4\nvalid test payload\n%%EOF"),
    )

    with pytest.raises(DuplicateDocumentError) as caught:
        await service.upload(uuid4(), uuid4(), upload)

    assert caught.value.document_id == duplicate_id
    assert caught.value.title == "existing.pdf"
    storage.delete.assert_called_once()
    session.delete.assert_awaited_once()


@pytest.mark.asyncio
async def test_workspace_form_upload_maps_duplicate_to_http_409(monkeypatch):
    duplicate_id = uuid4()

    async def raise_duplicate(*args, **kwargs):
        raise DuplicateDocumentError(duplicate_id, "existing.pdf")

    monkeypatch.setattr(DocumentService, "upload", raise_duplicate)

    with pytest.raises(HTTPException) as caught:
        await upload_document_to_workspace(
            workspace_id=uuid4(),
            file=UploadFile(filename="duplicate.pdf", file=BytesIO(b"same")),
            current_user=SimpleNamespace(id=uuid4()),
            db=MagicMock(),
        )

    assert caught.value.status_code == 409
    assert "existing.pdf" in str(caught.value.detail)


@pytest.mark.asyncio
async def test_concurrent_duplicate_conflict_during_flush_is_cleaned_and_translated():
    workspace_id = uuid4()
    duplicate_id = uuid4()
    session = MagicMock()
    session.add = MagicMock()
    session.flush = AsyncMock(
        side_effect=[
            None,
            IntegrityError("INSERT", {}, RuntimeError("unique checksum conflict")),
        ]
    )
    session.rollback = AsyncMock()
    session.execute = AsyncMock()
    no_duplicate = MagicMock()
    no_duplicate.scalar_one_or_none.return_value = None
    session.execute.return_value = no_duplicate
    session.scalar = AsyncMock(
        return_value=SimpleNamespace(id=duplicate_id, title="winner.pdf")
    )
    storage = MagicMock()
    service = DocumentService(session, storage=storage)
    service.workspace_service = SimpleNamespace(
        check_permission=AsyncMock(return_value=True)
    )
    upload = UploadFile(
        filename="race.pdf",
        file=BytesIO(b"%PDF-1.4\nconcurrent valid payload\n%%EOF"),
    )

    with pytest.raises(DuplicateDocumentError) as caught:
        await service.upload(workspace_id, uuid4(), upload)

    assert caught.value.document_id == duplicate_id
    session.rollback.assert_awaited_once()
    storage.delete.assert_called_once()


@pytest.mark.asyncio
async def test_presigned_confirm_maps_duplicate_to_http_409(monkeypatch):
    duplicate_id = uuid4()

    async def raise_duplicate(*args, **kwargs):
        raise DuplicateDocumentError(duplicate_id, "existing.pdf")

    monkeypatch.setattr(DocumentService, "confirm_presigned_upload", raise_duplicate)

    with pytest.raises(HTTPException) as caught:
        await confirm_presigned_upload_url(
            document_id=uuid4(),
            current_user=SimpleNamespace(id=uuid4()),
            db=MagicMock(),
        )

    assert caught.value.status_code == 409
    assert "existing.pdf" in str(caught.value.detail)


@pytest.mark.asyncio
async def test_committed_version_serializes_capabilities_without_lazy_io(
    db_session,
    workspace_id,
    user_id,
):
    document = Document(
        workspace_id=workspace_id,
        created_by=user_id,
        title=f"successful-presigned-{uuid4()}.png",
        doc_type="image",
        source="upload",
        status=DocumentStatus.INDEXING,
    )
    db_session.add(document)
    await db_session.flush()
    version = DocumentVersion(
        document_id=document.id,
        version=1,
        original_file_key=f"tests/{document.id}/image.png",
        mime_type="image/png",
        size_bytes=128,
    )
    db_session.add(version)
    await db_session.flush()
    db_session.add(
        DocumentIndexCapability(
            document_version_id=version.id,
            capability="visual",
            status="pending",
            item_count=0,
        )
    )
    await db_session.commit()

    try:
        service = DocumentService(db_session)
        service.workspace_service.check_permission = AsyncMock(return_value=True)
        versions = await service.get_versions(document.id, user_id)

        response = DocumentVersionResponse.model_validate(versions[0])

        assert response.index_capabilities[0].capability == "visual"
        assert response.index_capabilities[0].status == "pending"
    finally:
        persisted = await db_session.get(Document, document.id)
        if persisted is not None:
            await db_session.delete(persisted)
            await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("extension", sorted(settings.ALLOWED_EXTENSIONS))
async def test_every_supported_extension_completes_presigned_control_plane(
    extension,
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
):
    payload = f"upload-control-plane-{extension}-{uuid4()}".encode()
    storage = MagicMock()
    storage.get_presigned_upload_url.return_value = "https://storage.test/upload"
    storage.exists.return_value = True
    storage.download.return_value = payload
    service = DocumentService(db_session, storage=storage)
    monkeypatch.setattr(
        "app.services.documents.document_service.validate_file_content",
        lambda *_args, **_kwargs: (True, None),
    )
    service.workspace_service.check_permission = AsyncMock(return_value=True)
    service._dispatch_ocr = AsyncMock()

    document, _ = await service.create_presigned_upload(
        workspace_id=workspace_id,
        user_id=user_id,
        filename=f"sample.{extension}",
        size=len(payload),
    )
    document_id = document.id

    try:
        confirmed = await service.confirm_presigned_upload(document_id, user_id)
        versions = await service.get_versions(document_id, user_id)
        version_responses = [
            DocumentVersionResponse.model_validate(version) for version in versions
        ]
        response = DocumentDetailResponse(
            **DocumentResponse.model_validate(confirmed).model_dump(),
            versions=version_responses,
            latest_version=version_responses[0],
        )

        assert response.id == document_id
        assert response.status == DocumentStatus.INDEXING
        assert response.latest_version is not None
        assert response.latest_version.size_bytes == len(payload)
        service._dispatch_ocr.assert_awaited_once()
    finally:
        await db_session.execute(
            delete(Job).where(
                Job.document_version_id.in_(
                    select(DocumentVersion.id).where(
                        DocumentVersion.document_id == document_id
                    )
                )
            )
        )
        persisted = await db_session.get(Document, document_id)
        if persisted is not None:
            await db_session.delete(persisted)
        await db_session.commit()


@pytest.mark.asyncio
async def test_index_lock_targets_version_when_parent_is_outer_joined(
    db_session,
    workspace_id,
    user_id,
):
    document = Document(
        workspace_id=workspace_id,
        created_by=user_id,
        title=f"index-lock-{uuid4()}.png",
        doc_type="image",
        source="upload",
        status=DocumentStatus.INDEXING,
    )
    db_session.add(document)
    await db_session.flush()
    version = DocumentVersion(
        document_id=document.id,
        version=1,
        original_file_key=f"tests/{document.id}/image.png",
        mime_type="image/png",
        size_bytes=128,
    )
    db_session.add(version)
    await db_session.flush()
    document_id = document.id
    version_id = version.id
    await db_session.commit()

    try:
        result = await db_session.execute(
            _document_version_for_update_stmt(version_id)
        )
        locked = result.unique().scalar_one()

        assert locked.id == version_id
        assert locked.document.id == document_id
        await db_session.rollback()
    finally:
        persisted = await db_session.get(Document, document_id)
        if persisted is not None:
            await db_session.delete(persisted)
            await db_session.commit()


@pytest.mark.asyncio
async def test_ingestion_dispatch_failure_remains_durably_queued(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
):
    document = Document(
        workspace_id=workspace_id,
        created_by=user_id,
        title=f"dispatch-retry-{uuid4()}.txt",
        doc_type="txt",
        source="upload",
        status=DocumentStatus.INDEXING,
    )
    db_session.add(document)
    await db_session.flush()
    version = DocumentVersion(
        document_id=document.id,
        version=1,
        original_file_key=f"tests/{document.id}/source.txt",
        mime_type="text/plain",
    )
    db_session.add(version)
    await db_session.flush()
    job = Job(
        workspace_id=workspace_id,
        created_by=user_id,
        document_version_id=version.id,
        type="OCR",
        status="QUEUED",
        step="queued",
        config_json={},
    )
    db_session.add(job)
    await db_session.commit()

    failing_task = SimpleNamespace(
        apply_async=MagicMock(side_effect=ConnectionError("broker unavailable"))
    )
    monkeypatch.setattr(
        IngestionJobDispatcher,
        "_task_for",
        staticmethod(lambda _job_type: failing_task),
    )
    try:
        dispatched = await IngestionJobDispatcher(db_session).dispatch_pending()
        await db_session.refresh(job)

        assert dispatched == 0
        assert job.status == "QUEUED"
        assert job.step == "dispatch_pending"
        assert job.celery_task_id is None
        assert "broker unavailable" in job.runtime_metadata_json["last_dispatch_error"]
    finally:
        await db_session.execute(delete(Job).where(Job.id == job.id))
        persisted = await db_session.get(Document, document.id)
        if persisted is not None:
            await db_session.delete(persisted)
        await db_session.commit()


@pytest.mark.asyncio
async def test_ingestion_dispatcher_terminalizes_job_without_document_version(
    db_session,
    workspace_id,
    user_id,
):
    job = Job(
        workspace_id=workspace_id,
        created_by=user_id,
        document_version_id=None,
        type="ENRICHMENT",
        status="QUEUED",
        step="queued",
        config_json={},
    )
    db_session.add(job)
    await db_session.commit()
    try:
        assert await IngestionJobDispatcher(db_session).dispatch_pending() == 0
        await db_session.refresh(job)
        assert job.status == "ERROR"
        assert job.step == "invalid_payload"
        assert job.finished_at is not None
        assert job.runtime_metadata_json["terminal_reason"] == "missing_document_version"
    finally:
        await db_session.delete(job)
        await db_session.commit()


@pytest.mark.asyncio
async def test_index_reconciles_graph_completed_before_vector_publish(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
):
    from app.queue.tasks.index import process_index
    from app.storage import object_store as object_store_module

    document = Document(
        workspace_id=workspace_id,
        created_by=user_id,
        title=f"graph-race-{uuid4()}.png",
        doc_type="image",
        source="upload",
        status=DocumentStatus.INDEXING,
        processing_progress=95,
    )
    db_session.add(document)
    await db_session.flush()
    version = DocumentVersion(
        document_id=document.id,
        version=1,
        original_file_key=f"tests/{document.id}/image.png",
        extracted_text_key=f"tests/{document.id}/text.txt",
        structured_json_key=f"tests/{document.id}/structured.json",
        mime_type="image/png",
        size_bytes=128,
    )
    db_session.add(version)
    await db_session.flush()
    db_session.add(
        Chunk(
            document_version_id=version.id,
            chunk_index=0,
            content="Published evidence",
            token_count=2,
            page_start=1,
            page_end=1,
            source_metadata={},
            hash="graph-race-chunk",
            chunk_type="text",
        )
    )
    db_session.add(
        DocumentIndexCapability(
            document_version_id=version.id,
            capability="graph",
            status="pending",
            item_count=0,
        )
    )
    job = Job(
        workspace_id=workspace_id,
        created_by=user_id,
        document_version_id=version.id,
        type="INDEX",
        status="QUEUED",
        config_json={},
    )
    db_session.add(job)
    await db_session.flush()
    document_id = document.id
    version_id = version.id
    job_id = job.id
    await db_session.commit()

    structured = {
        "content_list": [],
        "graph_namespace_version": 2,
        "graph_workspace": str(workspace_id),
        "graph_backend": "neo4j",
        "raganything_doc_id": f"{version_id}:enrichment-job",
        "raganything_status": {
            "exists": True,
            "fully_processed": True,
            "status": "processed",
        },
    }

    class FakeObjectStore:
        @staticmethod
        def download(_key):
            return json.dumps(structured).encode("utf-8")

    monkeypatch.setattr(object_store_module, "ObjectStore", FakeObjectStore)

    try:
        result = process_index.run(str(job_id), str(version_id), {})

        assert result["idempotent"] is True
        await db_session.refresh(document)
        capability = await db_session.scalar(
            select(DocumentIndexCapability).where(
                DocumentIndexCapability.document_version_id == version_id,
                DocumentIndexCapability.capability == "graph",
            )
        )
        assert document.status == DocumentStatus.READY_ENRICHED
        assert document.processing_progress == 100
        assert capability.status == "ready"
    finally:
        await db_session.execute(delete(Job).where(Job.document_version_id == version_id))
        persisted = await db_session.get(Document, document_id)
        if persisted is not None:
            await db_session.delete(persisted)
        await db_session.commit()
