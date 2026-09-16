"""Deterministic and versioned ranking for personalized learning actions."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from app.services.agentic.contracts import (
    LearnerConceptState,
    LearnerProfile,
    LearningActionCandidate,
    LearningActionType,
    LearningDecision,
)


class LearningDecisionEngine:
    version = "learning-decision-ranker:v1"

    _PLAN_REQUEST = re.compile(
        r"\b(plan|schedule|roadmap|study next|learn next|ke hoach|lich hoc|nen hoc|hoc tiep)\b",
        re.IGNORECASE,
    )

    @staticmethod
    def _minutes(profile: LearnerProfile, default: int = 25) -> int:
        values = [goal.available_minutes_per_day for goal in profile.goals if goal.available_minutes_per_day]
        return max(10, min(180, values[0] if values else default))

    @staticmethod
    def _difficulty(concept: LearnerConceptState) -> str:
        if concept.mastery < 0.45:
            return "foundation"
        if concept.mastery < 0.8:
            return "standard"
        return "advanced"

    def rank(self, profile: LearnerProfile, *, goal: str) -> LearningDecision:
        minutes = self._minutes(profile)
        normalized_goal = " ".join(goal.lower().split())
        wants_plan = bool(self._PLAN_REQUEST.search(normalized_goal))

        if not profile.concepts:
            candidate = LearningActionCandidate(
                action_type=LearningActionType.DIAGNOSTIC_QUIZ,
                title="Complete a short diagnostic quiz",
                priority_score=0.9,
                expected_benefit=0.65,
                estimated_minutes=min(20, minutes),
                difficulty="foundation",
                rationale_summary="No reliable assessment history is available yet.",
            )
            return LearningDecision(
                primary_action=candidate,
                alternatives=[],
                confidence=0.45,
                rationale_summary="A diagnostic is safer than inferring weak topics without evidence.",
                profile_confidence=profile.profile_confidence,
                algorithm_version=self.version,
            )

        now = datetime.now(timezone.utc)
        ranked_concepts = sorted(
            profile.concepts,
            key=lambda concept: (
                -(
                    (1.0 - concept.mastery) * 0.65
                    + (1.0 - concept.confidence) * 0.2
                    + (0.15 if concept.next_review_at and concept.next_review_at <= now else 0.0)
                ),
                concept.title.lower(),
            ),
        )
        candidates: list[LearningActionCandidate] = []
        for concept in ranked_concepts[:3]:
            gap = 1.0 - concept.mastery
            uncertainty = 1.0 - concept.confidence
            due = bool(concept.next_review_at and concept.next_review_at <= now)
            priority = min(1.0, gap * 0.65 + uncertainty * 0.2 + (0.15 if due else 0.0))
            action = LearningActionType.REVIEW_FLASHCARDS if due else (
                LearningActionType.REVIEW_CONCEPT if concept.mastery < 0.55 else LearningActionType.PRACTICE_QUIZ
            )
            candidates.append(
                LearningActionCandidate(
                    action_type=action,
                    title=f"Review {concept.title}",
                    concept_key=concept.concept_key,
                    priority_score=round(priority, 4),
                    expected_benefit=round(min(1.0, 0.35 + gap * 0.55), 4),
                    estimated_minutes=minutes,
                    difficulty=self._difficulty(concept),
                    rationale_summary=(
                        f"Mastery {concept.mastery:.0%}; estimate confidence {concept.confidence:.0%}; "
                        f"based on {concept.attempts} observation(s)."
                    ),
                    evidence_ids=concept.source_ids,
                )
            )

        if wants_plan:
            weakest = ranked_concepts[0]
            candidates.insert(
                0,
                LearningActionCandidate(
                    action_type=LearningActionType.CREATE_STUDY_PLAN,
                    title=f"Create a bounded study plan starting with {weakest.title}",
                    concept_key=weakest.concept_key,
                    priority_score=min(1.0, candidates[0].priority_score + 0.05),
                    expected_benefit=candidates[0].expected_benefit,
                    estimated_minutes=minutes,
                    difficulty=self._difficulty(weakest),
                    rationale_summary=candidates[0].rationale_summary,
                    evidence_ids=weakest.source_ids,
                    approval_required=True,
                ),
            )

        primary, *alternatives = candidates
        confidence = min(0.95, 0.45 + profile.profile_confidence * 0.5)
        return LearningDecision(
            primary_action=primary,
            alternatives=alternatives[:3],
            confidence=round(confidence, 4),
            rationale_summary=primary.rationale_summary,
            profile_confidence=profile.profile_confidence,
            algorithm_version=self.version,
            approval_required=primary.approval_required,
        )

