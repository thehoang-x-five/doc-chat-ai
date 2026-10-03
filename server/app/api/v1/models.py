"""Unified model listing API.

Lists all available models from all providers and attaches product-owned
ranking metadata so the frontend does not guess model quality.
"""
import asyncio
import hashlib
import time
from typing import List, Optional

import httpx

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional
from app.services.auth.user_api_key_store import get_user_api_key
from app.db.models import User
from app.db.session import get_db

router = APIRouter(prefix="/models", tags=["Models"])


class ModelInfo(BaseModel):
    """Model information."""

    id: str = Field(..., description="Model ID")
    name: str = Field(..., description="Display name")
    provider: str = Field(..., description="Provider name")
    type: str = Field(..., description="Model type: text, image, thinking")
    priority: int = Field(..., description="Router priority; lower means earlier preference")
    available: bool = Field(..., description="Whether model is currently available")
    quota: Optional[float] = Field(None, description="Quota percentage, when provider exposes it")
    description: Optional[str] = Field(None, description="Model description")
    quality_score: int = Field(..., ge=0, le=100, description="Product quality score; higher is better")
    quality_tier: str = Field(..., description="Quality tier: elite, high, standard, basic")
    recommended_for: List[str] = Field(default_factory=list, description="Primary recommended use cases")
    ranking_reason: str = Field(..., description="Human-readable ranking rationale")
    ranking_source: str = Field("product_catalog_v1", description="Ranking metadata source/version")


class ModelsListResponse(BaseModel):
    """Models list response."""

    models: List[ModelInfo]
    total: int


_LEGACY_CLOUDCODE_MODELS = [
    {
        "id": "claude-sonnet-4-6",
        "name": "Claude 4.6 Sonnet",
        "type": "text",
        "priority": 0,
        "description": "Strong Claude model for complex tasks.",
        "quality_score": 98,
        "quality_tier": "elite",
        "recommended_for": ["reasoning", "writing", "coding", "study tutoring"],
        "ranking_reason": "Best general-purpose quality in the Cloud Code catalog.",
    },
    {
        "id": "claude-opus-4-6-thinking",
        "name": "Claude 4.6 Opus (Thinking)",
        "type": "thinking",
        "priority": 1,
        "description": "Claude with extended thinking capability.",
        "quality_score": 99,
        "quality_tier": "elite",
        "recommended_for": ["deep reasoning", "planning", "code review", "multi-step tasks"],
        "ranking_reason": "Extended reasoning variant for difficult tasks.",
    },
    {
        "id": "gemini-3.6-flash-high",
        "name": "Gemini 3.6 Flash High",
        "type": "text",
        "priority": 2,
        "description": "Highest-quality Gemini 3.6 Flash route.",
        "quality_score": 94,
        "quality_tier": "elite",
        "recommended_for": ["analysis", "research synthesis", "complex study content"],
        "ranking_reason": "Highest-quality Flash tier currently exposed by Cloud Code.",
    },
    {
        "id": "gemini-3.1-pro-high",
        "name": "Gemini 3.1 Pro High",
        "type": "text",
        "priority": 3,
        "description": "High-quality Gemini Pro route.",
        "quality_score": 95,
        "quality_tier": "elite",
        "recommended_for": ["long context", "analysis", "multimodal planning"],
        "ranking_reason": "High-quality Gemini Pro route with strong long-context behavior.",
    },
    {
        "id": "gemini-2.5-pro",
        "name": "Gemini 2.5 Pro",
        "type": "text",
        "priority": 4,
        "description": "Gemini Pro with long context support.",
        "quality_score": 91,
        "quality_tier": "high",
        "recommended_for": ["long context", "document reasoning", "study Q&A"],
        "ranking_reason": "Reliable long-context Pro model.",
    },
    {
        "id": "gemini-3-flash",
        "name": "Gemini 3 Flash",
        "type": "text",
        "priority": 5,
        "description": "Fast Gemini route for quick responses.",
        "quality_score": 86,
        "quality_tier": "high",
        "recommended_for": ["fast answers", "summaries", "daily study chat"],
        "ranking_reason": "Good quality-speed balance.",
    },
    {
        "id": "gemini-2.5-flash",
        "name": "Gemini 2.5 Flash",
        "type": "text",
        "priority": 6,
        "description": "Fast and efficient Gemini model.",
        "quality_score": 82,
        "quality_tier": "standard",
        "recommended_for": ["fast answers", "low latency", "simple explanations"],
        "ranking_reason": "Efficient model for routine chat.",
    },
    {
        "id": "gemini-3.1-pro-low",
        "name": "Gemini 3.1 Pro Low",
        "type": "text",
        "priority": 7,
        "description": "Lower route of Gemini Pro.",
        "quality_score": 78,
        "quality_tier": "standard",
        "recommended_for": ["fallback", "general Q&A"],
        "ranking_reason": "Lower-cost/lower-route Pro fallback.",
    },
    {
        "id": "gemini-2.5-flash-thinking",
        "name": "Gemini 2.5 Flash (Thinking)",
        "type": "thinking",
        "priority": 8,
        "description": "Gemini Flash with thinking capability.",
        "quality_score": 84,
        "quality_tier": "high",
        "recommended_for": ["step-by-step reasoning", "math help", "planning"],
        "ranking_reason": "Flash model with extra reasoning behavior.",
    },
    {
        "id": "gemini-2.5-flash-lite",
        "name": "Gemini 2.5 Flash Lite",
        "type": "text",
        "priority": 9,
        "description": "Lightweight Gemini model.",
        "quality_score": 70,
        "quality_tier": "basic",
        "recommended_for": ["short answers", "cheap fallback"],
        "ranking_reason": "Lightweight fallback model.",
    },
    {
        "id": "gemini-3.1-flash-image",
        "name": "Gemini 3.1 Flash Image",
        "type": "image",
        "priority": 51,
        "description": "Gemini route for image understanding.",
        "quality_score": 90,
        "quality_tier": "high",
        "recommended_for": ["image understanding", "visual reasoning"],
        "ranking_reason": "Strong Cloud Code image/vision route.",
    },
    {
        "id": "gemini-3.6-flash-medium",
        "name": "Gemini 3.6 Flash Medium",
        "type": "text",
        "priority": 10,
        "description": "Balanced Gemini 3.6 Flash route.",
        "quality_score": 89,
        "quality_tier": "high",
        "recommended_for": ["summaries", "study content", "general chat"],
        "ranking_reason": "Balanced quality and latency for daily study workflows.",
    },
    {
        "id": "gemini-3.6-flash-low",
        "name": "Gemini 3.6 Flash Low",
        "type": "text",
        "priority": 11,
        "description": "Fast Gemini 3.6 route.",
        "quality_score": 85,
        "quality_tier": "high",
        "recommended_for": ["fast answers", "short summaries"],
        "ranking_reason": "Low-latency current-generation Cloud Code route.",
    },
    {
        "id": "gemini-3.5-flash-low",
        "name": "Gemini 3.5 Flash Low",
        "type": "text",
        "priority": 12,
        "description": "Efficient Gemini 3.5 route.",
        "quality_score": 83,
        "quality_tier": "standard",
        "recommended_for": ["routine transformations", "fast chat"],
        "ranking_reason": "Stable and efficient route for routine learning tasks.",
    },
    {
        "id": "gemini-3.1-flash-lite",
        "name": "Gemini 3.1 Flash Lite",
        "type": "text",
        "priority": 13,
        "description": "Lightweight current Cloud Code route.",
        "quality_score": 74,
        "quality_tier": "basic",
        "recommended_for": ["short answers", "low-cost fallback"],
        "ranking_reason": "Current lightweight fallback exposed by Cloud Code quota.",
    },
]

# Stable product catalog for the upstream routes exposed by Antigravity v4.5.1.
CLOUDCODE_MODELS = [
    {
        "id": "claude-opus-4-6-thinking",
        "name": "Claude 4.6 Opus (Thinking)",
        "type": "thinking",
        "priority": 0,
        "description": "Extended reasoning for the most difficult tasks.",
        "quality_score": 99,
        "quality_tier": "elite",
        "recommended_for": ["deep reasoning", "planning", "code review"],
        "ranking_reason": "Highest reasoning capability in the current Cloud Code catalog.",
    },
    {
        "id": "claude-sonnet-4-6",
        "name": "Claude 4.6 Sonnet",
        "type": "thinking",
        "priority": 1,
        "description": "Strong general-purpose model for study, writing and code.",
        "quality_score": 98,
        "quality_tier": "elite",
        "recommended_for": ["reasoning", "writing", "coding", "study tutoring"],
        "ranking_reason": "Best balance of quality and latency among current Claude routes.",
    },
    {
        "id": "gemini-3.1-pro-high",
        "name": "Gemini 3.1 Pro High",
        "type": "thinking",
        "priority": 2,
        "description": "High-effort Gemini Pro route with long multimodal context.",
        "quality_score": 96,
        "quality_tier": "elite",
        "recommended_for": ["long context", "document reasoning", "multimodal analysis"],
        "ranking_reason": "Routes to the current Gemini Pro agent with calibrated reasoning.",
    },
    {
        "id": "gemini-3.5-flash-high",
        "name": "Gemini 3.5 Flash High",
        "type": "thinking",
        "priority": 3,
        "description": "High-effort Flash route for complex but responsive tasks.",
        "quality_score": 94,
        "quality_tier": "elite",
        "recommended_for": ["analysis", "research synthesis", "complex study content"],
        "ranking_reason": "Current high Flash tier backed by the Gemini Flash agent.",
    },
    {
        "id": "gemini-3.1-pro-low",
        "name": "Gemini 3.1 Pro Low",
        "type": "thinking",
        "priority": 4,
        "description": "Lower-effort Pro route for efficient document reasoning.",
        "quality_score": 90,
        "quality_tier": "high",
        "recommended_for": ["document Q&A", "analysis", "structured extraction"],
        "ranking_reason": "Keeps Pro capabilities with a smaller reasoning budget.",
    },
    {
        "id": "gemini-3.5-flash-medium",
        "name": "Gemini 3.5 Flash Medium",
        "type": "thinking",
        "priority": 5,
        "description": "Balanced Flash route for daily learning workflows.",
        "quality_score": 89,
        "quality_tier": "high",
        "recommended_for": ["summaries", "transformations", "general chat"],
        "ranking_reason": "Balanced reasoning budget and response latency.",
    },
    {
        "id": "gemini-3.5-flash-low",
        "name": "Gemini 3.5 Flash Low",
        "type": "thinking",
        "priority": 6,
        "description": "Fast Flash route for routine learning tasks.",
        "quality_score": 84,
        "quality_tier": "high",
        "recommended_for": ["fast answers", "short summaries", "routine chat"],
        "ranking_reason": "Lowest-latency member of the current Flash family.",
    },
    {
        "id": "gemini-3.1-flash-lite",
        "name": "Gemini 3.1 Flash Lite",
        "type": "text",
        "priority": 7,
        "description": "Lightweight route for simple and low-latency tasks.",
        "quality_score": 76,
        "quality_tier": "standard",
        "recommended_for": ["short answers", "classification", "simple extraction"],
        "ranking_reason": "Current lightweight checkpoint with no reasoning overhead.",
    },
]

CLOUDCODE_QUOTA_CANDIDATES = {
    "claude-opus-4-6-thinking": ("claude-opus-4-6-thinking",),
    "claude-sonnet-4-6": ("claude-sonnet-4-6",),
    "gemini-3.1-pro-high": ("gemini-pro-agent", "gemini-3.1-pro-high"),
    "gemini-3.1-pro-low": ("gemini-3.1-pro-low",),
    "gemini-3.5-flash-high": ("gemini-3-flash-agent",),
    "gemini-3.5-flash-medium": ("gemini-3.5-flash-low",),
    "gemini-3.5-flash-low": ("gemini-3.5-flash-extra-low",),
    "gemini-3.1-flash-lite": ("gemini-3.1-flash-lite",),
    "gemini-3.1-flash-image": ("gemini-3.1-flash-image",),
}


OTHER_MODELS = [
    {
        "id": "deepseek-chat",
        "name": "DeepSeek V3",
        "provider": "deepseek",
        "type": "text",
        "priority": 20,
        "description": "Strong open model via DeepSeek API.",
        "quality_score": 88,
        "quality_tier": "high",
        "recommended_for": ["coding", "analysis", "general chat"],
        "ranking_reason": "Strong open model route when user API key is configured.",
    },
    {
        "id": "gemini-3.1-pro-preview",
        "name": "Gemini 3.1 Pro",
        "provider": "gemini",
        "type": "text",
        "priority": 21,
        "description": "Current Google Gemini Pro route via API.",
        "quality_score": 94,
        "quality_tier": "elite",
        "recommended_for": ["long context", "document Q&A"],
        "ranking_reason": "Current high-capability Gemini API reasoning model.",
    },
    {
        "id": "gemini-3.6-flash",
        "name": "Gemini 3.6 Flash",
        "provider": "gemini",
        "type": "text",
        "priority": 22,
        "description": "Current fast Google Gemini route via API.",
        "quality_score": 90,
        "quality_tier": "high",
        "recommended_for": ["fast answers", "summaries"],
        "ranking_reason": "Current low-latency Gemini API model.",
    },
    {
        "id": "openai/gpt-oss-120b",
        "name": "GPT-OSS 120B",
        "provider": "groq",
        "type": "text",
        "priority": 23,
        "description": "Production reasoning model hosted by Groq.",
        "quality_score": 90,
        "quality_tier": "high",
        "recommended_for": ["reasoning", "document Q&A", "open model tasks"],
        "ranking_reason": "Groq-recommended production replacement for Llama 3.3 70B.",
    },
]

IMAGE_GEN_MODELS = [
    {
        "id": "gemini-3.1-flash-image",
        "name": "Gemini 3.1 Flash Image",
        "provider": "cloudcode",
        "type": "image",
        "priority": 50,
        "description": "Current Cloud Code image generation route.",
        "quality_score": 90,
        "quality_tier": "elite",
        "recommended_for": ["image generation", "reference-image editing"],
        "ranking_reason": "Dedicated image quota bucket in the current Cloud Code catalog.",
    },
    {
        "id": "flux-schnell",
        "name": "FLUX.1-schnell",
        "provider": "together",
        "type": "image",
        "priority": 55,
        "description": "Strong free image model; high quality and fast.",
        "quality_score": 88,
        "quality_tier": "high",
        "recommended_for": ["image generation", "illustrations", "fast drafts"],
        "ranking_reason": "Best configured free image generation route.",
    },
    {
        "id": "sdxl",
        "name": "Stable Diffusion XL",
        "provider": "huggingface",
        "type": "image",
        "priority": 53,
        "description": "Good quality image generation with free-tier limits.",
        "quality_score": 78,
        "quality_tier": "standard",
        "recommended_for": ["image generation", "study visuals"],
        "ranking_reason": "Reliable open image model when Hugging Face key is configured.",
    },
    {
        "id": "flux",
        "name": "FLUX",
        "provider": "pollinations",
        "type": "image",
        "priority": 52,
        "description": "Free image generation with no API key.",
        "quality_score": 72,
        "quality_tier": "standard",
        "recommended_for": ["free image generation", "quick drafts"],
        "ranking_reason": "Always available, but quality/control is lower than keyed providers.",
    },
    {
        "id": "stable-diffusion",
        "name": "Stable Diffusion v1.6",
        "provider": "stability",
        "type": "image",
        "priority": 56,
        "description": "Original Stable Diffusion route.",
        "quality_score": 68,
        "quality_tier": "basic",
        "recommended_for": ["simple image generation"],
        "ranking_reason": "Older image model; useful fallback.",
    },
]


def _has_provider_key(provider: str, user: Optional[User]) -> bool:
    user_id = str(user.id) if user else ""
    return bool(get_user_api_key(user_id, provider))


_PROVIDER_MODEL_CACHE: dict[tuple[str, str, str], tuple[float, set[str]]] = {}


async def _provider_model_ids(provider: str, user: Optional[User]) -> set[str]:
    """Return models the user's credential can currently access, with a short cache."""
    if not user:
        return set()
    raw_keys = get_user_api_key(str(user.id), provider) or ""
    keys = [value.strip() for value in raw_keys.split(",") if value.strip()]
    if not keys:
        return set()

    fingerprint = hashlib.sha256(raw_keys.encode("utf-8")).hexdigest()[:16]
    cache_key = (str(user.id), provider, fingerprint)
    cached = _PROVIDER_MODEL_CACHE.get(cache_key)
    now = time.monotonic()
    if cached and cached[0] > now:
        return cached[1]

    from app.core.config import settings

    if provider == "gemini":
        endpoint = f"{settings.GEMINI_BASE_URL.rstrip('/')}/models"
    elif provider == "groq":
        endpoint = f"{settings.GROQ_BASE_URL.rstrip('/')}/models"
    elif provider == "deepseek":
        endpoint = f"{settings.DEEPSEEK_BASE_URL.rstrip('/')}/models"
    else:
        return set()

    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
        for api_key in keys:
            try:
                if provider == "gemini":
                    response = await client.get(endpoint, params={"key": api_key})
                else:
                    response = await client.get(endpoint, headers={"Authorization": f"Bearer {api_key}"})
                if response.status_code != 200:
                    continue
                payload = response.json()
                rows = payload.get("models") if provider == "gemini" else payload.get("data")
                model_ids = {
                    str(row.get("name") if provider == "gemini" else row.get("id", "")).removeprefix("models/")
                    for row in (rows or [])
                    if isinstance(row, dict)
                }
                model_ids.discard("")
                _PROVIDER_MODEL_CACHE[cache_key] = (now + 300.0, model_ids)
                return model_ids
            except (httpx.HTTPError, ValueError):
                continue

    _PROVIDER_MODEL_CACHE[cache_key] = (now + 30.0, set())
    return set()


def _model_info(model_def: dict, provider: str, available: bool, quota: Optional[float] = None) -> ModelInfo:
    return ModelInfo(
        id=model_def["id"],
        name=model_def["name"],
        provider=provider,
        type=model_def["type"],
        priority=model_def["priority"],
        available=available,
        quota=quota,
        description=model_def.get("description"),
        quality_score=int(model_def.get("quality_score", 50)),
        quality_tier=model_def.get("quality_tier", "standard"),
        recommended_for=list(model_def.get("recommended_for", [])),
        ranking_reason=model_def.get("ranking_reason", "Ranked from the product model catalog."),
        ranking_source="product_catalog_v1",
    )


@router.get("", response_model=ModelsListResponse)
async def list_all_models(
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """List all models from all providers."""
    models: List[ModelInfo] = []

    try:
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager
        from app.api.v1.cloudcode import _visible_cloudcode_accounts

        cloudcode_manager = get_cloudcode_manager()
        all_accounts = cloudcode_manager.list_accounts()
        visible_accounts = []
        if user:
            visible_accounts, _, _ = await _visible_cloudcode_accounts(all_accounts, user, db)

        quota_lookup = {}
        accounts_lookup = {}
        for account in visible_accounts:
            if not account.is_available:
                continue
            for model_name, model_quota in (account.quotas or {}).items():
                percentage = float(account.get_model_quota(model_name) or 0)
                quota_lookup[model_name] = max(quota_lookup.get(model_name, 0), percentage)
                if account.has_quota_for_model(model_name):
                    accounts_lookup[model_name] = accounts_lookup.get(model_name, 0) + 1

        for model_def in CLOUDCODE_MODELS:
            model_id = model_def["id"]
            candidates = CLOUDCODE_QUOTA_CANDIDATES.get(model_id, (model_id,))
            quota = max((quota_lookup.get(candidate, 0) for candidate in candidates), default=0)
            accounts = max((accounts_lookup.get(candidate, 0) for candidate in candidates), default=0)
            models.append(_model_info(model_def, "cloudcode", accounts > 0, quota if accounts > 0 else None))
    except Exception:
        for model_def in CLOUDCODE_MODELS:
            models.append(_model_info(model_def, "cloudcode", False, None))

    provider_models = dict(zip(
        ("deepseek", "gemini", "groq"),
        await asyncio.gather(*(_provider_model_ids(provider, user) for provider in ("deepseek", "gemini", "groq"))),
    ))
    for model_def in OTHER_MODELS:
        provider = model_def["provider"]
        available = model_def["id"] in provider_models.get(provider, set())
        models.append(_model_info(model_def, provider, available, None))

    for model_def in IMAGE_GEN_MODELS:
        provider = model_def["provider"]
        available = False

        if provider == "together":
            available = _has_provider_key("together", user)
        elif provider == "pollinations":
            available = True
        elif provider == "huggingface":
            available = _has_provider_key("huggingface", user)
        elif provider == "cloudcode":
            try:
                from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager
                from app.api.v1.cloudcode import _visible_cloudcode_accounts

                manager = get_cloudcode_manager()
                if manager and user:
                    visible_accounts, _, _ = await _visible_cloudcode_accounts(manager.list_accounts(), user, db)
                    available = any(
                        account.is_available and account.has_quota_for_model(model_def["id"])
                        for account in visible_accounts
                    )
            except Exception:
                available = False
        elif provider == "stability":
            available = _has_provider_key("stability", user)
        elif provider == "gemini":
            available = _has_provider_key("gemini", user)

        models.append(_model_info(model_def, provider, available, None))

    models.sort(key=lambda m: m.priority)
    return ModelsListResponse(models=models, total=len(models))


@router.get("/available")
async def list_available_models(
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """List only available models."""
    response = await list_all_models(user, db)
    available = [m for m in response.models if m.available]
    return {"models": available, "total": len(available)}


@router.get("/by-provider/{provider}")
async def list_models_by_provider(
    provider: str,
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """List models for a specific provider."""
    response = await list_all_models(user, db)
    filtered = [m for m in response.models if m.provider == provider]
    return {"models": filtered, "total": len(filtered)}


@router.get("/by-type/{model_type}")
async def list_models_by_type(
    model_type: str,
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """List models by type: text, image, thinking."""
    response = await list_all_models(user, db)
    filtered = [m for m in response.models if m.type == model_type]
    return {"models": filtered, "total": len(filtered)}
