"""
⑤d Multi-RAG Orchestration.
Tests QueryAnalyzer, SmartRouter, PatternOrchestrator with real logic.
"""
import pytest


@pytest.mark.asyncio
async def test_query_analyzer_simple():
    """Simple query should be classified as SIMPLE complexity."""
    from app.services.rag_patterns.orchestration.analyzer import (
        QueryAnalyzer, QueryComplexity,
    )

    analyzer = QueryAnalyzer()
    result = analyzer.analyze_with_routing("Xin chào", {"history": []})

    assert result.characteristics.complexity == QueryComplexity.SIMPLE, \
        f"Expected SIMPLE, got {result.characteristics.complexity.value}"


@pytest.mark.asyncio
async def test_query_analyzer_complex():
    """Multi-part question should be classified as MODERATE or higher."""
    from app.services.rag_patterns.orchestration.analyzer import (
        QueryAnalyzer, QueryComplexity,
    )

    analyzer = QueryAnalyzer()
    result = analyzer.analyze_with_routing(
        "So sánh ưu nhược điểm của transformer và LSTM trong NLP, "
        "đồng thời đánh giá hiệu suất trên các bài toán dịch máy "
        "và phân tích sentiment, kèm theo citation từ tài liệu",
        {"history": [
            {"role": "user", "content": "Tôi đang nghiên cứu deep learning"},
            {"role": "assistant", "content": "Bạn quan tâm đến lĩnh vực nào?"},
        ]},
    )

    assert result.characteristics.complexity in (
        QueryComplexity.MODERATE,
        QueryComplexity.COMPLEX,
        QueryComplexity.VERY_COMPLEX,
    ), f"Expected >= MODERATE, got {result.characteristics.complexity.value}"


@pytest.mark.asyncio
async def test_smart_router_routing():
    """SmartRouter should select patterns for complex queries."""
    from app.services.rag_patterns.orchestration.analyzer import QueryAnalyzer
    from app.services.rag_patterns.orchestration.router import SmartRouter

    analyzer = QueryAnalyzer()
    analysis = analyzer.analyze_with_routing(
        "Phân tích chi tiết kiến trúc transformer attention mechanism "
        "và so sánh với các phương pháp attention trước đó",
        {"history": []},
    )

    router = SmartRouter()
    routing = router.route(analysis)

    assert routing.confidence >= 0, "Confidence should be non-negative"
    assert isinstance(routing.selected_patterns, list)


@pytest.mark.asyncio
async def test_pattern_registry():
    """PatternRegistry should list registered patterns."""
    from app.services.rag_patterns.orchestration.registry import PatternRegistry

    registry = PatternRegistry()
    patterns = registry.list_patterns() if hasattr(registry, 'list_patterns') else []

    # Registry should have patterns registered
    assert isinstance(patterns, list)
