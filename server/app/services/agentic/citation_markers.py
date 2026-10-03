"""Parse bounded numeric citation markers emitted by agentic answers."""

from __future__ import annotations

import re


_CITATION_MARKER = re.compile(
    r"\[\s*(?P<body>\d{1,3}(?:\s*(?:[,;]\s*\d{1,3}|-\s*\d{1,3}))*)\s*\]"
)
_MAX_RANGE_SIZE = 100


def citation_indices(value: str) -> set[int]:
    """Return indices from single, grouped, and bounded range markers."""
    indices: set[int] = set()
    for marker in _CITATION_MARKER.finditer(value or ""):
        for part in re.split(r"\s*[,;]\s*", marker.group("body")):
            if "-" not in part:
                indices.add(int(part))
                continue
            start_text, end_text = re.split(r"\s*-\s*", part, maxsplit=1)
            start, end = int(start_text), int(end_text)
            if start <= end and end - start < _MAX_RANGE_SIZE:
                indices.update(range(start, end + 1))
    return indices


def strip_citation_markers(value: str) -> str:
    """Remove only supported numeric citation markers from visible prose."""
    return _CITATION_MARKER.sub("", value or "")
