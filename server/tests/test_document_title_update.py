"""Display-title edits must not write blobs/indexes or bypass workspace access."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.v1 import documents
from app.schemas.document import DocumentTitleUpdate
from app.services.documents.document_service import DocumentService, DocumentNotFoundError
from app.services.analytics.workspace_service import PermissionDeniedError


@pytest.mark.parametrize("value", ["", "   ", "x\ny", "x\ty", "x\x7fy", "x" * 256])
def test_title_validation_rejects_blank_control_or_oversized(value):
    with pytest.raises(ValidationError):
        DocumentTitleUpdate(title=value)


def test_title_trims_and_rejects_other_metadata():
    assert DocumentTitleUpdate(title="  A document.pdf  ").title == "A document.pdf"
    with pytest.raises(ValidationError):
        DocumentTitleUpdate(title="ok", workspace_id=str(uuid4()))


@pytest.mark.asyncio
@pytest.mark.parametrize("access", [False, True])
async def test_rename_permissions_precede_write_and_keep_identity(access):
    doc = SimpleNamespace(id=uuid4(), workspace_id=uuid4(), title="Original.pdf", storage_key="untouched", version=3)
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: doc)), commit=AsyncMock())
    storage = MagicMock()
    service = DocumentService(db, storage=storage)
    storage.reset_mock()
    service.get = AsyncMock(return_value=doc)
    service.workspace_service.check_permission = AsyncMock(return_value=access)
    if not access:
        with pytest.raises(PermissionDeniedError):
            await service.rename(doc.id, uuid4(), "New.pdf")
        db.execute.assert_not_awaited()
        db.commit.assert_not_awaited()
        assert doc.title == "Original.pdf"
    else:
        await service.rename(doc.id, uuid4(), "New.pdf")
        assert doc.title == "New.pdf"
        assert "FOR UPDATE" in str(db.execute.await_args.args[0])
        db.commit.assert_awaited_once()
    assert doc.storage_key == "untouched" and doc.version == 3
    assert not storage.mock_calls


@pytest.mark.asyncio
async def test_rename_rechecks_permission_after_document_lock():
    doc = SimpleNamespace(id=uuid4(), workspace_id=uuid4(), title="Original.pdf")
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: doc)), commit=AsyncMock())
    service = DocumentService(db, storage=MagicMock())
    service.get = AsyncMock(return_value=doc)
    service.workspace_service.check_permission = AsyncMock(side_effect=[True, False])
    with pytest.raises(PermissionDeniedError):
        await service.rename(doc.id, uuid4(), "New.pdf")
    assert doc.title == "Original.pdf"
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure,expected", [(DocumentNotFoundError("not found"), 404), (PermissionDeniedError("private"), 403)])
async def test_title_route_maps_domain_errors_without_leaking(monkeypatch, failure, expected):
    service = SimpleNamespace(rename=AsyncMock(side_effect=failure))
    monkeypatch.setattr(documents, "DocumentService", lambda db: service)
    with pytest.raises(HTTPException) as error:
        await documents.rename_document(uuid4(), DocumentTitleUpdate(title="Valid.pdf"), SimpleNamespace(id=uuid4()), None)
    assert error.value.status_code == expected
    assert "private" not in str(error.value.detail)
