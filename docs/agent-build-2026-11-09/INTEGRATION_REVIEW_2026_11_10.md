# Sửa Hướng Tích Hợp Nhóm Agent — 10/11/2026

Điều hướng: [plan chính](../IMPLEMENTATION_PLAN.md) · [bàn giao gốc](README.md) ·
[source sau pull](../research/reference-repo-reviews/REFERENCE_REFRESH_2026_11_10.md).

## 1. Sửa Hiểu Sai

Mục tiêu là nhóm có nhiều Agent cùng tham gia, không phải chọn một persona rồi
ép sang Chỉ học liệu. Lát cắt direct Coordinator/source-only ban đầu đã lệch
phạm vi này. Bản mới bỏ ép constraint, bỏ checkbox/chip nguồn-only và nhãn
Hybrid/RAG trên câu trả lời; không phục hồi ba mode Chat. Opt-in source
constraint ở API vẫn giữ để tương thích và kiểm chứng chính sách nguồn.

## 2. Đối Chiếu Source

Đọc source local, không copy năm backend hoặc khẳng định đã audit mọi file.
Commit/license được chốt trong source refresh: DeepTutor 60fb3bdfd, OpenAgents
e1b90295a (Apache-2.0), xiajiao b0b391ddd (MIT).

| Nguồn đã đọc | Áp dụng vào TheDocAI | Không nhập nguyên |
|---|---|---|
| DeepTutor `services/partner_groups/{models,manager,memory}.py` | Nhóm/member snapshots, public work messages, shared memory tách private | File store và quyền host/CLI |
| OpenAgents `workspace/backend/app/services/completion_routing.py` | Handoff có địa chỉ, correlation và membership hiện tại, giới hạn vòng lặp | Public network và giữ DB lock trong lúc gọi provider |
| xiajiao `server/services/{tools/call-agent,collab-flow,chat}.js` | Agent hỏi/phản biện Agent, người gửi/người nhận rõ | RAM store làm chuẩn, gọi đệ quy không có ngân sách/ACL |

Đây là triển khai phù hợp PostgreSQL, provider manager và finalizer hiện có,
không phải port nguyên engine upstream. Không chép artwork/logo/license code
của các repo vào giao diện hoặc cho phép executable plugin tùy ý.

### Bộ ảnh người dùng đã gửi lúc lên plan

Đó là năm ảnh nhóm **Phòng Marketing** trong tin nhắn bắt đầu bằng
“hãy tham khảo, ê mà các file md bạn tạo và file md cũ 644…”. Các ảnh gốc
vẫn nằm trong lịch sử chat; không có bản bitmap cục bộ trong attachments/docs
để xuất lại nguyên ảnh. Không dùng screenshot UI mới hoặc ảnh dựng thay ảnh gốc.

| Ảnh tham khảo | Yêu cầu đúng cần giữ | Phạm vi đã nối ở bản này |
|---|---|---|
| Trò chuyện | Nhiều Agent có tác giả riêng, @mention, điều phối và cộng tác | Direct target, cấu hình nhóm, trao đổi công việc và final answer; chưa đầy đủ group shell như ảnh |
| Tệp tin | Tách tài liệu nhóm với tệp do Agent soạn | Gắn học liệu dùng chung; chưa danh mục artifact Agent soạn |
| Nhiệm vụ | Giao cho Agent cụ thể, theo dõi trạng thái và bàn giao | Request/reply có ID và durable run/step; chưa task board/group task CRUD |
| Dữ liệu | Việc cần xem, bảng trạng thái, kết quả theo Agent | Chưa group data dashboard |
| Thư mục nhóm | memory/docs/kb/files/tasks/handoffs/sessions/agents | Tách shared/private config và resources; chưa context explorer đầy đủ, không raw filesystem |

Không quy mô hình này thành một picker persona, một fixed DAG hoặc một tab
thống kê. Các phần còn trống tiếp tục ở plan chính, không được tính là đã làm.

## 3. Đã Nối

```text
Chat của chủ hội thoại
  -> snapshot nhóm + thành viên + revision + nguồn
  -> điều phối chọn task/peer theo UUID
  -> peer đọc tool được cấp, trả sản phẩm công việc
  -> peer có thể hỏi/phản biện peer khác (trong số vòng đã cấp)
  -> điều phối tổng hợp
  -> Critic kiểm claim có citation
  -> finalizer recheck quyền và lưu đúng một answer/citations/run/outbox
```

- `ConversationAgentGroup` + migration `conversation_agent_groups_v1` nối sau
  merge Agent/preferences, không sửa migration lịch sử. Cấu hình dùng CAS.
- `groups.py`: chỉ chủ conversation quản lý/chạy nhóm Agent riêng; nhóm bật
  có 2–8 thành viên, coordinator đúng role. Không nới workspace ACL.
- `GroupExecution`: model thật được gọi theo cấu hình từng Agent; output JSON
  typed, target được kiểm lại, task/request/reply có ID và thứ tự trong outbox.
- Hỏi/phản biện chạy trong cùng budget bước/tool/token/cost/deadline; malformed
  JSON, target lạ, vượt ngân sách hoặc đổi cấu hình giữa lượt là lỗi rõ ràng.
- Skills hiện là bốn bộ hướng dẫn có version. Tool là grant server-owned, không
  cấp shell/URL thực thi. Học liệu và memory Agent được cấu hình/lưu riêng;
  nhóm có shared skills/docs/memory riêng, không tự kéo private memory vào.
- Retrieval phải trong scope gắn/chọn. Không lấy memory/peer text làm tài liệu
  gốc. Không có tài liệu vẫn có thể trả lời/lập kế hoạch bình thường, không bịa
  citations. Citation không được dùng sẽ không xuất trong Message cuối.
- `agent-group:v2` thêm rà soát câu trả lời background/procedural trước xuất
  bản; đây không phải chứng minh kiến thức ngoài nguồn đúng tuyệt đối. Parser
  citation dùng CommonMark để giữ nguyên code, fenced blocks, link và escape;
  danh sách Python như `[2, 4, 6]` trong code không còn bị xem là nguồn giả.
- FE duy nhất `fe/`: Agent Manager có resources; header Chat mở khung nhóm
  không modal, đồng bộ 52px và các pane hiện có. Group model hiển thị Theo Agent.
  @ là địa chỉ cụ thể; metadata lưu tác giả/thread để reload còn đúng.
- Fixed research DAG vẫn riêng. Run động gián đoạn phải retry rõ ràng, không
  tự chạy như P3 cũ. Không có lỗi nhưng báo DONE để làm đẹp kết quả.

## 4. Kiểm Chứng

Không cộng các số sau vào ledger 644 hoặc coi đây là production acceptance.

| Kiểm thực chạy | Kết quả / bằng chứng |
|---|---|
| PostgreSQL/API/runtime/claim/publication + Markdown/Critic regression, provider doubles | 330 đạt, `server/evaluation/results/agent-groups-20261110-reviewed-final.xml` |
| Live HTTP 8000, login thật với tài khoản dùng một lần, group CRUD/CAS/foreign ACL | 33 đạt, `server/evaluation/results/agent-group-live-20261110.json`; cleanup đúng ID |
| Browser bản static 5173, group/member/resources/thread/reload/mobile | 17 đạt, `fe/test-results/workspace-2026-11-09T19-19-07.428Z/result.json` |
| Browser Chat hiện có: nguồn/edit lỗi/draft/navigation | 12 đạt, `fe/test-results/workspace-2026-11-09T19-19-17.763Z/result.json` |
| FE unit / typecheck / lint / build | 134 unit đạt; typecheck/lint/build đạt; còn cảnh báo vendor chunk >500 kB |
| Nginx/deployment/proxy/health/static asset | 14 đạt, `fe/test-results/deployment-2026-11-09T19-19-28.097Z.json` |
| Migration trên DB riêng | upgrade và Alembic check đạt, không drift; không downgrade DB phục vụ |

Các lỗi trước sửa được giữ trong receipt: import vòng, test còn giả định
capability cũ, fixture expired ORM ID, fixture xóa expected_revision, đo mobile
khi animation chưa ổn định, và verdict double chưa dùng canonical claim ID.
Không hạ gate source để biến citation không kiểm được thành đạt.

Model thật (không HTTP/browser double) dùng provider scope của chủ workspace
huhuhu, trong workspace thử riêng: `Agent collaboration verification 10-11`,
ID `8011f22b-18c9-41c8-a774-aa3f162a42c2`. Run
`9da9b942-b884-4567-8137-408eed6433e7` đạt protocol smoke: điều phối giao việc,
chuyên trách phản hồi, tổng hợp và rà soát, lưu đúng một final answer, không
citations bịa. Có 4 provider calls, 4.932 input / 2.023 output tokens; cost trong
receipt là ước tính theo cấu hình, không phải hóa đơn. Các Agent dùng cùng model
Auto được chọn `gemini-3.8-flash-high`; không gọi đây là đối sánh nhiều model.

Receipt: `server/evaluation/results/agent-group-provider-20261110-reviewed-v2.json`.
Ví dụ code đầu ra được đọc lại, gồm đếm từ và trung bình `[2, 4, 6] -> 4.0`.
Đây là một ca planning không nguồn, chưa kiểm chất lượng RAG hoặc đạt học tập.

Giữ nguyên hai lượt trước: lượt đầu chạy xong nhưng nội dung nhầm ValueError
với TypeError; lượt reviewed kế tiếp lỗi `GROUP_CITATION_INVALID` do parser
nhận nhầm numeric code. Không sửa trạng thái/lịch sử các lượt đó để làm đẹp
thống kê; receipt mới không ghi đè receipt cũ.

## 5. Vận Hành Và Phần Chưa Đóng

Trước migration/reload đã kiểm 0 job/run/request DB đang chạy, broker unacked=0
và backup DB riêng trong `server/storage/agent-review-20261110-pre-group.dump`.
Không đưa dump/credentials vào docs. DB phục vụ upgrade additive; chỉ restart
API/worker Agentic và rebuild FE 5173, không đổi port hoặc chạm dữ liệu huhuhu.
Workspace model thử là riêng, không đọc tài liệu/lịch sử huhuhu hoặc chép key.

Chưa gọi toàn bộ hệ Agent hoàn tất 100%:

- Memory hiện được cấu hình/lưu, chưa tự trích xuất và đề xuất nhớ có provenance.
- Chưa background continuation/recovery công việc nhóm hoặc Stop acknowledgement.
- Chưa quy trình Agent tạo/quản lý artifact, scheduler, giao việc chờ người dùng.
- Chưa chia sẻ Agent đa owner, avatar upload, plugin skills có schema thực thi.
- Chưa model-quality/source-grounding E2E rộng, load/soak hoặc benchmark nghiên cứu.

Các mục này vẫn nằm trong BUILD-20..45, BUILD-50.. và các gate chính, không
tạo checklist trôi riêng hay tích các ô tổng từ số test. Receipt nhóm và UI
hiện tại chứng minh phần đã nối, không chứng minh mọi thiết kế đích đã có.

## 6. Danh Bạ Cá Nhân/Nhóm Và SKILL.md

Đối chiếu cùng ba HEAD đã chốt ở mục 2: DeepTutor partners/groups/new,
CategoryNavigation, SkillsSection và skill service; xiajiao call-agent;
OpenAgents completion_routing. Dùng bố cục cá nhân/nhóm ngang hàng và kỹ năng
Markdown, giữ ACL/PostgreSQL/runtime TheDocAI, không ghép backend SQLite hoặc
chép cơ chế dispatch thiếu kiểm owner. UI hiện hành duy nhất trong `fe/`.

- `/agents`: Cá nhân/Nhóm/Skills; Bot nằm chỗ external Settings cũ trên sidebar.
  Settings còn trong workspace picker, URL Settings/agents cũ redirect.
- Agent cá nhân giữ CRUD/clone/history/model/tool grants; thẻ Trò chuyện tạo
  conversation và membership thật, rồi resolve đúng Agent UUID/revision.
- Tạo nhóm: name/description, 2–8 thành viên, điều phối đúng role, skills,
  học liệu, shared memory và round limit. Conversation/members/config được
  lưu cùng transaction, retry UUID không tạo trùng. Danh bạ tách owner/workspace.
- Nhóm cũ cấu hình từ Chat cũng có trong danh bạ. Đổi tên đồng bộ Chat title.
  Không có nút Nhóm giả/vô hiệu để hứa làm sau. Chưa có Tasks/Data/Context
  explorer đầy đủ theo bộ ảnh gốc; không suy danh bạ này là toàn bộ group OS.
- Bốn built-in chuyển thành file `server/app/services/agentic/skill_packages/*/SKILL.md`.
  Custom nhập/sửa/xuất Markdown qua API riêng và bảng `agent_skills`, revision
  CAS, 32 KiB UTF-8, YAML name/description/tags, không plugin execution grants.
  Snapshot nội dung/hash kiểm lại trước call/publication; private instructions
  không đưa vào SSE metadata. Binding hiện kích hoạt nội dung rõ ràng trong
  ngân sách run, **chưa** tương đương DeepTutor manifest + read_skill on-demand.

Kiểm thực chạy (không cộng vào ledger 644):

| Phép kiểm | Receipt / kết quả |
|---|---|
| Isolated PostgreSQL, Agentic/source policy/unified Chat regressions | 431 đạt, `server/evaluation/results/agent-directory-regressions-seeded-20261110.xml` |
| Chạy lại phần directory/skill/group/definition sau chỉnh cuối backend | 59 đạt, `agent-directory-final-20261110.xml` |
| HTTP login thật + directory/skills/group/CAS/privacy + cleanup | 54 đạt, `agent-directory-live-ready-20261110.json` |
| Browser static 5173, directory, create, direct target, Markdown, 390/320px | 18 đạt, `fe/test-results/workspace-2026-11-10T06-01-55.429Z/result.json` |
| Browser static nhóm Chat, resources, thread/reload, desktop/mobile | 17 đạt, `fe/test-results/workspace-2026-11-10T06-02-06.530Z/result.json` |
| Migration/check | `agent_markdown_skills_v1`; upgrade DB riêng/phục vụ đạt; Alembic check không drift |

Giữ receipt lỗi trước sửa: harness thiếu GET conversation mới, trả sai shape
workspace members, click khi route chưa mount, locator closure không được
serialize và fill textarea không phát đúng React change. Đã sửa harness và
chạy lại; không coi các lượt đó là lỗi model. Lượt hồi quy rộng đầu có 3 fail /
55 setup error vì fixtures lịch sử trả UUID nhưng DB riêng chưa có user/kho;
seed có guard chỉ cho `agent_review_*`, sau đó 431 đạt. Không sửa DB phục vụ
để tạo fixture đó. Không thay `.env`, ignore rules hoặc khôi phục frontend/.

Backup trước migration: `server/storage/agent-review-20261110-pre-markdown-skills.dump`
(đã kiểm archive); không đưa nội dung DB vào tài liệu. Docker Engine có một
lượt trả 500 rồi hoạt động lại; giữ bằng chứng lỗi, không gọi là sản phẩm đạt
soak test. Receipt HTTP khởi chạy khi API chưa ready được giữ riêng là
`agent-directory-live-20261110.json` (ConnectError); bản ready ở bảng trên.

## 7. Sửa Giữ Phiên Khi F5 (localhost:5173, Google)

Trong lượt này người dùng báo F5 bị yêu cầu Google login lại. Xác nhận lỗi
bootstrap xóa cả phiên khi access expiry trong local record đã cũ, dù có refresh
token; rotation chỉ ghi raw token keys nên record dùng khi reload bị lệch.
Thêm nữa, refresh outage từng bị coi là phiên không hợp lệ và xóa credentials.

Đã sửa `authSessionStorage`, `authStore`, API client, session boundary và
ProtectedRoute; không đổi thiết kế `Login.tsx` hoặc server auth/Google ACL.
Bootstrap kiểm `/auth/me` trước nội dung riêng; access hết hạn dùng refresh;
rotation đồng bộ mọi key, serialize giữa tab bằng navigator.locks. Network,
429/5xx giữ credentials và có retry; 401/403 xác nhận vẫn chặn/clear phiên.
Account khác trong storage vẫn tách tab/cancel private requests, không được
adopt danh tính chỉ từ localStorage. Logout xóa cả record và raw keys.

- Tái hiện bản static cũ: `fe/test-results/workspace-2026-11-10T06-16-52.986Z/result.json`,
  ca expired access bị chuyển Login, giữ nguyên receipt FAIL.
- Bản sửa static localhost:16 kiểm auth/reload/outage/two-tab/revocation đạt,
  `fe/test-results/workspace-2026-11-10T06-20-42.191Z/result.json`.
- Browser + JWT/refresh/revocation **thật**: 22 đạt trên localhost và 127.0.0.1,
  `server/evaluation/results/auth-reload-live-20261110-v1.json`. Mỗi origin
  F5 ba lần, stale expiry, đổi token single-use thật, reload sửa record lệch
  và phiên revoked không vào lại. Google exchange là **double**, chưa kiểm lại
  Google consent của tài khoản người dùng. Hai user dùng một lần đã cleanup
  theo đúng ID/email/name, không chạm tài khoản hoặc dữ liệu người dùng.
- FE 139 unit đạt (thêm 5 auth cases), lint/typecheck/build đạt. State/cache
  regression 21 đạt tại `workspace-2026-11-10T06-21-03.624Z/result.json`.
  Deployment static/proxy/health 14 đạt tại `deployment-2026-11-10T06-22-45.535Z.json`.

Bản sửa auth chỉ rebuild/reload frontend 5173, không restart backend lần nữa.
Không yêu cầu gửi token/mật khẩu hoặc xóa dữ liệu trình duyệt để né lỗi.

## 8. Hồ Sơ Nhóm Và Câu Hỏi Thiếu Bằng Chứng

Mục này ghi lát cắt **lịch sử trước sửa Agent độc lập** (`agent-group:v5`,
sau đó v6); không còn là đường chạy production cho Chat có Agent/nhóm.
Đã đối chiếu thêm DeepTutor
`agents/research/pipeline.py` và `request_config.py`: upstream có làm rõ yêu
cầu, preview outline, hàng đợi chủ đề động và báo cáo có citation. Không gọi
lát cắt tìm nội bộ bên dưới là đã port đủ Deep Research đó hoặc tìm web.

- Header Chat có **Hồ sơ nhóm** khi conversation đã lưu cấu hình nhóm,
  `revision > 0`; Chat thường và direct chat một Agent không có nút này.
  Nhóm tạm tắt cộng tác vẫn giữ hồ sơ để bật/sửa lại.
- Panel mặc định hiện tên/mục đích, trạng thái cộng tác, các thành viên thật
  và điều phối viên, shared skills/documents/memory. Icon cấu hình mở biểu
  mẫu hiện có; header 52px, dock đẩy Chat trên desktop và có bản mobile.
- Điều phối kết thúc sớm không được bỏ qua tìm nguồn có quyền. Query gốc và
  tối đa hai query bổ sung dùng cùng scope/grants/budget, khử query trùng.
  Phải chừa bước cho peer, tổng hợp, rà soát chất lượng và kiểm chứng; không
  tăng ngân sách hoặc mượn nguồn riêng để làm test qua.
- Mọi câu trả lời nhóm đều được rà soát chất lượng, kể cả bản nháp có citation.
  Các trích dẫn giữ lại còn qua Critic và atomic finalizer; nguồn tìm được
  nhưng không dùng không được đính kèm. Không thêm metadata khóa học lạc đề
  chỉ để gắn nguồn vào câu giải thích bằng kiến thức nền.
- Nếu hỏi dữ kiện trong tài liệu, trả phần có bằng chứng và chỉ rõ phần
  trích đoạn chưa xác định; không bịa ngày thi/kết quả hoặc kết luận tài liệu
  hoàn toàn không chứa một chủ đề từ việc retrieval thiếu hit. Giải thích
  chung có thể dùng kiến thức nền có nhãn rõ. Không có tool/grant Internet
  thì không nhận đã tìm web hoặc bịa URL. Lỗi retrieval vẫn là lỗi, không
  chuyển thành câu trả lời giả rằng không có tài liệu.

Phân biệt khả năng sau câu hỏi của người dùng:

- Có thể mở chat riêng với từng Agent, chọn model/instructions/skills và
  cấu hình memory riêng. Trong nhóm là public work products và ngữ cảnh
  được chia sẻ, chưa phải nhiều Chat nền tự chủ đầy đủ; private memory không
  tự được đưa vào nhóm và chưa có tự trích xuất memory sau mỗi lượt.
- `explain`, `research`, `plan`, `review` là bốn **SKILL.md hướng dẫn mặc định**,
  không phải bốn Agent, không giới hạn số skill và không cấp quyền tool.
  User có thể nhập/sửa skill Markdown riêng. Skill research không đồng nghĩa
  với quyền Internet hoặc pipeline Deep Research bốn pha của DeepTutor.
- **Chưa có tool tạo/lưu file tổng quát của Agent nhóm**. StudyArtifact/Quiz/
  Deck ở flow Study có thật nhưng không thay cho tool authoring trong flow
  nhóm. Generic file/binding/provenance/permission/download vẫn thuộc
  BUILD-42..45; không nhận viết Markdown trong tin nhắn là đã tạo file.

Receipt lịch sử `server/evaluation/results/group-research-live-20261110-v8.json`
giữ hai lượt source-gap/background đạt, lượt Internet-gap lỗi JSON ở điều phối.
Bản v6 đã thêm một lần repair JSON trong cùng budget, nhưng chưa chạy lại E2E
v6 trước khi chủ repo yêu cầu dừng hướng một vòng điều phối nhiều bước. Không
gọi các lượt dev, script DONE hoặc test double đó là chứng minh Agent độc lập.

## 9. Sửa Kiến Trúc Agent Độc Lập

Theo yêu cầu chủ repo, bỏ hướng một model điều phối đóng các vai trò theo bước.
Chat có `agent_snapshot` hoặc `group_snapshot` dùng `IndependentAgentExecution`
(`independent-agents:v2`), mỗi delivery chạy một `AgentActor` (`agent-actor:v1`).
`GroupExecution` chỉ còn để đối chiếu/hồi quy lịch sử, không phải đường Chat mới.

### Căn Cứ Source

- **DeepTutor** HEAD `60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db`:
  `deeptutor/services/partners/runtime.py`, `partner_groups/manager.py` gọi
  runtime Chat thực của Partner, có session key riêng theo nhóm; không có toy
  role engine riêng. Áp dụng cùng engine cho direct và group Agent delivery.
- **xiajiao** HEAD `b0b391ddda5e81d3229840cd0f122a7ac5ce159e`:
  `server/services/llm.js` dựng model/tools/memory/history theo Agent;
  `server/services/tools/call-agent.js` gọi `sendToLLM` của Agent đích, chặn
  tự gọi và giới hạn độ sâu. Áp dụng addressed call, không để A viết lời B.
- **OpenAgents** HEAD `e1b90295a2bb7ff00c6ccb07d3b620626a33cf47`:
  `workspace/backend/app/services/completion_routing.py` kiểm target/permission,
  correlated request/result và trạng thái chờ người dùng. Áp dụng UUID,
  reply-to/run ID, kiểm lại quyền và dừng ở wait; không fake peer hoàn thành.

Đây là áp dụng pattern vào ACL/DB/provider hiện hữu, không nhập nguyên backend
tham khảo hoặc dỡ workspace ownership. Không sửa env/ignore hoặc phục hồi frontend/.

### Đã Thay Đổi

- **Mỗi Agent thực chạy:** child run, inbox, session ID, model/instructions/skills,
  lịch sử làm việc và vòng chọn action/tool riêng. Phiên được khóa phạm vi bằng
  owner + workspace + conversation + Agent; không replay history của thành viên
  khác. Tối đa ba delivery gần đây, ngữ cảnh có giới hạn; không nhận là nhớ vô hạn.
- **Không cố định vai trò:** `tool`, `call_agent`, `finish`, `wait` là action typed.
  Điều phối là thành viên được chọn. `@`/picker trực tiếp khởi chạy Agent được
  chọn; Reader/Planner/Critic cũ là preset quyền, không phải thứ tự bắt buộc.
  Có thêm `AssistantAgent` dùng được cho cả cá nhân lẫn trưởng nhóm.
- **Cộng tác có thực thi:** gọi peer tạo run riêng và nhận output thực. Chặn
  UUID ngoài nhóm, tự gọi, vòng quay về ancestor, quá độ sâu hoặc hết ngân sách.
  Provider lỗi ở peer có thể trả lỗi cục bộ cho caller; thu hồi quyền/sai model/
  sai scope vẫn chặn publication. Không thay Agent khác để giả làm người nhận.
- **Bộ nhớ và quyền:** mỗi Agent chỉ thấy private memory của mình; group memory/
  skills dùng chung là binding rõ ràng. Tài liệu nhóm phải shared/selected rõ,
  không tự lấy kho riêng của thành viên. Peer assertion không thành citation.
- **Tệp thật:** `create_text_file:v1` cần grant riêng, chỉ nhận tên `.md` an toàn
  và nội dung có giới hạn UTF-8; không cấp shell/đường dẫn tùy ý. Lưu `agent_file`
  có creator, actor run, parent run, conversation; deterministic ID chống tạo
  trùng cùng nội dung trong delivery. File là **draft chưa kiểm chứng**, không
  tự chuyển thành học liệu hoặc bài luyện tập. Tải qua Study export/download
  có auth/ownership; hồ sơ nhóm có danh sách phân trang và nút tải file thật.
- **Publication:** child run không tự tạo Message trả lời người dùng. Root answer
  chỉ được finalizer ghi một lần; cited claims còn qua Critic/source policy.
  Đã sửa lỗi E2E phát hiện: direct Beta trong nhóm phải mang tên Beta, không bị
  gắn tên trưởng nhóm Alpha. Nội dung/error run cũ được giữ, không sửa để đẹp số.
- **Chọn người nhận:** FE khóa Send trong lúc xác nhận chọn/mời Agent, giữ draft
  và không gửi bằng target cũ; active member không bị POST mời lại. Có browser
  regression với membership API cố ý chậm, generation/scope fencing vẫn giữ.
- **UI mới:** chỉ `fe/`, không khôi phục ba mode. Public exchanges có author,
  actor run/session ID, request/result và file ref server xác nhận; không render
  private prompts hoặc file path do model đưa. Header/dock giữ 52px, không modal.

### Giới Hạn Còn Mở

Đây là **Agent sessions độc lập về runtime/ngữ cảnh/quyền, được gọi theo địa chỉ
trong một request hữu hạn**, không phải OS process riêng hoặc worker tự chạy
nền song song/phân tán. Chưa có durable background mailbox/resume, autonomous
memory extraction, đầy đủ group Tasks/Data/Context, toàn bộ Chat/Study/image/video
tools trong actor loop hoặc authoring ngoài Markdown. Normal Chat chưa gắn Agent
vẫn giữ đường workflow hiện hữu. Không đóng toàn bộ plan, 644 tiêu chí, Deep
Research web, benchmark nghiên cứu hay production SLO từ lát cắt này.

### Kết Quả Chốt 11/11

Tên receipt giữ campaign 10/11 (UTC); chốt sau nửa đêm múi giờ Asia/Bangkok.

| Kiểm tra | Kết quả / minh chứng |
|---|---|
| Backend hồi quy PostgreSQL riêng | **440/440**, gồm **23** ca actor mới; `server/evaluation/results/independent-actors-v2-regressions-20261110.xml` |
| FE unit / typecheck / lint / production image | **139/139**, tsc và lint đạt; build có cảnh báo chunk lớn, không coi là đạt SLO |
| Browser picker/mention/race | **23/23**, API/SSE doubles rõ ràng; `fe/test-results/workspace-2026-11-10T16-59-42.568Z/result.json` |
| Browser group/CAS/mobile | **18/18**, API/SSE doubles; `fe/test-results/workspace-2026-11-10T17-01-19.381Z/result.json` |
| Hai lượt AI thật | `independent-agents-live-20261110-v5.json`: Alpha giao Beta, Beta tự tạo/tải file; gọi trực tiếp Beta nhớ đúng mã/tên file, cùng session, không tạo thêm file. **14 bước đạt, một bước geometry kiểm quá sớm sau resize thất bại**, không đổi receipt thành PASS |
| Chốt read-only từ dữ liệu thật | **13/13**, `server/evaluation/results/independent-agents-live-20261110-v6.json`: kiểm lại đúng Message/run/file bytes, F5 và panel ổn định 1440/390/320; **không gọi thêm model**, không sửa trạng thái cũ |

Hai lượt thật có hai root run và ba child delivery: lượt đầu Alpha và Beta có
run/session riêng; lượt sau chỉ Beta chạy và dùng lại đúng session Beta. Cấu
hình model là Auto; provenance ghi model thực theo từng call (Gemini Flash Lite/
Flash High), **không phải đối sánh hai model cố định**. Unit test riêng chặn
provider trả model khác khi Agent đã chọn model cố định. Phiên bootstrap là
service-issued của chủ workspace thử đã được cho phép, không phải Google consent;
các phiên probe đều logout/revoke, không đổi key hoặc đọc tài liệu huhuhu.

Tệp thực `practice.md` **79 byte**, SHA-256
`3d3899ea3270f988a894d7eeda94fd19cc22e16b789593ccfa3cf901e87e7493`.
Đây là nội dung synthetic, không phải bài chấm học viên hay nguồn đã fact-check.
Các lỗi kiểm harness ban đầu, lỗi attribution v3 và lỗi chọn target trước khi
xác nhận ở v4 vẫn giữ trong receipt v1–v5. Gate citation không chứng minh mọi
kiến thức nền do model sinh đều đúng.

[Mở nhóm demo đã kiểm](http://localhost:5173/chat?workspace_id=af8af8c8-7819-40f7-bad0-9d580c6cf050&conversation_id=d99c2b08-1015-42a2-ace8-61c24e6ea211)
(cần đăng nhập đúng chủ workspace thử). Ảnh thật, không mock:
[desktop](../research/reference-repo-reviews/evidence/2026-11-10/independent-20261110-v6/04-profile-1440.png),
[mobile 390](../research/reference-repo-reviews/evidence/2026-11-10/independent-20261110-v6/04-profile-390.png),
[mobile 320](../research/reference-repo-reviews/evidence/2026-11-10/independent-20261110-v6/04-profile-320.png).

Kết thúc kiểm: **13 dịch vụ TheDocAI đang phục vụ đều healthy**, API health OK,
FE 5173 `/healthz` HTTP 200; **0 job và 0 Agent run đang chạy**. Container pytest
riêng đã dừng. Giữ toàn bộ receipt/error history; không xóa/sửa trạng thái để
đổi kết luận. Không sửa `.env`/ignore, không đổi port và không commit/push.

## 10. Danh Tính, Trả Lời Riêng Và Skills 11/11

### Đối Chiếu Source

| Repo và source đã đọc | Pattern dùng trong TheDocAI | Không nhận là đã chuyển |
|---|---|---|
| DeepTutor `web/components/partners/PartnerAvatar.tsx`, `FaceEditor.tsx`, `group/PartnerSeat.tsx`, `GroupRound.tsx` | Avatar ảnh hoặc chữ/màu riêng; đóng góp thực của mỗi delivery hiện riêng, có nút copy và file được server xác nhận; không trộn trace nội bộ vào câu trả lời | Không streaming text từng token của mọi peer song song hoặc công khai private reasoning |
| DeepTutor `web/app/(workspace)/partners/[partnerId]/page.tsx`, `PartnerConfigure.tsx`, `PartnerChannels.tsx`, Chat `ChatWorkspace.tsx` | Sidebar Agent/Nhóm/Hội thoại; lối vào Chat/Cấu hình/Lịch sử; chọn Agent/@ trong Chat dùng identity server | Chưa chuyển Channels, Sync browsers, sharing/link grant hoặc toàn bộ nút lifecycle của upstream |
| DeepTutor `services/skill/runtime.py` | Manifest mô tả trước; `read_skill` đọc đúng skill đã binding theo nhu cầu | Không nhập nguyên kho skill, credential resolver, MCP hoặc scripts thực thi |
| xiajiao `server/services/llm.js`, `tools/call-agent.js` | Actor đích tự dùng model/prompt/history/tool của mình; gọi thật, chặn tự gọi/vòng lặp, giới hạn giao việc | Không dùng file/RAM global làm quyền cho người dùng khác; chưa trích memory tự động như upstream |
| OpenAgents `workspace/backend/app/skill_catalog.py`, `skill_registry.py`, `custom_skills.py`, completion routing đã đọc ở mục 9 | Phân biệt gói hướng dẫn và tool grant, skill version/hash/binding; kiểm kết quả theo identity/run | Chưa có ZIP package installer, registry từ xa hoặc distributed launcher/mailbox |

Đánh giá: các repo tham khảo có phạm vi tool/lifecycle/channel rộng hơn, nên
không thể kết luận flow TheDocAI đã vượt hoặc bằng toàn bộ upstream. Điểm giữ
lại của TheDocAI là ACL workspace/owner, immutable revision, ngân sách chung,
gate nguồn/citation và publication nguyên tử. Không bỏ các kiểm tra này chỉ để
copy UI hoặc cho Agent có vẻ tự chủ hơn.

### Triển Khai

- `AgentAppearance` lưu ảnh/màu trong revision và DB; migration
  `agent_appearance_v1`. Ảnh tải lên được FE crop 128×128; server chỉ nhận raster
  PNG/JPEG/WebP nhỏ, decode/re-encode bỏ metadata, từ chối SVG/URL/ảnh giả.
  Base64 ảnh **không đưa vào prompt model**. Clone/snapshot và public identity
  mang đúng ảnh, định danh cũ vẫn có fallback ổn định.
- `AgentReplies` gom phản hồi/tệp theo **actor run**, không gom tất cả lượt của
  một Agent thành một. Không tự tạo phản hồi từ tên bước hoặc giả danh peer.
  Peer work product không được gắn citation của final answer; trace kỹ thuật
  cũ không còn dưới câu trả lời Agent, DB/receipt vẫn giữ để truy vết.
- `AgentSidebar`, `AgentDetail`, cấu hình và API GET
  `/agents/{id}/conversations`: pagination và kiểm owner/workspace hiện tại;
  lịch sử không được coi là quyền xem mọi room của editor khác.
- Bốn file built-in `skill_packages/*/SKILL.md` dùng tên slug khớp thư mục.
  Metadata mới theo [Agent Skills specification](https://agentskills.io/specification),
  có kiểm YAML duplicate keys và giới hạn kích thước. Đọc tương thích skill cũ;
  không rewrite DB hoặc cấp quyền từ `allowed-tools`. `read_skill` chỉ được đọc
  các snapshot đã gắn của Agent/nhóm; cùng ngân sách step và kiểm revision.
- Điều khiển số lần giao việc chuyển vào Nâng cao: `max_rounds` là tổng số peer
  call tối đa cho request, không buộc 2/4 Agent phải nói hoặc chạy đủ một DAG.
- Sửa false positive của guardrails: topic rail tìm `kill` theo chuỗi con nên
  chặn từ `skill`; output toxicity còn bắt nhầm `die` trong `gradient`/`studies`.
  Nay khớp Unicode word boundary, normalize NFC và giữ phát hiện từ/cụm hạn chế
  thực sự. Không tắt rail hoặc bỏ bước an toàn. Đây vẫn là heuristic, không
  tuyên bố bộ phân loại ngữ cảnh/an toàn ngữ nghĩa đã hoàn hảo.
- Cache chỉ giữ ID/revision của target theo principal/workspace/conversation;
  reload kiểm lại định nghĩa và membership, chặn Send trong lúc xác nhận hoặc
  bị lỗi, không fallback âm thầm. Bỏ chọn xóa cache. Sidebar refresh sau đổi
  route và mutation thành công. Bỏ trace vai trò cũ dưới **cả Chat thường**,
  không xóa history/audit server.

### Kiểm Tra Trong Lượt

- Backend PostgreSQL riêng: `agent-identity-skills-v3-full-v2-20261111.xml`
  **455/455**, gồm 15 ca mới. Lần đầu 454 PASS/1 lỗi fixture async ORM được giữ
  trong `agent-identity-skills-v3-20261111.xml`; focused rerun 15/15.
- FE unit **143/143**; typecheck và lint đạt. Production build có cảnh báo chunk
  lớn, không phải bằng chứng SLO hoặc đã tối ưu bundle toàn dự án.
- Live receipt `independent-agents-live-20261111-v7.json`: 13 bước đã đạt gồm
  upload/persist avatar, hai actor thật, tạo/tải tệp và F5; sau đó FE lỗi
  `Bot is not defined` khi chọn Agent trực tiếp, nên receipt **FAIL** được giữ.
  Đã thay icon còn sót bằng `AgentAvatar`; không sửa receipt cũ thành PASS.
  Cũng sửa CSS route chi tiết và header quản lý bị hiện dù có `hidden`.
- Backend cuối sau sửa guardrail: **489/489**, gồm 19 ca keyword boundary mới,
  guardrails/quality, toàn bộ agentic và source constraint trong scope suite;
  `server/evaluation/results/agent-final-regressions-20261111.xml`. Focused
  guardrails/quality/identity trước đó **49/49**, focused actor cuối **38/38**.
- Browser doubles cuối: picker/mention/race **23/23** tại
  `fe/test-results/workspace-2026-11-10T18-57-16.518Z/result.json`; group **19/19**
  tại `workspace-2026-11-10T18-58-18.159Z/result.json`; directory **18/18** tại
  `workspace-2026-11-10T19-00-04.807Z/result.json`. Tên thư mục giữ UTC, ngày chốt
  theo Asia/Bangkok là 11/11. Đây là API/SSE doubles, không phải proof model thật.
- Sau khi bỏ trace kỹ thuật dưới Chat thường: **12/12** Chat core browser đạt
  tại `fe/test-results/workspace-2026-11-11T02-56-00.195Z/result.json`, gồm SSE
  không trùng, citation/reader, edit lỗi không mất nhánh và draft qua navigation.
- `independent-agents-live-20261111-v8.json`: **23/23** trên hai lượt model thật;
  upload/avatar revision/F5, Alpha gọi Beta thực, tạo/tải Markdown, Beta dùng
  cùng session ở lượt sau, lịch sử và group panel 1440/390/320.
- `independent-agents-live-20261111-v9.json`: **19/19** kiểm read-only từ đúng
  dữ liệu v8, không gọi thêm model. Xác nhận target F5/clear, cấu hình header
  52px 1440/390/320 và sidebar cập nhật nhóm.
- `independent-agents-live-20261111-v13.json`: **22/22**, giữ hai kết quả v8 và
  thêm một lượt model thật đọc `review`. Đã kiểm `agent_run_id`, đúng tác giả,
  child run `0171c7ae-116b-4b30-9f94-47a03d565ef1` có action `read_skill`, không
  tạo thêm file. Không suy ra Agent sẽ luôn tự chọn đúng skill từ mọi câu hỏi.
- V10/V11 FAIL do harness bấm trước khi nút ready/trang Chat mount. V12 lưu
  được một refusal do guardrail chặn nhầm, **không có Agent run**; kiểm tiếp đã
  phát hiện, không tính `saved` là bằng chứng Agent chạy. Đã giữ các receipt
  này và sửa điều kiện chờ/kiểm admission; không sửa trạng thái tin cũ.

File v8/v9/v13 là `practice.md` **80 byte**, SHA-256
`6254ae79059cf9ba0e9ebd9fde22a06e0bcd784606af5114ee9e201f589f86bd`;
khác file 79 byte của campaign cũ ở mục 9, không gộp số liệu hai campaign.
[Mở nhóm demo mới](http://localhost:5173/chat?workspace_id=6ebbcece-1d81-4197-a0b9-4f00526234bf&conversation_id=cc3bfc09-5f9a-4dbc-b643-85c201b38d72&agent_group=1)
cần đúng chủ workspace thử. Các phiên browser bootstrap đều đã logout/revoke;
không dùng Google consent hoặc đọc tài liệu trong huhuhu.

Ảnh thật: [trả lời riêng](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v8/01-live-group-discussion-file.png),
[cấu hình mobile 320](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v9/05-configure-320.png),
[nhóm và sidebar cập nhật](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v9/04-profile-1440.png),
[model đọc skill](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v13/06-live-skill-read.png).

Không dùng các số trên để chứng nhận Channels, memory extraction, full
DeepTutor feature parity, benchmark, toàn bộ checklist 644 hoặc SLO production.
Scope còn mở đã liệt kê ở plan 3.1 và bảng source mapping đầu mục này.

Kết thúc lượt: không đổi port (FE 5173), không sửa `.env`/ignore, không phục hồi
`frontend/`, không commit/push. Trước nạp bản sửa đã kiểm job/run DB=0,
broker unacked=0 và cả sáu worker rảnh; container pytest dùng DB riêng đã dừng.
Giữ receipt lỗi, refusal cũ và workspace synthetic để truy vết. Bootstrap probe
còn cảnh báo tương thích passlib/bcrypt trên stderr; không thay thư viện auth
hoặc coi cảnh báo này là một phép kiểm Google login.
Sau nạp lại: backend, FE và sáu worker đều healthy; cùng các dịch vụ storage/
broker là 13 dịch vụ phục vụ healthy. Không còn job/run đang hoạt động,
không xóa hoặc sửa kết quả ERROR/refusal để thay đổi thống kê.

## 11. Wizard, Nhóm Và Thanh Công Cụ Chat 11/11

### Đối Chiếu Và Phạm Vi

DeepTutor tại commit `60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db`:

| Source đã đọc | Đã ứng dụng trong `fe/` và backend TheDocAI |
|---|---|
| `web/app/(workspace)/partners/new/page.tsx` | Wizard năm bước: danh tính, hướng dẫn, năng lực, tài nguyên, xác nhận. Mỗi bước giữ draft; chỉ bước cuối lưu. Model/tool/nguồn/memory/skill vẫn dùng API và ACL hiện có. |
| `web/app/(workspace)/partners/groups/new/page.tsx` | Ảnh/màu nhóm, tên/mô tả, chọn thành viên/điều phối và preview danh tính thật. Cùng validator raster của Agent, không nạp ảnh vào prompt. |
| `web/app/(workspace)/partners/[partnerId]/page.tsx` | Header 52px có Chat/Cấu hình/Lịch sử, hội thoại mới và menu lifecycle. Liên kết riêng không cấp quyền chia sẻ; xuất cấu hình phải xác nhận vì có private instructions/memory. Tạm dừng/bật lại dùng CAS; xóa có xác nhận; lưu trữ/khôi phục room bằng API hiện có. |
| `web/components/chat/home/ComposerTray.tsx`, `AnswerModeMenu.tsx` | Thanh dưới composer có Sources, kiểm tra skill/tool binding, chọn Agent/nhóm, lối tạo Agent/nhóm và model. Target bằng ID/revision, không lấy tên hiển thị làm authority. |

Không nhập nguyên Next.js, auth/file-store hoặc transport DeepTutor. Các pattern
được chuyển vào React/Vite, PostgreSQL, revision, publication/evidence gates
của dự án. xiajiao và OpenAgents vẫn là căn cứ actor/peer routing và skills ở
mục 9–10; lượt này không tuyên bố có thêm engine upstream được port.

### Hành Vi Và An Toàn

- `AgentConfig.reply_language` và `response_style` là enum có default tương
  thích config cũ; API/clone/snapshot giữ giá trị. Actor tạo prompt từ bảng
  allowlist, không nhận system fragment tùy ý; hướng dẫn giữ nguyên JSON action,
  tên tool/args/citation và ACL. Không cần migration vì config lưu JSON.
- `AgentGroupConfig.appearance` dùng `AgentAppearance`: chặn URL/SVG, normalize
  raster nhỏ, không thay shared memory hoặc quyền tài liệu. Sidebar/picker/profile
  dùng cùng ảnh đã lưu, không tự tạo ảnh từ prompt.
- Cấu hình giữ mounted khi đổi tab nội bộ, chặn lifecycle/hội thoại mới khi dirty,
  đồng bộ revision cho header sau lưu. Bỏ nút clone/delete lặp trong cấu hình
  chi tiết vì đã có trên header. Các tác vụ tải/xuất chặn response sau đổi session;
  Markdown dùng tác giả trong metadata, không gắn mọi câu trả lời cho Agent đang xem.
  Sau pause/enable, cấu hình sạch remount theo revision đã được server xác nhận;
  không dùng lại draft revision cũ gây CAS conflict khi lưu. Header không cho
  thao tác lifecycle khi có bản nháp chưa lưu.
- Skill/tool popover là read-only inspector của Agent đích/điều phối và shared
  skills, không ngầm cấp tool. Picker nhóm mở conversation nhóm đã lưu, không
  giả lập mời nhóm vào room hiện tại. Popover đóng khi rời Chat.
- Wizard được sửa lỗi React tái sử dụng nút Next thành submit trong cùng click:
  dùng key riêng và preventDefault. Browser có assertion chưa có API write khi
  đến màn Review. Các receipt lỗi trước sửa giữ nguyên.

### Kiểm Tra

- Focused PostgreSQL test **44/44**, gồm sáu ca enum/runtime/API/group appearance:
  `server/evaluation/results/agent-ui-preferences-focused-20261111.xml`.
- Regression **502/502**, toàn bộ agentic trong suite, unified/source constraint
  và keyword-boundary guardrail:
  `server/evaluation/results/agent-ui-preferences-regressions-20261111.xml`.
- HTTP API thật **65/65**, `server/evaluation/results/agent-ui-directory-live-20261111-v1.json`:
  grants không đổi khi sửa preferences, clone/snapshot/revision/CAS, pause/enable,
  group appearance và URL rejection; tài khoản/workspace synthetic được cleanup.
- FE unit **143/143**, typecheck/lint và production image build đạt. Build vẫn
  cảnh báo chunk lớn; không coi đây là proof performance/SLO.
- Browser wizard/directory mở rộng được chạy trên static FE cổng **5173**, API
  doubles tách rõ với HTTP/actor thật. Các receipt FAIL UTC `04-24-53.947Z`,
  `04-27-26.988Z` do selector, `04-30-56.191Z` phát hiện premature submit;
  `12-30-50.235Z`, `12-35-49.739Z` do harness chưa chờ đóng dialog animation.
  Receipt `12-36-54.861Z` giữ lỗi selector/timing; `12-39-17.140Z` phát hiện
  stale config sau pause/enable; `12-50-33.610Z` giữ Escape gửi trước focus-ready.
  Không đổi các receipt này thành PASS.
- Browser directory/wizard/composer/lifecycle **63/63**:
  `fe/test-results/workspace-2026-11-11T12-51-44.503Z/result.json`. Có chốt
  lifecycle revision, draft qua tab, group preview/color, conflict giữ skill
  draft, badge 0/2/12/120, route popover cleanup, header52 và 1440/390/320.
  API doubles, không phải proof worker/model thật. Đã xem trực tiếp ảnh wizard
  và composer mobile trong receipt này. Structural parity 11 routes/16 Study
  types và retirement **31/31** đạt; không khôi phục `frontend/`.
- Browser hồi quy cuối: Agent picker/mention/membership **23/23** tại
  `workspace-2026-11-11T12-54-59.312Z/result.json`; group **19/19** tại
  `workspace-2026-11-11T12-55-29.880Z/result.json`; Chat thường **12/12** tại
  `workspace-2026-11-11T12-56-06.185Z/result.json` (đều dưới `fe/test-results/`).
  Các receipt `12-52-22.820Z`, `12-52-58.680Z` giữ lỗi kiểm clear target khi
  menu chưa đóng animation; rerun chờ menu đóng, không sửa cache để ép PASS.
  Tsc/lint và 143 unit đã chạy lại trên bản source cuối.
- E2E read-only trên dữ liệu model thật v8 **19/19**:
  `server/evaluation/results/independent-agents-live-20261111-v15.json`.
  Đối chiếu đúng Message, child actor/session, mã `ORCHID-4826`, file 80 byte
  và SHA-256 cũ; F5/clear target, cấu hình và profile 1440/390/320. Không có
  lượt model mới; bootstrap session đã logout/revoke. Receipt v14 giữ 14 bước
  đạt rồi FAIL do harness kiểm nút nhóm trước Chat mount; v15 chờ đúng nút,
  không sửa dữ liệu hoặc kết quả cũ. Cảnh báo passlib/bcrypt từ bootstrap vẫn
  có, không đổi thư viện auth và không gọi đây là kiểm Google consent.

Ảnh browser doubles: [wizard Review](../../fe/test-results/workspace-2026-11-11T12-51-44.503Z/agent-wizard-review-1440.png),
[composer 320px](../../fe/test-results/workspace-2026-11-11T12-51-44.503Z/agent-composer-tray-320.png),
[header Agent 320px](../../fe/test-results/workspace-2026-11-11T12-51-44.503Z/agent-detail-actions-320.png).

Ảnh dữ liệu thật: [trả lời/file](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v15/01-live-group-discussion-file.png),
[cấu hình mobile](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v15/05-configure-320.png),
[hồ sơ nhóm](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v15/04-profile-1440.png).

Kết thúc: 13 dịch vụ phục vụ TheDocAI đều healthy; **0 job, 0 Agent run đang
hoạt động**, container pytest riêng đã dừng. FE vẫn cổng5173, dev5174; không
đổi Login/`.env`/ignore, không phục hồi `frontend/`, không commit/push. Các
gate PDF/hash lịch sử, benchmark và SLO không được đóng bởi lượt UI này.

### Chưa Chuyển

Channels/MCP/Sync browsers, persona tùy ý cho Chat mặc định, thu hẹp tool grant
theo từng request, autonomous memory extraction/background mailbox/resume,
group Tasks/Data/Context đầy đủ, generic authoring ngoài Markdown và mọi Chat/
Study/image/video tool trong actor loop vẫn chưa hoàn tất. Các nút không có
contract chưa được dựng làm chức năng giả. Ngôn ngữ/phong cách được kiểm ở
schema/context/API; các test này không chứng minh mọi model luôn tuân thủ ngôn
ngữ hoặc mọi câu trả lời đều đúng. Không đóng toàn bộ plan/checklist 644 hoặc
nhận 100% tương đương DeepTutor.

## 12. Hợp Nhất Ngữ Cảnh Nhóm Và Provenance 11/11

Plan duy nhất là `docs/IMPLEMENTATION_PLAN.md` **revision 3.3**, UAG-00..08.
Đây không phải tám gói đã hoàn tất. Lát cắt mới hoàn thành phân công theo
thành viên và curated whiteboard, không nhập nguyên runtime của ba repo.

### Source Và Quyết Định

| Source | Áp dụng / chưa chuyển |
|---|---|
| DeepTutor `services/partner_groups/memory.py` | Ghim public answer có nguồn/tác giả. TheDocAI dùng Message/PostgreSQL/CAS/hash, không copy file-store hoặc append-only tombstone log upstream. |
| OpenAgents `services/thread_collaboration.py` | Phân công theo recipient trong một conversation; không đổi cấu hình Agent dùng ở room khác. Chưa có review-after/task assignment lifecycle. |
| DeepTutor Partners runtime, xiajiao `llm.js`/`call-agent.js`, OpenAgents completion routing | Tiếp tục actual recipient actor, private session/model/grants và một publication gate; không đổi thành nhiều role của cùng model. |

Manifest [22 source/ba giấy phép gốc](../research/reference-repo-reviews/evidence/2026-11-11/agent-provenance-20261111-v1.json)
ghi SHA Git, hash byte nguồn, mapping target và trạng thái adapted/proposed.
Được tạo bởi `scripts/capture_agent_reference_provenance.mjs`, không sửa repo
tham khảo, không fetch/pull, không coi source hash là test acceptance.
DeepTutor `60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db`, OpenAgents
`e1b90295a2bb7ff00c6ccb07d3b620626a33cf47`, xiajiao
`b0b391ddda5e81d3229840cd0f122a7ac5ce159e`.

### Contract Đã Nối

- `AgentGroupConfig.member_instructions` theo UUID active, tối đa 3000 ký tự
  mỗi Agent. Chỉ actor đích nhận `group_assignment`, cùng config/model/tool
  riêng. Public event không xuất assignment hoặc private instructions/memory.
- `group_whiteboard.py` chỉ đọc assistant Message đã lưu trong đúng room.
  Server tạo tác giả/hash/thời điểm và ID idempotent; không tin provenance do
  client gửi. Quote phải khớp nguyên văn; không ghim user/private actor trace.
- POST/DELETE whiteboard có owner/workspace ACL và group CAS. Duplicate với
  revision hiện tại không tăng revision. PUT group phải giữ nguyên pins; config
  cũ mặc định hai field rỗng, không cần migration. Create retry normalize legacy
  JSON defaults trước so sánh. Max 16 pin, 4000 ký tự/pin, tổng 16000.
- Hash nguồn gồm toàn content và public author. Nguồn đổi/xóa chặn admission
  và trước tool/publication; UI vẫn đọc/bỏ ghim được để phục hồi. Đây là chặn
  source stale, không thay bằng một bản tóm tắt được coi như nguồn đúng.
- Actor bỏ citation markers cũ khỏi quote; nội dung là context chưa kiểm chứng,
  không factual evidence, không learner mastery hoặc memory tự trích xuất.
- `GroupAnswerPin` dưới final answer có popover xác nhận/chọn đoạn. Hồ sơ nhóm
  có phân công và danh sách pin, unpin ngay tại item; header52, item6px, chữ nhỏ
  regular. Save config giữ pin, stale assignment có thể xóa rõ ràng. Popover
  đóng khi rời Chat, response cũ có session/generation fence; query group được
  revalidate theo principal/workspace/conversation khi mutation hoặc quay lại.
  Lỗi 401/403/404/410 khi đọc nhóm hoặc Message ẩn private profile và pin actions,
  không tiếp tục hiển thị cache; panel cũng xóa state private nếu load/mutation
  bị từ chối. Outage503 giữ dữ liệu đang có, không tự đăng xuất hoặc xóa draft.

### Kiểm Chứng

- Focused đầu **20/20**: `server/evaluation/results/agent-group-context-20261111-v1.xml`.
- Regression cuối **527/527**, gồm 25 ca context mới, toàn bộ agentic,
  source constraint, unified Chat và keyword guardrails:
  `server/evaluation/results/agent-integrated-context-regressions-20261111-v2.xml`.
  Có một cảnh báo Starlette/httpx deprecation, không sửa dependency/auth.
- HTTP đang phục vụ **43/43**:
  `server/evaluation/results/agent-group-context-live-20261111-v1.json`.
  Login dịch vụ thật với hai tài khoản synthetic; pin author/hash/CAS/PUT
  forgery/editor ACL/reload/unpin. Stored assistant source là fixture công khai,
  không phải model mới; users/workspaces còn lại=0 sau cleanup.
- Browser doubles ban đầu **27/27**:
  `fe/test-results/workspace-2026-11-11T14-08-22.045Z/result.json`; có pin conflict,
  exact payload, reload, config preservation, assignment và 1440/390/320.
  Gate route-exit/late-response/cache/ACL cuối **34/34**:
  `fe/test-results/workspace-2026-11-11T14-29-52.811Z/result.json`; popover state
  lúc rời route là `closed`, chờ xong exit animation trước kiểm DOM removal.
  Receipt `14-21-57.674Z` giữ FAIL kiểm DOM quá sớm, không sửa thành PASS.
  Có 503 giữ profile, 403 ẩn cached private profile/pin actions, 200 revalidate
  rồi phục hồi. Bản trước `14-23-04.413Z` đạt31/31 trước mở rộng ACL.
  Chat thường **12/12** tại `workspace-2026-11-11T14-30-35.089Z/result.json`
  (cùng `fe/test-results/`): SSE/citation/edit-error/draft qua route không đổi.
- Browser/API thật **v17, v18 và bản cuối v19 đều 25/25**:
  `server/evaluation/results/independent-agents-live-20261111-v19.json`.
  Đối chiếu hai lượt model cũ v8, child actor/session/file bytes/hash, ghim
  nguyên văn câu trả lời đã lưu, F5, 1440/390/320 và UI unpin khôi phục config
  ban đầu (revision có tăng). Không gọi AI mới; session logout/revoked. V19
  chạy trên image FE cuối có group-query revalidation và bảo vệ cache ACL.
- V16 giữ FAIL sau 20 assertion do harness chưa chờ pin load khi đổi viewport;
  `whiteboard_cleanup_status=200`, `session_revoked=true`. V17 chỉ thêm wait
  đúng item, không sửa dữ liệu/model output/receipt cũ để ép PASS.
- FE unit143, typecheck/lint và production image build đạt; chunk >500KiB
  là cảnh báo còn lại, không chứng minh performance. Không đổi cổng/login/.env.
  Parity cấu trúc 11 routes/16 Study types, retirement **31/31**, `git diff --check`
  đạt. Container pytest riêng đã dừng; API/Agentic chỉ restart sau DB active=0,
  broker unacked=0 và sáu worker active/reserved/scheduled=0.

Ảnh dữ liệu model thật: [desktop](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v19/07-whiteboard-1440.png),
[320px](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261111-v19/07-whiteboard-320.png).

Kết thúc lượt: 13 dịch vụ TheDocAI phục vụ healthy, 0 job và 0 Agent run đang
hoạt động; container test riêng đã dừng. Không có exec/test session còn chạy.
Không đổi port5173/dev5174, Login/auth/.env/ignore, không commit/push hoặc xóa
repo tham khảo. Typecheck từng bắt biến Message error dùng trước khai báo trong
bản sửa cache; đã đưa hook đọc Message lên trước và chạy lại tsc/lint/unit/
browser đạt trước chốt. Image lỗi trung gian không được nạp vào Nginx phục vụ.

### Giới Hạn Và Retirement

Chưa hoàn tất durable approval/mailbox/resume, full shared engine cho Chat/Sổ
tay/Học tập, group Tasks/Data/Context/modes, scoped memory tools/consolidation,
block-level Dito, learning journey, external Research và HTTP/MCP/channels.
Không tự cấp web khi tài liệu thiếu, không gắn chức năng chưa có vào nút giả.
Whiteboard hiện ghim final assistant Message, chưa ghim riêng peer transcript
event hoặc có pin revision history/automatic summarization.

Không xóa `xiajiao`/`openagents`: còn phần kế thừa và thay đổi local cần bảo
toàn (`community-topics.json`, `workspace/frontend/next.config.mjs`). Manifest
chỉ lưu fingerprint và license, **không phải recoverable archive**. Xóa chỉ sau
các gate cuối trong plan; DeepTutor giữ nguyên theo yêu cầu chủ repo.

## 13. Bộ Nhớ Agent Và Nhóm Có Duyệt (12/11)

Phần mới nhất của [plan revision3.4](../IMPLEMENTATION_PLAN.md), tiếp nối mục12.
Đã nối FE/API/actor memory có duyệt; **không phải hoàn tất toàn UAG-03 hay cả plan**.
Các giới hạn chưa có memory tools/archive ở mục12 là snapshot lịch sử trước lát cắt này.

### Contract Và UI

- `AgentMemoryEntry` thuộc owner/workspace và đúng một target: Agent riêng hoặc
  conversation nhóm. Migration `reviewed_agent_memory_v1` thêm entries + audit,
  composite FK, status/revision/XOR constraints; audit append-only metadata.
- API `agents/memory/{agent|group}/{id}` có literal search, status, pagination,
  tạo thủ công, review/delete bằng CAS và lịch sử. Owner đọc; ghi cần OWNER/EDITOR.
  ID retry + exact NFC-content dedup, không ghi đè theo similarity; max500 entry
  chưa xóa mỗi scope. Client không được giả status/provenance.
- `memory_read:v1`/`memory_search:v1` chỉ đọc approved chưa hết hạn, scope lấy
  từ actor context, không nhận Agent ID tùy ý. `memory_propose:v1` chỉ nhận quote
  nguyên văn của root user request; private peer/config/recall không tự nâng
  thành shared memory. Proposal pending cần chủ sở hữu duyệt, không coi là đã nhớ.
- Ba tool mới là grant tường minh của AssistantAgent, không bật mặc định hoặc
  sửa config Agent đã có. Skill không cấp quyền. Group không tự chia memory riêng.
- Lưu read revision trong context và kiểm lại trước tool/model/publication.
  Xóa/expiry trong model call làm run fail, không phát stale response hay lưu
  answer. Raw recall có marker không replay vào history turn sau. Không hứa
  xóa public messages/private trace lịch sử, hoặc xóa mọi suy luận từng sinh từ nhớ.
- Delete xóa content/source quote của entry, giữ tombstone + hash/action/time.
  Reject giữ proposal để chủ sở hữu xem; expiry loại khỏi actor recall nhưng
  chủ sở hữu còn xem/xóa được. Chưa có sửa nội dung/undo/semantic recall/consolidation.
- Notification pending được tạo cùng transaction, nội dung không chứa quote;
  duyệt/bỏ qua/xóa resolve đúng notification. Link mở pending private hoặc pane
  nhóm; consume opener một lần, giữ room/workspace và lựa chọn sidebar Agent.
- `AgentMemoryPanel` dùng header52, icon nhỏ, search/status cùng hàng, expiry,
  nguồn, approve/reject/delete confirmation và audit. Giữ draft qua tab riêng;
  409 giữ draft, 503 giữ item, 401/403/404/410 xóa private UI cache.
- Đã sửa hai lỗi bắt qua browser thật: background list fetch vô hiệu hóa ô đang
  gõ làm mất ký tự; đổi desktop/mobile remount pane làm reset filter/draft.
  ChatSidePanel nay dùng một Radix nonmodal content tree inline cho cả hai layout,
  không overlay/dim, desktop đẩy Chat, mobile full width, vẫn Escape và menu focus.

### Kiểm Chứng

- Focused memory **11/11** tại
  `server/evaluation/results/reviewed-agent-memory-20261112-v6.xml`, có hai test
  xóa/expiry giữa model call. Model-boundary doubles, DB/HTTP thật trong test riêng.
  V1 giữ lỗi ORM `updated_at` expired sau commit; sửa bằng refresh rõ ràng.
  V5 giữ hai lỗi assertion nhầm public task request trước recall là stale response;
  v6 kiểm đúng response/content/Message/run, không xóa public request hợp lệ.
- Regression **557/557** v3 gồm agentic, source/unified/keyword/migration/notification:
  `server/evaluation/results/reviewed-agent-memory-regressions-20261112-v3.xml`.
  Regression cuối **559/559**, thêm hai ca in-flight:
  `server/evaluation/results/reviewed-agent-memory-regressions-20261112-v4.xml`.
  Một cảnh báo Starlette/httpx deprecation còn lại; không đổi dependency/auth.
- HTTP đang phục vụ **42/42**:
  `server/evaluation/results/reviewed-agent-memory-live-20261112-v1.json`.
  Tài khoản/workspace disposable, login dịch vụ thật, proposal fixture được ghi
  rõ không phải model inference; cleanup users/workspaces=0, không gọi provider.
- Browser memory **28/28**, gồm gõ trong background fetch và giữ state responsive:
  `fe/test-results/workspace-2026-11-11T19-02-55.318Z/result.json`.
  API/SSE doubles không phải provider acceptance. Group regression **34/34**
  `19-04-20.322Z`, Chat core **12/12** `19-04-30.423Z`, header panes **42/42**
  `19-05-21.917Z` cùng thư mục `fe/test-results/workspace-.../result.json`.
  Header harness cũ đòi Studio/group-info đã bị người dùng bỏ: giữ receipt FAIL
  `19-04-09.874Z`, cập nhật assertions đúng bốn nút và chuyển pane hiện hành,
  không phục hồi nút cũ chỉ để test qua.
- Browser với API thật **34/34**:
  `server/evaluation/results/independent-agents-live-20261112-v6.json`.
  Kiểm tạo memory private/shared từ UI, F5, target isolation, real delete/audit,
  1440/390/320 và deep-link; hai memory synthetic đã xóa, session revoked.
  Đối chiếu hai output model cũ v8/child sessions/file bytes, **không gọi model mới**;
  đây không chứng minh model tự đề xuất memory hay chất lượng ghi nhớ dài hạn.
  V1..v5 giữ nguyên lỗi sidebar/harness timing/input/remount; mọi session revoked,
  v5 đã cleanup đủ hai memory dù assertion UI cuối fail.
- FE unit **143/143**, typecheck/lint/production build đạt. Chunk >500KiB còn cảnh
  báo; không suy ra performance/SLO. Parity structural11 routes/16types và
  retirement31 đạt, không phải full-product/644 acceptance.
- ERD generator **18/18** sau bổ sung bảng Agent/planner/memory/preferences và
  sửa refs `frontend/` sang `fe/`. Không tái sinh/ghi đè ảnh/PDF/receipt lịch sử.
  Receipt riêng `server/evaluation/results/reviewed-memory-erd-generator-20261112-v1.xml`.
  Gate docs tổng vẫn **18 pass,16 setup errors** do OpenAPI snapshot cũ không
  khớp source routes; receipt
  `server/evaluation/results/reviewed-memory-doc-generators-20261112-v1.xml`.
  API_REFERENCE/ERD/manual test/inventory đã cập nhật; snapshot/Word/PDF toàn bộ
  cần một đợt tái xuất có receipt mới, không coi chúng đã đồng bộ chỉ vì Markdown sửa.

Ảnh API thật: [private desktop](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261112-v6/08-private-memory-real-api.png),
[shared320](../research/reference-repo-reviews/evidence/2026-11-11/independent-20261112-v6/09-shared-memory-320.png).

### Migration Và Bảo Toàn Source

Đã upgrade/downgrade/re-upgrade trên DB test riêng; phục vụ chỉ upgrade sau
active jobs/runs=0, broker unacked=0 và sáu workers active/reserved/scheduled=0.
Backup trước upgrade nằm ngoài Git:
`C:/Users/THINKPAD/Documents/TheDocAI-backups/2026-11-12/thedocai-pre-reviewed-memory-20261112-v1.dump`,
46,945,641 bytes, SHA256
`cf6cd531bd02c9b06d3f3b073533c00e7130a1fac84b1ec6fb1d2e25abe0ae91`.
`pg_restore -l` đọc được TOC; chưa diễn tập full restore trên DB phục vụ.
API/Agentic đã restart đúng dịch vụ, FE static vẫn **5173**, không sửa Login/auth/.env.

`archive_agent_reference_repos.mjs` đã tạo archive và giữ verified restore ở
`C:/Users/THINKPAD/Documents/TheDocAI-reference-backups/20261112-v1`.
So SHA256 từng file + HEAD/dirty Git, source trước/sau không đổi: xiajiao271
file, openagents4819. Giữ `.git`, local edits và ignored data/config, loại các
dependency/cache cài lại được sau khi kiểm không có tracked file thuộc exclusion.
Không đưa nội dung private configs vào Git; receipt công khai chỉ counts/hashes:
[archive](../research/reference-repo-reviews/evidence/2026-11-12/agent-reference-archives-20261112-v1.json).
Manifest mới [23 source/ba license](../research/reference-repo-reviews/evidence/2026-11-12/agent-provenance-20261112-v1.json)
ghi memory patterns đã adapted, không có fetch/pull hoặc ghép upstream filesystem.

**Chưa xóa hai repo.** Bảo toàn đã đạt nhưng kế thừa/acceptance tổng chưa xong:
durable approvals/mailbox/resume, shared ordinary-Chat/Dito engine, group task/
context explorer/modes, memory consolidation/undo, learning journey, external
Research, ZIP/HTTP/MCP/schedules/channels vẫn theo ô chưa tích của plan3.4.
DeepTutor giữ nguyên. Không tuyên bố100% từ kết quả của riêng lát cắt này.

Chốt lượt: 13 dịch vụ TheDocAI healthy, active jobs/runs=0, không còn nội dung
memory synthetic của lượt browser; test helper `thedocai-agent-review-20261110`
đã dừng. Không có browser/pytest/build cần thiết còn chạy; không commit/push
hoặc xóa repo/volume. FE vẫn tại `http://localhost:5173`.

<a id="agent-full-flow-2026-11-13"></a>

## 14. Full Flow Chat, Actor History Và Personal Memori (12–13/11)

Yêu cầu: đối chiếu `docs/uml/06_chat_full_flow.puml`, giữ backbone Chat khi
nối Agent độc lập và làm rõ quan hệ với Memori đã có. Điểm tiếp nhận cho
người/AI khác là [READ_FIRST_CURRENT_WORK.md](../READ_FIRST_CURRENT_WORK.md);
plan chính revision3.5 vẫn là nơi duy nhất quản lý UAG, không dựng plan thứ hai.

### Phát Hiện Và Sửa

- Branch Agent rẽ trước normal Memori recall. Actor trước đây bỏ qua
  `conversation_context` từ Chat và private session history có thể lấy child
  completed nhưng parent chưa công bố hoặc response thuộc nhánh đã bị Edit xóa.
  `chat_context.py` nay dùng cùng current/Edit boundary cho ordinary research
  DAG và actor; actor tự nạp public history đã scoped, chỉ đưa cho leader.
  Private history join parent completed + surviving public Message, trước anchor;
  loại blocked/staged, không replay memory-result thô hoặc citation số lượt cũ.
- `independent-agents:v3` giữ actor delivery riêng, model/grants/session độc lập,
  budget chung và atomic finalizer. Không thay bằng chuỗi cố định bốn vai.
  `_new_message` giữ authenticated request_user_id khi caller truyền rõ để
  author USER không phụ thuộc duy nhất vào HTTP contextvar.
- `personal_memori_search:v1` nối **MemoriManager hiện có**, không thêm kho
  personal mới, không thay pending review/graph của normal Chat. Tool opt-in
  AssistantAgent, template cũ/mới mặc định tắt, query/limit bounded, chỉ memory
  facts đúng authenticated user/workspace, không nhận arbitrary entity ID.
  Group không quảng bá tool và server vẫn từ chối nếu model cố gọi; Edit bỏ qua.
  Recheck content hash trước calls/publication, kể cả independent-session delete
  sau draft. Raw recall chỉ vào current actor context, không thành Evidence/mastery.
- Phát hiện public `agent_message` và file draft chưa qua sanitizer của Chat.
  Tách `quality/output_safety.py` dùng chung trước event/outbox/file persistence;
  final reply cũng sanitize trước công bố. Giữ số tiền có phân cách hàng nghìn;
  sửa secret-only `ghp_` trước đây không tạo warning nếu thiếu loại PII khác.
  Đây là deterministic redaction hiện có, không tuyên bố DLP toàn diện.
- UI quyền Memori có nhãn rõ Chat riêng; không tự bật grant. Hai UML qua
  `PlantUML -checkonly`, phân biệt custom actor và normal research DAG, đúng
  nonmodal pane, nơi duyệt memory và dynamic-run fail thay vì fixed-DAG resume.

### Kiểm Chứng Và Triển Khai

- Focused v2 **65/65** tại
  `server/evaluation/results/chat-actor-memori-20261112-v2.xml`; v1 hai lỗi còn
  lưu để đối chiếu. Bộ rộng sau thêm output-safety tests đạt **633/633**,
  no skipped/errors, tại `chat-agent-full-flow-regressions-20261112-v2.xml`.
  V1 rộng sai tên file test nên no tests ran, không lấy làm PASS.
- Có10 ca actor-context và9 ca personal Memori trong bộ633. DB thật cách ly;
  model boundary và embedding test là doubles. Không chứng minh model quality.
- FE143 unit, typecheck/lint/build đạt. Cảnh báo bundle500KiB còn, không thay
  model/auth/dependency để làm đẹp kết quả. Java checkonly hai UML đạt, chưa
  tái xuất/ghi đè Word/PDF/SVG lịch sử hoặc đóng docs gate tổng cũ.
- Build Compose thông thường bị Docker Hub DNS chặn ở node22/nginx1.28 metadata.
  Dùng `scripts/package_local_fe_bundle.mjs` rebuild Vite và đóng gói trên
  đúng image Nginx hiện phục vụ, không tải dependency/base mới. Bundle chuyển
  sang root content-addressed, giữ proxy/header/health, kiểm nginx config và
  SHA index từ candidate container không network; giữ image rollback.
  Receipt `server/evaluation/results/local-fe-package-20261113-v1.json` PASS,
  bundle128 files; không mutate file của container đang phục vụ.

Đã restart API/Agentic sau gate jobs/runs/worker active/reserved/scheduled/
broker unacked đều0. FE5173 chạy image candidate offline đã kiểm hash, cả ba
dịch vụ healthy. E2E mới nhãn20261113-v2 đang kiểm model thật; v1 giữ lỗi harness
chờ disabled sớm khi save đang xử lý, session revoked, chưa gọi AI. Đã đổi
sang chờ HTTP200 + kết thúc saving, không sửa UI để hợp test sai.

Trạng thái E2E cuối được cập nhật sau lượt kiểm mới, không thay receipt
model v2 thành v3. Runtime v3 chưa đồng nghĩa đã nối mọi Study/image tool,
durable waiting/resume, graph Memori adapter hoặc hoàn thành UAG-01/03/04.
Không thêm migration trong phần full-flow, không sửa Login/.env/cổng, không
xóa hai repo tham khảo. Quyền memory vẫn tách cá nhân/Agent/nhóm.

## 15. Tiếp Nhận Commit Và Stop/reconnect Trên Máy thuyv (13/11)

Đã fetch/pull ff-only; HEAD/origin `2cb4aad` sau `330ab63`. Đọc
[READ_FIRST_CURRENT_WORK](../READ_FIRST_CURRENT_WORK.md) rồi đối chiếu source.
Receipt E2E v3 `20261113-v2` nhắc ở mục14 chưa có tại checkout này; không gán
PASS hoặc suy ra process từ máy THINKPAD đang chạy trên máy khác.

Đã nối public lifecycle list và atomic root/child Stop API; actor parent pointer
và root lock bảo vệ admission, provider/tool, file và publication. Refresh ORM
rows tránh cached running state; fail/cancel terminal đơn điệu. Dynamic stale
runs không queue fixed-DAG recovery. FE chờ server ack, F5 đọc trạng thái và
drain trace cursor nhiều trang, có outage retry/ACL/mobile320.

Plan duy nhất đã lên3.6. Source, receipt lỗi/đạt, backup và deployment thực tế
tại [báo cáo13/11](../agent-build-2026-11-13/README.md). Lát cắt này không đóng
durable wait/reply/approval/resume/supersede, Dito, consolidation hoặc toàn UAG.

**Chốt14/11:** sửa thêm terminal checkpoint freeze/public peer scope, run erasure,
early Stop và fixed-P3 routing, terminal trace1.206 events. Source cuối đạt625/625
BE,143/143 FE unit,23/23 lifecycle +12/12 Chat +34/34 group browser doubles,
25/25 serving HTTP không gọi AI,14/14 deployment. FE đã phục vụ5173 với image
`64b9169e...`;13 dịch vụ healthy, fixture đã cleanup, helper/Vite/browser dừng.
Đọc [receipt14/11](../agent-build-2026-11-13/VERIFICATION_2026_11_14.md) để phân
biệt test doubles/HTTP/model gate và xem các phần còn mở. Chưa commit/push.

## 16. Pull Review Và Stop Authorization Trên THINKPAD (14/11)

Người dùng yêu cầu pull bản push mới rồi tiếp tục. `git pull --ff-only` xác
nhận HEAD/origin `bbd6809`, tree ban đầu sạch. Đã tái hiện Stop trả200 sau
membership revoke/room deletion/room ownership change xảy ra sau initial auth.
Sửa kiểm lại authenticated run owner, membership và owned non-deleted room
sau refreshed root lock; giữ authorization locks tới ACK commit, kể cả retry.

Stop14/14 và backend651/651 trên DB cách ly đạt; FE143 unit, typecheck, lint,
parity, retirement31/31, production package đạt. Browser lifecycle23/23 dùng
API/SSE doubles; serving HTTP25/25 không gọi model; deployment14/14. API/worker
Agentic reload sau idle gate; FE mới5173, giữ rollback. Hai lượt harness sai
origin/HTTP trước readiness giữ nguyên, không tính PASS.

[Review THINKPAD](../agent-build-2026-11-13/PULL_REVIEW_THINKPAD_2026_11_14.md)
ghi đường dẫn receipt, image, trạng thái E2E model mới và giới hạn. Receipt
THINKPAD13/11 v3 tìm thấy33/33, session revoked/fact removed; đó là baseline
trước Stop, không gán nó cho `bbd6809`. Durable wait/reply/resume vẫn mở.
