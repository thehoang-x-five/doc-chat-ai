from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.contracts import (
    ClaimVerification,
    ExecutionContext,
    ExecutionMode,
    RunBudget,
    VerificationAction,
    VerificationResult,
    VerificationStatus,
    ToolResult,
)
from app.services.agentic.request_router import ComplexityRouter
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry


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
