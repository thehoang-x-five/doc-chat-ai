"""Shared, provenance-preserving document cleanup for RAG ingestion."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Optional, Tuple


_CONTROL_OR_ZERO_WIDTH = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060\ufeff]"
)
_MOJIBAKE_MARKERS = ("\u00c3", "\u00c2", "\ufffd")
_STRUCTURAL_LINE = re.compile(
    r"^(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|>|```|\|.*\||(?:[A-Z][A-Z\s\d_-]{2,}:?)$)"
)
_PAGE_NUMBER = re.compile(
    r"^(?:page\s*)?\d+(?:\s*(?:/|of)\s*\d+)?$",
    re.IGNORECASE,
)
_TIMESTAMP = re.compile(
    r"^\*{0,2}\[(?P<time>\d{1,2}:\d{2}(?::\d{2})?)\]\*{0,2}\s*(?P<text>.*)$"
)
_DOCLING_MODEL_DUMP = re.compile(
    r"(?:RefItem\(cref=['\"]#/|^\(['\"](?:self_ref|parent|children|content_layer|meta)['\"],)",
    re.MULTILINE,
)
_SCANNER_WATERMARK = re.compile(
    r"^(?:scanned\s+with\s+)?(?:cam\s*scanner|camscanner|beam\s*scanner|beamscenner)$",
    re.IGNORECASE,
)


def parse_timestamp_seconds(value: str) -> Optional[float]:
    """Convert HH:MM:SS or MM:SS into seconds."""
    if not isinstance(value, str) or not re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2})?", value):
        return None
    try:
        parts = [float(part) for part in value.split(":")]
    except (TypeError, ValueError):
        return None
    if parts[-1] >= 60 or (len(parts) == 3 and parts[-2] >= 60):
        return None
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return None


class DocumentCleaner:
    """Clean text blocks while preserving page, layout, and media provenance."""

    def clean_blocks(
        self,
        blocks: Iterable[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        source_blocks = [dict(block) for block in blocks if isinstance(block, dict)]
        repeated_margins = self._find_repeated_margins(source_blocks)
        cleaned_blocks: List[Dict[str, Any]] = []
        seen_content: Dict[Tuple[str, str], int] = {}
        report: Dict[str, Any] = {
            "input_blocks": len(source_blocks),
            "output_blocks": 0,
            "duplicate_blocks_removed": 0,
            "noise_blocks_removed": 0,
            "parser_artifact_blocks_removed": 0,
            "margin_lines_removed": 0,
            "page_numbers_removed": 0,
            "mojibake_repairs": 0,
            "dehyphenations": 0,
            "line_joins": 0,
            "scanner_watermarks_removed": 0,
        }

        for block in source_blocks:
            block_type = str(block.get("type") or block.get("block_type") or "text").lower()
            text_key = self._text_key_for_type(block_type)
            raw_text = str(block.get(text_key) or "")
            if self.is_parser_artifact(raw_text):
                report["parser_artifact_blocks_removed"] = (
                    report.get("parser_artifact_blocks_removed", 0) + 1
                )
                continue
            if block_type == "image" and not raw_text:
                if not str(
                    block.get("img_path")
                    or block.get("image_object_key")
                    or ""
                ).strip():
                    report["noise_blocks_removed"] += 1
                    continue
                image_signature = (
                    "image",
                    self._canonical_text(
                        "|".join(
                            (
                                str(block.get("img_path") or ""),
                                str(block.get("image_object_key") or ""),
                                str(block.get("page_idx") or 0),
                                str(block.get("bbox") or ""),
                            )
                        )
                    ),
                )
                if image_signature in seen_content:
                    self._merge_provenance(
                        cleaned_blocks[seen_content[image_signature]],
                        block,
                    )
                    report["duplicate_blocks_removed"] += 1
                    continue
                block["provenance"] = self._combined_provenance(block)
                seen_content[image_signature] = len(cleaned_blocks)
                cleaned_blocks.append(block)
                continue
            if not raw_text.strip():
                continue

            cleaned, text_report = self.clean_text(
                raw_text,
                repeated_margins=repeated_margins,
                preserve_table=block_type == "table",
                preserve_code=block_type == "code",
                remove_page_numbers=block_type in {
                    "header",
                    "footer",
                    "page_number",
                },
            )
            for key, value in text_report.items():
                report[key] = report.get(key, 0) + value
            if not cleaned or self.is_noise(cleaned, block_type=block_type):
                report["noise_blocks_removed"] += 1
                continue

            dedup_key = (block_type, self._canonical_text(cleaned))
            if dedup_key in seen_content:
                self._merge_provenance(
                    cleaned_blocks[seen_content[dedup_key]],
                    block,
                )
                report["duplicate_blocks_removed"] += 1
                continue
            seen_content[dedup_key] = len(cleaned_blocks)

            block[text_key] = cleaned
            block["type"] = block_type
            block["block_type"] = block_type
            block["quality"] = self.measure_quality(cleaned, block_type=block_type)
            block["provenance"] = self._combined_provenance(block)
            cleaned_blocks.append(block)

        report["output_blocks"] = len(cleaned_blocks)
        report["pages"] = self._page_quality(cleaned_blocks)
        return cleaned_blocks, report

    def clean_text(
        self,
        text: str,
        *,
        repeated_margins: Optional[set[str]] = None,
        preserve_table: bool = False,
        preserve_code: bool = False,
        remove_page_numbers: bool = False,
    ) -> Tuple[str, Dict[str, int]]:
        report = {
            "margin_lines_removed": 0,
            "page_numbers_removed": 0,
            "mojibake_repairs": 0,
            "dehyphenations": 0,
            "line_joins": 0,
            "scanner_watermarks_removed": 0,
        }
        value = unicodedata.normalize("NFC", text or "")
        value = value.replace("\r\n", "\n").replace("\r", "\n")
        value = _CONTROL_OR_ZERO_WIDTH.sub("", value)
        if preserve_code:
            return value.strip("\n"), report

        repaired = self._repair_mojibake(value)
        if repaired != value:
            report["mojibake_repairs"] += 1
            value = repaired

        filtered_lines: List[str] = []
        in_fenced_code = False
        for raw_line in value.splitlines():
            is_fence = raw_line.lstrip().startswith((chr(96) * 3, "~~~"))
            if in_fenced_code:
                filtered_lines.append(raw_line.rstrip())
                if is_fence:
                    in_fenced_code = False
                continue
            if is_fence:
                filtered_lines.append(raw_line.rstrip())
                in_fenced_code = True
                continue

            line = re.sub(r"[ \t]+", " ", raw_line).strip()
            if _SCANNER_WATERMARK.fullmatch(line):
                report["scanner_watermarks_removed"] += 1
                continue
            canonical = self._canonical_margin(line)
            is_repeated_margin = bool(
                line and repeated_margins and canonical in repeated_margins
            )
            if (
                line
                and _PAGE_NUMBER.fullmatch(line)
                and (remove_page_numbers or is_repeated_margin)
            ):
                report["page_numbers_removed"] += 1
                continue
            if is_repeated_margin:
                report["margin_lines_removed"] += 1
                continue
            filtered_lines.append(line)

        if preserve_table:
            return re.sub(r"\n{3,}", "\n\n", "\n".join(filtered_lines)).strip(), report

        paragraphs: List[str] = []
        current: List[str] = []
        code_lines: Optional[List[str]] = None

        def flush() -> None:
            if current:
                paragraphs.append("\n".join(current).strip())
                current.clear()

        for line in filtered_lines:
            if line.lstrip().startswith((chr(96) * 3, "~~~")):
                flush()
                if code_lines is None:
                    code_lines = [line]
                else:
                    code_lines.append(line)
                    paragraphs.append("\n".join(code_lines))
                    code_lines = None
                continue
            if code_lines is not None:
                code_lines.append(line)
                continue
            if not line or _STRUCTURAL_LINE.match(line):
                flush()
                if line:
                    paragraphs.append(line)
                continue
            if not current:
                current.append(line)
                continue

            previous = current[-1]
            if self._should_dehyphenate(previous, line):
                current[-1] = previous[:-1] + line
                report["dehyphenations"] += 1
            elif self._should_join_wrapped_line(previous, line):
                current[-1] = f"{previous} {line}"
                report["line_joins"] += 1
            else:
                flush()
                current.append(line)
        flush()
        if code_lines:
            paragraphs.append("\n".join(code_lines))

        return re.sub(r"\n{3,}", "\n\n", "\n\n".join(paragraphs)).strip(), report

    def measure_quality(self, text: str, *, block_type: str = "text") -> Dict[str, float]:
        if not text:
            return {"score": 0.0, "alnum_ratio": 0.0, "replacement_ratio": 0.0}
        length = len(text)
        alnum_ratio = sum(char.isalnum() for char in text) / length
        replacement_ratio = text.count("\ufffd") / length
        mojibake_ratio = sum(text.count(marker) for marker in _MOJIBAKE_MARKERS) / length
        score = 1.0 - min(1.0, replacement_ratio * 12 + mojibake_ratio * 6)
        if block_type not in {"table", "equation", "code"} and alnum_ratio < 0.35:
            score *= max(0.0, alnum_ratio / 0.35)
        return {
            "score": round(max(0.0, min(1.0, score)), 4),
            "alnum_ratio": round(alnum_ratio, 4),
            "replacement_ratio": round(replacement_ratio, 4),
            "mojibake_ratio": round(mojibake_ratio, 4),
        }

    def is_noise(self, text: str, *, block_type: str = "text") -> bool:
        if block_type in {"table", "equation", "code"}:
            return False
        stripped = text.strip()
        if len(stripped) <= 2 and not stripped.isalnum():
            return True
        quality = self.measure_quality(stripped, block_type=block_type)
        if len(stripped) >= 12 and quality["score"] < 0.2:
            return True
        repeated = re.fullmatch(r"(.{1,4})\1{4,}", stripped)
        return repeated is not None

    @staticmethod
    def is_parser_artifact(text: str) -> bool:
        """Detect serialized parser models that must never become RAG text."""
        return bool(_DOCLING_MODEL_DUMP.search(text or ""))

    def media_segments(self, text: str) -> List[Dict[str, Any]]:
        """Build timestamped blocks from an ASR transcript."""
        segments: List[Dict[str, Any]] = []
        for line in (text or "").splitlines():
            match = _TIMESTAMP.match(line.strip())
            if not match or not match.group("text").strip():
                continue
            start = parse_timestamp_seconds(match.group("time"))
            if start is None or (segments and start < segments[-1]["timestamp_start"]):
                raise ValueError("Transcript timestamps must be valid and nondecreasing")
            segments.append({
                "type": "transcript",
                "block_type": "transcript",
                "text": match.group("text").strip(),
                "page_idx": 0,
                "timestamp_start": start,
            })
        for index, segment in enumerate(segments[:-1]):
            segment["timestamp_end"] = segments[index + 1].get("timestamp_start")
        return segments

    @staticmethod
    def _text_key_for_type(block_type: str) -> str:
        if block_type == "table":
            return "table_body"
        if block_type == "image":
            return "image_caption"
        return "text"

    @staticmethod
    def _canonical_text(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip().casefold()

    @staticmethod
    def _canonical_margin(text: str) -> str:
        value = re.sub(r"\d+", "<n>", text.casefold())
        return re.sub(r"\s+", " ", value).strip(" -|_")

    @staticmethod
    def _provenance_entry(block: Dict[str, Any]) -> Dict[str, Any]:
        return {
            key: block.get(key)
            for key in (
                "page_idx",
                "bbox",
                "timestamp_start",
                "timestamp_end",
                "parser",
                "source_format",
                "section_path",
                "section_title",
                "block_id",
            )
            if block.get(key) is not None
        }

    def _combined_provenance(self, block: Dict[str, Any]) -> List[Dict[str, Any]]:
        provenance = [
            dict(item)
            for item in (block.get("provenance") or [])
            if isinstance(item, dict)
        ]
        current = self._provenance_entry(block)
        if current and current not in provenance:
            provenance.append(current)
        return provenance

    def _merge_provenance(
        self,
        target: Dict[str, Any],
        duplicate: Dict[str, Any],
    ) -> None:
        merged = self._combined_provenance(target)
        for item in self._combined_provenance(duplicate):
            if item not in merged:
                merged.append(item)
        target["provenance"] = merged

    def _find_repeated_margins(self, blocks: List[Dict[str, Any]]) -> set[str]:
        pages: Dict[int, List[str]] = defaultdict(list)
        for block in blocks:
            page_idx = block.get("page_idx")
            if not isinstance(page_idx, int):
                continue
            block_type = str(block.get("type") or "text").lower()
            if block_type not in {"text", "heading", "header", "footer"}:
                continue
            text = str(block.get("text") or "")
            pages[page_idx].extend(line.strip() for line in text.splitlines() if line.strip())
        if len(pages) < 3:
            return set()

        candidates: Counter[str] = Counter()
        for lines in pages.values():
            if len(lines) < 3:
                continue
            # Only the outermost lines are safe automatic header/footer
            # candidates. Using two lines can erase repeated list rows or body
            # sentences near a page boundary.
            margin_lines = lines[:1] + lines[-1:]
            candidates.update(set(self._canonical_margin(line) for line in margin_lines if line))
        threshold = max(3, int(len(pages) * 0.6 + 0.5))
        return {line for line, count in candidates.items() if line and count >= threshold}

    @staticmethod
    def _repair_mojibake(text: str) -> str:
        marker_count = sum(text.count(marker) for marker in _MOJIBAKE_MARKERS)
        if marker_count == 0:
            return text
        for encoding in ("latin1", "cp1252"):
            try:
                candidate = text.encode(encoding).decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
            candidate_count = sum(candidate.count(marker) for marker in _MOJIBAKE_MARKERS)
            if candidate_count < marker_count:
                return unicodedata.normalize("NFC", candidate)
        return text

    @staticmethod
    def _should_dehyphenate(previous: str, current: str) -> bool:
        return bool(
            re.search(r"[^\W\d_]{2,}-$", previous, flags=re.UNICODE)
            and re.match(r"^[^\W\d_A-Z]", current, flags=re.UNICODE)
            and not previous.endswith("--")
        )

    @staticmethod
    def _should_join_wrapped_line(previous: str, current: str) -> bool:
        if len(previous) < 35 or _STRUCTURAL_LINE.match(current):
            return False
        if re.search(r"[.!?;:]$", previous):
            return False
        return bool(
            current.startswith("(")
            or re.match(r"^[^\W\d_A-Z]", current, flags=re.UNICODE)
        )

    def _page_quality(self, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        pages: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for block in blocks:
            page_indices = {
                item.get("page_idx")
                for item in (block.get("provenance") or [])
                if isinstance(item, dict) and isinstance(item.get("page_idx"), int)
            }
            if isinstance(block.get("page_idx"), int):
                page_indices.add(block["page_idx"])
            for page_idx in page_indices:
                pages[page_idx].append(block)
        output = []
        for page_idx in sorted(pages):
            page_blocks = pages[page_idx]
            text_chars = sum(
                len(str(block.get(self._text_key_for_type(str(block.get("type") or "text"))) or ""))
                for block in page_blocks
            )
            scores = [float((block.get("quality") or {}).get("score", 1.0)) for block in page_blocks]
            confidences = [
                float(block["confidence"])
                for block in page_blocks
                if isinstance(block.get("confidence"), (int, float))
            ]
            text_quality = sum(scores) / max(1, len(scores))
            ocr_confidence = (
                sum(confidences) / len(confidences) if confidences else None
            )
            output.append({
                "page_idx": page_idx,
                "block_count": len(page_blocks),
                "text_chars": text_chars,
                "quality_score": round(
                    min(text_quality, ocr_confidence)
                    if ocr_confidence is not None
                    else text_quality,
                    4,
                ),
                "ocr_confidence": (
                    round(ocr_confidence, 4) if ocr_confidence is not None else None
                ),
            })
        return output
