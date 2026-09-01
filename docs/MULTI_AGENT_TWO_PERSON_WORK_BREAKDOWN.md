# Phân công nâng cấp Multi-Agent cho nhóm 2 người

> Tài liệu thực thi cho `MULTI_AGENT_THESIS_UPGRADE_PLAN.md`. Đây là danh sách việc cần làm, không phải mô tả tính năng đã hoàn thành.

## 0. Quyết định nghiên cứu và cổng bắt đầu

- **Nhánh A là đóng góp chính:** Evidence-Critic Multi-Agent RAG cho hỏi đáp học liệu đa phương thức có citation và bounded re-plan.
- **Nhánh B là mở rộng:** LearningDecisionAgent ra quyết định học tập cá nhân; chỉ bắt đầu sau khi Nhánh A có baseline và vertical slice ổn định.
- Chưa tạo Agent runtime, migration trace hoặc sửa lớn `chat_pipeline.py` trước khi giảng viên duyệt ba RQ, dataset, baseline và metrics.
- Software regression hiện tại chỉ chứng minh sản phẩm không hỏng; không thay thế thực nghiệm khoa học.
- Mỗi đầu việc triển khai sau Research Gate phải gắn với một RQ, baseline/ablation hoặc yêu cầu product bắt buộc.

Source of truth cho hai thành viên: `WEEK_04_RESEARCH_PROGRESS_REPORT.md` -> `RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md` -> `research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` -> kế hoạch tổng -> tài liệu phân công này. Code và test đang chạy luôn quyết định trạng thái **đã triển khai**.

## 1. Cách chia trách nhiệm

Hai thành viên đều làm cả backend và frontend, nhưng mỗi người sở hữu một luồng dọc để có thể làm song song và giảm xung đột:

| Thành viên | Luồng sở hữu | Agent sở hữu | Kết quả chính |
|---|---|---|---|
| **Người 1 - Experiment Runtime & Evidence** | Evaluation runner Nhánh A, baseline `B0-B5`, workflow state/trace, request router, Tool Registry, Chat SSE, evidence đa phương thức | `CoordinatorAgent`, `MultimodalEvidenceAgent` | Baseline tái lập được; Chat chọn đúng fast/RAG/multi-agent và trả bằng chứng truy nguyên được |
| **Người 2 - Research Quality & Learning** | Paper verification, dataset/annotation/metrics, Critic evaluation, learner model, artifact/Transformations/Dashboard | `CriticVerificationAgent`, `LearningDecisionAgent` | Dataset và phép đo đáng tin cậy; Critic giảm hallucination; quyết định học tập có evidence/confidence |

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
11. Sau mỗi thay đổi code và trước commit phải audit docs/UML/API/ERD liên quan; sau commit phải kiểm tra lại diff đã commit theo Documentation Reality Gate trong `AGENTS.md`.
12. Không ghi “đã hoàn thành/đã xác minh” nếu chưa có test hoặc raw experiment output tương ứng.

## 3. Contract phải đóng băng sau Research Gate, trước khi tách nhánh triển khai

Phần này là contract **dự kiến**. Chỉ tạo file và đóng băng v1 sau khi Giai đoạn 0 đạt Exit bắt buộc; trước đó hai người chỉ review schema trên tài liệu để tránh phát sinh code bỏ đi.

**Người 1 triển khai và merge; Người 2 review bắt buộc:**

- `ExecutionContext`, `WorkflowState`, `RunBudget`, `RunProvenance`
- `AgentTask`, `AgentResult`
- `ToolDefinition`, `ToolResult`
- `Evidence`, `EvidenceBundle`
- `LearningObservation`, `LearningDecision`
- `VerificationResult`
- SSE event envelope, optimistic-lock/lease contract, outbox event và error taxonomy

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
- Event có `event_id`, `schema_version`, `run_id`, `sequence`, `event_type`, `timestamp`, `payload`.
- Evidence định vị theo page, timestamp, bounding box hoặc sheet/row/column.
- `workflow_version` mô tả logic; `state_version` dùng optimistic locking; không dùng lẫn hai trường.
- Step lease có owner/token/expiry/heartbeat; event delivery là at-least-once và consumer phải deduplicate.
- Error có `code`, `message`, `retryable`, `step_id`; không chứa API key, token hoặc PII thô.

## 4. Owner của các file dễ xung đột

| File/nhóm file | Owner mặc định | Quy tắc |
|---|---|---|
| `conversation/chat_pipeline.py`, `api/v1/chat.py`, `schemas/chat.py` | Người 1 | Người 2 yêu cầu thay đổi qua contract/adapter, không sửa trực tiếp |
| `agentic/contracts.py`, `state.py`, `workflow_engine.py`, `concurrency.py`, `outbox.py`, `provenance.py` | Người 1 | Người 2 review bắt buộc |
| `agents/coordinator_agent.py`, `agents/evidence_agent.py` | Người 1 | Agent không truy cập DB trực tiếp |
| `agents/learning_decision_agent.py`, `agents/critic_agent.py` | Người 2 | Chỉ gọi Tool Registry |
| `agentic/decision_engine/*` | Người 2 | Deterministic/versioned; LLM không tự đặt mastery hoặc đổi action |
| `services/search/*`, `rag_patterns/*` | Người 1 | Bọc lại, không copy logic |
| `services/study/*`, `services/quality/*` | Người 2 | Expose qua adapter dùng chung |
| `server/app/db/models.py` | Một owner theo từng migration | Người 1 giữ đến hết trace migration; sau đó bàn giao cho Người 2 làm learner migration |
| `api/v1/__init__.py`, `main.py`, `frontend/src/lib/api.ts` | Người 1 | Tập trung đăng ký router và API contract |
| `Chat.tsx`, `stores/chatStore.ts` | Người 1 | Nhận component artifact/approval từ Người 2 qua props |
| `Transformations.tsx`, `Dashboard.tsx`, `ArtifactViewer.tsx` | Người 2 | Không tạo renderer thứ hai trong Chat |
| `vi.ts`, `en.ts` | Người 2 | Người 1 gửi danh sách key trong PR |

## 5. Giai đoạn 0 - Research Gate và baseline tái lập (Tuần 1-2)

### Người 1

#### RG-001 - Evaluation harness và baseline Nhánh A

**Đọc và chạy:**

- `server/app/services/conversation/chat_pipeline.py`
- `server/app/api/v1/chat.py`
- `server/tests/test_chat_modes_matrix.py`
- `server/tests/test_e2e_pipeline.py`

**Công việc:** tách software regression khỏi research evaluation; tạo adapter dataset, prediction schema, metric runner và cấu hình cho `B0-B3`; lưu kết quả test ba chat mode, edit/regenerate, citation/SSE như regression baseline riêng.

**Nghiệm thu:** cùng một split nhỏ chạy được `B0-B3`; có raw predictions/citations, latency/token, config, seed và commit SHA. Regression report được lưu riêng; không sửa test để tạo kết quả xanh giả.

#### RG-002 - Dataset ingestion và evidence schema

**Công việc:** phối hợp Người 2 chốt manifest/split; tạo loader cho MultiModalQA và benchmark nội bộ; chuẩn hóa source/page/timestamp/evidence span dùng chung cho retrieval và evaluator.

**Nghiệm thu:** loader tái lập được từ manifest/checksum; sample không rò giữa development/test; citation evaluator đọc được cùng schema.

### Người 2

#### RG-003 - Paper, dataset và metric verification

**Đọc:** `RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`, workbook paper, paper/source code của `B1-B5`, tài liệu MultiModalQA, RAGTruth, DocVQA và EdNet.

**Công việc:** xác minh tối thiểu 15 paper đọc sâu/5 mô hình đối sánh; kiểm tra license, task, split và metric; soạn annotation guideline cho benchmark nội bộ; chuẩn bị mẫu human review cho faithfulness/citation/decision.

**Nghiệm thu:** workbook có trạng thái verified và link nguồn chính; dataset card/manifest không thiếu license; metric có định nghĩa, input/output và ví dụ kiểm thử.

#### RG-004 - FE regression và trace wireframe

**Công việc:** kiểm thử Chat/Transformations hiện tại, ghi lại UX baseline; vẽ activity drawer, run detail, evidence/citation và approval. Chưa ghép UI giả vào production route.

**Nghiệm thu:** có manual regression evidence và wireframe được cả hai review; không trình bày fixture như backend đã chạy.

### Việc chung

- Trình giảng viên duyệt RQ1-RQ3, Nhánh A/Nhánh B, dataset, baseline và metrics.
- Chạy pilot `B0-B3`, rà annotation/metric và khóa protocol trước khi xem test set.
- Đồng bộ `multi_agent_target.puml` với đúng bốn Agent; `CoordinatorAgent` kiêm lập kế hoạch, không có `PlannerAgent` riêng.
- Chỉ sau khi Research Gate đạt mới tạo `contracts.py`, `state.py`, `policies.py`, schema FE và sequence/ERD runtime.

**Exit bắt buộc:** có phạm vi được duyệt, paper/dataset manifest, metric scripts, pilot raw outputs và protocol version. Nếu thiếu một mục, chưa sang Giai đoạn 1.

## 6. Giai đoạn 1 - Persistent workflow foundation (Tuần 3-4)

### Người 1

#### MA-101 - Database trace, ownership và provenance

**Sửa/tạo:**

- `server/app/db/models.py`
- `server/alembic/versions/add_agentic_workflow_tables.py`
- `server/app/services/agentic/persistence.py`
- `server/app/services/agentic/concurrency.py`
- `server/app/services/agentic/provenance.py`
- `server/tests/agentic/test_persistence.py`

**Bảng:** `agent_runs`, `agent_steps`, `agent_tool_calls`, `agent_evidence`, `agent_decisions`, `human_approvals`, `workflow_outbox`.

**Nghiệm thu:** upgrade/downgrade được; `state_version` compare-and-swap; step lease acquire/renew/expire/takeover; stale worker không finalize; unique idempotency chặn side effect trùng; run lưu immutable provenance; ACL đúng và trace redacted.

#### MA-102 - Transactional Outbox, event bus và lifecycle

**Tạo:** `outbox.py`, `event_bus.py`, `workflow_engine.py`, `test_outbox.py`, `test_event_bus.py`.

**Nghiệm thu:** state và outbox ghi cùng transaction; dispatcher retry/backoff/dead-letter; event sequence tăng đơn điệu; SSE/Celery/notification dedup bằng `event_id`; broker lỗi sau DB commit vẫn replay; cancel/retry idempotent và pause/resume được.

#### MA-103 - Agent Run API

**Tạo/sửa:** `api/v1/agent_runs.py`, router registration, `frontend/src/lib/api.ts`.

**Endpoint:** detail, steps, events, cancel, retry và approval.

**Nghiệm thu:** không truy cập run ngoài workspace; pagination và error code ổn định.

### Người 2

#### MA-104 - Agent run store

**Tạo:** `frontend/src/stores/agentRunStore.ts`, `frontend/src/hooks/useAgentRun.ts`.

**Nghiệm thu:** dedup bằng `event_id`, bỏ sequence cũ và reconnect bằng cursor/`Last-Event-ID`; phục hồi run qua API sau reload; không mất run khi chuyển trang.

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

**Tạo:** `adapters/learner_tools.py`, `learning_policy.py`, `decision_engine/mastery_estimator.py`, `forgetting_model.py`, `candidate_generator.py`, `constraint_solver.py`, `action_ranker.py` và tests.

Scoring/ranking/constraint phải minh bạch, deterministic, versioned và kiểm thử được; LLM chỉ sinh candidate có schema hoặc viết phần giải thích, không tự đặt mastery hay đổi selected action.

#### MA-403 - LearningDecisionAgent

**Output:** action, rationale summary, confidence, evidence IDs, expected benefit, duration, alternatives và approval requirement.

**Nghiệm thu:** xác định được kiến thức yếu từ observation; không dùng Memori preference làm bằng chứng năng lực.

#### MA-404 - Recommendation UI

**Sửa/tạo:** `Dashboard.tsx`, `LearningRecommendationCard.tsx`, `vi.ts`, `en.ts`.

**Nghiệm thu:** hiện lý do/evidence/confidence/alternative; cho chấp nhận, bỏ qua hoặc mở artifact.

#### MA-406 - Learner Data Governance

**Công việc:** định nghĩa consent/retention matrix; API và service cho export, learner-profile reset và deletion propagation; audit PostgreSQL, pgvector, Neo4j, Redis, MinIO/index/cache; UI xác nhận và trạng thái xử lý.

**Nghiệm thu:** không xóa tài liệu gốc khi chỉ reset learner profile; không export dữ liệu user/workspace khác; deletion retry idempotent và báo rõ phần backup tuân theo retention policy.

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
- Load/concurrency test lease, optimistic lock và stale worker; retry không trùng message/citation/evidence/artifact/decision.
- Fault-injection DB/broker/outbox dispatcher, replay và dead-letter.
- Timeout/deadline/budget và Auto model rotation.
- Prompt-injection test cho tài liệu/tool result.
- Load test SSE và Agent Run API.
- Đo SLO v0 theo route; chỉ khóa SLO v1 sau baseline.

### Người 2

- Approval policy và UX approve/reject.
- Critic false-positive/false-negative tests.
- Decision low-evidence/confidence/alternative behavior.
- Consent, retention, export, learner-profile reset và deletion propagation tests.
- Accessibility, responsive, light/dark và i18n audit.
- Rollback learner observation khi run thất bại.

**Mốc:** run lỗi có error code rõ; retry đúng checkpoint; worker/broker crash phục hồi được; không có duplicate side effect/silent event loss; dữ liệu người học export/reset/delete đúng scope; có báo cáo SLO baseline.

## 12. Giai đoạn 7-8 - Evaluation, báo cáo và release (Tuần 13-16)

### Người 1

- Chạy evaluation runner đã khóa từ Giai đoạn 0 cho `B0-B5`, `P0-P1` trên cùng split/budget.
- Đo Answer F1/EM, Task Completion, Citation Precision/Recall/F1, Context Precision/Recall, latency, token và cost.
- Ablation graph retrieval, re-plan và Evidence Agent.
- Chốt architecture, sequence, deployment, API/security docs; migration clean install và Docker smoke test.

### Người 2

- Đo faithfulness/hallucination và human-review sample; nếu Nhánh B được duyệt, chạy `D0-D2/P2`, NDCG@k, Expert Agreement và calibration.
- Tổng hợp failure cases, confidence interval, bảng/biểu đồ và demo UI.
- Chốt ERD learner/trace, manual test, screenshot, video demo và nội dung báo cáo.

### Cả hai

- Demo fast chat, RAG có citation và multi-agent goal phức tạp.
- Demo pause/reload/resume, approval, artifact và learning recommendation.
- Tag commit nguồn; đồng bộ sang `DuanCNTT` mà không mang `.env`, key, storage hoặc DB dump.

## 13. Backlog theo người

### Người 1 - Experiment Runtime & Evidence

- [ ] RG-001 Evaluation harness và pilot `B0-B3`
- [ ] RG-002 Dataset ingestion/evidence schema
- [ ] Sau Research Gate: contract/state/policy
- [ ] MA-101 Trace DB, ownership và provenance
- [ ] MA-102 Transactional Outbox/event bus/workflow lifecycle
- [ ] MA-103 Agent Run API
- [ ] MA-201 Tool Registry
- [ ] MA-202 Evidence normalization
- [ ] MA-203 MultimodalEvidenceAgent
- [ ] MA-301 Request Router
- [ ] MA-302 CoordinatorAgent
- [ ] MA-303 Chat SSE/restore run
- [ ] MA-405 Assessment/media evidence
- [ ] MA-501 Chat artifact
- [ ] Runtime hardening và thực nghiệm `B0-B5/P0-P1`

### Người 2 - Research Quality & Learning

- [ ] RG-003 Paper/dataset/metric verification
- [ ] RG-004 FE regression và trace wireframe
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
- [ ] MA-406 Learner Data Governance
- [ ] MA-502 Unified artifact workflow
- [ ] MA-503 Hỏi AI về artifact
- [ ] UX/decision hardening và evaluation

## 14. Quy trình branch và merge

1. Issue nghiên cứu dùng mã `RG-xxx`, issue triển khai dùng `MA-xxx`; mỗi issue chỉ có một owner.
2. Branch: `research/rg-xxx-mo-ta-ngan` hoặc `agentic/ma-xxx-mo-ta-ngan`.
3. Contract được merge trước implementation phụ thuộc. Trong từng issue, implementation, test và tài liệu bị ảnh hưởng phải nằm cùng commit logic; không để tài liệu sang milestone sau.
4. PR phải ghi migration, API/SSE thay đổi, test đã chạy và ảnh UI nếu có.
5. Contract, DB, mode policy, security và SSE bắt buộc người còn lại review.
6. Không giữ branch sửa `Chat.tsx` hoặc `models.py` qua nhiều milestone.
7. Không merge UI mock như tính năng thật khi backend contract chưa tồn tại.
8. Sau mỗi milestone: backend tests, frontend build, smoke test, inventory và UML.
9. Mỗi commit thay đổi kiến trúc/hành vi phải mang theo docs liên quan; sau commit kiểm tra lại `git show` trước khi chuyển issue.

## 15. Definition of Done cho mỗi công việc

- Contract, mode policy và workspace policy rõ ràng.
- Có timeout, retry/cancel và error code nếu là runtime task.
- Có trace, redaction và idempotency nếu gọi tool hoặc ghi DB.
- Distributed task có optimistic lock, lease/heartbeat, stale-worker rejection và outbox event.
- Run lưu provenance version/hash đủ để tái lập; decision tách deterministic engine khỏi LLM explanation.
- Dữ liệu người học có consent, retention, export/reset/delete đúng scope khi tính năng liên quan.
- Có unit test và integration/contract test khi qua API/SSE/DB.
- FE có loading, empty, error, reload, keyboard, `vi/en` và light/dark.
- Không regression fast chat, standard RAG, edit/regenerate và citation.
- Inventory, `AGENTS.md`, UML/API docs được cập nhật khi liên quan.
- Có RQ/experiment ID hoặc lý do product rõ ràng; experiment task phải lưu raw output, config, dataset version và commit SHA.
- Documentation Reality Gate đã chạy trước commit và được xác nhận lại sau commit.

## 16. Việc có thể bắt đầu ngay

### Người 1

1. Tạo evaluation schema/runner và adapter pilot cho `B0-B3`.
2. Lưu software-regression baseline Chat/RAG riêng với research results.
3. Phối hợp tạo dataset manifest, checksum và evidence schema.
4. Chưa tạo Agent/migration hoặc thay đổi logic lớn `chat_pipeline.py` trước Research Gate.

### Người 2

1. Xác minh 15 paper đọc sâu và 5 mô hình đối sánh từ nguồn chính/source code.
2. Kiểm tra dataset/license/split/metric; viết annotation guideline và human-review form.
3. Chạy frontend build/manual regression Chat/Transformations và lưu bằng chứng baseline.
4. Vẽ wireframe Agent Run/evidence/approval; fixture phải ghi rõ `fixture-only`, chưa tạo production types trước khi contract được duyệt.

### Buổi review chung đầu tiên

- Chốt ba RQ, Nhánh A chính/Nhánh B mở rộng và tiêu chí Research Gate.
- Chốt dataset manifest, split, baseline `B0-B5/P0-P1`, metrics và pilot `B0-B3`.
- Sau khi đạt gate mới chốt contract v1, route fast/rag/multi-agent, SSE, ERD và owner migration.
- Chốt `workflow_version`/`state_version`, lease/fencing, idempotency unique key, transactional outbox và at-least-once consumer dedup.
- Chốt RunProvenance, Decision Engine boundary, Data Governance matrix và cách đo SLO v0.
- Chốt vertical slice theo hai bước: `P0` Coordinator -> Evidence -> answer có citation; `P1` thêm Critic -> bounded re-plan -> trace sau reload.
