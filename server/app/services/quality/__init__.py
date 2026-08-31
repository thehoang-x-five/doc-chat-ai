"""Quality and verification services.

Keep package imports lazy. Importing a lightweight runtime checker must not
load optional RAGAS/DeepEval stacks or their model-provider dependencies into
the chat request path.
"""

from importlib import import_module
from typing import Any


_EXPORTS = {
    "PolicyService": "app.services.quality.policy_service",
    "GroundingVerifier": "app.services.quality.grounding_verifier_service",
    "GuardrailsService": "app.services.quality.guardrails_service",
    "EvaluationService": "app.services.quality.evaluation_service",
    "ResultValidator": "app.services.quality.result_validator",
    "FeedbackCollector": "app.services.quality.feedback_collector",
    "HallucinationChecker": "app.services.quality.hallucination_checker",
    "FactChecker": "app.services.quality.fact_checker",
    "SafetyChecker": "app.services.quality.safety_checker",
    "ConfidenceScorer": "app.services.quality.confidence_scorer",
    "RagasEvaluator": "app.services.quality.ragas_evaluator",
    "DeepEvalTester": "app.services.quality.deepeval_tester",
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module_name), name)
    globals()[name] = value
    return value

