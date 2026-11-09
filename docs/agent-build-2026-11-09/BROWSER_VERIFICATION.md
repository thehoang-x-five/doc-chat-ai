# Kiểm giao diện Agent và lựa chọn chỉ dùng tài liệu

Hồ sơ của lượt xây ngày **09/11/2026**; các lần chạy hoàn thành trước nửa đêm
09/11 theo Asia/Saigon, lưu tài liệu tiếp sang 10/11. FE giữ cổng
`http://127.0.0.1:5174`.

**Loại bằng chứng:** Chrome headless thật, tương tác pointer/keyboard thật,
API/SSE được thay bằng **fixture tổng hợp tường minh**. Không gọi provider,
không dùng tài khoản thật, không ghi DB phục vụ và không chứng minh truy xuất,
chất lượng câu trả lời, quyền phía backend hoặc Agent direct dispatch.

## Kết quả

| Nhóm | Kết quả | Receipt lưu trong docs |
|---|---|---|
| Agent Manager | **22/22 PASS**, 0 lỗi JavaScript, 0 API ngoài fixture | [Agent receipt](evidence/agents-synthetic-20261109.json) |
| Model không khả dụng và ảnh giao diện đã ổn định | **6/6 PASS**, 0 lỗi JavaScript, 0 API ngoài fixture | [Model receipt](evidence/agents-model-synthetic-20261109.json) |
| Source-only Send/Edit và scope | **10/10 PASS**, 0 lỗi JavaScript, 0 API ngoài fixture | [Source constraint receipt](evidence/source-constraint-synthetic-20261109.json) |

Không cộng các số này thành acceptance criteria của campaign 644 mục hoặc
chứng nhận toàn sản phẩm “100%”. Hai kiểm error/unexpected là kiểm vệ sinh
harness, cũng nằm trong số check từng nhóm trên.

## Các hành vi đã kiểm

Agent Manager tạo hai Agent có model/instructions khác nhau, lưu sửa thành
revision mới, đọc history snapshot, reload đọc lại đúng cấu hình. API fixture
trả 409 thì bản nháp vẫn còn; clone có ID mới; tắt Agent ghi trạng thái và
revision. Xóa không gửi DELETE trước xác nhận; Escape hủy; xác nhận xóa gửi
revision hiện tại. Late-save response từ workspace hoặc principal cũ không
khôi phục editor/dữ liệu cũ. Kiểm bàn phím, viewport 390px và quyền VIEWER
không mở tạo Agent.

Nhóm model kiểm option không khả dụng có `aria-disabled=true` trong Radix
picker được portal và vẫn giữ Auto trước khi chọn model khả dụng. Nhóm này
còn lưu một Agent mẫu để chụp editor desktop/mobile ở trạng thái bình thường.

Source-only mặc định tắt và Send không thêm field `source_constraint`. Khi
bật checkbox thật trong Sources popover, Send và Edit đều gửi
`source_constraint: "source_only"`. Cùng workspace reload giữ lựa chọn;
workspace mới không thừa hưởng, quay lại workspace cũ khôi phục lựa chọn của
nó; đổi principal xóa lựa chọn của người trước. Harness import đúng URL module
Vite đã tải khi thay principal, tránh tạo một Zustand store thứ hai giả.

## Ảnh đại diện

- [Editor desktop sau khi lưu, không có overlay](evidence/agents-synthetic-desktop-saved-20261109.png).
- [Editor mobile 390px](evidence/agents-synthetic-mobile-saved-20261109.png).
- [Danh sách mobile](evidence/agents-synthetic-mobile-list-20261109.png).
- [Chat trong fixture source constraint](evidence/source-constraint-synthetic-chat-20261109.png).

Các ảnh tên `agents-synthetic-desktop-20261109.png`,
`agents-synthetic-mobile-editor-20261109.png` và
`agents-synthetic-mobile-20261109.png` là ảnh trung gian của lượt đầu. Ảnh
desktop đầu được chụp trong exit animation của hộp xác nhận; giữ để không ghi
đè lịch sử, **không dùng nó làm ảnh giao diện cuối**. Harness sau đã chờ
AlertDialog detach trước khi chụp các ảnh `*-saved-*`/`*-list-*` ở trên.

## Cách chạy lại

Không thêm dependency runtime của FE. Playwright được tải riêng vào thư mục
ignored `fe/test-results/tools`; dùng Chrome đã cài trên máy. Có thể trỏ module,
Chrome và origin qua `PLAYWRIGHT_MODULE`, `CHROME_PATH`, `FE_TEST_ORIGIN`.

```powershell
npm install --prefix fe/test-results/tools --no-save playwright
node fe/scripts/agents-browser.mjs
node fe/scripts/agents-browser.mjs --model-only
node fe/scripts/source-constraint-browser.mjs
```

Vite và Chrome chạy nối tiếp với các bước build nặng để tránh memory peak.
Vite dùng `RAYON_NUM_THREADS=1`, `NODE_OPTIONS=--max-old-space-size=768`; không
restart worker hoặc backend đang bận để chạy UI fixture.

Receipt gốc trong `fe/test-results/`:

- Agent: `agents-2026-11-08T19-42-24.695Z/receipt.json`.
- Model/ảnh ổn định: `agents-2026-11-09T16-59-56.489Z/receipt.json`.
- Source-only: `source-constraint-2026-11-09T16-59-33.540Z/receipt.json`.

## Các lần lỗi trước khi có receipt đạt

Giữ receipt lỗi trong `fe/test-results/`, không biến chúng thành lỗi sản phẩm:

- Các lần `ERR_CONNECTION_REFUSED` xảy ra khi tiến trình Vite đã bị kết thúc
  sau steering/memory pressure; không gọi backend để thay thế evidence.
- Fixture thành viên ban đầu thiếu email/full_name làm component workspace cũ
  đọc `slice` trên giá trị thiếu. Đã sửa fixture theo shape API, không sửa
  product code để che lỗi harness.
- Source harness lượt đầu đăng ký response listener sau phím Enter, bỏ lỡ
  response fixture trả nhanh. Receipt vẫn cho thấy POST xảy ra; đã đăng ký
  listener trước thao tác, chạy lại đủ 10 check đạt.

Syntax check hai script và `git diff --check` cho các file của phần browser
đạt. Backend PostgreSQL/HTTP, migration và regression suite được ghi ở hồ sơ
riêng; không lấy các API doubles này thay thế cho những kiểm đó.
