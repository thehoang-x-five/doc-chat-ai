import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.core.rag import RAGService
from app.core.config import settings
from app.services.core.rag.factory import graph_workspace_namespace
from app.services.search.graph_evidence_service import GraphEvidenceResolver
from app.services.search.hybrid_retriever_service import BM25Index, HybridRetriever


def test_hybrid_candidate_pool_is_deep_but_bounded_for_agent_reranking():
    assert HybridRetriever._candidate_pool_size(1) == 20
    assert HybridRetriever._candidate_pool_size(8) == 40
    assert HybridRetriever._candidate_pool_size(12) == 60
    assert HybridRetriever._candidate_pool_size(20) == 60


def test_cross_encoder_cannot_drop_top_lexical_evidence():
    lexical = [
        SimpleNamespace(chunk_id=uuid4(), artifact_id=None, bm25_rank=rank)
        for rank in (1, 2, 3)
    ]
    semantic = [
        SimpleNamespace(chunk_id=uuid4(), artifact_id=None, bm25_rank=None)
        for _ in range(4)
    ]

    selected = HybridRetriever._preserve_lexical_results(
        [*lexical, *semantic],
        semantic,
        top_k=4,
    )

    assert len(selected) == 4
    assert {item.chunk_id for item in lexical}.issubset(
        {item.chunk_id for item in selected}
    )


def test_bm25_fallback_tokenizer_removes_unicode_punctuation(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def import_without_underthesea(name, *args, **kwargs):
        if name == "underthesea":
            raise ImportError
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_underthesea)
    index = BM25Index(session=None)

    assert index.tokenize("Adam, tối ưu; learning-rate.") == [
        "adam",
        "tối",
        "ưu",
        "learning",
        "rate",
    ]


@pytest.mark.asyncio
async def test_bm25_tokenizes_each_chunk_only_once_per_query(monkeypatch):
    chunks = [
        type("ChunkRow", (), {
            "id": uuid4(),
            "document_id": uuid4(),
            "document_title": "Doc A",
            "content": "Adam uses momentum and bias correction.",
            "page_start": 1,
            "page_end": 1,
            "section_title": None,
            "source_metadata": {},
        })(),
        type("ChunkRow", (), {
            "id": uuid4(),
            "document_id": uuid4(),
            "document_title": "Doc B",
            "content": "SGD uses a learning rate.",
            "page_start": 2,
            "page_end": 2,
            "section_title": None,
            "source_metadata": {},
        })(),
    ]
    index = BM25Index(session=None)
    index._get_chunks = AsyncMock(return_value=chunks)
    real_tokenize = index.tokenize
    calls = []

    def tracked_tokenize(value):
        calls.append(value)
        return real_tokenize(value)

    monkeypatch.setattr(index, "tokenize", tracked_tokenize)

    results = await index.search(
        "Adam momentum bias correction learning rate",
        workspace_id=uuid4(),
    )

    assert results
    assert calls == [
        "Adam momentum bias correction learning rate",
        chunks[0].content,
        chunks[1].content,
    ]


def test_postgres_fts_query_is_bounded_and_uses_or_semantics():
    query = " ".join(f"term{index}" for index in range(50))

    value = BM25Index._fts_websearch_query(query)

    assert value.count(" OR ") == BM25Index.FTS_MAX_TERMS - 1
    assert '"term0" OR "term1"' in value
    assert "term49" not in value


@pytest.mark.asyncio
async def test_bm25_prefers_indexed_postgres_fts(monkeypatch):
    expected = [object()]
    index = BM25Index(session=object())
    indexed = AsyncMock(return_value=expected)
    fallback = AsyncMock(return_value=[])
    monkeypatch.setattr(index, "_search_postgres_fts", indexed)
    monkeypatch.setattr(index, "_search_python", fallback)
    workspace_id = uuid4()
    document_ids = [uuid4()]

    results = await index.search(
        "Adam optimizer",
        workspace_id=workspace_id,
        document_ids=document_ids,
    )

    assert results == expected
    indexed.assert_awaited_once_with(
        query="Adam optimizer",
        workspace_id=workspace_id,
        top_k=10,
        document_ids=document_ids,
    )
    fallback.assert_not_awaited()


@pytest.mark.asyncio
async def test_graph_search_requests_text_context_without_intermediate_answer(monkeypatch):
    graph_service = AsyncMock()
    graph_service.graph_query_data.return_value = {
        "status": "success",
        "data": {"chunks": []},
    }
    resolver = AsyncMock(return_value=[])

    monkeypatch.setattr(RAGService, "_initialized", True)
    monkeypatch.setattr(
        RAGService,
        "get_instance",
        AsyncMock(return_value=graph_service),
    )
    monkeypatch.setattr(GraphEvidenceResolver, "resolve", resolver)

    retriever = object.__new__(HybridRetriever)
    workspace_id = uuid4()
    results = await retriever._graph_search("machine learning", workspace_id, 10)

    assert results == []
    graph_service.graph_query_data.assert_awaited_once_with(
        question="machine learning",
        workspace_id=workspace_id,
        mode="hybrid",
        top_k=10,
        chunk_top_k=10,
        max_entity_tokens=3000,
        max_relation_tokens=4000,
        max_total_tokens=9000,
        enable_rerank=False,
    )
    resolver.assert_awaited_once()


def test_graph_workspace_namespace_is_stable_and_isolated():
    first = uuid4()
    second = uuid4()

    assert graph_workspace_namespace(str(first)) == f"ws_{first.hex}"
    assert graph_workspace_namespace(str(second)) == f"ws_{second.hex}"
    assert graph_workspace_namespace(str(first)) != graph_workspace_namespace(str(second))


def test_graph_evidence_similarity_prefers_source_overlap():
    source = "Machine learning gồm thu thập dữ liệu, tiền xử lý và xây dựng mô hình."
    matching = "Tiền xử lý dữ liệu và xây dựng mô hình machine learning."
    unrelated = "Mạng máy tính sử dụng giao thức để truyền dữ liệu."

    assert GraphEvidenceResolver._content_similarity(source, matching) > 0.5
    assert GraphEvidenceResolver._content_similarity(source, unrelated) < 0.5


@pytest.mark.asyncio
async def test_graph_timeout_keeps_warmup_running(monkeypatch):
    completed = asyncio.Event()
    retriever = object.__new__(HybridRetriever)
    retriever.enable_hyde = False
    retriever.graph_weight = 1.0
    retriever.vector_weight = 1.0
    retriever.bm25_weight = 1.0
    retriever.diagnostics = {}

    async def slow_graph(*args, **kwargs):
        # Runtime keeps a 50ms minimum shield window so storage callbacks are
        # not cancelled immediately even when a lower test budget is injected.
        await asyncio.sleep(0.08)
        completed.set()
        return []

    monkeypatch.setattr(settings, "HYBRID_GRAPH_SEARCH_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(retriever, "_graph_search", slow_graph)
    monkeypatch.setattr(retriever, "_vector_search", AsyncMock(return_value=[]))
    monkeypatch.setattr(retriever, "_bm25_search", AsyncMock(return_value=[]))

    results = await retriever.retrieve(
        "machine learning",
        uuid4(),
        top_k=5,
        use_visual=False,
        use_table=False,
    )
    assert results == []
    assert retriever.diagnostics["graph"]["status"] == "timeout"

    await asyncio.wait_for(completed.wait(), timeout=0.3)
