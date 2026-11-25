from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
import sqlalchemy as sa

from app.services.conversation.execution_exporter import ExecutionExporter, safe_event
from app.services.conversation.turn_observability import ExecutionError


def payload(**changes):
    value = {"schema_version": "turn-execution:v1", "event": "execution_finished",
        "trace_id": uuid4().hex, "span_id": uuid4().hex, "parent_span_id": None,
        "surface": "group", "operation": "completion", "status": "succeeded",
        "error_code": "none", "duration_ms": 123.0}
    return value | changes


def event(**changes):
    return safe_event(payload(**changes), instance_id=uuid4().hex, started_at=datetime.now(timezone.utc))


def health(instance=None):
    return {"instance_id": instance or uuid4().hex, "queued": 0, "dropped": 0, "write_failures": 0}


@pytest.mark.parametrize("changes", [
    {"prompt": "PRIVATE"}, {"trace_id": "private-content"}, {"span_id": "PRIVATE"},
    {"parent_span_id": "PRIVATE"}, {"surface": "private-tenant"}, {"operation": "secret-tool"},
    {"duration_ms": float("nan")}, {"duration_ms": float("inf")}, {"duration_ms": True},
    {"duration_ms": -1}, {"duration_ms": 86400001}, {"status": "failed"},
    {"error_code": "PRIVATE"}, {"event": "private-event"}, {"trace_id": "-" * 36},
])
def test_private_or_invalid_envelopes_rejected(changes):
    with pytest.raises((ValueError, TypeError)):
        safe_event(payload(**changes), instance_id=uuid4().hex, started_at=datetime.now(timezone.utc))


@pytest.mark.parametrize("code", list(ExecutionError))
def test_finite_outcomes(code):
    status = "succeeded" if code == ExecutionError.NONE else "cancelled" if code.value in {"cancelled", "interrupted"} else "failed"
    row = event(error_code=code.value, status=status)
    assert row["status"] == status and "prompt" not in row


def test_nonblocking_bounded_export_and_drop_is_counted():
    exporter = ExecutionExporter(capacity=2)
    for _ in range(8):
        exporter.offer(payload(), started_at=datetime.now(timezone.utc))
    assert exporter.queue.qsize() == 2 and exporter.dropped == 6


def test_failed_writer_never_retries_business_action():
    calls = []
    def fail(events, health):
        calls.append(len(events))
        raise RuntimeError("PRIVATE-DB")
    exporter = ExecutionExporter(writer_factory=lambda: fail, capacity=8, interval=.01)
    exporter.offer(payload(), started_at=datetime.now(timezone.utc))
    exporter.start()
    deadline = time.monotonic() + 2
    while exporter.dropped < 1 and time.monotonic() < deadline:
        time.sleep(.01)
    assert exporter.dropped == 1 and exporter.write_failures >= 3
    assert exporter.close()
    assert exporter.queue.unfinished_tasks == 0


def test_terminal_replay_late_start_and_foreign_collision(store):
    module = store.module
    finished = event()
    started = finished | {"status": "running", "error_code": "none", "finished_at": None, "duration_ms": None}
    with store.engine.begin() as connection:
        module.persist_batch(connection, [finished, started, finished, finished | {"trace_id": uuid4().hex}], health())
        rows = list(connection.execute(sa.select(module.SPAN)).mappings())
    assert len(rows) == 1 and rows[0]["status"] == "succeeded"
    assert rows[0]["trace_id"] == finished["trace_id"]


def test_simultaneous_writers_only_one_span_and_terminal_stays(store):
    module = store.module
    row = event()
    def write(_):
        with store.engine.begin() as connection:
            module.persist_batch(connection, [row], health())
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(write, range(12)))
    with store.engine.connect() as connection:
        assert connection.scalar(sa.select(sa.func.count()).select_from(module.SPAN)) == 1


def test_committed_receipts_survive_process_exit_and_distinct_instances(store):
    script = Path(__file__).with_name("emit_fixture.py")
    env = os.environ | {"EXECUTION_TEST_SCHEMA": store.schema, "AI_EXECUTION_STORE_ENABLED": "false"}
    for _ in range(2):
        result = subprocess.run([sys.executable, str(script)], env=env, capture_output=True, text=True, timeout=20)
        assert result.returncode == 0, result.stderr
    with store.engine.connect() as connection:
        assert connection.scalar(sa.select(sa.func.count()).select_from(store.module.SPAN)) == 6
        assert connection.scalar(sa.select(sa.func.count()).select_from(store.module.INSTANCE)) == 2
        assert connection.scalar(sa.select(sa.func.count()).select_from(store.module.SPAN)
            .where(store.module.SPAN.c.status == "succeeded")) == 6


def test_window_alerts_idempotent_ack_stable_and_insufficient_samples(store):
    module = store.module
    now = datetime.now(timezone.utc)
    boundary = datetime.fromtimestamp(int(now.timestamp()) // 300 * 300, timezone.utc)
    start = boundary - timedelta(minutes=4)
    rows = [event(status="failed", error_code="timeout", duration_ms=100000) | {"started_at": start} for _ in range(10)]
    with store.engine.begin() as connection:
        module.persist_batch(connection, rows, health())
        module.evaluate_alerts(connection, store.settings, now=now)
        alerts = list(connection.execute(sa.select(module.ALERT)).mappings())
        assert {row["kind"] for row in alerts} == {"error_rate", "latency_p95"}
        ack = now - timedelta(seconds=10)
        connection.execute(sa.update(module.ALERT).values(acknowledged_at=ack))
        module.evaluate_alerts(connection, store.settings, now=now)
        assert connection.scalar(sa.select(sa.func.count()).select_from(module.ALERT)) == 2
        assert connection.scalar(sa.select(module.ALERT.c.acknowledged_at).limit(1)) == ack
        connection.execute(module.ALERT.delete())
        connection.execute(module.SPAN.delete().where(module.SPAN.c.span_id == rows[0]["span_id"]))
        module.evaluate_alerts(connection, store.settings, now=now)
        assert connection.scalar(sa.select(sa.func.count()).select_from(module.ALERT)) == 0


def test_retention_prunes_only_expired_diagnostics_and_records_counts(store):
    module = store.module
    now = datetime.now(timezone.utc)
    recent, old = event(), event() | {"started_at": now - timedelta(days=31)}
    with store.engine.begin() as connection:
        connection.execute(sa.text("CREATE TABLE protected_user_notes (content TEXT)"))
        connection.execute(sa.text("INSERT INTO protected_user_notes VALUES ('keep exactly')"))
        module.persist_batch(connection, [recent, old], health(), now=now)
        module.maintain_store(connection, store.settings, now=now)
        module.maintain_store(connection, store.settings, now=now)
        assert connection.scalar(sa.select(sa.func.count()).select_from(module.SPAN)) == 1
        audit = connection.execute(sa.select(module.MAINTENANCE)).mappings().one()
        assert audit["spans_deleted"] == 1
        assert connection.scalar(sa.text("SELECT content FROM protected_user_notes")) == "keep exactly"


@pytest.mark.asyncio
async def test_actual_routes_admin_boundaries_pagination_and_ack(store):
    from fastapi import FastAPI, HTTPException
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from app.api.deps import get_current_user, get_db
    from app.api.v1.execution_diagnostics import router
    from app.services.conversation import execution_store
    engine = create_async_engine(store.url, connect_args={"server_settings": {"search_path": store.schema}})
    sessions = async_sessionmaker(engine)
    app = FastAPI()
    app.include_router(router, prefix="/admin")
    actor = {"role": None}
    async def user():
        if actor["role"] is None:
            raise HTTPException(401)
        return SimpleNamespace(role_global=actor["role"])
    async def db():
        async with sessions() as session:
            yield session
    app.dependency_overrides[get_current_user] = user
    app.dependency_overrides[get_db] = db
    rows = [event() for _ in range(3)]
    with store.engine.begin() as connection:
        execution_store.persist_batch(connection, rows, health())
        connection.execute(execution_store.ALERT.insert().values(alert_key="fixture-alert",
            window_start=datetime.now(timezone.utc), surface="group", operation="completion",
            kind="error_rate", observed=.5, threshold=.25, sample_count=10))
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            for role, code in [(None, 401), ("USER", 403)]:
                actor["role"] = role
                for path in ["/summary", "/spans", "/traces/" + rows[0]["trace_id"]]:
                    assert (await client.get("/admin/ai-execution" + path)).status_code == code
                assert (await client.post("/admin/ai-execution/alerts/guess/ack")).status_code == code
            actor["role"] = "ADMIN"
            response = await client.get("/admin/ai-execution/summary")
            assert response.status_code == 200, response.text
            assert response.headers["cache-control"] == "no-store"
            assert response.json()["scope"] == "central" and response.json()["quality_score"] is None
            page = (await client.get("/admin/ai-execution/spans?limit=2")).json()
            assert len(page["items"]) == 2 and page["next_offset"] == 2
            assert len((await client.get("/admin/ai-execution/spans?limit=2&offset=2")).json()["items"]) == 1
            assert len((await client.get("/admin/ai-execution/traces/" + rows[0]["trace_id"])).json()["items"]) == 1
            assert (await client.get("/admin/ai-execution/summary?surface=PRIVATE")).status_code == 422
            assert (await client.get("/admin/ai-execution/summary?minutes=999999")).status_code == 422
            assert (await client.get("/admin/ai-execution/traces/not-a-trace")).status_code == 422
            assert (await client.get("/admin/ai-execution/traces/" + uuid4().hex)).status_code == 404
            assert (await client.post("/admin/ai-execution/alerts/guess/ack")).status_code == 404
            first = await client.post("/admin/ai-execution/alerts/fixture-alert/ack")
            again = await client.post("/admin/ai-execution/alerts/fixture-alert/ack")
            assert first.status_code == again.status_code == 200
            assert first.json() == again.json() and first.headers["cache-control"] == "no-store"
            actor["role"] = "USER"
            assert (await client.post("/admin/ai-execution/alerts/fixture-alert/ack")).status_code == 403
    finally:
        await engine.dispose()


def test_migration_roundtrip_and_loss_refusal(store):
    import alembic
    from importlib.metadata import distribution
    package = str(distribution("alembic").locate_file("alembic"))
    if package not in alembic.__path__:
        alembic.__path__.append(package)
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    path = Path(__file__).resolve().parents[2] / "alembic/versions/add_central_execution_telemetry.py"
    spec = importlib.util.spec_from_file_location("execution_migration_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with store.engine.begin() as connection:
        for table in (store.module.MAINTENANCE, store.module.ALERT, store.module.INSTANCE, store.module.SPAN):
            table.drop(connection)
        module.op = Operations(MigrationContext.configure(connection))
        module.upgrade()
        assert connection.scalar(sa.text("SELECT to_regclass('ai_execution_spans')")) is not None
        store.module.persist_batch(connection, [event()], health())
        with pytest.raises(RuntimeError, match="explicitly remove"):
            module.downgrade()
        connection.execute(store.module.SPAN.delete())
        connection.execute(store.module.INSTANCE.delete())
        module.downgrade()
        assert connection.scalar(sa.text("SELECT to_regclass('ai_execution_spans')")) is None
        module.upgrade()
