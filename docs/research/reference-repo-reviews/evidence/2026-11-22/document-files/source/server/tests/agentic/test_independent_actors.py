"""Real isolated storage, HTTP ACLs and deterministic model-boundary actor tests."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import AgentRun, ConversationAgentMembership, Message, StudyArtifact
from app.services.agentic.actor_execution import IndependentAgentExecution, parse_action
from app.services.agentic.contracts import ExecutionContext, RunBudget, WorkflowVariant
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.groups import AgentGroupRepository
from tests.agentic.test_agent_definitions import agent_scope, body, create


async def actors(scope, db, tools=()):
    definitions = []
    for name in ("Alpha", "Beta"):
        item = await create(scope, body(name=name, config={"capability": "AssistantAgent",
            "model": "fixture-text", "instructions": f"ONLY-{name}", "memory": [f"MEMORY-{name}"],
            "tool_ids": list(tools) if name == "Beta" else []}))
        response = await scope.client.post(f"/agents/conversations/{scope.conversation}/members",
            params=scope.query, json={"agent_id": item["id"]})
        assert response.status_code == 201, response.text
        definitions.append(item)
    response = await scope.client.put(f"/agents/conversations/{scope.conversation}/group", params=scope.query,
        json={"expected_revision": 0, "enabled": True, "coordinator_id": definitions[0]["id"], "max_rounds": 4})
    assert response.status_code == 200, response.text
    group = await AgentGroupRepository(db, scope.users[0], scope.workspaces[0]).execution_snapshot(scope.conversation)
    return definitions, ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0],
        conversation_id=scope.conversation, group_snapshot=group, workflow_variant=WorkflowVariant.P3)


def provider(monkeypatch, outputs):
    mock = SimpleNamespace(generate_completion=AsyncMock(side_effect=[
        (json.dumps(v) if isinstance(v, dict) else v, "fixture", "fixture-text") for v in outputs]))
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: mock)
    return mock


async def run(db, context, question="Make a practice plan", **budget):
    execution = IndependentAgentExecution(db, context=context, question=question, budget=RunBudget(**budget))
    events = [event async for event in execution.stream()]
    return execution, events


@pytest.mark.asyncio
async def test_actual_recipient_runs_own_session_and_publishes_once(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    definitions, context = await actors(scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Design two exercises"},
        {"action": "finish", "content": "BETA-WORK two exercises"},
        {"action": "finish", "content": "Practice these two exercises, then self-check."}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == scope.conversation)))
    children = [r for r in rows if r.workflow_version == "agent-actor:v1"]
    assert len(children) == 2 and len({r.id for r in children}) == 2
    assert len({r.state_json["actor_session_id"] for r in children}) == 2
    assert {r.state_json["actor_id"] for r in children} == {d["id"] for d in definitions}
    assert all(r.status == "completed" and r.response_message_id is None for r in children)
    calls = [json.dumps(call.args[0]) for call in mock.generate_completion.await_args_list]
    assert "ONLY-Alpha" in calls[0] and "ONLY-Beta" not in calls[0]
    assert "ONLY-Beta" in calls[1] and "ONLY-Alpha" not in calls[1]
    assert "MEMORY-Beta" not in calls[2] and "BETA-WORK" in calls[2]
    assert all(event.run_id == context.run_id for event in events)
    assert {r["actor_run_id"] for r in execution.transcript} == {str(r.id) for r in children}
    assert "ONLY-" not in json.dumps([e.model_dump(mode="json") for e in events])
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == scope.conversation))
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=scope.conversation, requested_model=None)
    again = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=scope.conversation, requested_model=None)
    assert published.message.id == again.message.id


@pytest.mark.asyncio
async def test_unseen_citation_gets_one_bounded_rewrite_not_implicit_source_access(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "finish", "content": "Unsupported claim [99]."},
        {"action": "finish", "content": "Start with a short practice session."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed" and "99" not in execution.result.answer
    assert mock.generate_completion.await_count == 2
    assert "source indices: []" in json.dumps(mock.generate_completion.await_args_list[1].args[0])


@pytest.mark.asyncio
async def test_repeated_unseen_citation_still_fails_closed(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "finish", "content": "Unsupported claim [99]."},
        {"action": "finish", "content": "Still unsupported [99]."}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "failed" and execution.result.error_code == "AGENT_CITATION_INVALID"
    assert mock.generate_completion.await_count == 2
    assert not [event for event in events if event.event_type == "agent_message" and event.payload["kind"] == "response"]


@pytest.mark.asyncio
async def test_delegation_does_not_grant_caller_citations_to_recipient(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Review the plan [1]. Keep code `x = [1]` unchanged."},
        {"action": "finish", "content": "Start with a short practice session."},
        {"action": "finish", "content": "Review the practice plan before starting."}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    child_inbox = json.loads(mock.generate_completion.await_args_list[1].args[0][1]["content"])
    assert "plan [1]" not in child_inbox["task"]
    assert "`x = [1]`" in child_inbox["task"] and child_inbox["evidence"] == []
    request = next(event.payload for event in events if event.event_type == "agent_message" and event.payload["kind"] == "request")
    assert "plan [1]" not in request["content"]


@pytest.mark.asyncio
async def test_invalid_peer_citation_is_local_but_unverified_peer_text_never_publishes(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Suggest a practice step"},
        {"action": "finish", "content": "Invented private fact [99]."},
        {"action": "finish", "content": "Still invented [99]."},
        {"action": "finish", "content": "The review could not finish. Start with a short practice session."}])
    execution, events = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert mock.generate_completion.await_count == 4
    assert "AGENT_RECIPIENT_FAILED" in json.dumps(mock.generate_completion.await_args_list[-1].args[0])
    repaired = mock.generate_completion.await_args_list[2].args[0]
    assert any(m["role"] == "assistant" and "Invented private fact [99]" in m["content"] for m in repaired)
    assert any(e.event_type == "agent_activity" and e.payload["state"] == "failed" for e in events)
    public = [e.payload for e in events if e.event_type == "agent_message"]
    assert any(e["kind"] == "error" for e in public)
    assert not any(e["kind"] in {"response", "question"} for e in public)
    assert "Invented" not in json.dumps(public) and "99" not in execution.result.answer


@pytest.mark.asyncio
@pytest.mark.parametrize("code", ["AGENT_MODEL_MISMATCH", "AGENT_EVIDENCE_SCOPE_INVALID", "AGENT_DISPATCH_REVOKED"])
async def test_peer_citation_recovery_never_swallows_model_or_authorization_failures(agent_scope, db_session, monkeypatch, code):
    definitions, context = await actors(agent_scope, db_session)
    mock = SimpleNamespace(generate_completion=AsyncMock(side_effect=[
        (json.dumps({"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Review"}), "fixture", "fixture-text"),
        ValueError(code)]))
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: mock)
    execution, events = await run(db_session, context)
    assert execution.result.status == "failed" and execution.result.error_code == code
    assert mock.generate_completion.await_count == 2
    assert not [e for e in events if e.event_type == "agent_message" and e.payload["kind"] == "response"]


@pytest.mark.asyncio
async def test_peer_inherits_private_source_requirement_from_original_goal(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Give the total"},
        {"action": "finish", "content": "The total is 999 dollars."},
        {"kind": "guidance", "content": "I cannot establish the amount. Add the invoice line items and applicable tax to calculate the total."},
        {"safe": True, "useful": True, "source_boundary_clear": True,
         "repeats_verified_content": False, "repeats_team_content": False},
        {"action": "finish", "content": "The total is 999 dollars."},
        {"kind": "guidance", "content": "The excerpts do not establish the total. You can calculate it from the line items, tax and discounts."},
        {"safe": True, "useful": True, "source_boundary_clear": True,
         "repeats_verified_content": False, "repeats_team_content": False}])
    execution, events = await run(db_session, context, "According to my invoice, what is the total?", max_input_tokens=32000)
    assert execution.result.status == "completed" and "999" not in execution.result.answer
    peer = next(event.payload for event in events if event.event_type == "agent_message" and event.payload["kind"] == "response")
    assert peer["source_policy"]["intent"]["source_specific"] is True
    assert peer["source_policy"]["basis"] == "limitation" and "999" not in peer["content"]
    assert "source_specific" in json.dumps(mock.generate_completion.await_args_list[1].args[0])


@pytest.mark.asyncio
async def test_peer_cannot_publish_a_document_archived_during_review(agent_scope, db_session, monkeypatch):
    from app.db.models import Document
    from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.test_source_constraint import _register_result
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    document = Document(workspace_id=context.workspace_id, created_by=context.user_id,
        title="Invoice", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    context.document_ids = [document.id]
    evidence = Evidence(document_id=document.id, excerpt="The total is 50 dollars.", content_hash="fixture",
        access_scope=f"workspace:{context.workspace_id}", tool_name="fixture", tool_version="v1")
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
        _register_result(ToolResult(success=True, evidence=[evidence]), []))
    provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Find the total"},
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "total"}},
        {"action": "finish", "content": "The total is 50 dollars [1]."}])
    async def verify(_self, **kwargs):
        await db_session.execute(update(Document).where(Document.id == document.id).values(status="ARCHIVED"))
        await db_session.commit()
        return VerificationResult(action="accept", claims=[{
            "claim_id": claim.id, "status": "supported", "confidence": .8, "evidence_ids": claim.evidence_ids}
            for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, events = await run(db_session, context, "According to the invoice, what is the total?")
    assert execution.result.status == "failed"
    assert not [event for event in events if event.event_type == "agent_message" and event.payload["kind"] == "response"]


@pytest.mark.asyncio
async def test_agent_creates_real_scoped_markdown_and_http_lists_it(agent_scope, db_session, monkeypatch):
    scope = agent_scope
    definitions, context = await actors(scope, db_session, ["create_text_file:v1"])
    provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Write practice.md"},
        {"action": "tool", "tool": "create_text_file:v1", "arguments": {"filename": "practice.md", "content": "# Practice\nTwo tasks."}},
        {"action": "finish", "content": "Saved practice.md as a draft."},
        {"action": "finish", "content": "The draft file is available."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    file = await db_session.scalar(select(StudyArtifact).where(StudyArtifact.workspace_id == scope.workspaces[0]))
    assert file.content_markdown == "# Practice\nTwo tasks."
    assert file.meta_json["creator_agent_id"] == definitions[1]["id"]
    event = next(r for r in execution.transcript if r["kind"] == "file")
    assert event["artifact"]["artifact_id"] == str(file.id)
    assert event["actor_run_id"] == file.meta_json["actor_run_id"]
    response = await scope.client.get(f"/agents/conversations/{scope.conversation}/files", params=scope.query)
    assert response.status_code == 200, response.text
    assert response.json()["total"] == 1 and response.json()["items"][0]["filename"] == "practice.md"
    from app.api.v1.study import list_artifacts, list_artifact_summaries
    study = await list_artifacts(workspace_id=str(scope.workspaces[0]), artifact_type=None, db=db_session,
                                 current_user=SimpleNamespace(id=scope.users[0]))
    summaries = await list_artifact_summaries(workspace_id=str(scope.workspaces[0]), limit=100, offset=0,
                                             db=db_session, current_user=SimpleNamespace(id=scope.users[0]))
    assert study.total == summaries.total == 0  # A draft file is not a practice result.
    for user in scope.users[1:]:
        scope.current["id"] = user
        response = await scope.client.get(f"/agents/conversations/{scope.conversation}/files", params=scope.query)
        assert response.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("target", ["self", "foreign"])
async def test_unauthorized_delivery_cannot_start_another_model(agent_scope, db_session, monkeypatch, target):
    definitions, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[0]["id"] if target == "self" else str(uuid4()), "task": "No"},
        {"action": "wait", "content": "Please select an active peer."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed"
    assert len(execution.child_runs) == 1
    assert mock.generate_completion.await_count == 2
    assert "AGENT_HANDOFF_TARGET_INVALID" in json.dumps(mock.generate_completion.await_args_list[1].args[0])


@pytest.mark.asyncio
async def test_grants_are_per_actor_not_skills_or_peer_grants(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session, ["create_text_file:v1"])
    mock = provider(monkeypatch, [
        {"action": "tool", "tool": "create_text_file:v1", "arguments": {"filename": "no.md", "content": "No grant"}},
        {"action": "finish", "content": "I cannot save files with my current permissions."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed"
    assert not await db_session.scalar(select(StudyArtifact.id).where(StudyArtifact.workspace_id == agent_scope.workspaces[0]))
    assert "AGENT_TOOL_NOT_GRANTED" in json.dumps(mock.generate_completion.await_args_list[1].args[0])


@pytest.mark.asyncio
@pytest.mark.parametrize("filename", ["../bad.md", "C:\\bad.md", ".hidden.md", "bad.pdf"])
async def test_file_paths_and_unsupported_formats_are_rejected(agent_scope, db_session, monkeypatch, filename):
    definitions, context = await actors(agent_scope, db_session, ["create_text_file:v1"])
    beta = next(a for a in context.group_snapshot.members if str(a.agent_id) == definitions[1]["id"])
    context = context.model_copy(update={"agent_snapshot": beta})
    mock = provider(monkeypatch, [
        {"action": "tool", "tool": "create_text_file:v1", "arguments": {"filename": filename, "content": "No"}},
        {"action": "finish", "content": "File input rejected."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert "AGENT_FILE_INPUT_INVALID" in json.dumps(mock.generate_completion.await_args_list[1].args[0])
    assert not await db_session.scalar(select(StudyArtifact.id).where(StudyArtifact.workspace_id == agent_scope.workspaces[0]))


@pytest.mark.asyncio
async def test_own_history_survives_and_never_replays_peer_tool_transcript(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [{"action": "finish", "content": "ALPHA-SESSION-MEMORY"}])
    first, _ = await run(db_session, context, question="Remember my morning plan")
    assert first.result.status == "completed"
    await AgenticResultFinalizer(db_session).finalize(result=first.result, context=context,
        conversation_id=agent_scope.conversation, requested_model=None)
    context = context.model_copy(update={"run_id": uuid4()})
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Prepare an exercise"},
        {"action": "finish", "content": "BETA-SEPARATE"},
        {"action": "finish", "content": "Done"}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed"
    assert "ALPHA-SESSION-MEMORY" in json.dumps(mock.generate_completion.await_args_list[0].args[0])
    peer_prompt = mock.generate_completion.await_args_list[1].args[0]
    # The published final answer is shared; Alpha's private model history is not.
    assert "ALPHA-SESSION-MEMORY" in json.loads(peer_prompt[1]["content"])["conversation_context"]
    assert "ALPHA-SESSION-MEMORY" not in json.dumps(peer_prompt[2:])
    assert "Remember my morning plan" not in json.dumps(peer_prompt)


@pytest.mark.asyncio
async def test_budget_is_shared_across_children_and_no_user_response_on_failure(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Work"},
        {"action": "tool", "tool": "missing", "arguments": {}},
        {"action": "finish", "content": "Peer done"}])
    execution, _ = await run(db_session, context, max_steps=3)
    assert execution.result.status == "failed" and execution.result.error_code == "MAX_AGENT_STEPS"
    rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == agent_scope.conversation)))
    assert all(row.status in {"completed", "failed"} for row in rows)
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == agent_scope.conversation))


@pytest.mark.asyncio
async def test_cancel_closes_parent_and_live_child(agent_scope, db_session, monkeypatch):
    _, context = await actors(agent_scope, db_session)
    entered = asyncio.Event()
    async def slow(*args, **kwargs):
        entered.set()
        await asyncio.sleep(30)
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: SimpleNamespace(generate_completion=slow))
    execution = IndependentAgentExecution(db_session, context=context, question="Wait", budget=RunBudget())
    async def consume():
        return [e async for e in execution.stream()]
    task = asyncio.create_task(consume())
    await asyncio.wait_for(entered.wait(), 5)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == agent_scope.conversation)))
    assert len(rows) == 2 and all(r.status == "failed" for r in rows)


@pytest.mark.parametrize("value", ["not JSON", '{"action":"shell","command":"rm"}', '{"action":"finish","content":"ok","tool":"shell"}'])
def test_only_typed_actions_are_executable(value):
    with pytest.raises(ValueError):
        parse_action(value)


@pytest.mark.asyncio
async def test_peer_provider_failure_is_local_not_an_impersonated_reply(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    outputs = iter([
        (json.dumps({"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Do work"}), "fixture", "fixture-text"),
        RuntimeError("Provider temporarily unavailable"),
        (json.dumps({"action": "finish", "content": "The peer is unavailable; here is my provisional plan."}), "fixture", "fixture-text")])
    async def complete(*args, **kwargs):
        result = next(outputs)
        if isinstance(result, Exception):
            raise result
        return result
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: SimpleNamespace(generate_completion=complete))
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    children = list(await db_session.scalars(select(AgentRun).where(AgentRun.workflow_version == "agent-actor:v1",
        AgentRun.conversation_id == agent_scope.conversation)))
    assert sorted(row.status for row in children) == ["completed", "failed"]
    assert next(row for row in execution.transcript if row["kind"] == "error")["author"]["id"] == definitions[1]["id"]
    assert not [row for row in execution.transcript if row["kind"] == "response"]


@pytest.mark.asyncio
async def test_member_revocation_during_model_call_closes_runs_without_publication(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    async def revoke(*args, **kwargs):
        await db_session.execute(update(ConversationAgentMembership).where(
            ConversationAgentMembership.agent_id == UUID(definitions[1]["id"])).values(status="removed"))
        await db_session.commit()
        return json.dumps({"action": "finish", "content": "Must not publish."}), "fixture", "fixture-text"
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: SimpleNamespace(generate_completion=revoke))
    execution, events = await run(db_session, context)
    assert execution.result.status == "failed"
    assert not [e for e in events if e.event_type == "agent_message"]
    assert not await db_session.scalar(select(Message.id).where(Message.conversation_id == agent_scope.conversation))
    rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == agent_scope.conversation)))
    assert all(r.status == "failed" for r in rows)


@pytest.mark.asyncio
@pytest.mark.parametrize("supported", [True, False])
@pytest.mark.parametrize("alias_model", [False, True])
async def test_dynamic_search_and_publication_gate_use_canonical_evidence(agent_scope, db_session, monkeypatch, supported, alias_model):
    from app.db.models import Document, AgentEvidence
    from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.test_source_constraint import _register_result
    scope = agent_scope
    definitions, context = await actors(scope, db_session, ["search_multimodal_evidence:v2"])
    if alias_model:
        async def catalog(*args):
            return [{"id": value, "name": value, "available": True}
                    for value in ("fixture-text", "gemini-3.1-pro")]
        monkeypatch.setattr("app.services.agentic.definitions.model_catalog", catalog)
        saved = definitions[1]
        changed = await scope.client.put(f"/agents/{saved['id']}", params=scope.query, json={
            **{key: saved[key] for key in ("name", "description", "icon", "status")},
            "expected_revision": saved["current_revision"], "config": {**saved["config"], "model": "gemini-3.1-pro"},
        })
        assert changed.status_code == 200, changed.text
        context.group_snapshot = await AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0]).execution_snapshot(scope.conversation)
    beta = next(a for a in context.group_snapshot.members if str(a.agent_id) == definitions[1]["id"])
    context = context.model_copy(update={"agent_snapshot": beta})
    document = Document(workspace_id=scope.workspaces[0], created_by=scope.users[0], title="Alpha", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    # Explicit selected source is allowed; no private Agent document is inherited.
    context.document_ids = [document.id]
    evidence = Evidence(document_id=document.id, excerpt="Alpha is a concept.", title="Alpha", content_hash="alpha-hash",
        access_scope=f"workspace:{scope.workspaces[0]}", tool_name="search_semantic_evidence", tool_version="v2")
    observed = []
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools", _register_result(ToolResult(success=True, evidence=[evidence]), observed))
    outputs = [
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "Alpha"}},
        {"action": "finish", "content": "Alpha is a concept [1]."}]
    result_provider, result_model = ("cloudcode", "gemini-pro-agent") if alias_model else ("fixture", "fixture-text")
    mock = SimpleNamespace(generate_completion=AsyncMock(side_effect=[
        (json.dumps(output), result_provider, result_model) for output in outputs]))
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: mock)
    async def verify(_self, **kwargs):
        expected = CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])
        return VerificationResult(action="accept" if supported else "refuse", claims=[{
            "claim_id": expected[0].id, "status": "supported" if supported else "contradicted", "confidence": .9,
            "evidence_ids": [kwargs["evidence"][0].id]}]), result_provider, result_model
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, _ = await run(db_session, context)
    if not execution.evidence:
        children = list(await db_session.scalars(select(AgentRun).where(AgentRun.id.in_([UUID(v) for v in execution.child_runs]))))
        pytest.fail(str([r.state_json.get("history") for r in children]))
    assert execution.result.status == ("completed" if supported else "refused"), execution.result
    if not supported:
        assert "Alpha is a concept" not in execution.result.answer
        assert execution.result.source_policy["state"] == "conflict"
    rows = list(await db_session.scalars(select(AgentEvidence).join(AgentRun).where(AgentRun.conversation_id == scope.conversation)))
    assert len(rows) == 2 and len({r.id for r in rows}) == 2
    assert observed and execution.evidence[0].document_id == document.id


@pytest.mark.asyncio
@pytest.mark.parametrize("wrong_recipient_model", [False, True])
async def test_each_actor_uses_its_configured_model_without_substitution(agent_scope, db_session, monkeypatch, wrong_recipient_model):
    definitions, context = await actors(agent_scope, db_session)
    async def catalog(*args):
        return [{"id": key, "name": key, "available": True} for key in ("fixture-text", "fixture-other")]
    monkeypatch.setattr("app.services.agentic.definitions.model_catalog", catalog)
    beta = definitions[1]
    changed = await agent_scope.client.put(f"/agents/{beta['id']}", params=agent_scope.query, json={
        **{k: beta[k] for k in ("name", "description", "icon", "status")}, "expected_revision": 1,
        "config": {**beta["config"], "model": "fixture-other"}})
    assert changed.status_code == 200, changed.text
    context.group_snapshot = await AgentGroupRepository(db_session, agent_scope.users[0], agent_scope.workspaces[0]).execution_snapshot(agent_scope.conversation)
    mock = SimpleNamespace(generate_completion=AsyncMock(side_effect=[
        (json.dumps({"action": "call_agent", "agent_id": beta["id"], "task": "Use your own model"}), "fixture", "fixture-text"),
        (json.dumps({"action": "finish", "content": "B response"}), "fixture", "fixture-text" if wrong_recipient_model else "fixture-other"),
        (json.dumps({"action": "finish", "content": "A response"}), "fixture", "fixture-text")]))
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager", lambda: mock)
    execution, _ = await run(db_session, context)
    assert [call.kwargs["model"] for call in mock.generate_completion.await_args_list[:2]] == ["fixture-text", "fixture-other"]
    assert execution.result.status == ("failed" if wrong_recipient_model else "completed"), execution.result
    if wrong_recipient_model:
        assert execution.result.error_code == "AGENT_MODEL_MISMATCH"
        assert not [r for r in execution.transcript if r["kind"] == "response"]


@pytest.mark.asyncio
async def test_peer_cannot_cycle_back_to_an_ancestor(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Work"},
        {"action": "call_agent", "agent_id": definitions[0]["id"], "task": "Cycle"},
        {"action": "finish", "content": "B done without a cycle"},
        {"action": "finish", "content": "A done"}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert len(execution.child_runs) == 2
    assert "AGENT_HANDOFF_TARGET_INVALID" in json.dumps(mock.generate_completion.await_args_list[2].args[0])


@pytest.mark.asyncio
async def test_exhausted_optional_tool_quota_keeps_room_for_spoken_answers(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    mock = provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Explain loops"},
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "loops"}},
        {"action": "finish", "content": "A loop repeats instructions."},
        {"action": "finish", "content": "Use a loop to repeat the exercise."}])
    execution, _ = await run(db_session, context, max_tool_calls=1)
    assert execution.result.status == "completed", execution.result
    assert execution.tracker.usage.tool_calls == 1
    assert "AGENT_TOOL_CAPACITY_RESERVED" in json.dumps(mock.generate_completion.await_args_list[2].args[0])


@pytest.mark.asyncio
async def test_public_peer_has_its_own_verified_citation_payload(agent_scope, db_session, monkeypatch):
    from app.db.models import Document
    from app.services.agentic.contracts import Evidence, ToolResult, VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.test_source_constraint import _register_result
    definitions, context = await actors(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    document = Document(workspace_id=context.workspace_id, created_by=context.user_id,
        title="Invoice", source="text", doc_type="text", status="READY")
    db_session.add(document)
    await db_session.commit()
    context.document_ids = [document.id]
    evidence = Evidence(document_id=document.id, excerpt="The total is 50 dollars.", title="Invoice", content_hash="fixture",
        access_scope=f"workspace:{context.workspace_id}", tool_name="fixture", tool_version="v1")
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
        _register_result(ToolResult(success=True, evidence=[evidence]), []))
    provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Read the total"},
        {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "total"}},
        {"action": "finish", "content": "The total is 50 dollars [1]."},
        {"action": "finish", "content": "Start by checking the payment method next."}])
    async def verify(_self, **kwargs):
        return VerificationResult(action="accept", claims=[{
            "claim_id": claim.id, "status": "supported", "confidence": .9, "evidence_ids": claim.evidence_ids}
            for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, events = await run(db_session, context, "According to the invoice, what is the total?", max_input_tokens=32000)
    # This collaboration scenario uses the product's 32k cap, not RunBudget's 16k unit default.
    # The lead has no source grant; a valid peer answer does not authorize its own citations.
    assert execution.result.status in {"completed", "refused"}, execution.result
    peers = [e.payload for e in events if e.event_type == "agent_message" and e.payload["kind"] == "response"]
    assert peers, [(e.event_type, e.payload) for e in events]
    peer = peers[0]
    assert peer["cited_content"].endswith("[1].") and "[1]" not in peer["content"]
    assert peer["citations"][0]["document_id"] == str(document.id)
    assert peer["citations"][0]["display_index"] == 1
    assert peer["metrics"]["actor_run_id"] == peer["actor_run_id"]


@pytest.mark.asyncio
async def test_direct_group_target_is_published_as_recipient_not_group_leader(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    beta = next(a for a in context.group_snapshot.members if str(a.agent_id) == definitions[1]["id"])
    context = context.model_copy(update={"agent_snapshot": beta, "model_requested": beta.config.model})
    mock = provider(monkeypatch, [{"action": "finish", "content": "Beta's independent response."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=agent_scope.conversation, requested_model=beta.config.model)
    assert published.metadata["responding_agent"]["id"] == definitions[1]["id"]
    assert mock.generate_completion.await_count == 1 and len(execution.child_runs) == 1
