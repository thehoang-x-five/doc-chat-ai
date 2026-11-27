# Thiết Kế Và Tương Tác

Các hình bổ trợ full flow và kiến trúc bốn bề mặt. Mũi tên mô tả hợp đồng
logic; không có nghĩa mọi bước đều là một HTTP request hay một container.

| Loại | Phạm vi | Hình | Nguồn |
| --- | --- | --- | --- |
| Deployment | Frontend, API, sáu worker và các kho dữ liệu | [SVG](deployment.svg) | [PUML](deployment.puml) |
| Component | Phân lớp API và quyền | [SVG](api_architecture.svg) | [PUML](api_architecture.puml) |
| Component | Kiến trúc dữ liệu và truy hồi | [SVG](data_architecture.svg) | [PUML](data_architecture.puml) |
| Sequence | Chat mặc định, dispatch, review và publication | [SVG](sequence_default_chat.svg) | [PUML](sequence_default_chat.puml) |
| Sequence | Agent riêng và vòng model/tool | [SVG](sequence_personal_agent.svg) | [PUML](sequence_personal_agent.puml) |
| Sequence | Nhóm Agent, lead, task, claim và kết quả tăng dần | [SVG](sequence_agent_team.svg) | [PUML](sequence_agent_team.puml) |
| Sequence | Trợ lý Sổ tay theo trang/thread | [SVG](sequence_notebook_assistant.svg) | [PUML](sequence_notebook_assistant.puml) |
| Sequence | Nhánh Chat nghiên cứu P3 | [SVG](sequence_chat_research.svg) | [PUML](sequence_chat_research.puml) |
| Sequence | Upload, xử lý và xuất bản chỉ mục | [SVG](sequence_ingestion.svg) | [PUML](sequence_ingestion.puml) |
| State | Vòng đời tài liệu | [SVG](state_document.svg) | [PUML](state_document.puml) |
| State | Study run và artifact | [SVG](state_study.svg) | [PUML](state_study.puml) |
| State | Actor run, chờ, duyệt và recovery | [SVG](state_actor.svg) | [PUML](state_actor.puml) |
| State | Workflow nghiên cứu cố định | [SVG](state_research.svg) | [PUML](state_research.puml) |
| State | Team task và attempt | [SVG](state_team_task.svg) | [PUML](state_team_task.puml) |
| Class | Actor, scheduler và task repository | [SVG](class_actor_team.svg) | [PUML](class_actor_team.puml) |
| Class | Vai trò P0-P3 cố định | [SVG](class_research_agents.svg) | [PUML](class_research_agents.puml) |
| Activity | Quyết định học từ quan sát và mastery | [SVG](learning_decision.svg) | [PUML](learning_decision.puml) |

Chat nghiên cứu P0-P3 là DAG vai trò cố định, không phải nhóm Agent do người
dùng cấu hình. Teammate có loop riêng nhưng dùng ngân sách gốc được chia;
không chạy nền vô hạn, không mặc định giới hạn hai thành viên. Task hoàn tất
khác toàn bộ yêu cầu hoàn tất. Lead vẫn chịu trách nhiệm tổng hợp và báo thiếu.

Proposal Sổ tay còn có hợp đồng backend tương thích, nhưng không phải luồng
UI hiện hành. Sơ đồ hiện hành giữ Chèn/Sao chép/Xuất do người dùng chủ động.

Để theo từng nhánh điều kiện, đọc [mười full flow](../README.md). Sơ đồ
state/class là mô hình logic chọn lọc, không thay thế toàn bộ ERD hay mã nguồn.
