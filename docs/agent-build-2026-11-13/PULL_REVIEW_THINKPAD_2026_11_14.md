# Tiếp nhận bản push và kiểm Stop trên THINKPAD

Ngày14/11/2026; checkout `C:/Users/THINKPAD/Documents/GitHub/doc-chat-ai`.
Yêu cầu: pull code vừa push rồi tiếp tục theo plan. `git pull --ff-only` trả
Already up to date, HEAD/origin main `bbd6809`. Working tree ban đầu sạch;
các thay đổi audit bên dưới chưa commit/push. Không sửa Login, `.env`, dependency,
port hoặc dự án OpenMontage. Plan duy nhất vẫn là `docs/IMPLEMENTATION_PLAN.md`.

## Phát hiện và sửa

API Stop kiểm quyền rồi mới đợi root lock; một transaction khác có thể thu hồi
membership, xóa mềm room hoặc đổi room owner trong khoảng đó. Trước sửa, cả ba
ca vẫn trả200 và cancel run. Receipt lỗi giữ nguyên:
`server/evaluation/results/agent-stop-access-20261114-v1.xml` (3 fail).

- `lifecycle.py` kiểm lại authenticated run owner, membership và owned room
  chưa xóa sau refreshed root lock; giữ root → membership → room → children
  lock tới commit ACK, kể cả cancelled retry.
- API truyền `current_user.id` xuống service, không nhận owner mới từ run đã
  đổi chủ sau authorization. Không có mutation/outbox khi bị từ chối404.
- Thêm năm ca PostgreSQL: ba kiểu revoke, đổi run owner, và hai transaction
  chứng minh revoke phải đợi Stop ACK nếu Stop đã giữ khóa.
- Không thêm migration hoặc đổi response envelope. Đây không phải durable
  continuation và không khẳng định hủy compute ở provider từ xa.

## Kiểm chứng tại máy này

| Kiểm | Kết quả / receipt |
|---|---|
| Stop tập trung |14/14; `agent-stop-access-20261114-v2.xml` |
| Backend hồi quy |651/651, không skip/error; `agent-pull-regressions-20261114-v1.xml` |
| FE unit/typecheck/lint |143/143; TypeScript app/Node và ESLint exit0 |
| Structural parity / retirement |11 routes,16 Study types /31 checks; không đưa `frontend/` trở lại |
| Lifecycle browser |23/23; `fe/test-results/workspace-2026-11-14T09-04-27.675Z/result.json` |
| Serving HTTP Stop |25/25; `agent-lifecycle-live-20261114-thinkpad-v2.json`; cleanup0 user/workspace |
| Serving FE deployment |14/14; `fe/test-results/deployment-2026-11-14T09-03-19.880Z.json` |
| FE package |128 files, hash checked, rollback retained; `local-fe-package-20261114-v1.json` |
| Model thật |33/33, ba lượt mới; `independent-agents-live-20261114-v1.json` |
| UML / docs tooling |UML06/07 PlantUML checkonly exit0; documentation-maintenance14/14 |

Gate tài liệu toàn repo `python scripts/maintain_documentation.py --check`
**chưa đạt**:52 link hỏng (logs của đợt09/11 không có tại checkout, source
`frontend/` trong các snapshot/report lịch sử và PDF),0 contract errors; một
preservation error là thiếu `docs/research/52300082_52300065_52300038.pdf`.
Không có link mới hỏng trong các tài liệu vừa thêm/sửa của pull review.
Không dựng lại PDF/log, đổi hash lịch sử hoặc repoint snapshot như source mới
để làm gate xanh. Documentation-maintenance14/14 là unit của công cụ, không
đồng nghĩa toàn bộ tài liệu đã đạt. Lệnh unittest dạng module ban đầu lỗi import
path; entrypoint đúng `python scripts/test_documentation_maintenance.py` đạt14/14.

Backend XML/HTTP/package receipts ở `server/evaluation/results/`. Backend dùng
DB cách ly `agent_review_20261110_01`; model actions trong pytest là doubles.
Browser23 dùng API/SSE doubles, có ảnh mobile320 đã xem. HTTP25 dùng đăng nhập,
API và PostgreSQL thật với root/child synthetic, không gọi model.

Hai lượt kiểm không đạt được giữ nguyên: browser `09-02-31.814Z` chạy nhầm
static origin5173 nên không import được module Vite trong harness; HTTP
`thinkpad-v1` chạy trước khi API ready nên ConnectError ngay OpenAPI, chưa seed
fixture. Lượt Vite5174/HTTP v2 riêng ở bảng trên mới là kết quả đạt.

FE được đóng gói bằng local Vite + Nginx image sẵn có, không truy cập registry
hoặc thay dependency. Image mới:
`sha256:a0f10fdae659dba990dd0fdea0acb148340c47eddc7a34c0bee657107e32ad0b`.
Rollback `thedocai-fe-rollback:20261114-v1` giữ image trước. FE mới phục vụ5173.
API và chỉ worker Agentic đã reload sau jobs/runs0, sáu worker
active/reserved/scheduled0, broker unacked/queues0. Các worker khác không restart.
Schema vẫn `reviewed_agent_memory_v1`;13 dịch vụ Compose healthy sau reload.

## Model thật và phần còn mở

Receipt THINKPAD13/11 `independent-agents-live-20261113-v2.json` **có tồn tại**
ở máy này:33/33, `independent-agents:v3`, ba lượt model thật gồm peer/file,
session/history và opt-in personal Memori. Session revoked, fact synthetic
đã xóa; workspace demo được giữ. Nó chạy trước commit Stop `bbd6809`, không
chứng nhận Stop mới. Ghi chú thiếu receipt trên máy `thuyv` là lịch sử đúng
của checkout đó, không đồng nghĩa test trên THINKPAD đã thất bại.

Lượt mới `independent-agents-live-20261114-v1.json --personal-memori` đã đạt
**33/33**, không uncaught browser error. Hai Agent có child run/session/model
riêng, peer nhận việc thật, tạo và tải `practice.md`, F5 giữ identity/history;
lượt hai gọi trực tiếp Beta và dùng lại đúng session, không tạo lại file. Lượt
ba kiểm direct-only personal Memori sau khi cấp grant bằng UI/revision thật;
model gọi semantic tool thành công, marker không nằm trong câu hỏi.

Đây là fixture có hướng dẫn gọi tool rõ ràng, không phải benchmark năng lực tự
chọn tool, chất lượng mọi câu trả lời hoặc ghi nhớ dài hạn. Ba lượt có gọi provider
thật; không coi pytest/browser doubles là bằng chứng tương đương. Thời gian/token
nằm trong receipt; không có hóa đơn provider để khẳng định chi phí tiền chính xác.
Ảnh desktop Memori và group profile320 đã được xem trực tiếp.

Session test đã revoked, fact synthetic đã xóa. Giữ workspace demo
`7fcf3d9b-a3d4-4ebf-91af-e0db6447c3de` cùng hai Agent, hội thoại và file để xem UI;
đó không phải dữ liệu cá nhân được suy luận. Kiểm DB cuối: cả HTTP v1/v2 còn0
user/workspace synthetic, active jobs0 và running/resume_queued runs0. Helper
`thedocai-agent-review-20261110` đã dừng sau khi xác nhận chỉ còn sleep; không
xóa DB/volume, không dừng Vite có sẵn. Không còn test/browser/model call của
phiên đang chạy. Lệnh mở Vite test đã từ chối do5174 có sẵn; tái sử dụng test
origin5174 cho browser23, không thay cổng ứng dụng5173.

Bản sao receipt byte-for-byte có kiểm SHA-256, không chứa credential fields,
được giữ tại [bộ bằng chứng portable](../research/reference-repo-reviews/evidence/2026-11-14/thinkpad-agent-pull/README.md)
để không mất khi người khác chỉ pull Git mà không có `evaluation/results` hay
`test-results` bị ignore. Cả source sửa và bằng chứng mới hiện là thay đổi local,
chưa tự commit/push.

UAG-01 durable wait/reply/approval/resume/supersede và shared Chat/Dito/Study,
group tasks/context/modes, consolidation/undo, learner journey, full/web Research,
extension/channels còn mở. `wait` vẫn kết thúc lượt bằng câu hỏi, chưa serialize
actor stack để resume. Không đóng toàn UAG hoặc xóa repo tham khảo vì Stop đạt.
