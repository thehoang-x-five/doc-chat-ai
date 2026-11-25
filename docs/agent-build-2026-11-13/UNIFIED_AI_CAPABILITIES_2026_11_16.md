# Năng Lực AI Chung: Mục Tiêu Và Readiness

**Tiếp20/11:** [chuẩn trả lời/trần quyền/RAG Sổ tay](UNIFIED_QUALITY_2026_11_20.md)
đã có source và test riêng; bảng mục tiêu bên dưới vẫn không phải trạng thái
nghiệm thu. Readiness Notebook retrieval/citation chuyển bounded; còn page
ContextService/memory lifecycle/media/Study/research adapters và quality benchmark.

16/11/2026, Asia/Bangkok. Hợp nhất đề xuất mới của người dùng vào plan chính
revision3.13. Tài liệu này mô tả kiến trúc/contract và source map, không phải
plan song song hoặc chứng nhận đã hoàn thành toàn bộ năng lực.

## Ma Trận Mục Tiêu

Đầy đủ = cần hỗ trợ ở mức sản phẩm; theo quyền = vẫn cần adapter thật, quyền
hiện hành và cấu hình phù hợp; tùy chọn = người dùng bật/yêu cầu rõ ràng.
Mọi cột còn phụ thuộc model, nguồn được phép và budget. Không đọc bảng này
thành quyền mặc định hoặc trạng thái đã triển khai.

| Năng lực | Chat | Agent riêng | Nhóm Agent | Trợ lý Sổ tay |
|---|---|---|---|---|
| Chất lượng text/model routing/safety | Đầy đủ | Đầy đủ | Đầy đủ | Đầy đủ |
| RAG/hiểu học liệu | Đầy đủ | Đầy đủ | Đầy đủ | Đầy đủ theo trang/nguồn đã chọn |
| Ngữ cảnh/history recall/summary | Đầy đủ | Đầy đủ, room + Agent đúng scope | Đầy đủ, public room + group scope | Đầy đủ, page scope |
| Memory dài hạn | Cá nhân theo policy | Riêng Agent theo policy | Chung nhóm, không cộng memory riêng | Theo policy trang; không tự nhận personal Memori |
| Multimodal/Vision | Đầy đủ | Đầy đủ | Đầy đủ | Đầy đủ |
| Web | Theo quyền/consent | Theo quyền/consent | Theo quyền/consent | Theo quyền/consent |
| Deep Research | Đầy đủ | Đầy đủ | Đầy đủ | Tùy chọn |
| Tool calling | Đầy đủ | Đầy đủ | Đầy đủ | Giới hạn theo công việc trang |
| Skill tùy chỉnh | Không cấu hình riêng | Đầy đủ | Đầy đủ | Tùy chọn |
| Gọi Agent khác | Không mặc định | Theo quyền | Đầy đủ theo quyền | Không mặc định |
| Tạo ảnh | Đầy đủ | Theo quyền | Theo quyền | Tùy chọn |
| Tạo file/tài liệu | Đầy đủ | Đầy đủ | Đầy đủ | Tùy chọn |
| Study/Quiz/Flashcard | Đầy đủ | Đầy đủ | Đầy đủ | Đầy đủ |
| Citation/kiểm chứng | Đầy đủ | Đầy đủ | Đầy đủ mỗi delivery | Đầy đủ theo loại nguồn |
| Tự chủ nhiều bước | Tùy chọn | Đầy đủ theo budget | Đầy đủ theo budget | Không mặc định |

Chat là chuẩn tham chiếu, không phải mọi yêu cầu phải chạy pipeline nặng nhất.
Agent là specialization với identity/instructions/skills/memory/tools riêng,
không phải bọc lại Chat rồi mặc nhiên tốt hơn. Nhóm dùng coordinator và public
work theo nhu cầu; câu đơn giản không bắt buộc gọi mọi thành viên. Sổ tay tối ưu
cho trang, không tự sửa trang, tìm Internet hoặc khởi động nhóm.

## Kiến Trúc

```text
Chat | Direct Agent | Agent Group | Notebook Assistant
                     |
Capability adapters: text / context / RAG / vision / research /
                      tools / Study / files / verification
                     |
Policy + scoped context + budgets + publication checks
                     |
TurnRuntime / PostgreSQL / pgvector / Redis / storage / queues
```

Đây là sơ đồ trách nhiệm, không phải thứ tự chạy tuyến tính. Policy kiểm trước
read/call/write và trước publication. Các capability dùng core service chung,
không gọi lồng ChatPipeline. Publication adapters vẫn sở hữu transaction,
idempotency, Edit/branch CAS, cancellation và provenance theo domain.

Quyền hiệu lực phải là giao của account/workspace/task policy, ACL dữ liệu,
Agent grants, tool registry, scope và consent/approval khi cần. Không lấy hợp
quyền của cả nhóm để cấp cho một Agent; không coi skill text, memory, Page,
client capability hoặc lời model là nguồn cấp quyền. Unknown/unsupported deny.

Kế thừa AgentCapabilityRegistry/ToolRegistry/AgentConfig, dispatch fencing,
ContextService và TurnRuntime hiện có. Readiness catalog không thay thế chúng.
Chưa có control plane policy user/workspace/task thống nhất cho toàn bộ tools;
đó là CAP26-03 trong plan, không được suy đã có từ một endpoint mới.

## Lát Cắt Đã Làm

- `conversation/surface_capabilities.py`: immutable profile cho bốn surface.
  Các trạng thái connected/bounded/separate_workflow/not_connected mô tả độ
  nối adapter, không phải xác suất đúng, live provider health hoặc quyền hiệu lực.
- Authenticated `GET /chat/capabilities`, `Cache-Control: no-store`; chỉ đọc
  readiness toàn nền tảng. Không có private config/history/token, không đọc
  dữ liệu workspace/page hoặc gọi provider/tool; xác thực dùng đường hiện có.
  Không có API cấp quyền tại endpoint này.
  `authorization_evaluated=false` nói rõ chưa kiểm quyền hành động/nguồn/model.
- Common media readiness dùng trong existing direct/group rejection của
  ChatPipeline. Không bỏ schema validation, grants hoặc publication fences.
- FE chỉ tải readiness khi mở menu `+`, cache key theo principal/workspace/room.
  Loading/error/unresolved scope không bật ảnh. Agent/nhóm chưa nối adapter
  nên không chọn ảnh/tạo ảnh rồi gửi mới lỗi. Giữ13px/11px và vùng bấm.
  Nếu mode tạo ảnh cũ còn bật, vẫn cho tắt; nếu còn attachment vẫn cho gỡ.
- Send chặn media ở cả Agent và nhóm trước request; không âm thầm chuyển sang
  Chat để lách hạn chế. Readiness không thay nguồn/model hoặc tăng quyền.

Đây chỉ là CAP26-01/02 foundation. Không triển khai thêm Vision cho actors,
Notebook RAG, graph memory, full Deep Research, export DOCX/PDF hoặc Study tool
calling trong actor loop. Cần nối adapter/kiểm quyền và test riêng trước bật.

## Tiêu Chí P0

So sánh cùng model, cùng nguồn được phép, cùng giới hạn và snapshot dữ liệu;
lưu model thực dùng thay vì chỉ Auto label. Dùng cặp task cho text, câu tiếp
nối, nguồn đủ/thiếu/mâu thuẫn/sai mã, numeric claims, file + speech và context
100–200 lượt. Ghi chất lượng, coverage, citation đúng claim, token, P50/P95
latency/cost. Review mù theo rubric, lưu failure và raw receipt được phép.

Không lấy số unit test hoặc prompt chứa đúng chuỗi làm bằng chứng chất lượng
model. ACL/private-memory leak/citation giả là lỗi chặn nghiệm thu; benchmark
đầy đủ phải có model thật và tiêu chí pass chốt trước khi chạy. Chưa chạy
paired live benchmark trong lát cắt readiness này.

Citation Sổ tay cần phân biệt nội dung trang do user cung cấp, source Chunk và
web evidence; không gắn một Chunk citation giả vào page text. Memory/pin/skill
không tự thành chứng cứ. “Fact-check” luôn có giới hạn nguồn, không hứa đúng
mọi kiến thức hoặc dữ kiện thời sự bằng model nội tại.

## Căn Cứ

Đã đối chiếu nguồn chính thống16/11: [Anthropic](https://www.anthropic.com/research/building-effective-agents)
khuyến nghị bắt đầu từ thiết kế đơn giản, tăng độ phức tạp khi đánh giá cho
thấy cần; [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)
nhấn mạnh least privilege, isolation và kiểm quyền độc lập với lời Agent.
Việc ánh xạ các nguyên tắc này sang TheDocAI ở trên là quyết định thiết kế
của dự án, không phải chứng nhận tuân thủ hoặc bảo đảm chất lượng.

## Kiểm Chứng

BE212 đạt trên source cuối, gồm8 readiness/HTTP cases và regression Chat,
Agent/nhóm, Sổ tay, memory/context và source constraint; PostgreSQL/Redis kiểm
thử riêng, provider doubles. FE166 unit/typecheck/lint/build đạt. Không nâng
dependency theo npm notice; build có existing chunk-size/legacy-builder warning.

Serving76/76 đạt ở1440/390/320, gồm readiness media9 ca, lazy discovery,
pending/network failure/reopen recovery và tắt mode ảnh cũ trong nhóm. Chỉ
abort một GET làm fault injection; các response còn lại và hội thoại QA đã lưu
là thật. Không gửi lượt AI mới, không kiểm Google consent hoặc paired model
quality. Archive khôi phục và session QA revoke. Lần browser đầu fail do đọc
header trước group config; ảnh cho thấy header đúng sau đó. Đã thêm wait
group context và atomic assertion, giữ receipt fail rồi rerun, không đổi gate.
Smoke15/15 đạt, gồm endpoint readiness anonymous401 thực tế.

Package `20261116-unified-capabilities-v1` đã lên5173; source SHA-256
`5d40066ac65d0a900fb3664cb6803ca54f9abe52c6e59d8d6c2e8faea55fdf15`,
bundle SHA-256 `ce2750a312cc8931015a0cdd71f20565b8aa0fcc80d995b32fb28b9ae621071e`.
Backend/6 worker nạp sau guard0 active/reserved/scheduled, guard sau deploy
vẫn0. Không đổi auth/port/.env/storage/grants, không tự bật web hoặc gọi model.
PUML06/SVG/PNG đồng bộ và syntax offline đạt. Các ô CAP26-T01..06 trong phụ
lục644 vẫn để trống cho chiến dịch nghiệm thu lại.

[Evidence portable](../research/reference-repo-reviews/evidence/2026-11-16/unified-capabilities/README.md)
có package/JUnit/browser/smoke/idle receipts, ảnh và manifest hash. Ma trận thực
ở [chat_modes_matrix.md](../chat_modes_matrix.md) không thay bằng bảng mục tiêu.
CAP26-01/02 đã xong trong phạm vi readiness; CAP26-03..08 vẫn mở tại
[plan chính](../IMPLEMENTATION_PLAN.md), không nhận full P0/P1/P2/P3 parity.
