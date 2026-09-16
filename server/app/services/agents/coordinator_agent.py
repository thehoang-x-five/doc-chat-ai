"""Bounded structured planning for P0/P1/P2 runs."""

from __future__ import annotations

from app.services.agentic.contracts import AgentStepPlan, ExecutionContext, WorkflowVariant


class CoordinatorAgent:
    version = "coordinator:v2"

    def create_plan(
        self,
        goal: str,
        context: ExecutionContext,
        max_steps: int,
        *,
        needs_learning_decision: bool = False,
    ) -> list[AgentStepPlan]:
        del goal
        steps = [
            AgentStepPlan(
                step_key="collect_evidence",
                sequence=1,
                agent="MultimodalEvidenceAgent",
                objective="Collect scoped evidence with source locators.",
            ),
        ]
        dependencies = ["collect_evidence"]
        if context.workflow_variant == WorkflowVariant.P2 and needs_learning_decision:
            steps.append(
                AgentStepPlan(
                    step_key="decide_learning_action",
                    sequence=len(steps) + 1,
                    agent="LearningDecisionAgent",
                    objective="Rank learning actions from scoped learner observations and goals.",
                    depends_on=["collect_evidence"],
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
            )
        )
        if context.workflow_variant in {WorkflowVariant.P1, WorkflowVariant.P2}:
            steps.append(
                AgentStepPlan(
                    step_key="verify_claims",
                    sequence=len(steps) + 1,
                    agent="CriticVerificationAgent",
                    objective="Verify each factual claim and any learning decision before release.",
                    depends_on=["draft_answer"],
                )
            )
        return steps[:max_steps]

    def replan_for_retrieval(self, next_sequence: int) -> list[AgentStepPlan]:
        return [
            AgentStepPlan(
                step_key=f"retrieve_more_{next_sequence}",
                sequence=next_sequence,
                agent="MultimodalEvidenceAgent",
                objective="Retrieve evidence for claims marked insufficient or unverifiable.",
            ),
            AgentStepPlan(
                step_key=f"revise_answer_{next_sequence + 1}",
                sequence=next_sequence + 1,
                agent="CoordinatorAgent",
                objective="Revise the answer against the expanded evidence bundle.",
            ),
            AgentStepPlan(
                step_key=f"verify_claims_{next_sequence + 2}",
                sequence=next_sequence + 2,
                agent="CriticVerificationAgent",
                objective="Re-verify all final claims after retrieval.",
            ),
        ]

    def replan_for_revision(self, next_sequence: int) -> list[AgentStepPlan]:
        return [
            AgentStepPlan(
                step_key=f"apply_critic_revision_{next_sequence}",
                sequence=next_sequence,
                agent="CoordinatorAgent",
                objective="Apply the Critic's evidence-bounded revision without adding new claims.",
            ),
            AgentStepPlan(
                step_key=f"verify_revision_{next_sequence + 1}",
                sequence=next_sequence + 1,
                agent="CriticVerificationAgent",
                objective="Verify every claim in the revised answer before release.",
            ),
        ]
