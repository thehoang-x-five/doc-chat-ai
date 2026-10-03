"""Fail-closed validation and deterministic scheduling for typed Agent DAGs."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.agentic.agent_registry import AgentCapabilityRegistry
from app.services.agentic.contracts import ExecutionContext, RunBudget, TypedExecutionPlan
from app.services.agentic.tool_registry import ToolRegistry


class PlanValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ValidatedPlan:
    plan: TypedExecutionPlan
    levels: tuple[tuple[str, ...], ...]


class DagScheduler:
    """Dependency-driven cursor for a validated typed plan."""

    def __init__(self, validated: ValidatedPlan) -> None:
        self._by_key = {task.step_key: task for task in validated.plan.tasks}
        self._levels = validated.levels
        self._pending = set(self._by_key)
        self._running: set[str] = set()
        self._completed: set[str] = set()

    def claim_ready(self) -> tuple:
        for level in self._levels:
            ready = tuple(
                self._by_key[key]
                for key in level
                if key in self._pending
                and set(self._by_key[key].depends_on).issubset(self._completed)
            )
            if ready:
                for task in ready:
                    self._pending.remove(task.step_key)
                    self._running.add(task.step_key)
                return ready
        if self._pending:
            raise PlanValidationError(
                "DAG scheduler has pending tasks without satisfied dependencies"
            )
        return ()

    def complete(self, step_key: str) -> None:
        if step_key not in self._running:
            raise PlanValidationError(f"Task was not claimed by scheduler: {step_key}")
        self._running.remove(step_key)
        self._completed.add(step_key)

    @property
    def completed(self) -> frozenset[str]:
        return frozenset(self._completed)


class PlanValidator:
    def __init__(
        self,
        agents: AgentCapabilityRegistry,
        tools: ToolRegistry,
    ) -> None:
        self.agents = agents
        self.tools = tools

    def validate(
        self,
        plan: TypedExecutionPlan,
        *,
        context: ExecutionContext,
        budget: RunBudget,
    ) -> ValidatedPlan:
        if not plan.tasks:
            raise PlanValidationError("Plan must contain at least one task")
        if len(plan.tasks) > budget.max_steps:
            raise PlanValidationError("Plan exceeds max_steps")

        by_key = {task.step_key: task for task in plan.tasks}
        if len(by_key) != len(plan.tasks):
            raise PlanValidationError("Task keys must be unique")
        sequences = [task.sequence for task in plan.tasks]
        if len(set(sequences)) != len(sequences) or min(sequences) < 1:
            raise PlanValidationError("Task sequences must be unique positive integers")

        normalized_tasks = []
        for task in plan.tasks:
            capability = self.agents.get(task.agent)
            if task.task_type not in capability.supported_tasks:
                raise PlanValidationError(
                    f"{task.agent} does not support task type {task.task_type}"
                )
            if task.risk != capability.risk and task.risk != "read_only":
                raise PlanValidationError(f"Task risk exceeds {task.agent} capability")
            if task.parallel_group and not capability.parallel_safe:
                raise PlanValidationError(f"{task.agent} is not parallel-safe")
            if task.timeout_seconds and task.timeout_seconds > capability.timeout_seconds:
                raise PlanValidationError(f"Task timeout exceeds {task.agent} limit")
            for dependency in task.depends_on:
                if dependency not in by_key:
                    raise PlanValidationError(f"Unknown dependency: {dependency}")
                if dependency == task.step_key:
                    raise PlanValidationError("Task cannot depend on itself")
            resolved_tools = []
            for tool_name in task.requested_tools:
                if tool_name not in capability.allowed_tools:
                    raise PlanValidationError(
                        f"Tool {tool_name} is not allowed for {task.agent}"
                    )
                resolved_tool = tool_name
                if not self.tools.has_tool(tool_name) and tool_name != "analyze_attached_image:v1":
                    compatibility_tool = "search_multimodal_evidence:v2"
                    if (
                        task.agent == "MultimodalEvidenceAgent"
                        and compatibility_tool in capability.allowed_tools
                        and self.tools.has_tool(compatibility_tool)
                    ):
                        resolved_tool = compatibility_tool
                    else:
                        raise PlanValidationError(f"Tool is not registered: {tool_name}")
                if resolved_tool not in resolved_tools:
                    resolved_tools.append(resolved_tool)
            if context.chat_mode == "llm_only" and task.requested_tools:
                raise PlanValidationError("LLM-only mode cannot execute Agent tools")
            if task.risk in {"write", "destructive"} and context.approval_mode != "manual":
                raise PlanValidationError("Write tasks require manual approval")
            normalized_tasks.append(
                task.model_copy(update={"requested_tools": resolved_tools})
            )

        normalized_plan = plan.model_copy(update={"tasks": normalized_tasks})
        normalized_by_key = {
            task.step_key: task for task in normalized_plan.tasks
        }
        levels = self._topological_levels(normalized_by_key)
        if any(len(level) > plan.max_parallel_tasks for level in levels):
            raise PlanValidationError("Plan parallel width exceeds max_parallel_tasks")
        return ValidatedPlan(plan=normalized_plan, levels=levels)

    @staticmethod
    def _topological_levels(by_key) -> tuple[tuple[str, ...], ...]:
        remaining = set(by_key)
        completed: set[str] = set()
        levels: list[tuple[str, ...]] = []
        while remaining:
            ready = sorted(
                (
                    key for key in remaining
                    if set(by_key[key].depends_on).issubset(completed)
                ),
                key=lambda key: (by_key[key].sequence, key),
            )
            if not ready:
                raise PlanValidationError("Task DAG contains a cycle")
            levels.append(tuple(ready))
            completed.update(ready)
            remaining.difference_update(ready)
        return tuple(levels)
