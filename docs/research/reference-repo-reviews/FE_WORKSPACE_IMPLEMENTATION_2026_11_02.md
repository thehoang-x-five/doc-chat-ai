# Bản FE workspace độc lập: phạm vi triển khai và kiểm chứng

**Snapshot shell đầu:** UI hiện hành sau đợt Sổ tay/Studio nằm trong
[báo cáo thay đổi](FE_WORKSPACE_CHANGELOG_2026_11_02.md). Các số 83/53 dưới đây
không phải receipt của bản UI mới.

**Ngày:** 02/11/2026. **Trạng thái:** bản FE song song đã có source chạy được;
không thay deployment mặc định, chưa hoàn thành toàn bộ F0-F7 hoặc nghiệm thu sản phẩm.

## 1. Bố trí source

Ứng dụng mới nằm trong [fe](../../../fe/README.md), cạnh `frontend/`. Source
nghiệp vụ được sao chép từ working tree hiện tại, không sao chép credential,
`.env`, `dist`, build cache hay dữ liệu người dùng. Giữ nguyên `frontend` và
Compose mặc định để đối chiếu/rollback. Dependency và lockfile của `fe` độc lập.

DeepTutor được tham khảo ở shell dùng chung, reader/runtime ở trên page body
và drawer mobile. Không chép module Next.js, logo hoặc source upstream vào
Vite; xem [upstream reference](../../../fe/UPSTREAM_REFERENCES.md). Đây không
phải tích hợp runtime DeepTutor vào TheDocAI.

## 2. Phần đã triển khai

| Thành phần | Behavior mới | Ranh giới giữ lại |
|---|---|---|
| Workspace shell | Trang chính (hội thoại/Tiến độ/Sổ tay), sách bật/tắt Studio bên phải, thư mục Học liệu (nguồn/quản lý Kho); utility/provider/admin trong menu, language/theme trong Settings | Quyền owner/editor/viewer và admin do server/ProtectedRoute hiện hữu; yêu cầu Studio theo workspace do Chat chụp nguồn/model/hội thoại; icon header dành cho thông tin nhóm chưa khả dụng |
| Học liệu cạnh Chat | Một bộ chọn Nguồn trong composer; tìm/chọn tài liệu, xem readiness, mở reader | Selection có kiểu dùng chung Send/Edit/Studio; selected rỗng không tự đổi thành all. Không còn bộ lọc danh mục hoặc nút thư mục trùng trong Chat; danh mục giữ trong Kho. Popover đóng khi điều hướng/đổi kho. |
| Reader | Mở original/extracted renderer cạnh Chat, xem excerpt, phóng lớn/đóng; mobile Sheet | Authenticated blob và scope workspace; không giả jump chính xác bbox/cell/time |
| Citation | Chuyển click citation sang reader; vẫn có modal chi tiết gốc | Không tự thêm nguồn, đổi chunk identity hoặc renumber ngoài parser hiện hữu |
| Chat runtime | Giữ Chat mounted sau lần mở đầu khi chuyển route, giữ draft/stream view; hội thoại/menu ở sidebar, ảnh/bộ nhớ/tìm kiếm trên header, Studio bật/tắt dạng panel | Send/Edit/P3/Study tool contract kế thừa, chưa tách hoàn toàn thành controller dùng chung |
| Model refresh | Chat đang mounted subscribe cache model và nhận kết quả cập nhật từ AIConfig | Không đổi scorer Auto, mapping, verification/quota hay chính sách manual model |
| Session | Abort stream, reset private cache/store khi đổi principal; generation fence cho request/stream; user-scoped message disk cache | Không thay auth backend, không chứng nhận toàn bộ race/user isolation |
| Workspace rỗng | Chờ load hoặc hiện control tạo workspace có chủ đích | Không tạo Default Workspace chỉ vì mount Chat; tái sử dụng CreateWorkspaceDialog gốc |
| Tooling | npm test, parity, lint, typecheck, build và browser harness; Docker override tùy chọn | Không tự restart backend, worker, thay `.env` hoặc service FE cũ |

## 3. Ma trận chức năng gốc

“Giữ source/control” không đồng nghĩa đã chạy lại toàn bộ live workflow. Cột
kiểm chứng phải đọc cùng giới hạn ở mục 4.

| Miền | Phạm vi giữ lại | Phần cần kiểm sâu/live riêng |
|---|---|---|
| Identity/workspace | Login/register/OAuth callback/reset password, workspace create/member/leave/manage | SMTP/OTP thật, Google consent và allowlist origin mới, quyền/race bằng API thật |
| Chat | History pagination, note/pin/archive/bulk delete, text/image, model, voice, Stop/Edit, citations/feedback/search/gallery | Live generation, concurrent Send/Edit, disconnect rollback, P3 recovery và quota |
| Học liệu | File/text/web/YouTube, category/archive/delete/retry/index states, download và các renderer hiện có | Upload thực từng format, presigned cleanup, worker/index/storage/graph và ACL |
| Study | Đủ 16 action, prompt/options/model/language/source/count, run/result/retry/delete và export | Tạo mới đủ 16 loại, provider failures, idempotency, queue, content quality và xuất file thật |
| Practice/media | Quiz/flashcard/mock exam, timer/progress, plan/outline/canvas, lesson/podcast/player | Chấm điểm server/learner observation, notebook race, A/V sync, MP3/MP4 readiness |
| Memori | Pending approval/rejection, facts CRUD/pin/importance, graph, recall/stats/notebook | Hai user workspace chung, invalidation, extraction/enrichment và privacy thực |
| Decision/Agent | Trace, terminal status, learning proposal, approval và deep link job | Worker fault/replay/lease, phê duyệt đồng thời, source coverage và correctness |
| Analytics/dashboard | Overview, learning review, hoạt động và link tới nguồn/Study | Corpus lớn/phân trang, partial dependency, correctness metric theo user/workspace |
| AIConfig | Key/account CRUD/OAuth/default/share, models/status/quota/statistics, refresh | Provider/account thật, hết quota/403/429, state cập nhật sau mọi mutation |
| Settings/admin | Profile/avatar/password/preferences, user/workspace administration | Upload/avatar/OTP/session, admin invariant và ACL qua backend thật |

Video đầu vào chưa được bật bởi bản FE này. 16 action Study và video đầu ra
không phải bằng chứng hệ thống đã phân tích video đầu vào. Các trạng thái
Supervisor/handoff/waiting/knowledge tree mới vẫn thuộc thiết kế TARGET.

## 4. Kiểm chứng

Kết quả kiểm trên source cuối của đợt này:

| Phép kiểm | Kết quả | Ý nghĩa |
|---|---|---|
| Node utility/source-selection/session-generation tests | 83 pass | Fixtures/unit, không phải 83 hành trình |
| Structural parity | 11 trang, 16 loại Study | Route/API action hiện hữu; các business view trọng yếu được so sánh source |
| Typecheck app + node | PASS | Static checking; không chứng nhận runtime |
| Lint | PASS, không warning | Theo ESLint config hiện có |
| Production build | PASS | Build Vite thành công với dependency riêng; không xác nhận deployed image |
| Browser cuối | **53/53 checks** | Chromium thật, API/SSE doubles; hash source trước/sau không đổi |
| Docker override | Compose config hợp lệ | Có service `fe`, service `frontend` gốc giữ nguyên; chưa build/chạy container `fe` |
| Proxy/backend health | HTTP 200, backend healthy | API liveness; không phải generation hoặc E2E toàn hệ thống |
| Công cụ tài liệu | 14 test PASS | Catalog check vẫn vướng PDF gốc đang thiếu, không phải lỗi liên kết bản FE mới |

Lượt catalog cuối kiểm 1548 liên kết, không có contract error hoặc missing
local evidence. Hai PDF đang thiếu nằm ở mục lục research và midterm V6;
preservation error vẫn là PDF research gốc. Không tạo nội dung thay thế, sửa
hồ sơ giữa kỳ đang thay đổi đồng thời hoặc báo docs toàn repo đã sạch.

[Receipt cuối](evidence/2026-11-02/fe-workspace/result.json) giữ 53 assertions,
API boundary và hash từng file source. Hình fixture:
[Chat desktop](evidence/2026-11-02/fe-workspace/chat-desktop.png),
[reader desktop](evidence/2026-11-02/fe-workspace/reader-desktop.png),
[Chat mobile](evidence/2026-11-02/fe-workspace/chat-mobile.png),
[reader mobile](evidence/2026-11-02/fe-workspace/reader-mobile.png),
[Study mobile](evidence/2026-11-02/fe-workspace/study-mobile.png).

Suite cuối kiểm đủ route chính, 16 action launcher, Send P3/Auto, all/selected/
rỗng nguồn, Edit lỗi giữ tin cũ, history drawer, model cache refresh không F5,
draft qua route, reload, quyền admin, geometry desktop/mobile/tablet và stale
response sau đổi principal. Không coi DOM render hoặc source parity là thử
tất cả mutation, nội dung artifact hay chất lượng AI.

Các lượt thất bại vẫn giữ trong `fe/test-results`: thiếu server 5174; fixture
API keys trả sai kiểu/thiếu inbox; chụp/kiểm drawer giữa animation. Ca session
ban đầu đếm cả query `messages` rỗng do bubble tạo lại: request cũ thực tế đã
AbortError, disk riêng đã dọn. Phép kiểm cuối seed private marker, yêu cầu entry
cũ bị xóa và không có message data còn lại; không yêu cầu toàn bộ query rỗng
phải biến mất. Không xóa receipt cũ hoặc quy lỗi harness thành lỗi provider.

Không gọi tài khoản AI, tạo quiz/video thật, seed user vào DB hoặc thay trạng
thái acceptance 644 mã trong lượt này. Browser fixture dùng token giả trên
trình duyệt cách ly, chặn mọi API không được khai báo, không gửi request thử
nghiệm tới serving backend. Screenshot fixture không phải dữ liệu hoặc kết
quả AI thật.

## 5. Vận hành và các điểm còn mở

- Local mới: `http://127.0.0.1:5174`, giữ FE cũ ở origin/cổng hiện có.
- Vite proxy `/api` và `/health`; Docker override dùng `backend:8000`.
- Theo chấp thuận của người dùng, chỉ bổ sung `http://127.0.0.1:5174` và
  `http://localhost:5174` vào `CORS_ORIGINS` trong `server/.env`, rồi recreate
  riêng backend bằng image hiện tại, không rebuild hoặc restart worker. Helper
  `_validated_frontend_origin` trong container xác nhận cả hai origin hợp lệ;
  chưa xác nhận Google consent thật. Không bỏ nonce/state/origin validation.
- Browser runner hiện dùng Chrome/Puppeteer cache local hoặc biến cấu hình;
  chưa phải CI portable đã cài sẵn browser trên mọi máy.
- Hai cây FE có thể drift. Khi thay contract nghiệp vụ, chạy parity và review
  cả hai; không coi fork là cơ chế tự đồng bộ source.
- Chưa hoàn tất việc tách controller lớn, polling dùng chung mọi run, URL
  `/w/:workspaceId`, hoặc các phase BE trong plan. Không xóa legacy view trước
  khi các luồng thay thế đạt kiểm chứng tương ứng.

Đọc cùng [plan FE](FRONTEND_UNIFIED_WORKSPACE_PLAN_2026_11_02.md),
[thiết kế tích hợp](INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md) và
[kế hoạch nghiệm thu](../../reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).
# Cập nhật tiếp theo

Các số liệu 83/53 trong tài liệu này thuộc đợt shell đầu. UI sau đó đã thay
bằng Sổ tay kế thừa DeepTutor, Studio trong Chat, Memori ở Cài đặt và sidebar
bốn mục. Xem [báo cáo thay đổi và kiểm thử mới](FE_WORKSPACE_CHANGELOG_2026_11_02.md)
để biết source hiện hành; không dùng receipt shell đầu để chứng nhận bản mới.

