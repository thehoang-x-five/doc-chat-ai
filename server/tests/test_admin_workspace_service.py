from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.db.models import User, Workspace, WorkspaceRole, WorkspaceUser
from app.schemas.admin import AdminCreateWorkspaceRequest, AdminUpdateWorkspaceRequest
from app.schemas.workspace import CreateWorkspaceRequest, UpdateWorkspaceRequest
from app.services.auth.admin_workspace_service import (
    AdminWorkspaceConflictError,
    AdminWorkspaceService,
)
from app.services.analytics.workspace_service import PermissionDeniedError, WorkspaceService


async def _create_user(db_session, *, active: bool = True) -> User:
    user = User(
        email=f"workspace-test-{uuid4()}@example.com",
        password_hash="test-hash",
        full_name="Workspace Test User",
        role_global="USER",
        is_active=active,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.mark.asyncio
async def test_admin_workspace_service_creates_and_lists_workspace(db_session) -> None:
    user = await _create_user(db_session)
    service = AdminWorkspaceService(db_session)

    created = await service.create_for_user(user.id, "  Machine Learning  ")
    listed = await service.list_for_user(user.id)

    assert created.name == "Machine Learning"
    assert created.owner_id == user.id
    assert created.member_role == WorkspaceRole.OWNER
    assert created.member_count == 1
    assert [item.id for item in listed] == [created.id]


@pytest.mark.asyncio
async def test_admin_workspace_service_transfers_owner_and_updates_membership(db_session) -> None:
    owner = await _create_user(db_session)
    next_owner = await _create_user(db_session)
    service = AdminWorkspaceService(db_session)
    workspace = await service.create_for_user(owner.id, "Data Science")

    await service.transfer_owner(workspace.id, next_owner.id)
    await service.update_membership(workspace.id, owner.id, WorkspaceRole.VIEWER)

    persisted_workspace = await db_session.scalar(
        select(Workspace).where(Workspace.id == workspace.id)
    )
    memberships = list((await db_session.scalars(
        select(WorkspaceUser).where(WorkspaceUser.workspace_id == workspace.id)
    )).all())
    roles = {membership.user_id: membership.role for membership in memberships}

    assert persisted_workspace is not None
    assert persisted_workspace.owner_id == next_owner.id
    assert roles[next_owner.id] == WorkspaceRole.OWNER
    assert roles[owner.id] == WorkspaceRole.VIEWER


@pytest.mark.asyncio
async def test_admin_workspace_service_does_not_remove_owner(db_session) -> None:
    owner = await _create_user(db_session)
    service = AdminWorkspaceService(db_session)
    workspace = await service.create_for_user(owner.id, "Protected Workspace")

    with pytest.raises(AdminWorkspaceConflictError):
        await service.remove_membership(workspace.id, owner.id)


@pytest.mark.asyncio
async def test_admin_workspace_service_rejects_inactive_owner(db_session) -> None:
    inactive_user = await _create_user(db_session, active=False)

    with pytest.raises(AdminWorkspaceConflictError):
        await AdminWorkspaceService(db_session).create_for_user(
            inactive_user.id,
            "Inactive Workspace",
        )


@pytest.mark.asyncio
async def test_workspace_member_can_leave_after_owner_transfer(db_session) -> None:
    owner = await _create_user(db_session)
    next_owner = await _create_user(db_session)
    admin_service = AdminWorkspaceService(db_session)
    workspace = await admin_service.create_for_user(owner.id, "Shared Workspace")
    await admin_service.transfer_owner(workspace.id, next_owner.id)

    await WorkspaceService(db_session).leave(workspace.id, owner.id)

    old_membership = await db_session.scalar(
        select(WorkspaceUser).where(
            WorkspaceUser.workspace_id == workspace.id,
            WorkspaceUser.user_id == owner.id,
        )
    )
    assert old_membership is None


@pytest.mark.asyncio
async def test_workspace_owner_must_transfer_before_leaving(db_session) -> None:
    owner = await _create_user(db_session)
    workspace = await AdminWorkspaceService(db_session).create_for_user(
        owner.id,
        "Owned Workspace",
    )

    with pytest.raises(PermissionDeniedError):
        await WorkspaceService(db_session).leave(workspace.id, owner.id)


@pytest.mark.parametrize(
    "schema",
    [
        AdminCreateWorkspaceRequest,
        AdminUpdateWorkspaceRequest,
        CreateWorkspaceRequest,
        UpdateWorkspaceRequest,
    ],
)
def test_workspace_name_rejects_whitespace_only(schema) -> None:
    with pytest.raises(ValidationError):
        schema(name="   ")
