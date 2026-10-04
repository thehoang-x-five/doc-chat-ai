"""Parse bounded numeric citation markers emitted by agentic answers."""

from __future__ import annotations

import re


_CITATION_MARKER = re.compile(
    r"\[\s*(?P<body>\d{1,3}(?:\s*(?:[,;]\s*\d{1,3}|-\s*\d{1,3}))*)\s*\]"
)
_MAX_RANGE_SIZE = 100


def _expanded_marker_indices(body: str) -> list[int]:
    indices: list[int] = []
    for part in re.split(r"\s*[,;]\s*", body):
        if "-" not in part:
            indices.append(int(part))
            continue
        start_text, end_text = re.split(r"\s*-\s*", part, maxsplit=1)
        start, end = int(start_text), int(end_text)
        if start <= end and end - start < _MAX_RANGE_SIZE:
            indices.extend(range(start, end + 1))
    return indices


def citation_indices(value: str) -> set[int]:
    """Return indices from single, grouped, and bounded range markers."""
    indices: set[int] = set()
    for marker in _CITATION_MARKER.finditer(value or ""):
        indices.update(_expanded_marker_indices(marker.group("body")))
    return indices


def remap_citation_markers(value: str, mapping: dict[int, int]) -> str:
    """Rewrite valid numeric markers through a canonical citation mapping."""
    def replace(marker: re.Match[str]) -> str:
        remapped: list[int] = []
        for index in _expanded_marker_indices(marker.group("body")):
            canonical = mapping.get(index)
            if canonical is not None and canonical not in remapped:
                remapped.append(canonical)
        return f"[{', '.join(str(index) for index in remapped)}]" if remapped else ""

    return _CITATION_MARKER.sub(replace, value or "")


def strip_citation_markers(value: str) -> str:
    """Remove only supported numeric citation markers from visible prose."""
    return _CITATION_MARKER.sub("", value or "")
