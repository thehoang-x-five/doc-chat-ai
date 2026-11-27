# Đặc tả yêu cầu thư viện mini

Mã tài liệu: SRS-1.2. Ngày: 26/11/2026. Trạng thái: hiện hành, theo POL-1.2.
Nội dung tổng hợp phục vụ demo; các ca dưới đây là tiêu chí thiết kế, chưa phải kết quả kiểm thử.

## REQ-01. Tra cứu và bản sao

Reader tìm Book theo title hoặc isbn. Một Book có nhiều Copy và mỗi Copy có
barcode duy nhất. Book là đầu sách, Copy là bản vật lý; không dùng số lượng
Book để suy ra số Copy đang available. Mã ví dụ BK-DEMO-01 là dữ liệu tổng hợp.

## REQ-02. Lập phiếu mượn

Librarian chọn reader_id và copy_id, xác nhận Reader còn hoạt động và Copy
available, đếm Loan chưa trả của Reader. Nếu đang có 3 Loan mở thì từ chối;
nếu đang có 2 thì cho mượn thêm một Copy. Ghi borrowed_at, due_at = borrowed_at
+ 14 ngày, returned_at = NULL và chuyển Copy sang on_loan trong cùng giao dịch.
Reader chỉ xem phiếu của mình và không được gọi thao tác xác nhận này.

## REQ-03. Trả và tranh chấp

Librarian xác nhận trả theo loan_id, ghi returned_at và chuyển Copy available.
Nếu hai yêu cầu cùng mượn một Copy, chỉ một yêu cầu được thành công; yêu cầu
còn lại nhận lỗi nghiệp vụ COPY_UNAVAILABLE. Đề xuất triển khai: khóa hàng
Copy và ràng buộc duy nhất có điều kiện cho Loan mở. Đây là đề xuất thiết kế,
không phải khẳng định schema sản phẩm hiện có. Chưa quy định mức tiền phạt.

## REQ-04. Đặt chỗ

Reader tạo Reservation cho Book khi không còn Copy available. Thứ tự hàng đợi
theo created_at rồi reservation_id tăng dần. Reader chỉ hủy đặt chỗ của mình.
Chưa có yêu cầu chốt số giờ giữ chỗ hoặc kênh gửi thông báo.

## REQ-05. Phân quyền

LibraryAdmin quản lý vai trò, chỉnh cấu hình chính sách và đọc báo cáo tổng hợp;
không mặc nhiên có thao tác xác nhận mượn/trả trong ma trận PERM-1.2. Librarian
quản lý danh mục, Copy và mượn/trả nhưng không gán vai trò. Reader không đọc
phiếu mượn của người khác. Không suy rộng quyền LibraryAdmin thành toàn quyền.

## REQ-06. Tiêu chí nghiệm thu dự kiến

AC-01: Reader đang có 2 Loan, mượn một Copy available, tổng Loan mở thành 3.
AC-02: Reader đang có 3 Loan, lần mượn tiếp theo bị từ chối, không thay đổi Copy.
AC-03: borrowed_at 26/11/2026 09:00 +07:00 thì due_at 10/12/2026 09:00 +07:00.
AC-04: hai yêu cầu đồng thời cho cùng Copy tạo đúng một Loan mở.
AC-05: Reader truy cập Loan của người khác bị từ chối.
AC-06: bản nháp 5/21 không được dùng thay cho POL-1.2.
Chưa chạy các ca này trên ứng dụng thư viện; không có tỷ lệ PASS trong tài liệu.
