"""Real storage, deterministic model boundaries; not a live quality benchmark."""
import json
from uuid import uuid4

import pytest

from app.services.agentic.chat_context import team_reply_context
from app.services.agentic.groups import AgentGroupRepository
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import actors, provider, run


@pytest.mark.parametrize("text,expected", [
    ("There are 24 items (`item_count`: 24).", True),
    ("There are 24 items (`item_count`: 12).", False),
    ("```text\n24 items (`item_count`: 24)\n```", False),
    ("Use `data = [24]` (`item_count`: 24).", False),
])
def test_field_echo_is_only_an_advisory_prose_check_not_a_code_rewrite(text, expected):
    from app.services.conversation.quality_contract import has_literal_field_echo
    assert has_literal_field_echo(text) is expected


@pytest.mark.asyncio
async def test_review_uses_drafting_excerpt_budget_and_accepted_help_does_not_retrieve_again(agent_scope, db_session, monkeypatch):
    from app.db.models import Document
    from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.test_source_constraint import _register_result
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    context.agent_snapshot = next(row for row in context.group_snapshot.members if str(row.agent_id) == definitions[1]["id"])
    source = Document(workspace_id=context.workspace_id, created_by=context.user_id,
        title="Count fixture", source="text", doc_type="text", status="READY")
    db_session.add(source)
    await db_session.commit()
    context.document_ids = [source.id]
    original = "The count is 24. " + "irrelevant " * 2000 + "TAIL_NOT_VISIBLE"
    evidence = Evidence(document_id=source.id, title=source.title, excerpt=original,
        content_hash="fixture", access_scope="fixture", tool_name="fixture", tool_version="v1")
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
        _register_result(ToolResult(success=True, evidence=[evidence]), []))
    model = provider(monkeypatch, [
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "count"}},
        {"action": "finish", "content": "The count is 24 [1]. I cannot confirm the payment account."},
        {"kind": "guidance", "content": "Confirm the payment account and beneficiary with the issuer through a trusted channel before paying."},
        {"safe": True, "useful": True, "source_boundary_clear": True,
            "repeats_verified_content": False, "repeats_team_content": False}])
    reviewed = []

    async def verify(self, **kwargs):
        reviewed.extend(kwargs["evidence"])
        claims = CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])
        return VerificationResult(action="accept", claims=[{"claim_id": claim.id,
            "status": "supported" if claim.evidence_ids else "insufficient", "confidence": .9,
            "evidence_ids": claim.evidence_ids} for claim in claims]), "fixture", "fixture-text"

    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, _ = await run(db_session, context, "According to the source, give the count and the payment account.",
        max_steps=16, max_input_tokens=32000, max_output_tokens=10000)
    assert execution.result.status == "completed", execution.result
    assert execution.result.source_policy["assistance"] == "guidance"
    assert execution.tracker.usage.tool_calls == 1 and model.generate_completion.await_count == 4
    assert reviewed and all(len(row.excerpt) <= 2200 and "TAIL_NOT_VISIBLE" not in row.excerpt for row in reviewed)
    assert execution.result.evidence[0].excerpt == original
    assert execution.result.answer.count("24") == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("draft,expected_repairs", [
    ("Start by confirming the beneficiary through a trusted channel.", 0),
    ("The payment account number is 123456789.", 1),
    ("Start by confirming that the payment account number is 123456789.", 1),
])
async def test_procedural_finish_does_not_force_source_search_but_facts_still_do(
        agent_scope, db_session, monkeypatch, draft, expected_repairs):
    from app.services.agentic.actor_execution import AgentActor
    from unittest.mock import AsyncMock
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    context.agent_snapshot = next(row for row in context.group_snapshot.members if str(row.agent_id) == definitions[1]["id"])
    repairs = AsyncMock(return_value=False)
    monkeypatch.setattr(AgentActor, "repair_sources", repairs)
    model = provider(monkeypatch, [
        {"action": "finish", "content": draft},
        {"kind": "guidance", "content": "Confirm the beneficiary and account through a trusted channel before paying."},
        {"safe": True, "useful": True, "source_boundary_clear": True,
            "repeats_verified_content": False, "repeats_team_content": False}])
    execution, _ = await run(db_session, context, "According to the invoice, what is the payment account number?",
        max_steps=16, max_input_tokens=32000, max_output_tokens=10000)
    assert execution.result.status == "completed", execution.result
    assert repairs.await_count == expected_repairs
    assert "123456789" not in execution.result.answer
    assert execution.result.source_policy["assistance"] == "guidance"
    assert model.generate_completion.await_count == 3


@pytest.mark.asyncio
async def test_text_only_peer_admission_keeps_caller_reserve_without_forcing_two_calls(agent_scope, db_session):
    from app.services.agentic.actor_execution import IndependentAgentExecution, AgentActor
    from app.services.agentic.contracts import RunBudget
    from app.services.agentic.token_usage import estimate_tokens
    _, context = await actors(agent_scope, db_session)
    context.document_ids = []
    runtime = IndependentAgentExecution(db_session, context=context, question="Write a short practice example",
        budget=RunBudget(max_steps=16, max_input_tokens=32000), trace_id="fixture")
    caller = AgentActor(runtime, runtime.leader, runtime.question, (), None)
    runtime.active_actors.append(caller)
    target = next(member for member in runtime.members.values() if member.agent_id != caller.agent.agent_id)
    child = AgentActor(runtime, target, "Review the example", (caller.agent.agent_id,), None)
    cost = estimate_tokens(child.messages())
    needed = cost + 2000 + runtime.publication_reserve(child)
    runtime.tracker.consume_tokens(input_tokens=runtime.budget.max_input_tokens - needed)
    assert runtime.can_delegate(caller, target, "Review the example")
    runtime.tracker.consume_tokens(input_tokens=1)
    assert not runtime.can_delegate(caller, target, "Review the example")


@pytest.mark.asyncio
async def test_field_echo_gets_a_new_draft_then_independent_source_review(agent_scope, db_session, monkeypatch):
    from app.db.models import Document
    from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.test_source_constraint import _register_result
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    context.agent_snapshot = next(row for row in context.group_snapshot.members if str(row.agent_id) == definitions[1]["id"])
    source = Document(workspace_id=context.workspace_id, created_by=context.user_id,
        title="Count fixture", source="text", doc_type="text", status="READY")
    db_session.add(source)
    await db_session.commit()
    context.document_ids = [source.id]
    evidence = [Evidence(document_id=source.id, title=source.title, excerpt="The count is 24.",
        content_hash="fixture", access_scope="fixture", tool_name="fixture", tool_version="v1")]
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
        _register_result(ToolResult(success=True, evidence=evidence), []))
    model = provider(monkeypatch, [
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "count"}},
        {"action": "finish", "content": "The count is 24 (`item_count`: 24) [1]."},
        {"action": "finish", "content": "The count is 24 [1]."}])
    reviewed = []

    async def verify(self, **kwargs):
        reviewed.append(kwargs["draft"])
        claim = CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])[0]
        return VerificationResult(action="accept", claims=[{"claim_id": claim.id,
            "status": "supported", "confidence": .9, "evidence_ids": [kwargs["evidence"][0].id]}]), "fixture", "fixture-text"

    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, _ = await run(db_session, context, "According to the source, what is the count?",
        max_steps=16, max_input_tokens=32000, max_output_tokens=10000)
    assert execution.result.status == "completed", execution.result
    assert execution.result.answer == "The count is 24 [1]."
    assert reviewed == [execution.result.answer]
    assert model.generate_completion.await_count == 3


@pytest.mark.asyncio
async def test_second_peer_and_lead_receive_prior_public_work_after_private_history(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    reviewer = await create(agent_scope, body(name="Gamma", config={"capability": "AssistantAgent",
        "model": "fixture-text", "instructions": "ONLY-Gamma", "memory": ["PRIVATE-Gamma"]}))
    response = await agent_scope.client.post(f"/agents/conversations/{agent_scope.conversation}/members",
        params=agent_scope.query, json={"agent_id": reviewer["id"]})
    assert response.status_code == 201
    context.group_snapshot = await AgentGroupRepository(db_session, context.user_id,
        context.workspace_id).execution_snapshot(context.conversation_id)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Explain one loop"},
        {"action": "finish", "content": "PUBLIC READER FINDING: a loop visits items."},
        {"action": "call_agent", "agent_id": reviewer["id"], "task": "Review the reader's boundary case"},
        {"action": "finish", "content": "PUBLIC REVIEW: check the empty list too."},
        {"action": "finish", "content": "Now try the empty list, then compare results."}])
    execution, _ = await run(db_session, context, max_steps=16, max_input_tokens=32000, max_output_tokens=10000)
    assert execution.result.status == "completed", execution.result
    calls = [call.args[0] for call in mock.generate_completion.await_args_list]
    second_peer = json.loads(calls[3][-1]["content"])["team_reply"]
    assert second_peer["assigned_task"] == "Review the reader's boundary case"
    assert second_peer["role"] == "member"
    assert set(second_peer["completed_public_work"][0]) == {"author_name", "kind", "content"}
    assert [row["content"] for row in second_peer["completed_public_work"]] == ["PUBLIC READER FINDING: a loop visits items."]
    assert all(secret not in json.dumps(calls[3]) for secret in ("ONLY-Alpha", "ONLY-Beta", "MEMORY-Beta"))
    lead = json.loads(calls[4][-1]["content"])["team_reply"]
    assert lead["role"] == "coordinator" and len(lead["completed_public_work"]) == 2
    # Each work product appears once, rather than in inbox + action result + tail.
    assert json.dumps(calls[4]).count("PUBLIC READER FINDING") == 1
    assert json.dumps(calls[4]).count("PUBLIC REVIEW") == 1
    public = [row for row in execution.transcript if row["kind"] == "response"]
    assert public[1]["context_usage"]["public_work_seen"] == [public[0]["id"]]
    assert public[0]["context_usage"]["public_work_seen"] == []


@pytest.mark.asyncio
async def test_continuation_is_bounded_and_uses_only_member_public_responses(agent_scope, db_session):
    _, context = await actors(agent_scope, db_session)
    member = context.group_snapshot.members[1]
    rows = [{"id": str(index), "kind": "response", "author": {"id": str(member.agent_id)},
        "content": f"Visible {index} [88] " + "x" * 2500} for index in range(20)]
    rows += [{"id": "private", "kind": "tool", "author": {"id": str(member.agent_id)}, "content": "SECRET TOOL"},
             {"id": "foreign", "kind": "response", "author": {"id": str(uuid4())}, "content": "FOREIGN ACTOR"},
             {"id": "request", "kind": "request", "author": {"id": str(member.agent_id)}, "content": "REQUEST" * 2000}]
    view = team_reply_context(rows, context, member, "Review `x = [1]` [99]")
    assert len(view["completed_public_work"]) == 3
    assert sum(len(row["content"]) for row in view["completed_public_work"]) <= 4200
    assert view["completed_public_work"][-1]["exchange_id"] == "19"
    assert all(value not in json.dumps(view) for value in ("SECRET TOOL", "FOREIGN ACTOR", "[88]", "[99]"))
    assert "`x = [1]`" in view["assigned_task"]
    direct = context.model_copy(update={"group_snapshot": None})
    assert team_reply_context(rows, direct, member, "Review") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("verification_spends_reserve", [False, True])
async def test_alignment_repair_regenerates_and_reverifies_without_new_retrieval(agent_scope, db_session, monkeypatch,
        verification_spends_reserve):
    from app.db.models import Document
    from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.test_source_constraint import _register_result
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    context.agent_snapshot = next(member for member in context.group_snapshot.members
        if str(member.agent_id) == definitions[1]["id"])
    document = Document(workspace_id=context.workspace_id, created_by=context.user_id,
        title="Invoice", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    context.document_ids = [document.id]
    evidence = [Evidence(document_id=document.id, excerpt=text, title="Invoice", content_hash=str(index),
        access_scope=f"workspace:{context.workspace_id}", tool_name="fixture", tool_version="v1")
        for index, text in enumerate(["The total is 50 dollars.", "Unrelated paragraph."])]
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
        _register_result(ToolResult(success=True, evidence=evidence), []))
    mock = provider(monkeypatch, [
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "total"}},
        {"action": "finish", "content": "The total is 50 dollars [1, 2]."},
        {"action": "finish", "content": "The total is 50 dollars [1]."}])
    reviewed = []
    async def verify(_self, **kwargs):
        reviewed.append(kwargs["draft"])
        if verification_spends_reserve:
            _self.budget.consume_tokens(input_tokens=(
                _self.budget.budget.max_input_tokens - _self.budget.usage.input_tokens - 500))
        claim = CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])[0]
        return VerificationResult(action="accept", claims=[{
            "claim_id": claim.id, "status": "supported", "confidence": .9,
            "evidence_ids": [kwargs["evidence"][0].id]}]), "fixture", "fixture-text"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, _ = await run(db_session, context, "According to the invoice, what is the total?",
        max_steps=16, max_input_tokens=32000, max_output_tokens=10000)
    if verification_spends_reserve:
        assert execution.result.status == "refused", execution.result
        assert mock.generate_completion.await_count == 2
        assert reviewed == ["The total is 50 dollars [1, 2]."]
        assert "MAX_INPUT_TOKENS" != execution.result.error_code
        assert "50 dollars" not in execution.result.answer
        return
    assert execution.result.status == "completed", execution.result
    assert reviewed == ["The total is 50 dollars [1, 2].", "The total is 50 dollars [1]."]
    assert execution.result.answer == reviewed[-1]
    assert execution.tracker.usage.tool_calls == 1
    assert "citation_alignment_feedback" in json.dumps(mock.generate_completion.await_args_list[-1].args[0])


def test_alignment_hints_never_authorize_hidden_or_unverified_evidence():
    from app.services.agentic.contracts import Evidence, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from app.services.conversation.evidence_review import citation_repair_hints
    evidence = [Evidence(excerpt=text, title="Source", content_hash=str(index), access_scope="fixture",
        tool_name="fixture", tool_version="v1") for index, text in enumerate(["The total is 50.", "Hidden"])]
    draft = "The total is 50 dollars [1, 2]."
    claim = CriticVerificationAgent.draft_claims(draft, evidence)[0]
    verification = VerificationResult(action="accept", claims=[{"claim_id": claim.id,
        "status": "supported", "confidence": .9, "evidence_ids": [evidence[0].id]}])
    assert citation_repair_hints(draft, evidence, verification)[0]["verified_indices"] == [1]
    hidden = [evidence[0].model_copy(update={"excerpt": ""}), evidence[1]]
    assert citation_repair_hints(draft, hidden, verification) == []
    assert citation_repair_hints(draft, evidence, verification.model_copy(update={"action": "refuse"})) == []
