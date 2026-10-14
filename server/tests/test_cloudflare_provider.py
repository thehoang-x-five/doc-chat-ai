import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import HTTPException

from app.api.v1 import apikeys
from app.services.auth import user_api_key_store as store
from app.services.infrastructure.ai_providers import provider_availability as availability
from app.services.infrastructure.ai_providers import manager as manager_module
from app.services.infrastructure.ai_providers.cloudflare import (
    CLOUDFLARE_MODELS, CLOUDFLARE_SUPPORTED_MODELS, CloudflareProvider, cloudflare_base_url,
)
from app.services.infrastructure.ai_providers.base_provider import ProviderException, RateLimitException


ACCOUNT = "a" * 32
MODEL = "@cf/meta/llama-3.1-8b-instruct"
LARGE_MODEL = "@cf/qwen/qwen3-30b-a3b-fp8"


@pytest.fixture
def isolated_store(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "_api_keys_file", tmp_path / "keys.json")
    monkeypatch.setattr(store, "_api_keys_lock_file", tmp_path / "keys.lock")
    monkeypatch.setattr(store, "_user_api_keys", {})
    monkeypatch.setattr(store, "_api_keys_mtime_ns", 0)
    availability.PROVIDER_PROBE_CACHE.clear()
    yield
    availability.PROVIDER_PROBE_CACHE.clear()


@pytest.mark.parametrize("account", ["", "short", "x" * 32, "../" + "a" * 32, "a" * 33])
def test_cloudflare_requires_safe_account_id(account, isolated_store):
    with pytest.raises(ValueError):
        store.save_user_api_key("user", "cloudflare", "token", account_id=account)
    with pytest.raises(ProviderException):
        cloudflare_base_url(account)


def test_cloudflare_credentials_are_encrypted_isolated_and_account_bound(isolated_store):
    store.save_user_api_key("u1", "cloudflare", "first-token", account_id=ACCOUNT)
    store.save_user_api_key("u1", "cloudflare", "second-token", account_id=ACCOUNT)
    assert store.get_user_api_key("u1", "cloudflare", require_valid=False) == "second-token,first-token"
    assert store.get_user_api_key("u2", "cloudflare", require_valid=False) is None
    assert "first-token" not in store._api_keys_file.read_text()
    store.save_user_api_key("u1", "cloudflare", "third-token", account_id="b" * 32)
    assert store.get_user_api_key("u1", "cloudflare", require_valid=False) == "third-token"
    store.set_user_api_key_validity("u1", "cloudflare", True, expected_keys="third-token", expected_account_id=ACCOUNT)
    assert store.get_user_api_key("u1", "cloudflare") is None
    store.set_user_api_key_validity("u1", "cloudflare", True, expected_keys="third-token", expected_account_id="b" * 32)
    assert store.get_user_api_key("u1", "cloudflare") == "third-token"


@pytest.mark.asyncio
async def test_cloudflare_key_api_rejects_missing_account_and_deepseek(isolated_store):
    user = SimpleNamespace(id="user")
    for provider in ("deepseek", "cloudflare"):
        with pytest.raises(HTTPException) as exc:
            await apikeys.save_api_key(apikeys.SaveApiKeyRequest(provider=provider, api_key="key"), user)
        assert exc.value.status_code == 400


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [200, 401, 403, 429, 500])
async def test_cloudflare_probe_uses_scoped_search_and_shared_key_catalog_state(monkeypatch, isolated_store, code):
    calls = []

    def respond(request):
        calls.append(request)
        name = request.url.params["search"]
        return httpx.Response(code, json={"success": code == 200, "result": [{"name": name}]})

    original = httpx.AsyncClient
    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(respond), **kw))
    store.save_user_api_key("user", "cloudflare", "secret", account_id=ACCOUNT)
    checked = await apikeys.test_api_key("cloudflare", SimpleNamespace(id="user"))
    rows = await apikeys.get_api_keys(SimpleNamespace(id="user"), refresh=False)
    row = next(r for r in rows if r.provider == "cloudflare")
    assert row.accountId == ACCOUNT
    assert row.status == checked.status == ("listed" if code == 200 else "invalid_key" if code in (401, 403) else "check_failed")
    assert row.isValid is checked.valid
    assert "secret" not in row.model_dump_json()
    assert all(f"/accounts/{ACCOUNT}/ai/models/search" in str(r.url) for r in calls)
    assert all(r.headers["Authorization"] == "Bearer secret" for r in calls)
    assert len(calls) == (len(CLOUDFLARE_SUPPORTED_MODELS) if code == 200 else 1)


@pytest.mark.asyncio
async def test_cloudflare_cache_is_bound_to_account_id(monkeypatch):
    probe = AsyncMock(return_value=availability.ProviderProbe(frozenset({MODEL}), "listed", True))
    monkeypatch.setattr(availability, "_probe_keys", probe)
    availability.PROVIDER_PROBE_CACHE.clear()
    await availability.probe_provider_keys("u", "cloudflare", "key", account_id=ACCOUNT)
    await availability.probe_provider_keys("u", "cloudflare", "key", account_id="b" * 32)
    assert probe.await_count == 2
    availability.PROVIDER_PROBE_CACHE.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [401, 403, 402, 429])
async def test_cloudflare_completion_rotates_tokens_and_preserves_model_limits(code):
    calls = []

    def respond(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(code, json={"error": "denied"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "answer"}}], "usage": {"prompt_tokens": 8, "completion_tokens": 2}})

    provider = CloudflareProvider("bad,good", cloudflare_base_url(ACCOUNT), MODEL)
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
    try:
        result = await provider.chat_completion([{"role": "user", "content": "hello"}], model=LARGE_MODEL, max_tokens=321)
        assert result == "answer"
        assert [r.headers["Authorization"] for r in calls] == ["Bearer bad", "Bearer good"]
        assert json.loads(calls[-1].content)["model"] == LARGE_MODEL
        assert json.loads(calls[-1].content)["max_tokens"] == 321
    finally:
        await provider.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("tail", ["done", "error", "truncated", "malformed"])
async def test_cloudflare_native_stream_never_rotates_after_output(tail):
    calls = []

    def respond(request):
        calls.append(request)
        event = json.dumps({"choices": [{"delta": {"content": "xin chao"}}]})
        endings = {"done": "data: [DONE]\n\n", "error": 'data: {"error":{"message":"denied"}}\n\n', "truncated": "", "malformed": "data: nope\n\n"}
        return httpx.Response(200, text=f"data: {event}\n\n{endings[tail]}")

    provider = CloudflareProvider("first,second", cloudflare_base_url(ACCOUNT), MODEL)
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
    chunks = []
    try:
        async def collect():
            async for chunk in provider.stream_chat_completion([{"role": "user", "content": "hello"}]):
                chunks.append(chunk)
        if tail == "done":
            await collect()
        else:
            with pytest.raises(ProviderException):
                await collect()
        assert chunks == ["xin chao"]
        assert len(calls) == 1
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_cloudflare_auto_chooses_only_reported_models_and_manual_is_strict(monkeypatch):
    monkeypatch.setattr(availability, "get_provider_probe", AsyncMock(return_value=availability.ProviderProbe(frozenset({LARGE_MODEL}), "listed", True)))
    assert await manager_module._select_cloudflare_model(None, "user") == LARGE_MODEL
    with pytest.raises(ProviderException):
        await manager_module._select_cloudflare_model(MODEL, "user")
    with pytest.raises(ProviderException):
        await manager_module._select_cloudflare_model(None, None)
    manager = manager_module.AIProviderManager.__new__(manager_module.AIProviderManager)
    manager.provider_configs = []
    assert manager.get_specific_provider("deepseek-flash") is None


@pytest.mark.asyncio
async def test_cloudflare_exhausted_rate_limit_is_not_an_empty_success():
    provider = CloudflareProvider("key", cloudflare_base_url(ACCOUNT), MODEL)
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(429)))
    try:
        with pytest.raises(RateLimitException):
            await provider.chat_completion([])
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_cloudflare_request_provider_uses_only_explicit_users_account(isolated_store):
    store.save_user_api_key("owner", "cloudflare", "owner-token", account_id=ACCOUNT)
    store.set_user_api_key_validity("owner", "cloudflare", True)
    manager = manager_module.AIProviderManager.__new__(manager_module.AIProviderManager)
    manager.provider_configs = []
    manager.providers = {}
    provider, temporary = manager._get_provider_for_request("cloudflare", user_id="owner")
    try:
        assert temporary
        assert provider.base_url == cloudflare_base_url(ACCOUNT)
        assert provider.api_keys == ["owner-token"]
        assert manager._get_provider_for_request("cloudflare", user_id="other-user") == (None, False)
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_cloudflare_stream_rotates_before_output_and_decodes_split_utf8():
    calls = []
    wire = ('data: ' + json.dumps({"choices": [{"delta": {"content": "Tiếng Việt"}}]}, ensure_ascii=False) + '\n\ndata: [DONE]\n\n').encode()

    class SplitStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            for byte in wire:
                yield bytes([byte])

    def respond(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(429)
        return httpx.Response(200, stream=SplitStream())

    provider = CloudflareProvider("first,second", cloudflare_base_url(ACCOUNT), MODEL)
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
    try:
        assert [chunk async for chunk in provider.stream_chat_completion([])] == ["Tiếng Việt"]
        assert len(calls) == 2
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_cloudflare_successful_list_with_no_supported_models_does_not_invent_access(monkeypatch):
    original = httpx.AsyncClient
    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(
        lambda _: httpx.Response(200, json={"success": True, "result": [{"name": "@cf/unrelated/model"}]})
    ), **kw))
    result = await availability.probe_provider_keys("empty-list", "cloudflare", "token", account_id=ACCOUNT, refresh=True)
    assert result.key_valid
    assert result.status == "listed"
    assert result.model_ids == frozenset()


@pytest.mark.asyncio
@pytest.mark.parametrize("data", [[], {"success": False}, {"choices": []}])
async def test_cloudflare_malformed_or_error_payload_fails_closed(data):
    provider = CloudflareProvider("key", cloudflare_base_url(ACCOUNT), MODEL)
    await provider.client.aclose()
    provider.client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=data)))
    try:
        with pytest.raises(ProviderException):
            await provider.chat_completion([])
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_hyde_uses_scoped_provider_manager_with_original_deadline(monkeypatch):
    import asyncio
    from app.services.search.hybrid_retriever_service import HybridRetriever

    calls = []
    generate = AsyncMock(return_value=("hypothesis", "cloudflare", MODEL))
    monkeypatch.setattr(manager_module, "get_ai_provider_manager", lambda: SimpleNamespace(generate_completion=generate))
    original = asyncio.wait_for

    async def bounded(awaitable, timeout):
        calls.append(timeout)
        assert manager_module.current_user_id.get() == "hyde-user"
        return await original(awaitable, timeout=timeout)

    monkeypatch.setattr(asyncio, "wait_for", bounded)
    retriever = HybridRetriever.__new__(HybridRetriever)
    retriever.query_expander = None
    token = manager_module.current_user_id.set("hyde-user")
    try:
        await retriever._init_query_expander()
        assert await retriever.query_expander._llm_generate("prompt") == "hypothesis"
        assert calls == [10.0]
        generate.assert_awaited_once_with([{"role": "user", "content": "prompt"}], temperature=0.7, max_tokens=300)
    finally:
        manager_module.current_user_id.reset(token)


@pytest.mark.asyncio
async def test_cloudflare_snapshot_never_mixes_token_and_account_on_rotation(monkeypatch, isolated_store):
    store.save_user_api_key("owner", "cloudflare", "old-token", account_id=ACCOUNT)
    store.set_user_api_key_validity("owner", "cloudflare", True)
    read = store.get_user_provider_credentials

    def rotate_after_snapshot(*args, **kwargs):
        snapshot = read(*args, **kwargs)
        store.save_user_api_key("owner", "cloudflare", "new-token", account_id="b" * 32)
        return snapshot

    monkeypatch.setattr(store, "get_user_provider_credentials", rotate_after_snapshot)
    manager = manager_module.AIProviderManager.__new__(manager_module.AIProviderManager)
    manager.provider_configs = []
    manager.providers = {}
    provider, temporary = manager._get_provider_for_request("cloudflare", user_id="owner")
    try:
        assert temporary
        assert provider.base_url == cloudflare_base_url(ACCOUNT)
        assert provider.api_keys == ["old-token"]
        assert read("owner", "cloudflare", require_valid=False) == ("new-token", "b" * 32)
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_cloudflare_partial_model_search_denial_is_not_quota(monkeypatch):
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(200, json={"success": True, "result": []}) if len(calls) == 1 else httpx.Response(403)

    original = httpx.AsyncClient
    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(respond), **kw))
    result = await availability.probe_provider_keys("partial", "cloudflare", "key", account_id=ACCOUNT, refresh=True)
    assert result.status == "check_failed"
    assert result.key_valid is True
    assert not result.model_ids


@pytest.mark.asyncio
async def test_cloudflare_invalid_secondary_token_does_not_disable_verified_models(monkeypatch):
    def respond(request):
        if request.headers["Authorization"] == "Bearer invalid":
            return httpx.Response(403)
        return httpx.Response(200, json={"success": True, "result": [{"name": request.url.params["search"]}]})

    original = httpx.AsyncClient
    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(respond), **kw))
    result = await availability.probe_provider_keys("secondary", "cloudflare", "valid,invalid", account_id=ACCOUNT, refresh=True)
    assert result.status == "listed"
    assert result.key_valid is True
    assert result.model_ids == frozenset(CLOUDFLARE_SUPPORTED_MODELS)
