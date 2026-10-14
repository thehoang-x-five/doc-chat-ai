from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from app.api.v1 import models
from app.services.infrastructure.ai_providers import provider_availability as availability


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


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("balances", "expected_ids", "expected_status"),
    [
        ((False, False), {"deepseek-flash", "deepseek-v4-pro"}, "no_quota"),
        ((True, False), {"deepseek-flash"}, "listed"),
    ],
)
async def test_deepseek_probe_separates_model_listing_from_balance(
    monkeypatch, balances, expected_ids, expected_status,
):
    user = SimpleNamespace(id="user-deepseek-balance")
    monkeypatch.setattr(availability, "get_user_api_key", lambda *_, **__: "first-key,second-key")
    models._PROVIDER_MODEL_CACHE.clear()

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, endpoint, **kwargs):
            first = kwargs["headers"]["Authorization"] == "Bearer first-key"
            if endpoint.endswith("/user/balance"):
                return SimpleNamespace(status_code=200, json=lambda: {"is_available": balances[0 if first else 1]})
            model_id = "deepseek-flash" if first else "deepseek-v4-pro"
            return SimpleNamespace(status_code=200, json=lambda: {"data": [{"id": model_id}]})

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    assert await models._provider_model_probe("deepseek", user) == (expected_ids, expected_status)


@pytest.mark.asyncio
async def test_deepseek_probe_keeps_funded_key_when_another_key_fails(monkeypatch):
    user = SimpleNamespace(id="user-deepseek-partial")
    monkeypatch.setattr(availability, "get_user_api_key", lambda *_, **__: "first-key,second-key")
    models._PROVIDER_MODEL_CACHE.clear()

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def get(self, endpoint, **kwargs):
            if kwargs["headers"]["Authorization"] == "Bearer second-key":
                raise httpx.ConnectError("connection refused")
            if endpoint.endswith("/user/balance"):
                return SimpleNamespace(status_code=200, json=lambda: {"is_available": True})
            return SimpleNamespace(status_code=200, json=lambda: {"data": [{"id": "deepseek-flash"}]})

    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **_: Client())
    assert await models._provider_model_probe("deepseek", user) == ({"deepseek-flash"}, "listed")


def test_model_info_keeps_legacy_boolean_and_reason():
    definition = {"id": "model-a", "name": "Model A", "type": "text", "priority": 1}
    item = models._model_info(definition, "groq", False, status="model_not_listed")
    assert not item.available
    assert item.availability_status == "model_not_listed"
    assert "quality_score" not in item.model_dump()


def test_cloudcode_alias_publishes_exact_upstream_route():
    item = models._model_info(
        {"id": "gemini-3.5-flash-low", "name": "Flash Low", "type": "text", "priority": 1},
        "cloudcode", True,
    )
    assert item.display_id == "gemini-3.5-flash-low"
    assert item.upstream_id == "gemini-3.5-flash-extra-low"
    assert item.is_alias


@pytest.mark.asyncio
async def test_alias_quota_and_recent_access_are_checked_on_upstream(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    account = SimpleNamespace(
        is_available=True,
        quotas={"gemini-3.5-flash-extra-low": SimpleNamespace()},
        get_model_quota=lambda model: 80 if model == "gemini-3.5-flash-extra-low" else 0,
        has_quota_for_model=lambda model: model == "gemini-3.5-flash-extra-low",
        has_recent_model_success=lambda model: model == "gemini-3.5-flash-extra-low",
    )
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: [account]))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([account], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=(set(), "missing_key")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    alias = next(item for item in response.models if item.id == "gemini-3.5-flash-low")
    assert alias.available and alias.quota == 80
    assert alias.access_status == "verified_recently"
    assert alias.upstream_id == "gemini-3.5-flash-extra-low"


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
    assert item.availability_status == "available"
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
        (True, {"claude-sonnet-4-6": 100}, "available"),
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
    assert item.available == (expected == "available")
    if expected == "no_quota":
        assert item.quota == 5


@pytest.mark.asyncio
async def test_image_key_validation_is_shared_with_catalog(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: (set(), "key_verified") if provider == "huggingface" else (set(), "missing_key")
    ))
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    item = next(model for model in response.models if model.id == "sdxl")
    assert item.available
    assert item.availability_status == "key_verified"
    assert not any(model.provider == "together" for model in response.models)


@pytest.mark.asyncio
async def test_provider_list_missing_model_is_removed_from_catalog(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(return_value=({"some-other-model"}, "listed")))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    assert not any(model.id == "deepseek-flash" for model in response.models)


@pytest.mark.asyncio
async def test_deepseek_current_upstream_ids_are_selectable(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: (
            {"deepseek-flash", "deepseek-v4-pro"}, "listed"
        ) if provider == "deepseek" else (set(), "missing_key")
    ))
    monkeypatch.setattr(models, "_has_provider_key", lambda *_: False)

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    by_id = {item.id: item for item in response.models}
    assert by_id["deepseek-flash"].available
    assert by_id["deepseek-v4-pro"].available
    assert "deepseek-chat" not in by_id


@pytest.mark.asyncio
async def test_deepseek_listed_models_with_no_balance_remain_visible(monkeypatch):
    from app.api.v1 import cloudcode
    from app.services.infrastructure.ai_providers import cloudcode_provider_service

    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(
        side_effect=lambda provider, _user, refresh=False: (
            {"deepseek-flash", "deepseek-v4-pro"}, "no_quota"
        ) if provider == "deepseek" else (set(), "missing_key")
    ))
    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    by_id = {item.id: item for item in response.models}
    for model_id in ("deepseek-flash", "deepseek-v4-pro"):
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
        side_effect=lambda provider, _user, refresh=False: ({"deepseek-flash", "deepseek-v4-pro"}, "check_failed") if provider == "deepseek" else (set(), "missing_key")
    ))
    monkeypatch.setattr(models, "_has_provider_key", lambda provider, _user: provider == "deepseek")

    response = await models.list_all_models(SimpleNamespace(id="user-1"), None, refresh=False)
    by_id = {item.id: item for item in response.models}
    assert by_id["deepseek-flash"].availability_status == "check_failed"
    assert by_id["deepseek-v4-pro"].availability_status == "check_failed"
    assert "gemini-3.1-pro-preview" not in by_id
    assert not by_id["deepseek-flash"].available


def test_cloudcode_catalog_requires_reported_supported_upstream_ids():
    account = SimpleNamespace(quotas={"gemini-3.5-flash-extra-low": SimpleNamespace()})
    names = {item["id"] for item in models._cloudcode_catalog_for_accounts([account])}
    assert "gemini-3.5-flash-extra-low" in names
    assert "gemini-3.5-flash-low" in names
    assert "claude-opus-5-5-high" not in names
    claude_only = SimpleNamespace(quotas={"claude-opus-5-5-low": SimpleNamespace()})
    assert "claude-opus-5-5-low" not in {
        item["id"] for item in models._cloudcode_catalog_for_accounts([claude_only])
    }
    direct_only = SimpleNamespace(quotas={"gemini-3.8-flash-medium": SimpleNamespace()})
    assert "gemini-3.8-flash-medium" in {
        item["id"] for item in models._cloudcode_catalog_for_accounts([direct_only])
    }
    alias_only = SimpleNamespace(quotas={"gemini-3.5-flash-low": SimpleNamespace()})
    assert "gemini-3.5-flash-low" not in {
        item["id"] for item in models._cloudcode_catalog_for_accounts([alias_only])
    }
    retired_only = SimpleNamespace(quotas={"gemini-2.5-pro": SimpleNamespace()})
    assert "gemini-2.5-pro" not in {
        item["id"] for item in models._cloudcode_catalog_for_accounts([retired_only])
    }
    assert models._cloudcode_catalog_for_accounts([]) == []
