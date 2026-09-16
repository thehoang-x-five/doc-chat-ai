"""Validation and cleanup for internal RAG model responses."""

from __future__ import annotations

import logging
from typing import Any


logger = logging.getLogger(__name__)

PROVIDER_CONTROL_ERROR_MARKERS = (
    "is no longer available",
    "model is no longer available",
    "please switch to",
    "selected model is unavailable",
    "model has been deprecated",
    "model was deprecated",
)


def is_provider_control_error(value: Any) -> bool:
    """Return whether a provider control/error message leaked into content."""
    if isinstance(value, dict):
        value = value.get("return") or value.get("error") or ""
    if not isinstance(value, str):
        return False
    normalized = " ".join(value.casefold().split())
    return any(marker in normalized for marker in PROVIDER_CONTROL_ERROR_MARKERS)


def validate_internal_llm_answer(answer: Any) -> str:
    """Reject empty or provider-generated control messages."""
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Internal RAG model returned an empty response")
    if is_provider_control_error(answer):
        raise RuntimeError(f"Internal RAG model is unavailable: {answer[:300]}")
    return answer


async def purge_invalid_lightrag_cache(lightrag: Any) -> int:
    """Remove known provider control messages from LightRAG's response cache."""
    cache = getattr(lightrag, "llm_response_cache", None)
    data = getattr(cache, "_data", None)
    if cache is None or data is None:
        return 0

    invalid_keys = [
        key for key, value in dict(data).items() if is_provider_control_error(value)
    ]
    if not invalid_keys:
        return 0

    await cache.delete(invalid_keys)
    await cache.index_done_callback()
    logger.warning(
        "Purged %d invalid provider control responses from LightRAG cache",
        len(invalid_keys),
    )
    return len(invalid_keys)
