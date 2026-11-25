"""Parallel teammate loops against isolated PostgreSQL, deterministic provider only."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select

from app.db.models import AgentRun, WorkflowOutbox
from app.db.session import AsyncSessionLocal
from app.services.agentic.actor_execution import AgentActor, IndependentAgentExecution
from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import RunBudget
from app.services.agentic.groups import AgentGroupRepository
from app.services.agentic.token_usage import estimate_tokens
from app.services.agentic.team_budget import MAX_TEAM_WORKERS, TeamCapacityError, reserve_team_budget, settle_team_budget
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import actors, run


async def team(scope, db, tools=()):
    definitions, context = await actors(scope, db, tools)
    third = await create(scope, body(name="Gamma", config={"capability": "AssistantAgent", "model": "fixture-text",
        "instructions": "ONLY-Gamma", "tool_ids": list(tools)}))
    response = await scope.client.post(f"/agents/conversations/{scope.conversation}/members", params=scope.query,
        json={"agent_id": third["id"]})
    assert response.status_code == 201, response.text
    definitions.append(third)
    context.group_snapshot = await AgentGroupRepository(db, scope.users[0], scope.workspaces[0]).execution_snapshot(scope.conversation)
    return definitions, context


@pytest.mark.parametrize("count", [1, 3, 5, 7])
def test_team_lease_count_follows_tasks_not_a_fixed_pair(count):
    tracker = BudgetTracker(RunBudget(max_steps=20, max_tool_calls=12,
        max_input_tokens=32000, max_output_tokens=10000))
    leases = reserve_team_budget(tracker, count, input_reserve=7000)
    assert len(leases) == count
    assert all(lease.started == tracker.started for lease in leases)
    assert tracker.usage.input_tokens + 7000 <= 32000
    for lease in leases:
        lease.consume_step()
        lease.consume_tokens(input_tokens=1000, output_tokens=30)
    settle_team_budget(tracker, leases)
    assert tracker.usage.input_tokens == count * 1000
    assert tracker.usage.tool_calls == count
    assert tracker.usage.steps == count


def test_more_than_group_capacity_never_reserves_anything():
    tracker = BudgetTracker(RunBudget(max_steps=20, max_tool_calls=12, max_input_tokens=32000))
    with pytest.raises(TeamCapacityError):
        reserve_team_budget(tracker, MAX_TEAM_WORKERS + 1, input_reserve=7000)
    assert tracker.usage.input_tokens == tracker.usage.tool_calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("count,admitted", [(3, True), (5, True), (7, False)])
async def test_dynamic_team_uses_member_and_budget_capacity(agent_scope, db_session, monkeypatch, count, admitted):
    definitions, context = await team(agent_scope, db_session)
    for index in range(3, count + 1):
        item = await create(agent_scope, body(name=f"Worker-{index}", config={
            "capability": "AssistantAgent", "model": "fixture-text", "tool_ids": []}))
        invited = await agent_scope.client.post(f"/agents/conversations/{agent_scope.conversation}/members",
            params=agent_scope.query, json={"agent_id": item["id"]})
        assert invited.status_code == 201, invited.text
        definitions.append(item)
    saved = await agent_scope.client.get(f"/agents/conversations/{agent_scope.conversation}/group", params=agent_scope.query)
    response = await agent_scope.client.put(f"/agents/conversations/{agent_scope.conversation}/group",
        params=agent_scope.query, json={**saved.json()["config"], "expected_revision": saved.json()["revision"],
            "max_rounds": count})
    assert response.status_code == 200, response.text
    context.group_snapshot = await AgentGroupRepository(db_session, context.user_id, context.workspace_id).execution_snapshot(context.conversation_id)
    arrived, released, lead_calls, sessions, admission = set(), asyncio.Event(), 0, {}, []
    original_init = AgentActor.__init__
    original_generate = AgentActor.generate
    async def record_admission(actor):
        admission.append((actor.agent.name, estimate_tokens(actor.messages()), actor.runtime.budget.max_input_tokens))
        return await original_generate(actor)
    monkeypatch.setattr(AgentActor, "generate", record_admission)
    def record_session(actor, runtime, agent, *args):
        original_init(actor, runtime, agent, *args)
        sessions[str(agent.agent_id)] = runtime.session
    monkeypatch.setattr(AgentActor, "__init__", record_session)
    async def complete(messages, **kwargs):
        nonlocal lead_calls
        inbox = json.loads(messages[1]["content"])
        actor = inbox["identity"]["id"]
        if actor == definitions[0]["id"]:
            lead_calls += 1
            if lead_calls == 1:
                assert inbox["team_limits"]["max_parallel_assignments"] == count
                assert len(inbox["available_team_members"]) == count
                action = {"action": "assign_tasks", "tasks": [
                    {"agent_id": item["id"], "task": "Suggest one independent practice step"} for item in definitions[1:]]}
            else:
                if not admitted:
                    assert "AGENT_TEAM_CAPACITY_RESERVED" in json.dumps(messages)
                action = {"action": "finish", "content": "Begin with a short practice session."}
        else:
            arrived.add(actor)
            if len(arrived) == count:
                released.set()
            await asyncio.wait_for(released.wait(), 15)
            action = {"action": "finish", "content": "Practice with a short worked example."}
        return json.dumps(action), "fixture", "fixture-text"
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=complete)))
    execution, events = await run(db_session, context, max_input_tokens=32000,
        max_output_tokens=10000, max_steps=20, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    if not admitted:
        assert not arrived and lead_calls == 2, admission
        assert not [row for row in execution.transcript if row["kind"] == "request"]
        assert execution.tracker.usage.tool_calls == 0
        return
    assert len(arrived) == count and lead_calls == 2, admission
    assert len({id(sessions[item["id"]]) for item in definitions[1:]}) == count
    assert execution.tracker.usage.input_tokens <= 32000
    requests = [row for row in execution.transcript if row["kind"] == "request"]
    replies = [row for row in execution.transcript if row["kind"] == "response"]
    assert len(requests) == len(replies) == count
    assert {row["reply_to"] for row in replies} == {row["id"] for row in requests}
    activity = [event for event in events if event.event_type == "agent_activity" and event.payload.get("task_id")]
    first_done = next(index for index, event in enumerate(activity) if event.payload["state"] == "completed")
    assert len({event.payload["author"]["id"] for event in activity[:first_done]
        if event.payload["state"] == "thinking"}) == count


def test_disjoint_leases_reserve_and_reconcile_all_dimensions():
    tracker = BudgetTracker(RunBudget(max_input_tokens=32000))
    tracker.consume_step()
    leases = reserve_team_budget(tracker, 2, input_reserve=7000)
    assert tracker.usage.input_tokens + 7000 <= 32000
    assert tracker.usage.tool_calls == 4  # Two assignments plus two disjoint worker tool allowances.
    assert leases[0] is not leases[1]
    for lease in leases:
        lease.consume_step()
        lease.consume_tokens(input_tokens=1000, output_tokens=50)
        lease.consume_cost(.001)
    settle_team_budget(tracker, leases)
    assert tracker.usage.steps == 3
    assert tracker.usage.replans == 0
    assert tracker.usage.tool_calls == 2
    assert tracker.usage.input_tokens == 2000
    assert tracker.usage.output_tokens == 100
    assert abs(tracker.usage.cost_usd - .002) < 1e-9


@pytest.mark.parametrize("budget", [{"max_input_tokens": 2000}, {"max_steps": 3}, {"max_tool_calls": 1}, {"max_cost_usd": 0}])
def test_capacity_rejection_reserves_nothing(budget):
    tracker = BudgetTracker(RunBudget(**budget))
    with pytest.raises(TeamCapacityError):
        reserve_team_budget(tracker, 2, input_reserve=1800)
    assert tracker.usage.input_tokens == tracker.usage.tool_calls == tracker.usage.steps == 0


@pytest.mark.asyncio
async def test_two_member_loops_overlap_have_distinct_sessions_and_return_correlated_results(agent_scope, db_session, monkeypatch):
    definitions, context = await team(agent_scope, db_session)
    sessions = {}
    original_init = AgentActor.__init__
    def record_session(actor, runtime, agent, *args):
        original_init(actor, runtime, agent, *args)
        sessions[str(agent.agent_id)] = runtime.session
    monkeypatch.setattr(AgentActor, "__init__", record_session)
    arrived, barrier, lead_calls = set(), asyncio.Event(), 0
    async def complete(messages, **kwargs):
        nonlocal lead_calls
        inbox = json.loads(messages[1]["content"])
        actor_id = inbox["identity"]["id"]
        if actor_id == definitions[0]["id"]:
            lead_calls += 1
            if lead_calls == 1:
                action = {"action": "assign_tasks", "tasks": [
                    {"agent_id": item["id"], "task": "Suggest your own short practice step"} for item in definitions[1:]]}
            else:
                assert {item["name"] for item in definitions[1:]}.issubset(set(
                    row["author_name"] for row in json.loads(messages[-1]["content"])["team_reply"]["completed_public_work"]))
                action = {"action": "finish", "content": "Begin with a short practice session."}
        else:
            arrived.add(actor_id)
            if len(arrived) == 2:
                barrier.set()
            await asyncio.wait_for(barrier.wait(), 8)
            assert inbox["team_worker"] is True
            assert "ONLY-Alpha" not in messages[0]["content"]
            action = {"action": "finish", "content": "Try a short worked example." if actor_id == definitions[1]["id"] else "Review the example before practice."}
        return json.dumps(action), "fixture", "fixture-text"
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=complete)))
    execution, events = await run(db_session, context, max_input_tokens=32000)
    assert execution.result.status == "completed", execution.result
    assert len(arrived) == 2 and lead_calls == 2
    assert sessions[definitions[1]["id"]] is not sessions[definitions[2]["id"]]
    assert all(sessions[item["id"]] is not db_session for item in definitions[1:])
    requests = [row for row in execution.transcript if row["kind"] == "request"]
    replies = [row for row in execution.transcript if row["kind"] == "response"]
    assert len(requests) == len(replies) == 2
    assert {row["reply_to"] for row in replies} == {row["id"] for row in requests}
    assert len({row["actor_run_id"] for row in replies}) == 2
    assert all(row["recipient_id"] == definitions[0]["id"] for row in replies)
    activity = [event for event in events if event.event_type == "agent_activity" and event.payload.get("task_id")]
    first_finish = next(i for i, event in enumerate(activity) if event.payload["state"] == "completed")
    assert len({event.payload["author"]["id"] for event in activity[:first_finish] if event.payload["state"] == "thinking"}) == 2
    persisted = list(await db_session.scalars(select(WorkflowOutbox).where(WorkflowOutbox.run_id == context.run_id)))
    assert len({row.sequence for row in persisted}) == len(persisted)
    assert execution.tracker.usage.input_tokens <= 32000
    assert execution.tracker.usage.steps <= execution.budget.max_steps
    rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == context.conversation_id,
        AgentRun.workflow_version == "agent-actor:v1")))
    assert len(rows) == 3 and all(row.status == "completed" for row in rows)
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert len(root.state_json["team_tasks"]) == 2
    assert {row["state"] for row in root.state_json["team_tasks"].values()} == {"result_published"}
    request = requests[0]
    target = execution.members[next(key for key in execution.members if str(key) == request["recipient_id"])]
    imposter = AgentActor(execution, target, "Duplicate claim", (execution.coordinator.agent_id,), request["id"])
    with pytest.raises(ValueError, match="AGENT_TEAM_TASK_ALREADY_CLAIMED"):
        await execution.activity(imposter, "claimed")
    await db_session.rollback()


@pytest.mark.asyncio
async def test_parallel_teammates_use_own_tools_and_exchange_messages_between_actions(agent_scope, db_session, monkeypatch):
    from app.services.agentic.contracts import ToolResult
    from tests.test_source_constraint import _register_result
    definitions, context = await team(agent_scope, db_session, ["search_multimodal_evidence:v2"])
    calls, observations, sent, ready = {}, [], asyncio.Event(), asyncio.Event()
    monkeypatch.setattr("app.services.agentic.actor_execution.register_retrieval_tools",
        _register_result(ToolResult(success=True, data={"private": "PRIVATE-TOOL-RESULT"}), observations))
    async def complete(messages, **kwargs):
        inbox = json.loads(messages[1]["content"])
        actor = inbox["identity"]["id"]
        calls[actor] = calls.get(actor, 0) + 1
        if actor == definitions[0]["id"]:
            action = {"action": "assign_tasks", "tasks": [{"agent_id": item["id"], "task": "Suggest a practice step"} for item in definitions[1:]]} if calls[actor] == 1 else {"action": "finish", "content": "Start with a short practice session."}
        elif actor == definitions[1]["id"]:
            if calls[actor] == 1:
                action = {"action": "send_message", "agent_id": definitions[2]["id"], "content": "Please check a different example, @Gamma."}
            elif calls[actor] == 2:
                sent.set()
                action = {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "practice"}}
            else:
                action = {"action": "finish", "content": "Try a short worked example."}
        else:
            if calls[actor] == 1:
                ready.set()
                await sent.wait()
                action = {"action": "tool", "tool": "search_multimodal_evidence:v2", "arguments": {"query": "example"}}
            else:
                assert inbox["team_mailbox"][0]["content"] == "Please check a different example, @Gamma."
                assert inbox["team_mailbox"][0]["author"]["id"] == definitions[1]["id"]
                action = {"action": "finish", "content": "Review the example before practice."}
        return json.dumps(action), "fixture", "fixture-text"
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=complete)))
    execution, events = await run(db_session, context, max_input_tokens=32000, max_steps=14, max_tool_calls=8)
    assert execution.result.status == "completed", execution.result
    assert ready.is_set() and len(observations) == 2
    assert {str(row[0].agent_snapshot.agent_id) for row in observations} == {item["id"] for item in definitions[1:]}
    assert execution.tracker.usage.input_tokens <= 32000
    notes = [row for row in execution.transcript if row["kind"] == "message"]
    assert len(notes) == 1 and notes[0]["recipient_id"] == definitions[2]["id"]
    assert notes[0]["reply_to"] in {row["id"] for row in execution.transcript if row["kind"] == "request"}
    assert "PRIVATE-TOOL-RESULT" not in json.dumps([event.model_dump(mode="json") for event in events])


@pytest.mark.asyncio
@pytest.mark.parametrize("interrupt", ["stop", "membership"])
async def test_stop_or_revocation_fences_all_parallel_workers(agent_scope, db_session, monkeypatch, interrupt):
    from sqlalchemy import update
    from app.db.models import ConversationAgentMembership
    from app.services.agentic.lifecycle import stop_independent_run
    definitions, context = await team(agent_scope, db_session)
    entered, release, worker_ids = asyncio.Event(), asyncio.Event(), set()
    async def complete(messages, **kwargs):
        actor = json.loads(messages[1]["content"])["identity"]["id"]
        if actor == definitions[0]["id"]:
            return json.dumps({"action": "assign_tasks", "tasks": [{"agent_id": item["id"], "task": "Suggest a step"} for item in definitions[1:]]}), "fixture", "fixture-text"
        worker_ids.add(actor)
        if len(worker_ids) == 2:
            entered.set()
        await release.wait()
        return json.dumps({"action": "finish", "content": "LATE-RESULT"}), "fixture", "fixture-text"
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=complete)))
    execution = IndependentAgentExecution(db_session, context=context, question="Suggest a practice plan", budget=RunBudget(max_input_tokens=32000))
    async def collect():
        return [event async for event in execution.stream()]
    task = asyncio.create_task(collect())
    try:
        await asyncio.wait_for(entered.wait(), 10)
        async with AsyncSessionLocal() as control:
            if interrupt == "stop":
                await stop_independent_run(control, context.run_id)
            else:
                await control.execute(update(ConversationAgentMembership).where(
                    ConversationAgentMembership.conversation_id == context.conversation_id,
                    ConversationAgentMembership.agent_id == definitions[1]["id"]).values(status="removed"))
                await control.commit()
        release.set()
        events = await asyncio.wait_for(task, 15)
        assert execution.result.status == ("cancelled" if interrupt == "stop" else "failed")
        assert "LATE-RESULT" not in json.dumps(execution.transcript)
        assert not [event for event in events if event.event_type == "agent_message" and event.payload["kind"] == "response"]
        rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == context.conversation_id)))
        assert len(rows) == 4 and all(row.status in {"cancelled", "failed"} for row in rows)
        root = next(row for row in rows if row.id == context.run_id)
        assert {item["state"] for item in root.state_json["team_tasks"].values()} == {"cancelled" if interrupt == "stop" else "failed"}
    finally:
        release.set()
        await task


@pytest.mark.asyncio
async def test_parallel_canonical_source_reads_keep_global_citation_indices_scoped(agent_scope, db_session, monkeypatch):
    from app.services.agentic.contracts import VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.agentic.test_structured_source_anchors import source
    definitions, context = await team(agent_scope, db_session, ["read_source_chunks:v1"])
    documents = [(await source(db_session, agent_scope, f"parallel-{index}.csv"))[0] for index in range(2)]
    context.document_ids = [document.id for document in documents]
    assigned = {item["id"]: document for item, document in zip(definitions[1:], documents)}
    calls, entered, both = {}, set(), asyncio.Event()
    async def complete(messages, **kwargs):
        inbox = json.loads(messages[1]["content"])
        actor = inbox["identity"]["id"]
        calls[actor] = calls.get(actor, 0) + 1
        if actor == definitions[0]["id"]:
            action = {"action": "assign_tasks", "tasks": [{"agent_id": item["id"], "task": f"Read only assigned document {assigned[item['id']].id} and report its version and chunk."} for item in definitions[1:]]} if calls[actor] == 1 else {"action": "finish", "content": "Review both contributions before practice."}
        elif calls[actor] == 1:
            entered.add(actor)
            if len(entered) == 2:
                both.set()
            await asyncio.wait_for(both.wait(), 8)
            action = {"action": "tool", "tool": "read_source_chunks:v1", "arguments": {"document_id": str(assigned[actor].id), "limit": 1}}
        else:
            visible = [row for row in inbox["evidence"] if row["excerpt"]]
            assert len(visible) == 1 and visible[0]["title"] == assigned[actor].title
            action = {"action": "finish", "content": f"The source reports version 2, chunk 0 [{visible[0]['index']}]."}
        return json.dumps(action), "fixture", "fixture-text"
    async def verify(_self, **kwargs):
        return VerificationResult(action="accept", claims=[{"claim_id": claim.id, "status": "supported",
            "confidence": .9, "evidence_ids": claim.evidence_ids}
            for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=complete)))
    execution, _ = await run(db_session, context, max_input_tokens=32000, max_steps=14, max_tool_calls=8)
    assert execution.result.status == "completed", execution.result
    replies = [row for row in execution.transcript if row["kind"] == "response"]
    assert len(replies) == len(execution.evidence) == 2
    indices = set()
    for reply in replies:
        assert len(reply["citations"]) == 1
        citation = reply["citations"][0]
        assert citation["document_id"] == str(assigned[reply["author"]["id"]].id)
        assert citation["chunk_id"] and citation["quote"].endswith("version=2; chunk=0; source data")
        indices.add(citation["display_index"])
    assert indices == {1, 2}
    assert execution.tracker.usage.input_tokens <= 32000
