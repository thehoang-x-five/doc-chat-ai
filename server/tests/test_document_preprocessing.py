"""Contract tests for Clean -> Normalize -> Structure -> Chunk."""
import asyncio
import time
import unicodedata
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.queue.tasks.normalize import (
    ensure_standalone_image_asset,
    normalize_parser_output,
    quality_check,
)
from app.queue.tasks.ocr import (
    DIRECT_TEXT_EXTENSIONS,
    DOCLING_EXTENSIONS,
    IMAGE_EXTENSIONS,
    MEDIA_EXTENSIONS,
    _resolve_parse_method,
    _extract_direct_text,
    _parse_csv_document,
    _extract_office_media_ocr,
    _merge_pdf_image_regions,
    _persist_scanned_pdf_page_assets,
    _picture_image,
    _transcribe_media_file,
    _transcribe_media_file_with_groq,
)
from app.queue.tasks.enrichment import _materialize_image_assets
from app.core.engines.ocr import DocumentEngine
from app.core.engines.paddleocr_engine import (
    PADDLEOCR_IMAGE_EXTENSIONS,
    PaddleOCREngine,
)
from app.services.core.rag.utils import convert_to_response
from app.services.core.retriever_service import RetrievalResult, RetrieverService
from app.services.documents.chunking_service import ChunkingService
from app.services.documents.document_cleaner import DocumentCleaner
from app.services.documents.document_service import DocumentService
from app.services.documents.source_extraction_service import SourceExtractionService
from app.services.search.hybrid_retriever_service import HybridRetriever
from app.services.rag_patterns.pipeline.utils import separate_content
from app.services.rag_patterns.pipeline.pipeline import RAGPipeline


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://youtube.com/watch?v=abc", True),
        ("https://www.youtube.com/watch?v=abc", True),
        ("https://youtu.be/abc", True),
        ("https://evilyoutube.com/watch?v=abc", False),
        ("https://youtube.com.attacker.example/watch?v=abc", False),
        ("https://notyoutu.be/abc", False),
    ],
)
def test_youtube_detection_requires_a_domain_boundary(url, expected):
    service = SourceExtractionService()

    assert service._is_youtube_url(url) is expected
    if not expected:
        assert service._youtube_video_id(url) is None


def test_enrichment_worker_retries_when_execution_lock_is_unavailable(monkeypatch):
    from app.queue.tasks import enrichment

    class RetryRequested(RuntimeError):
        pass

    def lock_failed(_job_id):
        raise ConnectionError("lock backend unavailable")

    def retry(*, exc):
        raise RetryRequested(str(exc))

    monkeypatch.setattr(enrichment, "_acquire_enrichment_lock", lock_failed)
    monkeypatch.setattr(enrichment.process_enrichment, "retry", retry)

    with pytest.raises(RetryRequested, match="lock backend unavailable"):
        enrichment.process_enrichment.run(str(uuid4()), str(uuid4()), {})


def test_every_allowed_upload_extension_has_an_extraction_route():
    from app.core.config import settings

    allowed = {f".{extension.lower()}" for extension in settings.ALLOWED_EXTENSIONS}
    routed = (
        DIRECT_TEXT_EXTENSIONS
        | DOCLING_EXTENSIONS
        | IMAGE_EXTENSIONS
        | MEDIA_EXTENSIONS
    )
    assert allowed <= routed
    assert IMAGE_EXTENSIONS == PADDLEOCR_IMAGE_EXTENSIONS


@pytest.mark.parametrize(
    ("extension", "content", "expected"),
    [
        (".txt", "Dữ liệu tiếng Việt".encode("utf-16"), "Dữ liệu tiếng Việt"),
        (".md", "# Học máy\nNội dung".encode(), "Học máy"),
        (".csv", "môn học,điểm\nAI,9".encode(), "môn học"),
        (".json", '{"môn học": "Trí tuệ nhân tạo"}'.encode(), "Trí tuệ nhân tạo"),
        (
            ".html",
            "<html><script>ignore()</script><body><h1>Tiếng Việt</h1></body></html>".encode(),
            "Tiếng Việt",
        ),
        (
            ".xhtml",
            "<html><body><p>Nội dung học tập</p></body></html>".encode(),
            "Nội dung học tập",
        ),
        (".rtf", rb"{\rtf1\ansi Th\u244?ng tin ti\u7871?ng Vi\u7879?t}", "Thông tin tiếng Việt"),
    ],
)
def test_direct_text_formats_preserve_visible_unicode(extension, content, expected):
    extracted = _extract_direct_text(content, extension)

    assert expected in extracted
    if extension in {".html", ".xhtml"}:
        assert "<body" not in extracted
        assert "ignore()" not in extracted


def test_odt_direct_extraction_preserves_vietnamese():
    import io
    import zipfile

    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        archive.writestr(
            "content.xml",
            """<?xml version="1.0" encoding="UTF-8"?>
            <office:document-content
              xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
              xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
              <office:body><office:text><text:p>Dữ liệu tiếng Việt</text:p></office:text></office:body>
            </office:document-content>""",
        )

    assert "Dữ liệu tiếng Việt" in _extract_direct_text(content.getvalue(), ".odt")


def test_csv_is_normalized_as_a_table_without_breaking_quoted_cells():
    rows, markdown = _parse_csv_document(
        '\ufeffTask,Detail,Days\r\n'
        'Search,"Uses commas, citations, and notes",3\r\n'
        'Summary,"First line\nSecond line",2\r\n'
    )

    assert rows == [
        ["Task", "Detail", "Days"],
        ["Search", "Uses commas, citations, and notes", "3"],
        ["Summary", "First line\nSecond line", "2"],
    ]
    assert "| Task | Detail | Days |" in markdown
    assert "Uses commas, citations, and notes" in markdown
    assert "First line<br>Second line" in markdown

    normalized = normalize_parser_output(
        parser_used="direct",
        full_text=markdown,
        markdown_text=markdown,
        structured_json={
            "source_format": "csv",
            "content_list": [{
                "type": "table",
                "table_body": markdown,
                "rows": rows,
                "page_idx": 0,
            }],
        },
        page_count=1,
        language="auto",
    )
    assert normalized["stats"]["table_count"] == 1
    assert normalized["content_list"][0]["type"] == "table"


@pytest.mark.parametrize(("extension", "prefix"), [(".pptx", "ppt/media"), (".xlsx", "xl/media")])
def test_office_embedded_images_use_vietnamese_ocr(tmp_path, extension, prefix):
    import io
    import zipfile
    from PIL import Image

    image_bytes = io.BytesIO()
    Image.new("RGB", (120, 40), "white").save(image_bytes, format="PNG")
    office_path = tmp_path / f"document{extension}"
    with zipfile.ZipFile(office_path, "w") as archive:
        archive.writestr(f"{prefix}/image1.png", image_bytes.getvalue())

    class FakeEngine:
        _last_ocr_backend = "tesseract"

        async def ocr_image(self, _image):
            return "Sơ đồ tiếng Việt"

    results = _extract_office_media_ocr(office_path, FakeEngine())

    assert results == [
        {
            "path": f"{prefix}/image1.png",
            "text": "Sơ đồ tiếng Việt",
            "parser": "tesseract",
        }
    ]


def test_office_embedded_images_are_persisted_for_enrichment(tmp_path):
    import io
    import zipfile
    from PIL import Image

    image_bytes = io.BytesIO()
    Image.new("RGB", (120, 40), "white").save(image_bytes, format="PNG")
    office_path = tmp_path / "document.xlsx"
    with zipfile.ZipFile(office_path, "w") as archive:
        archive.writestr("xl/media/image1.png", image_bytes.getvalue())

    class FakeEngine:
        _last_ocr_backend = "tesseract"

        async def ocr_image(self, _image):
            return ""

    class FakeStorage:
        def __init__(self):
            self.uploads = {}

        def upload(self, key, data, content_type=None):
            self.uploads[key] = (data, content_type)

    storage = FakeStorage()
    asset_dir = tmp_path / "assets"
    results = _extract_office_media_ocr(
        office_path,
        FakeEngine(),
        asset_dir=asset_dir,
        storage=storage,
        object_prefix="outputs/workspace/document/v1/images",
    )

    assert len(results) == 1
    assert Path(results[0]["path"]).is_file()
    assert results[0]["image_object_key"] in storage.uploads
    assert results[0]["text"] == ""


def test_docling_bottom_left_bbox_is_normalized_to_top_left():
    engine = DocumentEngine.__new__(DocumentEngine)
    bbox = SimpleNamespace(
        l=10.0,
        t=80.0,
        r=50.0,
        b=60.0,
        coord_origin="CoordOrigin.BOTTOMLEFT",
    )
    item = SimpleNamespace(prov=[SimpleNamespace(bbox=bbox)])

    normalized = engine._extract_bbox(item, page_width=100.0, page_height=100.0)

    assert normalized == pytest.approx({"x": 0.1, "y": 0.2, "w": 0.4, "h": 0.2})


def test_pdf_picture_crop_uses_normalized_render_coordinates():
    from PIL import Image

    page = Image.new("RGB", (100, 100), "white")
    picture = _picture_image(
        {
            "page_idx": 0,
            "bbox": {"x": 0.2, "y": 0.3, "w": 0.4, "h": 0.2},
        },
        {0: page},
    )

    assert picture is not None
    assert picture.size == (44, 24)


def test_pdf_native_image_regions_fill_docling_detection_gaps():
    docling = [{"page": 1, "bbox": {"x": 0.1, "y": 0.1, "w": 0.4, "h": 0.4}}]
    native = [
        {"id": "duplicate", "page": 1, "bbox": {"x": 0.1, "y": 0.1, "w": 0.4, "h": 0.4}},
        {"id": "missing", "page": 2, "bbox": {"x": 0.2, "y": 0.2, "w": 0.3, "h": 0.3}},
    ]

    merged = _merge_pdf_image_regions(docling, native)

    assert len(merged) == 2
    assert merged[-1]["id"] == "missing"


def test_pdf_native_composite_is_not_duplicated_when_docling_splits_figures():
    docling = [
        {"page": 1, "bbox": {"x": 0.1, "y": 0.2, "w": 0.35, "h": 0.3}},
        {"page": 1, "bbox": {"x": 0.45, "y": 0.2, "w": 0.35, "h": 0.3}},
    ]
    native = [
        {"id": "composite", "page": 1, "bbox": {"x": 0.1, "y": 0.2, "w": 0.7, "h": 0.3}},
    ]

    merged = _merge_pdf_image_regions(docling, native)

    assert len(merged) == 2


def test_enrichment_materializes_object_backed_images(tmp_path):
    class FakeStorage:
        @staticmethod
        def download_to_file(_key, destination):
            from PIL import Image

            Image.new("RGB", (20, 20), "white").save(destination)

    content = [
        {
            "type": "image",
            "img_path": "/missing/worker/path.png",
            "image_object_key": "outputs/workspace/document/images/image-1.png",
        }
    ]

    hydrated = _materialize_image_assets(content, FakeStorage(), tmp_path)

    assert Path(hydrated[0]["img_path"]).is_file()
    assert content[0]["img_path"] == "/missing/worker/path.png"


def test_normalize_keeps_object_backed_pdf_image_without_caption():
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="Document body with enough searchable context.",
        markdown_text="Document body with enough searchable context.",
        structured_json={
            "source_format": "pdf",
            "images": [
                {
                    "page": 2,
                    "bbox": {"x": 0.1, "y": 0.2, "w": 0.4, "h": 0.3},
                    "image_object_key": "outputs/workspace/document/images/image-1.png",
                }
            ],
        },
        page_count=2,
        language="en",
    )

    images = [item for item in normalized["content_list"] if item["type"] == "image"]
    assert len(images) == 1
    assert images[0]["page_idx"] == 1
    assert images[0]["image_object_key"].endswith("image-1.png")


@pytest.mark.parametrize("extension", sorted(IMAGE_EXTENSIONS))
def test_every_image_extension_uses_the_lightweight_ocr_path(monkeypatch, tmp_path, extension):
    engine = PaddleOCREngine()
    initialized_modes = []
    monkeypatch.setattr(
        engine,
        "_ensure_initialized",
        lambda mode="structure": initialized_modes.append(mode),
    )
    monkeypatch.setattr(engine, "_predict_ocr", lambda _image: "Nội dung tiếng Việt")

    result = asyncio.run(
        engine.process_document(
            job_id="image-route",
            file_path=tmp_path / f"image{extension}",
            settings_dict={"language": "vi"},
        )
    )["result"]

    assert initialized_modes == []
    assert result["fullText"] == "Nội dung tiếng Việt"


def test_canonical_text_blocks_do_not_enter_multimodal_enrichment():
    content_list = [
        {"type": "heading", "text": "Overview"},
        {"type": "transcript", "text": "[00:01] Spoken content"},
        {"type": "code", "text": "print('ok')"},
        {"type": "image", "caption": "Architecture diagram"},
    ]

    text, multimodal = separate_content(content_list)

    assert "Overview" in text
    assert "Spoken content" in text
    assert "print('ok')" in text
    assert "Architecture diagram" in text
    assert multimodal == []


def test_multimodal_blocks_also_expose_searchable_text_to_graph_rag():
    content_list = [
        {
            "type": "table",
            "table_caption": "Student scores",
            "table_body": "Name | Score\nLan | 9",
        },
        {
            "type": "table",
            "table_caption": "Scanned score table",
            "table_body": "Name | Score\nMinh | 8",
            "img_path": "/tmp/score-table.png",
        },
        {"type": "equation", "latex": "E = mc^2"},
        {"type": "image", "image_caption": "Sơ đồ huấn luyện mô hình"},
        {
            "type": "image",
            "image_caption": "Rendered architecture",
            "image_path": "/tmp/architecture.png",
        },
    ]

    text, multimodal = separate_content(content_list)

    assert "Student scores" in text
    assert "Name | Score" in text
    assert "Scanned score table" in text
    assert "E = mc^2" in text
    assert "Sơ đồ huấn luyện mô hình" in text
    assert [item["type"] for item in multimodal] == ["table", "equation", "image"]
    assert multimodal[0]["img_path"] == "/tmp/score-table.png"
    assert multimodal[2]["img_path"] == "/tmp/architecture.png"


def test_parse_method_records_the_actual_extraction_engine():
    assert _resolve_parse_method("paddleocr", ".png") == "pp_ocrv5_mobile"
    assert _resolve_parse_method("paddleocr", ".pdf") == "pp_structurev3"
    assert _resolve_parse_method("tesseract", ".png") == "tesseract_vie_eng"
    assert _resolve_parse_method("tesseract", ".pdf") == "tesseract_pdf_vi"


@pytest.mark.parametrize(
    ("parser", "extension"),
    [
        ("paddleocr", ".png"),
        ("paddleocr", ".pdf"),
        ("tesseract", ".png"),
        ("tesseract", ".pdf"),
        ("faster-whisper", ".m4a"),
        ("groq-whisper", ".mp3"),
        ("direct", ".txt"),
        ("docling", ".xlsx"),
        ("docling+tesseract", ".xlsx"),
        ("docling+paddleocr", ".docx"),
    ],
)
def test_persisted_parse_method_fits_database_contract(parser, extension):
    assert len(_resolve_parse_method(parser, extension, "auto")) <= 20


def test_combined_docling_ocr_provenance_is_preserved():
    assert _resolve_parse_method("docling+tesseract", ".xlsx") == "docling_tess_vi"
    assert _resolve_parse_method("docling+paddleocr", ".docx") == "docling_paddle"
    assert _resolve_parse_method("faster-whisper", ".m4a") == "faster-whisper"
    assert _resolve_parse_method("groq-whisper", ".mp3") == "groq-whisper"
    assert _resolve_parse_method("direct", ".txt") == "direct"
    assert _resolve_parse_method("docling", ".docx", "accurate") == "accurate"


def test_missing_user_groq_key_falls_back_without_crashing(monkeypatch, tmp_path):
    from app.services.auth import user_api_key_store

    monkeypatch.setenv("GROQ_STT_ENABLED", "true")
    monkeypatch.setattr(user_api_key_store, "get_user_api_key", lambda *_args, **_kwargs: None)

    result = _transcribe_media_file_with_groq(
        tmp_path / "audio.wav",
        user_id="user-without-groq-key",
    )

    assert result is None


def test_local_whisper_reports_segment_progress(monkeypatch, tmp_path):
    from app.queue.tasks import ocr as ocr_tasks

    segments = [
        SimpleNamespace(
            start=0,
            end=10,
            text="First useful segment.",
            no_speech_prob=0.0,
            avg_logprob=0.0,
        ),
        SimpleNamespace(
            start=50,
            end=100,
            text="Final useful segment.",
            no_speech_prob=0.0,
            avg_logprob=0.0,
        ),
    ]
    info = SimpleNamespace(
        language="en",
        language_probability=0.99,
        duration=100,
        duration_after_vad=75,
    )
    transcribe_options = {}

    def transcribe(*_args, **kwargs):
        transcribe_options.update(kwargs)
        return iter(segments), info

    model = SimpleNamespace(transcribe=transcribe)
    monkeypatch.setattr(ocr_tasks, "_prepare_media_for_transcription", lambda path: (path, None))
    monkeypatch.setattr(ocr_tasks, "_transcribe_media_file_with_groq", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(ocr_tasks, "_get_whisper_model", lambda: model)
    progress = []

    text, language, confidence, parser, metrics = _transcribe_media_file(
        tmp_path / "audio.wav",
        progress_callback=progress.append,
    )

    assert progress == [0.1, 1.0]
    assert "First useful segment" in text
    assert language == "en"
    assert confidence == 0.99
    assert parser == "faster-whisper"
    assert transcribe_options["language"] is None
    assert transcribe_options["multilingual"] is True
    assert transcribe_options["language_detection_segments"] == 3
    assert transcribe_options["vad_parameters"] == {
        "threshold": 0.35,
        "min_speech_duration_ms": 100,
        "min_silence_duration_ms": 1000,
        "speech_pad_ms": 400,
    }
    assert metrics["speech_coverage"] == 0.75
    assert metrics["segment_count"] == 2


def test_local_whisper_keeps_quiet_decoded_speech(monkeypatch, tmp_path):
    from app.queue.tasks import ocr as ocr_tasks

    quiet_segment = SimpleNamespace(
        start=2,
        end=4,
        text="A quiet but valid sentence.",
        no_speech_prob=0.9,
        avg_logprob=-0.8,
    )
    info = SimpleNamespace(
        language="en",
        language_probability=0.8,
        duration=5,
        duration_after_vad=4,
    )
    model = SimpleNamespace(transcribe=lambda *_args, **_kwargs: (iter([quiet_segment]), info))
    monkeypatch.setattr(ocr_tasks, "_prepare_media_for_transcription", lambda path: (path, None))
    monkeypatch.setattr(ocr_tasks, "_transcribe_media_file_with_groq", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(ocr_tasks, "_get_whisper_model", lambda: model)

    text, *_rest = _transcribe_media_file(tmp_path / "quiet.wav")

    assert "quiet but valid sentence" in text


def test_ocr_dispatch_persists_celery_task_id(monkeypatch):
    from app.queue.tasks import ocr as ocr_tasks

    job = SimpleNamespace(
        celery_task_id=None,
        step=None,
        runtime_metadata_json={},
    )

    class FakeSession:
        committed = False
        executed = False

        async def get(self, _model, _job_id):
            return job

        async def commit(self):
            self.committed = True

    class FakeTask:
        @staticmethod
        def apply_async(*, args, countdown, task_id):
            assert len(args) == 2
            assert countdown == 3
            assert task_id.startswith("ingestion-")
            return SimpleNamespace(id="celery-task-123")

    monkeypatch.setattr(ocr_tasks, "process_ocr", FakeTask())
    service = DocumentService.__new__(DocumentService)
    service.session = FakeSession()

    asyncio.run(service._dispatch_ocr(uuid4(), uuid4(), uuid4()))

    assert job.celery_task_id == "celery-task-123"
    assert service.session.committed is True


def test_ocr_dispatch_failure_stays_queued_for_reconciler(monkeypatch):
    from app.db.models import Document, DocumentStatus, Job, JobStatus
    from app.queue.tasks import ocr as ocr_tasks

    job = SimpleNamespace(
        status=JobStatus.QUEUED,
        step=None,
        error_message=None,
        finished_at=None,
        runtime_metadata_json={},
    )
    document = SimpleNamespace(
        status=DocumentStatus.INDEXING,
        processing_step=None,
    )

    class FakeSession:
        committed = False

        async def get(self, model, _identifier):
            return job if model is Job else document if model is Document else None

        async def scalar(self, _statement):
            return None

        async def execute(self, _statement):
            self.executed = True
            return SimpleNamespace(rowcount=1)

        async def commit(self):
            self.committed = True

    class FailingTask:
        @staticmethod
        def apply_async(**_kwargs):
            raise RuntimeError("broker unavailable")

    monkeypatch.setattr(ocr_tasks, "process_ocr", FailingTask())
    service = DocumentService.__new__(DocumentService)
    service.session = FakeSession()

    asyncio.run(service._dispatch_ocr(uuid4(), uuid4(), uuid4()))

    assert job.status == JobStatus.QUEUED
    assert job.step == "dispatch_pending"
    assert job.error_message is None
    assert job.finished_at is None
    assert "broker unavailable" in job.runtime_metadata_json["last_dispatch_error"]
    assert document.status == DocumentStatus.INDEXING
    assert service.session.executed is True
    assert service.session.committed is True


def test_index_worker_keeps_published_chunk_ids_immutable():
    import inspect
    from app.queue.tasks.index import process_index

    source = inspect.getsource(process_index.run)

    assert "already_published" in source
    assert "Chunk.__table__.delete" not in source


def test_index_worker_holds_cross_transaction_lock_and_publishes_atomically():
    import inspect
    from app.queue.tasks.index import process_index

    source = inspect.getsource(process_index.run)

    assert "pg_advisory_lock" in source
    assert "pg_advisory_unlock" in source
    publish_start = source.index("for i, (text_chunk, embedding)")
    publish_end = source.index("session.commit()", publish_start)
    publish_block = source[publish_start:publish_end]
    assert "session.add(chunk)" in publish_block
    assert 'status="DONE"' in publish_block
    assert "refusing to publish an empty index" in source
    assert "Embedding cardinality mismatch" in source
    assert source.index("Embedding cardinality mismatch") < publish_start


def test_enrichment_builds_graph_in_staging_namespace_before_retiring_old_graph():
    import inspect
    from app.queue.tasks.enrichment import _process_enrichment_impl

    source = inspect.getsource(_process_enrichment_impl)

    staging = source.index('staging_doc_id = f"{doc_version.id}:{job_id}"')
    isolated_insert = source.index("staging_pipeline.insert_content_list", staging)
    insert = source.index("rag_pipeline.insert_content_list", staging)
    retire = source.index("retired_graph_ids =", insert)
    assert staging < isolated_insert < insert < retire
    assert "thedocai:graph-staging" in source
    assert "_acquire_graph_publish_lock" in source[isolated_insert:insert]
    assert "published_doc_id = staging_doc_id" in source[isolated_insert:retire]
    assert "active_publish_started = True" in source[isolated_insert:retire]
    assert "and active_publish_started" in source[retire:]
    assert "previous_rag_doc_id" in source[retire:]
    assert "raganything_retired_doc_ids" in source


def test_enrichment_waits_for_text_index_before_publishing_ready():
    from app.queue.tasks.enrichment import _successful_enrichment_document_state

    assert _successful_enrichment_document_state(False) == (
        "INDEXING",
        95,
        "Graph enrichment complete; waiting for text index",
    )
    assert _successful_enrichment_document_state(True) == (
        "READY_ENRICHED",
        100,
        "Enrichment complete",
    )


def test_graph_cleanup_accepts_published_staging_document_ids():
    import inspect
    from app.queue.tasks.enrichment import delete_document_graph

    source = inspect.getsource(delete_document_graph.run)

    assert "graph_document_ids" in source
    assert "graph_ids.update" in source
    assert "adelete_by_doc_id(graph_id)" in source


def test_standalone_image_uses_vietnamese_aware_ocr_without_structure_mode(monkeypatch, tmp_path):
    engine = PaddleOCREngine()
    initialized_modes = []

    monkeypatch.setattr(
        engine,
        "_ensure_initialized",
        lambda mode="structure": initialized_modes.append(mode),
    )
    monkeypatch.setattr(
        engine,
        "_predict_ocr",
        lambda _image: "Machine Learning\nSupervised Learning\nUnsupervised Learning",
    )

    result = asyncio.run(
        engine.process_document(
            job_id="image-job",
            file_path=tmp_path / "mind-map.png",
            settings_dict={"language": "vi"},
        )
    )["result"]

    assert initialized_modes == []
    assert result["meta"]["parse_method"] == "pp_ocrv5_mobile"
    assert result["structured"]["pages"][0]["blocks"][0]["text"].startswith(
        "Machine Learning"
    )


def test_paddleocr_v3_mapping_result_is_converted_to_text():
    class FakeOCR:
        @staticmethod
        def predict(_image):
            return [{"rec_texts": ["First label", "Second label"]}]

    engine = PaddleOCREngine()
    engine._ocr = FakeOCR()

    assert engine._predict_ocr("mind-map.png") == "First label\nSecond label"


def test_paddleocr_inference_error_reaches_the_tesseract_fallback():
    class BrokenOCR:
        @staticmethod
        def predict(_image):
            raise ValueError("inference failed")

    engine = PaddleOCREngine()
    engine._ocr = BrokenOCR()

    with pytest.raises(RuntimeError, match="PaddleOCR image inference failed"):
        engine._predict_ocr("mind-map.png")


def test_tesseract_auto_mode_reruns_vietnamese_text_with_vie_model(monkeypatch, tmp_path):
    from PIL import Image
    from app.core.engines import paddleocr_engine

    image_path = tmp_path / "vietnamese.png"
    Image.new("RGB", (120, 40), "white").save(image_path)
    captured = []

    def fake_run(command, **_kwargs):
        captured.append(command)
        return SimpleNamespace(
            returncode=0,
            stdout="Thông tin chi tiết sinh viên",
            stderr="",
        )

    monkeypatch.setattr(paddleocr_engine.subprocess, "run", fake_run)
    engine = PaddleOCREngine()

    assert engine._predict_ocr(str(image_path)) == "Thông tin chi tiết sinh viên"
    languages = [command[command.index("-l") + 1] for command in captured]
    assert languages == ["vie+eng", "vie"]
    assert engine._last_ocr_languages == "vie"
    assert engine._last_ocr_backend == "tesseract"


def test_tesseract_vietnamese_hint_uses_one_vie_pass(monkeypatch, tmp_path):
    from PIL import Image
    from app.core.engines import paddleocr_engine

    image_path = tmp_path / "vietnamese.png"
    Image.new("RGB", (120, 40), "white").save(image_path)
    captured = []

    def fake_run(command, **_kwargs):
        captured.append(command)
        return SimpleNamespace(returncode=0, stdout="Vietnamese text", stderr="")

    monkeypatch.setattr(paddleocr_engine.subprocess, "run", fake_run)
    engine = PaddleOCREngine()
    engine._ocr_language_hint = "vi"

    assert engine._predict_ocr(str(image_path)) == "Vietnamese text"
    assert len(captured) == 1
    assert captured[0][captured[0].index("-l") + 1] == "vie"


def test_tesseract_normalizes_low_contrast_scan_before_ocr(monkeypatch):
    from PIL import Image, ImageDraw
    from app.core.engines import paddleocr_engine

    scan = Image.new("RGB", (120, 60), (110, 125, 130))
    ImageDraw.Draw(scan).rectangle((20, 10, 100, 50), fill=(125, 135, 140))
    captured = {}

    def fake_run(command, **_kwargs):
        with Image.open(command[1]) as prepared:
            captured["mode"] = prepared.mode
            captured["extrema"] = prepared.getextrema()
        return SimpleNamespace(returncode=0, stdout="Nội dung hợp đồng", stderr="")

    monkeypatch.setattr(paddleocr_engine.subprocess, "run", fake_run)

    assert PaddleOCREngine()._predict_tesseract(scan) == "Nội dung hợp đồng"
    assert captured["mode"] == "L"
    assert captured["extrema"] == (0, 255)


def test_tesseract_keeps_a4_resolution_and_records_word_confidence(monkeypatch):
    from PIL import Image
    from app.core.engines import paddleocr_engine

    scan = Image.new("RGB", (1800, 2500), "white")
    captured = {}
    tsv = (
        "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
        "5\t1\t1\t1\t1\t1\t0\t0\t20\t10\t96\tHợp\n"
        "5\t1\t1\t1\t1\t2\t21\t0\t30\t10\t88\tđồng\n"
        "5\t1\t1\t2\t1\t1\t0\t12\t20\t10\t91\tdịch\n"
        "5\t1\t1\t2\t1\t2\t21\t12\t15\t10\t85\tvụ\n"
    )

    def fake_run(command, **_kwargs):
        with Image.open(command[1]) as prepared:
            captured["size"] = prepared.size
        captured["psm"] = command[command.index("--psm") + 1]
        captured["format"] = command[-1]
        return SimpleNamespace(returncode=0, stdout=tsv, stderr="")

    monkeypatch.delenv("TESSERACT_OCR_PSM", raising=False)
    monkeypatch.delenv("TESSERACT_IMAGE_MAX_SIDE", raising=False)
    monkeypatch.setenv("TESSERACT_TAIL_COVERAGE_THRESHOLD", "0")
    monkeypatch.setattr(paddleocr_engine.subprocess, "run", fake_run)

    engine = PaddleOCREngine()
    assert engine._predict_tesseract(scan) == "Hợp đồng\n\ndịch vụ"
    confidence = engine._last_ocr_confidence
    assert confidence == pytest.approx(0.9)
    assert captured == {"size": (1800, 2500), "psm": "4", "format": "tsv"}


def test_tesseract_recovers_missing_tail_from_overlapping_strip(monkeypatch):
    from PIL import Image
    from app.core.engines import paddleocr_engine

    scan = Image.new("RGB", (800, 1600), "white")
    calls = []
    header = (
        "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\t"
        "width\theight\tconf\ttext\n"
    )
    base_tsv = header + (
        "5\t1\t1\t1\t1\t1\t0\t100\t100\t20\t95\tIntroduction\n"
        "5\t1\t1\t1\t2\t1\t0\t300\t100\t20\t94\tSection\n"
        "5\t1\t1\t1\t2\t2\t105\t300\t100\t20\t94\tanchor\n"
    )
    tail_tsv = header + (
        "5\t1\t1\t1\t1\t1\t0\t10\t100\t20\t94\tSection\n"
        "5\t1\t1\t1\t1\t2\t105\t10\t100\t20\t94\tanchor\n"
        "5\t1\t1\t1\t2\t1\t0\t60\t100\t20\t92\tRecovered\n"
        "5\t1\t1\t1\t2\t2\t105\t60\t100\t20\t92\tcontent\n"
        "5\t1\t1\t1\t3\t1\t0\t110\t100\t20\t91\tFinal\n"
        "5\t1\t1\t1\t3\t2\t105\t110\t100\t20\t91\tparagraph\n"
    )

    def fake_run(command, **_kwargs):
        psm = command[command.index("--psm") + 1]
        calls.append(psm)
        return SimpleNamespace(
            returncode=0,
            stdout=tail_tsv if psm == "6" else base_tsv,
            stderr="",
        )

    monkeypatch.delenv("TESSERACT_OCR_PSM", raising=False)
    monkeypatch.setattr(paddleocr_engine.subprocess, "run", fake_run)

    result = PaddleOCREngine()._predict_tesseract(scan, languages="vie")

    assert calls == ["4", "6"]
    assert "Introduction" in result
    assert "Recovered content" in result
    assert result.endswith("Final paragraph")


def test_scanned_pdf_pages_are_persisted_for_vision(monkeypatch, tmp_path):
    from PIL import Image
    from app.queue.tasks import ocr as ocr_tasks

    monkeypatch.setattr(
        ocr_tasks,
        "_load_pdf_page_image_map",
        lambda _path, _indices: {
            0: Image.new("RGB", (80, 120), "white"),
            1: Image.new("RGB", (80, 120), "white"),
        },
    )

    class FakeStorage:
        uploads = []

        def upload(self, key, data, content_type):
            self.uploads.append((key, len(data), content_type))

    structured = {
        "pages": [
            {"page": 1, "page_idx": 0, "text": "Trang một"},
            {"page": 2, "page_idx": 1, "text": "Trang hai"},
        ],
        "images": [],
    }
    storage = FakeStorage()

    count = _persist_scanned_pdf_page_assets(
        tmp_path / "scan.pdf",
        structured,
        storage,
        storage_dir=tmp_path,
        workspace_id="workspace",
        document_id="document",
        version=1,
        parser="tesseract",
    )

    assert count == 2
    assert len(structured["images"]) == 2
    assert len(storage.uploads) == 2
    assert all(Path(item["img_path"]).is_file() for item in structured["images"])
    assert structured["images"][1]["ocr_text"] == "Trang hai"


@pytest.mark.parametrize(
    "watermark",
    ["Beamscenner", "CamScanner", "Scanned with CamScanner"],
)
def test_scanner_watermark_is_removed_without_dropping_page_text(watermark):
    cleaned, report = DocumentCleaner().clean_text(
        f"Điều 4: Nghĩa vụ của bên cung cấp dịch vụ\n{watermark}"
    )

    assert "Điều 4" in cleaned
    assert watermark not in cleaned
    assert report["scanner_watermarks_removed"] == 1


def test_multimodal_only_content_creates_lightrag_document_status():
    class FakeStatusStore:
        def __init__(self):
            self.value = None
            self.callback_count = 0

        async def get_by_id(self, _doc_id):
            return self.value

        async def upsert(self, values):
            self.value = next(iter(values.values()))

        async def index_done_callback(self):
            self.callback_count += 1

    status_store = FakeStatusStore()
    pipeline = RAGPipeline.__new__(RAGPipeline)
    pipeline.lightrag = SimpleNamespace(doc_status=status_store)
    pipeline.logger = __import__("logging").getLogger("test")

    asyncio.run(
        pipeline._update_doc_status_with_chunks(
            "document-1",
            ["chunk-1", "chunk-1", "chunk-2"],
            file_path="grades.xlsx",
        )
    )

    assert status_store.value["status"] == "processed"
    assert status_store.value["file_path"] == "grades.xlsx"
    assert status_store.value["chunks_list"] == ["chunk-1", "chunk-2"]
    assert status_store.value["chunks_count"] == 2
    assert status_store.callback_count == 1


def test_docling_dict_pages_and_body_model_are_not_serialized_as_text():
    class FakeDocument:
        pages = {
            1: SimpleNamespace(
                page_no=1,
                size=SimpleNamespace(width=600.0, height=800.0),
            ),
            2: SimpleNamespace(
                page_no=2,
                size=SimpleNamespace(width=600.0, height=800.0),
            ),
        }
        body = {
            "self_ref": "#/body",
            "children": ["RefItem(cref='#/texts/0')"],
        }

        def export_to_text(self, *, page_no=None):
            return f"Usable content from page {page_no}."

        def iterate_items(self, page_no=None):
            items = [
                SimpleNamespace(
                    text="First page paragraph.",
                    label="text",
                    prov=[SimpleNamespace(page_no=1, bbox=None)],
                ),
                SimpleNamespace(
                    text="Second page paragraph.",
                    label="text",
                    prov=[SimpleNamespace(page_no=2, bbox=None)],
                ),
            ]
            for item in items:
                if page_no is None or item.prov[0].page_no == page_no:
                    yield item, 0

    engine = DocumentEngine.__new__(DocumentEngine)
    document = FakeDocument()

    pages = engine._extract_pages_from_docling(document, "fallback")
    layout = engine._extract_layout_from_docling(document, pages, "fallback")

    assert [page["text"] for page in pages] == [
        "Usable content from page 1.",
        "Usable content from page 2.",
    ]
    layout_text = "\n".join(
        block["text"] for page in layout for block in page["blocks"]
    )
    assert "First page paragraph." in layout_text
    assert "Second page paragraph." in layout_text
    assert "RefItem(cref=" not in layout_text
    assert "('children'," not in layout_text


def test_quality_gate_rejects_serialized_docling_model_output():
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="Valid body content that would otherwise pass the minimum length gate.",
        markdown_text="Valid body content that would otherwise pass the minimum length gate.",
        structured_json={
            "content_list": [
                {
                    "type": "text",
                    "page_idx": 0,
                    "text": "('children', [RefItem(cref='#/texts/1')])",
                },
                {
                    "type": "text",
                    "page_idx": 0,
                    "text": "Valid body content that would otherwise pass the minimum length gate.",
                },
            ]
        },
        page_count=1,
        language="en",
    )

    ok, reason = quality_check(normalized)

    assert ok is False
    assert "serialized internal model" in reason
    assert normalized["stats"]["cleanup"]["parser_artifact_blocks_removed"] == 1


def test_cleaner_removes_repeated_margins_and_preserves_lists():
    blocks = [
        {
            "type": "text",
            "page_idx": index,
            "text": (
                "Machine Learning Handbook\n"
                f"Useful paragraph for page {index} with enough content.\n"
                "- first item\n"
                "- second item\n"
                f"Page {index + 1}"
            ),
        }
        for index in range(3)
    ]

    cleaned, report = DocumentCleaner().clean_blocks(blocks)

    assert len(cleaned) == 3
    assert all("Machine Learning Handbook" not in block["text"] for block in cleaned)
    assert all("- first item" in block["text"] for block in cleaned)
    assert report["margin_lines_removed"] >= 3
    assert report["page_numbers_removed"] >= 3


def test_cleaner_normalizes_unicode_controls_and_pdf_line_wraps():
    decomposed = unicodedata.normalize("NFD", "Tiếng Việt")
    raw = f"{decomposed}\u200b\nA sufficiently long PDF line that was hyphen-\nated by layout."

    cleaned, report = DocumentCleaner().clean_text(raw)

    assert unicodedata.is_normalized("NFC", cleaned)
    assert "\u200b" not in cleaned
    assert "hyphenated" in cleaned
    assert report["dehyphenations"] == 1


def test_empty_image_placeholder_does_not_bypass_quality_gate():
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="",
        markdown_text="",
        structured_json={
            "layout_pages": [
                {"page": 1, "blocks": [{"type": "image", "text": ""}]}
            ]
        },
        page_count=1,
        language="auto",
    )

    assert normalized["stats"]["image_count"] == 0
    assert quality_check(normalized)[0] is False

    path_only = normalize_parser_output(
        parser_used="docling",
        full_text="",
        markdown_text="",
        structured_json={
            "images": [{"image_path": "images/unreadable.png", "page_idx": 0}]
        },
        page_count=1,
        language="auto",
    )
    assert path_only["stats"]["image_count"] == 1
    assert quality_check(path_only)[0] is False


def test_durable_standalone_image_can_use_native_visual_index_without_ocr_text():
    normalized = normalize_parser_output(
        parser_used="paddleocr",
        full_text="",
        markdown_text="",
        structured_json={"source_format": "png"},
        page_count=1,
        language="auto",
    )

    assert ensure_standalone_image_asset(
        normalized,
        original_file_key="uploads/workspace/map.png",
        mime_type="image/png",
        filename="map.png",
        parser_used="paddleocr",
        source_format="png",
    ) is True

    ok, reason = quality_check(normalized)

    assert ok is True
    assert "limited OCR text" in reason
    assert normalized["stats"]["quality_status"] == "warning"


def test_standalone_image_metadata_without_durable_object_does_not_bypass_gate():
    normalized = normalize_parser_output(
        parser_used="paddleocr",
        full_text="",
        markdown_text="",
        structured_json={"source_format": "png"},
        page_count=1,
        language="auto",
    )
    normalized["content_list"].append(
        {
            "type": "image",
            "asset_role": "original_upload",
            "mime_type": "image/png",
            "source_metadata": {"asset_role": "original_upload"},
        }
    )

    assert quality_check(normalized)[0] is False


def test_multimodal_caption_does_not_bypass_multi_page_coverage_gate():
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="diagram",
        markdown_text="diagram",
        structured_json={
            "content_list": [
                {
                    "type": "image",
                    "image_caption": "diagram",
                    "img_path": "images/diagram.png",
                    "page_idx": 0,
                }
            ]
        },
        page_count=100,
        language="en",
    )

    ok, reason = quality_check(normalized)

    assert ok is False
    assert "1/100 pages" in reason


def test_numeric_equation_is_not_removed_as_a_page_number():
    cleaned, _ = DocumentCleaner().clean_blocks(
        [{"type": "equation", "text": "42", "page_idx": 0}]
    )

    assert len(cleaned) == 1
    assert cleaned[0]["text"] == "42"


def test_fenced_and_typed_code_preserve_indentation():
    fence = chr(96) * 3
    fenced = f"{fence}python\nif  x:\n    print(x)\n{fence}"
    cleaned_fenced, _ = DocumentCleaner().clean_text(fenced)
    cleaned_blocks, _ = DocumentCleaner().clean_blocks(
        [{"type": "code", "text": "if  x:\n    print(x)", "page_idx": 0}]
    )

    assert "if  x:\n    print(x)" in cleaned_fenced
    assert cleaned_blocks[0]["text"] == "if  x:\n    print(x)"

    service = ChunkingService(
        chunk_size=64,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda text: text.split(),
    )
    code_chunk = service.chunk_content_list(cleaned_blocks)[0]
    assert code_chunk.content == "if  x:\n    print(x)"
    fenced_chunk = service.chunk_content_list(
        [{"type": "text", "text": cleaned_fenced, "page_idx": 0}]
    )[0]
    assert "if  x:\n    print(x)" in fenced_chunk.content


def test_normalize_prefers_layout_and_keeps_page_bbox_and_section_path():
    structured = {
        "source_format": "pdf",
        "layout_pages": [
            {
                "page": 1,
                "blocks": [
                    {
                        "type": "heading",
                        "text": "Introduction",
                        "bbox": {"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.1},
                    },
                    {
                        "type": "text",
                        "text": "This is structured content from the first page.",
                        "bbox": {"x": 0.1, "y": 0.3, "w": 0.8, "h": 0.2},
                    },
                ],
            },
            {
                "page": 2,
                "blocks": [
                    {
                        "type": "text",
                        "text": "This content belongs to the second page.",
                        "bbox": [10, 20, 80, 40],
                    }
                ],
            },
        ],
    }

    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="raw fallback",
        markdown_text="# Wrong fallback page",
        structured_json=structured,
        page_count=2,
        language="auto",
    )

    blocks = normalized["content_list"]
    assert {block["page_idx"] for block in blocks} == {0, 1}
    assert blocks[1]["bbox"]["y"] == 0.3
    assert blocks[1]["section_path"] == ["Introduction"]
    assert blocks[1]["parser"] == "docling"
    assert blocks[2]["bbox"] == {"x1": 10, "y1": 20, "x2": 80, "y2": 40}
    assert normalized["stats"]["schema_version"] == "2.0"
    assert "Wrong fallback page" not in normalized["full_text"]


def test_incomplete_layout_is_reconciled_with_full_page_text():
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="Title\nFULL BODY with the complete page explanation.",
        markdown_text="Title\nFULL BODY with the complete page explanation.",
        structured_json={
            "layout_pages": [
                {
                    "page": 1,
                    "blocks": [{"type": "heading", "text": "Title"}],
                }
            ],
            "pages": [
                {
                    "page": 1,
                    "text": "FULL BODY with the complete page explanation.",
                }
            ],
        },
        page_count=1,
        language="en",
    )

    assert "Title" in normalized["full_text"]
    assert "FULL BODY with the complete page explanation." in normalized["full_text"]


def test_reconciliation_does_not_repeat_heading_and_preserves_reading_order():
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="Title Body details",
        markdown_text="Title Body details",
        structured_json={
            "layout_pages": [
                {
                    "page": 1,
                    "text": "Title Body details",
                    "blocks": [
                        {
                            "type": "heading",
                            "text": "Title",
                            "bbox": {"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.1},
                        }
                    ],
                }
            ]
        },
        page_count=1,
        language="en",
    )

    assert normalized["full_text"].count("Title") == 1
    assert normalized["full_text"] == "Title\n\nBody details"
    assert [block["type"] for block in normalized["content_list"]] == ["heading", "text"]


def test_normalize_media_creates_timestamped_segments():
    normalized = normalize_parser_output(
        parser_used="media",
        full_text="[00:02] Xin chao\n[00:07] Neural network",
        markdown_text="[00:02] Xin chao\n[00:07] Neural network",
        structured_json={"source_format": "mp4", "media": {"duration": 12}},
        page_count=1,
        language="auto",
    )

    blocks = normalized["content_list"]
    assert len(blocks) == 2
    assert blocks[0]["timestamp_start"] == 2
    assert blocks[0]["timestamp_end"] == 7
    assert blocks[1]["timestamp_start"] == 7


def test_source_contracts_preserve_format_for_docx_image_and_web():
    cases = [
        ("docling", "docx"),
        ("paddleocr", "png"),
        ("direct", "html"),
    ]
    for parser, source_format in cases:
        normalized = normalize_parser_output(
            parser_used=parser,
            full_text="Representative extracted content with enough detail.",
            markdown_text="Representative extracted content with enough detail.",
            structured_json={
                "source_format": source_format,
                "pages": [
                    {
                        "page": 1,
                        "text": "Representative extracted content with enough detail.",
                    }
                ],
            },
            page_count=1,
            language="en",
        )
        block = normalized["content_list"][0]
        assert block["source_format"] == source_format
        assert block["source_metadata"]["source_format"] == source_format
        assert block["page_idx"] == 0


def test_quality_gate_rejects_incomplete_multi_page_extraction():
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text="Only one page has usable content. " * 4,
        markdown_text="Only one page has usable content. " * 4,
        structured_json={
            "pages": [
                {"page": 1, "text": "Only one page has usable content. " * 4},
                {"page": 2, "text": ""},
                {"page": 3, "text": ""},
            ]
        },
        page_count=3,
        language="en",
    )

    ok, reason = quality_check(normalized)
    assert ok is False
    assert "1/3 pages" in reason


def test_chunking_preserves_provenance_and_splits_long_tables():
    rows = "\n".join(f"| row {index} | value {index} |" for index in range(40))
    table = f"| name | value |\n| --- | --- |\n{rows}"
    service = ChunkingService(
        chunk_size=64,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda text: text.split(),
        detokenizer=lambda tokens: " ".join(tokens),
        tokenizer_name="test-whitespace",
    )
    blocks = [
        {
            "type": "table",
            "table_caption": "Results",
            "table_body": table,
            "page_idx": 4,
            "bbox": {"x": 0.1, "y": 0.2, "w": 0.8, "h": 0.5},
            "section_path": ["Evaluation", "Results"],
            "parser": "docling",
            "source_metadata": {"schema_version": "2.0"},
            "block_id": "table-1",
        }
    ]

    chunks = service.chunk_content_list(blocks)

    assert len(chunks) > 1
    assert all("| name | value |" in chunk.content for chunk in chunks)
    assert all(chunk.metadata.page_start == 5 for chunk in chunks)
    assert all(chunk.metadata.section_path == ["Evaluation", "Results"] for chunk in chunks)
    assert all(chunk.metadata.source_metadata["block_id"] == "table-1" for chunk in chunks)
    assert all(chunk.metadata.source_metadata["tokenizer"] == "test-whitespace" for chunk in chunks)


def test_chunking_deduplicates_identical_blocks():
    service = ChunkingService(
        chunk_size=128,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda text: text.split(),
    )
    block = {
        "type": "text",
        "text": "A repeated paragraph with enough information for retrieval.",
        "page_idx": 0,
    }

    chunks = service.chunk_content_list([block, dict(block)])

    assert len(chunks) == 1
    assert chunks[0].metadata.chunk_index == 0


def test_image_caption_is_indexed_with_asset_metadata():
    service = ChunkingService(
        chunk_size=128,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda text: text.split(),
    )

    chunks = service.chunk_content_list(
        [
            {
                "type": "text",
                "text": "Main document text.",
                "page_idx": 0,
            },
            {
                "type": "image",
                "image_caption": "Architecture diagram showing the retrieval flow.",
                "img_path": "images/architecture.png",
                "page_idx": 1,
            },
        ]
    )

    image_chunks = [chunk for chunk in chunks if chunk.metadata.chunk_type == "image"]
    assert len(image_chunks) == 1
    assert image_chunks[0].metadata.page_start == 2
    assert image_chunks[0].metadata.source_metadata["img_path"] == "images/architecture.png"


def test_image_asset_with_null_caption_fields_gets_a_safe_anchor_chunk():
    service = ChunkingService(
        chunk_size=128,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda text: text.split(),
    )

    chunks = service.chunk_content_list(
        [
            {
                "type": "image",
                "image_caption": None,
                "image_footnote": None,
                "ocr_text": None,
                "image_object_key": "workbooks/version/media/image1.png",
                "page_idx": 0,
            }
        ]
    )

    assert len(chunks) == 1
    assert chunks[0].content == "[Image asset on page 1]"
    assert "None" not in chunks[0].content


def test_equation_with_null_text_fields_is_ignored_without_crashing():
    service = ChunkingService(
        chunk_size=128,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda text: text.split(),
    )

    chunks = service.chunk_content_list(
        [{"type": "equation", "text_format": None, "text": None}]
    )

    assert chunks == []


def test_structure_aware_chunks_never_exceed_embedding_token_budget():
    service = ChunkingService(
        chunk_size=16,
        chunk_overlap=4,
        min_chunk_size=4,
        tokenizer=lambda text: text.split(),
        detokenizer=lambda tokens: " ".join(tokens),
        tokenizer_name="test-whitespace",
    )
    long_text = " ".join(f"token-{index}" for index in range(70))

    chunks = service.chunk_content_list(
        [
            {
                "type": "image",
                "ocr_text": long_text,
                "image_object_key": "workbooks/version/media/image1.png",
                "page_idx": 0,
                "block_id": "image-1",
            },
            {
                "type": "table",
                "table_caption": long_text,
                "table_body": "| A | B |\n|---|---|\n| 1 | 2 |",
                "page_idx": 1,
                "block_id": "table-1",
            },
        ]
    )

    assert chunks
    assert all(chunk.token_count <= 16 for chunk in chunks)
    assert {chunk.metadata.chunk_type for chunk in chunks} == {"image", "table"}
    assert all(chunk.metadata.source_metadata["block_id"] for chunk in chunks)


def test_duplicate_content_merges_all_provenance_locations():
    service = ChunkingService(
        chunk_size=128,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda text: text.split(),
    )
    text = "The same policy is intentionally repeated in the appendix."

    chunks = service.chunk_content_list(
        [
            {"type": "text", "text": text, "page_idx": 0, "parser": "docling"},
            {"type": "text", "text": text, "page_idx": 4, "parser": "docling"},
        ]
    )

    assert len(chunks) == 1
    provenance = chunks[0].metadata.source_metadata["provenance"]
    assert {item["page_idx"] for item in provenance} == {0, 4}
    assert chunks[0].metadata.page_start == 1
    assert chunks[0].metadata.page_end == 5


def test_cleaner_dedup_provenance_sets_chunk_page_range():
    text = "The same policy is intentionally repeated in the appendix."
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text=text,
        markdown_text=text,
        structured_json={
            "content_list": [
                {"type": "text", "text": text, "page_idx": 0},
                {"type": "text", "text": text, "page_idx": 4},
            ]
        },
        page_count=5,
        language="en",
    )
    service = ChunkingService(
        chunk_size=128,
        chunk_overlap=8,
        min_chunk_size=8,
        tokenizer=lambda value: value.split(),
    )

    chunks = service.chunk_content_list(normalized["content_list"])

    assert len(chunks) == 1
    assert chunks[0].metadata.page_start == 1
    assert chunks[0].metadata.page_end == 5
    assert {item["page_idx"] for item in chunks[0].metadata.source_metadata["provenance"]} == {0, 4}


def test_retrieval_and_rrf_preserve_chunk_provenance():
    chunk_id = uuid4()
    document_id = uuid4()
    provenance = [{"page_idx": 0}, {"page_idx": 4}]

    class FakeResult:
        def fetchall(self):
            return [
                SimpleNamespace(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    document_title="Policy",
                    content="Repeated policy",
                    score=0.9,
                    page_start=1,
                    page_end=1,
                    section_title="Appendix",
                    source_metadata={"provenance": provenance},
                )
            ]

    class FakeSession:
        async def execute(self, _statement):
            return FakeResult()

    retriever = RetrieverService(FakeSession(), embedding_service=object())
    results = asyncio.run(
        retriever._search_with_pgvector(
            query_embedding=[0.1, 0.2],
            workspace_id=uuid4(),
            top_k=5,
            min_score=0.0,
        )
    )

    hybrid = HybridRetriever.__new__(HybridRetriever)
    hybrid.graph_weight = 0.3
    hybrid.vector_weight = 0.5
    hybrid.bm25_weight = 0.2
    fused = hybrid._reciprocal_rank_fusion([], results, [])
    restored = hybrid.to_retrieval_results(fused)

    assert isinstance(restored[0], RetrievalResult)
    assert restored[0].page_start == 1
    assert restored[0].page_end == 5
    assert restored[0].provenance == provenance

    rag_response = convert_to_response(
        {"answer": "Supported answer", "selected_chunks": restored},
        pattern="hybrid",
    )
    assert rag_response.citations[0].page == 1
    assert rag_response.citations[0].page_end == 5
    assert rag_response.citations[0].provenance == provenance


def test_query_embedding_does_not_block_async_retrieval_loop():
    class SlowEmbeddingService:
        def embed_text(self, _query):
            time.sleep(0.15)
            return [0.1, 0.2], object()

    class EmptyResult:
        def fetchall(self):
            return []

    class FakeSession:
        async def execute(self, _statement):
            return EmptyResult()

    async def run_search():
        retriever = RetrieverService(
            FakeSession(),
            embedding_service=SlowEmbeddingService(),
        )
        started = time.perf_counter()
        search_task = asyncio.create_task(
            retriever.search("machine learning", uuid4())
        )
        await asyncio.sleep(0.02)
        loop_delay = time.perf_counter() - started
        results = await search_task
        return loop_delay, results

    loop_delay, results = asyncio.run(run_search())

    assert loop_delay < 0.1
    assert results == []


def test_retriever_preserves_document_scope_when_pgvector_falls_back():
    selected_document_id = uuid4()
    observed = {}

    class EmbeddingService:
        def embed_text(self, _query):
            return [0.1, 0.2], object()

    class Session:
        async def rollback(self):
            return None

    async def run_search():
        retriever = RetrieverService(Session(), embedding_service=EmbeddingService())

        async def fail_vector(**_kwargs):
            raise RuntimeError("pgvector unavailable")

        async def scoped_fallback(**kwargs):
            observed.update(kwargs)
            return []

        retriever._search_with_pgvector = fail_vector
        retriever._search_basic = scoped_fallback
        return await retriever.search(
            "selected material",
            uuid4(),
            document_ids=[selected_document_id],
        )

    assert asyncio.run(run_search()) == []
    assert observed["document_ids"] == [selected_document_id]


def test_cleaner_dedup_keeps_page_coverage_for_quality_gate():
    repeated = "A deliberately repeated policy paragraph with enough content for indexing."
    normalized = normalize_parser_output(
        parser_used="docling",
        full_text=repeated,
        markdown_text=repeated,
        structured_json={
            "content_list": [
                {"type": "text", "text": repeated, "page_idx": page}
                for page in range(3)
            ]
        },
        page_count=3,
        language="en",
    )

    assert len(normalized["content_list"]) == 1
    assert len(normalized["content_list"][0]["provenance"]) == 3
    assert quality_check(normalized)[0] is True


def test_small_adjacent_ocr_blocks_are_coalesced_within_section():
    service = ChunkingService(
        chunk_size=64,
        chunk_overlap=8,
        min_chunk_size=20,
        tokenizer=lambda text: text.split(),
    )

    chunks = service.chunk_content_list(
        [
            {
                "type": "text",
                "text": "First short OCR block.",
                "page_idx": 0,
                "section_path": ["Overview"],
                "parser": "paddleocr",
            },
            {
                "type": "text",
                "text": "Second short OCR block.",
                "page_idx": 0,
                "section_path": ["Overview"],
                "parser": "paddleocr",
            },
        ]
    )

    assert len(chunks) == 1
    assert "First short OCR block." in chunks[0].content
    assert "Second short OCR block." in chunks[0].content
