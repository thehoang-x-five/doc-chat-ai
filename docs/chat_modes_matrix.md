# Ma trận Chat thống nhất

**UI file22/11:** [kho tệp chung](agent-build-2026-11-13/FILE_LIBRARY_UI_2026_11_22.md).
Chat/Agent/nhóm dùng icon thư mục và filter ảnh/7 định dạng; Sổ tay theo trang,
bong bóng cùng component. Không liệt kê/tải/xuất file của lượt lỗi như thành công.
Hồ sơ nhóm bỏ file section riêng; tạo Agent/nhóm liền trang thay wizard cũ.

**Kiểm Chat22/11:** [live tạo Word](agent-build-2026-11-13/CHAT_FILE_LIVE_2026_11_22.md).
Partial review giữ khung bảng quanh hàng đã xác minh; Chat có một retry soạn
file cùng model/nguồn và review độc lập. Không tự tạo tệp từ lỗi generation/
kiểm chứng. Luồng model thật còn quota; không suy ngang chất lượng từ renderer.

**UI22/11:** [Panel và gợi nhớ](agent-build-2026-11-13/AGENT_PANEL_RECALL_2026_11_22.md).
Panel Agent dùng chung drawer với Chat, đẩy cả header ở desktop; cấu hình có
sẵn hiển thị liền trang, không bốn tab phụ/subtitle hoặc prompt chọn Agent lúc
tải. Bộ nhớ Agent/nhóm có preview theo câu hỏi gần nhất, cùng selector/budget
runtime nhưng không tự cấp quyền; preview liên quan khác receipt đã đưa vào
ngữ cảnh. Không hiện private text trong public group events, không gọi web/LLM.

## Đối Chiếu Năng Lực 21/11

**UI Agent21/11:** [Hồ sơ một panel và Stop](agent-build-2026-11-13/AGENT_PROFILE_UI_2026_11_21.md).
Một nút hồ sơ trong header Agent mở cấu hình/bộ nhớ/lịch sử bên phải. Agent
đã có chat mở lại phòng riêng gần nhất, chưa có thì nút bắt đầu ở giữa.
Memory vẫn auto-recall theo grant đọc/tìm, approved/còn hạn và scope; danh
sách quản lý không có nghĩa mọi mục đã được model dùng. Không chuyển personal
Memori vào Agent/nhóm. Stop trước root dùng local abort; root đã biết cần ACK.

**Mới nhất:** [memory lifecycle, cộng tác và Sổ tay summary/Vision](agent-build-2026-11-13/AGENT_NOTEBOOK_COMPLETION_2026_11_21.md).
Các cập nhật21/11 thay trạng thái thiếu chức năng cũ, không thay kết quả live
provider/quota hoặc chứng nhận parity bằng số unit tests.

**Vision21/11:** Agent riêng/nhóm đã có adapter phân tích ảnh request theo grant
`analyze_attached_image:v1`, dùng đúng model của actor, budget chung và kiểm
chứng trước publication. Đây không phải tạo ảnh, không tự bật quyền cho Agent
đã lưu và không chứng nhận chất lượng ngang Chat. [Chi tiết/receipt](agent-build-2026-11-13/AGENT_VISION_2026_11_21.md).

**Bổ sung21/11:** AssistantAgent được cấp thêm tool nguồn/tệp: liệt kê nguồn,
đọc canonical chunks đúng phiên bản, liệt kê/đọc/tìm public draft trong room.
Agent cũ không tự có grant mới; file vẫn Markdown draft, không citation hoặc
Office export. [Đối chiếu và kiểm thử](agent-build-2026-11-13/AGENT_TOOLS_2026_11_21.md).

`shared-turn:v1` dùng chung lõi thực thi model, **không đồng nghĩa mọi bề mặt
có cùng tool hoặc bộ nhớ**. Menu giống nhau không chứng nhận backend hỗ trợ.
Ma trận mục tiêu mới của user ở [capability architecture](agent-build-2026-11-13/UNIFIED_AI_CAPABILITIES_2026_11_16.md)
và CAP26-01..08 trong plan3.13, không thay bảng trạng thái source bên dưới.
`GET /chat/capabilities` chỉ đọc adapter readiness, không cấp quyền/model/tool.

| Chức năng | Chat thường | Agent riêng / nhóm | Trợ lý Sổ tay |
|---|---|---|---|
| Hỏi đáp bằng text model | Có | Có, model/grant riêng từng Agent | Có, theo trang và phần đang chọn |
| Truy xuất học liệu, citation | RAG/tool theo nguồn được phép | Tool có grant, citation riêng mỗi delivery | Có RAG text theo nguồn chọn tường minh, claim review chung và citation lưu/tải lại; không tự đọc toàn workspace |
| Ngữ cảnh dài và memory | History/summary/episode, personal Memori/graph | History/verified summary/episode; approved recall có persistent local vector + entity links, restore/merge/undo/expiry/source lineage. Pending USER signal phải duyệt, không trộn private vào nhóm | Recent/episodes và rolling extractive summaries theo trang, revalidate source/reset; không personal Memori hoặc cross-page recall |
| Tạo tác vụ học tập | Có | UI chung và actor create_study_artifact:v1 theo grant/lệnh USER;16 loại, tối đa4 request, Job chỉ dispatch sau publication/Edit CAS | Có16 thẻ tác vụ từ trang, qua Study executor riêng |
| Mục Học liệu trong menu Chat | Mở kho học liệu | Cũng mở kho học liệu, không phải upload file riêng vào Agent | Không có cùng menu; tác vụ Study có nguồn riêng |
| Phân tích ảnh đính kèm | Có theo model phù hợp | Đã nối actor Vision theo grant/model, Evidence ảnh và Critic, cùng32k input; không kế thừa grant peer hoặc chuyển sang Chat | Đã nối explicit raster upload, Vision/Evidence/Critic/history/reset theo trang,32k input; không replay raw pixels lượt sau |
| Tạo ảnh | Có theo model/cờ phù hợp | Đã nối generate_image:v1 theo cờ/grant người nhận; durable nonce, không forward private context hoặc tự retry uncertain result; chưa live acceptance/cost parity | Chưa nối adapter |
| File và cộng tác | Tạo/xuất MD/TXT/CSV/DOCX/XLSX/PDF/PPTX từ phản hồi an toàn; Study giữ luồng riêng | Cùng7 định dạng qua grant create_document_file:v1; public draft list/read/search theo room; không đọc draft failed/future branch. User có thể xuất lời đáp đã lưu | Cùng renderer7 định dạng từ lời đáp theo trang; chèn vào trang vẫn cần user chọn, không tự sửa trang |

Cập nhật22/11 về file thay mô tả Markdown-only lịch sử phía trên: xem
[source/giới hạn/receipt](agent-build-2026-11-13/DOCUMENT_FILES_2026_11_22.md).
Native export không phải exec Python hoặc quyền đọc mọi nguồn; JSON, trình
biên tập Office đầy đủ, ảnh từ URL và layout slide tùy ý chưa thuộc adapter.

Không kết luận Sổ tay hoặc Agent đã ngang toàn bộ Chat.20/11 page assistant
đã nối EvidencePolicy cho nguồn chọn và yêu cầu dữ kiện riêng/thời sự; phần
trang do user cung cấp vẫn không được coi là độc lập xác minh. Giữ cách
ly user/workspace/room/page; không nối ngầm dữ liệu cá nhân để tăng năng lực.
Recall Sổ tay giữ nguyên cặp hỏi/đáp trong budget10000/6000 byte gần/cũ, bỏ
marker nguồn cũ; các source dependency được kiểm lại, không thành citation mới.
Nhóm chia lượt giữ USER goal gốc có receipt, không tự resume hoặc nâng32k.
[Source và kiểm thử20/11](agent-build-2026-11-13/UNIFIED_QUALITY_2026_11_20.md).

Menu dấu `+` trong Chat/Agent/nhóm đã giảm tiêu đề13px, mô tả11px. Đây chỉ là
thay đổi typography, không bật thêm capability hoặc thay đổi các grant.
[Triển khai bộ nhớ và kiểm chứng](agent-build-2026-11-13/SCOPED_CONTEXT_2026_11_16.md).

**Điều chỉnh16/11 — contract hiện hành:** chỉ một Chat mặc định, không hiện
tên mode trên trang chính hoặc bong bóng nhỏ. Có nguồn thì ưu tiên/cite đúng;
thiếu nguồn vẫn giúp bằng kiến thức chung, phương pháp hoặc ví dụ giả định,
không đoán dữ kiện riêng/thời sự. Không nhãn AI/câu dẫn bắt buộc; model tự
diễn đạt, provenance ở metadata. Assistance sau gate có review và budget;
source-only API nội bộ không bị lách. Web tạm khỏi UI chính, API giữ tùy chọn.
Peer có nguồn/citation riêng; file và lời nói cùng delivery gom một response.
Cache v20/Critic v12: aggregate refusal không xóa claim riêng đã verified khi
không có contract/conflict/outage veto; quote có thật nhưng không liên quan
không đủ chứng minh nguồn vắng chủ đề. Guard hữu hạn chỉ nhận literal negative
assertion; không hứa đủ mọi paraphrase/dịch hoặc kiểm chứng đầy đủ toàn nguồn.
Assistance v2 gọi tên trường chưa xác nhận, không kể corpus/câu dẫn cố định;
context sao chép không seed marker mới. Câu tính toán có ngoặc không bị cắt
comma thành mảnh mất citation. Xem report để phân biệt source/test/rollout.
Mã hóa đơn/hợp đồng/tài liệu tường minh được kiểm theo cited title/excerpt;
ID gốc ưu tiên ID trong task. Fact đúng về một mã khác không thành đáp án.
Guard VI/EN hữu hạn không thay thế semantic entity resolution cho mọi tên.
Xem [source, kiểm thử và serving16/11](agent-build-2026-11-13/NATURAL_SOURCE_RESPONSES_2026_11_16.md).
Các mục15/11 và snapshot02/11 dưới đây ghi bối cảnh lịch sử khi khác điều chỉnh này.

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

Snapshot ngày **02/11/2026**: Chat thống nhất nguồn tài liệu và kiến thức model.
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
| Không tìm đủ nguồn, không có constraint | Model giúp bằng khái niệm/phương pháp/ví dụ và tự diễn đạt giới hạn; assistance được review, không citation giả hoặc đoán dữ kiện riêng. Fixed P3 giữ gate riêng; không suy mọi adapter đã parity |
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
