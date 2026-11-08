"""Last-active-admin protection using only owned rows in an isolated database."""
import asyncio
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy import delete, func, select

from app.api.v1 import admin
from app.db.models import User
from app.db.session import AsyncSessionLocal
from app.schemas.admin import AdminUpdateRoleRequest, AdminUpdateUserRequest


@pytest_asyncio.fixture
async def owned_admins(db_session):
    assert "acceptance" in str(db_session.bind.url.database), "Use the isolated acceptance database"
    existing = await db_session.scalar(select(func.count()).select_from(User).where(User.role_global == "ADMIN"))
    assert existing == 0, "Do not mutate another test's admin principals"
    users = [User(email=f"admin-guard-{uuid4()}@example.com", password_hash="unused-test-hash",
                  role_global="ADMIN", is_active=True) for _ in range(2)]
    db_session.add_all(users)
    await db_session.commit()
    ids = [user.id for user in users]
    try:
        yield ids
    finally:
        await db_session.rollback()
        await db_session.execute(delete(User).where(User.id.in_(ids)))
        await db_session.commit()


@pytest.mark.asyncio
async def test_inactive_admin_does_not_waive_last_active_admin_guard(owned_admins):
    async with AsyncSessionLocal() as db:
        actor = await db.get(User, owned_admins[0])
        inactive = await db.get(User, owned_admins[1])
        inactive.is_active = False
        await db.commit()
        with pytest.raises(HTTPException) as error:
            await admin.update_user_role(actor.id, AdminUpdateRoleRequest(role="USER"), db, actor)
        assert error.value.status_code == 400


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["demote", "deactivate"])
async def test_concurrent_cross_admin_changes_keep_one_active_admin(owned_admins, operation):
    start = asyncio.Event()
    prepared = [asyncio.Event(), asyncio.Event()]

    async def change(index):
        async with AsyncSessionLocal() as db:
            actor = await db.get(User, owned_admins[index])
            prepared[index].set()
            await start.wait()
            try:
                if operation == "demote":
                    await admin.update_user_role(owned_admins[1-index], AdminUpdateRoleRequest(role="USER"), db, actor)
                else:
                    await admin.update_user(owned_admins[1-index], AdminUpdateUserRequest(is_active=False), db, actor)
                return 200
            except HTTPException as error:
                await db.rollback()
                return error.status_code

    tasks = [asyncio.create_task(change(index)) for index in range(2)]
    await asyncio.wait_for(asyncio.gather(*(event.wait() for event in prepared)), timeout=10)
    start.set()
    outcomes = await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
    async with AsyncSessionLocal() as db:
        count = await db.scalar(select(func.count()).select_from(User).where(User.role_global == "ADMIN", User.is_active.is_(True)))
    assert count == 1 and sorted(outcomes) == [200, 403], (count, outcomes)
