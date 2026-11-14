"""Seed the legacy shared fixtures only in a disposable agent_review_* DB.

Run after Alembic upgrade, before pytest. No provider calls or production data.
The older tests/conftest.py fixtures expect at least one persisted principal and
workspace; returning a random UUID in an empty DB otherwise violates real FKs.
"""
import asyncio
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import text

from app.db.models import User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine


async def bootstrap():
    async with AsyncSessionLocal() as db:
        name = await db.scalar(text("SELECT current_database()"))
        if not name.startswith("agent_review_"):
            raise RuntimeError("Refusing to seed a non-disposable database")
        user_id = uuid5(NAMESPACE_URL, f"thedocai:{name}:fixture-owner")
        workspace_id = uuid5(NAMESPACE_URL, f"thedocai:{name}:fixture-workspace")
        if await db.get(User, user_id) is None:
            db.add(User(id=user_id, email=f"agent-fixture-{user_id}@example.test", password_hash="not-a-login-hash"))
            await db.flush()
        if await db.get(Workspace, workspace_id) is None:
            db.add(Workspace(id=workspace_id, owner_id=user_id, name="Synthetic isolated Agent regression"))
            await db.flush()
        if await db.get(WorkspaceUser, (workspace_id, user_id)) is None:
            db.add(WorkspaceUser(workspace_id=workspace_id, user_id=user_id, role="OWNER"))
        await db.commit()
        print("Isolated fixture owner/workspace ready; no provider calls")
    await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(bootstrap())
