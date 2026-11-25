# Kiến trúc Bốn Bề Mặt AI

Bộ sơ đồ component riêng, đối chiếu mã nguồn ngày 23-24/11/2026, bổ sung native
JSON theo3.32, telemetry3.36, task store3.37, clarification3.38 và duyệt Study3.40; không diễn giải thành custom dataset hoặc
nâng quyền. Mỗi PUML độc lập, không cần include hoặc tải tài nguyên mạng.
Các bản render được đồng bộ cùng PUML. SVG/PNG cùng tên là bản
render để xem; PUML là nguồn chỉnh sửa. Đây là kiến trúc logic hiện hành,
không thay thế mười full flow và không phải chứng nhận chất lượng AI.

| Bề mặt | PUML | Xem hình |
| --- | --- | --- |
| Chat mặc định | [01_default_chat_architecture.puml](01_default_chat_architecture.puml) | [SVG](default_chat_architecture.svg) / [PNG](default_chat_architecture.png) |
| Agent riêng | [02_personal_agent_architecture.puml](02_personal_agent_architecture.puml) | [SVG](personal_agent_architecture.svg) / [PNG](personal_agent_architecture.png) |
| Nhóm Agent | [03_agent_team_architecture.puml](03_agent_team_architecture.puml) | [SVG](agent_team_architecture.svg) / [PNG](agent_team_architecture.png) |
| Trợ lý Sổ tay | [04_notebook_assistant_architecture.puml](04_notebook_assistant_architecture.puml) | [SVG](notebook_assistant_architecture.svg) / [PNG](notebook_assistant_architecture.png) |

## Cách Đọc

- Source FE3.41: main/bubble chung admission/nonce/transport Send/Edit/Stop,
  session/room/callback fences và useChatRunControl snapshot/GET event cursor.
  Reconnect chỉ đọc, không replay model/tool. Backend giữ3.40; chưa nghiệm thu
  Main Chat Edit/fault hoặc toàn plan. Research hiện hành chỉ học liệu nội bộ;
  web API còn trong source là legacy ngoài phạm vi UI, không khôi phục web CTA.
  Source: `fe/src/lib/chatTurnControl.ts`, `fe/src/lib/hooks/useMessages.ts`.

- Plan3.40: duyệt Study quiescent trước tool với payload/model/sources cố định;
  decision có hash/nonce/TTL, worker cùng actor/budget. Reject chặn tool xuyên
  root, không né qua peer. Main/bubble dùng chung Stop ACK/ownership; Send/Edit/
  reconnect và generic recovery vẫn mở. Không thêm grant hoặc migration.
  Source: `server/app/services/agentic/actor_approval.py`,
  `fe/src/lib/chatTurnControl.ts`.

- Plan3.39 đóng wait chưa claim khi nhánh thay đổi, giữ reply hợp lệ; root/
  child/outbox cùng question/public projection, không sửa lượt mới. Stop/fail/
  expiry bỏ checkpoint riêng của wait, lỗi public hữu hạn. Không replay tool
  hoặc nhận full approval/crash recovery từ việc bổ sung terminal lifecycle.

- Plan3.38: actor-wait:v1 chỉ phục hồi clarification checkpoint đã yên của Agent
  hoặc lead khi mọi task hoàn tất. Cùng actor/root, usage/budget còn lại; reply
  kiểm owner/branch/revision/nonce/TTL/runtime/source, worker claim độc quyền.
  Không replay task/tool/side effects dở, không mở generic crash/approval recovery.
  Sổ tay vẫn request-bound: menu gọn/tệp theo trang, reply actions icon28px;
  history/list/proposals đọc shared advisory lock, ghi vẫn exclusive.
  Source: `server/app/services/agentic/actor_wait.py`,
  `fe/src/components/agents/ActorWaitReply.tsx`,
  `fe/src/components/chat/ChatTurnNotice.tsx`.

- Plan3.37,24/11: task/attempt SQL cho root nhóm mới, unique active claim,
  actor-bound lease theo deadline root và result/outbox ghi nguyên tử.
  Stop/reconcile ghi task gián đoạn, không tự resume actor hoặc replay tool.
  Legacy JSON/public Tasks UI giữ tương thích, không backfill.
  Source: `server/app/db/team_task_models.py`,
  `server/app/services/agentic/team_task_store.py`,
  `server/alembic/versions/add_agent_team_task_store.py`.

- Plan3.36: exporter hữu hạn từ API/Celery children lưu span/heartbeat vào
  PostgreSQL chung, admin explorer/Settings, cảnh báo error-rate/p95 và retention
  telemetry có audit. Best-effort trước commit, không bảo đảm lossless hoặc
  durable Agent recovery; không chạm retention tài liệu/memory/hội thoại.
  Source: `server/app/services/conversation/execution_exporter.py`,
  `server/app/services/conversation/execution_store.py`,
  `server/app/api/v1/execution_diagnostics.py`,
  `fe/src/components/settings/AIExecutionDiagnostics.tsx`.


- Plan3.35 bổ sung nhiều luồng theo trang Sổ tay và đề xuất sửa có preview,
  accept/reject, page hash/CAS, nguồn/owner/session recheck và idempotency.
  Luồng mặc định cũ giữ nguyên; anchor codepoint không phải block ID bền.
  Không tự chuyển bản nháp sang trang lưu hoặc tự cấp tool loop cho trợ lý.
  Source: `server/app/services/study/notebook_workspace.py`,
  `server/app/services/study/notebook_edit_contract.py`,
  `fe/src/components/notebook/NoteEditProposals.tsx`.

- Plan3.34 thêm `public-run:v1` ở history/saved/authorized inspection, tách
  ended request khỏi outcome/chờ user/budget handoff và staged/committed.
  Study approval bind action/scope/model/source/TTL; unknown side effects
  fail-closed. Offline quality gate không tự tạo nhãn hoặc chứng nhận ngang Chat.
  Source: `server/app/schemas/run_contract.py`,
  `server/app/services/agentic/approval_policy.py`,
  `server/evaluation/surface_regression.py`.
- Plan3.33 thêm `turn-execution:v1` ở runtime/tool boundary: trace/span riêng,
  lỗi/kết thúc hữu hạn, JSON logs an toàn và admin metrics theo process.
  Không thay publication contract; execution succeeded không chứng minh answer
  đúng/task hoàn tất. Phần collector/dashboard/in-app alert đã nối ở3.36;
  external delivery, lossless export và legacy coverage vẫn mở.
- Package đánh số là ranh giới trách nhiệm, không phải số bước thực thi.
- Mũi tên biểu diễn các giao tiếp/phụ thuộc chính, không phải mọi lời gọi hàm.
  Các phụ thuộc storage được gom theo tầng; vòng phản hồi, SSE và lifecycle
  được ghi trong legend để không kéo đường nối qua toàn bộ hình.
- Các core service được lặp trên mỗi hình để hình có thể đọc độc lập. Điều
  đó không có nghĩa sao chép service hoặc chia sẻ mutable history.
- `TurnRuntime`, chuẩn trả lời, truy hồi và các thành phần kiểm chứng có thể
  dùng chung; domain adapter vẫn giữ ACL, dữ liệu và publication contract riêng.
- Chat Research DAG không phải Agent Team. Agent riêng là trợ lý độc lập;
  subagent mô tả vai trò được caller giao việc, không phải mọi Agent.
- Nhóm là `shared-task-team:v2` trong phạm vi một request; queue có dependency,
  exclusive claim, loop riêng, kết quả tăng dần và peer mailbox. Journal có lưu
  audit, nhưng không có teammate chạy nền xuyên lượt hoặc tự recovery process.
- Sổ tay có history theo trang, selected-source retrieval, Vision upload và
  file export; không có tool loop/delegation/Web tự do. Study/media là workflow
  riêng khi người dùng chọn, không phải tool mặc định của trợ lý.

## Đối Chiếu Mã Nguồn

Các đường dẫn dưới đây tính từ gốc repository.

| Sơ đồ | Thành phần chính cần đối chiếu |
| --- | --- |
| Cả bốn | `server/app/services/conversation/turn_runtime.py`, `turn_observability.py`, `quality_contract.py`, `action_policy.py`, `evidence_review.py`; `server/app/services/study/document_file_repository.py`, `document_files.py`; `server/app/api/v1/study.py`, `admin.py`; `server/app/middleware/logging.py` |
| Chat | `fe/src/routes/Chat.tsx`; `server/app/api/v1/chat.py`; `server/app/services/conversation/chat_pipeline.py`, `context_service.py`; `server/app/services/agentic/workflow_engine.py`, `finalizer.py`; `server/app/services/tools/function_calling_service.py`; `server/app/services/conversation/web_research.py` |
| Agent riêng | `fe/src/routes/AgentDetail.tsx`; `fe/src/components/chat/ChatSidePanel.tsx`; `server/app/services/agentic/actor_execution.py`, `dispatch.py`, `tool_registry.py`, `memory_context.py`, `memory_repository.py`, `persistence.py`, `finalizer.py`; `server/app/services/agentic/adapters/actor_*.py` |
| Nhóm | `server/app/services/agentic/team_scheduler.py`, `team_budget.py`, `actor_execution.py`, `groups.py`, `group_context.py`, `group_whiteboard.py`, `dispatch.py`; `fe/src/lib/groupTasks.ts`; `fe/src/components/agents/GroupTasksPanel.tsx`, `AgentReplies.tsx` |
| Sổ tay | `fe/src/components/notebook/NoteCompanion.tsx`, `NotePageEditor.tsx`, `NoteStudyTasks.tsx`; `server/app/api/v1/notebook_assistant.py`; `server/app/services/study/notebook_assistant_service.py`, `notebook_context.py`, `notebook_evidence.py`, `notebook_vision.py`; `server/app/db/notebook_assistant_models.py` |

Chi tiết thứ tự/nhánh xử lý: [Flow 06](../06_chat_full_flow.puml).
Chi tiết Research DAG cố định: [Flow 07](../07_agent_full_flow.puml).
Các hình báo cáo trong `report_sources/` là bộ trình bày riêng, không được
ngầm coi đã cập nhật theo bộ component mới này.

## Kiểm Chứng

Cả bốn PUML đã được kiểm cú pháp và render SVG/PNG bằng PlantUML cục bộ.
Kiểm đồ họa và source mapping không gọi model, không sửa dữ liệu nghiệp vụ,
không nâng grant, model hoặc ngân sách 32.000 token. Các gate chất lượng model
thật và đối sánh nghiên cứu trong plan 3.34 vẫn giữ mở theo phạm vi chưa đạt.

Ví dụ render từ gốc repository, thay đường dẫn JAR bằng bản PlantUML cục bộ:

```powershell
java -Djava.awt.headless=true -jar plantuml.jar -charset UTF-8 -failfast2 -tsvg docs/uml/surfaces/*.puml
java -Djava.awt.headless=true -jar plantuml.jar -charset UTF-8 -failfast2 -tpng docs/uml/surfaces/*.puml
```
