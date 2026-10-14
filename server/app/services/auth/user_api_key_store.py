"""Encrypted per-user API key persistence shared by API and runtime services."""

from __future__ import annotations

import json
import os
import re
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Optional

from app.core.config import settings
from app.services.auth.credential_crypto import (
    CURRENT_PREFIX,
    CredentialDecryptionError,
    decrypt_secret,
    encrypt_secret,
    needs_rotation,
)
from app.utils.time import utc_now


SUPPORTED_PROVIDERS = ("groq", "cloudflare", "gemini", "huggingface", "stability")
_ENCRYPTED_PREFIX = CURRENT_PREFIX
_api_keys_file = Path(settings.STORAGE_DIR) / "api_keys.json"
_api_keys_lock_file = Path(settings.STORAGE_DIR) / "api_keys.lock"
_store_lock = threading.RLock()


@contextmanager
def _interprocess_store_lock():
    """Serialize JSON read-modify-write operations across backend processes."""
    _api_keys_lock_file.parent.mkdir(parents=True, exist_ok=True)
    with _api_keys_lock_file.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _encrypt_value(value: str) -> str:
    return encrypt_secret(value)


def _decrypt_value(value: Optional[str]) -> str:
    return decrypt_secret(value)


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
    with _store_lock, _interprocess_store_lock():
        _refresh()
        changed = False
        for providers in _user_api_keys.values():
            if not isinstance(providers, dict):
                continue
            for key_info in providers.values():
                if not isinstance(key_info, dict):
                    continue
                value = key_info.get("api_key")
                if needs_rotation(value):
                    try:
                        key_info["api_key"] = _encrypt_value(str(value))
                        key_info.pop("credential_error", None)
                    except CredentialDecryptionError as exc:
                        key_info["is_valid"] = False
                        key_info["credential_error"] = str(exc)
                    changed = True
        if changed:
            _save()


def list_user_api_key_metadata(user_id: str) -> dict[str, dict[str, Any]]:
    """Return provider metadata without exposing decrypted secrets."""
    with _store_lock, _interprocess_store_lock():
        _refresh()
        records = _user_api_keys.get(str(user_id), {})
        return {
            provider: dict(records.get(provider, {}))
            for provider in SUPPORTED_PROVIDERS
        }


def save_user_api_key(user_id: str, provider: str, new_value: str, *, account_id: Optional[str] = None) -> None:
    """Prepend new keys and preserve older values as rotation fallbacks."""
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError("Invalid provider")
    if not new_value.strip():
        raise ValueError("API key cannot be empty")
    if provider == "cloudflare" and not re.fullmatch(r"[a-fA-F0-9]{32}", account_id or ""):
        raise ValueError("Cloudflare Account ID must contain 32 hexadecimal characters")
    with _store_lock, _interprocess_store_lock():
        _refresh()
        records = _user_api_keys.setdefault(str(user_id), {})
        try:
            existing = _decrypt_value(records.get(provider, {}).get("api_key"))
        except CredentialDecryptionError:
            # A credential encrypted by a lost historical key cannot be merged.
            # The newly entered value replaces it and restores this provider.
            existing = ""
        if provider == "cloudflare" and records.get(provider, {}).get("account_id") != account_id:
            existing = ""
        records[provider] = {
            "api_key": _encrypt_value(_merge_new_keys_first(new_value, existing)),
            "last_updated": utc_now().isoformat(),
            "is_valid": None,
        }
        if provider == "cloudflare":
            records[provider]["account_id"] = account_id
        _save()


def delete_user_api_key(user_id: str, provider: str) -> None:
    with _store_lock, _interprocess_store_lock():
        _refresh()
        records = _user_api_keys.get(str(user_id), {})
        if provider in records:
            del records[provider]
            _save()


def set_user_api_key_validity(user_id: str, provider: str, is_valid: bool, *, expected_keys: Optional[str] = None, expected_account_id: Optional[str] = None) -> None:
    with _store_lock, _interprocess_store_lock():
        _refresh()
        records = _user_api_keys.get(str(user_id), {})
        if provider in records:
            if expected_account_id is not None and records[provider].get("account_id") != expected_account_id:
                return
            if expected_keys is not None:
                try:
                    if _decrypt_value(records[provider].get("api_key")) != expected_keys:
                        return
                except CredentialDecryptionError:
                    return
            if records[provider].get("is_valid") is bool(is_valid):
                return
            records[provider]["is_valid"] = bool(is_valid)
            _save()


def get_user_provider_credentials(user_id: str, provider: str, *, require_valid: bool = True) -> tuple[Optional[str], str]:
    """Read token rotation values and account ID from the same locked record."""
    if provider not in SUPPORTED_PROVIDERS:
        return None, ""
    with _store_lock, _interprocess_store_lock():
        _refresh()
        key_info = _user_api_keys.get(str(user_id), {}).get(provider, {})
        if require_valid and key_info.get("is_valid") is not True:
            return None, ""
        try:
            return _decrypt_value(key_info.get("api_key")) or None, key_info.get("account_id", "")
        except CredentialDecryptionError as exc:
            if key_info:
                key_info["is_valid"] = False
                key_info["credential_error"] = str(exc)
                _save()
            return None, ""


def get_user_api_key(user_id: str, provider: str, *, require_valid: bool = True) -> Optional[str]:
    """Return decrypted key rotation values for one request user/provider."""
    return get_user_provider_credentials(user_id, provider, require_valid=require_valid)[0]


_migrate_plaintext_keys()
