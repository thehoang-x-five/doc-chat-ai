# TheDocAI Documentation

Thư mục này chứa tài liệu kỹ thuật của TheDocAI, trợ lý AI quản lý tri thức và học tập cá nhân. Tài liệu được chia thành bốn nhóm để tránh nhầm kiến trúc đang chạy với kế hoạch nghiên cứu.

## Nguồn chuẩn hiện tại

| Tài liệu | Vai trò |
|---|---|
| [Cài đặt](./INSTALLATION.md) | Khởi chạy hệ thống bằng Docker hoặc môi trường phát triển |
| [API](./API_REFERENCE.md) | Contract API chính và cách dùng OpenAPI |
| [Inventory](./CODEBASE_INVENTORY.md) | Danh mục source code hiện có |
| [ERD](./ERD_DIAGRAM.md) | Mô hình dữ liệu PostgreSQL hiện tại |
| [Kiến trúc hệ thống](./SYSTEM_ARCHITECTURE_DIAGRAM.md) | Thành phần và luồng runtime hiện tại |
| [Ma trận chế độ chat](./chat_modes_matrix.md) | Chính sách RAG-only, Hybrid và LLM-only |
| [Audit P0/P1](./AGENTIC_P1_IMPLEMENTATION_AUDIT.md) | Trạng thái runtime pilot, kiểm thử và các Research Gate còn mở |
| [Kiểm thử chat thủ công](./MANUAL_CHAT_TEST_PLAN.md) | Baseline kiểm thử chat, citation và media |
| [Hướng dẫn Memory/Memori](./MEMORI-FRONTEND-GUIDE.md) | Bộ nhớ dài hạn, sổ tay học tập và đồ thị tri thức |

## Kiến trúc theo miền

| Tài liệu | Phạm vi |
|---|---|
| [Upload pipeline](./architecture/upload_flow_v2.md) | File, URL, OCR/ASR, indexing và enrichment |
| [Chat tổng quan](./uml/chat_workflow.puml) | SSE chat pipeline ở mức tổng quan |
| [Chat chi tiết](./uml/chat_workflow_v3_detailed.puml) | Các nhánh mode, ảnh, tool, RAG, quality và finalization |
| [RAG orchestration](./uml/rag_orchestration.puml) | Query analysis, pattern routing, retrieval và generation |
| [Search](./uml/search_workflow.puml) | Hybrid search, ACL, rerank và citation |
| [Memory](./uml/memori_workflow.puml) | Memory, Memori, rolling summary và knowledge graph |
| [Upload UML](./uml/upload_workflow_new.puml) | Luồng xử lý học liệu nền |
| [System UML](./uml/system_architecture.puml) | Sơ đồ thành phần runtime |
| [Xưởng học tập tổng quan](./uml/transformations_workflow.puml) | Durable run, Celery Study, hybrid retrieval, quality gate và vòng đời đầu ra |
| [Xưởng học tập chi tiết](./uml/transformations_workflow_v1_detailed.puml) | Toàn bộ flow FE/API/Job/worker/retrieval/AI/quality/evidence/media của Transformations |
| [Học ngay và Artifact Viewer](./uml/transformations_artifact_viewer_workflow.puml) | Renderer, tương tác học, tiến độ, phát media và xuất file |

## Kiến trúc mục tiêu

[Kế hoạch nâng cấp Multi-Agent](./MULTI_AGENT_THESIS_UPGRADE_PLAN.md) mô tả toàn bộ roadmap của đề tài. Vertical slice P0/P1 đã có runtime pilot; LearningDecisionAgent, worker phân tán và kết luận thực nghiệm vẫn là target, chưa được xem là hoàn thành.

Sơ đồ target: [Multi-Agent architecture](./uml/multi_agent_target.puml).

## Research và archive

- [Protocol nghiên cứu và thực nghiệm](./RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md): bài toán, claim, dataset, baseline, metrics và quy tắc đối sánh.
- [Báo cáo tiến độ tuần 4](./WEEK_04_RESEARCH_PROGRESS_REPORT.md): làm rõ bài toán, khoảng trống và kiến trúc đề xuất.
- [Báo cáo tiến độ tuần 5](./WEEK_05_RESEARCH_PROGRESS_REPORT.md): chuyển claim sang pilot benchmark và kế hoạch chạy B0-P1.
- `research/`: tài liệu nền phục vụ nghiên cứu, không phải mô tả implementation.
- `archive/`: snapshot lịch sử để truy vết quyết định cũ, không được dùng làm source of truth.

## Quy tắc cập nhật

1. Đối chiếu source code trước khi sửa tài liệu.
2. Ghi rõ `Current` hoặc `Target` trên sơ đồ kiến trúc.
3. Không đưa endpoint, model hoặc module đã xóa vào tài liệu hiện hành.
4. Khi thêm hoặc xóa source file, cập nhật `CODEBASE_INVENTORY.md` trong cùng thay đổi.
5. API chi tiết được đọc tại Swagger `/docs` hoặc OpenAPI `/openapi.json`; không sao chép toàn bộ schema vào Markdown.

## Render PlantUML

Có thể dùng VS Code PlantUML extension, PlantUML CLI hoặc PlantUML server. Các liên kết UML trong tài liệu này đều trỏ vào `docs/uml/`.
