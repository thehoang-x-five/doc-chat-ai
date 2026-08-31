# Phân công nâng cấp Multi-Agent cho nhóm 2 người

> Tài liệu thực thi cho `MULTI_AGENT_THESIS_UPGRADE_PLAN.md`. Đây là danh sách việc cần làm, không phải mô tả tính năng đã hoàn thành.

## 1. Cách chia trách nhiệm

Hai thành viên đều làm cả backend và frontend, nhưng mỗi người sở hữu một luồng dọc để có thể làm song song và giảm xung đột:

| Thành viên | Luồng sở hữu | Agent sở hữu | Kết quả chính |
|---|---|---|---|
| **Người 1 - Runtime & Evidence** | Workflow state, trace, request router, Tool Registry, Chat SSE, evidence đa phương thức | `CoordinatorAgent`, `MultimodalEvidenceAgent` | Chat chọn đúng fast/RAG/multi-agent, có kế hoạch, bước chạy và bằng chứng truy nguyên được |
| **Người 2 - Learning & Experience** | Learner model, decision, critic, approval, artifact, Transformations và Dashboard | `LearningDecisionAgent`, `CriticVerificationAgent` | Hệ thống xác định kiến thức yếu, đề xuất cách học, tạo artifact và cho người dùng xem/duyệt kết quả |

OCR, ASR, retrieval, rerank, graph search, quiz, flashcard, export và provider routing vẫn là **Tool/Service**, không đổi tên thành Agent.

## 2. Quy tắc phối hợp bắt buộc

1. `doc-chat-ai` là source of truth; chỉ đồng bộ sang `DuanCNTT` sau milestone đã kiểm thử.
2. Không viết lại ngay `ChatPipeline`. Tạo router/workflow ở phía trên; fast chat và standard RAG tiếp tục gọi luồng cũ.
3. Chốt contract trước khi làm Agent hoặc UI. Thay đổi contract phải được cả hai review.
4. Tool nhận `ExecutionContext` do backend tạo; LLM không được tự cung cấp `user_id` hoặc `workspace_id`.
5. Tool ghi dữ liệu phải có policy check, idempotency key, timeout, error code và trace.
6. Không lưu chain-of-thought; chỉ lưu plan, action, evidence, verification và rationale summary an toàn.
7. Model được chọn cụ thể hết quota phải báo lỗi; chỉ `Auto` mới được xoay model.
8. Mọi UI mới phải có `vi/en`, loading, empty, error, reload, light/dark theme và keyboard state.
9. File/class/function mới phải cập nhật `CODEBASE_INVENTORY.md`; folder kiến trúc mới phải cập nhật `AGENTS.md`.
10. Không sửa đồng thời các file nóng ở mục 4.

## 3. Contract phải đóng băng trước khi tách nhánh

**Người 1 triển khai và merge; Người 2 review bắt buộc:**

- `ExecutionContext`, `WorkflowState`, `RunBudget`
- `AgentTask`, `AgentResult`
- `ToolDefinition`, `ToolResult`
- `Evidence`, `EvidenceBundle`
- `LearningObservation`, `LearningDecision`
- `VerificationResult`
- SSE event envelope và error taxonomy

File dự kiến:

```text
server/app/services/agentic/contracts.py
server/app/services/agentic/state.py
server/app/services/agentic/policies.py
server/app/schemas/agentic.py
frontend/src/types/agentic.ts
```

Quy ước v1:

- Tool có tên và version, ví dụ `search_document_evidence:v1`.
- Event có `event_id`, `run_id`, `sequence`, `event_type`, `timestamp`, `payload`.
- Evidence định vị theo page, timestamp, bounding box hoặc sheet/row/column.
- Error có `code`, `message`, `retryable`, `step_id`; không chứa API key, token hoặc PII thô.

## 4. Owner của các file dễ xung đột

| File/nhóm file | Owner mặc định | Quy tắc |
|---|---|---|
| `conversation/chat_pipeline.py`, `api/v1/chat.py`, `schemas/chat.py` | Người 1 | Người 2 yêu cầu thay đổi qua contract/adapter, không sửa trực tiếp |
| `agentic/contracts.py`, `state.py`, `workflow_engine.py` | Người 1 | Người 2 review bắt buộc |
| `agents/coordinator_agent.py`, `agents/evidence_agent.py` | Người 1 | Agent không truy cập DB trực tiếp |
| `agents/learning_decision_agent.py`, `agents/critic_agent.py` | Người 2 | Chỉ gọi Tool Registry |
| `services/search/*`, `rag_patterns/*` | Người 1 | Bọc lại, không copy logic |
| `services/study/*`, `services/quality/*` | Người 2 | Expose qua adapter dùng chung |
| `server/app/db/models.py` | Một owner theo từng migration | Người 1 giữ đến hết trace migration; sau đó bàn giao cho Người 2 làm learner migration |
| `api/v1/__init__.py`, `main.py`, `frontend/src/lib/api.ts` | Người 1 | Tập trung đăng ký router và API contract |
| `Chat.tsx`, `stores/chatStore.ts` | Người 1 | Nhận component artifact/approval từ Người 2 qua props |
| `Transformations.tsx`, `Dashboard.tsx`, `ArtifactViewer.tsx` | Người 2 | Không tạo renderer thứ hai trong Chat |
| `vi.ts`, `en.ts` | Người 2 | Người 1 gửi danh sách key trong PR |

## 5. Giai đoạn 0 - Baseline và contract (Tuần 1-2)

### Người 1

#### MA-001 - Baseline Chat/RAG

**Đọc và chạy:**

- `server/app/services/conversation/chat_pipeline.py`
- `server/app/api/v1/chat.py`
- `server/tests/test_chat_modes_matrix.py`
- `server/tests/test_e2e_pipeline.py`

**Công việc:** lưu kết quả test ba chat mode, edit/regenerate, citation và SSE; đo latency/token/provider; tạo fixture fast chat, standard RAG và yêu cầu nhiều bước.

**Nghiệm thu:** có baseline report trong `docs/research/`; không sửa test để tạo kết quả xanh giả.

#### MA-002 - Contract/state/policy

**Tạo:** `contracts.py`, `state.py`, `policies.py`, `schemas/agentic.py`, `tests/agentic/test_contracts.py`.

**Nghiệm thu:** serialize/deserialize ổn định; mode policy chặn đúng RAG/tool/image; state không chứa DB session hoặc provider client.

### Người 2

#### MA-003 - Baseline FE và wireframe

**Đọc:** `Chat.tsx`, `chatStore.ts`, `Transformations.tsx`, `transformationsStore.ts`, `ArtifactViewer.tsx`, `Dashboard.tsx`.

**Công việc:** kiểm thử chuyển conversation/reload khi stream; background artifact; output Học ngay; thiết kế activity drawer, run detail, approval và artifact card.

**Tạo:** `frontend/src/types/agentic.ts`; bổ sung `docs/MANUAL_CHAT_TEST_PLAN.md`.

**Nghiệm thu:** typecheck pass; parser bỏ qua event chưa biết để forward compatible.

### Việc chung

- Đồng bộ `multi_agent_target.puml` với đúng bốn Agent đã chốt.
- Vẽ sequence cho fast chat, standard RAG và multi-agent request.
- Chỉ sang giai đoạn 1 khi contract và mode policy được cả hai duyệt.

## 6. Giai đoạn 1 - Persistent workflow foundation (Tuần 3-4)

### Người 1

#### MA-101 - Database trace

**Sửa/tạo:**

- `server/app/db/models.py`
- `server/alembic/versions/add_agentic_workflow_tables.py`
- `server/app/services/agentic/persistence.py`
- `server/tests/agentic/test_persistence.py`

**Bảng:** `agent_runs`, `agent_steps`, `agent_tool_calls`, `agent_evidence`, `agent_decisions`, `human_approvals`.

**Nghiệm thu:** upgrade/downgrade được; index workspace/user/status/time; ACL đúng; trace payload được giới hạn và redacted.

#### MA-102 - Event bus và lifecycle

**Tạo:** `event_bus.py`, `workflow_engine.py`, `test_event_bus.py`.

**Nghiệm thu:** event sequence tăng đơn điệu; checkpoint bền vững; cancel/retry idempotent; workflow giả lập pause/resume được.

#### MA-103 - Agent Run API

**Tạo/sửa:** `api/v1/agent_runs.py`, router registration, `frontend/src/lib/api.ts`.

**Endpoint:** detail, steps, events, cancel, retry và approval.

**Nghiệm thu:** không truy cập run ngoài workspace; pagination và error code ổn định.

### Người 2

#### MA-104 - Agent run store

**Tạo:** `frontend/src/stores/agentRunStore.ts`, `frontend/src/hooks/useAgentRun.ts`.

**Nghiệm thu:** dedup bằng `event_id`; phục hồi run qua API sau reload; không mất run khi chuyển trang.

#### MA-105 - Run detail UI

**Tạo:**

- `components/agentic/AgentRunPanel.tsx`
- `components/agentic/AgentStepTimeline.tsx`
- `components/agentic/ApprovalCard.tsx`

**Hiển thị:** goal, route, trạng thái, plan, step/tool, evidence count, artifact, confidence, token, latency và lỗi; tuyệt đối không hiện chain-of-thought.

**Mốc:** workflow giả lập chạy được `running -> paused -> reload -> resume -> completed` và xem được trace.

## 7. Giai đoạn 2 - Tool Registry và Evidence Agent (Tuần 5-6)

### Người 1

#### MA-201 - Tool Registry

**Tạo:** `tool_registry.py`, `adapters/retrieval_tools.py`, `adapters/memory_tools.py`, tests.

**Bọc lại:** `tools_service_v2.py`, `hybrid_retriever_service.py`, `graph_evidence_service.py`, `graph_search_service.py`.

**Nghiệm thu:** tool có schema/version/timeout/risk; workspace scope inject từ context; write tool có idempotency; log được redact.

#### MA-202 - Evidence normalization

Chuẩn hóa document/web/image/audio/video/table/assessment thành `Evidence` nhưng vẫn tương thích với `Citation` hiện tại.

**Nghiệm thu:** PDF có page/chunk; media có timestamp; ảnh có bbox; bảng có sheet/row/column; relevance dùng đúng thang điểm.

#### MA-203 - MultimodalEvidenceAgent

**Tạo:** `agents/evidence_agent.py` và test.

**Vòng lặp:** chọn tool -> kiểm tra coverage/relevance/conflict -> retrieve lại có giới hạn -> trả `EvidenceBundle`.

**Nghiệm thu:** Agent không tạo answer cuối; có deadline/max retry; RAG-only không dùng memory làm factual source; ACL test bắt buộc.

### Người 2

#### MA-204 - Evidence UI dùng chung

**Tạo/sửa:** `components/agentic/EvidenceList.tsx`, `InlineCitation.tsx`, `CitationModal.tsx`, `ArtifactViewer.tsx`.

**Nghiệm thu:** click mở đúng page/timestamp/bbox/sheet; cùng một renderer evidence cho Chat và Transformations.

#### MA-205 - Quality tool adapters

**Tạo:** `adapters/quality_tools.py` và tests; bọc grounding, hallucination, fact check, validation và policy hiện có.

**Nghiệm thu:** mọi adapter trả `ToolResult`; không nuốt lỗi “optional”.

**Mốc:** câu hỏi đa nguồn tạo được `EvidenceBundle` có page/timestamp, xem được trên UI và không rò rỉ workspace.

## 8. Giai đoạn 3 - Coordinator và Multi-Agent graph (Tuần 7-8)

### Người 1

#### MA-301 - Request Router

**Tạo/sửa:** `request_router.py`, `chat_pipeline.py`, `api/v1/chat.py`, `schemas/chat.py`.

**Route:** `fast`, `rag`, `multi_agent`; `execution_mode=auto` mặc định; chat mode là policy cao hơn router.

**Nghiệm thu:** greeting/LLM-only đơn giản không khởi động Agent; standard RAG không chịu overhead multi-agent.

#### MA-302 - CoordinatorAgent

**Tạo:** `agents/coordinator_agent.py`, `budget.py`, tests.

**Nghiệm thu:** structured plan; bước độc lập chạy song song; giới hạn step/replan/token/deadline; cancel lan truyền; không truy cập DB trực tiếp.

#### MA-303 - Chat SSE agent events

**Sửa:** event bus, Chat API, `api.ts`, `chatStore.ts`, `Chat.tsx`.

**Nghiệm thu:** event cũ vẫn hoạt động; event mới cập nhật run store; reload khôi phục run; nút dừng cancel backend run.

### Người 2

#### MA-304 - CriticVerificationAgent

**Tạo:** `agents/critic_agent.py` và tests.

**Kiểm tra:** faithfulness, grounding, citation, số liệu, coverage, source conflict, learner signal và prompt injection.

**Nghiệm thu:** kết quả `accept`, `revise` hoặc `replan`; không sửa âm thầm; mọi retry được trace.

#### MA-305 - Human approval

**Tích hợp:** persistence, Agent Run API và `ApprovalCard.tsx`.

**Nghiệm thu:** action write/destructive/expensive có thể pause; approve/reject chỉ một lần; reload vẫn còn approval chờ.

**Mốc:** yêu cầu phức tạp chạy `Coordinator -> Evidence -> Critic -> answer`, có persistent trace và không regression fast/RAG.

## 9. Giai đoạn 4 - Learner model và Decision Agent (Tuần 9-10)

### Người 2 - Owner chính

#### MA-401 - Learner database

**Tạo/sửa trong cửa sổ merge riêng:** `models.py`, `add_learner_model_tables.py`, `learner_repository.py`, tests.

**Bảng:** `learning_concepts`, `learner_mastery`, `learning_observations`, `learning_goals`, `study_recommendations`.

**Nghiệm thu:** observation liên kết quiz/attempt/artifact/message/source; mastery có algorithm version; không suy diễn mastery khi thiếu observation.

#### MA-402 - Learner tools và scoring

**Tạo:** `adapters/learner_tools.py`, `learning_policy.py`, tests.

Scoring phải minh bạch, deterministic và kiểm thử được; LLM chỉ viết phần giải thích.

#### MA-403 - LearningDecisionAgent

**Output:** action, rationale summary, confidence, evidence IDs, expected benefit, duration, alternatives và approval requirement.

**Nghiệm thu:** xác định được kiến thức yếu từ observation; không dùng Memori preference làm bằng chứng năng lực.

#### MA-404 - Recommendation UI

**Sửa/tạo:** `Dashboard.tsx`, `LearningRecommendationCard.tsx`, `vi.ts`, `en.ts`.

**Nghiệm thu:** hiện lý do/evidence/confidence/alternative; cho chấp nhận, bỏ qua hoặc mở artifact.

### Người 1 - Hỗ trợ

#### MA-405 - Assessment/media evidence

- Chuẩn hóa quiz/exam attempt thành assessment evidence.
- Hoàn thiện timestamp transcript và table coordinates.
- Chỉ gọi Decision Agent khi yêu cầu thực sự cần learner state.

**Mốc:** giải thích được ba kiến thức yếu và đề xuất hành động có evidence/confidence.

## 10. Giai đoạn 5 - Chat/Transformations integration (Tuần 11)

### Người 1 - MA-501 Chat artifact

**Sửa/tạo:** `Chat.tsx`, `chatStore.ts`, `ChatArtifactCard.tsx`, message metadata, event `artifact_created`.

**Nghiệm thu:** card hiện ngay và tồn tại sau reload; edit/regenerate không tạo bubble/artifact trùng; tải/xóa đúng permission.

### Người 2 - MA-502 Unified artifact workflow

**Sửa/tạo:** `adapters/study_tools.py`, `study_practice_service.py`, `study_transformation_service.py`, `api/v1/study.py`, `Transformations.tsx`, `transformationsStore.ts`, `ArtifactViewer.tsx`.

**Nghiệm thu:** Chat và Transformations gọi cùng service; artifact có `agent_run_id`, `origin_message_id`, evidence và status; background list khôi phục sau reload.

### Người 2 - MA-503 Hỏi AI về kết quả

Transformations mở Chat bằng `artifact_id`; Chat lấy artifact qua tool, phân tích câu sai và ghi learner observation khi policy cho phép.

**Nghiệm thu:** không copy full artifact vào query string/local storage; giữ ACL và source map.

## 11. Giai đoạn 6 - Hardening (Tuần 12)

### Người 1

- Cancel FE -> API -> workflow -> tool/Celery.
- Retry idempotent, không trùng message/citation/evidence/artifact.
- Timeout/deadline/budget và Auto model rotation.
- Prompt-injection test cho tài liệu/tool result.
- Load test SSE và Agent Run API.

### Người 2

- Approval policy và UX approve/reject.
- Critic false-positive/false-negative tests.
- Decision low-evidence/confidence/alternative behavior.
- Accessibility, responsive, light/dark và i18n audit.
- Rollback learner observation khi run thất bại.

**Mốc:** run lỗi có error code rõ, retry đúng checkpoint, cancel không để process mồ côi và không có silent failure.

## 12. Giai đoạn 7-8 - Evaluation, báo cáo và release (Tuần 13-16)

### Người 1

- Evaluation runner cho LLM-only, standard RAG và Multi-Agent RAG.
- Đo Task Completion, Tool Selection, Citation Accuracy, Context Precision/Recall, latency, token và cost.
- Ablation graph retrieval, re-plan và Evidence Agent.
- Chốt architecture, sequence, deployment, API/security docs; migration clean install và Docker smoke test.

### Người 2

- Đo faithfulness, hallucination, decision usefulness, mastery calibration và artifact quality.
- Tổng hợp failure cases, confidence interval, bảng/biểu đồ và demo UI.
- Chốt ERD learner/trace, manual test, screenshot, video demo và nội dung báo cáo.

### Cả hai

- Demo fast chat, RAG có citation và multi-agent goal phức tạp.
- Demo pause/reload/resume, approval, artifact và learning recommendation.
- Tag commit nguồn; đồng bộ sang `DuanCNTT` mà không mang `.env`, key, storage hoặc DB dump.

## 13. Backlog theo người

### Người 1 - Runtime & Evidence

- [ ] MA-001 Baseline Chat/RAG
- [ ] MA-002 Contract/state/policy
- [ ] MA-101 Trace DB và persistence
- [ ] MA-102 Event bus/workflow lifecycle
- [ ] MA-103 Agent Run API
- [ ] MA-201 Tool Registry
- [ ] MA-202 Evidence normalization
- [ ] MA-203 MultimodalEvidenceAgent
- [ ] MA-301 Request Router
- [ ] MA-302 CoordinatorAgent
- [ ] MA-303 Chat SSE/restore run
- [ ] MA-405 Assessment/media evidence
- [ ] MA-501 Chat artifact
- [ ] Runtime hardening và evaluation harness

### Người 2 - Learning & Experience

- [ ] MA-003 FE baseline/wireframe
- [ ] MA-104 Agent run store
- [ ] MA-105 Run detail UI
- [ ] MA-204 Evidence UI
- [ ] MA-205 Quality adapters
- [ ] MA-304 CriticVerificationAgent
- [ ] MA-305 Human approval
- [ ] MA-401 Learner DB
- [ ] MA-402 Learner tools/scoring
- [ ] MA-403 LearningDecisionAgent
- [ ] MA-404 Recommendation UI
- [ ] MA-502 Unified artifact workflow
- [ ] MA-503 Hỏi AI về artifact
- [ ] UX/decision hardening và evaluation

## 14. Quy trình branch và merge

1. Issue theo mã `MA-xxx`; mỗi issue chỉ có một owner.
2. Branch: `agentic/ma-xxx-mo-ta-ngan`.
3. Commit theo thứ tự contract -> implementation -> test -> docs.
4. PR phải ghi migration, API/SSE thay đổi, test đã chạy và ảnh UI nếu có.
5. Contract, DB, mode policy, security và SSE bắt buộc người còn lại review.
6. Không giữ branch sửa `Chat.tsx` hoặc `models.py` qua nhiều milestone.
7. Không merge UI mock như tính năng thật khi backend contract chưa tồn tại.
8. Sau mỗi milestone: backend tests, frontend build, smoke test, inventory và UML.

## 15. Definition of Done cho mỗi công việc

- Contract, mode policy và workspace policy rõ ràng.
- Có timeout, retry/cancel và error code nếu là runtime task.
- Có trace, redaction và idempotency nếu gọi tool hoặc ghi DB.
- Có unit test và integration/contract test khi qua API/SSE/DB.
- FE có loading, empty, error, reload, keyboard, `vi/en` và light/dark.
- Không regression fast chat, standard RAG, edit/regenerate và citation.
- Inventory, `AGENTS.md`, UML/API docs được cập nhật khi liên quan.

## 16. Việc có thể bắt đầu ngay

### Người 1

1. Chạy baseline backend và lưu report.
2. Tạo contract/state/policy cùng unit tests.
3. Phác migration trace và Agent Run repository.
4. Chưa thay đổi logic lớn trong `chat_pipeline.py` trước khi router có test.

### Người 2

1. Chạy frontend build và manual regression Chat/Transformations.
2. Vẽ wireframe Agent Run panel, approval và Chat artifact card.
3. Tạo `frontend/src/types/agentic.ts` từ contract đã review.
4. Có thể dùng fixture cho timeline nhưng phải ghi rõ `fixture-only`.

### Buổi review chung đầu tiên

- Chốt contract v1 và error taxonomy.
- Chốt route fast/rag/multi-agent và mode policy.
- Chốt danh sách SSE event.
- Chốt ERD trace và owner migration.
- Chốt vertical slice đầu tiên: yêu cầu đa nguồn -> Coordinator -> Evidence -> Critic -> answer có citation -> xem trace sau reload.
