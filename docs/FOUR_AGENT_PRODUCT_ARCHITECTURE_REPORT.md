# Báo cáo nâng cấp kiến trúc AI đa tác tử bốn Agent

**Thay đổi 02/11/2026:** Chat chỉ còn luồng kết hợp; hai policy riêng đã bị loại
bỏ khỏi API/UI/pipeline. Context mới mặc định `hybrid`, cache
`policy:v12-unified-chat`, ComplexityRouter v3 không còn tham số chat mode.
Giữ bốn vai trò, DAG, Critic, learner scope và atomic finalization. Web Research
và consent vẫn là đề xuất, chưa triển khai. [Contract](chat_modes_matrix.md).

**Đối chiếu runtime 26/10:** P0/P1 v6, P2 v6, P3 v14, Critic v9;
ranker v11/diagnostic v9 và Chat cache policy v11. ToolRegistry kiểm input/output
schema, cache theo run/user/workspace/mode/documents, chỉ cache success, khóa các
lời gọi giống nhau trong tiến trình và không trả raw exception. Khóa local không
thay step/run lease hoặc quyền của adapter. Quiz mới nhận ordered answers và
chấm bằng khóa DB (`server-quiz-grading:v1`), không nhận tổng điểm client làm chuẩn.
Xem [ma trận tài liệu](DOCUMENTATION_STATUS.md) và
[nghiệm thu](reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md)
cho phạm vi evidence; các số kiểm thử có ngày dưới đây là snapshot.

**Bổ sung lịch sử 23/10:** Quyết định học tập đã có replay trên lịch sử Cognitive Tutor
và đối sánh Agent/tool với LLM cố định trên tình huống đặc tả, ghi tại
[protocol quyết định](./research/LEARNING_DECISION_PROTOCOL.md). Ranker v10/
diagnostic v9, profile Beta(1,1), P2 v6/P3 v14 là runtime mới hơn snapshot bên
dưới. Phép đo trạng thái học và tuân thủ policy chưa chứng minh learning gain.

Mốc kiến trúc ban đầu: 2026-09-28; contract hiện hành được hiệu chỉnh ở trên và trong các mục runtime.

Các kết quả kiểm thử 28/09 và [audit 04/10](reports/history/CURRENT_PRODUCT_STATUS_2026_10_04.md)
là lịch sử, không phải trạng thái source mới nhất.

## 1. Phạm vi và nguồn chuẩn

Bản nâng cấp này được triển khai sau khi đối chiếu `AGENTS.md`, protocol nghiên cứu, kế hoạch nâng cấp Multi-Agent, phân công hai người, kiến trúc hệ thống, inventory, pipeline tiền xử lý, ma trận Chat, paper review matrix và báo cáo kiểm thử Chat. Source code đang chạy là nguồn xác nhận cuối cùng khi tài liệu cũ khác với runtime.

Mục tiêu kỹ thuật là bổ sung nhánh quyết định học tập cá nhân mà không thay đổi hành vi của Fast Chat và Standard RAG:

```text
Goal -> Plan -> Act -> Observe -> Verify -> Re-plan -> Finalize
```

Hệ thống hiện có bốn biến thể thực thi độc lập:

| Biến thể | Thành phần | Mục đích |
|---|---|---|
| P0 | Coordinator + Multimodal Evidence | Trả lời có evidence và citation gate |
| P1 | P0 + Critic Verification | Kiểm chứng claim và bounded re-plan |
| P2 | P1 + Learning Decision | Cá nhân hóa hành động học từ learner state, có approval gate |
| P3 | P2 + Supervisor/typed DAG/recovery | Runtime product mặc định, selective parallelism và bounded recovery |

P3 là implementation product mặc định có thể chạy và kiểm thử; P0-P2 vẫn là baseline versioned. Tài liệu này không kết luận P2/P3 tốt hơn baseline vì benchmark và đánh giá chuyên gia chưa hoàn tất.

## 2. Kiến trúc runtime sau nâng cấp

`ComplexityRouter` vẫn nằm sau auth, ACL và safety. Greeting đi Fast Chat; câu hỏi tài liệu đơn bước đi Standard RAG; yêu cầu nhiều bước hoặc cần quyết định học tập đi Multi-Agent. Policy nhận diện quyết định học tập là deterministic, không thêm một LLM call trung gian.

Trong nhánh Multi-Agent:

1. `CoordinatorAgent` phân loại goal theo chiến lược semantic, lexical hoặc relational rồi tạo plan có thứ tự/dependency trong budget.
2. `MultimodalEvidenceAgent` chọn tool versioned theo mục tiêu. Theo source ngày 31/10, trung tính/semantic và lexical dùng vector + full-text; relational bổ sung graph. Visual/table/multimodal theo intent mới chọn kênh native tương ứng. Discovery native cho câu trung tính theo capability là TARGET W03/A02, chưa phải default. Kênh tương thích vẫn mang tên `bm25`, còn production executor dùng PostgreSQL FTS với GIN index và chỉ fallback pure-Python BM25 trong test cô lập hoặc database chưa migrate. Sau đó Agent hợp nhất, deduplicate và xếp hạng evidence. Với yêu cầu Hybrid phức tạp có ảnh đính kèm, workflow gọi vision dưới cùng budget để tạo visual Evidence scope theo user/workspace; chỉ hash, MIME và mô tả được lưu, không lưu raw base64.
3. `LearningDecisionAgent` chỉ chạy khi yêu cầu thực sự cần learner state. Agent lấy profile rồi chọn `diagnose_learning_gaps:v1` khi chưa có assessment hoặc `rank_learning_actions:v1` khi đã có concept state. Trong P3 mixed-source, timeout của nhánh cá nhân hóa được ghi là degraded và workflow tiếp tục bằng document evidence đã thu được; learner-only hoặc yêu cầu không có evidence thay thế vẫn fail closed.
4. Coordinator sinh draft từ numbered evidence và structured learning decision.
5. `CriticVerificationAgent` phân loại atomic item thành factual, recommendation, limitation hoặc procedural; factual claim bắt buộc có citation thật, còn lời khuyên/giới hạn được giữ khi được trình bày đúng bản chất. Recommendation/approval có side effect chỉ được phát hành sau khi Critic chấp nhận, decision policy và citation gate đạt.
6. Critic chỉ chọn `accept`, `retrieve_more`, `revise` hoặc `refuse`; một partial answer được `accept` khi mọi factual claim đều được hỗ trợ và phần còn thiếu được nêu cụ thể. `refuse` toàn bộ chỉ dùng khi không còn phần factual hữu ích, còn mâu thuẫn, hoặc verification/policy fail closed. Mọi vòng lặp chịu giới hạn step, re-plan, tool call, token, deadline tổng và chi phí ước tính theo rate cấu hình.
7. Kết quả, event, evidence, decision, tool call, approval và provenance được lưu trước khi hiển thị lại qua API.

OCR, ASR, vector/full-text search, Neo4j graph search, reranking, quiz, flashcard, TTS và artifact generation vẫn là Tool/Service. Không tạo thêm Agent hình thức cho các hàm cố định này.

## 3. Vai trò bốn Agent

### CoordinatorAgent

- Nhận goal và execution context đã scope theo `user_id`, `workspace_id`, conversation và document.
- Tạo plan P0/P1/P2/P3, không lưu chain-of-thought; P3 được registry/validator kiểm tra trước khi chạy.
- Dựng draft từ evidence đã đánh số và learning decision đã cấu trúc.
- Chỉ thêm bước Learning Decision khi policy xác định câu hỏi cần cá nhân hóa.

### MultimodalEvidenceAgent

- Tái sử dụng retrieval stack hiện tại thay vì viết lại RAG.
- Evidence giữ modality, score, content hash, access scope, tool version và locator.
- Locator hỗ trợ page/paragraph/bbox, slide, sheet/row/column/cell, URL/span và timestamp.
- Evidence trùng nội dung được hợp nhất provenance trước khi đưa vào draft.
- Ảnh chat trong nhánh Hybrid được chuyển thành typed Evidence bằng một provider call có timeout/budget; raw image không đi vào AgentRun, ToolCall hoặc provenance.

### LearningDecisionAgent

- Đọc learner profile đúng user/workspace.
- Đọc quiz attempts/flashcard review cùng schema learner chuẩn hóa. Mỗi lần trả lời quiz hoặc review flashcard ghi observation append-only và cập nhật mastery trong cùng transaction có khóa theo user/workspace/concept.
- Tách thuật toán xếp hạng deterministic khỏi phần diễn đạt của LLM.
- Trả primary action, alternatives, confidence, expected benefit, duration, difficulty, rationale và evidence IDs.
- Khi chưa có assessment đủ tin cậy, chọn diagnostic quiz thay vì suy đoán điểm yếu.
- Kế hoạch học dài hạn đặt `approval_required=true` và không được tự áp dụng.

### CriticVerificationAgent

- Kiểm tra từng câu/bullet có nội dung factual với evidence thật; không chỉ kiểm tra claim đầu tiên hoặc claim do provider tự chọn.
- Không chấp nhận claim `supported` nếu không có evidence ID hợp lệ.
- Phân biệt factual claim với recommendation, limitation và procedural text để không biến một câu trả lời từng phần hợp lệ thành câu từ chối mẫu.
- Khi learner evidence thiếu nhưng document evidence hợp lệ, giữ phần đối chiếu có citation, từ chối riêng kết luận cá nhân hóa và cho phép kế hoạch tạm thời được gắn nhãn rõ ràng.
- Kiểm tra learning decision có learner evidence, confidence phù hợp và approval gate.
- Mọi draft do nhánh `revise` tạo ra phải được kiểm chứng lại trước khi phát hành; `revised_answer` làm mất quá nửa cấu trúc hoặc bảng gốc bị loại và workflow redraft từ Evidence.
- Lần xác minh đầu tiên fail closed khi provider hoặc parser JSON của Critic lỗi. Nếu Critic chỉ lỗi ở lần tái xác minh sau khi đã có một partial answer đạt citation gate, workflow khôi phục đúng draft, thứ tự Evidence và `VerificationResult` an toàn gần nhất từ checkpoint thay vì xóa toàn bộ nội dung hữu ích.

## 4. Learner model và Decision Engine

Migration `learner_decision_p2_v1` thêm:

| Bảng | Vai trò |
|---|---|
| `learning_concepts` | Khái niệm chuẩn hóa theo workspace |
| `learner_mastery` | Mastery/confidence hiện tại theo user, workspace và concept |
| `learning_observations` | Evidence append-only từ quiz, flashcard hoặc quan sát khác |
| `learning_goals` | Mục tiêu, thời hạn và thời gian học khả dụng do user kiểm soát |
| `study_recommendations` | Quyết định có thể audit và trạng thái approval |

`LearnerProfileService` đọc đồng thời schema mới, quiz attempts và flashcard review. Các luồng practice mới ghi `LearningObservation` và `LearnerMastery` ngay khi đánh giá; dữ liệu legacy vẫn là fallback để P2 hoạt động trước khi backfill đầy đủ.

ID của quiz/observation được giữ trong `Evidence.provenance[].source_ids`; `LearningDecision.primary_action.evidence_ids` trỏ tới `Evidence.id` của chính Agent Run. Workflow giữ evidence của hành động chính nhưng không cho learner profile chiếm toàn bộ `top_k`: với mixed-source request, tối đa một learner signal phụ được ưu tiên trước khi dành các slot còn lại cho document evidence. Quy tắc này được áp dụng cả sau `retrieve_more`; Critic từ chối nếu quyết định tham chiếu evidence không thuộc run. Điều này cho phép truy ngược recommendation về nguồn assessment thật mà vẫn giữ tài liệu cần để kiểm chứng yêu cầu đối chiếu.

Mastery fallback từ quiz dùng Beta(1,1) smoothing để không tạo độ chắc chắn giả sau một lần làm bài. Ranking ưu tiên knowledge gap, uncertainty và lịch ôn đến hạn. Nhãn hoạt động tổng quát như tên quiz theo ngày và câu hỏi flashcard không được coi là chủ đề khi hồ sơ còn có khái niệm mang tên rõ ràng. Yêu cầu đề xuất học tiếp tạo hành động ôn khái niệm; chỉ yêu cầu rõ ràng về kế hoạch, lịch hoặc lộ trình mới tạo study plan cần phê duyệt. Ranker `learning-decision-ranker:v11` chỉ cá nhân hóa khi có tối thiểu hai quan sát có nguồn, confidence của cả profile tổng và concept liên quan đạt 0,4, provenance đánh giá hợp lệ và chủ đề liên quan mục tiêu hiện tại; matcher dùng cụm từ liên tiếp hoặc token kỹ thuật đủ đặc hiệu để các từ chức năng không kéo nhầm quiz khác chủ đề. Trường hợp còn yếu hoặc lệch chủ đề đi qua `learning-gap-diagnostic:v9`. Các version này được ghi trong run provenance.

## 5. Human-in-the-loop

Quyết định đọc dữ liệu hoặc đề xuất ngắn không tự động tạo side effect. Chỉ sau khi verification và citation gate đạt, hành động kế hoạch dài hạn mới tạo đồng thời:

- `AgentDecision(status=pending_approval)`;
- `StudyRecommendation(status=pending_approval)`;
- `HumanApproval(status=pending)`;
- SSE/outbox event `approval_required`.

Chỉ chủ sở hữu Agent Run có thể đọc run, step, event, decision, recommendation, approval và gọi endpoint approve/reject; workspace membership đơn thuần không đủ quyền. Resolution chỉ chấp nhận run đã `completed`, có row lock và idempotent khi gửi lại cùng lựa chọn. Khi approve một action được hỗ trợ, API stage đúng một Study Job trong cùng transaction bằng khóa `agent-approval:{approval_id}`, ghi `execution_job_id` và event `approval_resolved`, rồi durable dispatcher phát job sau commit. Reject không tạo job; replay cùng quyết định trả kết quả cũ và không nhân đôi side effect. Frontend tải lại approval và liên kết tác vụ sau reload.

## 6. Contract, persistence và API

Contract mới gồm `LearnerProfile`, `LearningSignal`, `LearnerConceptState`, `LearningActionCandidate` và `LearningDecision`. `WorkflowResult` có `learning_decision`; `VerificationResult` có `decision_status` và `decision_issues`.

Event schema hỗ trợ:

```text
run_started -> step_started -> evidence_found
-> verification -> replanned*
-> learning_decision -> approval_required (nếu cần) -> completed
hoặc verification -> failed/refused (không phát hành recommendation)
-> approval_resolved (sau tương tác người dùng)
```

API trace được mở rộng:

- `GET /api/v1/agent-runs/{run_id}`
- `GET /api/v1/agent-runs/{run_id}/steps`
- `GET /api/v1/agent-runs/{run_id}/events`
- `GET /api/v1/agent-runs/{run_id}/decisions`
- `GET /api/v1/agent-runs/{run_id}/recommendations`
- `GET /api/v1/agent-runs/{run_id}/approvals`
- `POST /api/v1/agent-runs/{run_id}/approvals/{approval_id}`

Tool call vẫn idempotent theo run, step, tool version và normalized input hash. Quiz attempt và flashcard review dùng idempotency key từ client có unique index ở database; lịch flashcard được phản chiếu vào `LearnerMastery.next_review_at`. Trace chỉ lưu action, input/output summary, evidence, decision, timing và error; không lưu chain-of-thought.

ChatPipeline chỉ terminalize run sau khi đã tạo assistant message. Message, Citation, learning decision/recommendation/approval, `AgentRun.response_message_id`, trạng thái terminal và đúng một event `completed` hoặc `failed` được commit trong cùng transaction. Outbox dispatcher đọc `pending` bằng `FOR UPDATE SKIP LOCKED`, nhưng mỗi run chỉ cho phép sequence chưa publish nhỏ nhất đi tiếp; publish vào Redis stream, retry có backoff và chuyển `dead_letter` khi hết lượt mà không cho event sau vượt event trước.

Streaming Send, buffered Send và Edit dùng chung một PostgreSQL session advisory lock theo conversation. Vì lock được giữ suốt thời gian pipeline có thể ghi, một normal Send không thể chen giữa snapshot và branch publication của Edit; writer đồng thời nhận `409` và có thể retry. Study command trong Edit không tự commit hoặc enqueue: `Job` được flush cùng branch transaction, rollback xóa cả Job, còn success commit branch trước rồi mới dispatch. Dispatch state nằm trong `Job.runtime_metadata_json` như durable outbox; application reconciler retry pending rows và Study worker giữ advisory lock theo run để delivery at-least-once không tạo generation song song.

Evidence router ưu tiên mục tiêu so sánh, đối chiếu, mâu thuẫn và cross-source trước từ khóa lexical như “trích dẫn chính xác”, nên các yêu cầu này dùng vector + full-text + graph. Visual/table/multimodal intent được chọn riêng trước đó; không suy mọi relational/neutral request đều có native discovery. Prompt trung tính hiện dùng vector + full-text. Markdown table header không còn bị tính là factual claim; các data row vẫn phải qua citation/claim gate bình thường.

P2 không suy diễn phạm vi nguồn từ truthiness của `document_ids`. Runtime lưu `evidence_scope` tường minh: `selected_documents` khi người dùng chọn ID, `all_documents` khi yêu cầu nhắc kho/tài liệu mà không chọn riêng, và `learner_only` chỉ cho yêu cầu thuần điểm số/tiến độ. Vì vậy `None` tiếp tục mang nghĩa toàn bộ kho, còn danh sách rỗng không bị dùng làm tín hiệu bỏ retrieval ngoài ý muốn.

Run P3 không thuộc edit/reprocess bị bỏ dở do process chết được background reconciler khóa bằng `SKIP LOCKED`, đóng attempt đang chạy, xóa lease và chuyển sang `resume_queued`. Mỗi Celery delivery phải CAS `resume_queued -> running` và nhận token lease ở cấp `AgentRun`; delivery trùng không được chạy workflow hoặc sửa step của owner hiện tại. Worker tiếp tục từ checkpoint `result_ready` hoặc replay phase trước đó trong cùng run. Evidence dùng UUID5 ổn định, Decision và event dùng operation idempotency key nên replay không nhân đôi side effect. P0-P2 và stale edit P3 fail terminal. Recovery có số lần tối đa và không tiếp tục giữa token của provider; client chủ động ngắt vẫn cancel có kiểm soát.

P3 plan không chỉ được validate. `DagScheduler` dùng các level đã validate để chỉ claim task có dependency hoàn tất; Evidence và Learner có thể chạy song song, còn Draft và Critic bị chặn đúng dependency. Nhánh Learner là enrichment tùy chọn khi document evidence đã hợp lệ: `TOOL_TIMEOUT` đóng step với error/degraded trace rồi giải phóng dependency để Draft/Critic tiếp tục, thay vì kéo toàn bộ run thành `failed`. Handler vẫn được dispatch tường minh theo `task_type`, giúp topology mở rộng nhưng không biến runtime thành bộ thực thi code tùy ý.

Với edit/reprocess, `AgenticResultFinalizer` chỉ flush assistant message, citations và terminal run trong transaction đang staging. API chỉ commit khi đã nhận kết quả thành công, đồng thời cập nhật USER mục tiêu, xóa nhánh cũ, công bố assistant mới và terminal outbox. Rollback hoặc process chết trước commit giữ nguyên nhánh cũ; stale edit run không được recovery worker công bố về sau.

Run provenance dùng `evidence-critic-p1:v6` cho P0/P1, `autonomous-learning-p2:v6` cho P2 và `supervisor-dag-p3:v14` cho P3. Draft `agentic-draft:v8` yêu cầu viết đầy đủ thuật ngữ trước khi viết tắt và không suy từ excerpt ra coverage toàn tài liệu; mỗi draft được tối đa 3200 token và không vượt ngân sách tổng còn lại. Critic không coi một câu chỉ nêu giới hạn là câu trả lời factual đã được xác minh. Draft cụt hoặc chỉ từ chối được sửa trong ngân sách và phải kiểm chứng lại; phần factual đã xác minh có thể được khôi phục khi revision chỉ còn giới hạn, trừ khi có mâu thuẫn hoặc lỗi policy.

## 7. Frontend

Chat mặc định gửi `agent_variant=p3`, nhưng Complexity Router vẫn giữ câu hỏi đơn giản ở Fast/RAG. Các event Agent, gồm `resume_queued` và `run_resumed`, được merge theo `event_id/sequence`.

`LearningDecisionCard` hiển thị:

- hành động được đề xuất;
- thời lượng và confidence;
- rationale tóm tắt và alternatives;
- nút đồng ý/bỏ qua khi cần approval.

`AgentTracePanel` hiển thị nhãn hành động cụ thể theo từng `step_key`, Learning Decision và approval required/resolved; không hiện run ID hay reasoning nội bộ. `LearningDecisionCard` tải lại approval đã lưu để approve/reject vẫn hoạt động khi SSE cũ không chứa approval ID. Khi Edit/regenerate nhận `ERROR`, `FAILED`, cancellation hoặc mất kết nối, Chat khôi phục snapshot nhánh cũ, xóa local placeholder/trace và chỉ hiện toast ngắn; response cũ và assistant lỗi không còn xuất hiện đồng thời.

## 8. File và thao tác đã thực hiện

### Backend

- Mở rộng typed contracts và workflow tại `services/agentic/`.
- Thêm learner tools tại `services/agentic/adapters/learner_tools.py`.
- Thêm `LearningDecisionAgent` tại `services/agents/learning_decision_agent.py`.
- Thêm learner profile, policy và deterministic ranker tại `services/learner/`.
- Nâng Coordinator/Critic lên contract P2.
- Mở rộng persistence, Agent Run API, Chat metadata/SSE và schema request P2.
- Thêm ORM models và chuỗi migration cho Agent/learner/recovery/native multimodal; head tại mốc báo cáo là `chunk_fts_index_v1`, gồm expression GIN index cho lexical retrieval. Source head 04/10 là `ingestion_product_guards_v1`.
- Thêm owner-only authorization, stale-run reconciliation, PII-safe memory extraction và cache scope theo user/workspace.
- Bảo toàn document scope trong retrieval fallback; reindex xuất bản version mới nguyên tử và không xóa Chunk ID đã được citation tham chiếu.

### Frontend

- Mở rộng API/event types P2.
- Thêm `LearningDecisionCard` và approval interaction.
- Mở rộng `AgentTracePanel` và i18n Anh/Việt.
- Giữ nguyên bố cục Chat hiện tại; không thêm trang hoặc UI trang trí ngoài phạm vi.

### Database và kiểm thử

- Đã chạy migration tại mốc 28/09; database và code khi đó cùng ở `chunk_fts_index_v1 (head)`. Expression GIN index dùng `simple` config để giữ từ tiếng Việt/domain và được tạo `CONCURRENTLY` cho triển khai trên bảng đang phục vụ traffic. Đây không phải xác minh migration 04/10.
- Frontend production build: đạt, 3.981 modules; ESLint đạt cho `AgentTracePanel`, `LearningDecisionCard` và API client.
- Kiểm tra lại ngày 2026-09-28: `tests/agentic` collect **104 test**, toàn bộ đều đạt trong full suite; gồm P3 learner-timeout degradation, implicit multimodal discovery, phân loại claim tiếng Việt, vá citation ngay trên prose/bảng Markdown, recovery lease và phục hồi partial answer.
- Complete backend collection đạt **541/541** trong **468,60 giây** bằng `docker compose run --rm --no-deps backend pytest -q`; bộ này gồm regression upload/index đa định dạng, native image/table, PostgreSQL FTS selection/scope, Edit/Study atomicity, P3 recovery và Chat mode. Hai integration test RAG dùng provider fixture deterministic tại external boundary nhưng giữ DB/Redis/retrieval/persistence thật, nên quality gate không phụ thuộc quota cá nhân. `pytest.ini` khóa `testpaths=tests` để không quét nhầm dữ liệu benchmark.
- Python compile, targeted Ruff, `git diff --check` và PlantUML 1.2025.4 syntax check: đạt.
- `alembic check` đạt, không còn drift ở chunk embedding/index, JSON/JSONB, nullable hay routing index.
- Cả **10/10** Archify JSON đã render lại thành HTML và qua `archify check`; PlantUML current-state đã đồng bộ FTS/implicit multimodal routing.

## 9. Trạng thái Definition of Done

| Hạng mục | Trạng thái |
|---|---|
| Bốn Agent chạy trong code | Đạt; Learning Decision chạy có điều kiện trong P2/P3 |
| P0/P1 compatibility | Đạt qua integration tests |
| Fast Chat/Standard RAG regression | Đạt trên các suite đã chạy |
| Claim verification + bounded re-plan | Đạt |
| Multimodal locator/provenance | Đạt theo contract và retrieval adapter hiện tại |
| Learner model + deterministic ranking | Đạt |
| Human approval persistence/API/UI | Đạt cho approve/reject đề xuất |
| Persistent trace và reload | Đạt |
| Atomic assistant/run finalization | Đạt; message, citation, run terminal và completed event cùng transaction |
| Outbox publish/retry/dead-letter | Đạt; publish Redis stream trong backend lifecycle |
| Stale process/run terminalization | Đạt; reconciler đóng run/step bỏ dở và ghi retryable event |
| Distributed worker/recovery từ checkpoint | Đạt có giới hạn cho non-edit P3; một CAS run lease owner, `result_ready` restore trực tiếp, phase sớm hơn replay bằng stable IDs/keys; không resume giữa token |
| Tạo Study Job sau approval | Đạt; transaction + idempotency key + durable dispatch |
| Benchmark B0-B3/P0-P3 | Runner có; chưa có benchmark test split được duyệt để kết luận |
| Expert agreement và live-provider soak/fault | Chưa hoàn tất |

## 10. Vận hành và rollback

Áp dụng migration:

```powershell
docker compose exec -T backend alembic upgrade head
```

Rollback riêng schema learner:

```powershell
docker compose exec -T backend alembic downgrade remove_document_tags_v1
```

Rollback sẽ xóa năm bảng learner/recommendation nên chỉ thực hiện sau khi backup. Không cần backfill để runtime đọc quiz cũ; khi đưa learner observation ingestion vào production nên chạy job chuyển lịch sử quiz thành observation để thống nhất nguồn dữ liệu và phục vụ thí nghiệm P2.

Sơ đồ triển khai đi kèm: [flow Agent đầy đủ](./uml/07_agent_full_flow.puml), [flow Chat đầy đủ](./uml/06_chat_full_flow.puml) và [mục lục UML](./uml/README.md). Flow Agent đã hợp nhất business flow, ranh giới Chat-Agent, recovery và ánh xạ source 1:1.

## 11. Bộ sơ đồ chuẩn sau P3

`docs/uml` được rút về 10 flow chi tiết theo miền. Agent chỉ còn
`07_agent_full_flow.puml`, bao gồm P0-P3, typed DAG, source map, Chat boundary,
recovery và atomic finalization. Chat, ingestion, retrieval, memory và Study nằm
ở các flow 04-09 tương ứng; không còn overview hoặc target diagram trùng lặp.
Danh sách đầy đủ và source owner nằm trong [mục lục UML](./uml/README.md).

Các ranh giới transaction trước đây đã được đóng trong implementation: Streaming Send, buffered Send và Edit dùng chung conversation-write advisory lock; Study command trong Edit chỉ stage Job rồi dispatch sau khi branch transaction commit. Durable pending-dispatch metadata và application reconciler xử lý trường hợp broker lỗi sau commit. `/search/index`, `/search/timeline`, `/search/details` và Analytics hiện đều gọi shared workspace-membership ACL trước cache/query; details còn join chunk về đúng workspace.

Các sơ đồ được kiểm tra lại bằng PlantUML sau khi đồng bộ source; kết quả render/test cụ thể được ghi ở mục kiểm thử của lượt cập nhật này.
