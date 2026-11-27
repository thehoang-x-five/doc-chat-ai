# Sơ Đồ TheDocAI

Bộ sơ đồ hiện hành gồm kiến trúc, full flow, ERD, use case, deployment,
sequence, state và class. [Mở danh mục HTML](index.html) để xem từng nguồn và
ảnh; [audit](../cleanup/documentation_audit.json) ghi bao phủ và kết quả render.

## Kiến Trúc Và Thiết Kế

| Bộ | Nội dung |
| --- | --- |
| [Bốn bề mặt AI](surfaces/README.md) | Chat, Agent riêng, nhóm Agent và Trợ lý Sổ tay |
| [ERD](erd/README.md) | 78 bảng, 871 cột, 139 FK; toàn bộ và 14 miền |
| [Use case](usecases/README.md) | 70 ca, gồm 68 hiện hành và 2 tương thích, theo 19 nhóm |
| [Thiết kế](design/README.md) | Deployment, API/data, sequence, state và class |

## Full Flow Chi Tiết

| PUML | Phạm vi |
| --- | --- |
| [01](01_system_architecture_full.puml) | Thành phần hệ thống và các lớp dịch vụ |
| [02](02_identity_workspace_admin_full_flow.puml) | Tài khoản, phiên, xác thực, workspace và quyền |
| [03](03_ai_model_management_full_flow.puml) | Model, provider, key/quota và lựa chọn AI |
| [04](04_knowledge_ingestion_full_flow.puml) | Upload/URL, OCR/ASR, chuẩn hóa, chỉ mục, graph và vòng đời nguồn |
| [05](05_retrieval_rag_full_flow.puml) | Truy hồi đa kênh, fusion, rerank, fallback và evidence |
| [06](06_chat_full_flow.puml) | Chat, Agent riêng, nhóm và Sổ tay; Send/Edit/Stop, chờ, duyệt và publication |
| [07](07_agent_full_flow.puml) | Workflow nghiên cứu P0-P3, typed DAG, tool, Critic, finalizer và recovery |
| [08](08_memory_full_flow.puml) | Bộ nhớ cá nhân, duyệt, recall, đồ thị và invalidation |
| [09](09_study_tasks_full_flow.puml) | Tác vụ, luyện tập, media, tiến độ và export |
| [10](10_operations_analytics_full_flow.puml) | Quan sát, feedback, thông báo, health và utility |

Workflow P0-P3 không phải Agent Team. Agent riêng là tác nhân độc lập;
subagent mô tả vai trò được giao việc, không phải tên chung cho mọi Agent.
Một worker Docker không tương ứng một-một với thành viên nhóm.

## Đọc Và Render

PUML là nguồn, SVG để phóng to, PNG để xem/chèn. Với hình lớn, đọc theo miền
và mở SVG thay vì ép mọi chữ vào một trang A4.

Dùng Java/PlantUML cục bộ; thay `plantuml.jar` bằng đường dẫn đã cài. Ví dụ
PowerShell, từ root repo:

```powershell
java '-Djava.awt.headless=true' -jar plantuml.jar -charset UTF-8 -failfast2 -tsvg docs/uml/06_chat_full_flow.puml
```

Giữ source mapping và manifest khi thay nội dung. Render được không chứng minh
mọi nhánh đã qua E2E; kết quả chạy thật nằm ở
[nghiệm thu](../reports/acceptance/README.md).

Bộ hình nhúng báo cáo cuối kỳ giữ riêng theo manifest báo cáo. Các thiết kế
mục tiêu và sơ đồ snapshot trước đó đã được đưa vào [kho lưu](../cleanup/ARCHIVE.md).
