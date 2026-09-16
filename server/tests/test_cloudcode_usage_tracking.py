import hashlib
import json
import os
from datetime import timedelta

import pytest

from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    CloudCodeAccount,
    CloudCodeProviderManager,
    GoogleToken,
    ModelQuota,
)
from app.utils.time import utc_now


def _token() -> GoogleToken:
    return GoogleToken(
        access_token="access-token",
        refresh_token="refresh-token",
        expires_in=3600,
        expiry_timestamp=4_102_444_800,
        email="usage@example.com",
        project_id="test-project",
    )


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
