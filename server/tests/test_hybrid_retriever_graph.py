import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.core.rag import RAGService
from app.core.config import settings
from app.services.core.rag.factory import graph_workspace_namespace
from app.services.search.graph_evidence_service import GraphEvidenceResolver
from app.services.search.hybrid_retriever_service import HybridRetriever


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

    results = await retriever.retrieve("machine learning", uuid4(), top_k=5)
    assert results == []
    assert retriever.diagnostics["graph"]["status"] == "timeout"

    await asyncio.wait_for(completed.wait(), timeout=0.3)
