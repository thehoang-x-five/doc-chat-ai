"""Bounded structured planning for P0/P1/P2 runs."""

from __future__ import annotations

import re

from app.services.agents.evidence_agent import MultimodalEvidenceAgent
from app.services.agentic.contracts import (
    AgentStepPlan,
    ExecutionContext,
    P3_WORKFLOW_VERSION,
    TypedExecutionPlan,
    WorkflowVariant,
)


class CoordinatorAgent:
    version = "coordinator:v4"

    @staticmethod
    def _goal_strategy(goal: str) -> tuple[str, str]:
        normalized = (goal or "").casefold()
        if re.search(r"\b(compare|relationship|relation|contrast)\b", normalized) or any(
            term in normalized for term in ("so sánh", "quan hệ", "đối chiếu")
        ):
            return "relational", "Collect relational evidence across the selected sources."
        if re.search(r"\b(exact|quote|number|formula|definition)\b", normalized) or any(
            term in normalized for term in ("chính xác", "trích dẫn", "công thức", "định nghĩa")
        ):
            return "lexical", "Collect exact passages and values from the selected sources."
        return "semantic", "Collect semantically relevant evidence with source locators."

    def create_plan(
        self,
        goal: str,
        context: ExecutionContext,
        max_steps: int,
        *,
        needs_learning_decision: bool = False,
    ) -> list[AgentStepPlan]:
        strategy, evidence_objective = self._goal_strategy(goal)
        selected_tool, _channels, selection_reason = MultimodalEvidenceAgent._select_tool(goal)
        strategy = {
            "visual_goal": "visual",
            "table_goal": "table",
            "temporal_goal": "temporal",
            "cross_modal_visual_table_goal": "multimodal",
            "relational_or_comparative_goal": "relational",
            "exact_or_lexical_goal": "lexical",
            "implicit_multimodal_discovery": "multimodal",
        }.get(selection_reason, strategy)
        evidence_objective = (
            "Collect evidence through the modality-aware retrieval route "
            "with source locators."
        )
        steps = [
            AgentStepPlan(
                step_key="collect_evidence",
                sequence=1,
                agent="MultimodalEvidenceAgent",
                objective=f"{evidence_objective} Strategy: {strategy}.",
                task_type="retrieve",
                requested_tools=(
                    [] if context.evidence_scope == "learner_only" else [selected_tool]
                ),
                parallel_group=(
                    "acquisition"
                    if context.workflow_variant == WorkflowVariant.P3
                    and needs_learning_decision
                    else None
                ),
            ),
        ]
        dependencies = ["collect_evidence"]
        if context.workflow_variant in {WorkflowVariant.P2, WorkflowVariant.P3} and needs_learning_decision:
            steps.append(
                AgentStepPlan(
                    step_key="decide_learning_action",
                    sequence=len(steps) + 1,
                    agent="LearningDecisionAgent",
                    objective="Rank learning actions from scoped learner observations and goals.",
                    depends_on=(
                        []
                        if context.workflow_variant == WorkflowVariant.P3
                        else ["collect_evidence"]
                    ),
                    task_type="assess_learner",
                    requested_tools=[
                        "get_learner_profile:v1",
                        "rank_learning_actions:v1",
                        "diagnose_learning_gaps:v1",
                    ],
                    parallel_group=(
                        "acquisition"
                        if context.workflow_variant == WorkflowVariant.P3
                        else None
                    ),
                )
            )
            dependencies.append("decide_learning_action")
        steps.append(
            AgentStepPlan(
                step_key="draft_answer",
                sequence=len(steps) + 1,
                agent="CoordinatorAgent",
                objective="Draft an answer using evidence and any verified learner decision.",
                depends_on=dependencies,
                task_type="synthesize",
            )
        )
        if context.workflow_variant in {
            WorkflowVariant.P1,
            WorkflowVariant.P2,
            WorkflowVariant.P3,
        }:
            steps.append(
                AgentStepPlan(
                    step_key="verify_claims",
                    sequence=len(steps) + 1,
                    agent="CriticVerificationAgent",
                    objective="Verify each factual claim and any learning decision before release.",
                    depends_on=["draft_answer"],
                    task_type="verify",
                )
            )
        if max_steps < len(steps):
            raise ValueError(
                f"Workflow {context.workflow_variant.value} requires at least {len(steps)} steps"
            )
        return steps

    def create_typed_plan(
        self,
        goal: str,
        context: ExecutionContext,
        max_steps: int,
        *,
        needs_learning_decision: bool = False,
    ) -> TypedExecutionPlan:
        tasks = self.create_plan(
            goal,
            context,
            max_steps,
            needs_learning_decision=needs_learning_decision,
        )
        return TypedExecutionPlan(
            goal=goal,
            workflow_version=P3_WORKFLOW_VERSION,
            tasks=tasks,
            max_parallel_tasks=2,
        )

    def replan_for_retrieval(self, next_sequence: int) -> list[AgentStepPlan]:
        return [
            AgentStepPlan(
                step_key=f"retrieve_more_{next_sequence}",
                sequence=next_sequence,
                agent="MultimodalEvidenceAgent",
                objective="Retrieve evidence for claims marked insufficient or unverifiable.",
                task_type="retrieve_more",
                requested_tools=["search_multimodal_evidence:v2"],
            ),
            AgentStepPlan(
                step_key=f"revise_answer_{next_sequence + 1}",
                sequence=next_sequence + 1,
                agent="CoordinatorAgent",
                objective="Revise the answer against the expanded evidence bundle.",
                task_type="revise",
            ),
            AgentStepPlan(
                step_key=f"verify_claims_{next_sequence + 2}",
                sequence=next_sequence + 2,
                agent="CriticVerificationAgent",
                objective="Re-verify all final claims after retrieval.",
                task_type="verify",
            ),
        ]

    def replan_for_revision(self, next_sequence: int) -> list[AgentStepPlan]:
        return [
            AgentStepPlan(
                step_key=f"apply_critic_revision_{next_sequence}",
                sequence=next_sequence,
                agent="CoordinatorAgent",
                objective="Apply the Critic's evidence-bounded revision without adding new claims.",
                task_type="revise",
            ),
            AgentStepPlan(
                step_key=f"verify_revision_{next_sequence + 1}",
                sequence=next_sequence + 1,
                agent="CriticVerificationAgent",
                objective="Verify every claim in the revised answer before release.",
                task_type="verify",
            ),
        ]
