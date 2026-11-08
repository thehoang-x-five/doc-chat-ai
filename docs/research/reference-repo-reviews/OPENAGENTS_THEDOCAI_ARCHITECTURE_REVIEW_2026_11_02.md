# Đối chiếu kiến trúc OpenAgents và TheDocAI

Ngày khảo sát: **02/11/2026**. Repo local:
`C:/Users/THINKPAD/Documents/GitHub/openagents`.

## 1. Kết luận

Giá trị chính của OpenAgents là **hạ tầng cộng tác có địa chỉ, danh tính và vòng
đời rõ**: kết nối nhiều runtime Agent vào workspace, bàn giao trong thread, chờ
người dùng, kiểm quyền và chuyển kết quả qua event/API.

Nó không phải một bản thay thế trực tiếp cho hệ thống phân tích học liệu đa
phương thức, Critic claim–evidence hoặc ra quyết định học tập cá nhân của TheDocAI.
Có thể học contract/gateway/telemetry; chưa có lý do phải đổi toàn bộ P3 sang SDK
hay chạy CLI Agent có quyền hệ điều hành trong backend của người học.

## 2. Snapshot và cách đọc

- Commit: `f947ebba5202b3cb58c69c56d2d3a42075c7697b`, merge ngày 01/11/2026.
- SDK `__version__`: `0.9.3.post20`; npm connector `0.2.211`.
- Đọc README, pyproject, SDK Agent/orchestrator/event gateway/ONM/models/tool,
  project/discovery/shared artifact, workspace auth/pipeline/workflow/approval,
  routing/handoff/access/knowledge/cloud Agent và Node connector liên quan.
- Đã đọc `workspace/AGENTS.md`; không truy cập host triển khai hoặc dùng các
  cấu hình preview/production được nhắc trong đó.
- Không sửa runtime repo gốc hoặc TheDocAI; không dùng tài khoản/model thật,
  không chạy daemon cài Agent, không migration vào DB có sẵn.
- Đây là khảo sát các đường kiến trúc chính và test chọn lọc, không phải tuyên
  bố đã đọc từng dòng của mọi adapter/frontend/mobile hoặc audit toàn repo.

## 3. Phải tách ba lớp kiến trúc

| Lớp | Thành phần | Vai trò |
|---|---|---|
| Python SDK | `sdk/src/openagents/` | Network, WorkerAgent, mod, transport, Agent/tool orchestration |
| Workspace product | `workspace/backend`, `workspace/frontend` | FastAPI/SQLAlchemy, PostgreSQL, Next.js, thread/task/knowledge/file/browser |
| Runtime connector | `packages/agent-connector`, launcher | Node daemon, adapter CLI/API, heartbeat, poll, queue và MCP |

Không gộp các contract sau thành một: SDK runtime còn dùng
`models.event.Event` với `event_name/source_id`; ONM mới dùng
`onm_events.Event` với `type/source/target`, timestamp millisecond.
Backend còn vendor một bản ONM core trong `workspace/backend/openagents/core/`.
Tài liệu tổng quan SDK không tự là mô tả chính xác đường workspace hiện hành.

“Auto” trong AgentConfig có thể chỉ là resolve model/provider mặc định từ
environment. Đây không phải bằng chứng có dynamic model scoring theo độ khó như
hướng Auto Router của TheDocAI. Router chọn **Agent nhận việc** cũng khác router
chọn **model/provider**.

## 4. Luồng workspace và connector

```text
Người dùng / Agent
  -> POST /v1/events
  -> xác thực workspace/session/source
  -> ONM pipeline:
       AuthMod -> WorkspaceMod -> PersistenceMod
  -> commit event, cập nhật poll/cache
  -> runtime bên ngoài poll event đã được nhắm đích
       -> queue theo channel, heartbeat và session
       -> CLI/API Agent + workspace MCP tools
       -> thinking/tool updates và final response tách biệt
       -> response outbox -> event có in_reply_to
  -> completion routing / workflow / human input khi phù hợp
```

Cloud Agent không nhất thiết đi qua daemon: backend dùng BackgroundTasks và
thread pool để gọi API, rồi đưa response qua pipeline. Các thao tác ORM được
đẩy khỏi HTTP event loop ở những đường đã đọc; điều đó không biến background
thread thành durable worker tự khôi phục sau process crash.

### Event envelope

ONM có ID, type, source, target, payload, metadata, network, visibility và
correlation `in_reply_to`. Pipeline tách guard/transform/observe; reject dừng
pipeline, persistence flush trong transaction của route.

Lợi ích là contract rõ cho event, không phải tự động có delivery exactly-once
hoặc kết luận domain đúng. Payload linh hoạt vẫn cần schema/version cho nghiệp vụ.

### Idempotent delivery và outbox

Backend `message_delivery.prepare_delivery` tạo event ID xác định theo
workspace + sender + idempotency key, kiểm fingerprint và dùng advisory
transaction lock trên PostgreSQL. Key dùng lại với nội dung khác bị từ chối.

Connector lưu final reply trước khi gửi, giữ key qua restart, backoff khi lỗi
tạm, dừng retry khi không an toàn và phân biệt session bị thay thế. Một channel
bị lỗi không chặn việc gửi channel khác; thứ tự trong cùng channel được giữ.

Đây là **khôi phục gửi kết quả đã có**, không phải checkpoint/resume bước suy
luận đang chạy. Cursor/queue local cũng không đồng nghĩa mọi side effect CLI
được commit atomically với event backend hoặc phí model chỉ phát sinh một lần.

## 5. Điều phối cộng tác

### Chọn người nhận

Workspace có mention rõ, thread participant, response/orchestration mode,
candidate access filter và router LLM. Context định tuyến giữ phân biệt người
gửi, yêu cầu trước của cùng người và Agent đã trả lời. Tránh tự nhận yêu cầu
của người khác chỉ vì Agent của họ nói gần nhất.

Trong `completion_routing.py`, chỉ final response có correlation hợp lệ mới
được xét tiếp. Trạng thái root request, consumed events và candidate permissions
được kiểm; có channel lock và kiểm lại Stop/yêu cầu mới/quyền sau lượt model.

Router trả một trong `next | ask | wait | stop`:

- `next`: còn nhiệm vụ được phép, Agent khác phù hợp và task cụ thể.
- `ask`: nhiệm vụ đã được phép nhưng chưa chọn được người nhận.
- `wait`: thiếu phản hồi/xác nhận/quyền/thông tin từ người dùng hoặc router lỗi.
- `stop`: yêu cầu đã xong.

Đây là điểm nên học: “Agent đã trả lời” không luôn là “yêu cầu đã hoàn tất”,
nhưng lời gợi ý tùy chọn của Agent cũng không tự cấp quyền làm thêm việc.
Lượt completion router có giới hạn timeout/retry; handoff có cap cấu hình.

Các tính năng collaboration/completion/automatic review có feature flag, một
số mặc định tắt. Có implementation trong repo không có nghĩa mọi deployment
hoặc thread đã bật nó.

### Handoff và review

Connector có structured handoff gồm người giao/nhận, request, context, output
và next owner. Reviewer có thể được cấu hình theo thread, bảo toàn requester
và kiểm quyền sử dụng Agent của người khác.

Review công việc chung này **không thay Critic khoa học**: không bắt buộc mọi
câu trả lời qua kiểm claim/citation/page/bbox/cell/timestamp, và không bảo đảm
hai Agent dùng model khác nhau hay reviewer đúng.

## 6. Workflow và human-in-the-loop

Workspace workflow lưu template snapshot, current step, trạng thái và loop
counter. Step có assignee Agent/người, instruction, knowledge reference và gate.
Chỉ chat output đúng assignee mới được xét; thinking/tool/status không hoàn tất
step. `_step_complete` yêu cầu verdict đúng `done`, lỗi/không rõ không được tiến.

Human step chuyển task sang Need Input, gửi notification và đợi quyết định.
Loop vượt budget chuyển stalled. Pause/resume của workflow là state machine
được lưu, khác việc resume nội bộ một lần gọi CLI/model.

Không nên chép nguyên engine:

- `_judge` vẫn dựa trên router model; `done` chỉ là verdict hoàn tất công việc,
  không là chứng cứ kết luận đúng.
- Gate có hành vi fallback riêng; khi không đánh giá được thì đi nhánh kế tiếp,
  nên không dùng nhánh đó thay approval/security gate của TheDocAI.
- Delivery cloud step có nhánh daemon thread; chưa có bằng chứng tương đương
  transactional outbox/durable step lease của P3 trong đường này.
- Đoạn context bước trước bị cắt 1.500 ký tự; không dùng nó thay complete evidence
  cho một kết luận nghiên cứu cần đầy đủ nguồn.

## 7. SDK Agent: phần nào thực sự tự chủ?

`WorkerAgent`/`CollaboratorAgent` nhận event, trigger theo cấu hình và gọi
`orchestrate_agent`. Orchestrator dựng prompt theo template, chọn provider,
vòng model/tool mặc định tối đa 10 iteration, ghi trajectory và dùng `finish`.
Có adapter LangChain/AutoGen/LlamaIndex/CrewAI và tool từ mod/MCP/custom config.

Đây là tool-using Agent thực sự, nhưng:

- Vai trò/domain, criterion và orchestration policy vẫn do ứng dụng thiết kế.
- `max_iterations` không phải global token/cost/deadline budget cho cả mạng.
- Tool sync được gọi trực tiếp trong `AgentTool.execute`; công cụ blocking cần
  execution boundary riêng, không được suy ra tự chạy trong sandbox.
- Trajectory có thể ghi arguments/result. Không đưa key, private memory hoặc
  chain-of-thought của người dùng vào trace chỉ vì framework cho phép.
- SDK project mod giữ các project đang quản lý trong dict; không suy ra toàn
  bộ trạng thái project này có cùng durability với workspace PostgreSQL.

Probe đã xác nhận `AgentTool.execute` chặn thiếu required field nhưng không
kiểm JSON Schema type đầy đủ. Field integer truyền string vẫn tới callable.
TheDocAI nên giữ input/output validator của typed ToolRegistry hiện có.

## 8. Memory, knowledge và multimodal

Workspace knowledge là Markdown có slug/folder/owner/grant; shared artifacts
là file có metadata và quyền. Connector có context thread, pinned knowledge,
shared instructions được owner review, cùng session của runtime CLI.

Không đồng nhất các loại này:

| Dữ liệu | Không nên suy ra |
|---|---|
| Lịch sử và CLI session | Memory cá nhân được người học xác nhận |
| Knowledge Markdown | Canonical chunk đã ingest/rerank và có locator gốc |
| File ảnh/audio và provider image tool | Native multimodal retrieval đã được đánh giá |
| Agent/task completion | Mastery, diagnosis hoặc learning gain |
| Agent registry/discovery | Quyền thực thi mọi capability được tự khai báo |

Trong các đường được khảo sát, không thấy pipeline thay thế Docling/OCR/ASR,
native visual/table index, temporal evidence và learning ranker của TheDocAI.
OpenAgents bổ sung hạ tầng cộng tác chứ không tự hoàn thành phần nghiên cứu này.

## 9. Quyền và các giới hạn cần tránh

### Điểm đáng học

Owner, membership, grants, resource visibility, per-thread agent request access
và personal assistant boundary được mô hình hóa riêng. Handoff giữ requester;
router không được tự nâng quyền chỉ vì model chọn Agent mới. Trạng thái ready,
login required, runtime missing, heartbeat failed và session revoked có reason
chung giữa các bề mặt, thay vì lẫn “đã cài” với “gọi được”.

### Rủi ro/giới hạn xác định trong phạm vi đọc

| Phạm vi | Quan sát | Điều kiện nếu kế thừa |
|---|---|---|
| Legacy SDK gateway, đã probe | Event ID được đánh dấu trước khi mod xử lý xong; retry cùng ID sau lỗi bị bỏ | Không dùng RAM dedup làm durable delivery receipt |
| SDK AgentTool, đã probe | Required check không kiểm đủ type/range/additional properties | Validate schema ở executor và kiểm output |
| Lifecycle workspace, source và test upstream | `ENFORCE_AGENT_LIFECYCLE_AUTH` mặc định false: warn-and-accept một số caller không credential | Bật enforce và kiểm session/owner; không copy giai đoạn tương thích này |
| Workspace machine trust | Machine không định danh Agent còn giữ quyền rộng theo compatibility policy | Credential service phải owner/scope-bound, không mang quyền toàn workspace mặc định |
| Approval service | Không có policy khớp thì mặc định allow | TheDocAI phải default-deny/approve cho tác vụ có side effect theo contract riêng |
| Runtime external | CLI có thể đọc/ghi/chạy lệnh theo quyền host và runtime | Sandbox/egress/secret isolation; prompt chỉ là hướng dẫn, không là hàng rào hệ điều hành |
| Hai event model và ONM vendored | API/model/package khác nhau cùng tồn tại | Pin version, adapter rõ, contract tests trước khi tích hợp |
| Background invocation | Lưu event không bảo đảm cloud computation sống qua restart | Giữ job/lease/checkpoint/outbox của P3 |

Đây không phải danh sách CVE hoặc audit mọi endpoint; không gọi vào deployment
bên ngoài để thử khai thác. Probe SDK gateway không được suy rộng thành lỗi
idempotency của `/v1/events` workspace, vì hai đường thực thi khác nhau.

## 10. Đề xuất cho TheDocAI

### Làm trước, không đổi framework

1. **Typed handoff/correlation:** run/task/step/request IDs, sender/receiver,
   evidence IDs, kết quả công khai, mục tiêu và budget còn lại; kiểm lại scope.
2. **Continuation policy:** phân biệt cần thêm bằng chứng, cần sửa, cần người
   dùng, đã xong và lỗi. Hỏi làm rõ là trạng thái có lưu, không phải thông báo
   mẫu hoặc tự dispatch vô hạn.
3. **Trace/health thống nhất:** working/waiting/completed/refused/failed rõ;
   terminal chỉ phát sau release/finalization. API liveness khác provider quota
   hay khả năng hoàn thành nhiệm vụ.
4. **Recovery và delivery tách biệt:** trả lại event đã lưu khi SSE reconnect;
   replay không gọi LLM lại nếu đã có kết quả hợp lệ. Không hứa exactly-once
   chi phí upstream.

### Chỉ khi có nhu cầu tích hợp runtime bên ngoài

Đặt `ExternalAgentAdapter` sau một gateway giới hạn capability, source IDs,
toolset, ngân sách, deadline và credential owner. Agent ngoài chỉ gửi candidate
result; Evidence/Critic và atomic finalizer của TheDocAI quyết định publish.
Không expose shell/filesystem host, API key hoặc Memori riêng cho Agent khác.

Phạm vi này lớn hơn cải tiến UI/handoff và không phải ưu tiên đầu cho báo cáo
nghiên cứu. Giữ bốn vai trò P3; không biến mỗi model/CLI thành một Agent nghiên cứu.

```text
Chat / Study + authenticated user + selected sources
  -> Coordinator: typed plan và bounded continuation
  -> Evidence / LearningDecision khi liên quan
  -> optional scoped external worker
  -> typed result + provenance
  -> Critic bắt buộc theo policy
  -> atomic finalizer / outbox / human approval
  -> UI trace và reconnect theo dữ liệu đã lưu
```

Đây là **đề xuất**, chưa được triển khai bởi lượt khảo sát.

## 11. Kết quả kiểm chứng

- Connector Node: tám file test chọn lọc, **220 passed, 0 failed, 1 skipped**.
  Ca skip cần fake CLI `.js` resolve theo Unix; không đổi skip thành pass.
  Phạm vi gồm response outbox, health, correlation/handoff, redaction,
  workspace HTTP client, Stop và failure/status lifecycle.
- ONM SDK: ba module addressing/events/pipeline, **65 passed** trên host Python
  với home/environment kiểm thử riêng. Không chạy mạng Agent có model thật.
- Ba quan sát helper: legacy dedup giữ ID sau mod lỗi; SDK tool không kiểm
  integer type; thiếu required vẫn bị chặn. Không gọi các phản ví dụ là ba chức
  năng đạt hoặc suy ra toàn hệ thống không an toàn.
- Workspace backend: chín module chọn lọc, **219 passed**, 50,21 giây. Bao gồm
  workflow engine, completion routing, thread collaboration, message delivery,
  lifecycle auth, access, approval và cloud Agent context/transaction lifetime.
  Dùng SQLite fixture của upstream, không chứng minh PostgreSQL advisory/row
  lock đúng khi chạy đồng thời trên nhiều backend.
- Lượt host ban đầu lỗi collection vì FastAPI 0.115.6 chưa có `Depends` với
  `scope`. Venv thử dùng `--system-site-packages`, bổ sung FastAPI 0.121.0 và
  Starlette 0.49.3 riêng trong venv; không nâng package toàn máy. Đây không phải
  môi trường độc lập hoàn toàn hoặc deployment theo production lock.
- Việc cài toàn requirements trong venv rỗng đã dừng trước khi hoàn tất vì tải
  dependency chậm; không coi là cài đạt. Lượt floating FastAPI mới nhất gây
  xung đột với package host kế thừa và đã được thay bằng phiên bản nêu trên.
  `pip check` sau cùng vẫn báo dependency host khác: albucore/albumentations thiếu
  opencv-python-headless, mineru lệch pdfminer và tensorflow lệch protobuf.
  Không sửa chúng trong khảo sát; kết quả test chọn lọc không phải gate môi trường
  toàn bộ đạt. Có deprecation warning về pytest-asyncio fixture-loop mặc định.
- Chưa chạy browser/Next.js/desktop/mobile, runtime CLI/provider thật,
  PostgreSQL distributed concurrency, crash recovery xuyên máy hoặc benchmark.
  Không có app URL mới hoặc chứng nhận production từ lượt khảo sát này.

Harness và receipt ở [evidence](evidence/2026-11-02/README.md). Mọi count trên
là test module được chọn, không phải toàn bộ test suite hay criterion nghiệm thu.

## 12. Bản đồ source

Đường dẫn từ root `openagents/`:

| Vùng | Source chính |
|---|---|
| SDK Agent/tool | `sdk/src/openagents/agents/{worker_agent,runner,orchestrator,collaborator_agent}.py`, `models/tool.py` |
| Legacy network | `sdk/src/openagents/sdk/{network,event_gateway}.py` và transports |
| ONM | `sdk/src/openagents/sdk/onm_{events,mods,pipeline,addressing}.py` |
| Project/capability/artifact | `sdk/src/openagents/mods/workspace/{project,shared_artifact}/`, discovery và registry |
| Workspace event API | `workspace/backend/app/routers/events.py`, `pipeline_factory.py`, `mods/` |
| Handoff/routing | `app/services/{completion_routing,thread_collaboration,review_handoff,routing_context}.py` |
| Workflow/approval | `app/services/{workflow,approvals}.py` |
| Access | `app/access.py`, `services/{access_model,thread_agent_requests,personal_assistant}.py` |
| Cloud runtime | `app/services/{cloud_agent,cloud_providers,message_delivery}.py` |
| Knowledge | `app/routers/knowledge.py`, workspace models và storage |
| Node adapter | `packages/agent-connector/src/adapters/{base,response-outbox,health-status}.js` |
| Runtime lifecycle | `packages/agent-connector/src/{daemon,workspace-client,registry,env}.js` |
| Structured handoff | `packages/agent-connector/src/tools-v11/presence-handoff.js` |

License root **Apache-2.0**; package connector khai báo **MIT**. Khi sao chép cần
kiểm thông báo giấy phép theo đúng file/package và dependency, không mặc định
mọi asset/CLI/provider có cùng điều kiện sử dụng.
