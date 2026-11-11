"""Seed the historical first-user/workspace fixtures in an isolated review DB only."""
import asyncio
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from app.db.models import User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal


async def main():
    async with AsyncSessionLocal() as db:
        name = await db.scalar(text("SELECT current_database()"))
        if not name.startswith("agent_review_"):
            raise RuntimeError("Review seeding is forbidden outside agent_review_* databases")
        user = UUID("ae000000-0000-4000-8000-000000000001")
        workspace = UUID("ae000000-0000-4000-8000-000000000002")
        await db.execute(insert(User).values(id=user, email="isolated-agent-review@example.test", password_hash="unused").on_conflict_do_nothing())
        await db.execute(insert(Workspace).values(id=workspace, owner_id=user, name="Isolated review fixture").on_conflict_do_nothing())
        await db.execute(insert(WorkspaceUser).values(workspace_id=workspace, user_id=user, role="OWNER").on_conflict_do_nothing())
        await db.commit()
        print("Isolated historical fixture seed ready:", name)


if __name__ == "__main__":
    asyncio.run(main())
