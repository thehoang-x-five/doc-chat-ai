"""Real isolated PostgreSQL/HTTP admission and deterministic provider-boundary tests."""
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select, update

from app.db.models import AgentRun, ConversationAgentGroup, ConversationAgentMembership, Document, Message, WorkflowOutbox
from app.schemas.agents import AgentConfig, AgentGroupConfig
from app.services.agentic.contracts import ExecutionContext, RunBudget, WorkflowVariant
from app.services.agentic.dispatch import ensure_dispatch_valid
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.group_execution import GroupExecution
from app.services.agentic.groups import AgentGroupRepository
from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
from tests.agentic.test_agent_definitions import agent_scope, body, create


async def room(scope, db, *, documents=(), reader_tools=()):
    agents = []
    for name, capability in [("Coordinator", "CoordinatorAgent"), ("Reader", "MultimodalEvidenceAgent"), ("Reviewer", "CriticVerificationAgent")]:
        agent = await create(scope, body(name=name, config={"capability": capability, "memory": [f"PRIVATE-{name}"],
                                                          "skill_ids": ["review"], "tool_ids": list(reader_tools) if capability == "MultimodalEvidenceAgent" else []}))
        response = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query, json={"agent_id": agent["id"]})
        assert response.status_code == 201, response.text
        agents.append(agent)
    config = {"enabled": True, "coordinator_id": agents[0]["id"], "skill_ids": ["plan"], "document_ids": list(documents),
              "memory": ["SHARED goal: practice regularly"], "max_rounds": 2}
    response = await scope.client.put(f"/agents/conversations/{scope.conversation}/group", params=scope.query,
                                     json={**config, "expected_revision": 0})
    assert response.status_code == 200, response.text
    repository = AgentGroupRepository(db, scope.users[0], scope.workspaces[0])
    snapshot = await repository.execution_snapshot(scope.conversation)
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
                               group_snapshot=snapshot, workflow_variant=WorkflowVariant.P3)
    return agents, context, repository


def fake_provider(monkeypatch, outputs):
    if isinstance(outputs[-1], str):
        outputs = [*outputs, {"answer": outputs[-1], "issues": []}]
    provider = SimpleNamespace(generate_completion=AsyncMock(side_effect=[(json.dumps(value) if not isinstance(value, str) else value, "fake", "fixture-text") for value in outputs]))
    monkeypatch.setattr("app.services.agentic.group_execution.get_ai_provider_manager", lambda: provider)
    return provider


@pytest.mark.parametrize("values", [
    {"skill_ids": ["shell"]}, {"skill_ids": ["review", "review"]}, {"memory": [""]},
    {"memory": ["x" * 2001]}, {"document_ids": [str(uuid4())] * 2},
])
def test_private_resource_validation(values):
    with pytest.raises(ValidationError):
        AgentConfig(**values)


@pytest.mark.parametrize("values", [{"enabled": True}, {"max_rounds": 0}, {"max_rounds": 13}, {"max_rounds": True}, {"skill_ids": ["shell"]}])
def test_group_config_is_strict(values):
    with pytest.raises(ValidationError):
        AgentGroupConfig(**values)


def test_assignment_limit_is_not_the_concurrency_limit_or_a_migration():
    from app.schemas.agents import AgentGroupCreate
    assert AgentGroupConfig(max_rounds=7).max_rounds == 7
    assert AgentGroupConfig(max_rounds=12).max_rounds == 12
    assert AgentGroupConfig().max_rounds == 2  # Legacy missing-field behavior stays unchanged.
    assert AgentGroupCreate.model_fields["max_rounds"].default == 7


@pytest.mark.asyncio
async def test_group_admission_owner_acl_and_cas(agent_scope, db_session):
    scope = agent_scope
    agents, context, repository = await room(scope, db_session)
    saved = await repository.read(scope.conversation)
    assert saved["revision"] == 1
    assert len(context.group_snapshot.members) == 3
    response = await scope.client.put(f"/agents/conversations/{scope.conversation}/group", params=scope.query,
        json={**saved["config"], "expected_revision": 0})
    assert response.status_code == 409
    for user in scope.users[1:]:
        scope.current["id"] = user
        response = await scope.client.get(f"/agents/conversations/{scope.conversation}/group", params=scope.query)
        assert response.status_code == 403
    scope.current["id"] = scope.users[0]
    response = await scope.client.put(f"/agents/conversations/{scope.conversation}/group", params=scope.query,
        json={**saved["config"], "coordinator_id": agents[1]["id"], "expected_revision": 1})
    assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["group", "membership", "agent", "foreign_snapshot"])
async def test_group_current_scope_is_rechecked(agent_scope, db_session, change):
    scope = agent_scope
    _, context, _ = await room(scope, db_session)
    await ensure_dispatch_valid(context, db_session)
    if change == "group":
        await db_session.execute(update(ConversationAgentGroup).where(ConversationAgentGroup.conversation_id == scope.conversation).values(revision=2))
    elif change == "membership":
        await db_session.execute(update(ConversationAgentMembership).where(ConversationAgentMembership.agent_id == context.group_snapshot.members[0].agent_id).values(status="removed"))
    elif change == "agent":
        context.group_snapshot.members[0].config.instructions = "unsaved instructions"
    else:
        context.user_id = scope.users[1]
    await db_session.commit()
    with pytest.raises(HTTPException):
        await ensure_dispatch_valid(context, db_session)


@pytest.mark.asyncio
async def test_real_peer_question_and_final_publication_with_private_memory_isolation(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    agents, context, _ = await room(scope, db_session)
    provider = fake_provider(monkeypatch, [
        {"next": {"agent_id": agents[1]["id"], "task": "Suggest a practice plan", "kind": "request"}},
        {"content": "Draft: practice daily", "request": {"agent_id": agents[2]["id"], "task": "Is this measurable?", "kind": "challenge"}},
        {"content": "Use two exercises and a self-check", "request": None},
        "Practice two exercises each day, then check your answers.",
    ])
    execution = GroupExecution(db_session, context=context, question="Help me plan my learning", budget=RunBudget())
    events = [event async for event in execution.stream()]
    assert execution.result.status == "completed", execution.result
    assert len(execution.result.collaboration) == 4
    assert [entry["author"]["id"] for entry in execution.result.collaboration] == [agents[0]["id"], agents[1]["id"], agents[1]["id"], agents[2]["id"]]
    assert execution.result.collaboration[3]["reply_to"] == execution.result.collaboration[2]["id"]
    assert len([e for e in events if e.event_type == "agent_message"]) == 4
    assert provider.generate_completion.await_count == 5
    for call in provider.generate_completion.await_args_list:
        prompt = json.dumps(call.args[0])
        assert "PRIVATE-" not in prompt
        assert "SHARED goal" in prompt
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=scope.conversation, requested_model=None)
    assert published.metadata["responding_agent"]["id"] == agents[0]["id"]
    assert published.metadata["source_constraint"] is None
    assert published.citations == []
    assert len(published.metadata["collaboration"]) == 4
    repeated = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=scope.conversation, requested_model=None)
    assert repeated.message.id == published.message.id
    message_id = published.message.id
    db_session.expire_all()
    message = await db_session.get(Message, message_id)
    assert message.message_metadata["group_revision"] == 1
    assert "PRIVATE-" not in json.dumps(message.message_metadata)


@pytest.mark.asyncio
@pytest.mark.parametrize("target", ["self", "foreign"])
async def test_forged_handoff_is_not_a_model_call(agent_scope, db_session, monkeypatch, target):
    scope = agent_scope
    agents, context, _ = await room(scope, db_session)
    provider = fake_provider(monkeypatch, [{"next": {"agent_id": agents[0]["id"] if target == "self" else str(uuid4()), "task": "Do work"}}])
    execution = GroupExecution(db_session, context=context, question="Plan", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert execution.result.status == "failed"
    assert execution.result.error_code == "AGENT_HANDOFF_TARGET_INVALID"
    assert provider.generate_completion.await_count == 1
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == scope.conversation))


@pytest.mark.asyncio
async def test_no_evidence_does_not_force_source_only_and_fake_citation_fails(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    _, context, _ = await room(scope, db_session)
    fake_provider(monkeypatch, [{"next": None}, "General advice without any fabricated source [1]."])
    execution = GroupExecution(db_session, context=context, question="Plan", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert execution.result.error_code == "GROUP_CITATION_INVALID"
    assert context.source_constraint is None


@pytest.mark.asyncio
async def test_revocation_after_generation_blocks_atomic_publication(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    _, context, _ = await room(scope, db_session)
    fake_provider(monkeypatch, [{"next": None}, "A provisional study plan."])
    execution = GroupExecution(db_session, context=context, question="Plan", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert execution.result.status == "completed"
    await db_session.execute(update(ConversationAgentGroup).where(ConversationAgentGroup.conversation_id == scope.conversation).values(revision=2))
    await db_session.commit()
    with pytest.raises(HTTPException):
        await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=scope.conversation, requested_model=None)
    await db_session.rollback()
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == scope.conversation))


@pytest.mark.asyncio
async def test_pipeline_routes_configured_group_without_explicit_mode(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    agents, _, _ = await room(scope, db_session)
    provider = SimpleNamespace(generate_completion=AsyncMock(return_value=(json.dumps({
        "action": "finish", "content": "Here is a provisional plan based on your request."}), "fake", "fixture-text")))
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input", AsyncMock(return_value=SimpleNamespace(passed=True)))
    events = [event async for event in ChatPipeline(db_session).stream_response(query="Help me plan learning",
        conversation_id=scope.conversation, workspace_id=scope.workspaces[0], request_user_id=scope.users[0],
        execution_mode="fast", agent_variant="p0")]
    assert not [event.data for event in events if event.type == StreamEventType.ERROR]
    metadata = next(event.data for event in events if event.type == StreamEventType.METADATA)
    assert metadata["source_constraint"] is None
    assert metadata["group_revision"] == 1
    assert metadata["responding_agent"]["id"] == agents[0]["id"]


@pytest.mark.asyncio
async def test_bound_documents_cannot_cross_workspace(agent_scope, db_session):
    scope = agent_scope
    document = Document(workspace_id=scope.workspaces[1], created_by=scope.users[0], title="Foreign", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    response = await scope.client.post("/agents", params=scope.query, json=body(config={"document_ids": [str(document.id)]}))
    assert response.status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("supported", [True, False])
@pytest.mark.parametrize("focused", [True, False])
async def test_group_citations_require_scoped_retrieval_and_claim_verification(agent_scope, db_session, monkeypatch, supported, focused):
    from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
    scope = agent_scope
    document = Document(workspace_id=scope.workspaces[0], created_by=scope.users[0], title="Alpha", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    doc_id = document.id
    agents, context, _ = await room(scope, db_session, documents=[str(doc_id)], reader_tools=["search_semantic_evidence:v2"])
    evidence = Evidence(document_id=doc_id, excerpt="Alpha is a concept.", title="Alpha", content_hash="hash-alpha",
                        access_scope=f"workspace:{scope.workspaces[0]}", tool_name="search_semantic_evidence", tool_version="v2")
    calls = []
    async def retrieve(_registry, tool, **kwargs):
        calls.append((tool, kwargs["context"].document_ids))
        return ToolResult(success=True, evidence=[evidence]), "test-group-key"
    monkeypatch.setattr("app.services.agentic.group_execution.ToolRegistry.execute", retrieve)
    fake_provider(monkeypatch, [{"next": {"agent_id": agents[1]["id"], "task": "Find Alpha"},
        **({"research_queries": ["Alpha specifics", "Alpha concept"]} if focused else {})},
        {"content": "Alpha is a concept.", "request": None},
        "Alpha is a concept [1]."])
    verdict = VerificationResult(action="accept" if supported else "refuse", claims=[{
        "claim_id": "c1", "claim_text": "Alpha is a concept", "status": "supported" if supported else "contradicted",
        "confidence": .9, "evidence_ids": [evidence.id]}])
    # Verification receives canonical, run-specific evidence IDs.
    async def verify(_critic, **kwargs):
        from app.services.agents.critic_agent import CriticVerificationAgent
        verdict.claims[0].claim_id = CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])[0].id
        verdict.claims[0].evidence_ids = [kwargs["evidence"][0].id]
        return verdict, "fake", "fixture-text"
    monkeypatch.setattr("app.services.agentic.group_execution.CriticVerificationAgent.verify", verify)
    execution = GroupExecution(db_session, context=context, question="What is Alpha?", budget=RunBudget(max_steps=8))
    _ = [event async for event in execution.stream()]
    assert calls == [("search_semantic_evidence:v2", [doc_id])] * (3 if focused else 1)
    if supported:
        assert execution.result.status == "completed", execution.result
        finalized = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=scope.conversation, requested_model=None)
        assert len(finalized.citations) == 1
        assert finalized.citations[0]["document_id"] == str(doc_id)
    else:
        assert execution.result.error_code == "GROUP_CITATION_UNVERIFIED"
        assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == scope.conversation))


@pytest.mark.asyncio
async def test_group_budget_is_shared_not_reset_per_agent(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    agents, context, _ = await room(scope, db_session)
    provider = fake_provider(monkeypatch, [{"next": {"agent_id": agents[1]["id"], "task": "Work"}},
        {"content": "A draft", "request": {"agent_id": agents[2]["id"], "task": "Review"}}])
    execution = GroupExecution(db_session, context=context, question="Plan", budget=RunBudget(max_steps=3))
    _ = [event async for event in execution.stream()]
    assert execution.result.error_code == "MAX_AGENT_STEPS"
    assert provider.generate_completion.await_count == 2
    run = await db_session.get(AgentRun, context.run_id)
    assert run.status == "failed"
    assert run.response_message_id is None


@pytest.mark.asyncio
@pytest.mark.parametrize("found", [True, False])
async def test_coordinator_finishing_early_still_searches_original_request(agent_scope, db_session, monkeypatch, found):
    from app.services.agentic.contracts import Evidence, ToolResult
    document = Document(workspace_id=agent_scope.workspaces[0], created_by=agent_scope.users[0],
                        title="Course notes", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    document_id = document.id
    _, context, _ = await room(agent_scope, db_session, documents=[str(document_id)], reader_tools=["search_semantic_evidence:v2"])
    calls = []
    async def retrieve(_registry, tool, **kwargs):
        calls.append(kwargs)
        evidence = [Evidence(document_id=document_id, excerpt="Python practice notes.", title="Course notes",
            content_hash="course", access_scope=f"workspace:{context.workspace_id}", tool_name="search_semantic_evidence", tool_version="v2")] if found else []
        return ToolResult(success=True, evidence=evidence), "research-query"
    monkeypatch.setattr("app.services.agentic.group_execution.ToolRegistry.execute", retrieve)
    provider = fake_provider(monkeypatch, [{"next": None},
        "The retrieved excerpts cannot establish the private exam date. Please upload the exam schedule."])
    execution = GroupExecution(db_session, context=context, question="According to my notes, when is my private exam?", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert execution.result.status == "completed", execution.result
    assert len(calls) == 1
    assert calls[0]["tool_input"]["query"] == execution.question
    assert calls[0]["context"].document_ids == [document_id]
    final_payload = json.loads(provider.generate_completion.await_args_list[-1].args[0][-1]["content"])
    assert final_payload["research"]["state"] == "searched"
    assert final_payload["research"]["external_search_authorized"] is False
    saved = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert saved.citations == []  # Retrieved but unused evidence is not attached to the answer.


@pytest.mark.asyncio
async def test_focused_research_is_scoped_deduplicated_and_bounded(agent_scope, db_session, monkeypatch):
    from app.services.agentic.contracts import ToolResult
    document = Document(workspace_id=agent_scope.workspaces[0], created_by=agent_scope.users[0],
                        title="Notes", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    _, context, _ = await room(agent_scope, db_session, documents=[str(document.id)], reader_tools=["search_semantic_evidence:v2"])
    calls = []
    async def retrieve(_registry, tool, **kwargs):
        calls.append(kwargs["tool_input"]["query"])
        return ToolResult(success=True), "focused-key"
    monkeypatch.setattr("app.services.agentic.group_execution.ToolRegistry.execute", retrieve)
    fake_provider(monkeypatch, [{"next": None, "research_queries": ["exam date", "exam location"]},
        "The retrieved excerpts cannot establish the date or location. Please share the exam notice."])
    execution = GroupExecution(db_session, context=context, question="Find the private exam date and location", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert execution.result.status == "completed", execution.result
    assert calls == [execution.question, "exam date", "exam location"]
    assert execution.result.usage["tool_calls"] == 3


@pytest.mark.asyncio
async def test_retrieval_outage_is_not_silently_reported_as_missing_evidence(agent_scope, db_session, monkeypatch):
    from app.services.agentic.contracts import ToolResult
    document = Document(workspace_id=agent_scope.workspaces[0], created_by=agent_scope.users[0],
                        title="Notes", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    _, context, _ = await room(agent_scope, db_session, documents=[str(document.id)], reader_tools=["search_semantic_evidence:v2"])
    async def retrieve(*args, **kwargs):
        return ToolResult(success=False, error_code="GROUP_RETRIEVAL_FAILED"), "outage-key"
    monkeypatch.setattr("app.services.agentic.group_execution.ToolRegistry.execute", retrieve)
    provider = fake_provider(monkeypatch, [{"next": None}])
    execution = GroupExecution(db_session, context=context, question="Find my exam date", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert execution.result.error_code == "GROUP_RETRIEVAL_FAILED"
    assert provider.generate_completion.await_count == 1
    assert execution.result.answer == ""


@pytest.mark.asyncio
async def test_explicit_source_constraint_can_publish_honest_missing_source_limitation(agent_scope, db_session, monkeypatch):
    _, context, _ = await room(agent_scope, db_session)
    context.source_constraint = "source_only"
    fake_provider(monkeypatch, [{"next": None}, "I cannot conclude the exam date from the supplied excerpts."])
    execution = GroupExecution(db_session, context=context, question="When is my exam?", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert execution.result.status == "refused", execution.result
    saved = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=context.conversation_id, requested_model=None)
    assert saved.citations == []
    assert saved.metadata["agent_status"] == "refused"


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_reference", [False, True])
async def test_incidental_source_citation_cannot_bypass_answer_review(agent_scope, db_session, monkeypatch, bad_reference):
    from app.services.agentic.contracts import Evidence, ToolResult
    document = Document(workspace_id=agent_scope.workspaces[0], created_by=agent_scope.users[0],
                        title="Course metadata", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    _, context, _ = await room(agent_scope, db_session, documents=[str(document.id)], reader_tools=["search_semantic_evidence:v2"])
    evidence = Evidence(document_id=document.id, title="Course metadata", excerpt="The course code is MALLOW-7319.",
                        content_hash="metadata", access_scope=f"workspace:{context.workspace_id}",
                        tool_name="search_semantic_evidence", tool_version="v2")
    async def retrieve(*args, **kwargs):
        return ToolResult(success=True, evidence=[evidence]), "metadata-key"
    monkeypatch.setattr("app.services.agentic.group_execution.ToolRegistry.execute", retrieve)
    answer = "Background knowledge: descent follows the negative gradient, without a global convergence guarantee."
    provider = fake_provider(monkeypatch, [{"next": None}, "The course code is MALLOW-7319 [1]. Descent always finds the global optimum.",
        {"answer": answer + (" [8]" if bad_reference else ""), "issues": ["Remove unrelated course facts and correct the unconditional guarantee."]}])
    verify = AsyncMock(side_effect=AssertionError("No retained document claims to verify"))
    monkeypatch.setattr("app.services.agentic.group_execution.CriticVerificationAgent.verify", verify)
    execution = GroupExecution(db_session, context=context, question="Explain descent using background knowledge", budget=RunBudget())
    _ = [event async for event in execution.stream()]
    assert provider.generate_completion.await_count == 3
    assert not verify.called
    if bad_reference:
        assert execution.result.error_code == "GROUP_CITATION_INVALID"
    else:
        assert execution.result.status == "completed", execution.result
        assert execution.result.answer == answer
        saved = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
            conversation_id=context.conversation_id, requested_model=None)
        assert saved.citations == []


@pytest.mark.asyncio
@pytest.mark.parametrize("repair,budget_steps", [(True, 8), (False, 8), (False, 3)])
async def test_plain_provider_reply_gets_one_typed_repair_within_original_budget(agent_scope, db_session, monkeypatch, repair, budget_steps):
    _, context, _ = await room(agent_scope, db_session)
    answer = "I cannot search the Internet from this group."
    outputs = ["Sorry, I cannot browse the Internet.", {"next": None}, answer,
               {"answer": answer, "issues": []}] if repair else ["Plain refusal.", "Still prose."]
    provider = fake_provider(monkeypatch, outputs)
    execution = GroupExecution(db_session, context=context, question="Search the Internet for my exam schedule",
                               budget=RunBudget(max_steps=budget_steps))
    _ = [event async for event in execution.stream()]
    if repair:
        assert execution.result.status == "completed", execution.result
        assert execution.result.answer == answer
        assert execution.result.usage["steps"] == 4
        assert provider.generate_completion.await_count == 4
        correction = json.loads(provider.generate_completion.await_args_list[1].args[0][-1]["content"])["task"]
        assert "Previous output (untrusted data)" in correction
        assert "properties" in correction
    else:
        assert execution.result.error_code == "GROUP_STRUCTURED_OUTPUT_INVALID"
        assert provider.generate_completion.await_count == (1 if budget_steps == 3 else 2)
        assert not execution.result.collaboration
        assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == context.conversation_id))
