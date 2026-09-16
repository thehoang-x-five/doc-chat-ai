"""
PaddleOCR Engine — CPU-optimized OCR for images and scanned documents.

Uses PaddleOCR PP-OCRv5 for text detection/recognition and PPStructureV3
for full layout analysis with Markdown output.

Two modes:
  1. OCR Mode   (PaddleOCR)      → Fast text-only OCR (~1-2s/page CPU)
  2. Structure Mode (PPStructureV3) → Layout + Table + Formula → Markdown (~5-10s/page CPU)
"""
import asyncio
import csv
import difflib
import io
import logging
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Availability check (mirrors surya_engine.py pattern)
# ---------------------------------------------------------------------------
PADDLEOCR_AVAILABLE = False
try:
    import paddleocr  # noqa: F401
    PADDLEOCR_AVAILABLE = True
except ImportError:
    logger.info("paddleocr not installed — PaddleOCR engine unavailable")

# Extensions that should be routed to PaddleOCR for vision OCR
PADDLEOCR_IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".tiff", ".tif", ".bmp", ".gif",
}


def should_use_paddleocr(file_path: Path, config: dict = None) -> bool:
    """
    Determine whether PaddleOCREngine should handle this file.

    Rules:
    1. Image files (.jpg, .png, .webp, .tiff, .bmp) → Always PaddleOCR
    2. If config explicitly sets parser="paddleocr" → PaddleOCR
    3. If config marks PDF as scanned → PaddleOCR
    4. If USE_PADDLEOCR_FOR_PDF env is set and file is PDF → PaddleOCR
    5. Otherwise → False (let Docling handle)

    Args:
        file_path: Path to the input file
        config: Optional processing config dict

    Returns:
        True if PaddleOCREngine should handle this file
    """
    if not PADDLEOCR_AVAILABLE:
        return False

    ext = file_path.suffix.lower()
    config = config or {}

    # Rule 1: Image files always use PaddleOCR
    if ext in PADDLEOCR_IMAGE_EXTENSIONS:
        return True

    # Rule 2: Explicit parser request
    if config.get("parser") == "paddleocr":
        return True

    # Rule 3: Routed scanned PDF
    if ext == ".pdf" and config.get("pdf_content_type") == "scanned":
        return True

    # Rule 4: Environment variable for PDF
    import os
    if ext == ".pdf" and os.environ.get(
        "USE_PADDLEOCR_FOR_PDF", ""
    ).lower() in ("true", "1", "yes"):
        return True

    return False


class PaddleOCREngine:
    """
    OCR engine wrapping PaddleOCR PP-OCRv5 and PPStructureV3.

    Supports two modes:
    - OCR mode:       Quick text detection + recognition (for inline images)
    - Structure mode: Full layout analysis → Markdown output (for full pages)

    Both modes are lazy-initialized to avoid loading models until needed.
    """

    def __init__(self):
        self._ocr = None          # PaddleOCR instance (lightweight text-only)
        self._structure = None     # PPStructureV3 instance (full layout)
        self._initialized_mode: Optional[str] = None
        self._last_ocr_backend: Optional[str] = None
        self._last_ocr_confidence: Optional[float] = None
        self._last_ocr_languages: Optional[str] = None
        self._last_ocr_vertical_coverage: Optional[float] = None
        self._ocr_language_hint = "auto"

    def _ensure_initialized(self, mode: str = "structure") -> None:
        """
        Lazy-initialize the requested PaddleOCR pipeline.

        Args:
            mode: "ocr" for text-only, "structure" for full layout analysis
        """
        if mode == "ocr" and self._ocr is not None:
            return
        if mode == "structure" and self._structure is not None:
            return

        if not PADDLEOCR_AVAILABLE:
            raise RuntimeError(
                "paddleocr is not installed. "
                "Add 'paddleocr>=3.0.0' to requirements-extra.txt"
            )

        t0 = time.time()

        if mode == "ocr":
            from paddleocr import PaddleOCR
            logger.info("[PaddleOCR] Initializing OCR mode (PP-OCRv5)...")
            self._ocr = PaddleOCR(
                text_detection_model_name="PP-OCRv5_mobile_det",
                text_recognition_model_name="latin_PP-OCRv5_mobile_rec",
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_textline_orientation=False,
                enable_mkldnn=False,
                text_det_limit_side_len=1400,
            )
            logger.info(
                f"[PaddleOCR] OCR mode ready in {time.time() - t0:.1f}s"
            )

        elif mode == "structure":
            from paddleocr import PPStructureV3
            logger.info(
                "[PaddleOCR] Initializing Structure mode (PPStructureV3)..."
            )
            self._structure = PPStructureV3(
                lang="vi",
                ocr_version="PP-OCRv5",
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_textline_orientation=True,
                use_seal_recognition=False,
                use_table_recognition=True,
                use_formula_recognition=True,
                use_chart_recognition=False,
                use_region_detection=False,
            )
            logger.info(
                f"[PaddleOCR] Structure mode ready in {time.time() - t0:.1f}s"
            )

        self._initialized_mode = mode

    # ------------------------------------------------------------------
    # Public API: Full document processing (Structure mode)
    # ------------------------------------------------------------------
    async def process_document(
        self,
        job_id: str,
        file_path: Path,
        settings_dict: dict = None,
    ) -> Dict[str, Any]:
        """
        Process a full document using PPStructureV3 (layout analysis → Markdown).

        Returns a dict matching the SuryaEngine output format:
        {
            "result": {
                "fullText": "...",
                "markdownText": "...",
                "structured": {...},
                "meta": {"pageCount": N, "language": "vi", "parser": "paddleocr"}
            }
        }

        Args:
            job_id: Job UUID string for logging
            file_path: Path to the input file (image or PDF)
            settings_dict: Optional settings (language, etc.)
        """
        settings_dict = settings_dict or {}
        self._ocr_language_hint = str(settings_dict.get("language") or "auto").lower()
        loop = asyncio.get_event_loop()

        if file_path.suffix.lower() in PADDLEOCR_IMAGE_EXTENSIONS:
            t0 = time.time()
            full_text = await loop.run_in_executor(
                None, self._predict_ocr, str(file_path)
            )
            full_text = full_text.strip()
            elapsed = time.time() - t0
            logger.info(
                "[PaddleOCR] Image OCR done: %s chars in %.1fs",
                len(full_text),
                elapsed,
            )
            return {
                "result": {
                    "fullText": full_text,
                    "markdownText": full_text,
                    "structured": {
                        "pages": [
                            {
                                "page": 1,
                                "page_idx": 0,
                                "text": full_text,
                                "markdown": full_text,
                                "blocks": [
                                    {
                                        "type": "text",
                                        "text": full_text,
                                        "page_idx": 0,
                                        "parser": self._last_ocr_backend or "paddleocr",
                                        "confidence": self._last_ocr_confidence,
                                    }
                                ] if full_text else [],
                            }
                        ]
                    },
                    "meta": {
                        "pageCount": 1,
                        "language": self._detected_language(),
                        "parser": self._last_ocr_backend or "paddleocr",
                        "parse_method": (
                            f"tesseract_{self._last_ocr_languages or 'vie_eng'}"
                            if self._last_ocr_backend == "tesseract"
                            else "pp_ocrv5_mobile"
                        ),
                        "elapsed_seconds": round(elapsed, 2),
                    },
                }
            }

        if (
            file_path.suffix.lower() == ".pdf"
            and os.getenv("SCANNED_PDF_OCR_MODE", "tesseract").lower() != "structure"
        ):
            return await loop.run_in_executor(
                None,
                self._predict_scanned_pdf,
                file_path,
                settings_dict,
            )

        # Initialize in thread pool to avoid blocking the event loop
        await loop.run_in_executor(
            None, self._ensure_initialized, "structure"
        )

        t0 = time.time()
        logger.info(f"[PaddleOCR] Processing {file_path.name} (structure mode)")

        # Run PPStructureV3 prediction in thread pool
        results = await loop.run_in_executor(
            None, self._predict_structure, str(file_path)
        )

        # Extract markdown from results
        markdown_pages = []
        full_text_pages = []
        structured_data = {"pages": [], "images": []}

        for page_idx, result in enumerate(results):
            # PPStructureV3 result has .markdown attribute with .text
            page_md = ""
            if hasattr(result, "markdown") and result.markdown:
                page_md = getattr(result.markdown, "text", "")

            # Fallback: extract from text_contents if markdown is empty
            if not page_md and hasattr(result, "text_contents"):
                page_md = "\n".join(
                    getattr(tc, "text", str(tc))
                    for tc in result.text_contents
                    if tc
                )

            markdown_pages.append(page_md)

            # Plain text version (strip markdown syntax)
            plain = page_md
            for ch in ("#", "*", "_", "`", "~", "|", "-"):
                plain = plain.replace(ch, "")
            full_text_pages.append(plain.strip())

            # Collect structured layout info
            page_data = {
                "page": page_idx + 1,
                "page_idx": page_idx,
                "text": plain.strip(),
                "markdown": page_md,
                "blocks": [],
            }
            if hasattr(result, "layout") and result.layout:
                for block in result.layout:
                    if isinstance(block, dict):
                        block_type = block.get("label") or block.get("type") or "unknown"
                        block_bbox = block.get("bbox")
                        block_text = block.get("text") or block.get("content") or ""
                    else:
                        block_type = getattr(block, "label", "unknown")
                        block_bbox = getattr(block, "bbox", None)
                        block_text = (
                            getattr(block, "text", None)
                            or getattr(block, "content", None)
                            or ""
                        )
                    block_info = {
                        "type": str(block_type),
                        "bbox": block_bbox,
                        "text": str(block_text),
                    }
                    page_data["blocks"].append(block_info)

                    # Track image blocks for potential sub-OCR
                    if block_info["type"] == "image":
                        structured_data["images"].append({
                            "page": page_idx + 1,
                            "bbox": block_info["bbox"],
                        })

            structured_data["pages"].append(page_data)

        # Concatenate pages
        full_text = "\n\n".join(full_text_pages)
        markdown_text = "\n\n---\n\n".join(markdown_pages)

        # Try using the official concatenation method if available
        if self._structure and markdown_pages:
            try:
                markdown_text = self._structure.concatenate_markdown_pages(
                    markdown_pages
                )
            except Exception:
                pass  # Fall back to manual join above

        elapsed = time.time() - t0
        page_count = len(results) or 1
        logger.info(
            f"[PaddleOCR] Done: {len(full_text)} chars, "
            f"{page_count} pages in {elapsed:.1f}s "
            f"({elapsed / page_count:.1f}s/page)"
        )

        return {
            "result": {
                "fullText": full_text,
                "markdownText": markdown_text,
                "structured": structured_data,
                "meta": {
                    "pageCount": page_count,
                    "language": settings_dict.get("language", "vi"),
                    "parser": "paddleocr",
                    "elapsed_seconds": round(elapsed, 2),
                },
            }
        }

    def _predict_scanned_pdf(
        self,
        file_path: Path,
        settings_dict: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Render and OCR a scanned PDF page-by-page without heavy table models."""
        import fitz
        from PIL import Image as PILImage

        started = time.time()
        pages: List[Dict[str, Any]] = []
        render_dpi = max(144, int(os.getenv("SCANNED_PDF_RENDER_DPI", "300")))
        render_scale = render_dpi / 72.0
        with fitz.open(str(file_path)) as document:
            for page_idx, page in enumerate(document):
                pixmap = page.get_pixmap(
                    matrix=fitz.Matrix(render_scale, render_scale),
                    alpha=False,
                )
                page_image = PILImage.frombytes(
                    "RGB",
                    (pixmap.width, pixmap.height),
                    pixmap.samples,
                )
                page_text = self._predict_ocr(page_image).strip()
                page_confidence = self._last_ocr_confidence
                # In auto mode, detect once from the first useful page. This
                # avoids paying for two OCR passes on every Vietnamese page.
                if page_text and self._ocr_language_hint == "auto":
                    self._ocr_language_hint = (
                        "vi" if self._last_ocr_languages == "vie" else "en"
                    )
                pages.append(
                    {
                        "page": page_idx + 1,
                        "page_idx": page_idx,
                        "text": page_text,
                        "markdown": page_text,
                        "blocks": [
                            {
                                "type": "text",
                                "text": page_text,
                                "page_idx": page_idx,
                                "parser": self._last_ocr_backend or "tesseract",
                                "confidence": page_confidence,
                            }
                        ]
                        if page_text
                        else [],
                    }
                )

        full_text = "\n\n".join(page["text"] for page in pages if page["text"])
        markdown_text = "\n\n---\n\n".join(
            page["markdown"] for page in pages if page["markdown"]
        )
        elapsed = time.time() - started
        parser = self._last_ocr_backend or "tesseract"
        logger.info(
            "[OCR] Scanned PDF done: %s pages, %s chars in %.1fs",
            len(pages),
            len(full_text),
            elapsed,
        )
        return {
            "result": {
                "fullText": full_text,
                "markdownText": markdown_text,
                "structured": {"pages": pages, "images": []},
                "meta": {
                    "pageCount": len(pages) or 1,
                    "language": self._detected_language(),
                    "parser": parser,
                    "parse_method": (
                        f"tesseract_pdf_{self._last_ocr_languages or 'vie_eng'}"
                        if parser == "tesseract"
                        else "pp_ocrv5_mobile_pdf"
                    ),
                    "elapsed_seconds": round(elapsed, 2),
                },
            }
        }

    def _predict_structure(self, file_path: str) -> list:
        """Run PPStructureV3 prediction (synchronous, called in executor)."""
        return self._structure.predict(file_path)

    # ------------------------------------------------------------------
    # Public API: Quick OCR for a single image (OCR mode)
    # ------------------------------------------------------------------
    async def ocr_image(self, image) -> str:
        """
        Run quick text-only OCR on a single PIL Image.

        Args:
            image: PIL.Image.Image or file path string

        Returns:
            Extracted text as a single string
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, self._predict_ocr, image
        )
        return result

    def _predict_ocr(self, image) -> str:
        """Run Vietnamese-aware Tesseract OCR, then fall back to PaddleOCR."""
        self._last_ocr_confidence = None
        try:
            languages = self._languages_for_hint(self._ocr_language_hint)
            text = self._predict_tesseract(image, languages=languages)
            if languages == "vie+eng" and self._looks_vietnamese(text):
                vietnamese_text = self._predict_tesseract(image, languages="vie")
                if vietnamese_text.strip():
                    text = vietnamese_text
            if text.strip():
                self._last_ocr_backend = "tesseract"
                return text
        except Exception as exc:
            logger.warning("[OCR] Tesseract vie+eng failed, using PaddleOCR: %s", exc)

        self._ensure_initialized("ocr")
        text = self._predict_paddleocr(image)
        self._last_ocr_backend = "paddleocr"
        return text

    def _predict_tesseract(
        self,
        image,
        languages: Optional[str] = None,
        *,
        psm_override: Optional[str] = None,
        allow_tail_recovery: bool = True,
    ) -> str:
        """Run Tesseract with Vietnamese and English dictionaries."""
        from PIL import Image as PILImage, ImageOps

        temporary_path: Optional[str] = None
        if isinstance(image, (str, Path)):
            with PILImage.open(str(image)) as opened:
                prepared = ImageOps.exif_transpose(opened).convert("RGB")
        elif isinstance(image, PILImage.Image):
            prepared = ImageOps.exif_transpose(image).convert("RGB")
        else:
            import numpy as np

            if not isinstance(image, np.ndarray):
                raise TypeError(f"Unsupported image type: {type(image)}")
            prepared = PILImage.fromarray(image).convert("RGB")

        # Low-contrast phone scans can be almost invisible to Tesseract in RGB
        # even though the page is readable to a person. Normalize luminance
        # before resizing so blue/gray paper backgrounds do not dominate OCR.
        prepared = ImageOps.autocontrast(
            ImageOps.grayscale(prepared),
            cutoff=1,
        )

        # Keep ordinary A4 scans at their source resolution. The old 2400px
        # cap blurred Vietnamese tone marks on otherwise readable pages.
        max_side = max(1600, int(os.getenv("TESSERACT_IMAGE_MAX_SIDE", "4200")))
        if max(prepared.size) > max_side:
            prepared.thumbnail((max_side, max_side), PILImage.Resampling.LANCZOS)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as handle:
            temporary_path = handle.name
        prepared.save(temporary_path, format="PNG", optimize=True)
        image_path = temporary_path

        try:
            configured_psm = os.getenv("TESSERACT_OCR_PSM")
            psm = psm_override or configured_psm or (
                "4" if prepared.height >= prepared.width * 1.15 else "6"
            )
            result = subprocess.run(
                [
                    "tesseract",
                    image_path,
                    "stdout",
                    "-l",
                    languages or os.getenv("TESSERACT_OCR_LANGUAGES", "vie+eng"),
                    "--psm",
                    psm,
                    "--dpi",
                    os.getenv("TESSERACT_OCR_DPI", "300"),
                    "-c",
                    "preserve_interword_spaces=1",
                    "tsv",
                ],
                capture_output=True,
                text=True,
                timeout=max(30, int(os.getenv("TESSERACT_OCR_TIMEOUT_SECONDS", "180"))),
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError((result.stderr or "Tesseract failed").strip()[:500])
            output = result.stdout or ""
            text, confidence = self._parse_tesseract_tsv(output)
            vertical_coverage = self._tesseract_vertical_coverage(
                output,
                prepared.height,
            )
            self._last_ocr_confidence = confidence
            self._last_ocr_vertical_coverage = vertical_coverage
            self._last_ocr_languages = (
                languages or os.getenv("TESSERACT_OCR_LANGUAGES", "vie+eng")
            )

            recovery_threshold = float(
                os.getenv("TESSERACT_TAIL_COVERAGE_THRESHOLD", "0.78")
            )
            should_recover_tail = (
                allow_tail_recovery
                and psm == "4"
                and prepared.height >= 1200
                and prepared.height >= prepared.width * 1.15
                and vertical_coverage is not None
                and vertical_coverage < recovery_threshold
            )
            if should_recover_tail:
                base_confidence = confidence
                base_coverage = vertical_coverage
                top = int(prepared.height * 0.45)
                bottom = int(prepared.height * 0.90)
                tail_image = prepared.crop((0, top, prepared.width, bottom))
                tail_text = self._predict_tesseract(
                    tail_image,
                    languages=self._last_ocr_languages,
                    psm_override="6",
                    allow_tail_recovery=False,
                )
                tail_confidence = self._last_ocr_confidence
                tail_coverage = self._last_ocr_vertical_coverage
                merged = self._merge_ocr_tail(text, tail_text)
                confidence_is_usable = (
                    tail_confidence is None
                    or base_confidence is None
                    or tail_confidence >= base_confidence - 0.08
                )
                if confidence_is_usable and len(merged) >= len(text) + 20:
                    text = merged
                    if base_confidence is not None and tail_confidence is not None:
                        self._last_ocr_confidence = (
                            base_confidence + tail_confidence
                        ) / 2
                    absolute_tail_coverage = (
                        top + (tail_coverage or 0.0) * (bottom - top)
                    ) / prepared.height
                    self._last_ocr_vertical_coverage = max(
                        base_coverage,
                        absolute_tail_coverage,
                    )
                else:
                    self._last_ocr_confidence = base_confidence
                    self._last_ocr_vertical_coverage = base_coverage
            return text
        finally:
            if temporary_path:
                Path(temporary_path).unlink(missing_ok=True)

    @staticmethod
    def _languages_for_hint(language_hint: str) -> str:
        configured = os.getenv("TESSERACT_OCR_LANGUAGES")
        if configured:
            return configured
        normalized = str(language_hint or "auto").lower()
        if normalized in {"vi", "vie", "vietnamese"}:
            return "vie"
        if normalized in {"en", "eng", "english"}:
            return "eng"
        return "vie+eng"

    @staticmethod
    def _looks_vietnamese(text: str) -> bool:
        vietnamese_marks = set(
            "ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệ"
            "íìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ"
        )
        lowered = str(text or "").lower()
        marked = sum(char in vietnamese_marks for char in lowered)
        letters = sum(char.isalpha() for char in lowered)
        return marked >= 3 and marked / max(letters, 1) >= 0.005

    def _detected_language(self) -> str:
        if self._last_ocr_languages == "vie":
            return "vi"
        if self._last_ocr_languages == "eng":
            return "en"
        return str(self._ocr_language_hint or "auto")

    @staticmethod
    def _tesseract_vertical_coverage(
        output: str,
        image_height: int,
    ) -> Optional[float]:
        """Return the last reliable text position, ignoring scanner footers."""
        if image_height <= 0:
            return None
        reader = csv.DictReader(io.StringIO(output), delimiter="\t")
        if not reader.fieldnames or not {"text", "top", "height"}.issubset(
            reader.fieldnames
        ):
            return None

        bottoms: List[int] = []
        for row in reader:
            word = str(row.get("text") or "").strip()
            if not word or "scanner" in word.casefold():
                continue
            try:
                confidence = float(row.get("conf", "-1"))
                if confidence < 50:
                    continue
                bottoms.append(int(row.get("top") or 0) + int(row.get("height") or 0))
            except (TypeError, ValueError):
                continue
        if not bottoms:
            return None
        return min(1.0, max(bottoms) / image_height)

    @staticmethod
    def _merge_ocr_tail(base_text: str, tail_text: str) -> str:
        """Replace an incomplete OCR tail at the strongest overlapping line."""
        base_lines = [line.strip() for line in str(base_text or "").splitlines()]
        tail_lines = [line.strip() for line in str(tail_text or "").splitlines()]
        if not base_lines or not tail_lines:
            return base_text

        def canonical(line: str) -> str:
            return " ".join(
                "".join(char for char in line.casefold() if char.isalnum() or char.isspace()).split()
            )

        base_start = max(0, len(base_lines) // 2)
        tail_limit = max(1, len(tail_lines) // 2)
        best: Optional[tuple[float, int, int]] = None
        for base_index in range(base_start, len(base_lines)):
            left = canonical(base_lines[base_index])
            if len(left) < 12:
                continue
            for tail_index in range(tail_limit):
                right = canonical(tail_lines[tail_index])
                if len(right) < 12:
                    continue
                ratio = difflib.SequenceMatcher(None, left, right).ratio()
                if ratio < 0.72:
                    continue
                candidate = (ratio + min(len(left), len(right)) / 1000.0, base_index, tail_index)
                if best is None or candidate > best:
                    best = candidate

        if best is None:
            return base_text
        _, base_index, tail_index = best
        merged_lines = base_lines[:base_index] + tail_lines[tail_index:]
        return "\n".join(merged_lines).strip()

    @staticmethod
    def _parse_tesseract_tsv(output: str) -> tuple[str, Optional[float]]:
        """Rebuild paragraphs and expose mean word confidence in the 0..1 range."""
        reader = csv.DictReader(io.StringIO(output), delimiter="\t")
        if not reader.fieldnames or "text" not in reader.fieldnames:
            # Keep test doubles and custom Tesseract wrappers compatible.
            return output.strip(), None

        paragraphs: Dict[tuple, Dict[tuple, List[str]]] = {}
        confidences: List[float] = []
        for row in reader:
            word = str(row.get("text") or "").strip()
            if not word:
                continue
            paragraph_key = (
                row.get("page_num"),
                row.get("block_num"),
                row.get("par_num"),
            )
            line_key = (*paragraph_key, row.get("line_num"))
            paragraphs.setdefault(paragraph_key, {}).setdefault(line_key, []).append(word)
            try:
                score = float(row.get("conf", "-1"))
                if score >= 0:
                    confidences.append(score)
            except (TypeError, ValueError):
                pass

        text = "\n\n".join(
            "\n".join(" ".join(words) for words in lines.values())
            for lines in paragraphs.values()
            if lines
        ).strip()
        confidence = (
            sum(confidences) / len(confidences) / 100.0
            if confidences
            else None
        )
        return text, confidence

    def _predict_paddleocr(self, image) -> str:
        """Run PaddleOCR text-only prediction (synchronous)."""
        import numpy as np
        from PIL import Image as PILImage

        # Convert PIL Image to numpy array if needed
        if isinstance(image, PILImage.Image):
            img_array = np.array(image)
        elif isinstance(image, str):
            image_path = Path(image)
            if image_path.exists() and image_path.suffix.lower() in PADDLEOCR_IMAGE_EXTENSIONS:
                import os
                from PIL import ImageOps

                max_side = max(640, int(os.getenv("PADDLEOCR_IMAGE_MAX_SIDE", "1400")))
                with PILImage.open(image_path) as opened:
                    prepared = ImageOps.exif_transpose(opened).convert("RGB")
                    prepared.thumbnail(
                        (max_side, max_side),
                        PILImage.Resampling.LANCZOS,
                    )
                    img_array = np.array(prepared)
            else:
                img_array = image
        elif isinstance(image, np.ndarray):
            img_array = image
        else:
            logger.warning(f"[PaddleOCR] Unsupported image type: {type(image)}")
            return ""

        try:
            results = self._ocr.predict(img_array)
            all_text = []
            for result in results:
                if hasattr(result, "get"):
                    all_text.extend(result.get("rec_texts") or [])
                elif hasattr(result, "rec_texts"):
                    all_text.extend(result.rec_texts or [])
                elif hasattr(result, "text"):
                    all_text.append(result.text)
            return "\n".join(all_text)
        except Exception as e:
            logger.error(f"[PaddleOCR] OCR prediction failed: {e}")
            raise RuntimeError(f"PaddleOCR image inference failed: {e}") from e

    # ------------------------------------------------------------------
    # Public API: Process image crops (replaces Surya's process_crops)
    # ------------------------------------------------------------------
    async def process_crops(
        self,
        crops: List[Dict[str, Any]],
        page_image,
    ) -> str:
        """
        OCR cropped regions from a page image.
        Drop-in replacement for SuryaEngine.process_crops().

        Args:
            crops: List of dicts with "bbox" key [x1, y1, x2, y2]
            page_image: PIL Image of the full page

        Returns:
            Concatenated OCR text from all crops
        """
        if not crops:
            return ""

        all_text = []
        for crop_info in crops:
            bbox = crop_info.get("bbox", [])
            if len(bbox) < 4:
                continue

            try:
                x1, y1, x2, y2 = [int(v) for v in bbox[:4]]
                cropped = page_image.crop((x1, y1, x2, y2))

                if cropped.size[0] < 10 or cropped.size[1] < 10:
                    continue

                text = await self.ocr_image(cropped.convert("RGB"))
                if text.strip():
                    all_text.append(text)

            except Exception as e:
                logger.warning(f"[PaddleOCR] Failed to process crop: {e}")
                continue

        return "\n".join(all_text)
