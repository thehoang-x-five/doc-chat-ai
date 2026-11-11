# TheDocAI Learning Workspace

**09/11, Cài đặt và thông báo:** workspace menu mở Settings dùng chung cho
tài khoản/workspace/AI. Giao diện có preview sáng/tối, chữ/giãn dòng, số dòng
và ngắt dòng code; tùy chọn chữ/code lưu theo tài khoản. Trong Thông báo, bật
nhắc học rồi lưu giờ/múi giờ và các loại cần nhắc. Mặc định tắt; không nhập lại
cờ nhắc học localStorage cũ. Chuông có lọc/chưa đọc/tải thêm/chi tiết/thử lại.
Chỉ kiểm nhắc khi ứng dụng mở, không gửi email hoặc push nền. Migration mới:
`alembic upgrade head` thêm `personal_preferences_v1` trước khi chạy API mới.
`node scripts/workspace-browser.mjs --settings-upgrade-only` kiểm UI với API
doubles; `python -m evaluation.personal_settings_smoke` trong môi trường server
kiểm HTTP/DB local bằng tài khoản và workspace tạm rồi tự dọn. Không gọi AI,
OAuth hay SMTP, không sửa cấu hình người thật. Xem changelog mục 57.

**09/11, chuyển deployment:** service Compose `frontend` hiện build từ `fe/`
bằng `Dockerfile.production`, phục vụ bundle tĩnh qua Nginx tại cổng **5173**.
Dev server vẫn dùng 5174. Đã gỡ toàn bộ runtime `frontend/` cũ (source/assets,
dependencies/build/config): **143 file tracked**, không còn app cũ song song.
Theo yêu cầu tiếp theo, `.env`/`.env.example` đã chuyển nguyên trạng vào `fe/`;
thư mục `frontend/` đã xóa hoàn toàn. Ignore rules cũ đã có đủ trong
`fe/.gitignore`, không ghi đè; README cũ chuyển thành
`fe/LEGACY_FRONTEND_RETIREMENT.md`. Vite local nạp `.env`, Docker loại file
này khỏi build context và vẫn dùng API proxy cùng origin. Xem
[báo cáo chuyển đổi](../docs/reports/acceptance/FE_STATE_CACHE_RETIREMENT_REVIEW_2026_11_09.md)
để phân biệt phần đã kiểm với gate còn mở.

## Chạy local

```powershell
cd fe
npm ci
npm run dev
```

Mặc định: `http://127.0.0.1:5174`. Cổng có `strictPort`; dùng `--port 5175` khi
5174 đang được dùng. Vite proxy `/api` và `/health` đến `http://127.0.0.1:8000`.
Backend cần được chạy bằng cấu hình dự án hiện có. Dependency của `fe` được
cài riêng bằng lockfile; không còn `frontend/node_modules`.

```powershell
$env:THEDOCAI_API_TARGET = 'http://127.0.0.1:8000'
npm run dev
```

Nếu cần API khác origin khi build, dùng `VITE_API_BASE_URL` theo chính sách
deployment. `fe/.env` là cấu hình FE đã chuyển theo yêu cầu chủ repo; biến
`VITE_` là dữ liệu public của browser, không đặt API key/secret nhà cung cấp ở đó.

Chạy bản tĩnh mặc định từ thư mục gốc repo:

```powershell
docker compose up -d --build --no-deps frontend
```

Lệnh này chỉ rebuild FE, không restart backend/worker. FE không còn mount mã
nguồn để hot reload; sửa UI cần build lại. Healthcheck `/healthz`, API health
`/api/health`. `index.html`/deep links dùng `no-store`; assets có hash được cache
immutable. API/upload/SSE được proxy về backend, không biến thành SPA HTML.
Stack Compose vẫn mặc định dev ở backend, không phải chứng nhận production.

Dev Docker tùy chọn, tách khỏi service tĩnh:

```powershell
docker compose -f docker-compose.yml -f docker-compose.fe.yml --profile workspace-fe up -d fe
```

File override khai báo proxy tới `backend:8000` trong network hiện có.

Google OAuth giữ nguyên nonce/origin validation phía server. Theo chấp thuận
của người dùng, môi trường local đã thêm hai origin localhost/127.0.0.1:5174
vào `CORS_ORIGINS` và áp dụng lại riêng backend. Môi trường khác cần cấu hình
allowlist tương ứng; không tắt nonce hay giả origin. Chưa xác nhận Google
consent thật từ app mới, không có key hoặc worker configuration được thay.

## Có gì trong bản mới

**Cài đặt cá nhân 09/11:** Cài đặt, model/kết nối AI và workspace dùng chung
`/settings?section=...`, header 52px và rail/detail gọn. Không còn entry Quản trị
hoặc nhãn vai trò ở sidebar. `/users` và `/workspaces` là link tương thích tới
workspace cá nhân; `/ai-config` tới models. Workspace tạo/đổi tên/xóa qua API
self-service, không quản lý tài khoản khác. ACL/backend role/schema vẫn giữ;
không mở quyền quản trị cho user hoặc xóa dữ liệu cũ. UI quản lý thành viên
không nằm trong phần cài đặt cá nhân mới. `--settings-only` của browser harness
kiểm UI và API doubles, không gọi mail/OAuth/provider thật.

**Học tập 04/11, thay bản danh sách lọc tác vụ:** `/learning` có bốn khu như
DeepTutor: Sách, Lộ trình, Luyện tập và Đọc; `/learning/new` là trang bắt đầu
riêng, có điều hướng con ở sidebar. Trang chính chỉ có bài đến hạn và hoạt
động đã học gần đây. Hai thư viện Luyện tập/Đọc giữ đủ 16 viewer và API lưu
bài, Đọc mở trình xem nguồn thật. Books/path creation **chưa khả dụng**;
LearningGoal chỉ là mục tiêu đọc từ API, không giả thành path. Backend được
hoãn trong LEARN-BE-01..11 của plan chính. Link `/analytics` cũ vẫn hoạt động.
Các mô tả Tiến độ/Thống kê phía dưới là snapshot trước thay đổi này.

**Cập nhật Học liệu 03/11:** trang Kho cũ đã thay bằng danh sách nguồn/nhãn
trong sidebar theo mẫu NotebookLM. `/knowledge` vẫn là đường dẫn tương thích,
chuyển đến Chat và mở Học liệu. Menu tổ chức có tạo nhãn, phân loại AI, xem nhóm/
danh sách, nguồn chưa gắn nhãn, lưu trữ và chế độ chọn xóa hàng loạt. File/nhãn
đều có ba chấm; tóm tắt nhãn dùng lại dữ liệu danh mục cũ. Trạng thái phân biệt
Sẵn sàng/Đang làm giàu/Đã làm giàu/lỗi dựa trên BE, không suy từ số lượng chunk.
Xóa hàng loạt có tập chọn riêng và xác nhận đúng ID; lỗi từng file giữ lại để
thử tiếp. Trình xem mở nhiều tab file, không thay file trước, giữ viewer khi
chuyển tab và xóa tab theo workspace/tài khoản.

Chạy `npm run test:sources` và `npm run test:sources-browser` cho tập kiểm tra
nguồn mới; các receipt workspace cũ là lịch sử trước thay đổi này. API đổi tên
hiển thị được bổ sung trong BE (`PATCH /documents/{id}/title`), cần nạp lại BE
khi không còn job/stream. Không sửa `.env`, dịch vụ FE gốc hoặc worker.

Lượt 03/11 đã nạp lại riêng API lúc worker/kết nối HTTP rảnh; health healthy và
OpenAPI có endpoint mới. 34 browser checks dùng API doubles, 5 tests nguồn,
98 tests FE, lint/typecheck/build và 36 tests BE title/category đạt. Xem receipt
trong [changelog mục 23](../docs/research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md#23-học-liệu-theo-nhãn-và-mở-nhiều-file-0311);
không xem đây là kiểm upload/AI thật hay full-product acceptance.

Chỉnh tiếp 03/11: nhãn mặc định thu gọn; chọn tất cả/xóa hàng loạt dùng icon,
có sắp xếp kích thước lớn nhất trước. Thêm nguồn/tóm tắt/đổi tên/xác nhận mở
popover cạnh sidebar, vùng tải lên nhận kéo thả. Nhấn số file đang xử lý để xem
tên file và tiến trình backend (poll 2 giây khi đang xử lý; không giả phần trăm).
Reader bỏ header tên trùng và MIME dưới tên, chuyển phóng to cạnh tải về.

Hồi quy điều hướng Studio: `node scripts/workspace-browser.mjs --navigation-only`.
Luồng mở Studio xử lý yêu cầu đúng một lần theo Router entry/workspace, giữ query
hiện có; không phát lại yêu cầu khi Chat render lại. Xem changelog mục 25 cho
receipt trước/sau sửa vòng lặp `/chat?study=1`.

Tóm tắt danh mục: `node scripts/source-library-browser.mjs --summary-only`
kiểm click chuột thật, bàn phím, mobile và đóng bằng click ngoài/Escape.
Menu đóng xong mới chuyển sang popover, không kéo focus ngược về ba chấm.

Reader: hai hàng header cao 52px bằng Chat; phóng to kín vùng nội dung **trừ
sidebar**, bỏ giới hạn 1100px của khung viewer nhúng. Kiểm tra kích thước bằng
`node scripts/source-library-browser.mjs --reader-layout-only`.

Panel phải của Chat: Ảnh/Bộ nhớ/Tìm kiếm không làm tối màn hình; desktop đẩy
Chat vào như Studio, mobile dùng Sheet nonmodal. Studio và ba panel đóng/mở
loại trừ nhau; trạng thái và URL cập nhật cùng transition để tránh nháy bố cục.
Kiểm riêng: `node scripts/workspace-browser.mjs --header-panels-only`.

Tab kết quả tác vụ không cuộn ngang: tab đang chọn luôn hiện, các tab dư nằm
trong menu mũi tên. Combobox model/ngôn ngữ/mức tóm tắt/danh mục và kiểu đoạn
Sổ tay dùng popup Radix. Kiểm riêng:
`node scripts/workspace-browser.mjs --study-tabs-only`.

Focus ring/outline do FE quản lý dùng 1px, bỏ khoảng đệm ring 2px nhưng giữ
dấu hiệu điều hướng bàn phím. `npm test` có kiểm tra chống đưa focus 2px trở lại.
Danh sách nguồn cấu hình tác vụ giữ tên dài trong khung, không tràn khi chọn tất cả.
Kiểm riêng với 19 tài liệu/tên dài và focus sáng/tối:
`node scripts/workspace-browser.mjs --source-selection-only`.

Màn kết quả của 16 tác vụ dùng header 52px/14px regular và chữ nội dung gọn.
Podcast/Video mặc định đóng danh sách bên phải; mở lại bằng nút trên player.
Danh sách thoại/cảnh/đoạn đọc lấp chiều cao và cuộn riêng khi đủ rộng; khung hẹp
xếp dọc, không cắt mất nút. Video giữ toàn bộ hình minh họa bằng `contain`.
Kiểm tra: `node scripts/workspace-browser.mjs --study-viewers-only` (API/media
doubles, không thay thế kiểm thử TTS/MP4 thật).
Ảnh 16 màn nằm trong
[`fe-study-viewers/index.html`](../docs/research/reference-repo-reviews/evidence/2026-11-03/fe-study-viewers/index.html).

Sổ tay (03/11) dùng danh sách thẻ trang theo DeepTutor, header 52px và breadcrumb
`Sổ tay / Tên trang` chữ 14px regular. Có chọn bìa màu và biểu tượng. **Bìa/icon
lưu riêng trên trình duyệt theo tài khoản/workspace**, chưa đồng bộ qua thiết bị;
nội dung Markdown vẫn lưu qua API study-note hiện có. Nút xóa hàng loạt ở cạnh
tải xuống trong hàng tìm kiếm: bấm để hiện ô tích, chọn rồi bấm lại và xác nhận.
Nút hủy chọn cùng hàng, không tạo hàng trạng thái mới. Tìm kiếm chỉ có một viền
focus bên ngoài. Trang con chỉ soạn thảo trực quan, bỏ thuộc tính trang và nút
xem Markdown; menu ba chấm có tải trang, ghim/bỏ ghim và xóa có xác nhận.
Không thay đổi điểm quan trọng đã lưu của ghi chú.

Nhập tệp hỗ trợ Word `.docx` tối đa 5 MB, Markdown/văn bản tối đa 120 KB.
Word lấy **văn bản thuần**, không giữ ảnh/bố cục/định dạng; mở bản nháp để kiểm tra
rồi Lưu. Mammoth chạy trong worker có timeout 10s, kiểm giới hạn ZIP và từ chối
macro/đối tượng nhúng; không chèn HTML Word vào trang. Văn bản kết quả tối đa
120 KB. Không hỗ trợ `.doc` cũ hoặc Word được mã hóa.

Khung Trợ lý Sổ tay có viền/bo góc: viết tiếp, giải thích, rà soát, tóm tắt và
soạn Quiz/Flashcards **dạng Markdown** qua `/study/ai-edit`. Không tự sửa trang,
không tạo bộ bài tương tác hay gọi tool; bấm Chèn rồi Lưu. Rà soát không phải
chứng nhận fact-check có nguồn. Dùng Auto provider hiện có; lỗi trả về hiển thị
nguyên trạng qua API, không giả lập thành công. Đóng/bỏ qua loại kết quả muộn
khỏi UI, không hủy chi phí xử lý provider đã chạy. Chưa có thread theo từng dòng
hoặc lịch sử trợ lý bền vững như Dito. Browser test riêng:
`node scripts/workspace-browser.mjs --notebook-only` (API doubles).

- Shell điều hướng đầy đủ, workspace/member controls, notifications, VI/EN/theme.
- Khung AppFrame, ChatComposer và trang NoteDocument được chuyển từ các cụm UI
  DeepTutor sang React Router, giữ API TheDocAI. Không còn header tài khoản lớn
  trên desktop; workspace/thông báo ở sidebar, ngôn ngữ/theme/đăng xuất ở Cài đặt.
  Mobile chỉ có thanh mở điều hướng 44px. Font Geist/Lora được đóng gói local,
  sidebar 272px, Chat tối đa 960px, trang ghi chú 820px và tiêu đề 38px/30px.
- Sidebar theo yêu cầu riêng: Trang chính (hội thoại/Tiến độ/Sổ tay), sách
  **Tác vụ** (mở/đóng Studio bên phải), thư mục **Học liệu** (nguồn/link quản lý Kho).
  Nút sách mở Studio từ cả trang khác, có mặt trên mobile và thanh thu gọn.
  Kính lúp cạnh chuông mở **Chuyển nhanh** như Jump to của DeepTutor: tìm trang,
  tiêu đề/ghi chú hội thoại và tên học liệu trong workspace hiện tại. Có
  Ctrl/Cmd+K, tìm không dấu, chọn bằng bàn phím, Escape trả focus; hội thoại
  mở đúng ID, học liệu mở reader. Không phải tìm toàn văn hoặc tìm qua mọi kho.
  Footer tài khoản thu về 52px bằng header, avatar 32px và nút chat mới căn phải.
  Panel bộ nhớ/ảnh/tìm kiếm rộng 350px trên desktop, full-width dưới 1100px,
  header 52px/chữ 14px như Studio; item border 8px và hover nhẹ. Tìm kiếm giữ
  Đọc, bỏ nút Ngữ cảnh lấy chunk lân cận. Sort hội thoại có menu radio rõ ràng;
  Học liệu cùng khoảng cách đầu danh sách với Trang chính. Xem mục 21–22 changelog.
  Chat nhận yêu cầu theo workspace để giữ đúng nguồn/model/hội thoại đã chọn.
  Danh sách nguồn có tìm kiếm,
  trạng thái, chọn nguồn cho Chat và mở reader.
- Ô workspace có biểu tượng sách TheDocAI bên trái, chữ tên 13px bằng Trang chính. Đáy sidebar
  có ảnh/tên/vai trò tài khoản bên trái, nút Hội thoại mới 30px căn phải cùng hàng;
  tên dài rút gọn, ảnh lỗi/thiếu dùng chữ cái dự phòng. Nhấn tài khoản mở Settings.
- Menu model dùng popover có portal và tự căn trong viewport, không bị Studio
  hoặc vùng Chat cắt; tên/ID xuống dòng, quota làm tròn một chữ số thập phân.
  Mục 20 báo cáo tích lũy có receipt **232/232 browser checks** với API doubles,
  98 unit tests, parity/lint/typecheck/build và ảnh desktop/mobile cho đợt này.
- Reader bản gốc/đoạn trích cạnh hội thoại; chi tiết nguồn cũ vẫn mở được.
- Chat được giữ mounted khi chuyển route sau lần mở đầu; draft/stream không
  phụ thuộc việc tab Chat đang hiển thị. Hội thoại/menu ở sidebar, lưu trữ trong
  Settings; Chat giữ search/gallery/feedback/voice/model/image controls.
- Sidebar còn Hội thoại, Kho học liệu, Sổ tay và Tiến độ. Sổ tay có UI mới theo
  DeepTutor, chỉ chứa ghi chú. Soạn thảo trực tiếp trên trang trắng bằng BlockNote,
  không mở modal; lưu qua API study-note cũ. Memori ở Cài đặt → Bộ nhớ.
  Editor có nút `+`, tay nắm sáu chấm/menu khối và menu `/`, tìm block tiếng Việt
  hoặc tiếng Anh; chèn, sắp xếp, nhân bản và xóa khối trong cùng trang ghi chú.
  Trợ lý viết dùng API `/study/ai-edit` hiện có, không thêm tham chiếu nguồn giả.
  Tiêu đề trang tách khỏi editor nhưng vẫn lưu dưới H1 đầu cùng trường Markdown;
  mở ghi chú không tự viết lại source. Thông báo nhỏ ở góc phải, không chặn form.
  Trang Users vẫn admin-only. Các URL cũ có redirect và giữ run/action khi mở tác vụ.
- Nút Tạo trong Chat mở Studio gọn bên phải: 16 tác vụ, cấu hình theo tác vụ,
  hai nửa cao bằng nhau với cuộn riêng; danh sách kết quả phía dưới có nút tải từng
  item. Bấm kết quả mở tab ở vùng giữa, cạnh tab Hội thoại, không nhét viewer vào
  khung nhỏ. Giữ practice/export/retry/cancel; kết quả không nằm trên trang ghi chú.
- Session-change fencing cho request/stream và reset private cache/store; message
  disk cache có user scope. Không coi đây là chứng nhận bảo mật toàn hệ thống.

Desktop có reader/Studio cạnh Chat; Studio dùng Sheet dưới 1100px để không che
vùng kết quả. Mở kết quả đóng Sheet nhưng giữ controller, tab và đáp án đang chọn;
nút Studio trên thanh tab mở lại danh sách. Cấu hình tác vụ dùng Dialog có Portal,
overlay, đóng/Escape và chiều cao cuộn giới hạn theo viewport. Không còn trang tạo
Study ba cột; controller/API/quality gate giữ nguyên. Thống kê dùng bảng hàng
phẳng trong Tiến độ; không còn component Dashboard cũ trong app `fe/`.

## Kiểm thử

```powershell
npm test
npm run test:parity
npm run lint
npm run typecheck
npm run build
npm run test:browser
```

Browser harness dùng Chrome/Puppeteer local; có thể đặt `CHROME_PATH`,
`PUPPETEER_MODULE`, `FE_TEST_ORIGIN`. Mặc định module lấy từ Chrome DevTools MCP
cache đã có trên máy phát triển; không phải dependency production. Khi chuyển
máy, cung cấp module Puppeteer export tương thích hoặc chuẩn hóa runner trước.
Receipt/screenshot ở `test-results/`, bị ignore vì không phải dữ liệu sản phẩm.
Mọi API trong browser harness là double in-memory và request không dự kiến bị
chặn; không gọi tài khoản, AI hay worker thật.

`test:parity` kiểm route/API action/16 loại Study với baseline Git đã pin tại
`743fa4628e33438ed18732fcde14347d9901092e`, SHA-256 từng file trong
`scripts/legacy-frontend-baseline.json`. Cần Git history chứa commit đó; không
chạy lại capture để đổi baseline theo source mới. Không cần live `frontend/src`.
Đây là kiểm cấu trúc, không thay thế browser/E2E. `npm test` tự tìm mọi
`src/**/*.test.ts`, hiện 134 test; CI `frontend.yml` dùng cùng gate.
`npm run test:retirement` kiểm không còn runtime/mount cũ và script lịch sử
không chạy nhầm vào app mới. `node scripts/audit-legacy-retirement.mjs` đối
chiếu vị trí thay thế/checksum của 144 file baseline, không phải semantic E2E.
15 browser campaign cũ có guard; replay chúng trong checkout lịch sử riêng,
không tạo lại frontend/src hoặc thay đường dẫn receipt cũ để nghiệm thu fe/.
`node scripts/deployment-smoke.mjs` kiểm HTTP/cache/proxy/health bản tĩnh,
không gọi AI hoặc chứng nhận throughput/SLO. Audit dependency dùng lockfile
trong Node container riêng, không chạy `npm` trong Nginx đang phục vụ.

Đợt shell đầu: 83 test tiện ích và 53 browser checks với API/SSE doubles đạt.
Đợt Sổ tay/Studio: 87 test, 70/70 browser checks, lint/typecheck/build/parity đạt;
receipt riêng có ảnh và hash source. Xem
[báo cáo tổng hợp](../docs/research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md).
Các số 70/70 thuộc snapshot trước editor trang trắng; đợt BlockNote/split-scroll
có **77/77 browser checks**, 87 unit tests và receipt riêng trong báo cáo,
không dùng lại verdict cũ. Build còn cảnh báo kích thước chunk thư viện editor.
Đợt sửa cấu hình/tab kết quả bổ sung geometry dialog, download file fixture trên
đĩa và responsive drawer: **93/93 browser checks**, receipt riêng trong báo cáo.
Đây không phải kiểm định export MP3/MP4 hoặc generation với provider thật.
Đợt thêm plus/grip/slash cho Sổ tay: **106/106 browser checks**, 87 unit tests,
parity/lint/typecheck/build đạt; ảnh desktop/mobile và phạm vi chưa kiểm nằm trong
báo cáo tích lũy. Luồng kéo native không được suy thành kiểm pointer đa thiết bị.

Đợt port cụm UI DeepTutor: **125/125 browser checks**, **92/92 unit tests**,
parity/lint/typecheck/build đạt. Có đo font/kích thước, sáng/tối, VI/EN,
toast không chặn submit, lưu/mở lại title/body, tiêu đề dài tự giãn khi resize
và lề tay nắm mobile. Receipt và
ảnh mới trong mục 11 của báo cáo tích lũy. Production dependency audit không có
advisory tại lượt này; audit cả tooling còn 14 moderate. Build còn cảnh báo chunk
editor/vendor >500 kB. Không thay deployment hoặc gọi provider thật trong suite.

## Phạm vi chưa hoàn tất

**Hội thoại/Studio:** không còn mục Tác vụ như page; icon sách trên sidebar
bật/tắt Studio bên phải. Icon header cũ để vô hiệu hóa, dành cho thông tin và
cài đặt nhóm sẽ làm sau, chưa có chức năng quản lý nhóm. Menu từng hội thoại giữ ghim/ghi chú/lưu trữ/xóa/bong bóng
và chọn nhiều; không còn dialog danh sách cũ. Ảnh/bộ nhớ/tìm kiếm nằm trên
header. Chat chỉ có một bộ chọn **Nguồn** cạnh ô nhập; bỏ nút thư mục trên
header và bộ lọc danh mục riêng. Danh mục vẫn dùng để sắp xếp trong Kho học liệu;
Send/Edit/Studio dùng chung nguồn đã chọn, không giao với danh mục cũ đã lưu.
Popover đóng khi bấm thêm/quản lý học liệu hoặc chuyển trang/kho, không tự mở lại
khi quay về Chat. Hội thoại lưu trữ xem/khôi phục trong Cài đặt. **Manage workspaces** theo
ảnh mới và Settings đầy đủ để làm sau, không thuộc UI đã triển khai ở lượt này.
Xem mục 15–18 báo cáo tích lũy và mục 4 Implementation Plan. Lượt gộp Nguồn đạt
**197/197 browser checks** với API doubles, 98 unit tests và
parity/lint/typecheck/build; receipt và ảnh desktop/mobile ở mục 16.
Lượt chuyển nút sách sang Studio đạt **206/206 browser checks** với API doubles,
98 unit tests, parity/lint/typecheck/build; mục 18 có receipt mới và ảnh.

Header Chat/Studio/thanh tab/header kết quả dùng chung token **52px**. Tile tác
vụ, item kết quả và khung tab bo **8px**; Studio vẫn là panel phẳng, không bo
cả trang. Thanh cuộn native dùng một bộ màu sáng/tối trong `index.css`, áp dụng
cả portal và code; giữ các vùng chủ đích dùng `scrollbar-none`. Xem mục 19 báo cáo.
Lượt này đạt **215/215 browser checks** với API doubles và scrollbar native đang
hiện trên Chrome; 98 unit tests, parity/lint/typecheck/build đạt. Có ảnh sáng/tối
và mobile, không thay cho kiểm live provider/worker hoặc Firefox/Safari.

**Trang Tiến độ mới:** tham khảo Learning Dashboard của DeepTutor, tách Tổng
quan/Ôn tập/Hoạt động, có bài cần ôn, tìm/lọc bộ bài và lịch sử. Giữ practice
controller khi chuyển tab, chấm/lưu qua API cũ; bỏ điểm mastery tổng hợp từ
trạng thái tài liệu. Không có lượt làm hiện chưa biết, không phải 0%. Lỗi một
nguồn không ẩn cả trang; lịch sử ghi rõ số hội thoại/kết quả đã tải. Dashboard
cũ đã được bỏ ở lượt sau: `?section=overview` mở tab Thống kê mới. **98 unit tests, 164 browser checks** của snapshot trước đạt cùng
parity/lint/typecheck/build; receipt và giới hạn trong mục 13 báo cáo tích lũy.
Mở `http://127.0.0.1:5174/analytics` khi dev server đang chạy.

Lượt tiếp theo đã xóa component Dashboard cũ, gộp Thống kê vào cùng trang;
toolbar 52px/chữ 14px như Chat, danh sách hàng phẳng thay card bo góc. **171/171
browser checks**, 98 unit tests và parity/lint/typecheck/build đạt. Mục 14 báo
cáo tích lũy có receipt và ảnh; không phải kiểm live backend hoặc Agent mới.

**Đợt thống nhất UI tiếp theo:** token sáng/tối dùng chung trong `index.css`,
composer một khung, Studio dạng band, management sections phẳng và login một
cột; bỏ layer màu/khung cũ còn xung đột. Xem mục 12 của báo cáo tích lũy trên.
92 unit tests và 138 browser checks đạt; parity/typecheck/lint/build đạt.
Browser dùng API doubles, không chứng nhận provider/worker/Google consent thật.
Đây chưa phải implementation Agent động/cộng tác; UI không giả nút hoặc dữ liệu
Agent chưa có backend. Ghi chú này thuộc snapshot UI ban đầu; deployment
mặc định đã chuyển sang `fe/` ngày 09/11 như phần đầu tài liệu.

Đây là app FE chạy độc lập, chưa phải tuyên bố hoàn thành F0-F7 của
[plan workspace](../docs/research/reference-repo-reviews/FRONTEND_UNIFIED_WORKSPACE_PLAN_2026_11_02.md).
Controller nghiệp vụ lớn vẫn kế thừa từ FE gốc; chưa tách hết thành hooks dùng
chung. Supervisor/handoff, durable waiting, knowledge tree, locator resolver
chính xác và video đầu vào chưa được tạo bởi việc dựng shell. Không hứa jump
đúng bbox/cell/timestamp khi renderer/API chưa có contract đó.

Xem [ma trận chuyển giao](../docs/research/reference-repo-reviews/FE_WORKSPACE_IMPLEMENTATION_2026_11_02.md)
để phân biệt chức năng giữ lại, kiểm chứng đã chạy và E2E còn mở.
