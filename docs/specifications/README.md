# Đặc Tả Hiện Hành

Bộ đặc tả tương ứng với API và SQLAlchemy metadata đã đối chiếu ngày
26/11/2026. Không dùng các đặc tả giữa kỳ để mô tả runtime hiện tại.

| Phạm vi | Bản đọc | Dữ liệu máy đọc |
| --- | --- | --- |
| 328 thao tác trên 271 đường dẫn | [Danh mục API](API_TABLES_FULL_VI.md) | [API inventory](api_inventory.json) |
| 275 schema request/response | [Hợp đồng API](../API_REFERENCE.md) | [OpenAPI](openapi_snapshot.json) |
| 78 bảng, 871 cột, 139 ràng buộc FK | [Từ điển dữ liệu](schema_dictionary.md) | [Schema](schema.json) |
| 70 use case | [Đặc tả đầy đủ](USE_CASE_SPECIFICATIONS_VI.md) | [Use case JSON](use_cases.json) |

Use case gồm 68 mục hiện hành và 2 mục tương thích backend. Có API không có
nghĩa giao diện đang cung cấp chức năng đó. Mỗi ca ghi điều kiện, luồng chính,
ngoại lệ, hậu điều kiện, quy tắc và đường dẫn triển khai.

[ERD](../uml/erd/README.md) mô tả dữ liệu; [use case](../uml/usecases/README.md)
mô tả mục tiêu người dùng; [sequence và state](../uml/design/README.md) mô tả
tương tác và vòng đời. Trường JSON/ARRAY không tự tạo quan hệ SQL.

Snapshot không chứng minh dữ liệu production đã được kiểm toàn bộ hoặc mọi
nhánh API đã qua kiểm thử E2E. Phạm vi kiểm tra nằm trong
[audit tài liệu](../cleanup/documentation_audit.json).
