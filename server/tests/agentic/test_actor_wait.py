"""Durable actor waits, real isolated PostgreSQL, deterministic providers only."""
from contextlib import asynccontextmanager
from datetime import timedelta
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, select, update

from app.api.v1.agent_runs import router
from app.db.models import AgentRun, Conversation, ConversationAgentMembership, Message, MessageRole, WorkspaceUser
from app.db.session import AsyncSessionLocal
from app.queue.tasks.agentic import _resume_independent_wait
from app.services.agentic.actor_execution import AgentActor
from app.services.agentic.actor_wait import ActorReplyRequest, claim, current, digest, now, public_wait, submit_reply
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.persistence import AgentRunRepository
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run


@asynccontextmanager
async def no_provider_scope(*args):
    yield


async def waiting(scope, db, monkeypatch, *, group=False):
    definitions, context = await actors(scope, db)
    if not group:
        context.agent_snapshot = context.group_snapshot.members[0]
        context.model_requested = context.agent_snapshot.config.model
        context.group_snapshot = None
    request = Message(id=uuid4(), conversation_id=context.conversation_id, created_by=context.user_id,
        role=MessageRole.USER, content="Help me practice")
    db.add(request)
    await db.commit()
    context.request_message_id = request.id
    mock = provider(monkeypatch, [{"action": "wait", "content": "Which topic should we practice?"}])
    execution, _ = await run(db, context, question=request.content, max_input_tokens=32000,
        max_steps=20, max_output_tokens=10000, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    finalized = await AgenticResultFinalizer(db).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=context.model_requested)
    root = await db.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "waiting_human" and finalized.metadata["actor_wait"]["status"] == "pending"
    queued = []
    async def dispatch(run_id):
        queued.append(run_id)
        return True
    monkeypatch.setattr("app.services.agentic.actor_wait.dispatch_reply", dispatch)
    monkeypatch.setattr("app.queue.tasks.agentic.user_ai_provider_scope", no_provider_scope)
    scope.client._transport.app.include_router(router)
    return SimpleNamespace(context=context, execution=execution, finalized=finalized, root=root,
        wait_id=UUID(current(root)["id"]), mock=mock, queued=queued)


def reply(**changes):
    return ActorReplyRequest(expected_revision=1, idempotency_key=uuid4(), content="Use short examples.", **changes)


@pytest.mark.asyncio
@pytest.mark.parametrize("group", [False, True])
async def test_wait_closes_request_then_new_worker_resumes_same_actor_and_budget(agent_scope, db_session, monkeypatch, group):
    f = await waiting(agent_scope, db_session, monkeypatch, group=group)
    initial = current(f.root)
    actor_id = initial["actor_run_id"]
    usage_before = dict(initial["checkpoint"]["usage"])
    response = await submit_reply(db_session, f.root.id, f.wait_id, f.context.user_id, reply())
    assert response["status"] == "queued" and len(f.queued) == 1
    model = provider(monkeypatch, [{"action": "finish", "content": "Try a short worked example."}])
    result = await _resume_independent_wait(f.root.id, delivery_id="new-process", sessions=AsyncSessionLocal)
    assert result["status"] == "completed"
    assert model.generate_completion.await_count == 1
    async with AsyncSessionLocal() as observer:
        root = await observer.get(AgentRun, f.root.id)
        child = await observer.get(AgentRun, UUID(actor_id))
        assert root.status == child.status == "completed"
        assert root.budget_json["max_input_tokens"] == 32000
        assert root.state_json["usage"]["input_tokens"] > usage_before["input_tokens"]
        assert root.state_json["usage"]["steps"] > usage_before["steps"]
        assert child.state_json["actor_id"] == initial["actor_id"]
        assert root.response_message_id != f.finalized.message.id
        messages = list(await observer.scalars(select(Message).where(Message.conversation_id == f.context.conversation_id)))
        assert len(messages) == 4
        assert public_wait(root)["status"] == "answered"
    again = await _resume_independent_wait(f.root.id, delivery_id="duplicate", sessions=AsyncSessionLocal)
    assert not again["claimed"] and model.generate_completion.await_count == 1


@pytest.mark.asyncio
async def test_reply_idempotency_and_revision_conflicts(agent_scope, db_session, monkeypatch):
    f = await waiting(agent_scope, db_session, monkeypatch)
    data = reply()
    root_id = f.root.id
    one = await submit_reply(db_session, f.root.id, f.wait_id, f.context.user_id, data)
    two = await submit_reply(db_session, f.root.id, f.wait_id, f.context.user_id, data)
    assert one == two and len(f.queued) == 1
    for altered in [data.model_copy(update={"content": "Changed"}), data.model_copy(update={"expected_revision": 2}), reply()]:
        with pytest.raises(HTTPException) as exc:
            await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, altered)
        assert exc.value.status_code == 409
        await db_session.rollback()


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["expired", "edited", "branch", "member", "checkpoint", "stop"])
async def test_pending_reply_rechecks_question_scope_and_checkpoint(agent_scope, db_session, monkeypatch, fault):
    f = await waiting(agent_scope, db_session, monkeypatch)
    if fault == "expired":
        f.root.state_json = {**f.root.state_json, "actor_wait": {**current(f.root), "expires_at": (now() - timedelta(seconds=1)).isoformat()}}
    elif fault == "edited":
        f.finalized.message.content = "Edited question"
    elif fault == "branch":
        db_session.add(Message(conversation_id=f.context.conversation_id, created_by=f.context.user_id, role=MessageRole.USER, content="A new task"))
    elif fault == "member":
        await db_session.execute(delete(WorkspaceUser).where(WorkspaceUser.workspace_id == f.context.workspace_id, WorkspaceUser.user_id == f.context.user_id))
    elif fault == "checkpoint":
        f.root.state_json = {**f.root.state_json, "actor_wait": {**current(f.root), "checkpoint_hash": "0" * 64}}
    else:
        from app.services.agentic.lifecycle import stop_independent_run
        await stop_independent_run(db_session, f.root.id)
    await db_session.commit()
    with pytest.raises(HTTPException) as exc:
        await submit_reply(db_session, f.root.id, f.wait_id, f.context.user_id, reply())
    assert exc.value.status_code in {404, 409}
    assert not f.queued


@pytest.mark.asyncio
async def test_stale_worker_and_old_publication_cannot_act_after_reply(agent_scope, db_session, monkeypatch):
    f = await waiting(agent_scope, db_session, monkeypatch)
    await submit_reply(db_session, f.root.id, f.wait_id, f.context.user_id, reply())
    with pytest.raises(ValueError, match="GENERATION_CHANGED"):
        await AgenticResultFinalizer(db_session).finalize(result=f.execution.result, context=f.context,
            conversation_id=f.context.conversation_id, requested_model=f.context.model_requested)
    await db_session.rollback()
    from app.services.agentic.dispatch import ensure_dispatch_valid
    with pytest.raises(HTTPException):
        await ensure_dispatch_valid(f.context, db_session)


@pytest.mark.asyncio
async def test_wait_endpoint_owner_only_metadata_and_no_store(agent_scope, db_session, monkeypatch):
    f = await waiting(agent_scope, db_session, monkeypatch)
    path = f"/agent-runs/{f.root.id}/wait/{f.wait_id}"
    result = await agent_scope.client.get(path)
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    for secret in ("history", "checkpoint", "lease_token", "context", "ONLY-", "MEMORY-"):
        assert secret not in result.text
    agent_scope.current["id"] = agent_scope.users[1]
    assert (await agent_scope.client.get(path)).status_code == 404
    agent_scope.current["id"] = agent_scope.users[0]
    result = await agent_scope.client.post(path + "/reply", json=reply().model_dump(mode="json"))
    assert result.status_code == 202 and result.json()["status"] == "queued"

@pytest.mark.asyncio
async def test_queued_delivery_survives_broker_failure_and_is_not_legacy_recovery(agent_scope, db_session, monkeypatch):
    from app.services.agentic.actor_wait import reconcile_waits
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    f.root.updated_at = now() - timedelta(hours=2)
    await db_session.commit()
    assert await AgentRunRepository(db_session).claim_recovery_run(root_id, owner="wrong-dag", lease_seconds=60) is None
    assert await AgentRunRepository(db_session).reconcile_stale_runs(cutoff=now() - timedelta(hours=1)) == 0
    assert (await reconcile_waits(db_session))[0] >= 1
    assert f.queued.count(root_id) == 2


@pytest.mark.asyncio
async def test_claim_is_exclusive_and_dead_worker_is_not_replayed(agent_scope, db_session, monkeypatch):
    import asyncio
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    async def take(owner):
        async with AsyncSessionLocal() as db:
            return await claim(db, root_id, owner)
    tokens = await asyncio.gather(take("one"), take("two"))
    assert sum(isinstance(token, UUID) for token in tokens) == 1
    async with AsyncSessionLocal() as db:
        root = await db.get(AgentRun, root_id)
        root.recovery_lease_expires_at = now() - timedelta(seconds=1)
        await db.commit()
        assert await AgentRunRepository(db).reconcile_stale_runs(cutoff=now() - timedelta(hours=1)) == 1
        root = await db.get(AgentRun, root_id, populate_existing=True)
        child = await db.get(AgentRun, UUID(current(root)["actor_run_id"]), populate_existing=True)
        assert root.status == child.status == "failed"
    assert await take("replayed") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("queued", [False, True])
async def test_wait_expiry_closes_children_without_ai(agent_scope, db_session, monkeypatch, queued):
    from app.services.agentic.actor_wait import reconcile_waits
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    if queued:
        await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    f.root.state_json = {**f.root.state_json, "actor_wait": {**current(f.root),
        "expires_at": (now() - timedelta(seconds=1)).isoformat()}}
    await db_session.commit()
    await reconcile_waits(db_session)
    root = await db_session.get(AgentRun, root_id, populate_existing=True)
    child = await db_session.get(AgentRun, UUID(current(root)["actor_run_id"]), populate_existing=True)
    assert root.status == child.status == "failed" and root.error_code == "AGENT_ACTOR_WAIT_EXPIRED"
    assert f.mock.generate_completion.await_count == 1


@pytest.mark.asyncio
async def test_second_question_has_new_revision_and_does_not_accept_old_reply(agent_scope, db_session, monkeypatch):
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    old_wait = f.wait_id
    await submit_reply(db_session, root_id, old_wait, f.context.user_id, reply())
    provider(monkeypatch, [{"action": "wait", "content": "Which exercise should we start with?"}])
    result = await _resume_independent_wait(root_id, delivery_id="second-question", sessions=AsyncSessionLocal)
    assert result["status"] == "completed"
    root = await db_session.get(AgentRun, root_id, populate_existing=True)
    assert root.status == "waiting_human" and current(root)["revision"] == 2
    assert public_wait(root, old_wait)["status"] == "answered"
    data = ActorReplyRequest(expected_revision=2, idempotency_key=uuid4(), content="Start with the first example.")
    await submit_reply(db_session, root_id, UUID(current(root)["id"]), f.context.user_id, data)
    provider(monkeypatch, [{"action": "finish", "content": "Try a short worked example."}])
    assert (await _resume_independent_wait(root_id, delivery_id="second-reply", sessions=AsyncSessionLocal))["status"] == "completed"


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["membership", "reply_edit", "question_edit", "new_branch"])
async def test_revoked_or_modified_reply_stops_before_provider(agent_scope, db_session, monkeypatch, fault):
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    submitted = await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    if fault == "membership":
        await db_session.execute(update(ConversationAgentMembership).where(
            ConversationAgentMembership.conversation_id == f.context.conversation_id).values(status="removed"))
    elif fault == "reply_edit":
        await db_session.execute(update(Message).where(Message.id == UUID(submitted["reply_message_id"])).values(content="Changed"))
    elif fault == "question_edit":
        await db_session.execute(update(Message).where(Message.id == f.finalized.message.id).values(content="Changed"))
    else:
        db_session.add(Message(conversation_id=f.context.conversation_id, created_by=f.context.user_id, role=MessageRole.USER, content="New task"))
    await db_session.commit()
    model = provider(monkeypatch, [])
    result = await _resume_independent_wait(root_id, delivery_id="stale-reply", sessions=AsyncSessionLocal)
    assert result["status"] == "failed" and model.generate_completion.await_count == 0


@pytest.mark.asyncio
async def test_exhausted_budget_is_not_reset_on_resume(agent_scope, db_session, monkeypatch):
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    record = current(f.root)
    checkpoint = json.loads(json.dumps(record["checkpoint"]))
    checkpoint["usage"]["input_tokens"] = 32000
    f.root.state_json = {**f.root.state_json, "actor_wait": {**record,
        "checkpoint": checkpoint, "checkpoint_hash": digest(checkpoint)}}
    await db_session.commit()
    await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    model = provider(monkeypatch, [])
    result = await _resume_independent_wait(root_id, delivery_id="budget", sessions=AsyncSessionLocal)
    assert result["status"] == "failed" and model.generate_completion.await_count == 0


@pytest.mark.asyncio
async def test_fresh_subprocess_can_resume_committed_wait(agent_scope, db_session, monkeypatch):
    import asyncio
    import os
    import sys
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    original_actor = current(f.root)["actor_run_id"]
    await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    process = await asyncio.create_subprocess_exec(sys.executable, "tests/agentic/actor_wait_worker_fixture.py", str(root_id),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, env=dict(os.environ))
    stdout, stderr = await asyncio.wait_for(process.communicate(), 60)
    assert process.returncode == 0, stderr.decode()[-3000:]
    report = json.loads(stdout.decode().strip().splitlines()[-1])
    assert report["status"] == "completed" and report["model_calls"] == 1
    async with AsyncSessionLocal() as db:
        root = await db.get(AgentRun, root_id)
        assert current(root)["actor_run_id"] == original_actor and root.state_json["actor_generation"] == 1

@pytest.mark.asyncio
async def test_completed_team_tasks_are_restored_without_replaying_workers(agent_scope, db_session, monkeypatch):
    from app.db.models import AgentTeamTask
    definitions, context = await actors(agent_scope, db_session)
    request = Message(id=uuid4(), conversation_id=context.conversation_id, created_by=context.user_id,
        role=MessageRole.USER, content="Prepare a short practice activity")
    db_session.add(request)
    await db_session.commit()
    context.request_message_id = request.id
    lead_calls = 0
    async def complete(messages, **kwargs):
        nonlocal lead_calls
        inbox = json.loads(messages[1]["content"])
        if inbox["identity"]["id"] == definitions[0]["id"]:
            lead_calls += 1
            if lead_calls == 1:
                action = {"action": "create_tasks", "tasks": [{"key": "first", "title": "Practice example",
                    "task": "Suggest one short practice exercise", "expected_output": "One practice exercise",
                    "agent_id": definitions[1]["id"], "depends_on": []}]}
            elif lead_calls == 2:
                action = {"action": "wait_for_tasks"}
            else:
                action = {"action": "wait", "content": "Which topic should we use for this exercise?"}
        else:
            action = {"action": "finish", "content": "Practice with one short example."}
        return json.dumps(action), "fixture", "fixture-text"
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=complete)))
    execution, _ = await run(db_session, context, question=request.content, max_input_tokens=32000,
        max_steps=20, max_output_tokens=10000, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    saved = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "waiting_human" and len(current(root)["checkpoint"]["tasks"]) == 1
    async def dispatch(*args): return True
    monkeypatch.setattr("app.services.agentic.actor_wait.dispatch_reply", dispatch)
    monkeypatch.setattr("app.queue.tasks.agentic.user_ai_provider_scope", no_provider_scope)
    await submit_reply(db_session, root.id, UUID(current(root)["id"]), context.user_id, reply())
    async def finish(messages, **kwargs):
        inbox = json.loads(messages[1]["content"])
        assert inbox["identity"]["id"] == definitions[0]["id"]
        assert len(inbox["team_task_board"]) == 1 and inbox["team_task_board"][0]["state"] == "completed"
        return json.dumps({"action": "finish", "content": "Review your solution, then choose the next activity."}), "fixture", "fixture-text"
    model = AsyncMock(side_effect=finish)
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=model))
    result = await _resume_independent_wait(context.run_id, delivery_id="restored-team", sessions=AsyncSessionLocal)
    assert result["status"] == "completed" and model.await_count == 1
    async with AsyncSessionLocal() as db:
        assert len(list(await db.scalars(select(AgentTeamTask).where(AgentTeamTask.root_run_id == context.run_id)))) == 1
        children = list(await db.scalars(select(AgentRun).where(
            AgentRun.state_json["parent_run_id"].astext == str(context.run_id))))
        assert len(children) == 2 and all(row.status == "completed" for row in children)


@pytest.mark.asyncio
async def test_runtime_upgrade_fences_checkpoint_instead_of_silent_replay(agent_scope, db_session, monkeypatch):
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    monkeypatch.setattr("app.services.agentic.actor_wait.ENGINE_HASH", "0" * 64)
    with pytest.raises(HTTPException) as exc:
        await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    assert exc.value.status_code == 409 and not f.queued


@pytest.mark.asyncio
async def test_unsafe_reply_is_not_saved_or_dispatched(agent_scope, db_session, monkeypatch):
    f = await waiting(agent_scope, db_session, monkeypatch)
    async def blocked(*args): raise HTTPException(422, "Blocked")
    monkeypatch.setattr("app.services.agentic.actor_wait.safe_reply", blocked)
    with pytest.raises(HTTPException) as exc:
        await submit_reply(db_session, f.root.id, f.wait_id, f.context.user_id, reply())
    assert exc.value.status_code == 422 and not f.queued


@pytest.mark.asyncio
@pytest.mark.parametrize("group", [False, True])
@pytest.mark.parametrize("queued", [False, True])
async def test_new_turn_retires_old_wait_once_without_replaying_actor(agent_scope, db_session, monkeypatch, group, queued):
    from app.db.models import WorkflowOutbox
    from app.services.agentic.actor_wait import reconcile_waits
    from app.schemas.run_contract import message_run_contract
    f = await waiting(agent_scope, db_session, monkeypatch, group=group)
    root_id, question_id, wait_id, user_id = f.root.id, f.finalized.message.id, f.wait_id, f.context.user_id
    if queued:
        await submit_reply(db_session, root_id, wait_id, user_id, reply())
    child_id = UUID(current(f.root)["actor_run_id"])
    next_message = Message(id=uuid4(), conversation_id=f.context.conversation_id, created_by=user_id,
        role=MessageRole.USER, content="A different request; keep this message unchanged.",
        message_metadata={"request_tag": "untouched"})
    db_session.add(next_message)
    await db_session.commit()
    next_id, next_text = next_message.id, next_message.content
    f.queued.clear()
    assert (await reconcile_waits(db_session))[0] == 0
    async with AsyncSessionLocal() as observer:
        root = await observer.get(AgentRun, root_id)
        child = await observer.get(AgentRun, child_id)
        question = await observer.get(Message, question_id)
        assert root.status == child.status == "cancelled"
        assert root.error_code == "AGENT_ACTOR_WAIT_SUPERSEDED"
        assert current(root)["status"] == "superseded" and "checkpoint" not in current(root)
        assert public_wait(root)["status"] == question.message_metadata["actor_wait"]["status"] == "superseded"
        contract = message_run_contract(question.id, question.message_metadata)
        assert contract.status == "cancelled" and contract.terminal and contract.continuation == "none"
        saved_next = await observer.get(Message, next_id)
        assert saved_next.content == next_text and saved_next.message_metadata == {"request_tag": "untouched"}
        version = root.state_version
        count = len(list(await observer.scalars(select(WorkflowOutbox.event_id).where(WorkflowOutbox.run_id == root_id))))
    await reconcile_waits(db_session)
    async with AsyncSessionLocal() as observer:
        root = await observer.get(AgentRun, root_id)
        assert root.state_version == version
        assert len(list(await observer.scalars(select(WorkflowOutbox.event_id).where(WorkflowOutbox.run_id == root_id)))) == count
    with pytest.raises(HTTPException) as rejected:
        await submit_reply(db_session, root_id, wait_id, user_id, reply())
    assert rejected.value.status_code == 409
    await db_session.rollback()
    model = provider(monkeypatch, [])
    assert not (await _resume_independent_wait(root_id, delivery_id="superseded", sessions=AsyncSessionLocal))["claimed"]
    assert model.generate_completion.await_count == 0 and f.queued == []


@pytest.mark.asyncio
@pytest.mark.parametrize("queued", [False, True])
@pytest.mark.parametrize("outcome", ["cancelled", "failed", "expired"])
async def test_closed_wait_purges_private_checkpoint_and_updates_history_atomically(agent_scope, db_session, monkeypatch, queued, outcome):
    from app.schemas.run_contract import message_run_contract, stored_run_contract
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id, question_id = f.root.id, f.finalized.message.id
    if queued:
        await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    repository = AgentRunRepository(db_session)
    if outcome == "cancelled":
        await repository.cancel_run(root_id)
    else:
        await repository.fail_run(root_id, "AGENT_ACTOR_WAIT_EXPIRED" if outcome == "expired" else "PRIVATE-FAILURE-CANARY")
    async with AsyncSessionLocal() as observer:
        root = await observer.get(AgentRun, root_id)
        question = await observer.get(Message, question_id)
        assert "checkpoint" not in current(root) and not root.state_json["waiting_for_input"]
        assert current(root)["status"] == public_wait(root)["status"] == outcome
        assert question.message_metadata["actor_wait"]["status"] == outcome
        contract = message_run_contract(question.id, question.message_metadata)
        assert contract.terminal and contract.continuation == "none" and contract.publication == "committed"
        assert contract.status == ("cancelled" if outcome == "cancelled" else "failed")
        root_contract = stored_run_contract(root)
        assert root_contract.status == contract.status and root_contract.error_code == contract.error_code
        assert "PRIVATE-FAILURE-CANARY" not in json.dumps(question.message_metadata)
        if outcome == "expired":
            assert contract.error_code == "timeout"
        child = await observer.get(AgentRun, UUID(current(root)["actor_run_id"]))
        assert child.status == root.status


@pytest.mark.asyncio
async def test_accepted_reply_is_not_superseded_by_its_own_user_message(agent_scope, db_session, monkeypatch):
    from app.services.agentic.actor_wait import reconcile_waits, retire_superseded_wait
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id = f.root.id
    await submit_reply(db_session, root_id, f.wait_id, f.context.user_id, reply())
    assert not await retire_superseded_wait(db_session, root_id)
    assert (await reconcile_waits(db_session))[0] == 1
    model = provider(monkeypatch, [{"action": "finish", "content": "Try a short worked example."}])
    assert (await _resume_independent_wait(root_id, delivery_id="valid-reply", sessions=AsyncSessionLocal))["status"] == "completed"
    assert model.generate_completion.await_count == 1


@pytest.mark.asyncio
async def test_terminal_wait_projection_rolls_back_with_root_and_outbox(agent_scope, db_session, monkeypatch):
    from app.db.models import WorkflowOutbox
    f = await waiting(agent_scope, db_session, monkeypatch)
    root_id, question_id = f.root.id, f.finalized.message.id
    before = len(list(await db_session.scalars(select(WorkflowOutbox.event_id).where(WorkflowOutbox.run_id == root_id))))
    await AgentRunRepository(db_session).cancel_run(root_id, commit=False)
    await db_session.rollback()
    async with AsyncSessionLocal() as observer:
        root = await observer.get(AgentRun, root_id)
        question = await observer.get(Message, question_id)
        assert root.status == "waiting_human" and "checkpoint" in current(root)
        assert question.message_metadata["actor_wait"]["status"] == "pending"
        assert len(list(await observer.scalars(select(WorkflowOutbox.event_id).where(WorkflowOutbox.run_id == root_id)))) == before


