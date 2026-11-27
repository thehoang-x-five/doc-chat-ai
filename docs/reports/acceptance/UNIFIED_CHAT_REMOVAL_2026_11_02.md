# Loại bỏ hai chế độ Chat riêng

Ngày thực hiện: **02/11/2026**. Phạm vi: bỏ “Chỉ học liệu” và “Chỉ AI”, giữ một
luồng Học liệu + AI. Đây không phải đợt triển khai toàn bộ kiến trúc nâng cấp hay
nghiệm thu lại mọi tiêu chí dự án.

## Thay Đổi Source

- Chat chính: bỏ combobox, mode state, restore/persist mode trong session và
  điều kiện ẩn bộ chọn nguồn. Snapshot cũ không kích hoạt nhánh đã bỏ.
- Bubble: bỏ mode trong store và request; vẫn kế thừa model và hội thoại.
- API client: Stream và Edit không gửi hai cờ cũ; buffered Send dùng schema mới.
- Request schema: Stream/Send/Edit từ chối field đã bỏ, kể cả giá trị false,
  bằng HTTP 422 thay vì âm thầm chạy theo policy khác. Giữ validation ảnh,
  Agent budget, source IDs và model.
- ChatPipeline: loại tham số, metadata cờ, nhánh no-docs riêng, direct LLM-only,
  image-block riêng và các điều kiện rẽ theo hai mode. Giữ nhánh Hybrid hiện có,
  tool metadata/context/Study, memory, vision, tạo ảnh opt-in và quality checks.
- ComplexityRouter v3 chỉ chọn kiến trúc thực thi; bỏ tham số chat mode/override.
- Agent: context chỉ nhận hybrid; bỏ filter document-only và điều kiện vô hiệu
  learner/attachment theo mode cũ. Không bỏ ACL, canonical evidence hoặc Critic.
- Finalizer/recovery không còn cờ RAG-only. Context policy cũ bị validation
  reject; không tự replay thành Hybrid hoặc publish kết quả dưới policy khác.
- Cache `policy:v12-unified-chat` tách khỏi answer cache trước thay đổi.
- Các caller/evaluation Chat được cập nhật. Baseline “LLM-only” trong benchmark
  quyết định học tập vẫn là phương pháp thực nghiệm riêng, không phải serving flow.

Không đổi bảng hoặc xóa message/citation cũ. Không xóa receipt và báo cáo kiểm
thử có ngày. Những selector/kết quả nghiệm thu lịch sử không tự được xem là kết
quả của contract mới; cần chạy và đối chiếu lại trước khi dùng.

## Chốt Giữ Nguyên

| Vùng | Giữ lại |
|---|---|
| Nguồn | Workspace/member ACL, document whitelist, canonical citation, model thủ công |
| Safety | Guardrail, PII, output sanitizer/warning và background-job scope |
| Chat | SSE, history, approved memory, early tool answers, image opt-in |
| Send/Edit | Khóa ghi chung, stage/flush-only, rollback, branch CAS, Study outbox |
| Agent | P0–P3, typed DAG, budget, lease, checkpoint, Critic và approval |
| Persistence | Atomic assistant/citation/terminal run/outbox; không xóa lịch sử |

`document_ids=[]` từ client API giữ cách hiểu Hybrid cũ: normalize thành None,
không là “không được dùng tài liệu”. UI chặn danh mục rỗng trước khi gửi. Request
có IDs cụ thể vẫn bị giới hạn vào nguồn hợp lệ đó. Ràng buộc nguồn bằng ngôn ngữ
tự nhiên không thay cho whitelist/ACL và không cho phép bịa bằng chứng.

## Kiểm Chứng

Artifact local: `server/evaluation/results/unified_chat_20261102/`. Các lượt có
label riêng giữ cả kết quả thất bại; không ghi đè receipt cũ.

| Lượt | Kết quả / phạm vi |
|---|---|
| `focused_v1` | 547 passed, 2 failed; hai test source-string đã cũ: display index sparse và dạng điều kiện corrective. Không phải hai lỗi provider/transaction. Đã sửa assertion theo code, giữ receipt ban đầu. |
| `full_v1` | 1917 passed, 2 skipped, 2 warnings trong 985,63 giây. Hash trước/sau khác ở ChatPipeline, Chat.tsx và hai file dịch; không xem đây là full-suite receipt của snapshot cuối ổn định. |
| `focused_v2` | Không chạy được pytest vì Docker Desktop đã tắt, thiếu named pipe engine. Exit 1 của hạ tầng, không phải test chức năng thất bại. Giữ log và receipt, khởi động lại Docker để kiểm tiếp. |
| `focused_v3` | 549/549 passed, 1 warning trong 203,12 giây; `source_unchanged=true`. Bao gồm contract mới, Chat, Agentic, Tool, safety, Send/Edit và `chat_flow_contract.py` ngoài quy tắc discovery mặc định. Đây là hồi quy trên snapshot cuối, không cộng với full suite thành số tiêu chí nghiệm thu. |
| Frontend TypeScript | `npx tsc -p tsconfig.app.json --noEmit` đạt. |
| Frontend lint/build | `npm run lint`, `npm run build` đạt; giữ warning/tool timing nếu có. |
| Frontend unit | 75/75 test Node đạt, gồm citation, URL, math security và model/provider presentation. |
| `browser_v3`, chạy lại `browser_v4` | Mỗi lượt 27/27 kiểm tra đạt: desktop/mobile, Việt/Anh, bỏ qua session mode cũ, UI Send, API-client Edit và gửi bubble; request không có cờ cũ, giữ model/source/image opt-in. Synthetic auth/API/SSE; không gọi model thật hoặc ghi production DB. Không cộng hai lượt thành 54 ca độc lập. |
| Sơ đồ | Render 71 diagram thành công, 10 PNG preview canonical tái sinh; schema vẫn 57 bảng/105 FK. Đây là render/ORM, không phải chứng minh migration DB hoặc mọi flow. |
| Tài liệu API/UC | Capture OpenAPI server mới: 238 thao tác/203 URL/202 schema; sinh Word/Markdown và 54 UC. 16 test generator đạt. |
| Test sơ đồ | 18 test về schema/cardinality/coverage/font/tiling đạt. |
| Ruff | F checks trên phạm vi serving thay đổi và test contract mới đạt; không tuyên bố Ruff toàn repo sạch. |

`browser_v1` có 23 kiểm tra nhưng kiểm mở bubble chưa đủ chặt nên không dùng làm
minh chứng gửi bubble. `browser_v2` dừng vì harness import một Vite store instance
khác URL đang được app sử dụng. `browser_v3` dùng đúng URL module đã nạp và kiểm
textarea + request thật từ bubble; không sửa runtime để khớp harness.

Hai skip trong full suite: adapter nghiên cứu thiếu dependency tùy chọn
`word2number`, và podcast export thật yêu cầu opt-in provider/DB riêng. Không có
skip do thiếu FFmpeg trong lượt Docker này. Warning còn lại là deprecation của
FAISS/NumPy và Starlette TestClient/httpx; không nâng dependency trong đợt gỡ mode.

TypeScript, lint, build, 75 test Node, 18 test sơ đồ và 16 test API/UC đã được
chạy lại sau khi chốt source. `--check` của hai bộ xuất tài liệu không có lỗi;
OpenAPI đang phục vụ cũng xác nhận hai schema không còn field cũ và cấm field
ngoài schema. Backend/worker Agentic healthy sau khi Docker hoạt động lại.

Test backend chạy trong container tạm trên database nghiệm thu và Redis14,
không cài pytest vào service phục vụ. Provider doubles kiểm contract/transaction,
không chứng minh quota hoặc chất lượng trả lời của tài khoản thật. Backend và
worker Agentic được restart sau khi kiểm các worker không có active task; không
rebuild image, đổi `.env` hoặc xóa dữ liệu người dùng.

## Tài Liệu

Cập nhật [ma trận Chat](../../cleanup/ARCHIVE.md#archived-377ce8226efd1bc9), API Reference, kiến trúc hệ
thống/Agent, Memori, ERD metadata, Auto Router, manual plan và protocol nghiên
cứu. Các flow 05/06/07/08 và hình trình bày liên quan được cập nhật; HTML gallery,
SVG/PDF/PNG/Word và đặc tả API/UC được tái sinh. Bản ma trận ba mode trước thay
đổi được giữ riêng trong history để không mất nội dung đã công bố.

Nguồn sinh inventory và bảng policy trong kiến trúc nâng cấp cũng chuyển sang
Chat thống nhất, tránh tái sinh mô tả ba mode. Audit local links/contract không
còn lỗi mới; gate bảo toàn tài liệu vẫn báo thiếu bản gốc
`docs/research/52300082_52300065_52300038.pdf` từ trước. Không tạo PDF giả hoặc
xóa tham chiếu lịch sử để làm gate xanh.

## Rà Soát Bổ Sung Tài Liệu

Lượt rà tiếp theo phát hiện bản thảo giữa kỳ và bốn hình riêng còn mô tả ba mode,
kịch bản demo còn yêu cầu chọn chế độ đã bỏ; README UML vẫn gọi cache v11 và
storyboard v11 là hiện hành. Vì vậy không thể gọi lượt cập nhật đầu là đã đồng bộ
mọi bản tài liệu. Đã sửa các nguồn này, cập nhật phiên bản đúng source và xuất
bản giữa kỳ V6 riêng, không ghi đè V5. Xem [bản hiện hành](../../cleanup/ARCHIVE.md#archived-112ace9557fa6bbd).

Kế hoạch kiểm chứng chuyển sang 1.3, giữ 644 mã nhưng cập nhật tiêu chí liên quan
Chat, cache, tool và memory. `CHAT-08` và `MEM-16` trở về ô trống vì nội dung đổi;
không suy ra PASS đầy đủ từ test contract. Tổng 210 PASS của campaign cũ chỉ là
snapshot trước thay đổi. Bản plan 1.2 và nội dung giữa kỳ cũ được giữ cạnh bản mới
để các liên kết tương đối còn đúng. Các số benchmark và baseline LLM-only độc lập
không bị xóa hoặc đổi kết quả.

Kết quả bổ sung: V6 đã cập nhật trường Word và xuất PDF 305 trang, 199 bảng,
70 hình nội dung cùng sáu hình phần đầu. 29/29 test báo cáo đạt; bộ chung gồm
report, plan, document maintenance, diagram và API/UC đạt 84/84. Receipt
`docs_followup_v2` trong thư mục artifact ghi hash đầu vào không đổi, không có
symbol điều khiển mode cũ ở `server/app`, `frontend/src`, `fe/src`. Đã xem trang
PDF 134, 151 và 238; manifest khớp Word/PDF/bản thảo. Audit 1.555 local links
chỉ báo PDF mẫu gốc thiếu nêu trên, không có contract error hay evidence thiếu.
Wrapper v1 lỗi xuất Unicode ra terminal sau khi lưu kết quả; v2 sửa phần in và
chạy lại, không ghi đè receipt v1 hoặc biến lỗi harness thành lỗi sản phẩm.

## Chưa Thuộc Phạm Vi

Không thêm web search/consent, Research Agent, corrective retrieval mới, wiki
compiler, discovery đa phương thức trung tính hoặc workspace UI tích hợp. Những
đề xuất này cần gói triển khai/kiểm thử riêng. Không diễn giải việc bỏ hai mode
thành hệ thống đã hoàn thiện 100% hoặc mọi điều kiện nghiệm thu đã đạt.
