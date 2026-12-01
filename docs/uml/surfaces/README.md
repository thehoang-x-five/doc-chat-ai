# Kiến Trúc Bốn Bề Mặt AI

Bốn sơ đồ component mô tả Chat mặc định, Agent riêng, nhóm Agent và Trợ lý Sổ
tay. Mỗi sơ đồ thể hiện UI/API, điều phối, ngữ cảnh và quyền, năng lực, lưu dữ
liệu, công bố kết quả và vòng đời thực thi.

## Bộ Sơ Đồ

| Bề mặt | Nguồn PUML | Bản xem |
| --- | --- | --- |
| Chat mặc định | [01_default_chat_architecture.puml](01_default_chat_architecture.puml) | [SVG](default_chat_architecture.svg) / [PNG](default_chat_architecture.png) |
| Agent riêng | [02_personal_agent_architecture.puml](02_personal_agent_architecture.puml) | [SVG](personal_agent_architecture.svg) / [PNG](personal_agent_architecture.png) |
| Nhóm Agent | [03_agent_team_architecture.puml](03_agent_team_architecture.puml) | [SVG](agent_team_architecture.svg) / [PNG](agent_team_architecture.png) |
| Trợ lý Sổ tay | [04_notebook_assistant_architecture.puml](04_notebook_assistant_architecture.puml) | [SVG](notebook_assistant_architecture.svg) / [PNG](notebook_assistant_architecture.png) |

Các PUML độc lập, không yêu cầu tải include qua mạng. Mũi tên biểu diễn phụ
thuộc chính, không phải mọi lời gọi hàm. Thành phần dùng chung được vẽ lặp để
mỗi hình có thể đọc riêng, không có nghĩa các bề mặt dùng chung mutable history.

## Trách Nhiệm

### Chat

Chat nhận câu hỏi, xác thực phạm vi, chuẩn bị lịch sử và nguồn, chọn nhánh xử
lý phù hợp, kiểm bằng chứng rồi stream/lưu câu trả lời. Luồng Send/Edit/Stop
có điều khiển ownership và callback; reconnect đọc trạng thái/event đã có,
không tự chạy lại model.

### Agent Riêng

Agent dùng cấu hình và kỹ năng của mình, với nguồn và tool được cấp. Vòng lặp
tác nhân quyết định hành động, nhận kết quả công cụ và trả lời trong ngân sách
hữu hạn. Cấu hình tác nhân không tự mở rộng quyền của người đang gọi.

### Nhóm Agent

Lead tiếp nhận yêu cầu và có thể tạo task với người thực hiện, đầu ra mong
muốn và phụ thuộc. Scheduler cấp việc cho thành viên phù hợp; mỗi thành viên
có loop và ngữ cảnh riêng. Các task độc lập có thể chạy đồng thời trong hạn
mức chung. Thành viên trả kết quả task và trao đổi bằng thông điệp có người nhận.

Task/attempt được lưu cùng claim, lease và public outbox. Task hoàn tất khác
với toàn bộ yêu cầu đã được trả lời. Nhóm không phải workflow P0-P3 cố định,
không phải mỗi Agent có một container, và không phải teammate chạy nền vô hạn.

### Trợ Lý Sổ Tay

Trợ lý làm việc theo trang, luồng hội thoại, đoạn chọn và nguồn được cấp.
Câu trả lời không tự sửa nội dung ghi chú; người dùng chủ động Chèn, Sao chép
hoặc Xuất tệp. Trợ lý không có vòng tool/delegation tự do như Agent riêng.
Tham chiếu trang/đoạn và revision giúp phát hiện ngữ cảnh đã thay đổi.

## Điều Khiển Và An Toàn

- `TurnRuntime` dùng chung giới hạn model/tool, deadline và chuẩn kiểm đầu ra.
- Trạng thái và quyền của từng miền vẫn do adapter/service tương ứng quản lý.
- Clarification, approval và recovery chỉ tiếp tục các checkpoint hợp lệ;
  chúng không phát lại thao tác ghi có kết quả chưa xác định.
- Stop phải đồng bộ với server, ngăn kết quả muộn ghi sang lượt khác.
- Trace/event dùng cho quan sát không chứa chuỗi suy nghĩ nội bộ.
- Thành công kỹ thuật không tự chứng minh độ đúng của nội dung hoặc hiệu quả học.

## Bản Đồ Mã Nguồn

Các đường dẫn sau tính từ root repo:

| Phạm vi | Thành phần chính |
| --- | --- |
| Dùng chung | `server/app/services/conversation/turn_runtime.py`, `quality_contract.py`, `evidence_review.py`; `fe/src/lib/chatTurnControl.ts` |
| Chat | `fe/src/routes/Chat.tsx`; `server/app/api/v1/chat.py`; `server/app/services/conversation/chat_pipeline.py` |
| Agent riêng | `server/app/services/agentic/actor_execution.py`, `dispatch.py`, `tool_registry.py`, `memory_context.py`, `persistence.py` |
| Nhóm | `server/app/services/agentic/team_scheduler.py`, `team_budget.py`, `team_task_store.py`; `fe/src/components/agents/GroupTasksPanel.tsx` |
| Sổ tay | `fe/src/components/notebook/NoteCompanion.tsx`; `server/app/api/v1/notebook_assistant.py`; `server/app/services/study/notebook_assistant_service.py` |
| Quan sát | `server/app/services/conversation/execution_store.py`, `execution_exporter.py` |

## Đọc Tiếp

- [Flow Chat và các nhánh tương tác](../06_chat_full_flow.puml).
- [Workflow nghiên cứu cố định](../07_agent_full_flow.puml).
- [Hướng dẫn kiến trúc chuyên sâu](../../final/THEDOCAI_HUONG_DAN_HOC_TOAN_BO_DU_AN.html).
- [Phạm vi kiểm chứng](../../reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).

Để render, dùng Java/PlantUML cục bộ với `-charset UTF-8 -tsvg` hoặc `-tpng`.
Sau khi chỉnh PUML, cập nhật bản render và kiểm khả năng đọc; render không phải
một lượt nghiệm thu AI.
