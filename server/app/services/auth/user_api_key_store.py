"""Encrypted per-user API key persistence shared by API and runtime services."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import threading
from pathlib import Path
from typing import Any, Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings
from app.utils.time import utc_now


SUPPORTED_PROVIDERS = ("groq", "deepseek", "gemini", "together", "huggingface", "stability")
_ENCRYPTED_PREFIX = "enc:v1:"
_api_keys_file = Path(settings.STORAGE_DIR) / "api_keys.json"
_store_lock = threading.RLock()


def _encryption_key() -> bytes:
    return hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()


def _encrypt_value(value: str) -> str:
    if not value or value.startswith(_ENCRYPTED_PREFIX):
        return value
    nonce = os.urandom(12)
    encrypted = AESGCM(_encryption_key()).encrypt(nonce, value.encode("utf-8"), None)
    return _ENCRYPTED_PREFIX + base64.urlsafe_b64encode(nonce + encrypted).decode("ascii")


def _decrypt_value(value: Optional[str]) -> str:
    if not value:
        return ""
    if not value.startswith(_ENCRYPTED_PREFIX):
        return value
    raw = base64.urlsafe_b64decode(value[len(_ENCRYPTED_PREFIX):].encode("ascii"))
    return AESGCM(_encryption_key()).decrypt(raw[:12], raw[12:], None).decode("utf-8")


def _load() -> dict[str, Any]:
    if not _api_keys_file.exists():
        return {}
    try:
        with _api_keys_file.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


_user_api_keys: dict[str, Any] = _load()
_api_keys_mtime_ns = _api_keys_file.stat().st_mtime_ns if _api_keys_file.exists() else 0


def _save() -> None:
    global _api_keys_mtime_ns
    _api_keys_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = _api_keys_file.with_suffix(".json.tmp")
    with temporary_file.open("w", encoding="utf-8") as handle:
        json.dump(_user_api_keys, handle, indent=2, ensure_ascii=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary_file, _api_keys_file)
    _api_keys_mtime_ns = _api_keys_file.stat().st_mtime_ns


def _refresh() -> None:
    global _user_api_keys, _api_keys_mtime_ns
    current_mtime = _api_keys_file.stat().st_mtime_ns if _api_keys_file.exists() else 0
    if current_mtime != _api_keys_mtime_ns:
        _user_api_keys = _load()
        _api_keys_mtime_ns = current_mtime


def split_configured_keys(value: Optional[str]) -> list[str]:
    """Split comma-separated API keys while preserving order."""
    if not value:
        return []
    return [key.strip() for key in value.split(",") if key.strip()]


def _merge_new_keys_first(new_value: str, existing_value: Optional[str]) -> str:
    ordered: list[str] = []
    for key in [*split_configured_keys(new_value), *split_configured_keys(existing_value)]:
        if key not in ordered:
            ordered.append(key)
    return ",".join(ordered)


def _migrate_plaintext_keys() -> None:
    with _store_lock:
        changed = False
        for providers in _user_api_keys.values():
            if not isinstance(providers, dict):
                continue
            for key_info in providers.values():
                if not isinstance(key_info, dict):
                    continue
                value = key_info.get("api_key")
                if value and not str(value).startswith(_ENCRYPTED_PREFIX):
                    key_info["api_key"] = _encrypt_value(str(value))
                    changed = True
        if changed:
            _save()


def list_user_api_key_metadata(user_id: str) -> dict[str, dict[str, Any]]:
    """Return provider metadata without exposing decrypted secrets."""
    with _store_lock:
        _refresh()
        records = _user_api_keys.get(str(user_id), {})
        return {
            provider: dict(records.get(provider, {}))
            for provider in SUPPORTED_PROVIDERS
        }


def save_user_api_key(user_id: str, provider: str, new_value: str) -> None:
    """Prepend new keys and preserve older values as rotation fallbacks."""
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError("Invalid provider")
    if not new_value.strip():
        raise ValueError("API key cannot be empty")
    with _store_lock:
        _refresh()
        records = _user_api_keys.setdefault(str(user_id), {})
        existing = _decrypt_value(records.get(provider, {}).get("api_key"))
        records[provider] = {
            "api_key": _encrypt_value(_merge_new_keys_first(new_value, existing)),
            "last_updated": utc_now().isoformat(),
            "is_valid": None,
        }
        _save()


def delete_user_api_key(user_id: str, provider: str) -> None:
    with _store_lock:
        _refresh()
        records = _user_api_keys.get(str(user_id), {})
        if provider in records:
            del records[provider]
            _save()


def set_user_api_key_validity(user_id: str, provider: str, is_valid: bool) -> None:
    with _store_lock:
        _refresh()
        records = _user_api_keys.get(str(user_id), {})
        if provider in records:
            records[provider]["is_valid"] = bool(is_valid)
            _save()


def get_user_api_key(user_id: str, provider: str, *, require_valid: bool = True) -> Optional[str]:
    """Return decrypted key rotation values for one request user/provider."""
    with _store_lock:
        _refresh()
        key_info = _user_api_keys.get(str(user_id), {}).get(provider, {})
        if require_valid and key_info.get("is_valid") is not True:
            return None
        return _decrypt_value(key_info.get("api_key")) or None


_migrate_plaintext_keys()
