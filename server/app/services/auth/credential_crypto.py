"""Versioned credential encryption independent from JWT signing keys.

Version 3 embeds a non-secret key identifier so deployments can rotate the
credential key without guessing which key encrypted each record. Version 2 and
the JWT-backed version 1 remain readable only for one-time migration.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import os
import secrets
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings


CURRENT_PREFIX = "enc:v3:"
PREVIOUS_PREFIX = "enc:v2:"
LEGACY_PREFIX = "enc:v1:"


class CredentialDecryptionError(ValueError):
    """Raised when an encrypted credential cannot be opened by the keyring."""


def _installation_key_material() -> str:
    """Return the durable single-host installation key, creating it once."""
    key_file = Path(settings.STORAGE_DIR) / ".credential_encryption_key"
    key_file.parent.mkdir(parents=True, exist_ok=True)
    try:
        with key_file.open("x", encoding="ascii") as handle:
            handle.write(secrets.token_urlsafe(48))
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.chmod(key_file, 0o600)
        except OSError:
            pass
    except FileExistsError:
        pass
    material = key_file.read_text(encoding="ascii").strip()
    if not material:
        raise RuntimeError("Credential installation key is empty")
    return material


def _key(material: str) -> bytes:
    return hashlib.sha256(material.encode("utf-8")).digest()


def _key_id(material: str) -> str:
    return hashlib.sha256(_key(material)).hexdigest()[:16]


def _keyring() -> list[tuple[str, str]]:
    """Return active and migration keys in deterministic priority order."""
    configured = (settings.credential_encryption_key or "").strip()
    previous = [
        item.strip()
        for item in (settings.credential_encryption_previous_keys or "").split(",")
        if item.strip()
    ]
    installation = _installation_key_material()
    legacy_jwt = (settings.jwt_secret_key or "").strip()
    ordered: list[tuple[str, str]] = []
    candidates = [
        ("configured", configured),
        *((f"previous-{index}", material) for index, material in enumerate(previous)),
        ("installation", installation),
        ("legacy-jwt", legacy_jwt),
    ]
    for source, material in candidates:
        if material and all(existing != material for _, existing in ordered):
            ordered.append((source, material))
    return ordered


def _active_key_material() -> str:
    configured = (settings.credential_encryption_key or "").strip()
    return configured or _installation_key_material()


def _decode_payload(payload: str) -> tuple[bytes, bytes]:
    try:
        raw = base64.urlsafe_b64decode(payload.encode("ascii"))
    except (binascii.Error, ValueError, UnicodeEncodeError) as exc:
        raise CredentialDecryptionError("Credential payload is malformed") from exc
    if len(raw) <= 28:
        raise CredentialDecryptionError("Credential payload is truncated")
    return raw[:12], raw[12:]


def _decrypt_with_material(payload: str, material: str) -> str:
    nonce, ciphertext = _decode_payload(payload)
    try:
        plaintext = AESGCM(_key(material)).decrypt(nonce, ciphertext, None)
        return plaintext.decode("utf-8")
    except (InvalidTag, UnicodeDecodeError) as exc:
        raise CredentialDecryptionError("Credential key does not match") from exc


def encrypt_secret(value: str) -> str:
    """Encrypt plaintext with the active key and a versioned key identifier."""
    if not value:
        return value
    if value.startswith(CURRENT_PREFIX) and not needs_rotation(value):
        return value
    if value.startswith((CURRENT_PREFIX, PREVIOUS_PREFIX, LEGACY_PREFIX)):
        value = decrypt_secret(value)
    material = _active_key_material()
    nonce = os.urandom(12)
    encrypted = AESGCM(_key(material)).encrypt(nonce, value.encode("utf-8"), None)
    payload = base64.urlsafe_b64encode(nonce + encrypted).decode("ascii")
    return f"{CURRENT_PREFIX}{_key_id(material)}:{payload}"


def decrypt_secret(value: str | None) -> str:
    """Decrypt current credentials and legacy records during key migration."""
    if not value:
        return ""
    if value.startswith(CURRENT_PREFIX):
        remainder = value[len(CURRENT_PREFIX):]
        try:
            stored_key_id, payload = remainder.split(":", 1)
        except ValueError as exc:
            raise CredentialDecryptionError("Credential key identifier is missing") from exc
        for _, material in _keyring():
            if _key_id(material) == stored_key_id:
                return _decrypt_with_material(payload, material)
        raise CredentialDecryptionError("Credential was encrypted with an unavailable key")
    if value.startswith(PREVIOUS_PREFIX):
        payload = value[len(PREVIOUS_PREFIX):]
        for _, material in _keyring():
            try:
                return _decrypt_with_material(payload, material)
            except CredentialDecryptionError:
                continue
        raise CredentialDecryptionError("Legacy v2 credential cannot be decrypted; enter it again")
    if value.startswith(LEGACY_PREFIX):
        jwt_material = (settings.jwt_secret_key or "").strip()
        if not jwt_material:
            raise CredentialDecryptionError(
                "JWT_SECRET_KEY is required once to migrate a v1 credential"
            )
        return _decrypt_with_material(value[len(LEGACY_PREFIX):], jwt_material)
    return value


def needs_rotation(value: str | None) -> bool:
    """Return whether a value should be re-encrypted by the active v3 key."""
    if not value:
        return False
    text = str(value)
    if not text.startswith(CURRENT_PREFIX):
        return True
    stored_key_id = text[len(CURRENT_PREFIX):].split(":", 1)[0]
    return stored_key_id != _key_id(_active_key_material())
