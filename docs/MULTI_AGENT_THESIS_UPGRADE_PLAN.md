# Kế hoạch nâng cấp TheDocAI thành hệ thống AI đa tác tử tự chủ

## 1. Thông tin đề tài

**Tên tiếng Việt:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.

**Tên tiếng Anh:** An Autonomous Multi-Agent AI System for Multimodal Learning Analytics and Personalized Learning Decision Support.

**Repository phát triển chính:** `C:\Users\THINKPAD\Documents\GitHub\doc-chat-ai`

**Repository dùng để nộp/đóng gói:** `C:\Users\THINKPAD\Documents\GitHub\DuanCNTT`

`doc-chat-ai` là source of truth. Không phát triển hai codebase song song. `DuanCNTT` chỉ nhận bản đồng bộ theo milestone đã kiểm thử, tài liệu báo cáo, sơ đồ và release phục vụ nộp bài.

### 1.1. Trạng thái và thứ tự source of truth

Tài liệu này mô tả **kiến trúc đích**, không khẳng định các Agent đã được triển khai. Thứ tự ưu tiên khi có mâu thuẫn:

1. Code, migration và test đang chạy: trạng thái hiện tại của sản phẩm.
2. `WEEK_04_RESEARCH_PROGRESS_REPORT.md`: phạm vi ngắn gọn đã trình giảng viên.
3. `RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`: câu hỏi nghiên cứu, dữ liệu, baseline và giao thức thực nghiệm.
4. `research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx`: danh mục paper, dataset và mô hình đối sánh.
5. Tài liệu này: lộ trình kiến trúc và triển khai sau khi vượt Research Gate.
6. `MULTI_AGENT_TWO_PERSON_WORK_BREAKDOWN.md`: phân công thực thi cho hai thành viên.

**Research Gate:** trước khi thay đổi lớn `ChatPipeline`, tạo Agent runtime hoặc migration trace, nhóm phải được giảng viên thống nhất bài toán, ba RQ, nhánh thực nghiệm chính, dataset, baseline và metrics. Trong thời gian chờ duyệt chỉ làm paper review, kiểm tra license/dataset, evaluation harness, lưu baseline hiện tại và thiết kế contract không xâm lấn.

---

## 2. Mục tiêu tổng quát

Nâng cấp TheDocAI từ một nền tảng chat RAG và tạo học liệu thành một hệ thống có khả năng:

1. Tiếp nhận và phân tích học liệu đa phương thức gồm PDF, Office, bảng dữ liệu, ảnh, website, YouTube, audio và video.
2. Tự phân tích mục tiêu phức tạp, lập kế hoạch, lựa chọn công cụ, quan sát kết quả, kiểm chứng và lập kế hoạch lại trong giới hạn cho phép.
3. Xây dựng mô hình người học từ lịch sử chat, kết quả quiz/đề thi, flashcard, ghi chú và tiến độ học.
4. Đề xuất quyết định học tập cá nhân có giải thích, bằng chứng, độ tin cậy và phương án thay thế.
5. Cho phép Chat tạo Study Artifact và sử dụng lại artifact trong Transformations, Dashboard và Sổ tay học tập.
6. Lưu vết toàn bộ quá trình thực thi để debug, đánh giá thực nghiệm và giải thích quyết định.
7. So sánh định lượng LLM trực tiếp, RAG thông thường và Multi-Agent RAG.

---

## 3. Phạm vi và nguyên tắc kiến trúc

### 3.1. Nguyên tắc quan trọng nhất

Không biến mọi module thành Agent.

- Thành phần nhận input, thực hiện chức năng cố định và trả output là **Tool/Service**.
- Thành phần có mục tiêu, state, quyền lựa chọn hành động/tool, đánh giá kết quả và quyết định bước tiếp theo mới là **Agent**.
- Workflow node cố định không mặc nhiên là Agent.
- `PatternOrchestrator`, `FunctionCallingService`, OCR, ASR, retrieval và artifact generator hiện tại chưa phải là các Agent độc lập.

### 3.2. Phạm vi Agent cốt lõi

Chỉ triển khai bốn Agent bắt buộc:

1. `CoordinatorAgent`
2. `MultimodalEvidenceAgent`
3. `LearningDecisionAgent`
4. `CriticVerificationAgent`

Agent bổ sung chỉ được tạo khi chứng minh được rằng module cần tự chọn hành động và có vòng lặp riêng. Không tạo `OCRAgent`, `QuizAgent`, `VectorSearchAgent` hoặc `MemoryAgent` nếu chúng chỉ gọi một hàm cố định.

### 3.3. Ngoài phạm vi phiên bản luận văn

- Agent tổng quát cho email, tài chính, du lịch hoặc tự động hóa ngoài học tập.
- Cho Agent tự thực thi code hệ thống không sandbox.
- Tự thay đổi/xóa dữ liệu mà không có chính sách hoặc xác nhận.
- Huấn luyện foundation model từ đầu.
- Thay thế toàn bộ pipeline đang chạy trong một lần triển khai.
- Công khai chain-of-thought nội bộ. UI chỉ hiển thị kế hoạch, hành động, bằng chứng và tóm tắt lý do an toàn.

---

## 4. Tài sản hiện có được tái sử dụng

| Năng lực hiện tại | File/miền chính | Cách sử dụng trong kiến trúc mới |
|---|---|---|
| Chat SSE, lưu message, edit/regenerate | `conversation/chat_pipeline.py`, `api/v1/chat.py` | Giữ API và contract tương thích; thêm router/workflow ở phía trên |
| Ba mode RAG-only/Hybrid/LLM-only | Chat FE/BE | Trở thành policy bắt buộc cho mọi Agent/Tool |
| Hybrid retrieval | `search/hybrid_retriever_service.py` | Tool tìm bằng chứng tài liệu |
| Query rewrite/rerank/Graph RAG | `search`, `rag_patterns`, Neo4j | Tool và strategy của Evidence Agent |
| Memori, rolling summary, graph memory | `memori`, `rolling_summary_service.py` | Context và learner signals; không xem là nguồn factual độc lập trong RAG-only |
| Quality pipeline | `quality/*` | Tool kiểm chứng của Critic Agent |
| Function calling và document tools | `tools/function_calling_service.py`, `tools_service_v2.py` | Chuẩn hóa thành Tool Registry; loại bỏ router trùng lặp dần |
| Study Artifact, quiz, flashcard | `study/study_practice_service.py`, `api/v1/study.py` | Artifact tools dùng chung cho Chat và Transformations |
| Artifact render/export | `ArtifactViewer.tsx`, `study_artifact_export_service.py` | Renderer thống nhất cho artifact trả từ Agent |
| Document ingestion đa nguồn | document services + Celery workers | Tools nền; giữ async queue hiện tại |
| Provider/model/API-key routing | `infrastructure/ai_providers`, AIConfig | Model policy dùng chung cho Agent và tool LLM |
| Auth/RBAC/workspace isolation | API deps, workspace services | Bắt buộc truyền qua `ExecutionContext`, Agent không tự đặt user/workspace |

### 4.1. Những vấn đề hiện tại cần giải quyết

- `chat_pipeline.py` đang chứa quá nhiều trách nhiệm và dài hơn 3.500 dòng.
- Flow chủ yếu là imperative; state trung gian nằm trong biến cục bộ nên khó resume/retry từng bước.
- `trace_id` mới là request trace, chưa có persistent Agent Run/Step/Tool Call.
- Tool output chưa có contract bằng chứng thống nhất cho mọi loại nguồn.
- Chat và Transformations đang dùng các entry point khác nhau để tạo kết quả học tập.
- Learner profile hiện rải ở Memori, quiz, flashcard và artifact metadata, chưa có mastery model có cấu trúc.
- Quality checks hiện chủ yếu đánh giá câu trả lời RAG, chưa đánh giá quyết định học tập và kế hoạch Agent.

---

## 5. Kiến trúc đích

```text
Frontend
  Chat.tsx / Transformations.tsx / Dashboard.tsx
                |
                v
API Gateway + Auth + Workspace Policy + Rate Limit
                |
                v
Request Router
  |-- Fast Chat Workflow
  |-- Standard RAG Workflow
  `-- Multi-Agent Workflow
          |
          v
     CoordinatorAgent
       /       |       \
      v        v        v
 Evidence   Decision   Critic
  Agent      Agent      Agent
      \        |        /
       `---- Tool Registry ----'
              |
  Retrieval / Neo4j / OCR / ASR / Table Analysis
  Memory / Learner Profile / Artifact / Quality / Citation
              |
              v
 Persistent State + Trace + Evidence + Study Artifact
```

### 5.1. Ba nhánh thực thi

#### Fast Chat Workflow

Dùng cho greeting, hội thoại đơn giản, LLM-only và câu hỏi không cần nhiều bước. Không khởi chạy bốn Agent chỉ để trả lời một câu đơn giản.

#### Standard RAG Workflow

Dùng cho một câu hỏi tài liệu có mục tiêu rõ: retrieve, rerank, generate, verify và citation. Có state/trace nhưng không bắt buộc gọi nhiều Agent.

#### Multi-Agent Workflow

Dùng khi yêu cầu có ít nhất một trong các đặc điểm:

- Nhiều bước phụ thuộc nhau.
- Nhiều loại nguồn hoặc nhiều modality.
- Cần phân tích lịch sử học tập và ra quyết định.
- Cần tạo nhiều artifact theo kế hoạch.
- Cần kiểm chứng/lập lại kế hoạch sau khi hành động.

Ví dụ:

> Đọc chương 3 và video bài giảng, phân tích các câu tôi làm sai, xác định ba kiến thức yếu nhất, lập lịch ôn 5 ngày và tạo đề kiểm tra cuối kỳ.

---

## 6. Trách nhiệm của từng Agent

### 6.1. CoordinatorAgent

**Mục tiêu:** biến yêu cầu phức tạp thành kế hoạch có thể thực thi và điều phối toàn bộ run.

**Đầu vào:** mục tiêu người dùng, mode, workspace scope, conversation context, model policy, budget.

**Quyền hạn:** phân loại độ phức tạp; tạo/sửa kế hoạch; chọn Agent tiếp theo; chạy song song các bước độc lập; dừng theo mục tiêu/budget; yêu cầu xác nhận; re-plan trong giới hạn.

**Không được:** trực tiếp truy cập DB, file hoặc Neo4j; mọi thao tác phải qua Tool Registry.

### 6.2. MultimodalEvidenceAgent

**Mục tiêu:** thu thập đủ bằng chứng có thể truy nguyên để phục vụ trả lời hoặc quyết định.

- Xác định modality và nguồn cần dùng.
- Chọn hybrid retrieval, graph search, transcript search, OCR region hoặc table analysis.
- Đánh giá độ phủ, độ liên quan và mâu thuẫn của bằng chứng.
- Retrieval lại khi bằng chứng chưa đủ.
- Trả `EvidenceBundle`, không trả câu trả lời cuối.

### 6.3. LearningDecisionAgent

**Mục tiêu:** đưa ra quyết định học tập cá nhân từ evidence và learner state.

- Xác định lỗ hổng kiến thức.
- Ước lượng mastery và forgetting risk.
- Xếp hạng các hành động học tập khả thi.
- Đề xuất chủ đề, độ khó, tài liệu, lịch ôn và artifact cần tạo.
- Trả decision có lý do tóm tắt, confidence, evidence và phương án thay thế.

### 6.4. CriticVerificationAgent

**Mục tiêu:** không cho kết quả thiếu nguồn, mâu thuẫn hoặc quyết định không hợp lý đi đến người dùng.

- Kiểm tra faithfulness, grounding, citation, số liệu và coverage.
- Kiểm tra decision có dùng đúng learner signals không.
- Phát hiện nguồn yếu hoặc prompt injection từ tài liệu.
- Chấp nhận, yêu cầu sửa hoặc yêu cầu re-plan.
- Không sửa âm thầm; luôn tạo verification result có trace.

---

## 7. Tool/Service catalog

### 7.1. Tools hiện có cần bọc lại

- `count_documents`, `list_documents`, `search_documents`
- `get_document_info`, `get_document_chunks`, `search_document_content`
- `get_recent_documents`, `get_document_stats`
- `create_quiz`, `create_flashcards`
- Hybrid retrieval, query rewrite và rerank adapters
- Neo4j/Memori graph search adapters
- Guardrails, safety, grounding, hallucination, fact check adapters
- Study artifact generate/export adapters
- Provider/model completion adapters

### 7.2. Tools cần bổ sung

1. `search_multimodal_evidence`
2. `get_media_transcript_range`
3. `get_image_region_evidence`
4. `analyze_table_data`
5. `get_learner_profile`
6. `get_learning_observations`
7. `update_mastery_estimate`
8. `rank_learning_actions`
9. `create_study_artifact`
10. `verify_evidence_bundle`
11. `verify_learning_decision`
12. `request_human_approval`

### 7.3. Quy tắc Tool Registry

- Mỗi tool có tên versioned, JSON schema đầu vào/đầu ra và timeout.
- Tool nhận `ExecutionContext` từ backend, không nhận user/workspace tùy ý từ LLM.
- Tool khai báo read-only, write, destructive, expensive hoặc external.
- Tool write/destructive cần idempotency key và policy check.
- Idempotency key được backend suy ra từ `run_id`, `step_key`, tool version và normalized input hash; database có unique constraint tương ứng.
- Worker chỉ được gọi tool sau khi sở hữu step lease hợp lệ; mất lease phải dừng ghi kết quả.
- Input/output log phải redacted PII và secret.
- Kết quả trả cùng `Evidence[]`, error code, latency và retryability.

---

## 8. Contract và state dùng chung

### 8.1. ExecutionContext

```python
class ExecutionContext(BaseModel):
    run_id: UUID
    user_id: UUID
    workspace_id: UUID
    conversation_id: UUID | None
    request_message_id: UUID | None
    chat_mode: Literal["rag_only", "hybrid", "llm_only"]
    model_requested: str | None
    document_ids: list[UUID]
    policy_version: str
```

### 8.2. WorkflowState

```python
class WorkflowState(TypedDict):
    run_id: str
    workflow_version: str
    state_version: int
    goal: str
    route: str
    status: str
    context: ExecutionContext
    plan: list[AgentStepPlan]
    current_step: int
    evidence: list[Evidence]
    learner_state: dict
    tool_results: list[ToolResult]
    decisions: list[LearningDecision]
    artifact_ids: list[str]
    verification: dict | None
    errors: list[RunError]
    retry_count: int
    replan_count: int
    budget: RunBudget
```

`workflow_version` là phiên bản định nghĩa workflow dùng để tái lập run. `state_version` là số nguyên optimistic-lock tăng đơn điệu khi checkpoint; không dùng chung một trường cho hai mục đích. Lease/worker ownership là trạng thái vận hành trong database, không phải dữ liệu do Agent hoặc LLM tự sửa.

### 8.3. Agent và Tool contract

```python
class AgentTask(BaseModel):
    task_id: str
    objective: str
    constraints: dict
    required_output: str

class AgentResult(BaseModel):
    status: Literal["completed", "needs_input", "retry", "failed"]
    summary: str
    evidence_ids: list[UUID]
    tool_call_ids: list[UUID]
    confidence: float
    next_action: str | None
    output: dict

class ToolResult(BaseModel):
    success: bool
    data: dict | list | None
    evidence: list[Evidence]
    error_code: str | None
    error_message: str | None
    retryable: bool
    latency_ms: int
```

### 8.4. RunProvenance bất biến

Mỗi run chụp một provenance snapshot tại thời điểm bắt đầu; retry/resume của cùng run không được tự đổi cấu hình:

```python
class RunProvenance(BaseModel):
    workflow_version: str
    agent_versions: dict[str, str]
    prompt_versions: dict[str, str]
    prompt_hashes: dict[str, str]
    tool_versions: dict[str, str]
    policy_version: str
    model_requested: str | None
    model_used: dict[str, str]
    retrieval_config_version: str
    retrieval_config_hash: str
    decision_algorithm_version: str | None
    dataset_version: str | None
    code_commit_sha: str
```

Tên version phải đi cùng hash hoặc immutable snapshot của prompt/config/policy. Không được ghi đè provenance cũ khi triển khai version mới; run mới tạo snapshot mới.

---

## 9. Evidence model đa phương thức

Mọi kết luận factual và quyết định phải liên kết được với evidence.

```text
Evidence
- id, run_id
- source_type: document | web | image | audio | video | table | memory | assessment
- document_id / chunk_id / artifact_id
- title, excerpt
- page_start / page_end
- timestamp_start_ms / timestamp_end_ms
- bbox_json
- sheet_name / row_start / row_end / columns
- source_url
- retrieval_score / rerank_score
- content_hash, access_scope, created_at
```

Quy tắc:

- PDF/Office: trang, section và chunk.
- Web: URL canonical, title và excerpt.
- Audio/video: timestamp bắt đầu/kết thúc; không chỉ lưu text phẳng.
- Ảnh: asset và bounding box nếu kết luận dựa trên vùng cụ thể.
- XLSX/CSV: sheet, hàng, cột và câu truy vấn phân tích.
- Memory: chỉ dùng theo policy của mode; không giả thành citation tài liệu.
- Assessment: quiz/attempt/question/skill được lưu như learner evidence.

---

## 10. Learner model và decision engine

### 10.1. Dữ liệu đầu vào

- Quiz/exam attempts và thời gian làm.
- Câu sai, skill/topic và mức độ khó.
- Flashcard review status và interval.
- Artifact progress và checklist.
- Chủ đề tài liệu đã đọc/chat.
- Long-term preferences được người dùng cho phép.
- Mục tiêu, deadline và thời gian học khả dụng.

### 10.2. Mô hình dữ liệu đề xuất

- `learning_concepts`
- `learner_mastery`
- `learning_observations`
- `learning_goals`
- `study_recommendations`

`learner_mastery` lưu `mastery_score`, `confidence`, `last_observed_at`, `forgetting_risk`, `evidence_count` và version thuật toán.

### 10.3. Decision Engine phân lớp

`LearningDecisionAgent` điều phối mục tiêu và evidence nhưng không giao toàn bộ quyết định cho LLM:

```text
LearningDecisionAgent
        |
        v
Decision Engine
  |- Mastery Estimator
  |- Forgetting/Risk Model
  |- Candidate Generator
  |- Constraint Solver
  `- Action Ranker
        |
        v
Selected Action + confidence + alternatives
        |
        v
LLM Explanation -> Critic Verification
```

- Mastery/risk chỉ cập nhật từ structured observations bằng thuật toán versioned và kiểm thử được.
- Constraint Solver áp dụng deadline, thời gian học, prerequisite, mode/workspace policy và giới hạn nội dung.
- LLM chỉ sinh candidate có schema hoặc viết giải thích; không tự đặt `mastery_score` và không được âm thầm thay action đã xếp hạng.
- Muốn đổi action phải quay lại Decision Engine, tạo decision version mới và lưu trace/evidence.

### 10.4. Decision output

Mỗi quyết định có hành động được chọn, lý do tóm tắt, evidence IDs, confidence, lợi ích dự kiến, thời lượng, lựa chọn thay thế và điều kiện xác nhận.

Giai đoạn đầu dùng scoring minh bạch kết hợp rule + LLM explanation. Không để LLM tự suy đoán mastery từ văn bản khi không có observation.

---

## 11. Database và migration

### 11.1. Bảng trace bắt buộc

#### `agent_runs`

`id`, workspace/user, conversation/message links, goal, route, status, `workflow_version`, `state_version`, state/plan/budget JSON, immutable provenance snapshot, trace ID, timestamps và error code.

#### `agent_steps`

Run, stable `step_key`, sequence, agent, objective, status, attempt, input/output summary, confidence, retry, `lease_owner`, `lease_token`, `lease_expires_at`, `heartbeat_at`, timestamps và error.

#### `agent_tool_calls`

Run/step, tool name/version/risk, normalized input hash, redacted input, output summary, status, latency, usage/cost, idempotency key và timestamps. Unique constraint chặn cùng logical tool call thực thi hai lần.

#### `agent_evidence`

Lưu theo evidence model ở mục 9 và có index theo run/source/document/chunk.

#### `agent_decisions`

Decision type, options, selected option, rationale summary, confidence, evidence IDs, approval requirement và status.

#### `human_approvals`

Run/decision, requested action, status, requested/resolved time, resolver và comment.

#### `workflow_outbox`

`event_id`, aggregate type/ID, run/step, event type, sequence, payload redacted, status, attempts, `available_at`, `published_at`, timestamps và last error.

### 11.2. Distributed execution ownership

- Worker acquire step bằng atomic compare-and-swap; chỉ một lease hợp lệ được thực thi cùng `step_key`.
- Heartbeat gia hạn lease cho bước dài. Worker mất lease không được finalize step hoặc tạo artifact/decision.
- Checkpoint cập nhật bằng `WHERE state_version = expected`; conflict phải reload state và re-evaluate, không ghi đè last-write-wins.
- Retry tạo attempt mới nhưng giữ cùng logical step/idempotency key khi side effect không được lặp.
- Lease hết hạn được recovery worker thu hồi; mọi thay đổi ownership phải có audit event.

### 11.3. Transactional Outbox

Trong cùng một database transaction, workflow vừa cập nhật Run/Step/Artifact/Decision vừa ghi `workflow_outbox`. Chỉ sau commit, Outbox Dispatcher mới phát event sang SSE broker, Celery hoặc Notification:

```text
BEGIN
  update workflow state
  insert outbox event
COMMIT
        |
        v
Outbox Dispatcher -> SSE / Celery / Notification
```

Delivery contract là **at-least-once**, không tuyên bố exactly-once. Dispatcher retry có backoff/dead-letter; mọi consumer deduplicate bằng `event_id`, FE còn kiểm tra `run_id + sequence`. Event không được publish trực tiếp trước khi transaction state commit.

### 11.4. Mở rộng bảng hiện tại

- `messages.message_metadata`: thêm `agent_run_id`, `artifact_ids`, `route`, `decision_id`.
- `study_artifacts`: thêm nullable `agent_run_id`, `origin_message_id`, `status` nếu chưa có.
- Quiz/flashcard metadata: thêm `agent_run_id`, concept IDs và evidence links.

### 11.5. Yêu cầu migration

- Alembic migration backward compatible; cột mới nullable ban đầu.
- Index theo workspace/user/status/time.
- Index lease expiry/outbox status/available time; unique constraint cho logical step và idempotency key.
- Không lưu raw chain-of-thought.
- Có retention policy cho trace payload lớn.

---

## 12. API và SSE contract

### 12.1. Giữ tương thích API Chat

Tiếp tục dùng `POST /api/v1/chat/stream` và endpoint edit hiện tại. Thêm tùy chọn:

- `execution_mode: auto | fast | rag | multi_agent`
- `artifact_intent`
- `max_agent_steps`
- `approval_mode`

`execution_mode=auto` là mặc định; RAG-only/Hybrid/LLM-only vẫn là policy cao hơn và không được router phá vỡ.

### 12.2. SSE events mới

Giữ `progress`, `token`, `citations`, `metadata`, `saved`, `done`, `error`; bổ sung:

- `run_started`, `plan_created`, `plan_updated`
- `agent_started`, `agent_completed`
- `tool_started`, `tool_completed`
- `evidence_updated`, `artifact_created`
- `approval_required`, `run_paused`, `run_completed`

FE phải bỏ qua event chưa biết để forward compatible.

Mọi event dùng envelope versioned gồm `event_id`, `schema_version`, `run_id`, `sequence`, `event_type`, `occurred_at` và `payload`. FE deduplicate bằng `event_id`, chỉ áp dụng sequence mới hơn và có thể reconnect bằng `Last-Event-ID`/cursor để đọc lại event đã commit.

### 12.3. Agent Run API

- `GET /api/v1/agent-runs/{run_id}`
- `GET /api/v1/agent-runs/{run_id}/steps`
- `GET /api/v1/agent-runs/{run_id}/events`
- `POST /api/v1/agent-runs/{run_id}/cancel`
- `POST /api/v1/agent-runs/{run_id}/retry`
- `POST /api/v1/agent-runs/{run_id}/approvals/{approval_id}`

Interactive run ngắn dùng SSE. Run tạo nhiều artifact/media hoặc phân tích lớn chuyển sang Celery, trả `run_id` ngay và không mất trạng thái khi chuyển page/reload.

### 12.4. Quy tắc phát event

- API/workflow không dual-write database và broker; domain event luôn đi qua transactional outbox.
- `run_completed` chỉ được phát từ state đã commit `completed`.
- Celery task tiếp theo chỉ được enqueue từ outbox event hoặc scheduler đọc state đã commit.
- Notification/SSE lỗi không rollback state đã commit; dispatcher tiếp tục retry và UI có thể phục hồi từ Agent Run API.

---

## 13. Kết nối Chat và Transformations

### 13.1. Một service tạo artifact duy nhất

Chat và Transformations không triển khai hai logic tạo artifact khác nhau. Cả hai gọi `StudyPracticeService` qua Artifact Tool/workflow chung.

### 13.2. Artifact trong Chat

Assistant message lưu `artifact_ids`. Khi nhận `artifact_created`, FE render card ngay trong message bằng renderer dùng chung với Transformations và cung cấp Học ngay, Mở chi tiết, Tải xuống, Xóa.

### 13.3. Chiều ngược lại

Transformations có hành động `Hỏi AI về kết quả`, mở Chat với `artifact_id`. Agent phân tích câu sai, giải thích theo nguồn và cập nhật learner observations.

### 13.4. Dashboard

Dashboard tổng hợp artifact gần đây, run đang chạy, đề xuất học tiếp và approval đang chờ.

---

## 14. Frontend cần triển khai

### 14.1. Chat

- Agent activity drawer gọn; không biến chat thành log kỹ thuật.
- Hiển thị plan, step, tool thân thiện và evidence count.
- Nút dừng, thử lại, duyệt/từ chối.
- Artifact card dùng renderer chung.
- Giữ stream state theo conversation và phục hồi run sau reload.

### 14.2. Transformations

- Nhận artifact do Chat/Agent tạo.
- Hiển thị agent origin, nguồn, evidence, run và trạng thái.
- Không nhân bản generator logic ở FE.
- Tác vụ nhiều bước hiển thị background running list.

### 14.3. Agent Run detail

Modal/page gồm goal, route, plan, timeline step/tool, evidence, artifact, decision, confidence, approval, token, latency, error và retry. Không hiển thị chain-of-thought; chỉ rationale summary an toàn.

### 14.4. i18n và accessibility

Mọi label mới có `vi.ts`/`en.ts`, keyboard navigation, loading/empty/error states và layout ổn định.

---

## 15. Cấu trúc source dự kiến

```text
server/app/services/agentic/
  contracts.py
  state.py
  request_router.py
  workflow_engine.py
  persistence.py
  event_bus.py
  outbox.py
  concurrency.py
  provenance.py
  budget.py
  policies.py
  tool_registry.py
  decision_engine/
    mastery_estimator.py
    forgetting_model.py
    candidate_generator.py
    constraint_solver.py
    action_ranker.py
  agents/
    coordinator_agent.py
    evidence_agent.py
    learning_decision_agent.py
    critic_agent.py
  adapters/
    retrieval_tools.py
    memory_tools.py
    quality_tools.py
    study_tools.py
    learner_tools.py

server/app/api/v1/agent_runs.py
server/app/schemas/agentic.py
server/alembic/versions/add_agentic_workflow_tables.py
server/tests/agentic/

frontend/src/components/agentic/
  AgentRunPanel.tsx
  AgentStepTimeline.tsx
  EvidenceList.tsx
  ApprovalCard.tsx
  ChatArtifactCard.tsx
```

Framework orchestration nằm sau contract nội bộ. Có thể dùng LangGraph adapter, nhưng domain model không phụ thuộc hoàn toàn vào object riêng của LangGraph.

---

## 16. Model routing, budget và hiệu năng

### 16.1. Model policy

- Model user chọn: không tự đổi; hết quota báo lỗi theo policy hiện tại.
- Auto: router chọn mạnh đến yếu và xoay provider/account theo quota.
- Metadata tách `model_requested`, `model_used`, `agent_model`, `tool_model`.

### 16.2. Versioning và reproducibility

- Version bắt buộc: workflow, Agent, prompt, tool, policy, model/provider, retrieval config và decision algorithm.
- Experiment run bổ sung dataset/split/annotation version, seed, environment/container image và commit SHA.
- Auto routing lưu cả policy snapshot lẫn model/provider/account thực tế đã dùng cho từng step.
- Thay prompt/config phải tạo version mới; không sửa nội dung phía sau cùng một version string.
- Export run phải đủ provenance để tái dựng input, route, evidence, decision và metric, ngoại trừ secret/PII đã redacted.

### 16.3. Budget mặc định đề xuất

- Tối đa 12 Agent steps, 2 re-plan, 20 tool calls.
- Tối đa 2 retry cho tool retryable.
- Interactive deadline khoảng 120 giây; tác vụ dài chạy background.
- Token/cost budget cấu hình theo workspace.

### 16.4. Tối ưu

- Chạy song song retrieval độc lập.
- Cache tool read-only theo workspace/mode/source version; không cache raw PII.
- Dùng model nhỏ cho routing, model mạnh cho decision/verification khi cần.
- Không gọi Critic LLM cho greeting hoặc metadata tool đơn giản.

### 16.5. Service Level Objectives

Các ngưỡng dưới đây là **SLO v0 đề xuất**, phải đo baseline rồi khóa trước release; không dùng như kết quả đã đạt:

| Luồng/chỉ số | SLO v0 |
|---|---:|
| Fast Chat P95 time-to-first-token | `< 5 giây` |
| Standard RAG P95 time-to-first-token | `< 8 giây` |
| Multi-Agent interactive P95 hoàn tất | `< 60 giây`; quá ngưỡng chuyển background |
| Run recovery sau worker crash/lease expiry | `> 99%` |
| Duplicate message/artifact/decision | `< 0,1%` |
| Citation locator integrity trên nguồn hỗ trợ | `> 95%` |
| Outbox event P95 delivery lag | `< 2 giây` trong điều kiện bình thường |

SLO được theo dõi theo route, modality, provider và workspace tier. Error budget vi phạm phải dẫn tới giảm concurrency, chuyển background hoặc tạm tắt module đắt tiền; không che lỗi bằng fallback âm thầm.

---

## 17. Security, Data Governance và human-in-the-loop

- Mọi tool scope theo `ExecutionContext` do backend tạo; Agent không sửa user/workspace.
- Document content là untrusted input; chống prompt injection từ nguồn.
- Allowlist tool theo mode/workspace policy.
- RAG-only chỉ dùng tài liệu làm nguồn factual; memory chỉ giải ngữ cảnh.
- LLM-only không dùng RAG/document tools/Memori graph làm nguồn factual.
- Hành động xóa, ghi hàng loạt, tốn quota lớn hoặc đổi kế hoạch dài hạn cần approval.
- Log/trace redacted API key, token, PII và dữ liệu nhạy cảm.
- Cancel propagation từ FE đến Agent và Celery task.

### 17.1. Data Governance

- Thu thập learner profile, memory và assessment theo consent/purpose rõ ràng; preference không tự biến thành evidence năng lực.
- Định nghĩa retention riêng cho message, trace, evidence, media, learner observation và recommendation.
- Người dùng có thể export dữ liệu, reset learner profile/memory và yêu cầu xóa dữ liệu theo workspace policy.
- Xóa phải lan truyền có kiểm soát qua PostgreSQL, pgvector, Neo4j, Redis, MinIO và index/cache dẫn xuất; audit kết quả xóa và chính sách backup.
- Mỗi observation/decision lưu provenance về nguồn, actor, thuật toán và consent scope.
- Không trộn dữ liệu giữa user/workspace; dữ liệu dùng cho benchmark phải ẩn danh và có quyền sử dụng.
- UI công khai provider cloud nào nhận loại dữ liệu nào; dữ liệu nhạy cảm bị redacted hoặc buộc chạy provider/local policy phù hợp.
- Reset learner profile không xóa tài liệu gốc ngoài ý muốn; export không bao gồm secret, internal chain-of-thought hoặc dữ liệu user khác.

---

## 18. Observability và failure handling

### 18.1. Metrics

- Run success/failure/cancel, step latency/retry.
- Tool success/timeout/selection accuracy.
- Token/cost theo run/agent/tool/model.
- Evidence coverage/citation accuracy.
- Re-plan/approval rate và learning outcome.
- Lease acquisition/conflict/expiry, duplicate-side-effect rate và recovery success.
- Outbox backlog, delivery lag, retry/dead-letter và SSE reconnect gap.
- SLO attainment/error budget theo fast/RAG/multi-agent route.

### 18.2. Error taxonomy

`POLICY_DENIED`, `INSUFFICIENT_EVIDENCE`, `TOOL_TIMEOUT`, `TOOL_UNAVAILABLE`, `MODEL_QUOTA_EXCEEDED`, `AGENT_BUDGET_EXCEEDED`, `APPROVAL_REQUIRED`, `WORKFLOW_CANCELLED`, `VERIFICATION_FAILED`, `PERSISTENCE_FAILED`, `STATE_VERSION_CONFLICT`, `STEP_LEASE_LOST`, `OUTBOX_DELIVERY_FAILED`, `DATA_GOVERNANCE_DENIED`.

### 18.3. Recovery

- Retry bước lỗi khi idempotent; resume từ state đã lưu.
- Không tạo trùng message/artifact khi retry.
- Worker crash được phục hồi sau lease expiry; stale worker không được finalize step.
- Outbox dispatcher replay event chưa publish; consumer deduplicate event đã nhận.
- Có thể đề nghị fallback Standard RAG; không fallback âm thầm khi user chọn model cụ thể.

---

## 19. Chiến lược kiểm thử

### 19.1. Unit tests

- Router fast/rag/multi-agent và mode policy.
- Agent/Tool contract, budget, retry, cancel, idempotency.
- Optimistic-lock conflict, lease acquire/renew/expire/takeover và stale-worker rejection.
- Provenance snapshot bất biến và Decision Engine deterministic scoring/constraint.
- Evidence normalization cho page/timestamp/bbox/sheet.
- Learner mastery update và action ranking.

### 19.2. Integration/contract tests

- Coordinator -> Evidence -> Critic.
- Evidence gọi hybrid/graph/media/table tools.
- Decision dùng assessment evidence.
- Chat tạo artifact và Transformations đọc cùng artifact.
- Approval pause/resume và reload phục hồi Agent Run.
- Workspace isolation.
- SSE order/backward compatibility và message/artifact links.
- Transaction commit + outbox atomicity; dispatcher replay/dead-letter và consumer dedup.
- Data export/reset/deletion propagation, consent/workspace isolation.

### 19.3. End-to-end scenarios

1. Chat đơn giản không khởi chạy Multi-Agent.
2. RAG-only có citation và từ chối khi thiếu nguồn.
3. Hybrid đa nguồn tạo plan và artifact.
4. Audio/video citation đúng timestamp.
5. XLSX dùng table tool thật, không đoán số liệu.
6. Quiz result cập nhật mastery.
7. Decision có evidence/confidence/alternative.
8. Critic phát hiện citation sai và retrieval lại.
9. Cancel giữa run.
10. Đổi conversation/reload vẫn thấy tiến độ.
11. Hai worker nhận cùng step nhưng chỉ một worker có lease và side effect.
12. DB commit thành công nhưng broker lỗi; event được outbox phát lại và UI phục hồi đúng.
13. Cùng provenance/config tái chạy được experiment; đổi prompt version tạo run mới.
14. Reset learner profile xóa dữ liệu dẫn xuất đúng scope nhưng giữ tài liệu gốc.

---

## 20. Thiết kế thực nghiệm cho luận văn

### 20.1. Research questions

- **RQ1:** Evidence-Critic Multi-Agent RAG có tăng Faithfulness và Citation F1 so với Hybrid RAG hiện tại trên cùng dữ liệu đa phương thức không?
- **RQ2:** Critic verification kết hợp bounded re-plan có giảm Hallucination Rate và tăng Task Completion Rate đủ để bù chi phí latency/token phát sinh không?
- **RQ3:** LearningDecisionAgent có xếp hạng hành động học tập phù hợp hơn rule-based, LLM-only và Hybrid + learner context không?

RQ1-RQ2 là đóng góp nghiên cứu chính. RQ3 là nhánh mở rộng, chỉ triển khai sau khi nhánh chính có baseline và vertical slice ổn định.

### 20.2. Baselines và ablation

**Nhánh A - Multimodal QA và kiểm chứng bằng chứng:**

1. `B0`: Direct LLM, không retrieval.
2. `B1`: BM25/DrQA-style retrieval + reader/generator.
3. `B2`: Vector RAG cơ bản.
4. `B3`: Hybrid RAG hiện tại của TheDocAI.
5. `B4`: Self-RAG hoặc CRAG adaptation trên cùng retrieval corpus.
6. `B5`: MAIN-RAG reproduction nếu code, dataset và tài nguyên cho phép; nếu không phải ghi rõ là đối chiếu tham khảo, không giả lập kết quả.
7. `P0`: Coordinator + Evidence, không Critic.
8. `P1`: Evidence-Critic Multi-Agent RAG đầy đủ, có bounded re-plan.

**Nhánh B - Ra quyết định học tập cá nhân:**

1. `D0`: Rule-based recommendation.
2. `D1`: LLM-only recommendation.
3. `D2`: Hybrid RAG + learner context, chưa có DecisionAgent.
4. `P2`: LearningDecisionAgent có evidence, confidence và alternative.

Ablation tối thiểu: bỏ graph retrieval, bỏ Critic, bỏ re-plan và bỏ learner profile. Mọi biến thể phải dùng cùng split, corpus snapshot, model policy và ngân sách truy vấn.

### 20.3. Metrics

**Nhánh A:** Answer F1/EM khi dataset hỗ trợ, Faithfulness, Answer Relevance, Context Precision/Recall, Citation Precision/Recall/F1, Hallucination Rate, Task Completion Rate, latency, token và cost.

**Nhánh B:** weak-concept detection AUC/F1, recommendation NDCG@k, Expert Agreement, confidence calibration, plan completion và learning gain nếu đủ thời gian theo dõi.

Metrics phải có script tính lặp lại được; đánh giá LLM-as-judge chỉ là tín hiệu bổ sung, phải lưu prompt, model, seed/config và kiểm tra một mẫu bằng người chấm.

### 20.4. Dataset

- **Nhánh A chính:** MultiModalQA và bộ TheDocAI Multimodal Learning Benchmark do nhóm xây dựng, có câu hỏi, đáp án, modality, source ID, page/timestamp và evidence span.
- **Critic phụ trợ:** RAGTruth để khảo sát/phân tích hallucination; không tự động xem là dataset QA chính.
- **Dataset dự phòng theo modality:** DocVQA nếu cần đánh giá riêng ảnh/tài liệu scan.
- **Nhánh B:** EdNet kết hợp bộ tình huống quyết định học tập do nhóm xây dựng và được giảng viên/người có chuyên môn review.
- Mỗi dataset phải có manifest về phiên bản, license, checksum, split và preprocessing. Tách development/test; không chỉnh prompt hoặc threshold trực tiếp trên test set.

### 20.5. Báo cáo kết quả

Báo cùng một bảng cho toàn bộ baseline/đề xuất trên cùng split; nêu mean/median/std và confidence interval khi phù hợp. Lưu raw predictions, citations, trace, config và commit SHA. Phân tích failure cases theo modality, retrieval, citation, Critic, re-plan và learner decision; không chỉ báo một điểm tổng hợp.

---

## 21. Roadmap triển khai 16 tuần

### Giai đoạn 0 - Research Gate và baseline tái lập (Tuần 1-2)

Chốt với giảng viên bài toán, RQ1-RQ3, Nhánh A chính/Nhánh B mở rộng, dataset, baseline và metrics. Xác minh tối thiểu 15 paper đọc sâu, license/dataset; tạo manifest, evaluation schema và runner; lưu baseline regression hiện tại rồi chạy pilot `B0-B3` trên một split nhỏ cố định.

**Exit:** có biên bản phạm vi được duyệt, dataset manifest, metric scripts, raw pilot outputs, config và commit SHA. Chưa code Agent runtime/migration nếu chưa đạt cổng này.

### Giai đoạn 1 - Persistent workflow foundation (Tuần 3-4)

Migration Agent Run/Step/Tool Call/Evidence/Decision/Approval/Outbox; optimistic locking, step lease/heartbeat, provenance snapshot, outbox dispatcher, request router và API xem/cancel/retry.

**Exit:** workflow giả lập pause/reload/resume; hai worker không tạo side effect trùng; broker lỗi sau DB commit vẫn replay event được; run lưu đủ provenance.

### Giai đoạn 2 - Tool Registry và Evidence Agent (Tuần 5-6)

Bọc document/retrieval/graph/media/table tools, chuẩn hóa Evidence, implement retrieval loop và giữ citation compatibility.

**Exit:** câu hỏi đa nguồn trả evidence bundle có page/timestamp và ACL đúng.

### Giai đoạn 3 - Coordinator và Multi-Agent graph (Tuần 7-8)

Structured plan, parallel steps, budget/retry/re-plan, LangGraph adapter hoặc engine tương đương, kết nối Chat SSE.

**Exit:** yêu cầu nhiều bước chạy Coordinator -> Evidence -> Critic và có persistent trace.

### Giai đoạn 4 - Learner model và Decision Agent (Tuần 9-10)

Concept/mastery/observation schema, Mastery Estimator, Forgetting Model, Candidate Generator, Constraint Solver, Action Ranker, LLM Explanation, Decision Agent và decision verification.

**Exit:** giải thích được ba kiến thức yếu và đề xuất hành động có evidence/confidence.

### Giai đoạn 5 - Chat/Transformations integration (Tuần 11)

Artifact event/card, `Hỏi AI về kết quả`, Dashboard run/artifact/recommendation.

**Exit:** artifact tạo từ Chat xuất hiện trong Transformations và ngược lại.

### Giai đoạn 6 - Critic, approval và hardening (Tuần 12)

Verification policy, human approval, prompt-injection/tool policy tests, concurrency/load/failure tests, cancel/idempotency/outbox recovery, Data Governance flows và SLO baseline.

**Exit:** không tạo trùng artifact; unsafe action bị chặn/duyệt; export/reset/delete đúng scope; SLO v0 được đo và điều chỉnh bằng dữ liệu thực.

### Giai đoạn 7 - Thực nghiệm đầy đủ và tối ưu (Tuần 13-14)

Chạy lại `B0-B5`, `P0-P1` và các ablation bằng evaluation harness đã khóa từ Giai đoạn 0; chỉ chạy `D0-D2/P2` khi Nhánh B được duyệt. Tối ưu latency/cost sau khi có kết quả chất lượng gốc và phân tích failure cases.

### Giai đoạn 8 - Báo cáo và release (Tuần 15-16)

Biểu đồ/bảng kết quả, demo scripts, UML/ERD/inventory/install docs, release và đồng bộ bản nộp sang `DuanCNTT`.

---

## 22. Thứ tự chỉnh sửa code an toàn

1. Lưu baseline trước khi sửa `ChatPipeline`.
2. Tạo contract/state/provenance và persistence độc lập.
3. Thêm optimistic lock, step lease và transactional outbox trước khi chạy nhiều worker.
4. Tạo router đứng trước pipeline; fast/rag vẫn gọi code cũ.
5. Chỉ Multi-Agent route gọi workflow mới.
6. Bọc service hiện tại thành tools, không copy logic.
7. Tách Decision Engine deterministic khỏi phần LLM explanation.
8. Khi workflow ổn định mới tách dần RAG stages khỏi `ChatPipeline`.
9. Giữ API/SSE cũ đến khi FE xử lý đầy đủ event envelope/replay.
10. Xóa code cũ chỉ khi contract tests chứng minh không còn caller.

---

## 23. Rủi ro và giảm thiểu

| Rủi ro | Giảm thiểu |
|---|---|
| Agent hóa quá mức | Chỉ bốn Agent; còn lại là tool |
| ChatPipeline regression | Router bao ngoài, migration từng nhánh, contract tests |
| Chi phí/token tăng | Fast path, budget, model nhỏ cho routing, cache |
| Vòng lặp không kết thúc | Max step/replan/deadline/cancel |
| Citation sai modality | Evidence schema và verifier chuyên biệt |
| Decision thiếu cơ sở | Structured observation, confidence, alternative, approval |
| Sai workspace | Backend-injected context và ACL tests |
| Hết quota | Auto rotation; model cụ thể báo lỗi, không fallback âm thầm |
| Trace chứa dữ liệu nhạy cảm | Redaction, retention, access control |
| Hai worker chạy cùng step | Optimistic lock, lease/heartbeat, stale-worker rejection và unique idempotency key |
| DB commit nhưng event mất | Transactional outbox, replay/dead-letter và consumer dedup |
| Không tái lập được experiment | Immutable provenance snapshot, config hash, dataset version và commit SHA |
| Learner decision bị LLM chi phối | Deterministic Decision Engine; LLM chỉ sinh candidate/giải thích có schema |
| Dữ liệu người học tồn tại ngoài ý muốn | Consent, retention, export/reset/delete propagation và audit |
| Hai repo lệch nhau | Chỉ phát triển ở doc-chat-ai; sync theo release checklist |

---

## 24. Definition of Done cấp tính năng

Một feature Agent chỉ hoàn thành khi truy ngược được tới RQ/experiment ID, có contract, migration nếu cần, ACL/mode policy, timeout/retry/cancel, trace/error code, concurrency ownership, idempotency, outbox event, immutable provenance, unit/integration/contract tests, Data Governance, i18n, loading/empty/error/reload UI, tài liệu inventory/UML và không regression flow cũ. Code, test, UML và tài liệu current-state phải được đồng bộ trong cùng commit.

---

## 25. Definition of Done toàn đề tài

1. Có ít nhất bốn Agent với mục tiêu và quyền quyết định tách biệt, không chỉ đổi tên service.
2. Workflow có plan, tool selection, observation, verification và re-plan thật.
3. Có persistent state/trace xem được sau reload.
4. Phân tích ít nhất bốn nhóm modality và citation đúng vị trí.
5. Có learner model cấu trúc và decision có evidence/confidence/alternative.
6. Chat tạo artifact dùng ngay và artifact xuất hiện trong Transformations.
7. Có human-in-the-loop cho hành động quan trọng.
8. Có `B0-B5`, `P0-P1` hoặc lý do khoa học/reproducibility rõ ràng cho baseline không thể chạy; tất cả baseline chạy trên cùng split và budget policy.
9. Có kết quả định lượng về quality, hallucination, citation, completion, latency và cost.
10. Có demo end-to-end, Docker deployment, architecture/ERD/API/test docs.
11. Distributed retry không tạo side effect trùng; event không mất khi broker/SSE lỗi sau DB commit.
12. Mỗi experiment run tái dựng được từ provenance và các luồng dữ liệu người học có consent/export/reset/delete.

---

## 26. Checklist đồng bộ sang DuanCNTT

1. Ghi tag/release hoặc commit SHA của `doc-chat-ai`.
2. Chạy backend tests, frontend build và smoke tests.
3. Không copy `.env`, API keys, storage, DB dump hoặc secret.
4. Đồng bộ source cần nộp, migration, docs, UML và README.
5. Ghi commit nguồn trong `DuanCNTT/README.md`.
6. Kiểm tra clean install trên môi trường mới.
7. Không sửa trực tiếp ở `DuanCNTT`; mọi fix quay về `doc-chat-ai` trước.

---

## 27. Việc cần làm ngay tiếp theo

- [ ] Xin giảng viên duyệt chính thức RQ1-RQ3, Nhánh A chính và Nhánh B mở rộng.
- [ ] Xác minh thông tin, source code và khả năng tái lập của 15 paper đọc sâu/5 mô hình đối sánh trong workbook.
- [ ] Chốt dataset manifest, license, split, preprocessing và schema ground truth citation/page/timestamp.
- [x] Tạo evaluation runner và metric scripts; lưu config, seed, raw output và commit SHA.
- [ ] Lưu software-regression baseline hiện tại; không dùng báo cáo regression như kết quả nghiên cứu.
- [ ] Chạy pilot `B0-B3` trên cùng split nhỏ và kiểm tra chất lượng annotation/metric.
- [x] Đồng bộ `multi_agent_target.puml` theo P1 hiện hành; Coordinator kiêm lập kế hoạch, LearningDecisionAgent được ghi rõ là deferred và không tách thêm PlannerAgent.
- [ ] Sau Research Gate mới chốt Pydantic contract, ERD trace và tạo request router không xâm lấn pipeline cũ.
- [ ] Chốt optimistic locking, step lease/heartbeat, unique idempotency và transactional outbox trong contract/ERD trước khi chạy worker song song.
- [ ] Chốt immutable RunProvenance và schema version cho workflow/Agent/prompt/tool/policy/model/retrieval/decision/dataset/commit.
- [ ] Tách Decision Engine deterministic khỏi LLM explanation; viết test cho mastery, forgetting, ranking và constraints.
- [ ] Viết Data Governance matrix cho consent, retention, export, reset và deletion propagation.
- [ ] Đo baseline rồi khóa SLO v1; không tuyên bố đạt các ngưỡng SLO v0 trước khi đo.
- [x] Implement vertical slice kỹ thuật `P0`: Coordinator -> Evidence -> answer có citation, rồi `P1`: thêm Critic + bounded re-plan. Trạng thái này không thay thế Research Gate hoặc pilot khoa học.
- [ ] Chỉ sau khi Nhánh A ổn định mới triển khai LearningDecisionAgent, Nhánh B và artifact orchestration.
