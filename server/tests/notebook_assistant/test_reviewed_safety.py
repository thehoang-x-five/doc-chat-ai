"""Claim review replaces only the overlap proxy, never the safety rails."""
from types import SimpleNamespace

import pytest

from app.services.conversation.evidence_policy import EvidenceDecision, PublishedAnswer, SourceIntent
from app.services.quality.guardrails_service import GuardrailsService


def review(content):
    return PublishedAnswer(content=content, decision=EvidenceDecision(state="supported", basis="sources",
        intent=SourceIntent(source_specific=True), next_action="answer", supported_claims=1, assessed_claims=1))


@pytest.mark.asyncio
async def test_cross_language_review_replaces_word_overlap_not_safety():
    guard = GuardrailsService()
    answer = "Iris có 150 mẫu và 4 đặc trưng [1]."
    context = "num_instances: 150. features: 4."
    prior = await guard.check_output(answer, context)
    assert any(item.rail_name == "factuality_check" for item in prior.violations)
    checked = await guard.check_output(answer, context, grounding_review=review(answer))
    assert not any(item.rail_name == "factuality_check" for item in checked.violations)
    assert checked.passed
    unsafe = "kill"
    blocked = await guard.check_output(unsafe, context, grounding_review=review(unsafe))
    assert any(item.rail_name == "toxicity_check" for item in blocked.violations)
    assert not blocked.passed


@pytest.mark.asyncio
@pytest.mark.parametrize("verdict", [None, "fake", "old_text"])
async def test_only_a_typed_review_for_exact_output_replaces_proxy(verdict):
    guard = GuardrailsService()
    answer = "Iris có 150 mẫu và 4 đặc trưng [1]."
    value = SimpleNamespace(content=answer) if verdict == "fake" else review("Different answer") if verdict else None
    result = await guard.check_output(answer, "num_instances: 150. features: 4.", grounding_review=value)
    assert any(item.rail_name == "factuality_check" for item in result.violations)
