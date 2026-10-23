"""Direct CloudCode grants, verified Google subjects and durable revocation."""

import asyncio
import hashlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI

from app.api.v1 import cloudcode
from app.services.infrastructure.ai_providers import user_scope
from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    CloudCodeAccount, CloudCodeProviderManager, CloudCodeResponse, GoogleOAuth, GoogleToken, ModelQuota,
    current_cloudcode_account_ids, current_cloudcode_user,
)
from app.services.infrastructure.ai_providers.manager import current_user_id


def _user(name, *, email=None, subject=None, role="USER"):
    return SimpleNamespace(
        id=name, email=email or f"{name}@example.test",
        google_id=subject or f"subject-{name}", role_global=role,
    )


def _account(identity="b", owner="a", *, verified=True):
    email = f"{identity}@example.test"
    return CloudCodeAccount(
        id=hashlib.sha256(email.encode()).hexdigest()[:12], email=email, name=identity,
        owner_id=owner,
        token=GoogleToken(
            access_token=f"access-{identity}", refresh_token=f"refresh-{identity}",
            expires_in=3600, expiry_timestamp=4_102_444_800, email=email,
            google_id=f"subject-{identity}" if verified else None,
            email_verified=True if verified else None, project_id="project",
        ),
        quotas={"gemini-3.1-flash-lite": ModelQuota("gemini-3.1-flash-lite", 100)},
    )


async def _seed(manager, *accounts):
    for account in accounts:
        manager._accounts[account.id] = account
        await manager._save_account(account, allow_create=True)


def _api(manager, actor, monkeypatch):
    app = FastAPI()
    app.include_router(cloudcode.router)
    app.dependency_overrides[cloudcode.get_current_user] = lambda: actor
    app.dependency_overrides[cloudcode.get_db] = lambda: None
    monkeypatch.setattr(cloudcode, "get_cloudcode_manager", lambda: manager)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test")


@pytest.mark.asyncio
@pytest.mark.parametrize(("actor", "expected"), [
    (_user("a"), {"b", "d"}),
    (_user("b"), {"b", "e"}),
    (_user("c"), set()),
    (_user("spoof", email="b@example.test"), set()),
    (_user("admin", role="ADMIN"), {"b", "d", "e"}),
])
async def test_cloudcode_grants_do_not_expand_transitively(actor, expected):
    accounts = [_account("b", "a"), _account("d", "a"), _account("e", "b")]
    database = SimpleNamespace(execute=AsyncMock(side_effect=AssertionError("No identity graph query")))
    visible, _, _ = await user_scope.visible_cloudcode_accounts(accounts, actor, database)
    assert {account.name for account in visible} == expected
    database.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_legacy_cloudcode_account_requires_subject_reconnect():
    legacy = _account(verified=False)
    assert user_scope.can_use_cloudcode_account(legacy, _user("a"))
    assert not user_scope.can_use_cloudcode_account(legacy, _user("b"))
    assert user_scope.cloudcode_account_permissions(legacy, _user("a"))["requiresReconnect"]


@pytest.mark.asyncio
@pytest.mark.parametrize(("method", "suffix"), [
    ("GET", "/details"), ("POST", "/refresh"), ("POST", "/default"),
    ("POST", "/revoke-sharing"), ("DELETE", ""),
])
async def test_cloudcode_management_denies_unrelated_user(tmp_path, monkeypatch, method, suffix):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account()
    await _seed(manager, account)
    manager.refresh_account_quota = AsyncMock(return_value=True)
    try:
        async with _api(manager, _user("c", email=account.email), monkeypatch) as client:
            response = await client.request(method, f"/cloudcode/accounts/{account.id}{suffix}")
        assert response.status_code == 403
        assert manager.list_accounts()[0].owner_id == "a"
        manager.refresh_account_quota.assert_not_awaited()
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_cloudcode_lists_details_statistics_and_models_share_scope(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    own, sibling = _account(), _account("d")
    sibling.quotas = {"claude-sonnet-4-6": ModelQuota("claude-sonnet-4-6", 100)}
    await _seed(manager, own, sibling)
    try:
        async with _api(manager, _user("b"), monkeypatch) as client:
            listed = await client.get("/cloudcode/accounts")
            rows = listed.json()
            assert [row["id"] for row in rows] == [own.id]
            assert rows[0]["canRevokeSharing"] is True
            assert rows[0]["disconnectScope"] == "account"
            assert "token" not in rows[0]
            details = await client.get(f"/cloudcode/accounts/{own.id}/details")
            assert details.status_code == 200
            assert details.json()["canRevokeSharing"] is True
            assert (await client.get(f"/cloudcode/accounts/{sibling.id}/details")).status_code == 403
            assert (await client.get("/cloudcode/statistics")).json()["total_accounts"] == 1
            models = (await client.get("/cloudcode/models")).json()["models"]
            assert {row["id"] for row in models} == {"gemini-3.1-flash-lite"}
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_unlink_preserves_google_owner_and_revokes_existing_worker_scope(tmp_path, monkeypatch):
    writer, revoker = CloudCodeProviderManager(tmp_path), CloudCodeProviderManager(tmp_path)
    account = _account()
    await _seed(writer, account)
    monkeypatch.setattr(user_scope, "get_cloudcode_manager", lambda: writer)
    outer_principal = current_cloudcode_user.get()
    outer_user = current_user_id.get()
    try:
        async with user_scope.user_ai_provider_scope(None, _user("a")):
            assert [a.id for a in writer._accounts_for_request()] == [account.id]
            await revoker.change_account_access(account.id, _user("a"), "disconnect")
            assert writer._accounts_for_request() == []
            account.owner_id = "a"
            await writer._save_account(account, update_fields={"owner_id", "token"})
            assert writer._accounts_for_request() == []
        assert current_cloudcode_user.get() is outer_principal
        assert current_user_id.get() == outer_user
        surviving = writer.list_accounts()[0]
        assert surviving.owner_id is None
        assert user_scope.can_use_cloudcode_account(surviving, _user("b"))
    finally:
        await writer.close()
        await revoker.close()


@pytest.mark.asyncio
async def test_google_owner_revoke_sharing_retains_identity_connection(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account()
    await _seed(manager, account)
    try:
        async with _api(manager, _user("b"), monkeypatch) as client:
            response = await client.post(f"/cloudcode/accounts/{account.id}/revoke-sharing")
        assert response.status_code == 200
        reloaded = manager.list_accounts()[0]
        assert reloaded.owner_id is None
        assert reloaded.token.google_id == "subject-b"
        assert not user_scope.can_use_cloudcode_account(reloaded, _user("a"))
        assert user_scope.can_use_cloudcode_account(reloaded, _user("b"))
        async with _api(manager, _user("b"), monkeypatch) as client:
            assert (await client.delete(f"/cloudcode/accounts/{account.id}")).status_code == 200
        assert manager.list_accounts() == []
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_cloudcode_default_is_private_to_each_user_and_survives_reload(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    shared, other = _account(), _account("d")
    shared.is_default = True
    await _seed(manager, shared, other)
    try:
        await manager.change_account_access(shared.id, _user("b"), "default")
        await manager.change_account_access(other.id, _user("a"), "default")
        records = {a.id: a for a in manager.list_accounts()}
        assert user_scope.cloudcode_account_permissions(records[shared.id], _user("b"))["isDefault"]
        assert not user_scope.cloudcode_account_permissions(records[shared.id], _user("a"))["isDefault"]
        assert user_scope.cloudcode_account_permissions(records[other.id], _user("a"))["isDefault"]
        await manager.change_account_access(shared.id, _user("b"), "revoke-sharing")
        reloaded = manager.list_accounts()[0]
        if reloaded.id != shared.id:
            reloaded = manager.list_accounts()[1]
        assert user_scope.cloudcode_account_permissions(reloaded, _user("b"))["isDefault"]
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_refresh_token_import_verifies_identity_before_persistence(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    monkeypatch.setattr(GoogleOAuth, "refresh_token", AsyncMock(return_value=("access", 3600, 4_102_444_800)))
    monkeypatch.setattr(GoogleOAuth, "get_user_info", AsyncMock(return_value={
        "id": "subject-b", "email": "b@example.test", "verified_email": True,
    }))
    manager._client.fetch_project_id = AsyncMock(return_value="project")
    manager._client.fetch_quota = AsyncMock(return_value={})
    try:
        with pytest.raises(ValueError, match="does not match"):
            await manager.add_account_from_refresh_token("fake@example.test", "refresh", owner_id="a")
        assert manager.list_accounts() == []
        imported = await manager.add_account_from_refresh_token("", "refresh", owner_id="a")
        assert imported.token.google_id == "subject-b"
        assert imported.token.email_verified is True
        assert imported.owner_id == "a"
        with pytest.raises(PermissionError):
            await manager.add_account_from_refresh_token("", "refresh", owner_id="c", actor_google_id="subject-c")
        linked = await manager.add_account_from_refresh_token("", "refresh", owner_id="b", actor_google_id="subject-b")
        assert linked.owner_id == "a"
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_revoke_fences_inflight_credential_relink(tmp_path):
    writer, revoker = CloudCodeProviderManager(tmp_path), CloudCodeProviderManager(tmp_path)
    account = _account()
    await _seed(writer, account)

    async def revoke_during_project_fetch(_access_token):
        await revoker.change_account_access(account.id, _user("b"), "revoke-sharing")
        return "project"

    writer._client.fetch_project_id = revoke_during_project_fetch
    writer._client.fetch_quota = AsyncMock(return_value={})
    try:
        with pytest.raises(PermissionError, match="access changed"):
            await writer.add_account_from_google_token(_account().token, owner_id="a")
        assert writer.list_accounts()[0].owner_id is None
    finally:
        await writer.close()
        await revoker.close()


@pytest.mark.asyncio
async def test_concurrent_first_links_do_not_replace_another_users_credentials(tmp_path):
    managers = [CloudCodeProviderManager(tmp_path), CloudCodeProviderManager(tmp_path)]
    arrived = 0
    ready = asyncio.Event()

    async def project_after_both_arrive(_token):
        nonlocal arrived
        arrived += 1
        if arrived == 2:
            ready.set()
        await ready.wait()
        return "project"

    for manager in managers:
        manager._client.fetch_project_id = project_after_both_arrive
        manager._client.fetch_quota = AsyncMock(return_value={})
    try:
        outcomes = await asyncio.gather(
            managers[0].add_account_from_google_token(_account().token, owner_id="a"),
            managers[1].add_account_from_google_token(_account().token, owner_id="c"),
            return_exceptions=True,
        )
        assert sum(isinstance(value, CloudCodeAccount) for value in outcomes) == 1
        assert sum(isinstance(value, PermissionError) for value in outcomes) == 1
    finally:
        for manager in managers:
            await manager.close()


@pytest.mark.asyncio
async def test_provider_context_restores_after_failure(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    await _seed(manager, _account())
    monkeypatch.setattr(user_scope, "get_cloudcode_manager", lambda: manager)
    original = (current_cloudcode_user.get(), current_cloudcode_account_ids.get(), current_user_id.get())
    try:
        with pytest.raises(RuntimeError):
            async with user_scope.user_ai_provider_scope(None, _user("b")):
                assert current_cloudcode_user.get().id == "b"
                raise RuntimeError("cancel task")
        assert (current_cloudcode_user.get(), current_cloudcode_account_ids.get(), current_user_id.get()) == original
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_cloudcode_direct_generation_uses_subject_scope_and_resets_context(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    shared, other = _account(), _account("d")
    await _seed(manager, shared, other)
    observed = []

    async def scoped_generation(**_kwargs):
        assert current_cloudcode_user.get().id == "b"
        observed.extend(account.id for account in manager._accounts_for_request())
        return CloudCodeResponse(success=True, content="OK", model="gemini-3.1-flash-lite")

    manager.generate = scoped_generation
    original = current_cloudcode_user.get(), current_cloudcode_account_ids.get()
    try:
        async with _api(manager, _user("b"), monkeypatch) as client:
            result = await client.post("/cloudcode/generate", json={"prompt": "hello", "model": "auto"})
        assert result.status_code == 200
        assert observed == [shared.id]
        assert (current_cloudcode_user.get(), current_cloudcode_account_ids.get()) == original
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_cloudcode_refresh_all_only_touches_directly_authorized_accounts(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    shared, other = _account(), _account("d")
    await _seed(manager, shared, other)
    manager.refresh_account_quota = AsyncMock(return_value=True)
    try:
        async with _api(manager, _user("b"), monkeypatch) as client:
            result = await client.post("/cloudcode/accounts/refresh-all")
        assert result.status_code == 200
        assert result.json()["results"] == {shared.id: True}
        manager.refresh_account_quota.assert_awaited_once_with(shared.id)
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_google_disconnect_fences_inflight_relink_without_recreating_file(tmp_path):
    writer, revoker = CloudCodeProviderManager(tmp_path), CloudCodeProviderManager(tmp_path)
    account = _account()
    await _seed(writer, account)

    async def disconnect_during_project_fetch(_token):
        await revoker.change_account_access(account.id, _user("b"), "disconnect")
        return "project"

    writer._client.fetch_project_id = disconnect_during_project_fetch
    writer._client.fetch_quota = AsyncMock(return_value={})
    try:
        with pytest.raises(PermissionError, match="disconnected"):
            await writer.add_account_from_google_token(_account().token, owner_id="a")
        assert not (tmp_path / f"{account.id}.json").exists()
        assert writer.list_accounts() == []
    finally:
        await writer.close()
        await revoker.close()


@pytest.mark.asyncio
async def test_revoked_refresh_token_needs_fresh_google_consent_to_restore_grant(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    account = _account()
    await _seed(manager, account)
    await manager.change_account_access(account.id, _user("b"), "revoke-sharing")
    manager._client.fetch_project_id = AsyncMock(return_value="project")
    manager._client.fetch_quota = AsyncMock(return_value={})
    monkeypatch.setattr(GoogleOAuth, "exchange_code", AsyncMock(return_value=_account().token))
    try:
        with pytest.raises(PermissionError, match="authorize"):
            await manager.add_account_from_google_token(_account().token, owner_id="a", actor_google_id="subject-a")
        manager._client.fetch_project_id.assert_not_awaited()
        assert manager.list_accounts()[0].owner_id is None
        relinked = await manager.add_account_from_oauth(
            "fresh-google-code", "http://test/callback", owner_id="a", actor_google_id="subject-a",
        )
        assert relinked.owner_id == "a"
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_cloudcode_same_email_different_subject_cannot_replace_identity(tmp_path):
    manager = CloudCodeProviderManager(tmp_path)
    await _seed(manager, _account())
    wrong_token = _account().token
    wrong_token.google_id = "different-google-subject"
    manager._client.fetch_project_id = AsyncMock()
    try:
        with pytest.raises(PermissionError, match="identity cannot change"):
            await manager.add_account_from_google_token(wrong_token, owner_id="a")
        manager._client.fetch_project_id.assert_not_awaited()
        assert manager.list_accounts()[0].token.google_id == "subject-b"
    finally:
        await manager.close()


@pytest.mark.asyncio
async def test_cloudcode_refresh_import_rejects_unverified_google_identity(tmp_path, monkeypatch):
    manager = CloudCodeProviderManager(tmp_path)
    monkeypatch.setattr(GoogleOAuth, "refresh_token", AsyncMock(return_value=("access", 3600, 4_102_444_800)))
    monkeypatch.setattr(GoogleOAuth, "get_user_info", AsyncMock(return_value={
        "id": "subject-b", "email": "b@example.test", "verified_email": False,
    }))
    try:
        with pytest.raises(ValueError, match="verified identity"):
            await manager.add_account_from_refresh_token("", "refresh", owner_id="a")
        assert manager.list_accounts() == []
    finally:
        await manager.close()
