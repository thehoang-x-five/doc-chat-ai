"""Shared credential and capacity probes for key management and model catalog."""

from __future__ import annotations

import asyncio
import hashlib
import time
from dataclasses import dataclass, replace

import httpx

from app.core.config import settings
from app.services.auth.user_api_key_store import get_user_api_key, get_user_provider_credentials, set_user_api_key_validity, split_configured_keys
from app.utils.time import utc_now


@dataclass(frozen=True)
class ProviderProbe:
    model_ids: frozenset[str] = frozenset()
    status: str = "missing_key"
    key_valid: bool | None = None
    checked_at: str | None = None


PROVIDER_PROBE_CACHE: dict[tuple[str, str, str], tuple[float, ProviderProbe]] = {}
_probe_tasks: dict[tuple[str, str, str], asyncio.Task] = {}


async def _probe_keys(provider: str, raw_keys: str, account_id: str = "") -> ProviderProbe:
    endpoints = {
        "groq": f"{settings.GROQ_BASE_URL.rstrip('/')}/models",
        "gemini": f"{settings.GEMINI_BASE_URL.rstrip('/')}/models",
        "huggingface": "https://huggingface.co/api/whoami-v2",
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
                payload = response.json()
                if not isinstance(payload, dict):
                    failed = True
                    continue
                if provider in ("huggingface", "stability") and not (payload.get("id") or payload.get("name")):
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
                if provider in ("huggingface", "stability"):
                    endpoint = "https://api.stability.ai/v1/engines/list" if provider == "stability" else (
                        f"https://huggingface.co/api/models/{settings.HUGGINGFACE_IMAGE_MODEL}?expand=inferenceProviderMapping"
                    )
                    offered = await client.get(endpoint, headers={"Authorization": f"Bearer {key}"})
                    if offered.status_code != 200:
                        failed = True
                        continue
                    offered_payload = offered.json()
                    if provider == "stability":
                        if not isinstance(offered_payload, list) or not all(isinstance(row, dict) for row in offered_payload):
                            failed = True
                            continue
                        ids = {row["id"] for row in offered_payload if isinstance(row.get("id"), str)}
                    else:
                        mapping = offered_payload.get("inferenceProviderMapping") if isinstance(offered_payload, dict) else None
                        if not isinstance(mapping, dict):
                            failed = True
                            continue
                        route = mapping.get(settings.HUGGINGFACE_IMAGE_PROVIDER) or {}
                        if route.get("status") == "live" and route.get("task") == "text-to-image":
                            ids = {settings.HUGGINGFACE_IMAGE_MODEL}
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
                    if not funded:
                        continue
                usable = True
                eligible_ids.update(ids)
            except (httpx.HTTPError, ValueError):
                failed = True

    if usable:
        # A failed secondary key must not disable models verified on another key.
        status = "key_verified" if provider in ("huggingface", "stability") else "check_failed" if failed and not has_balance else "listed"
        return ProviderProbe(frozenset(eligible_ids), status, True, checked_at)
    if authenticated:
        return ProviderProbe(frozenset(all_ids), "check_failed" if failed else "no_quota", True, checked_at)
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
