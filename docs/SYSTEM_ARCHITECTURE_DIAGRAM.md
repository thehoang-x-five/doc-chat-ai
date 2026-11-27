# Kiến Trúc Hệ Thống TheDocAI

## Tổng Thể

- [Thành phần hệ thống](uml/system_architecture.svg), [PUML](uml/01_system_architecture_full.puml).
- [Deployment Docker](uml/design/deployment.svg), [PUML](uml/design/deployment.puml).
- [Kiến trúc API](uml/design/api_architecture.svg).
- [Kiến trúc dữ liệu](uml/design/data_architecture.svg).

Compose hiện gồm Nginx/frontend, FastAPI, sáu worker Celery, PostgreSQL/pgvector,
hai Redis, Neo4j và MinIO. Frontend không chạy Vite dev server trong container
phục vụ. Cấu hình local/dev không mặc nhiên là deployment production/HA.

## Bốn Bề Mặt

[Chat, Agent riêng, nhóm Agent và Trợ lý Sổ tay](uml/surfaces/README.md) có
sơ đồ riêng, thể hiện UI/API, context/quyền, runtime, lưu dữ liệu và publication.

Nhóm Agent có shared tasks và loop độc lập của từng thành viên. Workflow P0-P3
là một nhánh nghiên cứu cố định trong Chat, không thay cho nhóm người dùng tạo.

## Sequence, State Và Class

- [Sequence mặc định](uml/design/sequence_default_chat.svg).
- [Sequence Agent riêng](uml/design/sequence_personal_agent.svg).
- [Sequence nhóm Agent](uml/design/sequence_agent_team.svg).
- [Sequence Sổ tay](uml/design/sequence_notebook_assistant.svg).
- [Sequence nạp học liệu](uml/design/sequence_ingestion.svg).
- [State task nhóm](uml/design/state_team_task.svg).
- [State actor](uml/design/state_actor.svg).
- [State tài liệu](uml/design/state_document.svg).
- [State Study](uml/design/state_study.svg).
- [Class actor/team](uml/design/class_actor_team.svg).
- [Class workflow nghiên cứu](uml/design/class_research_agents.svg).

Sơ đồ sequence lược một số lời gọi bên trong để đọc được. Tra nhánh lỗi,
cancellation, approval/recovery, commit và điều kiện trong [full flow](uml/README.md).
