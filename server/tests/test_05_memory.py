"""
⑤ Memory + ⑤b Context Budget + ⑤c Latency Budget.
Tests real ParallelMemoryExecutor, MemoryCacheManager, ContextBudget, LatencyBudget.
"""
import pytest
import asyncio
from uuid import uuid4


@pytest.mark.asyncio
async def test_memory_cache_set_get(redis_client):
    """MemoryCacheManager should store and retrieve memory."""
    if not redis_client:
        pytest.skip("Redis not available")

    from app.services.conversation.memory_cache import MemoryCacheManager

    mgr = MemoryCacheManager(redis_client)
    user_id = uuid4()
    conv_id = uuid4()

    await mgr.set_memory(user_id, conv_id, "User tên là Hoàng, đang học ML")
    result = await mgr.get_memory(user_id, conv_id)
    assert result is not None, "Should retrieve cached memory"
    assert "Hoàng" in result


@pytest.mark.asyncio
async def test_memory_cache_memori(redis_client):
    """Memori context should be cacheable per query."""
    if not redis_client:
        pytest.skip("Redis not available")

    from app.services.conversation.memory_cache import MemoryCacheManager

    mgr = MemoryCacheManager(redis_client)
    user_id = uuid4()
    conv_id = uuid4()
    query = "Máy học là gì?"

    await mgr.set_memori(user_id, conv_id, query, "Facts: user thích AI, đang học Python")
    result = await mgr.get_memori(user_id, conv_id, query)
    assert result is not None


@pytest.mark.asyncio
async def test_memory_cache_keeps_complete_context_bundle(redis_client):
    """A cache hit must restore memory, semantic memory and graph context together."""
    if not redis_client:
        pytest.skip("Redis not available")

    from app.services.conversation.memory_cache import MemoryCacheManager

    mgr = MemoryCacheManager(redis_client)
    user_id = uuid4()
    conv_id = uuid4()
    query = "How does this concept relate to my learning goal?"
    await mgr.set_context_bundle(
        user_id,
        conv_id,
        query,
        memory="recent turns",
        memori="personal preference",
        graph="related concepts",
    )

    assert await mgr.get_context_bundle(user_id, conv_id, query) == {
        "memory": "recent turns",
        "memori": "personal preference",
        "graph": "related concepts",
    }
    await mgr.invalidate_conversation(conv_id, user_id=user_id)
    assert await mgr.get_context_bundle(user_id, conv_id, query) is None


@pytest.mark.asyncio
async def test_memory_cache_isolates_users_in_shared_conversation(redis_client):
    if not redis_client:
        pytest.skip("Redis not available")

    from app.services.conversation.memory_cache import MemoryCacheManager

    mgr = MemoryCacheManager(redis_client)
    first_user = uuid4()
    second_user = uuid4()
    conv_id = uuid4()
    query = "What should I study next?"
    await mgr.set_context_bundle(
        first_user,
        conv_id,
        query,
        memory="first user's private context",
        memori="",
        graph="",
    )

    assert await mgr.get_context_bundle(second_user, conv_id, query) is None
    await mgr.invalidate_conversation(conv_id)


@pytest.mark.asyncio
async def test_parallel_memory_executor(db_session, conversation_with_messages, workspace_id, user_id):
    """ParallelMemoryExecutor should run all 3 retrievers."""
    from app.services.conversation.parallel_executor import ParallelMemoryExecutor

    executor = ParallelMemoryExecutor(db_session)
    memory, memori, graph = await executor.execute_memory_recall(
        conversation_id=conversation_with_messages,
        query="Tìm tài liệu về AI",
        workspace_id=workspace_id,
        user_id=user_id,
        timeout=10.0,
        include_graph_search=True,
    )

    # At minimum, should return strings (even if empty)
    assert isinstance(memory, str)
    assert isinstance(memori, str)
    assert isinstance(graph, str)


@pytest.mark.asyncio
async def test_parallel_memory_timeout_drains_cancelled_tasks():
    """Timeout must wait for recall branches to release owned resources."""
    from app.services.conversation.parallel_executor import ParallelMemoryExecutor

    executor = ParallelMemoryExecutor(None)
    cleaned_up = []

    async def slow_branch(name):
        try:
            await asyncio.Event().wait()
        finally:
            await asyncio.sleep(0)
            cleaned_up.append(name)

    executor._get_memory_context = lambda *_args: slow_branch("memory")
    executor._get_memori_context = lambda *_args: slow_branch("memori")
    executor._get_graph_context = lambda *_args: slow_branch("graph")

    result = await executor.execute_memory_recall(
        conversation_id=uuid4(),
        query="test",
        workspace_id=uuid4(),
        user_id=uuid4(),
        timeout=0.01,
        include_graph_search=True,
    )

    assert result == ("", "", "")
    assert sorted(cleaned_up) == ["graph", "memori", "memory"]


@pytest.mark.asyncio
async def test_combined_graph_search_does_not_share_session_concurrently():
    """Vector and triplet reads on one AsyncSession must be serialized."""
    from app.services.memori.graph_search_service import GraphSearchService

    service = GraphSearchService(None)
    active = False
    order = []

    async def run_branch(name):
        nonlocal active
        assert active is False
        active = True
        order.append(f"{name}:start")
        await asyncio.sleep(0)
        order.append(f"{name}:end")
        active = False
        return []

    service._vector_search = lambda *_args: run_branch("vector")
    service._triplet_search = lambda *_args: run_branch("triplet")

    assert await service._combined_search("query", None, None, 5) == []
    assert order == [
        "vector:start",
        "vector:end",
        "triplet:start",
        "triplet:end",
    ]


@pytest.mark.asyncio
async def test_context_budget_allocation():
    """ContextBudgetManager should allocate and trim tokens."""
    from app.services.core.context_budget import get_context_budget_manager

    mgr = get_context_budget_manager(max_tokens=500)

    memory_facts = [
        "User tên là Hoàng",
        "User đang học machine learning",
        "User thích Python programming",
    ]
    history = [
        {"role": "user", "content": "Xin chào"},
        {"role": "assistant", "content": "Chào bạn! Tôi có thể giúp gì?"},
    ]

    allocated = mgr.allocate_context(
        query="Transformer architecture là gì?",
        memory_facts=memory_facts,
        retrieved_chunks=[],
        conversation_history=history,
    )

    assert allocated.total_tokens <= 500, \
        f"Should stay within budget, got {allocated.total_tokens}"
    assert allocated.total_tokens > 0, "Should allocate some tokens"


@pytest.mark.asyncio
async def test_latency_budget_allocation():
    """LatencyBudgetManager should allocate timing budgets."""
    from app.services.core.latency_budget_service import LatencyBudgetManager

    mgr = LatencyBudgetManager()
    allocation = mgr.allocate_budget(
        complexity="moderate",
        num_nodes=4,
        user_tier="free",
        node_weights={
            "guardrails": 0.1,
            "intent": 0.1,
            "rag": 0.6,
            "quality": 0.2,
        },
    )

    assert allocation.total_budget_ms > 0, "Should have a positive total budget"

    # Check budget check works
    within = mgr.check_budget(allocation, "rag", 500)
    assert isinstance(within, bool)


@pytest.mark.asyncio
async def test_retry_handler():
    """RetryHandler should retry on failure and succeed on recovery."""
    from app.services.infrastructure.retry_handler import RetryHandler

    retry = RetryHandler(max_retries=2, base_delay=0.1, max_delay=0.5)
    call_count = 0

    async def flaky_func():
        nonlocal call_count
        call_count += 1
        if call_count < 2:
            raise ConnectionError("Transient error")
        return "success"

    result = await retry.execute(flaky_func)
    assert result == "success"
    assert call_count == 2, "Should retry once before succeeding"
