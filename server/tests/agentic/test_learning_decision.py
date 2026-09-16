from datetime import datetime, timezone
from uuid import uuid4

from app.services.agentic.contracts import (
    LearnerConceptState,
    LearnerProfile,
    LearningActionType,
)
from app.services.learner.decision_engine import LearningDecisionEngine
from app.services.learner.policy import LearningDecisionPolicy


def _profile(*concepts: LearnerConceptState, confidence: float = 0.6) -> LearnerProfile:
    return LearnerProfile(
        user_id=uuid4(),
        workspace_id=uuid4(),
        concepts=list(concepts),
        profile_confidence=confidence,
    )


def test_learning_policy_is_accent_insensitive_and_avoids_plain_document_questions():
    policy = LearningDecisionPolicy()

    assert policy.requires_decision("Tôi yếu phần nào và nên học gì tiếp?")
    assert policy.requires_decision("Build a personalized study plan from my scores")
    assert not policy.requires_decision("Summarize chapter 3 with citations")


def test_decision_engine_uses_diagnostic_when_no_assessment_exists():
    decision = LearningDecisionEngine().rank(_profile(confidence=0.0), goal="What next?")

    assert decision.primary_action.action_type == LearningActionType.DIAGNOSTIC_QUIZ
    assert decision.confidence <= 0.5
    assert not decision.approval_required


def test_decision_engine_ranks_weakest_concept_and_gates_study_plan():
    weak_source = uuid4()
    profile = _profile(
        LearnerConceptState(
            concept_key="gradient-descent",
            title="Gradient Descent",
            mastery=0.3,
            confidence=0.8,
            attempts=4,
            last_observed_at=datetime.now(timezone.utc),
            source_ids=[weak_source],
        ),
        LearnerConceptState(
            concept_key="linear-regression",
            title="Linear Regression",
            mastery=0.85,
            confidence=0.8,
            attempts=4,
            source_ids=[uuid4()],
        ),
        confidence=0.8,
    )

    decision = LearningDecisionEngine().rank(
        profile,
        goal="Create a study plan for what I should learn next",
    )

    assert decision.primary_action.action_type == LearningActionType.CREATE_STUDY_PLAN
    assert decision.primary_action.concept_key == "gradient-descent"
    assert decision.primary_action.evidence_ids == [weak_source]
    assert decision.approval_required
    assert decision.alternatives

