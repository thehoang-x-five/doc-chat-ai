"""
⑥ RAG Stream + ⑥a PromptBuilder + ⑥b Reranker.
Tests real RAGService streaming, prompt construction, and citation reranking.
"""
import pytest


@pytest.mark.asyncio
async def test_rag_service_init(db_session):
    """RAGService.get_instance should return a valid instance."""
    from app.services.core.rag import RAGService

    rag = await RAGService.get_instance(db_session)
    assert rag is not None, "RAGService should initialize"
    assert hasattr(rag, "query_stream"), "Should have query_stream method"
    assert hasattr(rag, "query"), "Should have query method"


@pytest.mark.asyncio
async def test_rag_query_stream(
    db_session,
    workspace_id,
    monkeypatch,
    deterministic_ai_manager,
):
    """query_stream should yield chunks without depending on external quota."""
    from app.services.core.rag import RAGService

    monkeypatch.setattr(
        "app.services.infrastructure.ai_providers.manager.manager",
        deterministic_ai_manager,
    )
    rag = await RAGService.get_instance(db_session)

    chunks = []
    async for chunk in rag.query_stream(
        question="Machine learning là gì?",
        workspace_id=workspace_id,
        memory_context="",
        conversation_history=[],
    ):
        chunks.append(chunk)
        if len(chunks) > 50:  # Safety limit
            break

    assert len(chunks) > 0, "Should yield at least one chunk"
    # Check that we get some text tokens
    text_chunks = [c for c in chunks if isinstance(c, str)]
    assert len(text_chunks) > 0, "Should yield text tokens"


@pytest.mark.asyncio
async def test_prompt_builder_vietnamese():
    """PromptBuilder should build vi prompt with memory context."""
    from app.services.generation.prompt_builder import PromptBuilder

    pb = PromptBuilder(language="vi")
    system_prompt, user_prompt = pb.build_rag_prompt(
        question="Transformer là gì?",
        context="Transformer là kiến trúc neural network dùng attention.",
        memory_context="User đang nghiên cứu NLP",
    )

    assert system_prompt, "Should have system prompt"
    assert isinstance(system_prompt, str)
    assert len(system_prompt) > 10, "System prompt should be substantial"


@pytest.mark.asyncio
async def test_prompt_builder_no_memory():
    """PromptBuilder should work without memory context."""
    from app.services.generation.prompt_builder import PromptBuilder

    pb = PromptBuilder(language="vi")
    system_prompt, user_prompt = pb.build_rag_prompt(
        question="Deep learning là gì?",
        context="Deep learning là nhánh con của machine learning.",
        memory_context=None,
    )

    assert system_prompt, "Should still generate system prompt"


@pytest.mark.parametrize("hybrid", [False, True])
@pytest.mark.parametrize("language", ["vi", "en"])
def test_rag_prompt_limits_absence_and_identity_inferences(hybrid, language):
    from app.services.generation.prompt_builder import PromptBuilder

    prompt, _ = PromptBuilder(language=language).build_rag_prompt(
        question="Compare sources", context="Partial excerpts", allow_general_knowledge=hybrid,
    )
    assert "not an exhaustive document audit" in prompt
    assert "An unnamed class property does not identify a specific class" in prompt
    assert "visually similar building does not establish a geolocation" in prompt


@pytest.mark.asyncio
async def test_prompt_builder_hybrid_can_supplement_missing_document_evidence():
    """Hybrid must not silently inherit the document-only RAG policy."""
    from app.services.generation.prompt_builder import PromptBuilder

    pb = PromptBuilder(language="vi")
    system_prompt, _ = pb.build_rag_prompt(
        question="Tôi muốn học deep learning",
        context="Các đoạn truy xuất hiện chỉ mô tả quy trình machine learning.",
        allow_general_knowledge=True,
    )

    assert "Học liệu + AI" not in system_prompt
    assert "không gắn nhãn AI" in system_prompt
    assert "vẫn giúp bằng giải thích khái niệm" in system_prompt
    assert "Chỉ sử dụng thông tin từ ngữ cảnh" not in system_prompt


@pytest.mark.asyncio
async def test_reranker_service():
    """RerankerService should rerank citation results."""
    from app.services.core.reranker_service import get_reranker_service
    from app.services.core.retriever_service import RetrievalResult

    reranker = get_reranker_service()
    if not reranker:
        pytest.skip("Reranker not available (sentence-transformers missing)")

    results = [
        RetrievalResult(
            chunk_id="c1", content="Transformer uses self-attention mechanism",
            score=0.8, document_id="d1", document_title="NLP Guide",
        ),
        RetrievalResult(
            chunk_id="c2", content="CNN uses convolutional layers",
            score=0.7, document_id="d1", document_title="NLP Guide",
        ),
        RetrievalResult(
            chunk_id="c3", content="Attention is all you need paper introduced transformers",
            score=0.6, document_id="d2", document_title="Papers",
        ),
        RetrievalResult(
            chunk_id="c4", content="RNN processes sequences step by step",
            score=0.5, document_id="d2", document_title="Papers",
        ),
    ]

    reranked = await reranker.rerank("transformer architecture", results, top_k=2)
    assert len(reranked) <= 2, "Should return at most top_k results"
    assert len(reranked) > 0, "Should return at least one result"


@pytest.mark.asyncio
async def test_reranker_scores_when_pool_size_equals_requested_count():
    from app.services.core.reranker_service import RerankerService
    from app.services.core.retriever_service import RetrievalResult

    class FakeModel:
        def predict(self, pairs, **kwargs):
            return [0.1, 2.0]

    reranker = RerankerService()
    reranker.model = FakeModel()
    results = [
        RetrievalResult(
            chunk_id=str(index), content=f"passage {index}", score=0.5,
            document_id="source", document_title="Source",
        )
        for index in range(2)
    ]

    ranked = await reranker.rerank("query", results, top_k=2)

    assert [item.chunk_id for item in ranked] == ["1", "0"]
