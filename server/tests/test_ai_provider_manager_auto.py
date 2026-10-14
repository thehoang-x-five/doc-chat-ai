from types import SimpleNamespace
from unittest.mock import AsyncMock
from datetime import datetime

import pytest

from app.models.enums import ProviderName, ProviderStatus
from app.services.infrastructure.ai_providers.manager import (
    AIProviderManager,
    current_model_used,
    normalize_requested_model,
)
from app.services.infrastructure.ai_providers.base_provider import QuotaExceededException
from app.services.infrastructure.ai_providers.deepseek import DeepSeekProvider, canonical_deepseek_model


def test_auto_model_sentinel_uses_provider_rotation():
    assert normalize_requested_model("auto") is None
    assert normalize_requested_model("Auto") is None
    assert normalize_requested_model(" AUTO ") is None


def test_specific_model_is_preserved():
    assert normalize_requested_model(" claude-sonnet-4-6 ") == "claude-sonnet-4-6"
    assert normalize_requested_model(None) is None
    assert normalize_requested_model("  ") is None


@pytest.mark.asyncio
async def test_legacy_deepseek_ids_use_current_upstream_models(monkeypatch):
    assert canonical_deepseek_model("deepseek-chat") == "deepseek-flash"
    assert normalize_requested_model("deepseek-reasoner") == "deepseek-v4-pro"
    response = SimpleNamespace(status_code=200, json=lambda: {
        "choices": [{"message": {"content": "ok"}}]
    })
    post = AsyncMock(return_value=response)
    monkeypatch.setattr(DeepSeekProvider, "_create_client", lambda self: setattr(self, "client", SimpleNamespace(post=post)))
    provider = DeepSeekProvider("test-key", "https://api.deepseek.com/v1", "deepseek-chat")

    assert provider.model == "deepseek-flash"
    assert await provider.chat_completion([{"role": "user", "content": "hi"}]) == "ok"
    assert post.call_args.kwargs["json"]["model"] == "deepseek-flash"
    assert await provider.chat_completion([{"role": "user", "content": "hi"}], model="deepseek-reasoner") == "ok"
    assert post.call_args.kwargs["json"]["model"] == "deepseek-v4-pro"


@pytest.mark.asyncio
@pytest.mark.parametrize("second_key_funded", [True, False])
async def test_deepseek_insufficient_balance_rotates_keys(monkeypatch, second_key_funded):
    attempts = []
    clients = []

    def create_client(provider):
        index = provider.current_key_index

        async def post(_url, **_kwargs):
            attempts.append(index)
            if index == 1 and second_key_funded:
                return SimpleNamespace(status_code=200, json=lambda: {"choices": [{"message": {"content": "ok"}}]})
            return SimpleNamespace(status_code=402, text="error", json=lambda: {"error": {"message": "Insufficient Balance"}})

        client = SimpleNamespace(post=post, aclose=AsyncMock())
        clients.append(client)
        provider.client = client

    monkeypatch.setattr(DeepSeekProvider, "_create_client", create_client)
    provider = DeepSeekProvider("empty-key,second-key", "https://api.deepseek.com/v1", "deepseek-flash")
    try:
        if second_key_funded:
            assert await provider.chat_completion([{"role": "user", "content": "hi"}]) == "ok"
        else:
            with pytest.raises(QuotaExceededException, match="Insufficient Balance"):
                await provider.chat_completion([{"role": "user", "content": "hi"}])
        assert attempts == [0, 1]
        clients[0].aclose.assert_awaited_once()
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_auto_completion_returns_cloudcode_runtime_model():
    class FakeCloudCodeProvider:
        model = "cloudcode-auto"

        async def chat_completion(self, messages, model=None, **kwargs):
            assert model is None
            current_model_used.set("claude-opus-runtime")
            return "answer"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager.cached_provider = None
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = lambda **kwargs: [ProviderName.CLOUDCODE]
    manager._get_provider_for_request = (
        lambda provider_name, **kwargs: (FakeCloudCodeProvider(), False)
    )

    answer, provider, model = await manager.generate_completion(
        [{"role": "user", "content": "hello"}],
        model="auto",
    )

    assert answer == "answer"
    assert provider == ProviderName.CLOUDCODE
    assert model == "claude-opus-runtime"
    assert current_model_used.get() == "claude-opus-runtime"


@pytest.mark.asyncio
async def test_cloudcode_quota_error_does_not_disable_whole_provider():
    class RateLimitedCloudCode:
        model = "cloudcode-auto"

        async def chat_completion(self, messages, model=None, **kwargs):
            raise QuotaExceededException("HTTP 429 for one account-model")

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            raise QuotaExceededException("HTTP 429 for one account-model")
            yield "unreachable"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager.cached_provider = None
    manager.provider_statuses = {
        ProviderName.CLOUDCODE: ProviderStatus(
            name=ProviderName.CLOUDCODE,
            available=True,
            last_check=datetime.now(),
        ),
    }
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = lambda **kwargs: [ProviderName.CLOUDCODE]
    manager._get_provider_for_request = (
        lambda provider_name, **kwargs: (RateLimitedCloudCode(), False)
    )
    with pytest.raises(Exception):
        await manager.generate_completion([{"role": "user", "content": "hi"}])
    status = manager.provider_statuses[ProviderName.CLOUDCODE]
    assert status.available and not status.quota_exceeded

    with pytest.raises(Exception):
        _ = [chunk async for chunk in manager.stream_chat_completion(
            [{"role": "user", "content": "hi"}]
        )]
    assert status.available and not status.quota_exceeded
