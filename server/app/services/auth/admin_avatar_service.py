"""Validation and object-storage operations for administrator-managed avatars."""
from uuid import UUID
from io import BytesIO
import warnings

from PIL import Image, UnidentifiedImageError

from app.storage.object_store import ObjectStore


class AvatarValidationError(ValueError):
    """Raised when an uploaded avatar does not meet the product contract."""


class AdminAvatarService:
    """Store one validated avatar per user using a deterministic object key."""

    MAX_BYTES = 5 * 1024 * 1024
    MAX_PIXELS = 16_000_000
    ALLOWED_MEDIA_TYPES = {"image/jpeg", "image/png", "image/webp"}

    def __init__(self, object_store: ObjectStore | None = None):
        self.object_store = object_store or ObjectStore()

    @staticmethod
    def object_key(user_id: UUID) -> str:
        return f"avatars/{user_id}/avatar"

    @classmethod
    def detect_media_type(cls, data: bytes) -> str | None:
        if data.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return "image/webp"
        return None

    @classmethod
    def validate(cls, data: bytes, declared_media_type: str | None) -> str:
        if not data:
            raise AvatarValidationError("Avatar file is empty")
        if len(data) > cls.MAX_BYTES:
            raise AvatarValidationError("Avatar must not exceed 5 MB")

        detected_media_type = cls.detect_media_type(data)
        normalized_declared_type = (declared_media_type or "").split(";", 1)[0].strip().lower()
        if detected_media_type not in cls.ALLOWED_MEDIA_TYPES:
            raise AvatarValidationError("Avatar must be a JPEG, PNG, or WebP image")
        if normalized_declared_type and normalized_declared_type != detected_media_type:
            raise AvatarValidationError("Avatar content does not match its declared file type")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(data)) as image:
                    if image.width * image.height > cls.MAX_PIXELS:
                        raise AvatarValidationError("Avatar dimensions are too large")
                    image.verify()
                # Some decoders only discover truncated pixel data during load.
                with Image.open(BytesIO(data)) as image:
                    image.load()
        except AvatarValidationError:
            raise
        except (UnidentifiedImageError, OSError, ValueError, SyntaxError,
                Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
            raise AvatarValidationError("Avatar is not a complete, decodable image") from exc
        return detected_media_type

    def upload(self, user_id: UUID, data: bytes, media_type: str) -> None:
        self.object_store.upload(self.object_key(user_id), data, content_type=media_type)

    def download(self, user_id: UUID) -> bytes:
        return self.object_store.download(self.object_key(user_id))

    def delete(self, user_id: UUID) -> bool:
        return self.object_store.delete(self.object_key(user_id))
