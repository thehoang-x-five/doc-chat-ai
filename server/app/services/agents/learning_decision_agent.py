"""Goal-directed agent that selects learner tools and returns a typed decision."""

from __future__ import annotations

import hashlib

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import (
    ExecutionContext,
    Evidence,
    EvidenceLocator,
    LearnerProfile,
    LearningDecision,
    ToolResult,
)
from app.services.agentic.tool_registry import ToolRegistry


class LearningDecisionAgent:
    version = "learning-decision-agent:v1"
    profile_tool = "get_learner_profile:v1"
    ranking_tool = "rank_learning_actions:v1"

    def __init__(self, registry: ToolRegistry, budget: BudgetTracker):
        self.registry = registry
        self.budget = budget

    async def decide(
        self,
        *,
        context: ExecutionContext,
        step_key: str,
        goal: str,
    ) -> tuple[
        LearningDecision,
        LearnerProfile,
        list[tuple[str, ToolResult, str, dict]],
        list[Evidence],
    ]:
        calls: list[tuple[str, ToolResult, str, dict]] = []

        self.budget.consume_tool_call()
        profile_input: dict = {}
        profile_result, profile_key = await self.registry.execute(
            self.profile_tool,
            context=context,
            step_key=f"{step_key}:profile",
            tool_input=profile_input,
            timeout_seconds=self.budget.remaining_seconds(),
        )
        calls.append((self.profile_tool, profile_result, profile_key, profile_input))
        if not profile_result.success:
            raise RuntimeError(profile_result.error_code or "LEARNER_PROFILE_FAILED")
        profile = LearnerProfile.model_validate(profile_result.data)

        self.budget.consume_tool_call()
        ranking_input = {"profile": profile.model_dump(mode="json"), "goal": goal}
        ranking_result, ranking_key = await self.registry.execute(
            self.ranking_tool,
            context=context,
            step_key=f"{step_key}:rank",
            tool_input=ranking_input,
            timeout_seconds=self.budget.remaining_seconds(),
        )
        calls.append((self.ranking_tool, ranking_result, ranking_key, {"goal": goal}))
        if not ranking_result.success:
            raise RuntimeError(ranking_result.error_code or "LEARNING_RANKING_FAILED")
        decision = LearningDecision.model_validate(ranking_result.data)
        return decision, profile, calls, self._profile_evidence(profile, context)

    @staticmethod
    def _profile_evidence(profile: LearnerProfile, context: ExecutionContext) -> list[Evidence]:
        evidence: list[Evidence] = []
        if not profile.concepts:
            excerpt = "No scored learner observations are available in this workspace."
            return [
                Evidence(
                    source_type="assessment",
                    modality="text",
                    title="Learner profile coverage",
                    excerpt=excerpt,
                    locator=EvidenceLocator(),
                    retrieval_score=1.0,
                    provenance=[{"source_type": "learner_profile", "observation_count": 0}],
                    content_hash=hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
                    access_scope=f"workspace:{context.workspace_id}:user:{context.user_id}",
                    tool_name="get_learner_profile",
                    tool_version="v1",
                )
            ]
        for concept in profile.concepts[:5]:
            excerpt = (
                f"Learner assessment for {concept.title}: mastery={concept.mastery:.4f}, "
                f"confidence={concept.confidence:.4f}, observations={concept.attempts}."
            )
            evidence.append(
                Evidence(
                    source_type="assessment",
                    modality="text",
                    artifact_id=concept.source_ids[0] if concept.source_ids else None,
                    title=f"Learning progress: {concept.title}",
                    excerpt=excerpt,
                    locator=EvidenceLocator(),
                    retrieval_score=max(0.0, min(1.0, concept.confidence)),
                    provenance=[
                        {
                            "source_type": "learner_profile",
                            "concept_key": concept.concept_key,
                            "source_ids": [str(item) for item in concept.source_ids],
                        }
                    ],
                    content_hash=hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
                    access_scope=f"workspace:{context.workspace_id}:user:{context.user_id}",
                    tool_name="get_learner_profile",
                    tool_version="v1",
                )
            )
        return evidence
