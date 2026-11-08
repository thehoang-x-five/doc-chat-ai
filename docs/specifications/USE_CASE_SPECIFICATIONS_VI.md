# Đặc tả Use Case TheDocAI

Đối chiếu source 26/10/2026. Mô tả hành vi triển khai và giới hạn, không phải biên bản test PASS. ERD mục tiêu telemetry chưa triển khai không nằm trong chức năng hiện hành.

## Tác nhân

- Khách: đăng ký, đăng nhập, OTP/OAuth theo điều kiện từng flow.
- Người dùng đã xác thực: phạm vi workspace còn membership; dữ liệu cá nhân còn kiểm owner.
- OWNER / EDITOR / VIEWER: quyền workspace theo service, không đồng nhất với global ADMIN.
- ADMIN: quản trị người dùng / workspace, monitoring; không mặc định bỏ mọi personal ACL.
- Tác nhân ngoài: Google OAuth, SMTP, provider AI, TTS; worker / scheduler là thành phần hệ thống, không phải người dùng.

## Sơ đồ theo miền

[13 sơ đồ PNG/SVG/PDF và nguồn PlantUML](diagrams/README.md)

## UC-001 - Đăng ký tài khoản

| Mục | Nội dung |
|---|---|
| Mục tiêu | Đăng ký tài khoản |
| Tác nhân | Khách |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Chưa có tài khoản phù hợp; dịch vụ xác thực và Redis hoạt động. |
| Kích hoạt | Khách gửi biểu mẫu đăng ký. |
| Luồng chính | 1. Nhập email, mật khẩu và thông tin được schema chấp nhận.<br>2. Máy chủ chuẩn hóa email, kiểm tra dữ liệu và giới hạn tần suất.<br>3. Kiểm tra tài khoản đã tồn tại, băm mật khẩu và tạo người dùng theo service.<br>4. Trả kết quả đăng ký; giao diện chuyển sang bước xác thực hoặc đăng nhập theo kết quả. |
| Luồng thay thế / ngoại lệ | Email trùng hoặc dữ liệu sai: từ chối, không tạo thêm tài khoản.<br>Redis không khả dụng: trả 503 trước khi xử lý credential; vượt giới hạn: 429. |
| Hậu điều kiện | Tài khoản hợp lệ được lưu hoặc không có tài khoản mới khi yêu cầu thất bại. |
| Quy tắc nghiệp vụ / giới hạn | Mật khẩu mới 8..64 ký tự; không lưu mật khẩu thô.<br>Đăng ký không tự cấp ADMIN hoặc quyền workspace của người khác. |

### API liên quan

- `POST /api/v1/auth/register` (API-047): [register](../../server/app/api/v1/auth.py) (dòng 316)

## UC-002 - Đăng nhập bằng mật khẩu

| Mục | Nội dung |
|---|---|
| Mục tiêu | Đăng nhập bằng mật khẩu |
| Tác nhân | Khách |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có tài khoản đang hoạt động; biết email và mật khẩu. |
| Kích hoạt | Người dùng bấm đăng nhập. |
| Luồng chính | 1. Nhập email và mật khẩu.<br>2. Máy chủ áp dụng rate limit, chuẩn hóa email và xác minh hash mật khẩu.<br>3. Kiểm tra trạng thái tài khoản và tạo phiên refresh gắn với người dùng.<br>4. Cấp access JWT gắn sid và thông tin phiên cho client. |
| Luồng thay thế / ngoại lệ | Sai thông tin: trả lỗi xác thực chung; email không tồn tại vẫn thực hiện dummy hash verification.<br>Tài khoản bị vô hiệu hóa hoặc quá tần suất: từ chối; không cấp phiên. |
| Hậu điều kiện | Có phiên hợp lệ để truy cập API được bảo vệ. |
| Quy tắc nghiệp vụ / giới hạn | Token hợp lệ chưa đủ: request còn kiểm tra sid và trạng thái user.<br>Không ghi credential vào URL hoặc log. |

### API liên quan

- `POST /api/v1/auth/login` (API-040): [login](../../server/app/api/v1/auth.py) (dòng 341)

## UC-003 - Xác minh email bằng OTP

| Mục | Nội dung |
|---|---|
| Mục tiêu | Xác minh email bằng OTP |
| Tác nhân | Khách / người dùng |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | SMTP và Redis được cấu hình; mục đích OTP thuộc tập schema cho phép. |
| Kích hoạt | Yêu cầu gửi hoặc xác minh OTP. |
| Luồng chính | 1. Nhập email và mục đích xác minh.<br>2. Máy chủ lấy lease theo mailbox và gửi mã qua SMTP ngoài event loop.<br>3. Người dùng nhập sáu chữ số ASCII còn hạn.<br>4. Redis kiểm tra email, mục đích, hash mã và số lần thử bằng thao tác nguyên tử. |
| Luồng thay thế / ngoại lệ | Yêu cầu đồng thời hoặc vượt tần suất: 429; không nói rằng mã đã gửi nếu SMTP chưa nhận.<br>SMTP/Redis lỗi: trả lỗi phù hợp; mã sai, hết hạn hoặc đã consume không được dùng. |
| Hậu điều kiện | Có kết quả xác minh gắn đúng mã/email/intent; thao tác nhạy cảm vẫn phải consume mã đúng. |
| Quy tắc nghiệp vụ / giới hạn | SMTP chấp nhận không chứng minh thư đã vào inbox.<br>Không dùng một cờ verified chung cho mọi intent; mã chỉ consume một lần. |

### API liên quan

- `POST /api/v1/auth/otp/request` (API-043): [request_otp](../../server/app/api/v1/auth.py) (dòng 465)
- `POST /api/v1/auth/otp/verify` (API-044): [verify_otp](../../server/app/api/v1/auth.py) (dòng 503)

## UC-004 - Khôi phục hoặc thay đổi mật khẩu

| Mục | Nội dung |
|---|---|
| Mục tiêu | Khôi phục hoặc thay đổi mật khẩu |
| Tác nhân | Người dùng / khách quên mật khẩu |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có tài khoản và điều kiện xác minh của từng flow. |
| Kích hoạt | Gửi yêu cầu đặt lại hoặc đổi mật khẩu. |
| Luồng chính | 1. Chọn password_reset bằng email OTP hoặc password_change theo luồng có mật khẩu hiện tại.<br>2. Cung cấp dữ liệu xác minh và mật khẩu mới.<br>3. Máy chủ kiểm tra intent, consume OTP khi được yêu cầu và cập nhật hash mật khẩu.<br>4. Thu hồi toàn bộ refresh session; người dùng đăng nhập lại bằng mật khẩu mới. |
| Luồng thay thế / ngoại lệ | Mật khẩu hiện tại hoặc OTP sai: không thay đổi tài khoản.<br>Mã đã dùng/hết hạn hoặc backend xác minh lỗi: từ chối; không báo thành công giả. |
| Hậu điều kiện | Mật khẩu được cập nhật khi xác minh thành công; phiên cũ không còn hợp lệ. |
| Quy tắc nghiệp vụ / giới hạn | Áp dụng được flow khôi phục cho tài khoản tạo bằng Google chưa biết mật khẩu nội bộ.<br>Không đưa mã OTP vào log; không bỏ qua intent-bound verification. |

### API liên quan

- `POST /api/v1/auth/change-password` (API-035): [change_password](../../server/app/api/v1/auth.py) (dòng 561)
- `POST /api/v1/auth/forgot-password` (API-036): [forgot_password](../../server/app/api/v1/auth.py) (dòng 530)

## UC-005 - Đăng nhập ứng dụng bằng Google

| Mục | Nội dung |
|---|---|
| Mục tiêu | Đăng nhập ứng dụng bằng Google |
| Tác nhân | Khách; Google OAuth |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Cấu hình Google OAuth hợp lệ; frontend origin thuộc allowlist. |
| Kích hoạt | Chọn đăng nhập Google. |
| Luồng chính | 1. Frontend tạo browser verifier theo tab và gửi hash cùng origin khi bắt đầu.<br>2. Backend lưu state có hạn vào Redis rồi chuyển tới Google.<br>3. Callback consume state, kiểm Google ID/email đã xác minh và tạo exchange code dùng một lần.<br>4. Frontend gửi exchange code cùng verifier để nhận phiên; xóa query OAuth khỏi URL. |
| Luồng thay thế / ngoại lệ | Thiếu cấu hình: trả về lỗi cấu hình, không tạo state giả.<br>State/code hết hạn, đã dùng, verifier không khớp hoặc email gắn Google ID khác: từ chối ghép tài khoản. |
| Hậu điều kiện | Có phiên ứng dụng cho danh tính được xác minh; có thể liên kết CloudCode nếu Google cấp credential phù hợp. |
| Quy tắc nghiệp vụ / giới hạn | Application token không nằm trong redirect URL.<br>Không chiếm legacy CloudCode account chỉ vì trùng email; Google consent thật phụ thuộc môi trường. |

### API liên quan

- `GET /api/v1/auth/google/callback` (API-037): [google_callback](../../server/app/api/v1/auth.py) (dòng 212)
- `POST /api/v1/auth/google/exchange` (API-038): [exchange_google_login](../../server/app/api/v1/auth.py) (dòng 288)
- `GET /api/v1/auth/google/login` (API-039): [google_login](../../server/app/api/v1/auth.py) (dòng 196)

## UC-006 - Làm mới và kết thúc phiên

| Mục | Nội dung |
|---|---|
| Mục tiêu | Làm mới và kết thúc phiên |
| Tác nhân | Người dùng đã đăng nhập |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có refresh token hoặc phiên access còn hiệu lực tương ứng. |
| Kích hoạt | Access hết hạn hoặc người dùng đăng xuất. |
| Luồng chính | 1. Client dùng refresh token để yêu cầu cặp token mới khi cần.<br>2. Backend tra hash và khóa hàng phiên để xoay token an toàn.<br>3. Các request frontend dùng chung một lượt refresh, retry với token mới.<br>4. Khi đăng xuất, thu hồi phiên đã xác thực và xóa credential cục bộ. |
| Luồng thay thế / ngoại lệ | Refresh đã bị thu hồi/hết hạn: yêu cầu đăng nhập lại.<br>Logout mạng lỗi: client vẫn xóa local credential nhưng cảnh báo chưa xác nhận thu hồi phía server. |
| Hậu điều kiện | Phiên được xoay hoặc kết thúc; không sử dụng lại refresh token đã consume. |
| Quy tắc nghiệp vụ / giới hạn | sid của access JWT phải thuộc user và chưa bị thu hồi.<br>Không đồng nhất xóa token trình duyệt với thu hồi thành công trên server. |

### API liên quan

- `POST /api/v1/auth/logout` (API-041): [logout](../../server/app/api/v1/auth.py) (dòng 440)
- `POST /api/v1/auth/refresh` (API-046): [refresh_token](../../server/app/api/v1/auth.py) (dòng 384)

## UC-007 - Xem hồ sơ và hoạt động tài khoản

| Mục | Nội dung |
|---|---|
| Mục tiêu | Xem hồ sơ và hoạt động tài khoản |
| Tác nhân | Người dùng đã đăng nhập |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên hợp lệ. |
| Kích hoạt | Mở hồ sơ hoặc hoạt động gần đây. |
| Luồng chính | 1. Gọi API hồ sơ hiện tại.<br>2. Máy chủ xác định user từ phiên thay vì ID tùy ý.<br>3. Truy vấn các bản ghi hoạt động còn tồn tại của chính user, giới hạn và sắp theo thời gian.<br>4. Hiển thị hồ sơ và dòng thời gian trả về. |
| Luồng thay thế / ngoại lệ | Phiên không còn hợp lệ: 401.<br>Bản ghi đã xóa hoặc workspace đã mất quyền không xuất hiện đầy đủ trong dòng thời gian. |
| Hậu điều kiện | Người dùng đọc thông tin thuộc phạm vi tài khoản. |
| Quy tắc nghiệp vụ / giới hạn | Đây không phải audit log bất biến hoặc lịch sử mọi lần đăng nhập.<br>Không dùng recent activity để khẳng định đã truy vết mọi thao tác đã xóa. |

### API liên quan

- `GET /api/v1/auth/me` (API-042): [get_current_user_info](../../server/app/api/v1/auth.py) (dòng 599)
- `GET /api/v1/auth/recent-activity` (API-045): [get_recent_account_activity](../../server/app/api/v1/auth.py) (dòng 609)

## UC-008 - Tạo, chọn và xem tổng quan workspace

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tạo, chọn và xem tổng quan workspace |
| Tác nhân | Người dùng đã đăng nhập |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên hợp lệ. |
| Kích hoạt | Mở danh sách hoặc tạo workspace. |
| Luồng chính | 1. Xem các workspace được phép tham gia.<br>2. Gửi tên và thuộc tính khi tạo mới.<br>3. Máy chủ tạo workspace và membership phù hợp trong giao dịch.<br>4. Chọn workspace để đọc chi tiết, tổng quan và học liệu trong phạm vi membership. |
| Luồng thay thế / ngoại lệ | Dữ liệu không hợp lệ: 422; workspace không tồn tại hoặc không có quyền: từ chối.<br>Thống kê chưa có dữ liệu phải hiển thị tình trạng rỗng, không suy thành lỗi provider. |
| Hậu điều kiện | Có workspace mới hoặc workspace hiện có được chọn. |
| Quy tắc nghiệp vụ / giới hạn | Không suy quyền truy cập từ việc biết UUID.<br>Tổng quan chịu scope workspace của request. |

### API liên quan

- `GET /api/v1/workspaces` (API-225): [list_workspaces](../../server/app/api/v1/workspaces.py) (dòng 71)
- `POST /api/v1/workspaces` (API-226): [create_workspace](../../server/app/api/v1/workspaces.py) (dòng 48)
- `GET /api/v1/workspaces/{workspace_id}` (API-228): [get_workspace](../../server/app/api/v1/workspaces.py) (dòng 92)
- `GET /api/v1/workspaces/{workspace_id}/documents` (API-230): [list_workspace_documents](../../server/app/api/v1/workspaces.py) (dòng 465)
- `GET /api/v1/workspaces/{workspace_id}/overview` (API-238): [get_workspace_overview](../../server/app/api/v1/workspaces.py) (dòng 126)

## UC-009 - Quản lý cấu hình và vòng đời workspace

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản lý cấu hình và vòng đời workspace |
| Tác nhân | OWNER; thành viên rời workspace |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Membership còn hiệu lực; người đổi cấu hình/xóa là OWNER. |
| Kích hoạt | Sửa, xóa hoặc rời workspace. |
| Luồng chính | 1. Đọc workspace và quyền hiện tại.<br>2. Gửi yêu cầu đổi cấu hình, xóa hoặc rời workspace.<br>3. Backend khóa hàng workspace và kiểm tra lại quyền sau khi chờ khóa.<br>4. Áp dụng thay đổi rồi cập nhật danh sách workspace trên client. |
| Luồng thay thế / ngoại lệ | EDITOR/VIEWER không được đổi cấu hình hoặc xóa workspace.<br>OWNER không được tự rời bằng API này; cần chuyển quyền theo flow quản trị. |
| Hậu điều kiện | Thay đổi được lưu khi quyền hợp lệ; tài nguyên ngoài scope không bị thay đổi. |
| Quy tắc nghiệp vụ / giới hạn | Global ADMIN và OWNER workspace là hai loại quyền khác nhau.<br>Không tuyên bố signed URL cũ mất hiệu lực ngay sau khi xóa membership. |

### API liên quan

- `DELETE /api/v1/workspaces/{workspace_id}` (API-227): [delete_workspace](../../server/app/api/v1/workspaces.py) (dòng 170)
- `PUT /api/v1/workspaces/{workspace_id}` (API-229): [update_workspace](../../server/app/api/v1/workspaces.py) (dòng 142)
- `POST /api/v1/workspaces/{workspace_id}/leave` (API-233): [leave_workspace](../../server/app/api/v1/workspaces.py) (dòng 186)

## UC-010 - Quản lý thành viên và vai trò workspace

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản lý thành viên và vai trò workspace |
| Tác nhân | OWNER |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Đang là OWNER của workspace. |
| Kích hoạt | Mở danh sách thành viên và thêm/sửa/xóa membership. |
| Luồng chính | 1. Đọc danh sách thành viên.<br>2. Nhập email chuẩn hóa hoặc chọn membership cần thay đổi.<br>3. Máy chủ khóa workspace và kiểm tra lại OWNER trước khi ghi.<br>4. Thêm thành viên, đổi vai trò hoặc gỡ membership, rồi trả danh sách cập nhật. |
| Luồng thay thế / ngoại lệ | Thêm đồng thời cùng thành viên: một thành công, yêu cầu trùng trả 409 có kiểm soát.<br>Không có membership: 404; không tự hạ quyền hoặc xóa OWNER qua flow thông thường. |
| Hậu điều kiện | Membership phản ánh thao tác hợp lệ. |
| Quy tắc nghiệp vụ / giới hạn | Khóa workspace dùng chung với chuyển ownership quản trị.<br>Không khẳng định mọi job đang chạy dừng tức thì sau thu hồi membership. |

### API liên quan

- `GET /api/v1/workspaces/{workspace_id}/members` (API-234): [list_members](../../server/app/api/v1/workspaces.py) (dòng 304)
- `POST /api/v1/workspaces/{workspace_id}/members` (API-235): [add_member](../../server/app/api/v1/workspaces.py) (dòng 204)
- `DELETE /api/v1/workspaces/{workspace_id}/members/{user_id}` (API-236): [remove_member](../../server/app/api/v1/workspaces.py) (dòng 245)
- `PUT /api/v1/workspaces/{workspace_id}/members/{user_id}` (API-237): [update_member_role](../../server/app/api/v1/workspaces.py) (dòng 262)

## UC-011 - Tải tệp và xác nhận presigned upload

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tải tệp và xác nhận presigned upload |
| Tác nhân | OWNER / EDITOR trong workspace |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền ghi học liệu; loại và kích thước tệp được admission chấp nhận. |
| Kích hoạt | Chọn tệp tải trực tiếp hoặc tải qua presigned URL. |
| Luồng chính | 1. Gửi multipart hoặc xin URL ký rồi tải object lên kho.<br>2. Máy chủ kiểm tra workspace, loại tệp, dung lượng và điều kiện chống trùng.<br>3. Với presigned upload, gửi confirm để xác nhận object và tạo version/job theo pipeline chuẩn.<br>4. Worker trích xuất, chia chunk và lập chỉ mục; UI theo dõi trạng thái thay vì coi HTTP upload là READY. |
| Luồng thay thế / ngoại lệ | File trùng được trả lỗi nghiệp vụ dễ đọc; không xuất thô JSON lỗi ra thông báo.<br>Object thiếu/sai metadata hoặc tệp không hỗ trợ: từ chối; job lỗi không được đánh READY giả. |
| Hậu điều kiện | Tệp/version/job hợp lệ được lưu hoặc không tạo kết quả thành công giả. |
| Quy tắc nghiệp vụ / giới hạn | Video upload trực tiếp bị giới hạn theo admission hiện hành; không suy hỗ trợ từ phần mở rộng.<br>Không công bố đầy đủ embedding/index khi mới nhận upload; số embedding phải khớp chunk. |

### API liên quan

- `POST /api/v1/documents/upload` (API-101): [upload_document](../../server/app/api/v1/documents.py) (dòng 36)
- `POST /api/v1/documents/{document_id}/presigned-confirm` (API-108): [confirm_presigned_upload_url](../../server/app/api/v1/documents.py) (dòng 175)
- `POST /api/v1/workspaces/{workspace_id}/documents/presigned-upload` (API-231): [create_presigned_upload_url](../../server/app/api/v1/workspaces.py) (dòng 335)
- `POST /api/v1/workspaces/{workspace_id}/documents/upload` (API-232): [upload_document_to_workspace](../../server/app/api/v1/workspaces.py) (dòng 379)

## UC-012 - Nhập học liệu từ URL

| Mục | Nội dung |
|---|---|
| Mục tiêu | Nhập học liệu từ URL |
| Tác nhân | OWNER / EDITOR |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền ghi workspace; URL hợp lệ theo policy. |
| Kích hoạt | Dán URL vào chức năng nhập học liệu. |
| Luồng chính | 1. Gửi URL cùng workspace và thông tin nguồn.<br>2. Máy chủ kiểm tra scheme/host/IP và điều kiện SSRF, kể cả redirect.<br>3. Tải hoặc trích nội dung qua đường xử lý được hỗ trợ.<br>4. Tạo học liệu và job lập chỉ mục, trả trạng thái để theo dõi. |
| Luồng thay thế / ngoại lệ | URL mạng nội bộ, đích không an toàn hoặc redirect không hợp lệ: từ chối.<br>Nguồn không tải được, transcript không có hoặc định dạng không hỗ trợ: báo lỗi có kiểm soát. |
| Hậu điều kiện | Học liệu từ URL được đưa vào pipeline được phép. |
| Quy tắc nghiệp vụ / giới hạn | Nguồn YouTube dựa vào transcript không đồng nghĩa đã xử lý toàn bộ khung hình video.<br>Không coi URL nhập được là bằng chứng đã có mọi modality. |

### API liên quan

- `POST /api/v1/documents/upload-url` (API-102): [upload_from_url](../../server/app/api/v1/documents.py) (dòng 74)

## UC-013 - Duyệt kho, đọc và tải học liệu

| Mục | Nội dung |
|---|---|
| Mục tiêu | Duyệt kho, đọc và tải học liệu |
| Tác nhân | Thành viên workspace |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Còn membership và quyền đọc tài liệu. |
| Kích hoạt | Mở kho hoặc chọn một tài liệu. |
| Luồng chính | 1. Liệt kê và lọc học liệu trong workspace.<br>2. Chọn tài liệu để lấy metadata, phiên bản và khả năng chỉ mục.<br>3. Đọc nội dung/chunk hoặc mở tệp theo kiểu dữ liệu; bảng tính giữ cấu trúc hàng/cột ở UI.<br>4. Tải tệp gốc nếu người dùng yêu cầu và còn quyền. |
| Luồng thay thế / ngoại lệ | Tài liệu chưa sẵn sàng: hiển thị trạng thái, không giả có nội dung.<br>Tài liệu mất quyền, đã xóa hoặc object không tồn tại: trả lỗi thay vì lộ nội dung ngoài workspace. |
| Hậu điều kiện | Người dùng đọc hoặc tải nguồn được phép; không sửa học liệu. |
| Quy tắc nghiệp vụ / giới hạn | Chunk metadata/capabilities phản ánh dữ liệu thực đã xử lý.<br>GET nội dung không tự chứng minh native visual retrieval đã thành công. |

### API liên quan

- `GET /api/v1/documents` (API-100): [list_documents](../../server/app/api/v1/documents.py) (dòng 111)
- `GET /api/v1/documents/{document_id}` (API-104): [get_document](../../server/app/api/v1/documents.py) (dòng 151)
- `GET /api/v1/documents/{document_id}/chunks` (API-106): [get_document_chunks](../../server/app/api/v1/documents.py) (dòng 329)
- `GET /api/v1/documents/{document_id}/download` (API-107): [download_document](../../server/app/api/v1/documents.py) (dòng 443)
- `GET /api/v1/documents/{document_id}/text` (API-112): [get_document_text](../../server/app/api/v1/documents.py) (dòng 348)
- `GET /api/v1/documents/{document_id}/versions` (API-113): [get_document_versions](../../server/app/api/v1/documents.py) (dòng 311)

## UC-014 - Lưu trữ, khôi phục và xóa học liệu

| Mục | Nội dung |
|---|---|
| Mục tiêu | Lưu trữ, khôi phục và xóa học liệu |
| Tác nhân | Người có quyền ghi học liệu |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Học liệu thuộc workspace được phép quản lý. |
| Kích hoạt | Chọn archive, restore hoặc delete. |
| Luồng chính | 1. Xác định học liệu và trạng thái hiện tại.<br>2. Gửi thao tác vòng đời phù hợp.<br>3. Backend kiểm tra quyền và thực hiện thay đổi cùng xử lý dữ liệu liên quan theo service.<br>4. Client làm mới danh sách, bộ lọc và lựa chọn nguồn Chat/Study. |
| Luồng thay thế / ngoại lệ | Không có quyền hoặc học liệu không tồn tại: từ chối.<br>Dữ liệu index/kho object phụ thuộc tác vụ dọn của hệ thống; lỗi phải được báo, không tự kết luận đã xóa mọi bản sao. |
| Hậu điều kiện | Trạng thái học liệu thay đổi theo kết quả giao dịch. |
| Quy tắc nghiệp vụ / giới hạn | Archive khác xóa vĩnh viễn.<br>Không dùng tài liệu đã bị loại khỏi scope để tạo citation mới. |

### API liên quan

- `DELETE /api/v1/documents/{document_id}` (API-103): [delete_document](../../server/app/api/v1/documents.py) (dòng 218)
- `POST /api/v1/documents/{document_id}/archive` (API-105): [archive_document](../../server/app/api/v1/documents.py) (dòng 236)
- `POST /api/v1/documents/{document_id}/restore` (API-110): [restore_document](../../server/app/api/v1/documents.py) (dòng 254)

## UC-015 - Lập chỉ mục lại và làm giàu đa phương thức

| Mục | Nội dung |
|---|---|
| Mục tiêu | Lập chỉ mục lại và làm giàu đa phương thức |
| Tác nhân | Người có quyền ghi; worker xử lý |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Tệp/version hợp lệ và tồn tại; dịch vụ xử lý cần thiết hoạt động. |
| Kích hoạt | Yêu cầu reindex hoặc retry enrichment. |
| Luồng chính | 1. Người dùng gửi yêu cầu theo document/version hiện hành.<br>2. Service kiểm tra quyền, trạng thái và chống xử lý trùng rồi xếp job.<br>3. Worker tạo chunk/embedding và dữ liệu bảng/ảnh/provenance theo loại nguồn.<br>4. Chỉ công bố index/enrichment khi qua điều kiện nhất quán; lưu lỗi khi không đạt. |
| Luồng thay thế / ngoại lệ | Thiếu embedding, parser lỗi hoặc dữ liệu rỗng: fail-closed thay vì READY sai.<br>Graph/model phụ trợ không khả dụng: thể hiện degraded/pending/failed theo capability, không coi là đủ mọi modality. |
| Hậu điều kiện | Index/capability mới được công bố khi hợp lệ; job lỗi có thông tin để thử lại. |
| Quy tắc nghiệp vụ / giới hạn | OCR, embedding, rerank là tool/service, không phải bốn Agent độc lập.<br>Native modality và text extraction là các đường khác nhau; không bảo đảm mọi câu hỏi đều chọn đúng modality. |

### API liên quan

- `POST /api/v1/documents/{document_id}/reindex` (API-109): [reindex_document](../../server/app/api/v1/documents.py) (dòng 272)
- `POST /api/v1/documents/{document_id}/retry-enrichment` (API-111): [retry_document_enrichment](../../server/app/api/v1/documents.py) (dòng 292)

## UC-016 - Tổ chức danh mục học liệu

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tổ chức danh mục học liệu |
| Tác nhân | Thành viên có quyền tương ứng |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có workspace và quyền đọc/ghi theo thao tác. |
| Kích hoạt | Mở hoặc chỉnh danh mục. |
| Luồng chính | 1. Liệt kê các danh mục.<br>2. Tạo/sửa/xóa danh mục hoặc gán tài liệu vào danh mục.<br>3. Nếu chọn phân loại/tóm tắt AI, máy chủ dùng nguồn và provider theo cấu hình.<br>4. Lưu kết quả và làm mới danh mục/tài liệu liên quan. |
| Luồng thay thế / ngoại lệ | Danh mục/tài liệu khác workspace hoặc không có quyền: từ chối.<br>AI thất bại: báo lỗi của thao tác, không nhận là đã phân loại/tóm tắt thành công. |
| Hậu điều kiện | Cấu trúc phân loại được cập nhật trong scope. |
| Quy tắc nghiệp vụ / giới hạn | Danh mục không thay thế ACL của tài liệu.<br>Lỗi provider không được biến thành số liệu thống kê giả. |

### API liên quan

- `POST /api/v1/categories/documents/{document_id}/categorize` (API-048): [categorize_document](../../server/app/api/v1/categories.py) (dòng 277)
- `PUT /api/v1/categories/documents/{document_id}/category` (API-049): [set_document_category](../../server/app/api/v1/categories.py) (dòng 335)
- `DELETE /api/v1/categories/{category_id}` (API-050): [delete_category](../../server/app/api/v1/categories.py) (dòng 235)
- `PUT /api/v1/categories/{category_id}` (API-051): [update_category](../../server/app/api/v1/categories.py) (dòng 178)
- `POST /api/v1/categories/{category_id}/refresh-summary` (API-052): [refresh_category_summary](../../server/app/api/v1/categories.py) (dòng 255)
- `GET /api/v1/categories/{workspace_id}` (API-053): [list_categories](../../server/app/api/v1/categories.py) (dòng 87)
- `POST /api/v1/categories/{workspace_id}` (API-054): [create_category](../../server/app/api/v1/categories.py) (dòng 135)

## UC-017 - Quản lý hội thoại và ghi chú

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản lý hội thoại và ghi chú |
| Tác nhân | Thành viên workspace |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có membership workspace. |
| Kích hoạt | Mở danh sách hoặc thực hiện thao tác hội thoại. |
| Luồng chính | 1. Tạo hội thoại hoặc đọc danh sách phân trang.<br>2. Mở chi tiết, lịch sử, thống kê hoặc ảnh workspace.<br>3. Đổi tiêu đề, ghi chú, ghim/lưu trữ theo nhu cầu.<br>4. Xóa một/nhiều hội thoại rồi revalidate danh sách đang hoạt động và lưu trữ. |
| Luồng thay thế / ngoại lệ | Bulk delete chỉ nhận tối đa số lượng schema cho phép; kiểm ACL toàn bộ yêu cầu.<br>Hội thoại không tồn tại hoặc mất quyền: từ chối; danh sách không được cộng trùng qua các trang. |
| Hậu điều kiện | Metadata và danh sách hội thoại đồng bộ với server. |
| Quy tắc nghiệp vụ / giới hạn | Server trả total thực; UI không coi trang đầu là toàn bộ dữ liệu.<br>Xóa nhiều hội thoại không được bỏ kiểm workspace của từng ID. |

### API liên quan

- `POST /api/v1/chat/conversations/bulk-delete` (API-055): [bulk_delete_conversations](../../server/app/api/v1/chat.py) (dòng 645)
- `DELETE /api/v1/chat/conversations/{conversation_id}` (API-056): [delete_conversation](../../server/app/api/v1/chat.py) (dòng 687)
- `GET /api/v1/chat/conversations/{conversation_id}` (API-057): [get_conversation](../../server/app/api/v1/chat.py) (dòng 476)
- `PUT /api/v1/chat/conversations/{conversation_id}` (API-058): [update_conversation](../../server/app/api/v1/chat.py) (dòng 520)
- `PUT /api/v1/chat/conversations/{conversation_id}/archive` (API-059): [toggle_archive_conversation](../../server/app/api/v1/chat.py) (dòng 762)
- `GET /api/v1/chat/conversations/{conversation_id}/messages` (API-060): [get_messages](../../server/app/api/v1/chat.py) (dòng 854)
- `PUT /api/v1/chat/conversations/{conversation_id}/note` (API-063): [update_conversation_note](../../server/app/api/v1/chat.py) (dòng 806)
- `PUT /api/v1/chat/conversations/{conversation_id}/pin` (API-064): [toggle_pin_conversation](../../server/app/api/v1/chat.py) (dòng 718)
- `GET /api/v1/chat/conversations/{conversation_id}/stats` (API-065): [get_conversation_stats](../../server/app/api/v1/chat.py) (dòng 1816)
- `GET /api/v1/chat/workspace/{workspace_id}/images` (API-068): [get_workspace_images](../../server/app/api/v1/chat.py) (dòng 1749)
- `GET /api/v1/chat/workspaces/{workspace_id}/conversations` (API-069): [list_conversations](../../server/app/api/v1/chat.py) (dòng 409)
- `POST /api/v1/chat/workspaces/{workspace_id}/conversations` (API-070): [create_conversation](../../server/app/api/v1/chat.py) (dòng 370)

## UC-018 - Hỏi đáp và theo dõi câu trả lời Chat

| Mục | Nội dung |
|---|---|
| Mục tiêu | Hỏi đáp và theo dõi câu trả lời Chat |
| Tác nhân | Thành viên workspace; provider AI |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có hội thoại, nguồn và model hợp lệ; còn quyền workspace. |
| Kích hoạt | Gửi câu hỏi bằng giao diện streaming hoặc buffered. |
| Luồng chính | 1. Client gửi câu hỏi, conversation, nguồn chọn và model; một luồng Chat kết hợp.<br>2. Backend kiểm quyền, rate limit, lock hội thoại/dedup, guardrails và PII.<br>3. Router chọn đường trả lời phù hợp: xã giao/công cụ, RAG, AI trực tiếp, ảnh hoặc Agent.<br>4. Stream token/citation/metadata và các thay thế hợp lệ; lưu message rồi phát SAVED/DONE.<br>5. Client đồng bộ lại message theo ID đã lưu và trạng thái terminal thực. |
| Luồng thay thế / ngoại lệ | Guardrail bị chặn hoặc checker lỗi fail-closed: không gọi downstream AI bằng query gốc.<br>Provider lỗi trước token có thể fallback theo policy; sau token không âm thầm đổi model.<br>SSE lỗi sau HTTP 200 phải đọc event lỗi; DONE không tự có nghĩa Agent accepted. |
| Hậu điều kiện | Có câu trả lời được lưu đúng hoặc lỗi có kiểm soát; không thêm hai USER bubble cho một request trùng. |
| Quy tắc nghiệp vụ / giới hạn | Chat thống nhất giữ source scope, claim về học liệu cần nguồn; không giả citation khi thiếu bằng chứng.<br>Không còn selector mode nguồn; recent history/summary và approved memory giữ ngữ cảnh, tạo ảnh cần bật cờ.<br>Hybrid được phối hợp AI và nguồn; không bịa citation hoặc gán thiếu bằng chứng thành kết luận chắc chắn. |

### API liên quan

- `POST /api/v1/chat/conversations/{conversation_id}/messages` (API-061): [send_message](../../server/app/api/v1/chat.py) (dòng 1432)
- `POST /api/v1/chat/stream` (API-067): [stream_query](../../server/app/api/v1/chat.py) (dòng 1599)

## UC-019 - Sửa câu hỏi và thay thế nhánh hội thoại

| Mục | Nội dung |
|---|---|
| Mục tiêu | Sửa câu hỏi và thay thế nhánh hội thoại |
| Tác nhân | Người dùng có quyền sửa tin nhắn USER |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có tin nhắn USER đích và nhánh hội thoại còn nguyên tại lúc bắt đầu. |
| Kích hoạt | Sửa hoặc xử lý lại câu hỏi trước đó. |
| Luồng chính | 1. Server kiểm quyền, lấy lock hội thoại dùng chung với Send và ghi nhận nhánh hiện hành.<br>2. Sinh câu trả lời với lịch sử trước tin nhắn đích, không lấy summary/memory từ tương lai cũ.<br>3. Stage kết quả và các side effect học tập; giữ SAVED cho tới trạng thái terminal thành công.<br>4. Trong giao dịch cuối, kiểm tra nhánh, cập nhật USER, thay nhánh cũ và commit kết quả; sau commit mới dispatch Study đã stage. |
| Luồng thay thế / ngoại lệ | ERROR, FAILED, disconnect hoặc branch conflict: rollback, giữ nhánh cũ; không publish Study job đã stage.<br>Edit/Send đồng thời phải chịu cơ chế serialization/conflict; không ghép assistant của hai nhánh. |
| Hậu điều kiện | Nhánh thay thế nguyên tử khi thành công; khi lỗi nội dung và nhánh cũ còn nguyên. |
| Quy tắc nghiệp vụ / giới hạn | Không coi mọi DONE là thành công; kiểm terminal Agent.<br>Không commit assistant riêng ở cache/guardrail/sanitizer trong edit; không có artifact chạy mồ côi từ edit lỗi. |

### API liên quan

- `PUT /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit` (API-062): [edit_message_and_reprocess](../../server/app/api/v1/chat.py) (dòng 1040)

## UC-020 - Kiểm tra trích dẫn và tìm lịch sử trò chuyện

| Mục | Nội dung |
|---|---|
| Mục tiêu | Kiểm tra trích dẫn và tìm lịch sử trò chuyện |
| Tác nhân | Thành viên workspace |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền đọc tin nhắn/nguồn tương ứng. |
| Kích hoạt | Bấm citation hoặc tìm tin nhắn. |
| Luồng chính | 1. Tìm từ khóa trong phạm vi workspace hoặc chọn marker nguồn.<br>2. Lấy danh sách citation thật của message.<br>3. UI ánh xạ marker theo định danh chunk và thứ tự hiển thị; mở nguồn/provenance tương ứng.<br>4. Người dùng đối chiếu nội dung đã trả lời với đoạn trích. |
| Luồng thay thế / ngoại lệ | Chunk không tồn tại hoặc không được phép: không tạo source giả.<br>Nguồn không được final answer trích có thể bị gỡ sau correction; UI phải cập nhật chứ không giữ nguồn cũ thừa. |
| Hậu điều kiện | Truy xuất được nguồn thật trong scope hoặc thông báo giới hạn. |
| Quy tắc nghiệp vụ / giới hạn | DB provenance của metadata tool không giả thành numbered Chunk citation.<br>Có citation không tự chứng minh mọi claim semantic đều đúng. |

### API liên quan

- `GET /api/v1/chat/messages/{message_id}/citations` (API-066): [get_message_citations](../../server/app/api/v1/chat.py) (dòng 970)
- `GET /api/v1/chat/workspaces/{workspace_id}/search-messages` (API-071): [search_workspace_messages](../../server/app/api/v1/chat.py) (dòng 1863)

## UC-021 - Theo dõi tiến trình và kiểm chứng đa tác tử

| Mục | Nội dung |
|---|---|
| Mục tiêu | Theo dõi tiến trình và kiểm chứng đa tác tử |
| Tác nhân | Chủ Agent Run còn membership |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có Agent Run thuộc người dùng và workspace còn truy cập được. |
| Kích hoạt | Mở trace hoặc tải lại tiến trình. |
| Luồng chính | 1. Lấy trạng thái run cùng plan, budget và provenance.<br>2. Đọc steps và events sau sequence đã nhận để dựng tiến trình không trùng.<br>3. Đọc verification/decision và recommendation đã được phép công bố.<br>4. UI hiển thị từng bước có ý nghĩa, phân biệt completed/refused/failed và kết quả đã lưu. |
| Luồng thay thế / ngoại lệ | User khác cùng workspace biết run ID vẫn không được đọc dữ liệu học tập cá nhân.<br>Chưa đủ bằng chứng: trả phần có căn cứ cùng giới hạn theo policy; lỗi thực thi không được giả là controlled refusal. |
| Hậu điều kiện | Trace được dựng từ dữ liệu persisted trong scope. |
| Quy tắc nghiệp vụ / giới hạn | Coordinator, Evidence, Learning Decision có điều kiện và Critic chạy theo budget, không lưu chain-of-thought.<br>Durable recovery dùng lease/checkpoint và ngân sách; không tự suy exactly-once mọi API bên ngoài.<br>Điểm quyết định là heuristic, không phải xác suất thành công đã hiệu chuẩn. |

### API liên quan

- `GET /api/v1/agent-runs/{run_id}` (API-017): [get_agent_run](../../server/app/api/v1/agent_runs.py) (dòng 131)
- `GET /api/v1/agent-runs/{run_id}/decisions` (API-020): [get_agent_run_decisions](../../server/app/api/v1/agent_runs.py) (dòng 178)
- `GET /api/v1/agent-runs/{run_id}/events` (API-021): [get_agent_run_events](../../server/app/api/v1/agent_runs.py) (dòng 155)
- `GET /api/v1/agent-runs/{run_id}/recommendations` (API-022): [get_agent_run_recommendations](../../server/app/api/v1/agent_runs.py) (dòng 193)
- `GET /api/v1/agent-runs/{run_id}/steps` (API-023): [get_agent_run_steps](../../server/app/api/v1/agent_runs.py) (dòng 140)

## UC-022 - Phê duyệt hành động học tập do Agent đề xuất

| Mục | Nội dung |
|---|---|
| Mục tiêu | Phê duyệt hành động học tập do Agent đề xuất |
| Tác nhân | Chủ yêu cầu phê duyệt |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có approval pending hợp lệ, recommendation đã qua gate và membership còn hiệu lực. |
| Kích hoạt | Chấp thuận hoặc từ chối đề xuất. |
| Luồng chính | 1. Người dùng đọc action, lý do, nguồn và lựa chọn thay thế.<br>2. Gửi quyết định với ID approval.<br>3. Backend khóa/kiểm owner, membership và trạng thái; chống resolve lặp.<br>4. Ghi quyết định và thực hiện/xếp tác vụ được cho phép nếu được chấp thuận. |
| Luồng thay thế / ngoại lệ | Approval đã resolve: xử lý idempotent/conflict theo hợp đồng; không tạo nhiều tác vụ.<br>Từ chối hoặc mất membership: không chạy hành động; chưa đủ bằng chứng không được publish approval như accepted. |
| Hậu điều kiện | Approval có quyết định terminal và side effect được giới hạn. |
| Quy tắc nghiệp vụ / giới hạn | Không lưu kế hoạch dài hạn trước phê duyệt khi policy/manual yêu cầu.<br>ADMIN không mặc định bỏ owner ACL của dữ liệu học tập cá nhân. |

### API liên quan

- `GET /api/v1/agent-runs/{run_id}/approvals` (API-018): [get_agent_run_approvals](../../server/app/api/v1/agent_runs.py) (dòng 208)
- `POST /api/v1/agent-runs/{run_id}/approvals/{approval_id}` (API-019): [resolve_agent_approval](../../server/app/api/v1/agent_runs.py) (dòng 226)

## UC-023 - Khám phá model và chọn Auto hoặc thủ công

| Mục | Nội dung |
|---|---|
| Mục tiêu | Khám phá model và chọn Auto hoặc thủ công |
| Tác nhân | Người dùng đã đăng nhập |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có cấu hình nguồn AI hoặc muốn xem catalog. |
| Kích hoạt | Mở bộ chọn model hoặc chọn Auto. |
| Luồng chính | 1. Lấy catalog và lọc theo provider/tính năng/trạng thái.<br>2. Đọc model ID thực, source và trạng thái xác minh/quota được biết.<br>3. Khi Auto, hệ thống phân tích task/độ khó, lọc điều kiện và chọn ứng viên theo routing hiện hành.<br>4. Khi thủ công, gọi đúng model đã ánh xạ theo policy của workflow. |
| Luồng thay thế / ngoại lệ | Key hợp lệ hoặc quota còn không tự bảo đảm quyền gọi từng model.<br>Chưa xác minh không được ghi Sẵn sàng như một lượt gọi đã thành công; model hết quota/không hỗ trợ bị loại theo policy. |
| Hậu điều kiện | Người dùng có lựa chọn model rõ nguồn và trạng thái; Auto có lý do routing. |
| Quy tắc nghiệp vụ / giới hạn | Không hiển thị heuristic Fit như benchmark chất lượng đã kiểm chứng.<br>Scoring CloudCode không đồng nghĩa đã xếp hạng động toàn bộ provider.<br>Không đổi model sau khi đã stream nội dung; Chat thủ công không tự chuyển model khác. |

### API liên quan

- `GET /api/v1/models` (API-153): [list_all_models](../../server/app/api/v1/models.py) (dòng 268)
- `GET /api/v1/models/available` (API-154): [list_available_models](../../server/app/api/v1/models.py) (dòng 459)
- `GET /api/v1/models/by-provider/{provider}` (API-155): [list_models_by_provider](../../server/app/api/v1/models.py) (dòng 470)
- `GET /api/v1/models/by-type/{model_type}` (API-156): [list_models_by_type](../../server/app/api/v1/models.py) (dòng 482)

## UC-024 - Cấu hình và kiểm tra API key cá nhân

| Mục | Nội dung |
|---|---|
| Mục tiêu | Cấu hình và kiểm tra API key cá nhân |
| Tác nhân | Người dùng đã đăng nhập |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có credential provider phù hợp. |
| Kích hoạt | Thêm, cập nhật, kiểm tra hoặc xóa API key. |
| Luồng chính | 1. Đọc danh sách nguồn đã cấu hình với bí mật được che.<br>2. Gửi credential mới hoặc yêu cầu xóa theo provider.<br>3. Service lưu credential theo user, làm mất hiệu lực cache cấu hình liên quan.<br>4. Kiểm tra provider rồi client revalidate key/model/status và thống kê liên quan. |
| Luồng thay thế / ngoại lệ | Sai key/thiếu cấu hình: báo trạng thái không dùng được.<br>403, 429, billing hoặc model không hỗ trợ phải phân loại đúng; không biến mọi lỗi thành invalid key. |
| Hậu điều kiện | Nguồn cấu hình được cập nhật và UI phản ánh dữ liệu server. |
| Quy tắc nghiệp vụ / giới hạn | Không đưa full key vào response/log/docs.<br>Kiểm tra key/catalog không thay thế live inference của từng model; không suy quota 100% khi không có dữ liệu. |

### API liên quan

- `GET /api/v1/apikeys` (API-031): [get_api_keys](../../server/app/api/v1/apikeys.py) (dòng 47)
- `POST /api/v1/apikeys` (API-032): [save_api_key](../../server/app/api/v1/apikeys.py) (dòng 76)
- `DELETE /api/v1/apikeys/{provider}` (API-033): [delete_api_key](../../server/app/api/v1/apikeys.py) (dòng 97)
- `POST /api/v1/apikeys/{provider}/test` (API-034): [test_api_key](../../server/app/api/v1/apikeys.py) (dòng 108)

## UC-025 - Liên kết tài khoản CloudCode qua OAuth

| Mục | Nội dung |
|---|---|
| Mục tiêu | Liên kết tài khoản CloudCode qua OAuth |
| Tác nhân | Người dùng; Google OAuth |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên ứng dụng và cấu hình OAuth hợp lệ. |
| Kích hoạt | Chọn thêm tài khoản CloudCode qua Google. |
| Luồng chính | 1. Khởi tạo phiên OAuth hoặc lấy URL có state theo flow được hỗ trợ.<br>2. Người dùng đăng nhập/đồng ý trên Google; callback được xử lý bởi backend.<br>3. Backend xác minh danh tính và liên kết credential với quyền truy cập đúng chủ thể.<br>4. Client poll trạng thái, hoàn tất liên kết rồi làm mới danh sách account/model/quota; cho phép hủy phiên chờ. |
| Luồng thay thế / ngoại lệ | Người dùng hủy, state hết hạn hoặc thiếu cấu hình: không tạo account thành công giả.<br>Trùng email không đủ quyền chiếm credential; quyền chia sẻ phải theo danh tính/grant hợp lệ. |
| Hậu điều kiện | Tài khoản được liên kết đúng chủ thể khi OAuth hoàn tất. |
| Quy tắc nghiệp vụ / giới hạn | Đây là /cloudcode/oauth/*, khác legacy /oauth/*.<br>Đăng nhập bằng Google chủ account có thể nhận quyền theo danh tính đã xác minh, không chỉ theo địa chỉ email tự khai. |

### API liên quan

- `GET /api/v1/cloudcode/oauth/browser-callback` (API-083): [browser_oauth_callback](../../server/app/api/v1/cloudcode.py) (dòng 252)
- `POST /api/v1/cloudcode/oauth/callback` (API-084): [oauth_callback](../../server/app/api/v1/cloudcode.py) (dòng 509)
- `POST /api/v1/cloudcode/oauth/cancel` (API-085): [cancel_oauth](../../server/app/api/v1/cloudcode.py) (dòng 457)
- `POST /api/v1/cloudcode/oauth/start` (API-086): [start_oauth](../../server/app/api/v1/cloudcode.py) (dòng 209)
- `GET /api/v1/cloudcode/oauth/status/{session_id}` (API-087): [check_oauth_status](../../server/app/api/v1/cloudcode.py) (dòng 437)
- `GET /api/v1/cloudcode/oauth/url` (API-088): [get_oauth_url](../../server/app/api/v1/cloudcode.py) (dòng 478)

## UC-026 - Quản lý tài khoản và quyền chia sẻ CloudCode

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản lý tài khoản và quyền chia sẻ CloudCode |
| Tác nhân | Người dùng có quyền trên account |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có tài khoản CloudCode hoặc credential được phép nạp. |
| Kích hoạt | Thêm, làm mới, đặt mặc định, gỡ hoặc thu hồi chia sẻ. |
| Luồng chính | 1. Xem các tài khoản và chi tiết thuộc phạm vi được phép.<br>2. Thêm cấu hình/refresh token qua flow hỗ trợ hoặc cập nhật account hiện có.<br>3. Làm mới một/nhiều account, nạp lại manager và đọc model/quota/statistics.<br>4. Đặt mặc định, gỡ liên kết hoặc thu hồi chia sẻ rồi revalidate UI và routing cache. |
| Luồng thay thế / ngoại lệ | Credential hỏng/không có quyền/nguồn từ chối: ghi trạng thái đúng, không cho user khác ghi đè.<br>Hết quota tạm thời khác account bị cấm; không tự xóa account vì một lỗi transient. |
| Hậu điều kiện | Danh sách account, grants và cấu hình routing phản ánh thao tác hợp lệ. |
| Quy tắc nghiệp vụ / giới hạn | Quota là hạn mức nguồn cung cấp, không phải điểm chất lượng model.<br>Không lộ refresh/access token cho người không có quyền. |

### API liên quan

- `GET /api/v1/cloudcode/accounts` (API-072): [list_accounts](../../server/app/api/v1/cloudcode.py) (dòng 587)
- `POST /api/v1/cloudcode/accounts` (API-073): [add_account](../../server/app/api/v1/cloudcode.py) (dòng 653)
- `POST /api/v1/cloudcode/accounts/refresh-all` (API-074): [refresh_all_accounts](../../server/app/api/v1/cloudcode.py) (dòng 844)
- `POST /api/v1/cloudcode/accounts/refresh-token` (API-075): [add_account_from_refresh_token](../../server/app/api/v1/cloudcode.py) (dòng 551)
- `DELETE /api/v1/cloudcode/accounts/{account_id}` (API-076): [remove_account](../../server/app/api/v1/cloudcode.py) (dòng 702)
- `POST /api/v1/cloudcode/accounts/{account_id}/default` (API-077): [set_default_account](../../server/app/api/v1/cloudcode.py) (dòng 723)
- `GET /api/v1/cloudcode/accounts/{account_id}/details` (API-078): [get_account_details](../../server/app/api/v1/cloudcode.py) (dòng 762)
- `POST /api/v1/cloudcode/accounts/{account_id}/refresh` (API-079): [refresh_account](../../server/app/api/v1/cloudcode.py) (dòng 736)
- `POST /api/v1/cloudcode/accounts/{account_id}/revoke-sharing` (API-080): [revoke_account_sharing](../../server/app/api/v1/cloudcode.py) (dòng 716)
- `GET /api/v1/cloudcode/models` (API-082): [list_available_models](../../server/app/api/v1/cloudcode.py) (dòng 993)
- `POST /api/v1/cloudcode/reload` (API-089): [reload_accounts](../../server/app/api/v1/cloudcode.py) (dòng 1060)
- `GET /api/v1/cloudcode/statistics` (API-090): [get_statistics](../../server/app/api/v1/cloudcode.py) (dòng 880)

## UC-027 - Quản lý trạng thái provider và sinh nội dung trực tiếp

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản lý trạng thái provider và sinh nội dung trực tiếp |
| Tác nhân | Người dùng có quyền tương ứng |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có credential/account phù hợp; API được bảo vệ theo dependency. |
| Kích hoạt | Xem provider hoặc gửi yêu cầu sinh nội dung trực tiếp. |
| Luồng chính | 1. Đọc thống kê provider và danh sách account trong scope.<br>2. Bật/tắt account được phép quản lý hoặc xem catalog CloudCode.<br>3. Gửi generate request với model và tham số hợp lệ nếu cần kiểm tra/gọi trực tiếp.<br>4. Manager áp dụng chọn account, deadline, cooldown/fallback và ghi telemetry theo policy. |
| Luồng thay thế / ngoại lệ | 403 subscription: loại cặp account/model không có quyền; 429: backoff theo quota/cooldown.<br>Không có provider đủ điều kiện: trả lỗi, không gắn kết quả của model khác như model đã chọn. |
| Hậu điều kiện | Có phản hồi hoặc lỗi được phân loại; trạng thái account cập nhật theo thao tác. |
| Quy tắc nghiệp vụ / giới hạn | Gọi trực tiếp generate không đồng nghĩa đã chạy Chat RAG/Agent hoặc lưu conversation.<br>Lọc quyền/quota trước gọi; retry phải bị chặn bởi ngân sách. |

### API liên quan

- `POST /api/v1/cloudcode/generate` (API-081): [generate_content](../../server/app/api/v1/cloudcode.py) (dòng 945)
- `GET /api/v1/providers/accounts` (API-165): [list_provider_accounts](../../server/app/api/v1/providers.py) (dòng 82)
- `POST /api/v1/providers/accounts/{provider}/{index}/disable` (API-166): [disable_account](../../server/app/api/v1/providers.py) (dòng 132)
- `POST /api/v1/providers/accounts/{provider}/{index}/enable` (API-167): [enable_account](../../server/app/api/v1/providers.py) (dòng 101)
- `GET /api/v1/providers/cloudcode/accounts` (API-168): [list_cloudcode_accounts](../../server/app/api/v1/providers.py) (dòng 164)
- `GET /api/v1/providers/cloudcode/models` (API-169): [get_cloudcode_available_models](../../server/app/api/v1/providers.py) (dòng 217)
- `GET /api/v1/providers/cloudcode/stats` (API-170): [get_cloudcode_statistics](../../server/app/api/v1/providers.py) (dòng 201)
- `GET /api/v1/providers/stats` (API-171): [get_provider_statistics](../../server/app/api/v1/providers.py) (dòng 65)

## UC-028 - Tạo tác vụ chuyển đổi học liệu bằng AI

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tạo tác vụ chuyển đổi học liệu bằng AI |
| Tác nhân | Thành viên có quyền tạo Study |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có nguồn được phép đọc hoặc đầu vào hợp lệ cho loại tác vụ; provider sẵn sàng. |
| Kích hoạt | Chọn loại chuyển đổi và bấm tạo. |
| Luồng chính | 1. Chọn tài liệu/đầu vào, ngôn ngữ, model và tùy chọn theo loại tác vụ.<br>2. Service kiểm tra scope, nội dung đọc được, quota/capacity và idempotency.<br>3. Snapshot nguồn và cấu hình rồi tạo durable run/job và dispatch worker theo ranh giới giao dịch.<br>4. Worker sinh nội dung, review source/output và lưu kết quả; UI theo dõi run tới terminal. |
| Luồng thay thế / ngoại lệ | So sánh cần đủ nguồn đọc được theo policy; không tự thay chọn nguồn rỗng thành toàn bộ kho ngoài ý muốn.<br>Provider lỗi, schema sai hoặc source review không đạt: run lỗi có thể retry; không lưu sản phẩm thành công giả. |
| Hậu điều kiện | Có tác vụ bền vững và kết quả khi worker hoàn tất, không phải khi HTTP vừa chấp nhận. |
| Quy tắc nghiệp vụ / giới hạn | Hỗ trợ các action đã khai báo trong Study schema; không suy mọi action đều là call LLM độc lập.<br>Auto được truyền theo workflow; fallback model thủ công Study chỉ trong những trường hợp policy cho phép. |

### Biến thể sản phẩm học tập

| Loại | Đầu vào | Xử lý riêng | Đầu ra | Điều kiện / giới hạn |
|---|---|---|---|---|
| summary<br>Tóm tắt học liệu | Nguồn và summary_level. | Rút ý chính, giữ dữ kiện theo mức short/standard/detailed. | Artifact Markdown. | Không bỏ gate nguồn/ngôn ngữ. |
| study_guide<br>Sổ tay học tập | Nguồn và mục tiêu học. | Tổ chức mục tiêu, kiến thức nền, ví dụ, tự kiểm tra và checklist. | Artifact sổ tay. | Không chỉ lặp bản tóm tắt. |
| key_concepts<br>Khái niệm cốt lõi | Nguồn chứa thuật ngữ. | Trích định nghĩa, quy tắc/công thức, điều kiện áp dụng và lỗi dễ nhầm. | Bảng khái niệm. | Không bịa công thức khi nguồn không có. |
| faq<br>Hỏi đáp luyện tập | Nguồn và yêu cầu luyện tập. | Sinh câu hỏi, gợi ý, đáp án, giải thích và ví dụ để tự đối chiếu. | Artifact hỏi đáp. | Khác Quiz chấm điểm server; không tự ghi điểm khách quan. |
| quiz<br>Quiz luyện tập | Nguồn và count theo schema. | Sinh câu hỏi, lựa chọn, đáp án và giải thích; lưu bộ quiz. | StudyQuizSet. | Làm/chấm bài theo UC-031; không tin điểm client. |
| flashcards<br>Flashcard ôn tập | Nguồn và count theo schema. | Sinh mặt trước/mặt sau; mỗi thẻ một đơn vị kiến thức. | StudyFlashcardDeck. | Ôn tập theo UC-032; tự đánh giá khác mastery được kiểm chứng. |
| mock_exam<br>Đề thi mô phỏng | Nguồn và cấu trúc đề. | Sinh trắc nghiệm/tự luận, thang điểm, hướng dẫn chấm tách phần đề. | Artifact đề thi. | Không phải phòng thi chống gian lận hoặc tự chấm mọi câu tự luận. |
| case_study<br>Tình huống thực hành | Nguồn có kiến thức áp dụng. | Tạo bối cảnh, dữ kiện, nhiệm vụ, gợi ý và tiêu chí đánh giá. | Artifact tình huống. | Không thêm dữ kiện giả thành nguồn thật. |
| mind_map<br>Sơ đồ tư duy | Nguồn và chủ đề. | Tạo chủ đề trung tâm, nhánh chính và ý con để UI dựng cây. | Artifact phân cấp. | Node ngắn; sơ đồ không phải nguồn factual mới. |
| canvas_board<br>Luồng kiến thức | Nguồn và quy trình/chủ đề. | Tạo cột/thẻ theo thứ tự học hoặc quy trình. | Artifact bảng luồng. | Không tự suy quan hệ nhân quả ngoài nguồn. |
| compare_sources<br>So sánh nguồn | Ít nhất hai tài liệu phân biệt, đọc được, được phép. | Giữ từng nguồn; lập ma trận tiêu chí, đồng thuận và khác biệt. | Artifact so sánh. | Không bịa mâu thuẫn hoặc gộp nguồn thành một. |
| annotated_reading<br>Đọc và chú thích | Nguồn có trích đoạn. | Chọn đoạn, nhãn, diễn giải, tầm quan trọng và câu hỏi bên lề. | Artifact đọc sâu. | Phân biệt nguyên văn và diễn giải; không vượt nguồn. |
| study_plan<br>Kế hoạch học | Nguồn và mục tiêu/thời gian. | Phân bổ mục tiêu, nội dung, thực hành, tự kiểm tra và checklist. | Artifact kế hoạch. | Đề xuất không phải cam kết; approval Agent vẫn theo UC-022. |
| audio_script<br>Podcast đối thoại | Nguồn/ngôn ngữ; TTS khả dụng khi xuất âm thanh. | Tạo hội thoại hai vai theo phân đoạn; xuất âm thanh qua UC-034. | Artifact kịch bản, MP3 khi export đạt. | Kịch bản completed không tự có MP3; đo duration tệp thực. |
| exam_outline<br>Đề cương ôn thi | Nguồn và phạm vi ôn. | Tạo chủ đề, ưu tiên/trọng số, dạng câu hỏi và checklist làm chủ. | Artifact đề cương. | Trọng số gợi ý không phải dự đoán đề thi chính thức. |
| five_min_lesson<br>Video bài giảng 5 phút | Nguồn/ngôn ngữ hợp lệ; ảnh/TTS và môi trường media khi xuất. | Tạo lời dẫn/cảnh, storyboard, kiểm media; xuất MP4 qua UC-034. | Artifact bài giảng, MP4 khi export đạt. | Preview khác MP4; kiểm ảnh/chữ/công thức và duration thực. |

### API liên quan

- `POST /api/v1/study/artifacts/generate` (API-182): [generate_artifact](../../server/app/api/v1/study.py) (dòng 514)
- `POST /api/v1/study/runs` (API-207): [create_transformation_run](../../server/app/api/v1/study.py) (dòng 248)

## UC-029 - Theo dõi, hủy, thử lại và xóa tác vụ

| Mục | Nội dung |
|---|---|
| Mục tiêu | Theo dõi, hủy, thử lại và xóa tác vụ |
| Tác nhân | Chủ tác vụ / người có quyền theo service |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Tác vụ thuộc phạm vi truy cập. |
| Kích hoạt | Mở danh sách tác vụ hoặc chọn thao tác. |
| Luồng chính | 1. Liệt kê và đọc run để theo dõi tiến độ/kết quả.<br>2. Nếu chưa terminal, gửi yêu cầu hủy theo trạng thái cho phép.<br>3. Nếu thất bại và có thể retry, tạo lượt xử lý lại qua cơ chế chống trùng.<br>4. Xóa tác vụ theo policy và làm mới danh sách. |
| Luồng thay thế / ngoại lệ | Không có quyền/không tồn tại: từ chối.<br>Hủy không được giả là đã dừng tức thì mọi HTTP provider đã gửi; worker kiểm cancel theo điểm kiểm. |
| Hậu điều kiện | Run có trạng thái nhất quán; retry không nhân đôi tác vụ ngoài ý muốn. |
| Quy tắc nghiệp vụ / giới hạn | Terminal failed/cancelled khác completed.<br>Danh sách UI poll/revalidate theo trạng thái, không giữ forever spinner khi terminal. |

### API liên quan

- `GET /api/v1/study/runs` (API-206): [list_transformation_runs](../../server/app/api/v1/study.py) (dòng 294)
- `DELETE /api/v1/study/runs/{run_id}` (API-208): [delete_transformation_run](../../server/app/api/v1/study.py) (dòng 368)
- `GET /api/v1/study/runs/{run_id}` (API-209): [get_transformation_run](../../server/app/api/v1/study.py) (dòng 314)
- `POST /api/v1/study/runs/{run_id}/cancel` (API-210): [cancel_transformation_run](../../server/app/api/v1/study.py) (dòng 327)
- `POST /api/v1/study/runs/{run_id}/retry` (API-211): [retry_transformation_run](../../server/app/api/v1/study.py) (dòng 342)

## UC-030 - Quản lý thư viện sản phẩm học tập

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản lý thư viện sản phẩm học tập |
| Tác nhân | Thành viên có quyền tương ứng |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền workspace/sản phẩm. |
| Kích hoạt | Mở, tạo thủ công hoặc xóa sản phẩm học tập. |
| Luồng chính | 1. Đọc danh sách và tóm tắt artifact.<br>2. Chọn artifact để đọc nội dung hoặc nhập nội dung thủ công hợp lệ.<br>3. Máy chủ kiểm schema, quyền và lưu artifact.<br>4. Xóa một hoặc nhiều kết quả rồi làm mới thư viện. |
| Luồng thay thế / ngoại lệ | Schema sai/ID ngoài scope: từ chối, không sửa artifact người khác.<br>Bulk delete có mục không được phép phải tuân thủ kiểm quyền của service, không bỏ qua ACL. |
| Hậu điều kiện | Thư viện hiển thị các sản phẩm được phép và thay đổi đã lưu. |
| Quy tắc nghiệp vụ / giới hạn | Tạo thủ công không được gắn là đã qua AI source verification nếu chưa chạy review.<br>Nội dung lịch sử không tự bị viết lại theo prompt mới. |

### API liên quan

- `GET /api/v1/study/artifact-summaries` (API-179): [list_artifact_summaries](../../server/app/api/v1/study.py) (dòng 480)
- `GET /api/v1/study/artifacts` (API-180): [list_artifacts](../../server/app/api/v1/study.py) (dòng 458)
- `POST /api/v1/study/artifacts` (API-181): [create_artifact](../../server/app/api/v1/study.py) (dòng 547)
- `DELETE /api/v1/study/artifacts/{artifact_id}` (API-183): [delete_artifact](../../server/app/api/v1/study.py) (dòng 653)
- `GET /api/v1/study/artifacts/{artifact_id}` (API-184): [get_artifact](../../server/app/api/v1/study.py) (dòng 574)
- `POST /api/v1/study/results/bulk-delete` (API-205): [bulk_delete_study_results](../../server/app/api/v1/study.py) (dòng 594)

## UC-031 - Tạo, làm và chấm Quiz

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tạo, làm và chấm Quiz |
| Tác nhân | Người học có quyền bộ câu hỏi |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có bộ quiz hợp lệ hoặc dữ liệu tạo quiz thủ công. |
| Kích hoạt | Mở quiz và nộp câu trả lời. |
| Luồng chính | 1. Tạo/liệt kê/chọn bộ câu hỏi trong scope.<br>2. Người học trả lời theo thứ tự câu hỏi.<br>3. Gửi ordered answers và khóa idempotency theo contract.<br>4. Server chấm từ đáp án thật, lưu lượt làm và observation có nguồn, trả kết quả.<br>5. Người có quyền có thể xóa bộ quiz theo policy. |
| Luồng thay thế / ngoại lệ | Câu bỏ trống/null nhận điểm theo quy tắc server, không tin điểm client.<br>Cùng idempotency key nhưng câu trả lời thay đổi: 422; request lặp đúng không tạo nhiều lượt. |
| Hậu điều kiện | Kết quả được chấm phía server và lưu đúng một lượt hợp lệ. |
| Quy tắc nghiệp vụ / giới hạn | Không phải hệ thống coi thi chống gian lận.<br>Learner decision dùng observation có nguồn và ngưỡng tin cậy; một quiz không đủ kết luận mọi điểm yếu. |

### API liên quan

- `GET /api/v1/study/quizzes` (API-200): [list_quizzes](../../server/app/api/v1/study.py) (dòng 385)
- `POST /api/v1/study/quizzes` (API-201): [create_quiz](../../server/app/api/v1/study.py) (dòng 398)
- `DELETE /api/v1/study/quizzes/{quiz_id}` (API-202): [delete_quiz](../../server/app/api/v1/study.py) (dòng 1290)
- `GET /api/v1/study/quizzes/{quiz_id}` (API-203): [get_quiz](../../server/app/api/v1/study.py) (dòng 1253)
- `PATCH /api/v1/study/quizzes/{quiz_id}/attempt` (API-204): [record_quiz_attempt](../../server/app/api/v1/study.py) (dòng 1266)

## UC-032 - Học và ôn thẻ ghi nhớ

| Mục | Nội dung |
|---|---|
| Mục tiêu | Học và ôn thẻ ghi nhớ |
| Tác nhân | Người học có quyền bộ thẻ |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có flashcard hợp lệ trong scope. |
| Kích hoạt | Mở bộ thẻ hoặc cập nhật mức nhớ. |
| Luồng chính | 1. Tạo/liệt kê/đọc bộ thẻ.<br>2. Người học xem câu hỏi/đáp án và tự đánh giá theo lựa chọn hỗ trợ.<br>3. Gửi trạng thái ôn tập; server cập nhật tiến độ và lịch theo logic hiện hành.<br>4. Có thể reset tiến độ hoặc xóa bộ thẻ theo quyền. |
| Luồng thay thế / ngoại lệ | ID thẻ/bộ không hợp lệ hoặc không có quyền: từ chối.<br>Request cập nhật lặp không được biến thành nhiều observation ngoài policy idempotency. |
| Hậu điều kiện | Tiến độ ôn tập được lưu cho đúng phạm vi người học. |
| Quy tắc nghiệp vụ / giới hạn | Tự đánh giá flashcard không tương đương kiểm tra kiến thức khách quan.<br>Reset khác xóa dữ liệu bộ thẻ. |

### API liên quan

- `GET /api/v1/study/flashcards` (API-193): [list_flashcards](../../server/app/api/v1/study.py) (dòng 1304)
- `POST /api/v1/study/flashcards` (API-194): [create_flashcards](../../server/app/api/v1/study.py) (dòng 1317)
- `DELETE /api/v1/study/flashcards/{deck_id}` (API-195): [delete_flashcards](../../server/app/api/v1/study.py) (dòng 1400)
- `GET /api/v1/study/flashcards/{deck_id}` (API-196): [get_flashcards](../../server/app/api/v1/study.py) (dòng 1347)
- `PATCH /api/v1/study/flashcards/{deck_id}/cards/{card_id}` (API-197): [update_flashcard_status](../../server/app/api/v1/study.py) (dòng 1360)
- `PATCH /api/v1/study/flashcards/{deck_id}/reset` (API-198): [reset_flashcards](../../server/app/api/v1/study.py) (dòng 1385)

## UC-033 - Chỉnh sửa AI, theo dõi tiến độ và lưu sổ tay

| Mục | Nội dung |
|---|---|
| Mục tiêu | Chỉnh sửa AI, theo dõi tiến độ và lưu sổ tay |
| Tác nhân | Người dùng có quyền sản phẩm |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có nội dung/sản phẩm học tập trong scope. |
| Kích hoạt | Yêu cầu sửa nội dung, cập nhật học hoặc lưu sổ tay. |
| Luồng chính | 1. Chọn đoạn nội dung và yêu cầu chỉnh sửa hoặc cập nhật tiến độ.<br>2. Backend kiểm quyền, kiểu sản phẩm và tham số.<br>3. Với AI edit, gọi provider theo cấu hình và kiểm tra kết quả trước khi trả.<br>4. Lưu tiến độ hoặc đầu ra vào notebook theo API riêng và phản ánh trạng thái. |
| Luồng thay thế / ngoại lệ | AI lỗi: không báo đã lưu nội dung chỉnh sửa.<br>Notebook/nguồn không thuộc workspace: từ chối; không dùng thao tác save để vượt ACL. |
| Hậu điều kiện | Thay đổi tiến độ/sổ tay được lưu hoặc kết quả chỉnh sửa được trả rõ. |
| Quy tắc nghiệp vụ / giới hạn | Kết quả AI chỉnh sửa không tự trở thành sự thật đã kiểm chứng.<br>Người dùng vẫn cần xem lại nội dung trước sử dụng. |

### API liên quan

- `POST /api/v1/study/ai-edit` (API-178): [ai_edit_study_text](../../server/app/api/v1/study.py) (dòng 428)
- `PATCH /api/v1/study/artifacts/{artifact_id}/progress` (API-188): [update_artifact_progress](../../server/app/api/v1/study.py) (dòng 1168)
- `POST /api/v1/study/outputs/notebook` (API-199): [save_output_to_notebook](../../server/app/api/v1/study.py) (dòng 1194)

## UC-034 - Xuất, tải sản phẩm và theo dõi bản xuất

| Mục | Nội dung |
|---|---|
| Mục tiêu | Xuất, tải sản phẩm và theo dõi bản xuất |
| Tác nhân | Người dùng có quyền sản phẩm |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Sản phẩm tồn tại, đủ điều kiện xuất định dạng yêu cầu. |
| Kích hoạt | Chọn tải xuống hoặc chuẩn bị export. |
| Luồng chính | 1. Gửi yêu cầu download trực tiếp hoặc prepare export.<br>2. Backend kiểm quyền, định dạng và phiên bản nội dung.<br>3. Tạo bản xuất hoặc xếp job; client hỏi trạng thái khi chưa sẵn sàng.<br>4. Khi thành công, tải tệp thực và trình bày tên/định dạng đúng. |
| Luồng thay thế / ngoại lệ | Nội dung chưa hợp lệ, job lỗi hoặc tệp chưa sẵn sàng: không trả đường tải giả.<br>Preview không được coi là MP4 hoàn chỉnh; file hỏng phải báo lỗi. |
| Hậu điều kiện | Người dùng nhận tệp được phép hoặc trạng thái lỗi rõ ràng. |
| Quy tắc nghiệp vụ / giới hạn | Thời lượng video phải đo từ MP4 thực, không suy từ tổng duration đề xuất.<br>Không tuyên bố nghiệm thu chất lượng hình/âm chỉ từ trạng thái export completed. |

### API liên quan

- `GET /api/v1/study/artifacts/{artifact_id}/download` (API-185): [download_artifact](../../server/app/api/v1/study.py) (dòng 698)
- `POST /api/v1/study/artifacts/{artifact_id}/export` (API-186): [prepare_artifact_export](../../server/app/api/v1/study.py) (dòng 778)
- `GET /api/v1/study/artifacts/{artifact_id}/export/status` (API-187): [get_artifact_export_status](../../server/app/api/v1/study.py) (dòng 909)

## UC-035 - Tạo và xem hình minh họa, cảnh video học tập

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tạo và xem hình minh họa, cảnh video học tập |
| Tác nhân | Người dùng có quyền artifact; provider ảnh/TTS |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có artifact và nội dung nguồn hợp lệ cho media. |
| Kích hoạt | Yêu cầu tạo visual hoặc shot. |
| Luồng chính | 1. Lấy nội dung và cấu hình cảnh từ artifact được phép.<br>2. Tạo prompt/storyboard phù hợp nội dung và gọi model ảnh theo policy.<br>3. Kiểm tra ảnh/nội dung, ghép chữ/công thức có kiểm soát theo pipeline visual.<br>4. Lưu media/provenance rồi trả trạng thái hoặc media cho client xem. |
| Luồng thay thế / ngoại lệ | Ảnh AI sai chữ/công thức, OCR gate không đạt: sửa/thử lại có giới hạn hoặc báo lỗi, không bỏ gate để coi thành công.<br>Provider hết quota hoặc thiếu ffmpeg/TTS ở môi trường chạy: báo lỗi đúng thành phần. |
| Hậu điều kiện | Có media được tạo và kiểm tra theo gate hiện hành hoặc lỗi có thể truy vết. |
| Quy tắc nghiệp vụ / giới hạn | Ảnh minh họa không phải nguồn factual mới.<br>Không bảo đảm đẹp hoặc semantic đúng hoàn toàn chỉ vì đã qua kiểm cấu trúc/OCR.<br>Kết quả ảnh/cảnh khác bản video xuất cuối. |

### API liên quan

- `GET /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}` (API-189): [get_artifact_visual](../../server/app/api/v1/study.py) (dòng 1067)
- `POST /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}` (API-190): [generate_artifact_visual](../../server/app/api/v1/study.py) (dòng 1037)
- `GET /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}` (API-191): [get_artifact_shot](../../server/app/api/v1/study.py) (dòng 1139)
- `POST /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}` (API-192): [generate_artifact_shot](../../server/app/api/v1/study.py) (dòng 1104)

## UC-036 - Duyệt ứng viên bộ nhớ trước khi sử dụng

| Mục | Nội dung |
|---|---|
| Mục tiêu | Duyệt ứng viên bộ nhớ trước khi sử dụng |
| Tác nhân | Người dùng sở hữu bộ nhớ |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có ứng viên được extraction tạo ở trạng thái pending. |
| Kích hoạt | Mở màn hình duyệt bộ nhớ. |
| Luồng chính | 1. Liệt kê pending facts thuộc user/workspace.<br>2. Người dùng đọc dữ kiện và nguồn/ngữ cảnh có sẵn.<br>3. Chấp thuận hoặc từ chối từng ứng viên.<br>4. Khi chấp thuận, lưu fact được dùng và xếp enrichment thích hợp; làm mất hiệu lực cache liên quan. |
| Luồng thay thế / ngoại lệ | Ứng viên của user khác hoặc đã xử lý không được duyệt lại để nhân đôi dữ liệu.<br>Extraction lỗi không được tự bỏ qua bước duyệt. |
| Hậu điều kiện | Chỉ dữ kiện được chấp thuận mới đi vào đường recall/graph sử dụng. |
| Quy tắc nghiệp vụ / giới hạn | Pending facts không phải memory đã được xác nhận.<br>Cá nhân trong conversation dùng chung vẫn tách theo sender, không theo người tạo conversation. |

### API liên quan

- `GET /api/v1/memori/pending-facts/{entity_id}` (API-143): [list_pending_facts](../../server/app/api/v1/memori.py) (dòng 223)
- `DELETE /api/v1/memori/pending-facts/{entity_id}/{candidate_id}` (API-144): [reject_pending_fact](../../server/app/api/v1/memori.py) (dòng 300)
- `POST /api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve` (API-145): [approve_pending_fact](../../server/app/api/v1/memori.py) (dòng 255)

## UC-037 - Thêm, sửa và dọn dữ kiện bộ nhớ

| Mục | Nội dung |
|---|---|
| Mục tiêu | Thêm, sửa và dọn dữ kiện bộ nhớ |
| Tác nhân | Chủ bộ nhớ |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Còn quyền workspace và sở hữu dữ kiện. |
| Kích hoạt | Tạo/sửa/xóa hoặc điều chỉnh dữ kiện. |
| Luồng chính | 1. Liệt kê các fact trong scope.<br>2. Thêm chủ động hoặc sửa nội dung/importance, ghim dữ kiện.<br>3. Service kiểm owner, cập nhật DB và phần enrichment/cache tương ứng.<br>4. Xóa một/nhiều fact hoặc cleanup theo điều kiện rồi revalidate danh sách. |
| Luồng thay thế / ngoại lệ | ID ngoài owner/workspace: từ chối.<br>Enrichment lỗi phải thể hiện đúng trạng thái; dữ kiện xóa không được hồi sinh từ cache stale. |
| Hậu điều kiện | Dữ kiện và cache trong scope được cập nhật theo thao tác. |
| Quy tắc nghiệp vụ / giới hạn | Memory cá nhân không chia sẻ mặc định cho mọi thành viên workspace.<br>Không chỉ invalidate conversation do user tạo mà bỏ conversation dùng chung user đã chat. |

### API liên quan

- `DELETE /api/v1/memori/cleanup/{entity_id}` (API-134): [cleanup_facts](../../server/app/api/v1/memori.py) (dòng 1035)
- `POST /api/v1/memori/facts/bulk-delete` (API-135): [bulk_delete_facts](../../server/app/api/v1/memori.py) (dòng 473)
- `GET /api/v1/memori/facts/{entity_id}` (API-136): [list_facts](../../server/app/api/v1/memori.py) (dòng 403)
- `POST /api/v1/memori/facts/{entity_id}` (API-137): [add_facts](../../server/app/api/v1/memori.py) (dòng 536)
- `DELETE /api/v1/memori/facts/{fact_id}` (API-138): [delete_fact](../../server/app/api/v1/memori.py) (dòng 907)
- `PATCH /api/v1/memori/facts/{fact_id}/content` (API-139): [update_fact_content](../../server/app/api/v1/memori.py) (dòng 961)
- `PATCH /api/v1/memori/facts/{fact_id}/importance` (API-140): [update_fact_importance](../../server/app/api/v1/memori.py) (dòng 1546)
- `POST /api/v1/memori/facts/{fact_id}/pin` (API-141): [pin_fact](../../server/app/api/v1/memori.py) (dòng 1602)

## UC-038 - Gợi nhớ và xem đồ thị tri thức cá nhân

| Mục | Nội dung |
|---|---|
| Mục tiêu | Gợi nhớ và xem đồ thị tri thức cá nhân |
| Tác nhân | Chủ bộ nhớ |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có workspace còn quyền; dữ kiện đã được dùng theo policy. |
| Kích hoạt | Tìm dữ kiện hoặc mở knowledge graph. |
| Luồng chính | 1. Gửi query recall hoặc yêu cầu graph trong scope.<br>2. Service lấy fact/quan hệ được phép và áp dụng bộ lọc.<br>3. Trả dữ kiện kèm metadata/provenance sẵn có.<br>4. Người dùng xem hoặc thêm triples chủ động theo schema hỗ trợ. |
| Luồng thay thế / ngoại lệ | Không có dữ kiện phù hợp: trả rỗng, không suy ra một sự kiện cá nhân.<br>Graph lỗi không được đổi sang dữ liệu workspace của user khác. |
| Hậu điều kiện | Có context/đồ thị được phép, không tạo kết luận cá nhân từ dữ liệu ngoài scope. |
| Quy tắc nghiệp vụ / giới hạn | Memory không được giả làm citation học liệu; giữ provenance và scope người gửi.<br>Chat thống nhất recall Memori đã duyệt theo scope user/workspace. |

### API liên quan

- `GET /api/v1/memori/knowledge-graph/{entity_id}` (API-142): [get_knowledge_graph](../../server/app/api/v1/memori.py) (dòng 669)
- `POST /api/v1/memori/recall` (API-150): [recall_facts](../../server/app/api/v1/memori.py) (dòng 329)
- `POST /api/v1/memori/triples/{entity_id}` (API-152): [add_triples](../../server/app/api/v1/memori.py) (dòng 608)

## UC-039 - Quản lý tùy chọn và thuộc tính cá nhân

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản lý tùy chọn và thuộc tính cá nhân |
| Tác nhân | Người dùng sở hữu hồ sơ |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên và workspace scope theo API. |
| Kích hoạt | Thêm, đọc, sửa hoặc xóa hồ sơ cá nhân. |
| Luồng chính | 1. Đọc preferences/attributes của chính người dùng.<br>2. Gửi giá trị mới hoặc chọn mục cần sửa/xóa.<br>3. Backend xác thực scope và ghi dữ liệu theo loại.<br>4. UI cập nhật hồ sơ để các lần sử dụng tiếp theo đọc dữ liệu hiện hành. |
| Luồng thay thế / ngoại lệ | Dữ liệu schema sai hoặc mục không thuộc user: từ chối.<br>Không tự biến suy đoán từ Chat thành thuộc tính đã xác nhận. |
| Hậu điều kiện | Preferences/attributes cá nhân được quản lý đúng scope. |
| Quy tắc nghiệp vụ / giới hạn | Không đồng nhất tùy chọn cá nhân với bằng chứng năng lực học tập.<br>Không lộ thuộc tính cho người cùng workspace chỉ vì cùng hội thoại. |

### API liên quan

- `GET /api/v1/memori/attributes/{entity_id}` (API-130): [get_attributes](../../server/app/api/v1/memori.py) (dòng 1322)
- `POST /api/v1/memori/attributes/{entity_id}` (API-131): [add_attributes](../../server/app/api/v1/memori.py) (dòng 1268)
- `DELETE /api/v1/memori/attributes/{entity_id}/{attr_id}` (API-132): [delete_attribute](../../server/app/api/v1/memori.py) (dòng 1396)
- `PUT /api/v1/memori/attributes/{entity_id}/{attr_id}` (API-133): [update_attribute](../../server/app/api/v1/memori.py) (dòng 1355)
- `GET /api/v1/memori/preferences/{entity_id}` (API-146): [get_preferences](../../server/app/api/v1/memori.py) (dòng 1144)
- `POST /api/v1/memori/preferences/{entity_id}` (API-147): [add_preferences](../../server/app/api/v1/memori.py) (dòng 1090)
- `DELETE /api/v1/memori/preferences/{entity_id}/{pref_id}` (API-148): [delete_preference](../../server/app/api/v1/memori.py) (dòng 1218)
- `PUT /api/v1/memori/preferences/{entity_id}/{pref_id}` (API-149): [update_preference](../../server/app/api/v1/memori.py) (dòng 1177)

## UC-040 - Xem thống kê và sức khỏe bộ nhớ

| Mục | Nội dung |
|---|---|
| Mục tiêu | Xem thống kê và sức khỏe bộ nhớ |
| Tác nhân | Chủ bộ nhớ |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên và quyền scope. |
| Kích hoạt | Mở thống kê bộ nhớ. |
| Luồng chính | 1. Yêu cầu stats, health score, usage analytics hoặc top facts.<br>2. Backend tổng hợp dữ liệu trong scope.<br>3. Trả số liệu và giới hạn của chỉ số.<br>4. UI hiển thị trạng thái có dữ liệu/rỗng/lỗi riêng biệt. |
| Luồng thay thế / ngoại lệ | Chưa có dữ kiện: hiển thị rỗng hợp lệ.<br>Lỗi truy vấn không được giả số 0 để trông như thành công. |
| Hậu điều kiện | Người dùng thấy mức sử dụng bộ nhớ hiện có. |
| Quy tắc nghiệp vụ / giới hạn | Health score là chỉ số hệ thống, không phải đánh giá sức khỏe con người.<br>Không suy độ đúng semantic của mọi fact từ tần suất sử dụng. |

### API liên quan

- `GET /api/v1/memori/analytics/health/{entity_id}` (API-127): [get_health_score](../../server/app/api/v1/memori.py) (dòng 1456)
- `GET /api/v1/memori/analytics/top-facts/{entity_id}` (API-128): [get_top_facts](../../server/app/api/v1/memori.py) (dòng 1512)
- `GET /api/v1/memori/analytics/usage/{entity_id}` (API-129): [get_usage_analytics](../../server/app/api/v1/memori.py) (dòng 1483)
- `GET /api/v1/memori/stats/{entity_id}` (API-151): [get_memory_stats](../../server/app/api/v1/memori.py) (dòng 721)

## UC-041 - Tìm kiếm hợp nhất và xem dòng thời gian

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tìm kiếm hợp nhất và xem dòng thời gian |
| Tác nhân | Thành viên workspace |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền trên workspace tìm kiếm. |
| Kích hoạt | Nhập từ khóa hoặc mở chi tiết kết quả. |
| Luồng chính | 1. Gửi query cùng bộ lọc trong phạm vi workspace.<br>2. Service tìm các loại đối tượng được hỗ trợ với ACL tương ứng.<br>3. Người dùng mở timeline hoặc details của kết quả.<br>4. Backend kiểm lại quyền đối tượng trước khi trả chi tiết. |
| Luồng thay thế / ngoại lệ | Không có kết quả: trả rỗng hợp lệ.<br>Biết ID kết quả ngoài scope không được truy cập details. |
| Hậu điều kiện | Có kết quả và chi tiết được phép. |
| Quy tắc nghiệp vụ / giới hạn | Không xem search index như một đường bypass quyền.<br>Kết quả tìm không tự là citation được câu trả lời kiểm chứng. |

### API liên quan

- `POST /api/v1/search/details` (API-175): [get_details](../../server/app/api/v1/search.py) (dòng 312)
- `GET /api/v1/search/index` (API-176): [search_index](../../server/app/api/v1/search.py) (dòng 132)
- `GET /api/v1/search/timeline` (API-177): [get_timeline](../../server/app/api/v1/search.py) (dòng 253)

## UC-042 - Tra cứu metadata học liệu bằng công cụ nội bộ

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tra cứu metadata học liệu bằng công cụ nội bộ |
| Tác nhân | Thành viên workspace |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền workspace và nguồn được chọn hợp lệ. |
| Kích hoạt | Gửi lệnh thống kê hoặc mở API tools. |
| Luồng chính | 1. Xác định công cụ đếm/liệt kê/tìm theo tên, loại, ngày hoặc dung lượng.<br>2. Backend kiểm membership và scope tài liệu.<br>3. Thực hiện query DB và trả kết quả có cấu trúc.<br>4. Trình bày tự nhiên cùng database provenance khi dùng trong Chat. |
| Luồng thay thế / ngoại lệ | Tool timeout/lỗi phải báo đúng, không rơi tiếp vào RAG để bịa số liệu.<br>Tài liệu chọn ngoài workspace bị từ chối. |
| Hậu điều kiện | Có kết quả metadata đúng phạm vi và thời điểm truy vấn. |
| Quy tắc nghiệp vụ / giới hạn | Đường deterministic metadata không cần gọi LLM chỉ để đếm dữ liệu.<br>Database provenance không giả thành citation Chunk; không hỗ trợ web/calculator tùy ý trong Chat policy. |

### API liên quan

- `GET /api/v1/tools/analytics/chat-stats` (API-212): [get_chat_statistics](../../server/app/api/v1/tools.py) (dòng 185)
- `GET /api/v1/tools/analytics/most-cited` (API-213): [get_most_cited_documents](../../server/app/api/v1/tools.py) (dòng 193)
- `GET /api/v1/tools/documents/by-date` (API-214): [search_by_date_range](../../server/app/api/v1/tools.py) (dòng 177)
- `GET /api/v1/tools/documents/by-type` (API-215): [get_documents_by_type](../../server/app/api/v1/tools.py) (dòng 169)
- `GET /api/v1/tools/documents/count` (API-216): [count_documents](../../server/app/api/v1/tools.py) (dòng 123)
- `GET /api/v1/tools/documents/largest` (API-217): [get_largest_documents](../../server/app/api/v1/tools.py) (dòng 161)
- `GET /api/v1/tools/documents/list` (API-218): [list_documents](../../server/app/api/v1/tools.py) (dòng 131)
- `GET /api/v1/tools/documents/recent` (API-219): [get_recent_uploads](../../server/app/api/v1/tools.py) (dòng 153)
- `GET /api/v1/tools/documents/search` (API-220): [search_documents_by_name](../../server/app/api/v1/tools.py) (dòng 145)
- `GET /api/v1/tools/documents/stats` (API-221): [get_document_stats](../../server/app/api/v1/tools.py) (dòng 140)
- `GET /api/v1/tools/workspace/storage` (API-222): [get_storage_usage](../../server/app/api/v1/tools.py) (dòng 201)

## UC-043 - Xem thống kê sử dụng và chi phí AI

| Mục | Nội dung |
|---|---|
| Mục tiêu | Xem thống kê sử dụng và chi phí AI |
| Tác nhân | Người dùng có quyền thống kê |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có dữ liệu usage thuộc phạm vi được endpoint cho phép. |
| Kích hoạt | Mở analytics. |
| Luồng chính | 1. Chọn thời gian/provider/model theo tham số schema.<br>2. Service tổng hợp summary, daily, provider/model và cost.<br>3. Đọc dashboard stats hoặc recent activity khi cần.<br>4. UI hiển thị đơn vị, dữ liệu rỗng hoặc lỗi rõ ràng. |
| Luồng thay thế / ngoại lệ | Không có dữ liệu giá tin cậy: không gán chi phí thực đo giả.<br>API lỗi không được biến thành toàn bộ số 0. |
| Hậu điều kiện | Có số liệu theo scope và khoảng thời gian được yêu cầu. |
| Quy tắc nghiệp vụ / giới hạn | Estimated cost khác hóa đơn provider; quota khác chi phí.<br>Lượt gọi thành công/latency không chứng minh chất lượng câu trả lời. |

### API liên quan

- `GET /api/v1/analytics/activity` (API-024): [get_recent_activity](../../server/app/api/v1/analytics.py) (dòng 121)
- `GET /api/v1/analytics/costs` (API-025): [get_cost_breakdown](../../server/app/api/v1/analytics.py) (dòng 139)
- `GET /api/v1/analytics/dashboard` (API-026): [get_dashboard_stats](../../server/app/api/v1/analytics.py) (dòng 104)
- `GET /api/v1/analytics/usage` (API-027): [get_usage_summary](../../server/app/api/v1/analytics.py) (dòng 29)
- `GET /api/v1/analytics/usage/by-model` (API-028): [get_usage_by_model](../../server/app/api/v1/analytics.py) (dòng 67)
- `GET /api/v1/analytics/usage/by-provider` (API-029): [get_usage_by_provider](../../server/app/api/v1/analytics.py) (dòng 48)
- `GET /api/v1/analytics/usage/daily` (API-030): [get_daily_usage](../../server/app/api/v1/analytics.py) (dòng 86)

## UC-044 - Đánh giá hoặc báo cáo câu trả lời

| Mục | Nội dung |
|---|---|
| Mục tiêu | Đánh giá hoặc báo cáo câu trả lời |
| Tác nhân | Thành viên có quyền đọc câu trả lời |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có message hợp lệ và còn quyền conversation. |
| Kích hoạt | Bấm thích, không thích hoặc báo cáo. |
| Luồng chính | 1. Xác định message được phản hồi.<br>2. Gửi loại phản hồi và chi tiết được schema chấp nhận.<br>3. Service kiểm scope và ghi nhận theo cơ chế feedback hiện hành.<br>4. Đọc summary để xem số liệu đang có. |
| Luồng thay thế / ngoại lệ | Message ngoài scope/không tồn tại: từ chối.<br>Tiến trình khởi động lại có thể mất summary đang ở RAM; không coi như durable audit. |
| Hậu điều kiện | Phản hồi được ghi nhận trong cơ chế hiện hành. |
| Quy tắc nghiệp vụ / giới hạn | Các bảng pattern_feedback/pattern_metrics/routing_adjustments/meta_pattern_usage chưa có flow runtime DB tương ứng.<br>Không mô tả feedback hiện tại như hệ thống tự học chất lượng bền vững đã triển khai. |

### API liên quan

- `POST /api/v1/feedback/dislike` (API-114): [dislike_response](../../server/app/api/v1/feedback.py) (dòng 178)
- `POST /api/v1/feedback/like` (API-115): [like_response](../../server/app/api/v1/feedback.py) (dòng 135)
- `POST /api/v1/feedback/report` (API-116): [report_response](../../server/app/api/v1/feedback.py) (dòng 228)
- `GET /api/v1/feedback/summary` (API-117): [get_feedback_summary](../../server/app/api/v1/feedback.py) (dòng 286)

## UC-045 - Nhận thông báo và lời nhắc ôn tập

| Mục | Nội dung |
|---|---|
| Mục tiêu | Nhận thông báo và lời nhắc ôn tập |
| Tác nhân | Người dùng đã đăng nhập |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên; client cho phép cơ chế nhắc theo cấu hình. |
| Kích hoạt | Mở hộp thư hoặc tới thời điểm client kiểm lời nhắc. |
| Luồng chính | 1. Lấy hộp thư thông báo của chính người dùng.<br>2. Gọi kiểm tra review reminder theo điều kiện UI.<br>3. Mở thông báo và đánh dấu đã đọc một hoặc toàn bộ.<br>4. Client revalidate số chưa đọc và danh sách. |
| Luồng thay thế / ngoại lệ | Không có nội dung đến hạn: hiển thị rỗng.<br>Thông báo không thuộc người nhận: không cho sửa trạng thái đọc. |
| Hậu điều kiện | Inbox và trạng thái đã đọc đúng người nhận. |
| Quy tắc nghiệp vụ / giới hạn | Client kiểm reminder không đồng nghĩa đã có server push/background notification khi trình duyệt đóng.<br>Không dùng global unread count của user khác. |

### API liên quan

- `GET /api/v1/notifications/inbox` (API-158): [get_inbox](../../server/app/api/v1/notifications.py) (dòng 42)
- `PUT /api/v1/notifications/read-all` (API-159): [mark_all_read](../../server/app/api/v1/notifications.py) (dòng 144)
- `POST /api/v1/notifications/review-reminder` (API-160): [review_reminder](../../server/app/api/v1/notifications.py) (dòng 26)
- `PUT /api/v1/notifications/{notification_id}/read` (API-161): [mark_read](../../server/app/api/v1/notifications.py) (dòng 119)

## UC-046 - Tạo thông báo quản trị

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tạo thông báo quản trị |
| Tác nhân | ADMIN |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | ADMIN đang hoạt động và còn phiên hợp lệ. |
| Kích hoạt | Gửi thông báo từ chức năng quản trị. |
| Luồng chính | 1. Nhập nội dung và người nhận theo schema.<br>2. Backend kiểm quyền ADMIN và validate dữ liệu.<br>3. Tạo thông báo trong phạm vi yêu cầu hợp lệ.<br>4. Người nhận thấy thông báo khi hộp thư được tải lại. |
| Luồng thay thế / ngoại lệ | Không phải ADMIN: 403.<br>Nội dung/người nhận không hợp lệ: từ chối thay vì gửi thành công giả. |
| Hậu điều kiện | Thông báo được lưu cho đúng người nhận. |
| Quy tắc nghiệp vụ / giới hạn | Không tự suy có email/push ngoài cơ chế đã triển khai.<br>Quyền tạo thông báo không thay quyền đọc bộ nhớ riêng của người nhận. |

### API liên quan

- `POST /api/v1/notifications` (API-157): [create_notification](../../server/app/api/v1/notifications.py) (dòng 78)

## UC-047 - Giám sát pattern, hệ thống và xuất dashboard

| Mục | Nội dung |
|---|---|
| Mục tiêu | Giám sát pattern, hệ thống và xuất dashboard |
| Tác nhân | Người dùng / ADMIN theo dependency từng API |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền phù hợp từng dashboard; nguồn monitoring hoạt động. |
| Kích hoạt | Mở dashboard hoặc xuất báo cáo monitoring. |
| Luồng chính | 1. Lấy pattern/system/comparison dashboard hoặc danh sách pattern.<br>2. Backend tổng hợp các chỉ số đang được monitor hỗ trợ.<br>3. Chọn xuất JSON/HTML nếu cần.<br>4. UI hiển thị health summary và trạng thái thiếu dữ liệu. |
| Luồng thay thế / ngoại lệ | API yêu cầu ADMIN phải từ chối user thường.<br>Dữ liệu RAM reset hoặc chưa có sample không được trình bày như lịch sử bền vững đầy đủ. |
| Hậu điều kiện | Có dashboard/export theo quyền và dữ liệu thực. |
| Quy tắc nghiệp vụ / giới hạn | Pattern metrics hiện không tự đồng nghĩa đã ghi vào bảng ORM dormant.<br>Monitoring latency không phải thực nghiệm chất lượng khoa học. |

### API liên quan

- `POST /api/v1/dashboard/compare` (API-091): [get_comparison_dashboard](../../server/app/api/v1/dashboard.py) (dòng 216)
- `GET /api/v1/dashboard/health` (API-092): [get_health_summary](../../server/app/api/v1/dashboard.py) (dòng 411)
- `GET /api/v1/dashboard/patterns` (API-093): [list_patterns](../../server/app/api/v1/dashboard.py) (dòng 428)
- `GET /api/v1/dashboard/patterns/{pattern_name}` (API-094): [get_pattern_dashboard](../../server/app/api/v1/dashboard.py) (dòng 97)
- `GET /api/v1/dashboard/patterns/{pattern_name}/export/html` (API-095): [export_pattern_dashboard_html](../../server/app/api/v1/dashboard.py) (dòng 298)
- `GET /api/v1/dashboard/patterns/{pattern_name}/export/json` (API-096): [export_pattern_dashboard_json](../../server/app/api/v1/dashboard.py) (dòng 259)
- `GET /api/v1/dashboard/system` (API-097): [get_system_dashboard](../../server/app/api/v1/dashboard.py) (dòng 158)
- `GET /api/v1/dashboard/system/export/html` (API-098): [export_system_dashboard_html](../../server/app/api/v1/dashboard.py) (dòng 374)
- `GET /api/v1/dashboard/system/export/json` (API-099): [export_system_dashboard_json](../../server/app/api/v1/dashboard.py) (dòng 337)

## UC-048 - Kiểm tra sức khỏe và khả năng phục vụ

| Mục | Nội dung |
|---|---|
| Mục tiêu | Kiểm tra sức khỏe và khả năng phục vụ |
| Tác nhân | Client giám sát; người gọi theo quyền từng probe |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | API có thể tiếp nhận request. |
| Kích hoạt | Load balancer hoặc người quản trị gọi health/probe. |
| Luồng chính | 1. Gọi liveness/readiness hoặc health API tương ứng.<br>2. Service kiểm thành phần theo độ sâu probe.<br>3. Đọc provider health/history khi có quyền.<br>4. Dùng trạng thái để vận hành, không thay live inference test. |
| Luồng thay thế / ngoại lệ | Readiness có thể không đạt dù process vẫn sống.<br>Provider health tốt không chứng minh account/model cụ thể còn quota hoặc được subscription cho phép. |
| Hậu điều kiện | Có kết quả probe đúng loại kiểm tra. |
| Quy tắc nghiệp vụ / giới hạn | /api/health là liveness public theo source.<br>Một probe thành công không phải chứng nhận toàn hệ thống production. |

### API liên quan

- `GET /api/v1/health` (API-118): [health_check](../../server/app/api/v1/health.py) (dòng 376)
- `GET /api/v1/health/detailed` (API-119): [detailed_health_check](../../server/app/api/v1/health.py) (dòng 385)
- `GET /api/v1/health/live` (API-120): [liveness_probe](../../server/app/api/v1/health.py) (dòng 511)
- `GET /api/v1/health/monitor/{provider}` (API-121): [provider_health_history](../../server/app/api/v1/health.py) (dòng 569)
- `GET /api/v1/health/providers` (API-122): [provider_health](../../server/app/api/v1/health.py) (dòng 520)
- `GET /api/v1/health/ready` (API-123): [readiness_probe](../../server/app/api/v1/health.py) (dòng 478)
- `GET /api/health` (API-126): [health_check](../../server/app/main.py) (dòng 400)

## UC-049 - Nhập câu hỏi bằng giọng nói

| Mục | Nội dung |
|---|---|
| Mục tiêu | Nhập câu hỏi bằng giọng nói |
| Tác nhân | Người dùng đã đăng nhập |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có audio hợp lệ; dịch vụ ASR và môi trường xử lý khả dụng. |
| Kích hoạt | Ghi âm hoặc tải audio để chuyển văn bản. |
| Luồng chính | 1. Đọc trạng thái hỗ trợ voice nếu cần.<br>2. Gửi audio theo định dạng/giới hạn API.<br>3. Backend kiểm dữ liệu và thực hiện phiên âm.<br>4. Trả văn bản để người dùng kiểm tra trước khi gửi Chat. |
| Luồng thay thế / ngoại lệ | Audio rỗng/sai định dạng/quá giới hạn: từ chối.<br>ASR/môi trường lỗi: thông báo lỗi xử lý, không tự gửi transcript giả. |
| Hậu điều kiện | Có transcript hoặc lỗi rõ ràng. |
| Quy tắc nghiệp vụ / giới hạn | Phiên âm là tool, không tự là câu trả lời LLM.<br>Không gắn độ đúng tuyệt đối cho transcript. |

### API liên quan

- `GET /api/v1/voice/status` (API-223): [voice_status](../../server/app/api/v1/voice.py) (dòng 156)
- `POST /api/v1/voice/transcribe` (API-224): [transcribe_audio](../../server/app/api/v1/voice.py) (dòng 61)

## UC-050 - Tạo ảnh bằng công cụ ảnh

| Mục | Nội dung |
|---|---|
| Mục tiêu | Tạo ảnh bằng công cụ ảnh |
| Tác nhân | Người dùng có cấu hình provider phù hợp |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có quyền gọi API và model ảnh đủ điều kiện. |
| Kích hoạt | Chọn model ảnh và gửi prompt. |
| Luồng chính | 1. Lấy danh sách model hỗ trợ tạo ảnh.<br>2. Nhập prompt và tùy chọn được schema cho phép.<br>3. Service gọi model/account theo policy ảnh.<br>4. Trả ảnh hoặc dữ liệu đầu ra đúng contract. |
| Luồng thay thế / ngoại lệ | Model không hỗ trợ ảnh, không có quyền, hết quota hoặc trả ảnh lỗi: báo lỗi tương ứng.<br>Không dùng model tạo ảnh để giả đọc hình upload; vision là đường khác. |
| Hậu điều kiện | Có ảnh đầu ra khi provider thành công. |
| Quy tắc nghiệp vụ / giới hạn | Endpoint tiện ích không tự bảo đảm đã lưu artifact Study hoặc message Chat.<br>Ảnh AI có thể sai chữ/công thức; không dùng làm bằng chứng factual. |

### API liên quan

- `POST /api/v1/images/generate` (API-124): [generate_image](../../server/app/api/v1/images.py) (dòng 71)
- `GET /api/v1/images/models` (API-125): [get_image_models](../../server/app/api/v1/images.py) (dòng 120)

## UC-051 - Quản trị người dùng và bảo vệ tài khoản quản trị cuối

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản trị người dùng và bảo vệ tài khoản quản trị cuối |
| Tác nhân | ADMIN đang hoạt động |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên ADMIN; thao tác đúng phạm vi quản trị. |
| Kích hoạt | Mở danh sách người dùng hoặc thay đổi tài khoản. |
| Luồng chính | 1. Liệt kê/tìm người dùng, tạo tài khoản hoặc cập nhật hồ sơ/avatar.<br>2. Với đổi role/activation, lấy khóa giao dịch và kiểm lại ADMIN của người gọi.<br>3. Bảo vệ invariant còn ít nhất một ADMIN đang hoạt động.<br>4. Đặt lại mật khẩu hoặc thu hồi session khi cần; trả kết quả quản trị. |
| Luồng thay thế / ngoại lệ | Hai ADMIN đồng thời hạ/vô hiệu hóa nhau phải bị serialize và kiểm lại quyền.<br>Không được vô hiệu hóa/hạ quyền ADMIN hoạt động cuối; dữ liệu/avatar không hợp lệ bị từ chối. |
| Hậu điều kiện | Tài khoản và session phản ánh thao tác hợp lệ; invariant quản trị được giữ. |
| Quy tắc nghiệp vụ / giới hạn | Không thử destructive last-admin trên tài khoản quản trị duy nhất của deployment.<br>Quyền ADMIN toàn cục không mặc định bỏ private ACL của Agent/Memori.<br>Riêng GET avatar là public có chủ đích để thẻ img trình duyệt đọc được; upload/xóa avatar và quản trị hồ sơ vẫn kiểm ADMIN. Không suy toàn bộ /admin đều public từ ngoại lệ ảnh này. |

### API liên quan

- `GET /api/v1/admin/users` (API-001): [list_users](../../server/app/api/v1/admin.py) (dòng 81)
- `POST /api/v1/admin/users` (API-002): [create_user](../../server/app/api/v1/admin.py) (dòng 136)
- `PATCH /api/v1/admin/users/{user_id}` (API-003): [update_user](../../server/app/api/v1/admin.py) (dòng 242)
- `DELETE /api/v1/admin/users/{user_id}/avatar` (API-004): [delete_user_avatar](../../server/app/api/v1/admin.py) (dòng 220)
- `GET /api/v1/admin/users/{user_id}/avatar` (API-005): [get_user_avatar](../../server/app/api/v1/admin.py) (dòng 160)
- `POST /api/v1/admin/users/{user_id}/avatar` (API-006): [upload_user_avatar](../../server/app/api/v1/admin.py) (dòng 189)
- `POST /api/v1/admin/users/{user_id}/reset-password` (API-007): [reset_user_password](../../server/app/api/v1/admin.py) (dòng 292)
- `POST /api/v1/admin/users/{user_id}/revoke-sessions` (API-008): [revoke_user_sessions](../../server/app/api/v1/admin.py) (dòng 314)
- `PATCH /api/v1/admin/users/{user_id}/role` (API-009): [update_user_role](../../server/app/api/v1/admin.py) (dòng 269)

## UC-052 - Quản trị workspace và chuyển chủ sở hữu

| Mục | Nội dung |
|---|---|
| Mục tiêu | Quản trị workspace và chuyển chủ sở hữu |
| Tác nhân | ADMIN |
| Phạm vi | Tính năng hiện hành; giới hạn riêng ghi tại luồng thay thế. |
| Tiền điều kiện | Có phiên ADMIN và workspace/người dùng hợp lệ. |
| Kích hoạt | Quản trị workspace của người dùng. |
| Luồng chính | 1. Đọc workspace của user hoặc tạo workspace theo yêu cầu quản trị.<br>2. Chọn cập nhật/xóa workspace, sửa/gỡ membership hoặc chuyển OWNER.<br>3. Khóa workspace dùng chung với flow membership thông thường và kiểm lại dữ liệu hiện hành.<br>4. Commit thay đổi và trả danh sách/quyền mới. |
| Luồng thay thế / ngoại lệ | Mục tiêu không hợp lệ hoặc không đáp ứng invariant ownership: từ chối.<br>Chuyển đồng thời không được để hai OWNER hoặc để OWNER cũ ghi tiếp sau khi đã mất quyền. |
| Hậu điều kiện | Workspace và membership nhất quán với ownership cuối. |
| Quy tắc nghiệp vụ / giới hạn | Chuyển OWNER là flow quản trị riêng, không giả thành member role update thông thường.<br>Khóa và refresh membership sau khi chờ để tránh quyền stale. |

### API liên quan

- `GET /api/v1/admin/users/{user_id}/workspaces` (API-010): [list_user_workspaces](../../server/app/api/v1/admin.py) (dòng 341)
- `POST /api/v1/admin/users/{user_id}/workspaces` (API-011): [create_user_workspace](../../server/app/api/v1/admin.py) (dòng 363)
- `DELETE /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership` (API-012): [remove_user_workspace_membership](../../server/app/api/v1/admin.py) (dòng 424)
- `PATCH /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership` (API-013): [update_user_workspace_membership](../../server/app/api/v1/admin.py) (dòng 406)
- `DELETE /api/v1/admin/workspaces/{workspace_id}` (API-014): [delete_workspace](../../server/app/api/v1/admin.py) (dòng 390)
- `PATCH /api/v1/admin/workspaces/{workspace_id}` (API-015): [update_workspace](../../server/app/api/v1/admin.py) (dòng 376)
- `POST /api/v1/admin/workspaces/{workspace_id}/transfer-owner` (API-016): [transfer_workspace_owner](../../server/app/api/v1/admin.py) (dòng 438)

## UC-053 - Kiểm kê OAuth CloudCode legacy

| Mục | Nội dung |
|---|---|
| Mục tiêu | Kiểm kê OAuth CloudCode legacy |
| Tác nhân | Người gọi route legacy; Google |
| Phạm vi | Legacy / hạn chế; không thuộc đường liên kết CloudCode khuyến nghị. |
| Tiền điều kiện | Route legacy vẫn được mount trong source hiện hành. |
| Kích hoạt | Gọi /api/v1/oauth/* trực tiếp. |
| Luồng chính | 1. Route login tạo URL Google theo cấu hình legacy.<br>2. Callback nhận code/state và xử lý credential theo implementation legacy.<br>3. Trang accounts trả HTML danh sách theo handler hiện hành. |
| Luồng thay thế / ngoại lệ | Thiếu cấu hình hoặc callback lỗi: trả phản hồi legacy tương ứng.<br>Không có dependency JWT và state cố định ở flow này: không mô tả là liên kết account cá nhân đã harden. |
| Hậu điều kiện | Ghi nhận contract legacy đang tồn tại, không khuyến nghị dùng làm flow sản phẩm. |
| Quy tắc nghiệp vụ / giới hạn | Ưu tiên /api/v1/cloudcode/oauth/*; cần đánh giá/retire legacy riêng.<br>Đặc tả này không sửa lỗ hổng hoặc chứng nhận an toàn của legacy. |

### API liên quan

- `GET /api/v1/oauth/accounts` (API-162): [list_accounts](../../server/app/api/v1/oauth.py) (dòng 150)
- `GET /api/v1/oauth/google/callback` (API-163): [google_callback](../../server/app/api/v1/oauth.py) (dòng 40)
- `GET /api/v1/oauth/google/login` (API-164): [google_login](../../server/app/api/v1/oauth.py) (dòng 23)

## UC-054 - Kiểm kê RAG compatibility chưa hoàn thiện

| Mục | Nội dung |
|---|---|
| Mục tiêu | Kiểm kê RAG compatibility chưa hoàn thiện |
| Tác nhân | Người gọi compatibility API |
| Phạm vi | Compatibility / placeholder; không phải Use Case RAG hoàn chỉnh đã triển khai. |
| Tiền điều kiện | /api/rag được mount; hành vi tùy cờ cấu hình. |
| Kích hoạt | Gọi status, ingest hoặc query compatibility. |
| Luồng chính | 1. Đọc status để biết trạng thái cấu hình.<br>2. Nếu gọi ingest, handler kiểm cờ nhưng hiện còn placeholder.<br>3. Nếu gọi query, handler gọi provider trực tiếp và trả contexts rỗng theo source. |
| Luồng thay thế / ngoại lệ | RAG bị tắt: handler có thể trả 501 theo nhánh.<br>Không có JWT dependency tại router; không dùng đường này thay Chat có ACL. |
| Hậu điều kiện | Phản ánh đúng hành vi compatibility, không có bằng chứng đã ingest/retrieve thật. |
| Quy tắc nghiệp vụ / giới hạn | Không mô tả /api/rag/query như hybrid multimodal RAG.<br>API upload và /api/v1/chat/stream mới là đường sản phẩm tương ứng. |

### API liên quan

- `POST /api/rag/ingest` (API-172): [ingest_document](../../server/app/api/v1/rag.py) (dòng 16)
- `POST /api/rag/query` (API-173): [query_rag](../../server/app/api/v1/rag.py) (dòng 42)
- `GET /api/rag/status` (API-174): [get_rag_status](../../server/app/api/v1/rag.py) (dòng 88)

