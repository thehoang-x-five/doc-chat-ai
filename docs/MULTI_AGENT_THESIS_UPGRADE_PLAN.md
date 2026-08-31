# Kế hoạch nâng cấp TheDocAI thành hệ thống AI đa tác tử tự chủ

## 1. Thông tin đề tài

**Tên tiếng Việt:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.

**Tên tiếng Anh:** An Autonomous Multi-Agent AI System for Multimodal Learning Analytics and Personalized Learning Decision Support.

**Repository phát triển chính:** `C:\Users\THINKPAD\Documents\GitHub\doc-chat-ai`

**Repository dùng để nộp/đóng gói:** `C:\Users\THINKPAD\Documents\GitHub\DuanCNTT`

`doc-chat-ai` là source of truth. Không phát triển hai codebase song song. `DuanCNTT` chỉ nhận bản đồng bộ theo milestone đã kiểm thử, tài liệu báo cáo, sơ đồ và release phục vụ nộp bài.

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
    tags: list[str]
    policy_version: str
```

### 8.2. WorkflowState

```python
class WorkflowState(TypedDict):
    run_id: str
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

### 10.3. Decision output

Mỗi quyết định có hành động được chọn, lý do tóm tắt, evidence IDs, confidence, lợi ích dự kiến, thời lượng, lựa chọn thay thế và điều kiện xác nhận.

Giai đoạn đầu dùng scoring minh bạch kết hợp rule + LLM explanation. Không để LLM tự suy đoán mastery từ văn bản khi không có observation.

---

## 11. Database và migration

### 11.1. Bảng trace bắt buộc

#### `agent_runs`

`id`, workspace/user, conversation/message links, goal, route, status, state/plan/budget/model policy JSON, trace ID, timestamps và error code.

#### `agent_steps`

Run, sequence, agent, objective, status, input/output summary, confidence, retry, timestamps và error.

#### `agent_tool_calls`

Run/step, tool name/version/risk, redacted input, output summary, status, latency, usage/cost, idempotency key và timestamps.

#### `agent_evidence`

Lưu theo evidence model ở mục 9 và có index theo run/source/document/chunk.

#### `agent_decisions`

Decision type, options, selected option, rationale summary, confidence, evidence IDs, approval requirement và status.

#### `human_approvals`

Run/decision, requested action, status, requested/resolved time, resolver và comment.

### 11.2. Mở rộng bảng hiện tại

- `messages.message_metadata`: thêm `agent_run_id`, `artifact_ids`, `route`, `decision_id`.
- `study_artifacts`: thêm nullable `agent_run_id`, `origin_message_id`, `status` nếu chưa có.
- Quiz/flashcard metadata: thêm `agent_run_id`, concept IDs và evidence links.

### 11.3. Yêu cầu migration

- Alembic migration backward compatible; cột mới nullable ban đầu.
- Index theo workspace/user/status/time.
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

### 12.3. Agent Run API

- `GET /api/v1/agent-runs/{run_id}`
- `GET /api/v1/agent-runs/{run_id}/steps`
- `GET /api/v1/agent-runs/{run_id}/events`
- `POST /api/v1/agent-runs/{run_id}/cancel`
- `POST /api/v1/agent-runs/{run_id}/retry`
- `POST /api/v1/agent-runs/{run_id}/approvals/{approval_id}`

Interactive run ngắn dùng SSE. Run tạo nhiều artifact/media hoặc phân tích lớn chuyển sang Celery, trả `run_id` ngay và không mất trạng thái khi chuyển page/reload.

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
  budget.py
  policies.py
  tool_registry.py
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

### 16.2. Budget mặc định đề xuất

- Tối đa 12 Agent steps, 2 re-plan, 20 tool calls.
- Tối đa 2 retry cho tool retryable.
- Interactive deadline khoảng 120 giây; tác vụ dài chạy background.
- Token/cost budget cấu hình theo workspace.

### 16.3. Tối ưu

- Chạy song song retrieval độc lập.
- Cache tool read-only theo workspace/mode/source version; không cache raw PII.
- Dùng model nhỏ cho routing, model mạnh cho decision/verification khi cần.
- Không gọi Critic LLM cho greeting hoặc metadata tool đơn giản.

---

## 17. Security, policy và human-in-the-loop

- Mọi tool scope theo `ExecutionContext` do backend tạo; Agent không sửa user/workspace.
- Document content là untrusted input; chống prompt injection từ nguồn.
- Allowlist tool theo mode/workspace policy.
- RAG-only chỉ dùng tài liệu làm nguồn factual; memory chỉ giải ngữ cảnh.
- LLM-only không dùng RAG/document tools/Memori graph làm nguồn factual.
- Hành động xóa, ghi hàng loạt, tốn quota lớn hoặc đổi kế hoạch dài hạn cần approval.
- Log/trace redacted API key, token, PII và dữ liệu nhạy cảm.
- Cancel propagation từ FE đến Agent và Celery task.

---

## 18. Observability và failure handling

### 18.1. Metrics

- Run success/failure/cancel, step latency/retry.
- Tool success/timeout/selection accuracy.
- Token/cost theo run/agent/tool/model.
- Evidence coverage/citation accuracy.
- Re-plan/approval rate và learning outcome.

### 18.2. Error taxonomy

`POLICY_DENIED`, `INSUFFICIENT_EVIDENCE`, `TOOL_TIMEOUT`, `TOOL_UNAVAILABLE`, `MODEL_QUOTA_EXCEEDED`, `AGENT_BUDGET_EXCEEDED`, `APPROVAL_REQUIRED`, `WORKFLOW_CANCELLED`, `VERIFICATION_FAILED`, `PERSISTENCE_FAILED`.

### 18.3. Recovery

- Retry bước lỗi khi idempotent; resume từ state đã lưu.
- Không tạo trùng message/artifact khi retry.
- Có thể đề nghị fallback Standard RAG; không fallback âm thầm khi user chọn model cụ thể.

---

## 19. Chiến lược kiểm thử

### 19.1. Unit tests

- Router fast/rag/multi-agent và mode policy.
- Agent/Tool contract, budget, retry, cancel, idempotency.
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

---

## 20. Thiết kế thực nghiệm cho luận văn

### 20.1. Research questions

- **RQ1:** Multi-Agent có tăng Task Completion Rate cho yêu cầu nhiều bước so với RAG thường không?
- **RQ2:** Evidence Agent + Critic có giảm Hallucination Rate và tăng Citation Accuracy không?
- **RQ3:** Learning Decision Agent có đưa ra quyết định phù hợp hơn rule-only hoặc LLM-only không?
- **RQ4:** Chất lượng cải thiện đánh đổi bao nhiêu latency, token và chi phí?

### 20.2. Baselines và ablation

1. LLM-only.
2. Standard RAG hiện tại.
3. Multi-Agent không Critic.
4. Multi-Agent đầy đủ.

### 20.3. Metrics

Faithfulness, Answer Relevance, Context Precision/Recall, Citation Accuracy, Hallucination Rate, Task Completion Rate, Tool Selection Accuracy, Plan Success Rate, Decision Accuracy/Expert Agreement, Re-plan Rate, latency, token và cost; nếu đủ thời gian thêm learning gain và plan completion.

### 20.4. Dataset

- Bộ học liệu nội bộ có ground truth page/timestamp.
- Bộ câu hỏi đa bước do nhóm xây dựng và được review.
- Khảo sát MultiModalQA, DocVQA, RAGTruth và EdNet; kiểm tra license trước khi dùng.
- Tách development/test; không chỉnh prompt trực tiếp trên test set.

### 20.5. Báo cáo kết quả

Báo mean/median/std/confidence interval khi phù hợp, failure cases và ablation cho graph, critic, learner profile và re-plan.

---

## 21. Roadmap triển khai 16 tuần

### Giai đoạn 0 - Baseline và contract (Tuần 1-2)

Chạy test hiện tại, lưu baseline latency/quality, chốt Agent/Tool boundary, state/evidence/event và vẽ architecture/sequence/ERD.

**Exit:** contract được review; chưa code Agent khi schema chưa ổn.

### Giai đoạn 1 - Persistent workflow foundation (Tuần 3-4)

Migration Agent Run/Step/Tool Call/Evidence/Decision/Approval; repository/event bus; request router; API xem/cancel/retry.

**Exit:** workflow giả lập pause, reload, resume và xem trace.

### Giai đoạn 2 - Tool Registry và Evidence Agent (Tuần 5-6)

Bọc document/retrieval/graph/media/table tools, chuẩn hóa Evidence, implement retrieval loop và giữ citation compatibility.

**Exit:** câu hỏi đa nguồn trả evidence bundle có page/timestamp và ACL đúng.

### Giai đoạn 3 - Coordinator và Multi-Agent graph (Tuần 7-8)

Structured plan, parallel steps, budget/retry/re-plan, LangGraph adapter hoặc engine tương đương, kết nối Chat SSE.

**Exit:** yêu cầu nhiều bước chạy Coordinator -> Evidence -> Critic và có persistent trace.

### Giai đoạn 4 - Learner model và Decision Agent (Tuần 9-10)

Concept/mastery/observation schema, nhập assessment progress, action ranking, Decision Agent và decision verification.

**Exit:** giải thích được ba kiến thức yếu và đề xuất hành động có evidence/confidence.

### Giai đoạn 5 - Chat/Transformations integration (Tuần 11)

Artifact event/card, `Hỏi AI về kết quả`, Dashboard run/artifact/recommendation.

**Exit:** artifact tạo từ Chat xuất hiện trong Transformations và ngược lại.

### Giai đoạn 6 - Critic, approval và hardening (Tuần 12)

Verification policy, human approval, prompt-injection/tool policy tests, cancel/idempotency/recovery.

**Exit:** không tạo trùng artifact; unsafe action bị chặn hoặc cần duyệt.

### Giai đoạn 7 - Evaluation và tối ưu (Tuần 13-14)

Evaluation harness, test set, baselines/ablation, tối ưu latency/cost và phân tích failure cases.

### Giai đoạn 8 - Báo cáo và release (Tuần 15-16)

Biểu đồ/bảng kết quả, demo scripts, UML/ERD/inventory/install docs, release và đồng bộ bản nộp sang `DuanCNTT`.

---

## 22. Thứ tự chỉnh sửa code an toàn

1. Lưu baseline trước khi sửa `ChatPipeline`.
2. Tạo contract/state/persistence độc lập.
3. Tạo router đứng trước pipeline; fast/rag vẫn gọi code cũ.
4. Chỉ Multi-Agent route gọi workflow mới.
5. Bọc service hiện tại thành tools, không copy logic.
6. Khi workflow ổn định mới tách dần RAG stages khỏi `ChatPipeline`.
7. Giữ API/SSE cũ đến khi FE xử lý đầy đủ events.
8. Xóa code cũ chỉ khi contract tests chứng minh không còn caller.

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
| Hai repo lệch nhau | Chỉ phát triển ở doc-chat-ai; sync theo release checklist |

---

## 24. Definition of Done cấp tính năng

Một feature Agent chỉ hoàn thành khi có contract, migration nếu cần, ACL/mode policy, timeout/retry/cancel, trace/error code, unit/integration/contract tests, i18n, loading/empty/error/reload UI, tài liệu inventory/UML và không regression flow cũ.

---

## 25. Definition of Done toàn đề tài

1. Có ít nhất bốn Agent với mục tiêu và quyền quyết định tách biệt, không chỉ đổi tên service.
2. Workflow có plan, tool selection, observation, verification và re-plan thật.
3. Có persistent state/trace xem được sau reload.
4. Phân tích ít nhất bốn nhóm modality và citation đúng vị trí.
5. Có learner model cấu trúc và decision có evidence/confidence/alternative.
6. Chat tạo artifact dùng ngay và artifact xuất hiện trong Transformations.
7. Có human-in-the-loop cho hành động quan trọng.
8. Có baseline LLM, RAG và Multi-Agent cùng bộ test.
9. Có kết quả định lượng về quality, hallucination, citation, completion, latency và cost.
10. Có demo end-to-end, Docker deployment, architecture/ERD/API/test docs.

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

- [ ] Lưu baseline test/report của chat, RAG và Study Artifact.
- [ ] Vẽ `multi_agent_system_architecture.puml`.
- [ ] Vẽ `multi_agent_sequence.puml` cho yêu cầu phức tạp.
- [ ] Vẽ ERD Agent Run, Evidence, Decision và Learner Model.
- [ ] Chốt Pydantic contracts ở mục 8.
- [ ] Tạo migration persistent trace.
- [ ] Tạo request router nhưng mặc định vẫn gọi pipeline cũ.
- [ ] Tạo Tool Registry adapter cho retrieval và quality.
- [ ] Implement vertical slice: Coordinator -> Evidence -> Critic -> answer có citation.
- [ ] Sau vertical slice mới triển khai Learning Decision Agent và artifact orchestration.

