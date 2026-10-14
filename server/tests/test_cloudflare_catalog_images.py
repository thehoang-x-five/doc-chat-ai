import base64
import io
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from PIL import Image

from app.api.v1 import models, cloudcode, images
from app.services.generation import cloudflare_image_provider as adapter
from app.services.generation.image_generation_service import ImageGenerationService, ImageGenerationResult
from app.services.infrastructure.ai_providers import cloudcode_provider_service, provider_availability as availability
from app.services.infrastructure.ai_providers.base_provider import ProviderException
from app.services.infrastructure.ai_providers.cloudflare import CLOUDFLARE_SUPPORTED_MODELS, CLOUDFLARE_IMAGE_MODELS, CLOUDFLARE_MODELS, CloudflareProvider
from app.services.infrastructure.ai_providers.manager import _select_cloudflare_model, current_user_id, AIProviderManager


SCHNELL, KLEIN = CLOUDFLARE_IMAGE_MODELS
QWEN = "@cf/qwen/qwen3-30b-a3b-fp8"
GPT = "@cf/openai/gpt-oss-20b"
GLM = "@cf/zai-org/glm-4.7-flash"
REMOVED = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"


def image_base64(size=(8, 8), fmt="PNG"):
    output = io.BytesIO()
    Image.new("RGB", size, "white").save(output, format=fmt)
    return base64.b64encode(output.getvalue()).decode("ascii")


@pytest.mark.asyncio
async def test_cloudflare_catalog_replaces_70b_with_reported_text_and_images(monkeypatch):
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(list_accounts=lambda: []))
    monkeypatch.setattr(cloudcode, "_visible_cloudcode_accounts", AsyncMock(return_value=([], set(), set())))
    monkeypatch.setattr(models, "_provider_model_probe", AsyncMock(side_effect=lambda p, *_args, **_kw: (
        (set(CLOUDFLARE_SUPPORTED_MODELS) | {REMOVED}, "listed") if p == "cloudflare" else (set(), "missing_key")
    )))
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)
    user = SimpleNamespace(id="user")
    catalog = await models.list_all_models(user, None, refresh=False)
    assert {r.id for r in catalog.models} == set(CLOUDFLARE_SUPPORTED_MODELS)
    assert all(r.available and r.catalog_source == "provider_reported" and r.upstream_id == r.id for r in catalog.models)
    assert {r.id for r in catalog.models if r.type == "image"} == set(CLOUDFLARE_IMAGE_MODELS)
    assert REMOVED not in CLOUDFLARE_MODELS
    image_catalog = await images.get_image_models(user, None, refresh=False)
    assert next(r for r in image_catalog.models if r.id == SCHNELL).aspect_ratios == ["1:1"]
    assert "16:9" in next(r for r in image_catalog.models if r.id == KLEIN).aspect_ratios


@pytest.mark.asyncio
@pytest.mark.parametrize(("query", "expected"), [("Xin chao", GLM), ("Prove the theorem step by step and verify every assumption", GPT), ("Write a Python function to parse a JSON file", QWEN)])
async def test_cloudflare_auto_uses_existing_complexity_policy(monkeypatch, query, expected):
    monkeypatch.setattr(availability.settings, "CLOUDFLARE_MODEL", QWEN)
    monkeypatch.setattr(availability, "get_provider_probe", AsyncMock(return_value=availability.ProviderProbe(frozenset(CLOUDFLARE_SUPPORTED_MODELS), "listed", True)))
    assert await _select_cloudflare_model(None, "user", [{"role": "user", "content": query}]) == expected
    assert await _select_cloudflare_model(QWEN, "user", [{"role": "user", "content": query}]) == QWEN
    with pytest.raises(ProviderException):
        await _select_cloudflare_model(SCHNELL, "user")
    manager = AIProviderManager.__new__(AIProviderManager)
    manager.provider_configs = []
    assert manager.get_specific_provider(REMOVED) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("effort", ["low", "medium", "high", "invalid"])
async def test_gpt_reasoning_effort_is_validated_for_both_protocols(effort):
    provider = CloudflareProvider("key", "https://api.cloudflare.com/client/v4/accounts/" + "a" * 32 + "/ai/v1", QWEN)
    try:
        if effort == "invalid":
            with pytest.raises(ProviderException):
                provider._payload([], GPT, 0.1, 345, reasoning_effort=effort)
        else:
            for stream in (False, True):
                payload = provider._payload([], GPT, 0.1, 345, reasoning_effort=effort, stream=stream)
                assert payload["reasoning_effort"] == effort
                assert payload["max_tokens"] == 345
        assert "reasoning_effort" not in provider._payload([], QWEN, 0.1, 345)
        with pytest.raises(ProviderException):
            provider._payload([], REMOVED, 0.1, 345)
    finally:
        await provider.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("model", [SCHNELL, KLEIN])
@pytest.mark.parametrize("first_status", [200, 401, 403, 429])
async def test_flux_generation_uses_exact_account_model_and_protocol(monkeypatch, model, first_status):
    calls = []
    encoded = image_base64(fmt="JPEG")

    def respond(request):
        calls.append(request)
        if len(calls) == 1 and first_status != 200:
            return httpx.Response(first_status)
        return httpx.Response(200, json={"success": True, "result": {"image": encoded}})

    monkeypatch.setattr(adapter, "get_provider_probe", AsyncMock(return_value=availability.ProviderProbe(frozenset({model}), "listed", True)))
    monkeypatch.setattr(adapter, "get_user_provider_credentials", lambda u, _: ("first,second", "b" * 32) if u == "owner" else (None, ""))
    original = httpx.AsyncClient
    monkeypatch.setattr(adapter.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(respond), **kw))
    output = await adapter.generate_cloudflare_image("owner", model, "draw", 1024, 1024)
    assert output == f"data:image/jpeg;base64,{encoded}"
    assert all(f"/accounts/{'b' * 32}/ai/run/{model}" in str(r.url) for r in calls)
    assert calls[-1].headers["Authorization"] == ("Bearer first" if first_status == 200 else "Bearer second")
    if model == SCHNELL:
        assert calls[-1].headers["content-type"].startswith("application/json")
        assert b'"steps":4' in calls[-1].content
    else:
        assert calls[-1].headers["content-type"].startswith("multipart/form-data; boundary=")
        assert b'name="prompt"' in calls[-1].content
        assert b'name="steps"' not in calls[-1].content
    with pytest.raises(ProviderException):
        await adapter.generate_cloudflare_image("other", model, "draw", 1024, 1024)


@pytest.mark.asyncio
async def test_klein_sends_bounded_binary_reference_in_multipart(monkeypatch):
    calls = []
    def respond(request):
        calls.append(request)
        return httpx.Response(200, json={"success": True, "result": {"image": image_base64()}})
    monkeypatch.setattr(adapter, "get_provider_probe", AsyncMock(return_value=availability.ProviderProbe(frozenset({KLEIN}), "listed", True)))
    monkeypatch.setattr(adapter, "get_user_provider_credentials", lambda *_: ("key", "a" * 32))
    original = httpx.AsyncClient
    monkeypatch.setattr(adapter.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(respond), **kw))
    reference = image_base64((1000, 600))
    with Image.open(io.BytesIO(adapter._reference_png(reference))) as resized:
        assert max(resized.size) < 512
    await adapter.generate_cloudflare_image("owner", KLEIN, "edit", 1024, 768, reference)
    assert b'name="input_image_0"; filename="reference.png"' in calls[0].content
    assert b"Content-Type: image/png" in calls[0].content


@pytest.mark.parametrize("encoded", [None, "", "not-base64", base64.b64encode(b"not an image").decode()])
def test_flux_rejects_invalid_output_image(encoded):
    with pytest.raises(ProviderException):
        adapter._image_data_uri(encoded)


@pytest.mark.asyncio
async def test_flux_refuses_unsupported_sources_and_reference_shapes(monkeypatch):
    monkeypatch.setattr(adapter, "get_provider_probe", AsyncMock(return_value=availability.ProviderProbe(status="listed", key_valid=True)))
    for user, model, reference in [(None, KLEIN, None), ("user", QWEN, None), ("user", SCHNELL, image_base64()), ("user", KLEIN, None)]:
        with pytest.raises(ProviderException):
            await adapter.generate_cloudflare_image(user, model, "draw", 1024, 1024, reference)
    with pytest.raises(ProviderException, match="square"):
        await adapter.generate_cloudflare_image("user", SCHNELL, "draw", 1024, 768)


@pytest.mark.asyncio
async def test_flux_manual_selection_is_strict_and_preserves_other_providers(monkeypatch):
    service = ImageGenerationService()
    service._generate_with_cloudcode = AsyncMock()
    service._generate_with_cloudflare = AsyncMock(return_value=ImageGenerationResult(False, [], "draw", SCHNELL, "cloudflare", "HTTP 429"))
    result = await service.generate("draw", model=SCHNELL)
    assert not result.success
    assert service._generate_with_cloudflare.await_count == 1
    service._generate_with_cloudcode.assert_not_awaited()
    service._generate_with_cloudflare.reset_mock()
    await service.generate("edit", model="auto-image", reference_image_data="reference")
    assert service._generate_with_cloudflare.call_args.kwargs["model"] == KLEIN
    assert service._generate_with_cloudflare.call_args.kwargs["reference_image_data"] == "reference"


@pytest.mark.asyncio
async def test_flux_auto_only_calls_reported_models(monkeypatch):
    service = ImageGenerationService()
    service._generate_with_cloudflare = AsyncMock(return_value=ImageGenerationResult(True, ["image"], "draw", KLEIN, "cloudflare"))
    monkeypatch.setattr(cloudcode_provider_service, "get_cloudcode_manager", lambda: SimpleNamespace(_accounts_for_request=lambda: []))
    monkeypatch.setattr(availability, "get_provider_probe", AsyncMock(side_effect=lambda _u, p: availability.ProviderProbe(frozenset({KLEIN}), "listed", True) if p == "cloudflare" else availability.ProviderProbe()))
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)
    token = current_user_id.set("owner")
    try:
        result = await service.generate("draw", model="auto-image")
        assert result.success
        assert service._generate_with_cloudflare.call_args.kwargs["model"] == KLEIN
    finally:
        current_user_id.reset(token)
