from types import SimpleNamespace
from unittest.mock import AsyncMock
from datetime import timedelta

import httpx
import pytest

from app.api.v1 import models
from app.services.infrastructure.ai_providers import provider_availability as availability
from app.utils.time import utc_now


@pytest.mark.asyncio
async def test_provider_probe_distinguishes_missing_key_from_failed_check(monkeypatch):
    user = SimpleNamespace(id="user-1")
    monkeypatch.setattr(availability, "get_user_api_key", lambda *_, **__: None)
    assert await models._provider_model_probe("groq", user) == (set(), "missing_key")

    monkeypatch.setattr(availability, "get_user_api_key", lambda *_, **__: "test-key")
    models._PROVIDER_MODEL_CACHE.clear()

    class FailedClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, *_args, **_kwargs):
            raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: FailedClient())
    assert await models._provider_model_probe("groq", user) == (set(), "check_failed")


@pytest.mark.asyncio
async def test_provider_probe_refresh_bypasses_cached_model_list(monkeypatch):
    user = SimpleNamespace(id="user-refresh")
    monkeypatch.setattr(availability, "get_user_api_key", lambda *_, **__: "test-key")
    models._PROVIDER_MODEL_CACHE.clear()
    responses = iter([{"data": [{"id": "model-a"}]}, {"data": [{"id": "model-b"}]}])
    calls = []

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, *_args, **_kwargs):
            calls.append(1)
            return SimpleNamespace(status_code=200, json=lambda: next(responses))

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    assert await models._provider_model_probe("groq", user) == ({"model-a"}, "listed")
    assert await models._provider_model_probe("groq", user) == ({"model-a"}, "listed")
    assert await models._provider_model_probe("groq", user, refresh=True) == ({"model-b"}, "listed")
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_provider_probe_unions_models_across_multiple_keys(monkeypatch):
    user = SimpleNamespace(id="user-multi-key")
    monkeypatch.setattr(availability, "get_user_api_key", lambda *_, **__: "first-key,second-key")
    models._PROVIDER_MODEL_CACHE.clear()

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, _endpoint, **kwargs):
            key = kwargs["headers"]["Authorization"]
            row = {"id": "model-a" if key == "Bearer first-key" else "model-b"}
            return SimpleNamespace(status_code=200, json=lambda: {"data": [row]})

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    assert await models._provider_model_probe("groq", user) == ({"model-a", "model-b"}, "listed")


@pytest.mark.asyncio
async def test_provider_probe_partial_failure_is_inconclusive_for_missing_models(monkeypatch):
    user = SimpleNamespace(id="user-partial-key")
    monkeypatch.setattr(availability, "get_user_api_key", lambda *_, **__: "first-key,second-key")
    models._PROVIDER_MODEL_CACHE.clear()

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, _endpoint, **kwargs):
            if kwargs["headers"]["Authorization"] == "Bearer second-key":
                raise httpx.ConnectError("connection refused")
            return SimpleNamespace(status_code=200, json=lambda: {"data": [{"id": "model-a"}]})

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    assert await models._provider_model_probe("groq", user) == ({"model-a"}, "check_failed")



def test_model_info_keeps_legacy_boolean_and_reason():
    definition = {"id": "model-a", "name": "Model A", "type": "text", "priority": 1}
    item = models._model_info(definition, "groq", False, status="model_not_listed")
    assert not item.available
    assert item.availability_status == "model_not_listed"
    assert "quality_score" not in item.model_dump()


def test_cloudcode_alias_publishes_exact_upstream_route():
    item = models._model_info(
        {"id": "gemini-3.1-pro-high", "name": "Pro High", "type": "thinking", "priority": 1},
        "cloudcode", True,
    )
    assert item.display_id == "gemini-3.1-pro-high"
    assert item.upstream_id == "gemini-pro-agent"
    assert item.is_alias


@pytest.mark.asyncio
async def test_catalog_publishes_direct_image_ids_and_measured_capacity(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))

    async def probe(provider, _user, *, refresh=False):
        del refresh
        if provider == "stability":
            return {availability.settings.STABILITY_IMAGE_MODEL}, "key_verified"
        if provider == "groq":
            return {"openai/gpt-oss-120b"}, "listed"
        return set(), "missing_key"

    async def capacity(_user_id, provider, *, refresh=False):
        del refresh
        return availability.ProviderCapacity(25.0, "daily_requests") if provider == "groq" else availability.ProviderCapacity(remaining_credits=7.5)

    monkeypatch.setattr(models, "_provider_model_probe", probe)
    monkeypatch.setattr(models, "get_provider_capacity", capacity)
    response = await models.list_all_models(SimpleNamespace(id="user"), None)
    stability = next(row for row in response.models if row.provider == "stability")
    groq = next(row for row in response.models if row.provider == "groq")
    assert stability.id == stability.upstream_id == availability.settings.STABILITY_IMAGE_MODEL
    assert not stability.is_alias and stability.remaining_credits == 7.5 and stability.quota is None
    assert groq.quota == 25.0 and groq.quota_kind == "daily_requests"


@pytest.mark.asyncio
async def test_capacity_failure_does_not_hide_models(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))

    async def probe(provider, _user, *, refresh=False):
        del refresh
        return ({"openai/gpt-oss-120b"}, "listed") if provider == "groq" else (set(), "missing_key")

    monkeypatch.setattr(models, "_provider_model_probe", probe)
    monkeypatch.setattr(models, "get_provider_capacity", AsyncMock(side_effect=RuntimeError("analytics unavailable")))
    response = await models.list_all_models(SimpleNamespace(id="user"), None)
    groq = next(row for row in response.models if row.provider == "groq")
    assert groq.available and groq.quota is None and groq.quota_kind is None


@pytest.mark.asyncio
async def test_alias_quota_and_recent_access_are_checked_on_upstream(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    account = SimpleNamespace(
        is_available=True,
        quotas={"gemini-pro-agent": SimpleNamespace()},
        get_model_quota=lambda model: 80 if model == "gemini-pro-agent" else 0,
        has_quota_for_model=lambda model: model == "gemini-pro-agent",
        has_recent_model_success=lambda model: model == "gemini-pro-agent",
    )
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: [account]))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([account], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    alias = next(item for item in response.models if item.id == "gemini-3.1-pro-high")
    assert alias.available and alias.quota == 80
    assert alias.access_status == "verified_recently"
    assert alias.upstream_id == "gemini-pro-agent"


@pytest.mark.asyncio
async def test_retired_cloudcode_route_is_not_reported_as_exhausted_quota(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    upstream = "gemini-3.1-flash-lite"
    account = SimpleNamespace(
        is_available=True,
        quotas={upstream: SimpleNamespace()},
        model_usage={upstream: {
            "last_error_code": "model_unavailable",
            "last_failure_at": utc_now().isoformat(),
        }},
        get_model_quota=lambda _model: 0,
        has_quota_for_model=lambda _model: False,
    )
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: [account]))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([account], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next(model for model in response.models if model.id == upstream)
    assert not item.available
    assert item.availability_status == "upstream_unavailable"

    account.model_usage[upstream]["last_success_at"] = (utc_now() + timedelta(seconds=1)).isoformat()
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next(model for model in response.models if model.id == upstream)
    assert item.availability_status == "no_quota"

    account.model_usage[upstream].pop("last_success_at")
    account.model_usage[upstream]["last_failure_at"] = (utc_now() - timedelta(days=31)).isoformat()
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next(model for model in response.models if model.id == upstream)
    assert item.availability_status == "no_quota"


@pytest.mark.asyncio
async def test_model_access_block_keeps_reported_quota_but_disables_selection(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    model_id = "gemini-3.1-flash-lite"
    account = SimpleNamespace(
        is_available=True,
        quotas={model_id: SimpleNamespace()},
        get_model_quota=lambda model: 85 if model == model_id else 0,
        has_quota_for_model=lambda _model: False,
        is_model_access_blocked=lambda model: model == model_id,
        has_recent_model_success=lambda _model: False,
    )
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: [account]))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([account], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next(model for model in response.models if model.id == model_id)
    assert item.quota == 85 and not item.available
    assert item.availability_status == "model_access_denied"
    assert item.access_status == "temporarily_denied"


def test_cloudcode_catalog_tracks_reported_flash_ids():
    catalog = {item["id"] for item in models.CLOUDCODE_MODELS}
    assert not any(model.startswith(("gemini-3.6", "gemini-3.7", "gemini-3.8")) for model in catalog)
    assert "gemini-3.5-flash-lite" not in catalog
    reported = SimpleNamespace(quotas={"gemini-3.5-flash-lite": SimpleNamespace()})
    assert "gemini-3.5-flash-lite" in {row["id"] for row in models._cloudcode_catalog_for_accounts([reported])}
    assert "gemini-3.7-flash-high" not in catalog


@pytest.mark.asyncio
async def test_reported_cloudcode_flash_quota_is_listed_as_available(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    quota_id = "gemini-3.6-flash-high"
    account = SimpleNamespace(
        is_available=True,
        quotas={quota_id: SimpleNamespace()},
        get_model_quota=lambda model: 75 if model == quota_id else 0,
        has_quota_for_model=lambda model: model == quota_id,
    )
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: [account]))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([account], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next(model for model in response.models if model.id == quota_id)
    assert item.available
    assert item.availability_status == "listed_unverified"
    assert item.quota == 75


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("account_available", "quota", "expected"),
    [
        (None, None, None),
        (False, {"claude-sonnet-4-6": 100}, "account_disabled"),
        (True, {}, None),
        (True, {"other-model": 100}, None),
        (True, {"claude-sonnet-4-6": 5}, "no_quota"),
        (True, {"claude-sonnet-4-6": 0}, "no_quota"),
        (True, {"claude-sonnet-4-6": 100}, "listed_unverified"),
    ],
)
async def test_cloudcode_catalog_explains_availability(monkeypatch, account_available, quota, expected):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    accounts = [] if account_available is None else [SimpleNamespace(
        is_available=account_available,
        quotas={key: SimpleNamespace() for key in quota},
        get_model_quota=lambda model: quota.get(model, 0),
        has_quota_for_model=lambda model: quota.get(model, 0) >= 10,
    )]
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: accounts))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=(accounts, set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next((model for model in response.models if model.id == "claude-sonnet-4-6"), None)
    if expected is None:
        assert item is None
        return
    assert item is not None
    assert item.availability_status == expected
    assert item.available == (expected in ("available", "listed_unverified"))
    if expected == "no_quota":
        assert item.quota == quota["claude-sonnet-4-6"]


@pytest.mark.asyncio
async def test_image_key_validation_is_shared_with_catalog(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: ({"openrouter/free"}, "listed") if provider == "openrouter" else (set(), "missing_key")
    ))
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next(model for model in response.models if model.id == "openrouter/free")
    assert item.available
    assert item.availability_status == "listed_unverified"
    assert not any(model.provider in ("together", "huggingface") for model in response.models)


@pytest.mark.asyncio
async def test_catalog_uses_generation_outcome_per_model(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: (
            {"gemini-3.1-pro-preview", "gemini-3.6-flash"}, "listed"
        ) if provider == "gemini" else (
            {"openrouter/free"}, "listed"
        ) if provider == "openrouter" else (set(), "missing_key")
    ))

    async def observation(_user, provider, model):
        return {
            ("gemini", "gemini-3.6-flash"): "available",
            ("openrouter", "openrouter/free"): "rate_limited",
        }.get((provider, model))

    monkeypatch.setattr(models, "get_model_runtime_status", observation)
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None)
    by_id = {item.id: item for item in response.models}
    assert "gemini-3.1-pro-preview" not in by_id
    assert by_id["gemini-3.6-flash"].available
    assert by_id["gemini-3.6-flash"].availability_status == "available"
    assert not by_id["openrouter/free"].available
    assert by_id["openrouter/free"].availability_status == "rate_limited"


@pytest.mark.asyncio
async def test_provider_list_missing_model_is_removed_from_catalog(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=({"some-other-model"}, "listed")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    assert not any(model.id == "@cf/meta/llama-3.1-8b-instruct" for model in response.models)


@pytest.mark.asyncio
async def test_cloudflare_current_upstream_ids_are_selectable(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: (
            {"@cf/meta/llama-3.1-8b-instruct", "@cf/qwen/qwen3-30b-a3b-fp8"}, "listed"
        ) if provider == "cloudflare" else (set(), "missing_key")
    ))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    by_id = {item.id: item for item in response.models}
    assert by_id["@cf/meta/llama-3.1-8b-instruct"].available
    assert by_id["@cf/qwen/qwen3-30b-a3b-fp8"].available
    assert "deepseek-chat" not in by_id


@pytest.mark.asyncio
async def test_reported_provider_models_with_no_quota_remain_visible(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: (
            {"@cf/meta/llama-3.1-8b-instruct", "@cf/qwen/qwen3-30b-a3b-fp8"}, "no_quota"
        ) if provider == "cloudflare" else (set(), "missing_key")
    ))
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    by_id = {item.id: item for item in response.models}
    for model_id in ("@cf/meta/llama-3.1-8b-instruct", "@cf/qwen/qwen3-30b-a3b-fp8"):
        assert not by_id[model_id].available
        assert by_id[model_id].availability_status == "no_quota"


@pytest.mark.asyncio
async def test_catalog_only_contains_models_reported_by_connected_sources(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    account = SimpleNamespace(
        is_available=True,
        quotas={"gemini-3.1-flash-lite": SimpleNamespace()},
        get_model_quota=lambda model: 80 if model == "gemini-3.1-flash-lite" else 0,
        has_quota_for_model=lambda model: model == "gemini-3.1-flash-lite",
    )
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: [account]))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([account], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    assert response.total == 1
    by_id = {item.id: item for item in response.models}
    assert by_id["gemini-3.1-flash-lite"].available
    assert "claude-opus-5-5-high" not in by_id
    assert set(by_id) == {"gemini-3.1-flash-lite"}
    assert {item.id for item in response.models if item.available} == {"gemini-3.1-flash-lite"}


@pytest.mark.asyncio
async def test_unconfigured_catalog_and_available_list_are_empty(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)

    user = SimpleNamespace(id="user-1")
    catalog = await models.list_all_models(user, None, refresh=False)
    available = await models.list_available_models(user, None)
    assert catalog.total == 0
    assert all(not item.available for item in catalog.models)
    assert available == {"models": [], "total": 0}


@pytest.mark.asyncio
async def test_cloudcode_catalog_never_synthesizes_rows_when_account_listing_fails(monkeypatch):
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    def fail_manager():
        raise RuntimeError("account store unavailable")

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", fail_manager)
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    assert not any(model.provider == "cloudcode" for model in response.models)


@pytest.mark.asyncio
async def test_configured_key_keeps_supported_model_when_probe_is_inconclusive(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: ({"@cf/meta/llama-3.1-8b-instruct", "@cf/qwen/qwen3-30b-a3b-fp8"}, "check_failed") if provider == "cloudflare" else (set(), "missing_key")
    ))
    monkeypatch.setattr(models, "_has_provider_key", lambda provider, _user: provider == "cloudflare")

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    by_id = {item.id: item for item in response.models}
    assert by_id["@cf/meta/llama-3.1-8b-instruct"].availability_status == "check_failed"
    assert by_id["@cf/qwen/qwen3-30b-a3b-fp8"].availability_status == "check_failed"
    assert "gemini-3.1-pro-preview" not in by_id
    assert not by_id["@cf/meta/llama-3.1-8b-instruct"].available


def test_cloudcode_catalog_requires_reported_supported_upstream_ids():
    account = SimpleNamespace(quotas={"gemini-pro-agent": SimpleNamespace()})
    names = {item["id"] for item in models._cloudcode_catalog_for_accounts([account])}
    assert "gemini-pro-agent" in names
    assert "gemini-3.1-pro-high" in names
    assert "claude-opus-5-5-high" not in names
    claude_only = SimpleNamespace(quotas={"claude-opus-5-5-low": SimpleNamespace()})
    assert "claude-opus-5-5-low" not in {
        item["id"] for item in models._cloudcode_catalog_for_accounts([claude_only])
    }
    direct_only = SimpleNamespace(quotas={"gemini-3.8-flash-medium": SimpleNamespace()})
    assert "gemini-3.8-flash-medium" in {
        item["id"] for item in models._cloudcode_catalog_for_accounts([direct_only])
    }
    retired_only = SimpleNamespace(quotas={"gemini-3-flash-agent": SimpleNamespace(), "gemini-3.5-flash-low": SimpleNamespace(), "gemini-3.5-flash-extra-low": SimpleNamespace()})
    assert not {
        item["id"] for item in models._cloudcode_catalog_for_accounts([retired_only])
    }
    unsupported_only = SimpleNamespace(quotas={"gemini-2.5-pro": SimpleNamespace()})
    assert "gemini-2.5-pro" not in {
        item["id"] for item in models._cloudcode_catalog_for_accounts([unsupported_only])
    }
    assert models._cloudcode_catalog_for_accounts([]) == []


@pytest.mark.asyncio
async def test_cloudcode_account_list_hides_retired_quota_rows(monkeypatch):
    from app.api.v1 import cloudcode

    account = SimpleNamespace(
        id="account-1",
        email="user@example.test",
        name="Test account",
        owner_id="user-1",
        is_available=True,
        is_default=False,
        total_requests=0,
        total_failures=0,
        last_used=None,
        quotas={
            "gemini-3-flash-agent": SimpleNamespace(reset_time=None),
            "gemini-3.5-flash-medium": SimpleNamespace(reset_time=None),
            "gemini-3.1-flash-lite": SimpleNamespace(reset_time=None),
        },
        get_model_quota=lambda _model: 80,
    )
    monkeypatch.setattr(cloudcode, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: [account]))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([account], set(), set())))

    result = await cloudcode.list_accounts(SimpleNamespace(id="user-1", email="user@example.test"), None)

    assert [item["name"] for item in result[0].models] == ["gemini-3.1-flash-lite"]
    assert result[0].quotas["gemini"] == 80
