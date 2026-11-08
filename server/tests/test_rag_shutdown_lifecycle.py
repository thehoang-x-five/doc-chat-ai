"""Third-party RAG cleanup must not block eviction/shutdown without a deadline."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services.core.rag.service import RAGService


@pytest.mark.asyncio
async def test_slow_worker_is_cancelled_before_other_workers_and_stores(monkeypatch):
    monkeypatch.setattr(RAGService, "_FINALIZE_TIMEOUT_SECONDS", 0.02)
    events = []

    async def slow_worker():
        try:
            await asyncio.sleep(60)
        finally:
            events.append("cancelled_embedding")

    async def finish_llm():
        events.append("llm")

    async def finish_storage():
        events.append("storage")

    pipeline = SimpleNamespace(lightrag=SimpleNamespace(
        embedding_func=SimpleNamespace(shutdown=slow_worker),
        llm_model_func=SimpleNamespace(shutdown=finish_llm)),
        finalize_storages=finish_storage)
    await asyncio.wait_for(RAGService._finalize_pipeline(pipeline), timeout=0.5)
    assert events == ["cancelled_embedding", "llm", "storage"]


@pytest.mark.asyncio
async def test_wrapped_priority_function_is_stopped_before_storage():
    events = []

    async def stop_worker():
        events.append("worker")

    async def stop_storage():
        events.append("storage")

    pipeline = SimpleNamespace(lightrag=SimpleNamespace(
        embedding_func=SimpleNamespace(func=SimpleNamespace(shutdown=stop_worker))),
        finalize_storages=stop_storage)
    await RAGService._finalize_pipeline(pipeline)
    assert events == ["worker", "storage"]


@pytest.mark.asyncio
async def test_storage_timeout_is_explicit_and_cancels_storage_task(monkeypatch):
    monkeypatch.setattr(RAGService, "_FINALIZE_TIMEOUT_SECONDS", 0.02)
    cancelled = asyncio.Event()

    async def slow_storage():
        try:
            await asyncio.sleep(60)
        finally:
            cancelled.set()

    loop = asyncio.get_running_loop()
    started = loop.time()
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(RAGService._finalize_pipeline(
            SimpleNamespace(lightrag=None, finalize_storages=slow_storage)), timeout=0.5)
    assert cancelled.is_set()
    assert loop.time() - started < 0.4


@pytest.mark.asyncio
async def test_caller_cancellation_is_not_swallowed():
    started, cancelled = asyncio.Event(), asyncio.Event()

    async def worker():
        started.set()
        try:
            await asyncio.sleep(60)
        finally:
            cancelled.set()

    finalize = AsyncMock()
    task = asyncio.create_task(RAGService._finalize_pipeline(SimpleNamespace(
        lightrag=SimpleNamespace(embedding_func=SimpleNamespace(shutdown=worker)),
        finalize_storages=finalize)))
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert cancelled.is_set()
    finalize.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("pattern", ["auto", "hybrid"])
async def test_legacy_stream_uses_registered_hybrid_instead_of_full_query(monkeypatch, pattern):
    import app.services.core.rag.service as module

    calls = []

    async def stream(question, **kwargs):
        calls.append(question)
        yield "fixture streamed answer"

    service = object.__new__(RAGService)
    service._ensure_valid_session = AsyncMock()
    service._ensure_legacy_initialized = AsyncMock()
    service._session = object()
    service._embedding_service = object()
    service._patterns = {"hybrid": SimpleNamespace(query_stream=stream)}
    service.query = AsyncMock(side_effect=AssertionError("must not enter full query fallback"))
    monkeypatch.setattr(module, "create_retriever_wrapper", lambda *_args: object())
    result = [value async for value in service.query_stream("fixture question", pattern=pattern)]
    assert result == ["fixture streamed answer"]
    assert calls == ["fixture question"]
    service.query.assert_not_awaited()
