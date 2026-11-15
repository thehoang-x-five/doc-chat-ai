"""Scoped group context: real isolated PostgreSQL/API; deterministic model boundary."""
import json
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import delete, update

from app.db.models import Conversation, ConversationAgentGroup, ConversationAgentMembership, Message
from app.schemas.agents import AgentGroupConfig, GroupWhiteboardEntry
from app.services.agentic.dispatch import ensure_dispatch_valid
from app.services.agentic.groups import AgentGroupRepository
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run


def path(scope):
    return f"/agents/conversations/{scope.conversation}"


async def saved_answer(scope, db, *, role="assistant", content="Public answer [4].", metadata=None, conversation=None):
    row = Message(id=uuid4(), conversation_id=conversation or scope.conversation, role=role,
                  content=content, message_metadata=metadata or {})
    db.add(row)
    await db.commit()
    return row.id


async def pin(scope, message_id, revision=1, **extra):
    return await scope.client.post(path(scope) + "/whiteboard", params=scope.query,
        json={"source_message_id": str(message_id), "expected_revision": revision, **extra})


@pytest.mark.asyncio
async def test_peer_pin_uses_exact_public_exchange_author_and_revalidates(agent_scope, db_session):
    scope = agent_scope
    definitions, _ = await actors(scope, db_session)
    exchange = {"id": str(uuid4()), "kind": "response", "content": "Peer-specific answer",
        "author": {"id": definitions[1]["id"], "name": "Beta"}}
    metadata = {"responding_agent": {"id": definitions[0]["id"], "name": "Alpha"}, "collaboration": [exchange]}
    source = await saved_answer(scope, db_session, content="Lead-specific answer", metadata=metadata)
    response = await pin(scope, source, source_exchange_id=exchange["id"])
    assert response.status_code == 200, response.text
    peer = response.json()["config"]["whiteboard"][0]
    assert peer["source_exchange_id"] == exchange["id"]
    assert peer["author_id"] == definitions[1]["id"] and peer["quote"] == exchange["content"]
    root = await pin(scope, source, revision=2)
    assert root.status_code == 200
    assert len(root.json()["config"]["whiteboard"]) == 2
    repo = AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0])
    await repo.execution_snapshot(scope.conversation)
    await db_session.execute(update(Message).where(Message.id == source).values(
        message_metadata={**metadata, "collaboration": [{**exchange, "content": "Changed peer answer"}]}))
    await db_session.commit()
    with pytest.raises(HTTPException) as error:
        await repo.execution_snapshot(scope.conversation)
    assert error.value.status_code == 409
    await db_session.rollback()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["request", "file", "tool_result", "missing"])
async def test_peer_pin_cannot_target_requests_files_or_private_history(agent_scope, db_session, kind):
    scope = agent_scope
    await actors(scope, db_session)
    exchange_id = str(uuid4())
    source = await saved_answer(scope, db_session, metadata={"collaboration": [{
        "id": exchange_id, "kind": kind, "content": "Not a public answer", "author": {"name": "Beta"}}]})
    response = await pin(scope, source, source_exchange_id=str(uuid4()) if kind == "missing" else exchange_id)
    assert response.status_code == 404, response.text


@pytest.mark.asyncio
async def test_pin_roundtrip_server_provenance_and_cas(agent_scope, db_session):
    scope = agent_scope
    definitions, _ = await actors(scope, db_session)
    source = await saved_answer(scope, db_session, metadata={"responding_agent": {
        "id": definitions[1]["id"], "name": "Beta"}, "private_trace": "NEVER-PIN-THIS"})
    response = await pin(scope, source, quote="Public answer")
    assert response.status_code == 200, response.text
    value = response.json()
    entry = value["config"]["whiteboard"][0]
    assert value["revision"] == 2
    assert entry["source_message_id"] == str(source) and len(entry["source_hash"]) == 64
    assert entry["author_id"] == definitions[1]["id"] and entry["author_name"] == "Beta"
    assert entry["quote"] == "Public answer" and entry["pinned_at"]
    assert "NEVER-PIN-THIS" not in response.text
    assert (await pin(scope, source, quote="Public answer")).status_code == 409
    again = await pin(scope, source, revision=2, quote="Public answer")
    assert again.status_code == 200 and again.json() == value
    read = await scope.client.get(path(scope) + "/group", params=scope.query)
    assert read.json() == value
    changed = await scope.client.put(path(scope) + "/group", params=scope.query,
        json={**value["config"], "expected_revision": 2, "description": "Kept with shared context"})
    assert changed.status_code == 200 and changed.json()["config"]["whiteboard"] == [entry]
    stale = await scope.client.delete(path(scope) + f"/whiteboard/{entry['id']}",
        params={**scope.query, "expected_revision": 2})
    assert stale.status_code == 409
    removed = await scope.client.delete(path(scope) + f"/whiteboard/{entry['id']}",
        params={**scope.query, "expected_revision": 3})
    assert removed.status_code == 200 and removed.json()["revision"] == 4
    assert removed.json()["config"]["whiteboard"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["user_message", "missing", "foreign_room", "forged_quote", "forged_author", "oversize", "blank"])
async def test_pin_rejects_nonpublic_or_forged_sources(agent_scope, db_session, case):
    scope = agent_scope
    await actors(scope, db_session)
    room = None
    if case == "foreign_room":
        room = uuid4()
        db_session.add(Conversation(id=room, workspace_id=scope.workspaces[1], created_by=scope.users[0]))
        await db_session.commit()
    source = await saved_answer(scope, db_session, role="user" if case == "user_message" else "assistant",
        conversation=room, content="x" * 4001 if case == "oversize" else " " if case == "blank" else "Public answer")
    extra = {"quote": "Not in the answer"} if case == "forged_quote" else {"author_name": "Admin"} if case == "forged_author" else {}
    response = await pin(scope, uuid4() if case == "missing" else source, **extra)
    assert response.status_code == (422 if case in {"forged_quote", "forged_author", "oversize"} else 409), response.text
    value = (await scope.client.get(path(scope) + "/group", params=scope.query)).json()
    assert value["revision"] == 1 and value["config"]["whiteboard"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("user_index", [1, 2, 3])
async def test_whiteboard_owner_only_even_for_workspace_editor(agent_scope, db_session, user_index):
    scope = agent_scope
    await actors(scope, db_session)
    source = await saved_answer(scope, db_session)
    owner = (await pin(scope, source)).json()
    scope.current["id"] = scope.users[user_index]
    assert (await pin(scope, source, revision=2)).status_code == 403
    response = await scope.client.delete(path(scope) + f"/whiteboard/{owner['config']['whiteboard'][0]['id']}",
        params={**scope.query, "expected_revision": 2})
    assert response.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["edit", "author", "delete"])
async def test_source_change_blocks_admission_and_finalization_until_unpinned(agent_scope, db_session, mutation):
    scope = agent_scope
    await actors(scope, db_session)
    source = await saved_answer(scope, db_session)
    pinned = (await pin(scope, source)).json()
    repo = AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0])
    from app.services.agentic.contracts import ExecutionContext
    snapshot = await repo.execution_snapshot(scope.conversation)
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0],
        conversation_id=scope.conversation, group_snapshot=snapshot)
    await ensure_dispatch_valid(context, db_session)
    if mutation == "delete":
        await db_session.execute(delete(Message).where(Message.id == source))
    else:
        changes = {"content": "Public answer [4]. EDITED"} if mutation == "edit" else {"message_metadata": {"responding_agent": {"name": "Changed"}}}
        await db_session.execute(update(Message).where(Message.id == source).values(**changes))
    await db_session.commit()
    for action in [lambda: repo.execution_snapshot(scope.conversation), lambda: ensure_dispatch_valid(context, db_session, lock=True)]:
        with pytest.raises(HTTPException) as error:
            await action()
        assert error.value.status_code == 409
        await db_session.rollback()
    removed = await scope.client.delete(path(scope) + f"/whiteboard/{pinned['config']['whiteboard'][0]['id']}",
        params={**scope.query, "expected_revision": 2})
    assert removed.status_code == 200
    assert not (await repo.execution_snapshot(scope.conversation)).config.whiteboard


@pytest.mark.asyncio
async def test_assignment_is_recipient_local_not_private_configuration_or_tool_grant(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    definitions, context = await actors(scope, db_session)
    before = [item["config"] for item in definitions]
    assignment = {definitions[0]["id"]: "ALPHA-GROUP-FOCUS", definitions[1]["id"]: "BETA-GROUP-FOCUS"}
    response = await scope.client.put(path(scope) + "/group", params=scope.query,
        json={**context.group_snapshot.config.model_dump(mode="json"), "expected_revision": 1, "member_instructions": assignment})
    assert response.status_code == 200, response.text
    source = await saved_answer(scope, db_session, metadata={"responding_agent": {"id": definitions[1]["id"], "name": "Beta"}})
    assert (await pin(scope, source, revision=2)).status_code == 200
    context.group_snapshot = await AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0]).execution_snapshot(scope.conversation)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Design two exercises"},
        {"action": "finish", "content": "Two exercises to try."},
        {"action": "finish", "content": "Try these exercises, then self-check."}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    inboxes = [json.loads(call.args[0][1]["content"]) for call in mock.generate_completion.await_args_list]
    assert inboxes[0]["group_assignment"] == "ALPHA-GROUP-FOCUS"
    assert inboxes[1]["group_assignment"] == "BETA-GROUP-FOCUS"
    assert all("[4]" not in item["group_whiteboard"][0]["quote"] for item in inboxes)
    assert all(item["available_tools"] == [] for item in inboxes)
    assert "GROUP-FOCUS" not in json.dumps([e.model_dump(mode="json") for e in events])
    for item, original in zip(definitions, before):
        saved = await scope.client.get(f"/agents/{item['id']}", params=scope.query)
        assert saved.json()["config"] == original


@pytest.mark.asyncio
async def test_assignments_and_whiteboard_cannot_be_forged_by_config_put(agent_scope, db_session):
    scope = agent_scope
    definitions, context = await actors(scope, db_session)
    config = context.group_snapshot.config.model_dump(mode="json")
    for instructions in [{str(uuid4()): "Foreign assignment"}, {definitions[0]["id"]: " "}, {definitions[0]["id"]: "x" * 3001}]:
        response = await scope.client.put(path(scope) + "/group", params=scope.query,
            json={**config, "expected_revision": 1, "member_instructions": instructions})
        assert response.status_code in {409, 422}, response.text
    source = await saved_answer(scope, db_session)
    value = (await pin(scope, source)).json()
    for whiteboard in [[], [{**value["config"]["whiteboard"][0], "quote": "Forged"}]]:
        response = await scope.client.put(path(scope) + "/group", params=scope.query,
            json={**value["config"], "expected_revision": 2, "whiteboard": whiteboard})
        assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("metadata", [{"responding_agent": "malformed"}, ["legacy"], {}])
async def test_legacy_message_metadata_is_safe(agent_scope, db_session, metadata):
    scope = agent_scope
    await actors(scope, db_session)
    source = await saved_answer(scope, db_session, metadata=metadata)
    response = await pin(scope, source)
    assert response.status_code == 200, response.text
    assert response.json()["config"]["whiteboard"][0]["author_id"] is None


@pytest.mark.asyncio
async def test_existing_groups_without_new_json_fields_still_dispatch(agent_scope, db_session):
    scope = agent_scope
    _, context = await actors(scope, db_session)
    legacy = context.group_snapshot.config.model_dump(mode="json", exclude={"member_instructions", "whiteboard"})
    await db_session.execute(update(ConversationAgentGroup).where(
        ConversationAgentGroup.conversation_id == scope.conversation).values(config_json=legacy))
    await db_session.commit()
    repo = AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0])
    context.group_snapshot = await repo.execution_snapshot(scope.conversation)
    assert not context.group_snapshot.config.whiteboard and not context.group_snapshot.config.member_instructions
    await ensure_dispatch_valid(context, db_session)


@pytest.mark.asyncio
async def test_whiteboard_total_context_limit_does_not_advance_revision(agent_scope, db_session):
    scope = agent_scope
    await actors(scope, db_session)
    for index in range(4):
        source = await saved_answer(scope, db_session, content=str(index) * 4000)
        response = await pin(scope, source, revision=index + 1)
        assert response.status_code == 200, response.text
    source = await saved_answer(scope, db_session, content="One more character")
    response = await pin(scope, source, revision=5, quote="O")
    assert response.status_code == 409
    value = (await scope.client.get(path(scope) + "/group", params=scope.query)).json()
    assert value["revision"] == 5 and len(value["config"]["whiteboard"]) == 4


@pytest.mark.asyncio
async def test_inactive_assignment_is_explicitly_removable(agent_scope, db_session):
    scope = agent_scope
    definitions, context = await actors(scope, db_session)
    config = context.group_snapshot.config.model_dump(mode="json")
    assigned = await scope.client.put(path(scope) + "/group", params=scope.query,
        json={**config, "member_instructions": {definitions[1]["id"]: "Review"}, "expected_revision": 1})
    assert assigned.status_code == 200
    await db_session.execute(update(ConversationAgentMembership).where(
        ConversationAgentMembership.conversation_id == scope.conversation,
        ConversationAgentMembership.agent_id == UUID(definitions[1]["id"])).values(status="removed"))
    await db_session.commit()
    stale = await scope.client.put(path(scope) + "/group", params=scope.query,
        json={**assigned.json()["config"], "enabled": False, "expected_revision": 2})
    assert stale.status_code == 409
    cleared = await scope.client.put(path(scope) + "/group", params=scope.query,
        json={**assigned.json()["config"], "enabled": False, "member_instructions": {}, "expected_revision": 2})
    assert cleared.status_code == 200


@pytest.mark.parametrize("case", ["duplicate", "too_many", "too_large"])
def test_whiteboard_schema_caps_and_identity(case):
    from datetime import datetime, timezone
    entry = GroupWhiteboardEntry(id=uuid4(), source_message_id=uuid4(), source_hash="a" * 64,
        author_name="Assistant", quote="x", pinned_at=datetime.now(timezone.utc))
    entries = [entry, entry] if case == "duplicate" else [
        entry.model_copy(update={"id": uuid4(), "quote": "x" * (4000 if case == "too_large" else 1)})
        for _ in range(5 if case == "too_large" else 17)]
    with pytest.raises(ValidationError):
        AgentGroupConfig(whiteboard=entries)
