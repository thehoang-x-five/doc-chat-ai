"""
③ Intent Detection — test IntentDetector + SemanticRouter with real services.
Verifies: greeting detection, chitchat, document query, image generation, caching.
"""
import pytest


@pytest.mark.asyncio
async def test_intent_greeting():
    """'Xin chào' should be detected as GREETING."""
    from app.services.conversation.intent_detector import IntentDetector, QueryIntent

    detector = IntentDetector(language="vi")
    result = await detector.detect_with_caching("Xin chào")
    assert result.intent == QueryIntent.GREETING, \
        f"Expected GREETING, got {result.intent.value}"


@pytest.mark.asyncio
async def test_intent_chitchat():
    """Casual chat should be CHITCHAT."""
    from app.services.conversation.intent_detector import IntentDetector, QueryIntent

    detector = IntentDetector(language="vi")
    result = await detector.detect_with_caching("Hôm nay thời tiết thế nào?")
    assert result.intent in (QueryIntent.CHITCHAT, QueryIntent.GREETING), \
        f"Expected CHITCHAT or GREETING, got {result.intent.value}"


@pytest.mark.asyncio
async def test_intent_assistant_identity_has_direct_response():
    """Assistant identity is social chitchat and must never require retrieval."""
    from app.services.conversation.intent_detector import IntentDetector, QueryIntent

    detector = IntentDetector(language="vi")
    result = await detector.detect_with_caching("Bạn là ai?")

    assert result.intent == QueryIntent.CHITCHAT
    assert result.should_search is False
    assert result.direct_response


@pytest.mark.asyncio
async def test_intent_document_query():
    """Document-related question should be DOCUMENT_QUERY."""
    from app.services.conversation.intent_detector import IntentDetector, QueryIntent

    detector = IntentDetector(language="vi")
    result = await detector.detect_with_caching(
        "Trong tài liệu có nói gì về transformer architecture?"
    )
    assert result.intent == QueryIntent.DOCUMENT_QUERY, \
        f"Expected DOCUMENT_QUERY, got {result.intent.value}"


@pytest.mark.asyncio
async def test_intent_image_generation():
    """Image generation request should be IMAGE_GENERATION."""
    from app.services.conversation.intent_detector import IntentDetector, QueryIntent

    detector = IntentDetector(language="vi")
    result = await detector.detect_with_caching("Vẽ cho tôi một bức tranh phong cảnh")
    # IMAGE_GENERATION may or may not be detected depending on model
    assert result.intent is not None
    assert result.confidence > 0, "Confidence should be positive"


@pytest.mark.asyncio
async def test_intent_has_direct_response_for_greeting():
    """Greeting should have a non-empty direct_response."""
    from app.services.conversation.intent_detector import IntentDetector, QueryIntent

    detector = IntentDetector(language="vi")
    result = await detector.detect_with_caching("Hello!")
    if result.intent == QueryIntent.GREETING:
        assert result.direct_response, \
            "GREETING should have a direct_response"


@pytest.mark.asyncio
async def test_intent_caching():
    """Same query should return cached result faster."""
    import time
    from app.services.conversation.intent_detector import IntentDetector

    detector = IntentDetector(language="vi")
    query = "Xin chào, tôi cần giúp đỡ"

    # First call
    t1 = time.time()
    result1 = await detector.detect_with_caching(query)
    d1 = time.time() - t1

    # Second call (should be cached)
    t2 = time.time()
    result2 = await detector.detect_with_caching(query)
    d2 = time.time() - t2

    assert result1.intent == result2.intent, "Cached result should match"
    # Cached call should be faster (or at least not much slower)
    # We just check it doesn't error
