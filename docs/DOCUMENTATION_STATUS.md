# Phạm Vi Và Tính Nhất Quán Tài Liệu

## Nguồn Hiện Hành

| Hạng mục | Bộ tài liệu |
| --- | --- |
| Mười full flow | `uml/01_...10_*.puml` |
| Bốn kiến trúc bề mặt | `uml/surfaces/` |
| ERD mọi bảng/cột/FK | `uml/erd/`, `specifications/schema.json` |
| 70 use case, 19 nhóm | `uml/usecases/`, `specifications/use_cases.json` |
| Deployment/sequence/state/class | `uml/design/` |
| API và reusable schema | `specifications/openapi_snapshot.json` |
| Kết quả kiểm tài liệu | [Audit máy đọc](cleanup/documentation_audit.json) |
| Danh mục và hash | [Manifest](documentation_manifest.json) |

## Kiểm Đối Chiếu

ERD được so với metadata ORM: 78 bảng, 871 cột, 139 FK, không có sai khác cấu
trúc hoặc kiểu dữ liệu. OpenAPI snapshot khớp 328 thao tác trên 271 đường dẫn;
có 275 schema. Bộ use case giữ 68 ca hiện hành và 2 ca tương thích.

Audit ghi riêng bao phủ ERD/use case, nguồn triển khai, đầu ra render, liên
kết và checksum báo cáo. SVG/PNG phải được sinh từ PUML cùng bộ, không ghép
ảnh cũ với nguồn mới rồi gọi là cập nhật.

## Các Giới Hạn Cần Hiểu Đúng

- Kiểm metadata/schema không đọc hay xác nhận dữ liệu của người dùng.
- Render/syntax và đối chiếu đường dẫn không phải chạy E2E mọi nhánh.
- Sequence/class là các góc nhìn chọn lọc; full flow và source giữ chi tiết.
- Nghiệm thu phần mềm khác với chất lượng câu trả lời và hiệu quả sư phạm.
- Báo cáo cuối kỳ được giữ như artifact theo manifest; hướng dẫn học hiện hành
  là một file HTML tự chứa trong `final/`, không chỉnh số liệu báo cáo để che khác biệt.
- Liên kết đến hồ sơ đã đưa ngoài repo được truy qua
  [bản đồ lưu trữ](cleanup/ARCHIVE.md), không giả rằng tệp cũ còn trong source.

Các nguồn chi tiết cho Chat, Actor, Team, Notebook, task store và lifecycle
được ghi ở [bốn kiến trúc](uml/surfaces/README.md) và audit.
