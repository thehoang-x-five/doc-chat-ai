# ERD Hiện Hành

78 bảng, 871 cột và 139 ràng buộc khóa ngoại. Khóa ngoại nhiều cột được tính
là một ràng buộc, không tách thành nhiều quan hệ độc lập.

- [Toàn bộ cột và quan hệ](full_schema.svg) · [PUML](full_schema.puml).
- [Tổng quan với cột khóa](overview.svg) · [PUML](overview.puml).
- [Từ điển dữ liệu](../../specifications/schema_dictionary.md).
- [Bao phủ theo miền](coverage.json).

## Theo Miền

| Miền | Nội dung | Hình | Nguồn |
| --- | --- | --- | --- |
| 01 | Danh tính, workspace, thông báo, tùy chọn | [SVG](domain_01.svg) | [PUML](domain_01.puml) |
| 02 | Học liệu, phiên bản, chunk và graph mapping | [SVG](domain_02.svg) | [PUML](domain_02.puml) |
| 03 | Asset đa phương thức, embedding và publication | [SVG](domain_03.svg) | [PUML](domain_03.puml) |
| 04 | Hội thoại, tin nhắn, trích dẫn, tóm tắt | [SVG](domain_04.svg) | [PUML](domain_04.puml) |
| 05 | Run, step, tool, evidence, approval, outbox và team task | [SVG](domain_05.svg) | [PUML](domain_05.puml) |
| 06 | Khái niệm, mastery, quan sát và quyết định học | [SVG](domain_06.svg) | [PUML](domain_06.puml) |
| 07 | Study, artifact, job, usage và function call | [SVG](domain_07.svg) | [PUML](domain_07.puml) |
| 08 | Thực thể bộ nhớ, fact, preference và graph | [SVG](domain_08.svg) | [PUML](domain_08.puml) |
| 09 | Process, session và hội thoại bộ nhớ | [SVG](domain_09.svg) | [PUML](domain_09.puml) |
| 10 | Extraction, feedback, pattern và routing | [SVG](domain_10.svg) | [PUML](domain_10.puml) |
| 11 | Định nghĩa Agent, revision, membership, nhóm và skill | [SVG](domain_11.svg) | [PUML](domain_11.puml) |
| 12 | Bộ nhớ Agent, audit và embedding | [SVG](domain_12.svg) | [PUML](domain_12.puml) |
| 13 | Thread/turn Sổ tay, page state và proposal tương thích | [SVG](domain_13.svg) | [PUML](domain_13.puml) |
| 14 | Execution instance, span, alert và maintenance | [SVG](domain_14.svg) | [PUML](domain_14.puml) |

Bảng thuộc miền có đủ cột; bảng màu xám là đầu mối tham chiếu từ miền khác,
chỉ hiện cột khóa. Số FK từng miền có thể trùng vì quan hệ liên miền được vẽ
ở cả hai phía; không cộng các số đó thành tổng FK toàn hệ thống.

PK là khóa chính, FK là khóa ngoại, UQ là unique trên cột, dấu hỏi là nullable.
Unique nhiều cột được ghi riêng trong từ điển/schema JSON. Các bảng tương
thích vẫn thuộc schema dù UI cũ đã bỏ. Mở SVG để zoom hình lớn; PNG chỉ để
xem nhanh. Sơ đồ phản ánh metadata ORM, không phải kiểm kê dữ liệu người dùng.
