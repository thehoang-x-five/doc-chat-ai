# Kiểm Tra Đồng Bộ Báo Cáo Với Mã Nguồn

Phạm vi: bản Word/PDF cuối kỳ và toàn bộ hình có đánh số được nhúng trong báo
cáo. Không đồng nhất phạm vi này với mọi PUML lịch sử, thiết kế mục tiêu hoặc
sơ đồ dự án tham khảo trong kho mã. Không thay đổi sản phẩm, dữ liệu nghiệp vụ
hoặc gọi model trong lượt đối chiếu tài liệu này.

## Những Chỗ Đã Sửa

| Nội dung | Bản trước | Bản hiện hành |
|---|---|---|
| Use case | 54 ca cũ và hai bảng bổ sung chưa có mã | 70 ca; giữ 54 đặc tả gốc, thêm UC-055–UC-070 có tác nhân, điều kiện, luồng chính, ngoại lệ, kết quả, quy tắc và API |
| Sơ đồ use case | Nhóm Agent chủ yếu có trace và HumanApproval | Tổng quan và các nhóm được tái dựng; thêm Agent riêng, nhóm, điều khiển lượt, Sổ tay, hành trình chỉ xem và tệp |
| Dữ liệu | Chi tiết mới nhưng đoạn tổng quan còn 57 bảng/105 FK | Thống nhất 78 bảng, 871 thuộc tính, 139 FK từ metadata; 32 bản ERD in và ranh giới PostgreSQL/MinIO/graph/cache/broker |
| API | Chi tiết mới nhưng đoạn tổng quan còn 238 thao tác/203 URL | 328 thao tác/271 URL, 275 schema OpenAPI; thêm kiến trúc API và điều kiện publication/SSE/transaction |
| Triển khai | Hình cũ còn frontend Vite dev server | React production bundle/Nginx; vẫn nêu backend dev default và Compose không phải HA |
| Runtime | Hình vòng đời chủ yếu mô tả P3 | Tách workflow P0–P3, actor độc lập và nhóm; thêm waiting_human/resume_queued, task/attempt/lease và chờ owner |
| Song song | Hình hai nhánh có thể bị đọc thành batch barrier | Ready tasks/thành viên rảnh/budget; FIRST_COMPLETED, commit kết quả trước mở phụ thuộc; không cố định hai worker |
| Nguồn | Chú thích Chat [] dễ lẫn với Notebook | Entry Chat [] chuẩn hóa None; danh sách ID cụ thể giới hạn nguồn; Notebook [] giữ page-only |
| UI tương thích | API cũ có thể bị hiểu là UI còn mở | Research/proposal không khôi phục; Hành trình học chỉ xem; API cũ và bảng dữ liệu tương thích vẫn được ghi nhận |

## Minh Chứng Tài Liệu

- [Kiểm kê từng hình](architecture_consistency.json): 99 hình gồm 88 sơ đồ,
  bảy ảnh giao diện, bốn hình thực nghiệm lịch sử. Có caption, nguồn, SHA256;
  sơ đồ có PUML tương ứng, bản in mới có hash mã liên quan.
- [Danh mục use case](assets/current_use_cases.json): 70 mã liên tục; API được
  đối chiếu router, method và path, không chỉ so tên hàm trùng giữa các module.
- [Dữ liệu](assets/current_schema.json) lấy declarations hiện hành, không kết nối DB.
- [API](assets/current_openapi.json) lấy schema local; không gọi endpoint nghiệp vụ.
- [Bộ kiểm](document_checks.xml) và [kiểm PDF](pdf_quality.json) ghi kết quả cuối.
- Kết quả trên bản xuất cuối: 45 bài và 13 kiểm tra con đạt. PDF 375 trang,
  không có lỗi trường Word, trang trắng hoặc từ vượt khổ; đã xem các trang
  use case nhóm, API, dữ liệu và trạng thái tác tử. Có kiểm bytes hình nhúng
  sau khi Microsoft Word xuất tài liệu, không chỉ so hash các PNG rời.
- Word nguồn V6 giữ nguyên SHA256; bản trước lượt sửa được sao lưu ngoài repo.

## Giới Hạn

Kiểm tra này xác nhận sự nhất quán tài liệu và nguồn hình, không chứng nhận
mọi nhánh runtime hoặc chất lượng AI đã đạt. Bốn hình thực nghiệm giữ nguyên
điều kiện lịch sử; không tạo lại số liệu theo kiến trúc mới. Báo cáo vẫn nêu
ca nhóm ba thành viên chưa chứng minh mọi nhiệm vụ hoàn tất đúng, chưa có
đối sánh hoàn chỉnh Self-RAG/CRAG/MAIN-RAG trong cùng điều kiện và chưa có
bằng chứng nhân quả cải thiện học tập.
