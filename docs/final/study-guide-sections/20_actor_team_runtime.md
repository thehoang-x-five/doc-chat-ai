<a id="chuong-20"></a>
## 20. Agent Riêng Và Agent Team Từng Nhịp Thực Thi

### 20.1. Đọc Chương Này Như Một Bản Theo Dấu Mã Nguồn

Chương này giải thích đường chạy thực tế trong working tree được đọc ngày 26/11/2026, gồm cả thay đổi chưa commit. Hai sơ đồ đầu vào là `docs/uml/surfaces/02_personal_agent_architecture.puml` và `docs/uml/surfaces/03_agent_team_architecture.puml`. Đây là kiểm tra tĩnh: không gọi AI, không kết nối cơ sở dữ liệu, không chạy ứng dụng hay bộ kiểm thử. Ví dụ và mốc thời gian dưới đây minh họa hợp đồng trong source, không phải nhật ký chạy thật.

Bốn khái niệm cần tách: **root** là lượt thực thi chung; **actor** là một phiên làm việc của Agent cụ thể; **task** là công việc được giao; **attempt** là lần một actor nhận thực hiện task. Một root nhóm có thể chứa nhiều task và nhiều actor run. Task phục hồi có thể có attempt mới nhưng không biến thành yêu cầu mới của người dùng.

Đường chính là: yêu cầu vào Chat, server chốt snapshot, leader chọn action, scheduler xếp task, thành viên chạy loop riêng, kết quả được kiểm tra và commit, leader nhận receipt rồi tổng hợp, finalizer công bố câu trả lời root. Phần lưu trữ hỗ trợ kiểm soát và phục hồi hữu hạn, không có nghĩa mọi actor tự chạy nền vô thời hạn.

Đối chiếu: `server/app/services/agentic/actor_execution.py:58`, `:156`, `:887`; `server/app/db/team_task_models.py:12`, `:44`.

### 20.2. Agent Riêng, Subagent, Team Và Planner Không Đồng Nghĩa

Agent riêng là trợ lý có định danh, cấu hình, model, tool grants và loop của mình. Người dùng gửi thẳng cho Agent; không cần một Planner đứng trước quyết định từng thao tác. Trong source, cả Agent riêng và thành viên nhóm dùng lớp `AgentActor`, còn `IndependentAgentExecution` quản lý root chung.

“Subagent” mô tả quan hệ giao việc: actor được caller gọi để giải quyết một phần việc. Nó không phải tên mặc định của mọi Agent riêng. Team hiện tại có thêm task board, dependency và mailbox giữa các thành viên; vì vậy không chỉ là cây gọi con rồi trả kết quả lên cha. Worker được quyền tự chọn tool trong phạm vi của mình, không được tạo đội con hay tiếp tục chia việc.

Đường workflow có sẵn lại khác: `CoordinatorAgent.create_plan()` dựng các bước như `collect_evidence`, rồi engine điều khiển retrieval, draft, verification và replan hữu hạn. Nó vẫn có model và kiểm chứng; “fixed Planner” ở đây nói về cấu trúc điều phối, không có nghĩa toàn bộ nội dung cố định. Khi có snapshot Agent hoặc nhóm, pipeline chọn `IndependentAgentExecution`, không dùng engine đó cho orchestration.

Một chi tiết dễ hiểu sai: parser vẫn nhận `call_agent` và `assign_tasks` để tương thích. Schema quảng bá cho team lead hiện tại dùng `create_tasks`; worker không được quảng bá delegation. Agent riêng không có nhóm chỉ có chính nó trong `members` và `max_peer_calls=0`; thấy tên `call_agent` trong schema không chứng minh có thể tự spawn Agent khác.

Đối chiếu: `server/app/services/agents/coordinator_agent.py:33`; `server/app/services/conversation/chat_pipeline.py:1682`; `server/app/services/agentic/actor_execution.py:133`, `:356`, `:843`, `:913`; `docs/uml/surfaces/03_agent_team_architecture.puml:103`, `:136`.

### 20.3. Yêu Cầu Vào Server Và Đúng Người Nhận

Giả sử người dùng yêu cầu: “Đọc hai tài liệu đã chọn, tách yêu cầu và rủi ro, kiểm tra phần yêu cầu rồi kết luận.” Room đã có nhóm với leader và hai thành viên. Body minh họa cho `POST /api/v1/chat/stream` là:

```json
{
  "question": "Tách yêu cầu và rủi ro từ hai tài liệu, kiểm tra yêu cầu rồi kết luận.",
  "workspace_id": "10000000-0000-4000-8000-000000000001",
  "conversation_id": "20000000-0000-4000-8000-000000000001",
  "document_ids": [
    "30000000-0000-4000-8000-000000000001",
    "30000000-0000-4000-8000-000000000002"
  ],
  "idempotency_key": "chapter20-request-001",
  "execution_mode": "auto"
}
```

Các UUID chỉ minh họa cú pháp; phải thay bằng tài nguyên có quyền thực. Nhóm được nạp từ cấu hình room, không phải từ một trường `group_id` do model đưa ra. Muốn chỉ đích danh Agent thì gửi đồng thời `agent_id` và `agent_revision`. Server kiểm tra membership, revision và trạng thái; nếu thuộc nhóm, Agent được chỉ đích danh phải là thành viên nhóm.

Pipeline nạp `group_snapshot`, rồi chọn capability `independent`. Bình thường actor nhận đầu tiên là coordinator. Nếu chỉ đích danh thành viên, actor trả lời đầu tiên là thành viên đó; coordinator cấu hình vẫn là trưởng nhóm. Vì vậy không được mô tả mọi tin nhắn nhóm đều bắt đầu bằng leader chia việc.

Snapshot chứa cấu hình và thành viên đã xác định. Runtime không tự nâng quyền khi thấy tên tool trong văn bản. Các lần kiểm tra dispatch tiếp theo phát hiện cấu hình, membership hoặc nguồn đã thay đổi.

Đối chiếu: `server/app/schemas/chat.py:19`, `:238`; `server/app/api/v1/chat.py:1616`; `server/app/services/conversation/chat_pipeline.py:1996`, `:2450`; `server/app/services/agentic/actor_execution.py:915`; `server/app/services/agentic/dispatch.py:11`.

### 20.4. Leader Nhận Đủ Ngữ Cảnh Rồi Chọn Một Action

`initial_actor()` tạo root `AgentRun` với plan rỗng. Sau đó nó xác định mốc lịch sử, dựng context đúng user/workspace/room/branch, nạp công việc công khai có thể tiếp nối và gọi `deliver()`. `deliver()` tạo `AgentActor`; actor tạo child run riêng. Như vậy root quản lý cả lượt, child ghi hoạt động của đúng Agent nhận yêu cầu.

Model không chỉ nhận câu hỏi trần. `messages()` đưa vào identity, task, mục tiêu gốc, vai trò nhóm, phân công riêng, tài liệu được phép, evidence đang thấy, tool schema, skill manifest, mailbox, task board và hạn mức còn lại. Lịch sử của actor và phần công việc công khai được đưa vào những vị trí riêng; public work mới nhất được đặt sau history cũ để giảm việc làm lại phần đã xong.

Mỗi lần gọi model phải trả **một JSON action**. Leader có thể tự đọc nguồn trước, chia task, nhắn thành viên, chờ receipt, hoặc kết thúc nếu không cần chia việc. Source không buộc mọi câu hỏi đều huy động tất cả thành viên. Leader cũng có thể tạo thêm task sau khi nhận một kết quả, trong quota còn lại.

Đây là vòng lựa chọn hành động từ trạng thái hiện tại, không phải leader xuất một đoạn văn giả làm nhiều người. Mỗi actor dùng model cấu hình của mình. Kết quả provider được kiểm tra với model yêu cầu; `AGENT_MODEL_MISMATCH` không được đổi thành câu trả lời thành công.

Đối chiếu: `server/app/services/agentic/actor_execution.py:242`, `:413`, `:484`, `:1277`, `:1316`.

### 20.5. Từ Yêu Cầu Sang Đồ Thị Task Có Kiểu

Leader có thể trả action sau. Thành viên `...002` đọc yêu cầu rồi kiểm tra lại; thành viên `...003` đọc rủi ro độc lập:

```json
{
  "action": "create_tasks",
  "tasks": [
    {
      "key": "requirements",
      "title": "Tách yêu cầu",
      "task": "Đọc tài liệu đã chọn và tách các yêu cầu có dẫn nguồn.",
      "expected_output": "Danh sách yêu cầu, nguồn và chỗ còn thiếu.",
      "agent_id": "40000000-0000-4000-8000-000000000002",
      "depends_on": []
    },
    {
      "key": "risks",
      "title": "Tách rủi ro",
      "task": "Đọc tài liệu đã chọn và xác định rủi ro có căn cứ.",
      "expected_output": "Danh sách rủi ro và giới hạn bằng chứng.",
      "agent_id": "40000000-0000-4000-8000-000000000003",
      "depends_on": []
    },
    {
      "key": "check",
      "title": "Kiểm tra yêu cầu",
      "task": "Kiểm tra phần requirements đã công bố với nguồn được phép.",
      "expected_output": "Điểm xác nhận, điểm cần sửa và dẫn nguồn tương ứng.",
      "agent_id": "40000000-0000-4000-8000-000000000002",
      "depends_on": ["requirements"]
    }
  ]
}
```

`depends_on` ở action chứa **task key**, không phải document UUID. Scheduler cấp task UUID, chuyển dependency sang UUID và công bố request tương ứng. Đặt `agent_id:null` cho phép server chọn thành viên rảnh; không phải model tự nhận quyền cấp lease.

`QueuedAssignment` giới hạn key 40 ký tự, title 160, task 4.000, expected_output 1.000; một action tối đa 12 task. `StrictAction` cấm trường thừa. Scheduler kiểm tra key trùng, target không hợp lệ, quota, dependency không tồn tại và chu trình trước khi nhận kế hoạch. Receipt enqueue thành công chỉ nói **đã xếp hàng**, chưa nói đã làm xong.

`expected_output` giúp worker biết sản phẩm cần trả, nhưng không phải bộ chấm nội dung tự động bảo đảm mọi yêu cầu đều đạt. Hoàn tất ở task store trước hết nghĩa là có response công khai đúng tương quan và đã commit.

Đối chiếu: `server/app/services/agentic/actor_execution.py:71`, `:107`; `server/app/services/agentic/team_scheduler.py:58`; `server/app/services/agentic/team_task_store.py:69`.

### 20.6. Ai Được Chạy, Chạy Bao Nhiêu Và Tiêu Ngân Sách Nào

`start_ready()` chỉ chọn task `queued` có mọi dependency `completed`. Một thành viên đang chạy task hoặc đang là active actor bị tính là bận. Task chỉ định đích danh phải chờ đúng người; task mở chọn một member rảnh khác coordinator. Một member không đồng thời nhận hai task.

Nhóm tạo mới có 2 đến 8 thành viên, gồm coordinator; trần worker đồng thời là 7. `max_rounds` thực tế là tổng quota giao việc, không phải số vòng mọi Agent cùng phát biểu. Nhóm mới mặc định 7, còn `AgentGroupConfig` có mặc định tương thích 2. Mỗi lần enqueue tiêu quota ngay; hoàn thành task không trả lại quota đó.

Trước dispatch, scheduler dựng thử prompt từng worker với own history để ước lượng input, sắp task ready theo footprint, rồi thử giảm số worker đến khi đủ capacity. Nó giữ cho leader phần input bằng prompt hiện tại cộng 2.800 token, hoặc 7.000 nếu không có lead active. Vì vậy hai việc độc lập chưa chắc chạy song song nếu ngân sách không đủ.

Cần phân biệt **budget lease** ở đây với SQL lease phần sau. Budget lease chia phần không chồng lấn của steps, tool calls, input/output token và cost. Worker dùng tracker riêng nhưng cùng mốc thời gian root. Lúc kết thúc, `settle_team_budget()` thay reservation bằng usage thực; phần chưa dùng mới được trả lại. Critic, repair và Vision cũng tiêu lease, không chỉ lượt model chọn action.

Mặc định settings trong source là 32.000 input token, 10.000 output token, 8 steps, 8 tool calls và 240 giây cho root, không phải mỗi Agent có từng ấy. Tool call được nâng từ 4 lên 8 theo phê duyệt ngày26/11; API và Agentic worker đã nạp. Ca kiểm thử có thể yêu cầu16 steps trong schema cho phép; không nhầm với default8. Pipeline đọc settings; `RunBudget()` thuần có mặc định khác. Top-up input chỉ lấy phần root chưa reserve, vẫn chừa phần tổng hợp. Không lấy reservation của worker khác, không mở root mới để lách giới hạn. Provider dùng vượt ước lượng vẫn được ghi usage; kiểm soát này không chứng minh upstream không bao giờ vượt dự toán. Đồ thị ba task ở trên chỉ chạy đủ nếu mọi chiều ngân sách còn cho phép. Kiểm thử demo G11 ngày26/11 ghi ba attempt chồng lấp nhưng chưa đủ ba kết quả trong32k; không dùng sơ đồ như bằng chứng đã nghiệm thu.

Đối chiếu: `server/app/schemas/agents.py:229`, `:254`; `server/app/core/config.py:140`, `:170`; `server/app/services/conversation/chat_pipeline.py:1674`; `server/app/services/agentic/team_scheduler.py:132`, `:192`; `server/app/services/agentic/team_budget.py:12`, `:15`, `:51`.

### 20.7. Timeline FIRST_COMPLETED, Không Chờ Hết Cả Đợt

Giả sử đủ budget cho hai worker. Timeline dưới đây là thứ tự minh họa, không đo latency:

| Nhịp | Leader | Worker 1 | Worker 2 | Scheduler |
| --- | --- | --- | --- | --- |
| T0 | Phát `create_tasks` | Chưa nhận | Chưa nhận | Nhận ba task |
| T1 | Có thể chọn action tiếp | Làm requirements | Làm risks | check còn queued |
| T2 | Gọi `wait_for_tasks` | Đọc tool result | Vẫn làm risks | Chờ một future xong |
| T3 | Có thể nhận receipt mới | Công bố requirements | Vẫn làm risks | Dependency của check mở |
| T4 | Đọc kết quả công khai | Nhận actor run mới cho check | Vẫn làm risks | Dispatch check nếu còn budget |
| T5 | Chờ hoặc xử lý phần còn lại | Công bố check | Công bố risks sau đó | Thu receipt theo lúc đến |
| T6 | Tổng hợp rồi finish | Đã xong | Đã xong | Không còn queued/running |

Điểm chính là T4 có thể xảy ra trước khi risks xong. `drive()` gọi `asyncio.wait(..., return_when=asyncio.FIRST_COMPLETED)`, thu các future đã kết thúc và gọi lại `start_ready()`. Không có hàng rào bắt toàn bộ batch đầu cùng xong. `dispatch_event` cũng đánh thức controller khi có task mới.

Thứ tự “leader nhìn thấy receipt” và “task phụ thuộc bắt đầu” có thể xen kẽ do scheduling bất đồng bộ. Source không hứa một thứ tự log cố định. Điều kiện bắt buộc là prerequisite đã có kết quả hợp lệ, member rảnh và budget còn đủ.

Test `test_dependency_starts_after_its_result_without_waiting_for_unrelated_worker` giữ worker B chờ cho đến khi C đã bắt đầu, rồi kiểm tra C đứng trước B. Đây là assertion kiểm tra concurrency trong test doubles, không phải chứng cứ hiệu năng provider thật.

Đối chiếu: `server/app/services/agentic/team_scheduler.py:242`, `:266`; `server/tests/agentic/test_team_scheduler.py:201`.

### 20.8. Bên Trong Worker Là Một Loop Độc Lập

Mỗi dispatch worker mở `AsyncSession` và `AgentRunRepository` riêng, sao chép runtime điều khiển nhưng dùng budget lease riêng. Actor được giao task text, `ancestors` chứa coordinator và `reply_to` là task UUID. Worker có registry, history, model, visible evidence và child run của chính nó.

Nhịp thông thường: kiểm tra dispatch, ghi thinking, tiêu step, dựng messages, dự trù token/cost, gọi model, parse action, thực thi action, thêm action result vào own history, checkpoint rồi gọi model tiếp. Ví dụ worker tự chọn retrieval:

```json
{
  "action": "tool",
  "tool": "search_multimodal_evidence:v2",
  "arguments": {
    "query": "Các yêu cầu và điều kiện nghiệm thu trong tài liệu đã chọn",
    "top_k": 5,
    "channels": ["vector", "bm25", "table"]
  }
}
```

Đây là action JSON của runtime, không phải một HTTP endpoint hay giả định provider native function calling. `ToolRegistry` kiểm schema input/output, risk policy, timeout và idempotency. `use_tool()` kiểm tool thuộc grants của actor trước khi gọi. Kết quả lỗi cũng quay về loop để actor quyết định; trường `retryable` không tự tạo vòng retry trong registry.

Schema quảng bá phân biệt vai trò: team lead có `tool`, `create_tasks`, `wait_for_tasks`, `send_message`, `read_skill`, `finish` và `wait`; worker không có hai action quản lý task. `request_approval` chỉ được thêm khi đủ điều kiện. Chẳng hạn `{"action":"read_skill","skill_id":"review"}` chỉ nạp skill đã gắn; không cấp tool mới. Parser tương thích rộng hơn schema được quảng bá, nên runtime vẫn cần kiểm quyền và vai trò ở handler.

Kết quả adapter có kiểu `ToolResult` gồm `success`, `data`, `evidence`, `error_code`, `error_message`, `retryable`, `latency_ms`. Bản action result actor đọc được được rút gọn, ví dụ:

```json
{"success":true,"data":{"retrieval_state":"ok"},"error_code":null,"evidence_indices":[1,2]}
```

Đây chỉ là mẫu cấu trúc; `data` thực phụ thuộc adapter. Worker có thể đọc tiếp, gửi `send_message`, đọc skill hoặc `finish`. JSON sai được yêu cầu sửa một lần; tiếp tục sai dẫn đến `AGENT_ACTION_INVALID`. Leader không quyết định hộ câu query, từng tool hay từng bản nháp của worker.

Đối chiếu: `server/app/services/agentic/team_scheduler.py:208`; `server/app/services/agentic/actor_execution.py:159`, `:498`, `:574`, `:631`, `:878`; `server/app/services/agentic/contracts.py:266`; `server/app/services/agentic/tool_registry.py:104`; `server/app/services/agentic/adapters/retrieval_tools.py:340`.

### 20.9. History Riêng, Public Work Và Bằng Chứng Có Ranh Giới

`actor_run_id` mới cho mỗi delivery, còn `actor_session_id` được tính ổn định theo room và Agent. `load_history()` chỉ lấy lịch sử của chính session đó từ các root đã hoàn tất, đúng owner/workspace/room và trước branch anchor. Nó lấy tối đa ba run gần đây, lọc các mục phù hợp, bỏ citation cũ và giữ sáu mục cuối. Không nhập tool transcript riêng của peer.

Trong cùng root, scheduler lưu history và visible evidence theo member, rồi restore một phần history khi member nhận task tiếp. Vì vậy Worker 1 làm check có thể tiếp nối ngữ cảnh của mình từ requirements. Đây không phải chia toàn bộ history cho Worker 2. Prompt mỗi lần vẫn bị chặn bởi giới hạn history và context.

Public work là sản phẩm đã công bố: request, response, question, file đúng identity. `team_reply_context()` tạo phần tiếp nối công khai có giới hạn; không lấy checkpoint riêng. Mailbox lại là kênh `message` được đọc giữa các action:

```json
{
  "action": "send_message",
  "agent_id": "40000000-0000-4000-8000-000000000003",
  "content": "Bạn kiểm tra giúp rủi ro nào liên quan trực tiếp đến điều kiện nghiệm thu?"
}
```

Người đang làm đọc tin ở action tiếp; người rảnh có tối đa một wakeup follow-up mỗi root, vẫn tiêu quota/budget. Gửi tin thành công không bảo đảm follow-up đã chạy.

Public prose, memory, pin và skill không tự thành evidence. Root giữ danh sách evidence chuẩn hóa; mỗi actor chỉ có tập chỉ số mình được thấy. Receipt worker có thể chuyển visible indices cho leader. Một worker khác nhìn câu trả lời công khai không tự được quyền trích mọi nguồn của người viết; nó cần evidence hợp lệ của mình. Grants không được hợp lại thành “quyền của cả nhóm”.

Nguồn worker dùng được tính từ học liệu gắn nhóm và lựa chọn hiện tại; không tự lấy kho riêng của peer. Memory nhóm là context đúng owner/workspace/room, recall theo grant của từng actor; personal Memori bị loại khỏi tool prompt nhóm. Skills cung cấp hướng dẫn, không cấp credentials. Adapter web chỉ dùng pack có consent/scope hợp lệ, không tự mở Internet. Các receipt về context chỉ công khai định danh/revision phù hợp, không chép nội dung memory riêng.

Đối chiếu: `server/app/services/agentic/actor_execution.py:163`, `:211`, `:958`, `:1239`; `server/app/services/agentic/team_scheduler.py:108`, `:186`; `server/app/services/agentic/chat_context.py:44`, `:71`.

### 20.10. Finish Của Worker Thành Receipt Như Thế Nào

Worker trả `{"action":"finish","content":"..."}` chưa lập tức mở dependency. Runtime kiểm citation chỉ thuộc visible evidence, áp dụng `review_answer`, EvidencePolicy và output safety. Có thể có sửa citation hoặc tìm nguồn bổ sung hữu hạn, cùng budget. Review không phải chứng nhận chân lý tuyệt đối; câu thiếu nguồn có thể trở thành giới hạn hoặc kết quả từng phần.

Sau đó worker ghi activity, hoàn tất actor run và gọi `message()` cho `response` hoặc `question`. Message có identity thật, `actor_run_id`, `actor_session_id`, `reply_to`, recipient, metrics và citation payload. Bản `content` bỏ marker; `cited_content` giữ văn bản có marker. Không nên lấy dòng hiển thị thuần làm toàn bộ chứng cứ.

`message()` giữ journal lock, kiểm scope/nguồn, khóa root, tạo outbox rồi gọi `record_result()`. SQL xác nhận outbox đúng event, tác giả đúng assignee, actor đúng attempt, `reply_to` đúng task. Result và outbox commit cùng transaction; **sau commit** mới append live transcript và đưa event vào queue. Rollback không để lại một kết quả giả trong transcript đang sống.

Scheduler thêm receipt điều khiển rồi `next_results()` trả các receipt chưa đọc và snapshot board. Để tránh lặp cả ba descriptor dài, dưới đây chỉ minh họa **một phần tử trong mảng `results` nội bộ**, không phải toàn bộ HTTP response:

```json
{
  "success": true,
  "task_id": "50000000-0000-4000-8000-000000000001",
  "actor_run_id": "60000000-0000-4000-8000-000000000001",
  "visible_evidence": [1, 2],
  "state": "completed"
}
```

Envelope thật có bốn trường `success`, `results`, `tasks`, `pending`; `tasks` là toàn bộ descriptor board với `id`, `key`, `title`, `expected_output`, `depends_on`, `state`, `reason`, `assignee`. Trước khi thêm output cho model leader, handler lấy `visible_evidence` ra để cập nhật tập nhìn thấy. Nội dung bài làm nằm trong public work, không phải được sao chép vào receipt này. `success:true` của `next_results` nói thao tác thu kết quả thành công; từng receipt vẫn có thể thất bại.

Đối chiếu: `server/app/services/agentic/actor_execution.py:738`, `:811`, `:1124`, `:1207`; `server/app/services/agentic/team_task_store.py:185`; `server/app/services/agentic/team_scheduler.py:208`, `:281`.

### 20.11. Leader Tổng Hợp, Finalizer Mới Công Bố Root

Leader gọi `{"action":"wait_for_tasks"}` để lấy kết quả mới đến. Action này không hỏi người dùng và không nhất thiết đợi tất cả task. Leader đọc receipt, board và public work rồi chọn bước tiếp: kiểm tra một điểm, giao thêm task, chờ thêm hoặc tổng hợp. Nó vẫn dùng loop/model/tools riêng khi cần.

Nếu leader cố `finish` khi task còn queued/running, hoặc có revision kết quả mới mà lượt model vừa rồi chưa thấy, runtime chuyển sang thu `next_results()` và yêu cầu đọc lại trước khi finish. Vì vậy một action kết luận sinh từ snapshot cũ không được dùng để bỏ qua worker còn làm.

Khi được kết thúc, root tạo `WorkflowResult` chứa answer, evidence, verification, usage, collaboration và context receipt. Root actor không tự đăng một response như worker. `AgenticResultFinalizer` khóa root, kiểm snapshot/generation/scope, chuẩn hóa citation, kiểm nguồn và lưu Message cùng terminal state/outbox. Finalizer đã có response hợp lệ thì trả lại kết quả đã lưu thay vì tạo bản thứ hai.

Task đã completed không bảo đảm mục tiêu gốc đã đầy đủ; leader phải nói rõ task failed/blocked/deferred và giới hạn kết luận. Tương tự, Study đã chuẩn bị không đồng nghĩa nội dung học đã tạo xong. Adapter Study và file có lifecycle riêng; một số file tool đã commit artifact ngay trong thao tác được cấp quyền, không phải mọi side effect đều chờ root kết luận.

Đối chiếu: `server/app/services/agentic/actor_execution.py:661`, `:826`, `:1349`; `server/app/services/agentic/finalizer.py:152`, `:205`, `:477`, `:521`; `server/app/services/agentic/adapters/actor_files.py:15`.

### 20.12. Task Status, Attempt Và SQL Lease

Ba lớp trạng thái không nên trộn:

| Lớp | Ví dụ | Ý nghĩa |
| --- | --- | --- |
| Task status | queued, running, completed | Vòng đời công việc |
| Task phase | claimed, thinking, tool, result_ready | Đang ở nhịp nào |
| Attempt status | active, completed, failed, deferred | Lần nhận thực hiện cụ thể |

Task còn có `waiting_human`, `deferred`, `blocked`, `failed`, `cancelled`, `interrupted`. `blocked` thường do dependency không hoàn tất; `deferred` là chưa tiếp tục được, chẳng hạn capacity hoặc human wait. Activity completed chỉ chuyển SQL phase sang `result_ready`; task status chưa completed cho đến khi có public result.

Claim khóa root trước rồi task/attempt, ràng buộc đúng actor/member/scope. SQL có unique active attempt trên task và unique actor run cho attempt. Claim lặp hợp lệ của cùng actor giữ token và deadline cũ. Dependency SQL phải có status completed **và** outbox response đúng `reply_to`/exchange/event.

SQL lease có token riêng, hết hạn theo deadline root cộng 30 giây; resumed root dùng active deadline còn lại. Heartbeat cập nhật dấu hoạt động, không tự gia hạn lease. Fencing chạy trước model/tool/publication. Đây là quyền thực hiện attempt trong thời hạn, không phải phần token-budget được chia ở mục 20.6.

`GET /api/v1/agent-runs/{run_id}/tasks` là API owner-only, kiểm membership và room, trả `Cache-Control:no-store`. Nó cho status/phase/revision, dependency, result IDs và attempt metadata; không trả title/goal, private history, tool arguments hay lease token. Envelope khai báo `automatic_replay:false`, `durable_execution:false`. Root legacy trả `storage:"legacy_json"`, không backfill task SQL chỉ vì đọc API.

Ví dụ một item completed của API, với UUID và thời gian giả định:

```json
{
  "id": "50000000-0000-4000-8000-000000000001",
  "requester_id": "40000000-0000-4000-8000-000000000001",
  "requested_assignee_id": "40000000-0000-4000-8000-000000000002",
  "assignee_id": "40000000-0000-4000-8000-000000000002",
  "depends_on": [],
  "status": "completed",
  "phase": "completed",
  "revision": 5,
  "created_at": "2026-11-26T08:00:01Z",
  "updated_at": "2026-11-26T08:00:10Z",
  "completed_at": "2026-11-26T08:00:10Z",
  "result_exchange_id": "80000000-0000-4000-8000-000000000001",
  "result_event_id": "90000000-0000-4000-8000-000000000001",
  "reason": null,
  "attempts": [{
    "id": "a0000000-0000-4000-8000-000000000001",
    "actor_run_id": "60000000-0000-4000-8000-000000000001",
    "attempt": 1,
    "status": "completed",
    "started_at": "2026-11-26T08:00:02Z",
    "completed_at": "2026-11-26T08:00:10Z",
    "heartbeat_at": "2026-11-26T08:00:09Z",
    "lease_expires_at": "2026-11-26T08:04:30Z",
    "error_code": null
  }]
}
```

`revision` thay đổi theo cập nhật task, không phải số attempt. Thời gian lease trên giả sử root bắt đầu 08:00:00 với budget 240 giây; completed sớm không biến lease thành quyền chạy lại. Envelope bao ngoài còn có `version`, `run_id`, root `status`, `storage`, hai cờ nói trên, `items` và `next_offset`.

Đối chiếu: `server/app/db/team_task_models.py:35`, `:59`; `server/app/services/agentic/team_task_store.py:103`, `:163`, `:174`, `:283`; `server/app/api/v1/agent_runs.py:197`.

### 20.13. Lỗi Cục Bộ, Lỗi Toàn Root Và Recovery Có Điều Kiện

Nếu requirements lỗi cục bộ còn risks xong, check bị blocked vì phụ thuộc requirements. Risks không phải chạy lại chỉ để đồng bộ một batch. Scheduler trả receipt thất bại cho leader; leader có thể kết luận từ phần đã có, không bịa phần thất bại thành completed.

Nhưng không phải **mọi** exception chỉ chặn một nhánh. `deliver()` phân biệt lỗi recipient cục bộ với HTTP authorization, lỗi `AGENT_*`, budget và lỗi root. Vi phạm scope/model hoặc scheduler fatal có thể kết thúc cả root. Sơ đồ nói “task lỗi chỉ block nhánh phụ thuộc” phải đọc trong phạm vi lỗi được xử lý cục bộ, không phải cách ly mọi loại sự cố.

Process loss khác exception đã xử lý. Checkpoint recovery lưu trạng thái lead và worker riêng, usage, phần đang gọi model/tool và board. Reconciler thử `suspend()` nếu checkpoint đúng engine/hash, branch còn hiện hành, còn budget và chưa vượt giới hạn continuation. Nó tạo thông báo chờ owner xác nhận, không tự gọi model. Không đủ điều kiện thì đóng run, child và attempt; task có thể interrupted, không giả completed.

Sau owner reply hợp lệ, `resume_tasks()` giữ nguyên completed result. Chỉ task deferred vì `AGENT_PROCESS_INTERRUPTED`, thuộc frozen plan và không có side-effect journal của các attempt mới được queued lại. Task đó nhận actor run/attempt/token mới; không tiếp tục coroutine đã chết. Lead chờ các task phục hồi trước khi dùng lượt model tiếp theo.

Action journal ghi `started` trước side effect. Kết quả đã biết được lưu receipt; `started` hoặc `uncertain` chặn cùng tool cả khi đổi arguments. Như vậy không chạy lại write chưa rõ kết quả để “thử xem”. Đây không phải exactly-once ở dịch vụ ngoài. Recovery bảo toàn usage và tính dự phòng cho thao tác đang dở, không cấp lại 32.000 token.

Hết input budget còn có đường `prepare_budget_handoff()`, nhưng chỉ khi đủ điều kiện: nhóm có public work đã công bố, không còn child mở, không source-only/web flow và usage chưa vượt trần liên quan. Runtime lưu thông báo cùng tham chiếu công việc đã xong, không công bố draft đang dở. Người dùng tiếp nối bằng tin nhắn mới sẽ tạo lượt bounded mới, tái sử dụng public context hợp lệ; đó không phải tự resume hoặc cấp lại budget cho root cũ.

Đối chiếu: `server/app/services/agentic/actor_execution.py:1287`, `:1351`, `:1425`; `server/app/services/agentic/actor_recovery.py:19`, `:52`, `:175`; `server/app/services/agentic/action_journal.py:17`; `server/app/services/agentic/persistence.py:1058`, `:1105`.

### 20.14. Human Wait, Approval Và Tiếp Tục Cùng Actor

`wait_for_tasks` chờ máy; `{"action":"wait","content":"Bạn muốn ưu tiên tiêu chí nào?"}` hỏi người. Worker hỏi người tạo task waiting_human, không tự tạo root wait có thể resume. Root chỉ được gắn `actor-wait:v1` khi checkpoint đủ điều kiện và finalizer commit câu hỏi.

Clarification checkpoint cần root actor/lead quiescent: không child/task dở, mọi task scheduler đều completed, không media/Study/file staging thuộc trường hợp bị loại, không edit-reprocess, web pack hay image flow. Giới hạn là tối đa ba continuation, checkpoint 256 KiB, TTL clarification 24 giờ. Nếu lead hỏi lúc task dở, scheduler pause phần còn lại thành deferred; thông thường phải tiếp nối bằng lượt mới thay vì hứa resume cùng checkpoint.

Reply qua `POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply`:

```json
{
  "expected_revision": 1,
  "idempotency_key": "70000000-0000-4000-8000-000000000001",
  "content": "Ưu tiên an toàn dữ liệu, sau đó mới đến tốc độ."
}
```

Server kiểm owner, membership, revision, TTL, checkpoint/engine hash, câu hỏi và branch mới nhất, nguồn và guardrails. Reply commit thành `resume_queued` trước khi gửi Celery. Broker lỗi chỉ được thử giao lại khi chưa claim; worker claim độc quyền rồi restore cùng root/actor, history, board và usage. Gửi lại reply không gia hạn TTL. Thời gian người dùng chờ không cộng active processing; phần đã dùng không reset.

Approval là nhánh khác, chỉ Study/file đã có grant và yêu cầu tường minh, payload/model/sources bị khóa. Ví dụ action:

```json
{
  "action": "request_approval",
  "tool": "create_text_file:v1",
  "arguments": {"filename":"ket-luan.md","content":"# Kết luận\nBản nháp cần duyệt."},
  "content": "Bạn duyệt nội dung tệp Markdown này trước khi tạo chứ?"
}
```

Decision gửi `/wait/{wait_id}/decision` với `expected_revision`, UUID `idempotency_key`, `expected_action_hash` lấy từ proposed action và `decision:"approve"` hoặc `"reject"`. Không gửi hash tự đoán. Approval TTL theo settings, không mặc định đồng nhất 24 giờ. Worker tiếp tục chạy đúng frozen tool trước model action tiếp; reject chặn tool xuyên root, không né bằng peer hoặc payload khác. Approval không cấp exec/HTTP/MCP hay quyền mới.

Đối chiếu: `server/app/services/agentic/actor_wait.py:24`, `:40`, `:62`, `:151`, `:248`, `:319`, `:355`; `server/app/services/agentic/actor_approval.py:23`, `:96`; `server/app/api/v1/agent_runs.py:219`; `server/app/queue/tasks/agentic.py:191`.

### 20.15. Stop, Safeguards Và Cách Kết Luận Từ Audit

`POST /api/v1/agent-runs/{run_id}/stop` khóa root, kiểm lại owner/membership/room rồi đóng child còn mở và root cùng transaction. Publication dùng cùng thứ tự khóa nên kết quả muộn không được vượt qua Stop đã commit. Task completed có receipt vẫn được giữ; task/attempt đang mở được đóng. Controller cancel và await worker futures, không chỉ ngừng vẽ spinner.

Đứt stream cũng hủy task drive trong cleanup; revoke hoặc đổi cấu hình bị chặn ở dispatch/publication. Tuy vậy Stop không bảo đảm provider ngoài đã hủy tính toán hay hoàn tiền. Một remote call đang bay có thể kết thúc ở bên ngoài, nhưng không được công bố sau fence. Khi root đã biết, client cần Stop ACK; chỉ đóng kết nối không thay thế chứng cứ server đã nhận lệnh.

Wait bị hết hạn, supersede, fail hoặc Stop phải bỏ checkpoint riêng và đồng bộ question metadata/public contract. Nhánh mới chỉ retire wait pending hoặc queued chưa claim; reply hợp lệ là anchor hiện tại, không tự làm chính mình superseded. Đừng đánh đồng event tên completed với người dùng đã nhận đủ sản phẩm: `public-run:v1` còn phân biệt answer, needs-input và budget handoff.

Kết quả audit: hai sơ đồ mô tả đúng xương sống actor loop và shared task team, nhưng là component view, không phải call stack hay bảo đảm mọi trường hợp. Ba giới hạn quan trọng là legacy parser không đồng nghĩa action đang được quảng bá; lỗi scope có thể dừng toàn root; durable task metadata không đồng nghĩa durable autonomous execution. Source có test kiểm dependency sớm, claim cạnh tranh, result/outbox rollback, isolation history và recovery attempt mới. Chương này chỉ đọc các assertion đó, không tuyên bố chúng đã chạy hoặc provider thật đã đạt.

Đối chiếu cuối: `server/app/services/agentic/lifecycle.py:1`, `:60`; `server/app/services/agentic/team_scheduler.py:272`, `:292`; `server/app/services/agentic/actor_execution.py:1461`; `server/app/services/agentic/actor_wait.py:436`, `:476`; `server/app/schemas/run_contract.py:13`; `server/tests/agentic/test_team_task_store.py:85`, `:143`, `:196`, `:327`, `:478`; `server/tests/agentic/test_independent_actors.py:309`; `server/tests/agentic/test_actor_recovery.py:183`.
