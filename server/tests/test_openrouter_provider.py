"""OpenRouter free route must never dispatch a paid model."""

import json

import httpx
import pytest

from app.services.infrastructure.ai_providers.base_provider import ProviderException, RateLimitException
from app.services.infrastructure.ai_providers.openrouter import FREE_MODEL, OpenRouterProvider
from app.services.infrastructure.ai_providers.manager import AIProviderManager


@pytest.mark.asyncio
async def test_free_completion_uses_only_declared_route():
    requests = []

    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Xin chao"}}]})

    provider = OpenRouterProvider("test-key")
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        assert await provider.chat_completion([{"role": "user", "content": "Hi"}]) == "Xin chao"
        assert requests[0]["model"] == FREE_MODEL
        with pytest.raises(ProviderException, match="free route"):
            await provider.chat_completion([], model="openai/gpt-4")
        assert len(requests) == 1
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_free_stream_and_rate_limit():
    sse = 'data: {"choices":[{"delta":{"content":"Hello"},"finish_reason":null}]}\n\n'
    sse += 'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'
    sse += 'data: [DONE]\n\n'
    provider = OpenRouterProvider("test-key")
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, text=sse)))
    try:
        assert [chunk async for chunk in provider.stream_chat_completion([])] == ["Hello"]
    finally:
        await provider.close()

    provider = OpenRouterProvider("test-key")
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(429)))
    try:
        with pytest.raises(RateLimitException):
            await provider.chat_completion([])
    finally:
        await provider.close()


def test_manual_openrouter_route_requires_user_key(monkeypatch):
    from app.services.auth import user_api_key_store

    manager = AIProviderManager.__new__(AIProviderManager)
    manager.provider_configs = []
    manager.providers = {}
    manager.provider_statuses = {}
    monkeypatch.setattr(user_api_key_store, "get_user_api_key", lambda _user, provider: "key" if provider == "openrouter" else None)
    assert manager.get_specific_provider(FREE_MODEL, user_id="user") == "openrouter"
    monkeypatch.setattr(user_api_key_store, "get_user_api_key", lambda _user, _provider: None)
    assert manager.get_specific_provider(FREE_MODEL, user_id="user") is None

