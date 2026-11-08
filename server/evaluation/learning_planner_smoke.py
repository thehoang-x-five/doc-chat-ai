"""Live HTTP planner smoke. Synthetic account/workspace; always clean up; no AI calls."""
import asyncio
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
from sqlalchemy import delete, select, func
from app.core.security import create_access_token
from app.db.models import User, Workspace, WorkspaceUser, RefreshToken, LearningTask, LearningCalendarEvent
from app.db.session import AsyncSessionLocal, async_engine


async def main():
    uid, ws, sid = uuid4(), uuid4(), uuid4()
    checks = []
    async with AsyncSessionLocal() as db:
        try:
            db.add(User(id=uid, email=f"planner-smoke-{uid}@example.invalid", password_hash="not-a-password", full_name="Planner smoke", is_active=True))
            await db.flush()
            db.add(Workspace(id=ws, name="Temporary planner smoke", owner_id=uid))
            await db.flush()
            db.add_all([WorkspaceUser(user_id=uid, workspace_id=ws, role="OWNER"), RefreshToken(id=sid, user_id=uid, token_hash="smoke-not-reusable", expires_at=datetime.now(timezone.utc) + timedelta(minutes=10))])
            await db.commit()
            token = create_access_token(str(uid), "USER", str(sid))
            async with httpx.AsyncClient(base_url="http://127.0.0.1:8000/api/v1/learning/planner", headers={"Authorization": f"Bearer {token}"}, timeout=30) as client:
                query = f"workspace_id={ws}"
                response = await client.post("tasks?" + query, json={"title": "Temporary study work", "due_date": "2026-11-04"})
                assert response.status_code == 201, (response.status_code, response.text)
                task = response.json()
                checks.append("authenticated task persisted")
                assert (await client.get("tasks?" + query)).json()["total"] == 1
                response = await client.post("events?" + query, json={"title": "Temporary weekly session", "start": "2026-11-04T02:00:00Z", "end": "2026-11-04T03:00:00Z", "tzid": "Asia/Bangkok", "rrule": "FREQ=WEEKLY;COUNT=2", "task_id": task["id"]})
                assert response.status_code == 201, response.text
                event = response.json()
                window = query + "&start=2026-11-03T00:00:00Z&end=2026-11-15T00:00:00Z"
                assert len((await client.get("calendar?" + window)).json()["events"]) == 2
                checks.append("recurrence and task link served by live API")
                assert (await client.get("export?" + window)).json()["content"].count("BEGIN:VEVENT") == 2
                checks.append("ICS served")
                response = await client.put(f"tasks/{task['id']}?{query}", json={"title": "Completed smoke", "status": "done", "version": 1})
                assert response.status_code == 200, response.text
                assert (await client.put(f"tasks/{task['id']}?{query}", json={"title": "Stale", "version": 1})).status_code == 409
                checks.append("version conflict rejected")
                assert (await client.delete(f"events/{event['id']}?{query}&version=1")).status_code == 204
                assert (await client.delete(f"tasks/{task['id']}?{query}&version=2")).status_code == 204
                assert (await client.get("tasks?" + query)).json()["total"] == 0
                checks.append("HTTP deletes verified")
                assert (await client.get("tasks?" + query, headers={"Authorization": "Bearer invalid"})).status_code == 401
                checks.append("invalid session rejected")
        finally:
            await db.rollback()
            await db.execute(delete(Workspace).where(Workspace.id == ws))
            await db.execute(delete(User).where(User.id == uid))
            await db.commit()
            for model in [User, Workspace, LearningTask, LearningCalendarEvent]:
                predicate = model.id == (ws if model == Workspace else uid) if model in [User, Workspace] else model.user_id == uid
                assert await db.scalar(select(func.count()).select_from(model).where(predicate)) == 0
    await async_engine.dispose()
    print(json.dumps({"status": "PASS", "checks": checks, "temporary_records_removed": True, "ai_calls": 0}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
