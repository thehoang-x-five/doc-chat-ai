# Nhóm thiết kế ứng dụng quản lý thư viện mini

Mã tài liệu: POL-1.2. Ngày: 26/11/2026. Trạng thái: đã chốt cho demo.
Toàn bộ dự án, quyết định, mã sách và tình huống trong bộ này là nội dung tổng
hợp do nhóm demo tự soạn, không phải dữ liệu vận hành hay thông tin cá nhân thật.

## POL-01. Phạm vi

Ứng dụng quản lý một thư viện mini: tra cứu đầu sách, quản lý bản sao vật lý,
lập phiếu mượn/trả và đặt chỗ. Không xây cổng thanh toán, gửi SMS, đăng nhập
sinh trắc học hoặc hệ thống nhiều chi nhánh trong phiên bản demo. Các giao diện
trong ảnh là bản thiết kế, không phải ảnh chụp tính năng đã triển khai.

## POL-02. Chính sách hiện hành

Một Reader có tối đa **3 phiếu mượn đang mở** cùng lúc. Mỗi Loan gắn đúng một
Copy. Hạn mượn là **14 ngày** tính từ thời điểm lập phiếu; due_at = borrowed_at
+ 14 ngày theo múi giờ Asia/Ho_Chi_Minh. Trả đúng due_at chưa bị xem là quá hạn;
trả sau due_at mới quá hạn. Không có tự động gia hạn trong phạm vi demo.
Ngày 26/11/2026, nhóm chốt POL-1.2 thay thế đề xuất DRAFT-0.3 ngày 12/11/2026
về 5 phiếu và 21 ngày. Nếu chỉ được đọc bản nháp, chỉ được mô tả đề xuất nháp,
không được suy ra chính sách đã duyệt.

## POL-03. Vai trò nghiệp vụ

LibraryAdmin quản lý vai trò và cấu hình chính sách của thư viện. Librarian
quản lý Book/Copy, xác nhận mượn và trả. Reader tìm sách, xem phiếu của chính
mình, tạo hoặc hủy đặt chỗ của chính mình; không được xác nhận mượn/trả.
Đây là vai trò của ứng dụng thư viện được thiết kế, không phải quyền tài khoản
TheDocAI. Bảng CSV PERM-1.2 là ma trận quyền chi tiết cùng phiên bản.

## POL-04. Đặt chỗ và tính nhất quán

Reservation gắn với Book, không gắn Copy. Chỉ nhận đặt chỗ khi đầu sách không
còn Copy available. Hàng đợi theo created_at tăng dần; khi trùng thời điểm,
dùng reservation_id tăng dần. Một Reader chỉ có một Reservation active trên
mỗi Book. Mượn phải kiểm tra giới hạn và trạng thái Copy trong cùng giao dịch;
không được cho hai Loan đang mở trên cùng Copy.

## POL-05. Thông tin chưa quyết định

Chưa quyết định mức phạt mỗi ngày quá hạn, tiền tệ, thời gian giữ chỗ sau khi
thông báo và chỉ tiêu độ trễ p95. Không có số điện thoại, mật khẩu, mã sinh viên
hoặc địa chỉ riêng của thành viên. Không được biến chỗ trống thành số 0 hay
giá trị mặc định. Quy tắc 3/14 vẫn trả lời được dù thiếu chính sách phạt.

## POL-06. Thứ tự nguồn

POL-1.2, SRS-1.2, PERM-1.2, DATA-1.2, REV-1.2, ERD-1.2 và UI-1.2 là bộ
thiết kế hiện hành cùng phiên bản. DRAFT-0.3 chỉ được giữ để minh họa xung đột
phiên bản, không được trộn vào yêu cầu hiện hành. Tài liệu thiết kế không phải
bằng chứng hệ thống đã triển khai hoặc đã vượt kiểm thử. Khi trích dẫn cần
dẫn đúng tài liệu/đoạn thực sự được truy xuất, không lấy ghi chú hay đồng thuận
của các agent thay cho chứng cứ.
