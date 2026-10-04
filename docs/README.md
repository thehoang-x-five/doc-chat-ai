# TheDocAI Documentation

Thư mục này chỉ giữ tài liệu hiện hành hoặc tài liệu nghiên cứu còn được sử dụng.
Source code và migration vẫn là nguồn quyết định khi tài liệu có sai khác.

**Current-state audit gần nhất:** 28/09/2026. Các tài liệu vận hành, 10 PlantUML,
10 cặp Archify JSON/HTML và inventory đã được đối chiếu với source/migration tại mốc này.
Báo cáo tuần và báo cáo smoke test là snapshot có ngày, không thay thế trạng thái hiện hành.

## Tài liệu vận hành

| Tài liệu | Phạm vi |
|---|---|
| [Cài đặt](./INSTALLATION.md) | Docker, môi trường phát triển và cấu hình |
| [API](./API_REFERENCE.md) | Contract API chính; schema đầy đủ ở Swagger/OpenAPI |
| [Inventory](./CODEBASE_INVENTORY.md) | Danh mục backend/frontend được sinh từ source |
| [Kiến trúc hệ thống](./SYSTEM_ARCHITECTURE_DIAGRAM.md) | Thành phần runtime và ranh giới hệ thống |
| [ERD](./ERD_DIAGRAM.md) | Mô hình PostgreSQL hiện hành |
| [Tiền xử lý tài liệu](./DOCUMENT_PREPROCESSING_PIPELINE.md) | Extract, clean, normalize, structure, text/native image-table index và quality gate |
| [Ma trận Chat](./chat_modes_matrix.md) | RAG-only, Hybrid, LLM-only, image, Edit và Agentic |
| [Audit Agentic](./AGENTIC_RUNTIME_AUDIT.md) | P0-P3, kiểm thử, recovery và các gate còn mở |
| [Kiến trúc bốn Agent](./FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md) | Trách nhiệm Agent, tool boundary và transaction |
| [Memory/Memori](./MEMORI-FRONTEND-GUIDE.md) | Bộ nhớ dài hạn, sổ tay và knowledge graph |
| [Kế hoạch test Chat](./MANUAL_CHAT_TEST_PLAN.md) | Tin nhắn, hướng dẫn và kỳ vọng regression |
| [Protocol nghiên cứu](./RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md) | Bài toán, baseline, dataset, metric và thực nghiệm |
| [Quy trình benchmark công khai](../server/evaluation/README.md) | Chuẩn bị MultiModalQA/RAGTruth, manifest và lệnh chạy pilot |

## Sơ đồ chuẩn

- [PlantUML source](./uml/README.md): 10 flow chi tiết, mỗi file sở hữu một miền.
- [Archify HTML](./puml/index.html): bản tương tác tương ứng 1:1 với 10 flow.
- [PNG exports](./diagram/README.md): ảnh sinh từ flow Agent và Memory hiện hành; không phải source chỉnh sửa độc lập.

| # | Flow đầy đủ |
|---|---|
| 01 | [Kiến trúc hệ thống](./uml/01_system_architecture_full.puml) |
| 02 | [Identity, workspace và admin](./uml/02_identity_workspace_admin_full_flow.puml) |
| 03 | [Quản lý model, API key và CloudCode](./uml/03_ai_model_management_full_flow.puml) |
| 04 | [Knowledge Base và ingestion](./uml/04_knowledge_ingestion_full_flow.puml) |
| 05 | [Search, retrieval và RAG](./uml/05_retrieval_rag_full_flow.puml) |
| 06 | [Chat toàn bộ chế độ](./uml/06_chat_full_flow.puml) |
| 07 | [Bốn Agent và ánh xạ source](./uml/07_agent_full_flow.puml) |
| 08 | [Memory, notebook và graph](./uml/08_memory_full_flow.puml) |
| 09 | [Tác vụ học tập và Học ngay](./uml/09_study_tasks_full_flow.puml) |
| 10 | [Analytics, feedback, notification và operations](./uml/10_operations_analytics_full_flow.puml) |

## Báo cáo

`reports/` chứa báo cáo tiến độ, artifact nghiên cứu và snapshot được phân loại tại
[reports/README.md](./reports/README.md):

- [Tuần 4](./reports/WEEK_04_RESEARCH_PROGRESS_REPORT.md)
- [Tuần 5](./reports/WEEK_05_RESEARCH_PROGRESS_REPORT.md)
- [Tuần 6](./reports/WEEK_06_RESEARCH_PROGRESS_REPORT.md)
- [Tuần 7](./reports/WEEK_07_RESEARCH_PROGRESS_REPORT.md)
- [Smoke test prompt phức tạp 27/09](./reports/COMPLEX_PROMPT_RUNTIME_AUDIT_2026_09_27.md)
- [Template báo cáo lịch sử 13/09](./reports/archive/PROJECT_REPORT_TEMPLATE_2026-09-13.docx)
- [Ma trận paper](./reports/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx)

## Research

`research/` chứa ghi chú lý thuyết và tài liệu tham khảo. Các file này không được
dùng để khẳng định trạng thái runtime nếu chưa đối chiếu source.

## Khoảng trống runtime đã xác nhận

- Google OAuth state đã chuyển sang Redis TTL và được consume đúng một lần; callback qua replica khác hoặc restart API không còn phụ thuộc RAM process.
- Standalone Search và nhóm AI usage/cost Analytics kiểm tra `WorkspaceUser` trước cache/query; chi tiết chunk cũng được ràng buộc workspace.
- Monitoring dashboard yêu cầu admin; feedback kiểm tra user/message/conversation/workspace và summary yêu cầu admin; voice yêu cầu JWT. Feedback collector vẫn dùng storage trong RAM nên chưa phải nguồn telemetry bền vững.
- Upload kiểm tra chữ ký nội dung, archive bomb/macro/executable và hỗ trợ ClamAV. Production bắt buộc `MALWARE_SCAN_MODE=required`; môi trường dev mặc định tắt scanner.
- Runner đã hỗ trợ B0-B3/P0-P3 nhưng chưa có kết quả test split, expert evaluation hoặc live-provider soak đủ để kết luận P3 tốt hơn baseline.
- `POST /images/generate` trả ảnh base64 và metadata trong response, chưa lưu vào thư viện ảnh độc lập.

Các mục này là mô tả source hiện tại, không phải tính năng đã đạt chuẩn product. Chi tiết nằm trong flow 02, 05 và 10.

## Quy tắc cập nhật

1. Một miền runtime chỉ có một file PlantUML chi tiết và một cặp JSON/HTML Archify.
2. Không giữ sơ đồ overview riêng nếu flow đầy đủ đã bao quát nội dung đó.
3. Mọi tên endpoint, class, worker, queue và transaction phải được đối chiếu source.
4. Ghi rõ gap đang tồn tại; không biến target nghiên cứu thành tính năng đã hoàn thành.
5. Khi đổi source quan trọng, cập nhật flow sở hữu miền đó và chạy lại kiểm tra sơ đồ.
6. Sinh lại inventory bằng `python scripts/generate_codebase_inventory.py`.
7. Render Archify bằng `node docs/puml/build.mjs`; render PlantUML trước khi commit.
