import hashlib
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from app.db.models import AgentDecision, AgentRun, AgentStep, StudyRecommendation, WorkflowOutbox
from app.services.agentic.contracts import (
    Evidence,
    EvidenceLocator,
    ExecutionContext,
    RunBudget,
    ToolResult,
    WorkflowVariant,
)
from app.services.agentic.tool_registry import ToolDefinition
from app.services.agentic.workflow_engine import AgenticWorkflowExecution


class _FakeProvider:
    def __init__(self, variant: WorkflowVariant):
        self.variant = variant
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.variant in {WorkflowVariant.P1, WorkflowVariant.P2} and self.calls == 2:
            return (
                '{"claims":[{"claim_id":"c1","claim":"Alpha is supported [1]",'
                '"status":"supported","confidence":0.98,"evidence_indices":[1],'
                '"reason_summary":"Direct match."}],"action":"accept",'
                '"confidence":0.98,"summary":"All claims supported.",'
                '"follow_up_queries":[],"revised_answer":null}',
                "fake",
                "fake-critic",
            )
        return "Alpha is supported by the selected source [1].", "fake", "fake-draft"


class _RevisionProvider:
    def __init__(self):
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return "Alpha is supported, and beta is unknown [1].", "fake", "fake-draft"
        if self.calls == 2:
            return (
                '{"claims":[{"claim_id":"c1","claim":"Alpha is supported",'
                '"status":"supported","confidence":0.98,"evidence_indices":[1],'
                '"reason_summary":"Direct match."},{"claim_id":"c2","claim":"Beta is unknown",'
                '"status":"insufficient","confidence":0.2,"evidence_indices":[],'
                '"reason_summary":"No evidence."}],"action":"revise","confidence":0.7,'
                '"summary":"Remove the unsupported beta claim.","follow_up_queries":[],'
                '"revised_answer":"Alpha is supported by the selected source [1]."}',
                "fake",
                "fake-critic",
            )
        return (
            '{"claims":[{"claim_id":"c1","claim":"Alpha is supported",'
            '"status":"supported","confidence":0.99,"evidence_indices":[1],'
            '"reason_summary":"Direct match."}],"action":"accept","confidence":0.99,'
            '"summary":"Revised answer is supported.","follow_up_queries":[],'
            '"revised_answer":null}',
            "fake",
            "fake-critic",
        )


class _FailingProvider:
    async def generate_completion(self, *args, **kwargs):
        raise RuntimeError("provider unavailable")


def _register_fake_retrieval(registry, _session):
    async def handler(context, tool_input):
        excerpt = "Alpha is supported by this source."
        return ToolResult(
            success=True,
            evidence=[
                Evidence(
                    excerpt=excerpt,
                    title="Integration source",
                    locator=EvidenceLocator(page_start=1, page_end=1),
                    retrieval_score=0.9,
                    content_hash=hashlib.sha256(excerpt.encode()).hexdigest(),
                    access_scope=f"workspace:{context.workspace_id}",
                    tool_name="search_multimodal_evidence",
                    tool_version="v1",
                )
            ],
        )

    registry.register(
        ToolDefinition(
            name="search_multimodal_evidence",
            version="v1",
            risk="read_only",
            timeout_seconds=5,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            handler=handler,
        )
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", [WorkflowVariant.P0, WorkflowVariant.P1])
async def test_p0_p1_workflow_persists_ordered_trace(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
    variant,
):
    fake_provider = _FakeProvider(variant)
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: fake_provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: fake_provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=variant,
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Explain alpha with evidence.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
        trace_id=f"integration-{uuid4()}",
    )
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.answer.endswith("[1].")
        assert [event.sequence for event in events] == list(range(1, len(events) + 1))
        assert events[0].event_type == "run_started"
        assert events[-1].event_type == "completed"

        run = await db_session.get(AgentRun, context.run_id)
        assert run is not None and run.status == "completed"
        assert run.provenance_json["model_used"]["draft_model"] == "fake-draft"
        if variant == WorkflowVariant.P1:
            assert run.provenance_json["model_used"]["critic_model"] == "fake-critic"
        outbox = (
            await db_session.execute(
                select(WorkflowOutbox)
                .where(WorkflowOutbox.run_id == context.run_id)
                .order_by(WorkflowOutbox.sequence)
            )
        ).scalars().all()
        assert [row.sequence for row in outbox] == list(range(1, len(outbox) + 1))
        if variant == WorkflowVariant.P1:
            decision = (
                await db_session.execute(
                    select(AgentDecision).where(AgentDecision.run_id == context.run_id)
                )
            ).scalar_one()
            assert decision.selected_option == "accept"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p1_revision_is_reverified_before_release(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    fake_provider = _RevisionProvider()
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: fake_provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: fake_provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P1,
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Explain alpha without unsupported claims.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
        trace_id=f"revision-{uuid4()}",
    )
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.answer == "Alpha is supported by the selected source [1]."
        assert fake_provider.calls == 3
        assert any(event.event_type == "replanned" for event in events)
        decisions = (
            await db_session.execute(
                select(AgentDecision)
                .where(AgentDecision.run_id == context.run_id)
                .order_by(AgentDecision.created_at)
            )
        ).scalars().all()
        assert [item.selected_option for item in decisions] == ["revise", "accept"]
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p2_adds_learning_decision_without_changing_p1_contract(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    fake_provider = _FakeProvider(WorkflowVariant.P2)
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: fake_provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: fake_provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P2,
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="What should I learn next based on my scores?",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.learning_decision is not None
        assert any(event.event_type == "learning_decision" for event in events)
        recommendation = (
            await db_session.execute(
                select(StudyRecommendation).where(
                    StudyRecommendation.run_id == context.run_id
                )
            )
        ).scalar_one()
        assert recommendation.action_type == "diagnostic_quiz"
        assert recommendation.status == "proposed"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_step_budget_is_checked_before_persisting_the_next_step(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    fake_provider = _FakeProvider(WorkflowVariant.P1)
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: fake_provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: fake_provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P1,
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Explain alpha with evidence.",
        budget=RunBudget(max_steps=3, timeout_seconds=30),
        top_k=3,
    )
    try:
        # Reserve the only three allowed steps before execution reaches a re-plan.
        fake_provider.generate_completion = _RevisionProvider().generate_completion
        events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert execution.result.status == "failed"
        assert events[-1].event_type == "failed"

        run = await db_session.get(AgentRun, context.run_id)
        assert run is not None and run.error_code == "MAX_AGENT_STEPS"
        steps = (
            await db_session.execute(select(AgentStep).where(AgentStep.run_id == context.run_id))
        ).scalars().all()
        assert len(steps) == 3
        assert all(step.status == "completed" for step in steps)
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_runtime_failure_closes_the_active_step(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: _FailingProvider(),
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P0,
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Explain alpha with evidence.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None and execution.result.status == "failed"
        assert events[-1].event_type == "failed"

        steps = (
            await db_session.execute(
                select(AgentStep)
                .where(AgentStep.run_id == context.run_id)
                .order_by(AgentStep.sequence)
            )
        ).scalars().all()
        assert [step.status for step in steps] == ["completed", "failed"]
        assert steps[-1].error_code == "AGENT_RUNTIME_RUNTIMEERROR"
        assert steps[-1].completed_at is not None
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()
