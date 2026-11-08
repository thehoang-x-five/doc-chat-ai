"""URL API admission must reject private sources before staging durable work."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.services.documents.document_service import DocumentService, InvalidFileError


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://localhost/", "http://10.0.0.1/",
    "http://169.254.169.254/latest/meta-data/", "http://[::1]/",
    "http://user:pass@example.com/",
])
async def test_private_url_rejected_before_database_storage_or_dispatch(url):
    db = SimpleNamespace(add=MagicMock(), flush=AsyncMock(), scalar=AsyncMock(), commit=AsyncMock())
    storage = MagicMock()
    service = DocumentService(db, storage=storage)
    service.workspace_service.check_permission = AsyncMock(return_value=True)
    service._dispatch_ocr = AsyncMock()
    with pytest.raises(InvalidFileError):
        await service.upload_from_url(uuid4(), uuid4(), url)
    db.add.assert_not_called()
    db.scalar.assert_not_awaited()
    db.commit.assert_not_awaited()
    storage.upload.assert_not_called()
    service._dispatch_ocr.assert_not_awaited()


@pytest.mark.asyncio
async def test_url_admission_timeout_creates_no_job(monkeypatch):
    import app.services.documents.document_service as module
    from app.services.documents.document_service import DocumentServiceError

    async def expired(task, **kwargs):
        task.close()
        raise module.asyncio.TimeoutError

    monkeypatch.setattr(module.asyncio, "wait_for", expired)
    db = SimpleNamespace(add=MagicMock(), scalar=AsyncMock())
    service = DocumentService(db, storage=MagicMock())
    service.workspace_service.check_permission = AsyncMock(return_value=True)
    with pytest.raises(DocumentServiceError, match="validation timed out"):
        await service.upload_from_url(uuid4(), uuid4(), "https://example.com/")
    db.add.assert_not_called()
    db.scalar.assert_not_awaited()
