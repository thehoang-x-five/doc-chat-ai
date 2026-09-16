from uuid import uuid4

import pytest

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
    ("payload", "declared_type", "expected_type"),
    [
        (b"\xff\xd8\xffavatar", "image/jpeg", "image/jpeg"),
        (b"\x89PNG\r\n\x1a\navatar", "image/png", "image/png"),
        (b"RIFF\x04\x00\x00\x00WEBPavatar", "image/webp", "image/webp"),
    ],
)
def test_avatar_validation_accepts_supported_image_signatures(
    payload: bytes,
    declared_type: str,
    expected_type: str,
) -> None:
    assert AdminAvatarService.validate(payload, declared_type) == expected_type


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
