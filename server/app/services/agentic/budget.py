"""Runtime budget accounting for bounded P0/P1 execution."""

from __future__ import annotations

import time
from dataclasses import dataclass

from app.services.agentic.contracts import RunBudget
from app.core.config import settings


def estimate_generation_cost(input_tokens: int, output_tokens: int) -> float:
    """Return a configurable conservative cost estimate without model hardcoding."""
    return (
        max(0, input_tokens) / 1000 * settings.AGENTIC_INPUT_COST_PER_1K_USD
        + max(0, output_tokens) / 1000 * settings.AGENTIC_OUTPUT_COST_PER_1K_USD
    )


class BudgetExceeded(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass
class BudgetUsage:
    steps: int = 0
    replans: int = 0
    tool_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    provider_usage_calls: int = 0
    estimated_usage_calls: int = 0


class BudgetTracker:
    def __init__(self, budget: RunBudget):
        self.budget = budget
        self.usage = BudgetUsage()
        self.started = time.monotonic()
        self.input_capacity_reserver = None

    def check_deadline(self) -> None:
        if time.monotonic() - self.started > self.budget.timeout_seconds:
            raise BudgetExceeded("AGENT_TIMEOUT")

    def remaining_seconds(self, cap_seconds: float | None = None) -> float:
        remaining = self.budget.timeout_seconds - (time.monotonic() - self.started)
        if remaining <= 0:
            raise BudgetExceeded("AGENT_TIMEOUT")
        if cap_seconds is not None:
            remaining = min(remaining, max(0.0, cap_seconds))
        if remaining <= 0:
            raise BudgetExceeded("AGENT_TIMEOUT")
        return remaining

    def consume_step(self) -> None:
        self.check_deadline()
        if self.usage.steps >= self.budget.max_steps:
            raise BudgetExceeded("MAX_AGENT_STEPS")
        self.usage.steps += 1

    def consume_replan(self) -> None:
        self.check_deadline()
        if self.usage.replans >= self.budget.max_replans:
            raise BudgetExceeded("MAX_REPLANS")
        self.usage.replans += 1

    def consume_tool_call(self) -> None:
        self.check_deadline()
        if self.usage.tool_calls >= self.budget.max_tool_calls:
            raise BudgetExceeded("MAX_TOOL_CALLS")
        self.usage.tool_calls += 1

    def consume_tokens(self, input_tokens: int = 0, output_tokens: int = 0) -> None:
        input_increment = max(0, input_tokens)
        projected_input = self.usage.input_tokens + input_increment
        if projected_input > self.budget.max_input_tokens and self.input_capacity_reserver:
            self.input_capacity_reserver(projected_input)
        if projected_input > self.budget.max_input_tokens:
            # Input size is known before the provider call. Rejecting it must not
            # report tokens that were never sent as consumed runtime usage.
            raise BudgetExceeded("MAX_INPUT_TOKENS")

        self.usage.input_tokens = projected_input
        self.usage.output_tokens += max(0, output_tokens)
        if self.usage.output_tokens > self.budget.max_output_tokens:
            raise BudgetExceeded("MAX_OUTPUT_TOKENS")

    def reconcile_generation_tokens(
        self,
        *,
        reserved_input_tokens: int,
        actual_input_tokens: int,
        output_tokens: int,
        source: str,
    ) -> None:
        """Replace a pre-call input reservation with observed generation usage."""
        base_input = max(0, self.usage.input_tokens - max(0, reserved_input_tokens))
        projected_input = base_input + max(0, actual_input_tokens)
        projected_output = self.usage.output_tokens + max(0, output_tokens)
        # The provider call already happened, so retain observed usage even when
        # it violated the requested budget. This differs from a preflight reject.
        self.usage.input_tokens = projected_input
        self.usage.output_tokens = projected_output
        if source == "provider":
            self.usage.provider_usage_calls += 1
        else:
            self.usage.estimated_usage_calls += 1
        if projected_input > self.budget.max_input_tokens and self.input_capacity_reserver:
            self.input_capacity_reserver(projected_input)
        if projected_input > self.budget.max_input_tokens:
            raise BudgetExceeded("MAX_INPUT_TOKENS")
        if projected_output > self.budget.max_output_tokens:
            raise BudgetExceeded("MAX_OUTPUT_TOKENS")

    def remaining_output_tokens(self, cap_tokens: int | None = None) -> int:
        remaining = self.budget.max_output_tokens - self.usage.output_tokens
        if remaining <= 0:
            raise BudgetExceeded("MAX_OUTPUT_TOKENS")
        if cap_tokens is not None:
            remaining = min(remaining, max(0, cap_tokens))
        if remaining <= 0:
            raise BudgetExceeded("MAX_OUTPUT_TOKENS")
        return remaining

    def consume_cost(self, cost_usd: float) -> None:
        self.usage.cost_usd += max(0.0, cost_usd)
        if self.usage.cost_usd > self.budget.max_cost_usd:
            raise BudgetExceeded("MAX_COST")

    def ensure_cost_capacity(self, projected_cost_usd: float) -> None:
        if self.usage.cost_usd + max(0.0, projected_cost_usd) > self.budget.max_cost_usd:
            raise BudgetExceeded("MAX_COST")
