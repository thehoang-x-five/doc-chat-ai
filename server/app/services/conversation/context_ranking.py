"""Bounded context selection. Scores rank context, never certify factual truth."""
from __future__ import annotations

import asyncio
import math
import re
import unicodedata
from dataclasses import dataclass, replace
from datetime import datetime, timezone


def terms(value: str) -> set[str]:
    value = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    value = "".join(char for char in value if not unicodedata.combining(char))
    return {word for word in re.findall(r"\w+", value) if len(word) > 1}


def lexical_relevance(query: str, value: str) -> float:
    wanted = terms(query)
    return len(wanted & terms(value)) / max(1, len(wanted))


@dataclass(frozen=True)
class ContextItem:
    id: str
    kind: str
    content: str
    source_id: str
    source_hash: str
    role: str = "context"
    revision: int = 1
    score: float = 0.0
    importance: float = 0.5
    trust: float = 0.5
    updated_at: datetime | None = None


def ranked(items: list[ContextItem], query: str, semantic: dict[str, float] | None = None) -> list[ContextItem]:
    now = datetime.now(timezone.utc)
    result = []
    for item in items:
        relevance = max(lexical_relevance(query, item.content), (semantic or {}).get(item.id, 0))
        # Recency/importance cannot promote an unrelated old memory by themselves.
        if relevance <= 0.05:
            continue
        date = item.updated_at or now
        age = max(0, (now - date.replace(tzinfo=date.tzinfo or timezone.utc)).total_seconds() / 86400)
        score = 0.7 * relevance + 0.1 / (1 + age / 30) + 0.1 * item.importance + 0.1 * item.trust
        result.append(replace(item, score=round(score, 6)))
    return sorted(result, key=lambda item: (-item.score, item.id))


async def local_semantic_scores(query: str, items: list[ContextItem]) -> tuple[dict[str, float], str]:
    """Use only an already loaded local embedder; never upload memory or download a model."""
    if not items or not query.strip():
        return {}, "not_needed"
    from app.services.core import embedding_service

    service = embedding_service._embedding_service_instance
    if service is None or service.provider != "sentence-transformers" or service._st_model is None:
        return {}, "local_model_unavailable"
    candidates = sorted(items, key=lambda item: -lexical_relevance(query, item.content))[:64]
    try:
        vectors = await asyncio.wait_for(asyncio.to_thread(
            service.embed_batch_simple, [query[:1000], *[item.content[:2000] for item in candidates]]), timeout=1.5)
        if len(vectors) != len(candidates) + 1:
            return {}, "invalid_vectors"
        q = vectors[0]
        norm = math.sqrt(sum(value * value for value in q))
        scores = {}
        for item, vector in zip(candidates, vectors[1:]):
            divisor = norm * math.sqrt(sum(value * value for value in vector))
            value = sum(a * b for a, b in zip(q, vector)) / divisor if divisor else 0
            if len(q) == len(vector) and math.isfinite(value) and value >= 0.4:
                scores[item.id] = value
        return scores, "local_semantic"
    except Exception:
        return {}, "lexical_fallback"


def pack(items: list[ContextItem], budgets: dict[str, int]) -> tuple[ContextItem, ...]:
    """Byte budgets are deliberately conservative and independent for each layer."""
    used: dict[str, int] = {}
    seen: set[str] = set()
    selected = []
    for item in items:
        if item.id in seen:
            continue
        # Never truncate a memory into a statement with a different meaning.
        cost = len(item.content.encode("utf-8")) + 128
        if used.get(item.kind, 0) + cost > budgets.get(item.kind, 0):
            continue
        used[item.kind] = used.get(item.kind, 0) + cost
        seen.add(item.id)
        selected.append(item)
    return tuple(selected)
