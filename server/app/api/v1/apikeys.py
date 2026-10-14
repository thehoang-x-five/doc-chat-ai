"""
API Keys management endpoints for supported AI providers.
Allows users to configure their own API keys for supported cloud providers.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
import asyncio

from app.api.deps import get_current_user
from app.db.models import User
from app.services.auth.user_api_key_store import (
    SUPPORTED_PROVIDERS,
    delete_user_api_key,
    list_user_api_key_metadata,
    save_user_api_key,
)
from app.services.infrastructure.ai_providers.provider_availability import get_provider_probe

router = APIRouter(prefix="/apikeys", tags=["API Keys"])



class ApiKeyInfo(BaseModel):
    provider: str
    hasKey: bool
    lastUpdated: Optional[str] = None
    isValid: Optional[bool] = None
    status: str = "missing_key"
    checkedAt: Optional[str] = None
    accountId: Optional[str] = None


class SaveApiKeyRequest(BaseModel):
    provider: str
    api_key: str
    account_id: Optional[str] = None


class TestApiKeyResponse(BaseModel):
    valid: Optional[bool]
    status: str = "check_failed"
    error: Optional[str] = None


@router.get("", response_model=List[ApiKeyInfo])
async def get_api_keys(user: User = Depends(get_current_user), refresh: bool = Query(False)):
    """Get list of configured API keys for current user."""
    user_keys = list_user_api_key_metadata(str(user.id))
    probes = dict(zip(SUPPORTED_PROVIDERS, await asyncio.gather(*(
        get_provider_probe(str(user.id), provider, refresh=refresh) for provider in SUPPORTED_PROVIDERS
    ))))
    
    result = []
    
    for provider in SUPPORTED_PROVIDERS:
        key_info = user_keys.get(provider, {})
        has_key = bool(key_info.get("api_key"))
        
        probe = probes[provider]

        result.append(ApiKeyInfo(
            provider=provider,
            hasKey=has_key,
            lastUpdated=key_info.get("last_updated"),
            isValid=probe.key_valid,
            status=probe.status,
            checkedAt=probe.checked_at,
            accountId=key_info.get("account_id") if provider == "cloudflare" else None,
        ))
    
    return result


@router.post("")
async def save_api_key(
    request: SaveApiKeyRequest,
    user: User = Depends(get_current_user)
):
    """Save an API key for a provider."""
    if request.provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(status_code=400, detail="Invalid provider")
    if not request.api_key.strip():
        raise HTTPException(status_code=400, detail="API key cannot be empty")
    try:
        if request.provider == "cloudflare":
            save_user_api_key(str(user.id), request.provider, request.api_key, account_id=request.account_id)
        else:
            save_user_api_key(str(user.id), request.provider, request.api_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    
    return {"success": True}


@router.delete("/{provider}")
async def delete_api_key(
    provider: str,
    user: User = Depends(get_current_user)
):
    """Delete an API key for a provider."""
    delete_user_api_key(str(user.id), provider)
    
    return {"success": True}


@router.post("/{provider}/test", response_model=TestApiKeyResponse)
async def test_api_key(
    provider: str,
    user: User = Depends(get_current_user)
):
    """Return authentication and capacity separately using the catalog probe."""
    if provider not in SUPPORTED_PROVIDERS:
        return TestApiKeyResponse(valid=False, status="unsupported_provider", error="Invalid provider")

    result = await get_provider_probe(str(user.id), provider, refresh=True)
    return TestApiKeyResponse(valid=result.key_valid, status=result.status)

