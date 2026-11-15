# TheDocAI ERD - Current Runtime

## Trợ Lý Sổ Tay (14/11/2026)

Source head mới `notebook_assistant_v1`, parent `reviewed_agent_memory_v1`, thêm
`notebook_assistant_threads` (owner/workspace/page key unique, revision/reset_revision)
và `notebook_assistant_turns` (thread FK cascade, revision và idempotency unique,
cặp question/answer có giới hạn hoặc cùng NULL sau reset, hash/model/provider).
Đây là history riêng theo trang, không phải Conversation/Message hoặc memory fact.
Page ACL được kiểm server từ study fact; page_key dạng draft không có FK tới note.
Reset giữ receipt metadata để chặn replay nhưng xóa question/answer. Trạng thái
migration thực tế/deployment xem [receipt của đợt hợp nhất](agent-build-2026-11-13/SHARED_TURN_RUNTIME_2026_11_14.md).

```mermaid
erDiagram
  users ||--o{ notebook_assistant_threads : owns
  workspaces ||--o{ notebook_assistant_threads : scopes
  notebook_assistant_threads ||--o{ notebook_assistant_turns : records
```

Các hình/plate báo cáo cũ bên dưới là snapshot trước migration mới, không tự
cập nhật thành ERD hiện hành bởi thay đổi Markdown này.

## Bộ nhớ Agent/Nhóm có duyệt (12/11/2026)

Head `reviewed_agent_memory_v1` nối sau `agent_appearance_v1`, thêm
`agent_memory_entries` và `agent_memory_audit`. Mỗi entry có owner/workspace,
revision, status, content/hash, provenance và expiry; CHECK XOR bắt buộc đúng một
target Agent riêng hoặc conversation nhóm. Composite FK target/workspace chặn
nối chéo kho. Audit unique(entry_id,revision) giữ action/hash/time, không giữ
bản sao nội dung; trigger chặn UPDATE audit. Delete API xóa content/provenance
và để lại tombstone/audit, không xóa tin nhắn hay trace lịch sử.

```mermaid
erDiagram
  users ||--o{ agent_memory_entries : owns
  workspaces ||--o{ agent_memory_entries : scopes
  agent_definitions o|--o{ agent_memory_entries : private_target
  conversations o|--o{ agent_memory_entries : shared_group_target
  agent_memory_entries ||--o{ agent_memory_audits : records
```

`memory_propose:v1` tạo pending + Notification trong cùng transaction; approved
unexpired mới được tool đọc. CAS review và kiểm lại revision/expiry trước
model/tool/publication không phải durable continuation hay consolidation.
Đây là delta mới nhất; ảnh/schema xuất trước đây dưới đây giữ nguyên ngày,
không phải sơ đồ đầy đủ đã tái sinh cho head mới. Các phần Agent foundation
09/11 bên dưới là lịch sử; runtime độc lập hiện được mô tả trong
[review tích hợp](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md).

## Bổ sung Agent cấu hình riêng (09/11/2026)

Migration `dynamic_agent_definitions_v1` thêm `agent_definitions`,
`agent_config_revisions` và `conversation_agent_memberships`. Definition theo
owner/workspace, history append-only full snapshot có actor; membership dùng
composite FK Agent/workspace và conversation/workspace để ngăn nối chéo tenant.
Conversation thêm unique `(id,workspace_id)`. Delete Agent là soft-delete, giữ
history; migration downgrade chỉ được kiểm trên DB dùng riêng.

```mermaid
erDiagram
  users ||--o{ agent_definitions : owns
  workspaces ||--o{ agent_definitions : scopes
  agent_definitions ||--o{ agent_config_revisions : versions
  agent_definitions ||--o{ conversation_agent_memberships : joins
  conversations ||--o{ conversation_agent_memberships : contains
```

Đây là foundation cấu hình/membership, chưa thêm custom Agent execution hoặc
Agent-to-Agent messages. [Schema/API/migration receipt](agent-build-2026-11-09/BACKEND.md).
Các ảnh/schema manifest và tổng số bảng phía dưới là snapshot có ngày trước
lát cắt này; chưa tái sinh để tránh thay bằng chứng lịch sử.

## Bổ sung lịch và việc học (04/11/2026)

Migration `learning_planner_v1` thêm hai bảng cá nhân:

```mermaid
erDiagram
  users ||--o{ learning_tasks : owns
  workspaces ||--o{ learning_tasks : scopes
  users ||--o{ learning_calendar_events : owns
  workspaces ||--o{ learning_calendar_events : scopes
  learning_tasks o|--o{ learning_calendar_events : schedules
  learning_calendar_events o|--o{ learning_calendar_events : overrides
```

`learning_tasks`: title/notes, todo/doing/done, due_date, archived, liên kết
quiz/deck/artifact/goal/conversation, version. `learning_calendar_events`:
start/end/tzid/all_day, RRULE, excluded_keys, reminders, task_id, parent_id,
occurrence_key, version. FK xóa task đặt liên kết NULL; xóa chuỗi cascade ngoại
lệ. Unique(parent_id,occurrence_key), scope indexes và row lock/version bảo vệ
ghi. Đây là việc và lịch do người dùng quản lý, không phải learning observation.

Tài liệu này mô tả ORM trong `server/app/db/models.py`, bao gồm persistence
P0-P3, learner model, recommendation, approval, recovery lease và outbox.

Stop/reconnect13/11 dùng các cột `AgentRun.status/state_version/state_json` và
`WorkflowOutbox` hiện có; không thêm bảng hay migration. Child lưu root pointer
ngay tại admission; Stop cancel root/open children/event trong cùng transaction.
Đây chưa phải schema record durable human wait/reply/resume.

**Phân biệt hiện hành / đề xuất:** bốn bảng `pattern_feedback`, `pattern_metrics`,
`routing_adjustments`, `meta_pattern_usage` hiện có ORM/migration nhưng chưa có
caller DB trong runtime; feedback và monitor hiện dùng RAM. Chúng đứng riêng
trong ERD vì chưa có FK. [ERD mục tiêu để triển khai](uml/targets/README.md)
được vẽ riêng: 60 bảng / 127 FK nếu triển khai delta đề xuất, không phải schema
đã chạy. Nét chấm / nền vàng đánh dấu phần cần thêm hoặc thay đổi.

## Hình dùng trong báo cáo

- [Thư viện hình PNG/SVG/PDF và Word](uml/report/index.html).
- [ERD đầy đủ dạng SVG](uml/report/svg/erd_all_tables.svg): toàn bộ 57 bảng và
  105 ràng buộc khóa ngoại từ ORM, phóng to không vỡ nét.
- [ERD toàn bộ trong một ảnh PNG](uml/report/posters/erd_all_tables.png): mọi cột
  và quan hệ, khoảng 8.427 x 7.121 px; dùng zoom / poster, không ép đọc mọi chữ trên A4.
- [Từ điển mọi cột và khóa ngoại](uml/report/schema_dictionary.md),
  [metadata JSON](uml/report/schema.json) để kiểm đối chiếu.
- [Bộ hình chia miền PDF](uml/report/report_figures.pdf) và
  [Word tiếng Việt có sẵn hình](uml/report/report_figures_vi.docx). Plate theo nhóm tối đa ba
  bảng để đọc ở kích thước trang báo cáo; các FK đi miền khác tra dictionary.

Sơ đồ được sinh từ SQLAlchemy metadata, không đọc dữ liệu hay kết nối DB.
Tiêu đề và chú giải bộ ERD đã chuyển sang tiếng Việt; tên bảng/cột, kiểu và
định danh constraint giữ nguyên để tra source. Plate không chứa mọi thuộc tính:
dùng full ERD / từ điển khi cần tất cả cột hoặc FK đi sang miền khác.
Đây không phải kết quả `alembic check` trên database đang triển khai. Khóa FK
nullable, unique và PK ghép được giữ; ID nằm trong JSON/ARRAY không bị vẽ thành
ràng buộc SQL giả. API key/account CloudCode file-backed, Redis, MinIO và Neo4j
không phải bảng PostgreSQL và không được tự thêm vào ERD.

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
    DOCUMENT_VERSION ||--o{ CHUNK : splits
    DOCUMENT_VERSION |o--o{ JOB : processes
    WORKSPACE ||--o{ JOB : scopes
    WORKSPACE ||--o| WORKSPACE_GRAPH_PUBLICATION : fences
    JOB |o--o{ WORKSPACE_GRAPH_PUBLICATION : publishing_job
    DOCUMENT ||--o{ GRAPH_CHUNK_MAPPING : maps
    DOCUMENT_VERSION ||--o{ GRAPH_CHUNK_MAPPING : maps
    CHUNK ||--o{ GRAPH_CHUNK_MAPPING : anchors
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
    MEMORI_ENTITY_FACT ||--o{ MEMORI_FACT_GRAPH_LINK : supports
    MEMORI_KNOWLEDGE_GRAPH ||--o{ MEMORI_FACT_GRAPH_LINK : evidenced_by

    WORKSPACE ||--o{ LEARNING_CONCEPT : defines
    USER ||--o{ LEARNER_MASTERY : owns
    LEARNING_CONCEPT ||--o{ LEARNER_MASTERY : estimates
    USER ||--o{ LEARNING_OBSERVATION : records
    LEARNING_CONCEPT |o--o{ LEARNING_OBSERVATION : observes
    USER ||--o{ LEARNING_GOAL : sets
    AGENT_RUN |o--o{ STUDY_RECOMMENDATION : proposes
    AGENT_DECISION |o--o{ STUDY_RECOMMENDATION : supports
```

Core ERD trên chỉ là phép chiếu, không liệt kê mọi FK. Lượt đối chiếu 26/10 sửa
đường `Chunk -> DocumentVersion` và `Job -> DocumentVersion` (không có FK trực
tiếp tới Document), bỏ FK `Citation -> Document` không tồn tại, bổ sung graph
publication/mapping, learner và fact-graph provenance. Bộ sinh mới là bản đầy đủ.

## Nhóm bảng hiện tại

| Nhóm | Models |
|---|---|
| Auth và người dùng | `User`, `RefreshToken`, `Notification` |
| Workspace và ACL | `Workspace`, `WorkspaceUser` |
| Học liệu | `DocumentCategory`, `Document`, `DocumentVersion`, `Chunk`, `GraphChunkMapping`, `WorkspaceGraphPublication`, `MultimodalAsset`, `DocumentIndexCapability`, `Job` |
| Chat | `Conversation`, `Message`, `Citation`, `ConversationSummary`, `Summary` |
| Học tập | `StudyQuizSet`, `StudyFlashcardDeck`, `StudyArtifact` |
| Trạng thái/quyết định học | `LearningConcept`, `LearnerMastery`, `LearningObservation`, `LearningGoal`, `StudyRecommendation` |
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
  "mode": "hybrid",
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

Citation gắn với từng assistant message. Lượt mới không được kế thừa citation của lượt trước. Từ 02/11, request mới chỉ có policy kết hợp; metadata lịch sử giữ nguyên, không cần migration bảng.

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

Rà soát source 26/10: quiz grading mới lưu answers và `server-quiz-grading:v1`
trong JSON attempt/observation hiện có; không thêm bảng hoặc migration để đổi
điểm client cũ thành điểm đã chấm server. Đã đối chiếu nhóm bảng/contract ORM,
không chạy `alembic check` trên DB đích trong lượt audit tài liệu này.

CloudCode credentials remain in encrypted file-backed account records, outside this SQL ERD. `owner_id` is the adding user's direct grant; verified token `google_id` can also match `User.google_id` for the Google owner's access. Email does not create grants or connect other accounts. `default_user_ids` stores private per-user defaults; legacy `is_default` applies only to the direct owner until changed. Unlink clears the adding user's grant; verified Google owner revocation retains their credential, while owner/admin disconnect removes it. These fields require no Alembic migration.

Source migration head tại mốc 04/10/2026 là `ingestion_product_guards_v1`, nối tiếp `chunk_fts_index_v1`. Active-document checksum unique guard hỗ trợ chống upload trùng trong cùng workspace. DB Docker local đã xác nhận `alembic current` ở head và `alembic check` không có upgrade operation vào 05/10; deploy khác vẫn cần kiểm riêng.

- Models: `server/app/db/models.py`
- Migrations: `server/alembic/versions/`
- Schemas: `server/app/schemas/`
- Repository layer: `server/app/db/repos/`
