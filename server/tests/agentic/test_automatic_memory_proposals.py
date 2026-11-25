"""Exact-user memory suggestions require grants/review and atomic publication."""
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import AgentMemoryEntry, Message, MessageRole
from app.schemas.agents import AgentMemoryResolve
from app.services.agentic.actor_execution import IndependentAgentExecution
from app.services.agentic.contracts import ExecutionContext, RunBudget
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.memory_repository import AgentMemoryRepository
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import actors, provider

QUOTE = "Please remember that I prefer short Python examples."


async def scope_context(scope, db, grant=True):
    item = await create(scope, body(config={"capability": "AssistantAgent", "model": "fixture-text",
        "tool_ids": ["memory_propose:v1"] if grant else []}))
    joined = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query,
        json={"agent_id": item["id"]})
    assert joined.status_code == 201, joined.text
    snapshot = await AgentDefinitionRepository(db, scope.users[0], scope.workspaces[0]).dispatch_snapshot(
        scope.conversation, UUID(item["id"]), 1)
    return ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
        agent_snapshot=snapshot, model_requested="fixture-text", workflow_variant="p3")


async def prepare(scope, db, monkeypatch, *, grant=True, quote=QUOTE, group=False):
    if group:
        definitions, context = await actors(scope, db, ["memory_propose:v1"])
        context.agent_snapshot = next(item for item in context.group_snapshot.members if str(item.agent_id) == definitions[1]["id"])
        context.model_requested = "fixture-text"
    else:
        context = await scope_context(scope, db, grant)
    user = Message(conversation_id=context.conversation_id, created_by=context.user_id, role=MessageRole.USER, content=quote)
    db.add(user)
    await db.commit()
    context.request_message_id = user.id
    provider(monkeypatch, [{"action": "finish", "content": "You can review the memory suggestion before it is used."}])
    runtime = IndependentAgentExecution(db, context=context, question=quote, budget=RunBudget(max_input_tokens=32000))
    _ = [event async for event in runtime.stream()]
    assert runtime.result.status == "completed", runtime.result
    return context, runtime.result, user.id


@pytest.mark.asyncio
async def test_suggestion_is_pending_scoped_exact_quote_and_idempotent(agent_scope, db_session, monkeypatch):
    context, result, source_id = await prepare(agent_scope, db_session, monkeypatch)
    final = await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    rows = list(await db_session.scalars(select(AgentMemoryEntry).where(AgentMemoryEntry.workspace_id == context.workspace_id)))
    assert len(rows) == 1
    entry = rows[0]
    assert entry.status == "pending" and entry.content == QUOTE
    assert entry.agent_id == context.agent_snapshot.agent_id and entry.conversation_id is None
    assert entry.provenance_json["source_message_id"] == str(source_id)
    assert final.metadata["memory_proposals"][0]["review_required"] is True
    repo = AgentMemoryRepository(db_session, context.user_id, context.workspace_id, agent_id=entry.agent_id)
    assert (await repo.list("approved", for_actor=True))["items"] == []
    await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert len(list(await db_session.scalars(select(AgentMemoryEntry.id).where(AgentMemoryEntry.workspace_id == context.workspace_id)))) == 1
    approved = await repo.resolve(entry.id, AgentMemoryResolve(action="approve", expected_revision=1))
    assert approved["status"] == "approved"


@pytest.mark.asyncio
@pytest.mark.parametrize("grant,quote", [(False, QUOTE), (True, "Do not remember that I prefer short examples."),
    (True, "Explain Python loops."), (True, "Please remember that my email is private@example.test.")])
async def test_no_implicit_grant_negated_transient_or_pii_proposal(agent_scope, db_session, monkeypatch, grant, quote):
    context, result, _ = await prepare(agent_scope, db_session, monkeypatch, grant=grant, quote=quote)
    final = await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert final.metadata["memory_proposals"] == []
    assert not await db_session.scalar(select(AgentMemoryEntry.id).where(AgentMemoryEntry.workspace_id == context.workspace_id))


@pytest.mark.asyncio
async def test_group_suggestion_is_shared_scope_not_private_agent_memory(agent_scope, db_session, monkeypatch):
    context, result, _ = await prepare(agent_scope, db_session, monkeypatch, group=True)
    final = await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    entry = await db_session.scalar(select(AgentMemoryEntry).where(AgentMemoryEntry.workspace_id == context.workspace_id))
    assert entry and entry.agent_id is None and entry.conversation_id == context.conversation_id
    assert entry.content == QUOTE and "MEMORY-Beta" not in entry.content
    assert final.metadata["memory_proposals"][0]["scope"] == "group"


@pytest.mark.asyncio
async def test_suggestion_rolls_back_with_uncommitted_answer(agent_scope, db_session, monkeypatch):
    context, result, _ = await prepare(agent_scope, db_session, monkeypatch)
    await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None, commit=False)
    assert await db_session.scalar(select(AgentMemoryEntry.id).where(AgentMemoryEntry.workspace_id == context.workspace_id))
    await db_session.rollback()
    assert not await db_session.scalar(select(AgentMemoryEntry.id).where(AgentMemoryEntry.workspace_id == context.workspace_id))


@pytest.mark.asyncio
async def test_source_change_after_suggestion_prevents_approval(agent_scope, db_session, monkeypatch):
    context, result, source_id = await prepare(agent_scope, db_session, monkeypatch)
    await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    entry = await db_session.scalar(select(AgentMemoryEntry).where(AgentMemoryEntry.workspace_id == context.workspace_id))
    await db_session.execute(update(Message).where(Message.id == source_id).values(content="Corrected preference"))
    await db_session.commit()
    repo = AgentMemoryRepository(db_session, context.user_id, context.workspace_id, agent_id=entry.agent_id)
    with pytest.raises(Exception):
        await repo.resolve(entry.id, AgentMemoryResolve(action="approve", expected_revision=1))


@pytest.mark.asyncio
async def test_optional_memory_capacity_does_not_discard_successful_answer(agent_scope, db_session, monkeypatch):
    from fastapi import HTTPException
    from unittest.mock import AsyncMock
    context, result, _ = await prepare(agent_scope, db_session, monkeypatch)
    monkeypatch.setattr(AgentMemoryRepository, "create", AsyncMock(side_effect=HTTPException(409,
        "Memory scope limit reached; remove old entries first")))
    final = await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert final.message.content == result.answer and final.metadata["memory_proposals"] == []


@pytest.mark.asyncio
async def test_stale_source_duplicate_is_not_reused_for_new_suggestion(agent_scope, db_session, monkeypatch):
    context, result, source_id = await prepare(agent_scope, db_session, monkeypatch)
    await AgenticResultFinalizer(db_session).finalize(result=result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    await db_session.execute(update(Message).where(Message.id == source_id).values(content="Corrected preference"))
    await db_session.commit()
    new_source = Message(conversation_id=context.conversation_id, created_by=context.user_id,
        role=MessageRole.USER, content=QUOTE)
    db_session.add(new_source)
    await db_session.commit()
    repo = AgentMemoryRepository(db_session, context.user_id, context.workspace_id, agent_id=context.agent_snapshot.agent_id)
    proposed = await repo.create(uuid4(), QUOTE, expiry_days=90, provenance={
        "source_message_id": str(new_source.id), "source_message_hash": __import__(
            'app.services.conversation.context_service', fromlist=['message_digest']).message_digest(new_source),
        "conversation_id": str(context.conversation_id)})
    assert proposed["provenance"]["source_message_id"] == str(new_source.id)
    assert len(list(await db_session.scalars(select(AgentMemoryEntry.id).where(
        AgentMemoryEntry.workspace_id == context.workspace_id)))) == 2
