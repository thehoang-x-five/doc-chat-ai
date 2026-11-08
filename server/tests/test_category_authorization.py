"""Category API authorization must precede mutation, summaries and AI calls."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1 import categories
from app.services.analytics.workspace_service import WorkspaceService


@pytest.mark.asyncio
@pytest.mark.parametrize("role", [None, "VIEWER", "EDITOR", "OWNER", "UNKNOWN"])
@pytest.mark.parametrize("write", [False, True])
async def test_category_workspace_role_matrix(monkeypatch, role, write):
    membership = None if role is None else SimpleNamespace(role=role)
    monkeypatch.setattr(WorkspaceService, "_get_membership", AsyncMock(return_value=membership))
    allowed = role in ({"OWNER", "EDITOR"} if write else {"OWNER", "EDITOR", "VIEWER"})
    if allowed:
        await categories._require_workspace_access(None, uuid4(), uuid4(), write=write)
    else:
        with pytest.raises(HTTPException) as error:
            await categories._require_workspace_access(None, uuid4(), uuid4(), write=write)
        assert error.value.status_code == (403 if role == "VIEWER" else 404)


@pytest.mark.asyncio
@pytest.mark.parametrize("role", [None, "VIEWER"])
@pytest.mark.parametrize("operation", ["create", "update", "delete", "summary", "categorize", "assign"])
async def test_all_category_mutations_deny_before_side_effects(monkeypatch, role, operation):
    wid, resource_id = uuid4(), uuid4()
    resource = SimpleNamespace(id=resource_id, workspace_id=wid, name="Original", category_id=None)
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: resource)),
        get=AsyncMock(return_value=resource), commit=AsyncMock(), delete=AsyncMock(),
    )
    member = None if role is None else SimpleNamespace(role=role)
    monkeypatch.setattr(WorkspaceService, "_get_membership", AsyncMock(return_value=member))
    ai = MagicMock()
    monkeypatch.setattr(categories, "CategoryService", ai)
    # Global administrator is not an implicit workspace member.
    user = SimpleNamespace(id=uuid4(), role_global="ADMIN")
    with pytest.raises(HTTPException) as error:
        if operation == "create":
            await categories.create_category(wid, categories.CategoryCreate(name="New"), db, user)
        elif operation == "update":
            await categories.update_category(resource_id, categories.CategoryUpdate(name="Changed"), db, user)
        elif operation == "delete":
            await categories.delete_category(resource_id, db, user)
        elif operation == "summary":
            await categories.refresh_category_summary(resource_id, db, user)
        elif operation == "categorize":
            await categories.categorize_document(resource_id, db, user)
        else:
            await categories.set_document_category(resource_id, categories.SetCategoryRequest(), db, user)
    assert error.value.status_code == (404 if role is None else 403)
    assert resource.name == "Original" and resource.category_id is None
    db.commit.assert_not_awaited()
    db.delete.assert_not_awaited()
    ai.assert_not_called()


@pytest.mark.asyncio
async def test_category_list_denies_outsider_before_query(monkeypatch):
    monkeypatch.setattr(WorkspaceService, "_get_membership", AsyncMock(return_value=None))
    db = SimpleNamespace(execute=AsyncMock())
    with pytest.raises(HTTPException) as error:
        await categories.list_categories(uuid4(), db, SimpleNamespace(id=uuid4()))
    assert error.value.status_code == 404
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_assignment_filters_foreign_category_and_does_not_commit(monkeypatch):
    wid, doc_id, cat_id = uuid4(), uuid4(), uuid4()
    document = SimpleNamespace(id=doc_id, workspace_id=wid, category_id=None)
    db = SimpleNamespace(execute=AsyncMock(side_effect=[
        SimpleNamespace(scalar_one_or_none=lambda: document),
        SimpleNamespace(scalar_one_or_none=lambda: None),
    ]), commit=AsyncMock())
    monkeypatch.setattr(WorkspaceService, "_get_membership", AsyncMock(return_value=SimpleNamespace(role="EDITOR")))
    with pytest.raises(HTTPException) as error:
        await categories.set_document_category(doc_id, categories.SetCategoryRequest(category_id=cat_id), db, SimpleNamespace(id=uuid4()))
    assert error.value.status_code == 404
    query = db.execute.await_args_list[-1].args[0]
    assert "document_categories.workspace_id" in str(query)
    assert wid in query.compile().params.values()
    assert document.category_id is None
    db.commit.assert_not_awaited()
