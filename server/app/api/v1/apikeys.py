"""
API Keys management endpoints for free AI providers.
Allows users to configure their own API keys for Groq, DeepSeek, Gemini API, Ollama.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import asyncio
import httpx
import json
import os
from pathlib import Path

from app.api.deps import get_current_user
from app.db.models import User
from app.core.config import settings

router = APIRouter(prefix="/apikeys", tags=["API Keys"])

SUPPORTED_PROVIDERS = ["groq", "deepseek", "gemini", "ollama", "together", "huggingface", "stability"]
_api_keys_file = Path(settings.STORAGE_DIR) / "api_keys.json"


def _load_user_api_keys() -> dict:
    if not _api_keys_file.exists():
        return {}
    try:
        with open(_api_keys_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_user_api_keys() -> None:
    _api_keys_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = _api_keys_file.with_suffix(".json.tmp")
    with open(temporary_file, "w", encoding="utf-8") as f:
        json.dump(_user_api_keys, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary_file, _api_keys_file)


_user_api_keys: dict = _load_user_api_keys()


def _split_configured_keys(value: Optional[str]) -> List[str]:
    """Split comma-separated API keys while preserving order."""
    if not value:
        return []
    return [key.strip() for key in value.split(",") if key.strip()]


def _merge_new_keys_first(provider: str, new_value: str, existing_value: Optional[str]) -> str:
    """Prepend newly submitted keys and keep previous keys as fallback."""
    if provider == "ollama":
        return new_value.strip()

    ordered_keys: List[str] = []
    for key in _split_configured_keys(new_value):
        if key not in ordered_keys:
            ordered_keys.append(key)

    for key in _split_configured_keys(existing_value):
        if key not in ordered_keys:
            ordered_keys.append(key)

    return ",".join(ordered_keys)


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
    user_keys = _user_api_keys.get(str(user.id), {})
    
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
    
    user_id = str(user.id)
    if user_id not in _user_api_keys:
        _user_api_keys[user_id] = {}
    
    existing_key = _user_api_keys[user_id].get(request.provider, {}).get("api_key")
    merged_key = _merge_new_keys_first(request.provider, request.api_key, existing_key)
    
    _user_api_keys[user_id][request.provider] = {
        "api_key": merged_key,
        "last_updated": datetime.utcnow().isoformat(),
        "is_valid": None,  # Will be set after testing
    }
    _save_user_api_keys()
    
    return {"success": True}


@router.delete("/{provider}")
async def delete_api_key(
    provider: str,
    user: User = Depends(get_current_user)
):
    """Delete an API key for a provider."""
    user_id = str(user.id)
    if user_id in _user_api_keys and provider in _user_api_keys[user_id]:
        del _user_api_keys[user_id][provider]
        _save_user_api_keys()
    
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
    user_keys = _user_api_keys.get(user_id, {})
    key_info = user_keys.get(provider, {})
    api_key = key_info.get("api_key")
    
    if not api_key:
        return TestApiKeyResponse(valid=False, error="No API key configured")
    
    try:
        keys_to_test = _split_configured_keys(api_key)
        if provider == "ollama":
            keys_to_test = [api_key]

        test_results = await asyncio.gather(
            *(_test_provider_key(provider, key) for key in keys_to_test)
        )

        is_valid = any(test_results)
        
        # Update validity status
        if user_id in _user_api_keys and provider in _user_api_keys[user_id]:
            _user_api_keys[user_id][provider]["is_valid"] = is_valid
            _save_user_api_keys()
        if is_valid:
            return TestApiKeyResponse(valid=True)
        else:
            return TestApiKeyResponse(valid=False, error="All configured API keys failed validation")
            
    except Exception as e:
        if user_id in _user_api_keys and provider in _user_api_keys[user_id]:
            _user_api_keys[user_id][provider]["is_valid"] = False
            _save_user_api_keys()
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
                
            elif provider == "ollama":
                # For Ollama, api_key is actually the base URL
                base_url = api_key.rstrip("/")
                response = await client.get(f"{base_url}/api/tags")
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


def get_user_api_key(user_id: str, provider: str) -> Optional[str]:
    """Return a tested user API key value for request-time provider routing."""
    user_keys = _user_api_keys.get(user_id, {})
    key_info = user_keys.get(provider, {})
    if key_info.get("is_valid") is not True:
        return None
    return key_info.get("api_key")
