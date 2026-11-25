"""Real PostgreSQL task leases and public receipts; no live model or tools."""
import asyncio
from datetime import timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select, update

from app.api.deps import get_current_user
from app.api.v1.agent_runs import router
from app.db.models import AgentRun, AgentTeamTask, AgentTeamTaskAttempt, Conversation, WorkflowOutbox, WorkspaceUser
from app.db.session import AsyncSessionLocal
from app.services.agentic.actor_execution import AgentActor, IndependentAgentExecution, ACTOR_WORKFLOW_VERSION, INDEPENDENT_WORKFLOW_VERSION
from app.services.agentic.contracts import RunBudget
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.team_task_store import TeamTaskRepository, now, task_snapshot, validate_task_lease
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors


async def prepare(scope, db, *, third=False):
    from tests.agentic.test_parallel_team import team
    _, context = await (team(scope, db) if third else actors(scope, db))
    runtime = IndependentAgentExecution(db, context=context, question="Practice", budget=RunBudget(max_input_tokens=32000))
    await runtime.repository.create_run(context=context, goal="Practice", plan=[], budget=runtime.budget,
        provenance=runtime.provenance(INDEPENDENT_WORKFLOW_VERSION), trace_id=runtime.trace_id)
    lead = AgentActor(runtime, runtime.coordinator, "Coordinate", (), None)
    await start(runtime, lead)
    task_id = uuid4()
    worker = AgentActor(runtime, next(a for a in runtime.members.values() if a.agent_id != lead.agent.agent_id),
        "Private task", (lead.agent.agent_id,), str(task_id))
    await start(runtime, worker)
    root = await runtime.repository._locked_run(context.run_id)
    row = {"id": str(task_id), "kind": "request", "author": lead.agent.public_identity(),
        "recipient_id": str(worker.agent.agent_id), "content": "PRIVATE-GOAL"}
    descriptor = {"key": "first", "title": "PRIVATE-TITLE", "expected_output": "PRIVATE-OUTPUT", "depends_on": []}
    await TeamTaskRepository(db).declare(root, lead.context, row, descriptor)
    await db.commit()
    return SimpleNamespace(runtime=runtime, root_id=root.id, lead=lead, worker=worker, row=row,
        descriptor=descriptor, task_id=task_id)


async def start(runtime, actor):
    await runtime.repository.create_run(context=actor.context, goal=actor.task, plan=[], budget=runtime.budget,
        provenance=runtime.provenance(ACTOR_WORKFLOW_VERSION), trace_id=runtime.trace_id)
    await actor.checkpoint()


async def claim(db, fixture):
    root = await AgentRunRepository(db)._locked_run(fixture.root_id)
    token = await TeamTaskRepository(db).claim(root, fixture.worker.context, fixture.task_id)
    fixture.worker.context.team_task_id = fixture.task_id
    fixture.worker.context.team_lease_token = token
    await db.commit()
    return token


async def publish(db, fixture, *, kind="response", persist=True):
    root = await AgentRunRepository(db)._locked_run(fixture.root_id)
    row = {"id": str(uuid4()), "kind": kind, "reply_to": str(fixture.task_id),
        "author": fixture.worker.agent.public_identity(), "actor_run_id": str(fixture.worker.run_id),
        "content": "Public result"}
    event, outbox = AgentRunRepository(db)._new_event(root, "agent_message", row)
    if persist:
        db.add(outbox)
        await db.flush([outbox])
    return root, row, event


@pytest.mark.asyncio
async def test_declaration_is_immutable_idempotent_and_root_scoped(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    repo = TeamTaskRepository(db_session)
    assert (await repo.declare(root, f.lead.context, f.row, f.descriptor)).id == f.task_id
    with pytest.raises(ValueError, match="CONFLICT"):
        await repo.declare(root, f.lead.context, {**f.row, "content": "Changed"}, f.descriptor)
    foreign = f.lead.context.model_copy(update={"workspace_id": agent_scope.workspaces[1]})
    with pytest.raises(ValueError, match="SCOPE_CHANGED"):
        await repo.declare(root, foreign, f.row, f.descriptor)


@pytest.mark.asyncio
async def test_two_sessions_can_never_claim_same_task(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    second = AgentActor(f.runtime, f.worker.agent, "Duplicate", (), str(f.task_id))
    await start(f.runtime, second)
    async def attempt(context):
        async with AsyncSessionLocal() as db:
            root = await AgentRunRepository(db)._locked_run(f.root_id)
            try:
                token = await TeamTaskRepository(db).claim(root, context, f.task_id)
                await db.commit()
                return token
            except ValueError as exc:
                await db.rollback()
                return str(exc)
    results = await asyncio.wait_for(asyncio.gather(attempt(f.worker.context), attempt(second.context)), 10)
    assert sum(isinstance(value, UUID) for value in results) == 1
    assert "AGENT_TEAM_TASK_ALREADY_CLAIMED" in results
    assert await db_session.scalar(select(func.count()).select_from(AgentTeamTaskAttempt)
        .where(AgentTeamTaskAttempt.task_id == f.task_id)) == 1


@pytest.mark.asyncio
async def test_claim_replay_keeps_token_and_original_root_deadline(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    token = await claim(db_session, f)
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    repo = TeamTaskRepository(db_session)
    assert await repo.claim(root, f.worker.context, f.task_id) == token
    attempt = await repo.attempt(await repo.task(root, f.task_id), f.worker.context)
    assert attempt.lease_expires_at == root.created_at + timedelta(seconds=root.budget_json["timeout_seconds"] + 30)
    assert root.budget_json["max_input_tokens"] == 32000


@pytest.mark.asyncio
async def test_coordinator_cannot_claim_worker_task(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    with pytest.raises(ValueError, match="CLAIM_DENIED"):
        await TeamTaskRepository(db_session).claim(root, f.lead.context, f.task_id)


@pytest.mark.asyncio
async def test_internal_completion_does_not_complete_task_or_dependency(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    repo = TeamTaskRepository(db_session)
    await repo.activity(root, f.worker.context, str(f.task_id), "completed")
    await db_session.commit()
    task = await db_session.get(AgentTeamTask, f.task_id, populate_existing=True)
    assert task.status == "running" and task.phase == "result_ready"
    assert task.result_event_id is None
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    dependent_id = uuid4()
    dependent = AgentActor(f.runtime, f.worker.agent, "Next", (), str(dependent_id))
    await db_session.rollback()
    await start(f.runtime, dependent)
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    await repo.declare(root, f.lead.context, {**f.row, "id": str(dependent_id)},
        {**f.descriptor, "key": "next", "depends_on": [str(f.task_id)]})
    await db_session.commit()
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    with pytest.raises(ValueError, match="DEPENDENCY_NOT_READY"):
        await repo.claim(root, dependent.context, dependent_id)


@pytest.mark.asyncio
async def test_forged_envelope_without_outbox_cannot_complete(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    root, row, event = await publish(db_session, f, persist=False)
    with pytest.raises(ValueError, match="RESULT_NOT_PUBLISHED"):
        await TeamTaskRepository(db_session).record_result(root, f.worker.context, row, event)
    await db_session.rollback()
    assert (await db_session.get(AgentTeamTask, f.task_id)).status == "running"


@pytest.mark.asyncio
@pytest.mark.parametrize("kind,status", [("response", "completed"), ("question", "waiting_human")])
async def test_result_and_outbox_commit_together_and_receipt_is_idempotent(agent_scope, db_session, kind, status):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    root, row, event = await publish(db_session, f, kind=kind)
    assert await TeamTaskRepository(db_session).record_result(root, f.worker.context, row, event)
    await db_session.commit()
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    assert not await TeamTaskRepository(db_session).record_result(root, f.worker.context, row, event)
    task = await db_session.get(AgentTeamTask, f.task_id)
    attempt = await db_session.scalar(select(AgentTeamTaskAttempt).where(AgentTeamTaskAttempt.task_id == f.task_id))
    assert task.status == attempt.status == status
    assert task.result_event_id == event.event_id
    assert await db_session.scalar(select(WorkflowOutbox.event_id).where(WorkflowOutbox.event_id == task.result_event_id))


@pytest.mark.asyncio
async def test_publication_rollback_rolls_back_result_and_outbox(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    root, row, event = await publish(db_session, f)
    await TeamTaskRepository(db_session).record_result(root, f.worker.context, row, event)
    event_id = event.event_id
    await db_session.rollback()
    assert (await db_session.get(AgentTeamTask, f.task_id)).status == "running"
    assert await db_session.get(WorkflowOutbox, event_id) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["token", "actor", "expired", "cancelled"])
async def test_invalid_lease_fences_dispatch(agent_scope, db_session, fault):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    context = f.worker.context
    if fault == "token":
        context = context.model_copy(update={"team_lease_token": uuid4()})
    elif fault == "actor":
        context = context.model_copy(update={"run_id": uuid4()})
    elif fault == "expired":
        await db_session.execute(update(AgentTeamTaskAttempt).where(AgentTeamTaskAttempt.task_id == f.task_id)
            .values(lease_expires_at=now() - timedelta(seconds=1)))
        await db_session.commit()
    else:
        await AgentRunRepository(db_session).cancel_run(f.root_id)
    with pytest.raises(ValueError):
        await validate_task_lease(db_session, context)


@pytest.mark.asyncio
@pytest.mark.parametrize("terminal,status", [("cancel", "cancelled"), ("fail", "failed"), ("interrupt", "interrupted")])
async def test_root_terminal_closes_attempt_child_and_json_board(agent_scope, db_session, terminal, status):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    repo = AgentRunRepository(db_session)
    if terminal == "cancel":
        await repo.cancel_run(f.root_id)
    else:
        await repo.fail_run(f.root_id, "AGENT_PROCESS_INTERRUPTED" if terminal == "interrupt" else "TEST_FAILED")
    async with AsyncSessionLocal() as observer:
        task = await observer.get(AgentTeamTask, f.task_id)
        attempt = await observer.scalar(select(AgentTeamTaskAttempt).where(AgentTeamTaskAttempt.task_id == f.task_id))
        child = await observer.get(AgentRun, f.worker.run_id)
        assert task.status == attempt.status == status
        assert child.status == ("cancelled" if terminal == "cancel" else "failed")
        assert attempt.completed_at and task.completed_at


@pytest.mark.asyncio
async def test_stop_keeps_completed_task_result(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    root, row, event = await publish(db_session, f)
    await TeamTaskRepository(db_session).record_result(root, f.worker.context, row, event)
    await db_session.commit()
    await AgentRunRepository(db_session).cancel_run(f.root_id)
    task = await db_session.get(AgentTeamTask, f.task_id, populate_existing=True)
    assert task.status == "completed" and task.result_event_id == event.event_id


@pytest.mark.asyncio
async def test_expired_lease_reconciles_recent_root_without_replaying(agent_scope, db_session, monkeypatch):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    await db_session.execute(update(AgentTeamTaskAttempt).where(AgentTeamTaskAttempt.task_id == f.task_id)
        .values(lease_expires_at=now() - timedelta(seconds=1)))
    await db_session.commit()
    queued = []
    monkeypatch.setattr("app.queue.tasks.agentic.resume_agent_run.apply_async", lambda *a, **kw: queued.append((a, kw)))
    assert await AgentRunRepository(db_session).reconcile_stale_runs(cutoff=now() - timedelta(hours=1)) == 1
    task = await db_session.get(AgentTeamTask, f.task_id, populate_existing=True)
    assert task.status == "interrupted" and not queued


@pytest.mark.asyncio
async def test_stale_child_does_not_interrupt_healthy_root(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    await db_session.execute(update(AgentRun).where(AgentRun.id == f.worker.run_id)
        .values(updated_at=now() - timedelta(hours=2)))
    await db_session.commit()
    assert await AgentRunRepository(db_session).reconcile_stale_runs(cutoff=now() - timedelta(hours=1)) == 0
    assert (await db_session.get(AgentTeamTask, f.task_id, populate_existing=True)).status == "running"


@pytest.mark.asyncio
async def test_task_endpoint_owner_acl_legacy_and_metadata_only(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    app = agent_scope.client._transport.app
    app.include_router(router)
    path = f"/agent-runs/{f.root_id}/tasks"
    result = await agent_scope.client.get(path)
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    payload = result.json()
    assert payload["storage"] == "sql" and payload["automatic_replay"] is False and payload["durable_execution"] is False
    assert len(payload["items"]) == 1 and len(payload["items"][0]["attempts"]) == 1
    for secret in ("PRIVATE-", "lease_token", "execution_context", "history", "tool_input"):
        assert secret not in result.text
    assert (await agent_scope.client.get(path, params={"limit": 65})).status_code == 422
    assert (await agent_scope.client.get(f"/agent-runs/{uuid4()}/tasks")).status_code == 404
    assert (await agent_scope.client.get(f"/agent-runs/{f.worker.run_id}/tasks")).status_code == 409
    for user in agent_scope.users[1:]:
        agent_scope.current["id"] = user
        assert (await agent_scope.client.get(path)).status_code == 404
    agent_scope.current["id"] = agent_scope.users[0]
    app.dependency_overrides.pop(get_current_user)
    assert (await agent_scope.client.get(path)).status_code == 401
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=agent_scope.users[0])
    await db_session.execute(delete(WorkspaceUser).where(WorkspaceUser.workspace_id == agent_scope.workspaces[0],
        WorkspaceUser.user_id == agent_scope.users[0]))
    await db_session.commit()
    assert (await agent_scope.client.get(path)).status_code == 404


@pytest.mark.asyncio
async def test_legacy_snapshot_never_backfills_and_deleted_room_is_hidden(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    root.state_json = {k: v for k, v in root.state_json.items() if k != "team_task_store"}
    await db_session.commit()
    snap = await task_snapshot(db_session, root)
    assert snap["storage"] == "legacy_json" and snap["items"] == []
    agent_scope.client._transport.app.include_router(router)
    await db_session.execute(update(Conversation).where(Conversation.id == agent_scope.conversation).values(deleted_at=now()))
    await db_session.commit()
    assert (await agent_scope.client.get(f"/agent-runs/{f.root_id}/tasks")).status_code == 404

@pytest.mark.asyncio
async def test_dependency_requires_actual_correlated_public_receipt(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    dependent_id = uuid4()
    dependent = AgentActor(f.runtime, f.worker.agent, "Next", (), str(dependent_id))
    await start(f.runtime, dependent)
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    repo = TeamTaskRepository(db_session)
    await repo.declare(root, f.lead.context, {**f.row, "id": str(dependent_id)},
        {**f.descriptor, "key": "next", "depends_on": [str(f.task_id)]})
    await db_session.commit()
    # A fabricated completed flag/reference alone is insufficient.
    await db_session.execute(update(AgentTeamTask).where(AgentTeamTask.id == f.task_id)
        .values(status="completed", result_exchange_id=uuid4(), result_event_id=uuid4()))
    await db_session.commit()
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    with pytest.raises(ValueError, match="DEPENDENCY_NOT_READY"):
        await repo.claim(root, dependent.context, dependent_id)
    await db_session.rollback()
    await db_session.execute(update(AgentTeamTask).where(AgentTeamTask.id == f.task_id)
        .values(status="running", result_exchange_id=None, result_event_id=None))
    await db_session.commit()
    root, row, event = await publish(db_session, f)
    await repo.record_result(root, f.worker.context, row, event)
    await db_session.commit()
    root = await AgentRunRepository(db_session)._locked_run(f.root_id)
    assert isinstance(await repo.claim(root, dependent.context, dependent_id), UUID)


@pytest.mark.asyncio
async def test_stop_and_publication_serialize_without_late_result(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    async with AsyncSessionLocal() as stopper:
        await AgentRunRepository(stopper).cancel_run(f.root_id)
    with pytest.raises(ValueError, match="SCOPE_CHANGED"):
        root, row, event = await publish(db_session, f)
        await TeamTaskRepository(db_session).record_result(root, f.worker.context, row, event)
    await db_session.rollback()
    assert (await db_session.get(AgentTeamTask, f.task_id)).result_event_id is None


@pytest.mark.asyncio
async def test_task_schema_roundtrip_and_downgrade_refuses_data(monkeypatch):
    import importlib.util
    from pathlib import Path
    import sqlalchemy as sa
    from sqlalchemy.dialects.postgresql import UUID as PGUUID
    from sqlalchemy.schema import CreateSchema
    # The repository has a local alembic package; load installed submodules.
    import alembic
    from importlib.metadata import distribution
    package = str(distribution("alembic").locate_file("alembic"))
    if package not in alembic.__path__:
        alembic.__path__.append(package)
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    schema = "team_task_migration_" + uuid4().hex
    def roundtrip(connection):
        connection.execute(CreateSchema(schema))
        quoted = connection.dialect.identifier_preparer.quote(schema)
        connection.execute(sa.text(f"SET LOCAL search_path TO {quoted}"))
        baseline = sa.MetaData()
        runs = sa.Table("agent_runs", baseline, sa.Column("id", PGUUID(as_uuid=True), primary_key=True))
        marker = sa.Table("legacy_marker", baseline, sa.Column("id", sa.Integer(), primary_key=True))
        baseline.create_all(connection)
        run_id = uuid4()
        connection.execute(runs.insert().values(id=run_id))
        connection.execute(marker.insert().values(id=7))
        before = set(sa.inspect(connection).get_table_names(schema=schema))
        path = Path(__file__).resolve().parents[2] / "alembic/versions/add_agent_team_task_store.py"
        spec = importlib.util.spec_from_file_location("team_task_migration_under_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        monkeypatch.setattr(module, "op", Operations(MigrationContext.configure(connection)))
        module.upgrade()
        assert set(sa.inspect(connection).get_table_names(schema=schema)) == before | {
            "agent_team_tasks", "agent_team_task_attempts"}
        assert connection.scalar(sa.select(marker.c.id)) == 7
        connection.execute(sa.text("""INSERT INTO agent_team_tasks
            (id, root_run_id, requester_id, title, goal, expected_output, status, phase, revision)
            VALUES (:id, :root, :requester, 'Task', 'Work', 'Output', 'queued', 'queued', 1)"""),
            {"id": uuid4(), "root": run_id, "requester": uuid4()})
        with pytest.raises(RuntimeError, match="Export"):
            module.downgrade()
        connection.execute(runs.delete())
        assert connection.scalar(sa.text("SELECT count(*) FROM agent_team_tasks")) == 0
        module.downgrade()
        assert set(sa.inspect(connection).get_table_names(schema=schema)) == before
        assert connection.scalar(sa.select(marker.c.id)) == 7
    async with AsyncSessionLocal() as db:
        connection = await db.connection()
        try:
            await connection.run_sync(roundtrip)
        finally:
            await db.rollback()

@pytest.mark.asyncio
async def test_deferred_peer_delivery_survives_completed_sender_without_renewal(agent_scope, db_session, monkeypatch):
    import json
    from unittest.mock import AsyncMock
    from app.services.agentic.team_scheduler import TeamTask
    f = await prepare(agent_scope, db_session, third=True)
    await claim(db_session, f)
    target = next(member for member in f.runtime.members.values()
        if member.agent_id not in {f.worker.agent.agent_id, f.lead.agent.agent_id})
    source = await f.runtime.message(f.worker, "Suggest another example.", "message", recipient=target.agent_id)
    root, row, event = await publish(db_session, f)
    await TeamTaskRepository(db_session).record_result(root, f.worker.context, row, event)
    await db_session.commit()
    await AgentRunRepository(db_session).complete_run(f.worker.run_id, status="completed",
        answer_summary="Done", evidence_count=0, usage={})
    with pytest.raises(ValueError, match="LEASE_LOST"):
        await validate_task_lease(db_session, f.worker.context)
    await db_session.rollback()
    f.runtime.context_bundle = SimpleNamespace(receipt=lambda: {"items": []})
    scheduler = f.runtime.team_scheduler
    scheduler.tasks[str(f.task_id)] = TeamTask(str(f.task_id), "first", "Original", "Work", "Output",
        f.worker.agent.agent_id, [], f.lead, state="completed", owner=f.worker.agent.agent_id)
    model = AsyncMock(return_value=(json.dumps({"action": "finish", "content": "Check your solution independently."}),
        "fixture", "fixture-text"))
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=model))
    try:
        assert await scheduler.wake(f.worker, target.agent_id, source["content"], source["id"]) == "followup_queued"
        result = await asyncio.wait_for(scheduler.next_results(), 30)
        assert result["results"][0]["success"] and result["results"][0]["state"] == "completed", result
    finally:
        await scheduler.close()
    followup = next(row for row in f.runtime.transcript if row.get("source_message_id"))
    assert source["id"] == followup["source_message_id"] and source["author"] == followup["author"]
    assert source["recipient_id"] == followup["recipient_id"]
    assert f.runtime.tracker.usage.input_tokens <= 32000 and model.await_count == 1
    async with AsyncSessionLocal() as observer:
        tasks = list(await observer.scalars(select(AgentTeamTask).where(AgentTeamTask.root_run_id == f.root_id)))
        assert len(tasks) == 2 and all(row.status == "completed" for row in tasks)
        attempts = list(await observer.scalars(select(AgentTeamTaskAttempt).where(
            AgentTeamTaskAttempt.task_id.in_([row.id for row in tasks]))))
        assert len(attempts) == 2 and len({row.lease_token for row in attempts}) == 2


@pytest.mark.asyncio
async def test_deferred_delivery_rejects_unpublished_source(agent_scope, db_session):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    with pytest.raises(ValueError, match="WAKEUP_NOT_PUBLISHED"):
        await f.runtime.message(f.worker, "Invented follow-up", "request",
            recipient=f.lead.agent.agent_id, task_descriptor=f.descriptor, wakeup_message_id=uuid4())

@pytest.mark.asyncio
async def test_failed_publication_never_leaks_into_live_transcript(agent_scope, db_session, monkeypatch):
    f = await prepare(agent_scope, db_session)
    await claim(db_session, f)
    f.runtime.context_bundle = SimpleNamespace(receipt=lambda: {"items": []})
    async def reject(*args, **kwargs):
        raise ValueError("AGENT_TEAM_LEASE_LOST")
    monkeypatch.setattr(TeamTaskRepository, "record_result", reject)
    with pytest.raises(ValueError, match="LEASE_LOST"):
        await f.runtime.message(f.worker, "UNCOMMITTED-RESULT", "response")
    await db_session.rollback()
    assert not f.runtime.transcript
    assert (await db_session.get(AgentTeamTask, f.task_id)).status == "running"
    assert not await db_session.scalar(select(WorkflowOutbox.event_id).where(
        WorkflowOutbox.run_id == f.root_id, WorkflowOutbox.event_type == "agent_message"))



