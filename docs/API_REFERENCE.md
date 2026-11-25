# TheDocAI API Reference

## Actor Clarification And Study Approval Wait (24/11/2026)

`actor-wait:v1` applies only to eligible quiescent independent Agent/lead waits.
GET `/api/v1/agent-runs/{run_id}/wait/{wait_id}` returns public identity,
revision/status, question/reply/result message references, immutable expiry and
automatic_retry=false. It never exposes the private checkpoint/history/tool results.
For kind=approval only, proposed_action is an intentional owner-visible review
of the frozen Study arguments/model/source list and payload_hash, not private reasoning.
proposed_action.model=null denotes the frozen Auto policy, not a missing approval;
the UI displays Auto and still submits only the original server payload hash.

POST `.../{wait_id}/reply` accepts only `content` (1..2000 characters),
strict integer `expected_revision` (1..3), and UUID `idempotency_key`.
Active owner session + current member/owned room, latest question hash/branch,
runtime/checkpoint/ACL/source fences are required. Unknown/foreign404,
stale/consumed/expired/revision/hash/branch conflict409, malformed/unsafe422,
safety unavailable503. GET missing wait404; POST missing wait409 (no pending question).
Success202/no-store acknowledges the committed queued
reply, not a completed model answer. Same nonce/content/revision is idempotent;
a different nonce cannot replay a consumed wait. No client checkpoint is accepted.

A Celery worker exclusively claims the committed continuation and restores the
same root/actor, context, task results and remaining budgets. Human pause is
excluded from active processing time, not from the fixed24h expiry. Root token,
step/tool/output/cost/active-time consumption is never reset. Checkpoint256KiB,
at most3 waits; engine hash mismatch rejects upgrades. A broker failure may
redispatch an unclaimed queued reply; a claimed failed worker is not replayed.
Stop/TTL/branch/revocation fence old work. Final answer clears private checkpoint.

Plan3.39: new branch messages retire only pending/unclaimed queued waits during
bounded reconciliation. The root and its open children become cancelled with
wait status=superseded; accepted clarification replies remain valid anchors.
Root/room locks recheck the anchor before commit, without modifying the new turn.
Stop/failure/expiry also discard the unusable wait checkpoint and atomically
update question metadata/public contract. Expired maps to public timeout; raw
failure text is never copied into question metadata. Repeated reconciliation
adds no terminal events or model execution. Claimed workers retain their existing
generation/lease/branch fences; this does not add automatic recovery or replay.

Edit/media/web-consent/prepared Study/files, unfinished peers or tasks are not
eligible. Other waits retain new-turn fallback. This is not arbitrary crash,
side-effect, nested-agent or generic approval recovery. No schema migration is added.

Plan3.40 adds actor-action-approval:v1 only for the already granted, explicitly
requested create_study_artifact:v1. Agent action request_approval pauses before
the tool handler or a Study Job. Eligible roots/leads must be quiescent.
The action hash binds owner/workspace/room/root/actor, model, exact arguments
and selected source versions. It does not authorize a different tool or payload.

POST .../{wait_id}/decision takes only decision=approve|reject,
expected_revision, UUID idempotency_key and expected_action_hash (64 lower-case
hex characters). It returns202/no-store after the queued decision commits.
Clarification reply and approval decision endpoints reject the wrong wait kind409;
client arguments/extra fields422. Foreign404 and expiry/branch/hash/revision409.
Current ACL/source fences remain required. Nonce retries do not renew expiry.
Approval TTL is AGENTIC_APPROVAL_TTL_SECONDS, unlike clarification's24h.

One worker claims and restores the same actor. Approval executes exactly the
frozen tool call before the next model action, within the remaining budgets;
the result is only prepared and final publication atomically stages its Job.
Rejection resumes without invoking the tool and fences that tool across the
root, including changed payloads or another teammate. It grants no other authority.
public-run:v1 continuation=actor_approval distinguishes this from actor_reply.
No automatic replay of a claimed actor/tool after an interrupted worker.

## Team Task Store (24/11/2026)

GET `/api/v1/agent-runs/{run_id}/tasks?offset=0&limit=20`.
Requires an active session, current workspace membership and ownership of both
run and nondeleted conversation; no admin override. Unknown/foreign root404,
non-team or child run409; offset0..64, limit1..64; success is no-store.

`team-task-store:v1` returns run/status/storage, paginated task identity,
requester/assignee/dependency IDs, phase/revision/timestamps, finite reason and
result exchange/event references. Attempts include actor-run ID, attempt,
status and lease/heartbeat timestamps, never the lease token. No task prose,
private history, source text, tool arguments, grants or actor checkpoints.
Full public assignments/results remain in the authorized room events/Tasks UI.

New independent team roots persist `AgentTeamTask` and `AgentTeamTaskAttempt`.
Root-locked claims, unique active attempt, actor-bound immutable token, root
deadline +30s grace; heartbeat does not extend it. A dependency needs a stored,
correlated response outbox; internal completed activity is only result_ready.
Result and outbox commit atomically, without claiming provider exactly-once.
Stop/fail/stale or expired root reconciliation closes active child runs and
attempts; completed results are preserved. No automatic replay or budget top-up.

Historical roots return storage=legacy_json, empty items and legacy_task_count;
no backfill or history rewrite. Flags automatic_replay=false and
durable_execution=false are explicit: this is persistent task audit/fencing,
not actor wait/resume or cross-turn background execution.
Migration head `team_task_store_v1` follows `execution_store_v1`, adds only two
tables; downgrade refuses nonempty task receipts.

## Central Execution Diagnostics (23/11/2026)

Prefix `/api/v1/admin/ai-execution`, active global admin only (401/403).
All success responses are `Cache-Control: no-store`.

| Endpoint | Contract |
| --- | --- |
| GET `/metrics` | Existing immediate Prometheus metrics for this process only. |
| GET `/summary?minutes=60&surface=group` | Central PostgreSQL execution aggregates, process heartbeats, alert windows, retention audit; minutes5..1440, finite optional surface. |
| GET `/spans?minutes=60&offset=0&limit=50` | Content-free rows, limit1..100, offset0..10000, next_offset. Same optional surface. |
| GET `/traces/{trace_id}?offset=0&limit=100` | Trace parent/child spans within retention, UUID correlation only; limit1..500, missing404. Not a source/history access token. |
| POST `/alerts/{alert_key}/ack` | Idempotent first acknowledged_at; missing404. Does not clear/rewrite the alert or retry a task. |

`execution-store:v1` stores span identity, finite surface/operation/outcome/error,
timestamps/duration, heartbeat and counters only. Unknown duration is null.
Running without a finish means unclosed, not successful or proven still active.
No prompts/tool args/history/model/PII, provider billing or quality grades.

Bounded exporter queue512/batch64; independent PostgreSQL writer/connection,
three telemetry attempts, DB timeout and drop/failure counters. Data committed
to PostgreSQL survives process exit, but the pre-commit queue is best-effort.
Never automatic AI retry, durable task resume or lossless audit guarantees.
API startup and each Celery child start their own exporter. Instrumentation
covers connected shared-runtime/tool boundaries, not every legacy model call.

Alerts are persisted in-app for closed5-minute windows, minimum10 samples:
failed/(succeeded+failed) >=25% or p95 >=90s by surface/operation; cancellations
are not successful samples. Re-evaluates recent closed windows for late events.
No email/webhook/egress is enabled. Settings AI Diagnostics is admin-only.

Migration `execution_store_v1`; configuration in `server/.env.example`.
Telemetry retention30 days (1..90), alert90 days, heartbeat7 days. Cleanup uses
a shared lock,5000 rows/table/pass and cumulative count audit. It never purges
business data or backups. Disabling/stopping exporters also stops maintenance;
operators must account for downtime before claiming a retention SLA.
Downgrade refuses nonempty telemetry tables; export/remove explicitly first.


## Notebook Threads And Reviewed Edits (23/11/2026)

Prefix `/api/v1/study/notebook-assistant/{page_key}`; session, owner, membership
và trang study hiện hành đều phải hợp lệ, không có admin override đọc trang riêng.
History GET/reset DELETE nhận optional `thread_id`; stream body cũng nhận ID
này. Không có ID dùng legacy default thread. `thread_id:null` không đổi hash
receipt cũ; explicit ID không được truy cập trang/workspace/người khác.

| Endpoint | Hợp đồng |
| --- | --- |
| GET `/threads` | workspace_id, offset0..1000, limit1..50; items + next_offset |
| POST `/threads` | workspace_id, idempotency_key UUID, title tối đa120; trang phải lưu; replay cùng key giữ ID |
| GET `/proposals` | workspace_id, optional thread_id, offset0..1000, limit1..50; nguồn mất trả identity/status unavailable, không prose |
| POST `/proposals` | workspace_id, optional thread_id, message_id, operation insert/replace/delete/comment, page_hash SHA256, start/end codepoint, idempotency_key UUID |
| POST `/proposals/{id}/resolve` | workspace_id, decision accept/reject, expected_page_hash; owner/page/source recheck, accept ghi trang/status nguyên tử |

Các DTO mới extra-forbid; không nhận grants, client history hoặc replacement.
Tạo/list/duyệt proposal không gọi model. Trang lưu và saved answer phải khớp
hash khi tạo; insert dùng start=end, thao tác khác cần đoạn không rỗng. Preview
trả original/replacement và anchor_version=page-codepoint:v1, không block ID
bền. Full-page hash/range đổi trả409, không tự dò vị trí mới. Reject không đổi
trang; comment chấp nhận chỉ ghi nhận. Accept replay chỉ trả receipt khi trang
vẫn đúng result hash, không ghi/queue hai lần. Trang quá60000 ký tự không sửa
qua proposal. Tạo luồng mới bị chặn khi trang đã có100 luồng; proposal tối đa200
mỗi luồng. Danh sách và mutation DTO mới no-store.

`PATCH /api/v1/memori/facts/{id}/content` nhận thêm optional
`expected_content_hash`; NotebookNotes luôn gửi khi sửa trang đã lưu. Stale
hash trả409 và giữ draft. Client cũ bỏ field vẫn tương thích. Reset thread
purge proposal/file/history/context cùng luồng, không tác động luồng khác.
File export revalidates image context theo actual source thread.

## Native JSON Document (23/11/2026)

`POST /study/files`, `GET /study/files?format=json` và native prepare/download
nhận thêm `json`; đầy đủ8 định dạng MD/TXT/CSV/JSON/DOCX/XLSX/PDF/PPTX. Không
thêm endpoint, migration hoặc grant. Agent vẫn cần `create_document_file:v1`.
JSON UTF-8 có `{schema_version: "document-json:v1", title, content_markdown,
blocks: [{kind,text,level,rows}]}`: xuất cấu trúc của tài liệu đã review, không
suy đoán custom dataset hoặc execute/fetch nội dung. IDs/ô bảng giữ string,
Markdown gốc giữ nguyên. Client chỉ gửi saved source IDs như các định dạng khác;
owner/branch/page/reset/session/source-hash fences và idempotency không đổi.

## Public Team Tasks (23/11/2026)

Không thêm endpoint hoặc quyền truy cập. SSE `agent_message` kind=request có
`task` tùy chọn: `{id,key,title,expected_output,depends_on: UUID[],state,reason,
assignee: AgentIdentity|null}`. `id`/dependency UUID do server cấp, khác key nội
bộ model. Task mở có recipient_id=null; event `agent_activity` mang task_id và
task descriptor cập nhật khi nhận việc/kết thúc/chặn/hoãn. Actor progress vẫn
có actor_run_id/tool ID khi có; không tool arguments, raw results hoặc reasoning.
Saved collaboration giữ descriptor cuối, lịch sử cũ thiếu field vẫn đọc được.
Client chỉ project public branch được cấp phép, không đoán assignee theo tên.
Runtime-only actions create_tasks/wait_for_tasks không phải API cho client cấp
quyền; giữ endpoint Chat/session/Stop hiện có và trần32k chung.

## Memory Recall Preview (22/11/2026)

`POST /api/v1/agents/memory/{agent|group}/{scope_id}/recall?workspace_id=...`
nhận duy nhất `{query: string}` dài1..1000 ký tự; field lạ trả422. Yêu cầu
session/owner/workspace/scope hiện hành như kho memory. Trả `items` gồm
`id,revision,content` và `method`, không similarity/accuracy percent.
Tối đa8 mục/4000 byte theo cùng selector runtime; chỉ approved, còn hạn,
không superseded và lineage hợp lệ. Recheck scope/revision/hash trước trả,
`Cache-Control: no-store`; rollback index tạm, không tạo/sửa memory/config,
không gọi LLM/remote embedding hoặc tự bật grant. Đây là owner preview độc lập,
không receipt model đã dùng hoặc API cho peer đọc bộ nhớ riêng. Auto-recall
runtime vẫn yêu cầu grant đọc/tìm; UI dùng metadata riêng cho thống kê đã nạp.
Không cần migration hoặc thay hợp đồng Chat/Stop.

## Native Document Files (22/11/2026)

`GET /api/v1/study/files?workspace_id=UUID&format=docx&limit=30&offset=0`
liệt kê file generated_document/agent_file của owner; format tùy chọn thuộc
8 native formats, limit1..50, offset0..100000. `conversation_id` tùy chọn lọc
đúng native/legacy file trong cuộc chat owner chưa xóa trước phân trang.
Không dùng đồng thời với `page_key` (422); phòng không được phép trả404.
`agent_id` tùy chọn chọn đúng owner/workspace/Agent còn tồn tại (sai trả404),
lọc trước phân trang theo creator_agent_id hoặc tác giả public answer/exchange
đã xuất, không theo thành viên hay trưởng nhóm. Có thể kết hợp conversation_id
để lấy giao phạm vi; không kết hợp page_key (422). Dùng cho tab Tệp riêng Agent.
`page_key` tùy chọn chỉ chọn file Sổ tay của trang, không tự nhận nguồn toàn workspace. Trả `{items,
next_offset}`; mỗi item có id/filename/format/created_at/draft/size_bytes và
conversation_id hoặc page_key khi có; `source_kind` và `source_title` giúp
phân biệt file trùng tên. Không trả nội dung file/private prompt trong list.
Quét tối đa100 ứng viên/page; next_offset theo số đã quét nên page có thể
rỗng nhưng vẫn còn tiếp. Kiểm source/branch/session trước hiện, no-store;
loại file chưa công bố/nhánh cũ/nguồn đổi/turn lỗi. Download kiểm lại độc lập.
Ảnh tiếp tục qua endpoint ảnh Chat, chỉ hội thoại owner chưa xóa/nonstaged;
`conversation_id` lọc riêng ảnh của cuộc nhóm đang mở.
Endpoint ảnh cũng nhận `agent_id`, chỉ assistant có responding_agent.id khớp;
ảnh upload của user và của Agent khác không thuộc danh sách này.
`GET /study/artifacts/{id}` cho preview native/legacy file kiểm lại lineage,
source/hash/session như download và trả no-store; lỗi lịch sử không xem được.

`POST /api/v1/study/files` trả201 với `artifact_id`, `filename`, `format`,
`download_path`, `draft`. Body không nhận content/code/filename/path từ client:

```json
{"workspace_id":"UUID","source_kind":"chat","conversation_id":"UUID","source_id":"saved assistant UUID","format":"docx"}
```

Sổ tay dùng `source_kind=notebook`, `page_key`, `source_id` là turn đã lưu;
không gửi conversation. Peer dùng `source_run_id` + `source_exchange_id`, hoặc
message + exchange với lịch sử cũ. Chỉ public reply đúng branch được xuất.
Định dạng: md/txt/csv/docx/xlsx/pdf/pptx. Retry cùng source/hash/format trả cùng
receipt. Sai body422; source thiếu/sai quyền404; source đổi409; render timeout504.

`POST /study/artifacts/{id}/export` trả202/download_ready cho native file,
không Celery media job. `GET .../download` trả byte/MIME đúng định dạng,
UTF-8 Content-Disposition, no-store/nosniff; kiểm lại nguồn/quyền, không trả
bản cache sau revoke/reset/Edit. Không thay API media Study hiện có.
Actor tool `create_document_file:v1` nhận filename + Markdown, theo grant riêng;
giữ `create_text_file:v1` chỉ Markdown. File actor là draft, không factual evidence.
Mẫu Agent không tự chọn quyền Office mới; schema vẫn tối đa16 tool grants.
Lệnh tạo file từ Chat/Sổ tay khi generation hoặc source review bị lỗi không
trả receipt tải tệp; metadata có `document_file_error=FILE_ANSWER_UNAVAILABLE`.
Đây không phải lỗi renderer hay kết luận học liệu thiếu dữ kiện. Export và
download cũng từ chối409 `FILE_ANSWER_UNAVAILABLE` cho phản hồi lỗi lịch sử;
không sửa bytes hoặc xóa receipt cũ để làm đẹp kết quả kiểm thử.

## Scoped Memory And Notebook Context (21/11/2026)

Migration `scoped_context_v2` là additive sau `notebook_evidence_v1`.
Memory endpoints giữ authenticated owner/workspace/scope ACL:

| Endpoint dưới `/api/v1/agents/memory/{agent\|group}/{scope_id}` | Body |
|---|---|
| `POST /{entry_id}/restore` | expected_revision, target_revision; chỉ approved snapshot còn nguồn/thời hạn, tạo revision mới |
| `POST /merge` | id nonce mới, content1..2000, expiry_days?, sources2..10 `{id,expected_revision}` cùng scope |
| `POST /{entry_id}/undo-merge` | expected_revision; chỉ merge còn nguyên, kiểm CAS/thời hạn/lineage của originals |

GET history thêm `restorable`, `is_merge`, `preview` cho owner được phép.
Snapshot có nội dung là dữ liệu riêng, không public event/prompt peer; xóa
erases mọi snapshot/vector, kể cả originals ẩn của merge. Audit metadata giữ
bất biến; deleted không khôi phục. Restore không kéo dài expiry gốc.
Index vector chỉ dùng local encoder đã warm, bind revision/hash/model; không
client index API, remote embedding hoặc tự cấp grant. Entity edges chỉ gợi
liên quan, không Evidence. Pending USER signal không tự được approved.

Notebook POST thêm optional `has_image`, `image_data`, `image_mime_type` theo
cặp hợp lệ PNG/JPEG/WebP/GIF, tối đa10MiB, không URL. GET user message thêm
`attached_image`; ảnh được hash-bound, assistant citations có modality/image
origin và không Document/Chunk giả. Vision, draft, review trong32k input.
Ảnh chỉ được gửi ở lượt upload tường minh, context sau chỉ dùng observation.
Reset xóa cả ảnh/hash/summary/evidence. Request không ảnh giữ idempotency hash
cũ. Rolling `page-summary:v1` extractive64 mục/24KB có original-turn receipts,
chọn tối đa3 summaries/4KB ngoài8 recent+4 episodes; không personal Memori.
Malformed/stale/forged summary bị bỏ, nguồn mất quyền không được recall.

[Receipt và giới hạn](agent-build-2026-11-13/AGENT_NOTEBOOK_COMPLETION_2026_11_21.md).

## Agent Workspace Tools (21/11/2026)

Catalog `GET /agents/catalog` thêm5 tool IDs vào AssistantAgent. Không endpoint
thực thi công khai mới và không nhận workspace_reads từ Chat client. Agent cũ
giữ nguyên tool_ids; owner chọn quyền qua hồ sơ Agent và revision CAS như cũ.

| Tool | Input chính | Phạm vi và kết quả |
|---|---|---|
| `list_source_documents:v1` | query?, limit1..20, offset | READY sources trong document selection; [] không đọc corpus, None giữ scope workspace được phép. Metadata/UUID/version để điều hướng, không citation |
| `read_source_chunks:v1` | document_id, expected_version_id?, start_chunk?, limit1..3 | Đúng latest version và thứ tự chunk, trả Evidence canonical cùng next_chunk. Expected version cũ bị từ chối, không tự thay tài liệu |
| `list_agent_files:v1` | limit1..20, offset | Public Markdown drafts đúng owner/workspace/room, current root hoặc past published branch còn tồn tại |
| `read_agent_file:v1` | artifact_id, offset?, limit1..8000 | Nội dung phân trang theo ký tự, draft context không thành Evidence; không nhận path hoặc URL |
| `search_agent_files:v1` | query, limit1..20, offset | Tìm literal trong filename/title/content của cùng tập public draft, snippet giới hạn400 ký tự |

Tất cả risk=read_only, deadline8s và dùng budget ToolRegistry hiện có. Grants
đúng actor, không union nhóm; source tool không mount khi selected IDs=[] nhưng
API vẫn kiểm quyền nếu model cố gọi. Receipt hash-only `workspace_reads` nội bộ
theo root được recheck trước/sau call và dưới publication locks, kể cả uncited
read/peer dependency. Source/tệp thay đổi hoặc branch mất thì409, không publish
draft cũ. Raw action results có workspace_context không replay lượt sau.
Không đọc filesystem, private memory của peer, file failed/staged/future Edit,
thêm grant tự động, gọi web/exec hoặc chứng nhận đã có Office/PDF export.

## Notebook Sources (20/11/2026)

`POST /api/v1/study/notebook-assistant/{page_key}/stream` thêm
`document_ids: UUID[]` tùy chọn, tối đa20 ID khác nhau. Bỏ trống hoặc `[]`
giữ page-only, không tìm toàn workspace. Mỗi ID phải là nguồn READY hiện hành
trong workspace đã xác thực. Không nhận client history/grants/web/tool actions.
Các field question/page_content/selection/model/language/CAS/idempotency giữ cũ.

Nguồn chọn dùng retriever và EvidencePolicy/Critic chung; câu hỏi dữ kiện riêng
hoặc thời sự không được lách nguồn chỉ vì không chọn tài liệu. Trang người dùng
không trở thành citation đã xác minh. Metadata SSE có `quality_contract`,
`citations`, `quality`; `GET` history trả citation/quality theo từng assistant
message. FE chỉ chấp nhận saved+done rồi tải history có citation đã lưu.

Kiểm lại quyền và Chunk/hash tới commit, history và replay. Publication/replay
nguồn hết quyền trả `SOURCE_UNAVAILABLE`. History giữ revision, ẩn content/cite
của answer bị ảnh hưởng và đặt `quality.source_unavailable=true`; không đưa
answer đó vào prompt lượt sau, nhưng trang vẫn có thể tiếp tục/reset. Không
viết lại dữ liệu lịch sử trong DB chỉ vì nguồn đổi. DELETE reset xóa cả text
và evidence receipt nhưng giữ idempotency tombstone. Migration additive
`notebook_evidence_v1`; không tạo Chat Conversation/Message hoặc Memori.
Sổ tay đã có Vision21/11; không mặc định web, Agent delegation hoặc personal memory.

Context model dùng tối đa256 cặp đã commit sau reset của đúng owner/workspace/
page; shared selector lấy tối đa8 gần +4 cũ theo budget10000/6000 byte, không
cắt dở cặp. GET history vẫn20 cặp. `quality.context_usage` thêm
`version=page-context:v1`, `surface`, `page_key`, `recall_method`, `candidates`
và `items=[{id,revision,kind,hash}]`. Đây là receipt ngữ cảnh, không nguồn
đã xác minh hoặc bằng chứng đạt parity. Source dependencies của câu cũ kiểm
lại trước/sau call và commit/history/replay; không tự gán citation mới. Không
đọc trang khác hoặc dùng personal Memori. Summary theo trang đã nối21/11 như trên.

## Adapter Readiness (16/11/2026)

`GET /api/v1/chat/capabilities` yêu cầu đăng nhập, trả `Cache-Control: no-store`:
`version=surface-capabilities:v1`, `scope=adapter_readiness`,
`authorization_evaluated=false`, `surfaces={chat,agent,group,notebook}`.
Mỗi profile có readiness cho text/safety/context/memory/retrieval/vision/
web_research/deep_research/tools/skills/delegation/image_generation/files/
study/citation_verification/autonomous_steps.

Readiness gồm `connected`, `bounded`, `separate_workflow`, `not_connected`.
Đây chỉ là server adapter wiring, không phải quyền của user/workspace/Agent,
provider/model health hoặc cam kết chất lượng. Không gọi provider/tool, không
trả private config/history hoặc nhận lệnh cấp quyền. ACL/grant/consent/model/
budget vẫn được kiểm ở endpoint thực thi và trước publication.

Composer chỉ tải khi mở `+`, fail closed cho media khi lỗi/sai version/room
chưa rõ; actor chưa nối media không âm thầm đổi thành Chat. Xem
[mục tiêu và phần đã làm](agent-build-2026-11-13/UNIFIED_AI_CAPABILITIES_2026_11_16.md).

## Nguồn Và Web Có Xác Nhận (15/11/2026)

Chat RAG text và independent Agent/nhóm có metadata `source_policy`:
`version=shared-evidence:v1`, `state`, `basis`, `intent`, `supported_claims`,
`assessed_claims`, `gaps`, `next_action`, `source_only`, `sources` và
`support_scope=catalogued_claims_only`. `score_semantics=not_accuracy_probability`;
không diễn giải số claim hoặc retrieval score thành xác suất câu trả lời đúng.
Public peer mang policy riêng trước khi hiện; fixed P3 giữ contract riêng.
20/11 phân biệt review limit (`gaps` có `verification_budget_exhausted`),
review outage và retrieval outage thật; hai lỗi đầu không được báo là dịch vụ
truy xuất nguồn không sẵn sàng. Không xuất draft chưa kiểm chứng.

Authenticated endpoints:

- `GET /chat/research/capabilities`: `available`, provider hoặc null,
  `consent_required=true`, `max_queries=2`, `max_pages=4`, `expires_in=600`.
- `POST /chat/research`: UUID `workspace_id`, `conversation_id`, `consent: true`
  đúng boolean, `queries`1..2 chuỗi3..200 ký tự; optional `domains` tối đa8,
  cặp `agent_id`/`agent_revision`. Không nhận raw history, memory hoặc API key.
  Trả201 `{id, expires_in, source_count, failed_fetches}`. 503 khi chưa cấu
  hình/storage không sẵn;403/404 sai quyền,409 bận/thay scope,502 không đọc được nguồn.
- `DELETE /chat/research/{id}?workspace_id=...&conversation_id=...`:204 sau
  thu hồi; publication dùng cùng lock. Không xóa lịch sử câu đã publish.
- Chat Send nhận optional `web_research_id` UUID. Chỉ lượt text mới, không
  source-only/image/Edit. Hết hạn/thu hồi/đổi grant hoặc dùng pack cho lượt
  khác bị từ chối. Không tự tìm web khi thiếu nguồn hay tự resume sau F5.

Server cần `WEB_RESEARCH_ENABLED` + `WEB_RESEARCH_API_KEY` (Brave Search),
optional `WEB_RESEARCH_ALLOWED_DOMAINS`. Mặc định tắt. Agent cần tool grant
`web_research:v1` rõ ràng, không thêm mặc định vào template. Khóa không trả
về FE; Settings chỉ đọc capability. Consent hiện theo pack10phút, không phải
workspace web policy lưu bền. Đóng UI không hứa hủy HTTP đang chạy phía provider.
Chi tiết giới hạn tại [báo cáo](agent-build-2026-11-13/SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md).

## Thao Tác Câu Trả Lời (15/11/2026)

**Bổ sung per-Agent:** peer đã hoàn tất không cần đợi final Message: gửi
`source_run_id` + `source_exchange_id` thay cho Message ID. Hai kiểu nguồn là
loại trừ nhau; nguồn run yêu cầu exchange. Server đọc đúng `agent_message`
response/question từ public root outbox, kiểm owner/room/workspace/branch,
không đọc private checkpoint. Run đã publish thì kiểm lại qua final Message;
staged Edit chưa publish và source branch đã xóa bị chặn. Metadata response có
`metrics` riêng; final có `responding_agent_metrics`. Aggregate usage/billing
của root vẫn giữ, không lấy làm footer riêng cho trưởng nhóm.

**Bàn giao qua lượt user20/11:** giữ trần32.000 input. Khi preflight input hết
và có peer đã publish, final Message có `continuation` với
`version=user-turn-continuation:v1`, `reason=input_budget`,
`requires_user_turn=true`, `source_user_message_id`, `completed_exchange_ids`,
optional `goal_message_id` trỏ USER goal gốc trên cùng branch. Tin nhắn tiếp
ngắn như “tiếp tục” chỉ khôi phục goal khi có selected hash receipt `kind=goal`;
không nhận goal từ client hoặc dùng tham chiếu nhánh đã xóa. Handoff cũ không
có field mới vẫn đọc được trong giới hạn branch, không là durable resume.
`agent_status=completed` là kết thúc run, không phải hoàn tất nhiệm vụ; body
là notice vận hành (`provider/model=runtime`), các peer giữ metrics/citation
riêng. Không tự gọi tiếp hoặc resume run cũ. Tin nhắn user mới dùng public
carry có scope/hash/branch fence, không failed private draft hoặc citation cũ.
Không áp dụng handoff này cho web/source-only, chưa có peer hoàn tất,
observed overspend, timeout/Stop/quyền. Nghiệm thu nhiệm vụ nhóm dài vẫn mở.

Whiteboard entry mới có `source_run_id` tùy chọn. Pin append-only trong lúc
nhóm chạy không sửa prompt/snapshot đang dùng; chỉ áp dụng cho lượt tiếp theo.
Xóa/sửa pin đã dùng, thay config/resources/members và source bị đổi vẫn fence
lượt đang chạy. Không thay grants hoặc sửa DB schema.

`POST /feedback/{like|dislike|report}` và POST whiteboard của nhóm nhận thêm
`source_exchange_id` UUID tùy chọn, cùng `message_id` (feedback) hoặc
`source_message_id` (pin). Không có trường này vẫn trỏ câu final như trước.
Server chỉ chấp nhận public `response|question` trong `collaboration` của đúng
Message/room được phép; không chấp nhận request, file, tool/private history.
Feedback yêu cầu chủ hội thoại và workspace membership; author/hash được server
ghi đè từ nguồn, trace của peer dùng exchange ID. Collector feedback hiện vẫn
ở bộ nhớ process như trước, không phải lịch sử đánh giá bền vững.

Whiteboard lưu `source_exchange_id` cùng provenance hiện có; định danh pin bao
gồm exchange, kiểm CAS/quote/caps và revalidation tại admission/publication
giữ nguyên. Không tạo Message giả cho thành viên, không cần migration.

## Cộng Tác Nhóm (15/11/2026)

SSE và `/agent-runs/{id}/events?after_sequence=N` bổ sung event `agent_activity`
trong cùng envelope/root sequence/outbox. Payload gồm `actor_run_id`,
`actor_session_id`, `author` công khai, `coordinator_id`, `group` và `state`:
`thinking|tool|waiting_peer|waiting_human|completed|failed`. Không chứa private
history/memory/prompt. FE chỉ đếm distinct author ở thinking/tool của root đang
chạy; terminal root xóa activity, replay không khởi động model. Quyền events
và Stop không đổi. Metadata final bổ sung `group_coordinator` là identity đã lưu.

Group recipients nhận bounded public history, public work ledger và nhiệm vụ
riêng; không nhận private actor history của trưởng nhóm. Actor chỉ dùng rolling
summary có source lineage khớp, bỏ legacy/stale/foreign/future/Edit. Hook nền
không trích Memori cá nhân từ lượt independent Agent/nhóm; explicit memory tool
grants/review giữ nguyên. Đây chưa phải toàn bộ Chat/Agent capability parity.

## Lõi Chung Và Trợ Lý Sổ Tay (14/11/2026)

Chat Send/Edit giữ endpoint và SSE cũ. Provider execution dùng `shared-turn:v1`,
metadata bổ sung `turn_runtime` theo surface/capability. Standard/research/actor
không chia sẻ private history hoặc được cấp thêm tool từ thay đổi này.
Default stream provider có first item90s, idle45s và absolute180s.

Notebook assistant riêng, xác thực user/session/membership và quyền study note:

| Method | Endpoint | Contract |
|---|---|---|
| GET | `/api/v1/study/notebook-assistant/{page_key}` | `workspace_id`; trả `{page_key,revision,messages}` mới nhất20 cặp |
| POST | `/api/v1/study/notebook-assistant/{page_key}/stream` | `{workspace_id,question,page_content,selection,model?,output_language,expected_revision,idempotency_key}`; SSE progress/metadata/token/saved/done/error |
| DELETE | `/api/v1/study/notebook-assistant/{page_key}` | `workspace_id,expected_revision`; reset text và tăng revision |

Page key `note-{positive study fact ID}` hoặc `draft-{canonical UUID}`. Question
1–900 ký tự, page tối đa60.000, selection20.000, ngôn ngữ `vi|en`; không nhận
history/system prompt/quyền từ client. Saved event gồm `message_id,user_message_id,
revision,page_hash`. Chỉ phát nội dung sau safety và commit. Busy/CAS/idempotency
conflict409, access401/403/404, validation422; lỗi phát sinh trong SSE có `code/status`
và không có saved/done giả. Manual model lỗi không tự fallback Auto.

Không ghi vào Chat Conversations/Messages hoặc Memori. Retry cùng key và payload
phát kết quả cũ; key khác payload/reset trả409. Hủy fetch không cam kết provider
ngừng compute hoặc xóa kết quả đã commit. [Chi tiết/giới hạn](agent-build-2026-11-13/SHARED_TURN_RUNTIME_2026_11_14.md).

## Quản lý Agent cá nhân (09/11/2026)

### Chat Context Và Personal Memori (12–13/11)

Đường Agent trực tiếp/nhóm dùng `independent-agents:v3`, không phải fixed
research DAG của Chat thường. Giữ Send/Edit/SSE hiện có, không thêm mode nguồn.
Snapshot12–13/11: leader nhận tối đa sáu public Message đúng user/room trước current USER hoặc
target Edit; không lấy staged/blocked hoặc nhánh tương lai. Private actor history
chỉ dùng run có parent đã công bố và response còn tồn tại trong nhánh hiện hành.
15/11 thay public context bằng tối đa16 Message/12.000 ký tự và summary đã kiểm
nguồn tối đa6.000 ký tự; nhóm chia sẻ public work ledger tối đa8.000 ký tự,
không chia sẻ private history. Các hard token/cost/time budgets vẫn được giữ.

`personal_memori_search:v1` là tool read-only của capability `AssistantAgent`,
**mặc định không được cấp**, kể cả template mới. Input chỉ `{query,limit?}`:
query1–200, limit1–8/default5; không nhận user/entity/workspace/Agent ID từ model.
Tool dùng `MemoriManager.recall_for_query` và semantic search sẵn có, chỉ facts
`memory_type=memory` của authenticated user trong workspace. Pending/study không
được đọc. Output `{items:[{id,content}],scope:"personal",untrusted_context:true}`
không có Evidence/citation. Đây không phải tool ghi facts hoặc truy hồi graph.

Group từ chối `PERSONAL_MEMORI_DIRECT_CHAT_ONLY`; Edit trả
`PERSONAL_MEMORI_SKIPPED_FOR_EDIT`; không grant trả `AGENT_TOOL_NOT_GRANTED`.
Group không quảng bá tool này trong actor inbox dù thành viên có grant khi Chat
riêng. Xóa/sửa/chuyển scope fact đã đọc làm run bị chặn trước model/tool và tại
atomic finalizer; recheck dùng content hash, không phụ thuộc cache invalidation.
Raw recall không được phát thành SSE hoặc replay sang lượt sau. Lời đáp công
khai cũ vẫn là history, không hứa xóa ngược mọi thông tin từng xuất hiện.

Public Agent messages và Markdown draft dùng cùng output sanitizer như Chat;
redaction diễn ra trước outbox/file persistence. Bộ lọc này không thay citation
verification, toàn bộ safety rails hay hệ DLP tổng quát. Không thêm schema DB
trong lượt full-flow này; migration reviewed-memory trước đó vẫn giữ nguyên.

### Reviewed Memory (12/11)

`/api/v1/agents/memory/{scope_kind}/{scope_id}` cần `workspace_id` và phiên hiện
hành; kind là `agent` hoặc `group`. Chỉ owner của Agent/conversation được đọc,
ghi cần OWNER/EDITOR workspace. Group phải có record cấu hình đã lưu.

| Method | Suffix | Contract |
|---|---|---|
| GET | rỗng | `status=approved|pending|rejected`, query literal tối đa200, limit1–100/default25, offset; trả items/total; chủ sở hữu vẫn thấy entry hết hạn để xóa |
| POST | rỗng | `{id?,content,expiry_days?}`; 1–2000 ký tự, expiry1–3650 hoặc null; tạo thủ công approved, không nhận provenance/status từ client |
| POST | `/{entry_id}/review` | `{expected_revision,action:approve|reject|delete}`; CAS, approve/reject chỉ pending, retry quyết định đã commit idempotent |
| GET | `/{entry_id}/history` | Metadata audit: revision/action/content_hash/occurred_at, không có content snapshot |

Recall tools chỉ lấy approved chưa hết hạn, tối đa20 item/lần; scope được server
giới hạn đúng Agent hoặc nhóm hiện hành. Proposal tool cần grant rõ, chỉ nhận
nguyên văn từ user request gốc, tạo pending và notification cần duyệt cùng
transaction. API review resolve notification tương ứng. Không đưa quote vào
notification. Max500 entry chưa xóa mỗi scope, exact NFC-content dedup không
ghi đè theo similarity; không dùng skill/LLM để tự duyệt hay cấp grant.

Notification type `agent_memory` thuộc category `approval` (không phải `system`).
Action URL private dùng `tab=memory&review_memory={entry_id}`; group dùng
`agent_group=1&group_memory=1&review_memory={entry_id}` cùng workspace/conversation.
FE mở danh sách pending; group opener consume một lần, không biến thành URL redirect
thường trực hoặc tự cấp quyền đọc entry. Approval vẫn kiểm scope/revision trên server.

Delete xóa content/provenance quote trên record, giữ hash/action/time để audit;
không xóa tin nhắn hoặc trace đã lưu. Recall revision được kiểm lại trước
calls/publication; entry xóa/hết hạn làm lượt đang dùng fail-closed. History
actor không replay raw memory read result sang lượt sau. Schema mới
`reviewed_agent_memory_v1`; không thay Memori notebook/facts hoặc config memory cũ.

`/api/v1/agents` bổ sung cấu hình Agent owner-private trong workspace hiện tại.
Đọc/ghi kiểm membership; ghi cần OWNER/EDITOR. Config/history của người khác
trả 404; global admin không vượt private ownership. Lát cắt 09/11 chỉ quản lý
cấu hình; cập nhật 10–11/11 bên dưới đã bật direct dispatch và collaboration.

| Method | URL dưới `/agents` | Hợp đồng |
|---|---|---|
| GET | `/catalog` | capability/tool server-owned, icon allowlist, model text/thinking từ catalog thật theo user, mẫu cấu hình |
| GET/POST | `` | list `items,total` / create UUID retry; name,description,icon,status,config |
| GET/PUT/DELETE | `/{id}` | private read / full write + expected_revision / query expected_revision, soft-delete 204 |
| GET | `/{id}/revisions` | full display/config snapshot bất biến, đọc được sau soft-delete |
| POST | `/{id}/clone` | id mới, name, expected_revision; retry không tạo trùng |
| GET/POST | `/conversations/{id}/members` | public identity / invite own enabled Agent |
| PUT | `/conversations/{id}/members/{agent_id}` | status active/removed + expected_version |

Tất cả nhận `workspace_id` query. Các list có limit 1..100, offset và tổng DB;
member list thêm `include_removed`. Revision/version cũ hoặc ID retry khác nội
dung trả 409. Payload lạ, tool không thuộc capability hoặc model không hợp lệ
trả 422. Membership không lộ prompt/config/key và chưa cấp quyền execution.
Chi tiết [backend và kiểm chứng](agent-build-2026-11-09/BACKEND.md).

## Lịch và việc học cá nhân (04/11/2026)

Các URL dưới `/api/v1/learning/planner` yêu cầu phiên đăng nhập còn hiệu lực
và `workspace_id` còn membership. Dữ liệu chỉ của chính người đăng nhập,
kể cả khi nhiều người cùng workspace; không nhận `user_id` từ client.

| Method | URL | Hợp đồng |
|---|---|---|
| GET | `/tasks` | `archived`, `limit` 1..200, `offset`; trả `items,total` thật |
| POST | `/tasks` | `id` UUID chống tạo trùng; title, notes, status, due_date, archived, link_kind/link_id |
| PUT | `/tasks/{id}` | Toàn bộ trường ghi + `version`; stale trả 409 |
| DELETE | `/tasks/{id}` | `version`; trả 204, không xóa bài luyện được liên kết |
| GET | `/calendar` | `start,end` có offset, `tzid`; cửa sổ tối đa 93 ngày; events + hạn việc/mục tiêu/lịch ôn thật |
| POST | `/events` | `id`,title,notes,start,end,tzid,all_day,rrule,reminders,task_id |
| PUT | `/events/{id}` | Body ghi + version; scope=`series` hoặc `occurrence` + occurrence_key |
| DELETE | `/events/{id}` | version + scope/key; xóa chuỗi cascade các ngoại lệ |
| GET | `/export` | Cùng cửa sổ lịch; JSON `filename,content` chứa ICS của các buổi trong khoảng đang xem |
| POST | `/reminders` | Tạo thông báo từ các mốc nhắc đã được người dùng cấu hình, khóa trùng bền vững |

Status việc: `todo/doing/done`. Link chỉ tới bài/goal/hội thoại của chính user
trong kho; không tạo điểm năng lực. Event ngày dùng end-exclusive, event giờ
dùng ISO instant. Lặp DAILY/WEEKLY/MONTHLY, tùy INTERVAL/COUNT/UNTIL; phạm vi
năm 2000..2100, thời lượng tối đa 31 ngày, nhắc trước 0..10080 phút. Đổi cả
chuỗi đặt lại ngoại lệ; GET trả series_start/end để editor giữ gốc chuỗi.
Nhắc chỉ hoạt động khi ứng dụng đang mở/visible, không phải email/push nền.
Migration bổ sung: `learning_planner_v1`. Phụ lục Word cũ chưa gồm 10 thao tác này.

## Tiến độ học cá nhân bổ sung 04/11

- `GET /api/v1/study/learner-profile?workspace_id=...`: hồ sơ mà tác tử học tập
  đang dùng, chỉ của người đăng nhập trong workspace còn quyền truy cập.
- `GET /api/v1/study/artifact-summaries?workspace_id=...&limit=100&offset=0`:
  thêm `learning_progress`, `progress_updated_at`, `study_status`, tổng thật
  và phân trang ổn định. Không tải thân bài hoặc metadata xuất media.
- `PATCH /api/v1/study/artifacts/{id}/progress`: `progress` giữ hợp đồng cũ;
  có thể chỉ gửi `study_status: "completed" | "in_progress"` để tự xác nhận
  đã học/học lại, không xóa câu trả lời, không tạo điểm năng lực. Owner + ACL
  và row lock vẫn bắt buộc. Không cần migration.
- `POST /api/v1/notifications/review-reminder?timezone_name=...`: giữ URL cũ,
  mở rộng nhắc thẻ đến lịch ôn, mục tiêu gần hạn/quá hạn gần đây và bài làm dở.
  Khi bật nhắc trên client và sau 18 giờ địa phương, tối đa một mục mỗi loại
  mỗi ngày; còn mục cùng loại chưa đọc thì không tạo thêm. Có lọc membership.
  Đây là thông báo trong ứng dụng đang mở, không phải lịch gửi email/push nền.

Thay đổi UI nằm ở `fe/`; `frontend/` chỉ cập nhật mô tả công tắc nhắc học để
phù hợp backend dùng chung. Bản frontend cũ chưa có màn luyện tập artifact mới.

**Bảng Word đầy đủ:** [238 thao tác / 203 URL](specifications/API_TABLES_FULL_VI.docx),
có URL, mô tả, xác thực, request/response và phụ lục schema; đối chiếu source
và OpenAPI ngày 26/10/2026. [54 Use Case chi tiết](specifications/USE_CASE_SPECIFICATIONS_VI.docx)
ánh xạ mọi thao tác vào nghiệp vụ. [Phạm vi và cách tái sinh](specifications/README.md)
ghi rõ các route OAuth legacy/RAG compatibility chưa hoàn thiện, không xem
việc có trong bảng là đã nghiệm thu hoặc đã test E2E.

Đối chiếu bổ sung 26/10: learner ranker hiện là v11/diagnostic v9, confidence
tổng và concept liên quan phải >= 0,4 với hai quan sát có nguồn; Chat cache v11.
Quiz chấm ordered answers tại server; Study dùng prompt v13/source review v8/
storyboard v11. Contract chi tiết trong mục Study và [ma trận source](DOCUMENTATION_STATUS.md).

## Bổ sung lịch sử quyết định và citation ngày 23/10

- `LearningDecision.score_semantics="heuristic_not_probability"` là field bổ sung
  tương thích JSON cũ; UI hiển thị điểm `/100`, không gọi là xác suất thành công.
- Decision ranker v10/diagnostic v9 tôn trọng giới hạn phút nhỏ nhất của request
  và mục tiêu. Hồ sơ canonical/legacy đều làm trơn Beta(1,1), không sửa bảng
  observation hoặc migration. P2 v6/P3 v14 ghi phiên bản mới trong provenance.
- Standard RAG chỉ trả và lưu citation được dẫn thật; `display_index`/DB position
  giữ số nguồn gốc kể cả bị khuyết. SSE `citations` rỗng có thể xóa nguồn thừa
  sau correction. UI đánh lại số theo thứ tự xuất hiện mà giữ nguyên chunk ID.
- `replace_response(reason="source_coverage_limit")` thay đoạn phủ định toàn
  nguồn chưa có coverage bằng giới hạn, không tạo nguồn giả cho đoạn mới.
  Những thay đổi này không chứng nhận semantic entailment hoặc hiệu quả học tập.

Tài liệu này mô tả contract và các entry point chính. Danh sách endpoint đầy đủ được sinh trực tiếp từ FastAPI:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

Base path mặc định là `/api/v1`, ngoại trừ compatibility RAG router tại `/api/rag`.

## Bổ sung đổi tên nguồn (03/11/2026)

`PATCH /api/v1/documents/{document_id}/title` nhận JSON `{"title":"Tên nguồn"}`,
trả `204`. Tên được trim, từ 1 đến 255 ký tự, không chứa control characters;
field ngoài `title` bị từ chối (`422`). Cần đọc được tài liệu và quyền ghi trong
workspace (`OWNER`/`EDITOR`); không có quyền trả `403`, tài liệu không tồn tại
trả `404`. Service khóa hàng tài liệu, kiểm lại quyền trước khi cập nhật và chỉ
đổi `Document.title`, không thay ID, blob key, version hoặc chunk/embedding.
Đây là endpoint cộng thêm sau bảng 238 thao tác lịch sử phía trên; không sửa
manuscript/evidence cũ để coi chúng đã kiểm endpoint mới. Cần reload process BE
để nạp route; UI fixture pass không phải xác nhận triển khai thực tế.

## Authentication

Frontend authenticated requests share a single refresh operation. A late 401
for the previous access token reuses the already refreshed token instead of
rotating again and invalidating concurrent retries. Both ordinary and streaming
requests follow this rule; retrying a 204 response does not attempt JSON parsing.

Endpoint được bảo vệ nhận JWT access token:

```http
Authorization: Bearer <access_token>
```

Các flow auth chính:

| Method | Path | Mục đích |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Đăng ký tài khoản |
| `POST` | `/api/v1/auth/login` | Đăng nhập |
| `POST` | `/api/v1/auth/refresh` | Đổi refresh token lấy token mới |
| `POST` | `/api/v1/auth/logout` | Thu hồi phiên hiện tại |
| `POST` | `/api/v1/auth/otp/request` | Gửi OTP |
| `POST` | `/api/v1/auth/otp/verify` | Xác minh OTP |
| `POST` | `/api/v1/auth/forgot-password` | Khôi phục mật khẩu |
| `POST` | `/api/v1/auth/change-password` | Đổi mật khẩu |
| `GET` | `/api/v1/auth/me` | Lấy người dùng hiện tại |
| `GET` | `/api/v1/auth/recent-activity?limit=20` | Hoạt động gần đây của người đang đăng nhập (1..50 mục) |
| `GET` | `/api/v1/auth/google/login?browser_nonce_hash=<sha256>&frontend_origin=<origin>` | Bắt đầu Google OAuth từ tab; origin phải thuộc allowlist cấu hình |
| `GET` | `/api/v1/auth/google/callback` | Backend nhận Google code/state, tạo mã đổi một lần và redirect frontend |
| `POST` | `/api/v1/auth/google/exchange` | Body `{code,browser_nonce}`; đổi mã một lần lấy session nếu verifier khớp; đặt refresh cookie HttpOnly |

Nếu máy chủ thiếu `GOOGLE_CLIENT_ID` hoặc `GOOGLE_CLIENT_SECRET`, `/auth/google/login` chuyển về `/login?google_error=google_not_configured` mà không tạo OAuth state. `/cloudcode/oauth/start` và `/cloudcode/oauth/url` trả `503` trong cùng trường hợp. Client ID có mặt nhưng bị Google xóa hoặc không hợp lệ vẫn do Google từ chối; cần thay ID/secret trong `server/.env` của chính máy chạy Docker.

Access JWT mới chứa `sid` trỏ đến hàng `refresh_tokens` của chính phiên đó. Mỗi request được bảo vệ kiểm tra hàng này còn hiệu lực, chưa bị thu hồi và thuộc user đang đăng nhập. `POST /api/v1/auth/logout` ưu tiên thu hồi phiên xác thực trong access JWT; JSON body `{"refresh_token":"..."}` hoặc cookie chỉ là đường tương thích. Client xóa token cục bộ kể cả khi request logout thất bại. Đổi hoặc đặt lại mật khẩu thu hồi toàn bộ refresh session, vì vậy access JWT gắn với các session ấy cũng bị từ chối ngay. Access JWT cũ không có `sid` trả `401`; client có thể dùng refresh token còn hiệu lực để đổi cặp token mới. Refresh token được tra bằng hash và khóa hàng khi xoay để ngăn dùng lại đồng thời.

Google OAuth state lưu Redis trong 600 giây và được consume nguyên tử. Frontend tạo verifier ngẫu nhiên trong `sessionStorage` theo tab, gửi SHA-256 của verifier ở bước bắt đầu và gửi verifier thật trong body của bước exchange. Callback chỉ đưa exchange code TTL 90 giây vào URL; frontend xóa query ngay cả khi tab mất verifier. Application token không nằm trong redirect URL; mã hết hạn, đã dùng hoặc verifier không khớp trả `400`. Google userinfo phải có Google ID và email đã xác minh; email đã gắn Google ID khác không bị tự động ghép. Google login hiện xin cả scope CloudCode nhưng không ép `prompt=consent` ở mọi lần; flow liên kết CloudCode riêng vẫn ép consent. Nếu được cấp refresh token, CloudCode liên kết bằng Google ID đã xác minh: chủ Google có thể cập nhật credential đúng danh tính, giữ quyền trực tiếp của người đã thêm; người khác không được ghi đè credential. Không tự nhận legacy account chỉ vì trùng email. Chưa có bằng chứng E2E Google consent trên môi trường triển khai trong lần sửa này.

`GET /api/v1/auth/recent-activity` trả `{items, limit}` với mỗi item có `id`, `type`, `occurred_at`, `title?`, `detail?`. API ghép các bản ghi hiện còn của chính user: lần đăng nhập gần nhất, `workspace_users.joined_at`, thông báo nhận, tài liệu/quiz/flashcard do user tạo và tin nhắn USER do user gửi trong workspace còn quyền truy cập. Mỗi nguồn được giới hạn trước khi sắp xếp toàn cục theo `occurred_at`. Đây là dòng thời gian gần đây, **không** phải audit log bất biến hoặc lịch sử đầy đủ của thao tác đã xóa, đổi mật khẩu hay các lần đăng nhập cũ.

OTP request requires a reachable Redis store. If Redis is unavailable before or during the request, `/auth/otp/request` returns HTTP 503 and does not report that an email was sent. Redis failures while verifying or consuming OTP also return 503. Settings offers two password flows: `password_change` requires the current password; `password_reset` uses email OTP and `/auth/forgot-password`, including for Google-created accounts without a known local password. Both revoke all existing sessions after a successful password update. On an explicit sign-out, the browser clears local credentials even if `/auth/logout` fails, then shows a warning on the login page that server revocation was not confirmed.

OTP delivery acquires a Redis lease per normalized mailbox across intents. A
concurrent request returns 429 while SMTP is pending, rather than claiming that
an unsent code was delivered. Lease release checks ownership; cancellation waits
for the socket send to finish before releasing it. SMTP runs outside the event
loop, with a configurable socket timeout (`SMTP_TIMEOUT_SECONDS`, default 15).
`SMTP_ENABLE_SSL=true` means STARTTLS on port 587 and implicit TLS on port 465;
authenticated plaintext SMTP is rejected. Messages have UTF-8 parts, Date and
Message-ID. SMTP acceptance is not inbox delivery; recipient confirmation is
still required. Logs contain error type/status, not OTP, credential or recipient.
Only Gmail's displayed `aaaa bbbb cccc dddd` app-password grouping is normalized
to the unbroken value; other SMTP passwords are preserved. Configure a valid
App Password, not an account password or sample value.

OTP verification, attempt counting and final consumption are one atomic Redis
operation. Successful verification stores the code's email/intent-bound hash,
not a generic `verified=1` flag. The password request must still supply that
same code; wrong-code attempts are limited even after verification. Direct
consumption and verify-then-consume both work exactly once, preserving the
original expiry. Delivery-pending requests cannot verify a not-yet-sent code.
Old unbound markers are rejected and must be replaced with a new OTP request.

Authentication requests normalize email whitespace/case in both schemas and
service lookups. Existing case-variant rows are looked up case-insensitively;
this does not merge historical duplicate accounts. New passwords have 8..64
characters; login accepts existing passwords up to 1024 characters. OTP input
must contain exactly six ASCII digits and an allowed intent. Invalid signed
JWT claim types are rejected rather than becoming server errors.
An unknown email still performs a dummy password-hash verification, reducing
the obvious missing-user timing fast path; this is not a constant-time network
guarantee. Session audit IPs use the ASGI peer, not a separate raw-XFF parser.

Password authentication routes use atomic Redis counters per action and client
IP in fixed 60-second windows: register/login 10, refresh 30, OTP request 3,
OTP verify 20, forgot/change password 5. Raw `X-Forwarded-For` is not used by
the application guard; configure trusted proxies correctly at the ASGI server.
Docker/Compose default `FORWARDED_ALLOW_IPS` to empty, including loopback;
an actual reverse proxy requires an explicit trusted-IP list, not `*`.
Redis failure returns 503 before credentials or SMTP are processed. HTTP errors
preserve protocol headers, including `Retry-After` and `WWW-Authenticate`.
These limits are independent of Chat streaming limits and do not cover Google
OAuth routes. Form submissions have an in-flight guard; text selection and
cursor editing use native browser behavior, not forced cursor positioning.
Explicit logout failure notifies an already-mounted login page as well as
persisting a one-time session-storage warning, avoiding a redirect timing race.

Settings profile reloads are fenced by request order, starting user ID and access
token. Late responses or errors from a replaced/cleared session cannot restore a
user or overwrite persisted auth. Settings re-fetches on user changes and clears
password/OTP drafts, activities and workspace data before displaying that user.
Partial panel failure is visible and the refresh command retries without a page
reload. `/api/health` has an eight-second client timeout in `checkHealth()`; the
Settings status is API liveness only, never an AI provider-readiness assertion.

## Google Return Safety

OAuth start accepts optional `frontend_origin` and validates it against exact
`FRONTEND_URL`/configured CORS origins. Arbitrary hosts, credentials, paths,
queries, fragments and malformed URLs are rejected before state creation.
The selected origin is stored with the nonce hash: success and known-state
failures return there. `localhost` and `127.0.0.1` have separate tab storage;
legacy clients/states fall back to `FRONTEND_URL`. Cancellation consumes state.
Unknown state cannot select a return origin. The login page does not auto-enter
the dashboard with old auth when `google_error` is present. Missing callback
verifier or failed exchange clears API/store-local tokens, not remote sessions
by pretending logout succeeded. Request logs redact query values; rejection
logs contain only a failure stage. Browser doubles are not real Google consent.

Unified Chat supports source-derived transformations (explanation, summary, practice
and plans), not just literal lookup. Natural follow-up connectors resolve the
topic from bounded untrusted dialogue before retrieval/reranking. Source facts
still require current citations; suggested scheduling is labelled as a proposal,
not a source claim or learner assessment. Cache policy v12-unified-chat invalidates older
answers. Since 02/11/2026 only the hybrid flow remains; ACL/evidence gates remain mandatory.

## Workspace Membership

Admin role and activation changes are serialized with a PostgreSQL transaction
advisory lock. The waiting caller's active ADMIN role is rechecked before a
write. Only active admins count toward last-admin protection, including when
two admins simultaneously demote or disable each other. These destructive
invariant regressions run on owned rows in an isolated database, never against
the deployment's only real admin.

Workspace settings and member management remain OWNER-only; EDITOR/VIEWER
cannot add/remove members, change roles, rename or delete a workspace through
direct API calls. Add-member email is normalized for whitespace/case. Concurrent
duplicate inserts use the PostgreSQL membership primary key and return one 201
and one controlled 409 instead of a server error. Changing the role of a valid
user who is not a member returns 404. The owner cannot remove/demote themselves
or leave through this API; ownership transfer is a separate admin operation.
Administrative transfers and normal workspace/member mutations lock the same
workspace row before reading permissions. Membership objects are refreshed after
waiting, preventing simultaneous transfers from retaining two OWNER memberships
or an old owner from completing a settings write after losing ownership.
These checks do not imply all streaming jobs stop instantly after membership
revocation or that signed download URLs become immediately invalid.

## Chat SSE

Endpoint chat chính là:

```http
POST /api/v1/chat/stream
Content-Type: application/json
Accept: text/event-stream
```

Request tối thiểu:

```json
{
  "question": "Tóm tắt nội dung chính",
  "workspace_id": "<uuid>",
  "conversation_id": "<uuid>",
  "top_k": 5,
  "image_generation_mode": false
}
```

Các field tùy chọn gồm `document_ids`, `model`, `has_image`, `image_data`, `image_mime_type`, `execution_mode`, `agent_variant`, `max_agent_steps`, `max_replans` và `approval_mode`. `execution_mode` nhận `auto|fast|rag|multi_agent`; `agent_variant` nhận `p0|p1|p2|p3` và mặc định là `p3`. P2/P3 chỉ gọi Learning Decision Agent khi policy xác định yêu cầu cần learner state; `max_agent_steps` cho hai variant này phải từ 4 trở lên nếu được truyền. `approval_mode=manual` buộc learning action đã kiểm chứng phải chờ người dùng duyệt; `auto` dùng policy theo loại action. `top_k` nhận giá trị `1..20` và được truyền xuyên suốt retrieval/rerank. Schema không còn `rag_only`/`llm_only`; bất kỳ request nào gửi field đã bỏ, kể cả `false`, đều nhận `422` trên Stream, buffered Send và Edit. `execution_mode` vẫn chọn Fast/RAG/Agent trong một luồng Chat thống nhất.

**Vision Agent/nhóm21/11:** Send/Edit cho phép `has_image=true` kèm base64/data
URL ảnh hợp lệ và MIME khớp; không nhận URL mạng. Người nhận direct/được address
hoặc coordinator phải có `analyze_attached_image:v1`; thiếu grant trả
`AGENT_IMAGE_NOT_GRANTED` trước lưu USER/gọi provider. Tool không nhận tham số
model/path/URL/quyền từ model. Phân tích tự chạy một lần/actor được cấp quyền,
đúng model actor và tổng budget lượt hiện hành, không chuyển sang Chat. Peer
không có grant không nhận pixels, registry không hợp quyền. Observation qua
EvidencePolicy/Critic và citation `modality=image`, `origin=image`, không
Document/Chunk giả. `ExecutionContext.attachment_hash` là hash server bind vào
run; finalizer so với request đã lưu và observation trong AgentEvidence, không
nhận hash/model do model tự khai. Không raw ảnh vào Agent checkpoint/tool
input/outbox; Message USER vẫn lưu attachment như Chat hiện hành.
Source-only/web+ảnh và Notebook media vẫn chưa bật. Readiness không xác nhận
model/provider cụ thể hỗ trợ vision. Xem báo cáo Vision cho test/serving.

**Hành động actor21/11:** `image_generation_mode=true` cần `generate_image:v1`
trên người nhận/coordinator thật; thiếu quyền trả `AGENT_IMAGE_GENERATION_NOT_GRANTED`
trước lưu USER. `model` lúc này chọn generator, không sửa text model của Agent.
Prompt lấy từ USER hiện tại (tối đa2000 ký tự), reference nếu có cần quyền Vision;
không forward history/memory/học liệu riêng. Một raster được lưu bằng durable
operation receipt, không nhận URL. Nonce đã completed có thể replay, started/
uncertain không tự thử lại; nonce đổi prompt/model/actor/scope bị conflict.
`image_generation.billing_reported=false` không có nghĩa miễn phí hoặc đã đo USD.

`create_study_artifact:v1` cần lệnh USER hiện tại tường minh, quyền ghi và nguồn
READY hợp lệ. Actor chuẩn bị request; finalizer stage Job cùng Message, broker
dispatch sau commit/Edit CAS. Tối đa4 loại/tổng16 loại; config model/nguồn do
server bind, không cho model truyền scope riêng. Metadata `tool_calls` dùng
StudyRunStatusCard hiện có. Job được queue không đồng nghĩa nội dung đã tạo xong.

USER yêu cầu ghi nhớ rõ ràng có thể tạo `memory_proposals` pending cùng đáp án
nếu actor có `memory_propose:v1`. Giữ nguyên quote, bỏ PII/unsafe, owner phải
duyệt; nguồn sửa/xóa không được recall hoặc duyệt lại. Nhóm lưu room memory,
không ghi private member/personal Memori. Không thay thế vòng đời memory đầy đủ.

`image_data` chỉ chấp nhận base64 hợp lệ của JPEG, PNG, WebP hoặc GIF. Backend kiểm tra MIME khai báo khớp data URL và chữ ký file, đồng thời giới hạn kích thước decoded bằng `CHAT_MAX_IMAGE_BYTES` (mặc định 10 MiB); vi phạm trả `422` trước khi gọi provider.

Chat yêu cầu JWT và workspace membership. Rate limit dùng bộ đếm Redis dùng chung giữa các backend replica: tối đa 3 request sinh nội dung đồng thời mỗi user, 20 request/phút mỗi workspace và 30 request/phút mỗi IP. Chính sách này áp dụng đồng nhất cho SSE stream, edit/reprocess và endpoint buffered `POST /conversations/{id}/messages`. User ID dùng cho Memory/Memori và provider worker luôn là user đã xác thực của request, không phải người tạo conversation trong workspace dùng chung.

SSE có thể phát các event cũ: `progress`, `token`, `citations`, `quality_warning`, `replace_response`, `metadata`, `saved`, `done`, `error`. Nhánh Multi-Agent phát thêm envelope versioned: `run_started`, `step_started`, `evidence_found`, `verification`, `replanned`, `completed`, `failed`; mỗi event có `event_id`, `schema_version`, `run_id`, `sequence`, `occurred_at` và `payload`. Client phải xử lý `saved` để đồng bộ message ID và có thể tải lại trace đã lưu theo `run_id`. Request giống hệt đang chạy trả error code `DUPLICATE_IN_FLIGHT` trước khi lưu thêm user message. Guardrail/PII checker mặc định fail-closed và không chuyển query gốc tới provider khi checker gặp lỗi. `CHAT_RAG_RETRIEVAL_TIMEOUT_SECONDS` là ngân sách chung của truy xuất chính và toàn bộ fallback ladder, không phải timeout được nhân lại cho từng lần thử. Stream provider bị chặn bởi `CHAT_LLM_FIRST_TOKEN_TIMEOUT_SECONDS` và `CHAT_LLM_STREAM_IDLE_TIMEOUT_SECONDS`; completion không stream dùng `CHAT_LLM_COMPLETION_TIMEOUT_SECONDS`. Chi tiết exception không được gửi ra client.

Trace P0-P3 yêu cầu JWT, chủ sở hữu run và membership workspace còn hiệu lực; duyệt approval khóa hàng membership trong transaction để tránh race với thao tác xóa thành viên:

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/api/v1/agent-runs/{run_id}` | Trạng thái, plan, budget và provenance của run |
| `GET` | `/api/v1/agent-runs?conversation_id=UUID&limit=10` | Owner của room còn quyền workspace; mới nhất trước, tối đa50 independent roots; lifecycle metadata, không private config/history |
| `POST` | `/api/v1/agent-runs/{run_id}/stop` | Cancel independent root/open children và outbox nguyên tử; retry cancelled trả cùng event, terminal khác409; sai owner hoặc mất quyền404 |
| `GET` | `/api/v1/agent-runs/{run_id}/steps` | Các step đã thực thi theo thứ tự |
| `GET` | `/api/v1/agent-runs/{run_id}/events?after_sequence=0` | Event versioned để reload/reconnect và khử trùng theo sequence |
| `GET` | `/api/v1/agent-runs/{run_id}/decisions` | Claim verification và learning decision đã lưu |
| `GET` | `/api/v1/agent-runs/{run_id}/recommendations` | Đề xuất học tập cùng confidence, alternatives và trạng thái |
| `GET` | `/api/v1/agent-runs/{run_id}/approvals` | Approval thuộc run theo workspace ACL |
| `POST` | `/api/v1/agent-runs/{run_id}/approvals/{approval_id}` | Chủ run approve/reject; thao tác idempotent và được ghi event |

Lifecycle list trả mảng `AgentRunControlResponse`: `id`, `conversation_id`,
`request_message_id`, `response_message_id`, `status`, `state_version`,
`event_sequence`, `error_code`, `created_at`, `updated_at`. Hai Message ID và
`error_code` có thể `null`; không trả private config/history. `conversation_id`
là query bắt buộc; `limit` mặc định 10, nhận 1–50. FE dùng type `AgentRunControl`.

Stop không yêu cầu request body; response là envelope `AgentEventResponse`
gồm `event_id`, `schema_version`, `run_id`, `sequence`, `occurred_at`,
`event_type="failed"` và `payload` có `status="cancelled"`,
`error_code="CLIENT_CANCELLED"`. Chỉ root `independent-agents:v2` hoặc
`independent-agents:v3` được Stop; gọi bằng child `agent-actor:v1` hoặc fixed
research run trả 409. Run không tồn tại, sai owner hoặc mất quyền workspace/room
trả 404. Cancelled retry trả lại cùng terminal event; completed/refused/failed
trả 409 và giữ kết quả đã công bố.

Audit THINKPAD14/11: kiểm quyền ban đầu không đủ để Stop. Sau khi khóa và
refresh root, server kiểm lại đúng authenticated run owner, membership và
conversation cùng workspace, đúng chủ, chưa xóa mềm; giữ khóa theo thứ tự
root → membership → room → children tới commit ACK. Thu hồi quyền/xóa room/
đổi chủ trước khóa trả404 và không sửa run hoặc outbox, kể cả cancelled retry.
Nếu Stop đã giữ khóa, thay đổi quyền phải chờ ACK commit; không có ACK của
một transaction dùng quyền đã bị thu hồi trước đó.

**Stop/reconnect13/11:** actor dùng `parent_run_id` để kiểm tra root trước
model/tool/peer; admission, Markdown writes và publication giữ root lock tới
commit. Server acknowledgement là terminal event có `status=cancelled`,
`error_code=CLIENT_CANCELLED`; không khẳng định provider đã hủy compute từ xa.
Late failure/cancel không đổi trạng thái terminal. FE đọc metadata sau F5,
drain event pages bằng `after_sequence`, không tự chạy lại model. Chỉ fixed
research P3 có recovery bên dưới; interrupted dynamic actors fail visibly,
không queue/replay như fixed DAG. `wait` chưa có durable continuation.

Sau audit14/11: terminal root/child từ chối cả merge checkpoint và raw CAS,
không chỉ chặn finalizer. Public peer event kiểm actor/group/document/skill/
memory scope dưới transaction lock trước commit. Run bị xóa sau authorization
trả404. FE không gửi fixed research P3 tới independent Stop; khi selected Agent
chưa có root, báo chưa xác nhận và giữ stream để thử lại, chưa phải durable
pre-admission cancellation. Trace terminal vẫn drain quá1.000 events.

Trace chỉ lưu summary có cấu trúc, evidence, quyết định, timing và error; không lưu hoặc trả chain-of-thought. Assistant message, citation rows, learning recommendation/approval, terminal AgentRun và đúng một outbox event `completed` hoặc `failed` được commit trong cùng transaction; `AgentRun.response_message_id` liên kết run với câu trả lời đã lưu. Outbox được phát theo sequence của từng run vào Redis stream `agent-workflow-events:v1`; event hết retry cascade các successor pending sang `dead_letter`. P3 khởi chạy trong request nhưng stale non-edit run có bounded Celery recovery. Worker phải CAS-claim tokenized run lease trước khi restore `result_ready` hoặc replay bằng stable Evidence/operation IDs; delivery trùng không chạy workflow. Không resume giữa token và client disconnect vẫn cancel.

Tool Registry kiểm JSON schema đầu vào trước handler và schema `result.data` khi thành công. Sai schema trả `TOOL_INPUT_INVALID` hoặc `TOOL_OUTPUT_INVALID`, không trả nguyên input hay exception trong lỗi. Cache thành công tách theo run/user/workspace/Chat mode/nguồn đã chọn; các lời gọi cùng key được khóa trong tiến trình. Kết quả lỗi không bị cache vĩnh viễn. Đây là bảo vệ local, không thay thế ACL trong tool adapter, lease worker hoặc idempotency bền vững cho side effect.

Multi-Agent P2 phân biệt ba phạm vi evidence nội bộ: `selected_documents`, `all_documents` và `learner_only`. API vẫn nhận `document_ids` như trước; backend xác định và lưu phạm vi trong AgentRun để audit, không chuyển `None` (toàn bộ kho) thành danh sách rỗng.

### Ràng buộc bằng chứng tài liệu kho (09/11/2026)

Stream, buffered Send và Edit nhận field tùy chọn
`source_constraint: "source_only" | null` (mặc định `null`). Đây là constraint
của một yêu cầu trong Chat thống nhất, không khôi phục source modes cũ. Server
không tự suy field này từ lời nhắc. `document_ids` vẫn là ranh giới nguồn;
`null`/`[]` vẫn dùng nguồn hợp lệ trong workspace theo normalization hiện có.

Khi chọn `source_only`, server dùng P3 có kiểm claim/citation sau safety chung,
kể cả caller gửi `execution_mode=fast|rag` hoặc variant khác. Metadata phản ánh
P3 thực dùng; model chỉ định vẫn giữ nguyên. Không dùng learner-only/learner
evidence, không chạy Study action hoặc lấy kiến thức model/web để thay tài liệu.
Ảnh đính kèm/tạo ảnh và budget `max_agent_steps < 4` nhận `422` trong hợp đồng hẹp
này. Request không có field giữ behavior hiện có.

Không có evidence hợp lệ trả thông báo chưa đủ bằng chứng trong phạm vi đã truy
xuất và gợi ý bổ sung nguồn/thu hẹp câu hỏi, không có citation. Có evidence một
phần thì Critic có thể cho xuất phần kiểm chứng được. Tool/provider failure vẫn
trả lỗi thực thi, không bị đổi thành no-source. Constraint/scope được lưu trong
request metadata và P3 checkpoint; recovery/finalizer không được hạ constraint.
Source-only bỏ qua cache câu trả lời thường và kiểm lại membership, tài liệu
active, document selection cùng canonical Chunk trước khi công bố thành công.
Retrieval/critic giữ RunBudget hiện có; đây chưa phải Research/web hoặc toàn bộ
adaptive knowledge navigation. Xem [bàn giao/receipt](agent-build-2026-11-09/POLICY_AND_DOC_REVIEW.md).

Trong kết quả Multi-Agent, mảng citation công khai chỉ chứa evidence thực sự được câu trả lời cuối tham chiếu bằng `[n]`. Finalizer ánh xạ lại marker và `display_index` liên tiếp từ 1 theo danh sách nguồn được xuất bản; frontend dùng field này thay vì tự suy vị trí hoặc loại citation theo score. Việc chọn nguồn thuộc backend quality/citation gate. Citation có chunk được lưu trong bảng quan hệ; toàn bộ mảng công khai đồng thời được lưu ở `message_metadata.agent_citations`, nên evidence URL/graph/multimodal không có chunk vẫn được khôi phục khi reload hoặc lazy-load. Response citation có thể có `chunk_id=null` và giữ `evidence_id`, `modality`, `locator`, `display_index`; modal nguồn hiển thị URL và timestamp khi locator cung cấp. Toàn bộ evidence đã truy xuất vẫn được giữ trong Agent Run để audit provenance, nhưng không bị trình bày nhầm như tài liệu đã được trích dẫn.

Frontend đọc citation legacy có tên file phải giữ cả extension khi so khớp tên
đã chuẩn hóa NFC/chữ hoa-thường. `Syllabus.pdf` không thay cho `Syllabus.docx`;
nhãn thiếu extension chỉ dùng khi không mơ hồ giữa nhiều tên file. Parser vẫn
hỗ trợ nhóm/range/semicolon có giới hạn; đây là identity contract, không phải
kiểm chứng ngữ nghĩa rằng nội dung nguồn hỗ trợ mọi claim.

Standard RAG ghi `quality.citation_alignment.version=citation-alignment:v2`
khi chạy monitor Việt-Anh. Monitor ánh xạ theo `display_index` được khai báo,
không theo vị trí mảng; chỉ bỏ số thứ tự cột bảng khi parser xác nhận đủ `1..N`.
Chỉ tiêu đề ngay trước bảng có nhãn đề xuất/gợi ý được bỏ đúng số đếm khớp bảng.
Số liệu khác và yêu cầu từ nguồn vẫn phải được kiểm; điểm này là semantic proxy,
không phải kết luận entailment hoặc điểm faithfulness của benchmark.

Edit/reprocess dùng:

```http
PUT /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit
```

Backend dùng staged edit: kiểm tra quyền, rate limit và provider scope trước nhưng vẫn giữ nguyên nhánh hiện tại trong lúc sinh lại. Pipeline chỉ đọc history đứng trước message mục tiêu và không dùng rolling summary hoặc memory cache có thể chứa nhánh cũ. Agentic finalizer chỉ flush, không commit riêng. Khi nhận đủ `saved` rồi `done` mà không có `error`, backend mới commit nguyên tử việc cập nhật user message, xóa đúng các message cũ phía sau, công bố assistant/citations mới, terminal AgentRun/outbox, sửa summary và đưa các job nền vào queue. Nếu provider lỗi, stream bị ngắt, client hủy hoặc process chết trước commit, nhánh cũ được giữ nguyên; stale edit run fail closed và không được recovery worker công bố về sau.

Quản lý danh sách hội thoại hỗ trợ xóa nhiều bằng một request:

```http
GET /api/v1/chat/workspaces/{workspace_id}/conversations?limit=100&offset=0&include_archived=false
```

Response `total` là tổng số hội thoại phù hợp trong workspace, không phải số item của trang hiện tại. Web client tải tuần tự các trang 100 item và hợp nhất theo ID nên danh sách không bị giới hạn ở 50. Sau xóa đơn hoặc xóa nhiều, client loại cache của message/conversation đã xóa và revalidate cả danh sách active lẫn archived để bù item từ trang kế tiếp.

```http
POST /api/v1/chat/conversations/bulk-delete
Content-Type: application/json

{"conversation_ids":["<uuid>","<uuid>"]}
```

Request nhận từ 1 đến 100 ID, kiểm tra quyền với toàn bộ hội thoại trước khi xóa mềm trong một transaction.

## Documents và nguồn học liệu

| Method | Path | Mục đích |
|---|---|---|
| `POST` | `/api/v1/documents/upload` | Upload file qua backend |
| `POST` | `/api/v1/documents/upload-url` | Thêm nguồn Web/YouTube |
| `POST` | `/api/v1/workspaces/{workspace_id}/documents/presigned-upload` | Tạo direct upload tới MinIO |
| `POST` | `/api/v1/documents/{document_id}/presigned-confirm` | Xác nhận direct upload và dispatch worker |
| `GET` | `/api/v1/documents` | Danh sách học liệu theo workspace/filter |
| `GET` | `/api/v1/documents/{document_id}` | Chi tiết học liệu |
| `GET` | `/api/v1/documents/{document_id}/text` | Nội dung đã trích xuất |
| `GET` | `/api/v1/documents/{document_id}/chunks` | Chunk đã index |
| `GET` | `/api/v1/documents/{document_id}/download` | Tải file gốc |
| `POST` | `/api/v1/documents/{document_id}/reindex` | Chạy index lại |
| `POST` | `/api/v1/documents/{document_id}/retry-enrichment` | Chạy lại riêng Graph RAG enrichment cho tài liệu `READY_BASIC` |

Upload file hỗ trợ audio nhưng không nhận video đầu vào. `upload-url` dành cho
trang Web và YouTube; YouTube được xử lý như nguồn transcript, không phải luồng
hiểu hình ảnh video. Video cũ vẫn có thể xem nhưng endpoint `reindex` từ chối
xử lý lại.
Knowledge Base loại đủ chín đuôi video khỏi file picker và từ chối trước POST;
API trả 415 nếu ép gửi. Lỗi validation đã thông báo theo file không nhận thêm
toast tổng kết trùng; file rỗng có thông báo riêng theo ngôn ngữ giao diện.

`upload-url` kiểm tra URL công khai trước khi tạo object, Document hoặc Job:
chặn loopback/private/link-local, userinfo và cổng không được phép. DNS preflight
giới hạn 5 giây; timeout trả lỗi, không nhận vào hàng đợi. Sau đó API lưu nguồn
chờ xử lý; worker mới tải/trích xuất, kiểm lại đích và từng redirect để không
tin riêng kết quả DNS ban đầu. Phân loại YouTube dùng ranh giới hostname,
không nhận domain giả chỉ vì kết thúc bằng chuỗi `youtube.com`.
FE cũng dùng URL parser, HTTP(S) và ranh giới hostname chính xác/subdomain để
gửi `source_type`; `evilyoutube.com` hoặc `notyoutu.be` là web, không là YouTube.
Phân loại FE không thay kiểm quyền, URL public, DNS và redirect ở backend.

Hai flow upload file đều so checksum trong workspace. Nội dung đã tồn tại trả
`409 Conflict`, xóa placeholder/object mới và không dispatch thêm OCR job.
Frontend chỉ fallback từ presigned sang FormData khi direct upload thực sự
không khả dụng; lỗi quyền, định dạng hoặc duplicate không bị gửi lại lần hai.

`retry-enrichment` dùng structured output của phiên bản mới nhất, không OCR, chunk hay tạo phiên bản tài liệu mới. Endpoint yêu cầu quyền ghi trong workspace, tái sử dụng job `ENRICHMENT` đang hoạt động để chống bấm trùng và trả `409` nếu tài liệu không ở `READY_BASIC` hoặc chưa có structured output.

`ChunkResponse` gồm page range, bounding box, section title/path, timestamp
audio/video, parser, chunk type và source metadata. Đây là contract provenance
cho citation; client không được suy ra số trang từ thứ tự chunk.

`GET /api/v1/documents` và `GET /api/v1/documents/{document_id}` trả thêm
`index_capabilities`. Mỗi key `text|visual|table|temporal|graph` có `status`,
`model_name`, `item_count`, `error_code` và `details_json`. Trạng thái gồm
`pending`, `ready`, `degraded`, `failed`, `not_applicable`. Đây là readiness
theo từng kênh, không thay thế `Document.status`: text có thể `ready` trong khi
visual `degraded`, và UI phải hiển thị đúng tình trạng này.

Ảnh/bảng được truy xuất bằng chỉ mục native riêng nhưng kết quả luôn mang
`artifact_id`, modality, locator và một `parent_chunk_id` canonical. Vì vậy SSE
citation và bảng `citations` chỉ công bố nguồn có chunk thật; Agent trace có thể
giữ locator ảnh/bảng đầy đủ. Audio/video hiện được biểu diễn bằng transcript có
timestamp (`temporal`), chưa có native waveform/video embedding.

Chat citation responses and SSE citation metadata include `page`, `page_end`
and `provenance[]`. Exact duplicate content therefore remains one ranked
source while clients can display every page/layout/timestamp occurrence.
Page ranges are resolved from `provenance[]` at read time, including existing
schema-v2 chunks whose stored range predates this contract.

### Organization and retrieval scope

Document tags are retired. Each role previously served by tags now has one
explicit contract:

- `Document.source` identifies how a document entered the system.
- `Document.category_id` organizes learning materials in the UI.
- `document_ids` scopes Chat, Study, vector, PostgreSQL full-text (`bm25`
  compatibility channel), native visual/table and Graph retrieval.
- `document_ids` plus `source_chunks_json` preserve Study artifact provenance.
- `Chunk.topics` remains AI-extracted content metadata; it is not a user tag or
  an authorization boundary.

In Chat, a selected category is resolved to the current ready document IDs
before submission. In Transformations, category narrows the source list and
the request carries the document IDs explicitly selected from that list. The
backend still validates every document against the authenticated workspace.
Without a source selection, retrieval uses the permitted workspace scope.

All `/api/v1/categories` endpoints enforce current workspace membership.
Owner/editor/viewer may list categories; create/update/delete, refresh summary,
auto-categorize and assign/unassign require owner/editor. A global admin has no
implicit membership bypass on this normal API. Document/category workspace IDs
must match for assignment, including when the caller belongs to both workspaces.
Category counts and summary inputs also filter document workspace IDs. Legacy
foreign category assignments may be cleared, but do not trigger foreign summary
refresh. These runtime checks do not replace browser acceptance of category UI.

## Study artifacts

**Storage authorization, 25/10:** `POST /study/artifacts` rejects client metadata
containing `export_assets`, `export_jobs`, `visual_assets` or `visual_shots` with
HTTP 422 before inserting a row. These fields are server-managed. Every cached
export/image read, renderer read and referenced-object deletion independently
requires a canonical key under `study-artifacts/{creator_id}/{artifact_id}/`.
Traversal, backslashes, empty path components and foreign namespaces are denied,
including unsafe metadata persisted before the fix. Invalid export references
are not advertised as download-ready; Markdown can regenerate its own export.
Historical two-account failing controls are preserved in the
[acceptance report](reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md).
Artifact-row ACL and object authorization remain separate checks.

Các transformation dùng API `/api/v1/study` và lưu kết quả vào PostgreSQL:

| Method | Path | Mục đích |
|---|---|---|
| `POST` | `/api/v1/study/runs` | Tạo transformation run bền vững và enqueue Celery Study |
| `GET` | `/api/v1/study/runs` | Khôi phục danh sách run và tiến độ sau reload |
| `GET` | `/api/v1/study/runs/{run_id}` | Đọc trạng thái, trace, quality và result reference |
| `POST` | `/api/v1/study/runs/{run_id}/cancel` | Hủy run đang hoạt động theo checkpoint |
| `POST` | `/api/v1/study/runs/{run_id}/retry` | Chạy lại run thất bại trong giới hạn attempt |
| `DELETE` | `/api/v1/study/runs/{run_id}` | Xóa run đã kết thúc |
| `GET/POST` | `/api/v1/study/artifacts` | Liệt kê hoặc lưu artifact |
| `POST` | `/api/v1/study/artifacts/generate` | API sinh đồng bộ tương thích cũ; UI Transformations dùng `/runs` |
| `DELETE` | `/api/v1/study/artifacts/{artifact_id}` | Xóa artifact |
| `POST` | `/api/v1/study/results/bulk-delete` | Xóa tối đa 100 run đã kết thúc, artifact, quiz hoặc bộ flashcard trong một transaction |
| `GET` | `/api/v1/study/artifacts/{artifact_id}/download` | Xuất đúng định dạng hỗ trợ |
| `POST` | `/api/v1/study/artifacts/{artifact_id}/export` | Xếp render MP3/MP4; kiểm lại object cache, khôi phục job stale có khóa chống trùng |
| `GET` | `/api/v1/study/artifacts/{artifact_id}/export/status` | Theo dõi render và khả năng tải về |
| `PATCH` | `/api/v1/study/artifacts/{artifact_id}/progress` | Lưu tiến độ học |
| `GET/POST` | `/api/v1/study/quizzes` | Quiz |
| `GET/POST` | `/api/v1/study/flashcards` | Flashcard |
| `PATCH` | `/api/v1/study/quizzes/{quiz_id}/attempt` | Lưu attempt với `idempotency_key`; retry không tạo observation trùng |
| `PATCH` | `/api/v1/study/flashcards/{deck_id}/cards/{card_id}` | Lưu trạng thái ôn với `idempotency_key`; cập nhật cả card JSON và `LearnerMastery.next_review_at` |
| `POST` | `/api/v1/study/outputs/notebook` | Lưu output vào sổ tay học tập |

Study run idempotency (source update 01/11): the same scoped key must identify
the same request payload. Changing instruction, model, source, task type, count
or output language returns HTTP 422 without replacing the existing job or
dispatching new work. Only `parent_trace_id` is excluded as retry correlation.
The original pre-snapshot request fingerprint is retained in job metadata, so
retrying an implicit all-ready selection uses its original document snapshot,
not newly added sources. Replays still validate that those sources are ready.
Legacy rows without a fingerprint require a match against their stored config;
an ambiguous legacy retry is rejected rather than silently reinterpreted.
Source edits and isolated tests do not certify that serving workers reloaded it.

Notebook save locks and refreshes the owned artifact/quiz/deck row before reading
`notebook_saved`. The note and saved marker commit in one transaction; concurrent
repeats return `already_saved=true` without creating another note. Progress writes
also lock/refresh before merging metadata. Enrichment publication follows commit;
this response is not a guarantee that asynchronous enrichment has finished.

For Auto lesson images, one bounded correction may edit the actual failed raw
image using the caller's Cloudflare reference-image route. The original image
hash/provider/OCR failure is retained in `quality_repair`; the corrected image
must pass the unchanged OCR gate and `lesson-reference-fidelity:v1`: normalized
mean RGB difference <=0.08 and layout hash distance <=0.12 from the actual input.
Both appearance measures must pass; these are conservative heuristics, not
semantic or source verification. Repaired assets without this attestation cannot
be reused, counted ready or exported under `lesson-image-text:v3`.
Explicit model selections stay pinned. A single
passing image does not certify complete video generation or an MP4 export.

Quiz attempt requires `answers`, an ordered array of integer option indices or
`null` for an unanswered question, plus `idempotency_key` (8-100 characters).
The backend grades against the locked, refreshed `questions_json`; `null` earns
zero. Wrong count, invalid option, boolean/string/float indices, missing answers
or a malformed stored key return HTTP 422 without score/history/observation writes.
Legacy `score`/`total` fields may accompany answers but never determine the grade;
summary-only requests now return 422. Deploy the matching frontend/API together.
Quiz attempts and flashcard review/reset refresh the ORM row after acquiring
the write lock, so a waiting request cannot overwrite a newer best score or
review count with a previously loaded snapshot. Unchanged retries are idempotent;
reusing an attempt key for different answers returns 422. New attempt and
observation metadata retain the answer vector and `server-quiz-grading:v1`.
Historical summary-only rows are not rewritten or retroactively certified.
This is self-study grading, not proctoring: users can inspect the supplied answer key.

`POST /api/v1/study/runs` nhận thêm `output_language` (`vi`/`en`). Với `mock_exam`, client truyền `multiple_choice_count` và `essay_count`; với `summary`, client truyền `summary_level` (`short`/`standard`/`detailed`). Đây đều là trường có kiểu nên backend không dựa vào prompt tự do để xác định contract. System contract theo artifact được backend quản lý, còn `instruction` chỉ là tùy chỉnh cấp người dùng.

Khi trả `mock_exam` qua API artifact, `render_payload` được tách lại từ `content_markdown` gốc để đáp án cũ giữ đúng Markdown nhấn mạnh và không gộp nhầm tiêu đề phần tiếp theo vào lời giải. Không ghi đè bản gốc trong DB.

Trong Xưởng học tập, `output_language` được chọn riêng cho từng workspace (Vi/En), mặc định theo ngôn ngữ giao diện nếu chưa chọn. Video bài giảng kiểm tra cả lời dẫn và chữ cảnh trước khi xuất; giọng MP4/MP3 chọn theo ngôn ngữ đã lưu trong artifact.

Retry run chỉ chấp nhận `ERROR` và attempt còn lại; backend đặt `QUEUED/retry_queued`, xóa Celery task ID cũ và ghi dispatch `pending` trước khi enqueue. Với model Study đã ngừng hỗ trợ, generation thử lại tối đa một lần qua Auto routing; lỗi khác không bị che. Bài giảng 5 phút có structural fallback bám nguồn sau một lượt correction không đạt; vẫn phải qua quality gate. Scene ảnh lỗi không bị tính vào `visual_count`; `visual_status` là `ready`, `partial` hoặc `unavailable`. API tạo lại ảnh đơn lẻ trả `429` cho quota/rate-limit từ provider.

Dịch nguồn trong fallback kiểm nguyên văn từng số và số lần xuất hiện, cho phép
đổi thứ tự mệnh đề nhưng không đổi số liệu. Đoạn dịch sai số, quá ngắn hoặc sai
ngôn ngữ dùng chung tối đa một lần sửa riêng cho mỗi đoạn, với marker duy nhất
cho từng literal số. Không thêm một retry cho từng loại lỗi. Chỉ khôi phục số khi đủ mỗi marker
đúng một lần, rồi kiểm lại tập số, ngôn ngữ/độ dài và kiểm chứng nguồn gốc như cũ.
Thiếu/trùng marker hoặc thêm số vẫn chặn. Metadata `source_translation_repairs`
lưu chỉ số đoạn, method `literal-number-markers:v1` khi chỉ sai số hoặc
`passage-contract:v1` kèm reasons cho lỗi độ dài/ngôn ngữ, và provider/model thực;
không thay thế bằng chứng ngữ nghĩa hoặc đánh giá độc lập.

Fallback lời dẫn dùng heuristic `narrative-prose:v2` để không đọc OCR trục số,
bảng thô hoặc nhãn sơ đồ ngắn thành đoạn văn. Các chunk gốc vẫn giữ nguyên để
kiểm chứng; `narration_source_filter` ghi ID/reason bị loại khỏi lời dẫn, không
phải xóa bằng chứng. Đuôi câu thiếu dấu kết thúc được bỏ khỏi lời dẫn với reason
`incomplete_sentence_tail`, không nối sang chunk khác để đoán phần thiếu.
Ghép bảy đoạn từ câu hoàn chỉnh, mỗi đoạn ít nhất 80 từ, trong cùng giới hạn
22000 ký tự nguồn; không cắt cứng mỗi 80 từ qua giữa công thức/câu.
`narration_source_passages` ghi `complete-sentences:v1`, số câu nguồn và độ dài
các đoạn sau dịch. Phần văn xuôi còn lại vẫn phải đủ bảy đoạn, đúng ngôn ngữ và
qua kiểm chứng nguồn; thiếu dữ kiện thì từ chối, không thêm câu để đủ thời lượng.
Heuristic này chỉ chọn lời dẫn fallback: ít nhất 12 token, ít nhất 8 token chứa
ba chữ cái liên tiếp và tỷ lệ token như vậy >=35%; cần 40 token hoặc dấu kết
câu sau từ, không nhận block bắt đầu bằng `|`. Đây không phải bộ sửa OCR hay
phân loại ngữ nghĩa; có thể bỏ qua đoạn nhiều công thức, nhưng không xóa nguồn.
Đề cương có khoảng số chủ đề rõ trong prompt đã lưu (ví dụ `5-10 chủ đề` hoặc
`5 to 10 topics`) bị FAIL/correction nếu nằm ngoài khoảng, thay vì DONE với ba
chủ đề. Đây không phải bộ hiểu mọi ràng buộc bằng ngôn ngữ tự nhiên.

Contract hiện tại `study-artifact-v13` kế thừa hướng dẫn podcast của v11 và FAQ/coverage của v12, bổ sung comparison JSON bên dưới. FAQ phải chọn câu hỏi có cả đáp án, giải thích và ví dụ được nguồn hỗ trợ; excerpt không chứng minh điều toàn tài liệu không có. Sổ tay/đề cương phải dành chỗ cho đủ mục cuối, không thay bằng lịch học. Đây là hướng dẫn generation, không nới quality gate hoặc chứng minh mọi lượt sẽ đạt.

Với podcast 5-7 phút, prompt nhắm 900-1250 tiếng Việt hoặc 700-950 từ Anh, 24-36 lượt thoại; đây chỉ là heuristic, không là gate thời lượng MP3. Video vẫn sinh dàn ý và bảy cảnh qua tám request JSON, tối đa 1000 output token/request; mỗi cảnh dự kiến 40 giây. Prompt cảnh yêu cầu 115-135 tiếng Việt tách bằng khoảng trắng, hoặc 85-105 từ tiếng Anh. Các số này là ước lượng kịch bản, không phải bằng chứng thời lượng media thực. Mỗi cảnh nhận nguyên nguồn đã chọn; dàn ý không phải bằng chứng. `generation_calls` ghi provider/model từng bước; thiếu cảnh hoặc provider lỗi không thành kịch bản hoàn chỉnh.

Review nguồn `original-source-review:v6` kiểm toàn cảnh video hoặc toàn phân đoạn podcast, giữ mọi lời thoại và chữ ngoài schema. Prompt lần đầu và lần sửa cùng yêu cầu mảng object `source_index` dạng số nguyên, không chép đoạn nguồn vào JSON. Adapter chuẩn hóa ID số nguyên đơn lẻ trong mảng evidence thành object tương đương rồi kiểm phạm vi; không ép chuỗi, boolean hoặc null thành ID. Server ánh xạ ID hợp lệ về nguyên văn; không đổi verdict unsupported thành supported. Quote từ phản hồi cũ chỉ được chấp nhận nếu khớp nguồn thật. Chỉ dòng thời lượng dự kiến chính xác của cảnh là metadata trình bày. Batch và retry giữ nguyên ranh giới unit; một khẳng định thiếu nguồn làm cả unit fail. Lời thoại khác chỉ giúp giải tham chiếu, không là bằng chứng. Mọi unit cần verdict. Unsupported, thiếu coverage và số liệu sai vẫn chặn output. Các Markdown renderer của học ngay hỗ trợ GFM và toán KaTeX với `trust: false`.

Review từ 26/10 là `original-source-review:v8`, kế thừa v6/v7 và thêm flashcard: mỗi cặp front/back là một unit đầy đủ, kiểm bằng nguồn gốc khi lexical overlap thấp. Lịch học gom theo toàn ngày để không vượt số unit do từng dòng checklist; vẫn giữ mọi dòng nội dung và số liệu, giới hạn ký tự không tăng. Không bỏ câu hỏi hoặc đổi verdict để qua gate. Đề cương vẫn gom theo toàn chủ đề; ưu tiên/trọng số/hoạt động là phân bổ học tập đề xuất, không phải thông tin về đề thi chính thức.

Prompt `study-artifact-v13` dựng bảng comparison từ JSON đã kiểm: 3-8 tiêu chí khác nhau, mỗi hàng đủ số cột nguồn, đủ ba phần tổng hợp. Tên/thứ tự nguồn do server lấy từ document đã chọn, không do model tự đặt. Markdown escape dấu pipe được parser giữ như nội dung ô, không tạo cột mới. Nội dung vẫn qua gate semantic/numeric bình thường. Các lời gọi verifier/storyboard JSON nội bộ được bọc trong Study text envelope trước routing; từ render/draw trong dữ liệu không thể chuyển sang model ảnh.

So sánh nguồn yêu cầu ít nhất hai document ID khác nhau, đã kiểm quyền và có nội dung đọc được. Một ID lặp không đủ; từ chối trước khi tạo Job/gọi model. Generation dùng lấy chunk cân bằng giữa nguồn thay vì chỉ lấy top hybrid của một file. Unicode được chuẩn hóa NFC; nhãn speaker có dấu hai chấm trong/ngoài bold và heading ngày bold được chuẩn hóa tương đương. Podcast giữ các dòng tiếp của lời thoại, không tự tạo hai người nói từ những đoạn văn độc thoại.

Các request Gemini non-lite có output budget không quá 8192 token đặt thinking budget tường minh; không để suy luận động làm cạn phần trả lời có cấu trúc. Tổng maxOutputTokens vẫn giữ giới hạn caller. Model có thinking budget hiệu chuẩn và request đủ lớn vẫn dùng policy riêng.

Khi xuất MP4, frame đã lưu của từng shot được giữ nguyên, không phủ thêm toàn bộ lời dẫn lên hình; lời dẫn nằm ở audio. Shot mới có tiêu đề/nhãn được ghép sẵn bằng renderer, shot cũ chỉ có minh họa vẫn xem/xuất như trước. Nút tải chỉ trả file media sau background export hoàn tất. Trạng thái script DONE không chứng minh MP4 đúng thời lượng hoặc chất lượng hình ảnh.

Cập nhật video 26/10/2026: worker lập các batch tối đa năm shot bám từng đoạn lời dẫn,
lưu theo revision của script, không gửi nguyên tiêu đề/lời dẫn/công thức sang model ảnh.
Storyboard hiện dùng `lesson-visual-plan:v14` + `lesson-explainer-art:v1`: mỗi shot có
`description`, `composition`, `purpose` nội bộ và `slide`. Slide chọn bố cục
`process`, `comparison` hoặc `focus`, gồm headline, 1-4 labels và takeaway.
Backend tạo sẵn các đoạn trích có giới hạn. Headline/takeaway chọn ID số nguyên
theo mảng `slide_text`; không nhận ID chuỗi/boolean/ngoài phạm vi. Planner chọn
`label_ids` từ tối đa 32 `slide_text.label_choices` nguyên văn, không viết lại nhãn.
Mô tả ảnh/bố cục không được yêu cầu bề mặt có nhãn, công thức hoặc bảng chú giải
có chữ, kể cả khi không ghi nội dung chữ cụ thể. Validator chặn trước model ảnh,
bao gồm biểu thức viết bằng lời như `y equals zero`; công thức nguyên văn chỉ
do renderer xử lý. Ví dụ gợi ý dùng thẻ trống thay bảng dữ liệu có thể sinh chữ.
feedback chỉ rõ shot/trường/cụm từ bị từ chối. Correction nhận lại các shot sai
qua `previous_invalid_shots` dưới dạng dữ liệu không tin cậy, không gửi lại phần
đã đạt. `purpose` là metadata nội bộ, không gửi sang model ảnh.
Ví dụ JSON dùng một layout hợp lệ (`focus`, một nhãn); lỗi layout ghi rõ shot,
số nhãn bắt buộc và số thực tế. Không tự đổi layout để hợp thức hóa output sai.
Giữ nguyên một correction/batch và gate OCR raw art sau sinh/edit.
Chia shot dùng `sentence-boundaries:v1`: ưu tiên hết câu, rồi mệnh đề khi đủ
ranh giới; thiếu dấu câu thì chia cân bằng như legacy. Không đổi/trùng/mất từ.
Version tham gia revision storyboard để không tái dùng plan lệch đoạn lời dẫn;
export vẫn từ chối ảnh có narration không khớp. Không coi heuristic dấu câu là
bảo đảm đã hiểu nghĩa hoặc khôi phục công thức OCR bị thiếu.
Các quote dạng chuỗi cũ vẫn kiểm nghiêm ngặt: backend khớp chuỗi token, không phân biệt hoa/thường rồi
khôi phục nguyên văn từ nguồn. Không bỏ dấu hoặc xóa toán tử để ép khớp; paraphrase
và số liệu không có trong nguồn bị từ chối. Nhãn legacy không bị ép theo chunk cắt sẵn;
headline/takeaway có tối đa 32 lựa chọn nguồn mỗi mảng để giới hạn context planner.
Backend lưu headline/labels/takeaway đã ánh xạ dạng chuỗi để render.
Headline lấy từ title cảnh hoặc đúng đoạn narration; labels và
takeaway chỉ từ đoạn narration đó. Không cho LaTeX/dollar/backtick markup; số và
biểu thức Unicode thường có trong nguồn được dựng bằng font, không giao AI vẽ.
Nhãn không phải đoạn trích hợp lệ bị từ chối, không tự sinh nội dung thay thế.
Nếu batch thiếu/sai một số shot, correction chỉ nhận các ID thiếu/sai; các shot
đã qua kiểm giữ trong RAM. Sau correction, toàn batch được kiểm lại đủ ID và
trùng mô tả; không công bố prefix hoặc suy nội dung cho shot thiếu. Vẫn tối đa
một correction/batch, comparison đúng hai nhãn, process hai đến bốn, focus một
đến bốn. Nếu lỗi xuyên batch thì yêu cầu lại cả batch, không tự đổi layout.
Chỉ description/composition và kiểu/số nhóm bố cục được gửi sang model ảnh;
không gửi chữ slide để AI vẽ. Planner được sửa JSON/contract tối đa một lần.
Parser thử JSON chuẩn trước, rồi `json_repair` sẵn có để sửa cú pháp; sau sửa vẫn
kiểm đủ trường/shot, ID và bố cục. `json_parse_mode` ghi strict hay syntax_repaired.
Bản echo trùng ID chỉ được gộp khi toàn bộ object giống hệt; ghi số lượng vào
`identical_duplicates_ignored`. ID trùng nhưng nội dung khác hoặc thiếu shot vẫn lỗi.
Mô tả nội bộ giới hạn 80-1200 ký tự, composition 30-400, purpose 30-300; các giới
hạn chữ hiển thị trên slide vẫn riêng và không được tăng theo mô tả minh họa.
Ngân sách output 5000 token/request, tối đa một correction mỗi batch. Chỉ lưu plan
khi đủ mọi ID toàn video và không trùng mô tả giữa các batch; batch cuối lỗi không
publish prefix đã đạt. Metadata ghi từng batch/model/attempt. Cache xét cả version
phong cách và revision. Prompt hash v5 bao gồm slide spec và renderer version.
Ảnh minh họa flat qua OCR trước; renderer `lesson-explainer:v1` mới ghép chữ bằng
font Unicode thành PNG 1280x720. PNG đó được dùng chung cho UI và MP4, không có
hai bộ layout khác nhau. Lưu `slide_render`, `illustration_hash`, `image_hash`
và scope OCR `ai_illustration_before_composition`. Đổi nhãn không được che ảnh AI trùng.
Đổi phong cách không tự xóa video đã xuất; chỉ tạo/tạo lại shot mới dùng prompt mới,
và việc ghi shot mới thành công mới vô hiệu cache MP4 như trước.
Job bài giảng mới dùng luồng 15-20 shot này; artifact legacy một ảnh/cảnh vẫn
giữ nhánh cũ, không tự migrate hoặc đổi hình chỉ vì triển khai renderer mới.
GET visual/shot trả `Cache-Control: private, no-store`; frontend cũng fetch
`cache: 'no-store'` vì cùng URL có thể trỏ đến frame mới sau regeneration.
Lớp minh họa AI phải qua `lesson-image-text:v3`; ảnh thuộc policy cũ cần tạo lại trước khi export.
Chốt OCR phát hiện chữ rõ/số và một số biểu thức, không phải kiểm chứng nội dung khoa học.
Quota, ảnh bị chốt chất lượng loại và lỗi provider có thông báo riêng; retry giữ checkpoint.
MP4 dùng policy `lesson-mp4:v3`: bắt buộc policy ảnh hiện hành, đo cả hình/tiếng/container, kiểm 240-360 giây và sai lệch
tối đa 0,5 giây so với target. Chỉnh tốc độ lời dẫn giới hạn 0,8-1,2; không chèn khoảng lặng.
Cache MP4 cũ không được báo download-ready; GET download trả 409 cho tới khi export mới đạt.

Export đo audio bằng `ffprobe`. MP4 ưu tiên tổng thời lượng dự kiến. Nếu khớp
mốc dự kiến đòi chỉnh tốc độ quá 20%, chọn mốc dựa trên audio thực trong 241-359
giây; vẫn từ chối nếu không thể đạt bằng `atempo` 0,8-1,2. Không ép riêng từng
cảnh về 40 giây hoặc chèn im lặng; mỗi shot khớp audio đã đo. Với podcast có thời
lượng phút rõ trong prompt, chỉ điều chỉnh khi
audio nằm ngoài khoảng yêu cầu, về biên gần nhất. Nếu cần điều chỉnh vượt giới
hạn này, export lỗi và yêu cầu tạo lại lời thoại, không kéo giãn cực đoan. File
export cũ đã cache không tự bị xóa hay render lại; kiểm bản mới cần export mới.

Lớp AI của shot mới dùng OCR policy `lesson-image-text:v3` và Tesseract `eng+vie` (timeout
30 giây, một thread) trước khi ghép chữ và upload. Cổng kiểm chặn mật độ chữ cao, từ rõ và
token số/công thức; thử tạo lại có giới hạn với phản hồi cấm lettering, vẫn lỗi
trả `422`, không lưu ảnh bị loại. Engine không khả dụng thì fail closed. Asset lưu
`image_quality`, `generation_prompt_hash`, số lần tạo và hash ảnh. Đây chỉ là chốt
tuân thủ lớp AI không có lettering lỗi, không cấm chữ hợp lệ do renderer ghép,
không chứng nhận diagram đúng khoa học; ảnh cũ không
tự được kiểm lại và OCR không nhận ra mọi loại chữ/công thức sai.

V8 yêu cầu kế hoạch học có ít nhất ba ngày và thời lượng số dương cho mỗi ngày; thiếu/sai thời lượng là lỗi contract, không chỉ cảnh báo. Reviewer không coi riêng dòng metadata `**Thời lượng:** 60 phút`/`**Duration:** 60 minutes` là dữ kiện nguồn. Các số trong task, văn xuôi, blockquote hoặc placeholder `N` vẫn được kiểm. Đọc chú giải nhận blockquote theo đúng prompt, không bắt thêm chữ “trích”; vẫn cần ít nhất hai excerpt kèm annotation và các mục bắt buộc khác.

CloudCode nhận `imageConfig.aspectRatio` từ kích thước ảnh yêu cầu. Sau khi model tạo ảnh, worker khóa row ngắn để gộp manifest mới nhất; không giữ khóa trong lúc gọi provider. Nếu script/shot plan đổi, ảnh cũ bị loại; hai request không được ghi đè mất shot của nhau. Export giữ advisory lock trong suốt render và kiểm task ID trước khi ghi kết quả. POST export dùng lease 5 phút cho queued/retry, 30 phút cho processing; hết lease chỉ enqueue lại khi không có renderer giữ khóa. Cache có key nhưng object đã mất được loại khỏi metadata và dựng lại khi POST; trạng thái active còn lease không tạo job trùng. Đây là hành vi triển khai, không thay thế kiểm tra MP4 live.

Study Auto phân loại theo `user_preferences` trong JSON task envelope hợp lệ, không theo `source_material`, tiêu đề artifact hoặc draft cũ. Nội dung nguồn/draft vẫn gửi nguyên cho generation và verification. Chọn model explicit, deadline và các gate nguồn không đổi.

## Memory review API

Các sự kiện do AI trích từ hội thoại không trở thành bộ nhớ dài hạn ngay. Worker chỉ ghi ứng viên vào `memori_pending_facts`; ứng viên không tham gia recall hoặc knowledge graph cho đến khi người dùng duyệt.

`POST /api/v1/memori/recall` defaults a missing `entity_id` to the authenticated
caller, never to all workspace members or the conversation creator. An explicit
entity still uses the router's personal/admin policy. A supplied conversation
must exist in the requested workspace and not be deleted; mismatch returns 404.

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/api/v1/memori/pending-facts/{entity_id}` | Liệt kê ứng viên chờ duyệt theo user/workspace |
| `POST` | `/api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve` | Duyệt với `importance_score` từ 0 đến 10, tạo long-term fact và xếp enrichment vào queue |
| `DELETE` | `/api/v1/memori/pending-facts/{entity_id}/{candidate_id}` | Bỏ ứng viên, không tạo fact hoặc quan hệ graph |
| `POST` | `/api/v1/memori/facts/bulk-delete` | Xóa tối đa 100 sự kiện và dọn quan hệ graph không còn bằng chứng |

Ba endpoint đều yêu cầu JWT, membership của workspace và quyền sở hữu `entity_id`. Response ứng viên có `content_vi`, `content_en`, `source_language` bên cạnh `content` tương thích ngược. Việc duyệt tạo fact với `memory_type=memory`, `source_type=conversation`; embedding và semantic triples được xử lý nền sau khi transaction đã commit. Triple được liên kết tới fact nguồn, vì vậy xóa fact không còn dựa trên phép so khớp chuỗi.

`GET /api/v1/memori/knowledge-graph/{entity_id}` mặc định chỉ trả quan hệ có bằng chứng fact hoặc quan hệ được thêm trực tiếp (`source_type=direct`). Tham số quản trị `include_unlinked=true` mở thêm các quan hệ legacy chưa có provenance để kiểm toán. `POST /api/v1/memori/triples/{entity_id}` gắn `source_type=direct` theo mặc định.

## Các nhóm API khác

CloudCode routes `gemini-3-flash-agent`, `gemini-3.5-flash-low` and `gemini-3.5-flash-extra-low` returned `MODEL_UNAVAILABLE` in the recorded manual smoke test. These IDs and aliases pointing to them are removed from `/models`, `/cloudcode/accounts` model lists, Auto candidates and manual selection, even if old account quota records still contain them. Historical usage remains for diagnostics; exhausted quota on another model is not treated as retirement.

Current OpenRouter contract: `/apikeys` accepts the user-owned `openrouter` key, validates it with `GET /api/v1/key`, and requires `GET /api/v1/models` to list `openrouter/free` with zero prompt/completion prices and text output. Only that route is published by `/models` and callable for chat; explicit model selection is strict. It is appended as an Auto text fallback after existing keyed providers. No OpenRouter image model is advertised as free. Hugging Face is no longer an accepted key provider or image-generation fallback; saved `sdxl` selections fail explicitly. Cloudflare FLUX, CloudCode image and configured Stability remain image routes. Older Hugging Face sections below describe the pre-removal integration and are retained only as historical context.

Gemini API `gemini-3.1-pro-preview` is no longer published in `/models` or accepted by strict model selection because the configured API keys have no usable free-tier quota for it. This does not remove the separate CloudCode `gemini-3.1-pro-*` routes. Gemini API `gemini-3.6-flash` remains available when the user's key has capacity.

| Prefix | Chức năng |
|---|---|
| `/api/v1/workspaces` | Workspace, thành viên và quyền |
| `/api/v1/memori` | Bộ nhớ dài hạn, sổ tay và knowledge graph |
| `/api/v1/search` | Progressive/hybrid search |
| `/api/v1/tools` | Document metadata và analytics tools |
| `/api/v1/apikeys` | API key theo người dùng |
| `/api/v1/cloudcode` | CloudCode OAuth, account, quota và generation |
| `/api/v1/models` | Model catalog và availability |
| `/api/v1/providers` | Trạng thái provider/account |
| `/api/v1/images` | Image generation |
| `/api/v1/voice` | Speech-to-text |
| `/api/v1/feedback` | Like, dislike và report |
| `/api/v1/notifications` | Notification inbox |
| `/api/v1/admin` | Quản lý người dùng dành cho admin |
| `/api/v1/health` | Health cơ bản và chi tiết |

Chuông thông báo đọc `GET /api/v1/notifications/inbox` và đánh dấu đã đọc bằng `PUT /api/v1/notifications/{id}/read` hoặc `PUT /api/v1/notifications/read-all`. Khi Study Job hoàn tất/thất bại, Index Job hoàn tất hoặc OCR/Index thất bại ở lần cuối, notification được ghi cùng transaction với trạng thái Job. Agent chỉ tạo notification phê duyệt khi kết quả completed đã được finalizer lưu; liên kết mở đúng workspace và conversation. Bản ghi có ID ổn định theo sự kiện/người nhận để retry không tạo trùng và không chứa lỗi provider thô. Chỉ người còn quyền workspace mới nhận thông báo Job.

`POST /api/v1/notifications/review-reminder?timezone_name=Asia/Bangkok` dành cho tùy chọn nhắc ôn tập trong chuông, trả `{ "created": boolean }`. Tùy chọn được lưu trên thiết bị theo user, mặc định tắt. Khi mở ứng dụng sau 18:00 giờ địa phương, frontend kiểm tra tối đa mỗi giờ; API chỉ tạo một thông báo/ngày nếu có LearnerMastery đến hạn trong workspace còn quyền và không có thông báo ôn tập chưa đọc. Không có push/email hoặc lịch chạy nền khi trình duyệt đóng.

CloudCode uses Daily -> Sandbox -> Prod for generation, streaming and account metadata. The egress User-Agent and request `userAgent` use the Antigravity Hub 2.17.0 signature with the runtime OS/architecture; stale `x-client-name` and `x-client-version` headers are not sent. This is a compatibility setting, not a subscription workaround: a confirmed `403 SUBSCRIPTION_REQUIRED` is an upstream account entitlement failure. Only 404, 408, 5xx and network failures try the next endpoint; 400/403/429 do not. A generic 429 without a reset timestamp gets a short account/model cooldown (5 seconds); Auto can rotate to another eligible account/model within the bounded request attempt limit, even after two such failures. A CloudCode quota error or missing account in one request does not disable the whole provider for other users or models. An explicit individual-quota reset retains the upstream reset time. HTTP 200 responses carrying an upstream error, SSE error events and empty SSE streams are failures, not assistant text. Empty chunks are ignored; a pre-token empty stream can fall through to the next Auto provider, but a manual model remains strict. Streaming is never retried after any assistant output was emitted. `/models` builds CloudCode rows only from supported upstream IDs reported by a visible account, including aliases whose exact upstream is reported. No account/source means no CloudCode rows; a reported ID remains present with zero quota or a paused account. Each row reports its real availability. `/models/available` further requires an active account with usable quota. Retired routes remain hidden, and the API does not infer 3.7/3.8 low/medium/high variants from a tiered quota ID. Absent quota fractions are treated as zero. A reported quota is not proof that generation is authorized.

CloudCode account onboarding resolves `cloudaicompanionProject` using `loadCodeAssist` with Antigravity IDE metadata; `fetchAvailableModels` is only the model/quota catalog and cannot supply a project ID. A missing project fails onboarding instead of persisting `cloudcode-default`. Account quota refresh re-resolves and persists the project before fetching quotas. For a previously forbidden account with quota, refresh sends one bounded 16-token generation probe using that account and resolved project; it clears `is_forbidden` only after a successful response. A failed or timed-out probe leaves the account blocked while retaining the refreshed project and quota. Refreshing healthy accounts does not send a generation probe. Thus an upstream `403 SUBSCRIPTION_REQUIRED` with a stale/default project is not proof of missing entitlement; inspect the resolved project and retry verification before classifying the account. The probe consumes provider quota and is never triggered by a read-only catalog request.

CloudCode account access is per account (2026-10-19). A regular user can see and use an account when its direct `owner_id` equals their application user ID, or its verified token `google_id` equals their `User.google_id`. Email equality creates no rights and does not connect owners or sibling accounts. Admin retains global visibility. The same policy scopes account lists/details, statistics, catalogs, direct generation, Chat, images and background worker routing. Each subsequent account selection rechecks persisted grants; a request already sent upstream is not retroactively canceled.

`DELETE /api/v1/cloudcode/accounts/{id}` unlinks only the adding user's direct grant. The verified Google owner (or admin) disconnects the stored credential for all users. `POST /api/v1/cloudcode/accounts/{id}/revoke-sharing` is restricted to the verified Google owner and removes the adding user's grant while retaining their own Google connection. These mutations recheck authorization under the account-store lock. Ordinary token/usage saves cannot restore access or defaults after revocation. Account list/detail responses include `canRevokeSharing`, `disconnectScope` (`link` or `account`) and `requiresReconnect`; UI confirmation text reflects the operation. Defaults are persisted in `default_user_ids` per user; legacy `is_default` is interpreted only for its direct owner until updated. This preference does not replace Auto scoring.

Refresh-token import always reads Google userinfo and requires a verified email and Google ID. A supplied email must match Google, otherwise `400`; another user's account cannot be overwritten (`403`). OAuth and import pass the acting user before persisting credentials. Existing file-backed `owner_id` grants remain valid; legacy credentials without a verified Google subject grant no email-based access and show `requiresReconnect=true`. Their adding user must reconnect the same account to establish its verified subject. No database migration is required for these file-backed fields.

A revoked grant cannot be reclaimed using an old refresh token: an unowned record with a known Google subject requires the Google owner or a fresh CloudCode OAuth consent flow to authorize a new grant. Link writes compare the stored grant with the one observed before project/quota calls and fail if it changed. A credential disconnected during those calls is not recreated by the stale link operation. Google login alone does not imply fresh CloudCode sharing consent.

Legacy accounts with a missing or `cloudcode-default` project are re-resolved from `loadCodeAssist` before their next generation request; project resolution failure stops that request instead of sending a placeholder project upstream.

`GET /api/v1/models` no longer returns model `quality_score`, `quality_tier`, `ranking_reason`, or `ranking_source`. No reproducible, comparable quality benchmark is attached to the catalog. `priority` remains an internal routing hint, not a quality ranking; the configuration UI lists available models first, then alphabetically. The UI's "Selectable models" count is the deduplicated routing-eligible count, not a count of models proven by a successful generation call. `quota` describes capacity only and does not imply response quality or callable access.

Each catalog row publishes `id`/`display_id`, the exact `upstream_id` sent to its provider, and `is_alias`. CloudCode quota and routing eligibility are checked against `upstream_id`, not a similarly named display alias. The UI hides an alias when the same provider also publishes its direct upstream model, and shows the direct route ID in the Chat and Transformations pickers. Saved alias selections resolve to that direct route after model data loads. Aliases without a direct catalog row remain visible with their upstream ID on a separate line, without a redundant "Model called" label. Provider suffixes such as `(CloudCode)` and `(Stability AI)` are removed from displayed names because the source badge is already present; capability suffixes such as `(Thinking)` are retained. The API still returns CloudCode alias rows for compatibility. `access_status=verified_recently` means an authorized account completed a call to that upstream ID within 24 hours; `unverified` means no such recent success. Other providers return `not_applicable`. This status is separate from `availability_status`: a quota-bearing model can still fail authorization or require a subscription. These detailed fields remain in the API for diagnostics; the UI now uses one common five-state badge without a separate CloudCode call-verification label. Rendering the catalog sends no generation probe; keyed providers use bounded authentication/model-list/balance GETs.

`quota` is a measured percentage only when a denominator is available. `quota_kind=model_quota` is the CloudCode model fraction; `daily_requests` is Groq's response-header requests-per-day fraction; `free_allowance` is Cloudflare's shared 10,000-Neurons daily allowance, estimated from account Analytics (requires Analytics Read; paid plans may spend beyond it). `remaining_credits` exposes Stability's actual credit balance without fabricating a percentage. When Analytics is inaccessible, headers are absent, or the provider offers no numeric limit, these fields are null; a valid key or listed model never implies 100%. The UI shows "Quota exhausted" for `no_quota` or measured Groq requests/day at 0%, but Cloudflare at 0% free allowance says "Free allowance exhausted" because paid accounts may still call. Other measured percentages/credits are shown as supplied. Without a measurement, eligible current Cloudflare model IDs, Groq, OpenRouter `openrouter/free`, and Gemini `gemini-3.6-flash` rows say "Free tier available" (provider/model offers a free allowance, not a verified remaining balance); other rows say "Account limits apply" until usable billing/capacity is verified. New Cloudflare IDs are not automatically labelled free: some require paid billing. Gemini API `gemini-3.1-pro-preview` is removed from the catalog; it is not a free-tier route. This presentation follows the providers' [Cloudflare](https://developers.cloudflare.com/workers-ai/platform/pricing/), [Groq](https://console.groq.com/docs/rate-limits) , [OpenRouter](https://openrouter.ai/pricing), and [Gemini](https://ai.google.dev/gemini-api/docs/pricing) pricing documents; refresh that policy if pricing changes. Cloudflare/Groq/Stability capacity reads are credential-scoped and cached; a capacity lookup error cannot remove an otherwise listed model.

AIConfig uses `getProviderDisplayStatus` for model badges, credential badges and
save/test toasts, regardless of provider: **Ready** (recent successful model call),
**Not configured** (missing key/account/configuration), **Limited** (`no_quota`,
`rate_limited`, `payment_required`), **Unavailable** (invalid credentials,
paused account, denied/unsupported model/provider), and **Not verified**
(listed but not called, inconclusive check, configured-but-unverified service or unknown status).
Explicit denial takes precedence over readiness; insufficient capacity remains
visible even when authentication succeeds. The mapping changes presentation
only, not provider access checks, routing eligibility or the `available` flag.
The API-key card says "Connection valid" when credential/list authentication succeeds; that does not assert quota for every model. A listed model without a recent successful call has `availability_status=listed_unverified`: it remains selectable but does not show a ready badge. Recent BYOK generation outcomes are stored in a short-lived, user/model/credential-scoped Redis entry and can temporarily change the model row to `available`, `rate_limited`, `no_quota`, `payment_required`, or `upstream_unavailable`. Changing the key changes the cache identity. These observations expire and are not a permanent entitlement or quota ledger. After saving, testing or deleting an API key, AIConfig waits for fresh `/models` and `/apikeys` data and replaces their React Query cache; CloudCode account mutations also refresh the model catalog.

For CloudCode, a recent persisted `model_unavailable` failure on the upstream ID takes precedence over a zero-quota row when no authorized account can currently call that model. The catalog reports `upstream_unavailable` for up to 30 days unless a later successful call supersedes the failure; ordinary zero quota remains `no_quota`. A later account catalog refresh or changed upstream entitlement can alter eligibility, so this is an observed status, not a permanent removal.

CloudCode text/code Auto first applies deterministic task/difficulty rules (`fast`, `balanced`, `capable`). The rules normalize Vietnamese accents and recognize bilingual math, code and document signals. For an ambiguous text request it may refine the task using the already-warmed local semantic router, with a 1-second bound. Startup also probes classification after loading route vectors. This includes general/writing prompts and mixed code/document signals; non-general matches need confidence >=0.90 and a capable prompt is never downgraded. If the router is unavailable or uncertain, the rules remain the fallback. The latest user turn, limited previous-turn context for follow-ups, document system context and uploaded image presence inform the profile. This does not call a remote classifier. Candidate lists enumerate supported upstream routes; they are not benchmark rankings. Selection filters request-scoped accounts, reported per-model quota/access, disabled/retired models and known output-token limits. It then scores each eligible CloudCode model/account pair using a configured task-fit prior, observed successful latency and observed reliability. The score is a routing heuristic, **not** a measured model-quality rating. CloudCode monetary cost is neutral across its models because no verified per-model price is configured. Auto keeps CloudCode ahead of user-owned BYOK providers to avoid silently incurring paid API usage. Retries exclude attempted account/model pairs and are capped at 12 attempts, even if a caller requests more. AIProviderManager applies a 90-second hard deadline to the complete Auto provider chain until a completion or the first nonempty stream chunk; timeout cancels a stalled upstream call. Once streaming output begins, this pre-output deadline no longer interrupts the answer, and no model/provider switch is allowed. HTTP 5xx does not zero stored quota. Manual model selection remains strict. Vision and image generation keep their separate capability routes. See [Auto router architecture](./AUTO_MODEL_ROUTER_ARCHITECTURE.md).

Auto assigns a task (`general`, `coding`, `math`, `document`, `writing`, `vision`) and coarse difficulty. Its initial fit profiles are maintained configuration, not benchmark data. The configured starting formula is `w*fit + (1-w)*(0.4*speed + 0.4*cost + 0.2*reliability)`, with `w=0.45+0.35*difficulty`; scores are normalized to 0..1. Latency is neutral until at least three successful samples for that account/model; reliability uses a small prior until observed requests accumulate; CloudCode cost is the same neutral value for every model. Auto candidates are normalized to actual upstream IDs. Each attempt records display/upstream IDs, latency, outcome, available token counts and the last Auto routing decision (task, difficulty, score components) in the account's private usage data, without prompt text. These aggregates survive account reload. No user-feedback quality learning or cross-provider cost optimization is implemented yet. A 403 remains possible despite positive quota and is not treated as a successful access check.

Short but demanding prompts (proof/derivation, debugging races or root causes, cross-document comparison) still route to `capable` even without a long prompt; ordinary greetings and explicit trivial code examples remain `fast`. An explicitly missing subscription/license `403` disables the account; an ambiguous `403` cools it for five minutes. A model-level access denial pauses only that account/upstream-model pair for one hour; reported quota is retained. The same policy applies to non-streaming errors, HTTP stream errors and pre-output SSE error events. The catalog reports `availability_status=model_access_denied` and `access_status=temporarily_denied` when no eligible account can call that model; after cooldown it is eligible again. A stream is never replayed after any output has been emitted.

`/models` builds rows from connected sources rather than publishing the entire metadata template. CloudCode aliases require their exact upstream in a visible account's quota; Gemini/Groq/Cloudflare/OpenRouter text entries require a source-reported ID. Reported models remain present with `no_quota`, `account_disabled`, `model_access_denied` or `check_failed` when appropriate. A successful provider list omitting a model removes its backend row. An inconclusive probe can retain only IDs previously reported for that exact user/provider/key fingerprint, with `check_failed` and `available=false`; it never revives a static template. Unconfigured providers create no rows. Stability image adapter requires a configured personal key; Pollinations requires server configuration. `catalog_source` distinguishes account/provider reports from configured image adapter metadata.

`provider_availability.py` supplies one cached authentication/capacity result to `GET /apikeys`, `POST /apikeys/{provider}/test` and `/models`. Cache entries are isolated by user/provider/credential fingerprint; concurrent readers share the same pending probe. `refresh=true` on either GET bypasses the cache; the UI refreshes both together after saving/testing/deleting keys. `ApiKeyInfo` adds `status` and `checkedAt`; test responses add `status` and return `valid=null` when authentication is inconclusive. Timeouts/429/5xx produce `check_failed` and do not mark credentials invalid. A definitive authentication rejection produces `invalid_key`. Validation is persisted only if the tested credential set still matches the saved one.

OpenRouter authenticates with `/api/v1/key` and lists `openrouter/free` from `/api/v1/models`; only zero-priced text output is published. Stability authenticates through `/v1/user/account`, checks `/v1/user/balance` and `/v1/engines/list`, and publishes `stable-diffusion-xl-1024-v1-0` only when offered. Image Auto prefilters these image providers. Pollinations uses `configured_unverified` only when `POLLINATIONS_API_KEY` is configured. An authentication/list check does not prove a generation call will succeed. Together AI and Hugging Face image have been removed; stale `flux-schnell` and `sdxl` requests fail without fallback.

`GET /api/v1/images/models` now filters the same authenticated catalog to image routes, including `available`, `availability_status`, `upstream_id` and `catalog_source`. It supplies the required `aspect_ratios` and `max_images=1` (current provider implementations generate one image per call) and removes the old independent quality/free-tier catalog. `free_tier` is retained as an empty compatibility field rather than inventing a free allowance. `POST /api/v1/images/generate` runs under `user_ai_provider_scope` and selects from configured routes through `auto-image`, so it cannot borrow another user's keys/accounts.

Stability catalog rows use the configured upstream engine as `id`, `display_id` and `upstream_id`; manual selection calls that exact route. Previously saved `stable-diffusion-xl` selections normalize to the configured engine. Saved `sdxl` and `stable-diffusion` selections are rejected without fallback.

Unsupported model declarations are removed from runtime source: legacy catalog/priority/mapping tables, speculative Claude 5.5 routing priorities/specs, old GPT-to-Gemini substitutions and retired Claude/Gemini aliases. Gemini 3.6/3.7/3.8 rows are no longer manufactured from version/tier loops: supported exact IDs appear only when reported. Current model metadata remains a presentation template, not evidence of account access. DeepSeek has been removed and replaced by account-scoped Cloudflare Workers AI text routes. The unsupported legacy Gemini image route (`gemini-2.0-flash-img` / Imagen through generateContent) and its configuration have been removed from image fallback.

Cloudflare Workers AI replaces the DeepSeek provider. `POST /apikeys` accepts
`{provider:"cloudflare", api_key:"TOKEN", account_id:"32_HEX_CHARACTERS"}`.
The token is encrypted per user; `GET /apikeys` exposes `accountId`, never the
token. Switching Account ID replaces the token rotation set instead of merging
tokens from two accounts. Probe cache identity and validity CAS include Account
ID. Token/account are read atomically from the same locked credential snapshot,
so concurrent account changes cannot mix the previous token with the new account.
Cloudflare model probes use account-scoped `/ai/models/search` for each
supported exact model; a successful list is not a generation/quota guarantee.
No fabricated remaining-quota percentage is published. Supported text routes
are `@cf/qwen/qwen3-30b-a3b-fp8`, `@cf/openai/gpt-oss-20b`,
`@cf/zai-org/glm-4.7-flash`, and `@cf/meta/llama-3.1-8b-instruct` fallback,
only when reported. Llama 3.3 70B is removed, not silently remapped. Auto reuses
the deterministic task classifier: capable requests prefer GPT-OSS, document/fast
requests prefer GLM, remaining requests prefer configured Qwen; an absent route
falls through to other reported supported text routes. These are policy preferences,
not benchmark grades. Manual selection is strict. Completion and SSE
use `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions`.
Token rotation handles HTTP 401/403/402/429 before output; 403 is not mislabeled
as missing balance. An interrupted or malformed SSE fails without replay after
output. GPT-OSS accepts `reasoning_effort=low|medium|high` with configured default
`CLOUDFLARE_REASONING_EFFORT`; reasoning deltas are not exposed as answer content.
The Cloudflare chat adapter remains text-only. CloudCode/Gemini/Groq vision
and existing image routes remain unchanged. HyDE uses the scoped provider manager
with its existing 10-second deadline instead of a direct DeepSeek call. Saved DeepSeek selections now fail explicitly
at the API instead of silently being mapped to Cloudflare. See the official
[OpenAI-compatible API](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/)
and [model search](https://developers.cloudflare.com/api/resources/ai/subresources/models/methods/list/).

Cloudflare image routes are `@cf/black-forest-labs/flux-1-schnell` and
`@cf/black-forest-labs/flux-2-klein-4b`. They use a separate account-scoped `/ai/run/{model}`
adapter, never chat completions. Schnell takes JSON (`prompt`, four steps), supports
square output and a maximum 2048-character prompt. Klein uses multipart even for
text-only requests, with prompt/width/height and optional binary `input_image_0`.
Reference images are validated and reduced below 512x512; this integration accepts
one reference, not all four supported upstream. Native output base64 is decoded,
verified as an image and returned with its actual PNG/JPEG/WebP MIME data URI.
Negative prompt is appended as a textual avoidance instruction, not sent as an
unsupported provider parameter. Manual FLUX requests never silently switch provider.
Image Auto filters each exact reported ID; text Auto excludes both image IDs.
`POST /images/generate` additionally accepts optional `model` and
`reference_image_data` (base64/data URI, max 10 million characters). Explicit
model is pinned; an unspecified/Auto model with reference selects Klein or fails
if it cannot be used. `/images/models` advertises Schnell with `aspect_ratios=["1:1"]`.
Chat with Klein selected + an uploaded image forwards the native reference after
the existing vision/prompt-analysis stage; other Chat image paths keep their prior
analysis behavior. Backend source checks and key rotation apply before any image
generation. A model list is not a successful-generation or free-quota guarantee.
Official contracts: [Schnell](https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/),
[Klein multipart/reference](https://developers.cloudflare.com/changelog/post/2026-01-15-flux-2-klein-4b-workers-ai/).
The AI configuration page lists routing-eligible models first; authentication, quota and recent generation success have distinct labels. A positive CloudCode quota can still receive an upstream 403 when the account lacks an active subscription; that account is marked forbidden and excluded from subsequent routing.

`GET /api/v1/workspaces` luôn trả `member_count` hiện tại cho từng workspace. Bộ
chọn workspace trên Header làm mới contract này sau thao tác thêm, xóa hoặc đổi
vai trò thành viên nên không cần tải lại trang.

Mọi endpoint `/api/v1/tools` yêu cầu JWT và membership trong `workspace_id`; workspace ngoài quyền truy cập trả `403`. Các endpoint danh sách hỗ trợ `limit/offset`, trả `total` của toàn bộ tập phù hợp và chỉ dùng phiên bản mới nhất để tính metadata. `GET /documents/count` mặc định dùng `status=ACTIVE`, cùng phạm vi với Knowledge Base: loại `ARCHIVED` và `DELETED`. `status=READY` gồm `READY`, `READY_BASIC` và `READY_ENRICHED`.

`GET /api/v1/health/ready` báo riêng `checks.evaluation_service`; thiếu `ragas`/`datasets` làm check này `false` nhưng không chặn readiness của runtime chat/upload. Database, Redis cache, Celery broker, RAG cache và timeline được bật vẫn là các điều kiện bắt buộc.

Các endpoint CloudCode account/quota/model/generation yêu cầu JWT và chỉ nhìn thấy account liên kết với user hiện tại; thao tác reload toàn bộ account chỉ dành cho admin. OAuth callback trình duyệt được ràng buộc bằng `state` của session. Health cơ bản, readiness và liveness là public để phục vụ probe nhưng chỉ trả trạng thái/cấu hình không nhạy cảm; readiness kiểm tra riêng PostgreSQL, Redis cache và Redis Celery broker. Health chi tiết/provider cần JWT và không công bố email/token/quota account ngoài phạm vi user.

Sau khi `GET /cloudcode/oauth/status/{session_id}` trả `completed=true, success=true` kèm account, AIConfig hiển thị account đó ngay, hủy truy vấn danh sách account cũ rồi tải lại danh sách và model catalog. Lưu/xóa/test API key, xóa account và đặt tài khoản mặc định cũng cập nhật UI ngay sau khi mutation thành công; trạng thái xác minh và model list được đối chiếu tiếp với backend. Mỗi danh sách được render ngay khi request riêng hoàn tất, không chờ provider chậm nhất; refresh/account actions hủy các truy vấn cũ trước khi tải lại để tránh response cũ ghi đè. Các con số trên page đếm model có thể chọn, tổng account hiển thị và số provider có key đã xác minh/tổng provider đã cấu hình; không đo số model đã gọi thành công. Chi tiết account trả `successRate=null` nếu chưa có lượt gọi, không tự gán 100%; số lượt hôm nay/tuần này tính theo UTC. Endpoint `/cloudcode/statistics` đưa cả quota 0% vào trung bình khi account có model cùng loại, và không tính account thiếu hẳn loại model đó là quota thấp. Đây là cập nhật UI; callback chỉ báo thành công sau khi account đã được lưu.

Chat thống nhất chỉ gọi internal document tools; tạo ảnh bỏ qua document/Study tool layer. Sau guardrail và PII redaction, router luật chạy trước IntentDetector; câu lệnh tool rõ ràng vì vậy không chờ lần phân loại LLM dư thừa. Router từ chối câu hỏi giải thích/phủ định, hỗ trợ tối đa bốn Study artifact trong một lượt và lưu outcome, thời gian, arguments cùng result trong `message_metadata.tool_calls`. Nhiều Study outcome được batch presenter kết hợp thành một phản hồi gồm một câu mở đầu, danh sách kết quả, một liên kết theo dõi và thông báo lỗi từng phần nếu có; không nối lặp câu trả lời của từng tool. Tìm tên và nội dung học liệu hỗ trợ tiếng Việt có/không dấu, dấu phân cách trong filename và acronym nhiều từ. Metadata tool trả câu tự nhiên theo ngôn ngữ người dùng cùng `result.evidence={kind,workspace_id,observed_at,citation_policy=database_provenance}`; frontend hiển thị provenance này bằng popover nguồn Kho học liệu. Metadata DB không được giả làm numbered chunk citation. Hai context tool trả canonical chunk citations; pipeline giữ nguyên thứ tự evidence và bỏ qua memory/Graph retrieval, pattern planning, query rewrite và reranker. Câu trả lời context vẫn qua một lượt LLM, output quality, lưu citation và lưu tool trace. Document tool có outer timeout 8 giây và timeout từng lệnh 7 giây.

Các API quản trị workspace theo tài khoản nằm dưới `/api/v1/admin`:

| Method | Path | Mục đích |
|---|---|---|
| `GET/POST` | `/api/v1/admin/users/{user_id}/workspaces` | Liệt kê hoặc tạo workspace cho user |
| `GET` | `/api/v1/admin/users/{user_id}/avatar` | Đọc ảnh đại diện công khai để hiển thị trực tiếp trong trình duyệt |
| `POST/DELETE` | `/api/v1/admin/users/{user_id}/avatar` | Tải lên hoặc xóa ảnh đại diện JPEG/PNG/WebP tối đa 5 MB; yêu cầu quyền admin |
| `PATCH/DELETE` | `/api/v1/admin/workspaces/{workspace_id}` | Đổi tên hoặc xóa workspace |
| `PATCH/DELETE` | `/api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership` | Đổi quyền hoặc gỡ thành viên |
| `POST` | `/api/v1/admin/workspaces/{workspace_id}/transfer-owner` | Chuyển quyền sở hữu workspace |
| `POST` | `/api/v1/workspaces/{workspace_id}/leave` | Thành viên hiện tại rời workspace; owner phải chuyển quyền hoặc xóa |

## Error contract

### Direct Agent Chat (10/11/2026)

`MessageCreate` (buffered Send/Edit) và `ChatStreamRequest` có cặp tùy chọn
`agent_id: UUID` + `agent_revision: integer >= 1`. Phải gửi cả hai hoặc không
gửi; extra fields vẫn bị cấm. Không gửi config/prompt/grants từ client làm quyền.
Server kiểm membership workspace hiện tại, Agent của caller đang bật, revision
và active conversation membership; không mượn credential của owner khác.

Catalog công bố năm preset có direct dispatch và `collaboration=true`, gồm
`AssistantAgent` tổng quát và bốn preset quyền vai trò cũ. Mọi preset dùng cùng
actor loop cho direct/group; không chạy Reader/Planner/Critic theo thứ tự cố định.
Không ép `source_only` khi chọn Agent; Chat thống nhất có thể giải thích/lập
kế hoạch mà không bịa nguồn. Constraint nguồn vẫn là opt-in API riêng, không
phải selector ba mode trên FE. Model/temperature/output cap lấy từ revision
Agent đã lưu, trong ngân sách run chung. Ảnh đính kèm, sinh Study/ảnh và web
chưa được nối vào runtime nhóm; không nhận một lệnh rồi giả vờ đã thực hiện.

Snapshot private được lưu trong `AgentRun.state_json.execution_context.agent_snapshot`.
Public Message/SSE chỉ thêm `responding_agent={id,revision,name,icon}`; không
đưa instructions/config vào thread. Gỡ thành viên/disable/revision thay đổi
giữa lượt chặn execution/publication. Recovery không được bỏ/đổi snapshot.
Admission SSE lỗi có `code=AGENT_DISPATCH_REJECTED` hoặc `AGENT_GROUP_REJECTED`
và `status`. Không có cặp Agent: nhóm đã bật dùng điều phối, nếu chưa bật nhóm
thì dùng Chat hiện hành. `@` là địa chỉ Agent, không phải quyền cấp thêm tool.

`GET/PUT /api/v1/agents/conversations/{conversation_id}/group?workspace_id=...`
đọc/lưu `{revision, config}`. PUT gửi config cùng `expected_revision` (0 lúc
chưa có record). Config gồm enabled, coordinator_id, skill_ids, document_ids,
memory và max_rounds 1–4 (giới hạn peer calls trong request). Nhóm bật cần 2–8
thành viên active, coordinator là AssistantAgent hoặc CoordinatorAgent;
chỉ chủ conversation được quản lý/chạy Agent riêng của mình. Không đổi
quyền đọc public Message của workspace. VIEWER không sửa; EDITOR khác cũng
không được sửa nhóm hoặc đọc private config. Ghi cũ trả 409.

**Ngữ cảnh nhóm, 11/11:** config thêm `member_instructions: {agent_uuid: text}`
(tối đa tám, 1–3000 ký tự/mục, chỉ thành viên active), và `whiteboard: []`.
Hướng dẫn này chỉ nằm trong inbox actor được chỉ định, không sửa Agent revision,
không cấp tool và không đưa vào public events. JSON cũ mặc định hai field rỗng.

| Method | Route dưới `/api/v1/agents/conversations/{id}` | Contract |
|---|---|---|
| POST | `/whiteboard?workspace_id=...` | `{expected_revision >= 1, source_message_id, quote?}`; Message assistant đã lưu trong đúng room, quote phải nguyên văn; nếu bỏ quote dùng toàn câu (vẫn giới hạn 4000) |
| DELETE | `/whiteboard/{entry_id}?workspace_id=...&expected_revision=...` | Bỏ ghim theo CAS, trả `{revision, config}`; không xóa Message gốc |

Server tạo entry `{id, source_message_id, source_hash, author_id, author_name,
quote, pinned_at}`; không nhận tác giả/hash từ client. ID ổn định theo room/
Message/quote; retry cùng pin với revision hiện tại không tạo bản trùng. Tối đa
16 mục, 4000 ký tự/mục, tổng 16000 ký tự; vượt quota không tăng revision.
PUT group phải giữ nguyên whiteboard hiện tại, không thay bằng mảng giả hoặc
xóa qua PUT; dùng hai endpoint trên. Nguồn đổi nội dung/tác giả hoặc bị xóa trả
409 khi admission và trước tool/publication; bỏ ghim để cấu hình chạy lại.
Actor nhận đoạn ghim là context chưa kiểm chứng, bỏ citation marker cũ. Đây
không phải tự ghi memory, chứng cứ factual hoặc quyền đọc private peer history.

AgentConfig có thêm instruction skill_ids (built-in hoặc skill riêng), document_ids
và memory. Chỉ runtime của chính Agent nhận private memory, kể cả khi nhận
việc trong nhóm; không đưa vào prompt chung hoặc history của peer. Nhóm dùng
shared memory và học liệu được gắn/chọn rõ ràng. Đây là bộ nhớ cấu hình
được lưu, chưa phải tự trích xuất/ghi memory sau mỗi lượt.

Public `agent_message` có id/author/recipient_id/reply_to/kind/content/sequence,
actor_run_id và actor_session_id; file event có artifact ref server xác nhận;
nội dung là sản phẩm công việc, không reasoning. Message cuối lưu collaboration
và group_revision; finalizer giữ một answer/citation/outbox nguyên tử. Citation
chỉ xuất khi thật sự dùng và được kiểm claim. Chưa có background continuation:
restart giữa lượt đánh dấu `GROUP_PROCESS_INTERRUPTED_RETRY_REQUIRED`, không
chạy nhầm fixed DAG hoặc báo DONE giả. Root workflow là independent-agents:v2,
child delivery là agent-actor:v1; child không tự tạo Message cuối cho người dùng.
History có giới hạn được đọc theo owner/workspace/conversation/Agent, không
đọc toàn bộ lịch sử người khác hoặc nhận là nhiều worker nền đang chạy.

`GET /api/v1/agents/conversations/{id}/files?workspace_id=...&limit=50&offset=0`
trả `items,total` tệp của caller trong đúng conversation; limit 1–100. Mỗi item
có id, filename, creator_agent_id, actor_run_id, size_bytes, created_at, draft.
Tool nội bộ `create_text_file:v1` cần grant trong revision Agent, chỉ tạo `.md`
an toàn, tối đa 64 KiB UTF-8. Tool không nhận path/workspace/owner từ model.
File được lưu `agent_file`/`agent_draft`, không nằm trong list bài luyện tập;
prepare/export/download dùng endpoint Study hiện hành có auth. Đây chưa phải
tool tạo PDF/Word/ảnh/video hoặc skill có quyền thực thi tùy ý.

### Danh bạ Agent/Nhóm Và SKILL.md (10/11)

Các endpoint dưới đều cần JWT và `workspace_id`. READ cần membership hiện
hành, WRITE cần OWNER/EDITOR; definitions/groups/custom skills riêng theo user.

| Endpoint | Contract |
|---|---|
| `GET /api/v1/agents/groups` | `items,total`, limit 1–100/offset; chỉ nhóm của caller, không conversation đã xóa |
| `POST /api/v1/agents/groups` | `id` UUID retry + group config có name/description + 2–8 member_ids; lưu conversation, members, group cùng transaction |
| `POST /api/v1/agents/{id}/conversations` | `id` UUID retry + expected_revision; trả conversation_id, agent_id, agent_revision; không tự bật group |
| `GET /api/v1/agents/{id}/conversations` | `items,total`, limit 1–100/offset; chỉ room do caller tạo, trong workspace hiện hành và Agent còn membership active; gồm cờ archived, loại room đã xóa |
| `GET /api/v1/agents/skills` | Metadata built-in + custom của caller, phân trang; không tải toàn bộ instructions vào catalog |
| `POST /api/v1/agents/skills` | `id` UUID retry, markdown `SKILL.md` tối đa 32 KiB UTF-8 |
| `GET /api/v1/agents/skills/{id}` | Markdown, metadata, revision và SHA-256 version; built-in IDs explain/research/plan/review |
| `PUT /api/v1/agents/skills/{uuid}` | id khớp URL + markdown + expected_revision; stale 409 |
| `DELETE /api/v1/agents/skills/{uuid}` | expected_revision; soft-delete, không sửa cấu hình Agent/nhóm đang gắn |

Group config có thêm name/description; đổi tên cập nhật cả Chat title. Agent
write/response/member identity có `appearance: {color,image}`: color dạng hex
6 ký tự; image là raster data URL PNG/JPEG/WebP nhỏ (không URL/SVG), server
decode/re-encode 128×128, raw input tối đa 72 KiB và cạnh tối đa 512 pixel.
Ảnh theo revision/clone/public identity, không đi vào prompt model.

Skill write mới nhận frontmatter `name` slug lowercase 1–64 ký tự,
`description` 1–1024, tùy chọn `license`, `compatibility`, `metadata` map chuỗi
và `allowed-tools` dạng chuỗi; YAML duplicate keys bị từ chối. Tags mới nằm
trong `metadata.tags` dạng chuỗi phân tách dấu phẩy. Dữ liệu legacy vẫn đọc
được, không rewrite DB tự động. `allowed-tools` **không cấp quyền** hoặc cho
chạy scripts. Đây là Markdown-only, không phải ZIP/script package runtime.
Tối đa 16 skill bindings/Agent hoặc group. Nội dung/hash được snapshot riêng
và kiểm lại trước calls/publication. Binding bị xóa hoặc đổi giữa lượt phải
retry, không âm thầm dùng bản khác. Custom lưu Markdown trong PostgreSQL và
nhập/xuất file; built-in đọc trực tiếp các `skill_packages/*/SKILL.md`.
Actor nhận metadata manifest, dùng action typed `read_skill` với ID đã binding
để nạp body cho riêng actor đó trong cùng step budget. Unbound skill bị từ chối;
không có API đọc đường dẫn tùy ý hoặc tự tăng tool grants từ skill.

Administrator avatar uploads must decode as a complete JPEG/PNG/WebP, be at most
5 MB and contain at most 16 million pixels before storage/profile changes.
Magic bytes alone are not sufficient. Dashboard/Analytics suppress derived
metrics when a required data section fails and offer localized retry, rather
than displaying fallback zeroes as measurements. Knowledge Base distinguishes
load failure from a genuinely empty library and ignores stale request results.

FastAPI trả mã HTTP phù hợp cho lỗi request/auth/access. SSE có thể đã trả HTTP `200` trước khi lỗi runtime xuất hiện; trong trường hợp đó lỗi được gửi bằng event `error`. Frontend phải hiển thị thông báo từ payload thay vì chỉ dựa vào status HTTP. Lỗi nội bộ chỉ được ghi đầy đủ trong server log; response chat không trả raw exception cho client.

## Quy tắc đồng bộ tài liệu

`server/app/api/v1/__init__.py` là danh sách router thực tế. Khi endpoint thay đổi, OpenAPI là nguồn chuẩn; file này chỉ cần cập nhật nếu contract chính hoặc flow nghiệp vụ thay đổi.
