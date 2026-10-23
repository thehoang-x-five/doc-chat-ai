# TheDocAI ERD - Current Runtime

Tài liệu này mô tả database hiện tại trong `server/app/db/models.py`, bao gồm persistence P0-P3, learner model, recommendation, approval, recovery lease và outbox.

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
    USER ||--o{ AGENT_RUN : executes
    WORKSPACE ||--o{ AGENT_RUN : scopes
    CONVERSATION ||--o{ AGENT_RUN : triggers
    AGENT_RUN ||--o{ AGENT_STEP : contains
    AGENT_RUN ||--o{ AGENT_TOOL_CALL : records
    AGENT_RUN ||--o{ AGENT_EVIDENCE : collects
    AGENT_RUN ||--o{ AGENT_DECISION : decides
    AGENT_RUN ||--o{ WORKFLOW_OUTBOX : emits
    AGENT_STEP ||--o{ AGENT_TOOL_CALL : invokes
    AGENT_STEP ||--o{ AGENT_DECISION : produces
    AGENT_DECISION ||--o{ HUMAN_APPROVAL : may_require

    DOCUMENT_CATEGORY ||--o{ DOCUMENT : classifies
    DOCUMENT ||--o{ DOCUMENT_VERSION : versions
    DOCUMENT ||--o{ CHUNK : splits
    DOCUMENT ||--o{ JOB : processes
    DOCUMENT_VERSION ||--o{ MULTIMODAL_ASSET : extracts
    DOCUMENT_VERSION ||--o{ DOCUMENT_INDEX_CAPABILITY : reports
    CHUNK ||--o{ CHUNK_EMBEDDING : embeds
    CHUNK ||--o{ MULTIMODAL_ASSET : anchors
    MULTIMODAL_ASSET ||--o{ MULTIMODAL_ASSET_EMBEDDING : embeds
    EMBEDDING_MODEL ||--o{ CHUNK_EMBEDDING : produces

    CONVERSATION ||--o{ MESSAGE : contains
    CONVERSATION ||--o{ CONVERSATION_SUMMARY : summarizes
    CONVERSATION ||--o{ MEMORI_PENDING_FACT : proposes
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

    WORKSPACE ||--o{ MEMORI_ENTITY : scopes
    MEMORI_ENTITY ||--o{ MEMORI_PENDING_FACT : stages
    MEMORI_ENTITY ||--o{ MEMORI_ENTITY_FACT : remembers
    MEMORI_ENTITY ||--o{ MEMORI_KNOWLEDGE_GRAPH : relates
```

## Nhóm bảng hiện tại

| Nhóm | Models |
|---|---|
| Auth và người dùng | `User`, `RefreshToken`, `Notification` |
| Workspace và ACL | `Workspace`, `WorkspaceUser` |
| Học liệu | `DocumentCategory`, `Document`, `DocumentVersion`, `Chunk`, `MultimodalAsset`, `DocumentIndexCapability`, `Job` |
| Chat | `Conversation`, `Message`, `Citation`, `ConversationSummary`, `Summary` |
| Học tập | `StudyQuizSet`, `StudyFlashcardDeck`, `StudyArtifact` |
| AI và embedding | `AIUsage`, `EmbeddingModel`, `ChunkEmbedding`, `MultimodalAssetEmbedding`, `FunctionCallLog` |
| Extraction legacy/compatibility | `ExtractionTemplate`, `ExtractionResult` |
| Memori | `MemoriEntity`, `MemoriPendingFact`, `MemoriEntityFact`, `MemoriFactGraphLink`, `MemoriEntityPreference`, `MemoriEntityAttribute`, `MemoriKnowledgeGraph`, `MemoriProcess`, `MemoriProcessAttribute`, `MemoriSession`, `MemoriConversation`, `MemoriConversationMessage` |
| RAG monitoring | `PatternFeedback`, `PatternMetricsAggregate`, `RoutingAdjustmentRecord`, `MetaPatternUsage` |
| P0-P3 Agent runtime | `AgentRun`, `AgentStep`, `AgentToolCall`, `AgentEvidence`, `AgentDecision`, `HumanApproval`, `WorkflowOutbox` |

## Message metadata

`Message.message_metadata` lưu cấu hình request và runtime metadata theo từng lượt, thay vì khóa mode ở conversation-level.

User message nên chứa:

```json
{
  "mode": "rag_only | hybrid | llm_only",
  "image_generation_mode": false,
  "model_requested": "auto",
  "document_ids": [],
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

`DocumentVersion` quản lý version file; `Chunk` và `ChunkEmbedding` là dữ liệu truy xuất. `Chunk` giữ thêm `section_path`, `bbox_json`, `timestamp_start/end`, `parser` và `source_metadata` để citation có thể truy ngược đúng trang, vùng hoặc thời điểm. `Job` theo dõi OCR/convert, index, enrichment và transformation bền vững. Transformation job lưu thêm `created_by`, `idempotency_key`, `celery_task_id`, `attempt/max_attempts`, `result_json`, `runtime_metadata_json`, `progress/step` và các mốc thời gian để phục hồi sau reload, cancel/retry và truy vết quality.

`MultimodalAsset` lưu một ảnh hoặc bảng đã chuẩn hóa, object key, text hỗ trợ
tìm kiếm, locator và `parent_chunk_id`. `MultimodalAssetEmbedding` lưu vector
riêng theo model; vector ảnh CLIP giữ native dimension trong metadata và được
chuẩn hóa/pad vào cột pgvector 768 chiều. `DocumentIndexCapability` là read
model theo version cho các kênh `text`, `visual`, `table`, `temporal`, `graph`,
gồm status, model, item count và lỗi suy giảm. Citation quan hệ vẫn neo vào
`Chunk`; artifact ID và locator chi tiết nằm trong Agent evidence/metadata.

## Study artifact persistence

- `StudyQuizSet`: cấu trúc quiz/exam, attempt và tiến độ.
- `StudyFlashcardDeck`: deck, card status và reset progress.
- `StudyArtifact`: summary, note, mind map, podcast, video lecture và các transformation khác; nội dung/meta phụ thuộc `artifact_type`.
- Output được lưu vào sổ tay qua API study/memori, không tạo một hệ thống note độc lập thứ hai.

## P0-P3 Agent workflow persistence

Migration `agentic_workflow_v1` đã triển khai các bảng current:

- `agent_runs`: goal, route/variant, versioned state, bounded budget và immutable provenance snapshot.
- `agent_steps`: thứ tự, attempt, worker lease/heartbeat, provider/model/token/cost và summary đầu vào/đầu ra.
- `agent_tool_calls`: tool/version/risk, input hash, backend idempotency key, status, latency và error.
- `agent_evidence`: document/chunk, modality, locator JSON, retrieval/rerank score và provenance.
- `agent_decisions`: claim verification, bốn lựa chọn hợp lệ, confidence và evidence IDs.
- `learning_concepts`, `learner_mastery`, `learning_observations`, `learning_goals`: learner model có scope user/workspace và algorithm version.
- `study_recommendations`: output của Learning Decision Agent, gồm evidence, confidence, alternatives và trạng thái.
- `human_approvals`: được tạo runtime cho learning action có tác động dài hạn; chỉ chủ run được approve/reject và resolution được ghi vào workflow event.
- `workflow_outbox`: event envelope versioned với sequence duy nhất theo run để reload và khử trùng.

Checkpoint hiện nằm trong `agent_runs.state_json/state_version`; không có bảng `agent_checkpoints` riêng. `agent_artifacts` và `agent_feedback` vẫn là target nếu thí nghiệm sau này chứng minh cần thiết.

## Nguồn kiểm chứng

CloudCode credentials remain in encrypted file-backed account records, outside this SQL ERD. `owner_id` is the adding user's direct grant; verified token `google_id` can also match `User.google_id` for the Google owner's access. Email does not create grants or connect other accounts. `default_user_ids` stores private per-user defaults; legacy `is_default` applies only to the direct owner until changed. Unlink clears the adding user's grant; verified Google owner revocation retains their credential, while owner/admin disconnect removes it. These fields require no Alembic migration.

Source migration head tại mốc 04/10/2026 là `ingestion_product_guards_v1`, nối tiếp `chunk_fts_index_v1`. Active-document checksum unique guard hỗ trợ chống upload trùng trong cùng workspace. DB Docker local đã xác nhận `alembic current` ở head và `alembic check` không có upgrade operation vào 05/10; deploy khác vẫn cần kiểm riêng.

- Models: `server/app/db/models.py`
- Migrations: `server/alembic/versions/`
- Schemas: `server/app/schemas/`
- Repository layer: `server/app/db/repos/`
