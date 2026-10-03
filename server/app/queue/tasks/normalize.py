"""Canonical, provenance-preserving normalization and quality gates."""
from __future__ import annotations

import hashlib
import logging
import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Tuple

from app.services.documents.document_cleaner import DocumentCleaner

logger = logging.getLogger(__name__)

CANONICAL_SCHEMA_VERSION = "2.0"
_VIETNAMESE_CHARS = set(
    "\u00e0\u00e1\u1ea3\u00e3\u1ea1\u0103\u1eb1\u1eaf\u1eb3\u1eb5\u1eb7"
    "\u00e2\u1ea7\u1ea5\u1ea9\u1eab\u1ead\u00e8\u00e9\u1ebb\u1ebd\u1eb9"
    "\u00ea\u1ec1\u1ebf\u1ec3\u1ec5\u1ec7\u00ec\u00ed\u1ec9\u0129\u1ecb"
    "\u00f2\u00f3\u1ecf\u00f5\u1ecd\u00f4\u1ed3\u1ed1\u1ed5\u1ed7\u1ed9"
    "\u01a1\u1edd\u1edb\u1edf\u1ee1\u1ee3\u00f9\u00fa\u1ee7\u0169\u1ee5"
    "\u01b0\u1eeb\u1ee9\u1eed\u1eef\u1ef1\u1ef3\u00fd\u1ef7\u1ef9\u1ef5\u0111"
)


def _detect_language(text: str) -> str:
    if not text:
        return "unknown"
    sample = text[:5000].casefold()
    vi_count = sum(character in _VIETNAMESE_CHARS for character in sample)
    return "vi" if vi_count > len(sample) * 0.008 else "en"


def _page_idx(value: Any, fallback: int = 0) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return fallback


def _page_idx_from(container: Dict[str, Any], fallback: int = 0) -> int:
    if isinstance(container.get("page_idx"), int):
        return max(0, container["page_idx"])
    for key in ("page", "page_no", "page_number"):
        if container.get(key) is not None:
            return max(0, _page_idx(container[key], fallback + 1) - 1)
    return fallback


def _block_type(value: Any) -> str:
    label = str(value or "text").casefold()
    if "page_number" in label or "page-number" in label:
        return "page_number"
    if "title" in label or "heading" in label or "section_header" in label:
        return "heading"
    if "table" in label:
        return "table"
    if "picture" in label or "figure" in label or "image" in label:
        return "image"
    if "formula" in label or "equation" in label:
        return "equation"
    if "code" in label:
        return "code"
    if "list" in label:
        return "list"
    if "caption" in label:
        return "caption"
    if "transcript" in label:
        return "transcript"
    return "text"


def _block_content(block: Dict[str, Any]) -> str:
    return str(
        block.get("text")
        or block.get("table_body")
        or block.get("image_caption")
        or block.get("ocr_text")
        or ""
    ).strip()


def _normalize_bbox(value: Any) -> Optional[Dict[str, Any]]:
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    if isinstance(value, (list, tuple)) and len(value) >= 4:
        return dict(zip(("x1", "y1", "x2", "y2"), value[:4]))
    for method_name in ("model_dump", "to_dict", "dict"):
        method = getattr(value, method_name, None)
        if callable(method):
            try:
                dumped = method()
                if isinstance(dumped, dict):
                    return dumped
            except Exception:
                continue
    for fields in (("x", "y", "w", "h"), ("l", "t", "r", "b")):
        if all(hasattr(value, field) for field in fields):
            return {field: getattr(value, field) for field in fields}
    return None


def _base_block(
    *,
    block_type: str,
    page_idx: int,
    parser_used: str,
    source_format: Optional[str],
    bbox: Any = None,
) -> Dict[str, Any]:
    block: Dict[str, Any] = {
        "type": block_type,
        "block_type": block_type,
        "page_idx": page_idx,
        "parser": parser_used,
        "source_format": source_format,
    }
    normalized_bbox = _normalize_bbox(bbox)
    if normalized_bbox is not None:
        block["bbox"] = normalized_bbox
    return block


def _split_markdown_sections(
    markdown_text: str,
    *,
    page_idx: int,
    parser_used: str,
    source_format: Optional[str],
) -> List[Dict[str, Any]]:
    """Convert Markdown into ordered heading/text blocks for one known page."""
    text = (markdown_text or "").strip()
    if not text:
        return []
    blocks: List[Dict[str, Any]] = []
    current_lines: List[str] = []
    in_fenced_code = False

    def flush_text() -> None:
        content = "\n".join(current_lines).strip()
        if content:
            block = _base_block(
                block_type="text",
                page_idx=page_idx,
                parser_used=parser_used,
                source_format=source_format,
            )
            block["text"] = content
            blocks.append(block)
        current_lines.clear()

    for line in text.splitlines():
        is_fence = line.lstrip().startswith((chr(96) * 3, "~~~"))
        if is_fence:
            current_lines.append(line)
            in_fenced_code = not in_fenced_code
            continue
        heading = (
            None
            if in_fenced_code
            else re.match(r"^(#{1,6})\s+(.+?)\s*$", line.strip())
        )
        if not heading:
            current_lines.append(line)
            continue
        flush_text()
        block = _base_block(
            block_type="heading",
            page_idx=page_idx,
            parser_used=parser_used,
            source_format=source_format,
        )
        block.update({"text": heading.group(2), "heading_level": len(heading.group(1))})
        blocks.append(block)
    flush_text()
    return blocks


def _remove_represented_content(content: str, represented: Iterable[str]) -> str:
    """Remove layout text already represented in a fallback page block."""
    remaining = content
    for known in sorted(
        (str(value).strip() for value in represented if str(value).strip()),
        key=len,
        reverse=True,
    ):
        if re.sub(r"\s+", " ", remaining).strip().casefold() == re.sub(
            r"\s+", " ", known
        ).strip().casefold():
            return ""
        parts = [re.escape(part) for part in re.split(r"\s+", known) if part]
        if not parts:
            continue
        remaining, _ = re.subn(
            r"\s+".join(parts),
            "",
            remaining,
            count=1,
            flags=re.IGNORECASE,
        )

    # Removing a represented Markdown heading can leave an empty marker line.
    remaining = re.sub(r"(?m)^\s*#{1,6}\s*$\r?\n?", "", remaining)
    return remaining.strip()


def _reconcile_page_blocks(
    page_output: List[Dict[str, Any]],
    page_text: str,
    *,
    page_idx: int,
    parser_used: str,
    source_format: Optional[str],
) -> List[Dict[str, Any]]:
    """Merge missing fallback text into parser blocks without duplicating layout."""
    if not page_text.strip():
        return page_output

    represented = [
        _block_content(block)
        for block in page_output
        if _block_content(block)
    ]
    page_canonical = re.sub(r"\s+", " ", page_text).strip().casefold()
    layout_positions: List[Optional[int]] = []
    cursor = 0
    for block in page_output:
        content = _block_content(block)
        canonical = re.sub(r"\s+", " ", content).strip().casefold()
        position = page_canonical.find(canonical, cursor) if canonical else -1
        if position < 0 and canonical:
            position = page_canonical.find(canonical)
        layout_positions.append(position if position >= 0 else None)
        if position >= 0:
            cursor = position + len(canonical)

    recovery_buckets: Dict[int, List[Dict[str, Any]]] = {}
    fallback_blocks = _split_markdown_sections(
        page_text,
        page_idx=page_idx,
        parser_used=parser_used,
        source_format=source_format,
    )
    for fallback in fallback_blocks:
        original_content = _block_content(fallback)
        recovered_content = _remove_represented_content(original_content, represented)
        if not recovered_content:
            continue
        recovered_canonical = re.sub(
            r"\s+", " ", recovered_content
        ).strip().casefold()
        if any(
            recovered_canonical
            and recovered_canonical in re.sub(r"\s+", " ", known).strip().casefold()
            for known in represented
        ):
            continue

        fallback["text"] = recovered_content
        fallback["recovery"] = "page_text_reconciliation"
        recovered_position = page_canonical.find(recovered_canonical)
        insertion_index = len(page_output)
        if recovered_position >= 0:
            for index, layout_position in enumerate(layout_positions):
                if layout_position is not None and layout_position > recovered_position:
                    insertion_index = index
                    break
        recovery_buckets.setdefault(insertion_index, []).append(fallback)

    reconciled: List[Dict[str, Any]] = []
    for index in range(len(page_output) + 1):
        reconciled.extend(recovery_buckets.get(index, []))
        if index < len(page_output):
            reconciled.append(page_output[index])
    for reading_order, block in enumerate(reconciled):
        block["reading_order"] = reading_order
    return reconciled


def _blocks_from_pages(
    pages: Iterable[Dict[str, Any]],
    *,
    parser_used: str,
    source_format: Optional[str],
    fallback_pages: Optional[Iterable[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    output: List[Dict[str, Any]] = []
    fallback_by_page = {
        _page_idx_from(page, index): page
        for index, page in enumerate(fallback_pages or [])
        if isinstance(page, dict)
    }
    for fallback_idx, page in enumerate(pages):
        if not isinstance(page, dict):
            continue
        page_idx = _page_idx_from(page, fallback_idx)
        page_output: List[Dict[str, Any]] = []
        emitted_content: List[str] = []
        for raw in page.get("blocks") or []:
            if not isinstance(raw, dict):
                continue
            kind = _block_type(raw.get("type") or raw.get("label"))
            content = str(raw.get("text") or raw.get("content") or "").strip()
            image_path = raw.get("img_path") or raw.get("image_path") or raw.get("path")
            image_object_key = raw.get("image_object_key") or raw.get("object_key")
            if kind != "image" and not content:
                continue
            if (
                kind == "image"
                and not str(image_path or "").strip()
                and not str(image_object_key or "").strip()
                and not content
            ):
                continue
            block = _base_block(
                block_type=kind,
                page_idx=page_idx,
                parser_used=parser_used,
                source_format=source_format,
                bbox=raw.get("bbox"),
            )
            if kind == "table":
                block.update({"table_body": content, "table_caption": raw.get("caption", "")})
            elif kind == "image":
                block.update(
                    {
                        "img_path": image_path,
                        "image_object_key": image_object_key,
                        "image_caption": content or raw.get("caption", ""),
                    }
                )
            else:
                block["text"] = content
            if raw.get("confidence") is not None:
                block["confidence"] = raw["confidence"]
            page_output.append(block)
            if content:
                emitted_content.append(content)

        fallback_page = fallback_by_page.get(page_idx, {})
        page_text = str(
            page.get("markdown")
            or page.get("text")
            or fallback_page.get("markdown")
            or fallback_page.get("text")
            or ""
        )
        page_tokens = Counter(re.findall(r"\w+", page_text.casefold()))
        layout_tokens = Counter(
            re.findall(r"\w+", " ".join(emitted_content).casefold())
        )
        covered_tokens = sum(
            min(count, layout_tokens.get(token, 0))
            for token, count in page_tokens.items()
        )
        coverage = covered_tokens / max(1, sum(page_tokens.values()))

        if page_text.strip() and (not emitted_content or coverage < 0.9):
            page_output = _reconcile_page_blocks(
                page_output,
                page_text,
                page_idx=page_idx,
                parser_used=parser_used,
                source_format=source_format,
            )
        else:
            for reading_order, block in enumerate(page_output):
                block["reading_order"] = reading_order

        output.extend(page_output)
    return output


def _append_structured_assets(
    output: List[Dict[str, Any]],
    structured_json: Dict[str, Any],
    *,
    parser_used: str,
    source_format: Optional[str],
) -> None:
    media = structured_json.get("media") or {}
    for frame in media.get("visual_frames") or []:
        if not isinstance(frame, dict) or not frame.get("image_object_key"):
            continue
        timestamp = frame.get("timestamp_seconds")
        block = _base_block(
            block_type="image",
            page_idx=0,
            parser_used=parser_used,
            source_format=source_format,
        )
        block.update(
            {
                "image_object_key": frame.get("image_object_key"),
                "image_caption": frame.get("text") or "",
                "ocr_text": frame.get("text") or "",
                "mime_type": frame.get("mime_type") or "image/jpeg",
                "timestamp_start": timestamp,
                "timestamp_end": timestamp,
                "asset_role": frame.get("asset_role") or "video_keyframe",
            }
        )
        output.append(block)

    for image in structured_json.get("images") or []:
        if not isinstance(image, dict):
            continue
        path = image.get("image_path") or image.get("img_path") or image.get("path")
        object_key = image.get("image_object_key") or image.get("object_key")
        caption = str(image.get("caption") or image.get("image_caption") or "")
        if not path and not object_key and not caption:
            continue
        block = _base_block(
            block_type="image",
            page_idx=_page_idx_from(image),
            parser_used=parser_used,
            source_format=source_format,
            bbox=image.get("bbox"),
        )
        block.update(
            {
                "img_path": path,
                "image_object_key": object_key,
                "image_caption": caption,
                "ocr_text": image.get("ocr_text"),
                "ocr_parser": image.get("ocr_parser"),
                "extraction_status": image.get("extraction_status"),
            }
        )
        output.append(block)

    for table in structured_json.get("tables") or []:
        if not isinstance(table, dict):
            continue
        body = str(table.get("markdown") or table.get("table_body") or table.get("text") or "")
        if not body.strip():
            continue
        block = _base_block(
            block_type="table",
            page_idx=_page_idx_from(table),
            parser_used=parser_used,
            source_format=source_format,
            bbox=table.get("bbox"),
        )
        block.update(
            {
                "table_body": body,
                "table_caption": table.get("caption") or table.get("table_caption") or "",
                "table_footnote": table.get("footnote") or table.get("table_footnote") or "",
                "img_path": table.get("image_path") or table.get("path"),
            }
        )
        output.append(block)

    for equation in structured_json.get("equations") or []:
        if not isinstance(equation, dict):
            continue
        content = str(equation.get("latex") or equation.get("text") or "").strip()
        if not content:
            continue
        block = _base_block(
            block_type="equation",
            page_idx=_page_idx_from(equation),
            parser_used=parser_used,
            source_format=source_format,
            bbox=equation.get("bbox"),
        )
        block.update({"text": content, "text_format": equation.get("format", "latex")})
        output.append(block)


def _add_section_paths(blocks: List[Dict[str, Any]]) -> None:
    section_stack: List[str] = []
    for block in blocks:
        if block.get("type") == "heading":
            title = str(block.get("text") or "").strip()
            level = max(1, min(6, int(block.get("heading_level") or 1)))
            section_stack[level - 1 :] = [title]
            block["section_title"] = title
        block["section_path"] = [part for part in section_stack if part]
        if not block.get("section_title") and section_stack:
            block["section_title"] = section_stack[-1]


def _stable_block_id(block: Dict[str, Any], position: int) -> str:
    signature = "|".join(
        (
            str(block.get("type") or "text"),
            str(block.get("page_idx", 0)),
            str(block.get("timestamp_start") or ""),
            _block_content(block),
            str(position),
        )
    )
    return hashlib.sha256(signature.encode("utf-8")).hexdigest()[:24]


def _render_markdown(blocks: Iterable[Dict[str, Any]]) -> str:
    parts: List[str] = []
    current_page: Optional[int] = None
    for block in blocks:
        page_idx = block.get("page_idx")
        if current_page is not None and isinstance(page_idx, int) and page_idx != current_page:
            parts.append("---")
        if isinstance(page_idx, int):
            current_page = page_idx
        kind = block.get("type")
        content = _block_content(block)
        if not content:
            continue
        if kind == "heading":
            level = max(1, min(6, int(block.get("heading_level") or 2)))
            parts.append(f"{'#' * level} {content}")
        elif kind == "equation":
            parts.append(f"$$\n{content}\n$$")
        elif kind == "code":
            fence = chr(96) * 3
            parts.append(f"{fence}\n{content}\n{fence}")
        else:
            parts.append(content)
    return "\n\n".join(parts).strip()


def normalize_parser_output(
    parser_used: str,
    full_text: str,
    markdown_text: str,
    structured_json: dict,
    page_count: int,
    language: str,
) -> dict:
    """Normalize parser output without discarding page or layout provenance."""
    structured_json = structured_json if isinstance(structured_json, dict) else {}
    source_format = structured_json.get("source_format")
    blocks: List[Dict[str, Any]] = []
    existing = structured_json.get("content_list")

    if isinstance(existing, list) and existing:
        for raw in existing:
            if not isinstance(raw, dict):
                continue
            block = dict(raw)
            block["type"] = _block_type(block.get("type") or block.get("block_type"))
            block["block_type"] = block["type"]
            block["page_idx"] = _page_idx_from(block)
            block.setdefault("parser", parser_used)
            block.setdefault("source_format", source_format)
            if "bbox" in block:
                normalized_bbox = _normalize_bbox(block.get("bbox"))
                if normalized_bbox is None:
                    block.pop("bbox", None)
                else:
                    block["bbox"] = normalized_bbox
            blocks.append(block)
    else:
        layout_pages = structured_json.get("layout_pages") or []
        pages = structured_json.get("pages") or []
        if layout_pages:
            blocks.extend(
                _blocks_from_pages(
                    layout_pages,
                    parser_used=parser_used,
                    source_format=source_format,
                    fallback_pages=pages,
                )
            )
        if not any(_block_content(block) for block in blocks) and pages:
            blocks.extend(
                _blocks_from_pages(
                    pages,
                    parser_used=parser_used,
                    source_format=source_format,
                )
            )

        cleaner = DocumentCleaner()
        is_media = bool(structured_json.get("media")) or parser_used in {
            "whisper",
            "groq-whisper",
            "media",
            "youtube",
        }
        if not blocks and is_media:
            media_blocks = cleaner.media_segments(markdown_text or full_text)
            for block in media_blocks:
                block.update({"parser": parser_used, "source_format": source_format})
            blocks.extend(media_blocks)
        if not blocks:
            blocks.extend(
                _split_markdown_sections(
                    markdown_text or full_text,
                    page_idx=0,
                    parser_used=parser_used,
                    source_format=source_format,
                )
            )

    _append_structured_assets(
        blocks,
        structured_json,
        parser_used=parser_used,
        source_format=source_format,
    )
    for page_ocr in structured_json.get("mixed_page_ocr") or []:
        if not isinstance(page_ocr, dict) or not str(page_ocr.get("text") or "").strip():
            continue
        block = _base_block(
            block_type="text",
            page_idx=_page_idx_from(page_ocr),
            parser_used=f"{parser_used}+paddleocr",
            source_format=source_format,
            bbox=page_ocr.get("bbox"),
        )
        block.update({"text": page_ocr["text"], "recovery": "mixed_pdf_ocr"})
        blocks.append(block)

    def block_sort_key(block: Dict[str, Any]) -> Tuple[int, int, float]:
        reading_order = block.get("reading_order")
        if isinstance(reading_order, (int, float)):
            return (_page_idx(block.get("page_idx")), 0, float(reading_order))
        bbox = block.get("bbox") if isinstance(block.get("bbox"), dict) else {}
        top = bbox.get("y", bbox.get("y1", bbox.get("t", 0)))
        try:
            top_value = float(top)
        except (TypeError, ValueError):
            top_value = 0.0
        return (_page_idx(block.get("page_idx")), 1, top_value)

    blocks.sort(key=block_sort_key)
    _add_section_paths(blocks)
    cleaned_blocks, cleanup_report = DocumentCleaner().clean_blocks(blocks)
    for position, block in enumerate(cleaned_blocks):
        block["block_id"] = _stable_block_id(block, position)
        source_metadata = block.get("source_metadata")
        if not isinstance(source_metadata, dict):
            source_metadata = {}
            block["source_metadata"] = source_metadata
        source_metadata.update(
            {
                "schema_version": CANONICAL_SCHEMA_VERSION,
                "parser": block.get("parser") or parser_used,
                "source_format": block.get("source_format") or source_format,
            }
        )

    clean_full_text = "\n\n".join(
        content for content in (_block_content(block) for block in cleaned_blocks) if content
    )
    clean_markdown = _render_markdown(cleaned_blocks) or clean_full_text
    detected_language = language
    if language == "auto" or not language:
        detected_language = _detect_language(clean_full_text)

    asset_counts = {kind: 0 for kind in ("image", "table", "equation")}
    for block in cleaned_blocks:
        if block.get("type") in asset_counts:
            asset_counts[block["type"]] += 1

    stats = {
        "schema_version": CANONICAL_SCHEMA_VERSION,
        "char_count": len(clean_full_text),
        "word_count": len(clean_full_text.split()),
        "page_count": max(1, int(page_count or 1)),
        "block_count": len(cleaned_blocks),
        "image_count": asset_counts["image"],
        "table_count": asset_counts["table"],
        "equation_count": asset_counts["equation"],
        "mixed_page_ocr_count": len(structured_json.get("mixed_page_ocr") or []),
        "parser_used": parser_used,
        "cleanup": cleanup_report,
    }
    return {
        "schema_version": CANONICAL_SCHEMA_VERSION,
        "content_list": cleaned_blocks,
        "full_text": clean_full_text,
        "markdown_text": clean_markdown,
        "stats": stats,
        "parser_used": parser_used,
        "language": detected_language,
    }


def ensure_standalone_image_asset(
    normalized: Dict[str, Any],
    *,
    original_file_key: str,
    mime_type: str,
    filename: str,
    parser_used: str,
    source_format: Optional[str],
) -> bool:
    """Anchor an uploaded image itself in the canonical multimodal stream."""
    content_list = normalized.setdefault("content_list", [])
    if any(
        isinstance(block, dict)
        and block.get("type") == "image"
        and block.get("image_object_key") == original_file_key
        for block in content_list
    ):
        return False

    block: Dict[str, Any] = {
        "type": "image",
        "block_type": "image",
        "page_idx": 0,
        "parser": parser_used,
        "source_format": source_format,
        "image_object_key": original_file_key,
        "image_caption": filename,
        "ocr_text": str(normalized.get("full_text") or "").strip(),
        "mime_type": mime_type,
        "asset_role": "original_upload",
        "section_path": [],
        "source_metadata": {
            "schema_version": CANONICAL_SCHEMA_VERSION,
            "parser": parser_used,
            "source_format": source_format,
            "asset_role": "original_upload",
        },
    }
    block["block_id"] = _stable_block_id(block, len(content_list))
    content_list.append(block)

    stats = normalized.setdefault("stats", {})
    stats["block_count"] = len(content_list)
    stats["image_count"] = sum(
        1
        for item in content_list
        if isinstance(item, dict) and item.get("type") == "image"
    )
    return True


def quality_check(normalized: dict, min_chars: int = 50) -> Tuple[bool, str]:
    """Apply document, page, and block-level quality gates."""
    stats = normalized.get("stats") or {}
    cleanup = stats.get("cleanup") or {}
    pages = cleanup.get("pages") or []
    char_count = int(stats.get("char_count") or 0)
    page_count = max(1, int(stats.get("page_count") or 1))
    blocks = normalized.get("content_list") or []
    warnings: List[str] = []

    durable_standalone_images = [
        block
        for block in blocks
        if isinstance(block, dict)
        and block.get("type") == "image"
        and block.get("asset_role") == "original_upload"
        and (block.get("source_metadata") or {}).get("asset_role")
        == "original_upload"
        and str(block.get("image_object_key") or "").strip()
        and str(block.get("mime_type") or "").lower().startswith("image/")
    ]

    parser_artifacts = int(cleanup.get("parser_artifact_blocks_removed") or 0)
    if parser_artifacts:
        return False, (
            f"Parser output contained {parser_artifacts} serialized internal model "
            "block(s); extraction must be retried."
        )

    covered_pages = {page.get("page_idx") for page in pages if page.get("text_chars", 0) > 0}
    if page_count >= 3 and len(covered_pages) / page_count < 0.5:
        return False, (
            f"Only {len(covered_pages)}/{page_count} pages contain usable text; "
            "OCR or parser output is incomplete."
        )

    if char_count < min_chars:
        if not durable_standalone_images:
            return False, (
                f"Extracted content is too short ({char_count} chars; minimum {min_chars})."
            )
        warnings.append(
            "standalone image has limited OCR text; native visual retrieval remains available"
        )

    low_quality_pages = [
        page for page in pages if float(page.get("quality_score", 1.0)) < 0.35
    ]
    if low_quality_pages:
        warnings.append(f"{len(low_quality_pages)} page(s) have low OCR/text quality")

    text_blocks = [block for block in blocks if _block_content(block)]
    low_quality_blocks = [
        block
        for block in text_blocks
        if float((block.get("quality") or {}).get("score", 1.0)) < 0.25
    ]
    if text_blocks and len(low_quality_blocks) / len(text_blocks) > 0.7:
        return False, "Most extracted blocks are unreadable or contain OCR encoding noise."
    if low_quality_blocks:
        warnings.append(f"{len(low_quality_blocks)} block(s) have low text quality")

    input_blocks = max(1, int(cleanup.get("input_blocks") or 0))
    removed_blocks = int(cleanup.get("noise_blocks_removed") or 0)
    if removed_blocks / input_blocks > 0.35:
        warnings.append("a high proportion of parser blocks was removed as noise")

    stats["quality_warnings"] = warnings
    stats["quality_status"] = "warning" if warnings else "passed"
    return True, "; ".join(warnings) if warnings else "OK"
