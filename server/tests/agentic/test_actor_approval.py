"""Approval pauses before handlers, resumes one frozen call, and grants no authority."""
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select, update

from app.api.v1.agent_runs import router
from app.db.models import AgentDefinition, AgentRun, Document, DocumentVersion, Job, Message, MessageRole
from app.db.session import AsyncSessionLocal
from app.queue.tasks.agentic import _resume_independent_wait
from app.services.agentic.actor_wait import ActorApprovalRequest, current, submit_decision, submit_reply
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.persistence import AgentRunRepository
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_actor_study import action, run, setup
from tests.agentic.test_actor_wait import no_provider_scope, reply
from tests.agentic.test_independent_actors import actors, provider
from tests.agentic.test_structured_source_anchors import source


async def waiting_approval(scope, db, monkeypatch, *, group=False):
    if group:
        doc, _ = await source(db, scope)
        definitions, context = await actors(scope, db, ["create_study_artifact:v1"])
        from app.services.agentic.groups import AgentGroupRepository
        changed = await scope.client.put(f"/agents/conversations/{scope.conversation}/group", params=scope.query,
            json={"expected_revision": 1, "enabled": True, "coordinator_id": definitions[1]["id"], "max_rounds": 4})
        assert changed.status_code == 200, changed.text
        context.group_snapshot = await AgentGroupRepository(db, context.user_id, context.workspace_id).execution_snapshot(scope.conversation)
        context.document_ids = [doc.id]
    else:
        doc, context = await setup(scope, db)
    request = Message(id=uuid4(), conversation_id=context.conversation_id, created_by=context.user_id,
        role=MessageRole.USER, content="Create a quiz from the selected sources; ask me to approve it first.")
    db.add(request)
    await db.commit()
    context.request_message_id = request.id
    mock = provider(monkeypatch, [{**action(count=5), "action": "request_approval", "content": "Approve this quiz?"}])
    runtime, _ = await run(db, context, question=request.content)
    assert runtime.result.status == "completed", runtime.result
    assert not runtime.study_requests
    final = await AgenticResultFinalizer(db).finalize(result=runtime.result, context=context,
        conversation_id=context.conversation_id, requested_model=context.model_requested)
    root = await db.get(AgentRun, context.run_id, populate_existing=True)
    assert root.status == "waiting_human" and final.metadata["actor_wait"]["kind"] == "approval"
    queued = []
    async def dispatch(run_id):
        queued.append(run_id)
        return True
    monkeypatch.setattr("app.services.agentic.actor_wait.dispatch_reply", dispatch)
    monkeypatch.setattr("app.queue.tasks.agentic.user_ai_provider_scope", no_provider_scope)
    scope.client._transport.app.include_router(router)
    return SimpleNamespace(root=root, doc=doc, context=context, final=final,
        wait_id=UUID(current(root)["id"]), queued=queued, mock=mock, runtime=runtime)


def decision(f, value="approve", **changes):
    return ActorApprovalRequest(**{"expected_revision": 1, "idempotency_key": uuid4(),
        "expected_action_hash": current(f.root)["proposed_action"]["payload_hash"], "decision": value, **changes})


@pytest.mark.asyncio
@pytest.mark.parametrize("group", [False, True])
async def test_approval_resumes_same_actor_and_prepares_one_job_only_after_approve(agent_scope, db_session, monkeypatch, group):
    f = await waiting_approval(agent_scope, db_session, monkeypatch, group=group)
    run_id = f.root.id
    before = current(f.root)["checkpoint"]["usage"]
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == f.context.workspace_id))
    data = decision(f)
    await submit_decision(db_session, run_id, f.wait_id, f.context.user_id, data)
    await submit_decision(db_session, run_id, f.wait_id, f.context.user_id, data)
    await db_session.commit()
    assert len(f.queued) == 1
    model = provider(monkeypatch, [{"action": "finish", "content": "Prepared."}])
    result = await _resume_independent_wait(run_id, delivery_id="approval-test", sessions=AsyncSessionLocal)
    assert result["status"] == "completed"
    async with AsyncSessionLocal() as observer:
        jobs = list(await observer.scalars(select(Job).where(Job.workspace_id == f.context.workspace_id)))
        assert len(jobs) == 1 and jobs[0].config_json["count"] == 5
        assert jobs[0].config_json["document_ids"] == [str(f.doc.id)]
        root = await observer.get(AgentRun, run_id)
        assert root.state_json["usage"]["steps"] > before["steps"]
        assert root.budget_json["max_input_tokens"] == 32000
    assert model.generate_completion.await_count == 1
    assert not (await _resume_independent_wait(run_id, delivery_id="duplicate", sessions=AsyncSessionLocal))["claimed"]


@pytest.mark.asyncio
async def test_rejection_blocks_changed_payload_and_does_not_create_job(agent_scope, db_session, monkeypatch):
    f = await waiting_approval(agent_scope, db_session, monkeypatch)
    await submit_decision(db_session, f.root.id, f.wait_id, f.context.user_id, decision(f, "reject"))
    model = provider(monkeypatch, [action(count=9), {"action": "finish", "content": "The proposal was rejected. No quiz was created."}])
    assert (await _resume_independent_wait(f.root.id, delivery_id="reject", sessions=AsyncSessionLocal))["status"] == "completed"
    assert "AGENT_APPROVAL_REJECTED" in str(model.generate_completion.await_args_list[-1])
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == f.context.workspace_id))


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["hash", "revision", "reply_endpoint", "stop", "source", "source_version", "grant", "branch"])
async def test_approval_checks_payload_scope_sources_and_lifecycle_before_queue(agent_scope, db_session, monkeypatch, fault):
    f = await waiting_approval(agent_scope, db_session, monkeypatch)
    data = decision(f)
    if fault == "hash":
        data = data.model_copy(update={"expected_action_hash": "0" * 64})
    elif fault == "revision":
        data = data.model_copy(update={"expected_revision": 2})
    elif fault == "source":
        await db_session.execute(update(Document).where(Document.id == f.doc.id).values(status="ARCHIVED"))
    elif fault == "source_version":
        db_session.add(DocumentVersion(document_id=f.doc.id, version=99, original_file_key="approval-fixture"))
    elif fault == "grant":
        await db_session.execute(update(AgentDefinition).where(AgentDefinition.id == f.context.agent_snapshot.agent_id).values(current_revision=2))
    elif fault == "stop":
        await AgentRunRepository(db_session).cancel_run(f.root.id, "CLIENT_CANCELLED")
    elif fault == "branch":
        db_session.add(Message(conversation_id=f.context.conversation_id, created_by=f.context.user_id, role=MessageRole.USER, content="A different task"))
    await db_session.commit()
    with pytest.raises((HTTPException, ValueError)):
        if fault == "reply_endpoint":
            await submit_reply(db_session, f.root.id, f.wait_id, f.context.user_id, reply())
        else:
            await submit_decision(db_session, f.root.id, f.wait_id, f.context.user_id, data)
    assert not f.queued


@pytest.mark.asyncio
async def test_decision_endpoint_owner_only_no_store_and_no_client_payload(agent_scope, db_session, monkeypatch):
    f = await waiting_approval(agent_scope, db_session, monkeypatch)
    path = f"/agent-runs/{f.root.id}/wait/{f.wait_id}"
    result = await agent_scope.client.get(path)
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    assert result.json()["proposed_action"]["arguments"]["count"] == 5
    assert all(key not in result.json() for key in ("checkpoint", "history", "lease_token"))
    data = decision(f).model_dump(mode="json")
    agent_scope.current["id"] = agent_scope.users[1]
    assert (await agent_scope.client.post(path + "/decision", json=data)).status_code == 404
    agent_scope.current["id"] = agent_scope.users[0]
    assert (await agent_scope.client.post(path + "/decision", json={**data, "arguments": {}})).status_code == 422
    result = await agent_scope.client.post(path + "/decision", json=data)
    assert result.status_code == 202 and result.headers["cache-control"] == "no-store"
    assert result.json()["decision"] == "approve"


@pytest.mark.asyncio
@pytest.mark.parametrize("tool", ["exec:v1", "http:v1", "memory_propose:v1", "create_document_file:v1"])
async def test_approval_cannot_enable_other_tools(agent_scope, db_session, monkeypatch, tool):
    _, context = await setup(agent_scope, db_session)
    model = provider(monkeypatch, [{"action": "request_approval", "tool": tool,
        "arguments": {}, "content": "Approve?"}, {"action": "finish", "content": "This action is unavailable."}])
    runtime, _ = await run(db_session, context)
    assert runtime.result.status == "completed" and not runtime.wait_candidate and not runtime.study_requests
    assert "AGENT_APPROVAL_UNAVAILABLE" in str(model.generate_completion.await_args_list[-1])


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["source_version", "branch", "grant"])
async def test_change_after_approval_stops_before_tool_or_model(agent_scope, db_session, monkeypatch, fault):
    f = await waiting_approval(agent_scope, db_session, monkeypatch)
    await submit_decision(db_session, f.root.id, f.wait_id, f.context.user_id, decision(f))
    if fault == "source_version":
        db_session.add(DocumentVersion(document_id=f.doc.id, version=99, original_file_key="late-approval-fixture"))
    elif fault == "grant":
        await db_session.execute(update(AgentDefinition).where(AgentDefinition.id == f.context.agent_snapshot.agent_id).values(current_revision=2))
    else:
        db_session.add(Message(conversation_id=f.context.conversation_id, created_by=f.context.user_id, role=MessageRole.USER, content="Another task"))
    await db_session.commit()
    model = provider(monkeypatch, [])
    assert (await _resume_independent_wait(f.root.id, delivery_id="late-change", sessions=AsyncSessionLocal))["status"] == "failed"
    assert model.generate_completion.await_count == 0
    assert not await db_session.scalar(select(Job.id).where(Job.workspace_id == f.context.workspace_id))


@pytest.mark.asyncio
async def test_approval_binds_public_contract_and_ttl_without_allowing_text_reply(agent_scope, db_session, monkeypatch):
    from app.core.config import settings
    from app.schemas.run_contract import stored_run_contract
    from app.services.agentic.actor_wait import now
    from datetime import datetime
    f = await waiting_approval(agent_scope, db_session, monkeypatch)
    assert f.final.metadata["run_contract"]["continuation"] == "actor_approval"
    assert stored_run_contract(f.root).continuation == "actor_approval"
    seconds = (datetime.fromisoformat(current(f.root)["expires_at"]) - now()).total_seconds()
    assert 0 < seconds <= settings.AGENTIC_APPROVAL_TTL_SECONDS
    submitted = await submit_decision(db_session, f.root.id, f.wait_id, f.context.user_id, decision(f, "reject"))
    assert submitted["decision"] == "reject" and stored_run_contract(f.root).continuation == "actor_approval"
