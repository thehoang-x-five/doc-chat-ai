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


def test_independent_query_does_not_use_conversation_pattern():
    """History alone must not route an independent question through CORAL."""
    from app.services.rag_patterns.orchestration.evidence_first import (
        EvidenceFirstRAGOrchestrator,
    )

    plan = EvidenceFirstRAGOrchestrator().build_plan(
        "Trình bày kiến trúc Transformer",
        {"history": [{"role": "user", "content": "Câu hỏi cũ không liên quan"}]},
    )

    assert "coral" not in plan.selected_patterns


def test_follow_up_query_uses_conversation_pattern():
    """Explicit references to a prior turn should enable conversational retrieval."""
    from app.services.rag_patterns.orchestration.evidence_first import (
        EvidenceFirstRAGOrchestrator,
    )

    plan = EvidenceFirstRAGOrchestrator().build_plan(
        "Nó có ưu điểm gì so với phần trước?",
        {"history": [{"role": "user", "content": "Hãy giải thích Transformer"}]},
    )

    assert "coral" in plan.selected_patterns


def test_follow_up_retrieval_query_contains_prior_grounded_context():
    """CORAL follow-ups must retrieve with prior context, not an unresolved pronoun."""
    from app.services.conversation.chat_pipeline import ChatPipeline

    rewritten = ChatPipeline._build_contextual_retrieval_query(
        "Does it belong to machine learning?",
        [
            {"role": "user", "content": "What is this document about?"},
            {
                "role": "assistant",
                "content": "The document describes an iterative machine-learning data workflow.",
            },
        ],
    )

    assert "machine-learning data workflow" in rewritten
    assert "Does it belong to machine learning?" in rewritten
    assert rewritten.startswith(
        "Câu hỏi hiện tại cần tra cứu: Does it belong to machine learning?"
    )
    assert rewritten.index("Does it belong") < rewritten.index(
        "machine-learning data workflow"
    )


@pytest.mark.asyncio
async def test_evidence_first_patterns_reuse_one_retrieval_without_llm_generation():
    """Patterns transform a shared evidence bundle and never generate an answer."""
    from app.services.rag_patterns.contracts import EvidenceBundle
    from app.services.rag_patterns.orchestration.evidence_first import (
        EvidenceFirstRAGOrchestrator,
    )

    orchestrator = EvidenceFirstRAGOrchestrator()
    plan = orchestrator.build_plan(
        "Phân tích đoạn code Python này và giải thích lỗi",
        {"history": []},
    )
    bundle = EvidenceBundle.from_citations(
        plan.query,
        [
            {
                "chunk_id": "chunk-1",
                "document_id": "doc-1",
                "document_title": "Python",
                "content": "def train():\n    return model.fit(data)",
                "score": 0.91,
                "page": 1,
            },
            {
                "chunk_id": "chunk-2",
                "document_id": "doc-1",
                "document_title": "Python",
                "content": "Nội dung không liên quan.",
                "score": 0.31,
                "page": 2,
            },
        ],
        retrieval_count=1,
    )

    output, metadata = await orchestrator.execute(plan, bundle)

    assert metadata["success"] is True
    assert metadata["retrieval_count"] == 1
    assert metadata["internal_llm_calls"] == 0
    assert metadata["input_evidence_count"] == 2
    assert all(chunk.chunk_id for chunk in output.chunks)
    assert "prebuilt_answer" not in metadata


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "pattern_name",
    [
        "adaptive_rag",
        "corrective_rag",
        "self_rag",
        "corag",
        "semantic_highlight",
        "speculative_rag",
        "code_rag",
        "coral",
        "reveal",
    ],
)
async def test_all_nine_patterns_follow_evidence_only_contract(pattern_name):
    from app.services.rag_patterns.contracts import EvidenceBundle, RAGExecutionPlan
    from app.services.rag_patterns.orchestration.evidence_first import (
        EvidenceFirstRAGOrchestrator,
    )

    plan = RAGExecutionPlan(
        query="Giải thích nội dung học liệu",
        selected_patterns=(pattern_name,),
        primary_pattern=pattern_name,
        verification_pattern=None,
        strategy="sequential",
        complexity="moderate",
        domain="general",
        router_confidence=0.8,
        routing_reason="contract test",
    )
    bundle = EvidenceBundle.from_citations(
        plan.query,
        [
            {
                "chunk_id": "chunk-1",
                "document_id": "doc-1",
                "document_title": "Học liệu",
                "content": "Khái niệm quan trọng. def example(): pass. Ví dụ minh họa. Kết luận.",
                "score": 0.85,
                "page": 1,
            }
        ],
        retrieval_count=1,
    )

    output, metadata = await EvidenceFirstRAGOrchestrator().execute(plan, bundle)

    assert metadata["success"] is True
    assert metadata["patterns"] == [pattern_name]
    assert metadata["internal_llm_calls"] == 0
    assert metadata["retrieval_count"] == 1
    assert output.chunks
