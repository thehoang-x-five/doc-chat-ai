# TheDocAI ERD - Current Baseline

Tài liệu này mô tả database hiện tại trong `server/app/db/models.py`. Các bảng Multi-Agent chưa được triển khai được liệt kê riêng ở cuối và không xuất hiện trong ERD current.

## Core ERD

```mermaid
erDiagram
    USER ||--o{ REFRESH_TOKEN : owns
    USER ||--o{ NOTIFICATION : receives
    USER ||--o{ WORKSPACE_USER : joins
    WORKSPACE ||--o{ WORKSPACE_USER : has
    WORKSPACE ||--o{ DOCUMENT_CATEGORY : organizes
    WORKSPACE ||--o{ DOCUMENT : contains
    WORKSPACE ||--o{ CONVERSATION : contains

    DOCUMENT_CATEGORY ||--o{ DOCUMENT : classifies
    DOCUMENT ||--o{ DOCUMENT_VERSION : versions
    DOCUMENT ||--o{ CHUNK : splits
    DOCUMENT ||--o{ JOB : processes
    CHUNK ||--o{ CHUNK_EMBEDDING : embeds
    EMBEDDING_MODEL ||--o{ CHUNK_EMBEDDING : produces

    CONVERSATION ||--o{ MESSAGE : contains
    CONVERSATION ||--o{ CONVERSATION_SUMMARY : summarizes
    MESSAGE ||--o{ CITATION : supports
    DOCUMENT ||--o{ CITATION : cited_by
    CHUNK ||--o{ CITATION : anchors

    WORKSPACE ||--o{ STUDY_QUIZ_SET : owns
    WORKSPACE ||--o{ STUDY_FLASHCARD_DECK : owns
    WORKSPACE ||--o{ STUDY_ARTIFACT : owns
    USER ||--o{ STUDY_QUIZ_SET : creates
    USER ||--o{ STUDY_FLASHCARD_DECK : creates
    USER ||--o{ STUDY_ARTIFACT : creates

    USER ||--o{ AI_USAGE : consumes
    WORKSPACE ||--o{ AI_USAGE : scopes
    USER ||--o{ FUNCTION_CALL_LOG : invokes
    WORKSPACE ||--o{ FUNCTION_CALL_LOG : scopes
```

## Nhóm bảng hiện tại

| Nhóm | Models |
|---|---|
| Auth và người dùng | `User`, `RefreshToken`, `Notification` |
| Workspace và ACL | `Workspace`, `WorkspaceUser` |
| Học liệu | `DocumentCategory`, `Document`, `DocumentVersion`, `Chunk`, `Job` |
| Chat | `Conversation`, `Message`, `Citation`, `ConversationSummary`, `Summary` |
| Học tập | `StudyQuizSet`, `StudyFlashcardDeck`, `StudyArtifact` |
| AI và embedding | `AIUsage`, `EmbeddingModel`, `ChunkEmbedding`, `FunctionCallLog` |
| Extraction legacy/compatibility | `ExtractionTemplate`, `ExtractionResult` |
| Memori | `MemoriEntity`, `MemoriEntityFact`, `MemoriEntityPreference`, `MemoriEntityAttribute`, `MemoriKnowledgeGraph`, `MemoriProcess`, `MemoriProcessAttribute`, `MemoriSession`, `MemoriConversation`, `MemoriConversationMessage` |
| RAG monitoring | `PatternFeedback`, `PatternMetricsAggregate`, `RoutingAdjustmentRecord`, `MetaPatternUsage` |

## Message metadata

`Message.message_metadata` lưu cấu hình request và runtime metadata theo từng lượt, thay vì khóa mode ở conversation-level.

User message nên chứa:

```json
{
  "mode": "rag_only | hybrid | llm_only",
  "image_generation_mode": false,
  "model_requested": "auto",
  "document_ids": [],
  "tags": [],
  "has_image": false,
  "request_source": "new_message | edit_reprocess"
}
```

Assistant message có thể chứa:

```json
{
  "mode": "hybrid",
  "provider": "cloudcode",
  "model_used": "...",
  "tool_calls": [],
  "quality": {},
  "cache_hit": false,
  "latency_ms": 0,
  "trace_id": "..."
}
```

Citation gắn với từng assistant message. Lượt LLM-only không được kế thừa citation của lượt RAG trước.

## Document lifecycle

```text
NEW/UPLOADING
  -> INDEXING
  -> READY_BASIC
  -> READY_ENRICHED

Failure may transition to FAILED.
Archive/delete is controlled separately from processing status.
```

`DocumentVersion` quản lý version file; `Chunk` và `ChunkEmbedding` là dữ liệu truy xuất. `Job` theo dõi OCR/convert, index, enrichment và transformation bền vững. Transformation job lưu thêm `created_by`, `idempotency_key`, `celery_task_id`, `attempt/max_attempts`, `result_json`, `runtime_metadata_json`, `progress/step` và các mốc thời gian để phục hồi sau reload, cancel/retry và truy vết quality.

## Study artifact persistence

- `StudyQuizSet`: cấu trúc quiz/exam, attempt và tiến độ.
- `StudyFlashcardDeck`: deck, card status và reset progress.
- `StudyArtifact`: summary, note, mind map, podcast, video lecture và các transformation khác; nội dung/meta phụ thuộc `artifact_type`.
- Output được lưu vào sổ tay qua API study/memori, không tạo một hệ thống note độc lập thứ hai.

## Target Multi-Agent schema

Các bảng sau là mục tiêu trong [MULTI_AGENT_THESIS_UPGRADE_PLAN.md](./MULTI_AGENT_THESIS_UPGRADE_PLAN.md), chưa phải current database:

- `agent_runs`
- `agent_steps`
- `agent_artifacts`
- `agent_evidence`
- `agent_decisions`
- `agent_checkpoints`
- `agent_feedback`

Migration chỉ được thêm khi workflow engine được triển khai. Không thêm các bảng rỗng chỉ để khớp sơ đồ mục tiêu.

## Nguồn kiểm chứng

- Models: `server/app/db/models.py`
- Migrations: `server/alembic/versions/`
- Schemas: `server/app/schemas/`
- Repository layer: `server/app/db/repos/`
