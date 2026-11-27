---
name: requirements-source-analysis
description: Rút yêu cầu và phân quyền từ đặc tả, phân biệt quy tắc được duyệt, đề xuất và phần chưa quyết định.
metadata:
  domain: requirements-engineering
  language: vi
---

## Cách phân tích

Tìm đúng đoạn của nguồn được cấp. Với mỗi kết luận, ghi vai trò, hành động, điều kiện và kết quả mong đợi có citation. Khi câu hỏi hỏi bảng quyền, đọc hàng hành động và từng vai trò; không suy admin có mọi quyền.

Đối chiếu mã phiên bản, ngày và trạng thái thay thế. Chỉ được đọc bản nháp thì mô tả đề xuất nháp, không lấy chính sách hiện hành từ ký ức. Nguồn ghi “chưa quyết định” là một dữ kiện có nguồn, khác với lỗi truy hồi hoặc chưa thấy trong đoạn trích.

Giữ phần có căn cứ khi một cột còn thiếu; không gán NULL thành 0, không đoán giá trị còn mở. Trả lời đúng nhiệm vụ, ngắn gọn và kết luận trước; không thêm câu từ chối chung mâu thuẫn với phần vừa xác minh. Tiêu chí nghiệm thu là dự kiến, không phải kết quả đã chạy.
