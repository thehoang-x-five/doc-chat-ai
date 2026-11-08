"""Owned PostgreSQL fixtures for workspace membership error/race boundaries."""

import asyncio
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import delete, select, func

from app.api.deps import get_current_user
from app.api.v1 import workspaces
from app.db.models import User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, get_db
from app.schemas.workspace import AddMemberRequest
from app.services.analytics.workspace_service import (
    MemberExistsError, MemberNotFoundError, PermissionDeniedError, WorkspaceService,
)


@pytest_asyncio.fixture
async def owned_workspace(db_session):
    users = [User(email=f"membership-{uuid4()}@example.com", password_hash="unused-test-hash",
                  role_global="USER", is_active=True) for _ in range(4)]
    db_session.add_all(users)
    await db_session.flush()
    ws = await WorkspaceService(db_session).create(users[0].id, "Owned membership fixture")
    ids = [user.id for user in users]
    wid = ws.id
    await db_session.commit()
    try:
        yield db_session, wid, users
    finally:
        await db_session.rollback()
        await db_session.execute(delete(Workspace).where(Workspace.id == wid))
        await db_session.execute(delete(User).where(User.id.in_(ids)))
        await db_session.commit()


@pytest.mark.asyncio
async def test_member_email_case_and_duplicate_are_canonical(owned_workspace):
    db, wid, users = owned_workspace
    request = AddMemberRequest(email="  " + users[1].email.upper() + "  ")
    assert request.email == users[1].email
    svc = WorkspaceService(db)
    member = await svc.add_member(wid, users[0].id, request.email, "VIEWER")
    assert member.user_id == users[1].id and member.joined_at
    with pytest.raises(MemberExistsError):
        await svc.add_member(wid, users[0].id, users[1].email.upper(), "EDITOR")


@pytest.mark.asyncio
async def test_missing_member_is_typed_404_not_unhandled_scalar_error(owned_workspace):
    db, wid, users = owned_workspace
    with pytest.raises(MemberNotFoundError):
        await WorkspaceService(db).update_member_role(wid, users[0].id, users[1].id, "VIEWER")
    app = FastAPI()
    app.include_router(workspaces.router)
    app.dependency_overrides[get_current_user] = lambda: users[0]
    app.dependency_overrides[get_db] = lambda: db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client:
        response = await client.put(f"/workspaces/{wid}/members/{users[1].id}", json={"role": "VIEWER"})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_concurrent_member_creation_has_one_winner(owned_workspace):
    db, wid, users = owned_workspace

    async def add():
        async with AsyncSessionLocal() as session:
            try:
                member = await WorkspaceService(session).add_member(wid, users[0].id, users[1].email, "EDITOR")
                await session.commit()
                return member.user_id == users[1].id
            except MemberExistsError:
                await session.rollback()
                return False

    assert sorted(await asyncio.gather(add(), add())) == [False, True]
    assert await db.scalar(select(func.count()).select_from(WorkspaceUser).where(
        WorkspaceUser.workspace_id == wid, WorkspaceUser.user_id == users[1].id)) == 1


@pytest.mark.asyncio
async def test_viewer_editor_and_outsider_cannot_manage_members(owned_workspace):
    db, wid, users = owned_workspace
    svc = WorkspaceService(db)
    for user, role in ((users[1], "EDITOR"), (users[2], "VIEWER")):
        await svc.add_member(wid, users[0].id, user.email, role)
    for caller in users[1:]:
        for operation in (
            lambda: svc.add_member(wid, caller.id, users[3].email, "VIEWER"),
            lambda: svc.update_member_role(wid, caller.id, users[1].id, "VIEWER"),
            lambda: svc.remove_member(wid, caller.id, users[1].id),
        ):
            with pytest.raises(PermissionDeniedError):
                await operation()
    roles = dict((await db.execute(select(WorkspaceUser.user_id, WorkspaceUser.role)
                 .where(WorkspaceUser.workspace_id == wid))).all())
    assert roles == {users[0].id: "OWNER", users[1].id: "EDITOR", users[2].id: "VIEWER"}


@pytest.mark.asyncio
@pytest.mark.parametrize("round_number", range(3))
async def test_simultaneous_admin_transfers_preserve_one_owner(owned_workspace, round_number):
    from app.services.auth.admin_workspace_service import AdminWorkspaceService

    db, wid, users = owned_workspace
    start = asyncio.Event()

    async def transfer(target):
        async with AsyncSessionLocal() as session:
            await start.wait()
            await AdminWorkspaceService(session).transfer_owner(wid, target)
            await session.commit()

    tasks = [asyncio.create_task(transfer(user.id)) for user in users[1:3]]
    start.set()
    await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
    owners = list((await db.scalars(select(WorkspaceUser.user_id).where(
        WorkspaceUser.workspace_id == wid, WorkspaceUser.role == "OWNER"))).all())
    actual_owner = await db.scalar(select(Workspace.owner_id).where(Workspace.id == wid))
    assert len(owners) == 1 and owners[0] == actual_owner, (round_number, owners, actual_owner)


@pytest.mark.asyncio
async def test_old_owner_cannot_write_while_transfer_commits(owned_workspace):
    from app.services.auth.admin_workspace_service import AdminWorkspaceService

    db, wid, users = owned_workspace
    ready, release = asyncio.Event(), asyncio.Event()

    async def transfer():
        async with AsyncSessionLocal() as session:
            await AdminWorkspaceService(session).transfer_owner(wid, users[1].id)
            ready.set()
            await release.wait()
            await session.commit()

    async def rename_as_old_owner():
        async with AsyncSessionLocal() as session:
            with pytest.raises(PermissionDeniedError):
                await WorkspaceService(session).update(wid, users[0].id, name="Unauthorized stale owner")
            await session.rollback()

    first = asyncio.create_task(transfer())
    second = None
    try:
        await asyncio.wait_for(ready.wait(), timeout=10)
        second = asyncio.create_task(rename_as_old_owner())
        done, _ = await asyncio.wait([second], timeout=0.15)
        assert not done, "Normal mutation must wait for the ownership transaction"
    finally:
        release.set()
        await asyncio.wait_for(asyncio.gather(first, *([second] if second else [])), timeout=15)
    assert await db.scalar(select(Workspace.name).where(Workspace.id == wid)) == "Owned membership fixture"
