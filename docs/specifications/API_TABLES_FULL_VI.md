# Bảng đặc tả API TheDocAI

238 thao tác HTTP / 203 URL; đối chiếu 26/10/2026.

- Bảng gồm mọi thao tác được đăng ký trong source và khớp OpenAPI snapshot; không suy endpoint đã được test chỉ vì có trong tài liệu.
- URL trong bảng là đường dẫn tương đối. Base URL mẫu: http://localhost:8000; thay host triển khai thực tế. Không ghép /api/v1 hai lần.
- Query, header, body và schema dưới đây lấy từ OpenAPI; quyền và HTTPException được bổ sung từ AST source. Lỗi sâu trong service/provider có thể nhiều hơn danh sách này.
- Auth mô tả dependency router/handler; không tự chứng nhận ACL service. Public OAuth callback dùng state/nonce riêng; không phải mọi endpoint thiếu JWT đều là lỗ hổng.
- Riêng /api/v1/oauth/* legacy không có dependency JWT, dùng state cố định ở source; không coi là flow liên kết CloudCode an toàn. Dùng /api/v1/cloudcode/oauth/* cho sản phẩm.
- Compatibility /api/rag/ingest là placeholder, /api/rag/query hiện gọi AI với contexts rỗng, không phải RAG có ACL như /api/v1/chat/stream. Các route này có trong API nhưng không được mô tả như tính năng đã hoàn thiện.
- SSE, redirect, HTML và file download có thể không được OpenAPI khai báo đầy đủ content-type/model. Các mục tương ứng ghi rõ giới hạn, không tự gán JSON thành phản hồi thực tế.
- Không đưa token, API key, tài khoản người dùng hoặc dữ liệu DB vào ví dụ. Mã lỗi OpenAPI khác lỗi trích handler; cả hai không phải danh sách đầy đủ mọi lỗi runtime.

## admin

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-001 | GET | /api/v1/admin/users | Liệt kê và lọc người dùng quản trị | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-002 | POST | /api/v1/admin/users | Tạo người dùng bằng quyền quản trị | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-003 | PATCH | /api/v1/admin/users/{user_id} | Cập nhật thông tin và trạng thái người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-004 | DELETE | /api/v1/admin/users/{user_id}/avatar | Xóa ảnh đại diện người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-005 | GET | /api/v1/admin/users/{user_id}/avatar | Đọc ảnh đại diện người dùng | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-006 | POST | /api/v1/admin/users/{user_id}/avatar | Cập nhật ảnh đại diện người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-007 | POST | /api/v1/admin/users/{user_id}/reset-password | Đặt lại mật khẩu người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-008 | POST | /api/v1/admin/users/{user_id}/revoke-sessions | Thu hồi các phiên đăng nhập của người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-009 | PATCH | /api/v1/admin/users/{user_id}/role | Thay đổi vai trò hệ thống của người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-010 | GET | /api/v1/admin/users/{user_id}/workspaces | Liệt kê workspace của người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-011 | POST | /api/v1/admin/users/{user_id}/workspaces | Tạo workspace cho người dùng | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-012 | DELETE | /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership | Loại thành viên khỏi workspace | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-013 | PATCH | /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership | Cập nhật quyền thành viên workspace | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-014 | DELETE | /api/v1/admin/workspaces/{workspace_id} | Quản trị xóa workspace | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-015 | PATCH | /api/v1/admin/workspaces/{workspace_id} | Quản trị thông tin workspace | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-016 | POST | /api/v1/admin/workspaces/{workspace_id}/transfer-owner | Chuyển chủ sở hữu workspace | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |

## agent_runs

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-017 | GET | /api/v1/agent-runs/{run_id} | Xem trạng thái và kết quả Agent Run của người gọi | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-018 | GET | /api/v1/agent-runs/{run_id}/approvals | Xem yêu cầu phê duyệt của Agent Run | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-019 | POST | /api/v1/agent-runs/{run_id}/approvals/{approval_id} | Chấp thuận hoặc từ chối hành động Agent đề xuất | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-020 | GET | /api/v1/agent-runs/{run_id}/decisions | Xem quyết định của Agent Run | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-021 | GET | /api/v1/agent-runs/{run_id}/events | Đọc sự kiện của Agent Run theo thứ tự | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-022 | GET | /api/v1/agent-runs/{run_id}/recommendations | Xem đề xuất học tập của Agent Run | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-023 | GET | /api/v1/agent-runs/{run_id}/steps | Xem các bước thực thi của Agent Run | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## analytics

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-024 | GET | /api/v1/analytics/activity | Xem hoạt động gần đây | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-025 | GET | /api/v1/analytics/costs | Phân tích chi phí theo dữ liệu sử dụng | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-026 | GET | /api/v1/analytics/dashboard | Tổng hợp số liệu dashboard | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-027 | GET | /api/v1/analytics/usage | Tổng hợp lượt gọi AI và token sử dụng | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-028 | GET | /api/v1/analytics/usage/by-model | Thống kê sử dụng theo model | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-029 | GET | /api/v1/analytics/usage/by-provider | Thống kê sử dụng theo nguồn AI | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-030 | GET | /api/v1/analytics/usage/daily | Thống kê sử dụng AI theo ngày | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## apikeys

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-031 | GET | /api/v1/apikeys | Xem trạng thái cấu hình API key đã che bí mật | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-032 | POST | /api/v1/apikeys | Lưu hoặc thay thế API key của nguồn AI | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-033 | DELETE | /api/v1/apikeys/{provider} | Xóa API key đã cấu hình | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-034 | POST | /api/v1/apikeys/{provider}/test | Kiểm tra API key theo cơ chế từng provider | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## auth

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-035 | POST | /api/v1/auth/change-password | Thay đổi mật khẩu tài khoản | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-036 | POST | /api/v1/auth/forgot-password | Khôi phục mật khẩu bằng xác minh OTP | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-037 | GET | /api/v1/auth/google/callback | Nhận callback đăng nhập Google | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-038 | POST | /api/v1/auth/google/exchange | Đổi mã đăng nhập Google dùng một lần lấy phiên ứng dụng | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-039 | GET | /api/v1/auth/google/login | Bắt đầu đăng nhập ứng dụng bằng Google | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-040 | POST | /api/v1/auth/login | Đăng nhập bằng email và mật khẩu | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-041 | POST | /api/v1/auth/logout | Đăng xuất và thu hồi phiên | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-042 | GET | /api/v1/auth/me | Đọc hồ sơ người dùng đang đăng nhập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-043 | POST | /api/v1/auth/otp/request | Yêu cầu mã OTP theo mục đích | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-044 | POST | /api/v1/auth/otp/verify | Xác minh mã OTP | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-045 | GET | /api/v1/auth/recent-activity | Xem hoạt động tài khoản gần đây | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-046 | POST | /api/v1/auth/refresh | Làm mới phiên bằng refresh token | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-047 | POST | /api/v1/auth/register | Đăng ký tài khoản ứng dụng | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |

## categories

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-048 | POST | /api/v1/categories/documents/{document_id}/categorize | Phân loại tài liệu bằng cơ chế AI | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-049 | PUT | /api/v1/categories/documents/{document_id}/category | Gán hoặc thay đổi danh mục của tài liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-050 | DELETE | /api/v1/categories/{category_id} | Xóa danh mục học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-051 | PUT | /api/v1/categories/{category_id} | Cập nhật danh mục học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-052 | POST | /api/v1/categories/{category_id}/refresh-summary | Yêu cầu làm mới bản tóm tắt danh mục | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-053 | GET | /api/v1/categories/{workspace_id} | Liệt kê danh mục học liệu trong workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-054 | POST | /api/v1/categories/{workspace_id} | Tạo danh mục học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## chat

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-055 | POST | /api/v1/chat/conversations/bulk-delete | Xóa nhiều hội thoại trong một yêu cầu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-056 | DELETE | /api/v1/chat/conversations/{conversation_id} | Xóa hội thoại | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-057 | GET | /api/v1/chat/conversations/{conversation_id} | Đọc chi tiết hội thoại | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-058 | PUT | /api/v1/chat/conversations/{conversation_id} | Cập nhật thuộc tính hội thoại | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-059 | PUT | /api/v1/chat/conversations/{conversation_id}/archive | Lưu trữ hoặc khôi phục hội thoại | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-060 | GET | /api/v1/chat/conversations/{conversation_id}/messages | Đọc lịch sử tin nhắn hội thoại | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-061 | POST | /api/v1/chat/conversations/{conversation_id}/messages | Gửi tin nhắn theo giao diện phản hồi không streaming | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-062 | PUT | /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit | Sửa tin nhắn người dùng và xử lý lại bằng SSE | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-063 | PUT | /api/v1/chat/conversations/{conversation_id}/note | Cập nhật ghi chú hội thoại | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-064 | PUT | /api/v1/chat/conversations/{conversation_id}/pin | Ghim hoặc bỏ ghim hội thoại | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-065 | GET | /api/v1/chat/conversations/{conversation_id}/stats | Thống kê hội thoại trong workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-066 | GET | /api/v1/chat/messages/{message_id}/citations | Đọc nguồn trích dẫn của tin nhắn | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-067 | POST | /api/v1/chat/stream | Gửi câu hỏi và nhận sự kiện Chat bằng SSE | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-068 | GET | /api/v1/chat/workspace/{workspace_id}/images | Liệt kê ảnh trong các hội thoại của workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-069 | GET | /api/v1/chat/workspaces/{workspace_id}/conversations | Liệt kê hội thoại có phân trang và bộ lọc | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-070 | POST | /api/v1/chat/workspaces/{workspace_id}/conversations | Tạo hội thoại trong workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-071 | GET | /api/v1/chat/workspaces/{workspace_id}/search-messages | Tìm kiếm tin nhắn trong workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## cloudcode

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-072 | GET | /api/v1/cloudcode/accounts | Liệt kê tài khoản CloudCode trong phạm vi người gọi | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-073 | POST | /api/v1/cloudcode/accounts | Thêm cấu hình tài khoản CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-074 | POST | /api/v1/cloudcode/accounts/refresh-all | Làm mới thông tin các tài khoản CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-075 | POST | /api/v1/cloudcode/accounts/refresh-token | Nạp tài khoản CloudCode bằng refresh token | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-076 | DELETE | /api/v1/cloudcode/accounts/{account_id} | Gỡ tài khoản hoặc liên kết CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-077 | POST | /api/v1/cloudcode/accounts/{account_id}/default | Đặt tài khoản CloudCode mặc định | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-078 | GET | /api/v1/cloudcode/accounts/{account_id}/details | Đọc chi tiết tài khoản CloudCode được phép truy cập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-079 | POST | /api/v1/cloudcode/accounts/{account_id}/refresh | Làm mới thông tin và quota của một tài khoản | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-080 | POST | /api/v1/cloudcode/accounts/{account_id}/revoke-sharing | Thu hồi quyền chia sẻ tài khoản CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-081 | POST | /api/v1/cloudcode/generate | Gọi sinh nội dung qua tài khoản CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-082 | GET | /api/v1/cloudcode/models | Liệt kê model CloudCode theo nguồn tài khoản | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-083 | GET | /api/v1/cloudcode/oauth/browser-callback | Nhận callback trình duyệt cho liên kết CloudCode | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-084 | POST | /api/v1/cloudcode/oauth/callback | Hoàn tất liên kết CloudCode bằng mã OAuth | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-085 | POST | /api/v1/cloudcode/oauth/cancel | Hủy phiên liên kết CloudCode đang chờ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-086 | POST | /api/v1/cloudcode/oauth/start | Khởi tạo liên kết CloudCode qua OAuth có phiên | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-087 | GET | /api/v1/cloudcode/oauth/status/{session_id} | Theo dõi trạng thái phiên liên kết CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-088 | GET | /api/v1/cloudcode/oauth/url | Lấy URL OAuth cho quy trình liên kết CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-089 | POST | /api/v1/cloudcode/reload | Nạp lại tài khoản CloudCode vào bộ quản lý | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-090 | GET | /api/v1/cloudcode/statistics | Thống kê tài khoản và quota CloudCode | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## dashboard

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-091 | POST | /api/v1/dashboard/compare | So sánh chỉ số các pattern | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-092 | GET | /api/v1/dashboard/health | Tóm tắt tình trạng monitoring | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-093 | GET | /api/v1/dashboard/patterns | Liệt kê các pattern được dashboard theo dõi | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-094 | GET | /api/v1/dashboard/patterns/{pattern_name} | Xem dashboard pattern RAG | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-095 | GET | /api/v1/dashboard/patterns/{pattern_name}/export/html | Xuất dashboard pattern dạng HTML | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-096 | GET | /api/v1/dashboard/patterns/{pattern_name}/export/json | Xuất dashboard pattern dạng JSON | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-097 | GET | /api/v1/dashboard/system | Xem dashboard giám sát hệ thống | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-098 | GET | /api/v1/dashboard/system/export/html | Xuất dashboard hệ thống dạng HTML | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-099 | GET | /api/v1/dashboard/system/export/json | Xuất dashboard hệ thống dạng JSON | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |

## documents

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-100 | GET | /api/v1/documents | Liệt kê học liệu theo workspace và bộ lọc | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-101 | POST | /api/v1/documents/upload | Tải tệp học liệu và tạo yêu cầu xử lý | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-102 | POST | /api/v1/documents/upload-url | Nhập học liệu từ URL được kiểm tra an toàn | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-103 | DELETE | /api/v1/documents/{document_id} | Xóa học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-104 | GET | /api/v1/documents/{document_id} | Đọc chi tiết học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-105 | POST | /api/v1/documents/{document_id}/archive | Lưu trữ học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-106 | GET | /api/v1/documents/{document_id}/chunks | Xem các đoạn trích và metadata học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-107 | GET | /api/v1/documents/{document_id}/download | Tải xuống tệp học liệu gốc | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-108 | POST | /api/v1/documents/{document_id}/presigned-confirm | Xác nhận tệp đã tải bằng presigned URL | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-109 | POST | /api/v1/documents/{document_id}/reindex | Yêu cầu lập chỉ mục lại học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-110 | POST | /api/v1/documents/{document_id}/restore | Khôi phục học liệu đã lưu trữ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-111 | POST | /api/v1/documents/{document_id}/retry-enrichment | Thử lại làm giàu học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-112 | GET | /api/v1/documents/{document_id}/text | Đọc nội dung học liệu đã trích xuất | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-113 | GET | /api/v1/documents/{document_id}/versions | Liệt kê các phiên bản tài liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## feedback

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-114 | POST | /api/v1/feedback/dislike | Gửi phản hồi chưa hài lòng cho câu trả lời | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-115 | POST | /api/v1/feedback/like | Gửi phản hồi hài lòng cho câu trả lời | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-116 | POST | /api/v1/feedback/report | Báo cáo vấn đề của câu trả lời | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-117 | GET | /api/v1/feedback/summary | Đọc thống kê phản hồi hiện có trong bộ nhớ tiến trình | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |

## health

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-118 | GET | /api/v1/health | Kiểm tra sức khỏe API cơ bản | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-119 | GET | /api/v1/health/detailed | Kiểm tra sức khỏe chi tiết các thành phần | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-120 | GET | /api/v1/health/live | Kiểm tra tiến trình còn hoạt động | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-121 | GET | /api/v1/health/monitor/{provider} | Đọc lịch sử kiểm tra provider | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-122 | GET | /api/v1/health/providers | Đọc tình trạng các provider AI | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-123 | GET | /api/v1/health/ready | Kiểm tra điều kiện sẵn sàng phục vụ | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |

## images

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-124 | POST | /api/v1/images/generate | Tạo ảnh theo prompt và model được chọn | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-125 | GET | /api/v1/images/models | Liệt kê model hỗ trợ tạo ảnh | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## main

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-126 | GET | /api/health | Kiểm tra tiến trình tại /api/health | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |

## memori

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-127 | GET | /api/v1/memori/analytics/health/{entity_id} | Đọc chỉ số sức khỏe bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-128 | GET | /api/v1/memori/analytics/top-facts/{entity_id} | Liệt kê dữ kiện bộ nhớ được sử dụng nhiều | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-129 | GET | /api/v1/memori/analytics/usage/{entity_id} | Phân tích mức sử dụng bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-130 | GET | /api/v1/memori/attributes/{entity_id} | Đọc thuộc tính cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-131 | POST | /api/v1/memori/attributes/{entity_id} | Thêm thuộc tính cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-132 | DELETE | /api/v1/memori/attributes/{entity_id}/{attr_id} | Xóa thuộc tính cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-133 | PUT | /api/v1/memori/attributes/{entity_id}/{attr_id} | Cập nhật thuộc tính cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-134 | DELETE | /api/v1/memori/cleanup/{entity_id} | Dọn dữ kiện theo điều kiện hỗ trợ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-135 | POST | /api/v1/memori/facts/bulk-delete | Xóa nhiều dữ kiện bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-136 | GET | /api/v1/memori/facts/{entity_id} | Liệt kê dữ kiện bộ nhớ đã lưu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-137 | POST | /api/v1/memori/facts/{entity_id} | Thêm dữ kiện bộ nhớ chủ động | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-138 | DELETE | /api/v1/memori/facts/{fact_id} | Xóa một dữ kiện bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-139 | PATCH | /api/v1/memori/facts/{fact_id}/content | Sửa nội dung dữ kiện bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-140 | PATCH | /api/v1/memori/facts/{fact_id}/importance | Điều chỉnh độ quan trọng của dữ kiện | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-141 | POST | /api/v1/memori/facts/{fact_id}/pin | Ghim hoặc bỏ ghim dữ kiện bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-142 | GET | /api/v1/memori/knowledge-graph/{entity_id} | Đọc đồ thị tri thức cá nhân trong workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-143 | GET | /api/v1/memori/pending-facts/{entity_id} | Liệt kê ứng viên bộ nhớ đang chờ duyệt | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-144 | DELETE | /api/v1/memori/pending-facts/{entity_id}/{candidate_id} | Từ chối ứng viên bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-145 | POST | /api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve | Phê duyệt ứng viên để trở thành bộ nhớ sử dụng được | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-146 | GET | /api/v1/memori/preferences/{entity_id} | Đọc tùy chọn cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-147 | POST | /api/v1/memori/preferences/{entity_id} | Thêm tùy chọn cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-148 | DELETE | /api/v1/memori/preferences/{entity_id}/{pref_id} | Xóa tùy chọn cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-149 | PUT | /api/v1/memori/preferences/{entity_id}/{pref_id} | Cập nhật tùy chọn cá nhân | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-150 | POST | /api/v1/memori/recall | Gợi nhớ dữ kiện trong phạm vi cá nhân và workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-151 | GET | /api/v1/memori/stats/{entity_id} | Thống kê bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-152 | POST | /api/v1/memori/triples/{entity_id} | Thêm quan hệ tri thức vào bộ nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## models

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-153 | GET | /api/v1/models | Liệt kê catalog model và trạng thái kết nối | JWT tùy chọn tại dependency; xem flow sử dụng. |
| API-154 | GET | /api/v1/models/available | Liệt kê model hiện đủ điều kiện sử dụng | JWT tùy chọn tại dependency; xem flow sử dụng. |
| API-155 | GET | /api/v1/models/by-provider/{provider} | Lọc model theo nguồn AI | JWT tùy chọn tại dependency; xem flow sử dụng. |
| API-156 | GET | /api/v1/models/by-type/{model_type} | Lọc model theo nhóm tính năng | JWT tùy chọn tại dependency; xem flow sử dụng. |

## notifications

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-157 | POST | /api/v1/notifications | Tạo thông báo bằng quyền quản trị | JWT + ADMIN (dependency); kiểm quyền nghiệp vụ tại service. |
| API-158 | GET | /api/v1/notifications/inbox | Đọc hộp thư thông báo của người dùng | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-159 | PUT | /api/v1/notifications/read-all | Đánh dấu toàn bộ thông báo của người dùng đã đọc | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-160 | POST | /api/v1/notifications/review-reminder | Kiểm tra lời nhắc ôn tập cho người dùng | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-161 | PUT | /api/v1/notifications/{notification_id}/read | Đánh dấu một thông báo đã đọc | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## oauth

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-162 | GET | /api/v1/oauth/accounts | Legacy: trang HTML liệt kê tài khoản CloudCode | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-163 | GET | /api/v1/oauth/google/callback | Legacy: nhận callback và nạp CloudCode | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-164 | GET | /api/v1/oauth/google/login | Legacy: mở đăng nhập Google cho CloudCode | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |

## providers

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-165 | GET | /api/v1/providers/accounts | Liệt kê tài khoản provider theo phạm vi truy cập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-166 | POST | /api/v1/providers/accounts/{provider}/{index}/disable | Tắt tài khoản provider | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-167 | POST | /api/v1/providers/accounts/{provider}/{index}/enable | Bật tài khoản provider | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-168 | GET | /api/v1/providers/cloudcode/accounts | Liệt kê tài khoản CloudCode qua giao diện provider | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-169 | GET | /api/v1/providers/cloudcode/models | Đọc model CloudCode qua giao diện provider | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-170 | GET | /api/v1/providers/cloudcode/stats | Thống kê CloudCode qua giao diện provider | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-171 | GET | /api/v1/providers/stats | Thống kê các nguồn AI | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## rag

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-172 | POST | /api/rag/ingest | Compatibility: khai báo nhập RAG nhưng handler còn placeholder | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-173 | POST | /api/rag/query | Compatibility: gọi AI trực tiếp với contexts rỗng | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |
| API-174 | GET | /api/rag/status | Compatibility: kiểm tra cấu hình dịch vụ RAG | Không thấy Depends xác thực tại router/handler; xem lưu ý phạm vi. |

## search

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-175 | POST | /api/v1/search/details | Đọc chi tiết đối tượng tìm kiếm được phép truy cập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-176 | GET | /api/v1/search/index | Tìm kiếm hợp nhất trong phạm vi workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-177 | GET | /api/v1/search/timeline | Đọc dòng thời gian của kết quả tìm kiếm | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## study

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-178 | POST | /api/v1/study/ai-edit | Chỉnh sửa nội dung học tập bằng AI | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-179 | GET | /api/v1/study/artifact-summaries | Liệt kê thông tin tóm tắt sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-180 | GET | /api/v1/study/artifacts | Liệt kê sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-181 | POST | /api/v1/study/artifacts | Lưu sản phẩm học tập thủ công | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-182 | POST | /api/v1/study/artifacts/generate | Sinh sản phẩm học tập theo giao diện artifact | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-183 | DELETE | /api/v1/study/artifacts/{artifact_id} | Xóa sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-184 | GET | /api/v1/study/artifacts/{artifact_id} | Đọc nội dung sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-185 | GET | /api/v1/study/artifacts/{artifact_id}/download | Tải sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-186 | POST | /api/v1/study/artifacts/{artifact_id}/export | Chuẩn bị bản xuất sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-187 | GET | /api/v1/study/artifacts/{artifact_id}/export/status | Theo dõi trạng thái bản xuất | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-188 | PATCH | /api/v1/study/artifacts/{artifact_id}/progress | Cập nhật tiến độ học sản phẩm | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-189 | GET | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index} | Đọc hình minh họa của sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-190 | POST | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index} | Yêu cầu tạo hình minh họa cho sản phẩm học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-191 | GET | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index} | Đọc cảnh video học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-192 | POST | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index} | Yêu cầu tạo cảnh video học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-193 | GET | /api/v1/study/flashcards | Liệt kê bộ thẻ ghi nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-194 | POST | /api/v1/study/flashcards | Tạo bộ thẻ ghi nhớ thủ công | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-195 | DELETE | /api/v1/study/flashcards/{deck_id} | Xóa bộ thẻ ghi nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-196 | GET | /api/v1/study/flashcards/{deck_id} | Đọc bộ thẻ ghi nhớ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-197 | PATCH | /api/v1/study/flashcards/{deck_id}/cards/{card_id} | Cập nhật trạng thái ôn tập thẻ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-198 | PATCH | /api/v1/study/flashcards/{deck_id}/reset | Đặt lại tiến độ bộ thẻ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-199 | POST | /api/v1/study/outputs/notebook | Lưu đầu ra học tập vào sổ tay | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-200 | GET | /api/v1/study/quizzes | Liệt kê bộ câu hỏi | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-201 | POST | /api/v1/study/quizzes | Tạo bộ câu hỏi thủ công | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-202 | DELETE | /api/v1/study/quizzes/{quiz_id} | Xóa bộ câu hỏi | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-203 | GET | /api/v1/study/quizzes/{quiz_id} | Đọc nội dung bộ câu hỏi | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-204 | PATCH | /api/v1/study/quizzes/{quiz_id}/attempt | Nộp và chấm lượt làm quiz phía máy chủ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-205 | POST | /api/v1/study/results/bulk-delete | Xóa nhiều kết quả học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-206 | GET | /api/v1/study/runs | Liệt kê tác vụ học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-207 | POST | /api/v1/study/runs | Tạo tác vụ chuyển đổi học liệu theo loại nội dung | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-208 | DELETE | /api/v1/study/runs/{run_id} | Xóa tác vụ học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-209 | GET | /api/v1/study/runs/{run_id} | Đọc trạng thái và kết quả tác vụ học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-210 | POST | /api/v1/study/runs/{run_id}/cancel | Hủy tác vụ học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-211 | POST | /api/v1/study/runs/{run_id}/retry | Thử lại tác vụ học tập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## tools

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-212 | GET | /api/v1/tools/analytics/chat-stats | Thống kê Chat qua công cụ nội bộ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-213 | GET | /api/v1/tools/analytics/most-cited | Liệt kê tài liệu được trích dẫn nhiều | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-214 | GET | /api/v1/tools/documents/by-date | Tìm học liệu theo khoảng ngày | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-215 | GET | /api/v1/tools/documents/by-type | Lọc học liệu theo loại tệp | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-216 | GET | /api/v1/tools/documents/count | Đếm học liệu được phép truy cập | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-217 | GET | /api/v1/tools/documents/largest | Liệt kê học liệu dung lượng lớn | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-218 | GET | /api/v1/tools/documents/list | Liệt kê học liệu qua công cụ nội bộ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-219 | GET | /api/v1/tools/documents/recent | Liệt kê học liệu mới tải lên | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-220 | GET | /api/v1/tools/documents/search | Tìm học liệu theo tên | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-221 | GET | /api/v1/tools/documents/stats | Thống kê học liệu qua công cụ nội bộ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-222 | GET | /api/v1/tools/workspace/storage | Thống kê dung lượng lưu trữ | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## voice

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-223 | GET | /api/v1/voice/status | Kiểm tra khả năng chuyển giọng nói thành văn bản | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-224 | POST | /api/v1/voice/transcribe | Chuyển âm thanh người dùng thành văn bản | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |

## workspaces

| Mã API | Method | URL | Mô tả | Xác thực / quyền |
|---|---|---|---|---|
| API-225 | GET | /api/v1/workspaces | Liệt kê workspace người dùng được tham gia | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-226 | POST | /api/v1/workspaces | Tạo workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-227 | DELETE | /api/v1/workspaces/{workspace_id} | Xóa workspace theo quyền sở hữu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-228 | GET | /api/v1/workspaces/{workspace_id} | Đọc thông tin workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-229 | PUT | /api/v1/workspaces/{workspace_id} | Cập nhật cấu hình workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-230 | GET | /api/v1/workspaces/{workspace_id}/documents | Liệt kê học liệu qua đường dẫn workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-231 | POST | /api/v1/workspaces/{workspace_id}/documents/presigned-upload | Cấp presigned URL tải học liệu | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-232 | POST | /api/v1/workspaces/{workspace_id}/documents/upload | Tải học liệu qua đường dẫn workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-233 | POST | /api/v1/workspaces/{workspace_id}/leave | Rời workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-234 | GET | /api/v1/workspaces/{workspace_id}/members | Liệt kê thành viên workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-235 | POST | /api/v1/workspaces/{workspace_id}/members | Mời hoặc thêm thành viên workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-236 | DELETE | /api/v1/workspaces/{workspace_id}/members/{user_id} | Xóa thành viên workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-237 | PUT | /api/v1/workspaces/{workspace_id}/members/{user_id} | Thay đổi vai trò thành viên workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
| API-238 | GET | /api/v1/workspaces/{workspace_id}/overview | Đọc tổng quan workspace | JWT bắt buộc; ACL/owner theo nghiệp vụ, không suy chỉ từ token. |
