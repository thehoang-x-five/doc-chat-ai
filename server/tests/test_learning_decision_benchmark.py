import pytest

from app.services.learner.profile_service import LearnerProfileService
from evaluation.learning_decision_benchmark import (
    agent_decision, history_features, scenario_cases, student_split,
)


def test_student_split_is_deterministic_and_has_no_identity_overlap():
    students = [str(i) for i in range(20)]
    result = student_split(students, 7)
    assert result == student_split(list(reversed(students)), 7)
    assert {s: list(result.values()).count(s) for s in ["train", "dev", "test"]} == {
        "train": 12, "dev": 4, "test": 4,
    }


def test_current_response_cannot_change_its_prediction_or_another_students_history():
    rows = [{"student": "a", "skill": "math", "row": 1, "correct": 0},
            {"student": "a", "skill": "math", "row": 2, "correct": 1},
            {"student": "b", "skill": "math", "row": 3, "correct": 1}]
    before = history_features(rows, {"a": "test", "b": "test"}, .6, {"math": .7})
    changed = [{**r, "correct": 1-r["correct"]} for r in rows]
    after = history_features(changed, {"a": "test", "b": "test"}, .6, {"math": .7})
    assert before[0]["predictions"] == after[0]["predictions"]
    assert before[2]["history_count"] == 0
    assert before[1]["predictions"]["beta_smoothed"] == pytest.approx(1/3, abs=1e-4)


def test_smoothed_mastery_avoids_certainty_after_single_observation():
    assert LearnerProfileService.estimate_mastery(1, 1) == pytest.approx(2/3, abs=1e-4)
    assert LearnerProfileService.estimate_mastery(0, 1) == pytest.approx(1/3, abs=1e-4)
    assert LearnerProfileService.estimate_mastery(0, 0) == .5


@pytest.mark.asyncio
async def test_scenarios_use_real_agent_and_versioned_tools():
    from app.services.agentic.contracts import LearnerProfile

    cases = scenario_cases()
    assert len(cases) == 32 and len({r["id"] for r in cases}) == 32
    case = next(c for c in cases if c["id"] == "topic-calculus")
    decision, calls = await agent_decision(LearnerProfile.model_validate(case["profile"]), case["goal"])
    assert decision["primary_action"]["concept_key"] == "calculus"
    assert [c["tool"] for c in calls] == ["get_learner_profile:v1", "rank_learning_actions:v1"]
    assert decision["primary_action"]["evidence_ids"]
    assert decision["score_semantics"] == "heuristic_not_probability"


def test_time_limit_uses_tightest_goal_and_does_not_exceed_five_minutes():
    from uuid import uuid4
    from app.services.agentic.contracts import LearnerGoalState, LearnerProfile
    from app.services.learner.decision_engine import LearningDecisionEngine

    profile = LearnerProfile(user_id=uuid4(), workspace_id=uuid4(), goals=[
        LearnerGoalState(id=uuid4(), title="First", available_minutes_per_day=30),
        LearnerGoalState(id=uuid4(), title="Second", available_minutes_per_day=3),
    ])
    decision = LearningDecisionEngine().rank(profile, goal="I have 5 minutes")
    assert decision.primary_action.estimated_minutes == 3
