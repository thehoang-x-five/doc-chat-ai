# Ma trận Chat thống nhất

**Per-Agent completion15/11:** peer public response đã hoàn tất có footer và
toolbar ngay, dùng run+exchange nguồn công khai; không đợi final tổng hợp.
Edit staged vẫn đợi commit. [Receipt/source](agent-build-2026-11-13/PER_AGENT_COMPLETION_2026_11_15.md).
**Nguồn15/11 đã duyệt triển khai:** xem [EvidencePolicy/web](agent-build-2026-11-13/SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md)
và plan3.10. Chat RAG text/independent actor có gate chung, per-peer metadata
và web pack cần xác nhận rõ. Provider mặc định tắt; không tự gửi history/memory
ra search. Fixed P3 giữ contract riêng. Không dùng `% khớp` làm xác suất đúng, không suy đã có full web
Research hoặc mọi memory/Study/ảnh parity từ runtime chung.

**Cộng tác15/11:** thành viên nhóm nhận public branch context + public work
ledger và nhiệm vụ riêng; trưởng nhóm lấy từ coordinator đã lưu. Summary phải
có source lineage hợp lệ, không replay cho Edit. `agent_activity` là trạng thái
thực, không phải source mode hoặc private reasoning. Hook Memori cá nhân chỉ
áp dụng Chat thường; Agent/nhóm dùng explicit scoped tools/review. Response và
core actions dùng chung, chưa suy ra mọi tool parity. [Chi tiết15/11](agent-build-2026-11-13/TEAM_CONTEXT_2026_11_15.md).

**Lõi chung14/11:** `shared-turn:v1` phục vụ Chat standard/research, independent
Agent delivery và Trợ lý Sổ tay, không phải mode nguồn mới. Context/history/tool
grants và publication adapters vẫn tách theo user/workspace/conversation/actor
hoặc page. Notebook có history/CAS/idempotency riêng; không tự kích hoạt RAG,
private Memori, peer hoặc filesystem. [PUML tổng hợp](uml/06_chat_full_flow.puml)
và [phạm vi đã nối/kiểm](agent-build-2026-11-13/SHARED_TURN_RUNTIME_2026_11_14.md).

Contract hiện hành ngày **02/11/2026**. Chat chỉ còn một luồng **Học liệu + AI**.
Tên file được giữ để các liên kết cũ không hỏng. Bản trước thay đổi được lưu ở
[snapshot lịch sử](reports/history/CHAT_MODES_MATRIX_BEFORE_UNIFICATION_2026_11_02.md).

**Bổ sung hiện hành 12–13/11:** Agent trực tiếp/nhóm dùng independent actor v3,
không buộc bốn capability DAG. Public Chat history có ranh giới Send/Edit;
private actor history chỉ dùng nhánh đã công bố còn tồn tại. Personal Memori
được nối qua `personal_memori_search:v1` có grant rõ, mặc định tắt, chỉ direct
Chat và không Edit; nhóm dùng memory nhóm, không tự nhận memory cá nhân. Đây
không phải khôi phục ba mode cũ. Chi tiết contract tại [API](API_REFERENCE.md)
và [full flow](uml/06_chat_full_flow.puml). Ghi chú Studio/app song song cũ bên
dưới là lịch sử UI: `frontend/` đã bỏ, Learning hiện sở hữu Studio/kết quả.

## Phạm vi thay đổi

**Vòng đời13/11:** independent Agent có server Stop ack, root/child fence và
F5 metadata/cursor trace. Lỗi Stop giữ retry; client không tự chạy lại model khi
reload. Đây không phải một source mode mới hay durable wait/resume. Fixed DAG
vẫn dùng recovery riêng; interrupted dynamic actors không được replay thành DAG.

Audit THINKPAD14/11: Stop kiểm lại authenticated owner, membership và owned
non-deleted room sau root lock, giữ khóa tới ACK. Revoke/xóa/đổi chủ trước
khóa trả404, không thay run/outbox; không suy quyền từ cache FE hoặc auth cũ.

- Bỏ selector, trạng thái chọn mode và truyền cờ ở Chat chính, bubble và API client.
- Bỏ hai cờ `rag_only` / `llm_only` khỏi schema, API, pipeline và finalizer.
  Client gửi các field cũ, kể cả `false`, nhận HTTP 422; không âm thầm đổi policy.
- `ExecutionContext.chat_mode` chỉ nhận `hybrid`, mặc định `hybrid`; checkpoint
  chứa policy cũ không được tiếp tục chạy dưới policy mới. Recovery xử lý lỗi
  qua cơ chế lease/retry/fail hiện có, không tự chuyển đổi checkpoint.
- `mode=hybrid` vẫn được lưu trong metadata mới để nhận dạng provenance. Message
  lịch sử không bị xóa hoặc sửa lại policy/citation. Không cần migration schema DB.
- Cache policy mới: `policy:v12-unified-chat`; không dùng lại cache câu trả lời
  thuộc policy trước. Router deterministic dùng `complexity-router:v3`.

Đây là loại bỏ hai nhánh thực thi, không triển khai Research Agent, web consent,
web search, neutral multimodal discovery hoặc compiler wiki từ các đề xuất.

## Ma trận hành vi

Riêng app song song `fe/`, Studio giữ danh sách tác vụ/kết quả bên phải; bấm kết
quả hoàn tất mở tab ở vùng giữa cạnh Hội thoại. Đây là thay đổi bố cục client,
không thêm chat mode, không đổi nguồn/model/Job/outbox của các luồng bên dưới.
Khung Chat/Sổ tay đã dùng các cụm presentation port từ DeepTutor, bỏ header
tài khoản desktop và chuyển selector model/nhóm vào composer. Đây không phải
thay Auto Router hoặc thêm quyền gọi model; ngôn ngữ/theme/đăng xuất ở Cài đặt,
workspace/thông báo ở sidebar. Ghi chú vẫn dùng API study-note Markdown cũ.

| Tình huống | Hành vi hiện tại |
|---|---|
| Chào hỏi / xã giao có direct response | Trả trực tiếp sau safety; không buộc retrieval |
| Hội thoại theo ngữ cảnh | History, rolling summary và approved memory recall có giới hạn |
| Hỏi tài liệu | Tool hoặc Hybrid RAG theo intent; không mở rộng ngoài workspace/quyền truy cập |
| Chọn nhóm tài liệu rỗng trong UI | Chặn trước khi tạo hội thoại/gửi request |
| `document_ids=null` hoặc `[]` gửi trực tiếp | Giữ normalization của luồng Hybrid cũ: dùng nguồn được phép trong workspace; không hiểu là “cấm mọi tài liệu” |
| Danh sách `document_ids` có phần tử | Giữ ACL và whitelist; không bỏ filter để tìm nguồn khác |
| Không tìm đủ nguồn, không có constraint | Giữ Hybrid và giới hạn/attribution của prompt; không giả citation. P3 có gate claim–evidence và có thể trả phần có căn cứ hoặc từ chối |
| `source_constraint="source_only"` | Chỉ dùng bằng chứng tài liệu kho, giữ source whitelist; chạy P3 có Critic dù client chọn tuyến khác; không dùng kiến thức model/web/learner-only để lấp chỗ thiếu |
| Source-only không tìm đủ bằng chứng | Trả phần đã kiểm chứng nếu có; không có evidence trả thông báo chưa đủ căn cứ trong phạm vi truy xuất, không gọi model để tự trả lời, không có citation giả. Lỗi tool/provider vẫn là lỗi |
| Ảnh đính kèm | Vision; bổ sung ngữ cảnh tài liệu khi intent cần; request phức tạp có thể vào Agent |
| Muốn tạo ảnh nhưng chưa bật cờ | Gợi ý bật tạo ảnh; không tự gọi image generation |
| `image_generation_mode=true` | Giữ flow tạo ảnh/reference và model ảnh đã chọn |
| Tool metadata | Kiểm ACL, trả database provenance riêng; không giả nguồn Chunk |
| Tool context | Tái dùng chính evidence của tool, tránh retrieval/rerank lặp |
| Lệnh Study | Tối đa bốn artifact theo policy hiện có; giữ Job/outbox và partial outcomes |
| Model Auto / chọn thủ công | Giữ provider routing; bỏ chat mode không làm thay đổi strict manual model |

Nguồn đã chọn vẫn là ranh giới retrieval. Ràng buộc bằng chứng nêu trong câu hỏi
không được hiểu là cho phép bịa nội dung, suy đoán mastery hoặc tìm web. Cơ chế
typed source constraint đã được bổ sung hẹp ngày 09/11: Send/Edit/Stream nhận
`source_constraint: "source_only" | null`, mặc định `null`; không suy constraint từ
regex câu hỏi. Constraint được lưu trong request/checkpoint/cache identity,
không được đổi khi recovery/finalize. Source-only dùng retrieval đa kênh và Critic
bounded hiện có; không dùng lại cache câu trả lời thông thường. Trước công bố,
server kiểm lại document scope/membership/tài liệu active và document của Chunk.
Ảnh đính kèm/tạo ảnh không thuộc hợp đồng source-only hẹp này và nhận `422`.
Đây chưa phải toàn bộ BUILD-53 adaptive search hoặc BUILD-70..74 Deep Research.
Chi tiết và receipt của lượt xây nằm trong [thư mục bàn giao](agent-build-2026-11-09/POLICY_AND_DOC_REVIEW.md).

## Các chốt giữ nguyên

| Chốt | Contract |
|---|---|
| Auth / ACL / rate limit | Kiểm người gửi, membership và nguồn; rate counters chia sẻ |
| Conversation write lock | Send streaming, buffered Send và Edit dùng chung advisory lock; writer khác nhận 409 |
| Chống request trùng | Redis SET NX có TTL 900 giây trước khi tạo USER; release trong finally |
| Guardrails / PII | Chạy trước provider, tool và Agent; fail-closed theo cấu hình |
| Cache | Scope user/workspace, conversation, model, execution/variant, nguồn, query/image hash và policy version; không chứa raw query |
| Memory | Cá nhân theo authenticated user/workspace; fact phải duyệt, không lấy creator hội thoại làm người dùng |
| Retrieval | Giữ Hybrid search, fallback deadline chung, evidence-first pattern và requested top_k 1..20 |
| Multimodal | Text/graph/native theo intent/capability hiện có; không tuyên bố query trung tính đã tự khám phá mọi modality |
| Citation | Chỉ nguồn hợp lệ, real Chunk hoặc typed Agent provenance; prompt/SSE/persistence giữ cùng identity; UI không tự gắn nguồn bằng từ trùng |
| Output | Giữ sanitizer, quality warning, grounding/fact checks, bounded revision và policy/validation |
| Background | Không queue AI cho input bị safety chặn; user provider scope được đặt/reset |

## Thực thi Agent

`execution_mode` vẫn nhận `auto|fast|rag|multi_agent`. Đây là lựa chọn kiến trúc
thực thi, không phải ba chế độ nguồn đã bỏ. `auto` chọn deterministic theo mục
tiêu/độ phức tạp; không gọi mọi Agent cho mọi câu hỏi. P3 mặc định ở nhánh Agent;
P0–P2 giữ để regression/đối sánh. Greeting, Study và tạo ảnh giữ tuyến chuyên biệt.

Coordinator lập typed plan; Evidence thu thập nguồn; Learning Decision chỉ chạy
khi yêu cầu cần learner state; Critic kiểm claim ở P1–P3. DAG, budget, lease,
checkpoint, idempotency và terminal outbox không thay đổi. Thiếu profile không
được suy đoán điểm yếu; có thể đưa chẩn đoán hoặc giới hạn phần cá nhân hóa.
Baseline nghiên cứu “LLM-only” trong evaluation là phương pháp đối sánh độc lập,
không phải một chế độ Chat còn phục vụ.

## Send, Edit Và Lịch Sử

1. Mọi request mới dùng pipeline thống nhất; local UI snapshot cũ không kích hoạt mode cũ.
2. Giữ lịch sử server, ảnh, model thực gọi, tool metadata và citation của từng message.
3. Edit cắt history trước target và stage mọi assistant/Study side effect; không commit sớm ở cache, safety hoặc sanitizer.
4. Chỉ `SAVED + DONE` thành công, không `ERROR/FAILED/cancel`, mới thay nhánh và commit atomically.
5. Lỗi/disconnect/CAS conflict giữ nhánh cũ; Study chỉ dispatch sau commit.
6. Finalizer lưu assistant/citation, terminal AgentRun, decision/approval và outbox trong cùng transaction.
7. Recovery không được bật lại chế độ đã bỏ; checkpoint policy không tương thích phải fail có kiểm soát, không công bố kết quả dưới policy khác.

## Kiểm Chứng

Regression kiểm HTTP 422 cho cờ đã bỏ trên Stream/Send/Edit, OpenAPI,
source-selection/model/image/Agent validation, cache scoping/version và không còn
symbol điều khiển mode cũ trong `server/app` / `frontend/src`. Bộ Chat/Agent/Tool
kiểm các giao dịch và chốt hiện có với provider doubles. Kết quả thực chạy nằm
trong báo cáo thay đổi; không dùng số test thay nghiệm thu sản phẩm hay benchmark.
