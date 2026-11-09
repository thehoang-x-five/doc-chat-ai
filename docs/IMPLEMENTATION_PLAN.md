# Kế hoạch xây Chat đa tác tử trên TheDocAI

**Điều hướng:** [Bảng kế hoạch chung](README.md#bảng-điều-hướng-kế-hoạch) ·
[Thiết kế tích hợp](research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md) ·
[Checklist 644 mục cũ](reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).

**Cập nhật:** 02/11/2026. **Revision:** 2.0 — triển khai trước, nghiệm thu tổng sau.
**Bổ sung 04/11/2026:** backlog Trợ lý Sổ tay dùng chung runtime Chat/Agent tại
[giai đoạn 6A](#giai-đoạn-6a--trợ-lý-sổ-tay-dùng-chung-runtime-chatagent).
Đây là phần làm sau; chưa triển khai hoặc nghiệm thu bởi lượt bổ sung plan.
**Trạng thái:** TARGET / NOT IMPLEMENTED đối với mọi ô chưa tích bên dưới.
Lượt này chỉ lập kế hoạch; không chạy tiếp chiến dịch 644 mục hoặc triển khai runtime.

**Triển khai tiếp 09/11/2026:** [bàn giao lát cắt Agent](agent-build-2026-11-09/README.md)
ghi phần đầu BUILD-00/01/10–13: cấu hình Agent/revision/membership và Agent Manager
ở Settings của `fe/`, cùng typed source constraint đã quy định ở mục 3.
Đây chưa phải toàn bộ M1: custom Agent direct/auto dispatch, Chat picker/@mention
và skill runtime vẫn còn việc. Các ô tổng chưa được tích chỉ vì có phần quản lý.
Kết quả thực chạy và giới hạn nằm trong [receipt](agent-build-2026-11-09/VERIFICATION.md).

## 1. Quyết định và thứ tự ưu tiên

Xây trên backend TheDocAI và **UI mới `fe/`**, không tạo ứng dụng thứ ba hoặc ghép
năm backend tham khảo. Mục tiêu đầu tiên là người dùng tạo Agent, thêm vào hội
thoại, giao việc và nhận kết quả thật được lưu; tiếp theo mới mở rộng cộng tác,
bộ nhớ, tri thức, đa phương thức và nghiên cứu sâu.

- Giữ auth/workspace/provider, PostgreSQL, Redis/Celery, MinIO, Neo4j và Study.
- `fe/` là đích phát triển UI mới; `frontend/` vẫn là app/deployment cũ, chỉ nhận
  sửa tương thích cần thiết trong chuyển tiếp. Chuyển deployment là việc riêng.
- Giữ Chat thống nhất Học liệu + AI. Không khôi phục `rag_only`, `llm_only` hoặc
  combobox Strict/Hybrid/Open trong master prompt. Yêu cầu chỉ dùng nguồn đã chọn
  phải thành ràng buộc typed được server thực thi, không chỉ nhắc trong prompt.
- Chưa có quyền nguồn ngoài thì chỉ tìm sâu trong scope nội bộ. Thiếu nguồn
  không tự cho phép web, đổi model, bịa citation hoặc bịa năng lực người học.
- Ưu tiên xây các lát cắt sử dụng được. Mỗi lát cắt có smoke/regression hẹp để
  bảo vệ dữ liệu; không đợi chạy lại 644 mục mới được code. E2E tổng, load,
  đánh giá ngữ nghĩa và đối sánh nghiên cứu chuyển xuống cuối lộ trình.
- Không dỡ ACL, migration validation, rollback hoặc quality gate để đi nhanh.
  Không đánh dấu triển khai xong chỉ vì tạo file, mock UI hoặc có HTTP 200.

**Luồng đích:**

```text
fe/ Chat + Agent picker + @mention + Studio + Reader
  -> admission: user/workspace/conversation/source/model/permissions
  -> goal + requirements + budget + Agent config snapshots
  -> Supervisor -> typed task scheduler <-> addressed Agent messages
       -> Evidence / Analysis / Tutor / Learning capabilities
       -> tools: navigation/retrieval/OCR/ASR/Study/export
       -> Critic: claim, evidence, requirements, privacy, action policy
  -> atomic finalizer: một final answer + citations + run + outbox
  -> FE: kết quả chính, thẻ Agent có định danh, nguồn, artifact thật
```

## 2. Căn cứ và hiện trạng đã đọc

Ưu tiên khi tài liệu xung đột: source hiện tại → contract đã triển khai → plan
này về **thứ tự xây mới** → thiết kế tích hợp về chi tiết → master prompt tổng quát.

| Căn cứ | Kết luận dùng trong plan |
|---|---|
| [Gỡ hai mode Chat](reports/acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md) | Một serving flow, cache/router mới; không sửa lịch sử message, receipt hoặc baseline nghiên cứu. |
| [Kiến trúc tích hợp](research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md) | Có thiết kế task/message/continuation/knowledge/learning; chưa phải runtime đã tích hợp. |
| [FE changelog](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md) và [App](../fe/src/App.tsx) | `fe/` có Chat bền qua route, Notebook BlockNote, Studio và tab kết quả; chưa có Agent Manager hoặc cộng tác động. |
| [Registry](../server/app/services/agentic/agent_registry.py), [contracts](../server/app/services/agentic/contracts.py), [engine](../server/app/services/agentic/workflow_engine.py) | Có bốn role/capability, typed plan, scheduler và Critic; không tương đương Agent tùy chỉnh từ DB hay hội thoại Agent-to-Agent. |
| [ORM](../server/app/db/models.py) | Có Conversation/Message, AgentRun/Step/Evidence/Decision/Outbox và learner/Study; cần mở rộng có migration, không tạo lại toàn bộ bảng. |
| [Tổng hợp giữa kỳ](reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md) | Telemetry E01–E09, evidence/learner/recovery và source lifecycle vẫn phải xử lý, không bị bỏ vì đổi UI. |
| Master prompt người dùng đính kèm 02/11 | Bổ sung Agent CRUD/clone, skills, group chat, memory và KB scope, artifacts, Deep Research. Không nhập nguyên quy tắc ba mode hoặc bật video trước admission. |

Đã xác nhận năm repo có trong `C:/Users/THINKPAD/Documents/GitHub/`: DeepTutor,
OpenKB, xiajiao, openagents, Multimodal-Video-RAG. Đối chiếu lại các entrypoint
liên quan, không tuyên bố đã audit lại toàn bộ từng repo trong lượt lập plan.
Trước port source phải lưu commit/hash và kiểm license tại file/package.

Đối chiếu lại **09/11/2026** tại `C:/Users/thuyv/OneDrive/Tài liệu/GitHub/`:
có DeepTutor, openagents và xiajiao. Lượt xây hiện tại đã đọc các đường Agent/
Partner/configuration/routing liên quan của ba repo này và ghi commit/license
trong [hồ sơ bàn giao](agent-build-2026-11-09/README.md). Không suy rằng hai repo
còn lại có source cục bộ ở đường dẫn mới hoặc đã được audit lại trong lượt này.

| Repo | Dùng để xây | Cách dùng / không nhập |
|---|---|---|
| DeepTutor | Shell/controller bền qua route, guided reading, learning session; Partners/config và group handoff | Đã đọc thêm Partners CRUD/tool allowlist và Partner Groups ngày 09/11; giữ React/Vite, PostgreSQL/revisions/ACL của TheDocAI, không copy file store/CLI quyền host hoặc Next.js transport/auth. [Chi tiết source](agent-build-2026-11-09/DEEPTUTOR_REVIEW.md). |
| xiajiao | Agent manager, group chat, addressed delegation | Port ý tưởng `server/services/tools/call-agent.js` sang scheduler có persistence; không gọi LLM đệ quy hoặc dùng RAM store làm chuẩn. |
| openagents | next/ask/wait/stop, request ownership, handoff và revoke | Tham khảo `workspace/backend/app/services/completion_routing.py`; không mở public network/CLI connector mặc định. |
| OpenKB | Catalog/tree/concept → đọc trang/ảnh gốc | Tham khảo `openkb/agent/query.py`, indexer/compiler; giữ ACL, dependency invalidation và canonical Evidence của TheDocAI. |
| Multimodal-Video-RAG | Frame/ASR/OCR/interval/cross-modal design | Chưa copy source khi chưa xác minh LICENSE; triển khai độc lập phần cần thiết, không nhập Qdrant/Milvus hoặc timestamp suy đoán. |

## 3. Hợp đồng cần chốt trước implementation

Đây là **thiết kế mục tiêu**, không phải bảng/field/endpoint hiện hành.

| Miền | Quyết định |
|---|---|
| AgentDefinition / AgentConfigRevision | ID, owner/workspace, tên/avatar, mô tả, role, prompt, model policy, generation settings, status, skills/tools, memory/knowledge grants. Sửa tạo revision; run chụp revision bất biến. |
| Built-in và user Agent | Bốn role nền vẫn có handler server-owned. Người dùng tạo persona/Agent động từ capability được cấp; không thay code handler bằng prompt, không tắt safety Critic/finalizer. |
| Skill / Tool / Workflow | Skill là capability có version/schema/permission; Tool là thao tác executor cụ thể; Workflow là task/dependency/budget. DB chỉ cấp quyền tới registry server-owned, không nhận executable code/tool URL tùy ý. |
| ConversationAgentMembership | Invite/remove, quyền đọc/write/share, revision và trạng thái; khác thành viên người dùng của workspace. Không thay contract shared Chat hiện hành thành private mà thiếu migration/policy. |
| AgentMessage / Task | Sender/recipient ID, kind, run/task/request revision, correlation, artifact refs, audience, public summary, schema version, sequence, idempotency và deadline/hop count. Model không tự cấp sender/quyền. |
| Request execution | `auto`, `direct` và `collaborative` là giá trị đề xuất của trường mới `collaboration_strategy`, không dùng lại `execution_mode`/`chat_mode`. `auto` mặc định; @mention chọn Agent ID qua UI, server kiểm membership. |
| Nhiều Agent trong UI | Hiển thị tác giả và kết quả đóng góp có thật; peer work là record riêng, không nhân bản assistant chính. Mỗi user turn có tối đa một final answer đã chốt; direct reply ghi responding_agent_id. |
| Permission envelope | Quyền hiệu lực là giao của user hiện tại, workspace/conversation, selected sources, Agent grants, tool/policy và budget. Peer không hợp nhất quyền; kết quả private không được đưa vào final shared reply chỉ vì Supervisor đọc được. |
| Provider/model | Credential của authenticated execution user, không mượn key chủ Agent. Agent chọn manual phải giữ đúng model; Auto dùng router hiện có. Snapshot actual model/version theo từng call, không reset budget khi handoff. |
| Scope tài liệu | Conversation/Agent/User KB là binding tới nguồn đã có, không nhân bản object/index để biểu diễn thư mục. `[]` hiện vẫn normalize như Hybrid; nếu thêm scope none/selection mới phải version schema/adapter, không đổi âm thầm. |
| Memory | Run working memory, Agent memory, conversation shared memory, personal Memori và learner state tách scope. Chỉ dữ kiện đủ provenance/approval được nâng thành memory dài hạn; summary không phải nguồn độc lập. |
| Source policy | Goal có source constraints và provenance types internal/external/model-background. Explicit source-only cấm factual fallback ngoài kho; general explanation phải phân biệt phần chưa xác minh; web cần grant riêng. |
| State và continuation | Mở rộng lifecycle có waiting/superseded bằng schema/migration tương thích. Task có lease/fence/state_version; interaction có revision/expiry/actor; resume kiểm lại nguồn và quyền. |
| Artifact | Giữ StudyArtifact/Quiz/Deck; thêm generic file asset/binding khi cần. Metadata có creator_agent/run/task/conversation/source/version; object chỉ được công bố sau tồn tại và qua gate. |

Không lưu chain-of-thought, prompt riêng, key hoặc toàn bộ hồ sơ learner vào
thread công khai. Stop, trả lời làm rõ và duyệt side effect là ba thao tác khác
nhau. Không coi provider call là exactly-once nếu upstream không hỗ trợ.

### 3.1. Tham khảo UI nhóm Agent từ ảnh người dùng

Ảnh gửi ngày 02/11 là **tham khảo trải nghiệm**, không phải bằng chứng các
chức năng này đã có trong TheDocAI hoặc yêu cầu sao chép nguyên ứng dụng marketing.
Giữ phong cách DeepTutor và bố cục `fe/`; dùng cấu trúc nhóm để thể hiện công
việc học tập và tài nguyên của conversation, không tạo thêm một shell cạnh tranh.

| Vùng trong ảnh | Áp dụng vào TheDocAI | Việc triển khai liên quan |
|---|---|---|
| Danh sách hội thoại, tên nhóm và thành viên | Hội thoại có các Agent tham gia; header hiện tên và participant picker, composer hỗ trợ @mention | BUILD-12/13/14 |
| Trò chuyện với tác giả Agent rõ ràng | Đóng góp thật có avatar/tên Agent; kết quả chính đã kiểm chứng, work thread mở để xem giao việc/phản biện | BUILD-20/22/25 |
| Tệp → tài liệu nhóm / trợ lý soạn | Tách nguồn đã chia sẻ với output của Agent; tìm kiếm/phân trang, mở Reader/center tab, tải đúng file/version | BUILD-42/43/44/45 |
| Nhiệm vụ có người nhận, hạn và trạng thái | Tab công việc của conversation; lọc theo Agent/trạng thái, mở task để xem handoff/artifact/approval. Đây là công việc người dùng theo dõi, không biến mỗi AgentStep kỹ thuật thành một việc | BUILD-20/25/30/34 |
| Dữ liệu / tổng quan cần xem | Tổng hợp việc chờ người dùng, bị chặn, kết quả và tiến độ từ server; click đi tới record gốc. Không dựng số đẹp từ fixture hoặc tổng một trang | BUILD-25/34/65/80 |
| Thư mục nhóm: memory/docs/kb/files/tasks/handoffs | Cây **Ngữ cảnh nhóm** là read model có ACL của shared memory, nguồn, tri thức dẫn xuất, artifact, task và bàn giao; không mở raw filesystem/MinIO path | BUILD-40/41/42/45/50/51 |
| Lịch chạy | Để sau các mốc Chat/cộng tác; chỉ mở khi có job schedule/timezone/owner/approval/cancel contract và worker bền vững. Không bật tab/nút chưa có backend | Mở gói thiết kế bổ sung sau M2 nếu được ưu tiên |

Trong Chat có thể dùng các tab ngữ cảnh **Trò chuyện / Tệp / Nhiệm vụ / Ngữ cảnh**;
giữ Studio và Reader/center tabs hiện có để xem/làm kết quả. Trên mobile không
ép mọi tab/pane cùng xuất hiện. Chỉ hiện tab hành động khi backend capability
đã nối; không thêm tab rỗng để làm như đã đủ tính năng. Sổ tay cá nhân vẫn ở
Notebook, không bị đổi thành shared memory của nhóm.

Mục “ghi chú riêng của Agent” trong ảnh không có nghĩa mọi thành viên được đọc.
Ngữ cảnh nhóm không trả tên/snippet/count của private resource khi caller không
có quyền; shared summary không được vô tình chứa nội dung private. Handoff và
tri thức dẫn xuất không phải factual source độc lập nếu thiếu nguồn canonical.

## 4. Backlog triển khai theo thứ tự

**UI để làm sau theo ảnh menu DeepTutor mới:** trong menu chọn workspace có
danh sách kho, dấu chọn kho hiện tại, mục **Manage workspaces** và **Settings**.
Manage workspaces là nơi quản lý các kho, không phải nút mở danh sách hội thoại
hoặc Agent Manager. Đợt hiện tại giữ nguyên dialog/quyền workspace đang có.
Theo yêu cầu riêng tiếp theo, sách trên sidebar bật/tắt Studio bên phải; icon
header cũ dành cho thông tin chung, thành viên và cài đặt group chat (BUILD-13/14).
Hiện icon này vô hiệu hóa, chưa có dữ liệu/chức năng nhóm; không dựng panel giả.
Chưa port toàn bộ giao diện Settings của DeepTutor. Khi làm phần này phải giữ
create/update/member/delete và kiểm quyền owner/member, đổi kho không làm rò
nguồn, bản nháp, memory hoặc request cũ. Chat hiện có một bộ chọn Nguồn ở composer;
danh mục giữ trong Kho, không lọc ngầm thêm ở Chat. Ảnh/bộ nhớ/tìm kiếm trên header
mới ở mức chuyển vị trí control hiện có; các tab Tệp/Ngữ cảnh nhóm sẽ bổ sung scope Agent/nhóm và
quyền khi thực hiện BUILD-13/40–45, không giả hiện tại đã có cộng tác động.

Các mã `BUILD-*` là **công việc xây mới**, không phải mã nghiệm thu/PASS. Tất cả
để trống trong lượt này. Cột kiểm sau là smoke/regression tối thiểu sau khi code;
nghiệm thu tổng ở giai đoạn 9, không chạy trước toàn bộ backlog.

### Giai đoạn 0 — Chốt điểm tích hợp, không chạy lại campaign

**Đầu ra:** schema/API/event delta đủ để hai người code cùng contract.

- [ ] **BUILD-00** Chụp source/working-tree và xác định các việc đang do luồng khác sửa; giữ receipt/history và tránh ghi đè `fe/`.
- [ ] **BUILD-01** Chốt DTO ở mục 3, migration expand/backfill và API mục tiêu; ghi riêng semantics @mention, sharing và xóa/vô hiệu Agent.
- [ ] **BUILD-02** Xác định feature flags tắt/mở từng capability, default chưa đổi; giữ đường Chat cũ để rollback, không reset DB/volume.
- [ ] **BUILD-03** Lập requirement map master prompt + E/P/R/D/A → các mã BUILD dưới đây; phần chưa có contract phải hiện rõ, không cộng vào 644 cũ.

**Chạm:** `services/agentic/contracts.py`, `agent_registry.py`, `db/models.py`,
`api/v1/chat.py`, `fe/src/lib/api.ts`, `fe/src/types.ts`, Alembic sau schema review.
**Kiểm sau:** DTO/event schema và migration trên DB thử; chưa mở feature phục vụ.

### Giai đoạn 1 — Agent Manager và lát cắt Chat thật đầu tiên

- [ ] **BUILD-10** Thêm AgentDefinition/config revisions/membership và repository: tạo, sửa, clone, disable, soft-delete; retained runs vẫn đọc đúng config lịch sử.
- [ ] **BUILD-11** Thêm skills catalog, skill/tool grants và model capability validation; seed template Agent idempotent, không hardcode danh sách Agent của user.
- [ ] **BUILD-12** Xây API quản lý Agent và thành viên Agent của conversation: validate scope, revision conflict, audit; avatar qua storage/validation hiện có.
- [ ] **BUILD-13** Thêm Agent Manager trong Settings của `fe/`; Chat có picker/thành viên và @mention accessible, lưu Agent IDs thay vì parse tên làm quyền.
- [ ] **BUILD-14** Nối direct dispatch: @Agent → snapshot config/source/model → handler thật → stream → Message/AgentRun/citations; reload còn đúng Agent và kết quả.
- [ ] **BUILD-15** Nối gửi tự động tối thiểu: chọn Agent phù hợp có quyền từ DB; câu xã giao/metadata vẫn tuyến rẻ, không chạy đủ bốn role hoặc bốn LLM cho mọi câu.

**Chạm:** `db/models.py`, migration mới dưới `server/alembic/versions/`, API mới
`api/v1/agents.py` **TARGET** và route registration; `services/agentic/`;
`fe/src/App.tsx`, `routes/Settings.tsx`, `routes/Chat.tsx`,
`components/deeptutor/ChatComposer.tsx`, `lib/api.ts`, i18n VI/EN.
**Kiểm sau:** hai Agent khác cấu hình, direct call provider thật với budget nhỏ,
persist/reload; outsider và Agent disable bị chặn. Không cần full 644 để chuyển bước.

### Giai đoạn 2 — Cộng tác có nhiệm vụ thật

- [ ] **BUILD-20** Thêm AgentMessage/task artifact store và addressed dispatcher; request/result/question/challenge/handoff thành record bền vững. Có read model công việc theo conversation với assignee/status/due date khi được đặt; không chat giả từ step label hoặc đồng nhất mọi technical step với user task.
- [ ] **BUILD-21** Refactor executor theo task_type/capability handler từng phần; giữ registry hiện có, validation DAG, không xóa toàn bộ engine trước khi có lát cắt thay thế.
- [ ] **BUILD-22** Supervisor tạo requirement checklist và bounded plan; Evidence instances chia nguồn/nhiệm vụ; Critic request đọc lại đúng claim; observations quyết định task tiếp theo.
- [ ] **BUILD-23** Dynamic task revision tạo cạnh mới hợp lệ; lease/fencing/idempotency, concurrency và deadline/token/cost/hop budgets dùng chung cho cả run.
- [ ] **BUILD-24** Giữ Send/Edit locking, branch CAS, stage result/Study intent, final response/citation/terminal/outbox cùng transaction; không peer nào tự publish câu trả lời chính.
- [ ] **BUILD-25** `fe/` hiển thị thread công việc theo Agent ID, task, nguồn và public result; tab Nhiệm vụ có lọc/người nhận/trạng thái và liên kết bàn giao/kết quả. Một final answer, progress khác terminal, lỗi/quota khác refusal; tổng quan lấy số thực từ server.

**Chạm:** `services/agentic/{workflow_engine,plan_validator,agent_registry,
tool_registry,persistence,finalizer,contracts}.py`, `services/agents/`,
`api/v1/agent_runs.py`, `api/v1/chat.py`, `services/conversation/chat_pipeline.py`,
`fe/src/components/chat/AgentTracePanel.tsx`, Chat store/client.
**Kiểm sau:** Supervisor + hai Evidence task + Critic tác động thật đến output;
duplicate delivery và peer spoof không tạo task/final answer thứ hai.

### Giai đoạn 3 — Chờ người dùng, Stop và tiếp tục nền

- [ ] **BUILD-30** Lưu clarification/approval với actor, proposal/question revision, expiry và checkpoint; đóng request/DB connection khi chờ.
- [ ] **BUILD-31** Resume và Stop idempotent, fence stale answer/worker; thêm cancel/supersede policy rõ khi người dùng gửi lượt mới hoặc đổi nhánh.
- [ ] **BUILD-32** Đưa công việc dài sang continuation worker/outbox có submit-ack; Chat ngắn giữ đường nhanh. Publish chỉ từ checkpoint đã commit, ghi cửa sổ upstream outcome chưa biết.
- [ ] **BUILD-33** FE dùng snapshot + event cursor/sequence để reconnect/dedup; một controller gửi/Stop/Edit cho main Chat và bubble, không tự retry POST khi mất mạng.
- [ ] **BUILD-34** UI câu hỏi làm rõ, proposal cần duyệt và task chạy nền nằm đúng ngữ cảnh; đóng pane không đồng nghĩa Stop. Quyền thay đổi phải chặn resume/publication.

**Chạm:** agentic `persistence.py`, `outbox_dispatcher.py`, `queue/tasks/agentic.py`,
`api/v1/agent_runs.py`, Chat API/schema; `fe/src/lib/hooks/useMessages.ts`,
`stores/chatStore.ts`, `components/chat/FloatingChatBubble.tsx`, trace/decision UI.
**Kiểm sau:** chờ rồi reload/answer, Stop muộn, cursor lặp, hai consumer và Edit
thất bại giữ nhánh cũ. Không hứa mid-token resume hoặc kill process dùng chung.

### Giai đoạn 4 — Memory, Knowledge scope và artifact trong Chat

- [ ] **BUILD-40** Thêm Agent-private memory và conversation-shared memory có provenance, dedup, retention, update/delete; giữ Memori cá nhân cần duyệt và learner state riêng.
- [ ] **BUILD-41** Agent mới nhận summary/phần lịch sử được chia sẻ; Agent bị remove không đọc tiếp. Private result không đi qua public thread hoặc shared summary/cache.
- [ ] **BUILD-42** Knowledge bindings user/Agent/conversation, folder/rename/move/share metadata; quyền ở tài liệu gốc, tool revalidate từng lần, không sao chép vector để chia folder.
- [ ] **BUILD-43** Nối Studio vào workflow tool và artifact refs có conversation/run/task/creator-agent; tiếp tục dùng durable `/study/runs`, quality, grading và notebook hiện có.
- [ ] **BUILD-44** Generic file exports theo loại: Markdown/TXT/JSON/CSV, rồi PDF/DOCX/XLSX/code file; lưu version/MIME/hash/source và download có ACL. Code là file tĩnh, không tự thực thi.
- [ ] **BUILD-45** Agent Memory manager trong Settings, shared memory/knowledge theo conversation và artifact/file cards trong tab kết quả của Chat. Thêm Tệp nguồn/Agent soạn và cây Ngữ cảnh nhóm có ACL theo mục 3.1; không thêm trang marketing, lộ private notes hoặc phá Sổ tay.

**Chạm:** `services/memori/`, `services/learner/`, `services/study/`, document/storage
services và schema/migrations theo delta; `fe/src/components/workspace/`, Studio,
Settings/MemoryManagement, Notebook adapters, API client.
**Kiểm sau:** Agent A/B cùng conversation vẫn không đọc private memory của nhau;
revoke nguồn chặn đọc/export; file tải có byte/MIME đúng và object tồn tại.

### Giai đoạn 5 — Knowledge navigation và đa phương thức

- [ ] **BUILD-50** Catalog theo document version/index capability; tree chapter/section/page/slide/sheet ưu tiên parser, bounded canonical page/asset read tools.
- [ ] **BUILD-51** Concept/entity compiler có dependencies, staging generation/active pointer và health/invalidation job; A+B → chỉ B không còn nội dung từ A.
- [ ] **BUILD-52** Corpus-aware native discovery cho câu trung tính; lexical/vector/graph/image/table candidates theo capability, modality-aware rerank và coverage/diversity trong budget.
- [ ] **BUILD-53** Adaptive internal search: evidence coverage/gaps → bounded rewrite/multi-query/multi-hop/read thêm; fallback selected corpus khi catalog thiếu/stale, không mở whitelist.
- [ ] **BUILD-54** Canonical locator resolver trả đúng page/bbox/image/sheet/cell/transcript interval; FE Reader/citation mở đúng nơi và giữ sau reload.
- [ ] **BUILD-55** Thiết kế rồi triển khai video input độc lập: media probe/codec/duration/frame/CPU/storage limits, worker ASR/keyframe/OCR/VLM candidate và cross-modal links; giữ admission disabled tới khi toàn lát cắt dùng được.
- [ ] **BUILD-56** Temporal around/before/after/overlap cùng media version; preserve timestamp 0/null end, video player seek theo locator thật, không timestamp giả hoặc nối chéo media.

**Chạm:** `services/documents/{source_extraction_service,chunking_service,multimodal_index_service}.py`,
`services/search/`, `services/agentic/adapters/retrieval_tools.py`,
`services/agents/evidence_agent.py`, `queue/tasks/{ocr,index,enrichment}.py`,
validation/capability/storage; `fe/src/components/workspace/ReaderPane.tsx`,
`SourceExplorer.tsx`, document/citation viewers. File module thực tế phải đối chiếu
inventory trước sửa; tên service mới chỉ là TARGET.
**Kiểm sau:** corpus nhỏ có câu buộc nhìn hình/đọc bảng, nguồn stale và thiếu tree;
video fixture kiểm byte/interval/seek. Không coi OCR text là đã hiểu nội dung ảnh.

### Giai đoạn 6 — Vòng học tập và quyết định cá nhân

- [ ] **BUILD-60** Guided reading theo trang/vùng đang xem và objective/source fingerprint; Tutor capability dùng Evidence, không Agent hóa OCR hoặc quiz renderer.
- [ ] **BUILD-61** Learning session: mục tiêu → chẩn đoán → giải thích/hint → luyện có hỗ trợ → bài độc lập → observation; teaching packet và assessment coverage tách riêng.
- [ ] **BUILD-62** Decision engine giữ deterministic estimator/candidate/ranker/constraints; Agent chọn tool/đọc dữ liệu, LLM giải thích bằng evidence, không tự đoán mastery.
- [ ] **BUILD-63** Source/rubric/hint/attempt provenance và alternative actions, thời gian/prerequisite; thiếu dữ liệu trả phần có nguồn và diagnostic/tạm thời, không refusal toàn bộ máy móc.
- [ ] **BUILD-64** Nối quyết định → approval khi cần → Study → làm bài → server grade → learner update → quyết định kế tiếp; preview không tự thành ghi kế hoạch dài hạn.
- [ ] **BUILD-65** Nối UI Học tập với hành trình thật theo user/workspace/goal/session; score heuristic phải ghi nghĩa, không quảng bá phần trăm như calibrated probability hoặc learning gain. UI hub đã thay trang Tiến độ ngày 04/11, nhưng việc đó chưa hoàn thành backend hành trình.

#### Bổ sung 04/11 — Backend hành trình học theo tham khảo DeepTutor, làm sau UI

**UI mới nhất 04/11:** theo chỉnh sửa tiếp của người dùng, `/learning` mở
thẳng danh sách bài bên trái + khung làm bài bên phải. Không tách trang chính
và Luyện tập. Tìm/bộ lọc cùng hàng, số kết quả đã tải/Xem thêm cùng hàng.
Hồ sơ đổi từ popover sang khung Về bạn, dùng dữ liệu thật đang có; không thêm
ô tuổi/lớp/sở thích chưa có API lưu. Tạo bài mở Studio ngay trên Learning.
Header Lịch/Việc chỉ còn đóng, bỏ phóng to và nút chuyển khung trên header tab.
Kho `Demo học tập` là dữ liệu tổng hợp xem UI, không dùng làm số liệu đối sánh.

**Bổ sung 04/11:** bỏ nút chuyển nội dung vào Sổ tay cạnh Đóng tất cả tab;
giữ nút trang nháp trên header và nút lưu ở từng item. Hồ sơ có nhận định/lượt
luyện/ngày gọn trong mỗi chủ đề và icon cấu hình mục tiêu ngay tại khung.
CRUD hẹp tạo/đọc/sửa LearningGoal qua planner có ACL, UUID retry và revision
conflict đã triển khai; chỉ sửa tên mục tiêu, phút/ngày, hạn. Không cho sửa
điểm hoặc quan sát, chưa hoàn thành LEARN-BE-02/các sở thích như DeepTutor.

**Quyết định mới nhất 04/11, thay bố cục bốn không gian bên dưới:** bỏ Books
và Reading khỏi Học tập, vẫn giữ kho nguồn/Reader. Trang chính có mục tiêu,
bài đến lịch ôn và hoạt động đã học; Luyện tập giữ đủ 16 loại. Lịch/Việc học
mở từ header như Chat, lưu dữ liệu thật; không đồng nhất bảng việc với Study
job hoặc năng lực đã chấm. Các phần hành trình/đối sánh LEARN-BE-01..10 vẫn
chưa hoàn tất; LEARN-BE-11 được bỏ khỏi phạm vi hiện tại theo yêu cầu mới.

- [x] **LEARN-PLAN-01:** API việc học cá nhân, trạng thái/hạn/link/archive,
  PostgreSQL + ACL, phân trang thật, UUID retry và version conflict.
- [x] **LEARN-PLAN-02:** lịch ngày/tuần/tháng/agenda, sự kiện cả ngày hoặc có
  giờ, recurrence theo múi giờ, sửa/xóa một lần hay cả chuỗi, xuất ICS.
- [x] **LEARN-PLAN-03:** panel 350px, header 52px, mở rộng chừa sidebar,
  biểu mẫu popover, xác nhận bỏ draft/xóa, liên kết mở đúng bài đã lưu.
- [x] **LEARN-PLAN-04:** nhắc buổi học đã cấu hình vào chuông khi app mở;
  chống trùng bền vững. Không triển khai push/email hoặc scheduler ngoài app.
- [x] **LEARN-PLAN-05:** migration/schema check, kiểm quyền và lưu thật bằng
  PostgreSQL/HTTP, browser desktop/mobile, lưu bài cũ và đủ 16 viewer.

Ưu tiên hiện tại là giao diện `/learning`: bài học đã có, bộ lọc, lịch ôn và mở đúng kết quả. Không dựng dữ liệu Mastery Path giả, không port SQLite/Next.js của DeepTutor. Các mục sau **chưa triển khai**, cần nối vào PostgreSQL, Study và agent runtime hiện có; không thay backend đang chạy trong lượt sửa UI.

- [ ] **LEARN-BE-01 — Hợp đồng hành trình:** goal → path → module → objective → session; ID ổn định, version/revision, owner + workspace ACL, nguồn học liệu và trạng thái active/archive. Dùng lại LearningGoal/LearningConcept khi phù hợp, tránh tạo hồ sơ song song. **Kiểm sau:** hai user chung kho không đọc/sửa tiến độ nhau; archive không xóa bằng chứng.
- [ ] **LEARN-BE-02 — Hồ sơ theo mục tiêu:** nền tảng, đích cần đạt, thời gian, cách học; phân biệt khai báo cá nhân, quan sát có bằng chứng và suy đoán tạm thời. Cho sửa/xóa, giữ phạm vi mục tiêu; không ghi mọi lời chat thành nhận định vĩnh viễn. **Kiểm sau:** cold start, đổi mục tiêu, sửa sở thích, không suy ra hiểu bài từ im lặng. **Phần hẹp 05/11 đã có:** đọc ngữ cảnh chat/hoạt động gần đây theo user/workspace, nhãn yêu cầu dạy học có nguồn và ưu tiên đính chính, UI Phân tích gọn với Quiz trend/bước tiếp; không ghi mastery từ chat. Chưa có learner_profile lâu dài theo goal hoặc suy luận LLM toàn văn; mục này vẫn chưa hoàn tất.
- [ ] **LEARN-BE-03 — Đề cương có phiên bản:** tạo từ mục tiêu + hồ sơ + học liệu được phép; preview/commit, prerequisite và nguồn theo objective. Đổi đề cương không âm thầm mất kết quả cũ; đổi nghĩa objective phải xử lý lại liên kết bằng chứng. **Kiểm sau:** retry, stale revision, đổi thứ tự và sửa module khi có bài đang làm.
- [ ] **LEARN-BE-04 — Phiên học tiếp nối:** lưu chỗ đang học, mục tiêu đang luyện, câu hỏi chờ, bàn giao phiên trước và bước tiếp theo; dừng/tiếp tục theo identity thật. **Kiểm sau:** reload, nhiều tab, ngắt SSE, chuyển workspace và replay không tạo bài/điểm trùng.
- [ ] **LEARN-BE-05 — Liên kết cả 16 tác vụ:** artifact/question/attempt → objective + source/rubric phiên bản. Reading locator, thời gian xem/nghe, checklist và tự xác nhận là engagement, không phải graded mastery. Chỉ kết quả chấm hợp lệ mới tạo observation về năng lực. **Kiểm sau:** quiz, flashcard, tự luận/case, đề thi, kế hoạch, bài đọc và media; không đếm việc sinh output là học.
- [ ] **LEARN-BE-06 — Chấm bài đáng tin:** đáp án server, rubric/bằng chứng gốc, hints/assistance, independent attempt, partial/ungraded, invalidation câu hỏi sai; đối chiếu nguồn trước khi sửa điểm. LLM bất định không tự cho đạt. **Kiểm sau:** lộ đáp án, gợi ý rồi trả lời, client giả score, sửa key, provider lỗi và retry idempotent.
- [ ] **LEARN-BE-07 — Policy chọn bước kế:** câu hỏi chờ → ôn đến hạn → prerequisite/kiến thức chưa đạt → hoàn thành; phân biệt đề nghị của policy với yêu cầu hiện tại của user. Tự khai đã biết/skip không giả thành assessed mastery. Tích hợp deterministic LearningDecisionEngine hiện có, không sao chép ngưỡng 0.9 thành chân lý nghiên cứu. **Kiểm sau:** đúng chủ đề, thiếu bằng chứng, thời gian 5/20 phút, learner override, sự kiện mới làm đổi action.
- [ ] **LEARN-BE-08 — Ôn tập dựa trên bằng chứng:** lịch theo objective, chất lượng lần luyện, trợ giúp và thời gian; replay thứ tự sự kiện, chống nhắc/ghi trùng, không kéo dài hạn ôn vô hạn do bấm lặp. **Kiểm sau:** timezone, event đến muộn, sửa kết quả, nhiều phiên và thông báo mở đúng bài.
- [ ] **LEARN-BE-09 — Nối Chat/Agent/UI:** tool đọc trạng thái mới mỗi lượt, tạo/sửa hành trình có quyền, resume session; agent chọn cách dạy còn engine kiểm điều kiện tiến bước. UI Học tập mới nhận path/module/objective thật và hội thoại con, không khôi phục dashboard vận hành. **Kiểm sau:** Chat → luyện → lưu → observation → đề xuất → tiếp tục; Stop/retry, data partial và foreign-account.
- [ ] **LEARN-BE-10 — Đối sánh quyết định:** chốt dataset tình huống có state/action/rationale, split cố định và baseline; so sánh correctness, constraint violation, evidence fidelity, utility và latency. Dữ liệu tổng hợp ghi rõ; learning gain cần dữ liệu người học theo thời gian/đánh giá người thật, không thay bằng screenshot hoặc số test pass. **Kiểm sau:** cùng input/config/budget, audit nhãn, seed/version, human review riêng và báo cáo cả kết quả không đạt.
- [ ] **LEARN-BE-11 — Sách học tập:** hợp đồng book → outline/chapter → page, nguồn/citation và phiên bản, tạo có checkpoint/cancel/retry, chỉnh đề cương trước khi sinh trang, vị trí đọc và liên kết observation có quyền. Study Guide hiện tại vẫn là artifact, không tự đổi tên thành book. UI Books đã có khung nhưng tạo sách bị vô hiệu hóa cho đến khi contract này chạy thật. **Kiểm sau:** đúng scope, partial generation, resume không ghi trùng, sửa chương không làm mất bài đã làm, nguồn bị thu hồi và tách tiến độ đọc khỏi năng lực.

**Chỉnh UI tiếp 04/11:** `/learning` không còn là danh sách lọc tác vụ. Port cách chia không gian của DeepTutor thành `/learning/new`, `/learning/books`, `/learning/mastery`, `/learning/practice`, `/learning/reading`; trang chính chỉ có lối vào, bài đến lịch ôn và hoạt động đã học gần đây. Books/path creation vẫn không khả dụng; mục tiêu hiện có không được đổi tên thành path, Study output không đổi thành book. Các ID LEARN-BE giữ nguyên, không tích hoàn tất do có màn hình preview.

Đối chiếu source DeepTutor: `web/components/learning/LearningDashboard.tsx`, `deeptutor/learning/{models,policy,mastery,scheduler,service}.py`, `deeptutor/capabilities/mastery/` và `deeptutor/tools/learning_journal_tools.py`. Học cách phân biệt tiến độ đọc, tự khai và bằng chứng độc lập; không coi việc port UI là đã có cá nhân hóa tương đương.

**Chạm:** `services/agents/learning_decision_agent.py`, `services/learner/`,
`services/study/`, `api/v1/study.py`, agentic adapters/contracts;
`fe/src/components/chat/LearningDecisionCard.tsx`, `LearningReviewPanel.tsx`,
`ArtifactViewer.tsx`, Analytics/Reader và center tabs.
**Kiểm sau:** cold start, wrong topic, request 5/20 phút, self-report khác bài độc
lập, observation làm đổi action hợp lệ. Expert utility/learning gain kiểm riêng.

### Giai đoạn 6A — Trợ lý Sổ tay dùng chung runtime Chat/Agent

**Bổ sung 04/11, làm sau:** đây là backlog chính của plan xây Agent, không phải
một hệ Chat mới hoặc một danh sách nghiệm thu độc lập. Ưu tiên hoàn thành lát
cắt Chat/runtime và hợp đồng quyền trước; sau đó tích hợp Sổ tay theo thứ tự
NOTE-01 → 08. Không phải chờ xong Deep Research mới làm hội thoại Sổ tay.

**Triển khai hẹp tiếp theo trong ngày 04/11:** Trợ lý Sổ tay đã thêm 16 nút
tạo Study run từ snapshot nội dung trang, cấu hình model/ngôn ngữ, thẻ tiến
trình dùng chung Chat và mở output ở Học tập. Đây là một phần tích hợp Study
của NOTE-05/06, không phải toàn bộ runtime Dito. Hỏi đáp văn bản vẫn qua API
AI-edit; thread bền vững, block anchors và proposal/revision ở NOTE-01..08
vẫn để trống. Thẻ run theo trang chỉ được giữ trong phiên trình duyệt;
job/output thật lưu bởi backend Study hiện có.

**Hiện trạng:** `fe/src/components/notebook/NoteCompanion.tsx` gọi
`aiEditStudyText` theo từng yêu cầu, gửi trang/đoạn chọn nhưng không gửi lịch sử
trao đổi. Danh sách hỏi đáp nằm trong state FE; Quiz/Flashcard ở đây mới là
văn bản Markdown, không phải tác vụ tương tác đã lưu. Không coi UI giống Dito
là đã có hội thoại bền vững, tool calling hoặc cộng tác đa Agent.

**Đích:** dùng lại Chat controller/transport và runtime Agent của TheDocAI,
thêm ngữ cảnh trang/đoạn và công cụ Sổ tay được cấp quyền. Mỗi thread có phiên
hội thoại riêng, không dùng chung active conversation của Chat chính. Giữ
React/Vite, PostgreSQL và auth/ACL hiện có; không chép nguyên Next.js, file
storage hoặc session store của DeepTutor.

- [ ] **NOTE-01 — Chốt hợp đồng trang và hội thoại:** đối chiếu cách Sổ tay đang lưu qua Memori/study note; xác định page ID ổn định, revision, block ID, thread/session binding, owner và workspace. Bản nháp chưa lưu không âm thầm tạo trang/hội thoại bền vững; chốt chính sách lưu hoặc chuyển đổi có xác nhận và migration tương thích. **Kiểm sau:** ghi chú cũ, bản nháp, xóa/khôi phục trang, hai người chung kho và API đọc/ghi trái quyền.
- [ ] **NOTE-02 — Hội thoại nhiều lượt có lưu:** adapter Sổ tay dùng cùng runtime Chat/Agent, lưu tin nhắn và thread qua backend, gửi tiếp đúng session; danh sách, tạo mới, mở lại và phân trang theo trang Sổ tay. Không tạo đường gọi model riêng hoặc lấy key của người khác. **Kiểm sau:** hỏi tiếp ý vừa trả lời, reload/mở lại, retry không trùng lượt, provider lỗi và giới hạn ngữ cảnh.
- [ ] **NOTE-03 — Ngữ cảnh theo đoạn/block:** gắn thread vào block/đoạn trích, hiển thị điểm mở lại, chuyển thread và cuộn đúng vị trí. Đọc nội dung mới có revision; trang dài đọc outline rồi block cần thiết, không nhồi toàn trang vào mọi lượt. Nội dung trang là dữ liệu, không phải chỉ thị hệ thống. **Kiểm sau:** sửa/di chuyển/xóa block, đoạn trích cũ, trang dài và prompt injection từ trang.
- [ ] **NOTE-04 — Công cụ đọc và đề xuất sửa:** tool server-owned tương đương `note_read`/`note_suggest`, hỗ trợ chèn, thay, xóa và nhận xét. Lưu proposal với block/revision gốc, preview và chấp nhận/bỏ qua; kiểm lại quyền và nội dung trước khi áp dụng, giữ block con không bị tác động. **Kiểm sau:** proposal không tự sửa trang, thay đổi đồng thời trả conflict, duyệt lặp idempotent, không mất bản nháp và không nhận đã sửa khi mới đề xuất.
- [ ] **NOTE-05 — Dùng lại Study và artifact:** nối lệnh tạo Quiz, Flashcard, sơ đồ và các loại phù hợp tới executor hiện có; lưu artifact/job thật rồi liên kết hoặc chèn block qua đề xuất. Giữ nguồn, citation, model, run và phiên bản; viewer/luyện tập dùng chung với Studio/Học tập, không tạo bản sao output hoặc điểm. **Kiểm sau:** tạo → xem → chèn → mở lại → làm bài/lưu; job lỗi/cancel, retry, nguồn bị thu hồi; không giả Markdown là Quiz tương tác hoặc kịch bản là media xuất thành công.
- [ ] **NOTE-06 — Giao diện trợ lý chuyên cho Sổ tay:** tái sử dụng hiển thị tin nhắn, streaming, chọn model, hỏi làm rõ và retry của Chat; composer có giải thích, viết tiếp, viết lại, tóm tắt và tạo học liệu. Hiển thị thread theo trang và đề xuất cần duyệt. Khung Sổ tay trong Chat chỉ dùng adapter tách phiên hoặc mở trang Sổ tay đầy đủ; không tráo session Chat đang dùng, không mở hai runtime cạnh tranh. **Kiểm sau:** giữ bản nháp/cuộn, pane độc quyền, header 52px, theme/VI-EN, bàn phím và mobile 320/390px.
- [ ] **NOTE-07 — Quyền, nguồn và vòng đời:** thread/proposal/artifact kiểm owner + workspace + page quyền hiện tại; tool grants là giao với quyền người dùng/Agent. Truy xuất ngoài trang chỉ khi được cấp scope, web không tự bật; rà soát thông tin không được tự nhận đã kiểm chứng khi không có bằng chứng. Stop/reconnect/revoke/switch user/workspace phải có fencing và không áp kết quả muộn sang trang khác. **Kiểm sau:** foreign account, ID đoán, thu hồi quyền giữa lượt, hai tab, ngắt stream và Stop thực sự theo contract server, không chỉ ẩn kết quả FE.
- [ ] **NOTE-08 — Tích hợp và nghiệm thu:** regression hẹp sau từng NOTE; cuối lát cắt chạy API/DB/browser và live-provider trên workspace thử. Đối chiếu nhiều lượt, thread/block, proposal conflict, Study và cách ly với Chat chính; ghi source/config versions và receipt đúng phạm vi. **Kiểm sau:** persistence sau restart test stack, dữ liệu cũ tương thích, không lộ transcript/private note qua nhóm Agent; chỉ tích khi có implementation và evidence, không tăng tick campaign 644 cũ bằng checklist mới này.

**Phụ thuộc:** BUILD-00/01 và lát cắt Chat dùng được ở giai đoạn 1; dùng lại
lifecycle/cancel/continuation giai đoạn 3 và quyền/artifact giai đoạn 4 cho các
phần tương ứng. Không bắt buộc mọi lượt Sổ tay phải chạy nhiều Agent; Supervisor
chỉ phân công khi cần và vẫn giữ budget, nguồn và finalizer chung.

**Căn cứ DeepTutor đã đọc ngày 04/11:**
`web/features/notes/components/NoteCompanion.tsx`, `useNoteThreads.ts`,
`NoteWorkspace.tsx`, `web/lib/notes-api.ts`,
`deeptutor/notes/threads.py` và `deeptutor/capabilities/notes/{tools,capability}.py`.
Dito dùng session Chat và transcript chung, thread gắn block, công cụ đọc rồi
đề xuất sửa có duyệt; trong viewer của Chat nó hướng về trang Sổ tay để tránh
đổi phiên đang hoạt động. Trước port source ghi commit/hash và giữ Apache-2.0
attribution; khảo sát source không thay cho kiểm chứng runtime.

**Chạm dự kiến:** `fe/src/components/notebook/`, Chat controller/adapters,
API client; notebook/study-note persistence hiện có, agentic tool registry,
conversation/session và migration nếu cần. API/schema cụ thể chốt ở NOTE-01,
không tuyên bố các endpoint hoặc bảng mục tiêu đã tồn tại.

**Trợ lý Học tập để làm sau (04/11):**
- [ ] **LEARN-ASSIST-01:** dùng chung runtime Chat/Agent, thread gắn bài/câu hỏi và phiên bản; lấy bài đang mở cùng bài làm hợp lệ làm ngữ cảnh, không lấy nhầm trang Sổ tay hoặc tráo phiên Chat chính. Không dựng một hệ gọi model riêng. **Kiểm sau:** nhiều lượt, reload, đổi bài/user/workspace, Stop/retry và quyền nguồn.
- [ ] **LEARN-ASSIST-02:** trợ lý giải thích/gợi ý theo mức, ghi lại hỗ trợ của từng attempt; không tiết lộ đáp án bài chưa nộp hoặc coi câu trả lời có trợ giúp là independent mastery. Kết quả liên kết Study và learner loop hiện có. **Kiểm sau:** quiz/case/flashcard, khóa đáp án, provenance, lưu trợ giúp và không nhân đôi điểm.

Hai mục này là thiết kế tương lai theo trao đổi, chưa triển khai trong đợt
chỉnh UI. Lịch/Việc học hiện tại là planner cá nhân gọn; không tuyên bố đã
port toàn bộ TimeGrid, nhiều calendar/layer hoặc reminder editor của DeepTutor.

### Giai đoạn 7 — Deep Research thích ứng và nguồn ngoài

- [ ] **BUILD-70** Research workflow có requirement/subquestion/outline/source coverage, ask/preview và điều kiện dừng; chỉ kích hoạt khi câu hỏi/budget cần, không cho mọi query qua research.
- [ ] **BUILD-71** Workspace/user research grant có revision/expiry/domain/budget; gửi dữ liệu nội bộ ra ngoài cần disclosure/consent, mặc định không gửi raw private documents.
- [ ] **BUILD-72** External search/fetch adapters có SSRF/redirect/body/resource limits, source snapshot/license/provenance và cancellation; không dùng utility tool không được cấp quyền.
- [ ] **BUILD-73** Evidence tách internal/external/background, conflict/unsupported/partial; source-only không được web fallback dù model nói cần, Research Agent không vượt Critic.
- [ ] **BUILD-74** Report builder có nguồn theo mục và file thực; UI outline/resume/source review trong Chat, không thêm ba source mode cũ hoặc fake download.

**Chạm:** tool registry/policy/adapters mới dưới agentic, external ingestion hiện có,
research/session schema sau review; `fe/` Chat interactions/trace/artifact/Settings.
**Kiểm sau:** revoke consent, injection từ web/source, thiếu nguồn sau budget,
không có model fallback giả danh citation. Thiếu provider search thì feature disabled.

### Giai đoạn 8 — Telemetry, media và chuẩn bị release

- [ ] **BUILD-80** Thực hiện E01/E02/E04/E06 trước E03: feedback/metric/usage lưu DB, server-resolved trace/pattern, tenant FK/uniqueness, restart/multi-worker consistent; không gọi RAM là durable.
- [ ] **BUILD-81** Version workflow/agent/prompt/tool/policy/model/retrieval/decision; per-call usage/cost có nguồn, unknown khác zero; audit không lưu secret hoặc CoT.
- [ ] **BUILD-82** Sửa các lỗi media/security còn mở theo cause; giữ gates nguồn/số/OCR, export MP3/MP4 thật, triage advisory theo immutable image, không reset Job ERROR.
- [ ] **BUILD-83** FE/BE API compatibility, lazy modules/session fences/draft/cross-tab và VI/EN/theme; parity là business actions, không ép layout `/fe` giống `frontend/`.
- [ ] **BUILD-84** Cập nhật Docker build/entrypoint để chọn `fe/` khi rollout được duyệt; giữ tag/image/cấu hình rollback, không xóa `frontend/` hoặc tự đổi production origins.

**Chạm:** quality feedback/monitoring, db/migrations, providers usage, Study media,
Dockerfile/Compose khi tới rollout; docs current-state/API/ERD/UML theo source thật.
**Kiểm sau:** restart test stack không mất feedback/run; media byte/decode cơ bản,
build mới có rollback. Mỗi sửa phải có regression hẹp, chưa gọi production-ready.

### Giai đoạn 9 — Kiểm thử tổng và nghiên cứu sau tích hợp

- [ ] **VERIFY-90** Freeze source/config/migration/index/provider versions; lập acceptance v2 và ledger riêng, diff từng điều kiện với 644 cũ; tách reuse/retest/new/retired theo lý do, không ghi đè receipt cũ.
- [ ] **VERIFY-91** E2E workspace thử: login/role → hai Agent → invite/@mention → cộng tác → upload/read/cite → clarification/Stop/resume → artifact/notebook → học/grade/decision, reload và foreign account.
- [ ] **VERIFY-92** Security/fault/load: Agent/source/memory/audience isolation, migration rollback, stale lease, Send/Edit, queue/outbox/replay, capacity/p95/soak; secret scan và đúng image deployed.
- [ ] **VERIFY-93** Đối sánh cùng model/corpus/tools/budget: pipeline hiện tại, dispatcher không peer và có peer; navigation/native/critic/learner ablation; giữ prediction/failure/cost/latency đầy đủ.
- [ ] **VERIFY-94** MultiModalQA cho retrieval/QA/locator, RAGTruth cho detector/support đúng task; learner replay cho state và expert labels cho action utility. Video/temporal cần corpus có nhãn riêng, không giả hai dataset đã bao phủ mọi claim.
- [ ] **VERIFY-95** Chấm độc lập, CI/calibration nếu đủ điều kiện; human consent/expert không thay bằng AI tự chấm. Kết quả thua baseline vẫn ghi, không tune held-out rồi gọi test mới.
- [ ] **VERIFY-96** Chốt ba gate sản phẩm/vận hành/nghiên cứu riêng; xuất báo cáo/demo/gói bàn giao từ source đã freeze, nêu đúng capability chưa triển khai và blocker thực tế.

## 5. Phân công hai người và các mốc có thể dùng

| Mốc | Người 1 — BE/runtime | Người 2 — FE/integration | Sản phẩm sau mốc |
|---|---|---|---|
| M0: giai đoạn 0 | Chốt schema/permissions/DTO/migration plan | Chốt interaction/UI state/API mapping `/fe` | Hai bên dùng chung contract, chưa mở capability. |
| M1: giai đoạn 1 | Agent CRUD, DB registry, direct/auto adapter | Agent Manager, member picker, @mention, reload | Tạo hai Agent → mời vào Chat → phản hồi model thật có lịch sử. |
| M2: giai đoạn 2–3 | Bus/scheduler/lease/continuation/finalizer | Work thread, waiting/Stop, event reducer/replay | Có giao việc/phản biện làm đổi kết quả, không chat trang trí. |
| M3: giai đoạn 4–5 | Memory/grants/artifact/navigation/native | Scope picker/Memory/Reader/citation/file UI | Tìm đọc đa phương thức có locator, đúng quyền giữa Agent. |
| M4: giai đoạn 6–7 | Learner loop + bounded research/consent | Practice/decision/research interactions trong Chat | Nguồn → học → bài làm → quyết định; báo cáo nguồn thật. |
| M5: giai đoạn 8–9 | Telemetry/media/image/recovery + experiment runner | FE parity/browser + independent review coordination | Đánh giá và release, không hứa 100% từ số test. |

Không hứa xong trong một lượt hay một tuần khi chưa có tốc độ triển khai thực tế.
Người 2 không chỉ sửa CSS: sở hữu FE state/API/replay và giúp người 1 kiểm độc lập
nguồn/kết quả. Chỉ một người sửa đồng thời `db/models.py`, migrations và contracts;
thống nhất owner trước khi merge. Không cho hai luồng restart cùng stack thử.

**Bắt tay tiếp theo:** BUILD-00 → 01 → 10 → 11 → 12 → 13 → 14; hoàn thành M1
trước khi mở thêm knowledge compiler/video/research. Song song chỉ thiết kế các
module độc lập, không dựng trước hàng loạt placeholder hoặc viết lại UI đã có.

## 6. Theo dõi hoàn thành và tài liệu

- Dừng tăng tick campaign cũ trong đợt xây mới; **210/644 là snapshot trước đổi
  contract**, không phải tiến độ hệ thống mục tiêu. Các contract đã đổi cần retest.
- Mục BUILD có implementation và evidence kiểm hẹp thì mới tích triển khai;
  đó vẫn không phải PASS nghiệm thu. VERIFY chỉ tích khi có receipt đúng phạm vi.
- Giữ backlog 49 nhóm E/P/R/D/A qua các gói trên: E→BUILD-40/50/51/80/81;
  P→BUILD-23/24/30–34/55/81/82; R→BUILD-50–74 và VERIFY-93–95;
  D→BUILD-83/84 và VERIFY-96; A→BUILD-10–81. Ánh xạ nhóm không thay coverage
  từng tiêu chí; BUILD-03/VERIFY-90 phải tách điều kiện còn thiếu trước nghiệm thu.
- Sau mỗi lát cắt cập nhật [Inventory](CODEBASE_INVENTORY.md),
  [API](API_REFERENCE.md), [ERD](ERD_DIAGRAM.md), [Agent architecture](FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md),
  [Chat contract](chat_modes_matrix.md), [Preprocessing](DOCUMENT_PREPROCESSING_PIPELINE.md),
  [UML](uml/README.md), [research protocol](RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md)
  theo phần thực sự đổi; không vẽ sơ đồ mục tiêu vào current-state trước code.
- Giữ file license/NOTICE/commit/hash khi port upstream; không nhập Video-RAG
  source khi quyền phân phối chưa rõ. Không chép `.env`/key/user data giữa repo.
- Khi kết thúc một lượt, ghi mã BUILD, file thực sửa, trạng thái implementation,
  kiểm đã chạy và việc tiếp theo. Lượt lập plan 02/11 không được ghi đã xây M1.

## 7. Kết quả riêng của lượt lập plan 02/11

**Tiếp nối UI:** đã thực hiện đợt thống nhất presentation trong `fe/`, có
[phạm vi, file và receipt ở mục 12 FE changelog](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md#12-thống-nhất-giao-diện-mới-bỏ-phần-trình-bày-cũ-còn-trộn).
Không tích BUILD-10–15 hoặc các mục cộng tác chỉ vì có UI mới: Agent Manager,
membership và direct dispatch thật vẫn chưa được triển khai bởi đợt này.

Trang Tiến độ trong `fe/` đã đổi sang danh sách bài học/ôn đến hạn theo DeepTutor,
tách Tổng quan, Ôn tập và Hoạt động; dùng kết quả bài làm và đánh dấu thẻ hiện có.
Đây chưa phải BUILD-60–64 hay một thuật toán quyết định học tập mới. Phạm vi và
receipt riêng được ghi trong mục 13 FE changelog; không tích campaign 644 cũ.
Theo yêu cầu UI tiếp theo, bỏ component Dashboard cũ khỏi `fe/`, chuyển thống kê
sang tab thống nhất và dùng toolbar nhỏ như Chat, danh sách hàng phẳng. Mục 14
changelog ghi nhận thay đổi này; bản `frontend/`/deployment cũ không bị xóa.

Đã tạo 50 mục BUILD và bảy mục VERIFY trong mười giai đoạn; tất cả chưa tích.
Đồng bộ thứ tự với thiết kế tích hợp, kế hoạch FE, hướng dẫn agent và các mục
lục; đặt thông báo dừng campaign cũ nhưng giữ nguyên 644 ID và snapshot.
Không sửa app, migration, provider, `.env`, Docker hoặc năm repo tham khảo.

Kiểm cấu trúc xác nhận ID mới không trùng, đủ mười giai đoạn và không có ô
triển khai được tích sẵn. Bộ kiểm công cụ tài liệu đạt **14/14**, không phải test
Agent hay sản phẩm. Audit local links không có contract error hoặc local evidence
thiếu; còn PDF gốc `docs/research/52300082_52300065_52300038.pdf` bị thiếu từ trước.
Không tạo bản giả hoặc gọi toàn bộ audit đã sạch. Nghiệm thu runtime/benchmark
chưa chạy trong lượt này, đúng ưu tiên xây trước và đánh giá tổng sau tích hợp.
