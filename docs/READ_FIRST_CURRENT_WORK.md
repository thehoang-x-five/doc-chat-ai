# Đọc trước khi tiếp nhận TheDocAI

**Cập nhật: 15/11/2026, Asia/Bangkok.** Đây là bản định hướng và bàn giao công
việc đang làm, không phải một plan thứ hai hoặc chứng nhận hoàn thành sản phẩm.
Người tiếp nhận, kể cả AI coding agent, đọc tài liệu này trước khi sửa source.
Nếu source/receipt mới hơn khác mô tả bên dưới, kiểm tra và cập nhật bàn giao;
không ghi đè công việc hiện có chỉ để khớp tài liệu.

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

**Phiên tài liệu CV15/11 trên máy thuyv:** đã cập nhật hai bản AI Engineer và
Software Engineer trong `docs/research/reference/`, mô tả Agent độc lập/nhóm
đúng implementation mới và đổi trạng thái TheDocAI thành `Completed` theo yêu
cầu chủ CV. Theo yêu cầu tiếp theo, cả hai PDF cùng tên cũng đã được thay bằng
bản xuất Word tương ứng. Đã kiểm2 trang mỗi bản; backup và receipt ở
[nhật ký CV](agent-build-2026-11-13/CV_AGENT_UPDATE_2026_11_15.md).
Phiên này không sửa source hoặc deployment; các mốc kỹ thuật bên dưới giữ
nguyên nguồn gốc. Không có Word/render/test của phiên CV đang chạy cần chờ.

**Tiếp nhận THINKPAD14/11 là trạng thái hiện hành:** người dùng báo bạn vừa push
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

**CV đã chốt15/11:** hai DOCX và hai PDF gốc đã được cập nhật và kiểm bố cục, không còn
việc sửa CV đang treo. Người tiếp tục kỹ thuật đọc các mục dưới đây; không
cần chạy lại FE/BE hoặc rollout vì thay đổi tài liệu CV.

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
học cá nhân; Research có approval/egress; ZIP/HTTP/MCP/schedules/channels.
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
