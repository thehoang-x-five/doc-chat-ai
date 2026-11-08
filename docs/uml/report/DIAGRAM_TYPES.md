# Phạm vi các loại sơ đồ

## Kết luận rà soát

Bộ đầu tiên chủ yếu là activity, component và ERD; chưa đủ góc nhìn để giải
thích ai dùng hệ thống, thông điệp chạy theo thứ tự nào và trạng thái thay đổi
ra sao. Bộ tiếng Việt bổ sung các góc nhìn này theo source hiện có.

Có **8 nhóm sơ đồ chính**, phù hợp phần kiến trúc / thiết kế của báo cáo.
Điều đó không có nghĩa đã vẽ mọi loại UML hoặc mọi nhánh của mọi endpoint.

| Nhóm | Hình | Mục đích / ranh giới |
|---|---|---|
| Kiến trúc / thành phần | [01](svg/report_01_architecture.svg), [20](svg/report_20_services.svg) | Lớp dịch vụ, dữ liệu, provider, worker; không giả là thứ tự thực thi |
| Ca sử dụng | [21](svg/report_21_use_cases.svg) | Người dùng, admin, tác nhân ngoài; ACL chi tiết vẫn ở flow sở hữu |
| Hoạt động | Hình 02-19 trong [thư viện](index.html) | Chat, Edit, P3, nạp nguồn/index/Graph, Study/media, Auto/catalog, memory, identity, operations |
| Trình tự | [23 Chat P3](svg/report_23_sequence_chat.svg), [24 upload](svg/report_24_sequence_upload.svg) | Request, SSE, commit, dispatch, worker; không gộp storage thành distributed transaction |
| Trạng thái | [25 tài liệu](svg/report_25_document_states.svg), [26 Agent](svg/report_26_agent_states.svg), [27 Study](svg/report_27_study_states.svg) | Nhánh thành công, lỗi, hủy, retry / resume; approval và export không bị trộn với run |
| Triển khai | [22](svg/report_22_deployment.svg) | Container / network / queue / store từ Compose; cấu hình dev, không tự thêm HA hoặc Kubernetes |
| Dữ liệu / ERD | [Một ảnh PNG toàn bộ](posters/erd_all_tables.png), [SVG](svg/erd_all_tables.svg), [từ điển](schema_dictionary.md) | Mọi bảng/cột và FK ORM; không chứng nhận database đích đã migrate |
| Lớp / hợp đồng lõi | [28 Agent](svg/report_28_agent_classes.svg) | Registry, typed plan, scheduler, bốn Agent và kiểu kết quả; không tạo base class giả |

## Những gì không tuyên bố đã đủ

- Class diagram chỉ là lõi Agent, không phải mọi lớp FE / BE. ERD mô tả persistence,
  không thay thế class diagram nghiệp vụ.
- Sequence diagram là hai kịch bản quan trọng. OAuth, approval, Edit, export có
  activity chi tiết nhưng chưa có sequence riêng cho mọi biến thể lỗi / race.
- Không tạo object diagram, communication diagram hoặc timing diagram chỉ để
  đủ tên loại UML. Những góc nhìn đó cần câu hỏi thiết kế cụ thể; hiện không phải
  phần thiếu bắt buộc để hiểu kiến trúc này.
- Luồng thí nghiệm / benchmark thuộc protocol nghiên cứu. Sơ đồ runtime không
  được dùng thay kết quả thực nghiệm, human review hoặc bằng chứng production.
- Mười flow kỹ thuật gốc vẫn còn đầy đủ dưới dạng vector, giữ ngôn ngữ tham chiếu
  ban đầu. Bản tiếng Việt theo miền không đồng nghĩa đã dịch từng note của chúng.

## Chọn hình chèn báo cáo

Phần chính nên dùng kiến trúc, ca sử dụng, triển khai, các flow đúng chủ đề,
một sequence, trạng thái và ERD theo miền. Ảnh ERD toàn bộ thích hợp trang ngang
lớn / phụ lục điện tử; khi ép 57 bảng vào A4, tăng dpi không làm chữ to lên.

[Ma trận hình/source](coverage.md) khai báo phạm vi từng hình. Cổng kiểm xác nhận
tham chiếu tồn tại, metadata khớp, render/font/text không lỗi; không tự chứng minh
mọi câu mô tả đều đúng hoặc toàn hệ thống đã qua nghiệm thu.
