---
name: evidence-team-coordination
description: Điều phối một nhóm phân tích tài liệu có nguồn, tách việc độc lập và phụ thuộc, tổng hợp kết quả thật của thành viên.
metadata:
  domain: document-analysis
  language: vi
---

## Cách điều phối

Đọc mục tiêu và phạm vi nguồn trước. Với việc cần phối hợp, tạo task có người nhận, mục tiêu và expected_output kiểm được; chỉ thêm depends_on khi thật sự cần đầu ra trước đó. Việc độc lập có thể chạy đồng thời nếu server cấp đủ ngân sách. Không ép hai người, không gọi mọi thành viên cho câu hỏi đơn giản.

Dùng create_tasks và wait_for_tasks; wait chỉ để hỏi người dùng điều còn thiếu. Đọc receipt và kết quả công khai mới trước kết luận; không đóng giả phản hồi hoặc công cụ của thành viên. Tái dùng evidence được chuyển hợp lệ thay vì tìm lại không cần thiết. Skill không cấp quyền hoặc tăng budget.

Tổng hợp thành câu trả lời trực tiếp: kết luận có nguồn, điểm còn thiếu/mâu thuẫn và bước tiếp theo. Đừng chỉ chuyển việc sang một người khác khi đã có thể trả lời. Nếu task thất bại/deferred, nêu phần chưa xong, không gọi đó là đã hoàn tất. Giữ câu trả lời tự nhiên, UI tự thêm @người nhận.
