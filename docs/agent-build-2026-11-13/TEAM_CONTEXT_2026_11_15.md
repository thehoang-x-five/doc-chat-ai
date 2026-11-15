# Nhóm Có Liên Kết Và Response Đồng Bộ

Snapshot response UI trong báo cáo này được cập nhật tiếp bởi
[Response Actions15/11](RESPONSE_ACTIONS_2026_11_15.md): bỏ khối phân công/hr,
mọi tác giả có thanh nút chung sau khi lưu và peer có feedback/pin target riêng.

Ngày15/11/2026, Asia/Bangkok. Tiếp nối shared-turn14/11 trên working tree
`bbd6809`; không commit/push, không thay Login/Auth/.env/cổng hoặc repo tham khảo.
Các thay đổi14/11 còn trong worktree được giữ nguyên, không gán tất cả diff
cho lượt này. Plan duy nhất: `docs/IMPLEMENTATION_PLAN.md`, revision3.8,
PARITY-01..06 bổ sung UAG hiện có. Đây không phải nghiệm thu toàn hệ Agent.

## Yêu Cầu Và Đã Làm

- Agent cùng nền năng lực với Chat là đích product, không chỉ chung provider.
  DeepTutor local `60fb3bd`: Partner chạy cùng TurnEngine/chat loop, context/tool
  composition và split memory. Không port global admin/forced grants/fail-open.
- Nhóm: mỗi người nhận task thật, public history trước current/Edit target và
  work ledger có author/recipient. Người nhận việc thấy kết quả công khai đã
  hoàn thành để nối tiếp hoặc sửa, không chỉ một task rời rạc. Không lấy tool
  trace/private session/private memory của trưởng nhóm sang cho thành viên.
- Vai trưởng nhóm lấy từ coordinator đã lưu, độc lập với Agent được @address.
  Prompt yêu cầu giao việc hữu ích, thành viên trả phần việc cụ thể; trưởng nhóm
  tổng hợp hành động/gap/disagreement. Không chào lại, giả lời đồng đội hoặc
  ép gọi mọi người. Đây là chính sách prompt, cần live evaluation văn phong riêng.
- History công khai có hard cap; rolling summary dùng cùng dịch vụ Chat nhưng
  chỉ nhận summary có hash nguồn khớp, không foreign/staged/deleted/future.
  Edit không replay summary. Summary legacy không có lineage bị bỏ qua cho
  actor; bản mới không được kế thừa summary cũ chưa xác minh. Không tạo thêm
  model call để dựng summary lúc gọi Agent. Summary vẫn là context, không evidence.
- Actor output honor `max_output_tokens` đã cấu hình và budget chung, bỏ trần
 2600 hardcoded; không đổi model/grant hoặc budget đã lưu.
- `agent_activity` là event additive trên root outbox cùng sequence: author,
  actor_run_id/session_id, coordinator_id, group và state. thinking/tool tính
  đang xử lý; waiting_peer/waiting_human/completed/failed không tính. Không phát
  prompt/private reasoning, không giả chạy song song. Stop/terminal vẫn là fence.
- FE lấy distinct active identities, xử lý duplicate/out-of-order/terminal;
  khi quay lại có thể đọc cursor từ API, không gửi lại lượt model. Chỉ poll
  khi visible; lỗi clear counter, definitive denial dừng poll; scope key reset.
- Chat thường, trưởng nhóm và thành viên cùng unframed response và ba thao tác
  cơ bản: copy, speech nếu browser hỗ trợ, explicit notebook insertion. Giữ
  feedback/citation/pin chỉ khi có persisted Message và endpoint phù hợp;
  không giả Message ID cho peer. Peer hiện người giao việc và nhiệm vụ công khai.
  Inline keywords không có border dày/backticks trang trí; code block thật giữ
  syntax highlight/scroll; heading nhỏ hơn. Không xóa Markdown semantics.
- Generic post-save hook không enqueue personal Memori extraction cho direct
  Agent hoặc nhóm. Chat thường vẫn đề xuất pending; explicit scoped Agent/group
  memory tools/review không bị tắt. Rolling summary và auto-title vẫn hoạt động.

## Source Chính

- BE: `agentic/actor_execution.py`, `chat_context.py`, `contracts.py`,
  `finalizer.py`; `conversation/chat_pipeline.py`, `rolling_summary_service.py`.
- FE: `AgentReplies.tsx`, `GroupThinking.tsx`, `AnswerActions.tsx`,
  `MessageContent.tsx`, `FeedbackButtons.tsx`, `routes/Chat.tsx`,
  `lib/agentActivity.ts`, `lib/api.ts`, inline-code CSS.
- Tests: `test_team_context_activity.py`, branch/privacy actor tests,
  `agentActivity.test.ts`, `scripts/team-chat-browser.mjs`.
- Canonical flow: `docs/uml/06_chat_full_flow.puml`, SVG/PNG cập nhật riêng;
  không sửa các sơ đồ upstream thành mô tả TheDocAI.

## Kiểm Chứng

Các receipt trong `server/evaluation/results` và `fe/test-results` là output
local; bản copy portable có SHA-256 nằm tại [evidence15/11](../research/reference-repo-reviews/evidence/2026-11-15/team-context/README.md).

- Backend v2:701/701 (PostgreSQL `agent_review_20261110_01`, provider doubles).
- Targeted v3:12/12, gồm lineage/legacy inheritance và personal-extraction hook.
- **Backend cuối v4:705/705**, không skip/error, cùng database cách ly và
  provider doubles. File `team-context-regression-20261115-v4.xml`.
- FE unit155/155; TypeScript app/node, lint, parity11 routes/16 Study và
  retirement31/31 đạt ở lượt kiểm đã chạy.
- Browser full Chat12, nhóm34, lifecycle23 đạt bằng API/SSE doubles; không gọi
  model, không dùng credential người thật. Shared component probe kiểm dark/light
  desktop1440/mobile390/320, Markdown, notebook insertion và activity/reconnect:
  **19/19**, thêm tên Agent liền100 ký tự; không có browser errors.
  Ảnh dark1440/320 đã mở xem, không trống/overlap/tràn ngang.
- Giữ receipt lỗi ban đầu: narrow42/43 vì assertion cũ cấm cả câu trả lời đã
  public; sửa để vẫn cấm private model history. Harness component lần đầu import
  AuthContext khác URL và lần replay thiếu CORS; chỉ sửa harness, không sửa Auth
  production để qua test. Những lượt đó không được tính là PASS.
- Serving HTTP activity/cursor/ACL/Stop **31/31**, synthetic outbox; lifecycle
  HTTP **25/25**, exact-ID cleanup thành công, không gọi model. Activity fixture
  là dữ liệu kiểm protocol, không giả làm model thực sự đã suy nghĩ.
- PUML checkonly và SVG/PNG render đạt. FE build chỉ có warning chunk lớn đã có;
  không đổi dependency. `git diff --check` đạt (có warning CRLF).

## Giới Hạn Và Tiếp Tục

PARITY-03 vẫn mở: chưa chuyển toàn bộ Chat RAG/research/image/Study/artifact vào
cùng capability loop; Agent registry/preset còn cần tách khỏi role ceiling.
PARITY-04 mới có summary lineage và extraction scope; Agent/group reviewed store
vẫn literal search, chưa semantic/graph/consolidation/profile/undo. Tóm tắt cũ
không tự được công nhận; chờ summary mới có nguồn hợp lệ. Các lớp source và
model/tool budget/quality/publication hiện có vẫn được giữ.

Tasks/explorer/file version sharing, full web Research consent và durable
ask/approval/reply/resume vẫn chưa hoàn tất. Runtime nhóm hiện nested/bounded,
không phải parallel worker; counter thường là1 và chỉ tăng khi có event thực.
Không gọi model mới trong các lượt doubles trên, nên chưa chứng minh chất lượng
hội thoại dài hạn hoặc mọi Agent thông minh ngang Chat. Không tích toàn UAG.

## Rollout

Chỉ reload API/worker liên quan sau khi xác nhận idle; FE đóng gói riêng giữ
rollback image và phục vụ lại5173. Không đổi migration (head vẫn
`notebook_assistant_v1`), không reset DB/volume. Receipt serving và trạng thái
rollout: đã xác nhận0 job/run/Chat stream, cả6 worker active/reserved/scheduled0.
Reload đúng API, Agentic và Memori; không restart worker khác hoặc DeepTutor.
FE đóng gói offline128 file, không đổi dependency. Bản cuối `20261115-team-v2`:

- Source fingerprint: `a2e26ed88f3246a0c54b0dd6a1db7e3ab640446cf9f9ef303fde58e0168bb037`.
- Image: `sha256:ac583835af3fd94bf19f98231041ab67d51e81ba2ffe613b0be1e0472794f468`.
- Rollback v2 giữ v1; bản `thedocai-fe-rollback:20261115-team-v1` giữ image trước
  phiên này `605d6815...`, không xóa ảnh/volume cũ.
- Giữ5173 và Vite5174; helper cách ly đã dừng, không còn test/model chạy nền.
  Deployment sau lần thay container cuối14/14, cả13 dịch vụ dự án healthy và
  DeepTutor healthy/không bị thay đổi; receipt được copy trong evidence.
