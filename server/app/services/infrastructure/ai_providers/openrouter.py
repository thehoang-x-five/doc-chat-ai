"""Account-scoped OpenRouter free text route."""

import json

import httpx

from app.services.infrastructure.ai_providers.base_provider import (
    BaseAIProvider, ProviderException, QuotaExceededException, RateLimitException,
)


FREE_MODEL = "openrouter/free"
BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterProvider(BaseAIProvider):
    def __init__(self, api_key: str, base_url: str = BASE_URL, model: str = FREE_MODEL, vision_model=None):
        super().__init__(api_key, BASE_URL, FREE_MODEL)
        self.api_keys = [key.strip() for key in api_key.split(",") if key.strip()]
        if not self.api_keys:
            raise ProviderException("OpenRouter API key is required")
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0))

    @staticmethod
    def _error(status: int) -> ProviderException:
        if status == 429:
            return RateLimitException("OpenRouter free rate limit exceeded (HTTP 429)")
        if status == 402:
            return QuotaExceededException("OpenRouter free quota exhausted (HTTP 402)")
        return ProviderException(f"OpenRouter request failed (HTTP {status})")

    @staticmethod
    def _usage(data: dict) -> None:
        usage = data.get("usage") or {}
        if isinstance(usage, dict) and usage:
            from app.services.infrastructure.ai_providers.manager import record_generation_usage

            record_generation_usage(
                input_tokens=int(usage.get("prompt_tokens") or 0),
                output_tokens=int(usage.get("completion_tokens") or 0),
            )

    @staticmethod
    def _payload(messages, model, temperature, max_tokens, *, stream=False):
        if model not in (None, FREE_MODEL):
            raise ProviderException("Only the OpenRouter free route is supported")
        return {
            "model": FREE_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 2048,
            "stream": stream,
        }

    async def chat_completion(self, messages, model=None, temperature=0.1, max_tokens=None, **kwargs):
        payload = self._payload(messages, model, temperature, max_tokens)
        last_error = ProviderException("OpenRouter has no usable key")
        for key in self.api_keys:
            try:
                response = await self.client.post(
                    f"{BASE_URL}/chat/completions", json=payload,
                    headers={"Authorization": f"Bearer {key}"},
                )
                if response.status_code != 200:
                    last_error = self._error(response.status_code)
                    if response.status_code in (401, 402, 403, 429):
                        continue
                    raise last_error
                data = response.json()
                if not isinstance(data, dict) or data.get("error"):
                    raise ProviderException("OpenRouter returned an API error")
                content = data["choices"][0]["message"]["content"]
                if not isinstance(content, str) or not content.strip():
                    raise ProviderException("OpenRouter returned an empty answer")
                self._usage(data)
                return content
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
                raise ProviderException("OpenRouter response or connection error") from exc
        raise last_error

    async def stream_chat_completion(self, messages, model=None, temperature=0.1, max_tokens=None, **kwargs):
        payload = self._payload(messages, model, temperature, max_tokens, stream=True)
        last_error = ProviderException("OpenRouter has no usable key")
        for key in self.api_keys:
            emitted = False
            finished = False
            try:
                async with self.client.stream(
                    "POST", f"{BASE_URL}/chat/completions", json=payload,
                    headers={"Authorization": f"Bearer {key}"},
                ) as response:
                    if response.status_code != 200:
                        last_error = self._error(response.status_code)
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
                        if not isinstance(data, dict) or data.get("error"):
                            raise ProviderException("OpenRouter stream returned an API error")
                        self._usage(data)
                        for choice in data.get("choices") or []:
                            content = (choice.get("delta") or {}).get("content")
                            if content:
                                if not isinstance(content, str):
                                    raise ProviderException("OpenRouter returned malformed stream content")
                                emitted = True
                                yield content
                            if choice.get("finish_reason"):
                                finished = True
                    if not emitted or not finished:
                        raise ProviderException("OpenRouter stream ended before a complete answer")
                    return
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                raise ProviderException("OpenRouter stream interrupted or malformed") from exc
        raise last_error

    async def vision_completion(self, prompt, image_data, model=None):
        raise NotImplementedError("OpenRouter free route is configured for text output only")

    async def check_health(self):
        try:
            response = await self.client.get(
                f"{BASE_URL}/key", headers={"Authorization": f"Bearer {self.api_keys[0]}"},
            )
            data = response.json()
            return response.status_code == 200 and isinstance(data, dict) and isinstance(data.get("data"), dict)
        except (httpx.HTTPError, ValueError):
            return False

    def supports_vision(self):
        return False

    def get_name(self):
        return "openrouter"

    async def close(self):
        await self.client.aclose()
