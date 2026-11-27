# Thiết Kế Dữ Liệu TheDocAI

Bộ ERD hiện hành đối chiếu SQLAlchemy metadata: **78 bảng, 871 cột và 139
ràng buộc khóa ngoại**, bao gồm khóa ghép. Không có sai khác tên bảng, cột,
PK, nullable, FK hoặc kiểu dữ liệu với snapshot được dùng để sinh hình.

## Xem ERD

- [Tổng quan toàn bộ bảng/FK](uml/erd/overview.svg).
- [Toàn bộ thuộc tính, SVG để phóng to](uml/erd/full_schema.svg).
- [Nguồn PUML đầy đủ](uml/erd/full_schema.puml).
- [14 miền dữ liệu](uml/erd/README.md).
- [Từ điển mọi cột và constraint](specifications/schema_dictionary.md).
- [Schema JSON](specifications/schema.json), [ma trận bao phủ](uml/erd/coverage.json).

## Cách Đọc

PK là khóa chính; FK là khóa ngoại; UQ là cột unique; dấu ? cho phép NULL.
Một FK ghép được biểu diễn bằng một quan hệ với đủ các cột, không bị đếm thành
nhiều quan hệ độc lập. Các unique constraint nhiều cột nằm trong từ điển/JSON.

Bản theo miền giữ đầy đủ cột của các bảng trong miền. Bảng liên miền có nền
xám và chỉ hiện khóa để tránh hình quá lớn; dùng full schema cho mọi thuộc tính.

ID được lưu trong JSON/ARRAY không tự trở thành SQL FK. Luồng dữ liệu giữa
Redis, Neo4j, MinIO và PostgreSQL thuộc kiến trúc lưu trữ, không được vẽ giả
thành constraint SQL.

## Phạm Vi

ERD mô tả metadata ORM hiện hành, không thay kiểm migration trên từng môi
trường triển khai hoặc kiểm dữ liệu nghiệp vụ. Schema JSON và hình trong báo
cáo cuối kỳ là snapshot riêng; không lấy số bảng của một bộ hình cũ làm hiện trạng.

Xem [kiến trúc dữ liệu](uml/design/data_architecture.svg) và
[báo cáo cuối kỳ](reports/final/README.md).
