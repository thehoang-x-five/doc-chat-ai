"""Runtime budget accounting for bounded P0/P1 execution."""

from __future__ import annotations

import time
from dataclasses import dataclass

from app.services.agentic.contracts import RunBudget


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


class BudgetTracker:
    def __init__(self, budget: RunBudget):
        self.budget = budget
        self.usage = BudgetUsage()
        self.started = time.monotonic()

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
        self.usage.steps += 1
        if self.usage.steps > self.budget.max_steps:
            raise BudgetExceeded("MAX_AGENT_STEPS")

    def consume_replan(self) -> None:
        self.check_deadline()
        self.usage.replans += 1
        if self.usage.replans > self.budget.max_replans:
            raise BudgetExceeded("MAX_REPLANS")

    def consume_tool_call(self) -> None:
        self.check_deadline()
        self.usage.tool_calls += 1
        if self.usage.tool_calls > self.budget.max_tool_calls:
            raise BudgetExceeded("MAX_TOOL_CALLS")

    def consume_tokens(self, input_tokens: int = 0, output_tokens: int = 0) -> None:
        self.usage.input_tokens += max(0, input_tokens)
        self.usage.output_tokens += max(0, output_tokens)
        if self.usage.input_tokens > self.budget.max_input_tokens:
            raise BudgetExceeded("MAX_INPUT_TOKENS")
        if self.usage.output_tokens > self.budget.max_output_tokens:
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
