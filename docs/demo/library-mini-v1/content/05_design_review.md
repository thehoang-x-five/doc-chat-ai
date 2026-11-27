# Biên bản rà soát thiết kế thư viện mini

Mã tài liệu: REV-1.2. Ngày: 26/11/2026. Tác giả: nhóm demo tổng hợp.
Không có danh sách người thật, chữ ký thật hay kết quả thực thi phần mềm.

## REV-01. Quyết định đã chốt

Giữ chính sách 3 Loan mở, 14 ngày theo POL-1.2. Bản DRAFT-0.3 về 5 Loan và
21 ngày đã bị thay thế. Dùng tên vai trò LibraryAdmin, Librarian, Reader.
LibraryAdmin không mặc nhiên xác nhận mượn/trả; phải theo ma trận quyền.

## REV-02. Thiết kế dữ liệu

Project quản lý phạm vi Book và Reader. Book có nhiều Copy. Loan trỏ đến Copy
và Reader; Reservation trỏ đến Book và Reader. Hình ERD-1.2 minh họa các liên
kết này. Không thêm khóa copy_id vào Reservation chỉ vì hàng đợi cuối cùng
sẽ được phục vụ bằng một bản sao. Thực thi tính nhất quán bằng giao dịch và
ràng buộc là đề xuất cần nhóm triển khai và kiểm thử, chưa có bằng chứng PASS.

## REV-03. Rà soát giao diện

Ảnh UI-1.2 là bản thiết kế tĩnh màn hình Librarian. Ô thống kê bên trái có
giá trị 2/3 cho phiếu đang mở; ô bên phải có nhãn 14 ngày. Trong bảng có dòng
COPY-DEMO-03 với trạng thái đang mượn, nút Xác nhận mượn ở dòng này bị vô hiệu
hóa. Màu không phải căn cứ duy nhất: trạng thái và nút có chữ rõ ràng.
Những số trên là dữ liệu minh họa, không phải số mượn thật của chủ tài khoản.

## REV-04. Việc chưa chốt

Chưa quyết định mức phạt, tiền tệ, số giờ giữ chỗ, kênh thông báo và SLA p95.
Cần hỏi nhóm nghiệp vụ trước khi đưa các trường đó vào đặc tả chính thức.
Không ghi số tiền mặc định trong tài liệu hay coi ô trống DATA-R3 là miễn phí.

## REV-05. Gói kiểm thử dự kiến

Ưu tiên ranh giới 2/3/4 Loan, due_at đúng 14 ngày, trả đúng hạn và sau hạn,
hai giao dịch cùng Copy, quyền Reader trên Loan người khác, và hàng đợi cùng
created_at. Các tiêu chí này là kế hoạch kiểm thử, không phải lịch sử học tập,
điểm số hay đánh giá năng lực của bất kỳ người dùng nào.
