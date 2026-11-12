"""Real Memori storage/search, deterministic embeddings and model-boundary doubles."""
import json
from uuid import UUID, uuid4

import numpy as np
import pytest
from fastapi import HTTPException
from sqlalchemy import delete, select, update

from app.db.models import MemoriEntity, MemoriEntityFact, MemoriPendingFact
from app.db.session import AsyncSessionLocal
from app.services.agentic.adapters.personal_memori import register_personal_memori_tool
from app.services.agentic.contracts import ExecutionContext, WorkflowVariant
from app.services.agentic.definitions import AgentDefinitionRepository, catalog
from app.services.agentic.dispatch import ensure_dispatch_valid
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.tool_registry import ToolRegistry
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import actors, provider, run


TOOL = "personal_memori_search:v1"


async def direct(scope, db, tools=(TOOL,)):
    agent = await create(scope, body(config={"capability": "AssistantAgent", "model": "fixture-text", "tool_ids": list(tools)}))
    response = await scope.client.post(f"/agents/conversations/{scope.conversation}/members",
        params=scope.query, json={"agent_id": agent["id"]})
    assert response.status_code == 201
    snapshot = await AgentDefinitionRepository(db, scope.users[0], scope.workspaces[0]).dispatch_snapshot(scope.conversation, UUID(agent["id"]), 1)
    return ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0],
        conversation_id=scope.conversation, agent_snapshot=snapshot, model_requested="fixture-text", workflow_variant=WorkflowVariant.P3)


async def facts(db, scope, monkeypatch):
    monkeypatch.setattr("app.services.memori.recall_service.embed_texts_sync", lambda _: [[1.0, 0.0]])
    rows = []
    for user, workspace, content in [(scope.users[0], scope.workspaces[0], "PERSONAL PYTHON EXAMPLES"),
            (scope.users[1], scope.workspaces[0], "OTHER USER SECRET"),
            (scope.users[0], scope.workspaces[1], "OTHER WORKSPACE SECRET")]:
        entity = MemoriEntity(external_id=str(user), workspace_id=workspace)
        db.add(entity)
        await db.flush()
        fact = MemoriEntityFact(entity_id=entity.id, content=content, memory_type="memory", source_type="manual",
            content_embedding=np.array([1.0, 0.0], dtype=np.float32).tobytes())
        db.add(fact)
        rows.append(fact)
    await db.flush()
    db.add(MemoriPendingFact(entity_id=rows[0].entity_id, content="PENDING NEVER READ", content_hash="p" * 64))
    db.add(MemoriEntityFact(entity_id=rows[0].entity_id, content="STUDY NOT PERSONAL", memory_type="study",
        source_type="manual", content_embedding=np.array([1.0, 0.0], dtype=np.float32).tobytes()))
    await db.commit()
    return rows


@pytest.mark.asyncio
async def test_existing_semantic_recall_is_scoped_and_requires_opt_in(agent_scope, db_session, monkeypatch):
    context = await direct(agent_scope, db_session)
    rows = await facts(db_session, agent_scope, monkeypatch)
    registry = ToolRegistry()
    register_personal_memori_tool(registry, db_session)
    result, _ = await registry.execute(TOOL, context=context, step_key="personal", tool_input={"query": "Python examples"})
    assert result.success and result.data["items"] == [{"id": rows[0].id, "content": rows[0].content}]
    assert result.evidence == [] and result.data["untrusted_context"]
    assert set(context.personal_memori_read_hashes) == {rows[0].id}
    await ensure_dispatch_valid(context, db_session)
    forged, _ = await registry.execute(TOOL, context=context, step_key="forged", tool_input={"query": "Python", "entity_id": str(agent_scope.users[1])})
    assert not forged.success and forged.error_code == "TOOL_INPUT_INVALID"
    values = await catalog(db_session, agent_scope.users[0], agent_scope.workspaces[0])
    assert any(TOOL in item["tool_ids"] for item in values["capabilities"])
    assert all(TOOL not in item["config"]["tool_ids"] for item in values["templates"])


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["group", "edit", "ungranted"])
async def test_personal_memori_does_not_leak_into_groups_edits_or_ungranted_actors(agent_scope, db_session, monkeypatch, mode):
    if mode == "group":
        definitions, context = await actors(agent_scope, db_session, [TOOL])
        context.agent_snapshot = next(item for item in context.group_snapshot.members if str(item.agent_id) == definitions[1]["id"])
        context.model_requested = "fixture-text"
    else:
        context = await direct(agent_scope, db_session, () if mode == "ungranted" else (TOOL,))
        if mode == "edit":
            context.request_source = "edit_reprocess"
    registry = ToolRegistry()
    register_personal_memori_tool(registry, db_session)
    result, _ = await registry.execute(TOOL, context=context, step_key="denied", tool_input={"query": "Python"})
    assert not result.success
    assert result.error_code == {"group": "PERSONAL_MEMORI_DIRECT_CHAT_ONLY", "edit": "PERSONAL_MEMORI_SKIPPED_FOR_EDIT",
        "ungranted": "AGENT_TOOL_NOT_GRANTED"}[mode]
    assert not context.personal_memori_read_hashes


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["delete", "edit", "move_scope"])
async def test_changed_personal_fact_blocks_publication_even_after_model_returns(agent_scope, db_session, monkeypatch, change):
    context = await direct(agent_scope, db_session)
    rows = await facts(db_session, agent_scope, monkeypatch)
    calls = 0
    async def complete(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            action = {"action": "tool", "tool": TOOL, "arguments": {"query": "Python examples"}}
        else:
            assert "PERSONAL PYTHON EXAMPLES" in json.dumps(args[0])
            if change == "delete":
                await db_session.execute(delete(MemoriEntityFact).where(MemoriEntityFact.id == rows[0].id))
            else:
                await db_session.execute(update(MemoriEntityFact).where(MemoriEntityFact.id == rows[0].id).values(
                    **({"content": "Changed"} if change == "edit" else {"entity_id": rows[1].entity_id})))
            await db_session.commit()
            action = {"action": "finish", "content": "Stale fact must not be published."}
        return json.dumps(action), "fixture", "fixture-text"
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: type("Provider", (), {"generate_completion": staticmethod(complete)})())
    execution, events = await run(db_session, context)
    assert execution.result.status == "failed" and calls == 2
    assert "Stale fact must not" not in json.dumps([event.model_dump(mode="json") for event in events])


@pytest.mark.asyncio
async def test_finalizer_rechecks_memori_and_raw_recall_is_not_next_turn_history(agent_scope, db_session, monkeypatch):
    context = await direct(agent_scope, db_session)
    rows = await facts(db_session, agent_scope, monkeypatch)
    provider(monkeypatch, [{"action": "tool", "tool": TOOL, "arguments": {"query": "Python examples"}},
        {"action": "finish", "content": "A short tailored example."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    await db_session.execute(delete(MemoriEntityFact).where(MemoriEntityFact.id == rows[0].id))
    await db_session.commit()
    with pytest.raises(HTTPException):
        await ensure_dispatch_valid(context, db_session, lock=True)
    await db_session.rollback()
    fresh = context.model_copy(update={"run_id": uuid4(), "personal_memori_read_hashes": {}})
    mock = provider(monkeypatch, [{"action": "finish", "content": "Another example."}])
    followup, _ = await run(db_session, fresh)
    assert followup.result.status == "completed"
    assert "PERSONAL PYTHON EXAMPLES" not in json.dumps(mock.generate_completion.await_args.args[0])


@pytest.mark.asyncio
async def test_personal_memori_revoked_after_draft_blocks_atomic_finalizer(agent_scope, db_session, monkeypatch):
    context = await direct(agent_scope, db_session)
    rows = await facts(db_session, agent_scope, monkeypatch)
    fact_id = rows[0].id
    provider(monkeypatch, [{"action": "tool", "tool": TOOL, "arguments": {"query": "Python examples"}},
        {"action": "finish", "content": "A short tailored example."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    await db_session.rollback()
    async with AsyncSessionLocal() as other:
        await other.execute(delete(MemoriEntityFact).where(MemoriEntityFact.id == fact_id))
        await other.commit()
    with pytest.raises(HTTPException):
        await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
    await db_session.rollback()
    from app.db.models import AgentRun, Message
    parent = await db_session.get(AgentRun, context.run_id)
    assert parent.response_message_id is None
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))
