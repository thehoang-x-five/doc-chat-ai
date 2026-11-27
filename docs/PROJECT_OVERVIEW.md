# Tổng Quan TheDocAI

TheDocAI là workspace học tập với AI đa tác tử, hỗ trợ phân tích học liệu đa
phương thức và ra quyết định học tập cá nhân.

## Bốn Bề Mặt Tương Tác

| Bề mặt | Vai trò |
| --- | --- |
| Chat | Thảo luận, truy hồi nguồn, dẫn chứng và tác vụ phù hợp yêu cầu |
| Agent riêng | Trợ lý độc lập với cấu hình, skills, model, context và tool được cấp |
| Nhóm Agent | Lead phân task, teammate chạy loop riêng, trao đổi và trả kết quả |
| Trợ lý Sổ tay | Thảo luận theo trang/đoạn chọn, nguồn và hội thoại riêng |

Dịch vụ runtime, model, truy hồi và kiểm bằng chứng có thể dùng chung, nhưng
quyền và lịch sử riêng không được gộp. Workflow nghiên cứu P0-P3 trong Chat
không phải nhóm Agent của người dùng; Agent riêng không mặc nhiên là subagent.

## Luồng Tổng Thể

1. Nạp học liệu, kiểm quyền/type, lưu bản gốc và version.
2. Worker chuẩn hóa/OCR/ASR, chunk, index và làm giàu theo chính sách.
3. Người dùng chọn nguồn và gửi yêu cầu từ bề mặt phù hợp.
4. API chuẩn bị context, capability, scope và ngân sách.
5. Runtime gọi model/tool hoặc điều phối task có ràng buộc.
6. Kiểm đầu ra/bằng chứng, lưu kết quả và công bố theo transaction.
7. Người dùng xem citation, task/result, artifact, ghi chú và tiến độ.

## Dữ Liệu Và Hạ Tầng

PostgreSQL/pgvector giữ dữ liệu nghiệp vụ và vector; Neo4j giữ đồ thị; MinIO
và storage giữ asset. Redis cache tách khỏi Redis broker. Sáu worker Celery
xử lý các nhóm công việc nền.

Frontend là React/TypeScript build bằng Vite và phục vụ qua Nginx trong Docker.
Backend là FastAPI. Agent là đối tượng logic, không phải mỗi người một container.

## Tài Liệu

- [Kiến trúc](SYSTEM_ARCHITECTURE_DIAGRAM.md).
- [Sơ đồ đầy đủ](uml/README.md).
- [API](API_REFERENCE.md), [ERD](ERD_DIAGRAM.md).
- [Hướng dẫn học chuyên sâu](final/README.md).
- [Demo](demo/README.md), [kết quả kiểm chứng](reports/acceptance/README.md).

Các điểm confidence/ưu tiên là tín hiệu theo thuật toán, không tự chứng minh
hiệu quả học tập. Dữ liệu chưa biết và bằng chứng thiếu phải được thể hiện rõ.
