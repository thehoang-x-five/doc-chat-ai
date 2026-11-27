# Báo Cáo Cuối Kỳ TheDocAI

Báo cáo dự án **Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học
liệu đa phương thức và ra quyết định học tập cá nhân**.

## Đọc Báo Cáo

- [Word](BAO_CAO_CUOI_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065.docx).
- [PDF](BAO_CAO_CUOI_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065.pdf).
- [Bản thảo Markdown](BAO_CAO_CUOI_KY_THEDOCAI.md).

Bản Word/PDF gồm 364 trang, 70 use case, 244 bảng và 99 hình có đánh số.
Nội dung bao gồm bài toán, cơ sở lý thuyết, yêu cầu, kiến trúc, thiết kế dữ
liệu/API, hiện thực, đánh giá và giới hạn của hệ thống.

## Dữ Liệu Và Hình Đi Kèm

| Tài nguyên | Nội dung |
| --- | --- |
| [Use case](assets/current_use_cases.json) | Đặc tả 70 ca sử dụng |
| [API](assets/current_api_inventory.json), [OpenAPI](assets/current_openapi.json) | Snapshot 328 thao tác API |
| [Schema](assets/current_schema.json) | Snapshot 78 bảng và 871 cột |
| [Full flow](assets/current_flows/) | Nguồn và hình luồng hệ thống |
| [ERD](assets/current_erd/) | Thiết kế dữ liệu |
| [Nguồn hình in](assets/print_sources/) | Sơ đồ dùng để trình bày |
| [Hình thực nghiệm](assets/measurements/) | Biểu đồ theo cấu hình và phạm vi phép đo |
| [Manifest báo cáo](report_manifest.json) | Đầu vào và checksum artifact |
| [Đối chiếu hình](architecture_consistency.json) | Nguồn, loại hình và hash hình nhúng |
| [Kiểm PDF](pdf_quality.json) | Kết quả kiểm cấu trúc và bố cục tài liệu |

PUML chi tiết của sản phẩm nằm tại [docs/uml](../../uml/README.md).
Dùng manifest để chọn đúng hình; một hình của snapshot khác không tự trở
thành kiến trúc hiện hành chỉ vì được đặt trong thư mục báo cáo.

## Phạm Vi Đánh Giá

Chương 6 trình bày ba dataset, năm phương pháp nghiên cứu, truy hồi 420 câu, QA 140 câu qua bảy cấu hình, Critic 150 phản hồi và SAKT trên 3.334 tương tác test. Số liệu nghiên cứu và kết quả kiểm phần mềm có phạm vi khác nhau. Các giới
hạn, lỗi model/provider và ca chưa đạt phải được đọc cùng
[hồ sơ nghiệm thu](../acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).
Không dùng số test, số hình hoặc số trang để suy ra độ chính xác AI.

Để học luồng xử lý và chuẩn bị trình bày, đọc
[hướng dẫn chuyên sâu](../../final/HUONG_DAN_HOC_VA_BAO_VE_THEDOCAI.md) và
[kịch bản demo](../../demo/README.md).
