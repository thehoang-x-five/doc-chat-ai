"""
OCR processing task — Super RAG Pipeline (Chained Ensemble).

Flow:
  Stage 1 — Structural Extraction
    • Standalone images      → PaddleOCR PP-OCRv5 mobile text extraction
    • Scanned PDFs           → PaddleOCREngine (PPStructureV3 layout → Markdown)
    • Digital PDFs / DOCX    → DocumentEngine (Docling layout parser)
      └─ If Docling detects embedded images → PaddleOCR Sub-OCR on each crop
    • Image PaddleOCR failure → Tesseract fallback, then the same quality gate

  Stage 2 — Semantic Enrichment (if ENABLE_RAGANYTHING_PARSING)
    • Pass clean content_list into RAGAnything → Knowledge Graph

  Stage 3 — Standard Vector Indexing
    • Queue JobType.INDEX → ChunkingService → EmbeddingService → pgvector
"""
import asyncio
import base64
import csv
import hashlib
import io
import os
import re
from datetime import datetime, timezone
from uuid import UUID
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from billiard.exceptions import SoftTimeLimitExceeded
from celery import shared_task
from celery.utils.log import get_task_logger
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import sessionmaker, joinedload

logger = get_task_logger(__name__)


class NonRetryableOCRTaskError(Exception):
    """Raised when an OCR/source job cannot succeed by retrying."""


# ---------------------------------------------------------------------------
# Module-level sync engine cache (prevents max_connections leak)
# ---------------------------------------------------------------------------
_sync_engine = None
_SyncSession = None

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tiff", ".tif", ".bmp", ".gif"}
MEDIA_EXTENSIONS = {
    ".mp3", ".wav", ".ogg", ".oga", ".flac", ".m4a", ".aac", ".opus",
    ".mp4", ".webm", ".mov", ".mkv", ".avi", ".mpeg", ".mpg", ".3gp", ".3g2",
}
VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".mkv", ".avi", ".mpeg", ".mpg", ".3gp", ".3g2"}
DIRECT_TEXT_EXTENSIONS = {
    ".txt", ".md", ".csv", ".json", ".rtf", ".odt", ".html", ".xhtml",
}
DOCLING_EXTENSIONS = {".pdf", ".docx", ".pptx", ".xlsx"}
_whisper_model = None


def _ocr_lock_key(document_version_id: str) -> int:
    digest = hashlib.sha256(document_version_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") & 0x7FFFFFFFFFFFFFFF


def _resolve_parse_method(
    parser_used: Optional[str],
    file_extension: str,
    configured_method: Optional[str] = None,
) -> str:
    """Return the concrete extraction method persisted for provenance."""
    if parser_used == "paddleocr":
        return (
            "pp_ocrv5_mobile"
            if file_extension.lower() in IMAGE_EXTENSIONS
            else "pp_structurev3"
        )
    if parser_used == "tesseract":
        return (
            "tesseract_pdf_vi"
            if file_extension.lower() == ".pdf"
            else "tesseract_vie_eng"
        )
    if parser_used in {"faster-whisper", "groq-whisper"}:
        return parser_used
    if parser_used == "visual-ocr":
        return "video_frame_tesseract"
    if parser_used == "direct":
        return "direct"
    if parser_used and parser_used.startswith("docling+"):
        return (
            "docling_tess_vi"
            if parser_used.endswith("tesseract")
            else "docling_paddle"
        )
    return configured_method or "auto"


def _safe_enhanced_text(original_text: str, enhanced_text: str | None) -> str | None:
    """Use AI-enhanced text only when it did not drop a meaningful amount."""
    if not enhanced_text:
        return None

    original_len = len(original_text.strip())
    enhanced_len = len(enhanced_text.strip())
    if original_len == 0:
        return enhanced_text

    min_len = int(original_len * 0.95)
    if enhanced_len < min_len:
        logger.warning(
            "[Stage1] Ignoring AI-enhanced text because it is shorter than source "
            "(original=%s chars, enhanced=%s chars)",
            original_len,
            enhanced_len,
        )
        return None

    return enhanced_text


def _get_sync_session():
    """Get or create module-level cached sync session factory."""
    global _sync_engine, _SyncSession
    if _SyncSession is None:
        from app.core.config import settings
        db_url = settings.database_url
        if "asyncpg" in db_url:
            db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
        _sync_engine = create_engine(db_url, echo=False, pool_pre_ping=True)
        _SyncSession = sessionmaker(bind=_sync_engine, autocommit=False, autoflush=False)
    return _SyncSession()


def _load_pdf_page_images(file_path: Path) -> List[Any]:
    """Render PDF pages to images for targeted mixed-page OCR."""
    try:
        from pdf2image import convert_from_path

        return convert_from_path(str(file_path), dpi=200)
    except Exception as exc:
        logger.warning(
            "[Stage1] pdf2image page rendering unavailable for %s: %s",
            file_path.name,
            exc,
        )

    try:
        import fitz
        from PIL import Image as PILImage

        images: List[Any] = []
        with fitz.open(str(file_path)) as pdf_doc:
            for page in pdf_doc:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                images.append(
                    PILImage.frombytes(
                        "RGB",
                        [pix.width, pix.height],
                        pix.samples,
                    )
                )
        return images
    except Exception as exc:
        logger.warning(
            "[Stage1] PyMuPDF page rendering unavailable for %s: %s",
            file_path.name,
            exc,
        )
        return []


def _load_pdf_page_image_map(
    file_path: Path,
    page_indices: set[int],
) -> Dict[int, Any]:
    """Render only requested PDF pages to keep large mixed PDFs memory bounded."""
    if not page_indices:
        return {}
    try:
        import fitz
        from PIL import Image as PILImage

        images: Dict[int, Any] = {}
        with fitz.open(str(file_path)) as pdf_doc:
            for page_idx in sorted(page_indices):
                if page_idx < 0 or page_idx >= len(pdf_doc):
                    continue
                pix = pdf_doc[page_idx].get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False,
                )
                images[page_idx] = PILImage.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples,
                )
        return images
    except Exception as exc:
        logger.warning("[Stage1] Targeted PDF page rendering failed: %s", exc)
        return {}


def _pdf_embedded_image_regions(file_path: Path) -> List[Dict[str, Any]]:
    """Return raster-image placements that Docling may not classify as pictures."""
    try:
        import fitz

        regions: List[Dict[str, Any]] = []
        with fitz.open(str(file_path)) as pdf_doc:
            for page_idx, page in enumerate(pdf_doc):
                page_width = max(float(page.rect.width), 1.0)
                page_height = max(float(page.rect.height), 1.0)
                seen = set()
                for image in page.get_images(full=True):
                    xref = int(image[0])
                    for placement_idx, rect in enumerate(page.get_image_rects(xref)):
                        if rect.is_empty or rect.is_infinite:
                            continue
                        if rect.width < 12 or rect.height < 12:
                            continue
                        signature = tuple(round(value, 2) for value in rect)
                        if signature in seen:
                            continue
                        seen.add(signature)
                        regions.append(
                            {
                                "id": f"pdf-p{page_idx + 1}-x{xref}-{placement_idx}",
                                "page": page_idx + 1,
                                "page_idx": page_idx,
                                "bbox": {
                                    "x": max(0.0, float(rect.x0) / page_width),
                                    "y": max(0.0, float(rect.y0) / page_height),
                                    "w": min(1.0, float(rect.width) / page_width),
                                    "h": min(1.0, float(rect.height) / page_height),
                                },
                                "source_bbox": {
                                    "x1": float(rect.x0),
                                    "y1": float(rect.y0),
                                    "x2": float(rect.x1),
                                    "y2": float(rect.y1),
                                    "coord_origin": "TOPLEFT",
                                },
                                "page_width": page_width,
                                "page_height": page_height,
                                "caption": "",
                                "label": "embedded_raster",
                            }
                        )
        return regions
    except Exception as exc:
        logger.warning("[Stage1] Could not enumerate PDF image regions: %s", exc)
        return []


def _bbox_measurements(
    first: Dict[str, Any],
    second: Dict[str, Any],
) -> tuple[float, float, float]:
    """Return intersection and both areas for normalized top-left boxes."""
    try:
        ax1, ay1 = float(first["x"]), float(first["y"])
        ax2, ay2 = ax1 + float(first["w"]), ay1 + float(first["h"])
        bx1, by1 = float(second["x"]), float(second["y"])
        bx2, by2 = bx1 + float(second["w"]), by1 + float(second["h"])
        intersection = max(0.0, min(ax2, bx2) - max(ax1, bx1)) * max(
            0.0, min(ay2, by2) - max(ay1, by1)
        )
        first_area = max(0.0, (ax2 - ax1) * (ay2 - ay1))
        second_area = max(0.0, (bx2 - bx1) * (by2 - by1))
        return intersection, first_area, second_area
    except (KeyError, TypeError, ValueError):
        return 0.0, 0.0, 0.0


def _bbox_iou(first: Dict[str, Any], second: Dict[str, Any]) -> float:
    """Compute IoU for normalized top-left x/y/w/h boxes."""
    intersection, first_area, second_area = _bbox_measurements(first, second)
    union = first_area + second_area - intersection
    return intersection / union if union > 0 else 0.0


def _merge_pdf_image_regions(
    docling_images: List[Dict[str, Any]],
    detected_regions: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Union semantic Docling pictures with PDF-native raster placements."""
    merged = [dict(item) for item in docling_images if isinstance(item, dict)]
    for region in detected_regions:
        same_page = [
            existing
            for existing in merged
            if int(existing.get("page", 1)) == int(region.get("page", 1))
        ]
        duplicate = any(
            _bbox_iou(existing.get("bbox") or {}, region.get("bbox") or {}) >= 0.8
            for existing in same_page
        )
        if not duplicate:
            region_box = region.get("bbox") or {}
            region_area = _bbox_measurements(region_box, region_box)[1]
            covered_area = sum(
                _bbox_measurements(region_box, existing.get("bbox") or {})[0]
                for existing in same_page
            )
            duplicate = region_area > 0 and covered_area / region_area >= 0.75
        if not duplicate:
            merged.append(dict(region))
    return merged


def _picture_image(
    image_info: Dict[str, Any],
    page_images: Any,
) -> Any:
    """Decode a Docling bitmap or crop its normalized region from a PDF page."""
    from PIL import Image as PILImage

    data_uri = image_info.get("image_data_uri")
    if isinstance(data_uri, str) and data_uri.startswith("data:image/"):
        try:
            payload = base64.b64decode(data_uri.split(",", 1)[1], validate=True)
            with PILImage.open(io.BytesIO(payload)) as opened:
                return opened.convert("RGB").copy()
        except Exception as exc:
            logger.debug("[Stage1] Invalid Docling picture payload: %s", exc)

    page_idx = int(image_info.get("page_idx", int(image_info.get("page", 1)) - 1))
    page_image = (
        page_images.get(page_idx)
        if isinstance(page_images, dict)
        else page_images[page_idx]
        if 0 <= page_idx < len(page_images)
        else None
    )
    if page_image is None:
        return None
    bbox = image_info.get("bbox") or {}
    try:
        if all(key in bbox for key in ("x", "y", "w", "h")):
            left = float(bbox["x"]) * page_image.width
            top = float(bbox["y"]) * page_image.height
            right = (float(bbox["x"]) + float(bbox["w"])) * page_image.width
            bottom = (float(bbox["y"]) + float(bbox["h"])) * page_image.height
        else:
            source = image_info.get("source_bbox") or bbox
            page_width = max(float(image_info.get("page_width") or 1.0), 1.0)
            page_height = max(float(image_info.get("page_height") or 1.0), 1.0)
            left, right = sorted((float(source["x1"]), float(source["x2"])))
            top, bottom = float(source["y1"]), float(source["y2"])
            if "BOTTOMLEFT" in str(source.get("coord_origin", "TOPLEFT")).upper():
                top, bottom = page_height - top, page_height - bottom
            top, bottom = sorted((top, bottom))
            left = left / page_width * page_image.width
            right = right / page_width * page_image.width
            top = top / page_height * page_image.height
            bottom = bottom / page_height * page_image.height
        padding = max(2, int(min(page_image.size) * 0.002))
        crop_box = (
            max(0, int(left) - padding),
            max(0, int(top) - padding),
            min(page_image.width, int(right) + padding),
            min(page_image.height, int(bottom) + padding),
        )
        if crop_box[2] - crop_box[0] < 10 or crop_box[3] - crop_box[1] < 10:
            return None
        return page_image.crop(crop_box).convert("RGB")
    except (KeyError, TypeError, ValueError):
        return None


def _persist_scanned_pdf_page_assets(
    file_path: Path,
    structured_json: Dict[str, Any],
    storage: Any,
    *,
    storage_dir: Path,
    workspace_id: str,
    document_id: str,
    version: int,
    parser: str,
) -> int:
    """Persist each scanned page as a multimodal asset for vision enrichment."""
    pages = [page for page in structured_json.get("pages") or [] if isinstance(page, dict)]
    page_indices = {
        int(page.get("page_idx", int(page.get("page", 1)) - 1))
        for page in pages
    }
    rendered_pages = _load_pdf_page_image_map(file_path, page_indices)
    if not rendered_pages:
        return 0

    asset_dir = (
        Path(storage_dir)
        / "extracted_assets"
        / workspace_id
        / document_id
        / f"v{version}"
    )
    asset_dir.mkdir(parents=True, exist_ok=True)
    asset_prefix = f"outputs/{workspace_id}/{document_id}/v{version}/images"
    assets: List[Dict[str, Any]] = []
    page_by_idx = {
        int(page.get("page_idx", int(page.get("page", 1)) - 1)): page
        for page in pages
    }

    for page_idx, page_image in sorted(rendered_pages.items()):
        asset_name = f"scanned-page-{page_idx + 1:04d}.png"
        asset_path = asset_dir / asset_name
        buffer = io.BytesIO()
        page_image.save(buffer, format="PNG", compress_level=3)
        image_bytes = buffer.getvalue()
        asset_path.write_bytes(image_bytes)
        object_key = f"{asset_prefix}/{asset_name}"
        storage.upload(object_key, image_bytes, content_type="image/png")
        page = page_by_idx.get(page_idx, {})
        assets.append(
            {
                "id": f"scanned-page-{page_idx + 1}",
                "page": page_idx + 1,
                "page_idx": page_idx,
                "bbox": {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0},
                "caption": "",
                "ocr_text": str(page.get("text") or ""),
                "ocr_parser": parser,
                "parser": parser,
                "img_path": str(asset_path),
                "image_object_key": object_key,
                "extraction_status": "extracted",
                "asset_role": "scanned_page",
            }
        )

    structured_json["images"] = assets
    return len(assets)


def _decode_text_bytes(file_content: bytes) -> str:
    """Decode text-like uploads with a conservative encoding fallback."""
    if file_content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return file_content.decode("utf-16")
    try:
        return file_content.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            from charset_normalizer import from_bytes

            detected = from_bytes(file_content).best()
            if detected is not None:
                return str(detected)
        except Exception:
            pass

        for encoding in ("cp1258", "cp1252", "latin-1"):
            try:
                return file_content.decode(encoding)
            except UnicodeDecodeError:
                continue
        return file_content.decode("utf-8", errors="replace")


def _extract_rtf_text(file_content: bytes) -> str:
    """Best-effort plain text extraction from RTF without external deps."""
    import re

    text = file_content.decode("latin-1", errors="replace")
    codepage_match = re.search(r"\\ansicpg(\d+)", text)
    codepage = f"cp{codepage_match.group(1)}" if codepage_match else "cp1252"

    def replace_unicode(match) -> str:
        value = int(match.group(1))
        if value < 0:
            value += 65536
        return chr(value)

    def replace_hex(match) -> str:
        value = bytes([int(match.group(1), 16)])
        try:
            return value.decode(codepage)
        except (LookupError, UnicodeDecodeError):
            return value.decode("cp1252", errors="replace")

    text = re.sub(r"\\u(-?\d+)\??", replace_unicode, text)
    text = re.sub(r"\\'([0-9a-fA-F]{2})", replace_hex, text)
    text = re.sub(r"\\par[d]?", "\n", text)
    text = re.sub(r"\\tab", "\t", text)
    text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", text)
    text = re.sub(r"[{}]", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _extract_html_text(file_content: bytes) -> str:
    """Extract visible HTML/XHTML text instead of indexing markup and scripts."""
    import html
    import re

    source = _decode_text_bytes(file_content)
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(source, "html.parser")
        for hidden in soup(["script", "style", "noscript", "template"]):
            hidden.decompose()
        return "\n".join(
            line.strip()
            for line in soup.get_text("\n").splitlines()
            if line.strip()
        )
    except Exception:
        source = re.sub(
            r"<(script|style|noscript|template)\b[^>]*>.*?</\1>",
            " ",
            source,
            flags=re.IGNORECASE | re.DOTALL,
        )
        source = re.sub(r"<[^>]+>", " ", source)
        return re.sub(r"\s+", " ", html.unescape(source)).strip()


def _extract_odt_text(file_content: bytes) -> str:
    """Extract visible text from an OpenDocument Text file."""
    import io
    import zipfile
    import xml.etree.ElementTree as ET

    with zipfile.ZipFile(io.BytesIO(file_content)) as archive:
        xml_data = archive.read("content.xml")

    root = ET.fromstring(xml_data)
    paragraphs: List[str] = []
    for elem in root.iter():
        if elem.tag.endswith("}p") or elem.tag.endswith("}h"):
            text = "".join(elem.itertext()).strip()
            if text:
                paragraphs.append(text)
    return "\n\n".join(paragraphs).strip()


def _extract_direct_text(file_content: bytes, file_ext: str) -> str:
    """Extract text for formats handled without OCR/Docling."""
    if file_ext == ".rtf":
        return _extract_rtf_text(file_content)
    if file_ext == ".odt":
        return _extract_odt_text(file_content)
    if file_ext in {".html", ".xhtml"}:
        return _extract_html_text(file_content)

    text = _decode_text_bytes(file_content)
    if file_ext == ".json":
        try:
            import json

            return json.dumps(json.loads(text), ensure_ascii=False, indent=2)
        except Exception:
            return text
    return text


def _parse_csv_document(text: str) -> tuple[List[List[str]], str]:
    """Parse CSV once and render a canonical Markdown table for storage/RAG."""
    source = str(text or "").lstrip("\ufeff")
    if not source.strip():
        return [], ""

    try:
        dialect = csv.Sniffer().sniff(source[:8192], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel

    rows = [
        [str(cell).strip() for cell in row]
        for row in csv.reader(io.StringIO(source), dialect)
        if any(str(cell).strip() for cell in row)
    ]
    if not rows:
        return [], ""

    column_count = max(len(row) for row in rows)

    def markdown_cell(value: str) -> str:
        return (
            value.replace("\\", "\\\\")
            .replace("|", "\\|")
            .replace("\r\n", "<br>")
            .replace("\r", "<br>")
            .replace("\n", "<br>")
        )

    padded = [row + [""] * (column_count - len(row)) for row in rows]
    rendered_rows = [
        "| " + " | ".join(markdown_cell(cell) for cell in row) + " |"
        for row in padded
    ]
    separator = "| " + " | ".join(["---"] * column_count) + " |"
    markdown = "\n".join([rendered_rows[0], separator, *rendered_rows[1:]])
    return padded, markdown


def _extract_office_media_ocr(
    file_path: Path,
    ocr_engine: Any,
    *,
    asset_dir: Optional[Path] = None,
    storage: Any = None,
    object_prefix: Optional[str] = None,
) -> List[Dict[str, str]]:
    """OCR raster images embedded in PPTX/XLSX packages."""
    import io
    import zipfile
    from PIL import Image

    prefixes = {
        ".pptx": "ppt/media/",
        ".xlsx": "xl/media/",
    }
    prefix = prefixes.get(file_path.suffix.lower())
    if not prefix:
        return []

    results: List[Dict[str, str]] = []
    event_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(event_loop)
    try:
        with zipfile.ZipFile(file_path, "r") as office_zip:
            media_names = sorted(
                name
                for name in office_zip.namelist()
                if name.lower().startswith(prefix)
            )
            for media_index, media_name in enumerate(media_names, start=1):
                try:
                    image_bytes = office_zip.read(media_name)
                    with Image.open(io.BytesIO(image_bytes)) as image:
                        image_format = (image.format or "PNG").lower()
                        suffix = ".jpg" if image_format in {"jpg", "jpeg"} else f".{image_format}"
                        text = event_loop.run_until_complete(
                            ocr_engine.ocr_image(image.convert("RGB"))
                        ).strip()

                    persisted_path = media_name
                    image_object_key = ""
                    if asset_dir is not None:
                        asset_dir.mkdir(parents=True, exist_ok=True)
                        asset_name = f"office-image-{media_index:04d}{suffix}"
                        destination = asset_dir / asset_name
                        destination.write_bytes(image_bytes)
                        persisted_path = str(destination)
                        if storage is not None and object_prefix:
                            image_object_key = f"{object_prefix}/{asset_name}"
                            storage.upload(
                                image_object_key,
                                image_bytes,
                                content_type=Image.MIME.get(image.format, "image/png"),
                            )

                    result = {
                        "path": persisted_path,
                        "text": text,
                        "parser": ocr_engine._last_ocr_backend or "paddleocr",
                    }
                    if image_object_key:
                        result["image_object_key"] = image_object_key
                    results.append(result)
                except Exception as exc:
                    logger.warning(
                        "[Stage1] Skipping unsupported Office media %s: %s",
                        media_name,
                        exc,
                    )
    finally:
        event_loop.close()
        asyncio.set_event_loop(None)

    return results


def _extract_image_text_tesseract(file_path: Path) -> str:
    """Extract image text with the system Tesseract binary as a lightweight fallback."""
    import subprocess

    result = subprocess.run(
        [
            "tesseract",
            str(file_path),
            "stdout",
            "-l",
            "vie+eng",
            "--psm",
            "6",
        ],
        capture_output=True,
        text=True,
        timeout=max(30, int(os.getenv("TESSERACT_OCR_TIMEOUT_SECONDS", "180"))),
        check=False,
    )
    if result.returncode != 0:
        stderr = (result.stderr or "").strip()
        raise RuntimeError(
            f"Tesseract failed with code {result.returncode}: {stderr[:500]}"
        )
    return (result.stdout or "").strip()


def _get_whisper_model():
    """Lazy-load faster-whisper for uploaded audio/video learning sources."""
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model

    import os
    import time

    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is required to transcribe uploaded audio/video files."
        ) from exc

    model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
    device = os.getenv("WHISPER_DEVICE", "cpu")
    compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    logger.info(
        "[Stage1] Loading Whisper model: size=%s, device=%s, compute_type=%s",
        model_size,
        device,
        compute_type,
    )
    start = time.time()
    _whisper_model = WhisperModel(model_size, device=device, compute_type=compute_type)
    logger.info("[Stage1] Whisper model loaded in %.1fs", time.time() - start)
    return _whisper_model


def _format_media_time(seconds: float) -> str:
    total = max(0, int(seconds or 0))
    minutes, sec = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{sec:02d}"
    return f"{minutes:02d}:{sec:02d}"


def _normalize_asr_text(value: str) -> str:
    import re
    import unicodedata

    text = re.sub(r"\[[0-9:]+\]", " ", value or "")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-zA-Z0-9]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def _is_probably_asr_hallucination(value: str) -> bool:
    """Catch common Whisper filler/hallucinations from silent or low-speech media."""
    normalized = _normalize_asr_text(value)
    if not normalized:
        return True

    words = normalized.split()
    known_fillers = (
        "hay subscribe",
        "dang ky kenh",
        "khong bo lo nhung video hap dan",
        "ghien mi go",
        "thanks for watching",
        "thank you for watching",
        "like and subscribe",
        "please subscribe",
    )
    if len(words) <= 32 and "subscribe" in normalized and (
        "video" in normalized or "channel" in normalized or "kenh" in normalized
    ):
        return True
    if len(words) <= 24 and any(phrase in normalized for phrase in known_fillers):
        return True
    return False


def _clean_asr_transcript(value: str) -> str:
    lines = [line.strip() for line in (value or "").splitlines() if line.strip()]
    cleaned = []
    for line in lines:
        if _is_probably_asr_hallucination(line):
            logger.warning("[Stage1] Dropping likely ASR hallucination segment: %s", line[:160])
            continue
        cleaned.append(line)
    text = "\n\n".join(cleaned).strip()
    if text and _is_probably_asr_hallucination(text):
        logger.warning("[Stage1] Dropping likely ASR hallucination transcript: %s", text[:200])
        return ""
    return text


def _format_groq_transcript(payload: Dict[str, Any]) -> str:
    segments = payload.get("segments") or []
    lines = []
    for segment in segments:
        if not isinstance(segment, dict):
            continue
        segment_text = (segment.get("text") or "").strip()
        if segment_text and not _is_probably_asr_hallucination(segment_text):
            lines.append(f"[{_format_media_time(segment.get('start') or 0)}] {segment_text}")
    if lines:
        return _clean_asr_transcript("\n\n".join(lines))
    return _clean_asr_transcript((payload.get("text") or "").strip())


def _prepare_media_for_transcription(file_path: Path) -> tuple[Path, Optional[Path]]:
    """Extract and normalize the first audio stream before STT.

    Whisper can decode many video containers directly, but passing full video
    is slower and less reliable. Normalizing to mono 16 kHz WAV makes both Groq
    STT and faster-whisper faster and more stable. If ffmpeg is unavailable or
    extraction fails, fall back to the original file so ingestion still works.
    """
    import shutil
    import subprocess
    import tempfile

    if not shutil.which("ffmpeg"):
        logger.warning("[Stage1] ffmpeg is not installed; transcribing original media container")
        return file_path, None

    output_handle = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    output_path = Path(output_handle.name)
    output_handle.close()

    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(file_path),
        "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000",
        "-acodec", "pcm_s16le", str(output_path),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=180, check=False)
        if result.returncode != 0 or not output_path.exists() or output_path.stat().st_size <= 44:
            stderr = (result.stderr or "").strip()
            logger.warning("[Stage1] ffmpeg audio extraction failed: %s", stderr[:300])
            output_path.unlink(missing_ok=True)
            return file_path, None
        logger.info(
            "[Stage1] Extracted normalized audio for STT: original=%s bytes, audio=%s bytes",
            file_path.stat().st_size if file_path.exists() else 0,
            output_path.stat().st_size,
        )
        return output_path, output_path
    except Exception as exc:
        logger.warning("[Stage1] ffmpeg audio extraction error: %s", exc)
        output_path.unlink(missing_ok=True)
        return file_path, None


def _extract_video_subtitles(file_path: Path) -> str:
    """Extract the first embedded subtitle stream without failing video ingestion."""
    import shutil
    import subprocess

    if file_path.suffix.lower() not in VIDEO_EXTENSIONS or not shutil.which("ffmpeg"):
        return ""
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(file_path),
        "-map", "0:s:0", "-f", "webvtt", "pipe:1",
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=90, check=False)
        if result.returncode != 0:
            return ""
        decoded = result.stdout.decode("utf-8", errors="replace")
        lines: List[str] = []
        previous = ""
        for raw_line in decoded.splitlines():
            line = raw_line.strip()
            if not line or line == "WEBVTT" or "-->" in line or line.isdigit():
                continue
            line = re.sub(r"<[^>]+>", "", line).strip()
            if line and line != previous:
                lines.append(line)
                previous = line
        return "\n".join(lines)[:30000]
    except Exception as exc:
        logger.warning("[Stage1] Embedded subtitle extraction failed: %s", exc)
        return ""


def _extract_video_frame_text(
    file_path: Path,
    *,
    storage=None,
    object_prefix: str | None = None,
) -> tuple[str, List[Dict[str, Any]]]:
    """OCR and persist a bounded set of sampled video frames."""
    import shutil
    import subprocess
    import tempfile

    if file_path.suffix.lower() not in VIDEO_EXTENSIONS:
        return "", []
    enabled = os.getenv("VIDEO_VISUAL_OCR_ENABLED", "true").lower() in {"1", "true", "yes", "on"}
    if not enabled or not shutil.which("ffmpeg"):
        return "", []
    try:
        interval = max(5, int(os.getenv("VIDEO_VISUAL_OCR_INTERVAL_SECONDS", "30")))
    except ValueError:
        interval = 30
    try:
        max_frames = max(1, min(30, int(os.getenv("VIDEO_VISUAL_OCR_MAX_FRAMES", "12"))))
    except ValueError:
        max_frames = 12

    with tempfile.TemporaryDirectory(prefix="video-frame-ocr-") as temp_dir:
        output_pattern = str(Path(temp_dir) / "frame-%04d.jpg")
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(file_path),
            "-vf", f"fps=1/{interval},scale=min(1600\\,iw):-2",
            "-frames:v", str(max_frames), "-q:v", "3", output_pattern,
        ]
        try:
            result = subprocess.run(command, capture_output=True, timeout=180, check=False)
            if result.returncode != 0:
                logger.warning("[Stage1] Video frame sampling failed: %s", result.stderr.decode(errors="replace")[-300:])
                return "", []
        except Exception as exc:
            logger.warning("[Stage1] Video frame sampling error: %s", exc)
            return "", []

        frames: List[Dict[str, Any]] = []
        seen: set[str] = set()
        for index, frame_path in enumerate(sorted(Path(temp_dir).glob("frame-*.jpg"))):
            text = (_extract_image_text_tesseract(frame_path) or "").strip()
            normalized = re.sub(r"\W+", " ", text.lower()).strip()
            timestamp = index * interval
            object_key = None
            if storage is not None and object_prefix:
                object_key = f"{object_prefix}/frame-{index + 1:04d}.jpg"
                try:
                    storage.upload(
                        object_key,
                        frame_path.read_bytes(),
                        content_type="image/jpeg",
                    )
                except Exception as exc:
                    object_key = None
                    logger.warning(
                        "[Stage1] Could not persist video frame %s: %s",
                        frame_path.name,
                        exc,
                    )
            duplicate_text = len(normalized) < 3 or normalized in seen
            if normalized:
                seen.add(normalized)
            # Keep a sampled frame when it has a durable object key even if OCR
            # found no text. CLIP can still retrieve visual-only evidence.
            if duplicate_text and object_key is None:
                continue
            frames.append(
                {
                    "timestamp_seconds": timestamp,
                    "text": "" if duplicate_text else text[:6000],
                    "image_object_key": object_key,
                    "mime_type": "image/jpeg",
                    "asset_role": "video_keyframe",
                }
            )
        rendered = "\n\n".join(
            f"[{_format_media_time(frame['timestamp_seconds'])}] {frame['text']}"
            for frame in frames
            if frame.get("text")
        )
        return rendered[:40000], frames

def _transcribe_media_file_with_groq(
    file_path: Path,
    user_id: Optional[str] = None,
) -> Optional[tuple[str, str, float, str, Dict[str, Any]]]:
    """Use Groq Whisper when configured; local faster-whisper remains the fallback."""
    import os

    if os.getenv("GROQ_STT_ENABLED", "true").lower() not in {"1", "true", "yes", "on"}:
        return None

    from app.services.auth.user_api_key_store import get_user_api_key

    raw_keys = (get_user_api_key(str(user_id), "groq") if user_id else "") or ""
    api_keys = [key.strip() for key in raw_keys.split(",") if key.strip()]
    if not api_keys:
        return None

    try:
        import requests
    except Exception:
        logger.warning("[Stage1] requests is not available for Groq STT")
        return None

    model = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo")
    base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
    language_hint = os.getenv("WHISPER_LANGUAGE", "auto").strip().lower()
    endpoint = f"{base_url}/audio/transcriptions"
    for key_index, api_key in enumerate(api_keys, start=1):
        try:
            data = {
                "model": model,
                "response_format": "verbose_json",
                "timestamp_granularities[]": "segment",
            }
            if language_hint and language_hint != "auto":
                data["language"] = language_hint
            with open(file_path, "rb") as file_handle:
                response = requests.post(
                    endpoint,
                    headers={"Authorization": f"Bearer {api_key}"},
                    data=data,
                    files={"file": (file_path.name, file_handle, "audio/wav" if file_path.suffix.lower() == ".wav" else "application/octet-stream")},
                    timeout=120,
                )
            if response.status_code >= 400:
                logger.warning(
                    "[Stage1] Groq STT failed with key %s/%s: %s",
                    key_index,
                    len(api_keys),
                    response.text[:300],
                )
                continue
            payload = response.json()
            text = _format_groq_transcript(payload)
            if text:
                segments = payload.get("segments") or []
                duration = float(payload.get("duration") or 0.0)
                return (
                    text,
                    payload.get("language") or "unknown",
                    1.0,
                    "groq-whisper",
                    {
                        "duration_seconds": round(duration, 3),
                        "speech_duration_seconds": None,
                        "speech_coverage": None,
                        "segment_count": len(segments),
                        "transcript_characters": len(text),
                    },
                )
        except Exception as exc:
            logger.warning("[Stage1] Groq STT attempt failed with key %s/%s: %s", key_index, len(api_keys), exc)
            continue
    return None


def _transcribe_media_file(
    file_path: Path,
    user_id: Optional[str] = None,
    progress_callback: Optional[Callable[[float], None]] = None,
) -> tuple[str, str, float, str, Dict[str, Any]]:
    """Transcribe an uploaded audio/video file into indexable text."""
    stt_path, cleanup_path = _prepare_media_for_transcription(file_path)
    try:
        groq_result = _transcribe_media_file_with_groq(stt_path, user_id=user_id)
        if groq_result:
            logger.info("[Stage1] Media transcription used Groq Whisper")
            return groq_result

        model = _get_whisper_model()
        from app.services.documents.media_transcription import (
            faster_whisper_options,
            transcription_metrics,
        )

        segments, info = model.transcribe(str(stt_path), **faster_whisper_options())
        lines = []
        accepted_segments = 0
        duration = float(getattr(info, "duration", 0.0) or 0.0)
        last_reported_percent = -5
        for segment in segments:
            if progress_callback and duration > 0:
                completed_percent = min(
                    100,
                    max(0, int(float(getattr(segment, "end", 0.0) or 0.0) / duration * 100)),
                )
                if completed_percent >= last_reported_percent + 5:
                    progress_callback(completed_percent / 100)
                    last_reported_percent = completed_percent
            seg_text = (segment.text or "").strip()
            if not seg_text:
                continue
            if _is_probably_asr_hallucination(seg_text):
                logger.warning("[Stage1] Dropping likely ASR hallucination segment: %s", seg_text[:160])
                continue
            lines.append(f"[{_format_media_time(segment.start)}] {seg_text}")
            accepted_segments += 1

        text = _clean_asr_transcript("\n\n".join(lines)) if lines else ""
        metrics = transcription_metrics(info, accepted_segments, text)
        logger.info("[Stage1] Local ASR diagnostics: %s", metrics)
        return (
            text,
            info.language or "unknown",
            round(info.language_probability or 0.0, 3),
            "faster-whisper",
            metrics,
        )
    finally:
        if cleanup_path:
            cleanup_path.unlink(missing_ok=True)


def _extract_mixed_pdf_page_ocr(
    file_path: Path,
    docling_pages: List[Dict[str, Any]],
    paddle_engine: Any,
) -> List[Dict[str, Any]]:
    """OCR only the low-text pages of a mixed PDF using PaddleOCR."""
    from app.core.config import settings

    min_chars = max(
        int(settings.PDF_TEXT_LAYER_MIN_CHARS),
        int(settings.PDF_MIXED_PAGE_MIN_TEXT_CHARS),
    )
    candidate_pages: List[int] = []
    for page in docling_pages or []:
        page_number = page.get("page")
        if not isinstance(page_number, int) or page_number < 1:
            continue
        page_text = (page.get("text") or "").strip()
        if len(page_text) < min_chars:
            candidate_pages.append(page_number)

    if not candidate_pages:
        return []

    page_images = _load_pdf_page_images(file_path)
    if not page_images:
        raise RuntimeError(
            f"Mixed PDF page OCR required for {file_path.name} but page rendering failed"
        )

    page_results: List[Dict[str, Any]] = []
    page_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(page_loop)
    try:
        for page_number in candidate_pages:
            page_idx = page_number - 1
            if page_idx >= len(page_images):
                continue
            ocr_text = page_loop.run_until_complete(
                paddle_engine.ocr_image(page_images[page_idx])
            )
            ocr_text = (ocr_text or "").strip()
            if not ocr_text:
                continue
            page_results.append(
                {
                    "type": "text",
                    "page_idx": page_idx,
                    "page_number": page_number,
                    "section_title": f"Scanned Page {page_number}",
                    "text": ocr_text,
                }
            )
    finally:
        page_loop.close()
        asyncio.set_event_loop(None)

    return page_results


@shared_task(
    bind=True,
    name="app.queue.tasks.ocr.process_ocr",
    queue="ocr",
    max_retries=3,
    default_retry_delay=60,
)
def process_ocr(self, job_id: str, document_version_id: str, config: dict = None):
    """Serialize duplicate deliveries for a document version."""
    from sqlalchemy import text

    bootstrap = _get_sync_session()
    bootstrap.close()
    lock_connection = None
    try:
        if _sync_engine.dialect.name == "postgresql":
            lock_connection = _sync_engine.connect()
            lock_connection.execute(
                text("SELECT pg_advisory_lock(:lock_key)"),
                {"lock_key": _ocr_lock_key(document_version_id)},
            )
        return _process_ocr_impl(self, job_id, document_version_id, config)
    finally:
        if lock_connection is not None:
            try:
                lock_connection.execute(
                    text("SELECT pg_advisory_unlock(:lock_key)"),
                    {"lock_key": _ocr_lock_key(document_version_id)},
                )
            finally:
                lock_connection.close()


def _process_ocr_impl(self, job_id: str, document_version_id: str, config: dict = None):
    """
    Process OCR for a document version using the Super RAG Pipeline.

    Args:
        job_id: Job UUID string
        document_version_id: DocumentVersion UUID string
        config: Optional configuration dict
    """
    from app.core.config import settings
    from app.db.models import Chunk, Document, DocumentVersion, Job, JobStatus, JobType
    from app.storage.object_store import ObjectStore

    logger.info(f"[SuperRAG] Starting OCR job {job_id} for version {document_version_id}")
    config = config or {}

    def update_parent_if_latest(session, doc, *, commit: bool = False, **values) -> bool:
        """Atomically update parent state only when this is still its latest version."""
        if not doc:
            return False
        latest_id = (
            select(DocumentVersion.id)
            .where(DocumentVersion.document_id == doc.id)
            .order_by(DocumentVersion.version.desc())
            .limit(1)
            .scalar_subquery()
        )
        result = session.execute(
            update(Document)
            .where(
                Document.id == doc.id,
                latest_id == UUID(document_version_id),
            )
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        if commit:
            session.commit()
        return bool(result.rowcount)

    def update_doc_progress(session, doc, progress: int, step: str):
        """Update parent progress only for the latest document version."""
        update_parent_if_latest(
            session,
            doc,
            processing_progress=progress,
            processing_step=step,
            commit=True,
        )

    try:
        with _get_sync_session() as session:
            # ── Mark job RUNNING ──────────────────────────────────────
            job = session.execute(
                select(Job).where(Job.id == UUID(job_id))
            ).scalar_one_or_none()

            if job:
                if job.status == JobStatus.CANCELED:
                    logger.info(
                        "[SuperRAG] OCR job %s was canceled before execution",
                        job_id,
                    )
                    return {"status": "canceled", "job_id": job_id}
                if job.status == JobStatus.DONE:
                    logger.info(
                        "[SuperRAG] OCR job %s already completed; ignoring redelivery",
                        job_id,
                    )
                    return {"status": "already_completed", "job_id": job_id}
                config = {**(job.config_json or {}), **config}
                job.status = JobStatus.RUNNING
                job.step = "initializing"
                job.progress = 0
                job.error_message = None
                job.started_at = job.started_at or datetime.now(timezone.utc)
                job.finished_at = None
                session.commit()

            # ── Load document version ─────────────────────────────────
            result = session.execute(
                select(DocumentVersion)
                .options(joinedload(DocumentVersion.document))
                .where(DocumentVersion.id == UUID(document_version_id))
            )
            doc_version = result.unique().scalar_one_or_none()

            if not doc_version:
                raise NonRetryableOCRTaskError(
                    f"Document version {document_version_id} not found"
                )

            if doc_version.document:
                if doc_version.document.status in ["CANCELED", "DELETED"]:
                    logger.info(f"Document {document_version_id} was {doc_version.document.status}. Aborting OCR job.")
                    if job:
                        job.status = JobStatus.DONE
                        job.step = "canceled"
                        session.commit()
                    return {"status": "canceled"}
                    
                update_parent_if_latest(
                    session,
                    doc_version.document,
                    status="INDEXING",
                    processing_progress=5,
                    processing_step="Initializing...",
                    commit=True,
                )

            # ── Download file ─────────────────────────────────────────
            if job:
                job.step = "downloading"
                job.progress = 10
                session.commit()
            update_doc_progress(session, doc_version.document, 10, "Downloading file...")

            storage = ObjectStore()
            file_key = doc_version.original_file_key

            if config.get("pending_url_extraction") and config.get("url"):
                if job:
                    job.step = "extracting_source"
                    job.progress = 12
                    session.commit()
                update_doc_progress(
                    session,
                    doc_version.document,
                    12,
                    "Extracting web or YouTube source...",
                )

                from app.services.documents.source_extraction_service import (
                    SourceExtractionError,
                    SourceExtractionService,
                )
                import hashlib
                import re
                from urllib.parse import urlparse

                source_url = str(config.get("url"))
                source_type = str(config.get("source_type") or "web")
                source_title = config.get("source_title")
                extractor = SourceExtractionService()

                try:
                    extraction = asyncio.run(
                        extractor.extract_url(
                            url=source_url,
                            source_type=source_type,
                            title=source_title,
                            user_id=(str(job.created_by) if job and job.created_by else None),
                        )
                    )
                except SourceExtractionError as exc:
                    raise NonRetryableOCRTaskError(str(exc)) from exc
                except Exception as exc:
                    raise NonRetryableOCRTaskError(str(exc)) from exc
                if extraction is None:
                    raise NonRetryableOCRTaskError(
                        "Không thể trích xuất nội dung từ nguồn này."
                    )
                    raise SourceExtractionError(
                        "Không thể trích xuất nội dung từ nguồn này."
                    )

                markdown = extractor.build_markdown(
                    extraction,
                    source_url,
                    source_type,
                )
                content_bytes = markdown.encode("utf-8")
                storage.upload(
                    file_key,
                    content_bytes,
                    content_type="text/markdown; charset=utf-8",
                )

                resolved_title = (
                    source_title
                    or extraction.title
                    or urlparse(source_url).netloc
                    or source_url
                )
                safe_title = re.sub(
                    r'[<>:"/\\|?*\x00-\x1F]+',
                    "-",
                    resolved_title,
                ).strip(" .-")

                doc_version.mime_type = "text/markdown"
                doc_version.size_bytes = len(content_bytes)
                doc_version.checksum_sha256 = hashlib.sha256(content_bytes).hexdigest()
                if doc_version.document:
                    doc_version.document.title = safe_title or doc_version.document.title
                    doc_version.document.content_summary = extraction.content[:1000]
                    doc_version.document.source = source_type

                config.update(
                    {
                        "pending_url_extraction": False,
                        "extraction_engine": extraction.engine,
                        "extraction_content_type": extraction.content_type,
                        "extraction_warnings": extraction.warnings,
                    }
                )
                if job:
                    job.config_json = dict(config)
                    job.progress = 18
                    session.commit()
                update_doc_progress(
                    session,
                    doc_version.document,
                    18,
                    "Source extracted. Preparing index...",
                )

            if file_key.startswith("http"):
                import httpx
                response = httpx.get(file_key, follow_redirects=True)
                file_content = response.content
                file_ext = Path(file_key).suffix or ".html"
            else:
                file_content = storage.download(file_key)
                file_ext = Path(file_key).suffix

            # Save to temp file
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=file_ext, delete=False) as tmp:
                tmp.write(file_content)
                tmp_path = Path(tmp.name)

            try:
                # ==========================================================
                #  STAGE 1 — Structural Extraction
                # ==========================================================
                if job:
                    job.step = "parsing"
                    job.progress = 20
                    session.commit()
                update_doc_progress(session, doc_version.document, 20, "Analyzing document type...")

                parser_used = None
                full_text = ""
                markdown_text = ""
                structured_json = {}
                page_count = 1
                language = config.get("language", "auto")
                routing_metadata = {
                    "input_extension": tmp_path.suffix.lower(),
                    "parser_override": config.get("parser"),
                    "pdf_content_type": None,
                    "routing_decision": None,
                    "sub_ocr_used": False,
                    "mixed_page_ocr_used": False,
                    "mixed_page_ocr_pages": [],
                }

                if tmp_path.suffix.lower() == ".pdf":
                    from app.core.engines.pdf_routing import detect_pdf_content_type

                    if config.get("parser") == "paddleocr":
                        routing_metadata["pdf_content_type"] = "forced_paddleocr"
                        routing_metadata["routing_decision"] = "forced_paddleocr"
                    elif config.get("parser") == "docling":
                        routing_metadata["pdf_content_type"] = "forced_docling"
                        routing_metadata["routing_decision"] = "forced_docling"
                    else:
                        pdf_routing = detect_pdf_content_type(tmp_path)
                        routing_metadata.update(pdf_routing)
                        config["pdf_content_type"] = pdf_routing.get("content_type")
                        routing_metadata["routing_decision"] = (
                            (
                                "scanned_pdf_ppstructure"
                                if os.getenv("SCANNED_PDF_OCR_MODE", "tesseract").lower()
                                == "structure"
                                else "scanned_pdf_tesseract"
                            )
                            if pdf_routing.get("content_type") == "scanned"
                            else "digital_pdf_docling"
                            if pdf_routing.get("content_type") == "digital"
                            else "mixed_pdf_docling_plus_paddle_page_ocr"
                        )
                        logger.info(
                            "[Stage1] PDF routing decided: %s",
                            routing_metadata["routing_decision"],
                        )

                # ── Route 0: Direct Text (TXT / MD / CSV / JSON / RTF / ODT / HTML / XHTML) ──
                if tmp_path.suffix.lower() in DIRECT_TEXT_EXTENSIONS:
                    logger.info(f"[Stage1] Route 0: Direct text read for {tmp_path.suffix}")
                    update_doc_progress(
                        session, doc_version.document, 30,
                        "Reading text file directly...",
                    )
                    try:
                        full_text = _extract_direct_text(file_content, tmp_path.suffix.lower())
                        source_format = tmp_path.suffix.lower().lstrip(".")
                        if tmp_path.suffix.lower() == ".csv":
                            csv_rows, markdown_text = _parse_csv_document(full_text)
                            structured_json = {
                                "source_format": source_format,
                                "content_list": [
                                    {
                                        "type": "table",
                                        "block_type": "table",
                                        "table_body": markdown_text,
                                        "rows": csv_rows,
                                        "page_idx": 0,
                                        "parser": "direct",
                                        "source_format": source_format,
                                    }
                                ] if markdown_text else [],
                            }
                        else:
                            markdown_text = full_text
                            structured_json = {"source_format": source_format}
                        page_count = 1
                        parser_used = "direct"
                        logger.info(
                            f"[Stage1] Direct text OK: {len(full_text)} chars"
                        )
                    except Exception as e:
                        logger.warning(f"[Stage1] Direct text read failed: {e}")

                # Route 0b: Audio / Video transcription
                if parser_used is None and tmp_path.suffix.lower() in MEDIA_EXTENSIONS:
                    logger.info("[Stage1] Route 0b: Media transcription for %s", tmp_path.suffix)
                    update_doc_progress(
                        session,
                        doc_version.document,
                        30,
                        "Transcribing audio/video...",
                    )
                    source_user_id = (
                        str(job.created_by)
                        if job and job.created_by
                        else str(doc_version.document.created_by)
                        if doc_version.document and doc_version.document.created_by
                        else None
                    )
                    media_progress = {"reported": -5}

                    def report_media_progress(completed: float) -> None:
                        completed_percent = min(100, max(0, int(completed * 100)))
                        if completed_percent < media_progress["reported"] + 5:
                            return
                        media_progress["reported"] = completed_percent
                        overall_progress = 30 + int(completed_percent * 0.35)
                        if job:
                            job.progress = overall_progress
                            job.step = "transcribing"
                        update_doc_progress(
                            session,
                            doc_version.document,
                            overall_progress,
                            f"Transcribing audio/video... {completed_percent}%",
                        )

                    is_video = tmp_path.suffix.lower() in VIDEO_EXTENSIONS
                    try:
                        transcript, detected_language, confidence, media_parser, media_metrics = _transcribe_media_file(
                            tmp_path,
                            user_id=source_user_id,
                            progress_callback=report_media_progress,
                        )
                    except Exception as exc:
                        if not is_video:
                            raise
                        logger.warning("[Stage1] Video has no usable audio stream: %s", exc)
                        transcript, detected_language, confidence, media_parser, media_metrics = (
                            "", "unknown", 0.0, "visual-ocr", {"transcript_characters": 0}
                        )
                    transcript = (transcript or "").strip()
                    subtitles = _extract_video_subtitles(tmp_path) if is_video else ""
                    visual_text, visual_frames = (
                        _extract_video_frame_text(
                            tmp_path,
                            storage=storage,
                            object_prefix=(
                                f"outputs/{doc_version.document.workspace_id}/"
                                f"{doc_version.document_id}/v{doc_version.version}/"
                                "assets/video-frames"
                            ),
                        )
                        if is_video
                        else ("", [])
                    )
                    content_parts = [part for part in (transcript, subtitles, visual_text) if part]
                    if not content_parts:
                        content_parts = [
                            "Không phát hiện nội dung lời thoại, phụ đề hoặc chữ trên khung hình đủ tin cậy."
                        ]
                    full_text = "\n\n".join(content_parts)
                    markdown_sections = []
                    if transcript:
                        markdown_sections.append(f"## Transcript\n\n{transcript}")
                    if subtitles:
                        markdown_sections.append(f"## Embedded subtitles\n\n{subtitles}")
                    if visual_text:
                        markdown_sections.append(f"## On-screen text\n\n{visual_text}")
                    markdown_text = (
                        f"# Media content\n\n"
                        f"- Source file: {tmp_path.name}\n"
                        f"- Detected language: {detected_language}\n"
                        f"- Language confidence: {confidence}\n\n"
                        + ("\n\n".join(markdown_sections) if markdown_sections else f"## Content\n\n{full_text}")
                    )
                    structured_json = {
                        "source_format": tmp_path.suffix.lower().lstrip("."),
                        "parser": media_parser,
                        "media": {
                            "detected_language": detected_language,
                            "language_confidence": confidence,
                            "subtitle_characters": len(subtitles),
                            "visual_ocr_characters": len(visual_text),
                            "visual_frame_count": len(visual_frames),
                            "visual_frames": visual_frames,
                            **media_metrics,
                        },
                    }
                    page_count = 1
                    language = detected_language
                    parser_used = media_parser
                    routing_metadata["routing_decision"] = f"media_{media_parser}"
                    logger.info(
                        "[Stage1] Media transcription OK: %s chars, lang=%s, confidence=%s",
                        len(full_text),
                        detected_language,
                        confidence,
                    )

                # ── Route 1: PaddleOCREngine (images / scanned PDFs) ──────
                try:
                    from app.core.engines.paddleocr_engine import (
                        should_use_paddleocr, PaddleOCREngine,
                    )

                    if parser_used is None and should_use_paddleocr(tmp_path, config):
                        routing_metadata["routing_decision"] = (
                            routing_metadata["routing_decision"]
                            or ("image_paddleocr" if tmp_path.suffix.lower() != ".pdf" else "pdf_paddleocr")
                        )
                        logger.info(f"[Stage1] Routing to PaddleOCREngine for {tmp_path.suffix}")
                        is_standalone_image = tmp_path.suffix.lower() in IMAGE_EXTENSIONS
                        update_doc_progress(
                            session, doc_version.document, 25,
                            (
                                "Vietnamese-aware image OCR..."
                                if is_standalone_image
                                else "Page-aware scanned PDF OCR..."
                            ),
                        )

                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)

                        engine = PaddleOCREngine()
                        paddle_result = loop.run_until_complete(
                            engine.process_document(
                                job_id=job_id,
                                file_path=tmp_path,
                                settings_dict={
                                    "parser": "paddleocr",
                                    "parse_method": (
                                        "pp_ocrv5_mobile"
                                        if is_standalone_image
                                        else "pp_structurev3"
                                    ),
                                    "language": language,
                                },
                            )
                        )
                        loop.close()

                        ocr_result = paddle_result.get("result", {})
                        full_text = ocr_result.get("fullText", "")
                        markdown_text = ocr_result.get("markdownText", full_text)
                        structured_json = ocr_result.get("structured", {})
                        if ocr_result.get("pages"):
                            structured_json["pages"] = ocr_result["pages"]
                        if ocr_result.get("layout", {}).get("pages"):
                            structured_json["layout_pages"] = ocr_result["layout"]["pages"]
                        page_count = ocr_result.get("meta", {}).get("pageCount", 1)
                        language = ocr_result.get("meta", {}).get("language", "auto")
                        parser_used = ocr_result.get("meta", {}).get("parser", "paddleocr")
                        if is_standalone_image:
                            routing_metadata["routing_decision"] = (
                                "image_tesseract"
                                if parser_used == "tesseract"
                                else "image_paddleocr"
                            )
                        elif parser_used == "tesseract":
                            routing_metadata["routing_decision"] = "scanned_pdf_tesseract"

                        is_scanned_pdf = (
                            tmp_path.suffix.lower() == ".pdf"
                            and (
                                config.get("pdf_content_type") == "scanned"
                                or routing_metadata.get("content_type") == "scanned"
                                or str(routing_metadata.get("routing_decision") or "").startswith(
                                    "scanned_pdf_"
                                )
                            )
                        )
                        if is_scanned_pdf and doc_version.document:
                            scanned_assets = _persist_scanned_pdf_page_assets(
                                tmp_path,
                                structured_json,
                                storage,
                                storage_dir=Path(settings.STORAGE_DIR),
                                workspace_id=str(doc_version.document.workspace_id),
                                document_id=str(doc_version.document_id),
                                version=doc_version.version,
                                parser=parser_used,
                            )
                            routing_metadata["scanned_page_assets"] = scanned_assets
                            logger.info(
                                "[Stage1] Persisted %s scanned PDF page assets for vision",
                                scanned_assets,
                            )

                        logger.info(
                            f"[Stage1] OCR engine OK: {len(full_text)} chars, "
                            f"{page_count} pages"
                        )

                except ImportError as e:
                    logger.error(f"PaddleOCR not available: {e}")
                    raise RuntimeError(
                        f"PaddleOCR is REQUIRED but not installed: {e}. "
                        f"Please add paddlepaddle and paddleocr to requirements-extra.txt and rebuild."
                    ) from e
                except Exception as e:
                    logger.error(f"PaddleOCREngine failed: {e}")
                    if tmp_path.suffix.lower() in IMAGE_EXTENSIONS:
                        logger.warning(
                            "[Stage1] Falling back to Tesseract for image %s after PaddleOCR failure",
                            tmp_path.name,
                        )
                        update_doc_progress(
                            session,
                            doc_version.document,
                            30,
                            "Tesseract image OCR fallback...",
                        )
                        try:
                            full_text = _extract_image_text_tesseract(tmp_path)
                            markdown_text = full_text
                            structured_json = {
                                "source_format": tmp_path.suffix.lower().lstrip("."),
                                "parser": "tesseract",
                                "fallback_from": "paddleocr",
                                "paddleocr_error": str(e),
                            }
                            page_count = 1
                            parser_used = "tesseract"
                            routing_metadata["routing_decision"] = "image_tesseract_fallback"
                            logger.info(
                                "[Stage1] Tesseract fallback OK: %s chars",
                                len(full_text),
                            )
                        except Exception as fallback_error:
                            logger.error(
                                "Tesseract fallback failed for %s: %s",
                                tmp_path.name,
                                fallback_error,
                            )
                            raise RuntimeError(
                                f"PaddleOCR failed for {tmp_path.name}: {e}; "
                                f"Tesseract fallback also failed: {fallback_error}"
                            ) from fallback_error
                    else:
                        raise RuntimeError(f"PaddleOCR failed for {tmp_path.name}: {e}") from e

                # ── Route 2: Docling (digital PDFs / DOCX / XLSX …) ──
                if parser_used is None:
                    logger.info(f"[Stage1] Routing to Docling for {tmp_path.suffix}")
                    update_doc_progress(
                        session, doc_version.document, 25,
                        "Docling parsing (layout analysis)...",
                    )
                    try:
                        from app.core.engines.ocr import DocumentEngine

                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)

                        engine = DocumentEngine()
                        docling_result = loop.run_until_complete(
                            engine.process_document(
                                job_id=job_id,
                                file_path=tmp_path,
                                settings_dict={
                                    "parser": config.get("parser", "docling"),
                                    "parse_method": config.get("parse_method", "auto"),
                                    "language": language,
                                },
                            )
                        )
                        loop.close()

                        ocr_result = docling_result.get("result", {})
                        original_text = ocr_result.get("fullText", "")
                        enhanced_text = _safe_enhanced_text(
                            original_text,
                            ocr_result.get("enhancedText"),
                        )

                        full_text = enhanced_text if enhanced_text else original_text
                        markdown_text = (
                            enhanced_text
                            if enhanced_text
                            else ocr_result.get("markdownText", original_text)
                        )
                        structured_json = ocr_result.get("structured", {})
                        if ocr_result.get("pages"):
                            structured_json["pages"] = ocr_result["pages"]
                        if ocr_result.get("layout", {}).get("pages"):
                            structured_json["layout_pages"] = ocr_result["layout"]["pages"]
                        page_count = ocr_result.get("meta", {}).get("pageCount", 1)
                        language = ocr_result.get("meta", {}).get("language", "auto")
                        parser_used = "docling"

                        # ── Nested OCR: PaddleOCR sub-image extraction ────
                        embedded_images = structured_json.get("images", [])
                        if not embedded_images:
                            # Also check layout blocks for image-type regions
                            layout_pages = ocr_result.get("layout", {}).get("pages", [])
                            for lp in layout_pages:
                                for blk in lp.get("blocks", []):
                                    if blk.get("type") == "image":
                                        embedded_images.append({
                                            **blk,
                                            "page": lp.get("page", 1),
                                            "page_width": lp.get("width", 1),
                                            "page_height": lp.get("height", 1),
                                        })

                        if tmp_path.suffix.lower() == ".pdf":
                            embedded_images = _merge_pdf_image_regions(
                                embedded_images,
                                _pdf_embedded_image_regions(tmp_path),
                            )
                            structured_json["images"] = embedded_images

                        _sub_ocr_available = False
                        _sub_ocr_engine = None
                        _sub_ocr_label = "paddleocr"
                        try:
                            from app.core.engines.paddleocr_engine import PaddleOCREngine as _SubEngine, PADDLEOCR_AVAILABLE as _SUB_AVAIL
                            if _SUB_AVAIL:
                                _sub_ocr_available = True
                                _sub_ocr_engine = _SubEngine()
                                _sub_ocr_label = "paddleocr"
                        except ImportError:
                            pass
                        if not _sub_ocr_available:
                            logger.warning(
                                "[Stage1] PaddleOCR sub-OCR engine not available. "
                                "Embedded images will be skipped."
                            )

                        mixed_page_ocr_results = []
                        if (
                            tmp_path.suffix.lower() == ".pdf"
                            and config.get("pdf_content_type") == "mixed"
                            and settings.PDF_MIXED_PAGE_OCR
                        ):
                            if not _sub_ocr_available or _sub_ocr_engine is None:
                                raise RuntimeError(
                                    "Mixed PDF requires PaddleOCR page OCR but PaddleOCR is unavailable"
                                )

                            docling_pages = ocr_result.get("pages", [])
                            mixed_page_ocr_results = _extract_mixed_pdf_page_ocr(
                                tmp_path,
                                docling_pages,
                                _sub_ocr_engine,
                            )
                            if mixed_page_ocr_results:
                                routing_metadata["sub_ocr_used"] = True
                                routing_metadata["mixed_page_ocr_used"] = True
                                routing_metadata["mixed_page_ocr_pages"] = [
                                    item["page_number"] for item in mixed_page_ocr_results
                                ]
                                structured_json["mixed_page_ocr"] = mixed_page_ocr_results

                                mixed_page_text = "\n\n".join(
                                    item["text"] for item in mixed_page_ocr_results if item.get("text")
                                )
                                if mixed_page_text:
                                    full_text += (
                                        "\n\n--- Mixed PDF Page OCR ---\n"
                                        f"{mixed_page_text}"
                                    )
                                    parser_used = (
                                        "docling+"
                                        f"{_sub_ocr_engine._last_ocr_backend or 'paddleocr'}"
                                    )
                                    logger.info(
                                        "[Stage1] Mixed PDF page OCR recovered %s chars across pages %s",
                                        len(mixed_page_text),
                                        routing_metadata["mixed_page_ocr_pages"],
                                    )
                            else:
                                logger.info(
                                    "[Stage1] Mixed PDF route selected, but no low-text pages required PaddleOCR"
                                )

                        if (
                            embedded_images
                            and tmp_path.suffix.lower() == ".pdf"
                            and _sub_ocr_available
                            and _sub_ocr_label == "paddleocr"
                        ):
                            routing_metadata["sub_ocr_used"] = True
                            logger.info(
                                f"[Stage1] Nested OCR: {len(embedded_images)} "
                                f"embedded images detected — routing to PaddleOCR"
                            )
                            update_doc_progress(
                                session, doc_version.document, 35,
                                f"PaddleOCR sub-OCR ({len(embedded_images)} images)...",
                            )

                            # Load page images from file for cropping
                            try:
                                import gc
                                gc.collect()

                                missing_bitmap_pages = {
                                    int(item.get("page_idx", int(item.get("page", 1)) - 1))
                                    for item in embedded_images
                                    if not item.get("image_data_uri")
                                }
                                page_images = _load_pdf_page_image_map(
                                    tmp_path,
                                    missing_bitmap_pages,
                                )

                                paddle_engine = _sub_ocr_engine
                                sub_loop = asyncio.new_event_loop()
                                asyncio.set_event_loop(sub_loop)

                                sub_ocr_texts = []
                                asset_dir = (
                                    Path(settings.STORAGE_DIR)
                                    / "extracted_assets"
                                    / str(doc_version.document.workspace_id)
                                    / str(doc_version.document_id)
                                    / f"v{doc_version.version}"
                                )
                                asset_dir.mkdir(parents=True, exist_ok=True)
                                asset_prefix = (
                                    f"outputs/{doc_version.document.workspace_id}/"
                                    f"{doc_version.document_id}/v{doc_version.version}/images"
                                )
                                try:
                                    for image_index, img_info in enumerate(embedded_images, start=1):
                                        try:
                                            picture = _picture_image(img_info, page_images)
                                            img_info.pop("image_data_uri", None)
                                            if picture is None:
                                                img_info["extraction_status"] = "missing_bitmap"
                                                continue

                                            asset_name = f"image-{image_index:04d}.png"
                                            asset_path = asset_dir / asset_name
                                            image_buffer = io.BytesIO()
                                            picture.save(
                                                image_buffer,
                                                format="PNG",
                                                compress_level=3,
                                            )
                                            image_bytes = image_buffer.getvalue()
                                            asset_path.write_bytes(image_bytes)
                                            image_object_key = f"{asset_prefix}/{asset_name}"
                                            storage.upload(
                                                image_object_key,
                                                image_bytes,
                                                content_type="image/png",
                                            )

                                            img_info["img_path"] = str(asset_path)
                                            img_info["image_object_key"] = image_object_key
                                            img_info["parser"] = "docling"
                                            img_info["extraction_status"] = "extracted"

                                            text = sub_loop.run_until_complete(
                                                paddle_engine.ocr_image(picture)
                                            ).strip()
                                            if text:
                                                existing_caption = str(
                                                    img_info.get("caption") or ""
                                                ).strip()
                                                if text.casefold() not in existing_caption.casefold():
                                                    img_info["caption"] = "\n".join(
                                                        part
                                                        for part in (existing_caption, text)
                                                        if part
                                                    )
                                                img_info["ocr_text"] = text
                                                img_info["ocr_parser"] = (
                                                    paddle_engine._last_ocr_backend
                                                    or "paddleocr"
                                                )
                                                sub_ocr_texts.append(
                                                    f"[Page {int(img_info.get('page', 1))}] {text}"
                                                )
                                        except Exception as image_exc:
                                            img_info.pop("image_data_uri", None)
                                            img_info["extraction_status"] = "failed"
                                            img_info["extraction_error"] = str(image_exc)[:300]
                                            logger.warning(
                                                "[Stage1] Failed to extract PDF image %s: %s",
                                                img_info.get("id", image_index),
                                                image_exc,
                                            )
                                finally:
                                    sub_loop.close()
                                    asyncio.set_event_loop(None)

                                if sub_ocr_texts:
                                    sub_text = "\n\n".join(sub_ocr_texts)
                                    full_text += f"\n\n--- Embedded Image Text ---\n{sub_text}"
                                    markdown_text += (
                                        f"\n\n---\n\n"
                                        f"### Embedded Image Text\n\n{sub_text}"
                                    )
                                    logger.info(
                                        f"[Stage1] Sub-OCR extracted "
                                        f"{len(sub_text)} chars from "
                                        f"{len(embedded_images)} images"
                                    )

                                parser_used = (
                                    "docling+"
                                    f"{paddle_engine._last_ocr_backend or 'paddleocr'}"
                                )

                            except Exception as sub_e:
                                logger.warning(
                                    f"[Stage1] PaddleOCR Sub-OCR failed: {sub_e}, "
                                    f"continuing with Docling text only."
                                )

                        elif tmp_path.suffix.lower() == ".docx" and _sub_ocr_available:
                            # ── Position-aware DOCX image OCR ──
                            # Parse the DOCX XML to find images in their correct
                            # paragraph positions and insert OCR text inline.
                            logger.info(f"[Stage1] DOCX inline image OCR (via {_sub_ocr_label}): parsing XML structure...")
                            import zipfile
                            import xml.etree.ElementTree as ET
                            try:
                                with zipfile.ZipFile(tmp_path, "r") as docx_zip:
                                    # 1. Build rId → media filename map from relationships
                                    rid_to_media = {}
                                    try:
                                        rels_xml = docx_zip.read("word/_rels/document.xml.rels")
                                        rels_root = ET.fromstring(rels_xml)
                                        for rel in rels_root:
                                            target = rel.get("Target", "")
                                            if target.startswith("media/"):
                                                rid_to_media[rel.get("Id")] = f"word/{target}"
                                    except Exception:
                                        pass

                                    if not rid_to_media:
                                        logger.info("[Stage1] No image relationships found in DOCX")
                                    else:
                                        logger.info(f"[Stage1] Found {len(rid_to_media)} image refs in DOCX rels")

                                        # 2. Pre-OCR all unique media files
                                        from PIL import Image

                                        if _sub_ocr_label == "paddleocr":
                                            paddle_eng = _sub_ocr_engine
                                            docx_loop = asyncio.new_event_loop()
                                            asyncio.set_event_loop(docx_loop)

                                        media_ocr_cache = {}
                                        for rid, media_path in rid_to_media.items():
                                            if media_path in media_ocr_cache:
                                                continue
                                            try:
                                                img_data = docx_zip.read(media_path)
                                                pil_img = Image.open(io.BytesIO(img_data)).convert("RGB")

                                                if _sub_ocr_label == "paddleocr":
                                                    ocr_text = docx_loop.run_until_complete(
                                                        paddle_eng.ocr_image(pil_img)
                                                    )
                                                    media_ocr_cache[media_path] = ocr_text
                                                else:
                                                    logger.warning(
                                                        f"PaddleOCR not available for DOCX inline image OCR. "
                                                        f"Skipping image: {media_path}"
                                                    )
                                                    media_ocr_cache[media_path] = ""
                                            except Exception as e:
                                                logger.warning(f"Failed to OCR {media_path}: {e}")
                                                media_ocr_cache[media_path] = ""

                                        if _sub_ocr_label == "paddleocr":
                                            docx_loop.close()

                                        # 3. Walk document.xml paragraphs in order
                                        doc_xml = docx_zip.read("word/document.xml")
                                        doc_root = ET.fromstring(doc_xml)

                                        ns = {
                                            "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
                                            "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
                                            "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
                                            "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
                                            "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
                                        }

                                        body = doc_root.find(".//w:body", ns)
                                        if body is None:
                                            body = doc_root

                                        inline_parts = []
                                        img_count = 0

                                        for elem in body:
                                            tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag

                                            if tag == "p":
                                                para_texts = []
                                                for t_elem in elem.iter(f"{{{ns['w']}}}t"):
                                                    if t_elem.text:
                                                        para_texts.append(t_elem.text)
                                                para_str = "".join(para_texts).strip()

                                                drawings = list(elem.iter(f"{{{ns['w']}}}drawing"))
                                                img_texts_in_para = []
                                                for drawing in drawings:
                                                    for blip in drawing.iter(f"{{{ns['a']}}}blip"):
                                                        embed_rid = blip.get(f"{{{ns['r']}}}embed")
                                                        if embed_rid and embed_rid in rid_to_media:
                                                            media_path = rid_to_media[embed_rid]
                                                            ocr_text = media_ocr_cache.get(media_path, "")
                                                            if ocr_text.strip():
                                                                img_count += 1
                                                                img_texts_in_para.append(ocr_text)

                                                if para_str:
                                                    inline_parts.append(para_str)
                                                for it in img_texts_in_para:
                                                    inline_parts.append(f"[Image Text: {it}]")

                                            elif tag == "tbl":
                                                tbl_texts = []
                                                for t_elem in elem.iter(f"{{{ns['w']}}}t"):
                                                    if t_elem.text:
                                                        tbl_texts.append(t_elem.text)
                                                if tbl_texts:
                                                    inline_parts.append(" | ".join(tbl_texts))

                                        if img_count > 0:
                                            rebuilt = "\n\n".join(inline_parts)
                                            full_text = rebuilt
                                            markdown_text = rebuilt
                                            logger.info(
                                                f"[Stage1] DOCX inline OCR ({_sub_ocr_label}): inserted {img_count} "
                                                f"image(s), total {len(full_text)} chars"
                                            )
                                            parser_used = (
                                                "docling+"
                                                f"{paddle_eng._last_ocr_backend or 'paddleocr'}"
                                            )
                                            routing_metadata["sub_ocr_used"] = True
                                        else:
                                            logger.info("[Stage1] DOCX images had no extractable text")

                            except Exception as e:
                                logger.warning(f"[Stage1] Failed DOCX inline image OCR: {e}", exc_info=True)
                        elif (
                            tmp_path.suffix.lower() in {".pptx", ".xlsx"}
                            and _sub_ocr_available
                            and _sub_ocr_label == "paddleocr"
                        ):
                            try:
                                office_asset_dir = (
                                    Path(settings.STORAGE_DIR)
                                    / "extracted_assets"
                                    / str(doc_version.document.workspace_id)
                                    / str(doc_version.document_id)
                                    / f"v{doc_version.version}"
                                )
                                office_asset_prefix = (
                                    f"outputs/{doc_version.document.workspace_id}/"
                                    f"{doc_version.document_id}/v{doc_version.version}/images"
                                )
                                office_media = _extract_office_media_ocr(
                                    tmp_path,
                                    _sub_ocr_engine,
                                    asset_dir=office_asset_dir,
                                    storage=storage,
                                    object_prefix=office_asset_prefix,
                                )
                                if office_media:
                                    office_text = "\n\n".join(
                                        item["text"] for item in office_media if item["text"]
                                    )
                                    if office_text:
                                        full_text += (
                                            "\n\n--- Embedded Image Text ---\n"
                                            f"{office_text}"
                                        )
                                        markdown_text += (
                                            "\n\n---\n\n### Embedded Image Text\n\n"
                                            f"{office_text}"
                                        )
                                    structured_images = structured_json.setdefault("images", [])
                                    for item in office_media:
                                        structured_images.append(
                                            {
                                                "caption": item["text"],
                                                "path": item["path"],
                                                "image_object_key": item.get("image_object_key"),
                                                "page_idx": 0,
                                                "parser": item["parser"],
                                            }
                                        )
                                    parser_used = f"docling+{office_media[0]['parser']}"
                                    routing_metadata["sub_ocr_used"] = True
                                    logger.info(
                                        "[Stage1] Office media OCR extracted %s image(s), %s chars",
                                        len(office_media),
                                        len(office_text),
                                    )
                            except Exception as exc:
                                logger.warning(
                                    "[Stage1] Office embedded image OCR failed: %s",
                                    exc,
                                    exc_info=True,
                                )
                        elif embedded_images and not _sub_ocr_available:
                            logger.warning(
                                f"[Stage1] {len(embedded_images)} embedded images detected "
                                f"but PaddleOCR sub-OCR is not available. Skipping image OCR."
                            )
                        else:
                            if embedded_images and not _sub_ocr_available:
                                logger.info(
                                    f"[Stage1] {len(embedded_images)} images "
                                    f"found but no OCR engine available, skipping sub-OCR"
                                )

                        logger.info(
                            f"[Stage1] Docling OK: {len(full_text)} chars, "
                            f"{page_count} pages"
                        )

                    except ImportError as e:
                        logger.error("Docling not available: %s", e)
                        raise RuntimeError(
                            f"Docling is REQUIRED for {tmp_path.suffix.lower()} files but is not installed: {e}"
                        ) from e
                    except Exception as e:
                        logger.error(f"Docling parsing failed: {e}")
                        raise RuntimeError(
                            f"Docling failed for {tmp_path.name}: {e}"
                        ) from e

                logger.info(f"[Stage1] Parser used: {parser_used}")
                if parser_used and not routing_metadata["routing_decision"]:
                    routing_metadata["routing_decision"] = f"{parser_used}_default"

                # ==========================================================
                #  STAGE 1.5 — Normalize + Quality Gate
                # ==========================================================
                from app.queue.tasks.normalize import (
                    ensure_standalone_image_asset,
                    normalize_parser_output,
                    quality_check,
                )

                structured_json.setdefault(
                    "source_format",
                    config.get("extraction_content_type")
                    or tmp_path.suffix.lower().lstrip("."),
                )
                normalized = normalize_parser_output(
                    parser_used=parser_used or "unknown",
                    full_text=full_text,
                    markdown_text=markdown_text,
                    structured_json=structured_json,
                    page_count=page_count,
                    language=language,
                )
                if (
                    tmp_path.suffix.lower() in IMAGE_EXTENSIONS
                    and doc_version.original_file_key
                ):
                    ensure_standalone_image_asset(
                        normalized,
                        original_file_key=doc_version.original_file_key,
                        mime_type=doc_version.mime_type or "application/octet-stream",
                        filename=tmp_path.name,
                        parser_used=parser_used or "unknown",
                        source_format=structured_json.get("source_format"),
                    )
                full_text = normalized.get("full_text", full_text)
                markdown_text = normalized.get("markdown_text", markdown_text)
                logger.info(
                    f"[Stage1.5] Normalized: {normalized['stats']}"
                )

                quality_ok, quality_reason = quality_check(normalized)
                if not quality_ok:
                    logger.warning(
                        f"[Stage1.5] Quality gate FAILED: {quality_reason}"
                    )
                    update_parent_if_latest(
                        session,
                        doc_version.document,
                        status="FAILED",
                        processing_step=f"Quality check failed: {quality_reason[:200]}",
                    )
                    if job:
                        job.status = JobStatus.ERROR
                        job.error_message = quality_reason
                        job.finished_at = datetime.now(timezone.utc)
                        from app.services.notifications.notification_service import notify_terminal_job_sync
                        notify_terminal_job_sync(session, job)
                    session.commit()
                    return {
                        "status": "failed",
                        "reason": quality_reason,
                    }

                logger.info("[Stage1.5] Quality gate PASSED")

                if settings.STRICT_NEO4J and not settings.ENABLE_RAGANYTHING_PARSING:
                    raise RuntimeError(
                        "STRICT_NEO4J requires ENABLE_RAGANYTHING_PARSING=true"
                    )

                # ==========================================================
                #  STAGE 3 — Store outputs & queue Vector Indexing
                # ==========================================================
                
                logger.info(f"[Stage3] Final parsed text length: {len(full_text)} chars (Document layout: {parser_used})")
                if len(full_text) < 100:
                    logger.warning(f"[Stage3] Extremely short or empty extracted text: {full_text!r}")
                    
                if job:
                    job.step = "storing"
                    job.progress = 70
                    session.commit()
                update_doc_progress(
                    session, doc_version.document, 70, "Storing outputs..."
                )

                workspace_id = (
                    str(doc_version.document.workspace_id)
                    if doc_version.document
                    else "unknown"
                )
                doc_id = str(doc_version.document_id)
                version = doc_version.version

                # Store extracted text
                text_key = f"outputs/{workspace_id}/{doc_id}/v{version}/text.txt"
                storage.upload(
                    text_key,
                    full_text.encode("utf-8"),
                    content_type="text/plain",
                )

                update_doc_progress(
                    session, doc_version.document, 80, "Saving markdown..."
                )

                # Store markdown
                md_key = f"outputs/{workspace_id}/{doc_id}/v{version}/content.md"
                storage.upload(
                    md_key,
                    markdown_text.encode("utf-8"),
                    content_type="text/markdown",
                )

                # Store structured JSON (with canonical content_list for enrichment)
                import json

                json_key = f"outputs/{workspace_id}/{doc_id}/v{version}/structured.json"
                structured_json["parser_used"] = parser_used
                structured_json["routing"] = routing_metadata
                structured_json["content_list"] = normalized.get("content_list", [])
                structured_json["detected_language"] = normalized.get("language", language)
                structured_json["normalize_stats"] = normalized.get("stats", {})

                def _json_default(obj):
                    """Handle non-serializable types from DoclingDocument."""
                    import datetime
                    if isinstance(obj, (datetime.datetime, datetime.date)):
                        return obj.isoformat()
                    if hasattr(obj, '__str__'):
                        return str(obj)
                    return None

                storage.upload(
                    json_key,
                    json.dumps(structured_json, default=_json_default, ensure_ascii=False).encode("utf-8"),
                    content_type="application/json",
                )

                update_doc_progress(
                    session, doc_version.document, 90, "Finalizing..."
                )

                # Update document version
                doc_version.extracted_text_key = text_key
                doc_version.extracted_md_key = md_key
                doc_version.structured_json_key = json_key
                doc_version.page_count = page_count
                doc_version.language_detected = normalized.get("language", language)
                doc_version.parser = parser_used or doc_version.parser
                doc_version.parse_method = _resolve_parse_method(
                    parser_used,
                    tmp_path.suffix,
                    config.get("parse_method"),
                )

                # Queue INDEX job (Stage 3 — Vector Indexing)
                index_job = Job(
                    workspace_id=(
                        doc_version.document.workspace_id
                        if doc_version.document
                        else None
                    ),
                    document_version_id=doc_version.id,
                    type=JobType.INDEX,
                    status=JobStatus.QUEUED,
                    config_json=config,
                )
                session.add(index_job)

                if settings.ENABLE_NATIVE_MULTIMODAL_RAG:
                    from app.services.documents.multimodal_index_service import (
                        ensure_index_capability,
                    )

                    ensure_index_capability(
                        session,
                        doc_version.id,
                        "graph",
                        "pending"
                        if settings.ENABLE_RAGANYTHING_PARSING
                        else "not_applicable",
                    )

                # Queue ENRICHMENT job (async, parallel with INDEX)
                enrichment_job = None
                if settings.ENABLE_RAGANYTHING_PARSING and full_text.strip():
                    enrichment_job = Job(
                        workspace_id=(
                            doc_version.document.workspace_id
                            if doc_version.document
                            else None
                        ),
                        document_version_id=doc_version.id,
                        type=JobType.ENRICHMENT,
                        status=JobStatus.QUEUED,
                        config_json=config,
                    )
                    session.add(enrichment_job)

                update_parent_if_latest(
                    session,
                    doc_version.document,
                    processing_progress=95,
                    processing_step="Queueing for Indexing...",
                )

                session.commit()

                # Dispatch the Index task
                try:
                    from app.queue.tasks.index import process_index

                    index_result = process_index.apply_async(
                        args=[str(index_job.id), str(doc_version.id), config],
                        task_id=f"ingestion-{index_job.id}-1",
                    )
                    index_job.celery_task_id = index_result.id
                    index_job.step = "dispatched"
                    index_job.runtime_metadata_json = {
                        "dispatch_attempt": 1,
                        "last_dispatched_at": datetime.now(timezone.utc).isoformat(),
                    }
                    session.commit()
                    logger.info(f"[Stage3] Queued INDEX job {index_job.id}")
                except Exception as e:
                    logger.warning(f"[Stage3] INDEX job is waiting for redispatch: {e}")
                    index_job.status = JobStatus.QUEUED
                    index_job.step = "dispatch_pending"
                    index_job.error_message = None
                    index_job.runtime_metadata_json = {
                        "dispatch_attempt": 1,
                        "last_dispatch_error": str(e)[:1000],
                        "last_dispatch_error_at": datetime.now(timezone.utc).isoformat(),
                    }
                    session.commit()

                # Dispatch the Enrichment task (async, separate worker)
                if enrichment_job:
                    try:
                        from app.queue.tasks.enrichment import process_enrichment

                        enrichment_result = process_enrichment.apply_async(
                            args=[str(enrichment_job.id), str(doc_version.id), config],
                            task_id=f"ingestion-{enrichment_job.id}-1",
                        )
                        enrichment_job.celery_task_id = enrichment_result.id
                        enrichment_job.step = "dispatched"
                        enrichment_job.runtime_metadata_json = {
                            "dispatch_attempt": 1,
                            "last_dispatched_at": datetime.now(timezone.utc).isoformat(),
                        }
                        session.commit()
                        logger.info(
                            f"[Stage3] Queued ENRICHMENT job {enrichment_job.id}"
                        )
                    except Exception as e:
                        logger.warning(
                            f"[Stage3] ENRICHMENT job is waiting for redispatch: {e}"
                        )
                        enrichment_job.status = JobStatus.QUEUED
                        enrichment_job.step = "dispatch_pending"
                        enrichment_job.error_message = None
                        enrichment_job.runtime_metadata_json = {
                            "dispatch_attempt": 1,
                            "last_dispatch_error": str(e)[:1000],
                            "last_dispatch_error_at": datetime.now(timezone.utc).isoformat(),
                        }
                        session.commit()
                else:
                    if not settings.ENABLE_RAGANYTHING_PARSING:
                        logger.info(
                            "[Stage3] Enrichment skipped "
                            "(ENABLE_RAGANYTHING_PARSING=false)"
                        )

                # Mark OCR job as done
                if job:
                    job.status = JobStatus.DONE
                    job.step = "completed"
                    job.progress = 100
                    job.error_message = None
                    job.finished_at = datetime.now(timezone.utc)
                    session.commit()

                logger.info(
                    f"[SuperRAG] OCR job {job_id} completed — "
                    f"parser={parser_used}, "
                    f"enrichment={'queued' if enrichment_job else 'skipped'}"
                )
                return {"status": "success", "job_id": job_id, "parser": parser_used}

            finally:
                # Cleanup temp file
                try:
                    tmp_path.unlink()
                except Exception:
                    pass

    except Exception as e:
        logger.error(f"[SuperRAG] OCR job {job_id} failed: {e}", exc_info=True)

        terminal_failure = isinstance(
            e,
            (NonRetryableOCRTaskError, SoftTimeLimitExceeded),
        ) or self.request.retries >= self.max_retries

        # Keep transient failures in RETRYING; expose FAILED only when no later
        # attempt can repair the document.
        try:
            with _get_sync_session() as session:
                job = session.execute(
                    select(Job).where(Job.id == UUID(job_id))
                ).scalar_one_or_none()
                if job:
                    job.status = (
                        JobStatus.ERROR if terminal_failure else JobStatus.RETRYING
                    )
                    job.error_message = str(e)
                    job.finished_at = (
                        datetime.now(timezone.utc) if terminal_failure else None
                    )
                    if terminal_failure:
                        from app.services.notifications.notification_service import notify_terminal_job_sync
                        notify_terminal_job_sync(session, job)
                    session.commit()

                # Also mark document as FAILED
                dv = session.execute(
                    select(DocumentVersion)
                    .options(joinedload(DocumentVersion.document))
                    .where(DocumentVersion.id == UUID(document_version_id))
                ).unique().scalar_one_or_none()
                if (
                    dv
                    and dv.document
                    and dv.document.status not in {"CANCELED", "DELETED"}
                ):
                    prior_index_exists = bool(
                        session.execute(
                            select(Chunk.id)
                            .join(
                                DocumentVersion,
                                Chunk.document_version_id == DocumentVersion.id,
                            )
                            .where(
                                DocumentVersion.document_id == dv.document_id,
                                DocumentVersion.id != dv.id,
                            )
                            .limit(1)
                        ).scalar_one_or_none()
                    )
                    if terminal_failure:
                        values = {"processing_step": f"Error: {str(e)[:200]}"}
                        if not prior_index_exists:
                            values["status"] = "FAILED"
                        update_parent_if_latest(session, dv.document, **values)
                    else:
                        values = {"processing_step": "Retrying document extraction..."}
                        if not prior_index_exists:
                            values["status"] = "INDEXING"
                        update_parent_if_latest(session, dv.document, **values)
                    session.commit()
        except Exception:
            pass

        # Do not retry deterministic failures. Retrying these only blocks the OCR
        # queue and delays valid uploads behind stale failed jobs.
        if terminal_failure:
            raise e

        # Retry transient infrastructure/parser failures.
        raise self.retry(exc=e)
