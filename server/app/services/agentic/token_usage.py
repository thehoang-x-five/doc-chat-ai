"""Token accounting helpers for bounded agentic provider calls."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any

from app.services.infrastructure.ai_providers.manager import current_generation_usage


@lru_cache(maxsize=1)
def _encoding():
    try:
        from app.services.core.tokenizer_cache import load_encoding

        return load_encoding("cl100k_base")
    except Exception:
        return None


def estimate_tokens(value: Any) -> int:
    """Estimate tokens deterministically when a provider omits usage metadata."""
    if isinstance(value, str):
        text = value
    else:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)
    encoding = _encoding()
    if encoding is not None:
        return max(1, len(encoding.encode(text)))
    return max(1, len(re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)))


def generation_usage(
    *,
    estimated_input_tokens: int,
    output: str,
) -> tuple[int, int, str]:
    """Prefer request-local provider counters, otherwise use tokenizer estimates."""
    usage = current_generation_usage.get()
    current_generation_usage.set(None)
    if usage and usage.get("source") == "provider":
        input_tokens = int(usage.get("input_tokens") or 0)
        output_tokens = int(usage.get("output_tokens") or 0)
        if input_tokens > 0 and output_tokens > 0:
            return input_tokens, output_tokens, "provider"
    return max(1, estimated_input_tokens), estimate_tokens(output), "estimated"


def prepare_generation_usage() -> None:
    """Install a mutable capture slot before spawning a timeout task."""
    current_generation_usage.set({})
