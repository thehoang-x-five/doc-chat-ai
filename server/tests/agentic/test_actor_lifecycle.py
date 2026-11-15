"""Real PostgreSQL Stop/publication races; provider actions are explicit doubles."""
import asyncio
import copy
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from sqlalchemy import select, update

from app.api.v1.agent_runs import router
from app.db.models import AgentRun, AgentStep, ConversationAgentMembership, Message, StudyArtifact, WorkflowOutbox, WorkspaceUser
from app.db.session import AsyncSessionLocal
from app.services.agentic.actor_execution import IndependentAgentExecution
from app.services.agentic.contracts import RunBudget
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.lifecycle import check_run_active, stop_independent_run
from app.services.agentic.persistence import AgentRunRepository, StateConflict
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run


@pytest.mark.asyncio
async def test_peer_response_rechecks_revoked_membership_before_publication(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    beta_id = next(item.agent_id for item in context.group_snapshot.members
        if str(item.agent_id) == definitions[1]["id"])
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": str(beta_id), "task": "Prepare a response"},
        {"action": "finish", "content": "BETA-REVOKED-WORK"}])
    entered, release = asyncio.Event(), asyncio.Event()
    original = IndependentAgentExecution.message

    async def delayed(self, actor, content, kind, **kwargs):
        if kind == "response":
            entered.set()
            await release.wait()
        return await original(self, actor, content, kind, **kwargs)

    monkeypatch.setattr(IndependentAgentExecution, "message", delayed)
    task = asyncio.create_task(run(db_session, context))
    try:
        await asyncio.wait_for(entered.wait(), 10)
        async with AsyncSessionLocal() as control:
            await control.execute(update(ConversationAgentMembership).where(
                ConversationAgentMembership.conversation_id == context.conversation_id,
                ConversationAgentMembership.agent_id == beta_id).values(status="removed",
                    version=ConversationAgentMembership.version + 1))
            await control.commit()
        release.set()
        execution, events = await asyncio.wait_for(task, 10)
        assert execution.result.status == "failed"
        assert mock.generate_completion.await_count == 2
        assert not any(item["kind"] == "response" for item in execution.transcript)
        assert "BETA-REVOKED-WORK" not in json.dumps([event.model_dump(mode="json") for event in events])
        public = list(await db_session.scalars(select(WorkflowOutbox).where(
            WorkflowOutbox.run_id == context.run_id, WorkflowOutbox.event_type == "agent_message")))
        assert all(item.payload_json["kind"] != "response" for item in public)
        assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))
    finally:
        release.set()
        await task


@pytest.mark.asyncio
async def test_stop_freezes_root_checkpoints_even_with_current_state_version(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Prepared before Stop."}])
    await run(db_session, context)
    async with AsyncSessionLocal() as control:
        await stop_independent_run(control, context.run_id)
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    frozen_state, frozen_version = copy.deepcopy(root.state_json), root.state_version
    repository = AgentRunRepository(db_session)
    with pytest.raises(StateConflict):
        await repository.merge_checkpoint(context.run_id, phase="ready_to_publish",
            payload={"history": [{"role": "assistant", "content": "Late draft"}]})
    await db_session.rollback()
    # Supplying the correct version must not bypass the terminal-state fence.
    with pytest.raises(StateConflict):
        await repository.checkpoint(context.run_id, frozen_version,
            {"status": "running", "checkpoint_phase": "ready_to_publish"})
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "cancelled"
    assert root.state_json == frozen_state and root.state_version == frozen_version


@pytest.mark.asyncio
async def test_stop_between_child_admission_and_first_checkpoint_finds_child(agent_scope, db_session, monkeypatch):
    from app.services.agentic.actor_execution import AgentActor
    _, context = await actors(agent_scope, db_session)
    entered, release = asyncio.Event(), asyncio.Event()
    original = AgentActor.checkpoint

    async def delayed(self, phase="actor_working"):
        entered.set()
        await release.wait()
        return await original(self, phase)

    monkeypatch.setattr(AgentActor, "checkpoint", delayed)
    mock = provider(monkeypatch, [])
    task = asyncio.create_task(run(db_session, context))
    try:
        await asyncio.wait_for(entered.wait(), 10)
        async with AsyncSessionLocal() as control:
            await stop_independent_run(control, context.run_id)
            stopped = list(await control.scalars(select(AgentRun).where(
                AgentRun.conversation_id == context.conversation_id)))
            frozen = {row.id: (row.state_version, copy.deepcopy(row.state_json)) for row in stopped}
        release.set()
        execution, _ = await asyncio.wait_for(task, 10)
        assert execution.result.status == "cancelled"
        assert mock.generate_completion.await_count == 0
        rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == context.conversation_id)))
        assert len(rows) == 2 and {row.status for row in rows} == {"cancelled"}
        assert {row.id: (row.state_version, row.state_json) for row in rows} == frozen
        child = next(row for row in rows if row.id != context.run_id)
        assert child.state_json["checkpoint_phase"] == "planned"
        assert "history" not in child.state_json
    finally:
        release.set()
        await task


@pytest.mark.asyncio
async def test_interrupted_actor_root_is_never_queued_as_fixed_dag(agent_scope, db_session, monkeypatch):
    from datetime import datetime, timedelta, timezone
    _, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Prepared."}])
    await run(db_session, context)
    cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
    await db_session.execute(update(AgentRun).where(AgentRun.id == context.run_id).values(updated_at=cutoff - timedelta(hours=1)))
    await db_session.commit()
    assert await AgentRunRepository(db_session).reconcile_stale_runs(cutoff=cutoff) == 1
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "failed" and root.error_code == "AGENT_PROCESS_INTERRUPTED"
    assert not await db_session.scalar(select(WorkflowOutbox.event_id).where(
        WorkflowOutbox.run_id == root.id, WorkflowOutbox.event_type == "resume_queued"))


@pytest.mark.asyncio
async def test_stop_during_provider_fences_late_file_and_publication(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session, ["create_text_file:v1"])
    beta = next(actor for actor in context.group_snapshot.members if str(actor.agent_id) == definitions[1]["id"])
    context = context.model_copy(update={"agent_snapshot": beta})
    entered, release = asyncio.Event(), asyncio.Event()

    async def delayed(*args, **kwargs):
        entered.set()
        await release.wait()
        return json.dumps({"action": "tool", "tool": "create_text_file:v1",
            "arguments": {"filename": "late.md", "content": "Must not be written"}}), "fixture", "fixture-text"

    mock = SimpleNamespace(generate_completion=AsyncMock(side_effect=delayed))
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: mock)
    execution = IndependentAgentExecution(db_session, context=context, question="Create a draft", budget=RunBudget())

    async def collect():
        return [event async for event in execution.stream()]

    task = asyncio.create_task(collect())
    try:
        await asyncio.wait_for(entered.wait(), 10)
        async with AsyncSessionLocal() as control:
            stopped = await stop_independent_run(control, context.run_id)
            assert stopped.payload["status"] == "cancelled"
        release.set()
        events = await asyncio.wait_for(task, 10)
        assert mock.generate_completion.await_count == 1
        assert events[-1].payload["status"] == "cancelled"
        rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == context.conversation_id)))
        assert {row.status for row in rows} == {"cancelled"}
        assert not await db_session.scalar(select(StudyArtifact.id).where(StudyArtifact.workspace_id == context.workspace_id))
        assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))
        assert not await db_session.scalar(select(AgentStep.id).join(AgentRun).where(
            AgentRun.conversation_id == context.conversation_id, AgentStep.status == "running"))
    finally:
        release.set()
        await task


@pytest.mark.asyncio
async def test_stop_after_draft_before_finalizer_rejects_cached_session_result(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Ready to publish."}])
    execution, _ = await run(db_session, context)
    # Cache the row in the execution Session before another transaction stops it.
    cached = await db_session.get(AgentRun, context.run_id)
    assert cached.status == "running"
    async with AsyncSessionLocal() as control:
        event = await stop_independent_run(control, context.run_id)
    with pytest.raises((ValueError, HTTPException)):
        await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    await db_session.rollback()
    late_failure = await AgentRunRepository(db_session).fail_run(context.run_id, "AGENT_PUBLICATION_REJECTED")
    assert late_failure.event_id == event.event_id
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "cancelled" and root.error_code == "CLIENT_CANCELLED"
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))


@pytest.mark.asyncio
async def test_stop_is_atomic_idempotent_and_cannot_overwrite_completed(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Done."}])
    execution, _ = await run(db_session, context)

    async def stop():
        async with AsyncSessionLocal() as db:
            return await stop_independent_run(db, context.run_id)

    first, second = await asyncio.gather(stop(), stop())
    assert first.event_id == second.event_id
    rows = list(await db_session.scalars(select(WorkflowOutbox).where(WorkflowOutbox.run_id == context.run_id,
        WorkflowOutbox.event_type == "failed")))
    assert len(rows) == 1
    with pytest.raises(HTTPException):
        await check_run_active(context, db_session)
    await db_session.rollback()

    from uuid import uuid4
    next_context = context.model_copy(update={"run_id": uuid4()})
    provider(monkeypatch, [{"action": "finish", "content": "Published."}])
    next_execution, _ = await run(db_session, next_context)
    finalized = await AgenticResultFinalizer(db_session).finalize(result=next_execution.result, context=next_context,
        conversation_id=context.conversation_id, requested_model=None)
    published_id = finalized.message.id
    with pytest.raises(StateConflict):
        await stop_independent_run(db_session, next_context.run_id)
    await db_session.rollback()
    await AgentRunRepository(db_session).fail_run(next_context.run_id, "LATE_FAILURE")
    root = await db_session.get(AgentRun, next_context.run_id, populate_existing=True)
    assert root.status == "completed" and root.response_message_id == published_id


@pytest.mark.asyncio
async def test_control_api_owner_acl_cursor_and_no_private_snapshot(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    scope.client._transport.app.include_router(router)
    _, context = await actors(scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Ready."}])
    await run(db_session, context)
    response = await scope.client.get("/agent-runs", params={"conversation_id": str(scope.conversation)})
    assert response.status_code == 200, response.text
    assert response.json()[0]["id"] == str(context.run_id)
    assert not any(value in response.text for value in ["ONLY-Alpha", "execution_context", "MEMORY-Alpha", "config", "history"])
    stopped = await scope.client.post(f"/agent-runs/{context.run_id}/stop")
    assert stopped.status_code == 200, stopped.text
    repeat = await scope.client.post(f"/agent-runs/{context.run_id}/stop")
    assert repeat.json()["event_id"] == stopped.json()["event_id"]
    cursor = stopped.json()["sequence"]
    tail = await scope.client.get(f"/agent-runs/{context.run_id}/events", params={"after_sequence": cursor})
    assert tail.json() == {"items": [], "next_sequence": cursor}
    for user in scope.users[1:]:
        scope.current["id"] = user
        assert (await scope.client.get("/agent-runs", params={"conversation_id": str(scope.conversation)})).status_code == 404
        assert (await scope.client.post(f"/agent-runs/{context.run_id}/stop")).status_code == 404
    scope.current["id"] = scope.users[0]
    await db_session.execute(update(WorkspaceUser).where(WorkspaceUser.workspace_id == scope.workspaces[0],
        WorkspaceUser.user_id == scope.users[0]).values(user_id=scope.users[3]))
    await db_session.commit()
    assert (await scope.client.post(f"/agent-runs/{context.run_id}/stop")).status_code == 404


@pytest.mark.asyncio
async def test_stop_run_erased_after_authorization_is_404(agent_scope, db_session, monkeypatch):
    from sqlalchemy import delete
    from app.services.agentic import lifecycle
    scope = agent_scope
    scope.client._transport.app.include_router(router)
    _, context = await actors(scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Prepared."}])
    await run(db_session, context)
    original = lifecycle.stop_independent_run

    async def erased_before_lock(session, run_id, **kwargs):
        async with AsyncSessionLocal() as eraser:
            await eraser.execute(delete(AgentRun).where(AgentRun.id == run_id))
            await eraser.commit()
        return await original(session, run_id, **kwargs)

    monkeypatch.setattr(lifecycle, "stop_independent_run", erased_before_lock)
    response = await scope.client.post(f"/agent-runs/{context.run_id}/stop")
    assert response.status_code == 404, response.text


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["workspace_revoked", "room_deleted", "room_owner_changed"])
async def test_stop_rechecks_access_after_initial_authorization(agent_scope, db_session, monkeypatch, change):
    from datetime import datetime, timezone
    from sqlalchemy import delete
    from app.db.models import Conversation
    from app.services.agentic import lifecycle
    scope = agent_scope
    scope.client._transport.app.include_router(router)
    _, context = await actors(scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Prepared but not published."}])
    await run(db_session, context)
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    before = (root.status, root.state_version, root.event_sequence, copy.deepcopy(root.state_json))
    await db_session.rollback()
    original = lifecycle.stop_independent_run

    async def revoke_before_lock(session, run_id, **kwargs):
        async with AsyncSessionLocal() as control:
            if change == "workspace_revoked":
                await control.execute(delete(WorkspaceUser).where(WorkspaceUser.user_id == scope.users[0],
                    WorkspaceUser.workspace_id == scope.workspaces[0]))
            else:
                await control.execute(update(Conversation).where(Conversation.id == scope.conversation).values(
                    **({"deleted_at": datetime.now(timezone.utc)} if change == "room_deleted" else {"created_by": scope.users[1]})))
            await control.commit()
        return await original(session, run_id, **kwargs)

    monkeypatch.setattr(lifecycle, "stop_independent_run", revoke_before_lock)
    response = await scope.client.post(f"/agent-runs/{context.run_id}/stop")
    assert response.status_code == 404, response.text
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert (root.status, root.state_version, root.event_sequence, root.state_json) == before
    assert not await db_session.scalar(select(WorkflowOutbox.event_id).where(
        WorkflowOutbox.run_id == context.run_id, WorkflowOutbox.event_type == "failed"))


@pytest.mark.asyncio
async def test_stop_cannot_substitute_owner_after_run_authorization(agent_scope, db_session, monkeypatch):
    from app.services.agentic import lifecycle
    scope = agent_scope
    scope.client._transport.app.include_router(router)
    _, context = await actors(scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Prepared."}])
    await run(db_session, context)
    original = lifecycle.stop_independent_run

    async def change_owner_before_lock(session, run_id, **kwargs):
        assert kwargs["user_id"] == scope.users[0]
        async with AsyncSessionLocal() as control:
            await control.execute(update(AgentRun).where(AgentRun.id == run_id).values(user_id=scope.users[1]))
            await control.commit()
        return await original(session, run_id, **kwargs)

    monkeypatch.setattr(lifecycle, "stop_independent_run", change_owner_before_lock)
    denied = await scope.client.post(f"/agent-runs/{context.run_id}/stop")
    assert denied.status_code == 404
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "running"


@pytest.mark.asyncio
async def test_stop_holds_membership_until_its_ack_commits(agent_scope, db_session, monkeypatch):
    from sqlalchemy import delete
    _, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "Prepared."}])
    await run(db_session, context)
    entered, release, revoking = asyncio.Event(), asyncio.Event(), asyncio.Event()
    original = AgentRunRepository.cancel_run

    async def delayed(repo, run_id, *args, **kwargs):
        if run_id == context.run_id:
            entered.set()
            await release.wait()
        return await original(repo, run_id, *args, **kwargs)

    monkeypatch.setattr(AgentRunRepository, "cancel_run", delayed)

    async def stop():
        async with AsyncSessionLocal() as control:
            return await stop_independent_run(control, context.run_id, user_id=context.user_id)

    async def revoke():
        async with AsyncSessionLocal() as control:
            revoking.set()
            await control.execute(delete(WorkspaceUser).where(WorkspaceUser.workspace_id == context.workspace_id,
                WorkspaceUser.user_id == context.user_id))
            await control.commit()

    stopping = asyncio.create_task(stop())
    revocation = None
    try:
        await asyncio.wait_for(entered.wait(), 10)
        revocation = asyncio.create_task(revoke())
        await asyncio.wait_for(revoking.wait(), 10)
        done, _ = await asyncio.wait({revocation}, timeout=0.15)
        assert not done, "Membership mutation escaped the Stop transaction locks"
        release.set()
        ack = await asyncio.wait_for(stopping, 10)
        await asyncio.wait_for(revocation, 10)
        assert ack.payload["status"] == "cancelled"
        async with AsyncSessionLocal() as control:
            with pytest.raises(HTTPException):
                await stop_independent_run(control, context.run_id, user_id=context.user_id)
    finally:
        release.set()
        await stopping
        if revocation:
            await revocation
