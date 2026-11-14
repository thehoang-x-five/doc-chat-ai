# Tiếp tục và kiểm chứng — 14/11/2026, Asia/Saigon

Yêu cầu mới nhất: tiếp tục triển khai và ghi Markdown đầy đủ để người khác nắm
được. Folder13/11 được giữ để nối lịch sử, không tạo plan thứ hai. Canonical
plan vẫn [revision3.6](../IMPLEMENTATION_PLAN.md).

## Trạng thái tiếp nhận

- HEAD/origin vẫn `2cb4aad` sau fetch lại14/11; không có commit mới hơn để pull.
- 13 dịch vụ phục vụ healthy lúc tiếp nhận, FE5173/API8000. Helper test đã dừng;
  không có Node/Vite/test cũ cần được coi là đang chạy.
- DB phục vụ không còn user/workspace `Synthetic Agent smoke`, không có Agent
  run running/resume_queued. Không có fixture từ probe HTTP bị ngắt cần xóa.
- DB test `agent_review_20261113` có đúng seed user/workspace synthetic; helper
  được giới hạn2GiB RAM/3GiB memory+swap. Chạy các gate nặng tuần tự.

## Các lỗi được rà soát tiếp

1. Trace terminal lớn hơn1.000 events bị ngắt sau10 trang vì scheduler chỉ
   tiếp tục khi prop còn running. Sửa bounded pass để tiếp tục drain page còn
   đầy ngay cả khi terminal; browser có trace1.206 events để kiểm.
2. FE từng giữ mọi `run_started`, gồm research DAG của Chat thường, trong map
   Stop independent. Phải phân biệt workflow version; Stop Chat thường không
   gọi endpoint chỉ dành cho independent actors.
3. Trước khi independent root tồn tại, không được bỏ qua server ack rồi tự báo
   đã dừng. UI phải báo chưa xác nhận/cho thử lại; chưa tuyên bố durable Stop
   ở giai đoạn trước admission hoặc thêm wait/resume không có record.
4. `merge_checkpoint` và CAS checkpoint cần giữ terminal state bất biến, không
   đổi cancelled thành phase ready_to_publish/history mới dù finalizer đã chặn.
5. Public peer reply cần kiểm lại **actor/group/resource/memory scope** trong
   transaction công bố; chỉ kiểm root running chưa đủ khi member bị gỡ giữa
   provider post-check và outbox commit.
6. Run bị xóa giữa authorization và row lock của Stop trả404, tránh500.

Các sửa này đã được kiểm trên source cuối theo bảng bên dưới. Không dùng số
regression/doubles để chứng nhận các phần sản phẩm còn mở.

Đã sửa cả sáu mục trong source. Bổ sung guard với cached running root cũ:
khi đang stream Chat thường, không lấy root independent cũ từ metadata để
gửi Stop nhầm. Browser dùng ReadableStream double giữ fixed-P3 stream mở và
metadata running cũ để kiểm bằng nút Stop thật. Independent trước admission
hiện **báo chưa xác nhận, không abort/không tự nhận đã dừng**; user có thể thử
lại khi root xuất hiện. Đây vẫn là giới hạn phải giải quyết trong UAG-01.

V5 đạt **622/622** backend tại
`server/evaluation/results/agent-lifecycle-regression-20261114-v5.xml`, trước
ba ca audit mới. **V6 source BE cuối đạt625/625**, không fail/error/skip;
thời gian276,53 giây. Chín ca lifecycle dùng PostgreSQL thật và model doubles,
kiểm Stop/publication/file/child admission, stale ORM, peer revocation,
checkpoint freeze, recovery, idempotency, owner/revocation và run erasure.

## Kết quả cuối14/11

| Gate | Kết quả và receipt/phạm vi |
|---|---|
| Backend hồi quy | **625/625**; `server/evaluation/results/agent-lifecycle-regression-20261114-v6.xml`. PostgreSQL `agent_review_20261113`, không gọi model thật |
| Serving HTTP | **25/25**; `server/evaluation/results/agent-lifecycle-live-20261114-v2.json`. API Docker/PostgreSQL thật, hai tài khoản/workspace synthetic, root/child là fixture, không gọi AI |
| FE unit | **143/143**, `npm test`, không skip/cancel |
| TypeScript | App và Node config đều exit0; `tsc --noEmit -p tsconfig.app.json` và `tsconfig.node.json` |
| Lint | `eslint .` exit0 |
| Parity |11 route/16 Study types; structural source parity, không phải live generation |
| Retirement | **31/31**; `fe/test-results/retirement-2026-11-14T08-05-51.936Z.json` |
| Browser lifecycle | **23/23**; `fe/test-results/workspace-2026-11-14T08-06-03.844Z/result.json` |
| Browser Chat core | **12/12**; `fe/test-results/workspace-2026-11-14T08-06-43.073Z/result.json` |
| Browser nhóm | **34/34**; `fe/test-results/workspace-2026-11-14T08-07-26.694Z/result.json` |
| Production build | `docker compose build frontend` exit0, chạy Vite build bằng lockfile trong `fe/Dockerfile.production` |
| Serving FE deployment | **14/14**; `fe/test-results/deployment-2026-11-14T08-09-01.607Z.json` |

Ba browser probe đều dùng API/SSE/ReadableStream doubles có chặn request thoát
fixture, không lỗi uncaught/unhandled và source fingerprint không đổi trong
lượt chạy. Có ảnh mobile320 đã xem trực tiếp. Lifecycle kiểm F5 không resubmit,
drain/dedup cursor1.206 events kể cả terminal, outage/retry, ACL, Stop trước
run ID, ACK trước abort, và fixed-P3 stream kèm stale independent metadata.
Đây không phải browser với live provider hoặc chứng nhận durable continuation.

Probe HTTP kiểm đăng nhập synthetic thật, owner/editor/revocation, public list
không private config/history, child409, concurrent Stop chung một ACK/outbox,
root/child/step cancelled, late failure không đổi ACK và cursor không trùng.
Cleanup xác nhận **0 user, 0 workspace synthetic còn lại**.

Lệnh backend cuối, trong helper cách ly (không cài pytest vào API/worker):

```powershell
docker exec thedocai-agent-lifecycle-test python -m pytest tests/agentic tests/test_source_constraint.py tests/test_unified_chat.py tests/test_guardrails_keyword_boundaries.py tests/test_agent_preferences_migration_merge.py tests/test_notifications_product.py tests/test_personal_settings_notifications.py tests/test_chat_modes_matrix.py -q --tb=short --maxfail=1 --junitxml=evaluation/results/agent-lifecycle-regression-20261114-v6.xml
```

DB trống cần `python -m scripts.bootstrap_agent_test_database` trước suite cũ.
Helper chỉ cho phép tên DB `agent_review_*`; không seed tài khoản synthetic
này vào DB phục vụ. FE compiler chạy với heap512MiB, browser768MiB; các gate
nặng chạy tuần tự sau lượt Docker thiếu RAM. Không đổi dependency/lockfile.
Hai warning BE cũ (Starlette portal/Faiss NumPy) và warning build chunk>500kB
còn tồn tại; không coi đó là lỗi test hoặc tự nâng dependency ngoài phạm vi.

## Triển khai, dữ liệu và process lúc bàn giao

- FE mới **đã phục vụ5173**, image
  `sha256:64b9169e6def5c4b2f23a0abcc8d7eb12da7321e176f04ed60e7abff5e54cde8`.
  Chỉ recreate FE bằng `docker compose up -d --no-deps frontend`; không restart
  API/workers vì build FE. Nginx/static assets/cache/proxy/private API401 đạt.
- API/worker Agentic đã reload source BE sau khi xác nhận jobs/runs/broker
  unacked và cả sáu worker active/reserved/scheduled đều0. Các worker khác
  không restart trong lượt reload14/11. Backend vẫn có development bind mounts;
  không gọi đây là whole-stack production acceptance.
- Kiểm cuối: **13/13 dịch vụ Compose healthy**, DB ở
  `reviewed_agent_memory_v1`, active jobs0, Agent runs running/resume_queued0,
  broker unacked0. Không thêm migration cho Stop/reconnect.
- Helper `thedocai-agent-lifecycle-test` đã dừng; DB test cách ly được giữ để
  tái kiểm. Vite5174 do phiên tạo (PID22896) đã dừng; không còn Node/test/browser
  của phiên. Không có E2E model thật đang chạy cần người sau chờ.
- Backup trước upgrade13/11 nằm ngoài Git:
  `D:/DUANCNTT/TheDocAI-backups/2026-11-13/thedocai-pre-agent-v3-20261113.dump`,
  212.051 bytes, SHA-256
  `0a936f5451c0126d8d8caec908555478598d212a67408255bebc313d7fd29b11`.
  Đã kiểm `pg_restore --list`, không tuyên bố full restore rehearsal. Production
  additive upgrade từ `dynamic_agent_definitions_v1` tới reviewed memory head
  đã chạy; fresh migration trên DB test cũng đạt.
- Legacy `frontend/` untracked trên máy này được chuyển nguyên vẹn tới
  `D:/DUANCNTT/TheDocAI-backups/2026-11-13/legacy-frontend-local`, gồm `.env.local`,
  `dist` và dependencies; không xóa cấu hình. Đã bỏ stopped helper cũ
  `thedocai-agent-build-test` có bind mount legacy, không xóa volume. `frontend/`
  hiện không tồn tại và retirement31/31 kiểm điều đó.
- Bảy draft cũ giữ nguyên trong
  [server/drafts](../../server/drafts/agent-build-2026-11-13/README.md), không
  import/register; migration notebook parent thiếu được đưa khỏi Alembic scan.
- UML06 chỉ thêm note lifecycle; không tìm được PlantUML jar local nên **chưa
  chạy lại checkonly cho sửa note này**, không tái xuất SVG/PDF lịch sử.
  `git diff --check` đạt; không commit/push.

## Receipt trước đó được giữ nguyên

| Receipt | Kết quả/phạm vi |
|---|---|
| `agent-lifecycle-20261113-v1.xml` |3 pass/1 fail do test đọc ORM expired sau rollback; đã sửa fixture |
| `agent-lifecycle-regression-20261113-v2.xml` |434 pass/3 fail/55 setup errors trên DB trống; fixture cũ trả UUID không có FK. Đã thêm bootstrap chỉ cho `agent_review_*` |
| `agent-lifecycle-regression-20261113-v3.xml` |621 pass/1 fail do test tham chiếu `WorkflowOutbox.id` thay vì `event_id`; đã sửa |
| Lượt v4 và HTTP v1 | Docker engine bị ngắt lúc máy thiếu RAM; không có receipt hoàn tất, không tính PASS |
| `workspace-2026-11-13T04-32-04.035Z/result.json` |15/15 browser lifecycle bằng API/SSE doubles, trước các sửa audit14/11 |
| `workspace-2026-11-13T04-37-22.821Z/result.json` |12/12 browser Chat core bằng doubles |
| `workspace-2026-11-13T04-44-03.415Z/result.json` |Browser group chưa vào app: CDP `Network.enable` timeout khi thiếu RAM; không phải model acceptance |
| `deployment-2026-11-13T04-44-54.332Z.json` |14/14 serving FE/API proxy/cache/Nginx; image `1e41ae9f...` |
| `deployment-2026-11-14T08-08-52.286Z.json` |13/14: HTTP/Nginx đạt, container health còn starting ngay sau recreate; giây kế tiếp healthy, lượt mới14/14 ở bảng trên |

Các XML ở `server/evaluation/results/`, browser/deployment ở `fe/test-results/`.
FE143 unit, lint/typecheck/local build13/11 là lịch sử trước audit; kết quả source
cuối14/11 nằm ở bảng trên. Không cộng các tổng thành acceptance sản phẩm hoặc
đổi receipt lỗi thành đạt.

## Những việc vẫn mở

Durable wait/reply/approval/resume/supersede, shared Chat/Dito/Study parity,
group tasks/context/modes, consolidation/undo, learner journey, full Research,
extension/channel và live v3 model-quality acceptance vẫn chưa hoàn tất. Script
live cũ yêu cầu approved workspace `huhuhu`; máy này không có workspace đó.
Không thay bằng tài khoản thật khác hoặc tự cấp quyền để ép test chạy.

Chưa commit/push, không sửa `.env`/login/cổng, không xóa ba repo tham khảo.

Source tham khảo local đọc14/11 còn nguyên và Git clean: DeepTutor
`60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db`, openagents
`8343425c0c8af211dd80a35fedc089c7d0b560a5`, xiajiao
`b0b391ddda5e81d3229840cd0f122a7ac5ce159e`. Không fetch/pull/xóa các repo này.
HEAD openagents của máy này khác manifest trên THINKPAD; không gán receipt
archive của máy khác thành backup local. Đã đọc TurnLifecycle của DeepTutor và
completion_routing của openagents để đối chiếu; tích hợp bằng auth/DB/runtime
của TheDocAI, không sao chép transport hay quyền truy cập upstream.
