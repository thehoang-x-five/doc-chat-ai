"""Cross-lingual citation alignment for the Standard RAG quality monitor.

This is a semantic support proxy, not an entailment or factuality verdict.
Numerical claims are checked separately so a related passage cannot support
an incompatible number merely through embedding similarity.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np
from markdown_it import MarkdownIt

from app.services.core.embedding_service import get_embedding_service


_VIETNAMESE = re.compile(r"[\u00c0-\u1ef9\u0110\u0111]")
_CITATION = re.compile(r"\[(?:source\s+)?(\d+(?:\s*[,;]\s*\d+)*)\]", re.IGNORECASE)
_NUMBER = re.compile(r"(?<![\w])\d+(?:[.,]\d+)?(?![\w])")
ALIGNMENT_VERSION = "citation-alignment:v2"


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


def _without_verified_table_ordinals(answer: str) -> str:
    """Exclude only a parsed ordinal column with a complete 1..N sequence."""
    lines = answer.splitlines()
    tokens = MarkdownIt("commonmark").enable("table").parse(answer)
    table_start = None
    table_tokens = []
    for token in tokens:
        if token.type == "table_open":
            table_start = token.map[0]
            table_tokens = []
        elif table_start is not None and token.type == "table_close":
            rows = []
            for item in table_tokens:
                if item.type == "tr_open":
                    rows.append([])
                elif item.type == "inline" and rows:
                    rows[-1].append(item)
            if len(rows) >= 3 and rows[0] and rows[0][0].content.strip().casefold() in {
                "buổi", "session", "bước", "step", "stt",
            }:
                first_cells = [row[0] for row in rows[1:] if row]
                ordinals = [cell.content.strip() for cell in first_cells]
                if ordinals == [str(index) for index in range(1, len(first_cells) + 1)]:
                    for cell in first_cells:
                        line = cell.map[0]
                        lines[line] = re.sub(r"^(\s*\|?\s*)\d+(\s*\|)", r"\1\2", lines[line], count=1)
                    previous = table_start - 1
                    while previous >= 0 and not lines[previous].strip():
                        previous -= 1
                    if (previous >= 0 and re.match(r"^\s*#{1,6}\s+", lines[previous])
                        and re.search(r"\b(?:đề xuất|gợi ý|proposed|suggested)\b", lines[previous], re.I)):
                        count = re.search(r"\b(\d+)\s+(?:buổi|sessions?|bước|steps?)\b", lines[previous], re.I)
                        if count and int(count.group(1)) == len(first_cells):
                            start, end = count.span(1)
                            lines[previous] = lines[previous][:start] + lines[previous][end:]
            table_start = None
        elif table_start is not None:
            table_tokens.append(token)
    return "\n".join(lines)


def _statements(answer: str) -> list[tuple[str, list[int]]]:
    statements: list[tuple[str, list[int]]] = []
    answer = _without_verified_table_ordinals(answer)
    listed_steps = [int(value) for value in re.findall(r"^\s*(\d+)[.)]\s+", answer, re.MULTILINE)]
    for part in re.split(r"(?<=[.!?])\s+|\n+", answer):
        cited = [int(index) for match in _CITATION.finditer(part) for index in re.findall(r"\d+", match.group(1))]
        clean = _CITATION.sub(" ", part)
        clean = re.sub(r"^\s*(?:>\s*)*(?:[-*+]\s+|#{1,6}\s+|\d+[.)]\s+)?", "", clean)
        clean = re.sub(r"[*_`|]", " ", clean)
        clean = re.sub(r"^\s*(?:bước|step)\s+\d+\s*[:.)–—-]?\s*", "", clean, flags=re.IGNORECASE)
        clean = re.sub(r"\s+", " ", clean).strip()
        structure_count = re.search(r"\bchecklist\s+(\d+)\s+(?:bước|steps)\b", clean, re.IGNORECASE)
        if clean.endswith(":") and structure_count:
            count = int(structure_count.group(1))
            if len(listed_steps) == count and all(value == index for index, value in enumerate(listed_steps, start=1)):
                # Exclude only the verified list length, never other quantities in the heading.
                start, end = structure_count.span(1)
                clean = clean[:start] + clean[end:]
        if len(clean) < 8 or (not cited and not _NUMBER.search(clean)):
            continue
        statements.append((clean, cited))
    return statements[:24]


def _windows(content: str) -> list[str]:
    text = re.sub(r"\s+", " ", content).strip()[:3600]
    windows = ([text] if text else []) if len(text) <= 700 else [
        text[start : start + 700] for start in range(0, len(text), 550)
    ][:7]
    # OCR/chunked JSON may be a fragment, not a parseable object. Retain its
    # existing field/value blocks as extra semantic windows, without inferring facts.
    fields = [
        block.strip() for block in re.split(r"\n\s*\n", content[:3600])
        if 12 <= len(block.strip()) <= 250
        and re.match(r'^\s*"[^"\n]+"\s*:', block)
    ]
    return list(dict.fromkeys([*windows, *fields]))[:20]


def _semantic_text(text: str) -> str:
    """Align LaTeX presentation with PDF-extracted symbols, without scoring it as proof."""
    symbols = {
        "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
        "theta": "θ", "lambda": "λ", "mu": "μ", "sigma": "σ",
        "sum": "∑", "prod": "∏", "nabla": "∇", "partial": "∂",
        "cdot": "·", "times": "×", "leq": "≤", "geq": "≥", "neq": "≠",
    }
    text = re.sub(r"\\([A-Za-z]+)", lambda match: symbols.get(match.group(1), match.group(0)), text)
    text = re.sub(r"\\(?:left|right|quad|qquad|displaystyle|text|mathrm|mathbf)\b", " ", text)
    text = re.sub(r"[${}_]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _numbers_supported(statement: str, source_text: str) -> bool:
    claim_numbers = set(_NUMBER.findall(statement))
    source_numbers = set(_NUMBER.findall(source_text))
    missing = claim_numbers - source_numbers
    if not missing:
        return True
    # An explicit sum can derive a total absent verbatim from a grouped source.
    # Repeated operands require a source-backed multiplicity, not just one 50.
    if len(missing) == 1:
        target = next(iter(missing))
        group = re.search(r"\b(\d+)\s+(?:classes|groups)\s+of\s+(\d+)\s+\w+\s+each\b", source_text, re.IGNORECASE)
        expression = re.search(r"(?<![\w.])\d+(?:\s*\+\s*\d+)+(?![\w.])", statement)
        if group and expression and target.isdigit():
            operands = [int(value) for value in re.findall(r"\d+", expression.group())]
            if len(operands) == int(group.group(1)) and all(value == int(group.group(2)) for value in operands):
                if sum(operands) == int(target):
                    return True
    if len(missing) != 1 or not re.search(r"\b(?:mỗi|each|per)\b", statement, re.IGNORECASE):
        return False
    known = {int(value) for value in claim_numbers - missing if value.isdigit()}
    target = next(iter(missing))
    if not target.isdigit() or len(known) != 2:
        return False
    left, right = known
    return left * right == int(target)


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
    source_texts: dict[int, str] = {}
    source_indices = [citation.get("display_index", index) for index, citation in enumerate(citations, start=1)]
    index_counts = Counter(index for index in source_indices if type(index) is int and index > 0)
    for source_index, citation in zip(source_indices, citations):
        if type(source_index) is not int or source_index <= 0 or index_counts[source_index] != 1:
            continue
        content = str(citation.get("content") or "")
        source_texts[source_index] = content.casefold()
        for window in _windows(content):
            source_windows.append(window)
            window_source_indices.append(source_index)
    if not source_windows:
        return None

    if embed is None:
        embed = get_embedding_service().embed_batch_simple
    vectors = np.asarray(
        embed([_semantic_text(text) for text, _ in statements] + [_semantic_text(text) for text in source_windows]),
        dtype=np.float32,
    )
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
        allowed = set(cited) if cited else set(source_texts)
        window_indices = [i for i, source_index in enumerate(window_source_indices) if source_index in allowed]
        if not window_indices:
            scores.append(0.0)
            low_similarity_count += 1
            continue
        similarity = float(np.max(source_vectors[window_indices] @ claim_vectors[claim_index]))
        source_text = " ".join(source_texts[index] for index in allowed if index in source_texts)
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
