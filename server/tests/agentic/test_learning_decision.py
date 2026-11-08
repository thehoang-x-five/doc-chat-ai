from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from app.db.models import (
    LearningConcept,
    LearningObservation,
    LearnerMastery,
    StudyFlashcardDeck,
    StudyQuizSet,
)

from app.services.agentic.contracts import (
    Evidence,
    ExecutionContext,
    LearnerConceptState,
    LearnerProfile,
    LearningActionType,
    ToolResult,
)
from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import RunBudget
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.agents.learning_decision_agent import LearningDecisionAgent
from app.services.learner.decision_engine import LearningDecisionEngine
from app.services.learner.policy import LearningDecisionPolicy
from app.services.learner.profile_service import LearnerProfileService
from app.services.study.study_practice_service import StudyPracticeService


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
    assert policy.requires_decision("Đánh giá điểm và tiến độ của tôi")
    assert policy.requires_decision("Build a personalized study plan from my scores")
    assert policy.requires_decision("Identify my weakest topic from quiz results")
    assert not policy.requires_decision("Summarize chapter 3 with citations")
    assert not policy.requires_decision(
        "Đối chiếu hai nguồn và liệt kê ba điểm giống, ba điểm khác."
    )
    assert not policy.requires_decision("Tóm tắt các yêu cầu trong tài liệu.")


def test_learning_evidence_scope_preserves_all_selected_and_learner_only():
    policy = LearningDecisionPolicy()
    selected = [uuid4()]

    assert policy.evidence_scope(
        "Dựa trên toàn bộ kho học liệu và tiến độ của tôi", None
    ) == "all_documents"
    assert policy.evidence_scope("Tôi nên học gì tiếp theo?", None) == "learner_only"
    assert policy.evidence_scope("Tôi nên học gì tiếp theo?", selected) == "selected_documents"
    assert ExecutionContext(
        user_id=uuid4(), workspace_id=uuid4(), chat_mode="hybrid", document_ids=None
    ).document_ids is None


def test_gap_diagnosis_is_distinct_from_action_ranking():
    engine = LearningDecisionEngine()
    profile = _profile(
        LearnerConceptState(
            concept_key="calculus",
            title="Calculus",
            mastery=0.7,
            confidence=0.8,
            attempts=4,
            source_ids=[uuid4()],
        )
    )

    diagnosis = engine.diagnose(profile, goal="Diagnose my gaps")
    ranking = engine.rank(profile, goal="What should I learn next?")

    assert diagnosis.algorithm_version == engine.diagnostic_version
    assert diagnosis.primary_action.action_type == LearningActionType.DIAGNOSTIC_QUIZ
    assert ranking.algorithm_version == engine.version


def test_short_time_limit_is_respected_even_without_reliable_history():
    engine = LearningDecisionEngine()
    decision = engine.rank(_profile(), goal="Tôi chỉ có 5 phút, nên học gì tiếp?")
    assert decision.primary_action.estimated_minutes == 5


def test_specific_topic_does_not_expand_to_unrelated_weak_concepts():
    weak = LearnerConceptState(concept_key="biology", title="Biology", mastery=0.1,
                               confidence=0.8, attempts=5, source_ids=[uuid4()])
    calculus = LearnerConceptState(concept_key="calculus", title="Calculus", mastery=0.7,
                                  confidence=0.8, attempts=5, source_ids=[uuid4()])
    result = LearningDecisionEngine().rank(_profile(weak, calculus),
                                          goal="What should I learn next about calculus?")
    assert result.primary_action.concept_key == "calculus"
    assert all(item.concept_key != "biology" for item in result.alternatives)


@pytest.mark.parametrize("goal", [
    "Based on my quiz score and progress, identify my weak topic and what to learn next.",
    "Lập kế hoạch học tiếp theo từ kết quả của tôi",
    "What should I learn next?",
])
def test_general_progress_questions_keep_the_assessed_profile(goal):
    assessed = LearnerConceptState(concept_key="calculus", title="Calculus", mastery=.2,
                                   confidence=.8, attempts=5, source_ids=[uuid4()])
    assert LearningDecisionEngine().rank(_profile(assessed), goal=goal).primary_action.concept_key == "calculus"


def test_low_evidence_profile_uses_localized_diagnostic_instead_of_personalized_plan():
    source_id = uuid4()
    profile = _profile(
        LearnerConceptState(
            concept_key="gradient-descent",
            title="Gradient Descent",
            mastery=0.5,
            confidence=0.2,
            attempts=1,
            source_ids=[source_id],
        ),
        confidence=0.2,
    )

    decision = LearningDecisionEngine().rank(
        profile,
        goal="Hãy lập kế hoạch học cá nhân trong 7 ngày",
    )

    assert decision.primary_action.action_type == LearningActionType.DIAGNOSTIC_QUIZ
    assert decision.primary_action.title == "Chẩn đoán mức độ hiểu hiện tại về Gradient Descent"
    assert "1 lần quan sát" in decision.rationale_summary
    assert decision.profile_confidence == 0.2
    assert decision.confidence < 0.5
    assert not decision.approval_required


def test_decision_engine_uses_diagnostic_when_no_assessment_exists():
    decision = LearningDecisionEngine().rank(_profile(confidence=0.0), goal="What next?")

    assert decision.primary_action.action_type == LearningActionType.DIAGNOSTIC_QUIZ
    assert decision.confidence <= 0.5
    assert not decision.approval_required


@pytest.mark.parametrize("confidence", [0.0, 0.3, 0.3999])
def test_ranker_and_critic_agree_when_overall_profile_is_weaker_than_one_concept(confidence):
    source_id = uuid4()
    concept = LearnerConceptState(concept_key="alfa", title="Alfa", mastery=.5,
                                  confidence=.4, attempts=2, source_ids=[source_id])
    profile = _profile(concept, confidence=confidence)
    engine = LearningDecisionEngine()
    goal = "Based on my quiz progress, what should I learn next in 5 minutes?"
    assert not engine.has_reliable_profile(profile)
    assert not engine.has_reliable_profile_for_goal(profile, goal)
    decision = engine.rank(profile, goal=goal)
    evidence = [Evidence(id=source_id, excerpt="Two synthetic observations for Alfa.",
                         content_hash="a" * 64, access_scope="user:fixture",
                         tool_name="get_learner_profile", tool_version="v1")]
    assert decision.primary_action.action_type == LearningActionType.DIAGNOSTIC_QUIZ
    assert decision.primary_action.estimated_minutes == 5
    assert decision.profile_confidence == confidence
    assert CriticVerificationAgent._decision_issues(decision, evidence) == []


def test_overall_profile_at_reliability_boundary_can_receive_a_personalized_action():
    source_id = uuid4()
    profile = _profile(LearnerConceptState(concept_key="alfa", title="Alfa", mastery=.5,
        confidence=.4, attempts=2, source_ids=[source_id]), confidence=.4)
    decision = LearningDecisionEngine().rank(profile, goal="What should I learn next in 5 minutes?")
    assert decision.primary_action.action_type == LearningActionType.REVIEW_CONCEPT
    assert decision.algorithm_version == "learning-decision-ranker:v11"


def test_decision_engine_ranks_weakest_concept_and_gates_study_plan():
    weak_source = uuid4()
    profile = _profile(
        LearnerConceptState(
            concept_key="quiz-4-8-2026",
            title="Quiz - 4/8/2026",
            mastery=0.1,
            confidence=0.8,
            attempts=1,
            source_ids=[uuid4()],
        ),
        LearnerConceptState(
            concept_key="gradient-descent-la-gi",
            title="Gradient Descent là gì?",
            mastery=0.2,
            confidence=0.8,
            attempts=1,
            source_ids=[uuid4()],
        ),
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

    vietnamese_decision = LearningDecisionEngine().rank(
        profile,
        goal="Lập kế hoạch học tiếp theo từ kết quả của tôi",
    )
    assert vietnamese_decision.primary_action.action_type == LearningActionType.CREATE_STUDY_PLAN
    assert vietnamese_decision.approval_required

    recommendation = LearningDecisionEngine().rank(
        profile,
        goal=(
            "Dựa trên kết quả quiz và tiến độ học của tôi, hãy xác định chủ đề tôi "
            "đang yếu nhất và đề xuất việc nên học tiếp."
        ),
    )
    assert recommendation.primary_action.action_type == LearningActionType.REVIEW_CONCEPT
    assert recommendation.primary_action.concept_key == "gradient-descent"
    assert not recommendation.approval_required


@pytest.mark.asyncio
async def test_learning_agent_links_recommendation_to_run_evidence():
    source_id = uuid4()
    profile = _profile(
        LearnerConceptState(
            concept_key="gradient-descent",
            title="Gradient Descent",
            mastery=0.3,
            confidence=0.8,
            attempts=4,
            source_ids=[source_id],
        ),
        confidence=0.8,
    )
    context = ExecutionContext(
        user_id=profile.user_id,
        workspace_id=profile.workspace_id,
        chat_mode="hybrid",
        approval_mode="auto",
    )

    class Registry:
        async def execute(self, name, **kwargs):
            if name == "get_learner_profile:v1":
                return ToolResult(success=True, data=profile.model_dump(mode="json")), "profile-key"
            decision = LearningDecisionEngine().rank(profile, goal="Create a study plan")
            return ToolResult(success=True, data=decision.model_dump(mode="json")), "rank-key"

    decision, _, _, evidence = await LearningDecisionAgent(
        Registry(), BudgetTracker(RunBudget())
    ).decide(context=context, step_key="decide", goal="Create a study plan")

    assert decision.primary_action.evidence_ids == [evidence[0].id]
    assert decision.primary_action.evidence_ids != [source_id]
    assert evidence[0].provenance[0]["source_ids"] == [str(source_id)]
    assert CriticVerificationAgent._decision_issues(decision, evidence) == []
    assert CriticVerificationAgent._decision_issues(decision, []) == [
        "Learning decision references evidence outside the current run."
    ]

    weak_profile_decision = decision.model_copy(update={"profile_confidence": 0.2})
    assert "Learner-profile confidence is too low for a personalized action." in (
        CriticVerificationAgent._decision_issues(weak_profile_decision, evidence)
    )

    newer = Evidence(
        excerpt="New document result",
        content_hash="newer",
        access_scope="workspace:test",
        tool_name="search",
        tool_version="v1",
    )
    assert AgenticWorkflowExecution._retain_primary_learning_evidence(
        [newer, *evidence], decision, 1
    ) == [evidence[0]]

    secondary = evidence[0].model_copy(
        update={"id": uuid4(), "title": "Secondary learner assessment"}
    )
    assert AgenticWorkflowExecution._retain_primary_learning_evidence(
        [newer, secondary, *evidence], decision, 3
    ) == [newer, evidence[0], secondary]

    document_evidence = [
        newer.model_copy(update={"id": uuid4(), "content_hash": f"doc-{index}"})
        for index in range(4)
    ]
    learner_evidence = [
        evidence[0].model_copy(update={"id": uuid4(), "content_hash": f"learner-{index}"})
        for index in range(4)
    ]
    mixed = AgenticWorkflowExecution._retain_primary_learning_evidence(
        [*learner_evidence, *document_evidence, *evidence], decision, 5
    )
    assert mixed[0].source_type != "assessment"
    assert evidence[0] in mixed
    assert sum(item.source_type != "assessment" for item in mixed) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("approval_mode", "approval_required"),
    [("auto", False), ("manual", True)],
)
async def test_learning_agent_selects_diagnostic_tool_and_honors_approval_mode(
    approval_mode,
    approval_required,
):
    profile = _profile(confidence=0.0)
    context = ExecutionContext(
        user_id=profile.user_id,
        workspace_id=profile.workspace_id,
        chat_mode="hybrid",
        approval_mode=approval_mode,
    )

    class Registry:
        def __init__(self):
            self.calls = []

        @staticmethod
        def has_tool(_name):
            return True

        async def execute(self, name, **_kwargs):
            self.calls.append(name)
            if name == "get_learner_profile:v1":
                return ToolResult(
                    success=True,
                    data=profile.model_dump(mode="json"),
                ), "profile-key"
            decision = LearningDecisionEngine().rank(profile, goal="What next?")
            return ToolResult(
                success=True,
                data=decision.model_dump(mode="json"),
            ), "diagnostic-key"

    registry = Registry()
    decision, _, calls, _ = await LearningDecisionAgent(
        registry,
        BudgetTracker(RunBudget()),
    ).decide(context=context, step_key="decide", goal="What next?")

    assert registry.calls == [
        "get_learner_profile:v1",
        "diagnose_learning_gaps:v1",
    ]
    assert calls[1][0] == "diagnose_learning_gaps:v1"
    assert decision.approval_required is approval_required
    assert decision.primary_action.approval_required is approval_required


@pytest.mark.asyncio
async def test_learning_agent_treats_one_low_confidence_observation_as_diagnostic():
    profile = _profile(
        LearnerConceptState(
            concept_key="gradient-descent",
            title="Gradient Descent",
            mastery=0.5,
            confidence=0.2,
            attempts=1,
            source_ids=[uuid4()],
        ),
        confidence=0.2,
    )
    context = ExecutionContext(
        user_id=profile.user_id,
        workspace_id=profile.workspace_id,
        chat_mode="hybrid",
        approval_mode="auto",
    )

    class Registry:
        def __init__(self):
            self.calls = []

        @staticmethod
        def has_tool(_name):
            return True

        async def execute(self, name, **_kwargs):
            self.calls.append(name)
            if name == "get_learner_profile:v1":
                return ToolResult(success=True, data=profile.model_dump(mode="json")), "profile"
            decision = LearningDecisionEngine().diagnose(
                profile,
                goal="Hãy lập kế hoạch học cá nhân trong 7 ngày",
            )
            return ToolResult(success=True, data=decision.model_dump(mode="json")), "diagnostic"

    registry = Registry()
    decision, _, _, evidence = await LearningDecisionAgent(
        registry,
        BudgetTracker(RunBudget()),
    ).decide(
        context=context,
        step_key="decide",
        goal="Hãy lập kế hoạch học cá nhân trong 7 ngày",
    )

    assert registry.calls == [
        "get_learner_profile:v1",
        "diagnose_learning_gaps:v1",
    ]
    assert decision.primary_action.action_type == LearningActionType.DIAGNOSTIC_QUIZ
    assert decision.primary_action.evidence_ids == [evidence[0].id]
    assert not decision.approval_required


def test_diagnostic_uses_only_a_profile_concept_relevant_to_the_goal():
    source_id = uuid4()
    profile = _profile(
        LearnerConceptState(
            concept_key="gradient-descent",
            title="Gradient Descent",
            mastery=0.5,
            confidence=0.2,
            attempts=1,
            source_ids=[source_id],
        ),
        confidence=0.2,
    )

    relevant = LearningDecisionEngine().diagnose(
        profile,
        goal="Hãy kiểm tra kiến thức Gradient Descent của tôi",
    )
    unrelated = LearningDecisionEngine().diagnose(
        profile,
        goal="Hãy kiểm tra kiến thức Adam và RMSProp của tôi",
    )

    assert relevant.primary_action.concept_key == "gradient-descent"
    assert relevant.primary_action.evidence_ids == [source_id]
    assert unrelated.primary_action.concept_key is None
    assert unrelated.primary_action.evidence_ids == []

    context = ExecutionContext(
        user_id=profile.user_id,
        workspace_id=profile.workspace_id,
        chat_mode="hybrid",
    )
    coverage = LearningDecisionAgent._profile_evidence(profile, context, set())
    assert len(coverage) == 1
    assert coverage[0].title == "Learner profile topic coverage"
    assert coverage[0].provenance[0]["unrelated_concept_count"] == 1


def test_reliable_but_unrelated_profile_does_not_drive_personalization():
    profile = _profile(
        LearnerConceptState(
            concept_key="gradient-descent",
            title="Gradient Descent",
            mastery=0.3,
            confidence=0.9,
            attempts=5,
            source_ids=[uuid4()],
        ),
        confidence=0.9,
    )

    decision = LearningDecisionEngine().rank(
        profile,
        goal="Tôi nên học Adam hay RMSProp trước?",
    )

    assert decision.algorithm_version == LearningDecisionEngine.diagnostic_version
    assert decision.primary_action.action_type == LearningActionType.DIAGNOSTIC_QUIZ
    assert decision.primary_action.concept_key is None
    assert decision.primary_action.evidence_ids == []


def test_generic_vietnamese_personalization_words_do_not_match_unrelated_concept():
    profile = _profile(
        LearnerConceptState(
            concept_key="buoc-mo-hinh-hoa-trong-quy-trinh-phan-tich-du-lieu",
            title="Bước mô hình hóa trong quy trình phân tích dữ liệu",
            mastery=0.6,
            confidence=0.2,
            attempts=1,
            source_ids=[uuid4()],
        ),
        confidence=0.2,
    )

    decision = LearningDecisionEngine().diagnose(
        profile,
        goal=(
            "Tôi chỉ có 60 phút và muốn quyết định nên học optimizer nào trước. "
            "Chỉ cá nhân hóa nếu có dữ liệu mastery/quiz liên quan; nếu không, "
            "đề xuất diagnostic action và nêu confidence."
        ),
    )

    assert decision.primary_action.concept_key is None
    assert decision.primary_action.evidence_ids == []


def test_incidental_single_short_token_does_not_match_unrelated_concept():
    profile = _profile(
        LearnerConceptState(
            concept_key="buoc-truc-quan-hoa-va-hieu-du-lieu",
            title="Bước trực quan hóa và hiểu dữ liệu",
            mastery=0.5,
            confidence=0.2,
            attempts=1,
            source_ids=[uuid4()],
        ),
        confidence=0.2,
    )

    decision = LearningDecisionEngine().diagnose(
        profile,
        goal="Chỉ cá nhân hóa khi có quiz liên quan đến optimizer; nếu không hãy chẩn đoán.",
    )

    assert decision.primary_action.concept_key is None
    assert decision.primary_action.evidence_ids == []


def test_non_adjacent_function_words_do_not_match_long_quiz_question():
    profile = _profile(
        LearnerConceptState(
            concept_key="neu-mo-hinh-hoa-khong-dem-lai-ket-qua-tot-nguoi-hoc-nen-lam-gi",
            title="Nếu mô hình hóa không đem lại kết quả tốt, người học nên làm gì?",
            mastery=0.5,
            confidence=0.2,
            attempts=1,
            source_ids=[uuid4()],
        ),
        confidence=0.2,
    )

    unrelated = LearningDecisionEngine().diagnose(
        profile,
        goal=(
            "Chỉ cá nhân hóa nếu có quiz liên quan đến optimizer; nếu không, "
            "đề xuất diagnostic action và nêu confidence."
        ),
    )
    related = LearningDecisionEngine().diagnose(
        profile,
        goal="Tôi cần ôn lại phần mô hình hóa trước bài kiểm tra.",
    )

    assert unrelated.primary_action.concept_key is None
    assert related.primary_action.concept_key == profile.concepts[0].concept_key


@pytest.mark.asyncio
async def test_quiz_and_flashcard_observations_update_scoped_mastery(
    db_session,
    workspace_id,
    user_id,
):
    service = StudyPracticeService(db_session)
    quiz_id = uuid4()
    flashcard_id = uuid4()
    try:
        await service._record_learning_observation(
            user_id=user_id,
            workspace_id=workspace_id,
            concept_title="Gradient Descent",
            source_type="quiz",
            source_id=quiz_id,
            score=0.4,
        )
        await service._record_learning_observation(
            user_id=user_id,
            workspace_id=workspace_id,
            concept_title="Gradient Descent",
            source_type="flashcard",
            source_id=flashcard_id,
            score=1.0,
        )
        await db_session.commit()

        observations = list((await db_session.execute(
            select(LearningObservation).where(
                LearningObservation.user_id == user_id,
                LearningObservation.workspace_id == workspace_id,
            )
        )).scalars().all())
        mastery = (await db_session.execute(
            select(LearnerMastery).where(
                LearnerMastery.user_id == user_id,
                LearnerMastery.workspace_id == workspace_id,
            )
        )).scalar_one()

        assert {item.source_type for item in observations} == {"quiz", "flashcard"}
        assert mastery.attempts_count == 2
        assert mastery.mastery == pytest.approx(0.7)
        assert set(mastery.source_summary_json["source_types"]) == {"quiz", "flashcard"}
        for _ in range(2):
            profile = await LearnerProfileService(db_session).load(user_id=user_id, workspace_id=workspace_id)
            concept = next(c for c in profile.concepts if c.concept_key == "gradient-descent")
            assert concept.mastery == pytest.approx(0.6)
        await db_session.refresh(mastery)
        assert mastery.mastery == pytest.approx(0.7)
    finally:
        await db_session.rollback()
        await db_session.execute(delete(LearningObservation).where(
            LearningObservation.user_id == user_id,
            LearningObservation.workspace_id == workspace_id,
        ))
        await db_session.execute(delete(LearnerMastery).where(
            LearnerMastery.user_id == user_id,
            LearnerMastery.workspace_id == workspace_id,
        ))
        await db_session.execute(delete(LearningConcept).where(
            LearningConcept.workspace_id == workspace_id,
            LearningConcept.concept_key == "gradient-descent",
        ))
        await db_session.commit()


@pytest.mark.asyncio
async def test_practice_updates_are_idempotent_and_schedule_mastery(
    db_session,
    workspace_id,
    user_id,
):
    quiz = StudyQuizSet(
        workspace_id=workspace_id,
        created_by=user_id,
        title="Gradient Descent",
        questions_json=[{"id": key, "options": ["A", "B", "C", "D"], "correct_index": 0} for key in ("q1", "q2")],
        meta_json={},
    )
    deck = StudyFlashcardDeck(
        workspace_id=workspace_id,
        created_by=user_id,
        title="Optimization",
        cards_json=[{"id": "card-1", "front": "Learning rate"}],
        meta_json={},
    )
    db_session.add_all([quiz, deck])
    await db_session.commit()
    quiz_id = quiz.id
    deck_id = deck.id
    service = StudyPracticeService(db_session)
    try:
        await service.record_quiz_attempt(quiz, [0, 1], "quiz-attempt-0001", 10)
        await service.record_quiz_attempt(quiz, [0, 1], "quiz-attempt-0001", 10)
        await service.update_flashcard_status(
            deck, "card-1", "known", "flashcard-review-0001"
        )
        await service.update_flashcard_status(
            deck, "card-1", "known", "flashcard-review-0001"
        )

        await db_session.refresh(quiz)
        await db_session.refresh(deck)
        assert len((quiz.meta_json or {})["attempts"]) == 1
        assert deck.cards_json[0]["review_count"] == 1

        observations = list((await db_session.execute(
            select(LearningObservation).where(
                LearningObservation.user_id == user_id,
                LearningObservation.workspace_id == workspace_id,
                LearningObservation.source_id.in_([quiz.id, deck.id]),
            )
        )).scalars().all())
        assert len(observations) == 2
        flashcard_mastery = (await db_session.execute(
            select(LearnerMastery)
            .join(LearningConcept, LearningConcept.id == LearnerMastery.concept_id)
            .where(
                LearnerMastery.user_id == user_id,
                LearnerMastery.workspace_id == workspace_id,
                LearningConcept.concept_key == "learning-rate",
            )
        )).scalar_one()
        assert flashcard_mastery.next_review_at is not None

        with pytest.raises(LookupError, match="does not exist"):
            await service.update_flashcard_status(
                deck, "missing-card", "known", "flashcard-review-missing"
            )

        await service.reset_flashcards(deck)
        await db_session.refresh(flashcard_mastery)
        await db_session.refresh(deck)
        assert flashcard_mastery.next_review_at is None
        assert deck.cards_json[0]["review_count"] == 0
        assert deck.cards_json[0]["next_review_at"] is None
    finally:
        await db_session.rollback()
        await db_session.execute(delete(StudyQuizSet).where(StudyQuizSet.id == quiz_id))
        await db_session.execute(delete(StudyFlashcardDeck).where(StudyFlashcardDeck.id == deck_id))
        await db_session.execute(delete(LearningObservation).where(
            LearningObservation.user_id == user_id,
            LearningObservation.workspace_id == workspace_id,
        ))
        await db_session.execute(delete(LearnerMastery).where(
            LearnerMastery.user_id == user_id,
            LearnerMastery.workspace_id == workspace_id,
        ))
        await db_session.execute(delete(LearningConcept).where(
            LearningConcept.workspace_id == workspace_id,
        ))
        await db_session.commit()


@pytest.mark.asyncio
async def test_profile_does_not_reimport_legacy_source_outside_recent_window(
    db_session,
    workspace_id,
    user_id,
):
    quiz = StudyQuizSet(
        workspace_id=workspace_id,
        created_by=user_id,
        title="Legacy Quiz",
        questions_json=[],
        meta_json={
            "attempts": [{
                "score": 1,
                "total": 2,
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }]
        },
    )
    db_session.add(quiz)
    await db_session.flush()
    now = datetime.now(timezone.utc)
    old_observation = LearningObservation(
        user_id=user_id,
        workspace_id=workspace_id,
        source_type="quiz",
        source_id=quiz.id,
        score=0.5,
        weight=1.0,
        metadata_json={"title": quiz.title},
        evidence_json={},
        observed_at=now - timedelta(days=10),
    )
    recent = [
        LearningObservation(
            user_id=user_id,
            workspace_id=workspace_id,
            source_type="observation",
            source_id=uuid4(),
            score=0.8,
            weight=1.0,
            metadata_json={"title": f"Recent {index}"},
            evidence_json={},
            observed_at=now - timedelta(seconds=index),
        )
        for index in range(200)
    ]
    db_session.add_all([old_observation, *recent])
    await db_session.commit()
    quiz_id = quiz.id
    try:
        profile = await LearnerProfileService(db_session).load(
            user_id=user_id, workspace_id=workspace_id
        )
        assert not any(
            signal.source_type == "quiz" and signal.source_id == quiz_id
            for signal in profile.signals
        )
    finally:
        await db_session.rollback()
        await db_session.execute(delete(LearningObservation).where(
            LearningObservation.user_id == user_id,
            LearningObservation.workspace_id == workspace_id,
        ))
        await db_session.execute(delete(StudyQuizSet).where(StudyQuizSet.id == quiz_id))
        await db_session.commit()
