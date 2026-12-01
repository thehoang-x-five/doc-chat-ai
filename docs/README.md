# Tài Liệu TheDocAI

Tài liệu cho hệ thống AI đa tác tử hỗ trợ phân tích học liệu đa phương thức
và ra quyết định học tập cá nhân.

## Đọc Theo Nhu Cầu

| Nhu cầu | Tài liệu |
| --- | --- |
| Chạy ứng dụng | [Cài đặt](INSTALLATION.md), [README dự án](../README.md) |
| Hiểu sản phẩm | [Tổng quan](PROJECT_OVERVIEW.md) |
| Học chi tiết để báo cáo | [Hướng dẫn học toàn bộ dự án](final/THEDOCAI_HUONG_DAN_HOC_TOAN_BO_DU_AN.html) |
| Nộp báo cáo | [Báo cáo cuối kỳ](reports/final/README.md) |
| Xem kiến trúc | [Sơ đồ hệ thống](SYSTEM_ARCHITECTURE_DIAGRAM.md), [bốn bề mặt AI](uml/surfaces/README.md) |
| Theo từng bước xử lý | [Full flow PUML](uml/README.md) |
| Tra dữ liệu và ERD | [ERD](ERD_DIAGRAM.md), [từ điển dữ liệu](specifications/schema_dictionary.md) |
| Tra API và use case | [API](API_REFERENCE.md), [đặc tả](specifications/README.md) |
| Trình diễn | [Demo thư viện mini](demo/README.md) |
| Xem kết quả thực tế | [Nghiệm thu](reports/acceptance/README.md) |
| Kiểm tính đầy đủ của sơ đồ | [Trạng thái tài liệu](DOCUMENTATION_STATUS.md) |

## Cấu Trúc

```text
docs/
  README.md
  INSTALLATION.md
  PROJECT_OVERVIEW.md
  API_REFERENCE.md
  CODEBASE_INVENTORY.md
  ERD_DIAGRAM.md
  SYSTEM_ARCHITECTURE_DIAGRAM.md
  DOCUMENTATION_STATUS.md
  DOCUMENTATION_CATALOG.md
  documentation_manifest.json
  IMPLEMENTATION_PLAN.md
  MANUAL_CHAT_TEST_PLAN.md
  RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md
  specifications/          API, OpenAPI, schema và 70 use case hiện hành
  uml/
    01_...10_*.puml         Mười full flow nghiệp vụ
    surfaces/              Kiến trúc Chat, Agent riêng, nhóm và Sổ tay
    erd/                   ERD toàn bộ và theo miền
    usecases/              Use case tổng quan và 19 nhóm
    design/                Deployment, sequence, state và class
  final/                   Một file học HTML, bảng kiểm và bàn giao
  reports/
    final/                 Báo cáo cuối kỳ và snapshot hình/dữ liệu
    acceptance/            Checklist và bằng chứng nghiệm thu
  demo/                    Nguồn, skills, cấu hình và kịch bản demo
  research/                Protocol và hướng dẫn đánh giá
  cleanup/                 Kiểm kê, kết quả rà và bản đồ lưu trữ
```

## Phiên Bản Và Phạm Vi

Bộ đặc tả hiện hành có 78 bảng, 871 cột, 139 ràng buộc FK, 328 thao tác API
trên 271 đường dẫn và 70 use case (68 hiện hành, 2 tương thích).
Số liệu được đối chiếu với SQLAlchemy metadata và OpenAPI phục vụ trên máy.

PUML là nguồn chỉnh sửa; SVG dùng để phóng to, PNG để xem/chèn hình. Bộ hình
trong báo cáo cuối kỳ là snapshot gắn với Word/PDF; không sửa bytes của một
bản báo cáo đã lưu chỉ để khớp ảnh render mới.

Tài liệu giữa kỳ, nhật ký triển khai, bản thiết kế mục tiêu và sơ đồ cũ không
còn nằm trong bộ tài liệu hiện hành. Khi cần tra nguồn của một kết quả đã lưu,
dùng [bản đồ lưu trữ](cleanup/ARCHIVE.md).

Sơ đồ render được hoặc task thực thi xong không chứng minh câu trả lời AI
luôn đúng. Kết quả model, fixture, HTTP health và kiểm tài liệu có phạm vi riêng.
