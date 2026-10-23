import asyncio
from unittest.mock import AsyncMock, Mock
from datetime import datetime
from types import SimpleNamespace

import pytest

from app.models.enums import ProviderName, ProviderStatus
from app.services.infrastructure.ai_providers.manager import (
    AIProviderManager,
    _record_observed_model_result,
    current_model_used,
    normalize_requested_model,
)
from app.services.infrastructure.ai_providers.base_provider import ProviderException, QuotaExceededException
from app.services.infrastructure.ai_providers.cloudcode import CloudCodeProvider


def test_auto_model_sentinel_uses_provider_rotation():
    assert normalize_requested_model("auto") is None
    assert normalize_requested_model("Auto") is None
    assert normalize_requested_model(" AUTO ") is None


@pytest.mark.asyncio
async def test_auto_completion_and_stream_work_on_python_310(monkeypatch):
    from app.services.infrastructure.ai_providers import manager as service

    class Provider:
        model = "working-model"

        async def chat_completion(self, messages, model=None, **kwargs):
            return "OK"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            yield "OK"

    monkeypatch.delattr(asyncio, "timeout", raising=False)
    monkeypatch.setattr(service, "_record_observed_model_result", AsyncMock())
    manager = AIProviderManager.__new__(AIProviderManager)
    manager.cached_provider = None
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = lambda **kwargs: [ProviderName.CLOUDCODE]
    manager._get_provider_for_request = lambda name, **kwargs: (Provider(), False)

    answer, _, model = await manager.generate_completion([{"role": "user", "content": "Hi"}])
    assert (answer, model) == ("OK", "working-model")
    assert [chunk async for chunk in manager.stream_chat_completion(
        [{"role": "user", "content": "Hi"}]
    )] == ["OK"]


@pytest.mark.asyncio
async def test_runtime_observation_records_only_scoped_model_outcomes(monkeypatch):
    from app.services.infrastructure.ai_providers import provider_availability

    record = AsyncMock()
    monkeypatch.setattr(provider_availability, "record_model_runtime_status", record)
    await _record_observed_model_result(ProviderName.GEMINI, "gemini-pro", "user-1", ProviderException("HTTP 429"))
    record.assert_awaited_once_with("user-1", "gemini", "gemini-pro", "rate_limited")
    record.reset_mock()

    await _record_observed_model_result(ProviderName.GEMINI, "gemini-flash", "user-1")
    record.assert_awaited_once_with("user-1", "gemini", "gemini-flash", "available")
    record.reset_mock()

    await _record_observed_model_result(ProviderName.CLOUDCODE, "gemini-flash", "user-1", ProviderException("HTTP 429"))
    record.assert_not_awaited()


@pytest.mark.asyncio
async def test_provider_setup_failure_preserves_original_error():
    manager = AIProviderManager.__new__(AIProviderManager)
    manager._periodic_health_check = AsyncMock()
    manager.get_specific_provider = lambda *_args, **_kwargs: ProviderName.GEMINI
    manager._get_provider_for_request = Mock(side_effect=ProviderException("Provider setup failed"))

    with pytest.raises(ProviderException, match="Provider setup failed"):
        await manager.generate_completion(
            [{"role": "user", "content": "Hi"}], model="gemini-3.6-flash", user_id="user-1"
        )


@pytest.mark.asyncio
async def test_byok_success_observation_uses_requested_model_not_provider_context(monkeypatch):
    from app.services.infrastructure.ai_providers import manager as manager_module

    class Provider:
        model = "gemini-default"

        async def chat_completion(self, messages, model=None, **kwargs):
            current_model_used.set("unrelated-model")
            return "answer"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            current_model_used.set("unrelated-model")
            yield "answer"

    record = AsyncMock()
    monkeypatch.setattr(manager_module, "_record_observed_model_result", record)
    manager = AIProviderManager.__new__(AIProviderManager)
    manager._periodic_health_check = AsyncMock()
    manager.get_specific_provider = lambda *_args, **_kwargs: ProviderName.GEMINI
    manager._get_provider_for_request = lambda *_args, **_kwargs: (Provider(), False)

    await manager.generate_completion(
        [{"role": "user", "content": "Hi"}], model="gemini-3.6-flash", user_id="user-1"
    )
    assert [chunk async for chunk in manager.stream_chat_completion(
        [{"role": "user", "content": "Hi"}], model="gemini-3.6-flash", user_id="user-1"
    )] == ["answer"]
    assert record.await_count == 2
    for call in record.await_args_list:
        assert call.args[1] == "gemini-3.6-flash"


def test_specific_model_is_preserved():
    assert normalize_requested_model(" claude-sonnet-4-6 ") == "claude-sonnet-4-6"
    assert normalize_requested_model(None) is None
    assert normalize_requested_model("  ") is None


def test_groq_vision_route_matches_current_catalog():
    manager = AIProviderManager.__new__(AIProviderManager)
    manager.provider_configs = []
    manager.providers = {ProviderName.GROQ: object()}
    manager.provider_statuses = {}
    assert manager.get_specific_provider("qwen/qwen3.8-27b") == ProviderName.GROQ
    assert manager.get_specific_provider("qwen/qwen3.6-27b") is None


def test_removed_gemini_pro_api_route_cannot_be_selected(monkeypatch):
    from app.services.auth import user_api_key_store

    monkeypatch.setattr(user_api_key_store, "get_user_api_key", lambda *_args, **_kwargs: "configured-key")
    manager = AIProviderManager.__new__(AIProviderManager)
    manager.provider_configs = []
    manager.providers = {}
    manager.provider_statuses = {}

    assert manager.get_specific_provider("gemini-3.1-pro-preview", user_id="user-1") is None
    assert manager.get_specific_provider("gemini-3.6-flash", user_id="user-1") == ProviderName.GEMINI


@pytest.mark.asyncio
async def test_cloudcode_without_accounts_raises_before_stream_output():
    provider = CloudCodeProvider.__new__(CloudCodeProvider)
    provider._ensure_initialized = AsyncMock()
    provider._manager = SimpleNamespace(list_accounts=lambda: [])
    with pytest.raises(ProviderException, match="No Cloud Code accounts"):
        _ = [chunk async for chunk in provider.stream_chat_completion([{"role": "user", "content": "Hi"}])]


@pytest.mark.asyncio
async def test_auto_stream_skips_empty_chunks_and_tries_next_provider():
    class EmptyProvider:
        model = "empty"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            yield ""

    class WorkingProvider:
        model = "working"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            yield "answer"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager.cached_provider = None
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = lambda **kwargs: [ProviderName.CLOUDCODE, ProviderName.GROQ]
    manager._get_provider_for_request = lambda name, **kwargs: (
        EmptyProvider() if name == ProviderName.CLOUDCODE else WorkingProvider(), False
    )
    chunks = [chunk async for chunk in manager.stream_chat_completion([{"role": "user", "content": "Hi"}])]
    assert chunks == ["answer"]
    assert manager.cached_provider == ProviderName.GROQ


@pytest.mark.asyncio
async def test_missing_cloudcode_account_does_not_disable_provider_for_other_users():
    class MissingAccountProvider:
        model = "cloudcode-auto"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            raise ProviderException("No Cloud Code accounts available")
            yield "unreachable"

    class WorkingProvider:
        model = "openai/gpt-oss-120b"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            yield "answer"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager.cached_provider = None
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = lambda **kwargs: [ProviderName.CLOUDCODE, ProviderName.GROQ]
    manager._get_provider_for_request = lambda name, **kwargs: (
        MissingAccountProvider() if name == ProviderName.CLOUDCODE else WorkingProvider(), False
    )
    manager._mark_provider_error = Mock()
    chunks = [chunk async for chunk in manager.stream_chat_completion([{"role": "user", "content": "Hi"}])]
    assert chunks == ["answer"]
    manager._mark_provider_error.assert_not_called()


@pytest.mark.asyncio
async def test_strict_stream_error_does_not_poison_shared_provider():
    class FailingProvider:
        model = "openai/gpt-oss-120b"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            raise ProviderException("model unavailable")
            yield "unreachable"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager._periodic_health_check = AsyncMock()
    manager.get_specific_provider = lambda model, **kwargs: ProviderName.GROQ
    manager._get_provider_for_request = lambda name, **kwargs: (FailingProvider(), False)
    manager._mark_provider_error = Mock()
    with pytest.raises(ProviderException, match="model unavailable"):
        _ = [chunk async for chunk in manager.stream_chat_completion(
            [{"role": "user", "content": "Hi"}], model="openai/gpt-oss-120b"
        )]
    manager._mark_provider_error.assert_not_called()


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
async def test_auto_completion_deadline_cancels_slow_provider_without_fallback(monkeypatch):
    from app.services.infrastructure.ai_providers import manager as service

    clock = [0.0]
    # Isolate the manager's budget clock from CPU/logging delays before dispatch.
    # anyio still performs real cancellation while the provider is awaiting.
    monkeypatch.setattr(service, "time", SimpleNamespace(monotonic=lambda: clock[0]))

    class SlowProvider:
        model = "slow"

        async def chat_completion(self, messages, model=None, **kwargs):
            if model is None:
                try:
                    await asyncio.Event().wait()
                finally:
                    clock[0] = 0.006
            return "late"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = lambda **kwargs: [ProviderName.CLOUDCODE, ProviderName.GROQ]
    attempted = []

    def provider_for_request(name, **kwargs):
        attempted.append(name)
        return SlowProvider(), False

    manager._get_provider_for_request = provider_for_request
    monkeypatch.setattr(service, "AUTO_PROVIDER_DEADLINE_SECONDS", 0.005)

    with pytest.raises(ProviderException, match="deadline exceeded"):
        await manager.generate_completion([{"role": "user", "content": "Hi"}])
    assert attempted == [ProviderName.CLOUDCODE]

    manager.get_specific_provider = lambda model, **kwargs: ProviderName.CLOUDCODE
    answer, _, _ = await manager.generate_completion(
        [{"role": "user", "content": "Hi"}], model="gemini-3.1-flash-lite"
    )
    assert answer == "late"


@pytest.mark.asyncio
async def test_auto_deadline_also_covers_periodic_health_check(monkeypatch):
    from app.services.infrastructure.ai_providers import manager as service

    async def slow_health():
        await asyncio.sleep(0.05)

    manager = AIProviderManager.__new__(AIProviderManager)
    manager._periodic_health_check = AsyncMock(side_effect=slow_health)
    monkeypatch.setattr(service, "AUTO_PROVIDER_DEADLINE_SECONDS", 0.005)

    with pytest.raises(ProviderException, match="deadline exceeded"):
        await manager.generate_completion([{"role": "user", "content": "Hi"}])


@pytest.mark.asyncio
async def test_auto_stream_deadline_only_applies_before_first_chunk(monkeypatch):
    from app.services.infrastructure.ai_providers import manager as service

    class SlowFirstToken:
        model = "slow"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            await asyncio.Event().wait()
            yield "late"

    class SlowSecondToken:
        model = "working"

        async def stream_chat_completion(self, messages, model=None, **kwargs):
            yield "first"
            await asyncio.sleep(0.025)
            yield "second"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager.cached_provider = None
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = lambda **kwargs: [ProviderName.CLOUDCODE]
    provider = SlowFirstToken()
    manager._get_provider_for_request = lambda name, **kwargs: (provider, False)
    # Keep scheduler delays outside the provider from consuming a 5ms fixture
    # budget. AnyIO still exercises real cancellation of the first-token wait.
    monkeypatch.setattr(service, "time", SimpleNamespace(monotonic=lambda: 0.0))
    monkeypatch.setattr(service, "AUTO_PROVIDER_DEADLINE_SECONDS", 0.02)

    with pytest.raises(ProviderException, match="deadline exceeded"):
        _ = [chunk async for chunk in manager.stream_chat_completion([{"role": "user", "content": "Hi"}])]

    provider = SlowSecondToken()
    assert [chunk async for chunk in manager.stream_chat_completion(
        [{"role": "user", "content": "Hi"}]
    )] == ["first", "second"]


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
