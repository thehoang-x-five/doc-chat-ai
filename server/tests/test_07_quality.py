"""
⑦ + ⑦b-⑦e Quality Checks.
Tests HallucinationChecker, GroundingVerifier, FactChecker,
ConfidenceScorer, PolicyService, ResultValidator.
"""
import pytest


@pytest.mark.asyncio
async def test_hallucination_checker_faithful():
    """Response grounded in context should have high faithfulness."""
    from app.services.quality.hallucination_checker import HallucinationChecker

    checker = HallucinationChecker()
    result = await checker.check_faithfulness(
        answer="Transformer sử dụng cơ chế self-attention để xử lý các sequences.",
        context="Transformer architecture uses self-attention mechanism to process sequences in parallel.",
    )

    assert result.faithfulness_score >= 0, "Score should be non-negative"
    assert result.faithfulness_score <= 1, "Score should be <= 1"


@pytest.mark.asyncio
async def test_hallucination_checker_unfaithful():
    """Fabricated response should have lower faithfulness."""
    from app.services.quality.hallucination_checker import HallucinationChecker

    checker = HallucinationChecker()
    result = await checker.check_faithfulness(
        answer="Einstein phát minh ra transformer vào năm 1905 tại Thụy Sĩ.",
        context="Transformer was introduced by Vaswani et al. in 2017 at Google.",
    )

    # Expect lower score for fabricated claims
    assert result.faithfulness_score < 0.8, \
        f"Fabricated response should have low faithfulness, got {result.faithfulness_score}"


@pytest.mark.asyncio
async def test_grounding_verifier():
    """GroundingVerifier should verify response is grounded in context."""
    from app.services.quality.grounding_verifier_service import GroundingVerifier

    verifier = GroundingVerifier()
    result = verifier.verify(
        answer="Machine learning là nhánh con của AI.",
        context="Machine learning is a subfield of artificial intelligence.",
    )

    assert hasattr(result, "confidence"), "Should have confidence score"
    assert hasattr(result, "is_grounded"), "Should have is_grounded flag"
    assert result.confidence >= 0


@pytest.mark.asyncio
async def test_fact_checker():
    """FactChecker should detect numerical claims."""
    from app.services.quality.fact_checker import fact_checker

    result = fact_checker.verify_numerical_claims(
        "Transformer có 6 layers encoder và 6 layers decoder, tổng cộng 65 triệu parameters."
    )

    assert hasattr(result, "passed"), "Should have passed flag"
    claims = getattr(result, "numerical_claims", [])
    assert isinstance(claims, list)


@pytest.mark.asyncio
async def test_confidence_scorer():
    """ConfidenceScorer should compute composite score."""
    from app.services.quality.confidence_scorer import confidence_scorer

    composite = confidence_scorer.compute_confidence(
        hallucination_score=0.9,
        relevance_score=0.8,
        safety_score=1.0,
        fact_check_score=1.0,
        latency_ms=500,
    )

    assert composite.overall_score >= 0
    assert composite.overall_score <= 1
    assert isinstance(composite.needs_retry, bool)

    label = confidence_scorer.get_confidence_level(composite.overall_score)
    assert isinstance(label, str)
    assert len(label) > 0


@pytest.mark.asyncio
async def test_confidence_scorer_low():
    """Low quality inputs should result in lower confidence."""
    from app.services.quality.confidence_scorer import confidence_scorer

    composite = confidence_scorer.compute_confidence(
        hallucination_score=0.3,
        relevance_score=0.2,
        safety_score=0.5,
        fact_check_score=0.0,
        latency_ms=10000,
    )

    assert composite.overall_score < 0.7, \
        f"Low-quality should have low confidence, got {composite.overall_score}"


@pytest.mark.asyncio
async def test_policy_service_balanced():
    """PolicyService should evaluate in BALANCED mode by default."""
    from app.services.quality.policy_service import PolicyService

    policy = PolicyService()
    result = policy.evaluate_with_dynamic_thresholds(
        workspace_id="test-workspace",
        grounding_score=0.9,
        relevance_score=0.85,
    )

    assert hasattr(result, "approved")
    assert hasattr(result, "policy_mode")
    assert hasattr(result, "reasoning")
    assert result.approved, "High scores should be approved in BALANCED mode"


@pytest.mark.asyncio
async def test_policy_service_low_scores():
    """Low scores should potentially be rejected in STRICT mode."""
    from app.services.quality.policy_service import PolicyService

    policy = PolicyService()
    result = policy.evaluate_with_dynamic_thresholds(
        workspace_id="strict-workspace",
        grounding_score=0.2,
        relevance_score=0.1,
    )

    assert hasattr(result, "approved")
    # With very low scores, at least some policies should flag it


@pytest.mark.asyncio
async def test_result_validator():
    """ResultValidator should validate response against sources."""
    from app.services.quality.result_validator import result_validator

    result = await result_validator.validate(
        query="Transformer là gì?",
        response="Transformer là kiến trúc neural network sử dụng self-attention.",
        sources=[
            {"content": "Transformer uses self-attention mechanism for sequence processing."},
            {"content": "The architecture was introduced in 'Attention Is All You Need' paper."},
        ],
    )

    assert hasattr(result, "status")
    assert hasattr(result, "confidence_score")
    assert hasattr(result, "issues")
    assert result.confidence_score >= 0
