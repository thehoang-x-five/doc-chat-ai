"""Small inline raster avatars, without remote fetches or active image content."""
import base64
import binascii
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError


def normalize_avatar(value: str | None) -> str | None:
    if value is None:
        return None
    try:
        header, encoded = value.split(",", 1)
        if header not in {"data:image/png;base64", "data:image/jpeg;base64", "data:image/webp;base64"}:
            raise ValueError("Use a PNG, JPEG or WebP avatar, not a URL or SVG")
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > 73728:
            raise ValueError("Avatar must be at most 72 KiB")
        with Image.open(BytesIO(raw)) as source:
            if source.format not in {"PNG", "JPEG", "WEBP"} or max(source.size) > 512:
                raise ValueError("Avatar must be a raster image of at most 512 pixels per side")
            image = ImageOps.fit(ImageOps.exif_transpose(source).convert("RGBA"), (128, 128))
            result = BytesIO()
            image.save(result, format="PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(result.getvalue()).decode("ascii")
    except (binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid avatar image") from exc
