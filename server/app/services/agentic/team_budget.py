"""Disjoint, request-local budget leases for concurrently executing teammates."""
from dataclasses import asdict

from app.services.agentic.budget import BudgetExceeded, BudgetTracker, estimate_generation_cost


class TeamCapacityError(RuntimeError):
    pass


LEASE_DIMENSIONS = ("steps", "tool_calls", "input_tokens", "output_tokens", "cost_usd")
MAX_TEAM_WORKERS = 7  # Eight-member group minus its coordinating lead.


def reserve_team_budget(tracker, count, *, input_reserve, output_reserve=1500, step_reserve=2,
                        minimum_worker_input=1500, worker_input_cap=None, minimum_worker_steps=1,
                        minimum_worker_output=128):
    """Reserve every dimension before dispatch; workers never borrow in-flight capacity."""
    tracker.check_deadline()
    budget, usage = tracker.budget, tracker.usage
    available = {
        "steps": budget.max_steps - usage.steps - step_reserve,
        "tool_calls": budget.max_tool_calls - usage.tool_calls - count,
        "input_tokens": budget.max_input_tokens - usage.input_tokens - input_reserve,
        "output_tokens": budget.max_output_tokens - usage.output_tokens - output_reserve,
        "cost_usd": budget.max_cost_usd - usage.cost_usd - estimate_generation_cost(input_reserve, output_reserve),
    }
    if (not 1 <= count <= MAX_TEAM_WORKERS
            or available["steps"] < max(1, minimum_worker_steps) * count or available["tool_calls"] < 0
            or available["input_tokens"] < max(1500, minimum_worker_input) * count
            or available["output_tokens"] < max(128, minimum_worker_output) * count
            or available["cost_usd"] <= 0):
        raise TeamCapacityError("AGENT_TEAM_CAPACITY_RESERVED")
    limits = {key: value / count if key == "cost_usd" else value // count for key, value in available.items()}
    if worker_input_cap is not None:
        limits["input_tokens"] = min(limits["input_tokens"], max(minimum_worker_input, worker_input_cap))
        limits["cost_usd"] = min(limits["cost_usd"],
            estimate_generation_cost(limits["input_tokens"], limits["output_tokens"]))
    leases = []
    # No await between checking capacity and all reservations: one atomic event-loop operation.
    for _ in range(count):
        child_budget = budget.model_copy(update={"max_" + key: value for key, value in limits.items()})
        child_budget.timeout_seconds = budget.timeout_seconds
        child = BudgetTracker(child_budget)
        child.started = tracker.started
        leases.append(child)
        for key, value in limits.items():
            setattr(usage, key, getattr(usage, key) + value)
    usage.tool_calls += count
    return leases


def settle_team_budget(tracker, leases):
    """Replace each reservation once with actual usage, retaining failed-call accounting."""
    for lease in leases:
        for key, value in asdict(lease.usage).items():
            reserved = getattr(lease.budget, "max_" + key) if key in LEASE_DIMENSIONS else 0
            setattr(tracker.usage, key, getattr(tracker.usage, key) - reserved + value)
    for key in LEASE_DIMENSIONS:
        if getattr(tracker.usage, key) > getattr(tracker.budget, "max_" + key):
            raise BudgetExceeded({"steps": "MAX_AGENT_STEPS", "tool_calls": "MAX_TOOL_CALLS",
                "input_tokens": "MAX_INPUT_TOKENS", "output_tokens": "MAX_OUTPUT_TOKENS", "cost_usd": "MAX_COST"}[key])
