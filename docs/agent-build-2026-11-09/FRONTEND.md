# FE Agent Manager và source constraint

Điều hướng: [bàn giao](README.md) · [browser evidence](BROWSER_VERIFICATION.md).

Ứng dụng đích vẫn là `fe/`, Vite tại `http://127.0.0.1:5174`.
Mở **Settings → Agents** (`/settings?section=agents`) để quản lý cấu hình riêng
trong workspace đang được xác thực. `frontend/` và Compose frontend mặc định
không đổi. Không thêm ứng dụng hoặc cổng FE thứ ba.

## File thay đổi

| File | Trách nhiệm |
|---|---|
| `fe/src/lib/agentsApi.ts` | DTO + authenticated API adapter cho Agent/catalog/history/membership; snake_case theo server, UUID retry và revision/version rõ ràng |
| `fe/src/components/agents/AgentManager.tsx` | Tạo từ template, sửa/lưu, clone, bật/tắt, soft-delete có xác nhận, xem history và paging; form/model/tool theo catalog thật |
| `fe/src/routes/Settings.tsx` | Thêm tab Agents, giữ Profile/Activity/Archive và handlers cũ |
| `fe/src/routes/Chat.tsx` | Checkbox chỉ dùng tài liệu trong Sources popover, request snapshot cho Send/Edit, scoped session UI state và chặn ảnh không tương thích trước gửi |
| `fe/src/lib/api.ts` | `sourceConstraint?: 'source_only'` ở buffered Send/Stream/Edit, serialize thành `source_constraint`; khi bỏ chọn không gửi field |
| `fe/scripts/verify-feature-parity.mjs` | Chuẩn hóa CRLF/LF trong source comparison trước xử lý `panelId`; giữ kiểm handler khác nhau |
| `fe/scripts/agents-browser.mjs`, `source-constraint-browser.mjs` | Chrome pointer/keyboard fixtures, receipt/ảnh; không thêm dependency runtime vào package.json |

## Scope và trạng thái form

Agent editor được key theo principal/workspace hợp lệ từ WorkspaceProvider.
Thay scope unmount dữ liệu riêng và bỏ qua async response cũ; không chỉ thay
localStorage ID rồi tiếp tục hiển thị form trước. Quyền write chỉ mở sau khi
membership hiện tại là OWNER/EDITOR; backend vẫn là nơi quyết định quyền.
Tên dài và form controls được co trong cột minmax; mobile không tràn ngang.

Lưu chỉ khi người dùng bấm Save; cập nhật dùng expected revision. Lỗi 409 giữ
bản nháp và giải thích tải phiên bản mới; đổi sang Agent/template khác hoặc
reload editor có xác nhận bỏ thay đổi chưa lưu. Tab/route rời Settings chưa
có durable draft store; không tuyên bố bản nháp chưa lưu đồng bộ qua thiết bị.
Clone dùng UUID mới; xóa chỉ gửi sau xác nhận và giữ form nếu API thất bại.

Danh mục model theo account hiện tại, chỉ text/thinking từ backend. Model
không khả dụng vẫn có nhãn nhưng không cho chọn mới; Auto vẫn dùng được để
lưu cấu hình khi account chưa có provider. Điều này **không chứng minh** Auto
có thể gọi provider sau đó. Các nút dùng Radix, keyboard focus 1px, token theme
chung; không thêm native select hoặc model IDs giả.

Catalog trả `direct_dispatch=false`, giao diện nói rõ chỉ quản lý cấu hình.
Chat chưa có @mention/member picker hoặc nút giao việc cho custom Agent;
đó là BUILD-14/15 tiếp theo, phải nối snapshot/handler/finalizer thật trước.

## Yêu cầu chỉ dùng tài liệu

Checkbox là source constraint, không phải selector source mode cũ. Nó nằm trong
bộ chọn Nguồn hiện có, dùng chung whitelist với Send/Edit. Session snapshot
theo workspace giữ lựa chọn khi reload; session boundary hiện có xóa trạng thái
riêng khi đổi principal. Không ghi vào hồ sơ learner hoặc cấu hình model.

Mặc định vẫn Unified Hybrid. Chọn source-only thì thông tin cạnh checkbox nêu
thiếu bằng chứng sẽ được báo rõ và không tự tìm web; nhãn Sources biểu thị
constraint đang bật. Ảnh đính kèm/tạo ảnh không thuộc contract hẹp này nên FE
giữ input và yêu cầu xử lý lựa chọn không tương thích trước khi gửi; API còn
validate độc lập. Constraint không được suy ra bằng regex lời nhắc.

Kiểm chứng: 119 FE unit, cả hai TS configs, lint, structural parity và build
đạt; các browser receipt riêng ghi 22 Agent + 6 model + 10 source-only checks.
API doubles của browser không thay thế DB/HTTP thật ở [receipt tổng](VERIFICATION.md).
