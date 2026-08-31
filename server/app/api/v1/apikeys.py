"""
API Keys management endpoints for free AI providers.
Allows users to configure their own API keys for supported cloud providers.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import asyncio
import httpx

from app.api.deps import get_current_user
from app.db.models import User
from app.services.auth.user_api_key_store import (
    SUPPORTED_PROVIDERS,
    delete_user_api_key,
    get_user_api_key,
    list_user_api_key_metadata,
    save_user_api_key,
    set_user_api_key_validity,
    split_configured_keys,
)

router = APIRouter(prefix="/apikeys", tags=["API Keys"])



class ApiKeyInfo(BaseModel):
    provider: str
    hasKey: bool
    lastUpdated: Optional[str] = None
    isValid: Optional[bool] = None


class SaveApiKeyRequest(BaseModel):
    provider: str
    api_key: str


class TestApiKeyResponse(BaseModel):
    valid: bool
    error: Optional[str] = None


@router.get("", response_model=List[ApiKeyInfo])
async def get_api_keys(user: User = Depends(get_current_user)):
    """Get list of configured API keys for current user."""
    user_keys = list_user_api_key_metadata(str(user.id))
    
    result = []
    
    for provider in SUPPORTED_PROVIDERS:
        key_info = user_keys.get(provider, {})
        has_key = bool(key_info.get("api_key"))
        
        is_valid = key_info.get("is_valid")

        result.append(ApiKeyInfo(
            provider=provider,
            hasKey=has_key,
            lastUpdated=key_info.get("last_updated"),
            isValid=is_valid,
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
    save_user_api_key(str(user.id), request.provider, request.api_key)
    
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
    """Test if an API key is valid."""
    if provider not in SUPPORTED_PROVIDERS:
        return TestApiKeyResponse(valid=False, error="Invalid provider")

    user_id = str(user.id)
    api_key = get_user_api_key(user_id, provider, require_valid=False)
    
    if not api_key:
        return TestApiKeyResponse(valid=False, error="No API key configured")
    
    try:
        keys_to_test = split_configured_keys(api_key)
        test_results = await asyncio.gather(
            *(_test_provider_key(provider, key) for key in keys_to_test)
        )

        is_valid = any(test_results)
        
        # Update validity status
        set_user_api_key_validity(user_id, provider, is_valid)
        if is_valid:
            return TestApiKeyResponse(valid=True)
        else:
            return TestApiKeyResponse(valid=False, error="All configured API keys failed validation")
            
    except Exception as e:
        set_user_api_key_validity(user_id, provider, False)
        return TestApiKeyResponse(valid=False, error=str(e))


async def _test_provider_key(provider: str, api_key: str) -> bool:
    """Test if a provider API key is valid."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            if provider == "groq":
                response = await client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )
                return response.status_code == 200
                
            elif provider == "deepseek":
                response = await client.get(
                    "https://api.deepseek.com/v1/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )
                return response.status_code == 200
                
            elif provider == "gemini":
                response = await client.get(
                    f"https://generativelanguage.googleapis.com/v1/models?key={api_key}"
                )
                return response.status_code == 200
                
            elif provider == "together":
                response = await client.get(
                    "https://api.together.xyz/v1/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )
                return response.status_code == 200
            
            elif provider == "huggingface":
                response = await client.get(
                    "https://huggingface.co/api/whoami-v2",
                    headers={"Authorization": f"Bearer {api_key}"}
                )
                return response.status_code == 200
            
            elif provider == "stability":
                response = await client.get(
                    "https://api.stability.ai/v1/user/account",
                    headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
                )
                return response.status_code == 200
                
            return False
            
        except Exception:
            return False

