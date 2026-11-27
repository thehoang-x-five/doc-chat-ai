# Use Case Specifications

Current set: 70 use cases. Backend compatibility is distinguished from active UI.

## UC-001 - Đăng ký tài khoản

Actor: Khách

Group: Danh tính

Availability: current

### Preconditions

- Chưa có tài khoản phù hợp; dịch vụ xác thực và Redis hoạt động.

### Trigger

- Khách gửi biểu mẫu đăng ký.

### Main Flow

- Nhập email, mật khẩu và thông tin được schema chấp nhận.
- Máy chủ chuẩn hóa email, kiểm tra dữ liệu và giới hạn tần suất.
- Kiểm tra tài khoản đã tồn tại, băm mật khẩu và tạo người dùng theo service.
- Trả kết quả đăng ký; giao diện chuyển sang bước xác thực hoặc đăng nhập theo kết quả.

### Alternatives

- Email trùng hoặc dữ liệu sai: từ chối, không tạo thêm tài khoản.
- Redis không khả dụng: trả 503 trước khi xử lý credential; vượt giới hạn: 429.

### Postconditions

- Tài khoản hợp lệ được lưu hoặc không có tài khoản mới khi yêu cầu thất bại.

### Rules

- Mật khẩu mới 8..64 ký tự; không lưu mật khẩu thô.
- Đăng ký không tự cấp ADMIN hoặc quyền workspace của người khác.

### Implementation

- server/app/api/v1/auth.py

### Http Operations

- POST /api/v1/auth/register

## UC-002 - Đăng nhập bằng mật khẩu

Actor: Khách

Group: Danh tính

Availability: current

### Preconditions

- Có tài khoản đang hoạt động; biết email và mật khẩu.

### Trigger

- Người dùng bấm đăng nhập.

### Main Flow

- Nhập email và mật khẩu.
- Máy chủ áp dụng rate limit, chuẩn hóa email và xác minh hash mật khẩu.
- Kiểm tra trạng thái tài khoản và tạo phiên refresh gắn với người dùng.
- Cấp access JWT gắn sid và thông tin phiên cho client.

### Alternatives

- Sai thông tin: trả lỗi xác thực chung; email không tồn tại vẫn thực hiện dummy hash verification.
- Tài khoản bị vô hiệu hóa hoặc quá tần suất: từ chối; không cấp phiên.

### Postconditions

- Có phiên hợp lệ để truy cập API được bảo vệ.

### Rules

- Token hợp lệ chưa đủ: request còn kiểm tra sid và trạng thái user.
- Không ghi credential vào URL hoặc log.

### Implementation

- server/app/api/v1/auth.py

### Http Operations

- POST /api/v1/auth/login

## UC-003 - Xác minh email bằng OTP

Actor: Khách / người dùng

Group: Danh tính

Availability: current

### Preconditions

- SMTP và Redis được cấu hình; mục đích OTP thuộc tập schema cho phép.

### Trigger

- Yêu cầu gửi hoặc xác minh OTP.

### Main Flow

- Nhập email và mục đích xác minh.
- Máy chủ lấy lease theo mailbox và gửi mã qua SMTP ngoài event loop.
- Người dùng nhập sáu chữ số ASCII còn hạn.
- Redis kiểm tra email, mục đích, hash mã và số lần thử bằng thao tác nguyên tử.

### Alternatives

- Yêu cầu đồng thời hoặc vượt tần suất: 429; không nói rằng mã đã gửi nếu SMTP chưa nhận.
- SMTP/Redis lỗi: trả lỗi phù hợp; mã sai, hết hạn hoặc đã consume không được dùng.

### Postconditions

- Có kết quả xác minh gắn đúng mã/email/intent; thao tác nhạy cảm vẫn phải consume mã đúng.

### Rules

- SMTP chấp nhận không chứng minh thư đã vào inbox.
- Không dùng một cờ verified chung cho mọi intent; mã chỉ consume một lần.

### Implementation

- server/app/api/v1/auth.py

### Http Operations

- POST /api/v1/auth/otp/request
- POST /api/v1/auth/otp/verify

## UC-004 - Khôi phục hoặc thay đổi mật khẩu

Actor: Người dùng / khách quên mật khẩu

Group: Danh tính

Availability: current

### Preconditions

- Có tài khoản và điều kiện xác minh của từng flow.

### Trigger

- Gửi yêu cầu đặt lại hoặc đổi mật khẩu.

### Main Flow

- Chọn password_reset bằng email OTP hoặc password_change theo luồng có mật khẩu hiện tại.
- Cung cấp dữ liệu xác minh và mật khẩu mới.
- Máy chủ kiểm tra intent, consume OTP khi được yêu cầu và cập nhật hash mật khẩu.
- Thu hồi toàn bộ refresh session; người dùng đăng nhập lại bằng mật khẩu mới.

### Alternatives

- Mật khẩu hiện tại hoặc OTP sai: không thay đổi tài khoản.
- Mã đã dùng/hết hạn hoặc backend xác minh lỗi: từ chối; không báo thành công giả.

### Postconditions

- Mật khẩu được cập nhật khi xác minh thành công; phiên cũ không còn hợp lệ.

### Rules

- Áp dụng được flow khôi phục cho tài khoản tạo bằng Google chưa biết mật khẩu nội bộ.
- Không đưa mã OTP vào log; không bỏ qua intent-bound verification.

### Implementation

- server/app/api/v1/auth.py

### Http Operations

- POST /api/v1/auth/change-password
- POST /api/v1/auth/forgot-password

## UC-005 - Đăng nhập ứng dụng bằng Google

Actor: Khách; Google OAuth

Group: Danh tính

Availability: current

### Preconditions

- Cấu hình Google OAuth hợp lệ; frontend origin thuộc allowlist.

### Trigger

- Chọn đăng nhập Google.

### Main Flow

- Frontend tạo browser verifier theo tab và gửi hash cùng origin khi bắt đầu.
- Backend lưu state có hạn vào Redis rồi chuyển tới Google.
- Callback consume state, kiểm Google ID/email đã xác minh và tạo exchange code dùng một lần.
- Frontend gửi exchange code cùng verifier để nhận phiên; xóa query OAuth khỏi URL.

### Alternatives

- Thiếu cấu hình: trả về lỗi cấu hình, không tạo state giả.
- State/code hết hạn, đã dùng, verifier không khớp hoặc email gắn Google ID khác: từ chối ghép tài khoản.

### Postconditions

- Có phiên ứng dụng cho danh tính được xác minh; có thể liên kết CloudCode nếu Google cấp credential phù hợp.

### Rules

- Application token không nằm trong redirect URL.
- Không chiếm legacy CloudCode account chỉ vì trùng email; Google consent thật phụ thuộc môi trường.

### Implementation

- server/app/api/v1/auth.py

### Http Operations

- GET /api/v1/auth/google/callback
- GET /api/v1/auth/google/login
- POST /api/v1/auth/google/exchange

## UC-006 - Làm mới và kết thúc phiên

Actor: Người dùng đã đăng nhập

Group: Danh tính

Availability: current

### Preconditions

- Có refresh token hoặc phiên access còn hiệu lực tương ứng.

### Trigger

- Access hết hạn hoặc người dùng đăng xuất.

### Main Flow

- Client dùng refresh token để yêu cầu cặp token mới khi cần.
- Backend tra hash và khóa hàng phiên để xoay token an toàn.
- Các request frontend dùng chung một lượt refresh, retry với token mới.
- Khi đăng xuất, thu hồi phiên đã xác thực và xóa credential cục bộ.

### Alternatives

- Refresh đã bị thu hồi/hết hạn: yêu cầu đăng nhập lại.
- Logout mạng lỗi: client vẫn xóa local credential nhưng cảnh báo chưa xác nhận thu hồi phía server.

### Postconditions

- Phiên được xoay hoặc kết thúc; không sử dụng lại refresh token đã consume.

### Rules

- sid của access JWT phải thuộc user và chưa bị thu hồi.
- Không đồng nhất xóa token trình duyệt với thu hồi thành công trên server.

### Implementation

- server/app/api/v1/auth.py

### Http Operations

- POST /api/v1/auth/logout
- POST /api/v1/auth/refresh

## UC-007 - Xem hồ sơ và hoạt động tài khoản

Actor: Người dùng đã đăng nhập

Group: Danh tính

Availability: current

### Preconditions

- Có phiên hợp lệ.

### Trigger

- Mở hồ sơ hoặc hoạt động gần đây.

### Main Flow

- Gọi API hồ sơ hiện tại.
- Máy chủ xác định user từ phiên thay vì ID tùy ý.
- Truy vấn các bản ghi hoạt động còn tồn tại của chính user, giới hạn và sắp theo thời gian.
- Hiển thị hồ sơ và dòng thời gian trả về.

### Alternatives

- Phiên không còn hợp lệ: 401.
- Bản ghi đã xóa hoặc workspace đã mất quyền không xuất hiện đầy đủ trong dòng thời gian.

### Postconditions

- Người dùng đọc thông tin thuộc phạm vi tài khoản.

### Rules

- Đây không phải audit log bất biến hoặc lịch sử mọi lần đăng nhập.
- Không dùng recent activity để khẳng định đã truy vết mọi thao tác đã xóa.

### Implementation

- server/app/api/v1/auth.py

### Http Operations

- GET /api/v1/auth/me
- GET /api/v1/auth/recent-activity

## UC-008 - Tạo, chọn và xem tổng quan workspace

Actor: Người dùng đã đăng nhập

Group: Workspace

Availability: current

### Preconditions

- Có phiên hợp lệ.

### Trigger

- Mở danh sách hoặc tạo workspace.

### Main Flow

- Xem các workspace được phép tham gia.
- Gửi tên và thuộc tính khi tạo mới.
- Máy chủ tạo workspace và membership phù hợp trong giao dịch.
- Chọn workspace để đọc chi tiết, tổng quan và học liệu trong phạm vi membership.

### Alternatives

- Dữ liệu không hợp lệ: 422; workspace không tồn tại hoặc không có quyền: từ chối.
- Thống kê chưa có dữ liệu phải hiển thị tình trạng rỗng, không suy thành lỗi provider.

### Postconditions

- Có workspace mới hoặc workspace hiện có được chọn.

### Rules

- Không suy quyền truy cập từ việc biết UUID.
- Tổng quan chịu scope workspace của request.

### Implementation

- server/app/api/v1/workspaces.py

### Http Operations

- GET /api/v1/workspaces
- GET /api/v1/workspaces/{workspace_id}
- GET /api/v1/workspaces/{workspace_id}/documents
- GET /api/v1/workspaces/{workspace_id}/overview
- POST /api/v1/workspaces

## UC-009 - Quản lý cấu hình và vòng đời workspace

Actor: OWNER; thành viên rời workspace

Group: Workspace

Availability: current

### Preconditions

- Membership còn hiệu lực; người đổi cấu hình/xóa là OWNER.

### Trigger

- Sửa, xóa hoặc rời workspace.

### Main Flow

- Đọc workspace và quyền hiện tại.
- Gửi yêu cầu đổi cấu hình, xóa hoặc rời workspace.
- Backend khóa hàng workspace và kiểm tra lại quyền sau khi chờ khóa.
- Áp dụng thay đổi rồi cập nhật danh sách workspace trên client.

### Alternatives

- EDITOR/VIEWER không được đổi cấu hình hoặc xóa workspace.
- OWNER không được tự rời bằng API này; cần chuyển quyền theo flow quản trị.

### Postconditions

- Thay đổi được lưu khi quyền hợp lệ; tài nguyên ngoài scope không bị thay đổi.

### Rules

- Global ADMIN và OWNER workspace là hai loại quyền khác nhau.
- Không tuyên bố signed URL cũ mất hiệu lực ngay sau khi xóa membership.

### Implementation

- server/app/api/v1/workspaces.py

### Http Operations

- DELETE /api/v1/admin/workspaces/{workspace_id}
- DELETE /api/v1/workspaces/{workspace_id}
- POST /api/v1/workspaces/{workspace_id}/leave
- PUT /api/v1/workspaces/{workspace_id}

## UC-010 - Quản lý thành viên và vai trò workspace

Actor: OWNER

Group: Workspace

Availability: current

### Preconditions

- Đang là OWNER của workspace.

### Trigger

- Mở danh sách thành viên và thêm/sửa/xóa membership.

### Main Flow

- Đọc danh sách thành viên.
- Nhập email chuẩn hóa hoặc chọn membership cần thay đổi.
- Máy chủ khóa workspace và kiểm tra lại OWNER trước khi ghi.
- Thêm thành viên, đổi vai trò hoặc gỡ membership, rồi trả danh sách cập nhật.

### Alternatives

- Thêm đồng thời cùng thành viên: một thành công, yêu cầu trùng trả 409 có kiểm soát.
- Không có membership: 404; không tự hạ quyền hoặc xóa OWNER qua flow thông thường.

### Postconditions

- Membership phản ánh thao tác hợp lệ.

### Rules

- Khóa workspace dùng chung với chuyển ownership quản trị.
- Không khẳng định mọi job đang chạy dừng tức thì sau thu hồi membership.

### Implementation

- server/app/api/v1/workspaces.py

### Http Operations

- DELETE /api/v1/workspaces/{workspace_id}/members/{user_id}
- GET /api/v1/workspaces/{workspace_id}/members
- POST /api/v1/workspaces/{workspace_id}/members
- PUT /api/v1/workspaces/{workspace_id}/members/{user_id}

## UC-011 - Tải tệp và xác nhận presigned upload

Actor: OWNER / EDITOR trong workspace

Group: Học liệu

Availability: current

### Preconditions

- Có quyền ghi học liệu; loại và kích thước tệp được admission chấp nhận.

### Trigger

- Chọn tệp tải trực tiếp hoặc tải qua presigned URL.

### Main Flow

- Gửi multipart hoặc xin URL ký rồi tải object lên kho.
- Máy chủ kiểm tra workspace, loại tệp, dung lượng và điều kiện chống trùng.
- Với presigned upload, gửi confirm để xác nhận object và tạo version/job theo pipeline chuẩn.
- Worker trích xuất, chia chunk và lập chỉ mục; UI theo dõi trạng thái thay vì coi HTTP upload là READY.

### Alternatives

- File trùng được trả lỗi nghiệp vụ dễ đọc; không xuất thô JSON lỗi ra thông báo.
- Object thiếu/sai metadata hoặc tệp không hỗ trợ: từ chối; job lỗi không được đánh READY giả.

### Postconditions

- Tệp/version/job hợp lệ được lưu hoặc không tạo kết quả thành công giả.

### Rules

- Video upload trực tiếp bị giới hạn theo admission hiện hành; không suy hỗ trợ từ phần mở rộng.
- Không công bố đầy đủ embedding/index khi mới nhận upload; số embedding phải khớp chunk.

### Implementation

- server/app/api/v1/documents.py
- server/app/api/v1/workspaces.py

### Http Operations

- POST /api/v1/documents/upload
- POST /api/v1/documents/{document_id}/presigned-confirm
- POST /api/v1/workspaces/{workspace_id}/documents/presigned-upload
- POST /api/v1/workspaces/{workspace_id}/documents/upload

## UC-012 - Nhập học liệu từ URL

Actor: OWNER / EDITOR

Group: Học liệu

Availability: current

### Preconditions

- Có quyền ghi workspace; URL hợp lệ theo policy.

### Trigger

- Dán URL vào chức năng nhập học liệu.

### Main Flow

- Gửi URL cùng workspace và thông tin nguồn.
- Máy chủ kiểm tra scheme/host/IP và điều kiện SSRF, kể cả redirect.
- Tải hoặc trích nội dung qua đường xử lý được hỗ trợ.
- Tạo học liệu và job lập chỉ mục, trả trạng thái để theo dõi.

### Alternatives

- URL mạng nội bộ, đích không an toàn hoặc redirect không hợp lệ: từ chối.
- Nguồn không tải được, transcript không có hoặc định dạng không hỗ trợ: báo lỗi có kiểm soát.

### Postconditions

- Học liệu từ URL được đưa vào pipeline được phép.

### Rules

- Nguồn YouTube dựa vào transcript không đồng nghĩa đã xử lý toàn bộ khung hình video.
- Không coi URL nhập được là bằng chứng đã có mọi modality.

### Implementation

- server/app/api/v1/documents.py

### Http Operations

- POST /api/v1/documents/upload-url

## UC-013 - Duyệt kho, đọc và tải học liệu

Actor: Thành viên workspace

Group: Học liệu

Availability: current

### Preconditions

- Còn membership và quyền đọc tài liệu.

### Trigger

- Mở kho hoặc chọn một tài liệu.

### Main Flow

- Liệt kê và lọc học liệu trong workspace.
- Chọn tài liệu để lấy metadata, phiên bản và khả năng chỉ mục.
- Đọc nội dung/chunk hoặc mở tệp theo kiểu dữ liệu; bảng tính giữ cấu trúc hàng/cột ở UI.
- Tải tệp gốc nếu người dùng yêu cầu và còn quyền.

### Alternatives

- Tài liệu chưa sẵn sàng: hiển thị trạng thái, không giả có nội dung.
- Tài liệu mất quyền, đã xóa hoặc object không tồn tại: trả lỗi thay vì lộ nội dung ngoài workspace.

### Postconditions

- Người dùng đọc hoặc tải nguồn được phép; không sửa học liệu.

### Rules

- Chunk metadata/capabilities phản ánh dữ liệu thực đã xử lý.
- GET nội dung không tự chứng minh native visual retrieval đã thành công.

### Implementation

- server/app/api/v1/documents.py

### Http Operations

- GET /api/v1/documents
- GET /api/v1/documents/{document_id}
- GET /api/v1/documents/{document_id}/chunks
- GET /api/v1/documents/{document_id}/download
- GET /api/v1/documents/{document_id}/text
- GET /api/v1/documents/{document_id}/versions

## UC-014 - Lưu trữ, khôi phục và xóa học liệu

Actor: Người có quyền ghi học liệu

Group: Học liệu

Availability: current

### Preconditions

- Học liệu thuộc workspace được phép quản lý.

### Trigger

- Chọn archive, restore hoặc delete.

### Main Flow

- Xác định học liệu và trạng thái hiện tại.
- Gửi thao tác vòng đời phù hợp.
- Backend kiểm tra quyền và thực hiện thay đổi cùng xử lý dữ liệu liên quan theo service.
- Client làm mới danh sách, bộ lọc và lựa chọn nguồn Chat/Study.

### Alternatives

- Không có quyền hoặc học liệu không tồn tại: từ chối.
- Dữ liệu index/kho object phụ thuộc tác vụ dọn của hệ thống; lỗi phải được báo, không tự kết luận đã xóa mọi bản sao.

### Postconditions

- Trạng thái học liệu thay đổi theo kết quả giao dịch.

### Rules

- Archive khác xóa vĩnh viễn.
- Không dùng tài liệu đã bị loại khỏi scope để tạo citation mới.

### Implementation

- server/app/api/v1/documents.py

### Http Operations

- DELETE /api/v1/documents/{document_id}
- POST /api/v1/documents/{document_id}/archive
- POST /api/v1/documents/{document_id}/restore

## UC-015 - Lập chỉ mục lại và làm giàu đa phương thức

Actor: Người có quyền ghi; worker xử lý

Group: Học liệu

Availability: current

### Preconditions

- Tệp/version hợp lệ và tồn tại; dịch vụ xử lý cần thiết hoạt động.

### Trigger

- Yêu cầu reindex hoặc retry enrichment.

### Main Flow

- Người dùng gửi yêu cầu theo document/version hiện hành.
- Service kiểm tra quyền, trạng thái và chống xử lý trùng rồi xếp job.
- Worker tạo chunk/embedding và dữ liệu bảng/ảnh/provenance theo loại nguồn.
- Chỉ công bố index/enrichment khi qua điều kiện nhất quán; lưu lỗi khi không đạt.

### Alternatives

- Thiếu embedding, parser lỗi hoặc dữ liệu rỗng: fail-closed thay vì READY sai.
- Graph/model phụ trợ không khả dụng: thể hiện degraded/pending/failed theo capability, không coi là đủ mọi modality.

### Postconditions

- Index/capability mới được công bố khi hợp lệ; job lỗi có thông tin để thử lại.

### Rules

- OCR, embedding, rerank là tool/service, không phải bốn Agent độc lập.
- Native modality và text extraction là các đường khác nhau; không bảo đảm mọi câu hỏi đều chọn đúng modality.

### Implementation

- server/app/api/v1/documents.py

### Http Operations

- POST /api/v1/documents/{document_id}/reindex
- POST /api/v1/documents/{document_id}/retry-enrichment

## UC-016 - Tổ chức danh mục học liệu

Actor: Thành viên có quyền tương ứng

Group: Học liệu

Availability: current

### Preconditions

- Có workspace và quyền đọc/ghi theo thao tác.

### Trigger

- Mở hoặc chỉnh danh mục.

### Main Flow

- Liệt kê các danh mục.
- Tạo/sửa/xóa danh mục hoặc gán tài liệu vào danh mục.
- Nếu chọn phân loại/tóm tắt AI, máy chủ dùng nguồn và provider theo cấu hình.
- Lưu kết quả và làm mới danh mục/tài liệu liên quan.

### Alternatives

- Danh mục/tài liệu khác workspace hoặc không có quyền: từ chối.
- AI thất bại: báo lỗi của thao tác, không nhận là đã phân loại/tóm tắt thành công.

### Postconditions

- Cấu trúc phân loại được cập nhật trong scope.

### Rules

- Danh mục không thay thế ACL của tài liệu.
- Lỗi provider không được biến thành số liệu thống kê giả.

### Implementation

- server/app/api/v1/categories.py

### Http Operations

- DELETE /api/v1/categories/{category_id}
- GET /api/v1/categories/{workspace_id}
- POST /api/v1/categories/documents/{document_id}/categorize
- POST /api/v1/categories/{category_id}/refresh-summary
- POST /api/v1/categories/{workspace_id}
- PUT /api/v1/categories/documents/{document_id}/category
- PUT /api/v1/categories/{category_id}

## UC-017 - Quản lý hội thoại và ghi chú

Actor: Thành viên workspace

Group: Chat

Availability: current

### Preconditions

- Có membership workspace.

### Trigger

- Mở danh sách hoặc thực hiện thao tác hội thoại.

### Main Flow

- Tạo hội thoại hoặc đọc danh sách phân trang.
- Mở chi tiết, lịch sử, thống kê hoặc ảnh workspace.
- Đổi tiêu đề, ghi chú, ghim/lưu trữ theo nhu cầu.
- Xóa một/nhiều hội thoại rồi revalidate danh sách đang hoạt động và lưu trữ.

### Alternatives

- Bulk delete chỉ nhận tối đa số lượng schema cho phép; kiểm ACL toàn bộ yêu cầu.
- Hội thoại không tồn tại hoặc mất quyền: từ chối; danh sách không được cộng trùng qua các trang.

### Postconditions

- Metadata và danh sách hội thoại đồng bộ với server.

### Rules

- Server trả total thực; UI không coi trang đầu là toàn bộ dữ liệu.
- Xóa nhiều hội thoại không được bỏ kiểm workspace của từng ID.

### Implementation

- server/app/api/v1/chat.py

### Http Operations

- DELETE /api/v1/chat/conversations/{conversation_id}
- GET /api/v1/chat/conversations/{conversation_id}
- GET /api/v1/chat/conversations/{conversation_id}/messages
- GET /api/v1/chat/conversations/{conversation_id}/stats
- GET /api/v1/chat/workspace/{workspace_id}/images
- GET /api/v1/chat/workspaces/{workspace_id}/conversations
- POST /api/v1/chat/conversations/bulk-delete
- POST /api/v1/chat/workspaces/{workspace_id}/conversations
- PUT /api/v1/chat/conversations/{conversation_id}
- PUT /api/v1/chat/conversations/{conversation_id}/archive
- PUT /api/v1/chat/conversations/{conversation_id}/note
- PUT /api/v1/chat/conversations/{conversation_id}/pin

## UC-018 - Hỏi đáp và theo dõi câu trả lời Chat

Actor: Thành viên workspace; provider AI

Group: Chat

Availability: current

### Preconditions

- Có hội thoại, nguồn và model hợp lệ; còn quyền workspace.

### Trigger

- Gửi câu hỏi bằng giao diện streaming hoặc buffered.

### Main Flow

- Client gửi câu hỏi, conversation, nguồn chọn và model; một luồng Chat kết hợp.
- Backend kiểm quyền, rate limit, lock hội thoại/dedup, guardrails và PII.
- Router chọn đường trả lời phù hợp: xã giao/công cụ, RAG, AI trực tiếp, ảnh hoặc Agent.
- Stream token/citation/metadata và các thay thế hợp lệ; lưu message rồi phát SAVED/DONE.
- Client đồng bộ lại message theo ID đã lưu và trạng thái terminal thực.

### Alternatives

- Guardrail bị chặn hoặc checker lỗi fail-closed: không gọi downstream AI bằng query gốc.
- Provider lỗi trước token có thể fallback theo policy; sau token không âm thầm đổi model.
- SSE lỗi sau HTTP 200 phải đọc event lỗi; DONE không tự có nghĩa Agent accepted.

### Postconditions

- Có câu trả lời được lưu đúng hoặc lỗi có kiểm soát; không thêm hai USER bubble cho một request trùng.

### Rules

- Chat thống nhất giữ source scope, claim về học liệu cần nguồn; không giả citation khi thiếu bằng chứng.
- Không còn selector mode nguồn; recent history/summary và approved memory giữ ngữ cảnh, tạo ảnh cần bật cờ.
- Hybrid được phối hợp AI và nguồn; không bịa citation hoặc gán thiếu bằng chứng thành kết luận chắc chắn.
- execution_mode (auto/fast/rag/multi_agent), capability route và workflow P0–P3 là ba lớp khác nhau.
- Ở entry Chat hiện hành, document_ids=[] được chuẩn hóa về None; [] không bảo đảm không truy hồi. Muốn giới hạn nguồn cần truyền danh sách ID cụ thể.

### Implementation

- server/app/api/v1/chat.py

### Http Operations

- POST /api/v1/chat/conversations/{conversation_id}/messages
- POST /api/v1/chat/stream

## UC-019 - Sửa câu hỏi và thay thế nhánh hội thoại

Actor: Người dùng có quyền sửa tin nhắn USER

Group: Chat

Availability: current

### Preconditions

- Có tin nhắn USER đích và nhánh hội thoại còn nguyên tại lúc bắt đầu.

### Trigger

- Sửa hoặc xử lý lại câu hỏi trước đó.

### Main Flow

- Server kiểm quyền, lấy lock hội thoại dùng chung với Send và ghi nhận nhánh hiện hành.
- Sinh câu trả lời với lịch sử trước tin nhắn đích, không lấy summary/memory từ tương lai cũ.
- Stage kết quả và các side effect học tập; giữ SAVED cho tới trạng thái terminal thành công.
- Trong giao dịch cuối, kiểm tra nhánh, cập nhật USER, thay nhánh cũ và commit kết quả; sau commit mới dispatch Study đã stage.

### Alternatives

- ERROR, FAILED, disconnect hoặc branch conflict: rollback, giữ nhánh cũ; không publish Study job đã stage.
- Edit/Send đồng thời phải chịu cơ chế serialization/conflict; không ghép assistant của hai nhánh.

### Postconditions

- Nhánh thay thế nguyên tử khi thành công; khi lỗi nội dung và nhánh cũ còn nguyên.

### Rules

- Không coi mọi DONE là thành công; kiểm terminal Agent.
- Không commit assistant riêng ở cache/guardrail/sanitizer trong edit; không có artifact chạy mồ côi từ edit lỗi.

### Implementation

- server/app/api/v1/chat.py

### Http Operations

- PUT /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit

## UC-020 - Kiểm tra trích dẫn và tìm lịch sử trò chuyện

Actor: Thành viên workspace

Group: Chat

Availability: current

### Preconditions

- Có quyền đọc tin nhắn/nguồn tương ứng.

### Trigger

- Bấm citation hoặc tìm tin nhắn.

### Main Flow

- Tìm từ khóa trong phạm vi workspace hoặc chọn marker nguồn.
- Lấy danh sách citation thật của message.
- UI ánh xạ marker theo định danh chunk và thứ tự hiển thị; mở nguồn/provenance tương ứng.
- Người dùng đối chiếu nội dung đã trả lời với đoạn trích.

### Alternatives

- Chunk không tồn tại hoặc không được phép: không tạo source giả.
- Nguồn không được final answer trích có thể bị gỡ sau correction; UI phải cập nhật chứ không giữ nguồn cũ thừa.

### Postconditions

- Truy xuất được nguồn thật trong scope hoặc thông báo giới hạn.

### Rules

- DB provenance của metadata tool không giả thành numbered Chunk citation.
- Có citation không tự chứng minh mọi claim semantic đều đúng.

### Implementation

- server/app/api/v1/chat.py

### Http Operations

- GET /api/v1/chat/messages/{message_id}/citations
- GET /api/v1/chat/workspaces/{workspace_id}/search-messages

## UC-021 - Theo dõi tiến trình và kiểm chứng đa tác tử

Actor: Chủ Agent Run còn membership

Group: Agent

Availability: current

### Preconditions

- Có Agent Run thuộc người dùng và workspace còn truy cập được.

### Trigger

- Mở trace hoặc tải lại tiến trình.

### Main Flow

- Lấy trạng thái run cùng plan, budget và provenance.
- Đọc steps và events sau sequence đã nhận để dựng tiến trình không trùng.
- Đọc verification/decision và recommendation đã được phép công bố.
- UI hiển thị từng bước có ý nghĩa, phân biệt completed/refused/failed và kết quả đã lưu.

### Alternatives

- User khác cùng workspace biết run ID vẫn không được đọc dữ liệu học tập cá nhân.
- Chưa đủ bằng chứng: trả phần có căn cứ cùng giới hạn theo policy; lỗi thực thi không được giả là controlled refusal.

### Postconditions

- Trace được dựng từ dữ liệu persisted trong scope.

### Rules

- Coordinator, Evidence, Learning Decision có điều kiện và Critic chạy theo budget, không lưu chain-of-thought.
- Durable recovery dùng lease/checkpoint và ngân sách; không tự suy exactly-once mọi API bên ngoài.
- Điểm quyết định là heuristic, không phải xác suất thành công đã hiệu chuẩn.
- Workflow P0–P3 và Agent/Team độc lập có runtime khác nhau; việc đọc trace không chứng minh chất lượng trả lời.

### Implementation

- server/app/api/v1/agent_runs.py

### Http Operations

- GET /api/v1/agent-runs/{run_id}
- GET /api/v1/agent-runs/{run_id}/decisions
- GET /api/v1/agent-runs/{run_id}/events
- GET /api/v1/agent-runs/{run_id}/recommendations
- GET /api/v1/agent-runs/{run_id}/steps

## UC-022 - Phê duyệt hành động học tập do Agent đề xuất

Actor: Chủ yêu cầu phê duyệt

Group: Agent

Availability: current

### Preconditions

- Có approval pending hợp lệ, recommendation đã qua gate và membership còn hiệu lực.

### Trigger

- Chấp thuận hoặc từ chối đề xuất.

### Main Flow

- Người dùng đọc action, lý do, nguồn và lựa chọn thay thế.
- Gửi quyết định với ID approval.
- Backend khóa/kiểm owner, membership và trạng thái; chống resolve lặp.
- Ghi quyết định và thực hiện/xếp tác vụ được cho phép nếu được chấp thuận.

### Alternatives

- Approval đã resolve: xử lý idempotent/conflict theo hợp đồng; không tạo nhiều tác vụ.
- Từ chối hoặc mất membership: không chạy hành động; chưa đủ bằng chứng không được publish approval như accepted.

### Postconditions

- Approval có quyết định terminal và side effect được giới hạn.

### Rules

- Không lưu kế hoạch dài hạn trước phê duyệt khi policy/manual yêu cầu.
- ADMIN không mặc định bỏ owner ACL của dữ liệu học tập cá nhân.
- HumanApproval học tập áp dụng cho quyết định đủ điều kiện của workflow; Actor wait approval được đặc tả riêng ở UC-063.

### Implementation

- server/app/api/v1/agent_runs.py

### Http Operations

- GET /api/v1/agent-runs/{run_id}/approvals
- POST /api/v1/agent-runs/{run_id}/approvals/{approval_id}

## UC-023 - Khám phá model và chọn Auto hoặc thủ công

Actor: Người dùng đã đăng nhập

Group: AI và kết nối

Availability: current

### Preconditions

- Có cấu hình nguồn AI hoặc muốn xem catalog.

### Trigger

- Mở bộ chọn model hoặc chọn Auto.

### Main Flow

- Lấy catalog và lọc theo provider/tính năng/trạng thái.
- Đọc model ID thực, source và trạng thái xác minh/quota được biết.
- Khi Auto, hệ thống phân tích task/độ khó, lọc điều kiện và chọn ứng viên theo routing hiện hành.
- Khi thủ công, gọi đúng model đã ánh xạ theo policy của workflow.

### Alternatives

- Key hợp lệ hoặc quota còn không tự bảo đảm quyền gọi từng model.
- Chưa xác minh không được ghi Sẵn sàng như một lượt gọi đã thành công; model hết quota/không hỗ trợ bị loại theo policy.

### Postconditions

- Người dùng có lựa chọn model rõ nguồn và trạng thái; Auto có lý do routing.

### Rules

- Không hiển thị heuristic Fit như benchmark chất lượng đã kiểm chứng.
- Scoring CloudCode không đồng nghĩa đã xếp hạng động toàn bộ provider.
- Không đổi model sau khi đã stream nội dung; Chat thủ công không tự chuyển model khác.

### Implementation

- server/app/api/v1/models.py

### Http Operations

- GET /api/v1/models
- GET /api/v1/models/available
- GET /api/v1/models/by-provider/{provider}
- GET /api/v1/models/by-type/{model_type}

## UC-024 - Cấu hình và kiểm tra API key cá nhân

Actor: Người dùng đã đăng nhập

Group: AI và kết nối

Availability: current

### Preconditions

- Có credential provider phù hợp.

### Trigger

- Thêm, cập nhật, kiểm tra hoặc xóa API key.

### Main Flow

- Đọc danh sách nguồn đã cấu hình với bí mật được che.
- Gửi credential mới hoặc yêu cầu xóa theo provider.
- Service lưu credential theo user, làm mất hiệu lực cache cấu hình liên quan.
- Kiểm tra provider rồi client revalidate key/model/status và thống kê liên quan.

### Alternatives

- Sai key/thiếu cấu hình: báo trạng thái không dùng được.
- 403, 429, billing hoặc model không hỗ trợ phải phân loại đúng; không biến mọi lỗi thành invalid key.

### Postconditions

- Nguồn cấu hình được cập nhật và UI phản ánh dữ liệu server.

### Rules

- Không đưa full key vào response/log/docs.
- Kiểm tra key/catalog không thay thế live inference của từng model; không suy quota 100% khi không có dữ liệu.

### Implementation

- server/app/api/v1/apikeys.py

### Http Operations

- DELETE /api/v1/apikeys/{provider}
- GET /api/v1/apikeys
- POST /api/v1/apikeys
- POST /api/v1/apikeys/{provider}/test

## UC-025 - Liên kết tài khoản CloudCode qua OAuth

Actor: Người dùng; Google OAuth

Group: AI và kết nối

Availability: current

### Preconditions

- Có phiên ứng dụng và cấu hình OAuth hợp lệ.

### Trigger

- Chọn thêm tài khoản CloudCode qua Google.

### Main Flow

- Khởi tạo phiên OAuth hoặc lấy URL có state theo flow được hỗ trợ.
- Người dùng đăng nhập/đồng ý trên Google; callback được xử lý bởi backend.
- Backend xác minh danh tính và liên kết credential với quyền truy cập đúng chủ thể.
- Client poll trạng thái, hoàn tất liên kết rồi làm mới danh sách account/model/quota; cho phép hủy phiên chờ.

### Alternatives

- Người dùng hủy, state hết hạn hoặc thiếu cấu hình: không tạo account thành công giả.
- Trùng email không đủ quyền chiếm credential; quyền chia sẻ phải theo danh tính/grant hợp lệ.

### Postconditions

- Tài khoản được liên kết đúng chủ thể khi OAuth hoàn tất.

### Rules

- Đây là /cloudcode/oauth/*, khác legacy /oauth/*.
- Đăng nhập bằng Google chủ account có thể nhận quyền theo danh tính đã xác minh, không chỉ theo địa chỉ email tự khai.

### Implementation

- server/app/api/v1/cloudcode.py

### Http Operations

- GET /api/v1/cloudcode/oauth/browser-callback
- GET /api/v1/cloudcode/oauth/status/{session_id}
- GET /api/v1/cloudcode/oauth/url
- POST /api/v1/cloudcode/oauth/callback
- POST /api/v1/cloudcode/oauth/cancel
- POST /api/v1/cloudcode/oauth/start

## UC-026 - Quản lý tài khoản và quyền chia sẻ CloudCode

Actor: Người dùng có quyền trên account

Group: AI và kết nối

Availability: current

### Preconditions

- Có tài khoản CloudCode hoặc credential được phép nạp.

### Trigger

- Thêm, làm mới, đặt mặc định, gỡ hoặc thu hồi chia sẻ.

### Main Flow

- Xem các tài khoản và chi tiết thuộc phạm vi được phép.
- Thêm cấu hình/refresh token qua flow hỗ trợ hoặc cập nhật account hiện có.
- Làm mới một/nhiều account, nạp lại manager và đọc model/quota/statistics.
- Đặt mặc định, gỡ liên kết hoặc thu hồi chia sẻ rồi revalidate UI và routing cache.

### Alternatives

- Credential hỏng/không có quyền/nguồn từ chối: ghi trạng thái đúng, không cho user khác ghi đè.
- Hết quota tạm thời khác account bị cấm; không tự xóa account vì một lỗi transient.

### Postconditions

- Danh sách account, grants và cấu hình routing phản ánh thao tác hợp lệ.

### Rules

- Quota là hạn mức nguồn cung cấp, không phải điểm chất lượng model.
- Không lộ refresh/access token cho người không có quyền.

### Implementation

- server/app/api/v1/cloudcode.py

### Http Operations

- DELETE /api/v1/cloudcode/accounts/{account_id}
- GET /api/v1/cloudcode/accounts
- GET /api/v1/cloudcode/accounts/{account_id}/details
- GET /api/v1/cloudcode/models
- GET /api/v1/cloudcode/statistics
- POST /api/v1/cloudcode/accounts
- POST /api/v1/cloudcode/accounts/refresh-all
- POST /api/v1/cloudcode/accounts/refresh-token
- POST /api/v1/cloudcode/accounts/{account_id}/default
- POST /api/v1/cloudcode/accounts/{account_id}/refresh
- POST /api/v1/cloudcode/accounts/{account_id}/revoke-sharing
- POST /api/v1/cloudcode/reload

## UC-027 - Quản lý trạng thái provider và sinh nội dung trực tiếp

Actor: Người dùng có quyền tương ứng

Group: AI và kết nối

Availability: current

### Preconditions

- Có credential/account phù hợp; API được bảo vệ theo dependency.

### Trigger

- Xem provider hoặc gửi yêu cầu sinh nội dung trực tiếp.

### Main Flow

- Đọc thống kê provider và danh sách account trong scope.
- Bật/tắt account được phép quản lý hoặc xem catalog CloudCode.
- Gửi generate request với model và tham số hợp lệ nếu cần kiểm tra/gọi trực tiếp.
- Manager áp dụng chọn account, deadline, cooldown/fallback và ghi telemetry theo policy.

### Alternatives

- 403 subscription: loại cặp account/model không có quyền; 429: backoff theo quota/cooldown.
- Không có provider đủ điều kiện: trả lỗi, không gắn kết quả của model khác như model đã chọn.

### Postconditions

- Có phản hồi hoặc lỗi được phân loại; trạng thái account cập nhật theo thao tác.

### Rules

- Gọi trực tiếp generate không đồng nghĩa đã chạy Chat RAG/Agent hoặc lưu conversation.
- Lọc quyền/quota trước gọi; retry phải bị chặn bởi ngân sách.

### Implementation

- server/app/api/v1/providers.py
- server/app/api/v1/cloudcode.py

### Http Operations

- GET /api/v1/providers/accounts
- GET /api/v1/providers/cloudcode/accounts
- GET /api/v1/providers/cloudcode/models
- GET /api/v1/providers/cloudcode/stats
- GET /api/v1/providers/stats
- POST /api/v1/cloudcode/generate
- POST /api/v1/providers/accounts/{provider}/{index}/disable
- POST /api/v1/providers/accounts/{provider}/{index}/enable

## UC-028 - Tạo tác vụ chuyển đổi học liệu bằng AI

Actor: Thành viên có quyền tạo Study

Group: Study

Availability: current

### Preconditions

- Có nguồn được phép đọc hoặc đầu vào hợp lệ cho loại tác vụ; provider sẵn sàng.

### Trigger

- Chọn loại chuyển đổi và bấm tạo.

### Main Flow

- Chọn tài liệu/đầu vào, ngôn ngữ, model và tùy chọn theo loại tác vụ.
- Service kiểm tra scope, nội dung đọc được, quota/capacity và idempotency.
- Snapshot nguồn và cấu hình rồi tạo durable run/job và dispatch worker theo ranh giới giao dịch.
- Worker sinh nội dung, review source/output và lưu kết quả; UI theo dõi run tới terminal.

### Alternatives

- So sánh cần đủ nguồn đọc được theo policy; không tự thay chọn nguồn rỗng thành toàn bộ kho ngoài ý muốn.
- Provider lỗi, schema sai hoặc source review không đạt: run lỗi có thể retry; không lưu sản phẩm thành công giả.

### Postconditions

- Có tác vụ bền vững và kết quả khi worker hoàn tất, không phải khi HTTP vừa chấp nhận.

### Rules

- Hỗ trợ các action đã khai báo trong Study schema; không suy mọi action đều là call LLM độc lập.
- Auto được truyền theo workflow; fallback model thủ công Study chỉ trong những trường hợp policy cho phép.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- POST /api/v1/study/artifacts/generate
- POST /api/v1/study/runs

## UC-029 - Theo dõi, hủy, thử lại và xóa tác vụ

Actor: Chủ tác vụ / người có quyền theo service

Group: Study

Availability: current

### Preconditions

- Tác vụ thuộc phạm vi truy cập.

### Trigger

- Mở danh sách tác vụ hoặc chọn thao tác.

### Main Flow

- Liệt kê và đọc run để theo dõi tiến độ/kết quả.
- Nếu chưa terminal, gửi yêu cầu hủy theo trạng thái cho phép.
- Nếu thất bại và có thể retry, tạo lượt xử lý lại qua cơ chế chống trùng.
- Xóa tác vụ theo policy và làm mới danh sách.

### Alternatives

- Không có quyền/không tồn tại: từ chối.
- Hủy không được giả là đã dừng tức thì mọi HTTP provider đã gửi; worker kiểm cancel theo điểm kiểm.

### Postconditions

- Run có trạng thái nhất quán; retry không nhân đôi tác vụ ngoài ý muốn.

### Rules

- Terminal failed/cancelled khác completed.
- Danh sách UI poll/revalidate theo trạng thái, không giữ forever spinner khi terminal.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- DELETE /api/v1/study/runs/{run_id}
- GET /api/v1/study/runs
- GET /api/v1/study/runs/{run_id}
- POST /api/v1/study/runs/{run_id}/cancel
- POST /api/v1/study/runs/{run_id}/retry

## UC-030 - Quản lý thư viện sản phẩm học tập

Actor: Thành viên có quyền tương ứng

Group: Study

Availability: current

### Preconditions

- Có quyền workspace/sản phẩm.

### Trigger

- Mở, tạo thủ công hoặc xóa sản phẩm học tập.

### Main Flow

- Đọc danh sách và tóm tắt artifact.
- Chọn artifact để đọc nội dung hoặc nhập nội dung thủ công hợp lệ.
- Máy chủ kiểm schema, quyền và lưu artifact.
- Xóa một hoặc nhiều kết quả rồi làm mới thư viện.

### Alternatives

- Schema sai/ID ngoài scope: từ chối, không sửa artifact người khác.
- Bulk delete có mục không được phép phải tuân thủ kiểm quyền của service, không bỏ qua ACL.

### Postconditions

- Thư viện hiển thị các sản phẩm được phép và thay đổi đã lưu.

### Rules

- Tạo thủ công không được gắn là đã qua AI source verification nếu chưa chạy review.
- Nội dung lịch sử không tự bị viết lại theo prompt mới.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- DELETE /api/v1/study/artifacts/{artifact_id}
- GET /api/v1/study/artifact-summaries
- GET /api/v1/study/artifacts
- GET /api/v1/study/artifacts/{artifact_id}
- POST /api/v1/study/artifacts
- POST /api/v1/study/results/bulk-delete

## UC-031 - Tạo, làm và chấm Quiz

Actor: Người học có quyền bộ câu hỏi

Group: Study

Availability: current

### Preconditions

- Có bộ quiz hợp lệ hoặc dữ liệu tạo quiz thủ công.

### Trigger

- Mở quiz và nộp câu trả lời.

### Main Flow

- Tạo/liệt kê/chọn bộ câu hỏi trong scope.
- Người học trả lời theo thứ tự câu hỏi.
- Gửi ordered answers và khóa idempotency theo contract.
- Server chấm từ đáp án thật, lưu lượt làm và observation có nguồn, trả kết quả.
- Người có quyền có thể xóa bộ quiz theo policy.

### Alternatives

- Câu bỏ trống/null nhận điểm theo quy tắc server, không tin điểm client.
- Cùng idempotency key nhưng câu trả lời thay đổi: 422; request lặp đúng không tạo nhiều lượt.

### Postconditions

- Kết quả được chấm phía server và lưu đúng một lượt hợp lệ.

### Rules

- Không phải hệ thống coi thi chống gian lận.
- Learner decision dùng observation có nguồn và ngưỡng tin cậy; một quiz không đủ kết luận mọi điểm yếu.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- DELETE /api/v1/study/quizzes/{quiz_id}
- GET /api/v1/study/quizzes
- GET /api/v1/study/quizzes/{quiz_id}
- PATCH /api/v1/study/quizzes/{quiz_id}/attempt
- POST /api/v1/study/quizzes

## UC-032 - Học và ôn thẻ ghi nhớ

Actor: Người học có quyền bộ thẻ

Group: Study

Availability: current

### Preconditions

- Có flashcard hợp lệ trong scope.

### Trigger

- Mở bộ thẻ hoặc cập nhật mức nhớ.

### Main Flow

- Tạo/liệt kê/đọc bộ thẻ.
- Người học xem câu hỏi/đáp án và tự đánh giá theo lựa chọn hỗ trợ.
- Gửi trạng thái ôn tập; server cập nhật tiến độ và lịch theo logic hiện hành.
- Có thể reset tiến độ hoặc xóa bộ thẻ theo quyền.

### Alternatives

- ID thẻ/bộ không hợp lệ hoặc không có quyền: từ chối.
- Request cập nhật lặp không được biến thành nhiều observation ngoài policy idempotency.

### Postconditions

- Tiến độ ôn tập được lưu cho đúng phạm vi người học.

### Rules

- Tự đánh giá flashcard không tương đương kiểm tra kiến thức khách quan.
- Reset khác xóa dữ liệu bộ thẻ.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- DELETE /api/v1/study/flashcards/{deck_id}
- GET /api/v1/study/flashcards
- GET /api/v1/study/flashcards/{deck_id}
- PATCH /api/v1/study/flashcards/{deck_id}/cards/{card_id}
- PATCH /api/v1/study/flashcards/{deck_id}/reset
- POST /api/v1/study/flashcards

## UC-033 - Chỉnh sửa AI, theo dõi tiến độ và lưu sổ tay

Actor: Người dùng có quyền sản phẩm

Group: Study

Availability: current

### Preconditions

- Có nội dung/sản phẩm học tập trong scope.

### Trigger

- Yêu cầu sửa nội dung, cập nhật học hoặc lưu sổ tay.

### Main Flow

- Chọn đoạn nội dung và yêu cầu chỉnh sửa hoặc cập nhật tiến độ.
- Backend kiểm quyền, kiểu sản phẩm và tham số.
- Với AI edit, gọi provider theo cấu hình và kiểm tra kết quả trước khi trả.
- Lưu tiến độ hoặc đầu ra vào notebook theo API riêng và phản ánh trạng thái.

### Alternatives

- AI lỗi: không báo đã lưu nội dung chỉnh sửa.
- Notebook/nguồn không thuộc workspace: từ chối; không dùng thao tác save để vượt ACL.

### Postconditions

- Thay đổi tiến độ/sổ tay được lưu hoặc kết quả chỉnh sửa được trả rõ.

### Rules

- Kết quả AI chỉnh sửa không tự trở thành sự thật đã kiểm chứng.
- Người dùng vẫn cần xem lại nội dung trước sử dụng.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- PATCH /api/v1/study/artifacts/{artifact_id}/progress
- POST /api/v1/study/ai-edit
- POST /api/v1/study/outputs/notebook

## UC-034 - Xuất, tải sản phẩm và theo dõi bản xuất

Actor: Người dùng có quyền sản phẩm

Group: Study

Availability: current

### Preconditions

- Sản phẩm tồn tại, đủ điều kiện xuất định dạng yêu cầu.

### Trigger

- Chọn tải xuống hoặc chuẩn bị export.

### Main Flow

- Gửi yêu cầu download trực tiếp hoặc prepare export.
- Backend kiểm quyền, định dạng và phiên bản nội dung.
- Tạo bản xuất hoặc xếp job; client hỏi trạng thái khi chưa sẵn sàng.
- Khi thành công, tải tệp thực và trình bày tên/định dạng đúng.

### Alternatives

- Nội dung chưa hợp lệ, job lỗi hoặc tệp chưa sẵn sàng: không trả đường tải giả.
- Preview không được coi là MP4 hoàn chỉnh; file hỏng phải báo lỗi.

### Postconditions

- Người dùng nhận tệp được phép hoặc trạng thái lỗi rõ ràng.

### Rules

- Thời lượng video phải đo từ MP4 thực, không suy từ tổng duration đề xuất.
- Không tuyên bố nghiệm thu chất lượng hình/âm chỉ từ trạng thái export completed.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- GET /api/v1/study/artifacts/{artifact_id}/download
- GET /api/v1/study/artifacts/{artifact_id}/export/status
- POST /api/v1/study/artifacts/{artifact_id}/export

## UC-035 - Tạo và xem hình minh họa, cảnh video học tập

Actor: Người dùng có quyền artifact; provider ảnh/TTS

Group: Study

Availability: current

### Preconditions

- Có artifact và nội dung nguồn hợp lệ cho media.

### Trigger

- Yêu cầu tạo visual hoặc shot.

### Main Flow

- Lấy nội dung và cấu hình cảnh từ artifact được phép.
- Tạo prompt/storyboard phù hợp nội dung và gọi model ảnh theo policy.
- Kiểm tra ảnh/nội dung, ghép chữ/công thức có kiểm soát theo pipeline visual.
- Lưu media/provenance rồi trả trạng thái hoặc media cho client xem.

### Alternatives

- Ảnh AI sai chữ/công thức, OCR gate không đạt: sửa/thử lại có giới hạn hoặc báo lỗi, không bỏ gate để coi thành công.
- Provider hết quota hoặc thiếu ffmpeg/TTS ở môi trường chạy: báo lỗi đúng thành phần.

### Postconditions

- Có media được tạo và kiểm tra theo gate hiện hành hoặc lỗi có thể truy vết.

### Rules

- Ảnh minh họa không phải nguồn factual mới.
- Không bảo đảm đẹp hoặc semantic đúng hoàn toàn chỉ vì đã qua kiểm cấu trúc/OCR.
- Kết quả ảnh/cảnh khác bản video xuất cuối.

### Implementation

- server/app/api/v1/study.py

### Http Operations

- GET /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}
- GET /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}
- POST /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}
- POST /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}

## UC-036 - Duyệt ứng viên bộ nhớ trước khi sử dụng

Actor: Người dùng sở hữu bộ nhớ

Group: Bộ nhớ

Availability: current

### Preconditions

- Có ứng viên được extraction tạo ở trạng thái pending.

### Trigger

- Mở màn hình duyệt bộ nhớ.

### Main Flow

- Liệt kê pending facts thuộc user/workspace.
- Người dùng đọc dữ kiện và nguồn/ngữ cảnh có sẵn.
- Chấp thuận hoặc từ chối từng ứng viên.
- Khi chấp thuận, lưu fact được dùng và xếp enrichment thích hợp; làm mất hiệu lực cache liên quan.

### Alternatives

- Ứng viên của user khác hoặc đã xử lý không được duyệt lại để nhân đôi dữ liệu.
- Extraction lỗi không được tự bỏ qua bước duyệt.

### Postconditions

- Chỉ dữ kiện được chấp thuận mới đi vào đường recall/graph sử dụng.

### Rules

- Pending facts không phải memory đã được xác nhận.
- Cá nhân trong conversation dùng chung vẫn tách theo sender, không theo người tạo conversation.

### Implementation

- server/app/api/v1/memori.py

### Http Operations

- DELETE /api/v1/memori/pending-facts/{entity_id}/{candidate_id}
- GET /api/v1/memori/pending-facts/{entity_id}
- POST /api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve

## UC-037 - Thêm, sửa và dọn dữ kiện bộ nhớ

Actor: Chủ bộ nhớ

Group: Bộ nhớ

Availability: current

### Preconditions

- Còn quyền workspace và sở hữu dữ kiện.

### Trigger

- Tạo/sửa/xóa hoặc điều chỉnh dữ kiện.

### Main Flow

- Liệt kê các fact trong scope.
- Thêm chủ động hoặc sửa nội dung/importance, ghim dữ kiện.
- Service kiểm owner, cập nhật DB và phần enrichment/cache tương ứng.
- Xóa một/nhiều fact hoặc cleanup theo điều kiện rồi revalidate danh sách.

### Alternatives

- ID ngoài owner/workspace: từ chối.
- Enrichment lỗi phải thể hiện đúng trạng thái; dữ kiện xóa không được hồi sinh từ cache stale.

### Postconditions

- Dữ kiện và cache trong scope được cập nhật theo thao tác.

### Rules

- Memory cá nhân không chia sẻ mặc định cho mọi thành viên workspace.
- Không chỉ invalidate conversation do user tạo mà bỏ conversation dùng chung user đã chat.

### Implementation

- server/app/api/v1/memori.py

### Http Operations

- DELETE /api/v1/memori/cleanup/{entity_id}
- DELETE /api/v1/memori/facts/{fact_id}
- GET /api/v1/memori/facts/{entity_id}
- PATCH /api/v1/memori/facts/{fact_id}/content
- PATCH /api/v1/memori/facts/{fact_id}/importance
- POST /api/v1/memori/facts/bulk-delete
- POST /api/v1/memori/facts/{entity_id}
- POST /api/v1/memori/facts/{fact_id}/pin

## UC-038 - Gợi nhớ và xem đồ thị tri thức cá nhân

Actor: Chủ bộ nhớ

Group: Bộ nhớ

Availability: current

### Preconditions

- Có workspace còn quyền; dữ kiện đã được dùng theo policy.

### Trigger

- Tìm dữ kiện hoặc mở knowledge graph.

### Main Flow

- Gửi query recall hoặc yêu cầu graph trong scope.
- Service lấy fact/quan hệ được phép và áp dụng bộ lọc.
- Trả dữ kiện kèm metadata/provenance sẵn có.
- Người dùng xem hoặc thêm triples chủ động theo schema hỗ trợ.

### Alternatives

- Không có dữ kiện phù hợp: trả rỗng, không suy ra một sự kiện cá nhân.
- Graph lỗi không được đổi sang dữ liệu workspace của user khác.

### Postconditions

- Có context/đồ thị được phép, không tạo kết luận cá nhân từ dữ liệu ngoài scope.

### Rules

- Memory không được giả làm citation học liệu; giữ provenance và scope người gửi.
- Chat thống nhất recall Memori đã duyệt theo scope user/workspace.

### Implementation

- server/app/api/v1/memori.py

### Http Operations

- GET /api/v1/memori/knowledge-graph/{entity_id}
- POST /api/v1/memori/recall
- POST /api/v1/memori/triples/{entity_id}

## UC-039 - Quản lý tùy chọn và thuộc tính cá nhân

Actor: Người dùng sở hữu hồ sơ

Group: Bộ nhớ

Availability: current

### Preconditions

- Có phiên và workspace scope theo API.

### Trigger

- Thêm, đọc, sửa hoặc xóa hồ sơ cá nhân.

### Main Flow

- Đọc preferences/attributes của chính người dùng.
- Gửi giá trị mới hoặc chọn mục cần sửa/xóa.
- Backend xác thực scope và ghi dữ liệu theo loại.
- UI cập nhật hồ sơ để các lần sử dụng tiếp theo đọc dữ liệu hiện hành.

### Alternatives

- Dữ liệu schema sai hoặc mục không thuộc user: từ chối.
- Không tự biến suy đoán từ Chat thành thuộc tính đã xác nhận.

### Postconditions

- Preferences/attributes cá nhân được quản lý đúng scope.

### Rules

- Không đồng nhất tùy chọn cá nhân với bằng chứng năng lực học tập.
- Không lộ thuộc tính cho người cùng workspace chỉ vì cùng hội thoại.

### Implementation

- server/app/api/v1/memori.py

### Http Operations

- DELETE /api/v1/memori/attributes/{entity_id}/{attr_id}
- DELETE /api/v1/memori/preferences/{entity_id}/{pref_id}
- GET /api/v1/memori/attributes/{entity_id}
- GET /api/v1/memori/preferences/{entity_id}
- POST /api/v1/memori/attributes/{entity_id}
- POST /api/v1/memori/preferences/{entity_id}
- PUT /api/v1/memori/attributes/{entity_id}/{attr_id}
- PUT /api/v1/memori/preferences/{entity_id}/{pref_id}

## UC-040 - Xem thống kê và sức khỏe bộ nhớ

Actor: Chủ bộ nhớ

Group: Bộ nhớ

Availability: current

### Preconditions

- Có phiên và quyền scope.

### Trigger

- Mở thống kê bộ nhớ.

### Main Flow

- Yêu cầu stats, health score, usage analytics hoặc top facts.
- Backend tổng hợp dữ liệu trong scope.
- Trả số liệu và giới hạn của chỉ số.
- UI hiển thị trạng thái có dữ liệu/rỗng/lỗi riêng biệt.

### Alternatives

- Chưa có dữ kiện: hiển thị rỗng hợp lệ.
- Lỗi truy vấn không được giả số 0 để trông như thành công.

### Postconditions

- Người dùng thấy mức sử dụng bộ nhớ hiện có.

### Rules

- Health score là chỉ số hệ thống, không phải đánh giá sức khỏe con người.
- Không suy độ đúng semantic của mọi fact từ tần suất sử dụng.

### Implementation

- server/app/api/v1/memori.py

### Http Operations

- GET /api/v1/memori/analytics/health/{entity_id}
- GET /api/v1/memori/analytics/top-facts/{entity_id}
- GET /api/v1/memori/analytics/usage/{entity_id}
- GET /api/v1/memori/stats/{entity_id}

## UC-041 - Tìm kiếm hợp nhất và xem dòng thời gian

Actor: Thành viên workspace

Group: Tra cứu

Availability: current

### Preconditions

- Có quyền trên workspace tìm kiếm.

### Trigger

- Nhập từ khóa hoặc mở chi tiết kết quả.

### Main Flow

- Gửi query cùng bộ lọc trong phạm vi workspace.
- Service tìm các loại đối tượng được hỗ trợ với ACL tương ứng.
- Người dùng mở timeline hoặc details của kết quả.
- Backend kiểm lại quyền đối tượng trước khi trả chi tiết.

### Alternatives

- Không có kết quả: trả rỗng hợp lệ.
- Biết ID kết quả ngoài scope không được truy cập details.

### Postconditions

- Có kết quả và chi tiết được phép.

### Rules

- Không xem search index như một đường bypass quyền.
- Kết quả tìm không tự là citation được câu trả lời kiểm chứng.

### Implementation

- server/app/api/v1/search.py

### Http Operations

- GET /api/v1/search/index
- GET /api/v1/search/timeline
- POST /api/v1/search/details

## UC-042 - Tra cứu metadata học liệu bằng công cụ nội bộ

Actor: Thành viên workspace

Group: Tra cứu

Availability: current

### Preconditions

- Có quyền workspace và nguồn được chọn hợp lệ.

### Trigger

- Gửi lệnh thống kê hoặc mở API tools.

### Main Flow

- Xác định công cụ đếm/liệt kê/tìm theo tên, loại, ngày hoặc dung lượng.
- Backend kiểm membership và scope tài liệu.
- Thực hiện query DB và trả kết quả có cấu trúc.
- Trình bày tự nhiên cùng database provenance khi dùng trong Chat.

### Alternatives

- Tool timeout/lỗi phải báo đúng, không rơi tiếp vào RAG để bịa số liệu.
- Tài liệu chọn ngoài workspace bị từ chối.

### Postconditions

- Có kết quả metadata đúng phạm vi và thời điểm truy vấn.

### Rules

- Đường deterministic metadata không cần gọi LLM chỉ để đếm dữ liệu.
- Database provenance không giả thành citation Chunk; không hỗ trợ web/calculator tùy ý trong Chat policy.

### Implementation

- server/app/api/v1/tools.py

### Http Operations

- GET /api/v1/tools/analytics/chat-stats
- GET /api/v1/tools/analytics/most-cited
- GET /api/v1/tools/documents/by-date
- GET /api/v1/tools/documents/by-type
- GET /api/v1/tools/documents/count
- GET /api/v1/tools/documents/largest
- GET /api/v1/tools/documents/list
- GET /api/v1/tools/documents/recent
- GET /api/v1/tools/documents/search
- GET /api/v1/tools/documents/stats
- GET /api/v1/tools/workspace/storage

## UC-043 - Xem thống kê sử dụng và chi phí AI

Actor: Người dùng có quyền thống kê

Group: Quan sát và phản hồi

Availability: current

### Preconditions

- Có dữ liệu usage thuộc phạm vi được endpoint cho phép.

### Trigger

- Mở analytics.

### Main Flow

- Chọn thời gian/provider/model theo tham số schema.
- Service tổng hợp summary, daily, provider/model và cost.
- Đọc dashboard stats hoặc recent activity khi cần.
- UI hiển thị đơn vị, dữ liệu rỗng hoặc lỗi rõ ràng.

### Alternatives

- Không có dữ liệu giá tin cậy: không gán chi phí thực đo giả.
- API lỗi không được biến thành toàn bộ số 0.

### Postconditions

- Có số liệu theo scope và khoảng thời gian được yêu cầu.

### Rules

- Estimated cost khác hóa đơn provider; quota khác chi phí.
- Lượt gọi thành công/latency không chứng minh chất lượng câu trả lời.

### Implementation

- server/app/api/v1/analytics.py

### Http Operations

- GET /api/v1/analytics/activity
- GET /api/v1/analytics/costs
- GET /api/v1/analytics/dashboard
- GET /api/v1/analytics/usage
- GET /api/v1/analytics/usage/by-model
- GET /api/v1/analytics/usage/by-provider
- GET /api/v1/analytics/usage/daily

## UC-044 - Đánh giá hoặc báo cáo câu trả lời

Actor: Thành viên có quyền đọc câu trả lời

Group: Quan sát và phản hồi

Availability: current

### Preconditions

- Có message hợp lệ và còn quyền conversation.

### Trigger

- Bấm thích, không thích hoặc báo cáo.

### Main Flow

- Xác định message được phản hồi.
- Gửi loại phản hồi và chi tiết được schema chấp nhận.
- Service kiểm scope và ghi nhận theo cơ chế feedback hiện hành.
- Đọc summary để xem số liệu đang có.

### Alternatives

- Message ngoài scope/không tồn tại: từ chối.
- Tiến trình khởi động lại có thể mất summary đang ở RAM; không coi như durable audit.

### Postconditions

- Phản hồi được ghi nhận trong cơ chế hiện hành.

### Rules

- Các bảng pattern_feedback/pattern_metrics/routing_adjustments/meta_pattern_usage chưa có flow runtime DB tương ứng.
- Không mô tả feedback hiện tại như hệ thống tự học chất lượng bền vững đã triển khai.

### Implementation

- server/app/api/v1/feedback.py

### Http Operations

- GET /api/v1/feedback/summary
- POST /api/v1/feedback/dislike
- POST /api/v1/feedback/like
- POST /api/v1/feedback/report

## UC-045 - Nhận thông báo và lời nhắc ôn tập

Actor: Người dùng đã đăng nhập

Group: Quan sát và phản hồi

Availability: current

### Preconditions

- Có phiên; client cho phép cơ chế nhắc theo cấu hình.

### Trigger

- Mở hộp thư hoặc tới thời điểm client kiểm lời nhắc.

### Main Flow

- Lấy hộp thư thông báo của chính người dùng.
- Gọi kiểm tra review reminder theo điều kiện UI.
- Mở thông báo và đánh dấu đã đọc một hoặc toàn bộ.
- Client revalidate số chưa đọc và danh sách.

### Alternatives

- Không có nội dung đến hạn: hiển thị rỗng.
- Thông báo không thuộc người nhận: không cho sửa trạng thái đọc.

### Postconditions

- Inbox và trạng thái đã đọc đúng người nhận.

### Rules

- Client kiểm reminder không đồng nghĩa đã có server push/background notification khi trình duyệt đóng.
- Không dùng global unread count của user khác.

### Implementation

- server/app/api/v1/notifications.py

### Http Operations

- GET /api/v1/notifications/inbox
- POST /api/v1/notifications/review-reminder
- PUT /api/v1/notifications/read-all
- PUT /api/v1/notifications/{notification_id}/read

## UC-047 - Giám sát pattern, hệ thống và xuất dashboard

Actor: Người dùng / ADMIN theo dependency từng API

Group: Quan sát và phản hồi

Availability: current

### Preconditions

- Có quyền phù hợp từng dashboard; nguồn monitoring hoạt động.

### Trigger

- Mở dashboard hoặc xuất báo cáo monitoring.

### Main Flow

- Lấy pattern/system/comparison dashboard hoặc danh sách pattern.
- Backend tổng hợp các chỉ số đang được monitor hỗ trợ.
- Chọn xuất JSON/HTML nếu cần.
- UI hiển thị health summary và trạng thái thiếu dữ liệu.

### Alternatives

- API yêu cầu ADMIN phải từ chối user thường.
- Dữ liệu RAM reset hoặc chưa có sample không được trình bày như lịch sử bền vững đầy đủ.

### Postconditions

- Có dashboard/export theo quyền và dữ liệu thực.

### Rules

- Pattern metrics hiện không tự đồng nghĩa đã ghi vào bảng ORM dormant.
- Monitoring latency không phải thực nghiệm chất lượng khoa học.

### Implementation

- server/app/api/v1/dashboard.py

### Http Operations

- GET /api/v1/dashboard/health
- GET /api/v1/dashboard/patterns
- GET /api/v1/dashboard/patterns/{pattern_name}
- GET /api/v1/dashboard/patterns/{pattern_name}/export/html
- GET /api/v1/dashboard/patterns/{pattern_name}/export/json
- GET /api/v1/dashboard/system
- GET /api/v1/dashboard/system/export/html
- GET /api/v1/dashboard/system/export/json
- POST /api/v1/dashboard/compare

## UC-048 - Kiểm tra sức khỏe và khả năng phục vụ

Actor: Client giám sát; người gọi theo quyền từng probe

Group: Quan sát và phản hồi

Availability: current

### Preconditions

- API có thể tiếp nhận request.

### Trigger

- Load balancer hoặc người quản trị gọi health/probe.

### Main Flow

- Gọi liveness/readiness hoặc health API tương ứng.
- Service kiểm thành phần theo độ sâu probe.
- Đọc provider health/history khi có quyền.
- Dùng trạng thái để vận hành, không thay live inference test.

### Alternatives

- Readiness có thể không đạt dù process vẫn sống.
- Provider health tốt không chứng minh account/model cụ thể còn quota hoặc được subscription cho phép.

### Postconditions

- Có kết quả probe đúng loại kiểm tra.

### Rules

- /api/health là liveness public theo source.
- Một probe thành công không phải chứng nhận toàn hệ thống production.

### Implementation

- server/app/api/v1/health.py

### Http Operations

- GET /api/health
- GET /api/v1/health
- GET /api/v1/health/detailed
- GET /api/v1/health/live
- GET /api/v1/health/monitor/{provider}
- GET /api/v1/health/providers
- GET /api/v1/health/ready

## UC-046 - Tạo thông báo quản trị

Actor: ADMIN

Group: Quản trị

Availability: current

### Preconditions

- ADMIN đang hoạt động và còn phiên hợp lệ.

### Trigger

- Gửi thông báo từ chức năng quản trị.

### Main Flow

- Nhập nội dung và người nhận theo schema.
- Backend kiểm quyền ADMIN và validate dữ liệu.
- Tạo thông báo trong phạm vi yêu cầu hợp lệ.
- Người nhận thấy thông báo khi hộp thư được tải lại.

### Alternatives

- Không phải ADMIN: 403.
- Nội dung/người nhận không hợp lệ: từ chối thay vì gửi thành công giả.

### Postconditions

- Thông báo được lưu cho đúng người nhận.

### Rules

- Không tự suy có email/push ngoài cơ chế đã triển khai.
- Quyền tạo thông báo không thay quyền đọc bộ nhớ riêng của người nhận.

### Implementation

- server/app/api/v1/notifications.py

### Http Operations

- POST /api/v1/notifications

## UC-051 - Quản trị người dùng và bảo vệ tài khoản quản trị cuối

Actor: ADMIN đang hoạt động

Group: Quản trị

Availability: current

### Preconditions

- Có phiên ADMIN; thao tác đúng phạm vi quản trị.

### Trigger

- Mở danh sách người dùng hoặc thay đổi tài khoản.

### Main Flow

- Liệt kê/tìm người dùng, tạo tài khoản hoặc cập nhật hồ sơ/avatar.
- Với đổi role/activation, lấy khóa giao dịch và kiểm lại ADMIN của người gọi.
- Bảo vệ invariant còn ít nhất một ADMIN đang hoạt động.
- Đặt lại mật khẩu hoặc thu hồi session khi cần; trả kết quả quản trị.

### Alternatives

- Hai ADMIN đồng thời hạ/vô hiệu hóa nhau phải bị serialize và kiểm lại quyền.
- Không được vô hiệu hóa/hạ quyền ADMIN hoạt động cuối; dữ liệu/avatar không hợp lệ bị từ chối.

### Postconditions

- Tài khoản và session phản ánh thao tác hợp lệ; invariant quản trị được giữ.

### Rules

- Không thử destructive last-admin trên tài khoản quản trị duy nhất của deployment.
- Quyền ADMIN toàn cục không mặc định bỏ private ACL của Agent/Memori.
- Riêng GET avatar là public có chủ đích để thẻ img trình duyệt đọc được; upload/xóa avatar và quản trị hồ sơ vẫn kiểm ADMIN. Không suy toàn bộ /admin đều public từ ngoại lệ ảnh này.

### Implementation

- server/app/api/v1/admin.py

### Http Operations

- DELETE /api/v1/admin/users/{user_id}/avatar
- GET /api/v1/admin/users
- GET /api/v1/admin/users/{user_id}/avatar
- PATCH /api/v1/admin/users/{user_id}
- PATCH /api/v1/admin/users/{user_id}/role
- POST /api/v1/admin/users
- POST /api/v1/admin/users/{user_id}/avatar
- POST /api/v1/admin/users/{user_id}/reset-password
- POST /api/v1/admin/users/{user_id}/revoke-sessions

## UC-052 - Quản trị workspace và chuyển chủ sở hữu

Actor: ADMIN

Group: Quản trị

Availability: current

### Preconditions

- Có phiên ADMIN và workspace/người dùng hợp lệ.

### Trigger

- Quản trị workspace của người dùng.

### Main Flow

- Đọc workspace của user hoặc tạo workspace theo yêu cầu quản trị.
- Chọn cập nhật/xóa workspace, sửa/gỡ membership hoặc chuyển OWNER.
- Khóa workspace dùng chung với flow membership thông thường và kiểm lại dữ liệu hiện hành.
- Commit thay đổi và trả danh sách/quyền mới.

### Alternatives

- Mục tiêu không hợp lệ hoặc không đáp ứng invariant ownership: từ chối.
- Chuyển đồng thời không được để hai OWNER hoặc để OWNER cũ ghi tiếp sau khi đã mất quyền.

### Postconditions

- Workspace và membership nhất quán với ownership cuối.

### Rules

- Chuyển OWNER là flow quản trị riêng, không giả thành member role update thông thường.
- Khóa và refresh membership sau khi chờ để tránh quyền stale.

### Implementation

- server/app/api/v1/admin.py

### Http Operations

- DELETE /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership
- DELETE /api/v1/admin/workspaces/{workspace_id}
- GET /api/v1/admin/users/{user_id}/workspaces
- PATCH /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership
- PATCH /api/v1/admin/workspaces/{workspace_id}
- POST /api/v1/admin/users/{user_id}/workspaces
- POST /api/v1/admin/workspaces/{workspace_id}/transfer-owner

## UC-049 - Nhập câu hỏi bằng giọng nói

Actor: Người dùng đã đăng nhập

Group: Tiện ích media

Availability: current

### Preconditions

- Có audio hợp lệ; dịch vụ ASR và môi trường xử lý khả dụng.

### Trigger

- Ghi âm hoặc tải audio để chuyển văn bản.

### Main Flow

- Đọc trạng thái hỗ trợ voice nếu cần.
- Gửi audio theo định dạng/giới hạn API.
- Backend kiểm dữ liệu và thực hiện phiên âm.
- Trả văn bản để người dùng kiểm tra trước khi gửi Chat.

### Alternatives

- Audio rỗng/sai định dạng/quá giới hạn: từ chối.
- ASR/môi trường lỗi: thông báo lỗi xử lý, không tự gửi transcript giả.

### Postconditions

- Có transcript hoặc lỗi rõ ràng.

### Rules

- Phiên âm là tool, không tự là câu trả lời LLM.
- Không gắn độ đúng tuyệt đối cho transcript.

### Implementation

- server/app/api/v1/voice.py

### Http Operations

- GET /api/v1/voice/status
- POST /api/v1/voice/transcribe

## UC-050 - Tạo ảnh bằng công cụ ảnh

Actor: Người dùng có cấu hình provider phù hợp

Group: Tiện ích media

Availability: current

### Preconditions

- Có quyền gọi API và model ảnh đủ điều kiện.

### Trigger

- Chọn model ảnh và gửi prompt.

### Main Flow

- Lấy danh sách model hỗ trợ tạo ảnh.
- Nhập prompt và tùy chọn được schema cho phép.
- Service gọi model/account theo policy ảnh.
- Trả ảnh hoặc dữ liệu đầu ra đúng contract.

### Alternatives

- Model không hỗ trợ ảnh, không có quyền, hết quota hoặc trả ảnh lỗi: báo lỗi tương ứng.
- Không dùng model tạo ảnh để giả đọc hình upload; vision là đường khác.

### Postconditions

- Có ảnh đầu ra khi provider thành công.

### Rules

- Endpoint tiện ích không tự bảo đảm đã lưu artifact Study hoặc message Chat.
- Ảnh AI có thể sai chữ/công thức; không dùng làm bằng chứng factual.

### Implementation

- server/app/api/v1/images.py

### Http Operations

- GET /api/v1/images/models
- POST /api/v1/images/generate

## UC-053 - Kiểm kê OAuth CloudCode legacy

Actor: Người gọi route legacy; Google

Group: Tương thích legacy

Availability: compatibility

### Preconditions

- Route legacy vẫn được mount trong source hiện hành.

### Trigger

- Gọi /api/v1/oauth/* trực tiếp.

### Main Flow

- Route login tạo URL Google theo cấu hình legacy.
- Callback nhận code/state và xử lý credential theo implementation legacy.
- Trang accounts trả HTML danh sách theo handler hiện hành.

### Alternatives

- Thiếu cấu hình hoặc callback lỗi: trả phản hồi legacy tương ứng.
- Không có dependency JWT và state cố định ở flow này: không mô tả là liên kết account cá nhân đã harden.

### Postconditions

- Ghi nhận contract legacy đang tồn tại, không khuyến nghị dùng làm flow sản phẩm.

### Rules

- Ưu tiên /api/v1/cloudcode/oauth/*; cần đánh giá/retire legacy riêng.
- Đặc tả này không sửa lỗ hổng hoặc chứng nhận an toàn của legacy.

### Implementation

- server/app/api/v1/oauth.py

### Http Operations

- GET /api/v1/oauth/accounts
- GET /api/v1/oauth/google/callback
- GET /api/v1/oauth/google/login

## UC-054 - Kiểm kê RAG compatibility chưa hoàn thiện

Actor: Người gọi compatibility API

Group: Tương thích legacy

Availability: compatibility

### Preconditions

- /api/rag được mount; hành vi tùy cờ cấu hình.

### Trigger

- Gọi status, ingest hoặc query compatibility.

### Main Flow

- Đọc status để biết trạng thái cấu hình.
- Nếu gọi ingest, handler kiểm cờ nhưng hiện còn placeholder.
- Nếu gọi query, handler gọi provider trực tiếp và trả contexts rỗng theo source.

### Alternatives

- RAG bị tắt: handler có thể trả 501 theo nhánh.
- Không có JWT dependency tại router; không dùng đường này thay Chat có ACL.

### Postconditions

- Phản ánh đúng hành vi compatibility, không có bằng chứng đã ingest/retrieve thật.

### Rules

- Không mô tả /api/rag/query như hybrid multimodal RAG.
- API upload và /api/v1/chat/stream mới là đường sản phẩm tương ứng.

### Implementation

- server/app/api/v1/rag.py

### Http Operations

- GET /api/rag/status
- POST /api/rag/ingest
- POST /api/rag/query

## UC-055 - Quản lý Agent và phiên bản cấu hình

Actor: Người dùng có quyền trong workspace

Group: Agent riêng

Availability: current

### Preconditions

- Người dùng được quản lý Agent trong workspace; model và nguồn hợp lệ.

### Trigger

- Mở danh sách Agent hoặc cấu hình trong hội thoại.

### Main Flow

- Mở danh sách Agent hoặc cấu hình trong hội thoại.
- Tạo hoặc sửa tên, vai trò, chỉ dẫn, model, nguồn và trạng thái.
- Dịch vụ kiểm quyền, schema và phiên bản rồi lưu revision; có thể nhân bản hoặc xóa theo quyền.

### Alternatives

- Revision cũ hoặc đối tượng không còn quyền: từ chối cập nhật.
- Cấu hình không hợp lệ không được trở thành snapshot của lượt mới.

### Postconditions

- Agent và lịch sử phiên bản được lưu; lượt thực thi giữ đúng snapshot đã chốt.

### Rules

- Đổi cấu hình không được âm thầm đổi quyền của lượt đang chạy.

### Implementation

- server/app/services/agentic/definitions.py
- fe/src/components/agents

### Http Operations

- DELETE /api/v1/agents/{agent_id}
- GET /api/v1/agents
- GET /api/v1/agents/{agent_id}
- GET /api/v1/agents/{agent_id}/revisions
- POST /api/v1/agents
- POST /api/v1/agents/{agent_id}/clone
- PUT /api/v1/agents/{agent_id}

## UC-056 - Gắn kỹ năng và giới hạn công cụ

Actor: Người dùng có quyền trong workspace

Group: Agent riêng

Availability: current

### Preconditions

- Agent và kỹ năng thuộc phạm vi người dùng được phép sử dụng.

### Trigger

- Chọn kỹ năng trong cấu hình Agent.

### Main Flow

- Chọn kỹ năng trong cấu hình Agent.
- Xem hoặc quản lý nội dung kỹ năng; gắn các kỹ năng và nguồn được phép.
- Lượt chạy nạp chỉ dẫn kỹ năng theo snapshot; registry vẫn kiểm schema, grant, rủi ro và ngân sách cho từng tool.

### Alternatives

- Kỹ năng bị xóa hoặc phiên bản sai: từ chối hoặc yêu cầu nạp lại.
- Lệnh trong prompt không thể tự cấp công cụ.

### Postconditions

- Kỹ năng hỗ trợ phương pháp thực hiện, không mở rộng ACL.

### Rules

- Chỉ dẫn kỹ năng không phải một tác tử con và không phải giấy phép gọi tool.

### Implementation

- server/app/services/agentic/skills.py
- server/app/services/agentic/skill_repository.py

### Http Operations

- DELETE /api/v1/agents/skills/{skill_id}
- GET /api/v1/agents/skills
- GET /api/v1/agents/skills/{skill_id}
- POST /api/v1/agents/skills
- PUT /api/v1/agents/skills/{skill_id}
- PUT /api/v1/agents/{agent_id}

## UC-057 - Trao đổi với Agent có vòng lặp độc lập

Actor: Người dùng có quyền trong workspace

Group: Agent riêng

Availability: current

### Preconditions

- Agent đang hoạt động và người dùng có quyền mở hội thoại của Agent.

### Trigger

- Bấm trò chuyện với Agent và gửi mục tiêu.

### Main Flow

- Bấm trò chuyện với Agent và gửi mục tiêu.
- Máy chủ chốt cấu hình, ngữ cảnh riêng, nguồn và ngân sách gốc.
- Agent chọn hành động; gọi tool hợp lệ, nhận observation và tiếp tục trong giới hạn.
- Đáp án được kiểm bằng chứng và quyền trước khi lưu cùng run và citations.

### Alternatives

- Thiếu dữ kiện: hỏi lại hoặc nêu giới hạn.
- Lỗi provider, hủy hoặc hết ngân sách không được giả thành tool thành công.

### Postconditions

- Có đáp án đã lưu hoặc trạng thái chờ/lỗi đúng hợp đồng.

### Rules

- Agent riêng không mặc nhiên là subagent được spawn bởi một agent cha.
- Lịch sử riêng và bộ nhớ riêng không tự nhập vào nhóm.

### Implementation

- server/app/services/agentic/actor_execution.py
- server/app/services/agentic/dispatch.py

### Http Operations

- GET /api/v1/agents/{agent_id}/conversations
- POST /api/v1/agents/{agent_id}/conversations
- POST /api/v1/chat/stream

## UC-058 - Quản lý bộ nhớ theo phạm vi Agent hoặc nhóm

Actor: Người dùng có quyền trong workspace

Group: Agent riêng

Availability: current

### Preconditions

- Người dùng có quyền với scope bộ nhớ và nội dung có xuất xứ hợp lệ.

### Trigger

- Mở bộ nhớ trong cấu hình Agent hoặc hồ sơ nhóm.

### Main Flow

- Mở bộ nhớ trong cấu hình Agent hoặc hồ sơ nhóm.
- Đọc, tạo, chỉnh sửa hoặc duyệt ứng viên; có thể xem lịch sử, gộp và khôi phục theo phiên bản.
- Lượt chạy chỉ recall các mục đủ điều kiện trong đúng scope và kiểm lại lineage trước công bố.

### Alternatives

- Mục chưa duyệt, bị thu hồi hoặc lineage không còn hợp lệ không được dùng như fact đã xác nhận.

### Postconditions

- Bộ nhớ giữ chủ sở hữu, phiên bản và xuất xứ; thay đổi không lẫn Memori cá nhân.

### Rules

- Bộ nhớ Agent/nhóm và Memori cá nhân là các phạm vi khác nhau.

### Implementation

- server/app/services/agentic/memory_repository.py
- server/app/services/agentic/memory_lineage.py

### Http Operations

- GET /api/v1/agents/memory/{scope_kind}/{scope_id}
- GET /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/history
- POST /api/v1/agents/memory/{scope_kind}/{scope_id}
- POST /api/v1/agents/memory/{scope_kind}/{scope_id}/merge
- POST /api/v1/agents/memory/{scope_kind}/{scope_id}/recall
- POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/restore
- POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/review
- POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/undo-merge
- PUT /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}

## UC-059 - Tạo nhóm và cấu hình trưởng nhóm, thành viên

Actor: Người dùng có quyền trong workspace

Group: Nhóm Agent

Availability: current

### Preconditions

- Có các Agent được phép sử dụng trong workspace.

### Trigger

- Tạo nhóm từ danh sách Agent.

### Main Flow

- Tạo nhóm từ danh sách Agent.
- Chọn trưởng nhóm, thành viên, vai trò, chỉ dẫn, học liệu và giới hạn cộng tác.
- Dịch vụ kiểm cấu hình rồi lưu; nút cấu hình mở hồ sơ trong trang hội thoại nhóm.

### Alternatives

- Thiếu trưởng nhóm, thành viên trùng hoặc nguồn sai quyền: không lưu cấu hình.

### Postconditions

- Nhóm có cấu hình hợp lệ gắn với hội thoại.

### Rules

- Nhóm gồm 2..8 thành viên kể cả trưởng nhóm; không mặc định hai worker.
- Cấu hình nhóm không hợp tất cả quyền riêng của các Agent.

### Implementation

- server/app/services/agentic/groups.py
- server/app/services/agentic/group_context.py

### Http Operations

- GET /api/v1/agents/conversations/{conversation_id}/group
- GET /api/v1/agents/conversations/{conversation_id}/members
- GET /api/v1/agents/groups
- POST /api/v1/agents/conversations/{conversation_id}/members
- POST /api/v1/agents/groups
- PUT /api/v1/agents/conversations/{conversation_id}/group
- PUT /api/v1/agents/conversations/{conversation_id}/members/{agent_id}

## UC-060 - Phân công và thực thi nhiệm vụ phụ thuộc

Actor: Người dùng có quyền trong workspace

Group: Nhóm Agent

Availability: current

### Preconditions

- Hội thoại nhóm hợp lệ; công việc nằm trong ngân sách gốc và quyền nguồn.

### Trigger

- Người dùng gửi yêu cầu cho trưởng nhóm.

### Main Flow

- Người dùng gửi yêu cầu cho trưởng nhóm.
- Trưởng nhóm chọn tự xử lý hoặc tạo task có mục tiêu, người nhận và phụ thuộc.
- Task store kiểm đồ thị; scheduler claim công việc sẵn sàng cho thành viên rảnh.
- Mỗi thành viên tự chạy actor loop; commit kết quả trước khi mở phụ thuộc; trưởng nhóm tổng hợp kết quả thật.

### Alternatives

- Chu trình, task trùng hoặc vượt giới hạn bị từ chối.
- Thành viên lỗi hoặc bận được thể hiện trên task; không được coi câu trả lời lead là mọi task đều đạt.

### Postconditions

- Task, attempt, kết quả và sự kiện có liên kết tới run gốc.

### Rules

- Concurrency phụ thuộc ready tasks, thành viên rảnh và ngân sách; không cố định hai.
- Một thành viên chỉ có một claim đang hoạt động; kết quả cần qua fence trước commit.

### Implementation

- server/app/services/agentic/team_scheduler.py
- server/app/services/agentic/team_task_store.py

### Http Operations

- GET /api/v1/agent-runs/{run_id}/tasks
- POST /api/v1/chat/stream

## UC-061 - Trao đổi giữa các thành viên và tổng hợp kết quả

Actor: Người dùng có quyền trong workspace

Group: Nhóm Agent

Availability: current

### Preconditions

- Người gửi/người nhận thuộc nhóm hiện hành và nội dung có thể công bố trong hội thoại.

### Trigger

- Trưởng nhóm hoặc thành viên gửi thông điệp cho thành viên liên quan.

### Main Flow

- Trưởng nhóm hoặc thành viên gửi thông điệp cho thành viên liên quan.
- Runtime kiểm người nhận và ghi thông điệp có danh tính, task và phạm vi.
- Thành viên xử lý nhiệm vụ riêng; báo kết quả có nguồn; trưởng nhóm nhận kết quả và nói chuyện bằng @tên thành viên.

### Alternatives

- Không có người nhận hợp lệ hoặc scope thay đổi: từ chối.
- Không tự công khai private prompt, private tool history hay bộ nhớ cá nhân.

### Postconditions

- Thông điệp công khai được quan sát, không thay thế hợp đồng kết quả task.

### Rules

- Trao đổi peer không phải spawn subagent tùy ý; @tên là cách thể hiện người nhận, không cấp quyền.

### Implementation

- server/app/services/agentic/team_collaboration.py
- server/app/services/agentic/actor_execution.py

### Http Operations

- GET /api/v1/agent-runs/{run_id}/events
- GET /api/v1/agent-runs/{run_id}/tasks
- POST /api/v1/chat/stream

## UC-062 - Theo dõi nhiệm vụ và kết quả thành viên

Actor: Người dùng có quyền trong workspace

Group: Nhóm Agent

Availability: current

### Preconditions

- Người dùng có quyền đọc run của hội thoại nhóm.

### Trigger

- Mở tab Nhiệm vụ trong hồ sơ nhóm.

### Main Flow

- Mở tab Nhiệm vụ trong hồ sơ nhóm.
- Chọn lượt; xem yêu cầu, điều phối, mục tiêu, người giao/nhận, phụ thuộc và tiến trình.
- Đọc kết quả từng task và trạng thái terminal, phân biệt với đáp án tổng hợp.

### Alternatives

- Task còn chờ, thất bại hoặc bị hủy phải giữ trạng thái thật.
- Không đọc run của người khác chỉ bằng ID.

### Postconditions

- Người dùng truy được cách phân công và kết quả, không cần xem chuỗi suy luận nội bộ.

### Rules

- completed của root không được diễn giải thành mọi task thành công hoặc đáp án đúng về học thuật.

### Implementation

- server/app/services/agentic/team_task_store.py
- fe/src/lib/groupTasks.ts

### Http Operations

- GET /api/v1/agent-runs/{run_id}/contract
- GET /api/v1/agent-runs/{run_id}/events
- GET /api/v1/agent-runs/{run_id}/tasks

## UC-063 - Trả lời câu hỏi bổ sung hoặc duyệt hành động đang chờ

Actor: Người dùng có quyền trong workspace

Group: Điều khiển lượt

Availability: current

### Preconditions

- Run thuộc người dùng và có yêu cầu chờ hợp lệ còn hạn.

### Trigger

- Mở câu hỏi hoặc yêu cầu duyệt trên lượt Agent.

### Main Flow

- Mở câu hỏi hoặc yêu cầu duyệt trên lượt Agent.
- Gửi câu trả lời hoặc chấp thuận/từ chối đúng wait ID, revision và nonce.
- Máy chủ kiểm payload binding, nguồn, quyền và thời hạn rồi xếp tiếp tục đủ điều kiện.

### Alternatives

- Token dùng lại, scope đổi, hết hạn hoặc revision sai: không thực thi.
- Từ chối không tạo tác dụng phụ; hành động không hỗ trợ không được tự động replay.

### Postconditions

- Chỉ hành động đã ràng buộc được tiếp tục; kết quả được ghi trong cùng hợp đồng run.

### Rules

- Actor wait approval khác HumanApproval của quyết định học sau khi workflow hoàn tất.
- Không khẳng định mọi tool ghi đều có cơ chế duyệt chung.

### Implementation

- server/app/services/agentic/actor_wait.py
- server/app/services/agentic/actor_approval.py

### Http Operations

- GET /api/v1/agent-runs/{run_id}/wait/{wait_id}
- POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/decision
- POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply

## UC-064 - Dừng và tiếp tục lượt đủ điều kiện

Actor: Người dùng có quyền trong workspace

Group: Điều khiển lượt

Availability: current

### Preconditions

- Run thuộc người dùng; thao tác tiếp tục chỉ hiện khi hợp đồng cho phép.

### Trigger

- Người dùng dừng lượt đang chạy hoặc mở lượt bị gián đoạn đủ điều kiện.

### Main Flow

- Người dùng dừng lượt đang chạy hoặc mở lượt bị gián đoạn đủ điều kiện.
- Runtime ghi hủy hoặc trạng thái chờ và checkpoint, đóng claim theo fence.
- Chỉ khi đủ điều kiện và có xác nhận của chủ lượt mới khôi phục actor; workflow P3 có cơ chế worker phục hồi riêng.

### Alternatives

- Không replay hành động ghi chưa biết kết quả.
- Hết ngân sách, scope/revision đổi hoặc đã terminal không hợp lệ: từ chối tiếp tục.

### Postconditions

- Không tạo hai owner cùng xử lý hoặc thêm một đáp án thành công giả.

### Rules

- Actor recovery có điều kiện không phải durable execution vô hạn.
- P3 non-edit auto recovery không phải cơ chế tự khởi động lại mọi Agent Team.

### Implementation

- server/app/services/agentic/actor_recovery.py
- server/app/services/agentic/action_journal.py

### Http Operations

- GET /api/v1/agent-runs/{run_id}/contract
- POST /api/v1/agent-runs/{run_id}/stop
- POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/decision
- POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply

## UC-065 - Quản lý trang Sổ tay và phạm vi hội thoại

Actor: Người dùng có quyền trong workspace

Group: Trợ lý Sổ tay

Availability: current

### Preconditions

- Trang hoặc bản nháp thuộc workspace và người dùng hiện hành.

### Trigger

- Mở trang Sổ tay hoặc lưu nội dung học vào Sổ tay.

### Main Flow

- Mở trang Sổ tay hoặc lưu nội dung học vào Sổ tay.
- Trợ lý xác định page key, trạng thái trang và thread; bản nháp có thể được chuyển sang trang đã lưu.
- Lịch sử được nạp đúng chủ thể và trang, không dùng lịch sử Conversation Chat thay thế.

### Alternatives

- Trang bị xóa, sai workspace hoặc bận thao tác ghi: từ chối an toàn, có thể nạp lại.

### Postconditions

- Trang và lịch sử trợ lý giữ đúng phạm vi.

### Rules

- Sổ tay không tự biến thành fact bộ nhớ cá nhân đã duyệt.

### Implementation

- server/app/services/study/notebook_page_state.py
- fe/src/components/notebook/NotePageEditor.tsx

### Http Operations

- GET /api/v1/study/notebook-assistant/{page_key}
- POST /api/v1/study/notebook-assistant/{page_key}/promote
- POST /api/v1/study/outputs/notebook

## UC-066 - Hỏi theo trang và quản lý luồng trao đổi

Actor: Người dùng có quyền trong workspace

Group: Trợ lý Sổ tay

Availability: current

### Preconditions

- Nguồn, trang, thread và model hợp lệ.

### Trigger

- Chọn luồng hoặc tạo luồng trao đổi mới; nhập câu hỏi theo trang.

### Main Flow

- Chọn luồng hoặc tạo luồng trao đổi mới; nhập câu hỏi theo trang.
- Adapter khóa writer, kiểm revision và idempotency rồi dựng ngữ cảnh qua TurnRuntime.
- Trợ lý đọc nguồn theo quyền, kiểm câu trả lời và lưu cặp hỏi/đáp cùng receipt trước khi công bố.

### Alternatives

- Yêu cầu trùng trả kết quả phù hợp; thao tác cạnh tranh không tạo hai lượt ghi.
- Đổi trang hoặc thread không được đưa đáp án vào trang mới.

### Postconditions

- Lịch sử đúng page/thread và có đáp án đã lưu hoặc lỗi thật.

### Rules

- Không dùng delegation loop tự do hoặc tự sửa trang.

### Implementation

- server/app/services/study/notebook_assistant_service.py
- server/app/services/study/notebook_workspace.py

### Http Operations

- DELETE /api/v1/study/notebook-assistant/{page_key}
- GET /api/v1/study/notebook-assistant/{page_key}
- GET /api/v1/study/notebook-assistant/{page_key}/threads
- POST /api/v1/study/notebook-assistant/{page_key}/stream
- POST /api/v1/study/notebook-assistant/{page_key}/threads

## UC-067 - Hỏi về vùng chọn và neo đoạn văn

Actor: Người dùng có quyền trong workspace

Group: Trợ lý Sổ tay

Availability: current

### Preconditions

- Vùng chọn nằm trong phiên bản nội dung hiện hành của trang.

### Trigger

- Bôi đen đoạn cần hỏi và gửi câu hỏi cho trợ lý.

### Main Flow

- Bôi đen đoạn cần hỏi và gửi câu hỏi cho trợ lý.
- Lưu/đọc neo theo trang; đối chiếu nội dung và hash để tìm vị trí.
- Trợ lý nhận đúng đoạn được chọn làm ngữ cảnh, không coi neo là nguồn tài liệu đã kiểm chứng.

### Alternatives

- Đoạn thay đổi hoặc không còn định vị được: báo neo không còn phù hợp, không gán nhầm đoạn.

### Postconditions

- Câu hỏi gắn với đoạn văn đã chọn trong đúng trang.

### Rules

- Neo là định vị ngữ cảnh, không phải cơ chế cho phép AI tự ghi nội dung.

### Implementation

- server/app/services/study/notebook_page_state.py
- fe/src/components/notebook/NoteThreadAnchor.tsx

### Http Operations

- GET /api/v1/study/notebook-assistant/{page_key}/anchors
- PUT /api/v1/study/notebook-assistant/{page_key}/anchors

## UC-068 - Chèn, sao chép hoặc xuất câu trả lời

Actor: Người dùng có quyền trong workspace

Group: Trợ lý Sổ tay

Availability: current

### Preconditions

- Có đáp án trợ lý và trang đích hợp lệ khi chèn.

### Trigger

- Chọn biểu tượng Chèn, Sao chép hoặc Tải trên câu trả lời.

### Main Flow

- Chọn biểu tượng Chèn, Sao chép hoặc Tải trên câu trả lời.
- Sao chép/xuất là thao tác rõ ràng của người dùng; chèn kiểm lại trang hiện hành và xung đột phiên bản.
- Chỉ lưu thay đổi khi người dùng yêu cầu, không mở quy trình đề xuất sửa tự động.

### Alternatives

- Trang đã thay đổi: yêu cầu xác nhận/nạp lại thay vì ghi đè âm thầm.
- Không dùng API proposal tương thích như một chức năng UI đang mở.

### Postconditions

- Nội dung chỉ được chèn khi có hành động của người dùng.

### Rules

- Các nút thao tác là icon có nhãn trợ năng; đề xuất sửa không thuộc UI hiện hành.

### Implementation

- fe/src/components/notebook/NoteCompanion.tsx
- fe/src/components/notebook/NotePageEditor.tsx

### Http Operations

- GET /api/v1/study/notebook-assistant/{page_key}

## UC-069 - Xem lộ trình và tiến độ học đã lưu

Actor: Người dùng có quyền trong workspace

Group: Hành trình học

Availability: current

### Preconditions

- Có hồ sơ và nội dung hành trình học được lưu theo quyền.

### Trigger

- Mở Hành trình học từ giao diện học tập.

### Main Flow

- Mở Hành trình học từ giao diện học tập.
- Đọc đề cương, mục tiêu, trạng thái và tiến độ đã lưu; mở nội dung học liên quan khi có.
- Không yêu cầu thiết lập mới hoặc chạy nghiên cứu nội bộ trên màn hình này.

### Alternatives

- Chưa có dữ liệu: hiển thị trạng thái rỗng, không bịa lộ trình.
- API ghi cũ còn được kiểm quyền nhưng không có nghĩa UI có biểu mẫu tương ứng.

### Postconditions

- Người dùng xem được hành trình hiện có; không có tác vụ sinh ngoài ý muốn.

### Rules

- Hành trình học là giao diện chỉ xem; không đồng nhất với ranker ra quyết định.

### Implementation

- fe/src/components/learning/LearningJourney.tsx
- server/app/api/v1/learning_journey.py

### Http Operations

- GET /api/v1/learning/journeys/{key}

## UC-070 - Tìm nguồn gốc và tải tệp do tác tử tạo

Actor: Người dùng có quyền trong workspace

Group: Tệp đã tạo

Availability: current

### Preconditions

- Người dùng có quyền với tệp và hội thoại tạo ra tệp.

### Trigger

- Mở danh sách tệp đúng Chat, Agent hoặc nhóm.

### Main Flow

- Mở danh sách tệp đúng Chat, Agent hoặc nhóm.
- Lọc theo hội thoại/tác tử khi phù hợp; xem tên tệp, nguồn gốc, kiểu và thời gian.
- Mở hoặc tải qua endpoint kiểm quyền; Agent/nhóm đặt danh sách trong cấu hình/hồ sơ thay vì trộn mọi tệp workspace.

### Alternatives

- Tệp bị xóa hoặc namespace sai: không tải.
- Không đoán nguồn gốc chỉ từ phần mở rộng hoặc tên tệp trùng nhau.

### Postconditions

- Tệp được truy xuất trong đúng scope, phân biệt với học liệu gốc được gắn.

### Rules

- Trợ lý Sổ tay dùng thao tác xuất câu trả lời; không bắt buộc có kho tạo tệp riêng.

### Implementation

- server/app/services/agentic/adapters/actor_files.py
- fe/src/components/chat/GeneratedFilesPanel.tsx

### Http Operations

- GET /api/v1/agents/conversations/{conversation_id}/files
