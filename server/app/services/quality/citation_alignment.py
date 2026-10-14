"""Cross-lingual citation alignment for the Standard RAG quality monitor.

This is a semantic support proxy, not an entailment or factuality verdict.
Numerical claims are checked separately so a related passage cannot support
an incompatible number merely through embedding similarity.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np

from app.services.core.embedding_service import get_embedding_service


_VIETNAMESE = re.compile(r"[\u00c0-\u1ef9\u0110\u0111]")
_CITATION = re.compile(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]")
_NUMBER = re.compile(r"(?<![\w])\d+(?:[.,]\d+)?(?![\w])")


@dataclass(frozen=True)
class CitationAlignment:
    score: float
    statement_count: int
    numeric_mismatches: int
    low_similarity_count: int


def needs_crosslingual_alignment(answer: str, citations: Sequence[dict]) -> bool:
    source_text = " ".join(str(item.get("content") or "") for item in citations[:8])
    if not source_text or not _CITATION.search(answer):
        return False
    answer_marks = len(_VIETNAMESE.findall(answer))
    source_marks = len(_VIETNAMESE.findall(source_text))
    return answer_marks >= 3 and source_marks / max(1, len(source_text)) < 0.02


def _statements(answer: str) -> list[tuple[str, list[int]]]:
    statements: list[tuple[str, list[int]]] = []
    for part in re.split(r"(?<=[.!?])\s+|\n+", answer):
        cited = [int(index) for match in _CITATION.finditer(part) for index in re.findall(r"\d+", match.group(1))]
        clean = _CITATION.sub(" ", part)
        clean = re.sub(r"^[\s>*#\-\d.)]+|[*_`|]", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if len(clean) < 8 or (not cited and not _NUMBER.search(clean)):
            continue
        statements.append((clean, cited))
    return statements[:24]


def _windows(content: str) -> list[str]:
    text = re.sub(r"\s+", " ", content).strip()[:3600]
    if len(text) <= 700:
        return [text] if text else []
    return [text[start : start + 700] for start in range(0, len(text), 550)][:7]


def _numbers_supported(statement: str, source_text: str) -> bool:
    claim_numbers = set(_NUMBER.findall(statement))
    missing = {number for number in claim_numbers if number not in source_text}
    if not missing:
        return True
    if len(missing) != 1 or not re.search(r"\b(?:mỗi|each|per)\b", statement, re.IGNORECASE):
        return False
    known = {int(value) for value in claim_numbers - missing if value.isdigit()}
    target = next(iter(missing))
    return target.isdigit() and any(left * right == int(target) for left in known for right in known)


def align_answer_to_citations(
    answer: str,
    citations: Sequence[dict],
    *,
    embed: Callable[[list[str]], list[list[float]]] | None = None,
) -> CitationAlignment | None:
    statements = _statements(answer)
    if not statements or not citations:
        return None

    source_windows: list[str] = []
    window_source_indices: list[int] = []
    source_texts: list[str] = []
    for source_index, citation in enumerate(citations, start=1):
        content = str(citation.get("content") or "")
        source_texts.append(content.casefold())
        for window in _windows(content):
            source_windows.append(window)
            window_source_indices.append(source_index)
    if not source_windows:
        return None

    if embed is None:
        embed = get_embedding_service().embed_batch_simple
    vectors = np.asarray(embed([text for text, _ in statements] + source_windows), dtype=np.float32)
    if vectors.shape[0] != len(statements) + len(source_windows):
        raise ValueError("Embedding batch did not preserve input cardinality")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors / np.maximum(norms, 1e-8)
    claim_vectors = vectors[: len(statements)]
    source_vectors = vectors[len(statements) :]

    scores: list[float] = []
    numeric_mismatches = 0
    low_similarity_count = 0
    for claim_index, (statement, cited) in enumerate(statements):
        allowed = set(cited) if cited else set(range(1, len(citations) + 1))
        window_indices = [i for i, source_index in enumerate(window_source_indices) if source_index in allowed]
        if not window_indices:
            scores.append(0.0)
            low_similarity_count += 1
            continue
        similarity = float(np.max(source_vectors[window_indices] @ claim_vectors[claim_index]))
        source_text = " ".join(source_texts[index - 1] for index in allowed if 1 <= index <= len(source_texts))
        claim_numbers = set(_NUMBER.findall(statement))
        if not _numbers_supported(statement, source_text):
            scores.append(0.0)
            numeric_mismatches += 1
            continue
        if "|" in answer and claim_numbers and len(statement.split()) <= 9:
            entity_tokens = re.findall(r"[a-z][a-z0-9_-]{3,}", statement.casefold())
            if entity_tokens and any(token in source_text for token in entity_tokens):
                similarity = max(similarity, 0.6)
        scores.append(max(0.0, min(1.0, similarity)))
        if similarity < 0.42:
            low_similarity_count += 1

    return CitationAlignment(
        score=sum(scores) / len(scores),
        statement_count=len(scores),
        numeric_mismatches=numeric_mismatches,
        low_similarity_count=low_similarity_count,
    )
