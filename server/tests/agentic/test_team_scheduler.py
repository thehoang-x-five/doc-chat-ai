"""Shared queue integration with isolated PostgreSQL and deterministic provider actions."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import AgentRun, ConversationAgentMembership
from app.db.session import AsyncSessionLocal
from app.services.agentic.actor_execution import IndependentAgentExecution, QueuedAssignment
from app.services.agentic.contracts import RunBudget
from app.services.agentic.groups import AgentGroupRepository
from app.services.agentic.team_scheduler import TeamScheduler, TeamTask
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import run
from tests.agentic.test_parallel_team import team


def task(key, owner=None, dependencies=()):
    return {"key": key, "title": f"Practice {key}", "task": f"Suggest one short practice step for {key}",
        "expected_output": f"One distinct practice step for {key}", "agent_id": owner, "depends_on": list(dependencies)}


async def setup(scope, db, quota=7):
    definitions, context = await team(scope, db)
    saved = await scope.client.get(f"/agents/conversations/{scope.conversation}/group", params=scope.query)
    result = await scope.client.put(f"/agents/conversations/{scope.conversation}/group", params=scope.query,
        json={**saved.json()["config"], "max_rounds": quota, "expected_revision": saved.json()["revision"]})
    assert result.status_code == 200
    context.group_snapshot = await AgentGroupRepository(db, context.user_id, context.workspace_id).execution_snapshot(context.conversation_id)
    return definitions, context


def provider(monkeypatch, complete):
    monkeypatch.setattr("app.services.agentic.actor_execution.get_ai_provider_manager",
        lambda: SimpleNamespace(generate_completion=AsyncMock(side_effect=complete)))


def finished(inbox):
    return not any(row["state"] in {"queued", "running"} for row in inbox.get("team_task_board", []))


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["cycle", "unknown", "duplicate", "quota", "no_member", "blank"])
async def test_invalid_queue_plan_is_atomic_and_spends_no_quota(bad):
    lead, member = uuid4(), uuid4()
    runtime = SimpleNamespace(coordinator=SimpleNamespace(agent_id=lead), peer_calls=0,
        max_peer_calls=1 if bad == "quota" else 7, members={lead: None, member: None})
    scheduler = TeamScheduler(runtime)
    specs = [task("a", str(member), ["b"]), task("b", str(member), ["a"])]
    if bad == "unknown": specs = [task("a", str(member), ["missing"])]
    if bad == "duplicate": specs = [task("a", str(member)), task("a", str(member))]
    if bad == "quota": specs = [task("a", str(member)), task("b", str(member))]
    if bad == "no_member": runtime.members = {lead: None}
    if bad == "blank": specs = [{**task("a", str(member)), "expected_output": "   "}]
    result = await scheduler.enqueue(SimpleNamespace(agent=SimpleNamespace(agent_id=lead)),
        [QueuedAssignment(**spec) for spec in specs])
    assert not result["success"] and not scheduler.tasks and runtime.peer_calls == 0


@pytest.mark.asyncio
async def test_budget_deferral_does_not_mislabel_other_ready_tasks_as_dependency_failures(monkeypatch):
    scheduler = TeamScheduler(SimpleNamespace())
    scheduler.tasks = {key: TeamTask(key, key, key, key, key, None, [], None) for key in ("a", "b")}
    async def defer_one():
        next(item for item in scheduler.tasks.values() if item.state == "queued").state = "deferred"
    monkeypatch.setattr(scheduler, "start_ready", defer_one)
    await scheduler.drive()
    assert {item.state for item in scheduler.tasks.values()} == {"deferred"}


@pytest.mark.asyncio
async def test_pause_discards_only_unfinished_workers_staged_study_jobs():
    lead, paused, completed, root_id = uuid4(), uuid4(), uuid4(), uuid4()
    runtime = SimpleNamespace(active_actors=[SimpleNamespace(run_id=lead)], open_children={lead, paused},
        context=SimpleNamespace(run_id=root_id), repository=SimpleNamespace(fail_run=AsyncMock(), merge_checkpoint=AsyncMock()),
        study_requests=[{"actor_run_id": str(paused)}, {"actor_run_id": str(completed)}, {"actor_run_id": str(lead)}])
    scheduler = TeamScheduler(runtime)
    await scheduler.pause_remaining("human_input_required")
    assert runtime.open_children == {lead}
    assert runtime.study_requests == [{"actor_run_id": str(completed)}, {"actor_run_id": str(lead)}]
    runtime.repository.fail_run.assert_awaited_once_with(paused, "AGENT_TEAM_DEFERRED")
    assert runtime.repository.merge_checkpoint.await_args.kwargs["payload"]["study_requests"] == runtime.study_requests


@pytest.mark.asyncio
async def test_dependency_starts_after_its_result_without_waiting_for_unrelated_worker(agent_scope, db_session, monkeypatch):
    definitions, context = await setup(agent_scope, db_session)
    plan = [task("a", definitions[1]["id"]), task("b", definitions[2]["id"]), task("c", definitions[1]["id"], ["a"])]
    dependent_started, order, lead_calls = asyncio.Event(), [], 0
    async def complete(messages, **kwargs):
        nonlocal lead_calls
        inbox = json.loads(messages[1]["content"])
        actor = inbox["identity"]["id"]
        if actor == definitions[0]["id"]:
            lead_calls += 1
            action = {"action": "create_tasks", "tasks": plan} if lead_calls == 1 else {
                "action": "finish", "content": "Start with the short practice steps."} if finished(inbox) else {"action": "wait_for_tasks"}
        elif actor == definitions[2]["id"]:
            await asyncio.wait_for(dependent_started.wait(), 20)
            order.append("b")
            action = {"action": "finish", "content": "Review a short worked example."}
        else:
            key = next(row["key"] for row in inbox["team_task_board"] if row["assignee"] and row["assignee"]["id"] == actor and row["state"] == "running")
            order.append(key)
            if key == "c":
                assert "a" in order and "b" not in order
                dependent_started.set()
            action = {"action": "finish", "content": f"Try a short example for practice {key}."}
        return json.dumps(action), "fixture", "fixture-text"
    provider(monkeypatch, complete)
    execution, events = await run(db_session, context, max_input_tokens=32000, max_output_tokens=10000, max_steps=20, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    assert dependent_started.is_set() and order.index("c") < order.index("b"), (order, execution.team_scheduler.snapshot())
    assert all(item.state == "completed" for item in execution.team_scheduler.tasks.values())
    assert execution.tracker.usage.input_tokens <= 32000
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert all(row["state"] == "result_published" for row in root.state_json["team_tasks"].values())
    assert any(event.payload.get("task", {}).get("expected_output") for event in events if event.event_type == "agent_message")


@pytest.mark.asyncio
async def test_human_clarification_pauses_workers_and_marks_unfinished_tasks_deferred(agent_scope, db_session, monkeypatch):
    definitions, context = await setup(agent_scope, db_session)
    entered, release, lead_calls = asyncio.Event(), asyncio.Event(), 0
    async def complete(messages, **kwargs):
        nonlocal lead_calls
        inbox = json.loads(messages[1]["content"])
        if inbox["identity"]["id"] == definitions[0]["id"]:
            lead_calls += 1
            if lead_calls == 1:
                action = {"action": "create_tasks", "tasks": [task("a", definitions[1]["id"])]}
            else:
                await asyncio.wait_for(entered.wait(), 10)
                action = {"action": "wait", "content": "Which practice topic should we use?"}
        else:
            entered.set()
            await release.wait()
            action = {"action": "finish", "content": "LATE-CLARIFICATION-RESULT"}
        return json.dumps(action), "fixture", "fixture-text"
    provider(monkeypatch, complete)
    execution, _ = await run(db_session, context, max_input_tokens=32000, max_output_tokens=10000, max_steps=20, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    assert {item.state for item in execution.team_scheduler.tasks.values()} == {"deferred"}
    assert not execution.open_children and not execution.team_scheduler.running
    assert "LATE-CLARIFICATION" not in json.dumps(execution.transcript)
    root = await db_session.get(AgentRun, context.run_id, populate_existing=True)
    assert all(row["state"] == "deferred" for row in root.state_json["team_tasks"].values())


@pytest.mark.asyncio
async def test_idle_members_claim_open_tasks_exclusively_and_lead_cannot_finish_early(agent_scope, db_session, monkeypatch):
    definitions, context = await setup(agent_scope, db_session)
    arrived, both, lead_calls = set(), asyncio.Event(), 0
    async def complete(messages, **kwargs):
        nonlocal lead_calls
        inbox = json.loads(messages[1]["content"])
        if inbox["identity"]["id"] == definitions[0]["id"]:
            lead_calls += 1
            action = {"action": "create_tasks", "tasks": [task("a"), task("b")]} if lead_calls == 1 else {
                "action": "finish", "content": "Review both practice steps."}
        else:
            arrived.add(inbox["identity"]["id"])
            if len(arrived) == 2: both.set()
            await asyncio.wait_for(both.wait(), 15)
            action = {"action": "finish", "content": "Try a short worked example."}
        return json.dumps(action), "fixture", "fixture-text"
    provider(monkeypatch, complete)
    execution, _ = await run(db_session, context, max_input_tokens=32000, max_output_tokens=10000, max_steps=20, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    assert len(arrived) == 2 and lead_calls >= 3
    assert len({item.owner for item in execution.team_scheduler.tasks.values()}) == 2
    assert not execution.open_children and not execution.team_scheduler.running


@pytest.mark.asyncio
async def test_failed_dependency_blocks_only_its_dependents(agent_scope, db_session, monkeypatch):
    definitions, context = await setup(agent_scope, db_session)
    calls = {}
    async def complete(messages, **kwargs):
        inbox = json.loads(messages[1]["content"])
        actor = inbox["identity"]["id"]
        calls[actor] = calls.get(actor, 0) + 1
        if actor == definitions[0]["id"]:
            action = {"action": "create_tasks", "tasks": [task("a", definitions[1]["id"]), task("b", definitions[2]["id"]), task("c", definitions[1]["id"], ["a"])]} if calls[actor] == 1 else {
                "action": "finish", "content": "Use the available practice step; another task did not finish."} if finished(inbox) else {"action": "wait_for_tasks"}
        elif actor == definitions[1]["id"]:
            raise RuntimeError("fixture local recipient failure")
        else:
            action = {"action": "finish", "content": "Start with a short worked example."}
        return json.dumps(action), "fixture", "fixture-text"
    provider(monkeypatch, complete)
    execution, _ = await run(db_session, context, max_input_tokens=32000, max_output_tokens=10000, max_steps=20, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    assert {item.key: item.state for item in execution.team_scheduler.tasks.values()} == {"a": "failed", "b": "completed", "c": "blocked"}
    assert calls[definitions[1]["id"]] == 1


@pytest.mark.asyncio
async def test_message_wakes_finished_teammate_with_own_context_and_bounded_quota(agent_scope, db_session, monkeypatch):
    definitions, context = await setup(agent_scope, db_session)
    lead_calls, member_calls, execution = 0, 0, None
    async def complete(messages, **kwargs):
        nonlocal lead_calls, member_calls
        inbox = json.loads(messages[1]["content"])
        if inbox["identity"]["id"] == definitions[0]["id"]:
            lead_calls += 1
            if lead_calls == 1:
                action = {"action": "create_tasks", "tasks": [task("a", definitions[1]["id"])]}
            elif lead_calls == 2:
                async def wait_finished():
                    while definitions[1]["id"] not in {str(key) for key in execution.team_scheduler.contexts}:
                        await asyncio.sleep(.01)
                await asyncio.wait_for(wait_finished(), 15)
                action = {"action": "send_message", "agent_id": definitions[1]["id"], "content": "Suggest an alternative practice step."}
            else:
                action = {"action": "finish", "content": "Try the suggested practice steps."} if finished(inbox) else {"action": "wait_for_tasks"}
        else:
            member_calls += 1
            if member_calls == 2:
                assert "First practice contribution" in json.dumps(messages)
                assert inbox["team_mailbox"][-1]["content"] == "Suggest an alternative practice step."
            action = {"action": "finish", "content": "First practice contribution" if member_calls == 1 else "Alternative practice contribution"}
        return json.dumps(action), "fixture", "fixture-text"
    provider(monkeypatch, complete)
    execution = IndependentAgentExecution(db_session, context=context, question="Suggest a short practice plan", budget=RunBudget(
        max_input_tokens=32000, max_output_tokens=10000, max_steps=20, max_tool_calls=12))
    _ = [event async for event in execution.stream()]
    assert execution.result.status == "completed", execution.result
    assert member_calls == 2 and len(execution.team_scheduler.tasks) == 2
    assert execution.peer_calls == 2 and execution.tracker.usage.input_tokens <= 32000


@pytest.mark.asyncio
@pytest.mark.parametrize("interrupt", ["stop", "membership"])
async def test_stop_or_scope_change_cancels_queue_workers_without_late_results(agent_scope, db_session, monkeypatch, interrupt):
    from app.services.agentic.lifecycle import stop_independent_run
    definitions, context = await setup(agent_scope, db_session)
    entered, release, workers, lead_calls = asyncio.Event(), asyncio.Event(), set(), 0
    async def complete(messages, **kwargs):
        nonlocal lead_calls
        inbox = json.loads(messages[1]["content"])
        if inbox["identity"]["id"] == definitions[0]["id"]:
            lead_calls += 1
            action = {"action": "create_tasks", "tasks": [task("a"), task("b")]} if lead_calls == 1 else {"action": "wait_for_tasks"}
        else:
            workers.add(inbox["identity"]["id"])
            if len(workers) == 2: entered.set()
            await release.wait()
            action = {"action": "finish", "content": "LATE-QUEUE-RESULT"}
        return json.dumps(action), "fixture", "fixture-text"
    provider(monkeypatch, complete)
    execution = IndependentAgentExecution(db_session, context=context, question="Suggest a short practice plan", budget=RunBudget(
        max_input_tokens=32000, max_output_tokens=10000, max_steps=20, max_tool_calls=12))
    async def collect(): return [event async for event in execution.stream()]
    future = asyncio.create_task(collect())
    try:
        await asyncio.wait_for(entered.wait(), 15)
        async with AsyncSessionLocal() as control:
            if interrupt == "stop": await stop_independent_run(control, context.run_id)
            else:
                await control.execute(update(ConversationAgentMembership).where(
                    ConversationAgentMembership.conversation_id == context.conversation_id,
                    ConversationAgentMembership.agent_id == definitions[1]["id"]).values(status="removed"))
                await control.commit()
        release.set()
        await asyncio.wait_for(future, 20)
        assert execution.result.status == ("cancelled" if interrupt == "stop" else "failed")
        assert not any(row["kind"] == "response" for row in execution.transcript)
        assert not execution.team_scheduler.running and not execution.open_children
        rows = list(await db_session.scalars(select(AgentRun).where(AgentRun.conversation_id == context.conversation_id)))
        assert all(row.status in {"cancelled", "failed", "completed"} for row in rows)
    finally:
        release.set()
        await future


@pytest.mark.asyncio
async def test_queued_worker_runs_own_source_tool_and_returns_correlated_citation(agent_scope, db_session, monkeypatch):
    from app.services.agentic.contracts import VerificationResult
    from app.services.agents.critic_agent import CriticVerificationAgent
    from tests.agentic.test_structured_source_anchors import source
    definitions, context = await team(agent_scope, db_session, ["read_source_chunks:v1"])
    document, _ = await source(db_session, agent_scope, "queued-source.csv")
    context.document_ids = [document.id]
    calls = {}
    async def complete(messages, **kwargs):
        inbox = json.loads(messages[1]["content"])
        actor = inbox["identity"]["id"]
        calls[actor] = calls.get(actor, 0) + 1
        if actor == definitions[0]["id"]:
            action = {"action": "create_tasks", "tasks": [task("read", definitions[1]["id"])]} if calls[actor] == 1 else {
                "action": "finish", "content": "Review the source contribution before practice."} if finished(inbox) else {"action": "wait_for_tasks"}
        elif calls[actor] == 1:
            assert "not the lead" in messages[0]["content"]
            action = {"action": "tool", "tool": "read_source_chunks:v1", "arguments": {"document_id": str(document.id), "limit": 1}}
        else:
            visible = [row for row in inbox["evidence"] if row["excerpt"]]
            assert len(visible) == 1
            action = {"action": "finish", "content": f"The source reports version 2, chunk 0 [{visible[0]['index']}]."}
        return json.dumps(action), "fixture", "fixture-text"
    async def verify(_self, **kwargs):
        return VerificationResult(action="accept", claims=[{"claim_id": claim.id, "status": "supported", "confidence": .9,
            "evidence_ids": claim.evidence_ids} for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"
    provider(monkeypatch, complete)
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, events = await run(db_session, context, max_input_tokens=32000, max_output_tokens=10000, max_steps=20, max_tool_calls=12)
    assert execution.result.status == "completed", execution.result
    response = next(row for row in execution.transcript if row["kind"] == "response")
    assert response["citations"][0]["document_id"] == str(document.id)
    assert response["reply_to"] in execution.team_scheduler.tasks
    assert any(event.payload.get("tool") == "read_source_chunks:v1" for event in events)
    assert execution.tracker.usage.input_tokens <= 32000
