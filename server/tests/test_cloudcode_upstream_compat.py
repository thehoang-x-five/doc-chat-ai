import hashlib
import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    CLOUDCODE_FALLBACK_URLS,
    CLOUDCODE_USER_AGENT,
    CloudCodeAccount,
    CloudCodeClient,
    CloudCodeProviderManager,
    CloudCodeResponse,
    GoogleToken,
    ModelQuota,
    _build_generation_config,
    _stream_payload_error,
)
from app.utils.time import utc_now


def _client(handler):
    service = CloudCodeClient()
    service._http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return service


def _token():
    return GoogleToken(
        access_token="test-token",
        refresh_token="refresh-token",
        expires_in=3600,
        expiry_timestamp=4_102_444_800,
        email="test@example.com",
        project_id="test-project",
        google_id="test-google-subject",
        email_verified=True,
    )


@pytest.mark.asyncio
async def test_upstream_identity_matches_hub_for_metadata_and_generation():
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith(":loadCodeAssist"):
            return httpx.Response(200, json={"cloudaicompanionProject": "test-project"})
        return httpx.Response(200, json={"response": {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}})

    service = _client(handler)
    try:
        assert await service.fetch_project_id("token") == "test-project"
        result = await service.generate_content(
            "token", "gemini-pro-agent", [{"role": "user", "content": "hi"}],
            project_id="test-project",
        )
    finally:
        await service.close()

    assert result.success
    assert len(requests) == 2
    assert requests[0].url.path.endswith(":loadCodeAssist")
    assert json.loads(requests[0].content) == {"metadata": {"ideType": "ANTIGRAVITY"}}
    assert json.loads(requests[1].content)["project"] == "test-project"
    assert CLOUDCODE_USER_AGENT.startswith("antigravity/hub/2.17.0 ")
    for request in requests:
        assert request.headers["user-agent"] == CLOUDCODE_USER_AGENT
        assert "x-client-version" not in request.headers
        assert "x-client-name" not in request.headers
    assert json.loads(requests[1].content)["userAgent"] == CLOUDCODE_USER_AGENT


@pytest.mark.asyncio
async def test_project_lookup_never_uses_model_catalog_or_placeholder():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"models": {"gemini-3.1-flash-lite": {}}})

    service = _client(handler)
    try:
        with pytest.raises(ValueError, match="project ID"):
            await service.fetch_project_id("token")
    finally:
        await service.close()
    assert len(requests) == 1
    assert requests[0].url.path.endswith(":loadCodeAssist")


@pytest.mark.asyncio
@pytest.mark.parametrize("probe_success", (True, False))
async def test_quota_refresh_repairs_project_but_requires_live_success_to_unblock(tmp_path, probe_success):
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="one", email="one@example.com", name="One", token=_token(),
        quotas={"gemini-3.1-flash-lite": ModelQuota(name="gemini-3.1-flash-lite", percentage=70)},
        is_forbidden=True,
    )
    account.token.project_id = "cloudcode-default"
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)
    manager._client.fetch_project_id = AsyncMock(return_value="real-project")
    manager._client.fetch_quota = AsyncMock(return_value={
        "gemini-3.1-flash-lite": ModelQuota(name="gemini-3.1-flash-lite", percentage=80)
    })
    manager._client.generate_content = AsyncMock(return_value=CloudCodeResponse(
        success=probe_success, content="OK" if probe_success else None,
        error=None if probe_success else "403 SUBSCRIPTION_REQUIRED",
    ))

    assert await manager.refresh_account_quota(account.id)
    manager._client.fetch_quota.assert_awaited_once_with("test-token", "real-project")
    assert manager._client.generate_content.await_args.kwargs["project_id"] == "real-project"
    assert account.token.project_id == "real-project"
    assert account.is_forbidden is not probe_success
    reloaded = CloudCodeProviderManager(tmp_path)
    await reloaded.load_accounts()
    restored = reloaded.list_accounts()[0]
    assert restored.token.project_id == "real-project"
    assert restored.is_forbidden is not probe_success
    await manager.close()
    await reloaded.close()


@pytest.mark.asyncio
async def test_quota_refresh_does_not_probe_healthy_account(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(id="one", email="one@example.com", name="One", token=_token())
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)
    manager._client.fetch_project_id = AsyncMock(return_value="real-project")
    manager._client.fetch_quota = AsyncMock(return_value={
        "gemini-3.1-flash-lite": ModelQuota(name="gemini-3.1-flash-lite", percentage=80)
    })
    manager._client.generate_content = AsyncMock()

    assert await manager.refresh_account_quota(account.id)
    manager._client.generate_content.assert_not_awaited()
    await manager.close()


@pytest.mark.asyncio
async def test_probe_timeout_keeps_account_blocked_but_preserves_refreshed_quota(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="one", email="one@example.com", name="One", token=_token(), is_forbidden=True,
    )
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)
    manager._client.fetch_project_id = AsyncMock(return_value="real-project")
    manager._client.fetch_quota = AsyncMock(return_value={
        "gemini-3.1-flash-lite": ModelQuota(name="gemini-3.1-flash-lite", percentage=80)
    })
    manager._client.generate_content = AsyncMock(side_effect=TimeoutError("probe timeout"))

    assert await manager.refresh_account_quota(account.id)
    assert account.is_forbidden
    assert account.token.project_id == "real-project"
    reloaded = CloudCodeProviderManager(tmp_path)
    await reloaded.load_accounts()
    assert reloaded.list_accounts()[0].is_forbidden
    await manager.close()
    await reloaded.close()


@pytest.mark.asyncio
async def test_relink_existing_account_repairs_project_without_losing_owner(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="one", email="test@example.com", name="One", token=_token(),
        owner_id="original-owner", is_forbidden=True,
    )
    account.id = hashlib.sha256(account.email.encode()).hexdigest()[:12]
    account.token.project_id = "cloudcode-default"
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)
    manager._client.fetch_project_id = AsyncMock(return_value="real-project")
    manager._client.fetch_quota = AsyncMock(return_value={
        "gemini-3.1-flash-lite": ModelQuota(name="gemini-3.1-flash-lite", percentage=80)
    })
    manager._client.generate_content = AsyncMock(return_value=CloudCodeResponse(success=True, content="OK"))

    with pytest.raises(PermissionError, match="belongs to another user"):
        await manager.add_account_from_google_token(_token(), owner_id="different-owner")
    manager._client.fetch_project_id.assert_not_awaited()
    manager._client.fetch_quota.assert_not_awaited()
    reloaded = CloudCodeProviderManager(tmp_path)
    await reloaded.load_accounts()
    unchanged = reloaded.list_accounts()[0]
    assert unchanged.owner_id == "original-owner"
    assert unchanged.token.project_id == "cloudcode-default"
    await reloaded.close()

    linked = await manager.add_account_from_google_token(_token(), owner_id="original-owner")
    assert linked.token.project_id == "real-project"
    assert linked.owner_id == "original-owner"
    assert not linked.is_forbidden
    await manager.close()


@pytest.mark.asyncio
async def test_legacy_placeholder_is_repaired_before_generation(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(id="one", email="one@example.com", name="One", token=_token())
    account.token.project_id = "cloudcode-default"
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)
    manager._client.fetch_project_id = AsyncMock(return_value="real-project")

    assert await manager._ensure_fresh_token(account) == "test-token"
    assert account.token.project_id == "real-project"
    manager._client.fetch_project_id.assert_awaited_once_with("test-token")
    reloaded = CloudCodeProviderManager(tmp_path)
    await reloaded.load_accounts()
    assert reloaded.list_accounts()[0].token.project_id == "real-project"
    await manager.close()
    await reloaded.close()


@pytest.mark.asyncio
async def test_unresolved_legacy_project_is_not_sent_as_default(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(id="one", email="one@example.com", name="One", token=_token())
    account.token.project_id = "cloudcode-default"
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)
    manager._client.fetch_project_id = AsyncMock(side_effect=ValueError("Cloud Code did not return a project ID"))
    with pytest.raises(ValueError, match="project ID"):
        await manager._ensure_fresh_token(account)
    await manager.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", (400, 403, 429))
async def test_nonstream_does_not_try_other_endpoints_for_client_or_account_errors(status):
    urls = []

    def handler(request):
        urls.append(str(request.url))
        return httpx.Response(status, json={"error": {"message": "rate limited"}})

    service = _client(handler)
    try:
        result = await service.generate_content("token", "gemini-pro-agent", [{"role": "user", "content": "hi"}])
    finally:
        await service.close()

    assert not result.success
    assert len(urls) == 1
    assert urls[0].startswith(CLOUDCODE_FALLBACK_URLS[0])


@pytest.mark.asyncio
@pytest.mark.parametrize("status", (404, 408, 503))
async def test_nonstream_falls_back_only_on_endpoint_errors(status):
    urls = []

    def handler(request):
        urls.append(str(request.url))
        if len(urls) == 1:
            return httpx.Response(status, text="endpoint unavailable")
        return httpx.Response(200, json={"response": {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}})

    service = _client(handler)
    try:
        result = await service.generate_content("token", "gemini-pro-agent", [{"role": "user", "content": "hi"}])
    finally:
        await service.close()

    assert result.success and result.content == "ok"
    assert len(urls) == 2
    assert urls[1].startswith(CLOUDCODE_FALLBACK_URLS[1])


@pytest.mark.asyncio
async def test_nonstream_http_200_error_payload_is_failure():
    service = _client(lambda _: httpx.Response(200, json={"error": {"code": 429, "message": "slow down"}}))
    try:
        result = await service.generate_content("token", "gemini-pro-agent", [{"role": "user", "content": "hi"}])
    finally:
        await service.close()
    assert not result.success
    assert "429" in result.error
    assert result.content is None


@pytest.mark.asyncio
async def test_account_metadata_falls_back_on_503_but_not_429():
    urls = []

    def handler(request):
        urls.append(str(request.url))
        if len(urls) == 1:
            return httpx.Response(503, text="unavailable")
        return httpx.Response(200, json={"models": {"gemini-3.8-flash-low": {"quotaInfo": {"remainingFraction": 0.7}}}})

    service = _client(handler)
    try:
        quotas = await service.fetch_quota("token")
    finally:
        await service.close()
    assert len(urls) == 2
    assert quotas["gemini-3.8-flash-low"].percentage == 70

    urls.clear()

    def rate_limited(request):
        urls.append(str(request.url))
        return httpx.Response(429, text="limited")

    service = _client(rate_limited)
    try:
        assert await service.fetch_quota("token") == {}
    finally:
        await service.close()
    assert len(urls) == 1


@pytest.mark.asyncio
async def test_missing_quota_fraction_does_not_advertise_new_model():
    service = _client(lambda _: httpx.Response(200, json={"models": {"gemini-3.8-flash-low": {}}}))
    try:
        quotas = await service.fetch_quota("token")
    finally:
        await service.close()
    assert quotas["gemini-3.8-flash-low"].percentage == 0


class FragmentedStream(httpx.AsyncByteStream):
    def __init__(self, payload):
        self.payload = payload

    async def __aiter__(self):
        for byte in self.payload:
            yield bytes((byte,))


@pytest.mark.asyncio
async def test_sse_decodes_split_utf8_and_rejects_error_payload():
    service = CloudCodeClient()
    good = json.dumps({"response": {"candidates": [{"content": {"parts": [{"text": "Tiếng Việt"}]}}]}}, ensure_ascii=False)
    response = httpx.Response(200, stream=FragmentedStream(f"data: {good}\n\ndata: [DONE]\n\n".encode()))
    assert await service._handle_stream_response(response) == "Tiếng Việt"
    assert _stream_payload_error({"response": {"error": {"status": "RESOURCE_EXHAUSTED", "message": "quota"}}})

    failed = httpx.Response(200, stream=FragmentedStream(b'data: {"error":{"code":429,"message":"quota"}}\n\n'))
    with pytest.raises(Exception, match="429: quota"):
        await service._handle_stream_response(failed)


@pytest.mark.asyncio
async def test_stream_does_not_fallback_on_429_and_fails_empty_success(tmp_path):
    urls = []

    def handler(request):
        urls.append(str(request.url))
        return httpx.Response(429, text="temporarily limited")

    manager = CloudCodeProviderManager(tmp_path)
    manager._client = _client(handler)
    account = SimpleNamespace(id="one", email="one@example.com", token=_token())
    manager._get_best_account = AsyncMock(return_value=(account, "gemini-pro-agent"))
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._mark_generation_failure = AsyncMock(return_value=False)
    manager._record_account_request = AsyncMock()
    try:
        with pytest.raises(Exception):
            async for _ in manager.stream_generate([{"role": "user", "content": "hi"}], max_retries=1, auto_fallback=False):
                pass
    finally:
        await manager._client.close()
    assert len(urls) == 1


@pytest.mark.asyncio
async def test_stream_http_200_error_event_is_not_rendered_or_retried_as_endpoint(tmp_path):
    urls = []

    def handler(request):
        urls.append(str(request.url))
        return httpx.Response(200, text='data: {"error":{"code":429,"message":"quota"}}\n\n')

    manager = CloudCodeProviderManager(tmp_path)
    manager._client = _client(handler)
    account = SimpleNamespace(id="one", email="one@example.com", token=_token())
    manager._get_best_account = AsyncMock(return_value=(account, "gemini-pro-agent"))
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._mark_generation_failure = AsyncMock(return_value=False)
    manager._record_account_request = AsyncMock()
    chunks = []
    try:
        with pytest.raises(Exception):
            async for chunk in manager.stream_generate([{"role": "user", "content": "hi"}], max_retries=1, auto_fallback=False):
                chunks.append(chunk)
    finally:
        await manager._client.close()
    assert chunks == []
    assert len(urls) == 1
    manager._mark_generation_failure.assert_awaited_once()


@pytest.mark.asyncio
async def test_stream_endpoint_503_falls_back_before_first_token(tmp_path):
    urls = []

    def handler(request):
        urls.append(str(request.url))
        if len(urls) == 1:
            return httpx.Response(503, text="endpoint unavailable")
        return httpx.Response(200, text='data: {"response":{"candidates":[{"content":{"parts":[{"text":"ok"}]}}]}}\n\n')

    manager = CloudCodeProviderManager(tmp_path)
    manager._client = _client(handler)
    account = SimpleNamespace(
        id="one", email="one@example.com", token=_token(),
        update_quota_after_use=lambda *args, **kwargs: None,
    )
    manager._get_best_account = AsyncMock(return_value=(account, "gemini-pro-agent"))
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._record_account_request = AsyncMock()
    try:
        chunks = [chunk async for chunk in manager.stream_generate(
            [{"role": "user", "content": "hi"}], max_retries=1, auto_fallback=False
        )]
    finally:
        await manager._client.close()
    assert chunks == ["ok"]
    assert len(urls) == 2
    assert urls[1].startswith(CLOUDCODE_FALLBACK_URLS[1])


@pytest.mark.asyncio
async def test_generic_429_gets_short_cooldown_without_disabling_account(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="one",
        email="one@example.com",
        name="One",
        token=_token(),
        quotas={"gemini-pro-agent": ModelQuota(name="gemini-pro-agent", percentage=75)},
    )
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)
    assert await manager._mark_generation_failure(account, "gemini-pro-agent", "HTTP 429 RESOURCE_EXHAUSTED")
    assert account.disabled_until is None
    assert account.quotas["gemini-pro-agent"].reset_time < utc_now() + timedelta(seconds=15)


@pytest.mark.asyncio
async def test_generic_429_rotates_through_bounded_account_attempts(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    accounts = [
        SimpleNamespace(id=str(index), email=f"{index}@example.com", is_available=True, token=_token())
        for index in range(3)
    ]
    manager._accounts_for_request = lambda: accounts
    manager._get_best_account = AsyncMock(side_effect=[
        *((account, "gemini-pro-agent") for account in accounts),
        RuntimeError("No eligible Cloud Code model/account remains"),
    ])
    manager._ensure_fresh_token = AsyncMock(return_value="token")
    manager._client.generate_content = AsyncMock(return_value=CloudCodeResponse(
        success=False, error="HTTP 429 RESOURCE_EXHAUSTED",
    ))
    manager._mark_generation_failure = AsyncMock(return_value=True)
    manager._record_account_request = AsyncMock()

    result = await manager.generate(
        [{"role": "user", "content": "hi"}], max_retries=5, auto_fallback=True
    )

    assert not result.success
    assert manager._client.generate_content.await_count == 3
    assert manager._get_best_account.await_count == 4


def test_new_model_settings_are_bounded_and_catalog_is_quota_gated(tmp_path):
    from app.api.v1.models import CLOUDCODE_MODELS, _cloudcode_catalog_for_accounts

    listed = {row["id"] for row in CLOUDCODE_MODELS}
    assert "gemini-3.8-flash-tiered" not in listed
    assert "claude-sonnet-5-5-high" not in listed
    assert "gemini-3.8-flash-low" not in listed
    assert _build_generation_config("gemini-3.8-flash-low", 2000, 0)["maxOutputTokens"] == 2000

    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="one",
        email="one@example.com",
        name="One",
        token=_token(),
        quotas={"gemini-3.8-flash-low": ModelQuota(name="gemini-3.8-flash-low", percentage=80)},
    )
    assert "gemini-3.8-flash-low" in {row["id"] for row in _cloudcode_catalog_for_accounts([account])}
    names = {row["name"] for row in manager.get_available_models([account]) if row["accounts_with_quota"]}
    assert "gemini-3.8-flash-low" in names
    assert "claude-sonnet-5-5-high" not in names
