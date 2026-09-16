"""
① Dedup Cache — test DedupCache with real Redis.
Verifies: cache set/get, processing lock, TTL expiry.
"""
import pytest
import asyncio
from uuid import uuid4


@pytest.mark.asyncio
async def test_dedup_cache_miss(redis_client):
    """First query should be a cache MISS."""
    from app.services.conversation.dedup_cache import DedupCache

    if not redis_client:
        pytest.skip("Redis not available")

    cache = DedupCache(redis_client)
    user_id = uuid4()
    workspace_id = uuid4()
    query = f"test dedup miss {uuid4()}"

    result = await cache.get(user_id, workspace_id, query)
    assert result is None, "Expected cache MISS on first query"


@pytest.mark.asyncio
async def test_dedup_cache_hit(redis_client):
    """After setting, should get cache HIT."""
    from app.services.conversation.dedup_cache import DedupCache

    if not redis_client:
        pytest.skip("Redis not available")

    cache = DedupCache(redis_client)
    user_id = uuid4()
    workspace_id = uuid4()
    query = f"test dedup hit {uuid4()}"

    # Set
    await cache.set(user_id, workspace_id, query, {
        "answer": "Cached answer",
        "metadata": {"model": "test", "citations": []}
    })

    # Get
    result = await cache.get(user_id, workspace_id, query)
    assert result is not None, "Expected cache HIT after set"
    assert result["answer"] == "Cached answer"


@pytest.mark.asyncio
async def test_dedup_processing_lock(redis_client):
    """check_and_set_processing should prevent duplicate processing."""
    from app.services.conversation.dedup_cache import DedupCache

    if not redis_client:
        pytest.skip("Redis not available")

    cache = DedupCache(redis_client)
    user_id = uuid4()
    workspace_id = uuid4()
    query = f"test dedup lock {uuid4()}"

    # First call — should succeed
    try:
        assert await cache.check_and_set_processing(user_id, workspace_id, query) is True
        assert await cache.check_and_set_processing(user_id, workspace_id, query) is False

        processing_key = cache._make_key(user_id, workspace_id, query) + ":processing"
        ttl = await redis_client.ttl(processing_key)
        assert 0 < ttl <= cache.PROCESSING_TTL

        await cache.clear_processing(user_id, workspace_id, query)
        assert await cache.check_and_set_processing(user_id, workspace_id, query) is True
    finally:
        await cache.clear_processing(user_id, workspace_id, query)
