import hashlib
import asyncio
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import delete, select, update

from app.db.models import (
    AgentDecision,
    AgentRun,
    AgentStep,
    AgentToolCall,
    Chunk,
    Document,
    DocumentVersion,
    HumanApproval,
    Message,
    MessageRole,
    StudyRecommendation,
    WorkflowOutbox,
)
from app.db.session import AsyncSessionLocal
from app.queue.tasks.agentic import _resume_agent_run
from app.services.agentic.contracts import (
    Evidence,
    EvidenceLocator,
    ExecutionContext,
    LearnerConceptState,
    LearnerProfile,
    RunBudget,
    ToolResult,
    WorkflowResult,
    WorkflowVariant,
)
from app.services.agentic.tool_registry import ToolDefinition
from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agents.coordinator_agent import CoordinatorAgent
from app.services.learner.decision_engine import LearningDecisionEngine


@pytest.mark.asyncio
@pytest.mark.parametrize("available", [600, 5000])
async def test_draft_allowance_preserves_the_global_output_budget(monkeypatch, available):
    from unittest.mock import AsyncMock
    from types import SimpleNamespace

    provider = SimpleNamespace(generate_completion=AsyncMock(return_value=("Supported answer.", "fake", "fake")))
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), conversation_id=uuid4(), chat_mode="rag_only")
    budget = RunBudget(max_output_tokens=available)
    execution = AgenticWorkflowExecution(None, context=context, question="Summarize", budget=budget, top_k=3)
    execution._tracker = BudgetTracker(budget)
    await execution._draft([])
    assert provider.generate_completion.await_args.kwargs["max_tokens"] == min(3200, available)


@pytest.mark.parametrize("terminal_status", ["failed", "cancelled"])
@pytest.mark.asyncio
async def test_finalizer_rejects_non_publishable_terminal_status(
    terminal_status: str,
) -> None:
    result = WorkflowResult(
        run_id=uuid4(),
        route="multi_agent",
        variant=WorkflowVariant.P3,
        status=terminal_status,
        answer="must not be published",
    )
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        conversation_id=uuid4(),
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
    )

    with pytest.raises(ValueError, match="Cannot publish agent result"):
        await AgenticResultFinalizer(None).finalize(
            result=result,
            context=context,
            conversation_id=context.conversation_id,
            requested_model=None,
            rag_only=False,
        )


class _FakeProvider:
    def __init__(self, variant: WorkflowVariant):
        self.variant = variant
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.variant in {
            WorkflowVariant.P1,
            WorkflowVariant.P2,
            WorkflowVariant.P3,
        } and self.calls == 2:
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


class _RetrieveMoreProvider:
    def __init__(self):
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return (
                "Alpha is supported by the selected source [1]. Beta is not established.",
                "fake",
                "fake-draft",
            )
        return (
            '{"claims":['
            '{"claim_id":"c1","claim":"Alpha is supported by the selected source",'
            '"claim_type":"factual","status":"supported","confidence":0.98,'
            '"evidence_indices":[1],"reason_summary":"Direct match."},'
            '{"claim_id":"c2","claim":"Beta is not established",'
            '"claim_type":"factual","status":"insufficient","confidence":0.2,'
            '"evidence_indices":[],"reason_summary":"More evidence is required."}],'
            '"action":"retrieve_more","confidence":0.7,'
            '"summary":"Retrieve evidence for beta.",'
            '"follow_up_queries":["beta evidence"],"revised_answer":null}',
            "fake",
            "fake-critic",
        )


class _MixedRefusalProvider:
    def __init__(self, *, fail_final_verification: bool = False):
        self.calls = 0
        self.fail_final_verification = fail_final_verification

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return (
                "| Term | Definition |\n"
                "|---|---|\n"
                "| Alpha | Alpha is supported [1]. |\n"
                "| Beta | Beta always wins. |",
                "fake",
                "fake-draft",
            )
        if self.calls == 2:
            return (
                '{"claims":['
                '{"claim_id":"c1","status":"supported","confidence":0.98,'
                '"evidence_indices":[1],"reason_summary":"Direct match."},'
                '{"claim_id":"c2","status":"insufficient","confidence":0.2,'
                '"evidence_indices":[],"reason_summary":"No evidence."}],'
                '"action":"refuse","confidence":0.7,'
                '"summary":"Keep Alpha and remove Beta.",'
                '"follow_up_queries":[],"revised_answer":null}',
                "fake",
                "fake-critic",
            )
        if self.calls == 3:
            return (
                "| Term | Definition |\n"
                "|---|---|\n"
                "| Alpha | Alpha is supported [1]. |\n"
                "| Beta | Beta always wins. |",
                "fake",
                "fake-revision",
            )
        if self.fail_final_verification:
            raise asyncio.TimeoutError("critic timed out after a verified partial")
        return (
            '{"claims":['
            '{"claim_id":"c1","status":"supported","confidence":0.99,'
            '"evidence_indices":[1],"reason_summary":"Direct match."},'
            '{"claim_id":"c2","status":"insufficient","confidence":0.2,'
            '"evidence_indices":[],"reason_summary":"Still unsupported."}],'
            '"action":"refuse","confidence":0.8,'
            '"summary":"Keep Alpha and redact Beta.",'
            '"follow_up_queries":[],"revised_answer":null}',
            "fake",
            "fake-critic",
        )


class _FailingProvider:
    async def generate_completion(self, *args, **kwargs):
        raise RuntimeError("provider unavailable")


class _PartialAnswerProvider:
    def __init__(self):
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return (
                "Alpha is supported by the selected source [1].\n\n"
                "I cannot determine your weakest topic from the available learner evidence.\n\n"
                "You can review Alpha for 20 minutes as a provisional next step.",
                "fake",
                "fake-draft",
            )
        return (
            '{"action":"refuse","confidence":0.9,'
            '"summary":"The factual section is supported; personalization is limited.",'
            '"follow_up_queries":[],"revised_answer":null,"claims":['
            '{"claim_id":"c1","claim_type":"factual","status":"supported",'
            '"confidence":0.98,"evidence_indices":[1],"reason_summary":"Direct match."},'
            '{"claim_id":"c2","claim_type":"limitation","status":"unverifiable",'
            '"confidence":0.9,"evidence_indices":[],"reason_summary":"Explicit limitation."},'
            '{"claim_id":"c3","claim_type":"recommendation","status":"unverifiable",'
            '"confidence":0.8,"evidence_indices":[],"reason_summary":"Provisional advice."}]}',
            "fake",
            "fake-critic",
        )


class _RefusedVerifiedRecommendationProvider:
    def __init__(self):
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return (
                "The learner profile contains a scored Gradient Descent observation [1]. "
                "Review Gradient Descent next [1]. Beta always wins.",
                "fake",
                "fake-draft",
            )
        return (
            '{"action":"refuse","confidence":0.9,'
            '"summary":"Keep supported content but reject the unsupported claim.",'
            '"follow_up_queries":[],"revised_answer":null,"claims":['
            '{"claim_id":"c1","claim_type":"factual","status":"supported",'
            '"confidence":0.98,"evidence_indices":[1],"reason_summary":"Direct match."},'
            '{"claim_id":"c2","claim_type":"recommendation","status":"supported",'
            '"confidence":0.9,"evidence_indices":[1],"reason_summary":"Profile supports review."},'
            '{"claim_id":"c3","claim_type":"factual","status":"insufficient",'
            '"confidence":0.1,"evidence_indices":[],"reason_summary":"No evidence."}]}',
            "fake",
            "fake-critic",
        )


class _ApprovedPlanProvider:
    def __init__(self):
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return (
                "Study plan: Review Gradient Descent based on the learner assessment [1].",
                "fake",
                "fake-draft",
            )
        return (
            '{"claims":[{"claim_id":"c1","claim":"Study plan: Review Gradient Descent based on learner assessment",'
            '"status":"supported","confidence":0.98,"evidence_indices":[1],'
            '"reason_summary":"Assessment supports the recommendation."}],"action":"accept",'
            '"confidence":0.98,"summary":"Supported learning plan proposal.",'
            '"follow_up_queries":[],"revised_answer":null}',
            "fake", "fake-critic",
        )


class _LearnerOnlyProvider:
    def __init__(self):
        self.calls = 0

    async def generate_completion(self, *args, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return (
                "Review Gradient Descent based on the learner assessment [1].",
                "fake",
                "fake-draft",
            )
        return (
            '{"claims":[{"claim_id":"c1","claim":"Review Gradient Descent based on learner assessment",'
            '"status":"supported","confidence":0.98,"evidence_indices":[1],'
            '"reason_summary":"Assessment supports the recommendation."}],"action":"accept",'
            '"confidence":0.98,"summary":"Supported learner-profile recommendation.",'
            '"follow_up_queries":[],"revised_answer":null}',
            "fake",
            "fake-critic",
        )


@pytest.mark.asyncio
async def test_deferred_finalization_rolls_back_message_and_terminal_run_together(
    monkeypatch, db_session, workspace_id, user_id, conversation_id,
):
    provider = _FakeProvider(WorkflowVariant.P0)
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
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
        defer_finalization=True,
    )
    message_ids = []
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert not any(event.event_type == "completed" for event in events)
        assert (await db_session.get(AgentRun, context.run_id)).status == "running"

        first_message = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=execution.result.answer,
            created_by=user_id,
        )
        db_session.add(first_message)
        await db_session.flush()
        message_ids.append(first_message.id)
        await AgentRunRepository(db_session).complete_run(
            context.run_id,
            status=execution.result.status,
            answer_summary=execution.result.answer,
            evidence_count=len(execution.result.evidence),
            usage={},
            response_message_id=first_message.id,
            commit=False,
        )
        await db_session.rollback()

        assert await db_session.get(Message, first_message.id) is None
        run = await db_session.get(AgentRun, context.run_id)
        assert run.status == "running"
        assert run.response_message_id is None

        response = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=execution.result.answer,
            created_by=user_id,
        )
        db_session.add(response)
        await db_session.flush()
        message_ids.append(response.id)
        await AgentRunRepository(db_session).complete_run(
            context.run_id,
            status=execution.result.status,
            answer_summary=execution.result.answer,
            evidence_count=len(execution.result.evidence),
            usage={},
            response_message_id=response.id,
            commit=False,
        )
        await db_session.commit()

        run = await db_session.get(AgentRun, context.run_id)
        assert run.status == "completed"
        assert run.response_message_id == response.id
        assert await db_session.get(Message, response.id) is not None
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.execute(delete(Message).where(Message.id.in_(message_ids)))
        await db_session.commit()


def _register_blocking_retrieval(registry, _session):
    async def handler(context, tool_input):
        await asyncio.Event().wait()

    registry.register(
        ToolDefinition(
            name="search_multimodal_evidence",
            version="v2",
            risk="read_only",
            timeout_seconds=30,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            handler=handler,
        )
    )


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
                    tool_version="v2",
                )
            ],
        )

    registry.register(
        ToolDefinition(
            name="search_multimodal_evidence",
            version="v2",
            risk="read_only",
            timeout_seconds=5,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            handler=handler,
        )
    )


def _register_failed_retrieval(registry, _session):
    async def handler(context, tool_input):
        return ToolResult(success=False, error_code="TOOL_TIMEOUT", retryable=True)

    registry.register(
        ToolDefinition(
            name="search_multimodal_evidence",
            version="v2",
            risk="read_only",
            timeout_seconds=5,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            handler=handler,
        )
    )


def _register_empty_retrieval(registry, _session):
    async def handler(context, tool_input):
        return ToolResult(success=True, evidence=[])

    registry.register(
        ToolDefinition(
            name="search_multimodal_evidence",
            version="v2",
            risk="read_only",
            timeout_seconds=5,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            handler=handler,
        )
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", [WorkflowVariant.P0, WorkflowVariant.P1, WorkflowVariant.P3])
@pytest.mark.parametrize(
    ("register_tool", "expected_status", "expected_error"),
    [
        (_register_failed_retrieval, "failed", "TOOL_TIMEOUT"),
        (_register_empty_retrieval, "refused", None),
    ],
)
async def test_retrieval_failure_is_not_reported_as_missing_evidence(
    monkeypatch, db_session, workspace_id, user_id, conversation_id, variant,
    register_tool, expected_status, expected_error,
):
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        register_tool,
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
        question="Explain alpha using the selected source.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert execution.result.status == expected_status
        assert execution.result.error_code == expected_error
        assert events[-1].event_type == (
            "failed" if expected_status == "failed" else "completed"
        )
        run = await db_session.get(AgentRun, context.run_id)
        assert run.status == expected_status
        tool_call = (
            await db_session.execute(
                select(AgentToolCall).where(AgentToolCall.run_id == context.run_id)
            )
        ).scalar_one()
        assert tool_call.error_code == expected_error
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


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
        assert execution.result.usage["steps"] >= 2
        assert execution.result.usage["tool_calls"] >= 1
        assert "cost_usd" in execution.result.usage
        assert execution.result.models_used["draft_model"]
        if variant == WorkflowVariant.P1:
            assert execution.result.models_used["critic_model"]
        assert [event.sequence for event in events] == list(range(1, len(events) + 1))
        assert events[0].event_type == "run_started"
        assert events[-1].event_type == "completed"

        run = await db_session.get(AgentRun, context.run_id)
        assert run is not None and run.status == "completed"
        assert run.provenance_json["model_used"]["draft_model"] == "fake-draft"
        assert {
            run.provenance_json["tool_versions"][name]
            for name in (
                "search_multimodal_evidence",
                "search_semantic_evidence",
                "search_lexical_evidence",
                "search_relational_evidence",
            )
        } == {"v2"}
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
async def test_revision_input_budget_exhaustion_releases_verified_partial(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    class RevisionWithoutAnswerProvider:
        def __init__(self):
            self.calls = 0

        async def generate_completion(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return "Alpha is supported, and beta is unknown [1].", "fake", "fake-draft"
            return (
                '{"claims":[{"claim_id":"c1","claim":"Alpha is supported",'
                '"status":"supported","confidence":0.98,"evidence_indices":[1],'
                '"reason_summary":"Direct match."},{"claim_id":"c2","claim":"Beta is unknown",'
                '"status":"insufficient","confidence":0.2,"evidence_indices":[],'
                '"reason_summary":"No evidence."}],"action":"revise","confidence":0.7,'
                '"summary":"Remove the unsupported beta claim.","follow_up_queries":[],'
                '"revised_answer":null}',
                "fake",
                "fake-critic",
            )

    provider = RevisionWithoutAnswerProvider()
    original_draft = AgenticWorkflowExecution._draft
    draft_calls = 0

    async def fail_second_draft(self, *args, **kwargs):
        nonlocal draft_calls
        draft_calls += 1
        if draft_calls > 1:
            raise BudgetExceeded("MAX_INPUT_TOKENS")
        return await original_draft(self, *args, **kwargs)

    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.AgenticWorkflowExecution._draft",
        fail_second_draft,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Explain alpha and exclude unsupported beta.",
        budget=RunBudget(max_replans=2, timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]

        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.error_code is None
        assert "Alpha is supported" in execution.result.answer
        assert "Beta is unknown" not in execution.result.answer
        assert events[-1].event_type == "completed"
        failed_revision = (
            await db_session.execute(
                select(AgentStep).where(
                    AgentStep.run_id == context.run_id,
                    AgentStep.error_code == "MAX_INPUT_TOKENS",
                )
            )
        ).scalar_one()
        assert failed_revision.status == "failed"
        assert failed_revision.completed_at is not None
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_mixed_refusal_is_rewritten_and_reverified_without_flattening_table(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    provider = _MixedRefusalProvider()
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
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
        question="Compare Alpha and Beta in a Markdown table.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
        trace_id=f"mixed-revision-{uuid4()}",
    )
    try:
        events = [event async for event in execution.stream()]

        assert execution.result is not None
        assert execution.result.status == "completed"
        assert "|---|---|" in execution.result.answer
        assert "Alpha is supported [1]" in execution.result.answer
        assert "Beta always wins" not in execution.result.answer
        assert provider.calls == 4
        assert execution.result.usage["replans"] == 1
        assert any(event.event_type == "replanned" for event in events)
        assert events[-1].event_type == "completed"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest_asyncio.fixture
async def selected_document_evidence(db_session, workspace_id):
    evidence = []
    for title, excerpt in [
        ("Selected lecture.pdf", "Gradient descent starts from an initial guess and iteratively updates parameters."),
        ("Selected preprocessing.docx", "Preprocessing transformers include MaxAbsScaler."),
    ]:
        document = Document(
            id=uuid4(), workspace_id=workspace_id, title=title,
            doc_type=title.rsplit(".", 1)[-1], source="upload", status="READY",
        )
        db_session.add(document)
        await db_session.flush()
        version = DocumentVersion(
            id=uuid4(), document_id=document.id, version=1,
            original_file_key=f"test-agentic/{document.id}/{title}",
        )
        db_session.add(version)
        await db_session.flush()
        chunk = Chunk(id=uuid4(), document_version_id=version.id, chunk_index=0, content=excerpt)
        db_session.add(chunk)
        await db_session.flush()
        evidence.append(Evidence(
            document_id=document.id, chunk_id=chunk.id, title=title, excerpt=excerpt,
            content_hash=hashlib.sha256(excerpt.encode()).hexdigest(),
            locator=EvidenceLocator(page_start=1), retrieval_score=0.9,
            access_scope=f"workspace:{workspace_id}",
            tool_name="search_multimodal_evidence", tool_version="v2",
        ))
    try:
        yield evidence
    finally:
        await db_session.rollback()
        await db_session.execute(delete(Document).where(Document.id.in_([item.document_id for item in evidence])))
        await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("initial_action", ["revise", "accept"])
@pytest.mark.parametrize("outcome", ["supported", "unverified", "no_replans"])
@pytest.mark.parametrize("initial_draft", ["truncated", "limitation"])
async def test_p3_incomplete_or_limitation_only_draft_uses_bounded_reverified_revision(
    monkeypatch, db_session, workspace_id, user_id, conversation_id,
    initial_action, outcome, initial_draft, selected_document_evidence,
):
    question = (
        "Using only the selected PDF and DOCX, summarize the relationship between gradient descent "
        "in the lecture and feature scaling in the preprocessing source. Separate the supported "
        "findings of each source, missing evidence, and limitations. Cite every factual statement."
    )
    truncated = (
        "| Source | Findings |\n|---|---|\n"
        "| Lecture | Gradient descent updates the parameters $\\theta"
    )
    first_draft = (
        truncated if initial_draft == "truncated"
        else "I cannot determine the answer from the selected learning materials [1]."
    )
    revised = (
        "Gradient descent starts from an initial guess and iteratively updates parameters [1].\n"
        "The scaling source lists MaxAbsScaler for preprocessing [2].\n"
        "I cannot determine the effect of feature scaling on convergence from this evidence."
    )

    def register_sources(registry, _session):
        async def handler(context, tool_input):
            assert set(context.document_ids) == {item.document_id for item in selected_document_evidence}
            return ToolResult(success=True, evidence=selected_document_evidence)

        registry.register(ToolDefinition(
            name="search_multimodal_evidence", version="v2", risk="read_only",
            timeout_seconds=5, input_schema={}, output_schema={}, handler=handler,
        ))

    class Provider:
        def __init__(self):
            self.calls = 0

        async def generate_completion(self, messages, **kwargs):
            self.calls += 1
            if self.calls == 1 or (initial_action == "accept" and self.calls == 3):
                assert "full technical term on first mention" in messages[0]["content"]
                return (first_draft if self.calls == 1 else revised), "fake", "fake-draft"
            if self.calls == 2:
                payload = {
                    "action": initial_action,
                    "claims": [{"claim_id": "c1", "status": "supported", "evidence_indices": [1]}],
                    "summary": "The draft is truncated; complete the supported source comparison.",
                    "revised_answer": revised if initial_action == "revise" else None,
                }
            else:
                payload = {
                    "action": "accept" if outcome == "supported" else "refuse",
                    "claims": [
                        {"claim_id": f"c{index}", "status": "supported" if outcome == "supported" else "insufficient",
                         "evidence_indices": [index] if index < 3 else []}
                        for index in range(1, 4)
                    ],
                }
            return json.dumps(payload), "fake", "fake-critic"

    provider = Provider()
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools", register_sources)
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.agents.critic_agent.get_ai_provider_manager", lambda: provider)
    context = ExecutionContext(
        user_id=user_id, workspace_id=workspace_id, conversation_id=conversation_id,
        chat_mode="rag_only", workflow_variant=WorkflowVariant.P3,
        document_ids=[item.document_id for item in selected_document_evidence],
    )
    execution = AgenticWorkflowExecution(
        db_session, context=context, question=question,
        budget=RunBudget(max_replans=0 if outcome == "no_replans" else 1, timeout_seconds=30),
        top_k=3, trace_id=f"truncated-draft-{uuid4()}",
    )
    try:
        events = [event async for event in execution.stream()]
        result = execution.result
        assert result is not None
        assert result.status == ("completed" if outcome == "supported" else "refused")
        assert result.usage["replans"] == (0 if outcome == "no_replans" else 1)
        assert result.usage["tool_calls"] == 1
        assert provider.calls == (2 if outcome == "no_replans" else 3 if initial_action == "revise" else 4)
        assert sum(event.event_type == "verification" for event in events) == (1 if outcome == "no_replans" else 2)
        if outcome == "supported":
            assert "Gradient descent" in result.answer
            assert "MaxAbsScaler" in result.answer
            assert "cannot determine" in result.answer
            assert "[1]" in result.answer and "[2]" in result.answer
        else:
            assert "[1]" not in result.answer
        assert events[-1].event_type == "completed"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("limitation_status", ["supported", "contradicted"])
async def test_p3_limitation_only_rewrite_preserves_verified_partial_unless_contradicted(
    monkeypatch, db_session, workspace_id, user_id, conversation_id, limitation_status,
):
    class Provider(_MixedRefusalProvider):
        async def generate_completion(self, *args, **kwargs):
            if self.calls < 2:
                return await super().generate_completion(*args, **kwargs)
            self.calls += 1
            if self.calls == 3:
                return "I cannot determine the answer from the available evidence [1].", "fake", "fake-draft"
            return json.dumps({
                "action": "accept", "claims": [{
                    "claim_id": "c1", "status": limitation_status, "evidence_indices": [1],
                }],
            }), "fake", "fake-critic"

    provider = Provider()
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools", _register_fake_retrieval)
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.agents.critic_agent.get_ai_provider_manager", lambda: provider)
    context = ExecutionContext(
        user_id=user_id, workspace_id=workspace_id, conversation_id=conversation_id,
        chat_mode="hybrid", workflow_variant=WorkflowVariant.P3,
    )
    execution = AgenticWorkflowExecution(
        db_session, context=context, question="Compare Alpha and Beta using the selected sources.",
        budget=RunBudget(max_replans=1, timeout_seconds=30),
        top_k=3, trace_id=f"limitation-rewrite-{uuid4()}",
    )
    try:
        events = [event async for event in execution.stream()]
        result = execution.result
        assert result is not None
        assert provider.calls == 4
        assert result.usage["replans"] == 1
        if limitation_status == "supported":
            assert result.status == "completed"
            assert "Alpha is supported [1]" in result.answer
            assert "Beta always wins" not in result.answer
            run = await db_session.get(AgentRun, context.run_id)
            assert run.state_json["fallback_reason"] == "limitation_only_revision_after_verified_result"
        else:
            assert result.status == "refused"
        assert result.learning_decision is None
        assert events[-1].event_type == "completed"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p3_critic_timeout_reuses_last_verified_partial(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    provider = _MixedRefusalProvider(fail_final_verification=True)
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Compare Alpha and Beta in a Markdown table.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
        trace_id=f"critic-timeout-fallback-{uuid4()}",
    )
    try:
        events = [event async for event in execution.stream()]

        assert execution.result is not None
        assert execution.result.status == "completed"
        assert "Alpha is supported [1]" in execution.result.answer
        assert "Beta always wins" not in execution.result.answer
        assert provider.calls == 4
        assert events[-1].event_type == "completed"
        run = await db_session.get(AgentRun, context.run_id)
        assert run is not None
        assert (
            run.state_json.get("fallback_reason")
            == "critic_unavailable_after_verified_result"
        )
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_retrieve_more_at_tool_budget_returns_verified_partial_answer(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    provider = _RetrieveMoreProvider()
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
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
        question="Explain alpha and beta with evidence.",
        budget=RunBudget(max_tool_calls=1, max_replans=2, timeout_seconds=30),
        top_k=3,
        trace_id=f"tool-budget-{uuid4()}",
    )
    try:
        events = [event async for event in execution.stream()]

        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.error_code is None
        assert "Alpha is supported" in execution.result.answer
        assert "[1]" in execution.result.answer
        assert "Beta" not in execution.result.answer
        assert execution.result.usage["tool_calls"] == 1
        assert execution.result.usage["replans"] == 0
        assert events[-1].event_type == "completed"
        assert not any(event.event_type == "failed" for event in events)
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", [WorkflowVariant.P2, WorkflowVariant.P3])
async def test_p2_p3_add_learning_decision_without_changing_p1_contract(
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
        document_ids=[uuid4()],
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
        assert next(i for i, event in enumerate(events) if event.event_type == "verification") < next(
            i for i, event in enumerate(events) if event.event_type == "learning_decision"
        )
        assert set(execution.result.learning_decision.primary_action.evidence_ids).issubset(
            {item.id for item in execution.result.evidence}
        )
        recommendation = (
            await db_session.execute(
                select(StudyRecommendation).where(
                    StudyRecommendation.run_id == context.run_id
                )
            )
        ).scalar_one()
        assert recommendation.action_type in {
            "diagnostic_quiz",
            "review_concept",
            "practice_quiz",
            "review_flashcards",
            "create_study_plan",
        }
        expected_status = "pending_approval" if recommendation.approval_required else "proposed"
        assert recommendation.status == expected_status
        assert recommendation.user_id == user_id
        assert recommendation.workspace_id == workspace_id
        assert set(recommendation.evidence_ids).issubset(
            {item.id for item in execution.result.evidence}
        )
    finally:
        await db_session.rollback()
        await db_session.execute(
            delete(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id)
        )
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p3_learner_timeout_degrades_to_document_evidence(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    async def fail_learner_branch(_self, **_kwargs):
        raise RuntimeError("TOOL_TIMEOUT")

    provider = _PartialAnswerProvider()
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agents.learning_decision_agent.LearningDecisionAgent.decide",
        fail_learner_branch,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
        document_ids=[uuid4()],
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Compare my selected sources and quiz scores, then tell me what to learn next.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]

        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.answer.startswith("Alpha is supported")
        assert "cannot determine your weakest topic" in execution.result.answer
        assert "I do not have enough verifiable evidence" not in execution.result.answer
        assert execution.result.learning_decision is None
        assert execution.result.evidence
        assert any(
            item.action == "decide_learning_action"
            and item.decision == "degraded_document_only"
            for item in execution.result.trace
        )
        assert events[-1].event_type == "completed"
        decision_step = (
            await db_session.execute(
                select(AgentStep).where(
                    AgentStep.run_id == context.run_id,
                    AgentStep.step_key == "decide_learning_action",
                )
            )
        ).scalar_one()
        assert decision_step.status == "failed"
        assert decision_step.error_code == "TOOL_TIMEOUT"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p2_vietnamese_study_plan_requires_approval_after_verification(
    monkeypatch, db_session, workspace_id, user_id, conversation_id,
):
    async def unexpected_document_retrieval(_self, **_kwargs):
        pytest.fail("Learner-only P2 request must not retrieve unselected documents")

    async def load_profile(_self, *, user_id, workspace_id):
        return LearnerProfile(
            user_id=user_id,
            workspace_id=workspace_id,
            concepts=[LearnerConceptState(
                concept_key="gradient-descent",
                title="Gradient Descent",
                mastery=0.3,
                confidence=0.8,
                attempts=4,
                source_ids=[uuid4()],
            )],
            profile_confidence=0.8,
        )

    provider = _ApprovedPlanProvider()
    monkeypatch.setattr(
        "app.services.agents.evidence_agent.MultimodalEvidenceAgent.collect",
        unexpected_document_retrieval,
    )
    monkeypatch.setattr("app.services.learner.profile_service.LearnerProfileService.load", load_profile)
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.agents.critic_agent.get_ai_provider_manager", lambda: provider)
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
        question="Lập kế hoạch học tiếp dựa trên điểm và tiến độ của tôi",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None and execution.result.status == "completed"
        types = [event.event_type for event in events]
        assert types.index("verification") < types.index("approval_required")
        assert types.index("learning_decision") < types.index("approval_required")
        recommendation = (
            await db_session.execute(select(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id))
        ).scalar_one()
        approval = (
            await db_session.execute(select(HumanApproval).where(HumanApproval.run_id == context.run_id))
        ).scalar_one()
        assert recommendation.action_type == "create_study_plan"
        assert recommendation.status == "pending_approval"
        assert approval.status == "pending"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_deferred_p2_rolls_back_decision_approval_message_and_terminal_together(
    monkeypatch, db_session, workspace_id, user_id, conversation_id,
):
    async def unexpected_document_retrieval(_self, **_kwargs):
        pytest.fail("Learner-only P2 request must not retrieve documents")

    async def load_profile(_self, *, user_id, workspace_id):
        return LearnerProfile(
            user_id=user_id,
            workspace_id=workspace_id,
            concepts=[LearnerConceptState(
                concept_key="gradient-descent",
                title="Gradient Descent",
                mastery=0.3,
                confidence=0.8,
                attempts=4,
                source_ids=[uuid4()],
            )],
            profile_confidence=0.8,
        )

    provider = _ApprovedPlanProvider()
    monkeypatch.setattr(
        "app.services.agents.evidence_agent.MultimodalEvidenceAgent.collect",
        unexpected_document_retrieval,
    )
    monkeypatch.setattr(
        "app.services.learner.profile_service.LearnerProfileService.load",
        load_profile,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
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
        question="Based on my scores and progress, create my next study plan.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
        defer_finalization=True,
    )
    response_id = None
    try:
        streamed_events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert execution.result.status == "completed"
        assert not any(
            event.event_type in {"learning_decision", "approval_required", "completed"}
            for event in streamed_events
        )
        assert [event.event_type for event in execution.result.deferred_events] == [
            "learning_decision",
            "approval_required",
        ]

        response = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=execution.result.answer,
            created_by=user_id,
        )
        db_session.add(response)
        await db_session.flush()
        response_id = response.id
        await AgentRunRepository(db_session).complete_run(
            context.run_id,
            status=execution.result.status,
            answer_summary=execution.result.answer,
            evidence_count=len(execution.result.evidence),
            usage=execution.result.usage,
            models_used=execution.result.models_used,
            response_message_id=response.id,
            commit=False,
        )
        await db_session.rollback()

        run = await db_session.get(AgentRun, context.run_id)
        assert run.status == "running"
        assert run.response_message_id is None
        assert await db_session.get(Message, response_id) is None
        assert list((await db_session.execute(
            select(AgentDecision).where(
                AgentDecision.run_id == context.run_id,
                AgentDecision.decision_type == "learning_recommendation",
            )
        )).scalars()) == []
        assert list((await db_session.execute(
            select(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id)
        )).scalars()) == []
        assert list((await db_session.execute(
            select(HumanApproval).where(HumanApproval.run_id == context.run_id)
        )).scalars()) == []
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        if response_id is not None:
            await db_session.execute(delete(Message).where(Message.id == response_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p2_uses_learner_profile_when_document_retrieval_crashes(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    async def load_profile(_self, *, user_id, workspace_id):
        return LearnerProfile(
            user_id=user_id,
            workspace_id=workspace_id,
            concepts=[LearnerConceptState(
                concept_key="gradient-descent",
                title="Gradient Descent",
                mastery=0.25,
                confidence=0.9,
                attempts=4,
                source_ids=[uuid4()],
            )],
            profile_confidence=0.9,
        )

    async def fail_document_retrieval(_self, **_kwargs):
        raise ValueError("malformed document retrieval result")

    provider = _LearnerOnlyProvider()
    monkeypatch.setattr(
        "app.services.agents.evidence_agent.MultimodalEvidenceAgent.collect",
        fail_document_retrieval,
    )
    monkeypatch.setattr(
        "app.services.learner.profile_service.LearnerProfileService.load",
        load_profile,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P2,
        document_ids=[uuid4()],
    )
    execution = AgenticWorkflowExecution(
        db_session,
        context=context,
        question="Based on my quiz score and progress, identify my weak topic and what to learn next.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]

        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.learning_decision is not None
        assert execution.result.learning_decision.primary_action.concept_key == "gradient-descent"
        assert any(event.event_type == "learning_decision" for event in events)
        assert execution.result.evidence
        assert all(item.source_type == "assessment" for item in execution.result.evidence)

        retrieval_call = (
            await db_session.execute(
                select(AgentToolCall).where(
                    AgentToolCall.run_id == context.run_id,
                    AgentToolCall.error_code == "RETRIEVAL_COLLECTION_FAILED",
                )
            )
        ).scalar_one()
        assert retrieval_call.status == "failed"
    finally:
        await db_session.rollback()
        await db_session.execute(
            delete(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id)
        )
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p2_does_not_publish_unverified_recommendation(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    provider = _RevisionProvider()
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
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
        budget=RunBudget(max_replans=0, timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]
        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.learning_decision is None
        assert not any(event.event_type in {"learning_decision", "approval_required"} for event in events)
        recommendations = (
            await db_session.execute(
                select(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id)
            )
        ).scalars().all()
        assert recommendations == []
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_critic_refusal_never_publishes_durable_learning_decision(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    provider = _RefusedVerifiedRecommendationProvider()

    async def decide(_self, *, context, step_key, goal):
        source_id = uuid4()
        profile = LearnerProfile(
            user_id=context.user_id,
            workspace_id=context.workspace_id,
            concepts=[LearnerConceptState(
                concept_key="gradient-descent",
                title="Gradient Descent",
                mastery=0.3,
                confidence=0.8,
                attempts=4,
                source_ids=[source_id],
            )],
            profile_confidence=0.8,
        )
        evidence = Evidence(
            source_type="assessment",
            modality="text",
            artifact_id=source_id,
            title="Learning progress: Gradient Descent",
            excerpt="Gradient Descent mastery=0.3, confidence=0.8, observations=4.",
            retrieval_score=0.8,
            content_hash=hashlib.sha256(b"learner-gradient-descent").hexdigest(),
            access_scope=f"workspace:{context.workspace_id}:user:{context.user_id}",
            tool_name="get_learner_profile",
            tool_version="v1",
        )
        decision = LearningDecisionEngine().rank(profile, goal=goal)
        decision = decision.model_copy(update={
            "primary_action": decision.primary_action.model_copy(
                update={"evidence_ids": [evidence.id]}
            )
        })
        return decision, profile, [], [evidence]

    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agents.learning_decision_agent.LearningDecisionAgent.decide",
        decide,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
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
        question="Based on my scores, what should I learn next?",
        budget=RunBudget(max_replans=0, timeout_seconds=30),
        top_k=3,
    )
    try:
        events = [event async for event in execution.stream()]

        assert execution.result is not None
        assert execution.result.status == "completed"
        assert execution.result.verification is not None
        assert execution.result.verification.action.value == "refuse"
        assert execution.result.learning_decision is None
        assert not any(
            event.event_type in {"learning_decision", "approval_required"}
            for event in events
        )
        assert list((await db_session.execute(
            select(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id)
        )).scalars()) == []
        assert list((await db_session.execute(
            select(HumanApproval).where(HumanApproval.run_id == context.run_id)
        )).scalars()) == []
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
        assert execution.result.status == "completed"
        assert events[-1].event_type == "completed"

        run = await db_session.get(AgentRun, context.run_id)
        assert run is not None and run.status == "completed"
        assert run.error_code is None
        steps = (
            await db_session.execute(select(AgentStep).where(AgentStep.run_id == context.run_id))
        ).scalars().all()
        assert len(steps) == 3
        assert all(step.status == "completed" for step in steps)
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.parametrize("defer_finalization", [False, True])
@pytest.mark.asyncio
async def test_runtime_failure_closes_the_active_step(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
    defer_finalization,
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
        defer_finalization=defer_finalization,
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


@pytest.mark.asyncio
async def test_client_cancellation_uses_independent_terminal_session(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_blocking_retrieval,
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
        question="Wait for evidence.",
        budget=RunBudget(timeout_seconds=30),
        top_k=3,
    )
    stream = execution.stream()
    try:
        assert (await anext(stream)).event_type == "run_started"
        assert (await anext(stream)).event_type == "step_started"

        retrieval = asyncio.create_task(anext(stream))
        await asyncio.sleep(0)

        async def broken_rollback():
            raise RuntimeError("request session is still provisioning")

        original_rollback = db_session.rollback
        monkeypatch.setattr(db_session, "rollback", broken_rollback)
        retrieval.cancel()
        with pytest.raises(asyncio.CancelledError):
            await retrieval
        monkeypatch.setattr(db_session, "rollback", original_rollback)

        async with AsyncSessionLocal() as verification_session:
            run = await verification_session.get(AgentRun, context.run_id)
            assert run is not None
            assert run.status == "cancelled"
            assert run.error_code == "CLIENT_CANCELLED"
            steps = (
                await verification_session.execute(
                    select(AgentStep).where(AgentStep.run_id == context.run_id)
                )
            ).scalars().all()
            assert steps and all(step.status != "running" for step in steps)
    finally:
        async with AsyncSessionLocal() as cleanup_session:
            await cleanup_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
            await cleanup_session.commit()


@pytest.mark.asyncio
async def test_stale_run_reconciliation_closes_steps_and_emits_failure(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P1,
    )
    plan = [
        CoordinatorAgent().create_plan(
            "Verify a source.", context, 3, needs_learning_decision=False
        )[0]
    ]
    repository = AgentRunRepository(db_session)
    try:
        await repository.create_run(
            context=context,
            goal="Verify a source.",
            plan=plan,
            budget=RunBudget(),
            provenance=AgenticWorkflowExecution(
                db_session,
                context=context,
                question="Verify a source.",
                budget=RunBudget(),
                top_k=3,
            )._provenance(),
            trace_id="stale-run-test",
        )
        step, _ = await repository.start_step(context.run_id, plan[0])
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
        await db_session.execute(
            update(AgentRun)
            .where(AgentRun.id == context.run_id)
            .values(updated_at=cutoff - timedelta(seconds=1))
        )
        await db_session.commit()

        assert await repository.reconcile_stale_runs(cutoff=cutoff) == 1
        await db_session.refresh(step)
        run = await db_session.get(AgentRun, context.run_id)
        events = list((await db_session.execute(
            select(WorkflowOutbox).where(WorkflowOutbox.run_id == context.run_id)
            .order_by(WorkflowOutbox.sequence)
        )).scalars().all())

        assert run.status == "failed"
        assert run.error_code == "AGENT_PROCESS_INTERRUPTED"
        assert step.status == "failed"
        assert step.lease_owner is None and step.lease_token is None
        assert [event.sequence for event in events] == sorted(event.sequence for event in events)
        assert events[-1].event_type == "failed"
        assert events[-1].payload_json["retryable"] is True
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_p3_result_checkpoint_resumes_and_finalizes_exactly_once(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    provider = _FakeProvider(WorkflowVariant.P3)
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.register_retrieval_tools",
        _register_fake_retrieval,
    )
    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: provider,
    )
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
    )
    response_id = None
    try:
        first = AgenticWorkflowExecution(
            db_session,
            context=context,
            question="Explain alpha with evidence.",
            budget=RunBudget(timeout_seconds=30),
            top_k=3,
            defer_finalization=True,
        )
        _ = [event async for event in first.stream()]
        assert first.result is not None
        calls_before_resume = provider.calls

        await db_session.execute(
            update(AgentRun)
            .where(AgentRun.id == context.run_id)
            .values(status="resume_queued")
        )
        await db_session.commit()
        recovery_token = await AgentRunRepository(db_session).claim_recovery_run(
            context.run_id,
            owner="test-recovery",
            lease_seconds=90,
        )
        assert recovery_token is not None

        resumed = AgenticWorkflowExecution(
            db_session,
            context=context,
            question="Explain alpha with evidence.",
            budget=RunBudget(timeout_seconds=30),
            top_k=3,
            defer_finalization=True,
            resume=True,
            recovery_lease_token=recovery_token,
        )
        resume_events = [event async for event in resumed.stream()]
        assert [event.event_type for event in resume_events] == ["run_resumed"]
        assert provider.calls == calls_before_resume
        assert resumed.result is not None
        assert resumed.result.answer == first.result.answer

        finalizer = AgenticResultFinalizer(db_session)
        staged = await finalizer.finalize(
            result=resumed.result,
            context=context,
            conversation_id=conversation_id,
            requested_model=None,
            rag_only=False,
            commit=False,
        )
        async with AsyncSessionLocal() as observer:
            assert await observer.get(Message, staged.message.id) is None
            observed_run = await observer.get(AgentRun, context.run_id)
            assert observed_run.response_message_id is None
            assert observed_run.status == "running"
        await db_session.rollback()

        finalized = await finalizer.finalize(
            result=resumed.result,
            context=context,
            conversation_id=conversation_id,
            requested_model=None,
            rag_only=False,
        )
        response_id = finalized.message.id
        replay = await finalizer.finalize(
            result=resumed.result,
            context=context,
            conversation_id=conversation_id,
            requested_model=None,
            rag_only=False,
        )
        assert replay.already_finalized is True
        assert replay.message.id == response_id
        assert (
            await db_session.execute(
                select(Message).where(Message.id == response_id)
            )
        ).scalar_one().created_by == user_id
    finally:
        await db_session.rollback()
        if response_id is not None:
            await db_session.execute(delete(Message).where(Message.id == response_id))
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_stale_p3_run_is_queued_for_durable_resume(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    queued = []
    monkeypatch.setattr(
        "app.queue.tasks.agentic.resume_agent_run.apply_async",
        lambda args, queue: queued.append((args, queue)),
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
    )
    repository = AgentRunRepository(db_session)
    plan = CoordinatorAgent().create_plan(
        "Explain alpha.", context, 4, needs_learning_decision=False
    )
    try:
        await repository.create_run(
            context=context,
            goal="Explain alpha.",
            plan=plan,
            budget=RunBudget(),
            provenance=AgenticWorkflowExecution(
                db_session,
                context=context,
                question="Explain alpha.",
                budget=RunBudget(),
                top_k=3,
            )._provenance(),
            trace_id="stale-p3-resume",
        )
        step, _ = await repository.start_step(context.run_id, plan[0])
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
        await db_session.execute(
            update(AgentRun)
            .where(AgentRun.id == context.run_id)
            .values(updated_at=cutoff - timedelta(seconds=1))
        )
        await db_session.commit()

        assert await repository.reconcile_stale_runs(cutoff=cutoff) == 1
        await db_session.refresh(step)
        run = await db_session.get(AgentRun, context.run_id)
        assert run.status == "resume_queued"
        assert run.state_json["resume_attempts"] == 1
        assert step.status == "failed"
        assert queued == [([str(context.run_id)], "agentic")]
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_stale_p3_edit_is_failed_without_recovery_publication(
    monkeypatch,
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    queued = []
    monkeypatch.setattr(
        "app.queue.tasks.agentic.resume_agent_run.apply_async",
        lambda args, queue: queued.append((args, queue)),
    )
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
        request_source="edit_reprocess",
        edit_target_message_id=uuid4(),
    )
    repository = AgentRunRepository(db_session)
    plan = CoordinatorAgent().create_plan(
        "Replace this answer.", context, 4, needs_learning_decision=False
    )
    try:
        await repository.create_run(
            context=context,
            goal="Replace this answer.",
            plan=plan,
            budget=RunBudget(),
            provenance=AgenticWorkflowExecution(
                db_session,
                context=context,
                question="Replace this answer.",
                budget=RunBudget(),
                top_k=3,
            )._provenance(),
            trace_id="stale-edit-no-resume",
        )
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
        await db_session.execute(
            update(AgentRun)
            .where(AgentRun.id == context.run_id)
            .values(updated_at=cutoff - timedelta(seconds=1))
        )
        await db_session.commit()

        assert await repository.reconcile_stale_runs(cutoff=cutoff) == 1
        run = await db_session.get(AgentRun, context.run_id)
        assert run.status == "failed"
        assert run.error_code == "AGENT_PROCESS_INTERRUPTED"
        assert queued == []
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_recovery_worker_fails_closed_for_queued_edit_run(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
        request_source="edit_reprocess",
        edit_target_message_id=uuid4(),
    )
    repository = AgentRunRepository(db_session)
    plan = CoordinatorAgent().create_plan(
        "Replace this answer.", context, 4, needs_learning_decision=False
    )
    try:
        await repository.create_run(
            context=context,
            goal="Replace this answer.",
            plan=plan,
            budget=RunBudget(),
            provenance=AgenticWorkflowExecution(
                db_session,
                context=context,
                question="Replace this answer.",
                budget=RunBudget(),
                top_k=3,
            )._provenance(),
            trace_id="queued-edit-worker-block",
        )
        await db_session.execute(
            update(AgentRun)
            .where(AgentRun.id == context.run_id)
            .values(status="resume_queued")
        )
        await db_session.commit()

        result = await _resume_agent_run(
            context.run_id,
            delivery_id="test-edit-recovery",
        )

        db_session.expire_all()
        run = await db_session.get(AgentRun, context.run_id)
        assert result["edit_reprocess_recovery_blocked"] is True
        assert run.status == "failed"
        assert run.error_code == "EDIT_REPROCESS_ABORTED"
        assert run.response_message_id is None
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()
