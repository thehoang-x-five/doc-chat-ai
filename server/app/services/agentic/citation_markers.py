"""Parse bounded numeric citation markers emitted by agentic answers."""

from __future__ import annotations

import re

from markdown_it import MarkdownIt
from markdown_it.rules_inline.autolink import autolink
from markdown_it.rules_inline.backticks import backtick
from markdown_it.rules_inline.escape import escape
from markdown_it.rules_inline.html_inline import html_inline
from markdown_it.rules_inline.image import image
from markdown_it.rules_inline.link import link


_CITATION_MARKER = re.compile(
    r"\[\s*(?P<body>\d{1,3}(?:\s*(?:[,;]\s*\d{1,3}|-\s*\d{1,3}))*)\s*\]"
)
_MAX_RANGE_SIZE = 100


def _protect_inline(rule):
    def capture(state, silent):
        start = state.pos
        matched = rule(state, silent)
        if matched and not silent:
            state.env.setdefault("citation_protected", []).append((start, state.pos))
        return matched
    return capture


_MARKDOWN = MarkdownIt("commonmark")
for _name, _rule in {"backticks": backtick, "escape": escape, "link": link,
                      "image": image, "autolink": autolink, "html_inline": html_inline}.items():
    _MARKDOWN.inline.ruler.at(_name, _protect_inline(_rule))


def _prose_markers(value: str):
    """Use CommonMark spans, retaining original offsets for lossless rewriting."""
    environment: dict = {}
    blocks = []
    _MARKDOWN.block.parse(value.replace("\r\n", "\n").replace("\r", "\n"), _MARKDOWN, environment, blocks)
    offsets = [0]
    for line in value.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    protected = [(offsets[token.map[0]], offsets[token.map[1]]) for token in blocks
                 if token.type in {"fence", "code_block", "html_block"} and token.map]
    inline_source = list(value)
    for start, end in protected:
        inline_source[start:end] = [char if char in "\r\n" else " " for char in value[start:end]]
    _MARKDOWN.inline.parse("".join(inline_source), _MARKDOWN, environment, [])
    protected.extend(environment.get("citation_protected", []))
    protected.sort()
    position = 0
    for marker in _CITATION_MARKER.finditer(value):
        while position < len(protected) and protected[position][1] <= marker.start():
            position += 1
        if position < len(protected) and protected[position][0] < marker.end():
            continue
        yield marker


def _rewrite(value: str, replace) -> str:
    parts, offset = [], 0
    for marker in _prose_markers(value):
        parts.extend((value[offset:marker.start()], replace(marker)))
        offset = marker.end()
    parts.append(value[offset:])
    return "".join(parts)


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
    for marker in _prose_markers(value or ""):
        indices.update(_expanded_marker_indices(marker.group("body")))
    return indices


def leading_citation_end(value: str) -> int:
    """End of consecutive prose citations before any substantive text."""
    end = 0
    for marker in _prose_markers(value or ""):
        if value[end:marker.start()].strip():
            break
        end = marker.end()
    return end


def remap_citation_markers(value: str, mapping: dict[int, int]) -> str:
    """Rewrite valid numeric markers through a canonical citation mapping."""
    def replace(marker: re.Match[str]) -> str:
        remapped: list[int] = []
        for index in _expanded_marker_indices(marker.group("body")):
            canonical = mapping.get(index)
            if canonical is not None and canonical not in remapped:
                remapped.append(canonical)
        return f"[{', '.join(str(index) for index in remapped)}]" if remapped else ""

    return _rewrite(value or "", replace)


def strip_citation_markers(value: str) -> str:
    """Remove only supported numeric citation markers from visible prose."""
    return _rewrite(value or "", lambda _marker: "")
