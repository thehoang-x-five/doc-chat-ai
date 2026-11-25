# Đọc trước khi tiếp nhận TheDocAI

**Cập nhật: 24/11/2026, Asia/Bangkok.** Đây là bản định hướng và bàn giao công
việc đang làm, không phải một plan thứ hai hoặc chứng nhận hoàn thành sản phẩm.
Người tiếp nhận, kể cả AI coding agent, đọc tài liệu này trước khi sửa source.
Nếu source/receipt mới hơn khác mô tả bên dưới, kiểm tra và cập nhật bàn giao;
không ghi đè công việc hiện có chỉ để khớp tài liệu.

**Quyết định mới nhất24/11, plan3.42:** người dùng đã bỏ mục6 khỏi phạm vi
hoàn tất. Không triển khai ZIP skill packages, HTTP/MCP, lịch chạy Agent,
channels/browser sync để đóng plan; không tiếp tục liệt kê chúng như blocker.
Giữ Skills/SKILL.md và quyền hiện có; không xóa hoặc bật chức năng. CLOSE26-13
là ngoài phạm vi, không phải PASS. Phần vận hành/bàn giao UAG-08 vẫn giữ.
Chỉ mục2 có code mới ở lượt trước; mục1/3/4/5 chưa tiến thêm. FE source3.41,
backend3.40, serving5173 chưa đổi. Ghi chú cũ về extensions là lịch sử.

**Source FE3.41:** Chat chính/chat nổi chung admission/nonce/transport Send/Edit,
callback/session/room fences và hook snapshot/GET event cursor.227 unit,
typecheck/lint/build và browser floating12 đạt bằng API doubles; receipt ở
mục Controller Chat Chung24/11 trong plan. Backend giữ3.40; không suy đã nạp
FE5173 hoặc đã xong toàn1/2. Không bật web, đổi grant/model/32k hay migration.
Browser cuối15 đạt, gồm Send/nonce/admission cạnh tranh, receipt
chat-stop-2026-11-24T12-45-24.959Z. Giữ raw timeout do harness dùng khác
QueryClient; bản cuối dùng singleton thật và không đổi assertion/timeout.
Dev source5174 dùng để thử; serving5173 chưa đổi. Mục1/3/4/5/6 không được
triển khai thêm trong đợt controller này; không nói đã hoàn tất tất cả trong30p.

**Chốt phạm vi24/11, plan3.41:** FE có controller admission/nonce/transport
Send/Edit/Stop chung và GET snapshot/event cursor. Backend giữ3.40; không suy
đã rollout từ source. Đọc mục Phần Việc Còn Lại24/11
ở đầu [plan](IMPLEMENTATION_PLAN.md):1 approval/recovery và2 shared controller
vẫn partial;3 Notebook block/draft/artifact,4 Research nội bộ và5 learning
journey còn implementation, không chỉ test. Mục6 đã được user loại khỏi
phạm vi hoàn tất trong3.42; không tiếp tục coi là backlog bắt buộc.
UI hiện có Agent → Skills và Hồ sơ Agent/nhóm → Cấu hình → Kỹ năng; đó không
phải ZIP/MCP/cron/channels. Không khôi phục tìm web/UI consent/provider dưới
danh nghĩa Research: web CTA đã gỡ, backend tùy chọn còn code là legacy.
Các mô tả web cũ không phải yêu cầu triển khai hiện hành. Giữ gate chung về
governance/cost, regression/live/fault/rollback và UML khớp source cuối;
không đổi tick, receipt hoặc coi chỉ làm3/4/5 là xong toàn plan.

**Tiếp24/11, plan3.40:** actor-action-approval:v1 chỉ duyệt Study có grant và
explicit request, trước khi gọi tool; owner xem exact payload/model/sources.
Hash/nonce/revision/TTL và quyền/nguồn/nhánh kiểm lại ở decision và worker.
Tiếp tục cùng actor/budget; reject chặn tool xuyên root, không né qua peer.
Main/bubble dùng chung chatTurnControl Stop ACK/ownership/completion race,
chat nổi có clarification/approval. Không migration, grants/model/32k đổi,
không replay side effects. Chưa đóng generic recovery/approval hoặc toàn
Send/Edit/reconnect controller; các gói NOTE/research/learning/extensions còn mở.
Xem3.40 trong plan/API/checklist để lấy receipts sau hồi quy và trạng thái nạp.
Source cuối:316 shared/123 Notebook/FE220 và browser23+10+16 đạt; giữ raw
failures, không đổi32k/timeouts. API + worker Agentic đã nạp, serving53/
Notebook21 đạt, QA sessions revoke/protected unchanged. FE cuối label
20261124-actor-approval-shared-stop-auto-v2 xử lý Auto=null hợp lệ.
Helper QA đã dừng; final smoke/idle receipts ở đầu plan. Không thêm migration.

**Tiếp24/11, plan3.39:** đóng wait/queued chưa claim khi nhánh đã có tin nhắn
mới; đọc lại anchor dưới khóa root -> room không hủy reply vừa nhận. Root,
child/outbox và metadata câu hỏi nhất quán; Stop/fail/expiry loại checkpoint
riêng, mã lỗi public không chứa raw lỗi. Không đổi tin nhắn mới hay replay AI.
280 hồi quy/123 Sổ tay đạt trên DB riêng/provider doubles. FE giữ bundle3.38,
không migration/backfill/model/grant/32k thay đổi. Xem receipt
`actor-wait-supersede-regression-20261124-v1.xml` và
`actor-wait-supersede-notebook-20261124-v1.xml`; giữ raw lỗi fixture v1/v2.
Approval-loop/peer/tool dở, shared controller và các gói lớn trong plan vẫn mở.
API + worker Agentic đã nạp sau guard0 active/pending wait/job,6 worker rảnh.
Serving49/smoke15 đạt, phiên QA thu hồi và protected snapshot không đổi;
helper dừng, FE5173 giữ bundle3.38. Receipt cuối ở plan3.39, không rollout lại.

**Tiếp24/11, plan3.38:** `actor-wait:v1` lưu clarification checkpoint yên,
reply có revision/nonce/TTL/hash/scope và worker claim độc quyền; tiếp tục cùng
root/actor và phần ngân sách còn lại, không replay tác vụ cũ. Thời gian user
chờ tách khỏi active processing, TTL24h cố định; max3/256KiB. Các ca Edit/media/
web/Study/task dở không đủ điều kiện; không nhận full crash/approval recovery.
FE có reply tại câu hỏi, reset draft theo session; Sổ tay dùng menu gọn, Chat
chỉ một notice khi dừng. Bốn reply actions Sổ tay chỉ icon28px; shared read
advisory lock sửa THREAD_BUSY khi thread/history/proposals tải cùng lúc,
write vẫn exclusive/chờ ngắn hữu hạn, không retry model/POST.
264 backend/123 Sổ tay/FE208, browser69+15+16 đạt.
Đọc mục3.38 trong plan/API/checklist để lấy receipt và giới hạn; không đóng
toàn BUILD-30..34/CLOSE26-07 hoặc các gate governance/research/learning.
Serving49/Notebook21/smoke15 đạt,15 request đọc đồng thời thật đều200;
snapshot nghiệp vụ không đổi, QA sessions thu hồi. Bundle cuối
20261124-notebook-icons-readlock-v1, API/FE5173 healthy, worker Agentic đã nạp.
Helper/Vite tạm dừng; guard actor-wait-icons-final-20261124-v1 ghi0 run/job,
6 worker rảnh. Giữ failed harness receipts, không áp lại patch/rollout cũ.

**Tiếp24/11, plan3.37:** task/attempt nhóm mới lưu SQL, claim độc quyền,
lease theo root deadline, result/outbox nguyên tử và transcript sau commit.
Stop/fail/expired root đóng child/attempt chưa xong, giữ kết quả đã commit;
không tự replay actor/tool hoặc gia hạn32k. Peer chuyển trễ phải có public
source đúng người gửi/nhận, không tái sử dụng lease đã đóng để gọi model/tool.
API task metadata owner/no-store, legacy_json cho nhóm cũ, không backfill.

Head `team_task_store_v1` đã áp sau guard;71 bảng nghiệp vụ nguyên hash/count,
backup chỉ revision đã copy Temp/kiểm SHA, không phải full restore. API và
worker Agentic đã nạp, FE/worker khác giữ bản3.36.195 hồi quy/119 Sổ tay,
serving43/smoke15 đạt; source cuối gồm rollback và completed-sender delivery.
Receipt ở plan3.37; raw claim/import/fixture failures giữ nguyên.
Guard cuối `team-task-store-final-20261124-v1`:0 run/job,6 worker rảnh;
helper QA đã dừng. Không áp lại rollout cũ hoặc xóa history để thử lại.

Source: `team_task_models.py`, `team_task_store.py`, `team_scheduler.py`,
`actor_execution.py`, `persistence.py`, `agent_runs.py`.
Đây là task audit/fencing bền SQL, chưa có durable actor wait/reply/resume.
CLOSE26-07 cùng governance/cost, Notebook block/draft/artifact, full research/
learning/extensions và live/research/ops vẫn mở; không nhận toàn plan đã xong.

**Tiếp23/11, plan3.36:** execution-store:v1 lưu span/heartbeat/cảnh báo vào
PostgreSQL chung API/worker; có admin explorer/ack và Settings Giám sát AI.
Exporter nền hữu hạn, chỉ retry telemetry, không retry AI. Terminal receipt
không bị start/collision đến muộn ghi đè; prefork dùng exporter riêng.
Queue/drop/failure/stale thể hiện best-effort, không phải lossless audit hoặc
durable Agent recovery. Retention chỉ telemetry, không xóa notes/files/history/
memory. Migration head execution_store_v1;71 bảng nghiệp vụ nguyên hash/count.
34 store/91 shared/Notebook119/FE206/browser14/serving36/smoke15 và UI serving9
đạt; giữ raw harness/migration fail. Không thay model/grants/32k hoặc đóng các
gate durable/governance/research/learning/live chưa đạt.
Guard cuối execution-store-final-20261123-v1:0 run/job,6 worker rảnh;
helper test/Vite tạm đã dừng, API/FE/6 worker serving healthy.

Source: `execution_exporter.py`, `execution_store.py`, `execution_diagnostics.py`,
`AIExecutionDiagnostics.tsx`; migration `execution_store_v1` đã áp dụng.
FE source e94ee442f61e1ccc97d1fde0ede84710f00a917a2fa683c715a77d9f40dd051f,
label20261123-execution-store-v1. Serving36 v2/smoke15 và UI deployed thật9
đạt, các phiên QA thu hồi; Notebook119 đã chạy lại sau head mới. Source admin
import cuối đã nạp riêng API. Probev2 có12 instance records gồm process cũ,
không phải12 worker;11 live process được ghi nhận trước đó.
Bản backup mới chỉ revision Alembic; backup Notebook3.35 vẫn giữ nguyên.
Không áp lại patch/rollout cũ; tiếp tục các mục còn mở trong plan3.36.

**Tiếp23/11, plan3.35:** patch Sổ tay đã áp dụng, không còn chỉ ở temp. Có
luồng phụ theo trang lưu, legacy default tương thích, summary/history/ảnh/CAS
riêng; proposal insert/replace/delete/comment preview/accept/reject với exact
full-page hash/codepoint, source/owner/session locks, atomic write/idempotency.
Manual save UI dùng expected_content_hash, duyệt cập nhật NotebookNotes/BlockNote
và đã-lưu ngay, không ghi đè draft. Source export sửa actual-thread image gate.
Notebook119 v4/shared134/FE204, browser65 component và64 full page đạt bằng
provider/API doubles; giữ fail trước sửa. Migration serving có backup riêng
Notebook/revision + TOC/SHA256,16 thread/17turn/34notes/23files cũ nguyên hash.
Không full DB restore/live-model acceptance. Bundle source a1b3a56a3b6be1f7917c09d89f4627eb75b08f52a0e774d52361ee5d1d9168c4,
label20261123-notebook-workspace-v1. Giữ grants/model/32k và dữ liệu người dùng.
NOTE-01..08 không tự đóng toàn bộ: block IDs/anchor-scroll bền, draft conversion,
artifact proposals, durable/ops/governance/research/learning/live gates còn mở.
Đối chiếu receipt `notebook-serving-*`, `notebook-schema-rollout-*`, bundle/smoke
mới trong evaluation/results và test-results; không coi status failed cũ thành pass.
API và FE5173 đã nạp,6 worker không restart. Serving Notebook16,
public-run/approval/metrics23, UI/file-library61 và smoke15 đạt; tất cả phiên QA
đã revoke, protected unchanged. Backup Notebook riêng đã copy ra user Temp và
so SHA256, không đưa dữ liệu riêng vào Git. Helper test/Vite tạm đã dừng;
guard cuối `context-idle-notebook-workspace-final-20261123-v1.json` ghi trạng thái.

**Tiếp23/11, plan3.34:** đã nối public-run:v1 ở Chat/Agent/team history và
metadata/saved đã nối, Notebook history/metadata/saved, run inspection owner-only.
Tách terminal/outcome và staged/committed; root wait lấy từ action thật, không
suy tin peer. Actor handoff/input-required chỉ new-turn, không durable resume.
Chỉ workflow P3 version hợp lệ mới quảng bá recovery. History recompute committed
contract, không sửa row cũ hoặc để metadata/top-level mâu thuẫn.

Study action-approval:v1 có immutable payload/model/scope/source/version hash +
TTL default1800s (config60..86400); legacy pending thiếu binding phải review mới.
Không rebind/gia hạn khi replay. Root -> member -> room -> approval/payload locks,
verify trước stage, commit trước dispatch. Unknown risky tool bị chặn trước
handler; không bật exec/HTTP/MCP/delete hoặc coi grant là approval. Generic actor
approval/durable resume vẫn mở, không suy exactly-once provider từ một Job.

Offline `evaluation.surface_regression` dùng frozen manifest SHA256, provenance/
fair permissions/budget + grading receipts; missing labels/results/samples là
blocked, failure/partial/cancel/quota không PASS. Không tự gọi/chấm model hay ghi
đè report; unknown cost khác0. Các fixtures synthetic chỉ test code engine.

Focused cuối158 v5, broad319 v3 trước hardening cuối, Notebook93 v2, adapter45 v1
và engine26 v1 đạt; suite giao nhau, giữ raw approval v2/Notebook v1 fail trước sửa.
P0C26-01..08 chỉ kỹ thuật. API + riêng recovery Agentic worker đã restart sau idle
guard; FE5173 giữ3.32, năm worker khác không restart. Serving23/smoke15 đạt:
`ai-execution-serving-p0-20261123-v1.json` và `deployment-2026-11-23T12-15-12.315Z.json`.
19 module/eval hashes,2 sessions revoke/protected unchanged, không model/business
write/migration/grant/32k thay đổi. Flow07/4 kiến trúc/PNG/SVG đã đồng bộ.
Guard cuối `context-idle-p0-contract-final-20261123-v1.json`0 run/job/6 worker
rảnh, helper dừng. Các gói lớn còn mở nằm ở bảng plan3.34/CLOSE26; không nhận
toàn plan xong từ batch P0 này hoặc sửa số nghiên cứu23/10.

**Tiếp23/11, plan3.33:** triển khai `turn-execution:v1` ở runtime/tool,
span riêng cho từng operation, lỗi/kết thúc hữu hạn, không auto retry hoặc đổi
publication/grant/model/32k. Agent/team model/tool cùng root UUID; Notebook
trace cùng receipt nguyên tử, replay không phát execution mới. JSON formatter
production dùng serializer thật, không tự append raw traceback; header correlation
client chỉ nhận UUID, restore context sau request. Metrics admin endpoint
`/api/v1/admin/ai-execution/metrics` có no-store/process instance; counter/gauge/
histogram không label user/model/trace hoặc giữ nội dung/lịch sử trace trong RAM.
Không coi execution success là answer/task success, billing hoặc full run contract.

Focused135 v6 cuối, shared202 v1 trước hardening cuối, direct/queue2 trace-roots
v1, Notebook93 v2 đạt; giữ raw v1/v2/v4 và model failures cũ. OBS26-01..07 chỉ
tích regression kỹ thuật. API đã restart sau guard rảnh; serving14/14
`ai-execution-serving-20261123-v1.json` giữ8 source hashes, hai phiên QA revoke,
protected unchanged; smoke15 `deployment-2026-11-23T11-15-30.027Z.json` đạt.
FE5173 giữ nguyên image3.32; không worker restart/migration/model/business writes.
Bốn PUML/8 SVG/PNG đã đồng bộ. Guard cuối
`context-idle-turn-observability-final-20261123-v1.json`0 run/job/6 worker rảnh,
helper đã dừng. P0 tiếp: full unified run projection, action-specific risky-action
approval, quality eval và governance. Central collector/durable metrics/dashboard/
alert/worker scrape vẫn mở; P1 durable actor/task persistence/handoff cũng mở.
Không tự bật side effects/egress hoặc replay provider để đóng các gate này.

**Tiếp23/11, plan3.32:** yêu cầu hoàn tất plan đã được đối soát vào bảng gói
hiện hành, sửa các mô tả cũ về task board/undo/summary/Office. Native JSON
đã bổ sung source/backend/FE theo document-json:v1, cùng source-ID/ACL/grant
contract cũ, không dataset schema tùy ý. CLOSE26-01..17 và JSON26-01..06 đã
chuẩn bị trong file nghiệm thu chung; các gate BLOCKED-IMPL/EXTERNAL giữ mở,
không đóng toàn plan từ việc thêm case test.104 file/catalog(v2),113 shared(v3),
4 direct/queue/grant(v4) đạt; giữ v1 hai fail prepare schema. FE200/typecheck/
lint/build, browser33/66 đạt. FE5173 nạp `20261123-json-document-v1`, source
`8eb9b7f4232920954c3f2df5dc39b363ba4738af47fed8f50b80e6ce47d261b4`;
API restart sau guard rảnh, không migration/worker restart/grant/model/32k đổi.
Serving61 (`file-library-serving-1795429967950`), smoke15
(`deployment-2026-11-23T10-33-02.676Z.json`) đạt; protected snapshot không đổi,
session revoke, không model turn hoặc ghi nghiệp vụ. JSON26 chỉ tích regression
kỹ thuật; CLOSE26 và các gate live/research giữ mở. Không ghi đè raw model
failures. Bước implementation tiếp: durable actor wait/resume (BUILD-30..34)
và block/thread/proposal (NOTE-01..04), không coi public handoff/insertion là
đã thay thế các contract đó; sau đó full research/learning/control plane và
các gói còn mở theo bảng3.32. Không tự xóa repo tham khảo hoặc bật quyền mới.
Guard cuối `context-idle-json-document-final-20261123-v1.json`0 run/job,
6 worker rảnh; helper test dừng, giữ serving5173. Các receipt đều ở results
mới, không thay kết quả lịch sử hoặc nhận toàn plan đã hoàn tất.

**Kiến trúc riêng23/11:** `docs/uml/surfaces/` có bốn PUML component độc lập
cho Chat mặc định, Agent riêng, shared-task-team:v2 và Trợ lý Sổ tay; có
source map, SVG/PNG và giới hạn quyền/lifecycle. Đã kiểm cú pháp/render cục bộ,
không thay Flow06/07, runtime, dữ liệu hoặc trạng thái gate chất lượng model.
Đây là bổ sung tài liệu cho plan3.31, không phải một rollout/tính năng mới.

**Tiếp23/11, plan3.31:** shared-task-team:v2 có queue/DAG/claim riêng trong
team_scheduler.py; model dùng create_tasks/wait_for_tasks, đường assign_tasks
cũ chỉ tương thích. Broad97(v4),98(v6) và focused16(v8 source cuối) đạt, gồm
pause/source tool/Study staging; giữ raw fail costv2. FE200 unit/typecheck/lint/
build và browser85 task detail/no-stale-spinner đạt. FE5173 đã nạp
20261123-shared-task-team-v1, API restart sau guard và kiểm schema queue thực.
Serving58 (`file-library-serving-1795418054314`),smoke15
(`deployment-2026-11-23T07-14-08.275Z.json`) đạt; không ghi nghiệp vụ/model turn,
snapshot không đổi/session revoke. Guard cuối0 run/job/6 worker rảnh,
Vite5174/helper dừng. PUML06/07 và SVG/PNG đã đồng bộ. Không tự gọi lại model hoặc đổi grant/
model/32k. Các gate chất lượng từ3.30 vẫn mở; đây chưa là AI quality acceptance.

**Mốc trước23/11, plan3.30:** bỏ trần cứng hai worker: theo việc độc lập/thành viên
rảnh/quota giao việc và ngân sách chung, tối đa7 worker trong nhóm8. Preflight
prompt/history trước dispatch; thiếu ngân sách từ chối cả đợt, không âm thầm
bỏ task hay nâng32k. max_rounds là tổng giao việc1..12; nhóm mới7, nhóm cũ giữ
nguyên. Đây vẫn là team theo đợt/request, chưa có open queue/dependency scheduler
bền/worker xuyên lượt. Agent riêng là independent Agent, không mặc nhiên subagent.
Ba lượt model thật ở huhuhu KHÔNG đạt chất lượng: câu chốt sai mục tiêu, Iris
đọc đúng nhưng lead hết budget, rồi actor lỗi; đọc lịch sử cuối401 phiên hết hạn.
Receipt group-live-20261123-fdada479.json giữ nguyên, session revoke,0 run còn
hoạt động/protected snapshot không đổi. Không retry/đổi model; TEAM26-06..08 mở.
Xem plan3.30 để phân biệt chứng cứ kỹ thuật với chất lượng model.

Chốt3.30: BE92(v3),32(v4),54(v5 prompt cuối) đạt theo suite riêng;3/5 worker
đồng thời,7 bị chặn trước dispatch khi không đủ32k. Giữ failv1/v2. FE194,
typecheck/lint/build và browser83 đạt (`workspace-2026-11-23T06-05-00.982Z`),
gồm @tên liền lời nhắn, không nhãn Giao việc/Trao đổi trong Chat; chi tiết vẫn
ở tab Nhiệm vụ. FE5173 nạp `20261123-dynamic-agent-team-v2`, API restart sau
guard và kiểm module; không worker restart/migration/grant/model change.
Serving58 (`file-library-serving-1795414096873`), smoke15
(`deployment-2026-11-23T06-08-08.344Z.json`) đạt; giữ fail smoke lúc API starting.
Không AI turn/ghi nghiệp vụ mới, snapshot không đổi/QA session revoke.
Vite5174/helper dừng, giữ5173. Bước kế: sửa chất lượng phân công/tổng hợp và
tiết kiệm truy hồi; TEAM26-06..08 vẫn mở, không tự thử lại model/đổi model.

**Mốc trước23/11, plan3.29:** bounded-team:v1 có `assign_tasks` tối đa2
worker/đợt, AsyncSession riêng và ngân sách con không chồng lấn trong32k chung.
Claim gắn task UUID/actor run dưới root lock; journal/evidence/outbox tuần tự.
`send_message` là hộp thư công khai đọc giữa hành động, không spawn subagent.
Schema nhóm không quảng bá call_agent cũ; parser giữ tương thích. Worker không
tạo team con/chạy nền. Tab Nhiệm vụ cạnh cấu hình/bộ nhớ: yêu cầu/phân công/
trạng thái/tool ID/kết quả từ public messages/events cùng branch; @tên theo
ID thực. Không đọc private run state vào UI hoặc coi tệp/trao đổi là kết quả
đã duyệt.173 hồi quy (v7),10 tập trung/canonical (v8),30 persistence/budget (v9)
đạt bằng DB biệt lập/provider doubles;194 FE, typecheck/lint/build và browser79
(`workspace-2026-11-22T22-51-54.468Z`) đạt. Giữ raw fail và pack cũ.
FE5173 nạp `20261123-bounded-agent-team-v2`; API restart sau guard rảnh,
worker/dependencies/schema không đổi. Serving huhuhu58/58
(`file-library-serving-1795388050372`), smoke15/15
(`deployment-2026-11-22T22-54-21.829Z.json`); không model/ghi dữ liệu nghiệp vụ,
snapshot không đổi và QA session revoke. Vite5174/helper đã dừng.
Bước kế: TEAM26-06..08 vẫn mở: model thật/equal-budget/dài lượt, nhất là quota
và chất lượng phân công. Chưa benchmark hoặc nhận ngang Chat chỉ từ test kỹ thuật.

**Làm rõ UI23/11:** mục Tệp đã tạo có tiêu đề riêng phía trên nút Xem tệp
cho Agent/nhóm. AgentFilesPopover dùng rounded-none/border-0/p-0 để bỏ khung
ngoài và lớp đệm, không đổi Popover chung hoặc border của combobox.
FE5173 nạp `20261123-files-popover-title-borderless-v2`; serving56/56
(`file-library-serving-1795383449888`), smoke15/15
(`deployment-2026-11-22T21-37-25.346Z.json`), typecheck/lint/build đạt.
Không ghi/model, protected snapshot không đổi và QA session đã revoke.

**Tiếp23/11, plan3.28:** thay tab Tệp bằng popover Tệp đã tạo ngay dưới
Học liệu được gắn trong cấu hình Agent/nhóm; header hồ sơ không còn Tệp.
Giữ filter tác giả/room từ3.27 và config drafts/readonly. Sổ tay: textarea
ở trên, ảnh/nguồn/model/gửi cùng hàng dưới. Rà nút tải lại: chỉ giữ một
nút theo phạm vi; bỏ thường trực ở picker Agent, recall con, cấu hình nhóm
và thông báo, nhưng giữ Retry lỗi. Reload memory chính cũng invalidate
recall cùng scope; không thêm polling/model.64 browser files,55 Sổ tay,
24 picker,30 notification/settings và41 profile/Stop đạt;172 unit/typecheck/
lint/build đạt. FE5173 chạy files-popover-refresh-v2; serving54/54
(`file-library-serving-1795382075818`), smoke15/15
(`deployment-2026-11-22T21-14-33.831Z.json`). Snapshot không đổi, QA session
revoke, không ghi/model; guard cuối0 run/job/6 worker rảnh. Vite5174 và helper
đã dừng, giữ5173. API/worker không restart; pack cũ/raw lỗi giữ nguyên,
không mở rộng quyền hoặc sửa dữ liệu thật.

**Tiếp23/11, plan3.27:** chỉ Chat thường giữ nút kho tệp trên header.
Nhóm có Tệp trong Hồ sơ; Agent có tab Tệp cạnh Bộ nhớ, agent_id lọc theo
tác giả công khai/native/legacy trước phân trang, không theo room/thành viên.
Ảnh Agent chỉ assistant đúng responding_agent; giữ owner/workspace/source
fencing. Reader bỏ modal trích dẫn giữa màn hình và header viewer lặp;
toolbar bản gốc chuyển lên hàng trên, excerpt có % truy hồi + popover chi
tiết, không phải accuracy. Dùng Popover hiện có để Escape không đóng cả
reader mobile.119 BE/172 unit, browser60 files/25 citation/22 access/13 layout
đạt; giữ raw lỗi/checker riêng. FE5173 chạy reader-agent-files-v2, API mounted
source đã restart sau guard rảnh; không đổi worker/dependency/migration.
Serving huhuhu52/52 (`file-library-serving-1795379611580`), smoke15/15
(`deployment-2026-11-22T20-33-50.538Z.json`); không request ghi/model, snapshot
không đổi, QA session revoke. Guard cuối0 run/job,6 worker rảnh; helper và
Vite5174 dừng. Không ghi đè pack directory-files-ui đã đóng. Raw smoke chạy
quá sớm lúc API starting giữ nguyên; lần cuối chỉ chạy sau health healthy.

**Tiếp23/11, plan3.26:** [danh mục và xuất xứ tệp](agent-build-2026-11-13/AGENT_DIRECTORY_FILES_UI_2026_11_23.md).
Header14px được ưu tiên hơn CSS h1 chung. Danh mục mở launcher/room hiện có,
cấu hình qua panel phải; không tạo room khi chỉ bấm tên. Hồ sơ nhóm có view
Tệp lọc conversation_id từ API; kho ngoài vẫn toàn workspace. Tên file mở
nội dung đã lưu, tải riêng, hiện xuất xứ và mở hội thoại gốc. Preview recheck
nguồn/branch/session như download. Không xóa QA, đổi model/grant/32k hay gọi AI.
Làm rõ cuối: Tổng quan/Thành viên/Cấu hình chung một tab Hồ sơ nhóm liền trang,
Bộ nhớ/Tệp vẫn riêng; header13px thường, không dùng menu năm view. Save/revisions
cấu hình Agent là nút viền icon+nhãn ngắn cao28px cùng hàng; tạo thành công mở launcher Agent.
Menu Agent có thêm xóa hội thoại riêng với xóa Agent; Chat thường/nhóm có ba
thao tác liên kết/tải/xóa mềm, xác nhận và khóa khi chạy. Merge memory cùng hàng reload.
Tất cả khi đang tạo Agent/nhóm đóng form có xác nhận, Hủy giữ nháp.
Cá nhân/Nhóm dùng danh sách hàng gọn thay thẻ cao: tên13px, avatar/action28px,
mô tả một dòng nếu có; không để khoảng trống hoặc nút Trò chuyện chữ lớn.
Giữ nội dung căn giữa1040px và lề24px desktop/12px mobile, không kéo sát hai mép.
Cấu hình item nhóm mở đúng Chat + panel nhóm, không còn trang editor trung gian;
tên/nút Chat chỉ mở hội thoại. Thanh lưu nhóm chỉ hiện ở view Hồ sơ/Cấu hình.
Catalog vẫn có Agent mẫu; UI danh mục đã ẩn templates, Tạo Agent dùng mẫu mặc
định và chưa có bộ chọn mẫu rõ trong form. Không nhận đã phục hồi selector.
Chốt UI:191 BE,172 FE unit; browser48 danh mục/54 tệp/29 menu/35 memory,
Sổ tay52; serving huhuhu49/smoke15 đạt. FE5173 nạp group-file-origin-v11.
Không gọi model hoặc xóa dữ liệu thật; QA session revoke, guard0 run/job/6 worker
rảnh; Vite5174 và helper dừng. Giữ raw snapshot Agent thay đổi đồng thời ở probe
trước, không hoàn tác; probe cuối dữ liệu không đổi. LIB26-05..08 vẫn chưa tích.

**Trước đó22/11, plan3.25:** [kho tệp và UI nhóm](agent-build-2026-11-13/FILE_LIBRARY_UI_2026_11_22.md).
Header thư mục chung thay ảnh; filter định dạng, file source-bound và ảnh owner.
Sổ tay chỉ trang, floating cùng component. Bỏ file section nhóm, hồ sơ nhóm
4 icon gọn; tạo Agent/nhóm là form liền trang2 cột, thay wizard cũ. Không đổi
model/grants/32k hoặc gửi model mới. Chặn cả tệp lỗi lịch sử trên UI/download/
export, giữ nguyên raw receipts. API GET /study/files recheck từng file,
no-store/owner/private; legacy Agent file phải có published lineage. Kiểm thử/
serving/cleanup xem báo cáo; không nhận AI đã trả lời tốt hoặc quota đã hết.
Chốt23/11:189 BE,172 FE, browser36/Sổ tay52, serving22/smoke15 đạt.
FE5173 nạp file-library-v3; không chạy644, LIB26-01..04 vẫn chưa tích.

**Trước đó22/11, plan3.24:** [kiểm Chat thật và sửa file](agent-build-2026-11-13/CHAT_FILE_LIVE_2026_11_22.md).
7 POST Chat thật/3 phòng QA, cùng model3.1 và nguồn Iris; không xóa thêm dữ liệu.
Phát hiện partial mất bảng và đóng gói câu lỗi kiểm chứng thành Word. Source
cuối giữ hàng verified/bảng, một retry same-model/evidence có review độc lập,
chặn auto-file khi generation/review lỗi. Catalog mẫu giữ16 grants, Office
opt-in, không sửa cấu hình cũ.307 hồi quy và Sổ tay94 đạt/2 migration skip;
serving catalog8/smoke15 đạt, backend/agentic đã nạp, FE5173 giữ bundle file-v2.
Model/Critic quota503/429: chưa có full Word pass sau bản sửa cuối, không retry
hoặc đổi model. FILE26-13..15 để trống;644 không chạy. Evidence pack chat-file-live
riêng; giữ raw fixture/browser/quota fail, không sửa pack đã đóng trước đó.
Bước tiếp: khi có quota, chạy đúng3 prompt trên QA mới, mở Word kiểm đủ nội
dung+citation/F5/ngữ cảnh; không nhận parity từ số test kỹ thuật.
Guard cuối0 run/job,6 workers rảnh; helper test đã dừng, QA session revoke.
Giữ ứng dụng5173 hoạt động; không có migration serving hoặc grant/model change.

**Trước đó22/11, plan3.23:** [tạo/xuất file native](agent-build-2026-11-13/DOCUMENT_FILES_2026_11_22.md).
MD/TXT/CSV/DOCX/XLSX/PDF/PPTX dùng renderer chung, source-bound receipts,
download recheck và reset purge. Không tự cấp create_document_file:v1 cho
Agent cũ; giữ32k/model/source policy. Native export không enqueue media.
Không sửa evidence pack panel-recall đã đóng; file feature có pack riêng.

**Trước đó22/11:** [panel và UI gợi nhớ](agent-build-2026-11-13/AGENT_PANEL_RECALL_2026_11_22.md),
plan3.22. Chat/AgentDetail dùng chung drawer, desktop đẩy cả header; bỏ subtitle,
bốn tab cấu hình phụ và placeholder tải. Form đã có liền trang, tạo mới giữ
wizard. Memory Agent/nhóm có preview theo câu hỏi gần nhất, selector runtime,
owner-only/no-store/rollback index tạm; không grant hoặc receipt model đã dùng.
Không dùng private text hiện tại thay nội dung revision lịch sử. CRUD/revoke
làm mới/ẩn preview; không tự vào personal Memori hoặc public events nhóm.
BE32 và31 theo suite, FE170/typecheck/lint/build đạt. UI cuối40/40, memory34/34;
Chat panels42 trước guard cuối chỉ thuộc Agent. Serving huhuhu27/27, smoke15/15,
không model/web POST. Giữ failed fixture/early-health receipts; không chạy644
hoặc baseline parity AIConfig cũ. FE5173 bundle20261122-agent-panel-recall-v2;
backend/agentic nạp sau guard0, không migration/model/grant/32k changes.
Helper/Vite5174 dừng; QA session revoke, guard cuối0 run/job/6 worker rảnh.
AGUI26-07/08 chưa tích; benchmark model và nội dung receipt lịch sử vẫn mở.
Trạng thái UI chưa triển khai ở đoạn21/11 dưới đây là lịch sử, không bản hiện hành.

**UI Agent tiếp21/11:** đọc [panel hồ sơ và Stop](agent-build-2026-11-13/AGENT_PROFILE_UI_2026_11_21.md).
Plan3.21. Launcher mở direct room mới nhất chưa archive, chưa có thì central
Start; một panel phải với ba icon trên header panel. Draft cấu hình/Memory
giữ qua đổi view, menu tool/skill/source gọn; không đổi API/grant/model32k.
Stop trước root hủy local stream; known root đợi ACK, outage giữ retry,
terminal409 hòa giải history. UI/doubles29, memory34 trước icon cuối,
FE170/typecheck/lint/build đạt. test:parity baseline cũ lỗi AIConfig không
thuộc thay đổi này, giữ fail. FE5173 đã nạp bundle20261121-agent-profile-v1,
smoke15; backend không restart. Receipt serving/cleanup cuối xem report.
Serving huhuhu20/20, không model/web POST, QA session revoke; guard cuối
0 run/job/6 worker rảnh. Helper Vite5174 dừng, giữ FE5173.
User hỏi UI gợi nhớ: nên thêm receipt theo lượt trong view Memory, hiện mới
có quản lý memory và ID/revision auto-recall, chưa nối UI danh sách đã nạp.
Không tự ghi private text vào public events hoặc nhận đã có tính năng đó.

**Bổ sung tài liệu21/11 sau rollout:** user hỏi đánh giá logic/kiến trúc và
yêu cầu thêm ca cần test. Checklist nghiệm thu có ARCH26-01..16 và F01..04,
tất cả chưa tích, kèm thứ tự chạy/expected/evidence/budget. Làm rõ MEM26-06:
snapshot private phục vụ restore khác audit metadata immutable; xóa phải purge.
Không thay runtime, deploy, dữ liệu hoặc chạy model/test trong lượt docs này;
không sửa pack minh chứng đã đóng hoặc tính thêm20 ca vào644 mã lịch sử.

**Mới nhất21/11, đã triển khai:** [hoàn thiện Agent/Sổ tay](agent-build-2026-11-13/AGENT_NOTEBOOK_COMPLETION_2026_11_21.md),
plan3.20. Memory restore/merge/undo/purge và persistent local vector/entity
recall; group public request/result + bounded near-verbatim repair. Sổ tay có
rolling original-paragraph extracts và explicit Vision/Evidence/history/reset.
Giữ32.000 input/quyền/model, không xóa room hoặc tự vào personal Memori.
922 Agent/Chat,93 Notebook,10 lifecycle/nested purge,170 FE unit đạt; typecheck/
lint/build và UML render đạt. Browser doubles memory34/Notebook50; serving API
17/17 và browser11/11 không model POST/web. Giữ các fail/import/startup/checker
receipts, không dùng chúng thay live quality acceptance.
Migration serving scoped_context_v2 bảo toàn hash10 học liệu/cấu hình cũ.
Backend/agentic và FE5173 bundle20261121-scoped-context-v1 đã nạp; smoke cuối15.
Helper test và Vite5174 tạm đã dừng, không dừng ứng dụng5173. Guard cuối0 run/job,
6 workers rảnh; mọi phiên QA thu hồi.4 QA Agent/2 phòng mới, memory thử đã purge.
MEM26-P3/P4 hoàn tất chức năng, P5/model benchmark vẫn mở. Checklist644 không
chạy lại; CAP26-T29..36 để trống. Pack mới agent-notebook-completion, không sửa
pack actions/tools cũ. Export đa định dạng, full Research, durable wait/resume,
live16 Study/image và paired benchmark vẫn cần làm; lỗi quota cũ không retry.

**Tiếp21/11, source/serving cuối:** đọc [hành động actor](agent-build-2026-11-13/AGENT_ACTIONS_2026_11_21.md),
[Vision](agent-build-2026-11-13/AGENT_VISION_2026_11_21.md) và plan3.19. Có
Vision, native Study16 loại/tối đa4, explicit generate_image và pending USER
memory theo grant. Study Job+Message atomic, dispatch sau commit/Edit CAS;
failed peer không queue. Durable image nonce không auto-retry started/uncertain,
không gửi private context, billing chưa báo. Direct/group memory phải duyệt,
không tự vào personal Memori/graph. Không đổi grant/model cũ hoặc32.000 budget.

Backend cuối908/908 broad +44/44 focused/HTTP đạt, Notebook82, FE169 và
typecheck/lint/build đạt; giữ receipt lỗi trước. Đã nạp backend/agentic và
FE5173 bundle `20261121-agent-actions-v2` sau guard0. Smoke15; browser đọc
Vision thật24/24 (sau hai lỗi assertion citation chip, giữ raw fail), desktop/
mobile/F5, không model/web POST. Guard cuối0 run/job và6 workers rảnh, helper
test đã dừng. UI kiểm readiness+grant actual recipient, không hợp quyền peer;
Edit text giữ ảnh trừ khi user gỡ, không dùng new Send thay Edit.

Live Vision v2 Agent đạt, nhóm Critic gặp QuotaExceededException, tổng1/2;
không retry/đổi model/account.2 QA Agent/2 room mới, hash protected old data
không đổi; mọi phiên QA thu hồi. Chưa live đủ Study/tạo ảnh/memory và16 đầu ra,
không lấy doubles/browser làm parity. Bước tiếp: live có quota trên QA mới,
memory lifecycle/merge/undo/index/graph, Notebook summary/media, export và paired
held-out/equal-total-budget benchmark CAP26-03..08. Không xóa thêm room hoặc
ghi đè pack cũ. Report tuần10/inventory/UML/checklist bổ sung đã cập nhật;
644 chưa được chạy lại. Minh chứng mới ở21/11/agent-actions.

**Tiếp21/11:** [5 tool đọc nguồn/tệp theo DeepTutor](agent-build-2026-11-13/AGENT_TOOLS_2026_11_21.md),
plan3.17. Tool native theo UUID/ACL, không vendor/install runtime tham khảo.
AssistantAgent có source list/exact chunk và public room draft list/read/search;
grant cũ không tự đổi, metadata/file draft không thành citation. Hash receipt
shared root kiểm tới publication; không replay raw read vào private history.
Source/tests/deployment hiện hành xem report21/11, không lấy receipt20/11 làm
chứng nhận source mới hoặc tool count làm kết luận mạnh hơn. Giữ nguyên quota/
model/32.000 input, không tự bật web/exec hoặc xóa thêm phòng huhuhu.
Broad842 trước numeric normalization, focused source cuối89, Sổ tay82 đạt;
catalog serving5/5 và smoke15/15. Backend/agentic worker đã nạp, FE5173 giữ
bundle cũ. Protected data hashes không đổi, không AI turn/room mới, QA session
revoke/active0; helper test đã dừng,6 workers rảnh. Chưa đo model selection
hoặc chất lượng cộng tác sau thêm tool. Tất cả CAP26-03..08 vẫn giữ gate mở.

**Tiếp lượt hoàn thiện20/11:** nhóm giữ32.000 input, handoff mang goal_message_id
và receipt của USER gốc trên đúng branch. Actor draft/Critic dùng cùng excerpt
giới hạn; không truy xuất lại sau assistance đã duyệt, peer không giúp lan sang
phần việc ngoài task. Sổ tay dùng selector chung, tối đa256 cặp ứng viên cùng
trang,8 gần +4 cũ theo budget; UI vẫn20 cặp. Nguồn của context được kiểm lại,
không thành citation mới. Có82 test Sổ tay đạt, gồm200 lượt/reset/source revoke/
đọc nguồn đồng thời. Lượt live v11 team0/3, v12 continuation0/1: giữ fail.
V12 gặp provider503/429 bị báo nhầm model mismatch; source sửa phân loại,
không đổi model/key/grant. V13 vẫn0/1 vì provider hết capacity/quota ngay
generation đầu; không retry thêm. Broad cuối815/815, core83/83, smoke15/15.
Sổ tay source cuối82/82, guard cuối0 runs/jobs và6 workers rảnh; helper test
đã dừng, backend/FE5173 vẫn chạy. Đọc report cuối cho receipt; không lấy
các lát cắt này nhận đã hoàn tất toàn bộ plan hoặc ngang Chat.

**Tiếp20/11:** [chuẩn chất lượng AI chung](agent-build-2026-11-13/UNIFIED_QUALITY_2026_11_20.md),
plan3.16. Có answer standard chung và trần ToolRegistry theo grant/surface,
Sổ tay RAG theo nguồn chọn tường minh dùng retrieval/EvidencePolicy/Critic.
Migration additive notebook_evidence_v1; không đổi .env/auth/model/grants của
user hoặc xóa thêm room huhuhu. Trang vẫn riêng owner/workspace/page, không
tạo Conversation giả hay Memori. Policy full control plane, page rolling summary,
memory lifecycle, media/Study adapters và benchmark parity vẫn chưa đóng.
Đọc receipt/report20/11 trước khi dùng lại kết luận test19/11 bên dưới.
User chọn giữ32.000 input và chia qua lượt user, không tăng64.000. Source có
operational handoff cho preflight input hết khi có public peer đã xong, typed
continuation tách task completion; không tự resume/model call hoặc dùng failed
draft. Live v6 basic12/12, team1/3 (tổng13/15), chưa hết lỗi nguồn dài/lặp150.
Live chia lượt và hồi quy mới phải xem receipt/report trước khi nhận nghiệm thu.
Source cuối carry public work của handoff vào structured team_reply một lần,
receipt/hash gồm continuation. V8 basic12/12; v7 có handoff thật ở lượt thứ hai
nhưng chuỗi0/2, v9 lỗi input, v10 không hard-fail nhưng review chưa hoàn tất,
không giải quyết được trường tài khoản. Source cuối phân biệt review limit/
review outage với retrieval outage (cachev26). Không nhận model parity hoặc
đóng gate chia lượt; kết quả kỹ thuật và điểm chưa đạt nằm trong report20/11.

**Workspace test hiện hành theo yêu cầu mới:** [huhuhu](agent-build-2026-11-13/HUHUHU_WORKSPACE_TEST_2026_11_16.md),
`322ee8a9-ddc2-445d-9f71-af0b9f91829b`, cùng owner52300065. User đã xác nhận
xóa mọi hội thoại/phòng nhóm cũ tại đây:92 phòng soft-deleted qua API,
hash documents/versions/Agent/skill/memory trước/sau giữ nguyên. Tạo4 Agent QA
riêng, không sửa Agent cũ; phase live tạo phòng TEST16. Resume không xóa lại.
Không nhầm `huhuhu-regression-20261019` hoặc quay lại fixture hóa đơn QA15/11.

**Tiếp test và fix17/11:** [source-order anchors và actor prompt budget](agent-build-2026-11-13/HUHUHU_FIXES_2026_11_17.md).
Yêu cầu tiếp nối mới: [cộng tác không lặp](agent-build-2026-11-13/TEAM_CONTINUATION_2026_11_17.md).
Source có team-continuation:v1/assistance v3, public work sau history,
actor task riêng, receipt IDs đã thấy; regression đầu154 đạt. Source/serving
và model receipt cần kiểm riêng. Regression scope17/11 đạt93; live ASGI v4
0/3, v5 1/3, giữ fail.19/11 thêm bounded citation repair phải reverify,
regression156 đạt; guard0 đã nạp backend+celery-agentic, model/UI đang kiểm.
Không xóa thêm room hoặc nhận parity. Báo cáo tuần10 cập nhật đúng lịch sử.
Serving19/11 v1=1/3; provider trả rỗng và input budget lỗi,0 active/session revoke.
Browser14/14 đọc ca nguồn, vẫn thấy recap lặp. Guard input reserve sau Critic
được thêm, regression cuối157 đạt; nạp bản cuối sau guard0, helper đã dừng.
Lượt serving v2 cần đọc receipt mới, không ghép lượt trước thành3/3.
Serving v2 đã xong1/3; Python provider/actor lỗi, partial peer còn lặp150,
lead còn recap/in UUID. Không tái hiện input budget trong3 ca không có nghĩa
đã hết.0 active/session revoked, giữ room. Report tuần10/plan/evidence19/11
đã ghi giới hạn; bước tiếp semantic-delta/packing/provider, không claim parity.
Baseline huhuhu16/11 đã xong10/24, session revoke/active0, không xóa thêm.
Giữ raw fail. Source sửa CSV chunk0/JSON prefix theo latest scoped version,
bounded prompt excerpts, guard source-wide "học liệu" và assistance review;
không nâng grants/budget. Xem receipt regression/live riêng trước nhận parity.
Source cuối87 regression đạt; live v3 metadata/CSV/partial9/9 đạt, cùng
actual model3.1, session revoke/active0. V2 metadata3/3 nhưng CSV0/3 được giữ.
Chưa rerun toàn24; partial lặp dữ kiện và group CSV còn limitation thừa,
hai peer/multidoc/long budget vẫn mở. Không xóa thêm room khi resume.

**Lượt QA trước đó16/11:** đọc [báo cáo workspace tổng hợp](agent-build-2026-11-13/WORKSPACE_TEST_CONTINUATION_2026_11_16.md).
Giữ workspace `552f9b76-b120-47d1-8daf-ca8c87a7b0e3` đúng owner đã xác nhận,
không tạo lại hoặc thay Agent config/grants. Regression BE344/FE166,
browser76 và smoke15 đạt. Lượt live v12 và context/delegation bổ sung có
receipt riêng; không sửa lịch sử v11 hoặc nhận parity từ các số kỹ thuật.
Browser sửa phép chờ menu recovery; runner context kiểm response mới theo ID,
không lấy câu trả lời lượt cũ nếu request hiện tại lỗi. Mọi gate còn mở giữ nguyên.

**Mốc đề tài do user xác nhận16/11:** V6 và mô tả ELIT cũ là tài liệu nền trước
đợt nâng cấp FE/Chat/Agent riêng+nhóm theo plan. Không diễn giải vài ghi chú
chuyển tiếp của V6 thành tài liệu đã bao phủ đợt nâng cấp này. Đọc
[mô tả chi tiết đề tài mới](MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.md)
khi cần giới thiệu phạm vi/kiến trúc/đóng góp/thực nghiệm sau nâng cấp. Bản mới
giữ tên đề tài, tách hiện thực và mục tiêu, không sửa Word V6 hay số liệu cũ.

**Mục tiêu mới16/11:** [Capability chung](agent-build-2026-11-13/UNIFIED_AI_CAPABILITIES_2026_11_16.md)
và plan3.13/CAP26-01..08: cùng chuẩn chất lượng, khác quyền và mức tự chủ.
Lát cắt hiện tại thêm authenticated read-only readiness catalog cho4 surface,
composer tải khi mở `+`, disable ảnh chưa nối trong actor/group, fail closed
khi lỗi/room chưa rõ và cho tắt mode ảnh cũ. Không cấp grant, bật web hoặc
đồng nhất catalog với provider health/quyền thực thi. Backend212 regression,
FE166/typecheck/lint/build đạt; package `20261116-unified-capabilities-v1`
đã lên5173 sau idle guard0, browser serving76/smoke15 đạt. Một GET bị abort
chủ động để kiểm error/retry, không AI turn mới; archive restore/session revoke.
Receipt header-loading assertion fail giữ nguyên, rerun đợi group context đúng.
P0 Notebook RAG/quality,
full policy control plane và mọi parity CAP26-03..08 vẫn mở. Các package/số
test trong snapshot memory/menu bên dưới là lịch sử, không phải bản mới nhất.

**Memory/menu16/11 hiện hành:** đọc [scoped context](agent-build-2026-11-13/SCOPED_CONTEXT_2026_11_16.md)
và MEM26-P0..P5 ở plan chính. Source có ContextService chung, old-episode recall,
verified summaries, Agent approved recall theo grant, group operational projection,
chặn private config/tool memory trong nhóm, source receipts và owner memory edit CAS.
Backend/6 worker đã nạp sau idle guard0; FE package
`20261116-scoped-context-composer-v2` đang ở5173. BE741 regression trước final
metadata/cache tweaks,83 targeted trên source cuối; FE163/typecheck/lint/build,
team37/memory30 component và serving61/smoke14 đạt. Test model doubles khác với
live parity; serving browser chỉ đọc câu trả lời đã lưu, không gửi AI mới.
Không tự bật personal extraction cho Agent/group, không tự chia sẻ memory
chỉ vì hai phòng có cùng thành viên. Group vẫn room-bound.
Menu dấu `+` đã thu nhỏ13px/11px, không mở grant/capability mới. Xem
[ma trận](chat_modes_matrix.md):20/11 Sổ tay đã có selected-source RAG/old-episode
recall, chưa Memori/ảnh/rolling-summary parity; actor vẫn
chặn ảnh dù menu dùng chung. P3/P4/P5 còn extraction/merge/index/graph và
paired100–200-turn model benchmark; không nói hoàn tất100%. Các package/số
test trong đoạn header/natural-source bên dưới là snapshot lịch sử.

**Tiếp nối UI16/11:** đọc [header và phạm vi bộ nhớ](agent-build-2026-11-13/CHAT_HEADER_CONTEXT_2026_11_16.md).
Gỡ icon thông tin nguồn nhưng giữ source gate/citation. Chat mở Memori cá nhân;
Agent mở bộ nhớ riêng trong hồ sơ Agent; nhóm quản lý bộ nhớ chung trong hồ sơ
nhóm, không giữ pane Memori cá nhân từ phòng trước. Đây chưa phải semantic
recall tự động cho Agent/nhóm. Đã lên5173 bằng package `20261116-context-header-v2`;
FE163 unit/typecheck/lint/build, team36/group35 (doubles), serving43 trên hội thoại
QA đã lưu và deployment14 đạt. Không gọi model mới; helper đã dừng, phiên test
revoke, archive khôi phục. Receipt v4 bên dưới là snapshot trước header mới.

**Hiện hành16/11:** đọc [report nguồn tự nhiên/UI](agent-build-2026-11-13/NATURAL_SOURCE_RESPONSES_2026_11_16.md)
trước các snapshot15/11. Một Chat mặc định, bỏ nhãn AI/câu dẫn cứng/web CTA và
trace composer cũ; giữ gate dữ kiện riêng/thời sự. Model có thể bổ trợ khái
niệm/phương pháp/ví dụ sau bounded independent review. Review/provider/budget
lỗi vẫn có fallback an toàn, không giả vờ mọi phản hồi do model viết mới.
Peer có citation riêng; file + lời nói cùng delivery chỉ một response/avatar.
**Chốt16/11:** cache v20/assistance v2/Critic v12 đã lên serving. Full live v10
20/23; targeted v11 kiểm14 ca trên source cuối, đạt13/14 (Chat3/4, direct6/6,
nhóm4/4), không full23 mới hoặc same-model benchmark. Một Chat partial còn mất
tổng tiền khi catalog gộp cùng claim thiếu nguồn; ghi rõ trong report/plan.
Không nói Agent đã ngang toàn Chat hoặc hoàn tất100%.

Workspace QA mới đã được tạo đúng tài khoản người dùng xác nhận
`52300065@student.tdtu.edu.vn`: `552f9b76-b120-47d1-8daf-ca8c87a7b0e3`, tên
`Kiểm thử Agent & nguồn yếu - 15/11/2026`. Fixture model `gemini-3.1-flash-lite`;
baseline20 ca12 đạt/8 không đạt; rerun v2 đạt18/20, giữ nguyên2 lỗi scope/coverage.
Supplement v3 đạt2/3 theo rubric; report giải thích một ca Agent có citation
ở phần mô tả hóa đơn, không gán citation vào code Python. Không sửa receipt
để nhận100% trí thông minh. v4 đạt22/23; v5 đạt6/9 sau guard quá chặt. v6 dừng
đúng HTTP409 do Agent QA đã đổi revision/model; không ghi đè thay đổi của user.
v7 đủ23 ca, đạt21: mất claim đúng khi aggregate refusal và suy absence từ quote
phủ định sai chủ đề. Giữ mọi receipt lỗi. Model thực tế v7 gồm14 lượt3.1 và9
lượt3.5 do Auto, không phải paired same-model benchmark. v8 đạt19/23; v9 đạt22/23.
v10 lộ lại sai mã (đã thêm ID gate), citation ở lời dẫn và một file đã tạo nhưng
model sai action schema. v11 các ca sai mã/nguồn đủ/bổ trợ/memory/file đạt;
partial Chat còn lỗi completeness. Không sửa receipt cũ để lấy điểm cao.

UI đã lên5173 bằng package `20261116-natural-source-v4`: bốn filter nguồn tách
khỏi Tag; archive Chat/nhóm cạnh chọn nhiều và bỏ khỏi Settings; old link có
redirect giữ workspace. Nhóm archive ẩn quick directory, restore giữ room đang
mở; tên/ba chấm chung nền. Tên nhóm/bong bóng12px, prompt nền xám. Backend
465 regression đạt trên source cuối (v16), FE163 unit/typecheck/lint/build,
browser sources49/details12/team34,
serving browser31 trên actual messages v11 và deployment14 đạt đúng scope
ghi trong report. Ảnh có cả hồ sơ và vùng trả lời mobile riêng. Không có
test Google consent mới. Lượt build đầu thiếu RAM làm Docker ngắt, đã khôi phục
engine/dịch vụ/DeepTutor; không đổi auth/.env/cổng/volume hoặc chạy reset.
Backend/Celery Agent đã nạp cache v20/Critic v12 sau idle guard0. Giữ original
claim đã verified trong mixed-draft refusal, không vượt contract/conflict/outage
veto. Quote có thật không đủ semantic proof: guard hữu hạn yêu cầu literal
negative assertion; paraphrase/dịch được xử lý bảo thủ, không hứa full audit.
Task giao việc bỏ prose citations, giữ literal code, không cấp nguồn của
caller. Peer citation lỗi fail riêng, root/model/quyền/Stop/budget vẫn dừng.
Guard mã tài liệu tường minh ưu tiên original user goal; không phải semantic
entity resolver cho mọi tên. Fingerprint445 file trong backend/worker khớp;
helper đã dừng, phiên QA revoke và archive state đã khôi phục.

**Kế tiếp:** sửa atomic claim/citation binding cho Chat partial v11 trong
BUILD-73/PARITY-03/S3, không nới gate; kiểm action-schema reliability và source
intro thừa trước mở rộng memory/Study/ảnh. PARITY-03..06 vẫn mở, không nhận
Agent đã ngang toàn Chat. Plan3.12 link17 tiêu chí
ADD26-01..17 để trống trong checklist644; chỉ thêm tiêu chí, chưa chạy lại toàn
chiến dịch và không sửa644 mã/lịch sử cũ. Receipt/ảnh portable có đường đọc tại
report16/11; source test doubles khác với serving/model thật. Không quay lại
label AI hoặc tự bật web chỉ vì tài liệu thiếu.

**Yêu cầu mới15/11:** mỗi Agent xong là hiện footer model/token/time và toolbar
riêng ngay, không đợi trưởng nhóm. Public outbox run+exchange là nguồn cho thao
tác sớm; Edit vẫn đợi commit nhánh. Đọc
[per-Agent completion](agent-build-2026-11-13/PER_AGENT_COMPLETION_2026_11_15.md).
Người dùng đã duyệt thực thi nguồn yếu theo [plan chính revision3.10](IMPLEMENTATION_PLAN.md) và
[đối chiếu/thiết kế nguồn](agent-build-2026-11-13/SOURCE_POLICY_RESEARCH_PLAN_2026_11_15.md).
Đọc [triển khai EvidencePolicy/web](agent-build-2026-11-13/SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md).
Đã lên5173 với package `20261115-source-policy-v1`: regression749 và targeted
source cuối146 đạt; FE160 unit, typecheck/lint/build, browser source20/nhóm34,
serving HTTP22 và deployment14 đạt. PUML06/SVG/PNG đã đồng bộ, portable evidence
có manifest hash. Helper review đã dừng, synthetic serving accounts đã dọn.
Web provider chưa cấu hình và UI báo đúng; không gọi search/model thật hoặc
đổi `.env`, Auth/Login/cổng. Không tích PARITY-03..06/BUILD-53/70..74 toàn bộ:
fixed P3 còn contract riêng; memory/Study/ảnh parity, full adaptive recovery/
deep-research report, durable web policy/cancel và live paired benchmark còn mở.

**Đã chốt rollout15/11:** per-Agent completion đang phục vụ5173, package
`20261115-per-agent-v2`. Backend regression636 đạt, source cuối targeted21 đạt;
FE158 unit, component browser34/nhóm34/Chat12 bằng doubles, serving HTTP32 và
deployment14 đạt. API thật xác nhận pin/feedback peer trước khi lead xong;
fixture synthetic đã dọn, helper test đã dừng. PUML06/SVG/PNG và evidence có hash
đã cập nhật. Không có live-model quality acceptance mới; Agent/nhóm vẫn chưa
ngang toàn bộ Chat. Trạng thái này là mốc trước triển khai EvidencePolicy;
đọc báo cáo source mới ở trên, không tự bật web hoặc nhận toàn bộ Agent đã hoàn tất.

**Sửa response15/11:** bỏ gạch ngang Markdown và khối phân công khỏi câu trả lời;
mọi Agent dùng cùng thanh nút. Snapshot này chờ parent save, đã được thay bằng
per-Agent completion ở trên. Ghim/đánh giá thành viên
có `source_exchange_id` và tác giả do server kiểm tra, không gán vào trưởng nhóm.
Đọc [response actions](agent-build-2026-11-13/RESPONSE_ACTIONS_2026_11_15.md)
cho kiểm thử/rollout của thay đổi này. Không thay runtime điều phối hoặc đóng
các hạng mục PARITY còn mở bên dưới.

**Tiếp nối15/11:** plan revision3.8 thêm PARITY-01..06 cho năng lực Chat/Agent.
Đã nối ngữ cảnh công khai và work ledger cho thành viên nhóm, vai trò trưởng
nhóm, rolling summary có source lineage và activity thật được replay. FE dùng
chung response/actions, sửa inline code và hiện số Agent đang xử lý. Hook nền
không tự trích Memori cá nhân từ Agent/nhóm. Đọc
[tổng hợp15/11](agent-build-2026-11-13/TEAM_CONTEXT_2026_11_15.md) cho source,
receipt, rollout và giới hạn. Đây là lát cắt đầu; chưa có toàn bộ Chat/Study/
ảnh/Research parity, semantic/graph memory Agent hoặc durable wait/resume.
Kiểm cuối15/11: backend705, FE155 unit, browser team19/Chat12/nhóm34/lifecycle23/
Notebook36, serving activity31/lifecycle25 và deployment14 đạt đúng phạm vi
doubles/synthetic ghi trong report. Source cuối đã phục vụ5173, helper test đã
dừng. Việc kế tiếp là PARITY-03 (capability/context/tool dùng chung), không
quay lại sửa Login/cổng hoặc gọi lát cắt này là hoàn tất toàn bộ Agent.

**Phiên hợp nhất lõi14/11 mới nhất:** người dùng yêu cầu thực thi kiến trúc chung
cho Chat thường, Agent riêng, nhóm và Sổ tay, kèm một PUML tổng hợp. Source mới
dùng `TurnRuntime` theo delivery; giữ domain ACL/history/publication riêng.
Sổ tay có API/lịch sử theo trang, không dùng hidden Chat hoặc tự ghi Memori.
Đọc [tổng hợp thay đổi và kiểm chứng](agent-build-2026-11-13/SHARED_TURN_RUNTIME_2026_11_14.md)
và [PUML06 chung](uml/06_chat_full_flow.puml) trước các snapshot lịch sử bên dưới.
Chưa suy toàn UAG hoặc serving đã đạt từ việc thêm module; xem trạng thái kiểm
và rollout trong bản tổng hợp mới, không dùng receipt pull cũ thay thế.
Lượt cuối THINKPAD: backend693/693, Notebook66+1 skip migration riêng/2 migration
checks đạt, FE151 unit, browser Notebook36/Chat12/nhóm34 đạt bằng doubles;
serving HTTP28 và deployment14 đạt. Migration serving `notebook_assistant_v1`,
FE mới đã lên5173; không gọi model mới hoặc commit/push. Durable actor wait/resume
và mọi tool parity chưa được đóng. Receipt/ảnh portable có SHA-256 nằm trong
bản tổng hợp, không phụ thuộc output bị ignore.

**Yêu cầu tài liệu mới14/11:** đã tạo [ba PUML full flow tham khảo](uml/reference_repos/README.md)
cho DeepTutor, xiajiao và OpenAgents Workspace, với source map/hash42 file và
SVG/PNG đã kiểm. Đây chỉ là mô tả source upstream, không triển khai tiếp
durable wait/resume hoặc đổi runtime TheDocAI. Trạng thái source/test/rollout
của lần pull trước vẫn ở mục5; UAG chưa hoàn tất vẫn ở mục6.

## 1. Người dùng đang xây gì

TheDocAI là ứng dụng học cá nhân từ học liệu, Chat, Sổ tay và bài luyện tập.
Đợt hiện tại mở rộng thành **nhiều Agent độc lập cùng trao đổi trong nhóm**:

- Mỗi Agent có danh tính/avatar, cấu hình có phiên bản, model, quyền công cụ,
  kỹ năng Markdown, lịch sử phiên và bộ nhớ riêng.
- Nhóm có thành viên, Agent điều phối do người dùng chọn, phân công riêng từng
  thành viên, tài liệu/kỹ năng/bộ nhớ dùng chung và ngữ cảnh có nguồn gốc.
- Giao việc phải gọi model/tool loop của Agent nhận việc thật. Không để một
  model tự viết lời thoại của mọi Agent hoặc buộc chạy Reader/Planner/Critic
  như bốn vai cố định rồi gọi đó là nhiều Agent độc lập.
- Câu trả lời và tệp công khai có đúng tác giả/avatar. Không hiển thị private
  reasoning; trace kỹ thuật không thay cho cuộc trao đổi công khai.
- Giữ năng lực và các chốt an toàn của Chat đang có khi nối runtime mới.
  Không bỏ RAG, kiểm chứng citation, quyền nguồn, Edit/rollback hoặc Study cũ
  trước khi phần thay thế có kiểm chứng tương đương.

**DeepTutor là tham khảo chính cho UX.** OpenAgents và xiajiao cung cấp các
pattern delivery, công cụ, memory và lifecycle. Tích hợp vào auth/provider/DB
của TheDocAI, không ghép nguyên ba backend hoặc sao chép giả định quyền của họ.

## 2. Thứ tự cần đọc

| Thứ tự | Tài liệu | Đọc để hiểu |
|---|---|---|
| 1 | [Quy tắc repository](../AGENTS.md), [quy tắc FE](../fe/AGENTS.md) | Phạm vi sửa, bảo toàn dữ liệu, test, docs, những quyết định đã bị thay thế |
| 2 | Tài liệu đang mở này | Ý định người dùng, trạng thái phiên, điểm tiếp tục và những việc không được khôi phục |
| 3 | [Plan chính](IMPLEMENTATION_PLAN.md), phần **Lộ Trình Hợp Nhất** và UAG-00..08 | Plan duy nhất; phân biệt đã triển khai từng phần với ô tổng chưa hoàn tất |
| 4 | [Review tích hợp](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md), ưu tiên các mục mới nhất | Source, quyết định sửa, receipt, lỗi và giới hạn từ lúc xây Agent |
| 5 | [Nhật ký FE](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md), đọc từ cuối lên | UI mới, các yêu cầu đã đổi và hành vi không được phục hồi |
| 6 | [Full flow Chat](uml/06_chat_full_flow.puml), [research DAG](uml/07_agent_full_flow.puml), [contract Chat](chat_modes_matrix.md) | Các nhánh thực thi và chốt cần giữ; DAG nghiên cứu không phải runtime Agent cá nhân/nhóm |
| 7 | [API](API_REFERENCE.md), [ERD](ERD_DIAGRAM.md), [inventory source](CODEBASE_INVENTORY.md), [test thủ công](MANUAL_CHAT_TEST_PLAN.md) | Tìm module/contract/migration và xác định phạm vi test |
| 8 | [Thiết kế tích hợp](research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md), [source refresh](research/reference-repo-reviews/REFERENCE_REFRESH_2026_11_10.md) | Căn cứ tham khảo và TARGET; không coi mọi thiết kế ở đây đã chạy |

`agent-build-2026-11-09/BACKEND.md`, `FRONTEND.md`, `VERIFICATION.md` và
`BROWSER_VERIFICATION.md` ghi đợt bàn giao đầu. Đọc review tích hợp mới nhất
trước; không dùng snapshot 09/11 để phục hồi Settings/Agent, mode hoặc frontend cũ.
Checklist 644 mục và báo cáo tháng 10 là lịch sử nghiệm thu, không phải phần trăm
hoàn thành Agent mới. Markdown sửa không tự làm OpenAPI/Word/PDF cũ cập nhật.

## 3. Các quyết định cần giữ

- **FE duy nhất là `fe/`.** `frontend/` đã được người dùng yêu cầu xóa; không tạo
  lại. Static FE phục vụ `http://localhost:5173`, API `http://localhost:8000`;
  dev FE riêng là 5174. Không đổi cổng để né lỗi.
- UI gọn theo Chat: header 52px, chữ thường 14px, nút icon/tooltips, pane bên
  phải không làm tối nền, mở một pane thì đóng pane kia và đẩy Chat trên desktop.
- Chat thống nhất; ba mode nguồn cũ đã bỏ. Chọn Agent/nhóm **không** ép
  `source_only`. Typed constraint nội bộ còn tồn tại để bảo toàn contract API;
  không khôi phục selector cũ hoặc nhãn “Chỉ học liệu”.
- Chat không còn nút mở Studio/tác vụ. Học tập quản lý tạo bài và kết quả;
  các tab kết quả giữ trạng thái khi đổi trang. Sổ tay có pane viết nháp.
- Settings nằm trong menu workspace; không phục hồi trang quản trị/vai trò
  toàn cục trên FE. Quyền backend vẫn phải giữ, không nới ACL vì dùng cá nhân.
- Skills là `SKILL.md` có metadata và body, nạp theo nhu cầu. Skill không phải
  executor và không tự cấp tool, shell, credential, HTTP hay MCP.
- Bảo toàn Login/Google restore, provider scope và các `.env` được chủ repo
  chủ ý theo dõi. Không sửa/untrack/in secret, commit/push hoặc xóa dữ liệu
  ngoài yêu cầu. Không sửa file của OpenMontage chỉ vì đang mở trong IDE.

## 4. Đã có trước phần full-flow đang làm

Các mục dưới đây đã có implementation và receipt theo phạm vi trong review:

| Phần | Hiện có | Chưa được suy ra |
|---|---|---|
| Agent cá nhân | CRUD, revision/CAS, clone, bật/tắt/xóa, wizard, avatar, cấu hình model/grants, lịch sử Chat | Không phải Agent chạy nền tự trị vô hạn |
| Nhóm | Tạo nhóm nguyên tử, membership, chọn điều phối/@address, phân công theo UUID, shared resources | Chưa đầy đủ Tasks/Data/Context/modes như ảnh tham khảo |
| Actor runtime | Child run/session/history/model/tool loop riêng; peer call thật; budget chung; finalizer công bố một lần | Chưa hợp nhất toàn bộ Chat/Sổ tay/Học tập vào cùng executor |
| Tệp | Tạo/lưu/tải bản nháp Markdown có creator/actor/parent provenance | Không có nghĩa đã hỗ trợ mọi định dạng Office/PDF/video |
| Skills | Built-in Markdown, custom import/export/revision, bound-skill manifest và `read_skill` | Chưa có ZIP resources hoặc thực thi scripts |
| Ngữ cảnh nhóm | Whiteboard ghim public answer có tác giả/hash và kiểm lại nguồn; phân công chỉ tới đúng thành viên | Không ghim private trace; chưa là memory tự trích hoặc citation |
| Memory Agent/nhóm | Kho reviewed riêng, approved/pending/rejected, expiry, exact dedup, CAS review/delete, audit và notification | Chưa có consolidation, semantic recall cho kho này, profile/undo |

Mốc trước phiên full-flow: backend 559/559, HTTP memory 42/42, browser/API
memory 34/34 và FE 143 unit. Browser/API 34/34 đối chiếu output model cũ,
**không gọi model mới**; không gọi đó là bằng chứng chất lượng model dài hạn.
Chi tiết nằm ở review mục 13, không cộng các tổng test thành acceptance chung.

## 5. Phiên hiện tại đang làm gì

**Hiện hành21/11:** source/serving/test ở đoạn đầu và báo cáo completion.
Không còn suite/helper/browser/Vite tạm đang chạy. Bản5173 giữ hoạt động,
memory/summary/Vision đã nạp. Không commit/push/revert thay đổi đang có.

**Phiên tài liệu CV15/11 trên máy thuyv:** đã cập nhật hai bản AI Engineer và
Software Engineer trong `docs/research/reference/`, mô tả Agent độc lập/nhóm
đúng implementation mới và đổi trạng thái TheDocAI thành `Completed` theo yêu
cầu chủ CV. Theo yêu cầu tiếp theo, cả hai PDF cùng tên cũng đã được thay bằng
bản xuất Word tương ứng. Đã kiểm2 trang mỗi bản; backup và receipt ở
[nhật ký CV](agent-build-2026-11-13/CV_AGENT_UPDATE_2026_11_15.md).
Phiên này không sửa source hoặc deployment; các mốc kỹ thuật bên dưới giữ
nguyên nguồn gốc. Không có Word/render/test của phiên CV đang chạy cần chờ.
Trạng thái trong CV không thay thế kết quả nghiệm thu kỹ thuật.

**Lịch sử tiếp nhận THINKPAD14/11:** người dùng báo bạn vừa push
và yêu cầu pull rồi làm tiếp. Checkout
`C:/Users/THINKPAD/Documents/GitHub/doc-chat-ai`, HEAD/origin `bbd6809`;
`git pull --ff-only` xác nhận đã đồng bộ, working tree ban đầu sạch.
Đã tái hiện/sửa race Stop dùng quyền cũ sau auth: kiểm lại authenticated owner,
membership và owned room dưới root lock, giữ khóa tới ACK. Stop14/14 và
backend651/651 đạt; FE143 unit/typecheck/lint/parity/retirement/build đạt.
FE mới đã phục vụ5173; browser lifecycle23/23, serving HTTP Stop25/25 và
deployment14/14 tại máy này. Không sửa Login/.env/cổng, không commit/push.

Chi tiết source/receipt, hai lượt harness lỗi được giữ và rollout tại
[pull review THINKPAD14/11](agent-build-2026-11-13/PULL_REVIEW_THINKPAD_2026_11_14.md).
E2E model thật mới nhãn `20261114-v1` đạt33/33 với ba lượt mới, hai child
session riêng, file/download/history/F5 và opt-in personal Memori. Session
test đã revoked, fact synthetic đã xóa; giữ workspace demo
`7fcf3d9b-a3d4-4ebf-91af-e0db6447c3de`. Helper đã dừng, không còn test/browser/
model call của phiên đang chạy; Vite có sẵn không bị dừng. Receipt/ảnh portable
được liên kết trong pull review, không phụ thuộc thư mục test-results bị ignore.
Receipt THINKPAD13/11 tìm thấy33/33 là baseline trước Stop mới, không gán cho
commit mới. Không coi33 checks là benchmark quality hoặc durable resume.
Gate docs toàn repo vẫn đỏ:52 link lịch sử và PDF gốc thiếu,0 contract errors;
không có link mới hỏng của pull review. Không thay hash/receipt cũ để làm xanh.

### Bàn giao lịch sử trên máy thuyv trước commit bbd6809

**Phiên Stop/reconnect14/11 trên máy thuyv:** chủ repo yêu cầu tiếp tục
và ghi Markdown cho người khác. Fetch lại xác nhận origin vẫn `2cb4aad`; phần
Stop/reconnect mới còn trong working tree, chưa commit/push. Đã sửa phân biệt
Stop Chat thường/independent, retry khi chưa có root, terminal trace hơn1.000
events, terminal checkpoint freeze, peer publication scope và run erasure404.
Trạng thái cụ thể/receipt mới tại
[VERIFICATION_2026_11_14.md](agent-build-2026-11-13/VERIFICATION_2026_11_14.md).
Không tính lượt Docker/CDP bị ngắt vì RAM là đạt, không suy live model từ doubles.

- Backend source cuối v6 đạt **625/625**, không skip/error:
  `server/evaluation/results/agent-lifecycle-regression-20261114-v6.xml`.
  PostgreSQL test cách ly thật; model actions dùng doubles.
- Serving HTTP/PostgreSQL đạt **25/25**, đã cleanup đúng fixture synthetic:
  `server/evaluation/results/agent-lifecycle-live-20261114-v2.json`.
  Probe kiểm lifecycle/ACL/outbox, không gọi model sinh câu trả lời.
- FE cuối đạt143/143 unit, TypeScript app/Node, lint, parity, retirement31/31;
  browser lifecycle23/23, Chat core12/12, nhóm34/34 bằng API/SSE doubles.
- API và worker Agentic đã reload sau khi xác nhận idle. FE source cuối14/11
  đã build và phục vụ5173, image `64b9169e...`, deployment14/14; cả13 dịch vụ
  healthy. API/workers không restart cho FE build. Helper/Vite/browser đã dừng,
  fixture HTTP đã cleanup; không có E2E gọi model thật đang chạy trên máy này.

**Tiếp nhận mới13/11 trên máy `thuyv`:** HEAD/origin `2cb4aad` (`77709`), trước
đó `330ab63`; fetch + pull ff-only đã xác nhận đầy đủ. Full-flow bên dưới nay
đã commit từ máy THINKPAD, không phải thay đổi chưa commit trên máy này.
Đã xây tiếp Stop có server ack và root/child fence, F5 root metadata và trace
cursor; source/receipt/deploy hiện hành ghi tại
[agent-build-2026-11-13/README.md](agent-build-2026-11-13/README.md).
Không có receipt `independent-agents-live-20261113-v2.json` trong checkout này;
chưa được gán PASS cho lượt E2E đã bàn giao là đang chạy trên máy khác.
Các mô tả “đang chạy”/deployment ở đoạn lịch sử dưới đây không chứng nhận máy
`thuyv`. Bảy bản nháp local cũ được bảo toàn trong `server/drafts/agent-build-2026-11-13/`;
không import memory cũ hay chạy notebook migration parent không tồn tại.

Yêu cầu full-flow12–13/11 trước đó: đọc full flow Chat, nối hệ Agent mới vào
dự án và giải thích memory nâng cao có trùng Memori của Chat không. Người dùng
đã yêu cầu tạo tài liệu bàn giao này trước khi tiếp tục; phiên14/11 đang nối
tiếp bằng lát cắt Stop/reconnect và các kiểm chứng ghi phía trên.

### Lịch sử full-flow12–13/11 đã có trong commit `2cb4aad`

Các mục dưới đây thuộc full-flow được tiếp nhận từ THINKPAD, không phải danh
sách thay đổi Stop/reconnect chưa commit của phiên14/11.

1. `IndependentAgentExecution` thành `independent-agents:v3`. Leader nhận
   public Chat history có giới hạn, đúng user/workspace/conversation và trước
   USER hiện tại hoặc target Edit. Peer chỉ nhận task được giao, không tự nhận
   toàn bộ lịch sử/private context của leader.
2. Actor history chỉ dùng child run có parent đã công bố và Message còn tồn
   tại trong nhánh hiện hành. Loại parent chưa công bố/thất bại, staged edit,
   nhánh tương lai và response đã xóa; không replay obsolete citation markers.
3. Thêm `personal_memori_search:v1`, dùng **Memori hiện có**, không tạo kho cá
   nhân thứ ba. Grant rõ ràng, mặc định tắt, direct Chat only, bỏ qua khi Edit;
   chỉ đọc memory facts đúng chủ sở hữu và workspace, không đọc pending/study.
   Content hash được kiểm lại trước model/tool/publication; raw recall không
   tự trở thành history lượt sau hoặc document citation.
4. Dùng chung bộ lọc output của Chat cho public peer messages, final answer
   và nội dung tệp Markdown. Không lưu/phát công khai secret/email/phone mà
   bỏ qua bộ lọc chỉ vì đó là `agent_message` thay vì answer chính.
5. `_new_message` lấy authenticated `request_user_id` khi được truyền rõ,
   không để tác giả USER bị rỗng chỉ vì caller không có contextvar HTTP.
6. Sửa hai UML để phân biệt runtime actor với research DAG, đúng pane không
   overlay, vị trí duyệt Memori và giới hạn recovery. Cả hai qua PlantUML
   `-checkonly`; chưa tái xuất/ghi đè SVG/PDF lịch sử.

### Bản đồ source để tiếp tục

| Nơi | Chịu trách nhiệm |
|---|---|
| `server/app/api/v1/chat.py` | Auth/provider scope, Send/Edit, lock, branch CAS/rollback và SSE |
| `server/app/api/v1/agent_runs.py`, `server/app/services/agentic/lifecycle.py` | Public root metadata, owner-scoped atomic Stop và root/child cancellation fence |
| `server/app/services/conversation/chat_pipeline.py` | Luồng Chat chung, guardrails, routing, RAG/Study/image và chuyển sang actor |
| `server/app/services/agentic/actor_execution.py` | Independent root/child, addressed peers, private history/model/tools, public work product |
| `server/app/services/agentic/chat_context.py` | Public history và current/Edit boundary dùng chung |
| `server/app/services/agentic/dispatch.py`, `finalizer.py`, `persistence.py` | Recheck scope, atomic publication, durable run/steps/outbox |
| `server/app/services/agentic/adapters/personal_memori.py` | Quyền đọc Memori cá nhân hiện có và recheck hash |
| `server/app/services/agentic/adapters/actor_memory.py`, `memory_repository.py` | Memory riêng Agent/shared group có duyệt |
| `server/app/services/memori/` | Memori cá nhân cũ: semantic recall, pending review, embeddings, graph |
| `server/app/services/quality/output_safety.py` | Output sanitizer chung, không thay mọi rail/safety policy |
| `fe/src/routes/Chat.tsx`, `AgentDetail.tsx`, `fe/src/components/agents/` | Chat/panes, directory/wizard, group profile, runtime menu, reviewed-memory UI |
| `server/tests/agentic/test_chat_actor_context.py`, `test_personal_memori_adapter.py` | Test mới của phiên full-flow |
| `server/tests/agentic/test_actor_lifecycle.py`, `server/evaluation/agent_lifecycle_live_smoke.py` | Race/ACL/checkpoint/publication và serving HTTP của Stop/reconnect; model doubles hoặc không gọi model |
| `fe/scripts/workspace-browser.mjs --agent-lifecycle-only` | F5, cursor1.206 events, early Stop/ACK order, fixed-P3 Stop, retry/mobile/ACL bằng API/SSE doubles |

### Kiểm chứng lịch sử của full-flow12–13/11

- Focused Chat/actor/Memori **65/65**: `server/evaluation/results/chat-actor-memori-20261112-v2.xml`.
  V1 giữ hai lỗi đã sửa, không xóa receipt thất bại.
- Regression rộng **633/633**, không skip/error:
  `server/evaluation/results/chat-agent-full-flow-regressions-20261112-v2.xml`.
  Gồm agentic, source/unified, guardrails keyword, migration merge, notifications,
  Chat modes và full-flow structural contracts. V1 lỗi tên test và không chạy
  ca nào, không dùng làm kết quả đạt.
- DB test cách ly thật; các hành động model dùng doubles. Test semantic recall
  dùng deterministic embeddings, **không phải benchmark embedding/model thật**.
- FE: 143 unit, typecheck, lint và production build đạt; vẫn có cảnh báo bundle
  lớn hơn 500KiB. Chưa suy ra SLO hoặc toàn UI đã được kiểm browser trong phiên này.

**Lịch sử triển khai13/11 trên THINKPAD:** tại lúc ghi receipt, code còn trong
working tree; sau đó full-flow đã vào commit `2cb4aad`. API và worker Agent từng
được restart sau gate jobs/runs/worker active/reserved/scheduled/broker unacked
đều0; FE5173 và ba dịch vụ healthy tại thời điểm đó. Build Compose thông thường
bị Docker Hub DNS chặn; bản thay thế build Vite cục bộ, đóng gói trên Nginx image
hiện có, kiểm config/hash và giữ rollback. Receipt
`server/evaluation/results/local-fe-package-20261113-v1.json` mô tả máy/phiên đó,
không chứng nhận trạng thái deploy hiện tại trên máy `thuyv`.

**Lịch sử E2E v3 từ THINKPAD:** `independent-agents-live-20261113-v1.json` giữ lỗi test
chờ nút disabled thay vì HTTP save, chưa gọi AI; session đã revoked. Test đã
sửa chờ HTTP200 rồi mới kiểm revision. Lượt nhãn `20261113-v2` đã được bàn giao
là khởi chạy với `--personal-memori`: hai Agent thật, file/history và Memori
synthetic có embedding thật ở workspace test. Checkout này chưa có receipt cuối
hoặc bằng chứng process đó còn chạy; không kết luận PASS và không coi đây là
process hiện hành trên máy `thuyv`. Không gán receipt v2 của runtime cũ cho v3.

## 6. Tiếp theo cần làm

**Ưu tiên hiện hành21/11:** đọc plan3.20/completion report. Không xây lại
memory restore/merge/index hoặc Notebook summary/Vision như chức năng còn
thiếu. Tiếp theo là paired model acceptance khi provider khả dụng, giữ rubric,
model và32.000; thêm live Study outputs/image trong giới hạn rõ ràng. Export
đa định dạng, full research, durable actor human wait/resume và control plane
đầy đủ vẫn thuộc backlog. Không đổi quota/key/grant hoặc xóa thêm room.

**Lịch sử ưu tiên20/11:** đọc plan3.16/report20/11.
Hồi quy và kiểm nguồn/context được ghi riêng; team v11 chưa đạt, v12/v13 bị
provider503/429, không chạy lặp để ép pass hoặc đổi model/key/grant. Khi provider
khả dụng lại, tiếp tục đúng phòng handoff/rubric và chấm phần việc còn lại.
Không tự xóa room hoặc resume run cũ. CAP26-03..08 vẫn còn policy đầy đủ,
page summary, memory lifecycle/index/graph, media/Study/file và Research adapters,
benchmark/human acceptance; user-turn handoff không đóng durable wait/resume.
Không nhận hoàn tất toàn plan từ các lát cắt đã có source hoặc test kỹ thuật.

**CV đã chốt15/11:** hai DOCX và hai PDF gốc đã được cập nhật và kiểm bố cục, không còn
việc sửa CV đang treo. Người tiếp tục kỹ thuật đọc các mục dưới đây; không
cần chạy lại FE/BE hoặc rollout vì thay đổi tài liệu CV.

**Mốc bàn giao14/11 (lịch sử):**

Trên THINKPAD14/11, pull review và race Stop đã sửa/triển khai, các gate trong
[review máy này](agent-build-2026-11-13/PULL_REVIEW_THINKPAD_2026_11_14.md) đã đạt.
E2E model thật nhãn `20261114-v1` đã chốt33/33 và cleanup; không còn phiên test
phải chờ. Tiếp theo là UAG-01 durable wait/reply/approval/resume/supersede bên
dưới. Không dùng trạng thái container/process máy `thuyv` trong báo cáo lịch sử
để suy trạng thái máy THINKPAD. Source sửa chưa commit/push.

Sau lát cắt Stop/reconnect, tiếp tục UAG-01 durable wait/reply/approval/resume
và supersede theo đúng canonical plan revision3.6. Cần serialized actor stack,
CAS/idempotency/expiry, cùng budget và đúng recipient; không replay root hoặc
child từ đầu như fixed DAG. Hoàn tất browser/provider v3 mới với receipt riêng;
không coi kiểm Stop bằng doubles là quality/continuation acceptance.
Trạng thái checks/container của lần tiếp nhận THINKPAD ở pull review tại mục5;
báo cáo `VERIFICATION_2026_11_14.md` vẫn ghi đúng lần làm trên máy `thuyv`.
Giữ cả receipt lỗi và phần chưa xong, không gộp tổng kiểm giữa hai máy.

Ưu tiên gần, sau tài liệu này:

1. Đọc diff Stop/reconnect và receipt14/11 rồi tiếp tục UAG-01 durable
   wait/reply/approval/resume, có serialized actor stack và resume CAS/idempotency;
   không replay actor từ đầu hoặc đổi label `wait` để giả continuation.
2. Giữ root cancellation fence và ACK semantics khi thêm lifecycle mới; xử lý
   rõ Stop trước admission, expiry/supersede, current branch/resource revocation
   và shared budget. Test PostgreSQL/race/restart trước live model acceptance.
3. Giữ docs audit đã cập nhật: review tích hợp, API/tool contract, ma trận Chat,
   manual tests, inventory và pull review THINKPAD. Source BE/FE mới đã phục vụ;
   không restart lại chỉ để làm mới status.
   Mọi restart API/worker tiếp theo cần jobs/runs, broker unacked và worker
   active/reserved/scheduled đều rỗng. Không cài pytest/dependency vào serving
   services; dùng helper test cách ly. Lát cắt này không thêm migration.
4. Script live yêu cầu approved workspace `huhuhu`: THINKPAD có scope này,
   khác máy `thuyv`. Chỉ chạy bounded fixture bằng scope đã duyệt; không dùng
   tài khoản/workspace thật khác để ép probe chạy. Receipt model mới không
   chứng minh Stop khi đang compute hoặc durable continuation nếu không thử.
5. Ghi receipt mới không ghi đè receipt cũ; cập nhật mục5–6 với kết quả và điểm
   dừng thật, gồm helper/browser/process còn chạy. Không tuyên bố hoàn tất100%
   hoặc gọi doubles là live model-quality/continuation acceptance.

Sau đó tiếp tục **theo UAG-00..08 trong plan chính**, không dựng plan rời:
durable approval/wait/reply/resume/reconnect/Stop; hợp nhất dần Chat và Dito;
group tasks/context/modes; memory consolidation/summary/profile/undo; hành trình
học cá nhân; Research nội bộ. Theo3.42, ZIP/HTTP/MCP/lịch chạy Agent/channels/
browser sync đã được user bỏ khỏi phạm vi, không là việc cần triển khai tiếp.
`wait` của actor hiện kết thúc lượt bằng câu hỏi, **chưa** là durable continuation.
Agent/group images, toàn bộ Study tools và file exports chưa đạt parity với Chat.

## 7. Memori cũ và memory Agent khác nhau thế nào

| Scope | Ai dùng | Cách truy cập hiện tại |
|---|---|---|
| Memori cá nhân | Đúng user trong workspace | Chat thường có recall; Agent direct chỉ khi cấp `personal_memori_search:v1` |
| Memory riêng Agent | Đúng owner/workspace/Agent | Config riêng và reviewed entries; read/search/propose có grant |
| Shared group memory | Đúng nhóm, phạm vi owner/workspace | Config/shared reviewed entries; không tự lấy Memori cá nhân hoặc memory private của peer |
| Run/history/summary | Đúng session, actor và nhánh hội thoại | Context có giới hạn; không phải kho facts đã duyệt |
| Learner observations | Hồ sơ học cá nhân và lần làm bài | Bằng chứng học tập; không suy mastery từ memory, chat hoặc chỉ mở bài |

Memori cũ đã có semantic search, decay/context ranking, pending review và graph.
Không xây lại các phần đó chỉ vì gọi chúng là “memory nâng cao”. Phần còn thiếu
là kết nối có quyền, phân phạm vi, lifecycle và consolidation có audit/undo cho
Agent/nhóm. Tool mới chỉ nối semantic facts; **chưa đưa toàn bộ graph recall của
Memori vào actor**. Không nhầm limitation này với việc cả project chưa có graph.

## 8. Source tham khảo và bảo toàn

- Phiên hiện hành ở THINKPAD: project và ba repo tham khảo dưới
  `C:/Users/THINKPAD/Documents/GitHub/`. Không fetch/pull/xóa repo tham khảo
  trong lần người dùng yêu cầu pull code dự án này.
- Repo trên máy `thuyv` nằm dưới `C:/Users/thuyv/OneDrive/Tài liệu/GitHub/`:
  giữ nguyên `DeepTutor`, `openagents` và `xiajiao`. Không dùng đường dẫn máy
  THINKPAD làm đường dẫn thao tác trên máy này.
- Người dùng cho phép xóa xiajiao/openagents **sau khi hoàn tất kế thừa và kiểm
  chứng**, không phải xóa ngay để coi là hoàn thành. Hiện chưa xóa hai repo.
- Lịch sử THINKPAD12/11 có archive và verified restore tại
  `C:/Users/THINKPAD/Documents/TheDocAI-reference-backups/20261112-v1`;
  giữ cả `.git`, local edits và ignored data/config cần thiết. Receipt đó không
  chứng minh đã có backup local trên máy `thuyv`.
- Tại lúc archive trên THINKPAD, Xiajiao có sửa local `community-topics.json`;
  OpenAgents có `workspace/frontend/next.config.mjs`. Bảo toàn bản archive đó;
  không suy ra working tree của các repo trên máy này có cùng dirty state.
- Provenance/license mapping và receipt archive ở
  `docs/research/reference-repo-reviews/evidence/2026-11-12/`. Hash manifest
  không thay backup; archive không thay nghiệm thu toàn bộ UAG.

## 9. Checklist mỗi lần bàn giao

Ghi ngắn gọn: yêu cầu mới nhất; source đã sửa; test mới và receipt; đã deploy
hay chỉ working tree; process/test/browser còn chạy; dữ liệu fixture cần cleanup;
phần chưa xong và bước đầu tiên người sau phải làm. Cập nhật lại mục 5–6 này
thay vì để người tiếp nhận đoán từ một loạt tin nhắn “tiếp tục”.

Git tại lúc bắt đầu tài liệu: HEAD `6c5003f`, trước đó `320f7bf` và `743fa46`.
Có nhiều thay đổi chưa commit thuộc các phiên trước; chưa commit không có
nghĩa là code bỏ được. Commit bàn giao không thay việc đọc diff/receipt hiện hành.
