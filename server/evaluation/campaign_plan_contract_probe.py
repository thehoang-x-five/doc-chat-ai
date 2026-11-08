"""Actual bounded Coordinator/DAG contracts, without provider calls or writes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from uuid import uuid4

from pydantic import ValidationError

from app.services.agentic.agent_registry import build_product_agent_registry
from app.services.agentic.contracts import ExecutionContext, RunBudget, ToolResult, WorkflowVariant
from app.services.agentic.plan_validator import DagScheduler, PlanValidationError, PlanValidator
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from app.services.agents.coordinator_agent import CoordinatorAgent
from evaluation.runner import _source_fingerprint


def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    checks, handler_calls = [], []
    agents = build_product_agent_registry()
    registry = ToolRegistry()

    async def labelled_handler(context, data):
        handler_calls.append(True)
        return ToolResult(success=True, data={})

    for name in sorted({tool for agent in agents.list() for tool in agent.allowed_tools} - {"analyze_attached_image:v1"}):
        short, version = name.rsplit(":", 1)
        registry.register(ToolDefinition(name=short, version=version, risk="read_only", timeout_seconds=1,
            input_schema={"type": "object"}, output_schema={"type": "object"}, handler=labelled_handler))
    validator = PlanValidator(agents, registry)
    ctx = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), chat_mode="hybrid", workflow_variant=WorkflowVariant.P3)
    coordinator = CoordinatorAgent()
    plan = coordinator.create_typed_plan("Compare Alfa sources and recommend my next study action", ctx, 8,
                                         needs_learning_decision=True)

    def check(name, okay, cases):
        checks.append({"name": name, "passed": bool(okay), "case_ids": cases})
        print(name, bool(okay), flush=True)

    def reject(name, candidate, *, context=ctx, budget=None):
        rejected = False
        try:
            validator.validate(candidate, context=context, budget=budget or RunBudget())
        except (PlanValidationError, ValidationError, KeyError):
            rejected = True
        check(name, rejected and not handler_calls, ["AGENT-02"])

    def changed(index, **updates):
        tasks = [task.model_copy(deep=True) for task in plan.tasks]
        tasks[index] = tasks[index].model_copy(update=updates)
        return plan.model_copy(update={"tasks": tasks})

    reject("reject_empty_plan", plan.model_copy(update={"tasks": []}))
    reject("reject_oversized_plan", plan, budget=RunBudget(max_steps=3))
    reject("reject_duplicate_step_key", changed(1, step_key=plan.tasks[0].step_key))
    reject("reject_duplicate_sequence", changed(1, sequence=plan.tasks[0].sequence))
    reject("reject_nonpositive_sequence", changed(1, sequence=0))
    reject("reject_unknown_agent", changed(0, agent="source-injected-agent"))
    reject("reject_unsupported_capability", changed(0, task_type="delete_workspace"))
    reject("reject_risk_escalation", changed(0, risk="destructive"))
    reject("reject_nonparallel_safe_agent", changed(2, parallel_group="acquisition"))
    reject("reject_agent_timeout_escalation", changed(0, timeout_seconds=600))
    reject("reject_unknown_dependency", changed(2, depends_on=["missing"]))
    reject("reject_self_dependency", changed(0, depends_on=[plan.tasks[0].step_key]))
    reject("reject_cycle", changed(0, depends_on=["verify_claims"]))
    reject("reject_unknown_tool", changed(0, requested_tools=["delete_everything:v1"]))
    reject("reject_parallel_width_over_limit", plan.model_copy(update={"max_parallel_tasks": 1}))

    valid = validator.validate(plan, context=ctx, budget=RunBudget())
    scheduler = DagScheduler(valid)
    acquired = scheduler.claim_ready()
    keys = {t.step_key for t in acquired}
    check("only_independent_acquisition_tasks_are_ready", keys == {"collect_evidence", "decide_learning_action"}
          and len(acquired) <= plan.max_parallel_tasks, ["AGENT-03"])
    duplicate_rejected = False
    try:
        duplicate_rejected = scheduler.claim_ready() == ()
    except PlanValidationError:
        duplicate_rejected = True
    check("duplicate_ready_poll_does_not_reclaim_running_tasks", duplicate_rejected, ["AGENT-03"])
    scheduler.complete("collect_evidence")
    draft_blocked = False
    try:
        draft_blocked = scheduler.claim_ready() == ()
    except PlanValidationError:
        draft_blocked = True
    check("draft_waits_for_both_dependencies", draft_blocked, ["AGENT-03"])
    scheduler.complete("decide_learning_action")
    draft = scheduler.claim_ready()
    check("draft_is_the_only_next_task", [t.step_key for t in draft] == ["draft_answer"], ["AGENT-03"])
    scheduler.complete("draft_answer")
    verify = scheduler.claim_ready()
    check("critic_runs_only_after_draft", [t.step_key for t in verify] == ["verify_claims"], ["AGENT-03"])
    scheduler.complete("verify_claims")
    check("terminal_scheduler_has_no_repeated_steps", scheduler.claim_ready() == () and
          scheduler.completed == frozenset(t.step_key for t in plan.tasks), ["AGENT-03"])
    duplicate_completion = False
    try:
        scheduler.complete("verify_claims")
    except PlanValidationError:
        duplicate_completion = True
    check("reject_duplicate_completion_event", duplicate_completion, ["AGENT-03"])
    check("validation_never_invokes_tools", not handler_calls, ["AGENT-02"])
    result = {"checks": checks, "passed": all(c["passed"] for c in checks),
              "source_before": before, "source_after": _source_fingerprint(),
              "plan": plan.model_dump(mode="json"),
              "scope": "Actual Coordinator/PlanValidator/DagScheduler functions. Tool handlers are labelled nonexecuted doubles. No live Agent, worker crash/recovery, independent utility or scientific benchmark claim."}
    (out / "probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result["passed"] and before == result["source_after"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if run(parser.parse_args().output_dir) else 1)
