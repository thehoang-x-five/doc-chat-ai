from uuid import uuid4
from io import BytesIO

import pytest
from PIL import Image

from app.services.auth.admin_avatar_service import (
    AdminAvatarService,
    AvatarValidationError,
)


class FakeObjectStore:
    def __init__(self):
        self.objects: dict[str, bytes] = {}

    def upload(self, key: str, data: bytes, content_type: str) -> str:
        self.objects[key] = data
        return key

    def download(self, key: str) -> bytes:
        return self.objects[key]

    def delete(self, key: str) -> bool:
        return self.objects.pop(key, None) is not None


@pytest.mark.parametrize(
    ("image_format", "declared_type", "expected_type"),
    [
        ("JPEG", "image/jpeg", "image/jpeg"),
        ("PNG", "image/png", "image/png"),
        ("WEBP", "image/webp", "image/webp"),
    ],
)
def test_avatar_validation_accepts_supported_image_signatures(
    image_format: str,
    declared_type: str,
    expected_type: str,
) -> None:
    output = BytesIO()
    Image.new("RGB", (16, 16)).save(output, format=image_format)
    assert AdminAvatarService.validate(output.getvalue(), declared_type) == expected_type


@pytest.mark.parametrize("payload", [b"\xff\xd8\xffavatar", b"\x89PNG\r\n\x1a\navatar", b"RIFF\x04\x00\x00\x00WEBPavatar"])
def test_avatar_rejects_signature_without_decodable_pixels(payload):
    with pytest.raises(AvatarValidationError, match="decodable"):
        AdminAvatarService.validate(payload, AdminAvatarService.detect_media_type(payload))


def test_avatar_rejects_excessive_dimensions(monkeypatch):
    output = BytesIO()
    Image.new("RGB", (16, 16)).save(output, format="PNG")
    monkeypatch.setattr(AdminAvatarService, "MAX_PIXELS", 100)
    with pytest.raises(AvatarValidationError, match="dimensions"):
        AdminAvatarService.validate(output.getvalue(), "image/png")


def test_avatar_validation_rejects_spoofed_content_type() -> None:
    with pytest.raises(AvatarValidationError, match="does not match"):
        AdminAvatarService.validate(b"\x89PNG\r\n\x1a\navatar", "image/jpeg")


def test_avatar_validation_rejects_oversized_file() -> None:
    payload = b"\xff\xd8\xff" + b"x" * AdminAvatarService.MAX_BYTES

    with pytest.raises(AvatarValidationError, match="5 MB"):
        AdminAvatarService.validate(payload, "image/jpeg")


def test_avatar_service_uses_one_deterministic_object_per_user() -> None:
    user_id = uuid4()
    payload = b"\xff\xd8\xffavatar"
    store = FakeObjectStore()
    service = AdminAvatarService(store)  # type: ignore[arg-type]

    service.upload(user_id, payload, "image/jpeg")

    assert service.download(user_id) == payload
    assert list(store.objects) == [f"avatars/{user_id}/avatar"]
    assert service.delete(user_id) is True
