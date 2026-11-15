"""Feedback targets persisted public exchanges, never the root or private trace by mistake."""
from uuid import uuid4
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio

from app.api.v1 import feedback
from app.services.quality.feedback_collector import FeedbackCollector
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_group_context_whiteboard import saved_answer
from tests.agentic.test_independent_actors import actors, run, provider
from app.db.models import AgentRun, Message, WorkflowOutbox
from app.db.session import AsyncSessionLocal
from app.services.agentic.dispatch import ensure_dispatch_valid
from app.services.agentic.finalizer import AgenticResultFinalizer
from sqlalchemy import delete, select, update


@pytest.mark.asyncio
async def test_peer_footer_feedback_and_pin_are_available_before_next_actor_finishes(feedback_scope, db_session, monkeypatch):
    scope, collector = feedback_scope
    definitions, context = await actors(scope, db_session)
    calls = 0
    captured = {}

    async def generate(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            output = {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "First work product"}
        elif calls == 2:
            output = {"action": "finish", "content": "Completed Beta work"}
        else:
            async with AsyncSessionLocal() as db:
                root = await db.get(AgentRun, context.run_id)
                assert root.status == "running" and root.response_message_id is None
                assert not await db.scalar(select(Message.id).where(Message.conversation_id == scope.conversation))
                payloads = list(await db.scalars(select(WorkflowOutbox.payload_json).where(
                    WorkflowOutbox.run_id == context.run_id, WorkflowOutbox.event_type == "agent_message")))
            peer = next(item for item in payloads if item["kind"] == "response")
            captured.update(peer)
            assert peer["metrics"]["model_used"] == "fixture-text" and peer["metrics"]["total_tokens"] > 0
            assert peer["metrics"]["latency_ms"] >= 0
            target = {"source_run_id": str(context.run_id), "source_exchange_id": peer["id"]}
            liked = await scope.client.post("/feedback/like", json={**target, "conversation_id": str(scope.conversation)})
            assert liked.status_code == 200, liked.text
            pinned = await scope.client.post(f"/agents/conversations/{scope.conversation}/whiteboard",
                params=scope.query, json={**target, "expected_revision": 1})
            assert pinned.status_code == 200, pinned.text
            assert pinned.json()["config"]["whiteboard"][0]["author_id"] == definitions[1]["id"]
            output = {"action": "finish", "content": "Lead continues after the peer was liked and pinned"}
        return json.dumps(output), "fixture", "fixture-text"

    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=generate)))
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert calls == 3
    entries = await collector.get_by_trace(captured["id"])
    assert entries[0].metadata["source_run_id"] == str(context.run_id)
    metrics = execution.result.responding_agent_metrics
    assert metrics["total_tokens"] + captured["metrics"]["total_tokens"] == execution.result.prompt_tokens + execution.result.completion_tokens
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=scope.conversation, requested_model=None)
    assert published.metadata["responding_agent_metrics"] == metrics
    assert published.metadata["collaboration"][1]["metrics"] == captured["metrics"]


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["foreign_user", "foreign_room", "request", "missing", "child", "private"])
async def test_live_peer_target_is_public_root_owned_and_exact(feedback_scope, db_session, monkeypatch, case):
    scope, _ = feedback_scope
    definitions, context = await actors(scope, db_session)
    provider(monkeypatch, [{"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Work"},
        {"action": "finish", "content": "Peer"}, {"action": "finish", "content": "Lead"}])
    execution, _ = await run(db_session, context)
    peer = next(item for item in execution.transcript if item["kind"] == "response")
    request = next(item for item in execution.transcript if item["kind"] == "request")
    if case == "foreign_user": scope.current["id"] = scope.users[1]
    target = {"conversation_id": str(scope.conversation) if case != "foreign_room" else str(uuid4()),
        "source_run_id": peer["actor_run_id"] if case == "child" else str(context.run_id),
        "source_exchange_id": request["id"] if case == "request" else str(uuid4()) if case in {"missing", "private"} else peer["id"]}
    if case == "private":
        root = await db_session.get(AgentRun, context.run_id)
        root.state_json = {**root.state_json, "private_fixture": {"id": target["source_exchange_id"], "kind": "response", "content": "NEVER PUBLIC"}}
        await db_session.commit()
    result = await scope.client.post("/feedback/like", json=target)
    assert result.status_code == 404, result.text


@pytest.mark.asyncio
async def test_pin_append_does_not_relax_config_or_consumed_source_fences(feedback_scope, db_session, monkeypatch):
    scope, _ = feedback_scope
    _, context = await actors(scope, db_session)
    source = await saved_answer(scope, db_session)
    from tests.agentic.test_group_context_whiteboard import pin
    saved = await pin(scope, source)
    assert saved.status_code == 200
    await ensure_dispatch_valid(context, db_session)
    changed = await scope.client.put(f"/agents/conversations/{scope.conversation}/group", params=scope.query,
        json={**saved.json()["config"], "expected_revision": 2, "memory": ["Changed context"]})
    assert changed.status_code == 200
    from fastapi import HTTPException
    with pytest.raises(HTTPException):
        await ensure_dispatch_valid(context, db_session)


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["edit_staged", "deleted_request", "deleted_response"])
async def test_live_peer_actions_do_not_escape_edit_or_surviving_branch(feedback_scope, db_session, monkeypatch, case):
    scope, _ = feedback_scope
    definitions, context = await actors(scope, db_session)
    provider(monkeypatch, [{"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Work"},
        {"action": "finish", "content": "Peer"}, {"action": "finish", "content": "Lead"}])
    execution, _ = await run(db_session, context)
    peer = next(item for item in execution.transcript if item["kind"] == "response")
    root = await db_session.get(AgentRun, context.run_id)
    if case == "edit_staged":
        root.state_json = {**root.state_json, "execution_context": {"request_source": "edit_reprocess"}}
    elif case == "deleted_request":
        source = await saved_answer(scope, db_session, role="user")
        await db_session.execute(update(AgentRun).where(AgentRun.id == context.run_id).values(request_message_id=source))
        root.state_json = {**root.state_json, "execution_context": {"request_message_id": str(source)}}
        await db_session.execute(delete(Message).where(Message.id == source))
    else:
        root.status = "completed"
    await db_session.commit()
    response = await scope.client.post("/feedback/like", json={"conversation_id": str(scope.conversation),
        "source_run_id": str(context.run_id), "source_exchange_id": peer["id"]})
    assert response.status_code == 409, response.text


@pytest_asyncio.fixture
async def feedback_scope(agent_scope, monkeypatch):
    agent_scope.client._transport.app.include_router(feedback.router)
    collector = FeedbackCollector()
    monkeypatch.setattr(feedback, "_feedback_collector", collector)
    return agent_scope, collector


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["like", "dislike", "report"])
async def test_feedback_records_server_peer_identity_not_forged_or_root(feedback_scope, db_session, action):
    scope, collector = feedback_scope
    peer_id, exchange_id = str(uuid4()), str(uuid4())
    source = await saved_answer(scope, db_session, metadata={"responding_agent": {"name": "Lead"},
        "collaboration": [{"id": exchange_id, "kind": "response", "content": "Peer answer",
            "author": {"id": peer_id, "name": "Peer"}}]})
    response = await scope.client.post(f"/feedback/{action}", json={"message_id": str(source),
        "conversation_id": str(scope.conversation), "source_exchange_id": exchange_id,
        "issue_type": "incomplete", "description": "Missing an example",
        "metadata": {"author_id": "FORGED", "source_message_id": "FORGED", "source_run_id": "FORGED"}})
    assert response.status_code == 200, response.text
    entries = await collector.get_by_trace(exchange_id)
    assert len(entries) == 1
    assert entries[0].metadata["author_id"] == peer_id
    assert entries[0].metadata["source_exchange_id"] == exchange_id
    assert entries[0].metadata["source_message_id"] == str(source)
    assert entries[0].metadata["source_run_id"] is None
    assert not await collector.get_by_trace(str(source))


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["foreign_user", "foreign_room", "missing", "request", "file", "user_message"])
async def test_feedback_rejects_foreign_or_nonpublic_peer(feedback_scope, db_session, case):
    scope, collector = feedback_scope
    exchange_id = str(uuid4())
    source = await saved_answer(scope, db_session, role="user" if case == "user_message" else "assistant",
        metadata={"collaboration": [{"id": exchange_id, "kind": case if case in {"request", "file"} else "response",
            "content": "Private or foreign target", "author": {"name": "Peer"}}]})
    if case == "foreign_user":
        scope.current["id"] = scope.users[1]
    response = await scope.client.post("/feedback/like", json={"message_id": str(source),
        "conversation_id": str(uuid4()) if case == "foreign_room" else str(scope.conversation),
        "source_exchange_id": str(uuid4()) if case == "missing" else exchange_id})
    assert response.status_code == 404, response.text
    assert not await collector.get_by_trace(exchange_id)
