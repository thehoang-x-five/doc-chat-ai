---
name: multimodal-data-design-review
description: Đọc ảnh ERD, ảnh giao diện và bảng từ điển dữ liệu để kiểm quan hệ, khóa ngoại và trạng thái thao tác.
metadata:
  domain: data-modeling
  language: vi
---

## Cách quan sát

Ảnh đính kèm cần công cụ quan sát ảnh được cấp. Đọc nhãn, đầu nối và trạng thái nút thực sự thấy; chữ không rõ thì nói không rõ, không suy từ tên file hoặc lời người hỏi. Một mã nhìn thấy không tự chứng minh quan hệ ERD hay mọi trạng thái màn hình.

Đối chiếu khóa ngoại trong từ điển với hộp/đường nối trên ERD. Phân biệt thực thể loại với đối tượng cụ thể và lịch sử giao dịch. Nêu nguồn của từng kết luận; không bịa field không xuất hiện.

Thiết kế đề xuất không phải migration/code đã thực thi. Khi được hỏi nhất quán đồng thời, nêu invariant và cách kiểm/khóa đề xuất nhưng không báo đã test thành công. Chỉ xử lý task đang nhận; không tạo nhóm con.
