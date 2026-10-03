from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.contracts import (
    AgentStepPlan,
    ClaimVerification,
    Evidence,
    EvidenceLocator,
    ExecutionContext,
    ExecutionMode,
    RunBudget,
    VerificationAction,
    VerificationResult,
    VerificationStatus,
    WorkflowVariant,
    ToolResult,
    TypedExecutionPlan,
)
from app.services.agentic.agent_registry import build_product_agent_registry
from app.services.agentic.plan_validator import DagScheduler, PlanValidationError, PlanValidator
from app.services.agentic.request_router import ComplexityRouter
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.agents.coordinator_agent import CoordinatorAgent


def test_router_preserves_chat_mode_policy_and_routes_complex_goals():
    router = ComplexityRouter()
    assert router.route("Xin chào", chat_mode="hybrid").route == ExecutionMode.FAST
    assert router.route(
        "Phân tích nhiều tài liệu, kiểm chứng mâu thuẫn rồi lập kế hoạch học.",
        chat_mode="hybrid",
    ).route == ExecutionMode.MULTI_AGENT
    assert router.route(
        "Phân tích nhiều tài liệu rồi lập kế hoạch.",
        requested_mode=ExecutionMode.MULTI_AGENT,
        chat_mode="llm_only",
    ).route == ExecutionMode.FAST
    assert router.route(
        "Tóm tắt tài liệu",
        requested_mode=ExecutionMode.FAST,
        chat_mode="rag_only",
    ).route == ExecutionMode.RAG


def test_router_sends_personalized_learning_decisions_to_multi_agent():
    decision = ComplexityRouter().route(
        "Tôi yếu phần nào và nên học gì tiếp?",
        chat_mode="hybrid",
    )

    assert decision.route == ExecutionMode.MULTI_AGENT
    assert "personalized_learning_decision" in decision.reasons


def test_budget_hard_limits_are_enforced():
    tracker = BudgetTracker(RunBudget(max_steps=3, max_replans=1, max_tool_calls=1))
    tracker.consume_tool_call()
    with pytest.raises(BudgetExceeded, match="MAX_TOOL_CALLS"):
        tracker.consume_tool_call()
    tracker.consume_replan()
    with pytest.raises(BudgetExceeded, match="MAX_REPLANS"):
        tracker.consume_replan()
    for _ in range(3):
        tracker.consume_step()
    with pytest.raises(BudgetExceeded, match="MAX_AGENT_STEPS"):
        tracker.consume_step()


def test_budget_tracker_exposes_remaining_global_deadline(monkeypatch):
    ticks = iter([10.0, 12.5, 26.0])
    monkeypatch.setattr("app.services.agentic.budget.time.monotonic", lambda: next(ticks))
    tracker = BudgetTracker(RunBudget(timeout_seconds=15.0))

    assert tracker.remaining_seconds(20.0) == pytest.approx(12.5)
    with pytest.raises(BudgetExceeded, match="AGENT_TIMEOUT"):
        tracker.remaining_seconds()


def test_budget_tracker_caps_each_generation_by_remaining_output_tokens():
    tracker = BudgetTracker(RunBudget(max_output_tokens=200))
    tracker.consume_tokens(output_tokens=150)

    assert tracker.remaining_output_tokens(1400) == 50
    tracker.consume_tokens(output_tokens=50)
    with pytest.raises(BudgetExceeded, match="MAX_OUTPUT_TOKENS"):
        tracker.remaining_output_tokens()


def test_budget_tracker_does_not_record_rejected_provider_input():
    tracker = BudgetTracker(RunBudget(max_input_tokens=1000))
    tracker.consume_tokens(input_tokens=900)

    with pytest.raises(BudgetExceeded, match="MAX_INPUT_TOKENS"):
        tracker.consume_tokens(input_tokens=200)

    assert tracker.usage.input_tokens == 900


def test_budget_tracker_rejects_generation_before_projected_cost_overrun():
    tracker = BudgetTracker(RunBudget(max_cost_usd=0.01))

    with pytest.raises(BudgetExceeded, match="MAX_COST"):
        tracker.ensure_cost_capacity(0.011)

    tracker.consume_cost(0.004)
    tracker.ensure_cost_capacity(0.006)


@pytest.mark.asyncio
async def test_tool_registry_reuses_result_for_same_idempotency_key():
    calls = 0

    async def handler(_context, _tool_input):
        nonlocal calls
        calls += 1
        return ToolResult(success=True, data={"calls": calls})

    registry = ToolRegistry()
    registry.register(
        ToolDefinition(
            name="read_test",
            version="v1",
            risk="read_only",
            timeout_seconds=1.0,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            handler=handler,
        )
    )
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )

    first, first_key = await registry.execute(
        "read_test:v1",
        context=context,
        step_key="step-1",
        tool_input={"query": "same"},
    )
    second, second_key = await registry.execute(
        "read_test:v1",
        context=context,
        step_key="step-1",
        tool_input={"query": "same"},
    )

    assert calls == 1
    assert first_key == second_key
    assert first.data == second.data == {"calls": 1}


def test_verification_contract_rejects_incomplete_action_payloads():
    with pytest.raises(ValidationError):
        VerificationResult(action=VerificationAction.RETRIEVE_MORE)
    with pytest.raises(ValidationError):
        VerificationResult(action=VerificationAction.REVISE)

    valid = VerificationResult(
        action=VerificationAction.ACCEPT,
        claims=[
            ClaimVerification(
                claim_id="c1",
                status=VerificationStatus.SUPPORTED,
                confidence=0.9,
                evidence_ids=[uuid4()],
            )
        ],
        confidence=0.9,
    )
    assert valid.claims[0].status == VerificationStatus.SUPPORTED


def test_release_gate_rejects_an_uncited_or_unverified_second_claim():
    evidence = [
        Evidence(
            excerpt="Alpha is supported.",
            locator=EvidenceLocator(page_start=1),
            retrieval_score=0.9,
            content_hash="a" * 64,
            access_scope="workspace:test",
            tool_name="test",
            tool_version="v1",
        )
    ]
    verification = VerificationResult(
        action=VerificationAction.ACCEPT,
        claims=[
            ClaimVerification(
                claim_id="c1",
                claim_text="Alpha is supported",
                status=VerificationStatus.SUPPORTED,
                confidence=0.99,
                evidence_ids=[evidence[0].id],
            )
        ],
        confidence=0.99,
    )
    execution = AgenticWorkflowExecution(
        None,
        context=ExecutionContext(
            user_id=uuid4(),
            workspace_id=uuid4(),
            chat_mode="hybrid",
        ),
        question="Explain alpha and beta.",
        budget=RunBudget(),
        top_k=3,
    )

    assert not execution._citation_contract_ok(
        "Alpha is supported [1]. Beta is unsupported.",
        evidence,
    )
    assert not execution._claim_citation_contract_ok(
        "Alpha is supported [1]. Beta is unsupported [1].",
        evidence,
        verification,
    )


def test_p2_plan_cannot_truncate_the_verification_step():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P2,
    )

    with pytest.raises(ValueError, match="requires at least 4 steps"):
        CoordinatorAgent().create_plan(
            "Create a personalized study plan.",
            context,
            3,
            needs_learning_decision=True,
        )


def _registry_with_product_tools() -> ToolRegistry:
    async def handler(_context, _tool_input):
        return ToolResult(success=True)

    registry = ToolRegistry()
    for versioned_name in (
        "search_multimodal_evidence:v2",
        "search_semantic_evidence:v2",
        "search_lexical_evidence:v2",
        "search_relational_evidence:v2",
        "search_visual_evidence:v2",
        "search_table_evidence:v2",
        "search_temporal_evidence:v2",
        "get_learner_profile:v1",
        "rank_learning_actions:v1",
        "diagnose_learning_gaps:v1",
    ):
        name, version = versioned_name.rsplit(":", 1)
        registry.register(ToolDefinition(
            name=name,
            version=version,
            risk="read_only",
            timeout_seconds=5,
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            handler=handler,
        ))
    return registry


def test_p3_supervisor_builds_valid_parallel_dag_with_mandatory_critic():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
        document_ids=[uuid4()],
    )
    plan = CoordinatorAgent().create_typed_plan(
        "Compare my weak concepts and recommend what to learn next.",
        context,
        8,
        needs_learning_decision=True,
    )
    validated = PlanValidator(
        build_product_agent_registry(), _registry_with_product_tools()
    ).validate(plan, context=context, budget=RunBudget(max_steps=8))

    assert validated.levels[0] == (
        "collect_evidence",
        "decide_learning_action",
    )
    assert validated.levels[-1] == ("verify_claims",)
    assert [task.agent for task in validated.plan.tasks] == [
        "MultimodalEvidenceAgent",
        "LearningDecisionAgent",
        "CoordinatorAgent",
        "CriticVerificationAgent",
    ]

    scheduler = DagScheduler(validated)
    first_level = scheduler.claim_ready()
    assert {task.task_type for task in first_level} == {
        "retrieve",
        "assess_learner",
    }
    for task in first_level:
        scheduler.complete(task.step_key)
    draft_level = scheduler.claim_ready()
    assert [task.task_type for task in draft_level] == ["synthesize"]
    scheduler.complete(draft_level[0].step_key)
    verify_level = scheduler.claim_ready()
    assert [task.task_type for task in verify_level] == ["verify"]
    scheduler.complete(verify_level[0].step_key)
    assert scheduler.claim_ready() == ()


def test_p3_plan_validator_rejects_cycles_and_unregistered_tools():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
        workflow_variant=WorkflowVariant.P3,
    )
    cyclic = TypedExecutionPlan(
        goal="cycle",
        workflow_version="test",
        tasks=[
            AgentStepPlan(
                step_key="a",
                sequence=1,
                agent="CoordinatorAgent",
                objective="A",
                task_type="synthesize",
                depends_on=["b"],
            ),
            AgentStepPlan(
                step_key="b",
                sequence=2,
                agent="CriticVerificationAgent",
                objective="B",
                task_type="verify",
                depends_on=["a"],
            ),
        ],
    )
    with pytest.raises(PlanValidationError, match="cycle"):
        PlanValidator(
            build_product_agent_registry(), _registry_with_product_tools()
        ).validate(cyclic, context=context, budget=RunBudget())

    missing_tool_registry = ToolRegistry()
    plan = CoordinatorAgent().create_typed_plan(
        "Explain this topic.", context, 8, needs_learning_decision=False
    )
    with pytest.raises(PlanValidationError, match="not registered"):
        PlanValidator(
            build_product_agent_registry(), missing_tool_registry
        ).validate(plan, context=context, budget=RunBudget())


def test_rag_only_agent_rejects_personal_and_attachment_evidence():
    execution = AgenticWorkflowExecution(
        None,
        context=ExecutionContext(
            user_id=uuid4(),
            workspace_id=uuid4(),
            chat_mode="rag_only",
        ),
        question="Explain this topic.",
        budget=RunBudget(),
        top_k=3,
        conversation_context="A previous answer claimed an unsupported fact.",
    )
    document_id = uuid4()
    chunk_id = uuid4()
    document = Evidence(
        source_type="document",
        document_id=document_id,
        chunk_id=chunk_id,
        excerpt="Canonical document evidence.",
        retrieval_score=0.9,
        content_hash="d" * 64,
        access_scope="workspace:test",
        tool_name="search",
        tool_version="v1",
    )
    low_cross_encoder_document = document.model_copy(
        update={"id": uuid4(), "rerank_score": 0.01}
    )
    private_signal = Evidence(
        source_type="assessment",
        excerpt="Private learner score.",
        retrieval_score=1.0,
        content_hash="a" * 64,
        access_scope="user:test",
        tool_name="profile",
        tool_version="v1",
    )
    attachment = Evidence(
        source_type="image",
        modality="image",
        excerpt="User attachment.",
        retrieval_score=1.0,
        content_hash="i" * 64,
        access_scope="user:test",
        tool_name="vision",
        tool_version="v1",
    )

    assert execution._document_evidence_only(
        [private_signal, attachment, document, low_cross_encoder_document]
    ) == [document, low_cross_encoder_document]
    assert "context only; not factual evidence" in execution._contextual_question()


@pytest.mark.asyncio
async def test_attached_image_becomes_scoped_evidence_without_persisting_raw_data(
    monkeypatch,
):
    captured = {}

    class Provider:
        async def generate_completion(self, messages, **kwargs):
            captured["messages"] = messages
            captured["kwargs"] = kwargs
            return "A chart with a visible value of 42.", "fake", "vision-model"

    monkeypatch.setattr(
        "app.services.agentic.workflow_engine.get_ai_provider_manager",
        lambda: Provider(),
    )
    execution = AgenticWorkflowExecution(
        None,
        context=ExecutionContext(
            user_id=uuid4(),
            workspace_id=uuid4(),
            chat_mode="hybrid",
        ),
        question="Verify the chart and explain it.",
        budget=RunBudget(max_tool_calls=2),
        top_k=3,
        attached_image_data="raw-base64-payload",
        attached_image_mime_type="image/png",
    )
    execution._tracker = BudgetTracker(execution.budget)

    result, tool_input = await execution._analyze_attached_image()

    assert result.success and result.evidence[0].source_type == "image"
    assert result.evidence[0].access_scope.startswith("user:")
    assert "raw-base64-payload" not in str(tool_input)
    assert "raw-base64-payload" not in str(result.evidence[0].provenance)
    assert captured["kwargs"]["user_id"] == str(execution.context.user_id)
    assert execution._tracker.usage.tool_calls == 1
    assert execution._tracker.usage.cost_usd > 0
