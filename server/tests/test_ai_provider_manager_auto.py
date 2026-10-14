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


def test_auto_model_sentinel_uses_provider_rotation():
    assert normalize_requested_model("auto") is None
    assert normalize_requested_model("Auto") is None
    assert normalize_requested_model(" AUTO ") is None


def test_specific_model_is_preserved():
    assert normalize_requested_model(" claude-sonnet-4-6 ") == "claude-sonnet-4-6"
    assert normalize_requested_model(None) is None
    assert normalize_requested_model("  ") is None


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
