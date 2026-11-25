"""Direct Coordinator dispatch: real DB/runtime, deterministic provider boundary."""

import hashlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select, update

from app.db.models import AgentDefinition, AgentRun, ConversationAgentMembership, Document, Message, MessageRole, WorkspaceUser
from app.schemas.chat import ChatStreamRequest, MessageCreate
from app.services.agentic.contracts import Evidence, ExecutionContext, RunBudget, ToolResult, WorkflowVariant
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.dispatch import ensure_dispatch_valid
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.test_source_constraint import _register_result


async def coordinator(scope, *, source_grant=False):
    value = body(name="Trợ lý học tập", config={"capability": "AssistantAgent" if source_grant else "CoordinatorAgent", "instructions": "PRIVATE: explain concisely",
                  "model": "fixture-text", "temperature": 0.3, "max_output_tokens": 720,
                  "tool_ids": ["search_multimodal_evidence:v2"] if source_grant else []})
    agent = await create(scope, value)
    response = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query,
                                       json={"agent_id": agent["id"]})
    assert response.status_code == 201, response.text
    return agent


@pytest.mark.parametrize("schema", [MessageCreate, ChatStreamRequest])
@pytest.mark.parametrize("values", [
    {"agent_id": uuid4()}, {"agent_revision": 1}, {"agent_id": uuid4(), "agent_revision": True},
    {"agent_id": uuid4(), "agent_revision": 1, "has_image": True},
    {"agent_id": uuid4(), "agent_revision": 1, "agent_variant": "p0", "max_agent_steps": 3},
])
def test_direct_request_rejects_ambiguous_or_unsupported_input(schema, values):
    fields = {"content": "Explain alpha"} if schema is MessageCreate else {
        "question": "Explain alpha", "workspace_id": uuid4(), "conversation_id": uuid4(),
    }
    with pytest.raises(ValidationError):
        schema(**fields, **values)


@pytest.mark.asyncio
async def test_dispatch_snapshot_is_private_and_scoped_to_owner(agent_scope, db_session):
    scope = agent_scope
    agent = await coordinator(scope)
    repo = AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0])
    snapshot = await repo.dispatch_snapshot(scope.conversation, UUID(agent["id"]), 1)
    assert snapshot.config.model == "fixture-text"
    assert "PRIVATE" not in json.dumps(snapshot.public_identity())
    with pytest.raises(HTTPException) as stale:
        await repo.dispatch_snapshot(scope.conversation, snapshot.agent_id, 2)
    assert stale.value.status_code == 409
    with pytest.raises(HTTPException) as foreign:
        await AgentDefinitionRepository(db_session, scope.users[1], scope.workspaces[0]).dispatch_snapshot(scope.conversation, snapshot.agent_id, 1)
    assert foreign.value.status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("capability", ["MultimodalEvidenceAgent", "LearningDecisionAgent", "CriticVerificationAgent"])
async def test_all_agent_roles_keep_their_configured_identity(agent_scope, db_session, capability):
    scope = agent_scope
    agent = await create(scope, body(config={"capability": capability, "tool_ids": []}))
    response = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query, json={"agent_id": agent["id"]})
    assert response.status_code == 201
    snapshot = await AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0]).dispatch_snapshot(scope.conversation, UUID(agent["id"]), 1)
    assert snapshot.config.capability == capability


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["disabled", "removed", "revoked", "revision", "model"])
async def test_dispatch_rechecks_revoke_and_snapshot_at_execution(agent_scope, db_session, change):
    scope = agent_scope
    agent = await coordinator(scope)
    snapshot = await AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0]).dispatch_snapshot(scope.conversation, UUID(agent["id"]), 1)
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
                               source_constraint="source_only", workflow_variant="p3", model_requested="fixture-text", agent_snapshot=snapshot)
    await ensure_dispatch_valid(context, db_session)
    if change == "disabled":
        await db_session.execute(update(AgentDefinition).where(AgentDefinition.id == snapshot.agent_id).values(status="disabled"))
    elif change == "removed":
        await db_session.execute(update(ConversationAgentMembership).where(ConversationAgentMembership.agent_id == snapshot.agent_id).values(status="removed"))
    elif change == "revoked":
        from sqlalchemy import delete
        await db_session.execute(delete(WorkspaceUser).where(WorkspaceUser.user_id == scope.users[0], WorkspaceUser.workspace_id == scope.workspaces[0]))
    elif change == "revision":
        await db_session.execute(update(AgentDefinition).where(AgentDefinition.id == snapshot.agent_id).values(current_revision=2))
    else:
        context.model_requested = "borrowed-model"
    await db_session.commit()
    with pytest.raises(HTTPException):
        await ensure_dispatch_valid(context, db_session)


@pytest.mark.asyncio
async def test_direct_pipeline_allows_background_without_forcing_source_only(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    agent = await coordinator(scope)
    provider = SimpleNamespace(generate_completion=AsyncMock(side_effect=[
        (json.dumps({"action": "finish", "content": "Here is a provisional practice plan."}), "fake", "fixture-text"),
    ]))
    observed = []
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools", _register_result(ToolResult(success=True, evidence=[]), observed))
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input", AsyncMock(return_value=SimpleNamespace(passed=True)))
    events = [event async for event in ChatPipeline(db_session).stream_response(
        query="Explain alpha", conversation_id=scope.conversation, workspace_id=scope.workspaces[0], request_user_id=scope.users[0],
        agent_id=UUID(agent["id"]), agent_revision=1, model="composer-model-must-not-win", execution_mode="fast", agent_variant="p0",
    )]
    assert not [event.data for event in events if event.type == StreamEventType.ERROR]
    metadata = next(event.data for event in events if event.type == StreamEventType.METADATA)
    assert metadata["responding_agent"]["id"] == agent["id"]
    assert metadata["agent_status"] == "completed"
    assert metadata["source_constraint"] is None
    assert metadata["agent_variant"] == "p3"
    assert provider.generate_completion.await_args.kwargs["model"] == "fixture-text"
    run = await db_session.get(AgentRun, UUID(metadata["agent_run_id"]))
    assert run.state_json["execution_context"]["agent_snapshot"]["config"]["instructions"].startswith("PRIVATE")
    assert run.workflow_version == "independent-agents:v3"
    assert len(run.state_json["actor_runs"]) == 1
    assert "PRIVATE" not in json.dumps([event.data for event in events], ensure_ascii=False, default=str)
    db_session.expire_all()
    rows = list((await db_session.scalars(select(Message).where(Message.conversation_id == scope.conversation, Message.role == MessageRole.ASSISTANT))).all())
    assert len(rows) == 1
    assert rows[0].message_metadata["responding_agent"]["id"] == agent["id"]
    user_rows = list(await db_session.scalars(select(Message).where(Message.conversation_id == scope.conversation,
        Message.role == MessageRole.USER)))
    assert len(user_rows) == 1 and user_rows[0].created_by == scope.users[0]
    assert provider.generate_completion.await_count == 1


@pytest.mark.asyncio
async def test_direct_supported_answer_uses_config_and_finalizer_rejects_removed_member(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    agent = await coordinator(scope, source_grant=True)
    snapshot = await AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0]).dispatch_snapshot(scope.conversation, UUID(agent["id"]), 1)
    source = Document(workspace_id=scope.workspaces[0], created_by=scope.users[0], title="Direct fixture", source="text", doc_type="text", status="READY")
    db_session.add(source)
    await db_session.commit()
    excerpt = "Alpha is supported by the selected source."
    evidence = Evidence(document_id=source.id, excerpt=excerpt, retrieval_score=0.9, content_hash=hashlib.sha256(excerpt.encode()).hexdigest(),
                        access_scope=f"workspace:{scope.workspaces[0]}", tool_name="search_multimodal_evidence", tool_version="v2")
    answer = "Alpha is supported by the selected source [1]."
    verdict = json.dumps({"claims": [{"claim_id": "c1", "claim": answer, "claim_type": "factual", "status": "supported", "confidence": 0.98,
                          "evidence_indices": [1], "reason_summary": "Direct match."}], "action": "accept", "confidence": 0.98,
                          "summary": "Supported.", "follow_up_queries": [], "revised_answer": None})
    provider = SimpleNamespace(generate_completion=AsyncMock(side_effect=[(answer, "fake", "fixture-text"), (verdict, "fake", "fixture-text")]))
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools", _register_result(ToolResult(success=True, evidence=[evidence]), []))
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.agents.critic_agent.get_ai_provider_manager", lambda: provider)
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
                               agent_snapshot=snapshot, model_requested="fixture-text", document_ids=[source.id], workflow_variant=WorkflowVariant.P3, source_constraint="source_only")
    execution = AgenticWorkflowExecution(db_session, context=context, question="Explain alpha with evidence.", budget=RunBudget(), top_k=3, defer_finalization=True)
    _ = [event async for event in execution.stream()]
    assert execution.result.status == "completed", execution.result
    draft_call = provider.generate_completion.await_args_list[0]
    assert "PRIVATE: explain concisely" in draft_call.args[0][0]["content"]
    assert draft_call.kwargs["model"] == "fixture-text"
    assert draft_call.kwargs["temperature"] == 0.3
    assert draft_call.kwargs["max_tokens"] == 720
    await db_session.execute(update(ConversationAgentMembership).where(ConversationAgentMembership.agent_id == snapshot.agent_id).values(status="removed"))
    await db_session.commit()
    with pytest.raises(HTTPException):
        await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context, conversation_id=scope.conversation, requested_model=None)
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == scope.conversation, Message.role == MessageRole.ASSISTANT))


@pytest.mark.asyncio
async def test_invalid_target_does_not_persist_a_turn(agent_scope, db_session):
    scope = agent_scope
    events = [event async for event in ChatPipeline(db_session).stream_response(
        query="Explain alpha", conversation_id=scope.conversation, workspace_id=scope.workspaces[0], request_user_id=scope.users[0],
        agent_id=uuid4(), agent_revision=1,
    )]
    assert any(event.type == StreamEventType.ERROR and event.data["code"] == "AGENT_DISPATCH_REJECTED" for event in events)
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == scope.conversation))


@pytest.mark.asyncio
async def test_recovery_rejects_losing_or_replacing_private_agent_snapshot(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    agent = await coordinator(scope, source_grant=True)
    snapshot = await AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0]).dispatch_snapshot(scope.conversation, UUID(agent["id"]), 1)
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
                               source_constraint="source_only", workflow_variant="p3", model_requested="fixture-text", agent_snapshot=snapshot)
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools", _register_result(ToolResult(success=True, evidence=[]), []))
    original = AgenticWorkflowExecution(db_session, context=context, question="Explain alpha", budget=RunBudget(), top_k=3, defer_finalization=True)
    _ = [event async for event in original.stream()]
    assert original.result.status == "refused"
    for changed in [None, snapshot.model_copy(update={"name": "Different persona"})]:
        resumed = AgenticWorkflowExecution(db_session, context=context.model_copy(update={"agent_snapshot": changed}),
                                          question="Explain alpha", budget=RunBudget(), top_k=3, defer_finalization=True, resume=True)
        with pytest.raises(ValueError, match="Recovery Agent"):
            _ = [event async for event in resumed.stream()]
