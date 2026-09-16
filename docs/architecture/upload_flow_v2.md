# Upload và Source Ingestion - Current Architecture

## Phạm vi

Kho học liệu nhận ba loại đầu vào:

1. File upload: PDF, Office, text/Markdown, ảnh, audio và video trong allowlist của backend.
2. Link Web/YouTube: backend tải nội dung hoặc transcript theo source adapter.
3. Văn bản đã sao chép: lưu như text source rồi đi qua index pipeline.

Audio/video trên máy người dùng phải upload file. Không khuyến khích dán direct `.mp3`/`.mp4` URL vào flow Web.

## Luồng tổng quát

```mermaid
flowchart TD
    FE[KnowledgeBase] --> INPUT{Input type}
    INPUT -->|File| UPLOAD[Multipart or presigned upload]
    INPUT -->|Web/YouTube| URL[POST documents/upload-url]
    INPUT -->|Pasted text| TEXT[Create text source]

    UPLOAD --> VALIDATE[Validate extension, MIME, size, ACL]
    URL --> SSRF[URL validation + SSRF protection]
    VALIDATE --> STORE[(MinIO original)]
    SSRF --> EXTRACT[SourceExtractionService]
    TEXT --> NORMALIZE[Normalized content]
    STORE --> ROUTE{Content router}

    ROUTE -->|Text/Markdown| DIRECT[Direct text extraction]
    ROUTE -->|Digital PDF/Office| DOCLING[Docling structural parser]
    ROUTE -->|Image/scanned content| PADDLE[PaddleOCR]
    ROUTE -->|Audio/video| MEDIA[Audio extraction + ASR]
    EXTRACT -->|Web| WEB[Readable page extraction]
    EXTRACT -->|YouTube captions| CAPTION[Caption/transcript]
    EXTRACT -->|No captions| YTDLP[yt-dlp audio-only fallback + ASR]

    DIRECT --> NORMALIZE
    DOCLING --> NORMALIZE
    PADDLE --> NORMALIZE
    MEDIA --> NORMALIZE
    WEB --> NORMALIZE
    CAPTION --> NORMALIZE
    YTDLP --> NORMALIZE

    NORMALIZE --> QUALITY[Quality gate]
    QUALITY -->|fail| FAILED[FAILED + actionable error]
    QUALITY -->|pass| OUTPUT[Persist text/markdown/structured output]
    OUTPUT --> INDEXQ[Index queue]
    OUTPUT --> ENRICHQ[Enrichment queue]
    INDEXQ --> INDEX[Chunk + embedding + pgvector]
    INDEX --> BASIC[READY_BASIC]
    ENRICHQ --> GRAPH[Graph extraction + Neo4j]
    GRAPH --> ENRICHED[READY_ENRICHED]
```

## File upload

Hai entry point được hỗ trợ:

- `POST /api/v1/documents/upload`: multipart qua backend.
- `POST /api/v1/workspaces/{workspace_id}/documents/presigned-upload`, sau đó `POST /api/v1/documents/{document_id}/presigned-confirm`: upload trực tiếp MinIO.

Backend phải commit `Document`, `DocumentVersion` và `Job` trước khi dispatch Celery để worker không đọc một transaction chưa tồn tại.

## Parser routing

| Source | Active path | Ghi chú |
|---|---|---|
| `.txt`, `.md`, text-like | Direct parser | Không OCR |
| Digital PDF/Office | Docling | Giữ cấu trúc đoạn/bảng ở mức parser hỗ trợ |
| Ảnh hoặc scan | PaddleOCR | Active OCR/sub-OCR path |
| Audio/video file | Media extraction + ASR | Tách audio trước, không OCR toàn video |
| Web | HTTP fetch + readable text extraction | SSRF, redirect, timeout và size limit bắt buộc |
| YouTube | Transcript/caption trước | Không caption thì yt-dlp audio-only + ASR |

Surya là legacy, không thuộc active upload path.

## Media processing

File audio/video upload được xử lý nền bằng Celery. Với YouTube không có caption, implementation hiện tại chạy `yt-dlp` và fallback ASR trong request `upload-url`; các lệnh blocking/local ASR đã được đẩy qua `asyncio.to_thread`, nên không khóa event loop nhưng request vẫn phải chờ và chưa có durable job/retry như Celery. Đây là giới hạn hiện tại cần chuyển sang queue trong giai đoạn hardening.

Thứ tự ưu tiên:

1. Transcript/caption sẵn có.
2. Cloud ASR khi user/provider key hợp lệ và policy cho phép.
3. Local faster-whisper trong worker.

YouTube fallback dùng `yt-dlp` để tải audio stream, không tải toàn bộ video nếu chỉ cần transcript. Transcript giữ timestamp dạng `[MM:SS]` hoặc `[HH:MM:SS]` để RAG citation trỏ được vị trí phát.

## Normalized output

Parser khác nhau phải hội tụ về contract chung:

- plain text phục vụ search/fallback;
- Markdown phục vụ viewer và context;
- structured content cho table/image/page/timestamp metadata;
- parser/language/confidence/warning metadata.

Không gắn nhãn `OCR Text` cho mọi source; frontend dùng nhãn `Text` vì nội dung có thể đến từ parser, Web hoặc ASR.

## Index và enrichment

```text
normalized content
  -> sentence/semantic chunking
  -> embedding batch
  -> PostgreSQL chunk + pgvector
  -> READY_BASIC
  -> graph enrichment
  -> Neo4j
  -> READY_ENRICHED
```

Nếu `STRICT_NEO4J=false`, enrichment lỗi giữ document ở `READY_BASIC` và lưu lỗi enrichment riêng. Nếu strict policy được bật, lỗi graph phải phản ánh đúng state đã cấu hình; không biến lỗi enrichment thành lỗi upload giả.

Graph enrichment dùng namespace riêng theo `workspace_id`, xóa dữ liệu của mọi version cũ trước khi re-enrich và chạy model nền cấu hình bởi `GRAPH_RAG_ENRICHMENT_MODEL`. Job lỗi được retry và giữ trạng thái `ERROR` có `error_message`; lỗi Graph không bị nuốt im lặng. Khi query, LightRAG trả structured evidence qua `aquery_data()` và `GraphEvidenceResolver` chỉ chấp nhận evidence ánh xạ được về chunk UUID thật trong PostgreSQL.

Với tài liệu `READY_BASIC` có enrichment lỗi, Knowledge Base hiển thị dấu cảnh báo `!`. Người dùng có quyền ghi có thể bấm dấu này để gọi `POST /documents/{id}/retry-enrichment`. Luồng chỉ dùng lại `structured.json` của phiên bản mới nhất và xếp job Graph vào queue `enrichment`; không OCR, chunk hoặc tạo version mới. Nhiều lần bấm khi job còn `QUEUED`, `RUNNING` hoặc `RETRYING` trả về cùng job. Worker đồng bộ `processing_progress` và `processing_step` vào document tại các mốc queue, load, prepare, initialize, build và complete. UI hiển thị thanh tiến độ theo các trường này và polling cho đến khi tài liệu thành `READY_ENRICHED` hoặc enrichment lỗi trở lại, kể cả khi người dùng đổi route rồi quay lại.

## Trạng thái

| Status | Ý nghĩa | Searchable |
|---|---|---|
| `NEW` | Đã tạo metadata | Không |
| `UPLOADING` | Đang direct upload | Không |
| `INDEXING` | Đang parse/index/enrich theo strict policy | Không hoặc chưa hoàn chỉnh |
| `READY_BASIC` | Chunk/vector index sẵn sàng | Có |
| `READY_ENRICHED` | Vector và graph sẵn sàng | Có |
| `FAILED` | Stage bắt buộc thất bại | Không |
| `ARCHIVED`/`DELETED` | Không dùng trong retrieval | Không |

Frontend polling theo document/job state và hiển thị tiến độ/lỗi realtime. Khi trạng thái chuyển sang `FAILED`, toast phải chứa lỗi backend đã sanitize, không chỉ ghi “xử lý thất bại”.

## Docker workers

| Service | Queue | Concurrency hiện tại |
|---|---|---|
| `celery-worker-ocr` | `ocr,convert` | 2 |
| `celery-worker-index` | `index,default` | 4 |
| `celery-worker-enrichment` | `enrichment` | 1 |

## Security và resource limits

- Validate extension, MIME, magic bytes, file size và ownership.
- URL adapter chặn private/loopback/link-local target và kiểm tra lại sau redirect.
- Download có timeout, streaming size limit và cleanup temp file.
- `yt-dlp`/`ffmpeg` chạy với timeout và argument list, không ghép shell command từ input.
- ASR/OCR có task timeout, retry hữu hạn và worker isolation.
- File gốc chỉ được tải qua endpoint có ACL hoặc presigned URL ngắn hạn.

## Source files

- `frontend/src/routes/KnowledgeBase.tsx`
- `frontend/src/components/common/DocumentViewer.tsx`
- `server/app/api/v1/documents.py`
- `server/app/services/documents/document_service.py`
- `server/app/services/documents/source_extraction_service.py`
- `server/app/queue/tasks/ocr.py`
- `server/app/queue/tasks/index.py`
- `server/app/queue/tasks/enrichment.py`
- `server/app/core/engines/ocr.py`
- `server/app/core/engines/paddleocr_engine.py`

Sơ đồ tương ứng: [upload_workflow_new.puml](../uml/upload_workflow_new.puml).
