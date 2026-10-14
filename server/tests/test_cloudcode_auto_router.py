from types import SimpleNamespace
from unittest.mock import AsyncMock
from datetime import timedelta

import httpx
import pytest

from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    CloudCodeAccount,
    CloudCodeProviderManager,
    CloudCodeResponse,
    GoogleToken,
    ModelQuota,
    _auto_model_candidates,
    _auto_route_tier,
    _auto_task_profile,
    cloudcode_upstream_id,
)
from app.services.infrastructure.ai_providers.manager import AIProviderManager
from app.api.v1.models import CLOUDCODE_MODELS
from app.models.enums import ProviderName
from app.services.infrastructure.ai_providers.base_provider import ProviderException
from app.utils.time import utc_now


def _account(account_id: str, quotas: dict[str, float]) -> CloudCodeAccount:
    return CloudCodeAccount(
        id=account_id,
        email=f"{account_id}@example.com",
        name=account_id,
        token=GoogleToken(
            access_token="token",
            refresh_token="refresh",
            expires_in=3600,
            expiry_timestamp=4_102_444_800,
            email=f"{account_id}@example.com",
            project_id="project",
        ),
        quotas={name: ModelQuota(name=name, percentage=quota) for name, quota in quotas.items()},
    )


def test_auto_tiers_are_rules_not_catalog_scores():
    short = [{"role": "user", "content": "Explain this briefly"}]
    document = [{"role": "user", "content": "Summarize this document"}]
    complex_request = [{"role": "user", "content": "Verify contradictory claims across sources"}]

    assert _auto_route_tier(short, "text") == "fast"
    assert _auto_route_tier(document, "text") == "balanced"
    assert _auto_route_tier(complex_request, "text") == "capable"
    assert _auto_route_tier([{"role": "user", "content": "Đối chiếu các nguồn"}], "text") == "capable"
    assert _auto_route_tier(short, "text", "Use [Source 1] citation.") == "balanced"
    assert _auto_route_tier(short, "code") == "balanced"
    assert _auto_route_tier(complex_request, "code") == "capable"
    assert _auto_route_tier([
        {"role": "system", "content": "Answer with [Source 1] citation."},
        {"role": "user", "content": "What is X?"},
    ], "text") == "balanced"
    assert _auto_model_candidates(short, "text")[0] == "gemini-3.1-flash-lite"
    assert _auto_model_candidates(complex_request, "text")[0] == "claude-opus-4-6-thinking"
    assert all("-image" not in model for model in _auto_model_candidates(short, "text"))


def test_auto_classifies_task_and_uses_only_real_upstream_ids():
    code = [{"role": "user", "content": "Debug this Python function"}]
    profile = _auto_task_profile(code, "code")
    assert (profile.task, profile.tier, profile.difficulty) == ("coding", "balanced", 0.55)
    assert _auto_model_candidates(code, "code")[0] == "claude-sonnet-4-6"
    assert _auto_task_profile([{"role": "user", "content": "Solve this equation"}], "text").task == "math"
    assert _auto_task_profile([{"role": "user", "content": [{"type": "image_url"}]}], "image_analysis").task == "vision"
    for model in _auto_model_candidates([{"role": "user", "content": "Hi"}], "text"):
        assert cloudcode_upstream_id(model) == model


@pytest.mark.parametrize("question", [
    "Prove that the sequence converges.",
    "Debug this race condition.",
    "So sánh hai tài liệu này.",
])
def test_short_but_hard_questions_use_capable_tier(question):
    assert _auto_route_tier([{"role": "user", "content": question}], "text") == "capable"


def test_greeting_stays_fast_even_with_document_context_absent():
    assert _auto_route_tier([{"role": "user", "content": "Xin chào"}], "text") == "fast"


def test_every_published_cloudcode_model_resolves_to_its_advertised_upstream(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    for definition in CLOUDCODE_MODELS:
        display_id = definition["id"]
        assert manager.resolve_model(display_id) == cloudcode_upstream_id(display_id)


@pytest.mark.asyncio
async def test_auto_prefers_observed_fast_account_only_with_enough_samples(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    slow = _account("slow", {"gemini-3.1-flash-lite": 100})
    fast = _account("fast", {"gemini-3.1-flash-lite": 100})
    model = "gemini-3.1-flash-lite"
    slow.model_usage[model] = {"requests": 3, "failures": 0, "success_latency_ms": 9000}
    fast.model_usage[model] = {"requests": 3, "failures": 0, "success_latency_ms": 900}
    manager._accounts_for_request = lambda: [slow, fast]
    assert (await manager._get_best_account(model_candidates=(model,)))[0].id == "fast"
    fast.model_usage[model]["requests"] = 2
    assert (await manager._get_best_account(model_candidates=(model,)))[0].id == "slow"


def test_new_catalog_model_routes_to_cloudcode_when_selected_explicitly():
    manager = AIProviderManager.__new__(AIProviderManager)
    manager.provider_configs = []
    manager.providers = {ProviderName.CLOUDCODE: object()}
    manager.provider_statuses = {}
    assert manager.get_specific_provider("claude-opus-5-5-high") is None
    assert manager.get_specific_provider("gemini-3.8-flash-low") == ProviderName.CLOUDCODE
    assert manager.get_specific_provider("gemini-3.6-flash-high") == ProviderName.CLOUDCODE
    assert manager.get_specific_provider("gemini-3.5-flash-lite") == ProviderName.CLOUDCODE
    for retired in ("gpt-4", "claude-3-sonnet", "claude-sonnet-4-5", "gemini-2.5-pro"):
        assert manager.get_specific_provider(retired) is None


def test_no_speculative_or_cross_vendor_aliases_remain_in_runtime(tmp_path):
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        MODEL_PRIORITY, MODEL_ROUTES, MODEL_RUNTIME_SPECS,
    )

    assert not any("5-5" in model for model in (*MODEL_PRIORITY, *MODEL_ROUTES, *MODEL_RUNTIME_SPECS))
    assert not any(model.startswith("gpt-") for model in MODEL_ROUTES)
    assert not any(model.startswith(("gemini-2.5", "claude-3-", "claude-sonnet-4-5")) for model in MODEL_ROUTES)
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("only-reported", {"gemini-3.1-flash-lite": 100})
    assert {row["name"] for row in manager.get_available_models([account])} == {"gemini-3.1-flash-lite"}


@pytest.mark.asyncio
async def test_auto_selection_respects_scope_quota_and_rotates_model(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    permitted = _account("permitted", {
        "gemini-3.1-flash-lite": 100,
        "gemini-3.5-flash-extra-low": 90,
        "claude-opus-4-6-thinking": 100,
    })
    hidden = _account("hidden", {"gemini-3.1-flash-lite": 100})
    manager._accounts = {permitted.id: permitted, hidden.id: hidden}
    manager._accounts_for_request = lambda: [permitted]
    candidates = _auto_model_candidates([{"role": "user", "content": "Hi"}], "text")

    first, first_model = await manager._get_best_account(model_candidates=candidates)
    second, second_model = await manager._get_best_account(
        model_candidates=candidates, excluded_pairs={(first.id, first_model)}
    )

    assert first.id == second.id == "permitted"
    assert first_model == "gemini-3.1-flash-lite"
    assert second_model == "gemini-3.5-flash-extra-low"
    assert (await manager._get_best_account("claude-opus-4-6-thinking", allow_model_fallback=False))[1] == "claude-opus-4-6-thinking"


@pytest.mark.asyncio
async def test_auto_completion_falls_back_to_different_model_on_503(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("permitted", {
        "gemini-3.1-flash-lite": 100,
        "gemini-3.5-flash-extra-low": 90,
    })
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    models_called = []

    async def generate_content(**kwargs):
        models_called.append(kwargs["model"])
        if len(models_called) == 1:
            return CloudCodeResponse(success=False, error="HTTP 503: temporarily unavailable")
        return CloudCodeResponse(success=True, content="answer")

    manager._client = SimpleNamespace(generate_content=generate_content)
    result = await manager.generate(
        [{"role": "user", "content": "Explain briefly"}],
        max_retries=2,
        auto_fallback=True,
    )

    assert result.success
    assert result.model == "gemini-3.5-flash-extra-low"
    assert models_called == ["gemini-3.1-flash-lite", "gemini-3.5-flash-extra-low"]
    assert account.get_model_quota("gemini-3.1-flash-lite") == 100


@pytest.mark.asyncio
async def test_auto_completion_can_recover_after_two_model_429s(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    models = ("gemini-3.1-flash-lite", "gemini-3.5-flash-extra-low", "gemini-pro-agent")
    account = _account("permitted", {name: 100 for name in models})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    called = []

    async def generate_content(**kwargs):
        called.append(kwargs["model"])
        if len(called) < 3:
            return CloudCodeResponse(success=False, error="HTTP 429 RESOURCE_EXHAUSTED")
        return CloudCodeResponse(success=True, content="ok")

    manager._client = SimpleNamespace(generate_content=generate_content)
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=3)

    assert result.success and result.content == "ok"
    assert called == list(models)


@pytest.mark.asyncio
async def test_auto_stream_can_recover_after_two_model_429s(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    models = ("gemini-3.1-flash-lite", "gemini-3.5-flash-extra-low", "gemini-pro-agent")
    account = _account("permitted", {name: 100 for name in models})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    called = []

    def handler(request):
        import json
        model = json.loads(request.content)["model"]
        called.append(model)
        if len(called) < 3:
            return httpx.Response(429, text="RESOURCE_EXHAUSTED")
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    try:
        chunks = [chunk async for chunk in manager.stream_generate(
            [{"role": "user", "content": "Hi"}], max_retries=3,
        )]
    finally:
        await client.aclose()

    assert chunks == ["ok"] and called == list(models)


@pytest.mark.asyncio
async def test_model_specific_403_blocks_only_that_account_model_and_preserves_quota(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    first_model = "gemini-3.1-flash-lite"
    second_model = "gemini-3.5-flash-extra-low"
    account = _account("permitted", {first_model: 100, second_model: 90})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    called = []

    async def generate_content(**kwargs):
        called.append(kwargs["model"])
        if kwargs["model"] == first_model:
            return CloudCodeResponse(success=False, error="HTTP 403: permission denied for model")
        return CloudCodeResponse(success=True, content="ok")

    manager._client = SimpleNamespace(generate_content=generate_content)
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=2)
    assert result.success and called == [first_model, second_model]
    assert account.is_available
    assert account.quotas[first_model].percentage == 100
    assert account.is_model_access_blocked(first_model)
    assert account.has_quota_for_model(second_model)
    reloaded = CloudCodeProviderManager(tmp_path)
    assert await reloaded.load_accounts() == 1
    assert reloaded.list_accounts()[0].is_model_access_blocked(first_model)


@pytest.mark.asyncio
async def test_subscription_403_blocks_account_instead_of_one_model(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("subscription", {"gemini-3.1-flash-lite": 100})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._client = SimpleNamespace(generate_content=AsyncMock(return_value=CloudCodeResponse(
        success=False, error="HTTP 403: SUBSCRIPTION_REQUIRED: valid license missing",
    )))
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=1)
    assert not result.success
    assert account.is_forbidden
    assert not account.is_model_access_blocked("gemini-3.1-flash-lite")


@pytest.mark.asyncio
async def test_ambiguous_403_cools_account_without_permanent_ban(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("ambiguous", {"gemini-3.1-flash-lite": 100})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._client = SimpleNamespace(generate_content=AsyncMock(return_value=CloudCodeResponse(
        success=False, error="HTTP 403: forbidden",
    )))
    result = await manager.generate([{"role": "user", "content": "Hi"}], max_retries=1)
    assert not result.success
    assert not account.is_forbidden and not account.is_available
    assert not account.is_model_access_blocked("gemini-3.1-flash-lite")


@pytest.mark.asyncio
async def test_model_specific_stream_403_body_rotates_before_output(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    first_model = "gemini-3.1-flash-lite"
    second_model = "gemini-3.5-flash-extra-low"
    account = _account("stream-access", {first_model: 100, second_model: 90})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    called = []

    def handler(request):
        import json
        model = json.loads(request.content)["model"]
        called.append(model)
        if model == first_model:
            return httpx.Response(403, text="Permission denied for model")
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    try:
        chunks = [chunk async for chunk in manager.stream_generate(
            [{"role": "user", "content": "Hi"}], max_retries=2,
        )]
    finally:
        await client.aclose()
    assert chunks == ["ok"] and called == [first_model, second_model]
    assert account.is_available and account.is_model_access_blocked(first_model)
    account.model_usage[first_model]["access_blocked_until"] = (utc_now() - timedelta(seconds=1)).isoformat()
    assert account.has_quota_for_model(first_model)


@pytest.mark.asyncio
async def test_model_specific_sse_error_event_rotates_before_output(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    first_model = "gemini-3.1-flash-lite"
    second_model = "gemini-3.5-flash-extra-low"
    account = _account("event-access", {first_model: 100, second_model: 90})
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    await manager._save_account(account, allow_create=True)
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    called = []

    def handler(request):
        import json
        model = json.loads(request.content)["model"]
        called.append(model)
        if model == first_model:
            return httpx.Response(200, text=(
                'data: {"error":{"code":403,"message":"Permission denied for model"}}\n\n'
            ))
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    try:
        chunks = [chunk async for chunk in manager.stream_generate(
            [{"role": "user", "content": "Hi"}], max_retries=2,
        )]
    finally:
        await client.aclose()
    assert chunks == ["ok"] and called == [first_model, second_model]
    assert account.is_available and account.is_model_access_blocked(first_model)


@pytest.mark.asyncio
async def test_auto_rejects_when_only_unscoped_accounts_have_quota(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    manager._accounts = {"hidden": _account("hidden", {"gemini-3.1-flash-lite": 100})}
    manager._accounts_for_request = lambda: []
    with pytest.raises(RuntimeError, match="No eligible"):
        await manager._get_best_account(model_candidates=("gemini-3.1-flash-lite",))


@pytest.mark.asyncio
@pytest.mark.parametrize("error_after_token", [False, True])
async def test_auto_stream_switches_model_only_before_first_token(tmp_path, error_after_token):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account("permitted", {
        "gemini-3.1-flash-lite": 100,
        "gemini-3.5-flash-extra-low": 90,
    })
    manager._accounts = {account.id: account}
    manager._accounts_for_request = lambda: [account]
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    requested_models = []

    def handler(request):
        import json

        model = json.loads(request.content)["model"]
        requested_models.append(model)
        if model == "gemini-3.1-flash-lite":
            if error_after_token:
                return httpx.Response(200, text=(
                    'data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n'
                    'data: {"error":{"code":503,"message":"unavailable"}}\n\n'
                ))
            return httpx.Response(503, text="temporarily unavailable")
        return httpx.Response(200, text=(
            'data: {"response":{"candidates":[{"content":{"parts":[{"text":"fallback"}]}}]}}\n\n'
        ))

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    manager._client = SimpleNamespace(
        _get_client=AsyncMock(return_value=client),
        _convert_messages_to_gemini=lambda _messages: [],
        _extract_content=lambda payload: payload["response"]["candidates"][0]["content"]["parts"][0]["text"],
    )
    chunks = []
    try:
        if error_after_token:
            with pytest.raises(ProviderException, match="after output started"):
                async for chunk in manager.stream_generate(
                    [{"role": "user", "content": "Explain briefly"}], max_retries=2
                ):
                    chunks.append(chunk)
            assert chunks == ["ok"]
            assert set(requested_models) == {"gemini-3.1-flash-lite"}
        else:
            chunks = [chunk async for chunk in manager.stream_generate(
                [{"role": "user", "content": "Explain briefly"}], max_retries=2
            )]
            assert chunks == ["fallback"]
            assert requested_models[-1] == "gemini-3.5-flash-extra-low"
    finally:
        await client.aclose()
