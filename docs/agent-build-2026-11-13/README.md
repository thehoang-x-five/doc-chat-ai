# Tiếp nhận commit và tiếp tục vòng đời Agent — 13/11/2026

**Tài liệu CV15/11:** [Cập nhật Agent/nhóm trong hai CV](CV_AGENT_UPDATE_2026_11_15.md),
trạng thái `Completed` theo yêu cầu chủ CV; đã thay cả DOCX/PDF gốc,
Word/PDF2 trang mỗi bản đã kiểm.

**Tiếp nối mới15/11:** [Hoàn tất riêng từng Agent](PER_AGENT_COMPLETION_2026_11_15.md)
thay parent-save gate: toolbar/footer riêng ngay khi peer xong, bằng public outbox.
Nguồn yếu/web đã được duyệt triển khai:
[báo cáo source policy](SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md), plan chính3.10.
[Bản đề xuất](SOURCE_POLICY_RESEARCH_PLAN_2026_11_15.md) giữ bối cảnh lịch sử.

**Sửa UI response15/11:** [Thanh nút đồng nhất cho mọi Agent](RESPONSE_ACTIONS_2026_11_15.md)
bỏ hr/khối phân công, chỉ hiện nút sau khi lưu; peer có đúng feedback/pin target.

**Tiếp nối15/11:** [Nhóm có liên kết và response đồng bộ](TEAM_CONTEXT_2026_11_15.md)
có public team context, verified summary, activity thật và response/actions dùng
chung. PARITY-01/02 đã kiểm; tool parity và durable wait vẫn mở trong plan3.8.

**Hợp nhất lõi14/11 mới nhất:** [Shared Turn Runtime](SHARED_TURN_RUNTIME_2026_11_14.md)
là bản tổng hợp cho Chat thường, Agent riêng, nhóm và Sổ tay;
[PUML06 chung](../uml/06_chat_full_flow.puml) là bản đồ source hiện hành.
Receipt Stop/pull cũ bên dưới không tự chứng nhận migration, deployment hoặc
mọi năng lực của đợt hợp nhất.

**Tiếp nhận THINKPAD14/11 sau push `bbd6809`:** đọc
[pull review trên THINKPAD](PULL_REVIEW_THINKPAD_2026_11_14.md) cho race kiểm
quyền Stop đã sửa, test và deployment máy này. Nội dung bên dưới giữ bối cảnh
lịch sử của máy `thuyv`, không phải trạng thái container hiện tại trên THINKPAD.

**Tiếp tục14/11:** đọc [kiểm chứng và sửa sau audit](VERIFICATION_2026_11_14.md)
để xem kết quả cuối, các lỗi đã sửa và giới hạn còn mở. Folder giữ ngày
khởi đầu13/11; không suy trạng thái mới từ receipt cũ.

Điểm bắt đầu: `D:/DUANCNTT/doc-chat-ai`, HEAD/origin main `2cb4aad` (`77709`),
trước đó `330ab63` (`67885\`) và `6c5003f` (`78uy\`). Đã `fetch` và
`pull --ff-only origin main`: Already up to date. Không commit/push.

Đọc [bàn giao hiện hành](../READ_FIRST_CURRENT_WORK.md) trước. Plan chính vẫn
là [IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md); báo cáo này ghi phần
đã thực hiện, không tạo lộ trình khác hoặc đóng toàn bộ UAG.

## Đối chiếu commit

- `330ab63`: reviewed memory Agent/nhóm, CAS/retention/delete/audit, FE Brain,
  preservation/provenance và cập nhật tài liệu.
- `2cb4aad`: full-flow actor v3, public history với ranh giới Send/Edit,
  published-parent private history, opt-in personal Memori dùng kho hiện có,
  output sanitizer chung và `READ_FIRST_CURRENT_WORK.md`.
- Receipt `independent-agents-live-20261113-v2.json` được bàn giao là đang chạy,
  nhưng không có trong checkout này. Không suy ra lượt đó PASS hoặc đang chạy
  trên máy `thuyv`. Các kết quả cũ trên THINKPAD giữ nguyên nguồn gốc của chúng.

## Phần đã xây tiếp

- `lifecycle.py` kiểm tra root run tại ranh giới actor/model/tool/publication.
  Child context có `parent_run_id` để cùng tuân theo root Stop.
- `POST /agent-runs/{run_id}/stop`: chỉ owner còn quyền workspace/room, chỉ
  independent root; khóa root rồi các child, cancel và outbox cùng transaction.
  Retry trả cùng event; completed/refused/failed trả409. Child đã hoàn tất
  giữ nguyên provenance. Không phát claim hủy compute từ provider từ xa.
- Root lock được refresh `populate_existing`, ngăn ORM cache cũ công bố sau
  Stop. File Markdown giữ lock tới commit; peer events và finalizer cùng fence.
  Late fail/cancel không đổi lại terminal run; late step completion không đổi
  cancelled step. Dynamic runs bị ngắt không được queue để replay fixed DAG.
- `GET /agent-runs?conversation_id=...&limit=...`: metadata lifecycle public,
  không snapshot/private history. FE tìm lại root mới nhất sau F5, cho Stop,
  hiển thị lỗi/retry, chờ server ack trước khi abort stream.
- Trace đọc hết các trang theo `after_sequence`, giữ cursor/khử trùng, poll khi
  mở/visible; terminal còn backlog vẫn drain bounded passes rồi dừng tail poll,
  giữ retry lúc outage.
  Card sau F5 có vùng trace cuộn, vừa mobile320.
- Bảy bản nháp local cũ được giữ nguyên tại
  [server/drafts](../../server/drafts/agent-build-2026-11-13/README.md).
  Đưa migration nháp ra khỏi Alembic đã khôi phục single head
  `reviewed_agent_memory_v1`; không thêm migration mới cho lát cắt Stop.

## Kiểm chứng và triển khai

Source cuối14/11 đạt **625/625 backend, 143/143 FE unit, 23/23 browser lifecycle,
12/12 Chat core, 34/34 nhóm, 25/25 serving HTTP và14/14 deployment**. Lint,
TypeScript app/Node, parity và retirement31/31 đạt. Browser dùng doubles;
HTTP dùng tài khoản/root/child synthetic trên API/PostgreSQL thật, không gọi AI.

FE mới đã phục vụ `http://localhost:5173`, API8000 và13/13 dịch vụ healthy.
Image FE `64b9169e...`; API/Agentic đã reload lúc idle, không restart API/workers
cho FE build. Helper test/Vite/browser đã dừng, fixture HTTP đã cleanup. DB ở
`reviewed_agent_memory_v1`; Stop không thêm migration. Backup DB và legacy local
ngoài Git, receipt lỗi/đạt, lệnh chạy và giới hạn tại
[kiểm chứng14/11](VERIFICATION_2026_11_14.md). Chưa commit/push.

## Còn mở

`wait` vẫn kết thúc lượt bằng câu hỏi. Durable wait/reply/approval/resume,
supersede, parity Chat/Sổ tay/Học tập, group tasks/context/modes, consolidation/
undo, learner journey, full Research và các extension/channel vẫn theo ô chưa
tích trong plan chính. Stop/reconnect ở đây không chứng minh các phần đó.
Không xóa DeepTutor/openagents/xiajiao hoặc sửa `.env`, login hay port.
