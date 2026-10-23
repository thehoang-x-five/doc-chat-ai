"""Unified model listing API.

Lists models and provider availability. A quality score requires a comparable,
reproducible benchmark; catalog priorities are routing hints, not scores.
"""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional
from app.services.auth.user_api_key_store import get_user_api_key
from app.db.models import User
from app.db.session import get_db
from app.services.infrastructure.ai_providers.provider_availability import PROVIDER_PROBE_CACHE, get_provider_probe, get_provider_capacity, get_model_runtime_status
from app.services.infrastructure.ai_providers.cloudflare import CLOUDFLARE_MODELS, CLOUDFLARE_IMAGE_MODELS
from app.services.infrastructure.ai_providers.openrouter import FREE_MODEL

router = APIRouter(prefix="/models", tags=["Models"])


def _recent_retired_model_failure(account: object, model: str) -> bool:
    usage = (getattr(account, "model_usage", None) or {}).get(model) or {}
    if usage.get("last_error_code") != "model_unavailable":
        return False
    try:
        failed_at = datetime.fromisoformat(usage["last_failure_at"])
        succeeded_at = datetime.fromisoformat(usage["last_success_at"]) if usage.get("last_success_at") else None
    except (KeyError, TypeError, ValueError):
        return False
    if failed_at.tzinfo is None:
        failed_at = failed_at.replace(tzinfo=timezone.utc)
    if succeeded_at is not None and succeeded_at.tzinfo is None:
        succeeded_at = succeeded_at.replace(tzinfo=timezone.utc)
    age = datetime.now(timezone.utc) - failed_at
    return timedelta(0) <= age < timedelta(days=30) and (succeeded_at is None or failed_at > succeeded_at)


class ModelInfo(BaseModel):
    """Model information."""

    id: str = Field(..., description="Model ID")
    display_id: str = Field(..., description="Public model ID selected by the user")
    upstream_id: str = Field(..., description="Exact model ID sent to the provider")
    is_alias: bool = Field(False, description="Whether the public ID resolves to another upstream ID")
    name: str = Field(..., description="Display name")
    provider: str = Field(..., description="Provider name")
    type: str = Field(..., description="Model type: text, image, thinking")
    priority: int = Field(..., description="Router priority; lower means earlier preference")
    available: bool = Field(..., description="Whether model is currently available")
    availability_status: str = Field("check_failed", description="Routing eligibility, including model_access_denied when all quota-bearing accounts are temporarily blocked")
    access_status: str = Field("not_applicable", description="CloudCode: verified_recently, unverified or temporarily_denied; quota alone does not verify callable access")
    catalog_source: str = Field("supported_catalog", description="supported_catalog or account_reported; support does not imply account access")
    quota: Optional[float] = Field(None, description="Quota percentage, when provider exposes it")
    quota_kind: Optional[str] = Field(None, description="model_quota, daily_requests or free_allowance; null when no reliable percentage is available")
    remaining_credits: Optional[float] = Field(None, description="Provider-reported credit balance when no percentage denominator exists")
    description: Optional[str] = Field(None, description="Model description")
    recommended_for: List[str] = Field(default_factory=list, description="Primary recommended use cases")


class ModelsListResponse(BaseModel):
    """Models list response."""

    models: List[ModelInfo]
    total: int


# Stable product catalog for the upstream routes exposed by Antigravity v4.5.1.
CLOUDCODE_MODELS = [
    {
        "id": "gemini-pro-agent",
        "name": "Gemini Pro Agent (CloudCode)",
        "type": "thinking",
        "priority": 2,
        "description": "Direct upstream route; shares quota with Gemini 3.1 Pro High.",
        "recommended_for": ["long context", "document reasoning"],
    },
    {
        "id": "claude-opus-4-6-thinking",
        "name": "Claude 4.6 Opus (Thinking)",
        "type": "thinking",
        "priority": 0,
        "description": "Extended reasoning for the most difficult tasks.",
        "recommended_for": ["deep reasoning", "planning", "code review"],
    },
    {
        "id": "claude-sonnet-4-6",
        "name": "Claude 4.6 Sonnet",
        "type": "thinking",
        "priority": 1,
        "description": "General-purpose model for study, writing and code.",
        "recommended_for": ["reasoning", "writing", "coding", "study tutoring"],
    },
    {
        "id": "gemini-3.1-pro-high",
        "name": "Gemini 3.1 Pro High",
        "type": "thinking",
        "priority": 2,
        "description": "High-effort Gemini Pro route with long multimodal context.",
        "recommended_for": ["long context", "document reasoning", "multimodal analysis"],
    },
    {
        "id": "gemini-3.1-pro-low",
        "name": "Gemini 3.1 Pro Low",
        "type": "thinking",
        "priority": 4,
        "description": "Lower-effort Pro route for efficient document reasoning.",
        "recommended_for": ["document Q&A", "analysis", "structured extraction"],
    },
    {
        "id": "gemini-3.1-flash-lite",
        "name": "Gemini 3.1 Flash Lite",
        "type": "text",
        "priority": 7,
        "description": "Lightweight route for simple and low-latency tasks.",
        "recommended_for": ["short answers", "classification", "simple extraction"],
    },
]

def _cloudcode_catalog_for_accounts(accounts: list) -> list[dict]:
    """Build the catalog from account-reported upstream IDs, including zero quota."""
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import MODEL_PRIORITY, cloudcode_upstream_id

    reported = {model for account in accounts for model in (account.quotas or {})}
    catalog = [item for item in CLOUDCODE_MODELS if cloudcode_upstream_id(item["id"]) in reported]
    known = {item["id"] for item in CLOUDCODE_MODELS}
    for model_id in sorted(reported - known):
        if model_id not in MODEL_PRIORITY or "-image" in model_id:
            continue
        catalog.append({
            "id": model_id,
            "name": model_id.replace("-", " ").title(),
            "type": "thinking" if "tiered" in model_id or "-high" in model_id or "-medium" in model_id else "text",
            "priority": 9,
            "description": "Direct CloudCode route reported by a connected account.",
            "catalog_source": "account_reported",
        })
    return catalog


OTHER_MODELS = [
    {
        "id": FREE_MODEL, "name": "OpenRouter Free", "provider": "openrouter",
        "type": "text", "priority": 24,
        "description": "Free text router; the upstream free model may vary per request.",
        "recommended_for": ["chat", "document Q&A"],
    },
    *[{
        "id": model_id, "name": name, "provider": "cloudflare",
        "type": "text" if "llama" in model_id else "thinking", "priority": 20 + index,
        "description": "Account-scoped Cloudflare Workers AI text generation.",
        "recommended_for": ["chat", "coding", "document Q&A"],
    } for index, (model_id, name) in enumerate(CLOUDFLARE_MODELS.items())],
    {
        "id": "gemini-3.6-flash",
        "name": "Gemini 3.6 Flash",
        "provider": "gemini",
        "type": "text",
        "priority": 22,
        "description": "Current fast Google Gemini route via API.",
        "recommended_for": ["fast answers", "summaries"],
    },
    {
        "id": "openai/gpt-oss-120b",
        "name": "GPT-OSS 120B",
        "provider": "groq",
        "type": "text",
        "priority": 23,
        "description": "Production reasoning model hosted by Groq.",
        "recommended_for": ["reasoning", "document Q&A", "open model tasks"],
    },
]

IMAGE_GEN_MODELS = [
    *[{
        "id": model_id, "name": name, "provider": "cloudflare", "type": "image", "priority": 51 + index,
        "description": "Account-scoped Workers AI image generation.",
        "recommended_for": ["image generation", "reference-image editing"] if "klein" in model_id else ["image generation"],
    } for index, (model_id, name) in enumerate(CLOUDFLARE_IMAGE_MODELS.items())],
    {
        "id": "gemini-3.1-flash-image",
        "name": "Gemini 3.1 Flash Image",
        "provider": "cloudcode",
        "type": "image",
        "priority": 50,
        "description": "Current Cloud Code image generation route.",
        "recommended_for": ["image generation", "reference-image editing"],
    },
    {
        "id": "flux",
        "name": "FLUX",
        "provider": "pollinations",
        "type": "image",
        "priority": 52,
        "description": "Image generation via a server-configured Pollinations API key.",
        "recommended_for": ["image generation", "quick drafts"],
    },
    {
        "id": "stable-diffusion-xl",
        "name": "Stable Diffusion XL (Stability AI)",
        "provider": "stability",
        "type": "image",
        "priority": 56,
        "description": "SDXL engine reported by Stability AI.",
        "recommended_for": ["simple image generation"],
    },
]


def _has_provider_key(provider: str, user: Optional[User]) -> bool:
    user_id = str(user.id) if user else ""
    return bool(get_user_api_key(user_id, provider))


_PROVIDER_MODEL_CACHE = PROVIDER_PROBE_CACHE


async def _provider_model_probe(provider: str, user: Optional[User], *, refresh: bool = False) -> tuple[set[str], str]:
    """Return listed model IDs and the credential probe outcome."""
    if not user:
        return set(), "missing_key"
    result = await get_provider_probe(str(user.id), provider, refresh=refresh)
    return set(result.model_ids), result.status


async def _provider_model_ids(provider: str, user: Optional[User]) -> set[str]:
    models, _ = await _provider_model_probe(provider, user)
    return models


def _model_info(model_def: dict, provider: str, available: bool, quota: Optional[float] = None, *, status: Optional[str] = None, access_status: str = "not_applicable", quota_kind: Optional[str] = None, remaining_credits: Optional[float] = None) -> ModelInfo:
    from app.core.config import settings
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import cloudcode_upstream_id

    display_id = model_def["id"]
    if provider == "cloudcode":
        upstream_id = cloudcode_upstream_id(display_id)
    elif provider == "stability":
        upstream_id = settings.STABILITY_IMAGE_MODEL
    else:
        upstream_id = display_id
    return ModelInfo(
        id=display_id,
        display_id=display_id,
        upstream_id=upstream_id,
        is_alias=display_id != upstream_id,
        name=model_def["name"],
        provider=provider,
        type=model_def["type"],
        priority=model_def["priority"],
        available=available,
        availability_status=status or ("available" if available else "check_failed"),
        access_status=access_status,
        catalog_source=model_def.get("catalog_source", "supported_catalog"),
        quota=quota,
        quota_kind=quota_kind or ("model_quota" if provider == "cloudcode" and quota is not None else None),
        remaining_credits=remaining_credits,
        description=model_def.get("description"),
        recommended_for=list(model_def.get("recommended_for", [])),
    )


@router.get("", response_model=ModelsListResponse)
async def list_all_models(
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
    refresh: bool = Query(False, description="Bypass the short provider-model cache"),
):
    """List all models from all providers."""
    models: List[ModelInfo] = []

    visible_accounts = []
    active_accounts = []
    quota_lookup = {}
    accounts_lookup = {}
    cloudcode_check_failed = False
    try:
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager
        from app.api.v1.cloudcode import _visible_cloudcode_accounts

        cloudcode_manager = get_cloudcode_manager()
        all_accounts = cloudcode_manager.list_accounts()
        if user:
            visible_accounts, _, _ = await _visible_cloudcode_accounts(all_accounts, user, db)
        active_accounts = [account for account in visible_accounts if account.is_available]

        for account in active_accounts:
            for model_name, model_quota in (account.quotas or {}).items():
                percentage = float(account.get_model_quota(model_name) or 0)
                quota_lookup[model_name] = max(quota_lookup.get(model_name, 0), percentage)
                if account.has_quota_for_model(model_name):
                    accounts_lookup[model_name] = accounts_lookup.get(model_name, 0) + 1

        from app.services.infrastructure.ai_providers.cloudcode_provider_service import cloudcode_upstream_id

        for model_def in _cloudcode_catalog_for_accounts(visible_accounts):
            upstream_id = cloudcode_upstream_id(model_def["id"])
            quota = quota_lookup.get(upstream_id, 0)
            accounts = accounts_lookup.get(upstream_id, 0)
            blocked = any(
                upstream_id in account.quotas
                and account.get_model_quota(upstream_id) >= 10
                and callable(check := getattr(account, "is_model_access_blocked", None))
                and check(upstream_id)
                for account in active_accounts
            )
            if accounts:
                status = "available"
            elif not visible_accounts:
                status = "no_account"
            elif not active_accounts:
                status = "account_disabled"
            elif not any(account.quotas for account in active_accounts):
                status = "check_failed"
            elif blocked:
                status = "model_access_denied"
            elif any(_recent_retired_model_failure(account, upstream_id) for account in active_accounts):
                status = "upstream_unavailable"
            elif any(upstream_id in account.quotas for account in active_accounts):
                status = "no_quota"
            else:
                status = "model_not_listed"
            observed = upstream_id in quota_lookup
            reported = any(upstream_id in (account.quotas or {}) for account in visible_accounts)
            verified = any(
                callable(check := getattr(account, "has_recent_model_success", None)) and check(upstream_id)
                for account in active_accounts
            )
            if accounts and not verified:
                status = "listed_unverified"
            models.append(_model_info(
                {**model_def, "catalog_source": "account_reported" if reported else "supported_catalog"}, "cloudcode", accounts > 0, quota if observed else None,
                status=status, access_status="temporarily_denied" if status == "model_access_denied" else "verified_recently" if verified else "unverified",
            ))
    except Exception:
        cloudcode_check_failed = True
        models.clear()

    provider_models = dict(zip(
        ("cloudflare", "gemini", "groq", "openrouter", "stability"),
        await asyncio.gather(*(_provider_model_probe(provider, user, refresh=refresh) for provider in ("cloudflare", "gemini", "groq", "openrouter", "stability"))),
    ))
    provider_capacity = {}
    if user:
        capacity_providers = sorted(provider for provider, (ids, _) in provider_models.items() if ids and provider in ("cloudflare", "groq", "stability"))
        if capacity_providers:
            capacities = await asyncio.gather(
                *(get_provider_capacity(str(user.id), provider, refresh=refresh) for provider in capacity_providers),
                return_exceptions=True,
            )
            provider_capacity = {
                provider: capacity for provider, capacity in zip(capacity_providers, capacities)
                if not isinstance(capacity, BaseException)
            }
    for model_def in OTHER_MODELS:
        provider = model_def["provider"]
        listed_ids, probe_status = provider_models[provider]
        if model_def["id"] not in listed_ids:
            continue
        available = probe_status == "listed"
        status = "listed_unverified" if available else probe_status if probe_status in ("no_quota", "check_failed", "missing_key", "invalid_key") else "model_not_listed"
        if available and user:
            observed = await get_model_runtime_status(str(user.id), provider, model_def["id"])
            if observed:
                status = observed
                available = observed == "available"
        verified = provider == "cloudcode" and any(
            account.is_available
            and callable(check := getattr(account, "has_recent_model_success", None))
            and check(model_def["id"])
            for account in visible_accounts
        )
        capacity = provider_capacity.get(provider)
        models.append(_model_info(
            {**model_def, "catalog_source": "provider_reported" if model_def["id"] in listed_ids else "supported_catalog"}, provider, available,
            status=status,
            access_status=("verified_recently" if verified else "unverified") if provider == "cloudcode" else "not_applicable",
            quota_kind=capacity.kind if capacity else None,
            remaining_credits=capacity.remaining_credits if capacity else None,
            quota=capacity.percentage if capacity else None,
        ))

    for model_def in IMAGE_GEN_MODELS:
        provider = model_def["provider"]
        available = False
        status = "missing_key"

        if provider == "cloudflare":
            listed_ids, status = provider_models[provider]
            if model_def["id"] not in listed_ids:
                continue
            available = status == "listed"
            status = "available" if available else status
        elif provider == "stability":
            listed_ids, status = provider_models[provider]
            if _model_info(model_def, provider, False).upstream_id not in listed_ids:
                continue
            available = status == "key_verified"
        elif provider == "pollinations":
            available = bool(os.getenv("POLLINATIONS_API_KEY", "").strip())
            if not available:
                continue
            status = "configured_unverified" if available else "missing_configuration"
        elif provider == "cloudcode":
            if not any(model_def["id"] in (account.quotas or {}) for account in visible_accounts):
                continue
            if cloudcode_check_failed:
                status = "check_failed"
            elif not visible_accounts:
                status = "no_account"
            elif not any(account.is_available for account in visible_accounts):
                status = "account_disabled"
            elif not any(account.quotas for account in visible_accounts if account.is_available):
                status = "check_failed"
            elif any(model_def["id"] in account.quotas for account in visible_accounts if account.is_available):
                available = any(account.is_available and account.has_quota_for_model(model_def["id"]) for account in visible_accounts)
                status = "available" if available else "no_quota"
            else:
                status = "model_not_listed"
        elif provider == "gemini":
            listed_ids, probe_status = provider_models["gemini"]
            available = probe_status == "listed" and model_def["id"] in listed_ids
            status = "available" if available else "model_not_listed" if probe_status == "listed" else probe_status

        capacity = provider_capacity.get(provider)
        quota = quota_lookup.get(model_def["id"]) if provider == "cloudcode" else capacity.percentage if capacity else None
        source = "account_reported" if provider == "cloudcode" and any(
            model_def["id"] in (account.quotas or {}) for account in visible_accounts
        ) else "provider_reported" if provider == "cloudflare" else "supported_catalog"
        published = {**model_def, "catalog_source": source}
        if provider == "stability":
            published["id"] = _model_info(model_def, provider, available).upstream_id
        if available and provider != "cloudcode" and user:
            observed = await get_model_runtime_status(str(user.id), provider, published["id"])
            status = observed or "listed_unverified"
            available = observed not in ("rate_limited", "no_quota", "payment_required", "upstream_unavailable")
        elif available and provider == "cloudcode":
            verified = any(
                callable(check := getattr(account, "has_recent_model_success", None)) and check(model_def["id"])
                for account in active_accounts
            )
            if not verified:
                status = "listed_unverified"
        models.append(_model_info(
            published, provider, available, quota, status=status,
            quota_kind=capacity.kind if capacity else None,
            remaining_credits=capacity.remaining_credits if capacity else None,
        ))

    models.sort(key=lambda m: m.priority)
    return ModelsListResponse(models=models, total=len(models))


@router.get("/available")
async def list_available_models(
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """List only available models."""
    response = await list_all_models(user, db, refresh=False)
    available = [m for m in response.models if m.available]
    return {"models": available, "total": len(available)}


@router.get("/by-provider/{provider}")
async def list_models_by_provider(
    provider: str,
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """List models for a specific provider."""
    response = await list_all_models(user, db, refresh=False)
    filtered = [m for m in response.models if m.provider == provider]
    return {"models": filtered, "total": len(filtered)}


@router.get("/by-type/{model_type}")
async def list_models_by_type(
    model_type: str,
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """List models by type: text, image, thinking."""
    response = await list_all_models(user, db, refresh=False)
    filtered = [m for m in response.models if m.type == model_type]
    return {"models": filtered, "total": len(filtered)}
