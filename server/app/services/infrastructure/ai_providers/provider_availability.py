"""Shared credential and capacity probes for key management and model catalog."""

from __future__ import annotations

import asyncio
import hashlib
import math
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone

import httpx

from app.core.config import settings
from app.services.auth.user_api_key_store import get_user_api_key, get_user_provider_credentials, set_user_api_key_validity, split_configured_keys
from app.services.infrastructure.redis_manager import get_redis
from app.utils.time import utc_now


@dataclass(frozen=True)
class ProviderProbe:
    model_ids: frozenset[str] = frozenset()
    status: str = "missing_key"
    key_valid: bool | None = None
    checked_at: str | None = None
    daily_request_percentage: float | None = None
    remaining_credits: float | None = None


@dataclass(frozen=True)
class ProviderCapacity:
    percentage: float | None = None
    kind: str | None = None
    remaining_credits: float | None = None


PROVIDER_PROBE_CACHE: dict[tuple[str, str, str], tuple[float, ProviderProbe]] = {}
_probe_tasks: dict[tuple[str, str, str], asyncio.Task] = {}
_cloudflare_capacity_cache: dict[tuple[str, str], tuple[float, ProviderCapacity]] = {}
_cloudflare_capacity_tasks: dict[tuple[str, str], asyncio.Task] = {}
_MODEL_RUNTIME_TTL = {
    "available": 900,
    "rate_limited": 120,
    "no_quota": 300,
    "payment_required": 1800,
    "upstream_unavailable": 1800,
}


def classify_model_runtime_error(error: Exception | str) -> str | None:
    """Keep only actionable provider errors; network failures remain unverified."""
    message = str(error).casefold()
    if "402" in message or "payment required" in message or "billing required" in message:
        return "payment_required"
    if "model_unavailable" in message or "upstream retired" in message:
        return "upstream_unavailable"
    if "exceeded your current quota" in message or "quota exhausted" in message:
        return "no_quota"
    if "429" in message or "rate limit" in message or "resource_exhausted" in message:
        return "rate_limited"
    if "quota exceeded" in message or "insufficient credits" in message:
        return "no_quota"
    return None


def _model_runtime_key(user_id: str, provider: str, model: str) -> str | None:
    if provider == "cloudflare":
        credentials, account_id = get_user_provider_credentials(user_id, provider, require_valid=False)
        if not credentials:
            return None
        secret = f"{credentials or ''}:{account_id or ''}"
    else:
        secret = get_user_api_key(user_id, provider, require_valid=False) or ""
    if not secret:
        return None
    digest = hashlib.sha256(f"{user_id}:{provider}:{model}:{secret}".encode("utf-8")).hexdigest()
    return f"ai:model-runtime:v1:{digest}"


async def record_model_runtime_status(user_id: str, provider: str, model: str, status: str) -> None:
    """Share a bounded, credential-scoped generation outcome across API workers."""
    try:
        key = _model_runtime_key(user_id, provider, model)
        ttl = _MODEL_RUNTIME_TTL.get(status)
        if not key or not ttl:
            return
        client = await asyncio.wait_for(get_redis(), timeout=0.75)
        if client is not None:
            await asyncio.wait_for(client.setex(key, ttl, status), timeout=0.75)
    except Exception:
        pass


async def get_model_runtime_status(user_id: str, provider: str, model: str) -> str | None:
    """A missing observation means model listing, not proven callable access."""
    try:
        key = _model_runtime_key(user_id, provider, model)
        if not key:
            return None
        client = await asyncio.wait_for(get_redis(), timeout=0.75)
        value = await asyncio.wait_for(client.get(key), timeout=0.75) if client is not None else None
        status = value.decode("utf-8") if isinstance(value, bytes) else value
        return status if status in _MODEL_RUNTIME_TTL else None
    except Exception:
        return None


def _bounded_percentage(remaining: object, limit: object) -> float | None:
    try:
        remaining_value, limit_value = float(remaining), float(limit)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(remaining_value) and math.isfinite(limit_value)) or limit_value <= 0:
        return None
    return round(max(0.0, min(100.0, remaining_value / limit_value * 100)), 1)


async def _cloudflare_free_capacity(raw_keys: str, account_id: str) -> ProviderCapacity:
    """Read the shared daily free allowance only when Analytics access is granted."""
    midnight = datetime.now(timezone.utc).strftime("%Y-%m-%dT00:00:00Z")
    query = """query($accountTag: string, $since: Time!) {
      viewer { accounts(filter: {accountTag: $accountTag}) {
        aiInferenceAdaptiveGroups(limit: 1, filter: {datetime_geq: $since}) {
          sum { totalNeurons }
        }
      } }
    }"""
    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
        for key in split_configured_keys(raw_keys):
            try:
                response = await client.post(
                    "https://api.cloudflare.com/client/v4/graphql",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"query": query, "variables": {"accountTag": account_id, "since": midnight}},
                )
                if response.status_code != 200:
                    continue
                body = response.json()
                if not isinstance(body, dict) or body.get("errors"):
                    continue
                accounts = ((body.get("data") or {}).get("viewer") or {}).get("accounts")
                if not isinstance(accounts, list) or len(accounts) != 1:
                    continue
                groups = accounts[0].get("aiInferenceAdaptiveGroups") if isinstance(accounts[0], dict) else None
                if not isinstance(groups, list):
                    continue
                used = sum(group["sum"]["totalNeurons"] for group in groups)
                if not isinstance(used, (int, float)) or isinstance(used, bool) or not math.isfinite(used) or used < 0:
                    continue
                return ProviderCapacity(_bounded_percentage(10_000 - used, 10_000), "free_allowance")
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                continue
    return ProviderCapacity()


async def get_provider_capacity(user_id: str, provider: str, *, refresh: bool = False) -> ProviderCapacity:
    """Return measured capacity; an unreadable account never becomes 100%."""
    if provider != "cloudflare":
        probe = await get_provider_probe(user_id, provider, refresh=refresh)
        if provider == "groq" and probe.daily_request_percentage is not None:
            return ProviderCapacity(probe.daily_request_percentage, "daily_requests")
        if provider == "stability" and probe.remaining_credits is not None:
            return ProviderCapacity(remaining_credits=probe.remaining_credits)
        return ProviderCapacity()

    raw_keys, account_id = get_user_provider_credentials(user_id, provider, require_valid=False)
    if not raw_keys or not account_id:
        return ProviderCapacity()
    cache_key = (user_id, hashlib.sha256(f"{raw_keys}:{account_id}:{datetime.now(timezone.utc).date()}".encode()).hexdigest())
    cached = _cloudflare_capacity_cache.get(cache_key)
    if not refresh and cached and cached[0] > time.monotonic():
        return cached[1]
    task = _cloudflare_capacity_tasks.get(cache_key)
    if task is None:
        task = asyncio.create_task(_cloudflare_free_capacity(raw_keys, account_id))
        _cloudflare_capacity_tasks[cache_key] = task
    try:
        result = await asyncio.shield(task)
        now = time.monotonic()
        for key in list(_cloudflare_capacity_cache):
            if _cloudflare_capacity_cache[key][0] <= now:
                _cloudflare_capacity_cache.pop(key, None)
        if len(_cloudflare_capacity_cache) >= 1024:
            _cloudflare_capacity_cache.pop(next(iter(_cloudflare_capacity_cache)))
        _cloudflare_capacity_cache[cache_key] = (now + (300 if result.percentage is not None else 30), result)
        return result
    finally:
        if task.done() and _cloudflare_capacity_tasks.get(cache_key) is task:
            _cloudflare_capacity_tasks.pop(cache_key, None)


async def _probe_keys(provider: str, raw_keys: str, account_id: str = "") -> ProviderProbe:
    if provider == "openrouter":
        from app.services.infrastructure.ai_providers.openrouter import BASE_URL, FREE_MODEL

        checked_at = utc_now().isoformat()
        authenticated = False
        failed = False
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
            for key in split_configured_keys(raw_keys):
                headers = {"Authorization": f"Bearer {key}"}
                try:
                    identity = await client.get(f"{BASE_URL}/key", headers=headers)
                    if identity.status_code != 200:
                        failed = failed or identity.status_code not in (401, 403)
                        continue
                    identity_data = identity.json()
                    if not isinstance(identity_data, dict) or not isinstance(identity_data.get("data"), dict):
                        failed = True
                        continue
                    authenticated = True
                    listing = await client.get(f"{BASE_URL}/models", headers=headers)
                    if listing.status_code != 200:
                        failed = True
                        continue
                    payload = listing.json()
                    rows = payload.get("data") if isinstance(payload, dict) else None
                    if not isinstance(rows, list):
                        failed = True
                        continue
                    for row in rows:
                        if not isinstance(row, dict) or row.get("id") != FREE_MODEL:
                            continue
                        pricing = row.get("pricing") or {}
                        modalities = (row.get("architecture") or {}).get("output_modalities") or []
                        if "text" in modalities and all(
                            float(pricing.get(field, 1)) == 0 for field in ("prompt", "completion")
                        ):
                            return ProviderProbe(frozenset({FREE_MODEL}), "listed", True, checked_at)
                    failed = True
                except (httpx.HTTPError, ValueError, TypeError):
                    failed = True
        if authenticated:
            return ProviderProbe(status="check_failed", key_valid=True, checked_at=checked_at)
        return ProviderProbe(status="check_failed" if failed else "invalid_key", key_valid=None if failed else False, checked_at=checked_at)

    endpoints = {
        "groq": f"{settings.GROQ_BASE_URL.rstrip('/')}/models",
        "gemini": f"{settings.GEMINI_BASE_URL.rstrip('/')}/models",
        "stability": "https://api.stability.ai/v1/user/account",
    }
    if provider == "cloudflare":
        from app.services.infrastructure.ai_providers.cloudflare import cloudflare_base_url
        from app.services.infrastructure.ai_providers.base_provider import ProviderException
        try:
            endpoints[provider] = f"{cloudflare_base_url(account_id).removesuffix('/v1')}/models/search"
        except ProviderException:
            return ProviderProbe(status="missing_configuration")
    if provider not in endpoints:
        return ProviderProbe(status="unsupported_provider")
    all_ids: set[str] = set()
    eligible_ids: set[str] = set()
    authenticated = False
    usable = False
    failed = False
    has_balance = provider == "stability"
    daily_request_percentages: list[float] = []
    credit_balances: list[float] = []
    checked_at = utc_now().isoformat()
    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
        for key in split_configured_keys(raw_keys):
            try:
                kwargs = {"params": {"key": key}} if provider == "gemini" else {"headers": {"Authorization": f"Bearer {key}"}}
                if provider == "cloudflare":
                    from app.services.infrastructure.ai_providers.cloudflare import CLOUDFLARE_SUPPORTED_MODELS
                    ids = set()
                    key_authenticated = False
                    for model in CLOUDFLARE_SUPPORTED_MODELS:
                        response = await client.get(endpoints[provider], params={"search": model, "per_page": 100}, **kwargs)
                        if response.status_code in (401, 403):
                            failed = failed or key_authenticated
                            break
                        if response.status_code != 200:
                            failed = True
                            break
                        payload = response.json()
                        rows = payload.get("result") if isinstance(payload, dict) and payload.get("success") is True else None
                        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                            failed = True
                            break
                        authenticated = True
                        key_authenticated = True
                        ids.update(name for row in rows if isinstance(name := row.get("name"), str) and name in CLOUDFLARE_SUPPORTED_MODELS)
                    else:
                        usable = True
                    all_ids.update(ids)
                    eligible_ids.update(ids)
                    continue
                response = await client.get(endpoints[provider], **kwargs)
                if response.status_code in (401, 403):
                    continue
                if response.status_code != 200:
                    failed = True
                    continue
                if provider == "groq":
                    headers = getattr(response, "headers", {})
                    percentage = _bounded_percentage(headers.get("x-ratelimit-remaining-requests"), headers.get("x-ratelimit-limit-requests"))
                    if percentage is not None:
                        daily_request_percentages.append(percentage)
                payload = response.json()
                if not isinstance(payload, dict):
                    failed = True
                    continue
                if provider == "stability" and not (payload.get("id") or payload.get("name")):
                    failed = True
                    continue
                ids: set[str] = set()
                if provider in ("groq", "gemini"):
                    rows = payload.get("models" if provider == "gemini" else "data")
                    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                        failed = True
                        continue
                    ids = {
                        value.removeprefix("models/") for row in rows
                        if isinstance(value := row.get("name" if provider == "gemini" else "id"), str) and value
                    }
                authenticated = True
                if provider == "stability":
                    endpoint = "https://api.stability.ai/v1/engines/list"
                    offered = await client.get(endpoint, headers={"Authorization": f"Bearer {key}"})
                    if offered.status_code != 200:
                        failed = True
                        continue
                    offered_payload = offered.json()
                    if not isinstance(offered_payload, list) or not all(isinstance(row, dict) for row in offered_payload):
                        failed = True
                        continue
                    ids = {row["id"] for row in offered_payload if isinstance(row.get("id"), str)}
                all_ids.update(ids)
                if has_balance:
                    base_url = "https://api.stability.ai/v1"
                    balance = await client.get(f"{base_url}/user/balance", headers={"Authorization": f"Bearer {key}"})
                    if balance.status_code != 200:
                        failed = True
                        continue
                    data = balance.json()
                    credits = data.get("credits") if isinstance(data, dict) else None
                    funded = credits > 0 if isinstance(credits, (int, float)) and not isinstance(credits, bool) else None
                    if not isinstance(funded, bool):
                        failed = True
                        continue
                    credit_balances.append(float(credits))
                    if not funded:
                        continue
                usable = True
                eligible_ids.update(ids)
            except (httpx.HTTPError, ValueError):
                failed = True

    if usable:
        # A failed secondary key must not disable models verified on another key.
        status = "key_verified" if provider == "stability" else "check_failed" if failed and not has_balance else "listed"
        return ProviderProbe(frozenset(eligible_ids), status, True, checked_at,
                             max(daily_request_percentages, default=None), max(credit_balances, default=None))
    if authenticated:
        return ProviderProbe(frozenset(all_ids), "check_failed" if failed else "no_quota", True, checked_at,
                             max(daily_request_percentages, default=None), max(credit_balances, default=None))
    return ProviderProbe(status="check_failed" if failed else "invalid_key", key_valid=None if failed else False, checked_at=checked_at)


async def probe_provider_keys(user_id: str, provider: str, raw_keys: str, *, refresh: bool = False, account_id: str = "") -> ProviderProbe:
    """Cache checks by user and exact credential set; concurrent readers share work."""
    if not raw_keys:
        return ProviderProbe()
    fingerprint = hashlib.sha256((raw_keys + (":" + account_id if provider == "cloudflare" else "")).encode("utf-8")).hexdigest()
    cache_key = (user_id, provider, fingerprint)
    cached = PROVIDER_PROBE_CACHE.get(cache_key)
    if not refresh and cached and cached[0] > time.monotonic():
        return cached[1]
    task = _probe_tasks.get(cache_key)
    if task is None:
        task = asyncio.create_task(_probe_keys(provider, raw_keys, account_id) if provider == "cloudflare" else _probe_keys(provider, raw_keys))
        _probe_tasks[cache_key] = task
    try:
        result = await asyncio.shield(task)
        if result.status == "check_failed" and not result.model_ids and cached and cached[1].model_ids:
            result = replace(result, model_ids=cached[1].model_ids)
        ttl = 300 if result.status in ("listed", "key_verified") else 30
        now = time.monotonic()
        for key in list(PROVIDER_PROBE_CACHE):
            if PROVIDER_PROBE_CACHE[key][0] <= now:
                PROVIDER_PROBE_CACHE.pop(key, None)
        if len(PROVIDER_PROBE_CACHE) >= 1024:
            PROVIDER_PROBE_CACHE.pop(next(iter(PROVIDER_PROBE_CACHE)))
        PROVIDER_PROBE_CACHE[cache_key] = (now + ttl, result)
        return result
    finally:
        if task.done() and _probe_tasks.get(cache_key) is task:
            _probe_tasks.pop(cache_key, None)


async def get_provider_probe(user_id: str, provider: str, *, refresh: bool = False) -> ProviderProbe:
    """Probe saved credentials without confusing capacity with authentication."""
    account_id = ""
    if provider == "cloudflare":
        raw_keys, account_id = get_user_provider_credentials(user_id, provider, require_valid=False)
        raw_keys = raw_keys or ""
    else:
        raw_keys = get_user_api_key(user_id, provider, require_valid=False) or ""
    result = await probe_provider_keys(user_id, provider, raw_keys, refresh=refresh, account_id=account_id)
    if result.key_valid is not None:
        if provider == "cloudflare":
            set_user_api_key_validity(user_id, provider, result.key_valid, expected_keys=raw_keys, expected_account_id=account_id)
        else:
            set_user_api_key_validity(user_id, provider, result.key_valid, expected_keys=raw_keys)
    return result
