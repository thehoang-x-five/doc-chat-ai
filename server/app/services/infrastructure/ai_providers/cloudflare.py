"""Account-scoped Cloudflare Workers AI text completion and SSE adapter."""

import json
import re

import httpx

from app.services.infrastructure.ai_providers.base_provider import (
    BaseAIProvider, ProviderException, QuotaExceededException, RateLimitException,
)


CLOUDFLARE_MODELS = {
    "@cf/qwen/qwen3-30b-a3b-fp8": "Qwen3 30B A3B (Cloudflare)",
    "@cf/openai/gpt-oss-20b": "GPT-OSS 20B (Cloudflare)",
    "@cf/zai-org/glm-4.7-flash": "GLM-4.7 Flash (Cloudflare)",
    "@cf/meta/llama-3.1-8b-instruct": "Llama 3.1 8B (Cloudflare)",
}
CLOUDFLARE_IMAGE_MODELS = {
    "@cf/black-forest-labs/flux-1-schnell": "FLUX.1 Schnell (Cloudflare)",
    "@cf/black-forest-labs/flux-2-klein-4b": "FLUX.2 Klein 4B (Cloudflare)",
}
CLOUDFLARE_SUPPORTED_MODELS = {**CLOUDFLARE_MODELS, **CLOUDFLARE_IMAGE_MODELS}


def cloudflare_base_url(account_id: str) -> str:
    """Keep account IDs out of arbitrary URLs and reject incomplete configuration."""
    if not re.fullmatch(r"[a-fA-F0-9]{32}", account_id):
        raise ProviderException("Cloudflare Account ID must contain 32 hexadecimal characters")
    return f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1"


class CloudflareProvider(BaseAIProvider):
    def __init__(self, api_key: str, base_url: str, model: str, vision_model=None):
        super().__init__(api_key, base_url, model, None)
        self.api_keys = [key.strip() for key in api_key.split(",") if key.strip()]
        if not self.api_keys:
            raise ProviderException("Cloudflare API token is required")
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))

    @staticmethod
    def _http_error(status: int) -> ProviderException:
        if status == 429:
            return RateLimitException("Cloudflare rate limit or daily allocation exceeded (HTTP 429)")
        if status == 402:
            return QuotaExceededException("Cloudflare billing quota exceeded (HTTP 402)")
        return ProviderException(f"Cloudflare request failed (HTTP {status})")

    def _payload(self, messages, model, temperature, max_tokens, *, stream=False, reasoning_effort=None):
        selected = model or self.model
        if selected not in CLOUDFLARE_MODELS:
            raise ProviderException("Unsupported Cloudflare text model")
        payload = {"model": selected, "messages": messages, "temperature": temperature,
                   "max_tokens": max_tokens if max_tokens is not None else 2048, "stream": stream}
        if selected == "@cf/openai/gpt-oss-20b":
            from app.core.config import settings
            effort = reasoning_effort or settings.CLOUDFLARE_REASONING_EFFORT
            if effort not in {"low", "medium", "high"}:
                raise ProviderException("Cloudflare reasoning effort must be low, medium or high")
            payload["reasoning_effort"] = effort
        elif reasoning_effort is not None:
            raise ProviderException("Reasoning effort is only configurable for GPT-OSS 20B")
        return payload

    @staticmethod
    def _record_usage(data):
        usage = data.get("usage") or {}
        if not isinstance(usage, dict):
            raise ProviderException("Cloudflare returned malformed usage")
        if usage:
            from app.services.infrastructure.ai_providers.manager import record_generation_usage
            record_generation_usage(input_tokens=int(usage.get("prompt_tokens") or 0),
                                    output_tokens=int(usage.get("completion_tokens") or 0))

    async def chat_completion(self, messages, model=None, temperature=0.1, max_tokens=None, reasoning_effort=None):
        payload = self._payload(messages, model, temperature, max_tokens, reasoning_effort=reasoning_effort)
        last_error = ProviderException("Cloudflare has no usable token")
        for key in self.api_keys:
            try:
                response = await self.client.post(f"{self.base_url}/chat/completions", json=payload,
                                                 headers={"Authorization": f"Bearer {key}"})
                if response.status_code != 200:
                    last_error = self._http_error(response.status_code)
                    if response.status_code in (401, 402, 403, 429):
                        continue
                    raise last_error
                data = response.json()
                if not isinstance(data, dict) or data.get("error") or data.get("success") is False:
                    raise ProviderException("Cloudflare returned an API error")
                content = data["choices"][0]["message"]["content"]
                if not isinstance(content, str) or not content.strip():
                    raise ProviderException("Cloudflare returned an empty answer")
                self._record_usage(data)
                return content
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
                raise ProviderException("Cloudflare response or connection error") from exc
        raise last_error

    async def stream_chat_completion(self, messages, model=None, temperature=0.1, max_tokens=None, **kwargs):
        payload = self._payload(messages, model, temperature, max_tokens, stream=True, reasoning_effort=kwargs.get("reasoning_effort"))
        last_error = ProviderException("Cloudflare has no usable token")
        for key in self.api_keys:
            emitted = False
            finished = False
            try:
                async with self.client.stream("POST", f"{self.base_url}/chat/completions", json=payload,
                                              headers={"Authorization": f"Bearer {key}"}) as response:
                    if response.status_code != 200:
                        last_error = self._http_error(response.status_code)
                        if response.status_code in (401, 402, 403, 429):
                            continue
                        raise last_error
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        event = line[5:].strip()
                        if event == "[DONE]":
                            finished = True
                            break
                        data = json.loads(event)
                        if not isinstance(data, dict) or data.get("error") or data.get("success") is False:
                            raise ProviderException("Cloudflare stream returned an API error")
                        self._record_usage(data)
                        choices = data.get("choices", [])
                        if not isinstance(choices, list) or not all(isinstance(choice, dict) for choice in choices):
                            raise ProviderException("Cloudflare returned malformed stream choices")
                        for choice in choices:
                            delta = choice.get("delta") or {}
                            if not isinstance(delta, dict):
                                raise ProviderException("Cloudflare returned malformed stream delta")
                            content = delta.get("content")
                            if content:
                                if not isinstance(content, str):
                                    raise ProviderException("Cloudflare returned malformed stream content")
                                emitted = True
                                yield content
                            if choice.get("finish_reason"):
                                finished = True
                    if not emitted or not finished:
                        raise ProviderException("Cloudflare stream ended before a complete answer")
                    return
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                # Never retry a token or provider after output has been emitted.
                raise ProviderException("Cloudflare stream interrupted or malformed") from exc
        raise last_error

    async def vision_completion(self, prompt, image_data, model=None):
        raise NotImplementedError("Cloudflare integration supports text only")

    async def check_health(self):
        try:
            response = await self.client.get(f"{self.base_url.removesuffix('/v1')}/models/search",
                                             params={"per_page": 1},
                                             headers={"Authorization": f"Bearer {self.api_keys[0]}"})
            data = response.json()
            return response.status_code == 200 and isinstance(data, dict) and data.get("success") is True
        except (httpx.HTTPError, ValueError):
            return False

    def supports_vision(self):
        return False

    def get_name(self):
        return "cloudflare"

    async def close(self):
        await self.client.aclose()
