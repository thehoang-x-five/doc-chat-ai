# Đọc trước khi tiếp nhận TheDocAI

**Cập nhật: 13/11/2026, Asia/Bangkok.** Đây là bản định hướng và bàn giao công
việc đang làm, không phải một plan thứ hai hoặc chứng nhận hoàn thành sản phẩm.
Người tiếp nhận, kể cả AI coding agent, đọc tài liệu này trước khi sửa source.
Nếu source/receipt mới hơn khác mô tả bên dưới, kiểm tra và cập nhật bàn giao;
không ghi đè công việc hiện có chỉ để khớp tài liệu.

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

Yêu cầu hiện tại của chủ repo: đọc full flow Chat, nối hệ Agent mới đầy đủ vào
dự án và giải thích memory nâng cao có trùng Memori của Chat không. Sau đó
người dùng yêu cầu tạo chính tài liệu bàn giao này **trước khi tiếp tục**.

### Đã sửa trong working tree của phiên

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

### Kiểm chứng đã xong của phiên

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

**Triển khai13/11:** code ở working tree, chưa commit/push. Đã restart đúng API
và worker Agent sau gate jobs/runs/worker active/reserved/scheduled/broker
unacked đều0; FE mới đang phục vụ5173 và ba dịch vụ healthy. Build Compose
thông thường bị Docker Hub DNS chặn. Bản thay thế build Vite cục bộ, đóng gói
trên Nginx image hiện có, kiểm config/hash và giữ rollback, không sửa container
đang chạy. Receipt `server/evaluation/results/local-fe-package-20261113-v1.json`.

**E2E v3 đang kiểm:** `independent-agents-live-20261113-v1.json` giữ lỗi test
chờ nút disabled thay vì HTTP save, chưa gọi AI; session đã revoked. Test đã
sửa chờ HTTP200 rồi mới kiểm revision. Lượt mới nhãn `20261113-v2` đang chạy
với `--personal-memori`: hai Agent thật, file/history và Memori synthetic có
embedding thật ở workspace test. Chưa kết luận PASS khi chưa có receipt cuối;
không gán output/receipt v2 của runtime cũ thành bằng chứng v3.

## 6. Tiếp theo cần làm

Ưu tiên gần, sau tài liệu này:

1. Kiểm tra diff và ranh giới Send/Edit/publication; cập nhật test nếu phát hiện
   lỗi thực. Giữ nguyên thay đổi người dùng có trước, không reset working tree.
2. Hoàn tất docs audit của phiên: review tích hợp mới, API/tool contract, ma trận
   Chat, manual tests, inventory và ghi trạng thái triển khai thực tế.
3. Đã đưa bản này lên API/Agentic/FE. Các lần restart tiếp chỉ được làm khi
   jobs/runs, broker unacked và worker
   active/reserved/scheduled đều rỗng. Không cài pytest/dependency vào serving
   services; dùng helper test cách ly. Bản này không thêm migration mới.
4. Hoàn tất lượt browser/model đang chạy trên FE5173, kiểm desktop/mobile, quyền Memori
   mặc định tắt, nhóm/direct, F5 và các pane. Chạy bounded E2E mới với model
   thật và kiểm DB child runs, session, lưu/tải tệp; ghi rõ dữ liệu synthetic,
   cleanup, chi phí/giới hạn và phần chỉ dùng doubles.
5. Ghi receipt mới không ghi đè receipt cũ; cập nhật tài liệu này với kết quả
   và điểm dừng thật. Không tuyên bố hoàn tất 100% chỉ từ regression đạt.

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

- Giữ DeepTutor tại `C:/Users/THINKPAD/Documents/GitHub/DeepTutor`.
- Người dùng cho phép xóa xiajiao/openagents **sau khi hoàn tất kế thừa và kiểm
  chứng**, không phải xóa ngay để coi là hoàn thành. Hiện chưa xóa hai repo.
- Đã có archive và verified restore tại
  `C:/Users/THINKPAD/Documents/TheDocAI-reference-backups/20261112-v1`;
  giữ cả `.git`, local edits và ignored data/config cần thiết.
- Xiajiao có sửa local `community-topics.json`; OpenAgents có
  `workspace/frontend/next.config.mjs`. Không bỏ các thay đổi này.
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
