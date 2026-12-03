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

## Bảo Toàn Ngữ Cảnh Truy Hồi

Khi không chạy cross-encoder và không yêu cầu riêng ảnh hoặc bảng, bộ hợp nhất
giữ một đoạn văn được cả kênh từ khóa và vector xếp trong ba vị trí đầu nếu
top-k chỉ còn các nguồn native. Đoạn văn thay một nguồn thuộc loại đã xuất hiện
nhiều lần; không loại ảnh hoặc bảng duy nhất. Cơ chế này không mở rộng phạm vi
tài liệu, không tăng top-k và không thay đổi kiểm chứng nội dung.

## Cấu Trúc Phản Hồi Agent

Agent riêng và thành viên nhóm đều nhận giới hạn đầu ra của lần gọi hiện tại,
không lấy ngân sách còn lại của cả lượt làm độ dài cho một câu trả lời.
Với Gemini dạng văn bản, CloudCode gửi schema action được phép qua
`responseJsonSchema` thay vì chỉ yêu cầu JSON bằng lời. Schema sinh chỉ là
hướng dẫn cho model; parser phía server, quyền tool, kiểm chứng bằng chứng
và giới hạn ngân sách vẫn quyết định action có được thực thi hay không.

Chat trả văn bản và model tạo ảnh không tự chuyển sang chế độ schema này.
Caller nội bộ có thể cấp schema đầu ra rõ ràng cho tác vụ trích xuất bằng
Gemini văn bản; provider không âm thầm bỏ schema nếu model không hỗ trợ.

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
