import base64
import io
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call

import httpx
import pytest
from PIL import Image

from app.services.generation.image_generation_service import ImageGenerationService
from app.services.infrastructure.ai_providers import cloudcode_provider_service as cloudcode


@pytest.mark.asyncio
@pytest.mark.parametrize("model", ["gemini-3.1-flash-image", "gemini-3-pro-image"])
@pytest.mark.parametrize("aspect_ratio", ImageGenerationService.ASPECT_RATIOS)
async def test_image_service_passes_dimension_ratio_to_cloudcode(monkeypatch, model, aspect_ratio):
    manager = SimpleNamespace(
        list_accounts=lambda: [object()],
        generate_image=AsyncMock(return_value={"success": True, "images": ["image"], "model": model}),
    )
    monkeypatch.setattr(cloudcode, "get_cloudcode_manager", lambda: manager)
    service = ImageGenerationService()

    result = await service.generate("a diagram", aspect_ratio=aspect_ratio, model=model)

    assert result.success
    manager.generate_image.assert_awaited_once_with(
        prompt="a diagram", num_images=1, aspect_ratio=aspect_ratio, model=model,
    )


@pytest.mark.asyncio
async def test_image_service_normalizes_invalid_ratio_before_cloudcode(monkeypatch):
    manager = SimpleNamespace(
        list_accounts=lambda: [object()],
        generate_image=AsyncMock(return_value={"success": True, "images": ["image"]}),
    )
    monkeypatch.setattr(cloudcode, "get_cloudcode_manager", lambda: manager)

    result = await ImageGenerationService().generate(
        "a diagram", aspect_ratio="invalid", model="gemini-3.1-flash-image",
    )

    assert result.success
    assert manager.generate_image.await_args.kwargs["aspect_ratio"] == "1:1"


@pytest.mark.asyncio
async def test_cloudcode_image_rotation_preserves_ratio_and_model():
    manager = cloudcode.CloudCodeProviderManager.__new__(cloudcode.CloudCodeProviderManager)
    accounts = [SimpleNamespace(is_available=True, has_quota_for_model=lambda _: True) for _ in range(2)]
    manager._accounts_for_request = lambda: accounts
    manager._generate_image_once = AsyncMock(side_effect=[
        {"success": False, "images": [], "error": "HTTP 429 quota exhausted"},
        {"success": True, "images": ["image"]},
    ])

    result = await manager.generate_image("a diagram", 1, "16:9", "gemini-3-pro-image")

    assert result["success"]
    assert manager._generate_image_once.await_args_list == [
        call("a diagram", 1, "16:9", "gemini-3-pro-image"),
        call("a diagram", 1, "16:9", "gemini-3-pro-image"),
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("model", ["gemini-3.1-flash-image", "gemini-3-pro-image"])
@pytest.mark.parametrize("aspect_ratio", ImageGenerationService.ASPECT_RATIOS)
async def test_cloudcode_image_request_contains_gemini_image_config(model, aspect_ratio):
    output = io.BytesIO()
    Image.new("RGB", (16, 16), "white").save(output, format="PNG")
    encoded = base64.b64encode(output.getvalue()).decode("ascii")
    payloads = []

    def handler(request):
        payloads.append(json.loads(request.content))
        return httpx.Response(200, json={"response": {"candidates": [{"content": {"parts": [
            {"inlineData": {"mimeType": "image/png", "data": encoded}},
        ]}}]}})

    client = cloudcode.CloudCodeClient()
    client._http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    account = SimpleNamespace(
        token=SimpleNamespace(project_id="test-project"), update_quota_after_use=Mock(),
    )
    manager = cloudcode.CloudCodeProviderManager.__new__(cloudcode.CloudCodeProviderManager)
    manager._client = client
    manager._accounts_for_request = lambda: [SimpleNamespace(is_available=True, has_quota_for_model=lambda _: True)]
    manager._get_best_account = AsyncMock(return_value=(account, model))
    manager._ensure_fresh_token = AsyncMock(return_value="test-token")
    manager._record_account_request = AsyncMock()
    manager._mark_generation_failure = AsyncMock()

    try:
        result = await manager.generate_image("a diagram", aspect_ratio=aspect_ratio, model=model)
    finally:
        await client.close()

    assert result["success"]
    assert result["images"] == [encoded]
    assert len(payloads) == 1
    assert payloads[0]["model"] == model
    assert payloads[0]["project"] == "test-project"
    assert payloads[0]["requestType"] == "image_gen"
    config = payloads[0]["request"]["generationConfig"]
    assert config["imageConfig"] == {"aspectRatio": aspect_ratio}
    assert config["maxOutputTokens"] == 4096
    assert config["temperature"] == 0.9
    manager._get_best_account.assert_awaited_once_with(model, allow_model_fallback=False)


@pytest.mark.asyncio
async def test_cloudcode_text_request_has_no_image_config():
    payloads = []

    def handler(request):
        payloads.append(json.loads(request.content))
        return httpx.Response(200, json={"response": {"candidates": [{"content": {"parts": [
            {"text": "ok"},
        ]}}]}})

    client = cloudcode.CloudCodeClient()
    client._http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        response = await client.generate_content(
            "test-token", "gemini-3.1-flash-lite", [{"role": "user", "content": "hello"}],
        )
    finally:
        await client.close()

    assert response.success
    assert "imageConfig" not in payloads[0]["request"]["generationConfig"]
