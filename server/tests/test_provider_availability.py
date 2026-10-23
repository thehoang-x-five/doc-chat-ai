import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest

from app.api.v1 import apikeys, cloudcode, images, models
from app.services.auth import user_api_key_store as store
from app.services.infrastructure.ai_providers import cloudcode_provider_service
from app.services.infrastructure.ai_providers import provider_availability as availability


@pytest.fixture(autouse=True)
def isolate_probe_cache():
    availability.PROVIDER_PROBE_CACHE.clear()
    availability._cloudflare_capacity_cache.clear()
    yield
    availability.PROVIDER_PROBE_CACHE.clear()
    availability._cloudflare_capacity_cache.clear()


def test_capacity_percentage_requires_a_real_denominator():
    assert availability._bounded_percentage(250, 1000) == 25.0
    assert availability._bounded_percentage(150, 100) == 100.0
    assert availability._bounded_percentage(-1, 100) == 0.0
    assert availability._bounded_percentage(None, 100) is None
    assert availability._bounded_percentage(10, 0) is None
    assert availability._bounded_percentage(float('nan'), 100) is None


@pytest.mark.asyncio
async def test_runtime_outcomes_are_scoped_to_user_model_and_credential(monkeypatch):
    values = {}
    credential = ["first-key"]

    class Redis:
        async def setex(self, key, ttl, value):
            assert ttl > 0
            values[key] = value.encode()

        async def get(self, key):
            return values.get(key)

    monkeypatch.setattr(availability, "get_redis", AsyncMock(return_value=Redis()))
    monkeypatch.setattr(availability, "get_user_api_key", lambda *_args, **_kwargs: credential[0])

    await availability.record_model_runtime_status("user-a", "gemini", "model-pro", "rate_limited")
    assert await availability.get_model_runtime_status("user-a", "gemini", "model-pro") == "rate_limited"
    assert await availability.get_model_runtime_status("user-a", "gemini", "model-flash") is None
    assert await availability.get_model_runtime_status("user-b", "gemini", "model-pro") is None

    credential[0] = "replacement-key"
    assert await availability.get_model_runtime_status("user-a", "gemini", "model-pro") is None
    await availability.record_model_runtime_status("user-a", "gemini", "model-pro", "available")
    assert await availability.get_model_runtime_status("user-a", "gemini", "model-pro") == "available"


def test_runtime_error_classification_keeps_quota_payment_and_retirement_distinct():
    assert availability.classify_model_runtime_error("HTTP 429 Too Many Requests") == "rate_limited"
    assert availability.classify_model_runtime_error("Gemini rate limit: You exceeded your current quota") == "no_quota"
    assert availability.classify_model_runtime_error("HTTP 402 Payment Required") == "payment_required"
    assert availability.classify_model_runtime_error("MODEL_UNAVAILABLE: upstream retired") == "upstream_unavailable"
    assert availability.classify_model_runtime_error("socket timeout") is None


@pytest.mark.asyncio
async def test_cloudflare_allowance_uses_analytics_and_fails_closed(monkeypatch):
    responses = iter([
        SimpleNamespace(status_code=200, json=lambda: {
            "data": {"viewer": {"accounts": [{"aiInferenceAdaptiveGroups": [{"sum": {"totalNeurons": 2500}}]}]}}
        }),
        SimpleNamespace(status_code=403, json=lambda: {}),
    ])

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def post(self, endpoint, **kwargs):
            assert endpoint == "https://api.cloudflare.com/client/v4/graphql"
            assert "$since: Time!" in kwargs["json"]["query"]
            assert kwargs["json"]["variables"]["accountTag"] == "account-id"
            return next(responses)

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    assert (await availability._cloudflare_free_capacity("token", "account-id")).percentage == 75.0
    assert (await availability._cloudflare_free_capacity("token", "account-id")).percentage is None


@pytest.mark.asyncio
async def test_groq_daily_requests_and_stability_credits_are_distinct(monkeypatch):
    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, endpoint, **_kwargs):
            if endpoint.endswith("/models"):
                return SimpleNamespace(status_code=200, headers={
                    "x-ratelimit-limit-requests": "1000",
                    "x-ratelimit-remaining-requests": "250",
                }, json=lambda: {"data": [{"id": "openai/gpt-oss-120b"}]})
            if endpoint.endswith("/engines/list"):
                return SimpleNamespace(status_code=200, json=lambda: [{"id": availability.settings.STABILITY_IMAGE_MODEL}])
            if endpoint.endswith("/user/balance"):
                return SimpleNamespace(status_code=200, json=lambda: {"credits": 7.5})
            return SimpleNamespace(status_code=200, json=lambda: {"id": "account"})

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    monkeypatch.setattr(availability, "get_user_api_key", lambda _user, _provider, **_: "token")
    monkeypatch.setattr(availability, "set_user_api_key_validity", lambda *args, **kwargs: None)
    groq = await availability.get_provider_capacity("user", "groq")
    stability = await availability.get_provider_capacity("user", "stability")
    assert groq.percentage == 25.0 and groq.kind == "daily_requests"
    assert stability.percentage is None and stability.remaining_credits == 7.5


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("provider", "payload", "funded", "expected", "valid"),
    [
        ("openrouter", {"data": {}}, None, "listed", True),
        ("stability", {"id": "test-account"}, True, "key_verified", True),
        ("stability", {"id": "test-account"}, False, "no_quota", True),
        ("groq", {"data": []}, None, "listed", True),
    ],
)
async def test_key_and_model_endpoints_share_authentication_and_capacity(
    monkeypatch, provider, payload, funded, expected, valid,
):
    requests = []

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, endpoint, **_kwargs):
            requests.append(endpoint)
            data = payload
            if endpoint.endswith("/engines/list"):
                data = [{"id": availability.settings.STABILITY_IMAGE_MODEL}]
            if provider == "openrouter" and endpoint.endswith("/models"):
                data = {"data": [{"id": "openrouter/free", "pricing": {"prompt": "0", "completion": "0"}, "architecture": {"output_modalities": ["text"]}}]}
            if endpoint.endswith("/user/balance"):
                data = {"credits": 10 if funded else 0} if provider == "stability" else {"is_available": funded}
            return SimpleNamespace(status_code=200, json=lambda: data)

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    monkeypatch.setattr(availability, "get_user_api_key", lambda _uid, p, **_: "test-secret" if p == provider else None)
    update = Mock()
    monkeypatch.setattr(availability, "set_user_api_key_validity", update)
    monkeypatch.setattr(apikeys, "list_user_api_key_metadata", lambda _: {provider: {"api_key": "encrypted"}})
    user = SimpleNamespace(id="user-consistency")

    checked = await apikeys.test_api_key(provider, user)
    keys = await apikeys.get_api_keys(user, refresh=False)
    ids, status = await models._provider_model_probe(provider, user)
    key = next(row for row in keys if row.provider == provider)
    assert checked.valid is key.isValid is valid
    assert checked.status == key.status == status == expected
    assert len(requests) == (3 if provider == "stability" else 2 if provider == "openrouter" else 1)
    assert "test-secret" not in key.model_dump_json()
    update.assert_called_with(str(user.id), provider, valid, expected_keys="test-secret")


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [401, 403, 429, 500, "timeout", "malformed"])
async def test_auth_rejection_and_transient_probe_errors_are_distinct(monkeypatch, failure):
    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, *_args, **_kwargs):
            if failure == "timeout":
                raise httpx.ReadTimeout("timeout")
            return SimpleNamespace(status_code=200 if failure == "malformed" else failure, json=lambda: [])

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    result = await availability.probe_provider_keys("user", "groq", "key")
    assert result.status == ("invalid_key" if failure in (401, 403) else "check_failed")
    assert result.key_valid is (False if failure in (401, 403) else None)


@pytest.mark.asyncio
async def test_concurrent_probes_share_work_but_users_and_key_changes_do_not(monkeypatch):
    calls = []

    async def probe(provider, keys):
        calls.append((provider, keys))
        await asyncio.sleep(0)
        return availability.ProviderProbe(frozenset({"model"}), "listed", True, "now")

    monkeypatch.setattr(availability, "_probe_keys", probe)
    await asyncio.gather(*(
        availability.probe_provider_keys("user", "groq", "key", refresh=True) for _ in range(3)
    ))
    assert len(calls) == 1
    await availability.probe_provider_keys("other-user", "groq", "key")
    await availability.probe_provider_keys("user", "groq", "new-key")
    assert len(calls) == 3


@pytest.mark.asyncio
async def test_transient_probe_retains_only_previous_source_report_and_success_removes_it(monkeypatch):
    probe = AsyncMock(side_effect=[
        availability.ProviderProbe(frozenset({"model-a"}), "listed", True),
        availability.ProviderProbe(status="check_failed"),
        availability.ProviderProbe(frozenset(), "listed", True),
    ])
    monkeypatch.setattr(availability, "_probe_keys", probe)
    await availability.probe_provider_keys("user", "groq", "key", refresh=True)
    transient = await availability.probe_provider_keys("user", "groq", "key", refresh=True)
    assert transient.model_ids == {"model-a"}
    assert transient.status == "check_failed"
    confirmed = await availability.probe_provider_keys("user", "groq", "key", refresh=True)
    assert not confirmed.model_ids


def test_stale_key_validation_does_not_validate_new_credentials(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "_api_keys_file", tmp_path / "keys.json")
    monkeypatch.setattr(store, "_api_keys_lock_file", tmp_path / "keys.lock")
    monkeypatch.setattr(store, "_user_api_keys", {})
    monkeypatch.setattr(store, "_api_keys_mtime_ns", 0)
    store.save_user_api_key("user", "groq", "old-key")
    store.save_user_api_key("user", "groq", "new-key")
    store.set_user_api_key_validity("user", "groq", True, expected_keys="old-key")
    assert store.get_user_api_key("user", "groq") is None
    current = store.get_user_api_key("user", "groq", require_valid=False)
    store.set_user_api_key_validity("user", "groq", True, expected_keys=current)
    assert store.get_user_api_key("user", "groq") == current


@pytest.mark.parametrize(
    ("provider", "alias", "setting"),
    [("stability", "stable-diffusion-xl", "STABILITY_IMAGE_MODEL")],
)
def test_image_aliases_publish_exact_configured_upstream(monkeypatch, provider, alias, setting):
    monkeypatch.setattr(availability.settings, setting, "configured-upstream-model")
    row = models._model_info({"id": alias, "name": alias, "type": "image", "priority": 1}, provider, True)
    assert row.is_alias
    assert row.upstream_id == "configured-upstream-model"


@pytest.mark.asyncio
async def test_together_is_removed_and_stale_selection_cannot_dispatch(monkeypatch):
    from app.services.generation.image_generation_service import ImageGenerationService

    assert "together" not in store.SUPPORTED_PROVIDERS
    assert "huggingface" not in store.SUPPORTED_PROVIDERS
    result = await apikeys.test_api_key("together", SimpleNamespace(id="user"))
    assert result.status == "unsupported_provider"
    service = ImageGenerationService()
    service._generate_with_cloudcode = AsyncMock()
    result = await service.generate("image", model="flux-schnell")
    assert not result.success
    retired = await service.generate("image", model="sdxl")
    assert not retired.success
    service._generate_with_cloudcode.assert_not_awaited()
    assert all(row["provider"] not in ("together", "huggingface") for row in models.IMAGE_GEN_MODELS)


@pytest.mark.asyncio
async def test_manual_image_route_calls_exact_upstream_without_fallback(monkeypatch):
    from app.services.generation.image_generation_service import ImageGenerationResult, ImageGenerationService

    service = ImageGenerationService()
    service._generate_with_cloudcode = AsyncMock()
    service._generate_with_stability = AsyncMock(return_value=ImageGenerationResult(
        True, ["image"], "prompt", availability.settings.STABILITY_IMAGE_MODEL, "stability"
    ))
    result = await service.generate("prompt", model=availability.settings.STABILITY_IMAGE_MODEL)
    assert result.success and result.model == availability.settings.STABILITY_IMAGE_MODEL
    service._generate_with_stability.assert_awaited_once()
    service._generate_with_cloudcode.assert_not_awaited()

    service._generate_with_stability.reset_mock()
    await service.generate("prompt", model="stable-diffusion-xl")
    service._generate_with_stability.assert_awaited_once()


@pytest.mark.asyncio
async def test_catalog_does_not_build_routes_without_account_access(monkeypatch):
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    response = await models.list_all_models(SimpleNamespace(id="user"), None, refresh=False)
    assert not any(row.provider == "cloudcode" for row in response.models)
    assert not any(row.id == "gemini-3.5-flash-lite" for row in response.models)


@pytest.mark.asyncio
async def test_image_catalog_uses_unified_status_and_required_response_fields(monkeypatch):
    row = models._model_info(
        {"id": "stable-diffusion-xl", "name": "SDXL", "type": "image", "priority": 1, "description": "Image"},
        "stability", True, status="key_verified",
    )
    monkeypatch.setattr(images, "list_all_models", AsyncMock(return_value=models.ModelsListResponse(models=[row], total=1)))
    response = await images.get_image_models(SimpleNamespace(id="user"), None, refresh=True)
    assert response.models[0].availability_status == "key_verified"
    assert response.models[0].available
    assert response.models[0].aspect_ratios
    assert response.models[0].max_images == 1


@pytest.mark.asyncio
async def test_image_api_generates_only_inside_authenticated_provider_scope(monkeypatch):
    from app.services.generation.image_generation_service import ImageGenerationResult

    scoped = False
    user = SimpleNamespace(id="user-image")

    @asynccontextmanager
    async def scope(db, sender):
        nonlocal scoped
        assert sender is user
        scoped = True
        try:
            yield
        finally:
            scoped = False

    async def generate(**kwargs):
        assert scoped
        assert kwargs["preferred_provider"] == "auto-image"
        return ImageGenerationResult(True, ["image"], "prompt", "sdxl", "huggingface")

    monkeypatch.setattr(images, "user_ai_provider_scope", scope)
    monkeypatch.setattr(images, "get_image_generation_service", lambda: SimpleNamespace(generate=generate))
    response = await images.generate_image(images.ImageGenerateRequest(prompt="image"), None, user)
    assert response.success
    assert not scoped


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["stability"])
async def test_authenticated_image_key_cannot_publish_unreported_model(monkeypatch, provider):
    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, endpoint, **_kwargs):
            payload = {"id": "account", "name": "account"}
            if endpoint.endswith("/engines/list"):
                payload = [{"id": "another-engine"}]
            elif "inferenceProviderMapping" in endpoint:
                payload = {"inferenceProviderMapping": {"together": {"status": "error", "task": "text-to-image"}}}
            elif endpoint.endswith("/user/balance"):
                payload = {"credits": 10}
            return SimpleNamespace(status_code=200, json=lambda: payload)

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    checked = await availability.probe_provider_keys("image-user", provider, "key")
    assert checked.key_valid is True
    configured = availability.settings.STABILITY_IMAGE_MODEL
    assert configured not in checked.model_ids
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(side_effect=lambda p, _user, refresh=False: (
        (set(checked.model_ids), checked.status) if p == provider else (set(), "missing_key")
    )))
    catalog = await models.list_all_models(SimpleNamespace(id="image-user"), None, refresh=False)
    assert not any(row.provider == provider for row in catalog.models)


@pytest.mark.asyncio
async def test_openrouter_free_route_rejects_paid_models():
    from app.services.infrastructure.ai_providers.base_provider import ProviderException
    from app.services.infrastructure.ai_providers.openrouter import OpenRouterProvider

    provider = OpenRouterProvider("test-key")
    try:
        with pytest.raises(ProviderException, match="free route"):
            await provider.chat_completion([{"role": "user", "content": "Hi"}], model="openai/gpt-4")
    finally:
        await provider.close()


@pytest.mark.asyncio
async def test_image_auto_never_calls_model_missing_from_upstream_report(monkeypatch):
    from app.services.generation.image_generation_service import ImageGenerationService
    from app.services.infrastructure.ai_providers.manager import current_user_id

    service = ImageGenerationService()
    service.key_manager = SimpleNamespace(get_key=lambda _: "key")
    service._generate_with_stability = AsyncMock()
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(_accounts_for_request=lambda: []))
    monkeypatch.setattr(availability, "get_provider_probe", AsyncMock(return_value=availability.ProviderProbe(status="key_verified", key_valid=True)))
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)
    token = current_user_id.set("image-user")
    try:
        result = await service.generate("draw", model="auto-image")
    finally:
        current_user_id.reset(token)
    assert not result.success
    service._generate_with_stability.assert_not_awaited()
