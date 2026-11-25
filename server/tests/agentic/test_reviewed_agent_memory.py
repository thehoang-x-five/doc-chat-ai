"""Real isolated storage/API; model-boundary doubles do not prove model quality."""
import asyncio
import json
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import DBAPIError

from app.db.models import AgentMemoryAudit, AgentMemoryEntry, AgentRun, Message, Notification, WorkspaceUser
from app.schemas.agents import AgentMemoryResolve
from app.services.agentic.adapters.actor_memory import register_actor_memory_tools
from app.services.agentic.dispatch import ensure_dispatch_valid
from app.services.agentic.groups import AgentGroupRepository
from app.services.agentic.memory_repository import AgentMemoryRepository
from app.services.agentic.tool_registry import ToolRegistry
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run


def endpoint(kind, target):
    return f"/agents/memory/{kind}/{target}"


async def add(scope, kind, target, content, **extra):
    response = await scope.client.post(endpoint(kind, target), params=scope.query,
        json={"id": str(uuid4()), "content": content, **extra})
    assert response.status_code == 201, response.text
    return response.json()


async def review(scope, kind, target, entry, action, expected=200):
    response = await scope.client.post(endpoint(kind, target) + f"/{entry['id']}/review", params=scope.query,
        json={"action": action, "expected_revision": entry["revision"]})
    assert response.status_code == expected, response.text
    return response.json()


@pytest.mark.asyncio
async def test_private_and_group_memory_are_independent_and_owner_only(agent_scope, db_session):
    scope = agent_scope
    definitions, _ = await actors(scope, db_session)
    alpha, beta = [item["id"] for item in definitions]
    first = await add(scope, "agent", alpha, "PRIVATE ALPHA")
    await add(scope, "agent", beta, "PRIVATE BETA")
    await add(scope, "group", scope.conversation, "GROUP PUBLIC")
    for kind, target, text in [("agent", alpha, "PRIVATE ALPHA"), ("agent", beta, "PRIVATE BETA"), ("group", scope.conversation, "GROUP PUBLIC")]:
        rows = (await scope.client.get(endpoint(kind, target), params=scope.query)).json()
        assert rows["total"] == 1 and rows["items"][0]["content"] == text
        for user in scope.users[1:]:
            scope.current["id"] = user
            denied = await scope.client.get(endpoint(kind, target), params=scope.query)
            assert denied.status_code in {403, 404}
            response = await scope.client.post(endpoint(kind, target), params=scope.query, json={"content": "Foreign"})
            assert response.status_code in {403, 404}
        scope.current["id"] = scope.users[0]
    response = await scope.client.get(endpoint("agent", alpha), params={"workspace_id": str(scope.workspaces[1])})
    assert response.status_code == 404
    await review(scope, "agent", beta, first, "delete", expected=404)


@pytest.mark.asyncio
async def test_manual_memory_retry_dedup_pagination_and_literal_search(agent_scope, db_session):
    scope = agent_scope
    definitions, _ = await actors(scope, db_session)
    target = definitions[0]["id"]
    value = {"id": str(uuid4()), "content": "Literal 20% _value\\ suffix", "expiry_days": 30}
    first = await scope.client.post(endpoint("agent", target), params=scope.query, json=value)
    replay = await scope.client.post(endpoint("agent", target), params=scope.query, json=value)
    assert replay.json() == first.json()
    conflict = await scope.client.post(endpoint("agent", target), params=scope.query, json={**value, "expiry_days": 90})
    assert conflict.status_code == 409
    results = await asyncio.gather(*(scope.client.post(endpoint("agent", target), params=scope.query,
        json={**value, "id": str(uuid4())}) for _ in range(3)))
    assert all(response.status_code == 201 and response.json()["id"] == first.json()["id"] for response in results)
    await add(scope, "agent", target, "Other item")
    page = (await scope.client.get(endpoint("agent", target), params={**scope.query, "limit": 1, "offset": 1})).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    for query in ["%", "_value", "\\"]:
        found = (await scope.client.get(endpoint("agent", target), params={**scope.query, "query": query})).json()
        assert found["total"] == 1 and found["items"][0]["id"] == first.json()["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["agent", "group"])
async def test_agent_proposal_needs_review_before_recall_and_delete_erases_text(agent_scope, db_session, kind):
    scope = agent_scope
    definitions, context = await actors(scope, db_session, ["memory_read:v1", "memory_search:v1", "memory_propose:v1"])
    beta = context.group_snapshot.members[1] if str(context.group_snapshot.members[1].agent_id) == definitions[1]["id"] else next(item for item in context.group_snapshot.members if str(item.agent_id) == definitions[1]["id"])
    context = context.model_copy(update={"agent_snapshot": beta, "model_requested": beta.config.model})
    if kind == "agent":
        context = context.model_copy(update={"group_snapshot": None})
    registry = ToolRegistry()
    register_actor_memory_tools(registry, db_session, "I prefer Python examples.", context.run_id)
    proposed, _ = await registry.execute("memory_propose:v1", context=context, step_key="propose",
        tool_input={"content": "I prefer Python examples.", "scope": kind})
    assert proposed.success, proposed
    assert proposed.data["review_required"] and proposed.data["status"] == "pending"
    target = definitions[1]["id"] if kind == "agent" else scope.conversation
    listed = (await scope.client.get(endpoint(kind, target), params={**scope.query, "status": "pending"})).json()
    entry = listed["items"][0]
    assert entry["provenance"]["actor_id"] == definitions[1]["id"]
    assert entry["provenance"]["source_quote"] == "I prefer Python examples."
    notification = await db_session.scalar(select(Notification).where(Notification.recipient_user_id == scope.users[0], Notification.type == "agent_memory"))
    assert notification is not None and not notification.is_read and "Python" not in notification.message
    assert ("tab=memory" if kind == "agent" else "group_memory=1") in notification.action_url
    assert f"review_memory={entry['id']}" in notification.action_url
    before, _ = await registry.execute("memory_read:v1", context=context, step_key="before", tool_input={"scope": kind})
    assert before.success and before.data["items"] == []
    approved = await review(scope, kind, target, entry, "approve")
    assert approved["revision"] == 2
    await db_session.refresh(notification)
    assert notification.is_read
    repeated = await review(scope, kind, target, entry, "approve")
    assert repeated == approved
    read, _ = await registry.execute("memory_search:v1", context=context, step_key="after", tool_input={"query": "Python", "scope": kind})
    assert read.success and len(read.data["items"]) == 1
    await ensure_dispatch_valid(context, db_session)
    await review(scope, kind, target, entry, "delete", expected=409)
    removed = await review(scope, kind, target, approved, "delete")
    assert removed["content"] == "" and removed["provenance"] == {"source": "deleted"}
    audit = (await scope.client.get(endpoint(kind, target) + f"/{entry['id']}/history", params=scope.query)).json()
    assert [item["action"] for item in audit["items"]] == ["propose", "approve", "delete"]
    assert "Python" not in json.dumps(audit)
    await db_session.rollback()
    with pytest.raises(HTTPException):
        await ensure_dispatch_valid(context, db_session, lock=True)
    await db_session.rollback()
    fresh = context.model_copy(update={"memory_read_revisions": {}})
    recalled, _ = await registry.execute("memory_read:v1", context=fresh, step_key="deleted", tool_input={"scope": kind})
    assert recalled.success and recalled.data["items"] == []


@pytest.mark.asyncio
async def test_model_cannot_promote_private_or_invented_context_to_group(agent_scope, db_session):
    scope = agent_scope
    definitions, context = await actors(scope, db_session, ["memory_propose:v1"])
    beta = next(item for item in context.group_snapshot.members if str(item.agent_id) == definitions[1]["id"])
    context.agent_snapshot, context.model_requested = beta, beta.config.model
    registry = ToolRegistry()
    register_actor_memory_tools(registry, db_session, "User public request", context.run_id)
    result, _ = await registry.execute("memory_propose:v1", context=context, step_key="private",
        tool_input={"content": "MEMORY-Beta", "scope": "group"})
    assert not result.success and result.error_code == "AGENT_MEMORY_EXPLICIT_USER_QUOTE_REQUIRED"
    bad_scope, _ = await registry.execute("memory_read:v1", context=context, step_key="forged",
        tool_input={"scope": "agent", "agent_id": definitions[0]["id"]})
    assert not bad_scope.success and bad_scope.error_code == "TOOL_INPUT_INVALID"
    response = await scope.client.post(endpoint("agent", definitions[1]["id"]), params=scope.query,
        json={"content": "Forged", "status": "pending", "provenance": {"source": "agent_proposal"}})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_expired_rejected_and_deleted_memory_never_recalled(agent_scope, db_session):
    scope = agent_scope
    definitions, _ = await actors(scope, db_session)
    target = UUID(definitions[0]["id"])
    repo = AgentMemoryRepository(db_session, scope.users[0], scope.workspaces[0], agent_id=target)
    for state in ["approved", "pending", "rejected"]:
        entry = await repo.create(uuid4(), state, provenance={"source_quote": state} if state != "approved" else None, expiry_days=1)
        if state == "rejected":
            await repo.resolve(entry["id"], AgentMemoryResolve(expected_revision=1, action="reject"))
        else:
            await db_session.execute(update(AgentMemoryEntry).where(AgentMemoryEntry.id == entry["id"]).values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
            await db_session.commit()
            if state == "pending":
                with pytest.raises(HTTPException):
                    await repo.resolve(entry["id"], AgentMemoryResolve(expected_revision=1, action="approve"))
                await db_session.rollback()
    assert (await repo.list(for_actor=True))["total"] == 0
    assert (await repo.list())["total"] == 1  # Expired still visible to owner for deletion.


@pytest.mark.asyncio
async def test_group_actor_uses_shared_memory_and_not_replays_deleted_recall(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    definitions, context = await actors(scope, db_session, ["memory_read:v1"])
    await add(scope, "agent", definitions[0]["id"], "PRIVATE ALPHA ONLY")
    await add(scope, "agent", definitions[1]["id"], "PRIVATE BETA ONLY")
    shared_memory = await add(scope, "group", scope.conversation, "SHARED GROUP PREFERENCE")
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Use own memory to tailor an example"},
        {"action": "tool", "tool": "memory_read:v1", "arguments": {}},
        {"action": "finish", "content": "A tailored example."},
        {"action": "finish", "content": "Try the tailored exercise."}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    calls = [json.dumps(call.args[0]) for call in mock.generate_completion.await_args_list]
    assert "SHARED GROUP PREFERENCE" in calls[2]
    assert all("PRIVATE BETA ONLY" not in call and "PRIVATE ALPHA ONLY" not in call for call in calls)
    assert "PRIVATE BETA ONLY" not in json.dumps([event.model_dump(mode="json") for event in events])
    await review(scope, "group", scope.conversation, shared_memory, "delete")
    await db_session.rollback()
    context.group_snapshot = await AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0]).execution_snapshot(scope.conversation)
    context.memory_read_revisions = {}
    context.run_id = uuid4()
    followup = provider(monkeypatch, [{"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Continue"},
        {"action": "finish", "content": "Another exercise."}, {"action": "finish", "content": "Continue practicing."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed"
    assert "SHARED GROUP PREFERENCE" not in json.dumps([call.args[0] for call in followup.generate_completion.await_args_list])


@pytest.mark.asyncio
async def test_audit_rows_cannot_be_rewritten(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    item = await add(agent_scope, "agent", definitions[0]["id"], "Audit record")
    with pytest.raises(DBAPIError):
        await db_session.execute(update(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == UUID(item["id"])).values(action="forged"))
    await db_session.rollback()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["delete", "expire"])
async def test_memory_revoked_during_model_call_blocks_publication(agent_scope, db_session, monkeypatch, change):
    scope = agent_scope
    definitions, context = await actors(scope, db_session, ["memory_read:v1"])
    entry = await add(scope, "group", scope.conversation, "Shared preference that must be revocable")
    calls = 0

    async def complete(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            action = {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Use your approved preference"}
        elif calls == 2:
            action = {"action": "tool", "tool": "memory_read:v1", "arguments": {}}
        else:
            assert "Shared preference that must be revocable" in json.dumps(args[0])
            if change == "delete":
                repo = AgentMemoryRepository(db_session, scope.users[0], scope.workspaces[0], conversation_id=scope.conversation)
                await repo.resolve(UUID(entry["id"]), AgentMemoryResolve(expected_revision=1, action="delete"))
            else:
                await db_session.execute(update(AgentMemoryEntry).where(AgentMemoryEntry.id == UUID(entry["id"])).values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)))
                await db_session.commit()
            action = {"action": "finish", "content": "Must not publish stale memory."}
        return json.dumps(action), "fixture", "fixture-text"

    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: SimpleNamespace(generate_completion=complete))
    execution, events = await run(db_session, context)
    assert calls == 3 and execution.result.status == "failed"
    assert not [event for event in events if event.event_type == "agent_message" and event.payload.get("kind") == "response"]
    assert "Shared preference that must be revocable" not in json.dumps([event.model_dump(mode="json") for event in events])
    assert "Must not publish stale memory" not in json.dumps([event.model_dump(mode="json") for event in events])
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == scope.conversation))
    runs = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == scope.conversation)))
    assert runs and all(row.status == "failed" for row in runs)


@pytest.mark.asyncio
async def test_viewer_owner_cannot_write_memory(agent_scope, db_session):
    scope = agent_scope
    definitions, _ = await actors(scope, db_session)
    await db_session.execute(update(WorkspaceUser).where(WorkspaceUser.user_id == scope.users[0], WorkspaceUser.workspace_id == scope.workspaces[0]).values(role="VIEWER"))
    await db_session.commit()
    response = await scope.client.post(endpoint("agent", definitions[0]["id"]), params=scope.query, json={"content": "Denied"})
    assert response.status_code == 403
