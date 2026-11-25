# Panel Agent Và Gợi Nhớ Theo Hội Thoại

Ngày22/11/2026, Asia/Bangkok. Tiếp bản UI21/11; đường dẫn receipt dùng UTC
nên một số tên file vẫn ghi21/11. Phạm vi là UI và owner-only recall preview,
không phải nghiệm thu chất lượng AI hoặc toàn bộ checklist644.

## Đã Làm

- Chat và AgentDetail dùng chung `ChatSidePanel`. Desktop đẩy cả header và
  nội dung; mobile một panel không lớp phủ tối, có chuyển động mở nhẹ và
  tôn trọng reduced-motion. Ba icon Cấu hình/Bộ nhớ/Lịch sử giữ trên header.
- Bỏ subtitle "Hồ sơ Agent" và bốn tab cấu hình phụ. Agent đã có là một form
  liền trang, chia mục bằng đường phân cách; menu tool/skill/source giữ nguyên
  payload. Tạo mới vẫn dùng wizard. Textarea gọn hơn, numeric inputs hai cột.
- Chậm fetch Agent hoặc catalog đều chờ spinner nhỏ; không hiện prompt chọn
  Agent/template hoặc các Select trống lúc tải. Giữ draft khi đổi view/resize,
  xác nhận trước khi bỏ cấu hình và giữ sửa Stop của bản21/11.
- Memory Agent/nhóm có "Gợi nhớ theo hội thoại", câu hỏi gần nhất và ghi nhớ
  liên quan. Toggle chỉ điều khiển hiển thị; không bật quyền hay đổi runtime.
  Scope theo owner/workspace/Agent hoặc room; không dùng personal Memori.
- Thêm POST owner-only `/agents/memory/{agent|group}/{id}/recall`, query trong
  body tối đa1000 ký tự. Dùng cùng selector runtime: tối đa8 mục/4000 byte,
  approved/còn hạn/không superseded/lineage hợp lệ. Recheck revision/hash và
  scope, no-store; rollback index tạm. Không gọi LLM/web/remote embedding,
  không sửa memory/config, không migration hoặc grant mới.
- Tách preview liên quan khỏi `context_usage` đã nạp. Receipt chỉ thống kê
  ID/revision; không coi nội dung hiện tại là nội dung đã dùng ở revision cũ.
  API lỗi ẩn preview cũ; mất quyền kho memory cũng ẩn preview. CRUD làm mới
  gợi nhớ; response muộn/đổi view không chuyển dữ liệu sang scope khác.

## Kiểm Chứng

| Phạm vi | Kết quả |
|---|---|
| API recall + scoped context + lifecycle |32/32, PostgreSQL thật, local-index doubles/off; không model |
| Reviewed memory + actor context + proposals |31/31 hồi quy |
| FE unit |170/170 |
| Browser Agent/profile/recall/Stop |40/40 API/SSE doubles;1440/390/320 |
| Browser memory Agent/nhóm |34/34 doubles, gồm CAS/restore/merge/undo/revoke |
| Panel Chat mặc định |42/42 doubles; trước hai guard cuối chỉ thuộc Agent |
| Serving5173 trong huhuhu |27/27, endpoint recall thật, không response doubles/model POST |
| Deployment smoke cuối |15/15 sau healthy |

TypeScript/lint/build và UML check/render đạt; build vẫn cảnh báo chunk lớn
hiện có. Không chạy lại baseline parity cũ đang lỗi AIConfig ngoài scope.
Không cộng các suite thành điểm chất lượng AI.

Giữ raw fail: browser đầu chờ spinner nhưng delay fixture đặt sau nhánh GET
đã trả kết quả; sửa harness, không đổi rubric. Smoke đầu14/15 do container
chưa healthy, sau ready đạt15/15. Helper pytest cần PYTHONPATH trỏ testdeps
đã có; không cài dependency vào backend đang phục vụ.

## Triển Khai Và Giới Hạn

FE5173 bundle `20261122-agent-panel-recall-v2`, source hash
`75c756be25967dbb609739318e5366bd2ebf1be661dd1955309fddc90f4a3814`.
Backend/agentic đã nạp source sau idle guard; không schema change. Serving
browser cuối `huhuhu-workspace-1795291728901`; QA session đã thu hồi. Helper
test/Vite5174 đã dừng, FE5173 giữ chạy; guard cuối0 run/job và6 worker rảnh.
Không xóa phòng, sửa tài liệu/cấu hình Agent cũ hoặc tăng32.000 input.

Minh chứng đóng gói riêng tại
[agent-panel-recall](../research/reference-repo-reviews/evidence/2026-11-22/agent-panel-recall/README.md).
Pack21/11 giữ nguyên. Plan3.22, checklist AGUI26-07/08 vẫn để trống cho
nghiệm thu đầy đủ; receipt UI chưa phải benchmark model dài lượt. Nội dung
lịch sử từng memory theo receipt, mọi tool-read receipt và paired quality
acceptance không được coi là đã hoàn tất trong lượt này.
