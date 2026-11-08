"""Planner contracts: isolated HTTP app, real PostgreSQL, rolled-back test records."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.api.v1.learning_planner import router
from app.db.models import User, Workspace, WorkspaceUser, LearningTask, LearningCalendarEvent, Notification
from app.db.session import async_engine
from app.schemas.learning_planner import EventCreate, TaskCreate, GoalCreate
from app.services.learner.calendar_recurrence import Timing, expand, parse_instant, zone


def event(**changes):
    return {"title": "Study session", "start": "2026-11-04T02:00:00Z", "end": "2026-11-04T03:00:00Z", "tzid": "Asia/Bangkok", **changes}


@pytest.mark.parametrize("changes", [
    {"title": " "}, {"start": "2026-11-04T02:00:00"}, {"end": "2026-11-04T01:00:00Z"},
    {"tzid": "Not/AZone"}, {"rrule": "FREQ=SECONDLY"}, {"rrule": "FREQ=DAILY;BYHOUR=1,2"},
    {"rrule": "FREQ=DAILY;INTERVAL=0"}, {"rrule": "FREQ=DAILY;COUNT=10001"},
    {"reminders": [-1]}, {"reminders": [10081]}, {"mastery": 1},
    {"all_day": True, "start": "2026-11-04", "end": "2026-11-04"},
])
def test_reject_invalid_event(changes):
    with pytest.raises(ValidationError):
        EventCreate(**event(**changes))


def test_wallclock_dst_and_z_python310():
    model = EventCreate(**event(start="2026-10-30T08:00:00Z", end="2026-10-30T09:00:00Z", tzid="America/New_York", rrule="FREQ=DAILY;COUNT=5"))
    timing = Timing.from_api(all_day=False, start=model.start, end=model.end, tzid=model.tzid, rrule=model.rrule)
    items = list(expand(timing, parse_instant("2026-10-29T00:00:00Z"), parse_instant("2026-11-05T00:00:00Z"), zone("UTC")))
    assert len(items) == 5
    assert [parse_instant(item.start).astimezone(zone("America/New_York")).hour for item in items] == [4] * 5
    assert parse_instant(items[-1].start).hour == 9


@pytest.mark.parametrize("body", [{"title": "", "status": "todo"}, {"title": "x", "status": "fake"}, {"title": "x", "link_kind": "quiz"}, {"title": "x", "user_id": str(uuid4())}])
def test_reject_invalid_work(body):
    with pytest.raises(ValidationError):
        TaskCreate(**body)


@pytest.mark.asyncio
async def test_migration_upgrade_downgrade_in_isolated_schema():
    import importlib.util
    from importlib.metadata import distribution
    from pathlib import Path
    import alembic
    # /app/alembic shadows the installed distribution under pytest's path.
    package_path = str(distribution("alembic").locate_file("alembic"))
    if package_path not in alembic.__path__:
        alembic.__path__.append(package_path)
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import inspect
    schema = "planner_migration_" + uuid4().hex
    def cycle(connection):
        connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        connection.exec_driver_sql(f'SET LOCAL search_path TO "{schema}"')
        connection.exec_driver_sql("CREATE TABLE users (id UUID PRIMARY KEY)")
        connection.exec_driver_sql("CREATE TABLE workspaces (id UUID PRIMARY KEY)")
        spec = importlib.util.spec_from_file_location("planner_migration", Path(__file__).parents[1] / "alembic/versions/add_learning_planner.py")
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            assert set(inspect(connection).get_table_names(schema=schema)) == {"users", "workspaces", "learning_tasks", "learning_calendar_events"}
            migration.downgrade()
            assert set(inspect(connection).get_table_names(schema=schema)) == {"users", "workspaces"}
            migration.upgrade()
            assert len(inspect(connection).get_foreign_keys("learning_calendar_events", schema=schema)) == 4
    async with async_engine.connect() as connection:
        transaction = await connection.begin()
        try:
            await connection.run_sync(cycle)
        finally:
            await transaction.rollback()


@pytest_asyncio.fixture
async def planner():
    async with async_engine.connect() as connection:
        outer = await connection.begin()
        async with AsyncSession(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint") as db:
            users = [User(id=uuid4(), email=f"planner-{uuid4()}@example.invalid", password_hash="not-a-login") for _ in range(3)]
            db.add_all(users)
            await db.flush()
            workspaces = [Workspace(id=uuid4(), name="Planner transaction fixture", owner_id=users[0].id) for _ in range(2)]
            db.add_all(workspaces)
            await db.flush()
            db.add_all([WorkspaceUser(workspace_id=ws.id, user_id=user.id, role="VIEWER") for ws in workspaces for user in users[:2]])
            await db.commit()
            principal = {"user": users[0]}
            app = FastAPI()
            app.include_router(router, prefix="/api/v1")
            async def database():
                yield db
            app.dependency_overrides[get_db] = database
            app.dependency_overrides[get_current_user] = lambda: principal["user"]
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://planner.test/api/v1/learning/planner") as client:
                yield SimpleNamespace(db=db, http=client, principal=principal, users=users, ws=workspaces[0].id, other_ws=workspaces[1].id)
        await outer.rollback()


@pytest.mark.asyncio
async def test_personal_goal_settings_scope_retry_and_conflict(planner):
    p = planner
    url = f"goals?workspace_id={p.ws}"
    body = {"id": str(uuid4()), "title": "Learn evidence-based RAG", "available_minutes_per_day": 35, "target_at": "2026-12-01T16:59:59Z"}
    response = await p.http.post(url, json=body)
    assert response.status_code == 201, response.text
    item = response.json()
    assert "user_id" not in item and item["status"] == "active"
    assert (await p.http.post(url, json=body)).json()["id"] == item["id"]
    one = f"goals/{item['id']}?workspace_id={p.ws}"
    assert (await p.http.post(url, json={**body, "title": "Changed retry"})).status_code == 409
    assert (await p.http.get(one)).json()["title"] == body["title"]
    update = {k: v for k, v in body.items() if k != "id"}
    update.update(title="Revised goal", revision=item["updated_at"] or item["created_at"])
    changed = await p.http.put(one, json=update)
    assert changed.status_code == 200, changed.text
    assert changed.json()["title"] == "Revised goal"
    assert (await p.http.put(one, json=update)).status_code == 409
    p.principal["user"] = p.users[1]
    assert (await p.http.get(one)).status_code == 404
    assert (await p.http.put(one, json=update)).status_code == 404
    assert (await p.http.post(url, json=body)).status_code == 409
    p.principal["user"] = p.users[2]
    assert (await p.http.post(url, json=body)).status_code == 403
    p.principal["user"] = p.users[0]
    assert (await p.http.get(f"goals/{item['id']}?workspace_id={p.other_ws}")).status_code == 404
    assert (await p.http.put(one, json={**update, "mastery": 1})).status_code == 422


@pytest.mark.parametrize("changes", [{"title": " "}, {"title": "a" * 501}, {"available_minutes_per_day": 0}, {"available_minutes_per_day": 1441}, {"available_minutes_per_day": 1.5}, {"available_minutes_per_day": True}, {"target_at": "2026-11-04T10:00:00"}, {"mastery": 1}, {"user_id": str(uuid4())}])
def test_reject_invalid_personal_goal(changes):
    with pytest.raises(ValidationError):
        GoalCreate(**{"title": "Valid goal", **changes})


@pytest.mark.asyncio
async def test_work_crud_acl_retry_versions_pagination(planner):
    p = planner
    url = f"tasks?workspace_id={p.ws}"
    body = {"id": str(uuid4()), "title": "Read sources", "due_date": "2026-11-04"}
    created = await p.http.post(url, json=body)
    assert created.status_code == 201, created.text
    item = created.json()
    assert "user_id" not in item
    assert (await p.http.post(url, json=body)).json()["id"] == item["id"]
    await p.http.post(url, json={"title": "Second task"})
    page = (await p.http.get(url + "&limit=1&offset=1")).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    p.principal["user"] = p.users[1]
    assert (await p.http.get(url)).json()["total"] == 0
    assert (await p.http.put(f"tasks/{item['id']}?workspace_id={p.ws}", json={"title": "takeover", "version": 1})).status_code == 404
    assert (await p.http.post(url, json=body)).status_code == 409
    p.principal["user"] = p.users[2]
    assert (await p.http.get(url)).status_code == 403
    p.principal["user"] = p.users[0]
    assert (await p.http.get(f"tasks?workspace_id={p.other_ws}")).json()["total"] == 0
    update = {"title": "Read sources", "status": "doing", "version": 1}
    assert (await p.http.put(f"tasks/{item['id']}?workspace_id={p.ws}", json=update)).json()["version"] == 2
    assert (await p.http.put(f"tasks/{item['id']}?workspace_id={p.ws}", json=update)).status_code == 409
    assert (await p.http.delete(f"tasks/{item['id']}?workspace_id={p.ws}&version=1")).status_code == 409
    assert (await p.http.delete(f"tasks/{item['id']}?workspace_id={p.ws}&version=2")).status_code == 204
    assert (await p.http.post(url, json={"title": "Bad link", "link_kind": "artifact", "link_id": str(uuid4())})).status_code == 404


@pytest.mark.asyncio
async def test_recurring_override_series_export_and_delete(planner):
    p = planner
    ws = f"workspace_id={p.ws}"
    body = event(id=str(uuid4()), rrule="FREQ=DAILY;COUNT=3", title="Tiếng Việt, nguồn; " * 10, notes="line1\nline2")
    response = await p.http.post(f"events?{ws}", json=body)
    assert response.status_code == 201, response.text
    item = response.json()
    assert (await p.http.post(f"events?{ws}", json=body)).json()["id"] == item["id"]
    query = f"{ws}&start=2026-11-04T00:00:00Z&end=2026-11-08T00:00:00Z&tzid=Asia/Bangkok"
    events = (await p.http.get("calendar?" + query)).json()["events"]
    assert len(events) == 3
    assert events[1]["series_start"] == item["start"]
    key = events[1]["occurrence_key"]
    changed = event(title="Moved only this session", start="2026-11-05T04:00:00Z", end="2026-11-05T05:00:00Z", version=1)
    assert (await p.http.put(f"events/{item['id']}?{ws}&scope=occurrence&occurrence_key={key}", json=changed)).status_code == 200
    events = (await p.http.get("calendar?" + query)).json()["events"]
    assert len(events) == 3 and sum(row["title"] == changed["title"] for row in events) == 1
    assert all(row["version"] == 2 for row in events)
    assert (await p.http.put(f"events/{item['id']}?{ws}&scope=occurrence&occurrence_key=wrong", json=event(version=2))).status_code == 422
    content = (await p.http.get("export?" + query)).json()["content"]
    assert content.count("BEGIN:VEVENT") == 3 and "SUMMARY:Moved only this session" in content
    assert "\\nline2" in content and "\\," in content and "\\;" in content
    assert all(len(line.encode("utf8")) <= 75 for line in content.split("\r\n"))
    assert "DTSTART:20261105T040000Z" in content
    assert (await p.http.delete(f"events/{item['id']}?{ws}&scope=occurrence&occurrence_key={key}&version=2")).status_code == 204
    assert len((await p.http.get("calendar?" + query)).json()["events"]) == 2
    assert (await p.http.put(f"events/{item['id']}?{ws}", json={**body, "version": 3, "id": None})).status_code == 422
    assert (await p.http.put(f"events/{item['id']}?{ws}", json={k: v for k, v in {**body, "version": 3}.items() if k != "id"})).status_code == 200
    assert len((await p.http.get("calendar?" + query)).json()["events"]) == 3
    p.principal["user"] = p.users[1]
    assert (await p.http.get("calendar?" + query)).json()["events"] == []
    assert (await p.http.delete(f"events/{item['id']}?{ws}&version=4")).status_code == 404
    p.principal["user"] = p.users[0]
    assert (await p.http.delete(f"events/{item['id']}?{ws}&version=4")).status_code == 204
    assert await p.db.scalar(select(func.count()).select_from(LearningCalendarEvent).where(LearningCalendarEvent.user_id == p.users[0].id)) == 0
    assert (await p.http.get("calendar?" + query)).json()["events"] == []


@pytest.mark.asyncio
async def test_linked_work_all_day_bounds_and_reminder_dedup(planner):
    p = planner
    ws = f"workspace_id={p.ws}"
    task = (await p.http.post(f"tasks?{ws}", json={"title": "Quiz tomorrow", "due_date": "2026-11-05"})).json()
    body = event(task_id=task["id"], all_day=True, start="2026-11-04", end="2026-11-05")
    created = await p.http.post(f"events?{ws}", json=body)
    assert created.status_code == 201, created.text
    query = f"{ws}&start=2026-11-03T17:00:00Z&end=2026-11-04T17:00:00Z&tzid=Asia/Bangkok"
    data = (await p.http.get("calendar?" + query)).json()
    assert len(data["events"]) == 1 and not data["tasks"]
    ics = (await p.http.get("export?" + query)).json()["content"]
    assert "DTSTART;VALUE=DATE:20261104" in ics and "DTEND;VALUE=DATE:20261105" in ics
    p.principal["user"] = p.users[1]
    assert (await p.http.post(f"events?{ws}", json=body)).status_code == 404
    p.principal["user"] = p.users[0]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    soon = event(start=(now + timedelta(minutes=5)).isoformat(), end=(now + timedelta(minutes=35)).isoformat(), reminders=[10])
    assert (await p.http.post(f"events?{ws}", json=soon)).status_code == 201
    assert (await p.http.post(f"reminders?{ws}")).json()["created"] == 1
    assert (await p.http.post(f"reminders?{ws}")).json()["created"] == 0
    assert await p.db.scalar(select(func.count()).select_from(Notification).where(Notification.recipient_user_id == p.users[0].id, Notification.type == "learning_schedule")) == 1
    assert (await p.http.delete(f"tasks/{task['id']}?{ws}&version=1")).status_code == 204
    await p.db.refresh(await p.db.get(LearningCalendarEvent, UUID(created.json()["id"])))
    assert (await p.http.get("calendar?" + query)).json()["events"][0]["task_id"] is None
    assert (await p.http.get(f"calendar?{ws}&start=2026-01-01T00:00:00Z&end=2026-12-31T00:00:00Z")).status_code == 422
