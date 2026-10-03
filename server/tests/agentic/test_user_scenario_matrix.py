import json
from pathlib import Path

import pytest

from app.services.agentic.contracts import ExecutionMode
from app.services.agentic.request_router import ComplexityRouter
from app.services.learner.policy import LearningDecisionPolicy


MATRIX_PATH = (
    Path(__file__).resolve().parents[2]
    / "evaluation"
    / "manifests"
    / "agentic_user_scenario_matrix.json"
)
MATRIX = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
ROUTER_CASES = [
    case for case in MATRIX["cases"] if "expected_route" in case
]


def test_user_scenario_matrix_covers_product_boundaries():
    ids = [case["id"] for case in MATRIX["cases"]]
    layers = {case["layer"] for case in MATRIX["cases"]}

    assert MATRIX["schema_version"] == "agentic-user-scenarios:v1"
    assert len(ids) == len(set(ids))
    assert len(ids) >= 35
    assert {
        "router",
        "agent",
        "live",
        "fault_injection",
        "security",
        "persistence",
    }.issubset(layers)
    assert {
        "personalized_no_history",
        "personalized_low_history",
        "personalized_reliable_history",
        "critic_refuse_partial",
        "duplicate_recovery_delivery",
        "edit_failure",
        "cross_workspace_access",
    }.issubset(ids)


@pytest.mark.parametrize("case", ROUTER_CASES, ids=lambda case: case["id"])
def test_user_prompt_equivalence_classes_follow_router_and_learning_policy(case):
    requested_mode = ExecutionMode(case.get("requested_mode", "auto"))
    route = ComplexityRouter().route(
        case["prompt"],
        requested_mode=requested_mode,
        chat_mode=case["chat_mode"],
        document_count=case.get("document_count", 0),
        has_image=case.get("has_image", False),
        image_generation_mode=case.get("image_generation_mode", False),
    )

    assert route.route.value == case["expected_route"]
    assert LearningDecisionPolicy().requires_decision(case["prompt"]) is case[
        "needs_learning_decision"
    ]
