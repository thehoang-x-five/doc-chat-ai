"""Scoped operational recall, real PostgreSQL; model/embedding boundaries are doubles."""
import json
import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import delete, update

from app.db.models import Conversation, ConversationSummary, Message, MessageRole
from app.services.agentic.adapters.actor_memory import register_actor_memory_tools
from app.services.agentic.group_context import assemble_group_context
from app.services.agentic.memory_context import recall_actor_memory
from app.services.agentic.memory_repository import AgentMemoryRepository
from app.services.agentic.tool_registry import ToolRegistry
from app.services.conversation.context_ranking import ContextItem, local_semantic_scores, pack, ranked
from app.services.conversation.context_service import ContextScope, ContextService, message_digest
from app.services.conversation.rolling_summary_service import summary_lineage
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_chat_actor_context import message
from tests.agentic.test_independent_actors import actors, provider, run


@pytest.mark.asyncio
async def test_200_turn_recall_is_bounded_and_survives_new_service_instance(agent_scope, db_session):
    scope = agent_scope
    now = datetime.now(timezone.utc)
    rows = [Message(conversation_id=scope.conversation, created_by=scope.users[0], role=MessageRole.USER,
        content="Project ORCHID launch decision: use SQLite offline." if i == 3 else f"Unrelated later discussion {i}",
        created_at=now + timedelta(seconds=i)) for i in range(400)]
    db_session.add_all(rows)
    await db_session.commit()
    current = await message(db_session, scope, "What was our ORCHID database decision?", 20)
    target = ContextScope(scope.users[0], scope.workspaces[0], scope.conversation, "agent")
    for _ in range(2):
        service = ContextService(db_session)
        bundle = await service.build(target, "ORCHID database decision", anchor=current)
        assert "use SQLite offline" in bundle.text("episode")
        assert len(bundle.items) <= 27 and bundle.receipt()["bytes"] < 21000
        assert "use SQLite offline" not in bundle.text("recent")
        await service.validate(bundle, anchor=current)


@pytest.mark.asyncio
async def test_context_never_crosses_room_principal_or_workspace(agent_scope, db_session):
    scope = agent_scope
    other = Conversation(id=uuid4(), workspace_id=scope.workspaces[0], created_by=scope.users[0], title="Other room")
    db_session.add(other)
    await db_session.commit()
    db_session.add(Message(conversation_id=other.id, created_by=scope.users[0], role=MessageRole.USER, content="FOREIGN ROOM SECRET"))
    await message(db_session, scope, "FOREIGN PRINCIPAL SECRET", -2, user=scope.users[1])
    await message(db_session, scope, "Allowed context", -1)
    service = ContextService(db_session)
    bundle = await service.build(ContextScope(scope.users[0], scope.workspaces[0], scope.conversation), "SECRET")
    assert "FOREIGN" not in bundle.text()
    for user, workspace in [(scope.users[3], scope.workspaces[0]), (scope.users[0], scope.workspaces[1])]:
        with pytest.raises(HTTPException):
            await service.build(ContextScope(user, workspace, scope.conversation), "SECRET")


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["edit", "delete", "block", "staged"])
async def test_context_receipt_rejects_changed_sources_before_publication(agent_scope, db_session, mutation):
    row = await message(db_session, agent_scope, "Original decision", -2)
    service = ContextService(db_session)
    bundle = await service.build(ContextScope(agent_scope.users[0], agent_scope.workspaces[0], agent_scope.conversation), "decision")
    if mutation == "delete":
        await db_session.execute(delete(Message).where(Message.id == row.id))
    else:
        values = {"content": "Changed"} if mutation == "edit" else {"message_metadata": {"input_blocked" if mutation == "block" else "edit_staged": True}}
        await db_session.execute(update(Message).where(Message.id == row.id).values(**values))
    await db_session.commit()
    with pytest.raises(HTTPException):
        await service.validate(bundle, lock=True)


@pytest.mark.asyncio
async def test_old_summaries_need_independent_lineage_and_edit_uses_no_future(agent_scope, db_session):
    first = await message(db_session, agent_scope, "ORCHID decision", -4)
    second = await message(db_session, agent_scope, "Another exchange", -3)
    current = await message(db_session, agent_scope, "Current question", -2)
    db_session.add_all([
        ConversationSummary(conversation_id=agent_scope.conversation, summary_text="ORCHID old summary", version=1,
            is_latest=False, messages_summarized=1, meta_json={"source_lineage": summary_lineage([first])}),
        ConversationSummary(conversation_id=agent_scope.conversation, summary_text="Latest summary", version=2,
            is_latest=True, messages_summarized=2, meta_json={"source_lineage": summary_lineage([first, second])})])
    await db_session.commit()
    service = ContextService(db_session)
    scope = ContextScope(agent_scope.users[0], agent_scope.workspaces[0], agent_scope.conversation)
    bundle = await service.build(scope, "ORCHID", anchor=current)
    assert "ORCHID old summary" in bundle.text("summary") and "Latest summary" in bundle.text("summary")
    edited = await service.build(scope, "ORCHID", anchor=second, edit=True)
    assert "Another exchange" not in edited.text() and not edited.text("summary")


@pytest.mark.asyncio
async def test_group_prompt_and_tools_never_hydrate_private_memory(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session, ["memory_read:v1", "memory_search:v1"])
    mock = provider(monkeypatch, [{"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Review"},
        {"action": "finish", "content": "Reviewed."}, {"action": "finish", "content": "Team finished."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert "MEMORY-Alpha" not in json.dumps(mock.generate_completion.await_args_list)
    assert "MEMORY-Beta" not in json.dumps(mock.generate_completion.await_args_list)
    actor = next(member for member in context.group_snapshot.members if str(member.agent_id) == definitions[1]["id"])
    child = context.model_copy(update={"agent_snapshot": actor, "model_requested": actor.config.model})
    registry = ToolRegistry()
    register_actor_memory_tools(registry, db_session, "Remember", context.run_id)
    result, _ = await registry.execute("memory_read:v1", context=child, step_key="denied", tool_input={"scope": "agent"})
    assert not result.success and result.error_code == "AGENT_MEMORY_SCOPE_DENIED"


@pytest.mark.asyncio
async def test_direct_agent_recall_uses_granted_approved_unexpired_target_only(agent_scope, db_session):
    definitions, context = await actors(agent_scope, db_session, ["memory_search:v1"])
    actor = next(member for member in context.group_snapshot.members if str(member.agent_id) == definitions[1]["id"])
    direct = context.model_copy(update={"group_snapshot": None, "agent_snapshot": actor, "model_requested": actor.config.model})
    repo = AgentMemoryRepository(db_session, direct.user_id, direct.workspace_id, agent_id=actor.agent_id)
    entry = await repo.create(uuid4(), "ORCHID uses SQLite offline")
    await repo.create(uuid4(), "Unrelated cooking preference")
    selected, _ = await recall_actor_memory(db_session, direct, "ORCHID database")
    assert [item.source_id for item in selected] == [str(entry["id"])]
    assert direct.memory_read_revisions[entry["id"]] == entry["revision"]
    assert await recall_actor_memory(db_session, direct.model_copy(update={"request_source": "edit_reprocess"}), "ORCHID") == ((), "edit_skipped")


@pytest.mark.asyncio
async def test_group_state_uses_only_public_work_and_does_not_invent_confirmed_decisions(agent_scope, db_session):
    definitions, context = await actors(agent_scope, db_session)
    context.agent_snapshot = context.group_snapshot.members[0]
    row = {"id": "published", "kind": "response", "author": {"id": definitions[1]["id"]}, "content": "I think the task is done"}
    state = assemble_group_context(context, [row, {**row, "kind": "tool", "content": "PRIVATE TOOL TRACE"}])
    assert state["room_id"] == str(agent_scope.conversation) and state["group_identity"] == "room_bound"
    assert state["work_status"][0]["status"] == "response_published"
    assert "PRIVATE" not in json.dumps(state) and "confirmed_decisions" not in state


@pytest.mark.asyncio
async def test_owner_memory_correction_is_revisioned_idempotent_and_scope_checked(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]["id"]
    base = f"/agents/memory/agent/{target}"
    response = await agent_scope.client.post(base, params=agent_scope.query, json={"content": "ORCHID uses MySQL"})
    entry = response.json()
    body = {"expected_revision": entry["revision"], "content": "ORCHID uses SQLite", "expiry_days": 30}
    saved = await agent_scope.client.put(base + f"/{entry['id']}", params=agent_scope.query, json=body)
    assert saved.status_code == 200, saved.text
    assert saved.json()["revision"] == 2 and saved.json()["provenance"]["supersedes_hash"] == entry["content_hash"]
    retry = await agent_scope.client.put(base + f"/{entry['id']}", params=agent_scope.query, json=body)
    assert retry.json() == saved.json()
    conflict = await agent_scope.client.put(base + f"/{entry['id']}", params=agent_scope.query, json={**body, "content": "Another decision"})
    assert conflict.status_code == 409
    foreign = await agent_scope.client.put(f"/agents/memory/agent/{definitions[1]['id']}/{entry['id']}", params=agent_scope.query, json=body)
    assert foreign.status_code == 404


def test_ranking_and_budgets_do_not_promote_irrelevant_or_truncate_memory():
    rows = [ContextItem("a", "memory", "ORCHID SQLite", "a", "hash"),
        ContextItem("b", "memory", "Unrelated cooking", "b", "hash", importance=1, trust=1)]
    assert [item.id for item in ranked(rows, "ORCHID")] == ["a"]
    assert pack(rows, {"memory": 1}) == ()
    assert len(pack(rows, {"memory": 150})) == 1


@pytest.mark.asyncio
async def test_semantic_recall_never_uses_remote_embedding_or_cold_model(monkeypatch):
    from app.services.core import embedding_service
    rows = [ContextItem("a", "memory", "private note", "a", "hash")]
    embed = MagicMock(return_value=[[1, 0], [1, 0]])
    for provider, model in [("openai", object()), ("sentence-transformers", None)]:
        monkeypatch.setattr(embedding_service, "_embedding_service_instance", SimpleNamespace(
            provider=provider, _st_model=model, embed_batch_simple=embed))
        scores, method = await local_semantic_scores("decision", rows)
        assert scores == {} and method == "local_model_unavailable" and not embed.called
    monkeypatch.setattr(embedding_service, "_embedding_service_instance", SimpleNamespace(
        provider="sentence-transformers", _st_model=object(), embed_batch_simple=embed))
    scores, method = await local_semantic_scores("decision", rows)
    assert scores == {"a": 1.0} and method == "local_semantic"


@pytest.mark.asyncio
async def test_source_linked_memory_is_not_recalled_or_approved_after_edit(agent_scope, db_session):
    definitions, context = await actors(agent_scope, db_session, ["memory_read:v1"])
    actor = next(member for member in context.group_snapshot.members if str(member.agent_id) == definitions[1]["id"])
    context = context.model_copy(update={"group_snapshot": None, "agent_snapshot": actor, "model_requested": actor.config.model})
    source = await message(db_session, agent_scope, "Remember ORCHID uses SQLite.", -2)
    repository = AgentMemoryRepository(db_session, context.user_id, context.workspace_id, agent_id=actor.agent_id)
    entry = await repository.create(uuid4(), "ORCHID uses SQLite", provenance={"source_message_id": str(source.id),
        "source_message_hash": message_digest(source), "source_quote": source.content})
    await db_session.execute(update(Message).where(Message.id == source.id).values(content="Actually use PostgreSQL."))
    await db_session.commit()
    from app.schemas.agents import AgentMemoryResolve
    with pytest.raises(HTTPException):
        await repository.resolve(entry["id"], AgentMemoryResolve(expected_revision=1, action="approve"))
    selected, _ = await recall_actor_memory(db_session, context, "ORCHID")
    assert not selected


@pytest.mark.asyncio
async def test_memory_correction_preserves_expiry_when_not_changed(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    repository = AgentMemoryRepository(db_session, agent_scope.users[0], agent_scope.workspaces[0], agent_id=UUID(definitions[0]["id"]))
    entry = await repository.create(uuid4(), "Original", expiry_days=7)
    from app.schemas.agents import AgentMemoryUpdate
    saved = await repository.update(entry["id"], AgentMemoryUpdate(expected_revision=1, content="Corrected"))
    assert saved["expires_at"] == entry["expires_at"] and saved["revision"] == 2


@pytest.mark.asyncio
async def test_concurrent_memory_corrections_do_not_lose_an_update(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    base = f"/agents/memory/agent/{definitions[0]['id']}"
    created = await agent_scope.client.post(base, params=agent_scope.query, json={"content": "Original"})
    endpoint = base + "/" + created.json()["id"]
    responses = await asyncio.gather(*(agent_scope.client.put(endpoint, params=agent_scope.query,
        json={"expected_revision": 1, "content": text}) for text in ["Correction A", "Correction B"]))
    assert sorted(row.status_code for row in responses) == [200, 409]
    rows = (await agent_scope.client.get(base, params=agent_scope.query)).json()["items"]
    assert len(rows) == 1 and rows[0]["revision"] == 2


def test_chat_answer_cache_is_bound_to_turn_not_just_repeated_question():
    from app.services.conversation.chat_pipeline import ChatPipeline
    pipeline = ChatPipeline(None)
    values = {"query": "Remember our choice", "conversation_id": uuid4(), "has_image": False,
        "image_generation_mode": False, "image_hash": "none", "model": None, "document_ids": None}
    pipeline._current_user_message_id = uuid4()
    first = pipeline._build_dedup_cache_query(**values)
    pipeline._current_user_message_id = uuid4()
    assert first != pipeline._build_dedup_cache_query(**values)
    assert "Remember our choice" not in first and ChatPipeline._CACHE_POLICY_VERSION in first
