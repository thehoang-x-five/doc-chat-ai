# Sổ thiết kế thư viện mini

Ghi chú do nhóm demo soạn trước, không phải câu trả lời của mô hình hay chứng
nhận đã kiểm thử. Dữ liệu dự án hoàn toàn tổng hợp.

## Quyết định cần đối chiếu nguồn

- POL-1.2: tối đa 3 Loan mở, thời hạn 14 ngày.
- Loan gắn Copy; Reservation gắn Book theo DATA-1.2 và ERD-1.2.
- Reader không xác nhận mượn/trả theo PERM-1.2.
- DRAFT-0.3 là đề xuất 5/21 đã bị thay thế, không phải chính sách hiện hành.

## Câu hỏi còn mở

- Mức phạt và tiền tệ là gì? Chưa quyết định.
- Giữ chỗ bao nhiêu giờ? Chưa quyết định.
- SLA p95 là bao nhiêu? Chưa quyết định.

## Việc dự kiến

- Đối chiếu tiêu chí AC-01 đến AC-06 với ERD và ma trận quyền.
- Kiểm tra cạnh tranh trên cùng Copy bằng ca kiểm thử, chưa báo kết quả.
- Tự trả lời bài luyện khi người dùng chủ động làm; hiện chưa có bài làm.
