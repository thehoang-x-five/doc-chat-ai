"""Private child-process bootstrap for group-research-live.mjs, not an OAuth test.

Uses the approved unique huhuhu owner's existing provider scope without reading
its documents/history or modifying credentials. stdout contains a short-lived
test session and MUST only be captured in memory by the browser driver.
"""
import asyncio
import argparse
import json
import logging
from uuid import UUID, uuid4

from sqlalchemy import select

from app.core.security import create_token_pair
from app.db.models import RefreshToken, User, Workspace, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from app.services.agentic.actor_execution import INDEPENDENT_WORKFLOW_VERSION


async def bootstrap(resume_workspace=None):
    async with AsyncSessionLocal() as db:
        approved = list(await db.scalars(select(Workspace).where(Workspace.name.ilike("huhuhu"))))
        if len(approved) != 1:
            raise RuntimeError("APPROVED_OWNER_NOT_UNIQUE")
        user = await db.get(User, approved[0].owner_id)
        if not user or not user.is_active:
            raise RuntimeError("APPROVED_OWNER_UNAVAILABLE")
        workspace_id, session_id = resume_workspace or uuid4(), uuid4()
        if resume_workspace:
            workspace = await db.get(Workspace, resume_workspace)
            if not workspace or workspace.owner_id != user.id or workspace.name != "Group research E2E 10-11":
                raise RuntimeError("RESUME_FIXTURE_SCOPE_INVALID")
        else:
            db.add(Workspace(id=workspace_id, owner_id=user.id, name="Group research E2E 10-11"))
            await db.flush()
            db.add(WorkspaceUser(workspace_id=workspace_id, user_id=user.id, role="OWNER"))
        pair, token_hash, expires_at = create_token_pair(str(user.id), user.role_global, str(session_id))
        db.add(RefreshToken(id=session_id, user_id=user.id, token_hash=token_hash, expires_at=expires_at,
                            ip_address="127.0.0.1"))
        await db.commit()
        result = {"workspace_id": str(workspace_id), "session_id": str(session_id), "runtime_version": INDEPENDENT_WORKFLOW_VERSION,
                  "access_token": pair.access_token, "refresh_token": pair.refresh_token,
                  "expires_in": pair.expires_in,
                  "user": {"id": str(user.id), "email": user.email, "name": user.full_name or "",
                           "role": "admin" if user.role_global == "ADMIN" else "user",
                           "createdAt": user.created_at.isoformat()}}
    await async_engine.dispose()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=UUID)
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    print(json.dumps(asyncio.run(bootstrap(args.workspace))))
