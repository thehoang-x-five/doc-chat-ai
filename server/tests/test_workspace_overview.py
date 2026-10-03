from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.api.v1 import workspaces as workspace_api
from app.db.models import WorkspaceUser
from app.services.analytics.workspace_service import PermissionDeniedError, WorkspaceService


@pytest.mark.asyncio
async def test_workspace_list_returns_loaded_member_count(monkeypatch) -> None:
    workspace = SimpleNamespace(
        id=uuid4(),
        name="Shared workspace",
        owner_id=uuid4(),
        plan="free",
        answer_policy="balanced",
        evidence_threshold=0.7,
        allow_function_calling=True,
        created_at=datetime.now(timezone.utc),
        members=[object(), object()],
    )
    service = MagicMock()
    service.list_for_user = AsyncMock(return_value=[workspace])
    monkeypatch.setattr(workspace_api, "WorkspaceService", lambda _session: service)

    response = await workspace_api.list_workspaces(
        current_user=SimpleNamespace(id=uuid4()),
        db=AsyncMock(),
    )

    assert response.total == 1
    assert response.workspaces[0].member_count == 2


@pytest.mark.asyncio
async def test_workspace_detail_overrides_serialized_member_count_once(monkeypatch) -> None:
    workspace_id = uuid4()
    user_id = uuid4()
    workspace = SimpleNamespace(
        id=workspace_id,
        name="Shared workspace",
        owner_id=user_id,
        plan="free",
        answer_policy="balanced",
        evidence_threshold=0.7,
        allow_function_calling=True,
        created_at=datetime.now(timezone.utc),
        member_count=0,
    )
    members = [
        SimpleNamespace(
            user_id=user_id,
            user=SimpleNamespace(email="owner@example.com", full_name="Owner"),
            role="OWNER",
            joined_at=datetime.now(timezone.utc),
        )
    ]
    service = MagicMock()
    service.get = AsyncMock(return_value=workspace)
    service.get_members = AsyncMock(return_value=members)
    monkeypatch.setattr(workspace_api, "WorkspaceService", lambda _session: service)

    response = await workspace_api.get_workspace(
        workspace_id=workspace_id,
        current_user=SimpleNamespace(id=user_id),
        db=AsyncMock(),
    )

    assert response.member_count == 1
    assert len(response.members) == 1
    assert response.members[0].email == "owner@example.com"


@pytest.mark.asyncio
async def test_workspace_overview_returns_normalized_counts() -> None:
    session = AsyncMock()
    result = MagicMock()
    result.one.return_value = SimpleNamespace(
        _mapping={
            "document_count": 6,
            "ready_document_count": 4,
            "processing_document_count": 1,
            "conversation_count": 3,
            "memory_count": 8,
            "artifact_count": 2,
            "member_count": 2,
        }
    )
    session.execute.return_value = result
    service = WorkspaceService(session)
    service._get_membership = AsyncMock(return_value=object())

    overview = await service.get_overview(uuid4(), uuid4())

    assert overview == {
        "document_count": 6,
        "ready_document_count": 4,
        "processing_document_count": 1,
        "conversation_count": 3,
        "memory_count": 8,
        "artifact_count": 2,
        "member_count": 2,
    }
    session.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_workspace_overview_rejects_non_member() -> None:
    session = AsyncMock()
    service = WorkspaceService(session)
    service._get_membership = AsyncMock(return_value=None)

    with pytest.raises(PermissionDeniedError):
        await service.get_overview(uuid4(), uuid4())

    session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_workspace_overview_executes_against_postgres(db_session) -> None:
    membership = (
        await db_session.execute(select(WorkspaceUser).limit(1))
    ).scalar_one_or_none()
    if membership is None:
        pytest.skip("No workspace membership is available in the integration database")

    overview = await WorkspaceService(db_session).get_overview(
        membership.workspace_id,
        membership.user_id,
    )

    assert set(overview) == {
        "document_count",
        "ready_document_count",
        "processing_document_count",
        "conversation_count",
        "memory_count",
        "artifact_count",
        "member_count",
    }
    assert all(value >= 0 for value in overview.values())
