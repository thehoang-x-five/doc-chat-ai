"""Workers AI FLUX JSON/multipart image adapter with user-scoped credentials."""

import base64
import binascii
import io

import httpx
from PIL import Image, ImageOps

from app.services.auth.user_api_key_store import get_user_provider_credentials, split_configured_keys
from app.services.infrastructure.ai_providers.cloudflare import (
    CLOUDFLARE_IMAGE_MODELS, CloudflareProvider, cloudflare_base_url,
)
from app.services.infrastructure.ai_providers.base_provider import ProviderException
from app.services.infrastructure.ai_providers.provider_availability import get_provider_probe


def _reference_png(encoded: str) -> bytes:
    if len(encoded) > 10_000_000:
        raise ProviderException("Cloudflare reference image is too large")
    try:
        raw = base64.b64decode(encoded.split(",", 1)[1] if encoded.startswith("data:") else encoded, validate=True)
        with Image.open(io.BytesIO(raw)) as image:
            if image.width * image.height > 16_000_000:
                raise ProviderException("Cloudflare reference image has too many pixels")
            prepared = ImageOps.exif_transpose(image).convert("RGB")
            prepared.thumbnail((511, 511))
            output = io.BytesIO()
            prepared.save(output, format="PNG")
            return output.getvalue()
    except (ValueError, IndexError, OSError, Image.DecompressionBombError) as exc:
        raise ProviderException("Invalid Cloudflare reference image") from exc


def _image_data_uri(encoded: str) -> str:
    if not isinstance(encoded, str) or not encoded or len(encoded) > 40_000_000:
        raise ProviderException("Cloudflare returned an invalid image payload")
    try:
        raw = base64.b64decode(encoded, validate=True)
        with Image.open(io.BytesIO(raw)) as image:
            mime = Image.MIME.get(image.format)
            if mime not in {"image/png", "image/jpeg", "image/webp"}:
                raise ProviderException("Cloudflare returned an unsupported image format")
            image.verify()
        return f"data:{mime};base64,{encoded}"
    except (ValueError, binascii.Error, OSError, Image.DecompressionBombError) as exc:
        raise ProviderException("Cloudflare returned an invalid image payload") from exc


async def generate_cloudflare_image(user_id: str, model: str, prompt: str, width: int, height: int,
                                    reference_image: str | None = None) -> str:
    if model not in CLOUDFLARE_IMAGE_MODELS:
        raise ProviderException("Unsupported Cloudflare image model")
    if not user_id:
        raise ProviderException("Cloudflare images require a user-owned account/token")
    if reference_image and "klein" not in model:
        raise ProviderException("FLUX.1 Schnell does not accept reference images; select FLUX.2 Klein")
    if "schnell" in model and ((width, height) != (1024, 1024) or len(prompt) > 2048):
        raise ProviderException("FLUX.1 Schnell requires square output and a prompt of at most 2048 characters; use FLUX.2 Klein otherwise")
    probe = await get_provider_probe(user_id, "cloudflare")
    if probe.status != "listed" or model not in probe.model_ids:
        raise ProviderException("Cloudflare image model is not reported by the connected account")
    keys, account_id = get_user_provider_credentials(user_id, "cloudflare")
    if not keys:
        raise ProviderException("Cloudflare API token is not configured or authenticated")
    url = f"{cloudflare_base_url(account_id).removesuffix('/v1')}/run/{model}"
    reference = _reference_png(reference_image) if reference_image else None
    last_error = ProviderException("Cloudflare has no usable image token")
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0)) as client:
        for key in split_configured_keys(keys):
            try:
                if "klein" in model:
                    files = {"prompt": (None, prompt), "width": (None, str(width)), "height": (None, str(height))}
                    if reference:
                        files["input_image_0"] = ("reference.png", reference, "image/png")
                    response = await client.post(url, headers={"Authorization": f"Bearer {key}"}, files=files)
                else:
                    response = await client.post(url, headers={"Authorization": f"Bearer {key}"},
                                                 json={"prompt": prompt, "steps": 4})
                if response.status_code != 200:
                    last_error = CloudflareProvider._http_error(response.status_code)
                    if response.status_code in (401, 402, 403, 429):
                        continue
                    raise last_error
                data = response.json()
                if not isinstance(data, dict) or data.get("success") is not True or not isinstance(data.get("result"), dict):
                    raise ProviderException("Cloudflare image request failed")
                return _image_data_uri(data["result"].get("image"))
            except (httpx.HTTPError, ValueError) as exc:
                raise ProviderException("Cloudflare image response or connection error") from exc
    raise last_error
