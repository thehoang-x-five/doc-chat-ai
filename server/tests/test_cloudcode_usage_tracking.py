import hashlib
import json
import os
import time
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    AutoTaskProfile,
    CloudCodeAccount,
    CloudCodeProviderManager,
    GoogleToken,
    ModelQuota,
    _is_auto_model,
    _prefer_cloudcode_error,
)
from app.utils.time import utc_now


@pytest.mark.asyncio
async def test_account_statistics_do_not_invent_success_or_ignore_zero_quota(monkeypatch) -> None:
    from app.api.v1 import cloudcode as cloudcode_api

    empty = CloudCodeAccount(
        id="empty", email="empty@example.com", name="Empty", token=_token(),
        quotas={"claude-sonnet-4-6": ModelQuota(name="claude-sonnet-4-6", percentage=0)},
    )
    funded = CloudCodeAccount(
        id="funded", email="funded@example.com", name="Funded", token=_token(),
        quotas={"claude-sonnet-4-6": ModelQuota(name="claude-sonnet-4-6", percentage=100)},
    )
    accounts = [empty, funded]
    manager = SimpleNamespace(
        list_accounts=lambda: accounts,
        get_statistics=lambda accounts: {
            "total_accounts": len(accounts), "available_accounts": len(accounts),
            "total_requests": 0, "total_failures": 0,
        },
        get_available_models=lambda accounts: [],
    )
    monkeypatch.setattr(cloudcode_api, "get_cloudcode_manager", lambda: manager)
    monkeypatch.setattr(
        cloudcode_api, "_visible_cloudcode_accounts",
        AsyncMock(return_value=(accounts, set(), set())),
    )
    user = SimpleNamespace(id="user-1", role_global="ADMIN", email="user@example.com")

    details = await cloudcode_api.get_account_details("empty", user=user, db=None)
    stats = await cloudcode_api.get_statistics(user=user, db=None)

    assert details["successRate"] is None
    assert details["dailyRequests"] == 0
    assert stats["avg_claude_quota"] == 50
    assert stats["low_quota_accounts"] == 1


def _token() -> GoogleToken:
    return GoogleToken(
        access_token="access-token",
        refresh_token="refresh-token",
        expires_in=3600,
        expiry_timestamp=4_102_444_800,
        email="usage@example.com",
        project_id="test-project",
    )


@pytest.mark.asyncio
async def test_auto_route_decision_is_persisted_without_prompt_or_credential(tmp_path) -> None:
    model = "gemini-3.1-flash-lite"
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="route", email="route@example.com", name="Route", token=_token(),
        quotas={model: ModelQuota(name=model, percentage=100)},
    )
    await manager._save_account(account, allow_create=True)
    manager._accounts_for_request = lambda: [account]
    profile = AutoTaskProfile(task="general", difficulty=0.15, tier="fast")
    await manager._get_best_account(model_candidates=(model,), auto_profile=profile)
    await manager._record_account_request(
        account, success=True, started_at=time.perf_counter(), model=model,
        display_id="auto", input_tokens=4, output_tokens=2,
    )

    stored = json.loads((tmp_path / "route.json").read_text(encoding="utf-8"))
    route = stored["model_usage"][model]["last_auto_route"]
    assert route["model"] == model
    assert route["task"] == "general"
    assert route["basis"] == "configured_fit_and_observed_operations"
    assert "prompt" not in route


def test_model_quota_becomes_available_after_recorded_reset() -> None:
    expired = ModelQuota(
        name="model-a",
        percentage=0,
        reset_time=utc_now() - timedelta(seconds=1),
    )
    active = ModelQuota(
        name="model-b",
        percentage=0,
        reset_time=utc_now() + timedelta(minutes=5),
    )

    assert expired.is_available
    assert expired.effective_percentage == 100
    assert not active.is_available
    assert active.effective_percentage == 0


def test_endpoint_fallback_keeps_specific_quota_reset_error() -> None:
    specific = "HTTP 429: Individual quota reached. Resets in 80h11m52s."
    generic = "HTTP 429: RESOURCE_EXHAUSTED"

    assert _prefer_cloudcode_error(specific, generic) == specific
    assert _prefer_cloudcode_error(generic, specific) == specific


@pytest.mark.parametrize("model", [None, "", "auto", "AUTO", " auto "])
def test_public_auto_model_uses_cloudcode_priority_routing(model) -> None:
    assert _is_auto_model(model)


def test_explicit_model_does_not_use_cloudcode_priority_routing() -> None:
    assert not _is_auto_model("gemini-3-flash-agent")


def test_cloudcode_auto_attempt_limit_covers_visible_accounts(tmp_path) -> None:
    manager = CloudCodeProviderManager(tmp_path)
    manager._accounts = {
        str(index): CloudCodeAccount(
            id=str(index),
            email=f"usage-{index}@example.com",
            name="Usage",
            token=_token(),
        )
        for index in range(5)
    }

    assert manager._generation_attempt_limit(3, auto_fallback=True) == 5
    assert manager._generation_attempt_limit(3, auto_fallback=False) == 3

    manager._accounts.update({
        f"extra-{index}": CloudCodeAccount(
            id=f"extra-{index}",
            email=f"extra-{index}@example.com",
            name="Extra",
            token=_token(),
        )
        for index in range(20)
    })
    assert manager._generation_attempt_limit(3, auto_fallback=True) == 12


@pytest.mark.parametrize(
    "content",
    [
        "Claude Opus 4.6 is no longer available. Please switch to Claude Opus 5.5.",
        "This model has been retired; switch to a supported model.",
    ],
)
def test_cloudcode_detects_model_retirement_soft_errors(content) -> None:
    assert CloudCodeProviderManager._model_unavailable_response(content) == (
        "MODEL_UNAVAILABLE: upstream retired the selected model"
    )


def test_cloudcode_does_not_treat_normal_model_discussion_as_soft_error() -> None:
    content = "This report compares model availability across the selected documents."
    assert CloudCodeProviderManager._model_unavailable_response(content) is None


def test_cloudcode_stream_holds_and_rejects_retirement_notice_before_emitting() -> None:
    partial_error, partial_hold = CloudCodeProviderManager._inspect_stream_prefix(
        "Claude Opus 4.6 is no longer"
    )
    final_error, final_hold = CloudCodeProviderManager._inspect_stream_prefix(
        "Claude Opus 4.6 is no longer available. Please switch to Claude Opus 5.5."
    )
    normal_error, normal_hold = CloudCodeProviderManager._inspect_stream_prefix(
        "Dựa trên học liệu, bộ Iris có 150 mẫu."
    )

    assert partial_error is None and partial_hold
    assert final_error == "MODEL_UNAVAILABLE: upstream retired the selected model"
    assert not final_hold
    assert normal_error is None and not normal_hold


@pytest.mark.asyncio
async def test_retired_model_is_cooled_down_for_every_visible_account(tmp_path) -> None:
    manager = CloudCodeProviderManager(tmp_path)
    accounts = [
        CloudCodeAccount(
            id=f"retired-{index}",
            email=f"retired-{index}@example.com",
            name="Retired",
            token=_token(),
            quotas={
                "retired-model": ModelQuota(name="retired-model", percentage=90),
                "fallback-model": ModelQuota(name="fallback-model", percentage=80),
            },
        )
        for index in range(2)
    ]
    for account in accounts:
        account.token.email = account.email
        manager._accounts[account.id] = account
        await manager._save_account(account, allow_create=True)

    handled = await manager._mark_generation_failure(
        accounts[0],
        "retired-model",
        "MODEL_UNAVAILABLE: upstream retired the selected model",
    )

    assert handled
    stored_accounts = manager.list_accounts()
    assert len(stored_accounts) == 2
    assert all(not account.has_quota_for_model("retired-model") for account in stored_accounts)
    assert all(account.has_quota_for_model("fallback-model") for account in stored_accounts)


def test_runtime_circuit_breaker_skips_retired_model(tmp_path) -> None:
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="runtime-retired",
        email="runtime-retired@example.com",
        name="Runtime retired",
        token=_token(),
        quotas={
            "claude-opus-4-6-thinking": ModelQuota(
                name="claude-opus-4-6-thinking", percentage=100
            ),
            "claude-sonnet-4-6": ModelQuota(
                name="claude-sonnet-4-6", percentage=80
            ),
        },
    )
    manager._accounts[account.id] = account
    manager._retired_models.add("claude-opus-4-6-thinking")

    selected = manager._get_best_account_any_model()

    assert selected is not None
    assert selected[1] == "claude-sonnet-4-6"


@pytest.mark.asyncio
async def test_individual_quota_error_persists_account_cooldown(tmp_path) -> None:
    manager = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="quota-account",
        email="quota@example.com",
        name="Quota",
        token=_token(),
        quotas={"model-a": ModelQuota(name="model-a", percentage=80)},
    )
    manager._accounts[account.id] = account
    await manager._save_account(account, allow_create=True)

    handled = await manager._mark_generation_failure(
        account,
        "model-a",
        "RESOURCE_EXHAUSTED: Individual quota reached. Resets in 80h11m52s.",
    )

    assert handled
    assert not account.is_available
    assert account.disabled_until is not None
    assert account.disabled_until > utc_now() + timedelta(hours=80)
    reloaded = CloudCodeProviderManager(tmp_path)
    assert await reloaded.load_accounts() == 1
    stored = reloaded.list_accounts()[0]
    assert not stored.is_available
    assert not stored.has_quota_for_model("model-a")


def test_cloudcode_account_tracks_daily_weekly_and_failure_counts() -> None:
    now = utc_now()
    account = CloudCodeAccount(
        id="usage-account",
        email="usage@example.com",
        name="Usage",
        token=_token(),
    )

    account.record_request(
        success=True,
        latency_ms=100,
        recorded_at=now - timedelta(days=8),
    )
    account.record_request(success=True, latency_ms=120, recorded_at=now)
    account.record_request(
        success=False,
        latency_ms=80,
        error="quota exceeded",
        recorded_at=now,
    )

    assert account.total_requests == 3
    assert account.total_failures == 1
    assert account.daily_requests == 2
    assert account.weekly_requests == 2
    assert account.avg_latency_ms == 100
    assert account.last_error == "quota exceeded"


@pytest.mark.asyncio
async def test_cloudcode_usage_survives_account_reload(tmp_path) -> None:
    manager = CloudCodeProviderManager(tmp_path)
    now = utc_now()
    account = CloudCodeAccount(
        id="persisted-account",
        email="usage@example.com",
        name="Usage",
        token=_token(),
    )
    account.record_request(
        success=False,
        latency_ms=250,
        error="upstream failed",
        recorded_at=now,
    )
    await manager._save_account(account, allow_create=True)

    stored = json.loads((tmp_path / "persisted-account.json").read_text(encoding="utf-8"))
    assert stored["token"]["access_token"].startswith("enc:v3:")
    assert stored["token"]["refresh_token"].startswith("enc:v3:")
    assert "access-token" not in (tmp_path / "persisted-account.json").read_text(encoding="utf-8")
    if os.name != "nt":
        assert (tmp_path / "persisted-account.json").stat().st_mode & 0o777 == 0o600

    reloaded_manager = CloudCodeProviderManager(tmp_path)
    assert await reloaded_manager.load_accounts() == 1
    reloaded = reloaded_manager.list_accounts()[0]

    assert reloaded.total_requests == 1
    assert reloaded.total_failures == 1
    assert reloaded.daily_requests == 1
    assert reloaded.weekly_requests == 1
    assert reloaded.avg_latency_ms == 250
    assert reloaded.last_error == "upstream failed"
    assert reloaded.last_used is not None
    assert reloaded.token.access_token == "access-token"
    assert reloaded.token.refresh_token == "refresh-token"
    assert not (tmp_path / "persisted-account.json.tmp").exists()


def test_duplicate_google_accounts_are_exposed_as_one_identity(tmp_path) -> None:
    email = "usage@example.com"
    canonical_id = hashlib.sha256(email.encode()).hexdigest()[:12]
    manager = CloudCodeProviderManager(tmp_path)
    canonical = CloudCodeAccount(
        id=canonical_id,
        email=email,
        name="Canonical",
        token=_token(),
        total_requests=4,
    )
    duplicate = CloudCodeAccount(
        id="legacy-uuid",
        email=email.upper(),
        name="Duplicate",
        token=_token(),
        total_requests=9,
        total_failures=2,
    )
    manager._accounts = {canonical.id: canonical, duplicate.id: duplicate}

    accounts = manager.list_accounts()

    assert len(accounts) == 1
    assert accounts[0].id == canonical_id
    assert accounts[0].total_requests == 9
    assert accounts[0].total_failures == 2


@pytest.mark.asyncio
async def test_cloudcode_usage_updates_do_not_get_lost_between_managers(tmp_path) -> None:
    first = CloudCodeProviderManager(tmp_path)
    second = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="shared-account",
        email="shared@example.com",
        name="Shared",
        token=_token(),
    )
    first._accounts[account.id] = account
    await first._save_account(account, allow_create=True)
    assert await second.load_accounts() == 1

    first_account = first.list_accounts()[0]
    second_account = second.list_accounts()[0]
    await first._record_account_request(
        first_account,
        success=True,
        started_at=0,
    )
    await second._record_account_request(
        second_account,
        success=False,
        started_at=0,
        error="failed",
    )

    reloaded = CloudCodeProviderManager(tmp_path)
    assert await reloaded.load_accounts() == 1
    stored = reloaded.list_accounts()[0]
    assert stored.total_requests == 2
    assert stored.total_failures == 1


@pytest.mark.asyncio
async def test_cloudcode_model_usage_survives_concurrent_managers_and_token_refresh(tmp_path) -> None:
    first = CloudCodeProviderManager(tmp_path)
    second = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(id="per-model", email="per-model@example.com", name="Usage", token=_token())
    first._accounts[account.id] = account
    await first._save_account(account, allow_create=True)
    assert await second.load_accounts() == 1
    await first._record_account_request(
        account, success=True, started_at=0, model="gemini-pro-agent",
        display_id="gemini-3.1-pro-high", input_tokens=10, output_tokens=5,
    )
    stale = second.list_accounts()[0]
    await second._record_account_request(
        stale, success=False, started_at=0, model="gemini-pro-agent", error="HTTP 503",
    )
    stale.token.access_token = "refreshed"
    await second._save_account(stale, update_fields={"token"})
    reloaded = CloudCodeProviderManager(tmp_path)
    assert await reloaded.load_accounts() == 1
    usage = reloaded.list_accounts()[0].model_usage["gemini-pro-agent"]
    assert usage["requests"] == 2 and usage["failures"] == 1
    assert (usage["input_tokens"], usage["output_tokens"], usage["last_error_code"]) == (10, 5, "503")
    assert usage["success_latency_ms"] > 0
    assert reloaded.list_accounts()[0].has_recent_model_success("gemini-pro-agent")


@pytest.mark.asyncio
async def test_cloudcode_token_update_preserves_usage_from_another_manager(tmp_path) -> None:
    first = CloudCodeProviderManager(tmp_path)
    second = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="shared-token-account",
        email="shared-token@example.com",
        name="Shared",
        token=_token(),
    )
    first._accounts[account.id] = account
    await first._save_account(account, allow_create=True)
    assert await second.load_accounts() == 1

    stale_account = second.list_accounts()[0]
    await first._record_account_request(
        first.list_accounts()[0],
        success=True,
        started_at=0,
    )
    stale_account.token.access_token = "new-access-token"
    stale_account.token.expiry_timestamp += 60
    await second._save_account(stale_account, update_fields={"token"})

    reloaded = CloudCodeProviderManager(tmp_path)
    assert await reloaded.load_accounts() == 1
    stored = reloaded.list_accounts()[0]
    assert stored.total_requests == 1
    assert stored.token.access_token == "new-access-token"


@pytest.mark.asyncio
async def test_cloudcode_model_quota_patch_preserves_other_process_updates(tmp_path) -> None:
    first = CloudCodeProviderManager(tmp_path)
    second = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="shared-quota-account",
        email="shared-quota@example.com",
        name="Shared",
        token=_token(),
        quotas={
            "model-a": ModelQuota(name="model-a", percentage=100),
            "model-b": ModelQuota(name="model-b", percentage=100),
        },
    )
    first._accounts[account.id] = account
    await first._save_account(account, allow_create=True)
    assert await second.load_accounts() == 1

    first_account = first.list_accounts()[0]
    second_account = second.list_accounts()[0]
    first_account.quotas["model-a"].percentage = 0
    await first._save_account(
        first_account,
        update_fields=set(),
        quota_updates={"model-a": first_account.quotas["model-a"]},
    )
    second_account.quotas["model-b"].percentage = 0
    await second._save_account(
        second_account,
        update_fields=set(),
        quota_updates={"model-b": second_account.quotas["model-b"]},
    )

    reloaded = CloudCodeProviderManager(tmp_path)
    assert await reloaded.load_accounts() == 1
    quotas = reloaded.list_accounts()[0].quotas
    assert quotas["model-a"].percentage == 0
    assert quotas["model-b"].percentage == 0


@pytest.mark.asyncio
async def test_inflight_cloudcode_usage_does_not_recreate_deleted_account(tmp_path) -> None:
    writer = CloudCodeProviderManager(tmp_path)
    remover = CloudCodeProviderManager(tmp_path)
    account = CloudCodeAccount(
        id="deleted-account",
        email="deleted@example.com",
        name="Deleted",
        token=_token(),
    )
    writer._accounts[account.id] = account
    await writer._save_account(account, allow_create=True)
    assert await remover.load_accounts() == 1
    assert remover.remove_account(account.id)

    await writer._record_account_request(
        account,
        success=True,
        started_at=0,
    )

    assert not (tmp_path / "deleted-account.json").exists()
