# Tổng hợp chỉnh sửa FE: Workspace, Sổ tay và Studio

## Nguồn Có Xác Nhận15/11

SourcePolicyNotice cho Chat và từng public Agent, nhãn nguồn/AI/thiếu/lỗi thay
vì diễn giải match score thành độ đúng. Popover web có query trống, checkbox
phải duyệt lại khi đổi query, authenticated POST/revoke và session/route fence.
Không tự gửi Chat/memory/tài liệu ra search hoặc bật web khi provider thiếu.
Settings API keys có trạng thái capability thật. Không đổi Auth/Login/cổng.
Receipt cuối và rollout xem [báo cáo triển khai](../../agent-build-2026-11-13/SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md).
Đã lên5173 với `20261115-source-policy-v1`: FE160 unit, typecheck/lint/build,
browser source20/nhóm34, serving HTTP22/deployment14 đạt. Web provider trên máy
chưa cấu hình; không gọi search/model thật hoặc tuyên bố toàn bộ Agent ngang Chat.

## Hoàn Tất Riêng Từng Agent15/11

Thay parent-save gate của lượt sửa trước: peer response/question đã publish
hiện ngay footer model/token/time và đủ7 nút dù trưởng nhóm còn đang nghĩ.
Số liệu đúng actor delivery, không dùng tổng root để gán cho một Agent; legacy
thiếu metrics không dựng số. Run+exchange public outbox cho feedback/pin sớm;
atomic Edit vẫn chờ publish. Pin append-only không hủy lượt đang làm, chỉ thêm
context cho lượt sau. Xem [báo cáo](../../agent-build-2026-11-13/PER_AGENT_COMPLETION_2026_11_15.md).

Đã lên5173 với package `20261115-per-agent-v2`. FE unit158; component34/nhóm34/
Chat12 bằng doubles; API serving32 và deployment14 đạt. Backend regression636
và targeted source cuối21 đạt, không phải chứng nhận live-model quality.
Không đổi Login/Auth/cổng/dependency; helper kiểm thử đã dừng, artifact/hash
portable nằm trong evidence15/11/per-agent-completion.

Người dùng yêu cầu kế tiếp **plan trước** cho nguồn yếu/web và so parity:
[thiết kế/đối chiếu](../../agent-build-2026-11-13/SOURCE_POLICY_RESEARCH_PLAN_2026_11_15.md),
plan chính3.9. Chưa bật web hay đóng toàn bộ năng lực Agent từ việc sửa toolbar.

## Sửa Response15/11 Theo Phản Hồi

Thay thế giới hạn toolbar/assignment trong snapshot trước: bỏ Markdown hr và
khối "Theo phân công", giữ ledger/điều phối backend. Trưởng nhóm và mọi thành
viên dùng CompletedAnswerActions chung đủ copy/đọc/Sổ tay/like/dislike/report/pin.
Ẩn toàn bộ toolbar khi pending, local streaming, lỗi/hủy hoặc chưa có nội dung
đã lưu. Feedback dùng apiClient có auth/refresh. Pin và feedback peer truyền
parent Message + source_exchange_id, server tự xác định đúng tác giả/nội dung.
Chi tiết và receipt: [response actions](../../agent-build-2026-11-13/RESPONSE_ACTIONS_2026_11_15.md).

## Cập Nhật15/11: Response Và Nhóm Làm Việc

Chat/Agent/member dùng chung body không khung nổi, MessageContent và core
AnswerActions (copy/speech/explicit notebook). Chỉ final persisted Message có
feedback/pin contract, không lấy parent ID để giả feedback của peer. Reply có
public assignment và badge trưởng nhóm theo coordinator đã lưu. Inline code nhẹ,
heading nhỏ hơn; code block thật vẫn giữ syntax/scroll, tên liền100 ký tự không
tràn mobile320. GroupThinking dùng activity root thật và cursor replay, không
đếm waiting_peer, không giả concurrency; terminal/lỗi/đổi scope clear trạng thái.

Plan3.8/PARITY-01..02, report `docs/agent-build-2026-11-13/TEAM_CONTEXT_2026_11_15.md`.
FE155 unit/typecheck/lint/build; browser team19/Chat12/group34/lifecycle23/
Notebook36 đạt với synthetic/API doubles. FE cuối đã lên5173, giữ rollback;
không sửa Auth/Login/.env/cổng/dependency. Không suy live model quality hoặc mọi
Chat/Agent tool parity từ các gate này.

Ngày: 02/11/2026. Phạm vi triển khai: `fe/` chạy song song với `frontend/`.
Tài liệu ghi các thay đổi từ lúc tạo FE mới đến lần chuyển Sổ tay/Studio,
không phải chứng nhận toàn bộ backend hoặc kết quả nghiên cứu đã đạt.

**Điều chỉnh mới nhất:** soạn ghi chú trực tiếp trên trang trắng dùng BlockNote
như DeepTutor; không còn modal soạn thảo hoặc tab kết quả trong Sổ tay.
Studio chia 50/50, cuộn độc lập. Mục 8 bổ sung quyết định và receipt mới;
ma trận 70 checks ở mục 6 là snapshot trước điều chỉnh này.

## 1. Quyết định giao diện

| Trước | Sau | Cách giữ chức năng |
|---|---|---|
| Tổng quan là trang điều hướng chính | Mở ứng dụng tại Chat | Hoạt động và thống kê chuyển vào tab phụ của Tiến độ |
| Sidebar có sáu mục học tập | Hội thoại, Kho học liệu, Sổ tay, Tiến độ | Cấu hình AI, Cài đặt và Quản trị vẫn có nhóm tiện ích |
| Memori và ghi chú chung một trang | Sổ tay chỉ ghi chú; Memori trong Cài đặt → Bộ nhớ | Giữ API phân biệt `study` và `memory`, duyệt ứng viên, sửa/xóa, đồ thị Memori |
| Xưởng học tập ba cột | Studio gọn bên phải Chat, mobile dùng drawer | Giữ 16 tác vụ, biểu mẫu riêng theo tác vụ và API tạo run |
| Kết quả nằm ở cột quản lý riêng | Danh sách kết quả phía dưới lưới tác vụ | Giữ tiến trình, thử lại, hủy, xóa, chọn nhiều và mở kết quả |
| Xem kết quả qua modal trong trang Xưởng | Inline trong nửa dưới Studio; xem lại tại Chat | Giữ bộ xem/practice/player/export hiện có |

Sổ tay không đồng nghĩa bộ nhớ dài hạn. Ghi chú người dùng được ghi với
`memory_type=study`, `source_type=study_note`. Ứng viên Memori chưa duyệt không
được biến thành ghi chú hoặc tự động được phê duyệt bởi thay đổi giao diện.

## 2. Nền FE song song đã tạo

- Tạo `fe/` với dependency/lockfile riêng từ các business view hiện có;
  không đổi tên hoặc thay thế `frontend/`, không chép `.env`/key vào app mới.
- Workspace shell, nguồn học liệu có tìm kiếm/trạng thái/chọn nguồn, reader
  tài liệu gốc/đoạn trích và liên kết citation cạnh Chat.
- Giữ Chat mounted sau lần mở đầu khi chuyển route; giữ nháp, stream và
  các controls hội thoại/ảnh/model/voice/feedback/history/archive/search.
- Session-generation fence cho request/SSE; dọn private cache/store khi đổi
  principal; disk message cache theo user. Kiểm fixture không thay audit ACL.
- Port local 5174, Vite proxy API tới backend hiện có; Compose override riêng,
  không thay service frontend mặc định.
- Theo chấp thuận riêng của người dùng, thêm đúng hai origin localhost và
  127.0.0.1:5174 vào `server/.env`, recreate backend từ image hiện có.
  Không đổi key/rebuild worker. Google consent thật chưa được kiểm thử ở FE này.

Receipt shell đầu có 83 unit tests/53 browser checks; đó là snapshot trước đợt
Sổ tay/Studio. Xem [hồ sơ shell đầu](FE_WORKSPACE_IMPLEMENTATION_2026_11_02.md).

## 3. Source Sổ tay kế thừa DeepTutor

Upstream được đọc tại commit `f7aed0744c36c5afef16a4261c31ebee1208cac2`.

| File TheDocAI | Nguồn và thay đổi |
|---|---|
| `fe/src/components/notebook/NotebookRecordActions.tsx` | Copy source menu của DeepTutor; thay i18n, tooltip, color tokens và giữ trigger dễ tiếp cận |
| `NotebookNotes.tsx` | Chuyển bố cục console/record/editor sang API ghi chú TheDocAI; không dùng lại persistence của DeepTutor |
| `upstreamAdapter.tsx` | Adapter dịch VI/EN và tooltip cho module đã port |
| `fe/third-party/DeepTutor/` | Apache-2.0 LICENSE đầy đủ, đường dẫn upstream, commit, phạm vi sửa |

Không chép Next.js, tài khoản, dữ liệu cá nhân, logo hay toàn bộ backend
DeepTutor. API TheDocAI chưa có collection/folder như DeepTutor, vì vậy không
hiện nút move/copy giữa các thư mục chưa hoạt động.

### Sổ tay mới

- Danh sách ghi chú gọn, mở rộng nội dung Markdown; menu thao tác lấy từ source
  DeepTutor. Không còn form thêm sự kiện/đồ thị cố định chiếm toàn trang.
- Tạo/sửa trực tiếp trên trang trắng bằng BlockNote; có nguồn Markdown và xác
  nhận bỏ thay đổi khi quay lại danh sách. Không tự ghi lại source chỉ vì mở trang.
- Giữ độ quan trọng, ghim, xóa một/nhiều, tìm trong các ghi chú đã tải và xuất
  các ghi chú đang hiển thị ra Markdown. Tải thêm theo trang 50 mục.
- Notes query có user/workspace/type scope; mutation dùng client đã fence session.
- Studio đọc lại artifact/quiz/deck/run bền vững từ server, không phụ thuộc lịch
  sử component Chat. Tab Sản phẩm từng có trong Sổ tay đã được bỏ theo yêu cầu.

Ghi chú hiện không có field title độc lập: dòng đầu nội dung là tiêu đề hiển thị.
Tìm kiếm trên những ghi chú đã tải không được mô tả là tìm toàn bộ kho.

## 4. Studio trong Chat

Lưới tác vụ dùng biểu tượng và nhãn ngắn; không giữ thẻ mô tả/form ba cột cũ.
Các ID được giữ nguyên:

`summary`, `study_guide`, `key_concepts`, `faq`, `quiz`, `flashcards`,
`compare_sources`, `mind_map`, `audio_script`, `mock_exam`, `study_plan`,
`annotated_reading`, `canvas_board`, `case_study`, `exam_outline`, `five_min_lesson`.

- Nút Tạo trên Chat và menu dấu cộng mở Studio. Desktop là cột hẹp bên phải;
  mobile là Sheet có quản lý focus, không đẩy composer khỏi viewport.
- Bấm tác vụ mới mở cấu hình: nguồn, model, ngôn ngữ và các tham số liên quan;
  hướng dẫn AI/nội dung thủ công nằm trong phần thu gọn.
- Khi mở từ Chat, snapshot nguồn đã chọn sau giao với category và model đang
  chọn; snapshot chỉ được dùng khi cùng workspace. Chọn rỗng không tự thành all.
- Model thủ công thiếu/không khả dụng vẫn báo không khả dụng, không âm thầm
  đổi thành Auto. Tạo run giữ idempotency key, giới hạn nguồn và validation cũ.
- Danh sách kết quả nằm dưới lưới tác vụ; viewer inline giữ hành động lưu Sổ tay,
  học/luyện tập, grading, progress và export từ controller hiện có.
- Đổi workspace remount phần có dữ liệu riêng; callback sau unmount không
  publish sang workspace mới. Rời Chat không hủy run Celery trên server.

Tạo từ biểu mẫu Studio vẫn dùng `/study/runs`; không giả tạo một message Chat
đã lưu và không tự thêm field hội thoại chưa có trong schema endpoint này.
Tác vụ tạo bằng document tool trong Chat tiếp tục có thẻ run trong message như
trước. Cả hai cách cùng tìm lại được kết quả qua danh sách run/sản phẩm.

## 5. URL tương thích và phần không bị thay đổi

| URL cũ | Đích trong `fe/` |
|---|---|
| `/` | `/chat` |
| `/dashboard` | `/analytics?section=overview` |
| `/transformations?tab=...&run=...` | `/chat?study=1&tab=...&run=...` |
| `/memory` | `/settings?section=memory`; preference study cũ chuyển `/notebook` |
| `/notebook` | Ghi chú |
| `/notebook?section=products` | Redirect Studio, giữ action/run; không render kết quả trong Sổ tay |
| `/users` | Vẫn yêu cầu admin; user thường về Chat |

Không sửa pipeline Send/Edit, quality/citation gate, approval policy, upload,
retrieval, Auto router, worker hoặc migration database trong đợt bố trí UI này.
Backend chỉ giữ Chat kết hợp; không phục hồi hai mode đã gỡ.

## 6. Kiểm chứng

| Lệnh/phép kiểm | Kết quả đợt Sổ tay/Studio | Phạm vi |
|---|---|---|
| `npm test` | **87 pass**, 0 fail/skip | Utility, nguồn, route target, session và scoped Study snapshot |
| `npm run test:parity` | PASS, 11 route API sets, 16 Study types | Kiểm API action gốc vẫn có, destination mới và renderer giữ lại; không thay E2E |
| `npm run lint` | PASS | ESLint hiện có, không cảnh báo |
| `npm run typecheck` | PASS | App và Node configs |
| `npm run build` | PASS, 3999 modules | Build production local, không phải deployed image |
| `npm run test:browser` | **70/70 checks**, 0 uncaught error, 0 unhandled request | Chromium với API/SSE doubles; hash source trước/sau không đổi |
| Documentation maintenance tests | 14 pass | Công cụ tài liệu, không phải chức năng ứng dụng |
| URL local | HTTP 200 | FE mới vẫn phục vụ ở cổng 5174 |

[Receipt cuối](evidence/2026-11-02/fe-studio-notebook/result.json) lưu từng
assertion và source hash. Ảnh fixture:
[Studio desktop](evidence/2026-11-02/fe-studio-notebook/studio-desktop.png),
[Studio mobile](evidence/2026-11-02/fe-studio-notebook/studio-mobile.png),
[Sổ tay desktop](evidence/2026-11-02/fe-studio-notebook/notebook-desktop.png),
[Sổ tay mobile](evidence/2026-11-02/fe-studio-notebook/notebook-mobile.png).

Suite đã mở cấu hình của cả 16 tác vụ, kiểm nguồn rỗng không tạo run, nguồn
đã chọn và idempotency đi đúng payload, model thủ công không đổi, kết quả dưới
lưới tác vụ, CRUD/ghim ghi chú, xác nhận bỏ nháp, redirect cũ, quản lý Memori
trong Settings, route mobile/tablet và session fence. Việc mở cấu hình không
đồng nghĩa sinh thành công 16 artifact bằng AI thật.

Các receipt lỗi trung gian trong `fe/test-results/` được giữ. Có lỗi harness
bấm khi layout/portal đóng chưa hoàn tất; runner cuối đợi DOM/animation xong,
không bỏ assertion và không chuyển lỗi provider thành kết quả đạt.

Browser harness dùng Chromium thật nhưng API/SSE và mutation đều là fixtures
in-memory, chặn request không khai báo. Nó không gọi provider/worker, không sửa
tài khoản thật, không chứng nhận chất lượng AI hoặc xuất MP4/MP3 thật.

Catalog check cuối kiểm 1579 liên kết: không có contract error
hoặc missing local evidence. Còn một PDF gốc research đang thiếu ngoài phạm vi
FE (`docs/research/52300082_52300065_52300038.pdf`); không tạo file giả hoặc xóa
liên kết để báo tài liệu toàn repo đã đạt.

## 7. Các giới hạn cần tiếp tục nghiệm thu

1. Chạy Google consent, upload và 16 generation/export thật với môi trường có
   quyền/quota; không suy ra từ nút xuất hiện hoặc source parity.
2. Kiểm quy mô lớn, lỗi mạng khi đang tạo/sửa, thu hồi membership và race DB
   bằng bộ backend/live acceptance riêng.
3. Collection/folder của DeepTutor cần thiết kế schema/API/migration/ACL trước
   khi bổ sung UI; hiện chưa tuyên bố có chức năng đó.
4. Không bổ sung công tắc tắt toàn bộ Memori nếu server chưa có contract;
   không biến toggle client-only thành cam kết ngừng ghi nhớ phía server.
5. Hai cây FE có thể drift; business contract đổi phải review cả hai. Đây
   không phải hoàn thành mọi phase F0-F7/Supervisor/durable handoff.

## 8. Trang trắng và Studio cuộn độc lập

Đối chiếu đúng `DeepTutor/web/features/notes/components/NoteEditor.tsx` và
`NoteWorkspace.tsx`: trình soạn thảo là BlockNote, không phải console Favorites.
TheDocAI pin cùng core/react 0.56.0, dùng raw view và schema giới hạn: đoạn văn,
heading, danh sách, checklist, quote, code; toolbar đậm/nghiêng/gạch ngang/code,
undo/redo. Không kéo Next.js hoặc toàn bộ contract notes của DeepTutor vào app.

Trang ghi chú có nút quay lại, trạng thái chưa lưu/đang lưu, nút Lưu và nguồn
Markdown. Không autosave, không công bố đã hỗ trợ media/custom block/AI thread.
API hiện chỉ lưu Markdown; xuất BlockNote sang Markdown không bảo toàn mọi dạng
rich block theo [tài liệu BlockNote](https://www.blocknotejs.org/docs/features/export/markdown).
Vì vậy schema và toolbar bị giới hạn; source gốc được giữ nguyên khi chỉ mở
editor, và vẫn có chế độ nguồn cho nội dung cần chỉnh nguyên Markdown.

Studio dùng hai grid tracks `minmax(0,1fr)` có chiều cao bằng nhau. Vùng trên
cuộn lưới 16 tác vụ; vùng dưới có header cố định và cuộn kết quả/viewer riêng.
Không cuộn cả dock, không tạo hàng thứ ba khi mở viewer. Mobile dùng cùng bố
cục trong Sheet. Kết quả không bị xóa khỏi server khi bỏ tab khỏi Sổ tay.

Vite pre-bundle editor để tránh reload khi mở lazy dependency lần đầu, và tách
chunk editor khỏi phần chung. Bộ kiểm thử bổ sung thực thi cả hai thanh cuộn,
kiểm chiều cao 50/50, trang trắng không phải dialog và absence của panel kết quả
trên route ghi chú.

### Kết quả đợt trang trắng

- **87/87 unit tests**; parity 11 route API sets/16 loại Study, lint và typecheck
  đều đạt. Build production đạt 4071 modules; vẫn có cảnh báo kích thước chunk
  của thư viện editor/vendor, không phải build không có cảnh báo.
- **77/77 browser checks**, 0 uncaught error, 0 unexpected API request; source
  hash trước/sau không đổi. Có kiểm định dạng đậm lưu đúng Markdown, soạn trên
  trang không phải dialog, sửa qua chế độ nguồn, mobile editor vừa viewport,
  split 50/50 và cuộn hai vùng riêng với 25 run fixture.
- Kiểm sửa qua nguồn Markdown tách biệt với nhập/định dạng rich text: không
  mặc định coi Ctrl+A trong một block tương đương chọn toàn bộ tài liệu.
- Cảnh báo reload do lazy dependency lần đầu được xử lý bằng pre-bundle Vite.
  Assertion cuộn dùng scrollTop thực sau khi browser clamp, vẫn bắt buộc hai
  vùng thực sự cuộn và không làm thay đổi vùng còn lại.

[Receipt trang trắng](evidence/2026-11-02/fe-note-page/result.json),
[editor desktop](evidence/2026-11-02/fe-note-page/note-editor-desktop.png),
[editor mobile](evidence/2026-11-02/fe-note-page/note-editor-mobile.png),
[Studio chia đôi](evidence/2026-11-02/fe-note-page/studio-desktop.png).
Các lượt lỗi trung gian vẫn giữ trong `fe/test-results/`; không xóa receipt
shell hoặc Studio cũ. API/SSE/mutation trong browser tiếp tục là doubles;
không có kết quả mới về Google consent, provider, worker hoặc export media thật.

## 9. Sửa cấu hình tác vụ, tải từng kết quả và tab giữa

Lượt tiếp theo xử lý lỗi UI khi bấm tác vụ: config trước dùng `Content` thô của
Radix mà không có Portal/Overlay/định vị. Các lượt mở/đóng trước đó chưa kiểm
geometry nên không phát hiện lỗi bố cục này. Config mới dùng `DialogContent` của
UI kit, giới hạn chiều rộng/chiều cao theo viewport, có nền phủ, nút đóng và Escape.
Không thay controller tạo run, source snapshot, model hay contract backend.

- Khung Studio có viền đầy đủ, bo góc 8px, vẫn chia hai nửa cuộn độc lập.
- Kết quả hoàn tất có nút tải ngay trên từng dòng. Tái sử dụng export/progress
  hiện có: artifact qua endpoint export/download; quiz và flashcard xuất JSON.
  Run pending/failed không được coi là artifact tải được.
- Bấm kết quả mở tab ở vùng giữa, cùng hàng với Hội thoại; hỗ trợ nhiều kết quả,
  đóng từng tab và phím mũi tên/Home/End. Đóng tab không xóa sản phẩm trên server.
  Tab Hội thoại giữ Chat mounted, không mất nháp/stream khi xem sản phẩm.
- Quiz/flashcard và ArtifactViewer gốc tiếp tục chạy từ controller Study, không
  viết lại bằng nội dung giả hoặc chỉ hiển thị Markdown cho mọi loại kết quả.
- Dưới 1100px, Studio dùng Sheet thay vì che lên vùng giữa. Controller đứng ngoài
  Sheet và portal danh sách vào trong: mở kết quả đóng drawer nhưng không hủy tab
  hoặc đáp án quiz; nút Studio trên thanh tab mở drawer lại.
- Tab kết quả là state của phiên Studio hiện tại, không phải persistence tab
  trên server. Đóng toàn bộ Studio, rời route hoặc đổi workspace sẽ tháo controller;
  sản phẩm đã lưu vẫn còn và có thể mở lại. Không tuyên bố phục hồi mọi UI draft.

Harness bổ sung kiểm geometry cả 16 config, mở/đóng nhiều tab, phím điều hướng,
đổi kích thước và drawer, đồng thời nhận file download fixture trên đĩa. Thiết lập
download của Chrome phải áp dụng đúng browser context cô lập; lượt thiếu context
được giữ là lỗi harness, không coi toast thành bằng chứng file đã tải.

### Kiểm chứng tab kết quả

- Browser **93/93 checks**, 0 uncaught error, 0 unexpected API request, hash source
  trước/sau không đổi; có kiểm file Markdown và hai file JSON thực sự được Chrome
  tải xuống từ fixture, không chỉ kiểm toast.
- Kiểm geometry config desktop/mobile, 16 loại cấu hình, hai vùng cuộn độc lập,
  nhiều tab/đóng tab cuối/quay lại Hội thoại, phím điều hướng, giữ nháp khi đổi tab
  và resize, tablet không bị Studio che, mobile đóng/mở drawer vẫn giữ tab.
- `npm test`: **87/87**; `npm run test:parity`: 11 route API sets/16 Study types.
  Typecheck và lint đều PASS; build production PASS với 4071 modules. Build còn
  cảnh báo chunk editor/vendor trên 500 kB và thời gian callback của bundler;
  không coi đây là build không cảnh báo hoặc bản deploy đã được thay thế.

[Receipt mới](evidence/2026-11-02/fe-studio-tabs/result.json),
[cấu hình desktop](evidence/2026-11-02/fe-studio-tabs/studio-config-desktop.png),
[cấu hình mobile](evidence/2026-11-02/fe-studio-tabs/studio-config-mobile.png),
[tab kết quả desktop](evidence/2026-11-02/fe-studio-tabs/studio-result-desktop.png),
[tab kết quả mobile](evidence/2026-11-02/fe-studio-tabs/studio-result-mobile.png).
Các receipt 70/77 checks ở trên là snapshot lịch sử; không dùng chúng chứng minh
dialog cũ đã có geometry đúng. API/worker/provider/export media thật không được
gọi trong lượt browser này; `frontend/` và deployment mặc định không bị thay.

## 10. Nút cộng, sáu chấm và menu chèn block của Sổ tay

Đối chiếu lại `DeepTutor/web/features/notes/components/NoteEditor.tsx` (Handles)
và `NoteInsertMenu.tsx`. Trước đây raw view tắt side/slash menu mà chưa đăng ký
controller thay thế; toolbar phía trên không tương đương trải nghiệm trong ảnh.
Đợt này thêm `SideMenuController` và `SuggestionMenuController` tùy biến, giữ
schema Markdown hiện có thay vì nhập toàn bộ custom block/API của DeepTutor.

- Nút `+` tại dòng thêm khối sau dòng hiện tại (Alt thêm trước), tận dụng dòng
  trống nếu có, rồi mở cùng menu chèn với phím `/`.
- Menu chèn có tên/icon block, bộ lọc gõ trực tiếp tại con trỏ và preview desktop;
  hỗ trợ tiếng Việt có/không dấu và tên/alias tiếng Anh, Enter/mũi tên/Escape.
  Chỉ có paragraph, heading 1-3, bullet/numbered/checklist, quote và code.
- Sáu chấm mở menu di chuyển lên/xuống, nhân bản và xóa khối. Nhân bản cấp ID mới
  đệ quy cho cả block con; tay nắm nối với native drag lifecycle của BlockNote.
- Mobile dành lề cho hai nút, menu thu về một cột; không tạo panel preview che
  nội dung. Luồng lưu vẫn là study-note Markdown, không thêm DB block JSON.
- Không thêm Ask Dito, upload/media, Favorites hay nguồn tham chiếu chỉ để giống
  ảnh: các mục đó cần contract thực thi/lưu trữ/ACL riêng. Giữ attribution Apache
  trong `fe/third-party/DeepTutor`, không sao chép Next.js hoặc tài khoản repo mẫu.

Kiểm chứng của đợt này được ghi riêng sau khi chạy, không dùng lại receipt 93 ca
của tab Studio để tuyên bố các thao tác block đã được kiểm tra.

Lượt thử đầu phát hiện side-menu renderer inline bị đổi identity mỗi lần selection
cập nhật, làm menu sáu chấm remount và đóng ngay. Renderer đã được giữ ổn định bằng
`useCallback`; receipt thất bại được giữ lại, không bỏ ca mở menu để lấy kết quả đạt.
Khi xóa block đang mở menu, phải unfreeze trước mutation và giải phóng khi block
không còn tồn tại, để dòng tiếp theo vẫn hiện tay nắm. Một lượt khác dừng do
harness dùng chuỗi phím `Control+End` không được Puppeteer hỗ trợ; runner đã đổi
sang key-down/End/key-up, không thay assertion của chức năng `/`.

### Kiểm chứng menu block

- `npm run test:browser`: **106/106 checks**, 0 uncaught error, 0 unexpected API
  request, hash source trước/sau không đổi. Kiểm nút cộng/sáu chấm, 9 mục chèn,
  lọc không dấu, Enter chèn heading, nhân bản ID khác nhau, xóa đúng block, menu
  hoạt động lại sau xóa, di chuyển lên, `/`, Escape và lưu Markdown.
- Mobile kiểm lề hai nút và menu nằm trong viewport. Ảnh được chụp sau khi hiệu
  ứng mở hoàn tất; các ca Chat/Studio/Notebook trước đó vẫn chạy trong cùng suite.
- `npm test`: **87/87**; parity: **11 route API sets, 16 Study types**; lint và
  typecheck PASS. Build PASS **4075 modules**; vẫn còn cảnh báo chunk thư viện
  editor/vendor >500 kB và callback timing của bundler.
- **14/14** test công cụ tài liệu PASS. Catalog còn thiếu PDF research gốc đã
  nêu ở các đợt trước, không có contract error hoặc missing local evidence.

[Receipt menu block](evidence/2026-11-02/fe-note-blocks/result.json),
[menu chèn desktop](evidence/2026-11-02/fe-note-blocks/note-insert-desktop.png),
[menu chèn mobile](evidence/2026-11-02/fe-note-blocks/note-insert-mobile.png),
[menu sáu chấm](evidence/2026-11-02/fe-note-blocks/note-block-menu-desktop.png).
Đây là browser thật với API fixtures, không gọi provider hoặc ghi tài khoản thật.
Kéo thả nối API native của BlockNote nhưng chưa có ca kéo bằng pointer xuyên
thiết bị trong suite này; di chuyển bằng menu đã được kiểm. Không coi 106 ca là
nghiệm thu toàn bộ chức năng DeepTutor hoặc backend của TheDocAI.

## 11. Port cụm UI Chat/Sổ tay và bỏ header toàn cục

Theo xác nhận tiếp theo của người dùng, chuyển các cụm presentation thực từ
DeepTutor sang `fe/`, thay vì chỉ đổi vài style trên khung cũ. Source tham khảo
vẫn là commit `f7aed0744c36c5afef16a4261c31ebee1208cac2`. Các thành phần đã được
nối vào app đang chạy, không phải trang demo hoặc thư viện chưa được sử dụng.

| Cụm mới trong `fe/src/components/deeptutor` | Source DeepTutor và trách nhiệm |
|---|---|
| `AppFrame.tsx` | `AppShell.tsx`: desktop sidebar/rail, thanh mobile 44px, drawer và slot nội dung/reader; thay Next.js bằng React Router/Radix |
| `ChatComposer.tsx` | `ChatComposer.tsx` và CSS module: textarea nhiều dòng, context/actions, send/stop; nhận hành động thật từ Chat TheDocAI |
| `NoteDocument.tsx` | `NoteWorkspace.tsx` / `NotePageHead.tsx`: tiêu đề tự giãn chiều cao, bề rộng trang và body riêng |
| `workspace.module.css` | AppShell/modern SidebarShell, ChatWorkspace/Composer, notes.css/note-workspace.css; nối vào token sáng/tối hiện hữu |

Ngoài ra, `Toast.tsx` lấy cách tổ chức viewport nhỏ ở góc phải từ
`ToastViewport.tsx`, giữ queue và vòng đời thông báo TheDocAI. Attribution và
giấy phép Apache-2.0 được bổ sung trong `fe/third-party/DeepTutor/`.

### Bố cục và chữ

- Bỏ header tài khoản lớn trên desktop. Sidebar giữ workspace picker, tạo/quản
  lý workspace và thông báo; Cài đặt giữ ngôn ngữ, theme và đăng xuất. Mobile chỉ
  có thanh mở điều hướng và tên ứng dụng, không lặp toàn bộ account controls.
- Sidebar hiện đại rộng 272px, rail 60px; Chat giới hạn 960px, tiêu đề hội thoại
  Lora 17px. Composer có textarea Geist 15px, tự giãn 64–200px, bo góc 26px;
  Enter gửi, Shift+Enter xuống dòng, không gửi Enter khi đang composition.
- Sổ tay rộng 820px với lề desktop 54px, tiêu đề Lora 38px/600, mobile 30px;
  nội dung Geist 15px/1.75, heading nội dung 28/23/19px. Toolbar định dạng nằm
  trong popover nhỏ; các nút cộng/sáu chấm và slash menu vẫn dùng controller thật.
- Geist/Lora pin `@fontsource-variable/*` 5.3.0 và đóng gói WOFF2 local, bao gồm
  subset tiếng Việt. Bỏ import Google Fonts từ xa. Giấy phép font SIL OFL 1.1
  được giữ riêng trong `fe/third-party/fonts/`, không gộp vào Apache của UI.
- Không tuyên bố pixel-identical mọi trang DeepTutor: giữ brand TheDocAI, nguồn
  và công cụ gốc, HSL theme, letter-spacing bằng 0; lề mobile 60px dành chỗ cho
  hai tay nắm khối. Không nhập Next.js, account state, API, storage hoặc tính
  năng AI/media/reference chưa có contract tương ứng.

### Không đổi hợp đồng dữ liệu

ChatComposer chỉ nhận callback từ controller Chat; upload/voice/model/image,
Send/Edit/SSE và citation không được viết lại bằng API DeepTutor. Selector
model/nhóm được portal vào composer. Studio vẫn có 16 tác vụ và hai nửa cuộn
riêng; kết quả mở tab giữa, giữ viewer/practice/export cũ. Default workspace
được xác định ở WorkspaceContext, không phụ thuộc header có được mount không.

Sổ tay có trường tiêu đề riêng trên UI nhưng vẫn lưu một trường Markdown qua
study-note API. `splitNoteMarkdown` tách H1 đầu nếu có; `joinNoteMarkdown` giữ
nguyên source khi không sửa, giữ body khi chỉ đổi title và giữ dòng H1 khi chỉ
đổi body. Legacy không có H1 đầu vẫn là body, không tự tạo/xóa nội dung khi mở.
Không thêm migration hoặc tuyên bố hỗ trợ round-trip mọi loại rich block.

### Lỗi tìm được khi kiểm lại

Lượt đầu dừng ở thao tác tạo Study: toast cũ lớn ở giữa đáy màn hình che submit
cấu hình. Toast mới nhỏ ở góc phải, phần thân không nhận pointer; chỉ nút đóng
nhận click. Harness chờ request POST thực và kiểm `elementFromPoint` tại submit,
không chỉ kiểm dialog đóng hay toast thành công. Lượt kế tiếp bắt được tay nắm
mobile tràn 2px khi dùng lề 54px; đã dành lề 60px, đo lại còn cách mép trái 4px.
Các receipt thất bại `09-01-41.666Z` và `09-08-12.482Z` vẫn nằm trong
`fe/test-results/`; không đổi verdict hoặc xóa ca lỗi. Receipt headerless 114 ca
trước port là snapshot trung gian, không dùng thay kết quả của cụm UI mới.

### Kết quả kiểm chứng

- **125/125 browser checks**, 0 uncaught error và 0 unexpected API request;
  source hash trước/sau giống nhau. Receipt cuối: `workspace-2026-11-02T09-19-35.669Z`.
  Có đo font đã load, sidebar/Chat/note geometry, sáng/tối, đổi VI/EN trong Cài
  đặt, note title/body mở lại riêng và source Markdown không đổi chỉ vì mở editor.
  Ca bổ sung nhập tiêu đề dài ở 1440px rồi thu về 390px mà không gõ thêm; title
  dùng ResizeObserver và font-ready để tự giãn, không cắt chữ. Snapshot 124 ca
  `workspace-2026-11-02T09-11-25.154Z` được giữ riêng trong `fe-deeptutor-ui`.
- Bộ hồi quy vẫn thực hiện Send/Edit-error không trộn nhánh, nguồn rỗng không
  gửi/tạo run, 16 cấu hình, download file fixture, tab kết quả/drawer/resize,
  soạn thảo/định dạng/plus/grip/slash, admin guard và session-change fencing.
  Chat kiểm 360/390/768/1024/1920px; các trang còn lại kiểm 390/1024px.
- **92/92 unit tests**, gồm 5 ca title/Markdown mới; parity đạt **11 route API
  sets, 16 Study types**. Typecheck, lint và build production đạt, build biến đổi
  **3689 modules**. Vẫn có cảnh báo chunk editor/vendor >500kB và callback timing
  của bundler, không tăng ngưỡng để che cảnh báo.
- `npm audit --omit=dev`: không advisory tại lượt kiểm; audit toàn dependency
  còn **14 moderate**, không high/critical, thuộc tooling ESLint/glob/sucrase.
  Không tự cập nhật major toolchain hoặc suy ra không còn mọi rủi ro phụ thuộc.
- Công cụ tài liệu: **14/14 tests** đạt; catalog cuối kiểm 1676 liên kết,
  không có contract error hoặc missing local evidence.
  Gate toàn docs vẫn chưa xanh vì thiếu PDF research gốc
  `docs/research/52300082_52300065_52300038.pdf`, đã được báo ở các lượt trước.
  Không xóa tham chiếu hoặc tạo PDF giả để ép audit đạt.

[Receipt UI cuối](evidence/2026-11-02/fe-deeptutor-ui-responsive/result.json),
[Chat desktop](evidence/2026-11-02/fe-deeptutor-ui-responsive/chat-desktop.png),
[Chat sáng/tối](evidence/2026-11-02/fe-deeptutor-ui-responsive/chat-dark-desktop.png),
[Chat mobile](evidence/2026-11-02/fe-deeptutor-ui-responsive/chat-mobile.png),
[trang ghi chú](evidence/2026-11-02/fe-deeptutor-ui-responsive/note-editor-desktop.png),
[menu block desktop](evidence/2026-11-02/fe-deeptutor-ui-responsive/note-insert-desktop.png),
[menu block mobile](evidence/2026-11-02/fe-deeptutor-ui-responsive/note-insert-mobile.png).

Đây là Chrome thật với API/SSE/mutation doubles trong bộ nhớ và dữ liệu tổng hợp;
không gọi tài khoản CloudCode/BYOK, Google consent, worker hoặc xuất media thật.
Không thay `frontend/`, default Compose deployment hoặc key/cấu hình backend
trong đợt port UI này. App tiếp tục chạy local ở `http://127.0.0.1:5174`.

## 12. Thống nhất giao diện mới, bỏ phần trình bày cũ còn trộn

Theo yêu cầu tiếp theo ngày 02/11, chỉnh trực tiếp `fe/`, không dựng thêm một
app hoặc quay về shell cũ. Đây là phần trình bày, chưa thực hiện Agent Manager,
membership, Agent-to-Agent hoặc Research trong plan triển khai.

- Gom token sáng/tối về `src/index.css`, gồm foreground của card/popover/input;
  bỏ bộ token ghi đè và nền nâu/cam trong workspace CSS. Bỏ rule ép mọi chữ
  muted thành đậm. Portal dùng cùng màu với main view, không còn hai palette.
- ChatComposer chỉ còn một bề mặt 16px, nguồn/model nằm bên trong; bỏ lớp khung
  thứ hai và nút mở model trùng ở header. Không đổi Send/Edit, model policy,
  lựa chọn nguồn, voice/image hoặc transport. Header Chat có separator rõ.
- Workspace selector có màu chữ đúng; notification đặt trong hàng flex thật,
  không absolute lên hàng điều hướng. Giữ timeline mới và các thao tác tìm/sort.
- Studio và center result là band toàn chiều cao, không còn thẻ ngoài bo góc;
  giữ 16 action, hai nửa cuộn độc lập, configuration dialog và result tabs.
- Kho học liệu dùng category rail nhẹ; Cài đặt và các cột cấu hình AI dùng
  section phẳng. Tiến độ dùng cùng token và border, không đổi phép tính số liệu.
- Đăng nhập bỏ nền gradient/khối quảng bá hai cột và thẻ nổi; giữ form gọn một
  cột, Google, registration, OTP reset, validation và hành vi auth hiện có.
  Register/reset dùng token chung, không còn nút gradient tím riêng.
- Parity AIConfig bỏ qua **chỉ giá trị className chuỗi tĩnh** qua TypeScript AST;
  handlers, biểu thức, JSX structure và business code vẫn so sánh. Có negative
  control đổi handler không được coi bằng nhau; ba renderer/business view còn
  lại vẫn kiểm nguyên văn. Không bỏ parity chỉ để sửa style.

Các lần browser trước/sau được giữ trong `fe/test-results/`. Lượt trước sửa
`workspace-2026-11-02T09-49-21.421Z` bắt được title Chat 15px do rule cũ ghi đè
component 14px và dừng ở drawer mobile. Lượt sau sửa
`workspace-2026-11-02T09-58-03.618Z` đạt các kiểm trình bày/logic đã chạy nhưng
script vẫn chưa hoàn tất do click tab nguồn trong lúc drawer đang animation.
Không gọi hai lượt này đã đạt toàn bộ; lượt kiểm cuối và giới hạn ghi tiếp dưới.

### Kiểm sau chỉnh sửa

| Kiểm | Kết quả |
|---|---|
| Unit | **92/92 đạt**, không skip/fail |
| Parity | **11 route API sets, 16 Study types**; AIConfig chỉ khác className tĩnh |
| Typecheck/lint | Đạt |
| Production build | Đạt, **3690 modules**; còn warning vendor/editor chunk >500 kB và bundler timing |
| Browser cuối | **138/138 đạt**, không uncaught error hoặc API request ngoài fixture; source hash trước/sau trùng |
| Công cụ tài liệu | **14/14 đạt**; không phải test Agent/runtime |

Receipt cuối: `workspace-2026-11-02T10-03-31.166Z`. Bản 136 kiểm trước đó đã đạt
nhưng screenshot Studio reopen chụp trong animation; bản cuối chờ drawer đứng
yên, kiểm lại đúng toàn chiều rộng và thêm ảnh login 390px. Đây là chỉnh harness,
không dùng ảnh animation làm bằng chứng layout hoàn chỉnh hoặc sửa sản phẩm để
khớp thời điểm script. Giữ các receipt trước để truy nguyên.

[Receipt và hash cuối](evidence/2026-11-02/fe-visual-consolidation/result.json),
[baseline lỗi](evidence/2026-11-02/fe-visual-consolidation/baseline-failed.json),
[lượt trung gian lỗi](evidence/2026-11-02/fe-visual-consolidation/intermediate-failed.json).
Ảnh đã xem: [Chat desktop](evidence/2026-11-02/fe-visual-consolidation/chat-desktop.png),
[Chat tối](evidence/2026-11-02/fe-visual-consolidation/chat-dark-desktop.png),
[Chat mobile](evidence/2026-11-02/fe-visual-consolidation/chat-mobile.png),
[Studio mobile](evidence/2026-11-02/fe-visual-consolidation/studio-mobile.png),
[Cài đặt](evidence/2026-11-02/fe-visual-consolidation/settings-desktop.png),
[Kho học liệu](evidence/2026-11-02/fe-visual-consolidation/knowledge-desktop.png),
[Đăng nhập](evidence/2026-11-02/fe-visual-consolidation/login-desktop.png).

Browser dùng API/SSE/mutation doubles có nhãn, không kiểm consent Google,
nhận email, worker/generation hoặc benchmark thật. Giữ cả API action và business
handlers không đồng nghĩa mọi modal/state/route đã thiết kế lại hoặc nghiệm thu
đầy đủ. Lượt này không thêm Agent cấu hình từ DB, @mention thực thi hoặc peer
dialogue; các BUILD tương ứng vẫn trống. Không đổi `frontend/`, backend, database,
dependency/lockfile, `.env` hoặc Docker. FE dev server trả HTTP 200 tại
`http://127.0.0.1:5174`; đó không phải deploy production.

## 13. Thiết kế lại trang Tiến độ theo Learning Dashboard của DeepTutor

Thay dashboard chia nhiều khung bằng trang học tập trong `fe/`:

- **Tổng quan:** số liệu ghi nhận, bộ thẻ đến lịch ôn, bài kiểm tra/bộ thẻ đang
  học và hoạt động gần đây. Lọc theo loại, tìm theo tên và xem thêm có thao tác thật.
- **Ôn tập:** vùng thực hành rộng riêng; tái sử dụng nguyên LearningReviewPanel.
  Giữ đáp án khi chuyển các tab nội bộ; scope controller/cache theo người dùng
  và workspace. Bài làm vẫn gửi đáp án, thời gian và idempotency key cho server
  chấm; đánh dấu thẻ vẫn lưu qua API hiện tại, không chấm giả ở trang Tiến độ.
- **Hoạt động:** biểu đồ 7/30/90 ngày và nhật ký các bản ghi đã tải. Không bỏ
  bốn trên năm ngày khi xem 90 ngày như trước. Hội thoại mở đúng ID và workspace.
- Bỏ điểm tổng hợp trộn điểm bài làm, đánh dấu thẻ và mức sẵn sàng của tài liệu.
  Chưa có lượt làm bài hiện dấu gạch thay vì 0%; thẻ nhớ là do người dùng đánh dấu,
  không được gọi là ước lượng mastery. Lượt lỗi/ngày lỗi hoặc ở tương lai không
  được tính. Dùng earned/possible marks, không tin percentage cache sai.
- Lỗi một nguồn không làm biến mất cả trang; chỉ số liên quan hiện chưa biết,
  giữ các bộ bài đã tải được. Có loading/empty/no-match/retry, VI/EN và theme chung.
- Nêu rõ chỉ tải tối đa 50 hội thoại và 100 kết quả; hoạt động của hội thoại,
  kết quả và thẻ là lần cập nhật/ôn gần nhất, không phải toàn bộ phiên học.
  Không tạo reading progress khi backend chưa có dấu mốc đọc.
- Dashboard vận hành cũ vẫn truy cập ở `?section=overview`; không nhân đôi thanh
  tab cũ trên trang mới. `frontend/`, backend, API, database, `.env` và Docker
  không đổi. Chỉ thêm test vào script package; không đổi dependency/lockfile.

Tham khảo trực tiếp local DeepTutor: `web/components/learning/LearningDashboard.tsx`,
`web/lib/learning-dashboard.ts` và `web/app/(utility)/settings/progress/page.tsx`.
Attribution Apache-2.0 được cập nhật trong `fe/third-party/DeepTutor/README.md`.
Không port Next.js store, learning-index hay mastery model của upstream.

File chính: `fe/src/routes/Analytics.tsx`, `learningProgress.css`, `src/App.tsx`,
`src/lib/learningProgress.ts` và test, hai bản dịch, browser harness. Bỏ một rule
workspace CSS cũ can thiệp mọi section của trang Analytics. Đây không phải tiến
độ triển khai Agent động, benchmark hay nghiệm thu production.

### Kiểm sau thiết kế lại Tiến độ

- **98/98 unit tests**; thêm sáu ca attempts lỗi/rỗng, marks/percentage, lịch
  ôn và đủ 90 ngày không mất bản ghi. Parity đạt **11 route API sets/16 Study
  types**; LearningReviewPanel vẫn nguyên văn so với bản gốc.
- Typecheck/lint đạt. Production build đạt **3692 modules**, vẫn còn warning
  vendor/editor chunk >500 kB, không tăng ngưỡng để giấu cảnh báo.
- **164/164 browser checks**, gồm **26 ca Tiến độ mới**: chọn đúng quiz/deck,
  giữ đáp án giữa tab, gửi bài/đánh dấu thẻ với idempotency, số liệu cập nhật,
  mở hội thoại đúng ID, range popover, partial/empty/search, VI/EN/dark và
  390/768/1440px. Không uncaught error/unexpected request; hash source không đổi.
- Receipt cuối: `workspace-2026-11-02T10-30-50.367Z`. Giữ hai lượt chưa đạt:
  `10-26-39.447Z` đo màu khi transition chưa xong; `10-29-06.761Z` query selector
  ngay sau chuyển tab. Harness cuối chờ transition và view thực sự render;
  không xóa ca lỗi hay thay verdict của receipt cũ.
- Công cụ tài liệu **14/14 đạt**. Audit vẫn báo thiếu PDF gốc research
  `docs/research/52300082_52300065_52300038.pdf` như trước; không tạo bản giả.

[Receipt cuối](evidence/2026-11-02/fe-learning-progress/result.json),
[baseline chưa đạt](evidence/2026-11-02/fe-learning-progress/baseline-failed.json),
[lượt trung gian](evidence/2026-11-02/fe-learning-progress/intermediate-failed.json).
Ảnh đã xem: [Tổng quan desktop](evidence/2026-11-02/fe-learning-progress/learning-overview-desktop.png),
[mobile](evidence/2026-11-02/fe-learning-progress/learning-overview-mobile.png),
[ôn tập mobile](evidence/2026-11-02/fe-learning-progress/learning-practice-mobile.png),
[dark/English](evidence/2026-11-02/fe-learning-progress/learning-dark-english.png),
[lỗi một nguồn](evidence/2026-11-02/fe-learning-progress/learning-partial-desktop.png).

Đây là Chrome thật với dữ liệu/API doubles, không chứng minh live provider,
worker, learner decision hay hiệu quả nghiên cứu. Không tăng tick plan 644.
Server FE tiếp tục ở `http://127.0.0.1:5174/analytics` (HTTP 200).

## 14. Thanh tiêu đề gọn như Chat, bỏ hẳn Dashboard cũ trong FE mới

Theo ảnh tham khảo tiếp theo của người dùng, thay phần trình bày của mục 13:

- Tiêu đề một hàng cao **52px**, chữ thường **14px**, có icon và tên kho dạng
  breadcrumb như Chat. Làm mới/tạo bài dùng icon 30px có tên và tooltip, không
  còn tiêu đề lớn hai dòng hoặc nút tạo màu đặc. Chỉ vùng nội dung cuộn.
- Danh sách quiz/deck chuyển từ thẻ bo 8px sang **hàng phẳng**, đường phân cách,
  tên/loại/ngày bên trái và kết quả bên phải. Mobile xếp kết quả xuống dòng,
  không che chữ hoặc dùng card rộng. Phần ôn tập vẫn giữ controller/API hiện có.
- **Xóa `fe/src/routes/Dashboard.tsx`**, bỏ lazy import và nhánh render cũ.
  Thống kê nằm ở tab thứ tư của cùng Analytics: số liệu kho và các tác vụ gần
  nhất dạng danh sách phẳng. Không giữ một dashboard cũ ẩn sau đường dẫn khác.
- `/dashboard` và `?section=overview` vẫn mở được nhưng đi đến tab Thống kê mới.
  Giữ API overview/documents/conversations/quiz/deck/results/memory/runs; parity
  ánh xạ rõ các action Dashboard đã chuyển sang Analytics, không bỏ kiểm API.
  Bổ sung fixture artifact-summaries đúng endpoint thay vì generic empty response.
- Đây là thay đổi riêng `fe/`; không xóa Dashboard của `frontend/`, không đổi
  backend/API, dữ liệu, `.env`, dependency, Docker hoặc phạm vi Agent.

File chính: `fe/src/App.tsx`, `routes/Analytics.tsx`, `routes/learningProgress.css`,
`workspace.css`, bản dịch VI/EN và hai script kiểm parity/browser. Các snapshot
và receipt ở mục 13 vẫn được giữ nguyên như lịch sử trước thay đổi này.

**Kiểm chứng:** 98/98 unit tests; parity giữ 11 route API sets/16 loại Study;
lint/typecheck/build đạt (3691 modules, không còn chunk Dashboard). Build vẫn
cảnh báo chunk editor/vendor >500 kB. **171/171 browser checks** đạt với API
doubles, không uncaught error/unexpected request; hash source trước/sau trùng.
Đã đo toolbar 52px, chữ 14px, icon 30px, row radius 0, nội dung cuộn độc lập,
thống kê/tasks và `/dashboard` mở đúng UI mới; desktop/mobile và theme vẫn đạt.
Receipt: `workspace-2026-11-02T10-41-53.416Z`. Công cụ tài liệu 14/14 đạt.

[Receipt](evidence/2026-11-02/fe-learning-compact/result.json),
[giao diện gọn](evidence/2026-11-02/fe-learning-compact/learning-overview-desktop.png),
[thống kê mới](evidence/2026-11-02/fe-learning-compact/learning-statistics-desktop.png),
[mobile](evidence/2026-11-02/fe-learning-compact/learning-statistics-mobile.png),
[theme tối](evidence/2026-11-02/fe-learning-compact/learning-dark-english.png).
Không suy rộng các kiểm UI này thành kiểm live provider, worker hoặc Agent mới.

## 15. Chuyển quản lý hội thoại vào sidebar, Studio chỉ là panel Chat

- Bỏ mục Tác vụ khỏi điều hướng chính. Header Chat bật/tắt Studio; giữ controller,
  16 tác vụ, nguồn/model, result tabs và redirect bookmark `/transformations`.
- Xóa khối danh sách hội thoại cũ trong Chat cùng state/handler của UI này.
  Ba chấm trên từng hàng sidebar có ghim/bỏ ghim, ghi chú, lưu trữ/khôi phục,
  mở bong bóng và xóa có xác nhận. Có chọn nhiều/xóa nhóm; tiêu đề, thời gian,
  số tin (tooltip) và ghi chú vẫn giữ. Hàng đang stream không được archive/delete.
- `useConversationActions` xử lý mutation có khóa, kiểm session, scope workspace,
  reconcile active/archive cache và báo lỗi. Deselect/archive không xóa lịch sử;
  delete mới loại message cache. Ghi chú lỗi giữ editor để sửa/thử lại.
- Tệp học liệu, ảnh, bộ nhớ và tìm kiếm đa tầng nằm trên header, mở công cụ hiện
  có/nguồn đã cấp quyền. Chưa phải kho tệp hoặc memory riêng cho từng Agent.
  Archive có mục cơ bản trong Settings để xem/khôi phục; chưa port Settings đầy đủ.
- Bong bóng mở được trên Chat (trước bị điều kiện route che), kế thừa model từ
  snapshot workspace, giới hạn theo viewport. Archive/delete đóng widget liên quan.
- Ảnh **Manage workspaces** mới là yêu cầu làm sau, thêm vào mục 4 plan. Giữ
  workspace dialogs/quyền hiện có; không gọi lượt này đã xây trang quản lý mới
  hay Agent Manager. Không đổi `frontend/`, backend/API, `.env` hoặc Docker.

File chính: `ConversationTimeline.tsx`, `useConversationActions.ts`,
`WorkspaceShell.tsx`, `Chat.tsx`, `Settings.tsx`, `App.tsx`,
`FloatingChatBubble.tsx`, CSS module và scripts parity/browser. Parity kiểm rõ
pin/archive/note đã chuyển từ Chat sang hook, không bỏ kiểm các API action này.

**Kiểm chứng:** 98/98 unit tests, parity 11 route API sets/16 Study types,
lint/typecheck/build đạt (3692 modules; warning vendor/editor >500 kB còn nguyên).
**187/187 browser checks** với API doubles, không uncaught error hoặc unexpected
request; hash source trước/sau trùng. Có kiểm note lỗi/thử lại, pin, archive/restore,
bubble trên Chat/mobile, xóa hủy/xác nhận, bulk chỉ xóa mục chọn, header tools,
Studio toggle, menu mobile trong viewport và hồi quy Send/Edit/source/model.

Receipt cuối: `workspace-2026-11-02T11-09-34.924Z`. Giữ hai lượt chưa đạt:
`11-00-55.835Z` test tìm row menu khi sidebar vẫn đang ở tab nguồn;
`11-01-53.822Z` fixture chưa khai báo PUT conversation và POST memory recall.
Đã sửa harness theo API hiện có, không nới client contract hay đánh dấu hai lượt
này là PASS. Các lượt trung gian đạt và snapshot source đều giữ trong test-results.
Công cụ tài liệu 14/14 đạt; PDF research gốc thiếu từ trước vẫn là giới hạn audit.

[Receipt](evidence/2026-11-02/fe-chat-sidebar/result.json),
[baseline](evidence/2026-11-02/fe-chat-sidebar/baseline-failed.json),
[fixture chưa đủ](evidence/2026-11-02/fe-chat-sidebar/fixture-failed.json),
[menu desktop](evidence/2026-11-02/fe-chat-sidebar/conversation-menu-desktop.png),
[menu mobile](evidence/2026-11-02/fe-chat-sidebar/conversation-menu-mobile.png),
[Chat mobile](evidence/2026-11-02/fe-chat-sidebar/chat-mobile.png).
Đây là kiểm giao diện/API doubles, không phải chứng minh ACL server/live provider,
Agent collaboration hoặc nghiệm thu campaign 644. Không tích các BUILD còn TARGET.

## 16. Gộp chọn nguồn, đóng popover khi chuyển sang Kho

- Chat chỉ giữ bộ chọn **Nguồn** cạnh ô nhập; bỏ nút thư mục trên header và
  bộ chọn danh mục riêng. Danh mục vẫn dùng trong Kho học liệu, không xóa API
  hoặc dữ liệu phân loại. Mục 15 mô tả vị trí control trước lần gộp này.
- Send/Edit/Studio dùng chung selection của WorkspaceContext. Không giao nguồn
  với danh mục cũ trong session; không giữ nhánh tạo phản hồi giả khi danh mục
  rỗng. Chọn nguồn rỗng vẫn chặn gửi/tạo tác vụ, không tự mở rộng thành tất cả.
- Source popover có state điều khiển, chỉ mở ở route Chat. Link thêm/quản lý
  học liệu và link ở trạng thái rỗng đóng popover trước khi chuyển sang Kho.
  Đổi route/workspace đóng nguồn, menu cộng và model; quay lại không tự mở lại.
  Chat vẫn mounted để giữ bản nháp, lịch sử và kết quả đang mở.
- Parity ánh xạ getCategories sang Knowledge và getDocuments sang provider
  workspace; không bỏ kiểm chức năng phân loại hoặc tải nguồn theo quyền.
  Không đổi `frontend/`, backend/API, `.env`, dependency hoặc Docker.

File chính: `fe/src/routes/Chat.tsx`, `SourceExplorer.tsx`, scripts browser/parity;
đồng bộ AGENTS, README, ma trận FE và Implementation Plan.

**Kiểm chứng:** 98/98 unit tests; parity 11 route API sets/16 Study types;
lint/typecheck/build đạt (3692 modules; còn warning vendor/editor >500 kB).
**197/197 browser checks** với API/SSE doubles, không uncaught error/unexpected
request, source hash không đổi. Có kiểm legacy category snapshot bị bỏ qua,
nguồn cụ thể/rỗng cho Chat/Studio, thêm/quản lý/link rỗng sang Kho, điều hướng
khác, quay lại, giữ bản nháp và thao tác trên mobile. Đã xem ảnh 390px/1440px.

Receipt cuối: `workspace-2026-11-02T15-43-02.677Z`. Giữ hai lượt chưa đạt:
`15-39-36.902Z` harness chưa chờ sidebar desktop sau resize; `15-40-36.794Z`
chưa chờ AlertDialog Sổ tay đóng trước khi bấm menu. Sửa bước chờ trạng thái,
không bỏ ca kiểm hoặc đổi verdict cũ. Công cụ tài liệu 14/14 đạt; PDF research
gốc thiếu từ trước vẫn là giới hạn audit, không tạo bản thay thế giả.

[Receipt](evidence/2026-11-02/fe-chat-sources/result.json),
[harness điều hướng chưa đạt](evidence/2026-11-02/fe-chat-sources/navigation-harness-failed.json),
[harness Sổ tay chưa đạt](evidence/2026-11-02/fe-chat-sources/notebook-harness-failed.json),
[bộ chọn desktop](evidence/2026-11-02/fe-chat-sources/chat-source-desktop.png),
[bộ chọn mobile](evidence/2026-11-02/fe-chat-sources/chat-source-mobile.png).
Đây là kiểm UI với doubles, không phải live backend/Agent hay nghiệm thu 644.
Dev server: `http://127.0.0.1:5174/chat`.

## 17. Phân biệt hai nhóm sách và thư mục trong sidebar

Đối chiếu DeepTutor commit `f7aed0744c36c5afef16a4261c31ebee1208cac2`,
`web/components/sidebar/CategoryNavigation.tsx`, `LearningNavigation.tsx` và
`ResourcesNavigation.tsx`: sách là **Learning**, thư mục là **Resources**,
không phải hai lối mở cùng Kho. Learning upstream có hồ sơ học tập và hội thoại
liên quan; Resources gom các loại tài nguyên. Không copy toàn bộ capability/index.

- Sách trong TheDocAI đổi thành **Học tập**: Tiến độ và Sổ tay hiện có.
- Thư mục đổi thành **Học liệu**: SourceExplorer và link quản lý Kho. Icon Kho
  trong thanh sidebar thu gọn cũng dùng thư mục, không dùng icon sách nữa.
- Hai nút đổi nội dung sidebar, không tự chuyển trang giữa lúc người dùng đang
  Chat. Nhóm đang chọn hiện tên, nhóm còn lại chỉ có icon kèm tên truy cập/tooltip.
  Route Tiến độ/Sổ tay mặc định chọn Học tập, route Kho chọn Học liệu; vẫn có thể
  đổi nhóm thủ công để tìm lối tắt. Trang chính giữ hội thoại và lối tắt hiện có.
- Không thêm màn hình learning-record, lộ trình/collection, Agent hoặc skill giả;
  không sửa login, backend/API, `frontend/`, cấu hình, dependencies hoặc Docker.

File chính: `fe/src/components/workspace/WorkspaceShell.tsx` và browser harness;
đồng bộ hướng dẫn, attribution DeepTutor và ma trận FE. Các receipt mục 16 vẫn
giữ nguyên như snapshot trước thay đổi này.

## 18. Theo yêu cầu riêng: sách mở Tác vụ, header dành cho thông tin nhóm

Mục này thay thế mapping sách = Learning ở mục 17; không cố copy nguyên chức
năng DeepTutor khi yêu cầu sản phẩm đã khác.

- Sách trên sidebar **bật/tắt Studio bên phải**, không mở trang mới hoặc thay
  sidebar thành Tiến độ/Sổ tay. Hai trang này vẫn ở Trang chính. Thư mục giữ
  nhóm Học liệu; trên rail thu gọn cũng có nút sách mở Studio.
- Từ trang khác, sidebar gửi intent theo workspace sang Chat. Chat chờ nguồn
  tải và khôi phục UI đúng workspace rồi chụp nguồn/model/hội thoại cho Study;
  không lấy một bộ model/source riêng trong sidebar. Từ chối selection rỗng
  khi tạo tác vụ vẫn giữ. Mobile đóng drawer điều hướng trước khi mở Studio.
- Icon panel trên header trước đây mở Studio nay **vô hiệu hóa**, dành cho
  thông tin chung, thành viên và cài đặt group chat sẽ làm sau. Có tên/tooltip
  trạng thái, không fake panel nhóm hoặc xử lý quyền khi backend nhóm chưa có.
- Giữ 16 tác vụ, result tabs và controller mobile. Không sửa login/backend/API,
  `frontend/`, `.env`, dependency hoặc Docker.

File chính: `WorkspaceShell.tsx`, `Chat.tsx`, browser harness. Đồng bộ AGENTS,
README, attribution, ma trận FE và backlog BUILD-13/14 cho phần thông tin nhóm.

**Kiểm chứng:** 98/98 unit tests, parity 11 route API sets/16 Study types;
lint/typecheck/build đạt (3692 modules, warning vendor/editor >500 kB vẫn còn).
**206/206 browser checks** với API/SSE doubles, không uncaught error/unexpected
request; hash source trước/sau trùng. Có kiểm sách bật/tắt, mở từ trang Kho,
rail, nguồn/model/hội thoại, nguồn rỗng, header vô hiệu hóa và mobile đóng drawer
điều hướng để mở Studio. Đã xem ảnh desktop/mobile.

Receipt cuối: `workspace-2026-11-02T16-18-05.881Z`. Giữ receipt chưa đạt
`16-15-28.598Z`: harness kiểm không gọi categories sau khi đã mở Studio, trong
khi Studio có gọi API phân loại hợp lệ. Chuyển kiểm này về trước khi mở Studio
để tiếp tục kiểm Chat không tải danh mục; không bỏ assertion hoặc sửa API.
Công cụ tài liệu 14/14 đạt; PDF research gốc thiếu từ trước vẫn là giới hạn audit.

[Receipt](evidence/2026-11-02/fe-sidebar-studio/result.json),
[harness sai thứ tự](evidence/2026-11-02/fe-sidebar-studio/category-check-order-failed.json),
[sách mở Studio desktop](evidence/2026-11-02/fe-sidebar-studio/sidebar-studio-desktop.png),
[Studio mobile](evidence/2026-11-02/fe-sidebar-studio/studio-mobile.png),
[sidebar mobile](evidence/2026-11-02/fe-sidebar-studio/navigation-mobile.png).
Đây không phải kiểm provider/worker thật hoặc implementation group chat/Agent
động. Không tăng tick campaign 644/BUILD target. FE: `http://127.0.0.1:5174/chat`.

## 19. Đồng bộ header, bo khung tab/kết quả và theme thanh cuộn

- Dùng token `--workspace-header-height: 52px` cho Chat, Studio, thanh chứa tab,
  header kết quả, Reader và thanh Kết quả bên phải. Trước đó có các mức 42/49/52px.
  Header Studio mobile dùng cùng hàng icon/tiêu đề/nút đóng; giữ controller nằm
  ngoài Sheet để không mất tab và bài đang làm khi đóng drawer.
- Tab trung tâm bo 8px, gồm cả nút đóng trong khung; active/hover/focus rõ ràng.
  Giữ phím mũi tên/Home/End và cuộn ngang. Tiêu đề dài ellipsis, có tooltip.
- Tile tác vụ và từng item kết quả bo 8px, viền đủ bốn phía, khoảng cách 8px.
  Không bo cả Studio thành card; hai nửa vẫn cuộn độc lập. Không thay hàng phẳng
  của trang Tiến độ hoặc đổi logic tải/xóa/tạo kết quả.
- Bỏ rule ẩn scrollbar toàn cục và các override màu cũ cho Chat/conversation/code.
  Thêm token thumb/track/hover cùng `color-scheme: light/dark` cho toàn app, cả
  portal; CSS chuẩn và WebKit fallback dùng cùng theme. `scrollbar-none` có chủ
  đích vẫn giữ. Không ép theme vào nội dung iframe ngoài quyền kiểm soát.

File chính: `fe/src/index.css`, `workspace.css`, `workspace.module.css`,
`StudyDock.tsx`, title kết quả trong `Transformations.tsx`, browser harness.
Không sửa login/API/backend, dependency, `.env`, Docker hay deployment gốc.

**Kiểm chứng:** 98/98 unit tests; parity 11 route API sets/16 Study types;
lint/typecheck/build đạt (3692 modules; vẫn còn warning vendor/editor >500 kB).
**215/215 browser checks** dùng API/SSE doubles, không uncaught error/unexpected
request và không đổi source trong lúc chạy. Đo header 52px, tab/item radius 8px,
title không tràn, hai nửa cuộn độc lập, token scrollbar sáng/tối và code cuộn
ngang/dọc; kiểm cả header/tab mobile và hồi quy lưu/chấm/tải kết quả.

Receipt cuối: `workspace-2026-11-02T16-28-38.003Z`. Runner bỏ default argument
`--hide-scrollbars` của Puppeteer để chụp được scrollbar native thật trên Chrome.
Đã xem ảnh desktop sáng/tối và mobile; chưa chạy Firefox/Safari hoặc iframe ngoài.
Giữ receipt `16-25-52.594Z` chưa đạt do click sidebar giữ element đã bị React
thay thế khi chuyển trang; harness chờ route commit và dùng locator tự kiểm
actionability, không bỏ test hoặc sửa nghiệp vụ để né lỗi. Công cụ tài liệu
14/14 đạt; PDF research gốc thiếu từ trước vẫn là giới hạn audit.

[Receipt](evidence/2026-11-02/fe-studio-chrome/result.json),
[harness điều hướng chưa đạt](evidence/2026-11-02/fe-studio-chrome/navigation-harness-failed.json),
[desktop tối](evidence/2026-11-02/fe-studio-chrome/studio-headers-dark.png),
[desktop sáng](evidence/2026-11-02/fe-studio-chrome/studio-headers-light.png),
[Studio mobile](evidence/2026-11-02/fe-studio-chrome/studio-mobile.png),
[tab kết quả mobile](evidence/2026-11-02/fe-studio-chrome/studio-result-mobile.png).
Đây là kiểm UI/doubles, không nghiệm thu provider/worker/nghiên cứu hoặc campaign
644. Không tích BUILD target; dev server vẫn `http://127.0.0.1:5174/chat`.

## 20. Menu model không bị che, footer tài khoản và nhận diện workspace

- Thay menu model absolute trong vùng Chat overflow bằng Popover có Portal,
  top/end, collision padding và giới hạn kích thước theo viewport/không gian còn
  lại. Điều khiển đóng khi đổi trang/kho, Escape, chọn model và mở nguồn. Bỏ
  outside-click handler cũ không nhận diện portal, tránh đóng trước khi chọn.
- Dùng chung render option cho model text/ảnh; tên và upstream ID tự xuống dòng,
  quota định dạng tối đa một chữ số thập phân theo ngôn ngữ, không đè tên. Giữ
  model unavailable disabled, Auto và strict manual selection/API không đổi.
- Footer sidebar là **một hàng**: ảnh, tên, vai trò tài khoản thật bên trái và
  nút Hội thoại mới icon 30px căn phải, có tên truy cập/tooltip. Avatar dùng
  component Radix sẵn có, ảnh lỗi/thiếu về initials; tên dài ellipsis. Nhấn tài
  khoản mở Settings hiện có. Rail thu gọn cũng giữ avatar/link tài khoản.
- Workspace picker dùng biểu tượng sách TheDocAI hiện có (như mobile brand),
  không copy logo DeepTutor. Theo chỉnh sửa cuối của người dùng, tên **13px bằng
  Trang chính** (thay yêu cầu tăng 15px trước đó), logo 22px bên trái; giữ tên đầy
  đủ ở title/accessible label và rút gọn trong khung khi dài. Không sửa login.

File chính: `Chat.tsx`, `WorkspaceShell.tsx`, `Header.tsx`, `workspace.css`,
`workspace.module.css` và browser harness. Không đổi backend/API, `.env`,
dependency/lockfile, Docker hoặc `frontend/`. Đây không phải Settings đầy đủ
hay quản lý group chat; các phần đó vẫn ở backlog.

**Kiểm chứng cuối:** 98/98 unit tests; parity 11 route API sets/16 Study types;
lint/typecheck/build đạt (3695 modules; vẫn còn warning vendor/editor >500 kB).
**232/232 browser checks** với API/SSE doubles, không uncaught error/unexpected
request và source hash không đổi. Có kiểm model menu portalled không bị che qua
hit-test, desktop 1440/1180px và mobile, chọn model gửi đúng ID, quota gọn,
unavailable disabled, Escape trả focus; ảnh thật fixture/ảnh lỗi/initials,
vai trò admin/user, tên dài, footer cùng hàng desktop/mobile và logo/cỡ chữ.

Receipt cuối: `workspace-2026-11-02T16-50-39.425Z`. Giữ các lượt chưa đạt:
`16-45-27.491Z` bắt được CSS cũ còn ghi đè cỡ chữ workspace; đã tăng specificity
đúng scope. `16-48-06.923Z` dừng chờ composer trong lượt bị ngắt; không dùng làm
verdict đạt. Lượt 230-check trước logo cũng được giữ trong test-results, không
suy thành kiểm chứng cho source cuối. Công cụ tài liệu 14/14 đạt; PDF research
gốc thiếu từ trước vẫn là giới hạn audit. Không sửa login hoặc dữ liệu thật.

[Receipt](evidence/2026-11-02/fe-account-model/result.json),
[CSS chưa đạt](evidence/2026-11-02/fe-account-model/workspace-css-failed.json),
[lượt follow-up chưa đạt](evidence/2026-11-02/fe-account-model/interrupted-followup-failed.json),
[menu model desktop](evidence/2026-11-02/fe-account-model/model-popover-studio-desktop.png),
[menu model mobile](evidence/2026-11-02/fe-account-model/model-popover-mobile.png),
[tài khoản/theme tối](evidence/2026-11-02/fe-account-model/chat-dark-desktop.png),
[sidebar mobile](evidence/2026-11-02/fe-account-model/navigation-mobile.png).
Đây là kiểm UI/doubles, chưa gọi provider/worker thật hoặc nghiệm thu campaign
644. Dev server vẫn `http://127.0.0.1:5174/chat`.

## 21. Footer gọn và Chuyển nhanh (03/11)

- Footer tài khoản cao đúng **52px** bằng header Chat, avatar **32px**. Giữ tên,
  vai trò thật, fallback ảnh và nút Hội thoại mới **30px cùng hàng, căn phải**.
- Tham khảo `DeepTutor/web/components/sidebar/CommandPalette.tsx`: kính lúp cạnh
  chuông mở dialog **Chuyển nhanh**, không còn kích hoạt bộ lọc hội thoại trong
  danh sách. Có thể mở bằng Ctrl/Cmd+K, cả khi sidebar thu gọn.
- Các nhóm kết quả: trang đang hỗ trợ, hội thoại chưa lưu trữ trong workspace
  hiện tại (tên/ghi chú), học liệu trong workspace đó (tên). Hỗ trợ tìm không dấu,
  phím mũi tên/Enter, Escape và trả focus. Hội thoại mở đúng ID; học liệu mở
  reader; Tác vụ dùng study launch intent cũ để giữ nguồn/model.
- Chưa nhập từ khóa hiện năm hội thoại và năm nguồn đầu; khi tìm, lọc tất cả
  bản ghi đã tải. Giữ nút tải thêm hội thoại, trạng thái đang tải/lỗi/thử lại.
  Đây **không phải tìm toàn văn hoặc tìm xuyên mọi kho**; không giả kết quả
  Agent/group và không dùng dữ liệu của workspace khác.
- Dialog có Portal, rộng tối đa 560px, bo 8px, vùng kết quả cuộn giới hạn và
  dùng token sáng/tối hiện có. Đóng khi đổi trang/workspace/tài khoản. Mobile
  đóng drawer trước khi mở dialog; nút đóng drawer có ô riêng, không che search.

File chính: `WorkspaceShell.tsx`, `JumpToDialog.tsx`, `AppFrame.tsx`,
`workspace.module.css`, browser harness và tài liệu. Không đổi auth, API,
backend, Docker, `.env`, lockfile hoặc `frontend/`. Pattern được triển khai bằng
React Router/cmdk/Radix hiện có, không copy Next.js store/API của DeepTutor.

**Kiểm chứng mục 21:** 243/243 browser checks ở
`workspace-2026-11-02T17-09-59.222Z`, API/SSE doubles, source hash ổn định,
không request ngoài fixture/uncaught error. 98 unit tests, parity, lint,
typecheck/build đạt. Kiểm footer 52px, Jump to 560px/bo 8px/không padding thừa,
tìm không dấu, Enter, mở đúng hội thoại/reader, Escape/focus, theme tối và mobile.
Lượt trước có download vẫn `.crdownload` sau 2 giây; giữ receipt chưa đạt.
Harness hiện chờ bounded 15 giây để đủ ba tệp hoàn tất, vẫn kiểm chính xác số
tệp/định dạng/nội dung; không sửa export sản phẩm.

[Receipt mục 21](evidence/2026-11-03/fe-jump-to/result.json),
[lượt chờ download chưa đạt](evidence/2026-11-03/fe-jump-to/download-wait-failed.json),
[Jump to desktop](evidence/2026-11-03/fe-jump-to/jump-to-desktop.png),
[theme tối](evidence/2026-11-03/fe-jump-to/jump-to-dark.png),
[Jump to mobile](evidence/2026-11-03/fe-jump-to/jump-to-mobile.png),
[footer mobile](evidence/2026-11-03/fe-jump-to/navigation-mobile.png).
Các lượt có tên ảnh dark nhưng thực tế theme sáng được giữ trong test-results,
không dùng ảnh đó làm chứng cứ theme tối. Đây là UI regression, không nghiệm thu
provider/worker hoặc campaign 644.

## 22. Panel Chat, sort và khoảng cách Học liệu (03/11)

- Panel Bộ nhớ/Ảnh/Tìm kiếm dùng cùng chiều rộng desktop **350px** với Studio,
  header **52px**, tiêu đề **14px regular** và icon action nhỏ. Dưới 1100px
  dùng drawer full-width như Studio. Giữ hành vi Sheet hiện có, không tạo trang
  mới hoặc thay đổi cơ chế chọn nguồn/model.
- Bỏ khung bo lồng và shadow cũ. Item kết quả dùng border 1px, bo 8px, hover
  chuyển màu border nhẹ như item Studio; reduced-motion bỏ transition.
- Bỏ nút **Ngữ cảnh** và nhánh tải timeline trong ProgressiveSearchUI. Nó từng
  lấy chunk liền kề; không phải nút Đọc. Giữ tìm học liệu/lịch sử và nút Đọc gọi
  chi tiết chunk. Backend timeline API còn nguyên; chỉ bỏ khỏi UI này.
- Sort hội thoại mở menu radio có chỉ dấu chọn: Hoạt động gần nhất/Thời gian tạo,
  thay cho đổi ngầm khi nhấn icon. Giữ nhóm ghim/ngày và lọc hội thoại hiện có.
- Sidebar Học liệu bỏ padding top dư, căn header nguồn cùng khoảng cách với
  hàng đầu Trang chính. Không tác động bộ chọn Nguồn trong composer.
- Ô tìm kiếm và hai icon chọn học liệu/hội thoại nằm **cùng hàng, cao 32px**;
  theo chỉnh sửa cuối, **ô nhập bên trái**, icon bên phải. Ô nhập flex co giãn,
  thứ tự DOM cũng là nhập rồi chọn loại; không đổi debounce hay API tìm kiếm.
- Chỉnh tiếp theo: **khung chứa hàng tìm kiếm cao 52px bằng header**, giữ ô nhập
  và icon cao 32px, căn giữa. Gợi ý khi chỉ nhập một ký tự nằm ngoài toolbar,
  không đẩy chiều cao toolbar hoặc che nội dung.

File chính: `Chat.tsx`, `MemorySidebar.tsx`, `ProgressiveSearchUI.tsx`,
`ConversationTimeline.tsx`, `workspace.css`, `workspace.module.css`, harness.
Chỉ thay đổi `fe/` và tài liệu; không sửa backend, auth, `.env`, Docker,
dependency/lockfile hoặc `frontend/`.

**Kiểm chứng mục 22:** chạy `node scripts/workspace-browser.mjs --panels-only`,
**76/76 checks** đạt, không uncaught error/request ngoài fixture; source hash
không đổi. Đây là tập con tập trung, **không phải chạy lại toàn bộ regression**.
Đã kiểm desktop 350px/header 52px/title 14px/không shadow, ba panel full-width
trên mobile, ô nhập bên trái và icon bên phải cùng hàng, sort đổi thứ tự thật,
khoảng cách Học liệu bằng Trang chính, bỏ Context và Read tải nội dung chunk.
Build source cuối đạt (3696 modules; warning vendor/editor >500 kB còn nguyên).
98 unit tests và parity đạt ở lượt chung trước chỉnh thứ tự ô nhập; lint và
typecheck đạt ở snapshot cùng contract. Không có live provider/worker acceptance.

Receipt: `workspace-2026-11-02T17-22-31.883Z`. Lượt đầu bị harness chặn POST
details trước khi tới fixture chuyên biệt; đã đặt fixture trước guard, không
nới guard hoặc sửa API sản phẩm. Các lượt full bị ngắt theo chỉnh sửa UI tiếp
theo được giữ trong test-results, không coi là verdict đạt.

[Receipt panel](evidence/2026-11-03/fe-chat-panels/result.json),
[fixture POST chưa đạt](evidence/2026-11-03/fe-chat-panels/post-fixture-failed.json),
[tìm kiếm desktop](evidence/2026-11-03/fe-chat-panels/chat-panel-search-desktop.png),
[tìm kiếm mobile](evidence/2026-11-03/fe-chat-panels/chat-panel-search-mobile.png),
[bộ nhớ desktop](evidence/2026-11-03/fe-chat-panels/chat-panel-memory-desktop.png),
[ảnh desktop](evidence/2026-11-03/fe-chat-panels/chat-panel-images-desktop.png).

**Theo chỉnh sửa chiều cao tiếp theo:** toolbar chứa tìm kiếm dùng token 52px
bằng header, controls vẫn 32px. Lượt focused
`workspace-2026-11-02T17-25-52.185Z` đạt **78/78** checks với API doubles, có đo
toolbar bằng header trên desktop/mobile; source hash ổn định, không error hoặc
request ngoài fixture. Build và lint tập trung đạt. Đây không phải full-suite.
[Receipt 52px](evidence/2026-11-03/fe-chat-panels/toolbar-52px-result.json),
[desktop](evidence/2026-11-03/fe-chat-panels/search-toolbar-52px-desktop.png),
[mobile](evidence/2026-11-03/fe-chat-panels/search-toolbar-52px-mobile.png).

## 23. Học liệu theo nhãn và mở nhiều file (03/11)

- Bỏ trang Kho cũ trong `fe/`; `/knowledge` chuyển về Chat và mở sidebar Học liệu,
  giữ liên kết file và ý định thêm nguồn. Composer vẫn dùng một bộ chọn Nguồn.
- Sidebar có cây nhãn/file, tìm kiếm không dấu, sắp xếp, xem nhóm/danh sách,
  lọc chưa gắn nhãn và lưu trữ. Giữ upload, nhập URL/YouTube transcript, dán văn
  bản, tải về, xử lý lại, thử lại làm giàu, lưu trữ/khôi phục và phân loại AI.
- File và nhãn có menu ba chấm riêng. Nhãn tạo/đổi tên/xóa/đổi biểu tượng; xem
  tóm tắt dùng `content_summary` cũ, chỉ gọi AI cập nhật khi người dùng yêu cầu.
  Trạng thái Sẵn sàng/Đang làm giàu/Đã làm giàu/lỗi lấy từ trạng thái backend.
- Giữ **xóa hàng loạt** với tập chọn riêng, không dùng nhầm checkbox nguồn Chat.
  Xác nhận liệt kê đúng file; lỗi từng file giữ lại để thử tiếp, không xóa nguồn
  chưa chọn. Xóa nhãn không xóa file bên trong.
- Reader mở **nhiều tab file**, chọn lại không tạo tab trùng, chuyển tab không
  dựng lại viewer, đóng riêng từng tab. Đổi workspace/tài khoản xóa tập tab.
  Trên mobile, mở file đóng drawer nguồn và mở trình đọc.
- Phân trang nguồn không còn giới hạn ngầm 50 file. UI ghi chỉ dành cho thành
  viên OWNER/EDITOR; VIEWER vẫn đọc/tải nguồn, không được sửa.

File chính: `SourceLibrary.tsx`, `sourceLibrary.ts`, `WorkspaceContext.tsx`,
`ReaderPane.tsx`, `WorkspaceShell.tsx`, `AppFrame.tsx`, `KnowledgeBase.tsx`,
`api.ts`, `workspace.css`. Không sửa `frontend/`, `.env` hoặc cấu hình worker.
Backend bổ sung `PATCH /api/v1/documents/{id}/title`: kiểm tra title, quyền đọc/
ghi và khóa dòng; không đổi ID, storage key, version hay chạy lại ingestion.
API được nạp lại sau khi xác nhận worker active/reserved/scheduled và kết nối
HTTP đều bằng 0; không restart worker. Health healthy, OpenAPI có PATCH mới.
Đây chưa phải bằng chứng đổi tên bằng tài khoản thật trên dữ liệu thật.

**Kiểm chứng:** 34/34 checks Chrome với API doubles, 5 unit tests nguồn và
98 unit tests FE đạt; parity 11 routes/16 Study types, lint, typecheck và build
đạt (3700 modules, cảnh báo bundle lớn vẫn còn). Backend 36 tests title/category
authorization đạt trong container test tạm, không dùng DB thật. Browser kiểm
desktop/mobile, mở nhiều file, giữ viewer, các menu/summary, archive/restore,
upload, phân nhãn, phân trang và xóa hàng loạt lỗi một phần. Source hash trước/
sau không đổi; không uncaught error hoặc request ngoài fixture. Không coi đây
là full-project acceptance, kiểm upload/AI live hay tiến độ campaign 644.

Lượt trước bị race trong harness khi refetch đổi vị trí dòng sau khôi phục.
Harness nay chờ network idle và view hiện hành trước khi click; giữ receipt lỗi,
không bỏ assertion hoặc nới fixture để tạo kết quả đạt.

[Receipt 34 checks](evidence/2026-11-03/fe-source-library/result.json),
[receipt timing chưa đạt](evidence/2026-11-03/fe-source-library/refresh-timing-failed.json),
[sidebar desktop](evidence/2026-11-03/fe-source-library/sources-desktop.png),
[nhiều tab file](evidence/2026-11-03/fe-source-library/multiple-files-desktop.png),
[tóm tắt nhãn](evidence/2026-11-03/fe-source-library/category-summary.png),
[sidebar mobile](evidence/2026-11-03/fe-source-library/sources-mobile.png),
[reader mobile](evidence/2026-11-03/fe-source-library/reader-mobile.png).

## 24. Gọn thanh công cụ, popover và trình đọc (03/11)

- Chọn tất cả chỉ còn checkbox/icon có tooltip. Xóa hàng loạt có icon riêng
  ngoài menu, giữ tập chọn và xác nhận; thêm sort kích thước lớn nhất trước.
- Danh mục mặc định thu gọn, tìm kiếm vẫn mở các kết quả phù hợp. Lịch sử tải
  về chia header và từng dòng file, có icon và thời gian nhỏ riêng.
- Thêm nguồn, tóm tắt, đổi tên và xác nhận dùng popover cạnh sidebar; mobile
  neo dưới tiêu đề Học liệu để không tràn màn hình. Vùng tải lên rộng hết
  popover, cao tối thiểu 164px, nhận kéo thả trực tiếp trong portal.
- Nhấn số file đang xử lý mở tên file, trạng thái và progress backend. Poll
  danh sách mỗi 2 giây khi còn xử lý, không poll liên tục khi hoàn tất; giá trị
  thiếu/không hữu hạn dùng indeterminate, không sinh phần trăm hoặc chạy giả.
  File hoàn tất trong lượt theo dõi vẫn được giữ trong danh sách popover.
- Reader bỏ header tên/phóng to trùng trên hàng tab; giữ đóng toàn bộ ở cuối
  hàng tab. Phóng to cạnh tải về trong viewer, tên file không đậm, bỏ MIME nhỏ
  dưới tên. Giữ nhiều tab và viewer không dựng lại khi chuyển tab.

**Kiểm chứng:** 47/47 Chrome checks với API doubles, không uncaught error hoặc
request ngoài fixture, source hash không đổi. Kiểm progress 20% → 65% → hoàn
tất không mở lại, kéo thả qua presign/PUT/confirm, popover mobile, lịch sử theme
tối, toolbar reader, tab file, quyền VIEWER và xóa hàng loạt lỗi một phần.
6 source unit tests và 98 FE unit tests đạt; parity 11 routes/16 Study types,
lint, typecheck/build đạt. Bundle lớn vẫn có cảnh báo. Không sửa BE, `.env`,
`frontend/`, không restart API/worker trong lượt này. Đây là UI/contract regression,
không phải kiểm ingestion hoặc AI thật. Các lượt CSS dropzone và neo mobile
chưa đạt được giữ lại; harness chờ hết hiệu ứng trước đo/click, không bỏ ca lỗi.

[Receipt 47 checks](evidence/2026-11-03/fe-source-controls/result.json),
[dropzone CSS trước sửa](evidence/2026-11-03/fe-source-controls/dropzone-css-failed.json),
[neo mobile trước sửa](evidence/2026-11-03/fe-source-controls/mobile-position-failed.json),
[tiến trình](evidence/2026-11-03/fe-source-controls/source-progress-desktop.png),
[tải lên desktop](evidence/2026-11-03/fe-source-controls/source-upload-desktop.png),
[tải lên mobile](evidence/2026-11-03/fe-source-controls/source-upload-mobile.png),
[lịch sử theme tối](evidence/2026-11-03/fe-source-controls/source-history-dark.png),
[reader desktop](evidence/2026-11-03/fe-source-controls/multiple-files-desktop.png),
[reader mobile](evidence/2026-11-03/fe-source-controls/reader-mobile.png).

## 25. Sửa vòng lặp điều hướng Studio (03/11)

Tái hiện được mở Studio nhưng panel không ổn định, URL liên tục về `/chat?study=1`.
Effect nhận `studyLaunchRequested` gọi cập nhật UI (`closeReader`) trong khi
Router chưa commit transition; render mới chạy lại effect cùng yêu cầu.
`Chat.tsx` nay đánh dấu yêu cầu theo `location.key`/workspace **trước** các cập
nhật UI và navigation, chờ đúng scope UI đã khôi phục. Khi mở Studio giữ query
hiện có (ví dụ `materials=1`), không thay toàn bộ URL bằng `/chat?study=1`.

**Kiểm chứng:** `node scripts/workspace-browser.mjs --navigation-only`,
22/22 checks đạt với API doubles. Kiểm mở/đóng từ Chat và Analytics, task config,
rời sang Notebook/Analytics/Settings, Back/Forward, liên kết Studio trực tiếp,
giữ source snapshot/query và mở/đóng trên mobile. Không uncaught error/request
ngoài fixture, source hash ổn định. 98 unit tests, parity 11 routes/16 Study types,
lint, typecheck và build đạt (cảnh báo bundle lớn giữ nguyên). Không sửa backend,
auth hoặc `.env`; không restart dịch vụ. Không coi tập focused này là full-suite.

[Receipt trước sửa](evidence/2026-11-03/fe-study-navigation/before-fix-loop.json),
[receipt sau sửa](evidence/2026-11-03/fe-study-navigation/result.json),
[Chat sau đóng Studio trên mobile](evidence/2026-11-03/fe-study-navigation/studio-navigation-mobile.png).

## 26. Chuyển menu sang popover tóm tắt (03/11)

Sửa `SourceLibrary.tsx`: menu action không khóa focus kiểu modal; `onSelect`
chỉ ghi nhận đích mở, `onCloseAutoFocus` mới mở popover và ngăn kéo focus ngược
về nút ba chấm. Áp dụng cho tóm tắt, tạo/đổi tên nhãn, đổi tên file và xác nhận
xóa. Không dùng timeout đoán thời gian hoặc chặn tất cả tương tác ngoài.

Harness nay click menu bằng sự kiện chuột thật thay cho DOM `el.click()`.
`--summary-only` đạt **14/14 checks**: mở lặp, click nội dung, bàn phím chọn đúng
item, mobile, click ngoài/Escape đóng, không gọi AI khi chỉ xem tóm tắt cũ.
Full source subset đạt **47/47 checks** với API doubles và pointer thật, source
hash ổn định, không uncaught error/request ngoài fixture. Lint, typecheck, build
và structural parity đạt; build vẫn cảnh báo bundle lớn. Không sửa BE/`.env`
hoặc restart dịch vụ; không tuyên bố full-project/live-AI acceptance.

[Receipt tóm tắt](evidence/2026-11-03/fe-summary-handoff/result.json),
[receipt toàn bộ nguồn với pointer thật](evidence/2026-11-03/fe-summary-handoff/sources-real-pointer-result.json),
[desktop](evidence/2026-11-03/fe-summary-handoff/category-summary-pointer-desktop.png),
[mobile](evidence/2026-11-03/fe-summary-handoff/category-summary-pointer-mobile.png).

## 27. Chiều cao header và phóng to Reader (03/11)

Hai hàng tab file/toolbar viewer dùng token 52px bằng header Chat, controls
không xuống hàng trên mobile. Phóng to phủ hết `.workspace-content-row`, **giữ
sidebar/rail**, không phủ toàn viewport. Bỏ `max-width: 1100px` của root viewer
nhúng để không chừa khoảng trống bên phải; không kéo giãn trang tài liệu gốc
hoặc đổi kích thước viewer standalone. Chỉ sửa CSS và harness trong `fe/`.

`--reader-layout-only` đạt **13/13 checks** với API doubles: 1180/1440/1920px,
header bằng Chat, khung ngoài/khung trong đủ chiều rộng vùng nội dung, sidebar
còn nguyên, viewer không remount khi phóng to và mobile header không tràn.
Source hash ổn định, không error/request ngoài fixture; lint và build đạt,
cảnh báo bundle lớn còn nguyên. Đây là kiểm layout, không nghiệm thu lại việc
render mọi định dạng file hoặc live ingestion.

[Receipt](evidence/2026-11-03/fe-reader-layout/result.json),
[phóng to vẫn chừa sidebar](evidence/2026-11-03/fe-reader-layout/reader-expanded-wide.png),
[header desktop](evidence/2026-11-03/fe-reader-layout/reader-headers-desktop.png),
[header mobile](evidence/2026-11-03/fe-reader-layout/reader-headers-mobile.png).

## 28. Panel phải không phủ tối, chuyển khung không giật (03/11)

Ảnh/Bộ nhớ/Tìm kiếm dùng side panel inline 350px trên desktop, thu vùng Chat,
không che các nút header; mobile giữ full-width nhưng Sheet nonmodal. Không
tạo lớp nền tối hoặc khóa pointer của Chat. Giữ đóng bằng nút/Escape; desktop
click/nhập trong Chat không làm panel tự đóng. Các modal nghiệp vụ khác giữ nguyên.

Studio và ba panel chỉ hiện một khung bên phải. Mở header tool bỏ query
`study/tab/run`, giữ query khác; mở Studio đóng header tool. Đo trước sửa thấy
frame có 2 hoặc 0 panel và chiều rộng Chat nhảy 358px. Nay cập nhật cờ UI và
navigation trong cùng `startTransition`, bỏ gap lệch giữa bố cục Studio và
header panel; giữ guard tiêu thụ yêu cầu Studio một lần.

**Kiểm chứng:** `--header-panels-only` đạt **40/40 checks** với API doubles,
gồm không overlay/pointer lock, Chat nhập được, header toggle/chuyển panel,
loại trừ Studio và mobile. Sáu lượt chuyển Studio ↔ header được lấy mẫu theo
`requestAnimationFrame`: luôn 1 panel, widthRange 0px. Đây là đo bố cục trong
fixture local, không phải benchmark latency với dữ liệu thật hoặc mọi thiết bị.
Typecheck/lint/build đạt; cảnh báo bundle lớn không thay đổi. Chạy lại riêng
điều hướng Studio đạt 22/22 checks, gồm Back/Forward và mobile, không vòng lặp URL.

[Receipt panel/frame](evidence/2026-11-03/fe-right-panel-switch/result.json),
[điều hướng Studio](evidence/2026-11-03/fe-right-panel-switch/navigation-result.json),
[frame trước sửa transition](evidence/2026-11-03/fe-right-panel-switch/before-transition-fix.json),
[desktop không phủ tối](evidence/2026-11-03/fe-right-panel-switch/chat-header-panel-nonmodal-desktop.png),
[mobile](evidence/2026-11-03/fe-right-panel-switch/chat-header-panel-nonmodal-mobile.png).

## 29. Tab tác vụ không cuộn ngang và combobox popup (03/11)

- Tách `StudyResultTabs.tsx`: giữ hàng tab 52px, đo chiều rộng bằng ResizeObserver,
  đưa tab dư vào menu mũi tên. Tab đang xem luôn hiện; menu giữ mọi kết quả đã mở,
  không tự đóng tab. Giữ đóng riêng, về Hội thoại và Arrow/Home/End qua cả tab ẩn.
- Chuyển select mặc định model, ngôn ngữ, mức tóm tắt và danh mục nguồn trong
  cấu hình tác vụ sang Radix Select popup; giữ model không khả dụng bị khóa,
  model cũ chưa có trong danh sách, giá trị request và đổi prompt theo mức tóm tắt.
- Select kiểu đoạn Sổ tay dùng cùng popup; cập nhật theo block thực tế đang chọn,
  giữ thao tác editor và trả focus sau chọn. Không thay API hay lưu trữ Markdown.

`--study-tabs-only` dùng API doubles kiểm mở 13 kết quả có tiêu đề dài,
không scroll ngang, tab dư/menu chọn/đóng và bàn phím, popup trên mobile,
Escape chỉ đóng danh sách chọn, payload tạo tác vụ và đổi Heading 2 trong editor.
Chạy lại tập header panel để giữ chuyển Studio ↔ panel không nhảy bố cục.
98 unit tests, structural parity, lint/typecheck/build đạt (3701 modules;
cảnh báo bundle lớn còn nguyên). Chỉ sửa `fe/` và tài liệu, không backend/`.env`
hoặc restart dịch vụ. Không phải full-suite hay live-provider acceptance.

[Receipt tabs/selects](evidence/2026-11-03/fe-study-tabs-selects/result.json),
[header-panel regression](evidence/2026-11-03/fe-study-tabs-selects/header-panels-regression.json),
[tab desktop](evidence/2026-11-03/fe-study-tabs-selects/study-tabs-overflow-desktop.png),
[menu tab mobile](evidence/2026-11-03/fe-study-tabs-selects/study-tabs-overflow-mobile.png),
[popup mobile](evidence/2026-11-03/fe-study-tabs-selects/study-select-mobile.png).

## 30. Focus mảnh và chọn tất cả nguồn không tràn (03/11)

- Rà toàn bộ `fe/src`: đổi focus ring/outline 2px về 1px, bỏ ring offset 2px
  trên control dùng chung. Áp dụng cả Chat, Memory, Search, OTP, Workspace,
  Learning Progress, AI Config, Settings, Users và các primitive UI. Giữ màu,
  focus bàn phím, viền thông thường và logic nghiệp vụ; không sửa `frontend/`.
- Cấu hình tác vụ bị tràn với tên học liệu dài: grid mặc định lấy min-content
  làm chiều rộng tối thiểu. Đổi sang `minmax(0, 1fr)`, cho phần tử con co lại,
  checkbox không co và tên file cắt gọn có tooltip tên đầy đủ. Không ẩn tràn
  toàn trang và không thay đổi danh sách ID nguồn được chọn.
- Thêm `focusStyles.test.ts` vào `npm test`, quét các focus utility/CSS 2px.
  99/99 unit tests đạt. Browser `--source-selection-only` đạt 13/13 checks:
  chọn tất cả ở composer/sidebar/cấu hình, đủ 19 ID, desktop/mobile không tràn,
  combobox focus 1px không offset trên sáng/tối. API dùng doubles, không gọi AI.
  Chạy lại tab/combobox đạt 34/34 checks. Structural parity vẫn so sánh API/
  handler và các view giữ nguyên, chỉ chuẩn hóa đúng hai utility focus được
  phép đổi; không bỏ kiểm tra nghiệp vụ khi style khác bản `frontend/`.
  Lint, typecheck, production build và 14 test bảo trì tài liệu đạt; build vẫn
  cảnh báo bundle lớn như trước. Test focus riêng kiểm cả active slot OTP.

[Receipt](evidence/2026-11-03/fe-focus-source-selection/result.json),
[tab regression](evidence/2026-11-03/fe-focus-source-selection/study-tabs-regression.json),
[focus tối](evidence/2026-11-03/fe-focus-source-selection/focus-dark.png),
[focus sáng](evidence/2026-11-03/fe-focus-source-selection/focus-light.png),
[chọn tất cả mobile](evidence/2026-11-03/fe-focus-source-selection/study-select-all-mobile.png).

## 31. Đồng bộ 16 màn kết quả tác vụ (03/11)

- Tab kết quả có header 52px, tiêu đề 14px regular, nội dung 13px, bỏ chữ đậm
  của UI cũ; giữ nhấn mạnh Markdown có ý nghĩa. Các khung dùng góc 8px.
- ArtifactViewer có khung chung lấp vùng tab. Podcast, Video và Bản đọc chú
  thích bỏ giới hạn danh sách cũ 580px/620px, bố cục theo chiều rộng vùng xem.
  Khi đủ rộng, danh sách cuộn riêng đến đáy; khi hẹp, xếp dọc và cuộn tự nhiên.
- Podcast/Video mặc định đóng khung phải, vẫn có nút mở lại. Hình video dùng
  `object-fit: contain` để không cắt minh họa. Flashcard giãn theo chiều cao tab.
- Giữ logic API, speech, seek, chấm quiz/card và lưu tiến độ. Parity so sánh AST
  phần logic ngoài JSX và handler/giá trị tương tác của renderer, cho phép đổi
  lớp trình bày và mặc định đóng panel; không còn dùng byte equality cho viewer
  đang được thiết kế lại. Đây vẫn là structural check, không phải full E2E.

`--study-viewers-only`: **68/68 checks** với 16 loại tác vụ, desktop 1920×1080,
khung giữa 1440×800 và mobile 390×844; đủ chiều cao, header nhỏ/regular, không
tràn ngang ngoài viewer, đóng/mở danh sách, chọn lượt thoại/đoạn và chuyển cảnh.
Ảnh video là fixture được ghi rõ, không gọi AI/TTS hoặc xuất MP4 thật. 99 unit
tests, structural parity, lint và production build đạt; bundle lớn còn cảnh báo.

[Xem 16 ảnh](evidence/2026-11-03/fe-study-viewers/index.html),
[receipt](evidence/2026-11-03/fe-study-viewers/result.json),
[mobile Podcast](evidence/2026-11-03/fe-study-viewers/viewer-mobile-audio_script.png).

## 32. Sổ tay dạng trang và trợ lý viết (03/11)

- Thay danh sách dòng mở rộng bằng thẻ trang theo DeepTutor: bìa màu, biểu
  tượng, tên, trích đoạn và ngày tạo. Giữ tìm kiếm, phân trang, ghim, xuất và xóa
  có xác nhận. Nút xóa hàng loạt nằm cạnh tải xuống trên cùng hàng tìm kiếm,
  khóa khi chưa chọn; bỏ hàng riêng “đã chọn / Hủy”. Giới hạn mỗi lượt 100 ghi chú.
- Header trang viết dùng `Sổ tay / Tên trang`, cao 52px, chữ 14px regular màu
  xám như Chat, có đường viền dưới; đồng bộ tiêu đề trang cha. Tên cập nhật
  theo bản nháp; bấm Sổ tay vẫn hỏi bỏ thay đổi chưa lưu.
  Khung trợ lý có viền/bo góc 8px và khoảng cách 12px, không có nền tối phủ trang.
- Bìa/icon là tùy chỉnh **cục bộ trình duyệt**, tách theo tài khoản/workspace/ID
  ghi chú và allowlist, không đưa vào Markdown hay nhận CSS/URL tùy ý. Lưu lại
  giao diện không viết lại nội dung. Chưa có đồng bộ metadata này qua thiết bị.
- Trợ lý Sổ tay tham khảo Dito: giải thích đoạn chọn, viết tiếp, tóm tắt, rà soát
  và soạn câu hỏi/thẻ dạng Markdown. Nối API `/study/ai-edit` sẵn có, không qua
  Chat/tools, không tự tạo tác vụ hoặc sửa ghi chú. Bấm Chèn rồi Lưu; chuyển
  Markdown không chèn lặp. Lỗi AI không tạo nút chèn; đóng bỏ kết quả về muộn.
  Đây là từng đề xuất soạn thảo, chưa phải thread theo dòng hay trí nhớ hội thoại
  bền vững như Dito. Rà soát không được gọi là fact-check có nguồn; bỏ qua kết
  quả không hủy phần compute provider đã chạy.
- Nhập Markdown/text tối đa 120 KB mở bản nháp để duyệt trước khi lưu; không
  giả nút nhập Word. Không sửa backend, `.env`, Docker hoặc app `frontend/` cũ.

`--notebook-only` đạt **34/34 checks** với API doubles: CRUD qua contract cũ,
không ghi khi mở trang, lưu bìa/icon rồi reload, selection gửi đúng workspace,
đề xuất/chèn/lưu, chèn một lần qua Markdown, lỗi/late response, mobile, breadcrumb,
khung bo góc, xóa đúng ID và nhập tệp. `--study-tabs-only` regression đạt 34/34.
103 unit tests, structural parity, lint/typecheck/build đạt; build vẫn có cảnh
báo bundle lớn. Các kiểm tra này không dùng provider thật và không chứng minh
chất lượng trả lời AI hoặc nhập DOCX.

[Receipt Sổ tay](evidence/2026-11-03/fe-notebook-companion/result.json),
[danh sách](evidence/2026-11-03/fe-notebook-companion/notebook-shelf-dark.png),
[trang viết và trợ lý](evidence/2026-11-03/fe-notebook-companion/notebook-editor-assistant-dark.png),
[xóa cùng hàng](evidence/2026-11-03/fe-notebook-companion/notebook-bulk-selection-toolbar.png),
[mobile](evidence/2026-11-03/fe-notebook-companion/notebook-assistant-mobile.png).

## 33. Tinh gọn Sổ tay và nhập Word (03/11)

- Bỏ Thuộc tính trang, thanh điểm quan trọng và chế độ xem/sửa Markdown.
  Chỉ dùng trình soạn thảo trực quan; dữ liệu bên dưới vẫn lưu Markdown như cũ.
  Lưu nội dung không thay đổi điểm quan trọng đã có. Menu ba chấm trên header
  có tải trang, ghim/bỏ ghim và xóa có xác nhận; trang chưa lưu không cho ghim/xóa.
- Ô tìm kiếm chỉ có một viền focus 1px ở ngoài, không có khung chữ nhật lồng
  bên trong. Giữ dấu focus khi dùng bàn phím, kiểm cả giao diện sáng và tối.
- Nút xóa nằm cạnh tải xuống: bấm lần đầu mới hiện ô tích; bấm vào thẻ cũng chọn
  thay vì mở trang. Chọn xong bấm xóa và xác nhận. Nút hủy chọn cùng hàng; hủy
  hoặc xóa thành công sẽ ẩn các ô tích, không thêm hàng trạng thái.
- Nhập thêm Word `.docx` bằng Mammoth: lấy văn bản thuần vào bản nháp, không
  giữ ảnh, bố cục hay định dạng Word. Không tải bản gốc lên server và không tự
  lưu. `.doc` cũ chưa hỗ trợ. Giới hạn 5 MB đầu vào, 120 KB văn bản kết quả;
  kiểm metadata ZIP, chặn macro/đối tượng nhúng. Worker tải tối đa 30s, chuyển
  đổi tối đa 10s rồi bị dừng; không chèn HTML Word vào DOM. Markdown/text vẫn
  nhập được. Lỗi không tạo trang giả hoặc gửi request lưu.

Các kiểm tra lần trước có yêu cầu `updateFactImportance`/nút source view đã
được cập nhật theo việc người dùng yêu cầu bỏ tính năng này, không bỏ kiểm
CRUD/ghim/xóa còn lại. Browser dùng API doubles cho lưu trữ/AI; phần đọc DOCX
chạy worker và Mammoth thật với tệp OOXML tổng hợp. Không phải kiểm provider thật.
Giữ receipt thất bại đầu tiên: tải module worker lạnh đã hết hạn 10s; sau đó
tách hạn tải module và hạn chuyển đổi, không đổi file lỗi thành kết quả thành công.

Kết quả cuối trên bản production build: **56/56 kiểm tra trình duyệt**, không
có lỗi JavaScript/request ngoài fixture; nguồn không đổi trong lượt chạy. Có
kiểm tải tệp thật, nhập DOCX bằng worker thật, menu xóa, chọn/hủy chọn và toolbar
mobile 360px. **106 unit tests**, parity 11 routes/16 tác vụ, lint, typecheck,
build đạt; `npm audit --omit=dev` không có cảnh báo bảo mật tại thời điểm chạy.
Build vẫn có cảnh báo chunk lớn đã có từ trước.

[Receipt](evidence/2026-11-03/fe-notebook-actions/result.json),
[menu trang](evidence/2026-11-03/fe-notebook-actions/notebook-page-menu.png),
[focus tìm kiếm](evidence/2026-11-03/fe-notebook-actions/notebook-search-focus-dark.png),
[nhập Word](evidence/2026-11-03/fe-notebook-actions/notebook-word-import.png),
[chọn để xóa](evidence/2026-11-03/fe-notebook-actions/notebook-bulk-selection-toolbar.png).

## 34. Bộ nhớ trong panel Chat (03/11)

- Bỏ trang Bộ nhớ riêng trong Cài đặt. Đường dẫn cũ chuyển tới panel ở Chat;
  không xóa dữ liệu hoặc thay đổi chính sách ghi nhớ của backend.
- Mặc định mở **Được gợi nhớ**: hiện truy vấn đang xét, nguồn và thời điểm của
  sự kiện, mức khớp do API trả về. Khi chưa có truy vấn, hiện **Đã lưu gần đây**,
  không gọi danh sách này là kết quả gợi nhớ. Không thêm sổ tay vào panel này.
- **Cấu hình** chứa đồ thị/ thống kê thật và danh sách đã lưu. Bỏ hàng “Quản lý
  bộ nhớ”; nút thêm và xóa hàng loạt nằm cạnh tiêu đề “Sự kiện đã lưu”. Giữ ghim,
  chỉnh độ quan trọng, phân trang, xác nhận xóa và giữ lại mục xóa thất bại.
- Không còn thanh tab “Được gợi nhớ / Cấu hình”: thay bằng tiêu đề thường. Icon
  cấu hình cạnh nút duyệt trên header chuyển giữa hai phần; mặc định là gợi nhớ.
  Bỏ đường ngang nội bộ trong phần gợi nhớ và thu khoảng cách giữa tiêu đề, tìm
  kiếm và nội dung. Phần cấu hình không có tiêu đề phụ; đồ thị sát dưới header.
- Sự kiện trích từ Chat chờ duyệt nằm trong popover của nút có badge trên header.
  Chỉ sau khi được duyệt mới trở thành bộ nhớ có thể gợi nhớ/làm giàu.
- Đồ thị tham khảo cách trình bày của DeepTutor nhưng dùng quan hệ thật của
  TheDocAI, có chọn nút, xem quan hệ, kéo và thu/phóng. Không sao chép tầng bộ
  nhớ L1/L2/L3 của DeepTutor, không thêm quan hệ suy đoán. Thống kê chỉ nằm trong
  phần đồ thị; lỗi tải có trạng thái riêng.

Các kiểm tra cho thay đổi này dùng API doubles trên trình duyệt; không thay thế
kiểm chứng trích xuất sự kiện, embedding hoặc enrichment với provider thật.

**46/46** kiểm tra hành vi panel đạt trước lượt tinh chỉnh khoảng cách cuối;
**23/23** kiểm tra bố cục/đồ thị sau tinh chỉnh đạt, gồm desktop/mobile, header,
không còn thanh tab, nút thêm/xóa cùng dòng tiêu đề và không có đường ngang trong
phần gợi nhớ. Không có JavaScript exception hoặc request ngoài fixture. Các
receipt thất bại trước đó vẫn giữ trong `fe/test-results`, không sửa thành PASS.

[Hành vi](evidence/2026-11-03/fe-memory-panel/behavior-result.json),
[bố cục cuối](evidence/2026-11-03/fe-memory-panel/layout-result.json),
[gợi nhớ](evidence/2026-11-03/fe-memory-panel/memory-recall-compact.png),
[cấu hình](evidence/2026-11-03/fe-memory-panel/memory-config-compact.png),
[mobile](evidence/2026-11-03/fe-memory-panel/memory-recall-compact-mobile.png).

## 35. Sổ tay ngay trong Chat (03/11)

- Icon Sổ tay trên header mở panel bên phải, luân phiên với Bộ nhớ, Ảnh,
  Tìm kiếm và Studio; không rời cuộc trò chuyện hoặc làm tối nền.
- Gợi nhớ ghi chú theo câu hỏi gần nhất, tìm kiếm có trạng thái tải/lỗi/thử lại.
  Không có truy vấn thì liệt kê ghi chú đã lưu có phân trang, không giả mức khớp.
  Chỉ lấy `study`, không đưa sự kiện bộ nhớ dài hạn vào danh sách.
- Bấm ghi chú để xem trước. Nút mở trang tìm đúng ID từ danh sách được cấp quyền,
  kể cả ở trang sau; không lấy nội dung preview cũ làm bản chỉnh sửa.
- **Trang mới** mở trình viết trực quan ngay trong panel, cùng editor của trang
  Sổ tay. Bấm **Lưu vào Sổ tay** mới ghi dữ liệu (`study_note`); lỗi hoặc không có
  ID lưu thành công thì giữ bản nháp. Không tự chạy AI hay tạo tác vụ.
- Bản nháp giữ trong phiên trình duyệt theo tài khoản/workspace khi đổi panel;
  bỏ bản nháp có xác nhận. Đây không phải đồng bộ bản nháp lên máy chủ.
- Khung 350px, header 52px; mobile hiển thị vừa màn hình. Trang Sổ tay đầy đủ
  vẫn truy cập từ sidebar hoặc nút mở trên header panel.

Kiểm tra: **35/35** ca trình duyệt cho panel mới, **56/56** ca hồi quy trang
Sổ tay đạt, không có JavaScript exception/request ngoài fixture. Editor và
chuyển trang chạy thật; API lưu trữ/gợi nhớ dùng doubles nên không phải bằng
chứng chất lượng semantic recall hoặc lưu DB production. **106 unit tests**
hiện có và **3 tests** về bản nháp đạt; lint, typecheck, structural parity và
production build đạt. Build vẫn cảnh báo chunk lớn đã có từ trước.

[Receipt panel](evidence/2026-11-03/fe-notebook-panel/result.json),
[hồi quy trang Sổ tay](evidence/2026-11-03/fe-notebook-panel/notebook-page-regression.json),
[gợi nhớ](evidence/2026-11-03/fe-notebook-panel/notebook-panel-recalled-dark.png),
[viết ngay trong Chat](evidence/2026-11-03/fe-notebook-panel/notebook-panel-inline-editor.png),
[soạn trên mobile](evidence/2026-11-03/fe-notebook-panel/notebook-panel-mobile-editor.png).

## 36. Trợ lý dạng dock và menu viết trong khung nhỏ (03/11)

- Trên trang Sổ tay, Trợ lý là dock phải 350px cao hết trang, không bo góc
  hoặc viền bao ngoài. Đường chia dọc nằm sát cột viết; header và nội dung trang
  cùng co lại, hai header cao 52px và thẳng hàng. Mobile dùng panel sát mép,
  không làm tối nền. Giữ nguyên API soạn thảo, chọn đoạn, chèn và lưu rõ ràng.
- Trong panel Chat, menu chèn khối thu còn tối đa 304px, bỏ khung xem trước
  phụ và giảm chiều cao danh sách. Menu dùng portal có đăng ký của BlockNote
  ra ngoài vùng cuộn, định vị Floating UI cố định, không bị khung nhỏ cắt mất.
- Sửa Esc khi menu đang mở trên mobile: chỉ đóng menu, không đóng cả panel
  Sổ tay. Chèn khối thật vẫn hoạt động, không đổi thành nút minh họa.

**39/39** kiểm tra panel và **57/57** hồi quy trang Sổ tay đạt với API doubles.
Có kiểm hình học header, khung vuông cao hết trang, popup trên desktop/mobile,
chèn khối, soạn/lưu, bản nháp và lỗi API. Không có JavaScript exception/request
ngoài fixture. Typecheck, lint, parity và build đạt; không kiểm chất lượng
provider hoặc lưu DB production trong lượt UI này. Receipt lỗi Esc trước sửa
vẫn giữ trong `fe/test-results`.

[Panel](evidence/2026-11-03/fe-notebook-dock/panel-result.json),
[trang Sổ tay](evidence/2026-11-03/fe-notebook-dock/page-result.json),
[dock trợ lý](evidence/2026-11-03/fe-notebook-dock/notebook-editor-assistant-dark.png),
[menu gọn](evidence/2026-11-03/fe-notebook-dock/notebook-panel-insert-menu.png),
[menu mobile](evidence/2026-11-03/fe-notebook-dock/notebook-panel-mobile-insert-menu.png).

## 37. Nút Tác vụ trên header và đưa câu trả lời vào Sổ tay (03/11)

- Chuyển icon sách mở Tác vụ lên header Chat, bỏ nút trùng ở sidebar/rail và
  điều hướng mobile. Giữ thao tác đóng/mở, nguồn và model hiện tại; các panel
  Sổ tay, Bộ nhớ, Ảnh, Tìm kiếm vẫn luân phiên với Tác vụ.
- Dưới câu trả lời có icon trang giấy kèm bút, khác nút sửa tin nhắn. Bấm để
  mở trang nháp trong panel Sổ tay chứa nguyên Markdown của câu trả lời. Không
  tự gọi AI hoặc ghi máy chủ; phải bấm Lưu. Nếu đang có bản nháp, hỏi trước khi
  thay; chọn Giữ bản nháp không làm mất nội dung.
- Vùng viết có lề trái/phải cân nhau, tiêu đề thẳng hàng nội dung. Dòng chữ dài
  tự xuống dòng. Thu cụm chèn/kéo khối vừa phần lề, không còn cắt dấu `+`.

**51/51** ca panel và **26/26** ca điều hướng đạt trên trình duyệt với API
doubles, gồm desktop/mobile, giữ/thay bản nháp, nút `+` bấm thật và không tràn
ngang. Không có JavaScript exception/request ngoài fixture. **3/3** unit tests
bản nháp, lint, typecheck, structural parity và production build đạt. Build còn cảnh báo
chunk lớn; các kiểm tra này không thay thế kiểm thử lưu DB hoặc provider thật.

[Receipt panel](evidence/2026-11-03/fe-notebook-actions/panel-result.json),
[điều hướng](evidence/2026-11-03/fe-notebook-actions/navigation-result.json),
[desktop](evidence/2026-11-03/fe-notebook-actions/notebook-panel-inline-editor.png),
[mobile](evidence/2026-11-03/fe-notebook-actions/notebook-panel-mobile-editor.png).

## 38. Xem trước loại khối theo hover (04/11)

- Trên trang Sổ tay đầy đủ, rê chuột lên loại khối sẽ đổi mẫu xem trước ngay,
  không cần bấm. Phím mũi tên tiếp tục điều hướng; Enter chèn đúng mục đang
  hover. Lọc danh sách không giữ nhầm mục hover cũ.
- Trong tab Sổ tay bên phải Chat, Trang mới chỉ có danh sách chèn khối gọn,
  không có khung xem trước bên phải, kể cả khi hover. Không đổi cách lưu ghi chú.

Kiểm tra: **62/62** ca trang Sổ tay và **53/53** ca panel đạt với API doubles;
không có lỗi JavaScript/request ngoài fixture. Lint, typecheck và build đạt.
Build vẫn cảnh báo chunk lớn hiện có; đây là kiểm tra UI, không phải provider
hoặc lưu DB production.

[Receipt trang](evidence/2026-11-04/fe-notebook-hover/page-result.json),
[receipt panel](evidence/2026-11-04/fe-notebook-hover/panel-result.json),
[hover xem trước](evidence/2026-11-04/fe-notebook-hover/notebook-insert-hover-preview.png),
[menu trong Chat](evidence/2026-11-04/fe-notebook-hover/notebook-panel-insert-menu.png).

## 39. Nhóm nút bên trái header Chat (04/11)

Chuyển Ảnh, Bộ nhớ và Tìm kiếm sang trái, trước tên hội thoại. Tác vụ, Sổ tay
và Thông tin nhóm giữ bên phải; không thay đổi hành vi panel. **46/46** ca
trình duyệt với API doubles đạt, gồm header 52px trên desktop/mobile 320px,
390px và chuyển đổi panel. Không có JavaScript exception/request ngoài fixture.

[Receipt](evidence/2026-11-04/fe-chat-header-left/result.json),
[mobile](evidence/2026-11-04/fe-chat-header-left/chat-header-left-actions-mobile.png).

## 40. Tiến độ theo người học và đầy đủ loại bài học (04/11)

- Bỏ thống kê kho, thành viên, bộ nhớ, xử lý tài liệu, cập nhật hội thoại và
  trạng thái sinh tác vụ khỏi Tiến độ. Giữ Tổng quan, Luyện tập, Lịch sử học,
  Hồ sơ học tập; header 52px và hàng nội dung gọn theo thiết kế mới.
- Danh sách bao gồm đủ 16 loại kết quả. Ngoài Quiz/Flashcard, mở đúng bài thi,
  Case, Hỏi đáp, Kế hoạch, Đề cương để tiếp tục làm và lưu qua API tiến độ cũ.
  Các loại đọc/xem/nghe/sơ đồ có nút tự xác nhận đã học/học lại, cả ở kết quả
  tác vụ trong Chat. Không ghi đè câu trả lời hoặc tự biến hoàn thành thành điểm.
- Kết quả dùng phân trang `limit/offset`, không tải từng thân bài để dựng danh
  sách. Giữ được phần dữ liệu đã tải nếu một nguồn lỗi; số liệu lỗi hiện chưa biết.
- Hồ sơ đọc đúng service hiện có của tác tử học tập, theo tài khoản/workspace:
  mục tiêu, thời gian có thể học, chủ đề cần ôn và độ đầy đủ của quan sát. Không
  suy ra năng lực từ số file hoặc lượt tạo kết quả. Tham khảo learning-records
  và LearnerProfileCard của DeepTutor, không sao chép API/store của repo đó.

Giới hạn rõ: lượt Quiz và trạng thái Flashcard là nguồn điểm/quan sát hiện có.
Bài tự luận, checklist và đánh dấu đã học được theo dõi như tiến độ, chưa phải
điểm chấm chuyên gia. Lịch sử artifact/deck là lần lưu gần nhất, không phải nhật
ký toàn bộ phiên học. Lượt này không thay thuật toán cá nhân hóa, không chứng
minh cải thiện learning gain hoặc việc mô hình tự huấn luyện sau mỗi lần dùng.

## 41. Chuông nhắc học cá nhân (04/11)

- Giữ thông báo tài liệu/tác vụ sẵn sàng, thất bại và đề xuất cần duyệt. Thêm
  nhắc thẻ đến lịch ôn, mục tiêu trong 3 ngày tới/quá hạn tối đa 7 ngày và bài
  có tiến độ dở đã lưu 1–30 ngày gần đây. Kiểm tối đa 100 deck/artifact gần nhất.
- Tận dụng công tắc bật/tắt hiện có: mặc định tắt, sau 18 giờ khi ứng dụng mở.
  Mỗi loại tối đa một thông báo mỗi ngày; còn cùng loại chưa đọc thì không nhắc
  lặp. UUID xác định + insert-on-conflict chống trùng khi nhiều request cùng đến.
- Có icon riêng và liên kết đúng bài/hồ sơ; chuyển workspace chỉ khi tài khoản
  còn quyền. Không đưa câu trả lời cá nhân vào nội dung thông báo. Không gửi
  email/push nền và không tự tạo tác vụ học. Request inbox cũ không được công
  bố sau khi đổi phiên đăng nhập. Lỗi đánh dấu đã đọc có thể thử lại.

Kiểm chứng chung: **48/48** ca trình duyệt dùng API doubles đạt, gồm mở đủ 16
loại, lưu/lỗi/tải lại Case, Quiz chấm server-contract, lịch ôn thẻ, giữ bài làm
khi đổi tab, hồ sơ sai tài khoản, phân trang 114 kết quả, mobile 320/390px và
chuông bật/tắt/mở đúng trang. Không có JavaScript exception/request ngoài fixture.
**46/46** kiểm tra backend về API/quyền, giữ nguyên bài làm, chống trùng nhắc,
ngưỡng thời gian và truy vấn PostgreSQL đạt. Phần lớn dùng doubles cho ranh giới
dịch vụ; ca PostgreSQL thật kiểm câu truy vấn, không thay phiên nghiệm thu hai
tài khoản hoặc đánh giá chất lượng học tập.
**111 unit tests** FE đạt; lint, typecheck, structural parity và build đạt,
build còn cảnh báo chunk lớn có sẵn. Các receipt lỗi trước đó được giữ nguyên.

Backend đã nạp API mới sau khi xác nhận không còn job/agent/stream hoạt động;
health và OpenAPI đạt. Không restart worker, không thay database schema, không
sửa `.env`. `frontend/` cũ chỉ đổi mô tả công tắc nhắc học cho backend dùng chung;
giao diện luyện tập mở rộng chỉ có ở `fe/`.

[Receipt trình duyệt](evidence/2026-11-04/fe-personal-learning/browser-result.json),
[JUnit backend](evidence/2026-11-04/fe-personal-learning/backend-tests.xml),
[danh sách loại bài](evidence/2026-11-04/fe-personal-learning/learning-all-types-dark.png),
[bài Case](evidence/2026-11-04/fe-personal-learning/learning-case-practice.png),
[hồ sơ](evidence/2026-11-04/fe-personal-learning/learning-personal-profile.png),
[mobile](evidence/2026-11-04/fe-personal-learning/learning-mobile.png),
[chuông](evidence/2026-11-04/fe-personal-learning/learning-notification-inbox.png).

## 42. Thay Tiến độ bằng Học tập và chỉnh vị trí nút Chat (04/11)

- Bỏ dashboard Tiến độ bốn tab và biểu đồ tổng hợp. Trang `/learning` dùng
  bố cục thư viện theo DeepTutor: bộ lọc nhóm/loại, tìm kiếm, ôn đến hạn và
  bài học gần đây dạng thẻ 8px, chữ 13px thường, header 52px. Sidebar, mobile
  và Jump to cùng dùng tên Học tập. Không có Mastery Path hoặc số liệu giả.
- Dùng lại API, đủ 16 loại kết quả và viewer/lưu bài hiện có. Quay về thư viện
  rồi mở lại cùng Quiz giữ đáp án chưa nộp. Hồ sơ/mục tiêu hiện có đọc qua
  popover ở header. `/analytics` chỉ còn redirect giữ query/hash, nên liên kết
  thông báo, Quiz, deck và artifact cũ vẫn mở đúng nội dung.
- Backend hành trình, mục tiêu/đề cương/phiên học, rubric, bằng chứng độc lập,
  cập nhật năng lực, lịch ôn và đối sánh quyết định được thêm thành 10 mục
  **LEARN-BE-01..10** trong [plan chính](../../IMPLEMENTATION_PLAN.md). Tất cả
  để trống checkbox, làm sau. Không đổi API/server, database, `.env`, Docker
  hoặc frontend cũ trong lượt này; không đồng nhất UI mới với adaptive learning.
- Sửa hiểu nhầm chữ “trái”: ba nút Ảnh / Bộ nhớ / Tìm kiếm nằm **ngay bên
  trái nút Tác vụ trong cụm phải**, rồi đến Sổ tay / thông tin nhóm. Breadcrumb
  và tiêu đề Chat ở đầu trái như cũ. Chỉ đổi vị trí, giữ các handler/panel.

Kiểm: **112/112** unit FE; lint, typecheck, parity và production build đạt.
Browser dùng API fixtures: **57/57** ca Học tập và **46/46** ca header/panel,
gồm 320/390px, đúng thứ tự nút, panel không dim/che Chat, chuyển Studio không
khựng, đủ viewer, lưu/lỗi/reload, phân trang và link thông báo. Không exception
hoặc request thoát fixture. Build vẫn có cảnh báo chunk lớn có sẵn. Không chạy
lại campaign tổng, provider thật hoặc chứng minh hiệu quả học tập.

[Receipt Học tập](evidence/2026-11-04/fe-learning-hub/learning-browser.json),
[receipt header](evidence/2026-11-04/fe-learning-hub/header-browser.json),
[giao diện sáng](evidence/2026-11-04/fe-learning-hub/learning-hub-light.png),
[giao diện tối](evidence/2026-11-04/fe-learning-hub/learning-all-types-dark.png),
[mobile](evidence/2026-11-04/fe-learning-hub/learning-mobile.png),
[header đã chỉnh](evidence/2026-11-04/fe-learning-hub/chat-header-actions-desktop.png).

## 43. Port cách chia không gian Học tập của DeepTutor (04/11)

Mục 42 mới đổi danh sách output thành card, chưa đúng yêu cầu tổ chức học tập.
Lượt này thay bố cục đó, không tiếp tục thêm bộ lọc tác vụ vào trang chính.

- Port cấu trúc `LearningDashboard`, `NewLearningPage`, `LearningWays` và thẻ
  ngang `LearningCard` của DeepTutor thành React Router, giữ Apache-2.0 tại
  `fe/third-party/DeepTutor`. Dùng token/chữ 13–14px và bo 8px của workspace,
  không copy transport, store, auth hoặc learning runtime của upstream.
- `/learning` có bốn lối vào Sách học tập, Lộ trình học, Luyện tập, Đọc học
  liệu; phía dưới là bài đến hạn và hoạt động thực sự có lần làm/lưu. Không
  có dropdown 16 loại hay danh sách mọi output vừa sinh ở trang chính.
- `/learning/new` là trang bắt đầu riêng. Sidebar khi ở Learning có điều
  hướng con tới từng thư viện, không phải thay một filter trong cùng trang.
- Luyện tập giữ Quiz/Flashcard/đề thi/Case/hỏi đáp, trạng thái đến hạn/đã làm
  và API lưu bài hiện có. Đọc có nguồn thật mở Reader nhiều tab và các bài
  đọc/bài giảng/kế hoạch đã lưu. Hai thư viện giữ đủ 16 viewer và phân trang.
- Books mới có khung rỗng, tạo sách disabled. Mastery đọc mục tiêu thật hiện
  có; chi tiết không dựng module/phiên học giả, tạo path disabled. Study Guide
  không đổi thành book, Study Plan không đổi thành Mastery Path. Backend làm
  sau trong **LEARN-BE-01..11**, thêm hợp đồng sách theo chương/trang.
- Giữ deep link cũ, profile popover và lời nhắc; quay về thư viện rồi mở lại
  Quiz giữ đáp án chưa nộp. Không sửa BE, DB, `.env`, Docker, FE cũ hoặc port.

Kiểm: **112 unit tests**, lint, typecheck, structural parity và build đạt.
**72/72 browser checks** dùng API doubles: các URL/sidebar, trạng thái chưa
khả dụng, nguồn mở đúng Reader, đủ viewer, lưu/lỗi/reload, phân trang, giữ đáp
án, thông báo và sáu màn hình ở 320/390px. Không exception hoặc request thoát
fixture. Đã xem ảnh sáng/tối/mobile; còn cảnh báo bundle lớn có sẵn. Không lấy
UI này làm bằng chứng backend Mastery/Books hoặc hiệu quả học tập đã hoàn tất.

[Receipt](evidence/2026-11-04/fe-learning-spaces/browser-result.json),
[trang chính](evidence/2026-11-04/fe-learning-spaces/learning-hub-light.png),
[Bắt đầu học](evidence/2026-11-04/fe-learning-spaces/learning-new.png),
[Lộ trình](evidence/2026-11-04/fe-learning-spaces/learning-mastery.png),
[Đọc học liệu](evidence/2026-11-04/fe-learning-spaces/learning-reading.png),
[Luyện tập](evidence/2026-11-04/fe-learning-spaces/learning-practice-library.png),
[mobile](evidence/2026-11-04/fe-learning-spaces/learning-mobile.png).

## 44. Học tập gọn, lịch và bảng việc có backend thật (04/11)

Yêu cầu mới thay bố cục mục 43: bỏ Sách học tập/Đọc học liệu và điều hướng
con tương ứng. Kho nguồn và Reader vẫn giữ nguyên, không xóa học liệu.

- Trang chính giữ mục tiêu, bài đến lịch ôn, hoạt động đã học; Luyện tập mở
  đủ 16 loại kết quả, giữ đáp án chưa nộp và lưu bài bằng API cũ.
- Header 52px, chữ thường như Chat. Icon Lịch/Việc học mở luân phiên khung
  350px, đẩy nội dung, không dim nền. Mở rộng chừa sidebar, khung cao hết
  vùng nội dung. Biểu mẫu là popover; có xác nhận bỏ draft/xóa.
- Việc học: trạng thái cần làm/đang học/hoàn thành, ghi chú, hạn, liên kết
  bài luyện/mục tiêu/hội thoại, archive/restore, lọc/tìm, phân trang và kéo cột
  khi mở rộng. Hoàn tất việc không tự tạo điểm năng lực.
- Lịch: ngày/tuần/tháng/agenda, buổi có giờ/cả ngày, lặp ngày/tuần/tháng theo
  múi giờ. Sửa/xóa một lần hoặc cả chuỗi; sửa chuỗi giữ ngày gốc, đặt lại
  ngoại lệ có thông báo rõ. Xuất ICS theo khoảng đang xem. Hạn việc/mục tiêu
  và lịch ôn dùng dữ liệu thật, không sinh sự kiện học giả.
- Backend mới dùng PostgreSQL, phiên đăng nhập và membership hiện có. Dữ
  liệu cá nhân, UUID chống POST trùng, row lock/version trả 409 khi stale,
  kiểm quyền bài liên kết. Migration `learning_planner_v1` đã áp dụng, schema
  check sạch. Port recurrence từ DeepTutor với Apache-2.0, không lấy SQLite
  hoặc cơ chế auth của repo tham khảo.
- Chuông nhận các mốc nhắc buổi học được người dùng cấu hình khi app mở;
  chống trùng bằng khóa bền vững. Không tuyên bố push/email hay scheduler
  ngoài app. Không đồng nhất lịch/việc này với Mastery Path hoặc learning gain.

Xác minh backend: **43 tests đạt**, có PostgreSQL thật và vòng migration
upgrade/downgrade/upgrade trong schema tạm được rollback. Smoke HTTP trên
API đang chạy xác nhận tạo/lưu/đọc/sửa/xóa, recurrence/ICS, stale version và
token sai; tài khoản/kho thử đã được xóa, không gọi AI. Chỉ restart backend
sau khi xác nhận job/stream rỗng; không restart worker, sửa `.env` hoặc đổi port.

Frontend: **112 unit tests**, typecheck, lint, structural parity và build đạt.
**75/75 browser checks** đạt: đủ viewer, lưu/lỗi/reload, draft, phiên bản,
panel độc quyền/chiều cao, 320/390px và desktop. API doubles được ghi rõ trong
receipt; smoke HTTP và PostgreSQL được kiểm riêng. Build còn cảnh báo bundle
lớn có sẵn, không phải lỗi runtime.

Ảnh và receipt trình duyệt lưu cùng mục
[`fe-learning-planner`](evidence/2026-11-04/fe-learning-planner/index.html).
Các kiểm tra này chỉ xác nhận phạm vi thay đổi, không thay campaign toàn hệ
thống hay bằng chứng hiệu quả học tập. Plan chính, API, ERD và attribution đã
cập nhật; phần hành trình/đối sánh nghiên cứu LEARN-BE vẫn tách riêng.

## 45. Học tập hai cột, Hồ sơ rõ nghĩa và Studio tại chỗ (04/11)

Theo các yêu cầu tiếp theo, thay màn chính/thư viện riêng ở mục 44 bằng:

- `/learning` mở danh sách bài bên trái và khung làm bài bên phải. Đủ 16 loại
  kết quả, tìm/bộ lọc và trạng thái đến hạn/đã làm. Bài đang chọn có dấu riêng.
  Điện thoại chuyển qua khung làm, quay lại danh sách giữ đáp án cùng Quiz.
- Tìm kiếm và combobox nằm cùng hàng; Kết quả đã tải và Xem thêm cùng hàng.
  Không hardcode 73/73: số lấy từ API. Xem thêm hiển thị phần đã tải, tải trang
  kế tiếp khi cần; giữ tổng thật và offset.
- Hồ sơ đổi từ popover sang khung Về bạn theo bố cục DeepTutor. Mục tiêu,
  thời gian và hạn học có nhãn riêng; kiến thức đã luyện là phần riêng với
  số lần và ngày ghi nhận. Không dựng ô nhập tuổi/lớp/cách học chưa có API.
- Tạo bài ôn mở Studio hiện có ngay trong Learning: chọn nguồn/model, cấu
  hình, kết quả nhiều tab và tab quay lại Học tập; không chuyển sang Chat.
  Các khung Hồ sơ/Tác vụ/Lịch/Việc mở luân phiên, không có nền tối chặn trang.
- Bỏ nút phóng to và chuyển khung ở header Lịch/Việc; chỉ giữ đóng. Header
  trang và panel vẫn 52px, chữ 14px thường, đường viền đồng bộ Chat.
- Đã tạo kho riêng **Demo học tập** cho tài khoản Thế Hoang theo xác nhận:
  2 mục tiêu, 2 Quiz, 1 bộ thẻ, 14 artifact, 4 việc, 4 lịch. Dữ liệu có nhãn
  `[Demo]`, metadata `demo_ui_only`, seed có ID cố định/chạy lại không trùng.
  Không gọi AI, không sửa dữ liệu kho khác. Audio/video chỉ là kịch bản mẫu,
  không giả có file MP3/MP4; điểm/lần học mẫu không dùng làm nghiên cứu.

Kiểm: **93/93 browser checks** dùng API doubles, gồm đủ viewer, lưu/lỗi/reload,
giữ đáp án, pagination, hai hàng điều khiển, Hồ sơ/Studio và mobile 320/390px.
**17/17 kiểm browser với API/PostgreSQL thật** trên kho Demo: nội dung từng
khung, thao tác mở bài bên phải, Studio tại chỗ và quay lại danh sách mobile.
Phiên kiểm tạm đã thu hồi, không lưu token vào receipt. Lint, typecheck,
structural parity, **112 unit tests** và production build đạt; còn cảnh báo
bundle lớn có sẵn. Không chạy lại toàn bộ campaign hoặc đối sánh nghiên cứu.

[Ảnh và receipts](evidence/2026-11-04/fe-learning-master-detail/index.html).

## 46. Header khung làm bài và bỏ tiêu đề lặp (04/11)

- Khung phải có header 52px, tiêu đề 14px thường như Chat. Bỏ dòng tên bài và
  đường phân cách lặp trong nội dung; chuyển nút Đánh dấu đã học/Học lại lên header.
- Bỏ nút chữ Danh sách bài học; mobile giữ mũi tên quay lại. Quiz/thẻ có khung
  bo 8px, căn giữa; ẩn dòng Tiếp tục luyện tập bị thừa.
- Không hiển thị mục Nguồn học liệu trong khung luyện tập. Dữ liệu nguồn và
  viewer ở các nơi khác không thay đổi; cơ chế lưu trạng thái giữ nguyên.

Kiểm tra: **41/41 browser checks** dùng API doubles, gồm 14 artifact, thao tác
lưu trạng thái và mobile 320/390px. **18/18 checks với API thật** trên kho Demo,
không sinh AI; phiên kiểm tra tạm đã thu hồi. **112 unit tests**, typecheck,
lint, structural parity và production build đạt; còn cảnh báo bundle lớn.
Không chạy lại campaign toàn hệ thống hoặc thực nghiệm nghiên cứu.

Receipts cục bộ trong `fe/test-results/`:
`workspace-2026-11-04T06-18-40.721Z` và
`learning-demo-live-2026-11-04T06-21-11.646Z` (kèm ảnh từng lượt).

## 47. Gom kết quả vào Học tập, tab bền qua điều hướng (04/11)

Thay đổi tiếp theo thay thế cách đặt nút/khung ở mục 46:

- Bỏ nút mở Studio trên header Chat; giữ các URL tương thích. Tạo tác vụ ở
  Học tập, kết quả Studio mở cùng khung bài làm thay vì viewer thứ hai.
- Header khung phải là thanh tab có tên bài, đóng riêng, menu tab dư và nút
  Đóng tất cả. Không cuộn ngang. Chuyển tab/trang rồi quay lại giữ các viewer
  đang mở, đáp án Quiz và Case chưa lưu trong phiên app; đổi user/kho reset scope.
  Đóng tab không xóa dữ liệu. Không tuyên bố bản nháp bài làm tồn tại sau F5.
- Tải xuống, xóa có xác nhận, lưu vào Sổ tay và đánh dấu đã học chuyển vào
  từng item trái. Quiz/Flashcard không có nút tự đánh dấu năng lực; giữ chấm
  đáp án và lịch ôn thật. Lỗi lưu/xóa không làm mất item.
- Header Học tập có nút mở trang Sổ tay nháp. Nút FilePenLine cạnh Đóng tất cả
  chuyển Markdown văn bản hoặc phần bài tập đã bôi đen vào nháp; video bị từ
  chối. Không tự lưu DB, hỏi trước khi thay nháp. Khung này không có Gợi nhớ
  theo hội thoại; bên Chat giữ nguyên. Podcast: hai nhãn player/lượt thoại 12px.

Kiểm tra phạm vi: **61/61 browser checks** với API doubles trong
`fe/test-results/workspace-2026-11-04T07-02-54.209Z`; **20/20 checks API thật**
trên kho Demo trong `learning-demo-live-2026-11-04T07-21-36.335Z`.
Phiên kiểm tra tạm đã thu hồi. Dữ liệu Demo tổng hợp, không sinh AI và không
thay bằng chứng nghiên cứu. Các lượt lỗi trước được giữ, không đổi thành PASS.

## 48. Tác vụ thật trong Trợ lý Sổ tay (04/11)

- Thay hai lệnh Quiz/Flashcard văn bản bằng đủ **16 loại Study** dạng nút có
  icon. Chọn mở popover cấu hình với snapshot nội dung trang, yêu cầu, số câu/
  thẻ nếu phù hợp, model và ngôn ngữ đầu ra. Có Auto hoặc model khả dụng,
  Tiếng Việt/English; giữ lựa chọn giữa các tác vụ, không fallback model ngầm.
- Gửi API tạo run hiện có với idempotency key. Retry cùng cấu hình giữ key;
  thay cấu hình tạo key khác. Không sửa/lưu trang chỉ vì tạo tác vụ. Nội dung
  quá 60.000 ký tự báo lỗi, không cắt. So sánh cần chọn rõ ít nhất hai học liệu.
- Sau khi server nhận mới có thẻ run dùng chung Chat, poll trạng thái thật;
  giữ cả lỗi/hủy. Học ngay mở đúng Quiz/Deck/Artifact trong Học tập. Thẻ theo
  trang/user/kho giữ trong sessionStorage; run/output do backend lưu thật.
- Các lệnh giải thích/viết tiếp vẫn dùng AI-edit cũ; chưa phải Dito nhiều lượt,
  thread theo block hoặc proposal có version. NOTE-01..08 tiếp tục là backlog.

Kiểm chứng bằng API doubles; không dùng trạng thái DONE giả lập trong browser
để tuyên bố đã chạy thành công live AI/media. Regression Sổ tay hiện có đạt
**62/62 checks** trong `workspace-2026-11-04T07-21-48.453Z`.
Lượt kiểm tạo tác vụ/config model-ngôn ngữ đạt **69/69 checks** trong
`workspace-2026-11-04T07-25-52.349Z`: 16 loại, đúng nguồn/model/ngôn ngữ,
retry cùng key, trạng thái lỗi/hủy/DONE, mở lại thẻ và form 320/390px.
**118 unit tests**, typecheck, lint, structural parity và build đạt; build
còn cảnh báo bundle lớn có sẵn. Không restart Docker hoặc sửa `.env`.

[Ảnh cấu hình, Học tập và receipts](evidence/2026-11-04/fe-learning-tabs-notebook/index.html).

## 49. Đối chiếu Lịch và Việc học với DeepTutor (04/11)

Đã đọc lại `DeepTutor/web/features/tasks/components/KanbanBoard.tsx` và
`web/features/calendar/components/{CalendarPage,EventEditor,TimeGrid}.tsx`.
TheDocAI dùng `LearningPlanner.tsx` và API PostgreSQL riêng, không copy toàn app:

- Việc học: ba trạng thái, kéo thả, hạn, ghi chú, liên kết bài, archive và CRUD.
  Cốt lõi tương tự DeepTutor, nhưng chưa port trình đổi màu cột và mọi bộ lọc.
- Lịch: ngày/tuần/tháng/agenda, buổi cả ngày/có giờ, lặp, sửa/xóa một lần/cả
  chuỗi, liên kết việc và xuất ICS. Ngày/tuần hiện trình bày danh sách, không
  phải TimeGrid kéo di chuyển/co giãn giờ như DeepTutor.
- Chưa có quản lý nhiều calendar/màu/layer hoặc nhiều mốc nhắc tùy chỉnh cho
  một buổi. Nhắc hiện là in-app khi mở app, không tuyên bố gửi ngoài app.

Vì vậy đây là **bản planner rút gọn**, không gọi tương đương 100% DeepTutor.
Receipt backend 43 tests trước đó ở mục 44 vẫn là lịch sử; lượt đối chiếu này
không chạy lại backend/soak hoặc chứng minh hiệu quả cá nhân hóa.

## 50. Form tác vụ, hồ sơ gọn và bỏ nút Sổ tay ở thanh kết quả (04/11)

- Theo yêu cầu mới nhất, **bỏ nút Sổ tay cạnh Đóng tất cả tab** và handler
  chép nội dung/bôi đen riêng của nút này. Giữ nút mở trang nháp trên header
  Học tập, lưu ở từng item và lưu câu trả lời Chat. Thay thế quy tắc ở mục 47.
- Sổ tay và Studio dùng chung `studyTaskCatalog.ts`, không còn mẫu yêu cầu
  rút gọn riêng. Ô số câu/thẻ rộng toàn form; đề thi có số câu trắc nghiệm và
  tự luận độc lập, gửi đúng từng số và tổng. Có mức tóm tắt và khôi phục mẫu.
  Giữ model/ngôn ngữ, snapshot nguồn, UUID retry và thẻ run hiện có.
- Hồ sơ gom nhận định, số lượt và ngày vào từng chủ đề gọn. Icon cấu hình mở
  form mục tiêu ngay trong dock: tên, phút/ngày, hạn; thêm mục tiêu khi cần.
  Dữ liệu lưu LearningGoal thật qua API planner, ACL cá nhân/kho, row lock và
  revision conflict; không cho sửa điểm hoặc giả kết quả học tập. Tham khảo
  composition cấu hình DeepTutor, chưa port các preference tuổi/lớp/cách học.

Kiểm phạm vi: **57/57 browser checks** tab kết quả/item/điều hướng; **92/92**
form và thẻ tác vụ; **11/11** hồ sơ, xung đột và mobile 320/390px. Đây là
API doubles, không chứng minh live generation. Receipts tại `fe/test-results/`:
`workspace-2026-11-04T07-42-41.822Z`, `workspace-2026-11-04T07-48-22.174Z`,
`workspace-2026-11-04T07-43-26.765Z`.

**4/4 kiểm browser với API/PostgreSQL thật** tạo/sửa mục tiêu và giữ sau F5
trên kho Demo; mục tiêu thử đã xóa đúng scope và phiên tạm đã thu hồi:
`learning-demo-live-2026-11-04T07-47-15.244Z`. Không gọi AI hoặc sửa mục tiêu
cũ. API được restart riêng sau khi xác nhận 0 job active; worker/volume giữ nguyên.

Backend planner đạt **31 tests**; FE **116 unit tests**, typecheck, lint,
structural parity và production build đạt, còn cảnh báo bundle lớn có sẵn.
Lượt browser `07-47-00.073Z` có một kiểm tra đồng bộ polling chưa chờ đủ hai
thẻ lỗi/hủy; đã sửa điều kiện chờ đủ trạng thái rồi chạy lại đạt ở receipt
`07-48-22.174Z`. Giữ nguyên receipt lỗi, không đổi thống kê campaign/nghiên cứu.

## 51. Gom thêm mục tiêu vào Cấu hình hồ sơ (05/11)

Bỏ dấu `+` ở dòng Về bạn. Thêm mục tiêu nằm trong phần Cấu hình, mở qua
icon trên header hồ sơ; sửa mục tiêu hiện tại vẫn là mặc định. Chuyển sang
tạo mới có xác nhận nếu đang sửa chưa lưu. Không đổi nút tạo tác vụ trên
header Học tập, API hoặc dữ liệu cũ.

Kiểm browser với API doubles: **15/15**, gồm tạo mục tiêu thứ hai, hủy bỏ
thay đổi, xung đột lưu và mobile 320/390px. Receipt:
`fe/test-results/workspace-2026-11-04T18-49-51.766Z` (tên thư mục dùng UTC;
ngày địa phương 05/11). Không chạy lại live-provider hoặc toàn campaign.

## 52. Thu gọn tiêu đề trong Hồ sơ học tập (05/11)

Về bạn, Kiến thức đã luyện và từng tên chủ đề có mũi tên thu/mở, mặc định
mở; dùng native details/summary hỗ trợ chuột, Enter và Space. Không đổi tên
chủ đề từ dữ liệu: Phân tích dữ liệu là một concept đã luyện, không phải
dashboard Phân tích học tập cũ hoặc mục mới có dữ liệu giả.

Browser API doubles **22/22**, bao gồm 7 kiểm tra tiêu đề/thu mở bổ sung,
cấu hình, lỗi lưu, bảo vệ bản nháp và mobile 320/390px. Receipt và ảnh:
`fe/test-results/workspace-2026-11-04T18-56-26.024Z` (UTC, địa phương 05/11).
Không sửa backend, restart Docker hoặc gọi AI.

## 53. Phân tích cách hệ thống hiểu người học (05/11)

Thêm mục Phân tích thu/mở, mặc định mở giữa Về bạn và Kiến thức đã luyện.
Tổng hợp từ concept có lượt luyện hợp lệ trong hồ sơ cá nhân của kho hiện
tại: kết quả tích cực, cần ôn và thiếu bằng chứng; dùng cùng phân loại với
chi tiết chủ đề. Không lấy mục tiêu/thời lượng tự khai làm kết quả đánh giá,
không suy ra sở thích hoặc tiến bộ theo thời gian từ dữ liệu chưa có. Chưa
có lượt luyện thì hiển thị chưa đủ bằng chứng; đây là tổng hợp xác định từ
API hiện có, không phải một lượt gọi LLM hoặc tính năng học thích ứng mới.

Kiểm: **28/28 browser checks** với API doubles (thu/mở, bàn phím, dữ liệu
trống, tách mục tiêu khỏi quan sát, cấu hình và mobile 320/390px), **118 unit
tests**, typecheck, lint và build đạt; còn cảnh báo bundle lớn. Receipt/ảnh:
`fe/test-results/workspace-2026-11-04T19-03-40.508Z` (UTC, địa phương 05/11).
Đã sửa outline offset cũ còn 2px về 1px theo test focus. Receipt browser
`19-02-38.350Z` giữ nguyên lỗi script dùng scrollIntoView sai API; đã sửa
script và chạy lại. Không sửa backend hoặc chạy live AI/campaign tổng.

## 54. Nhiều mục tiêu hiển thị rõ và nguồn Phân tích (05/11)

Về bạn hiển thị toàn bộ mục tiêu cá nhân đang active, từng mục thu/mở với
thời lượng và hạn riêng. Cấu hình có combobox chọn mục tiêu cần sửa, giữ
Thêm mục tiêu ở bên trong; đổi mục tiêu/tạo mới phải xác nhận nếu chưa lưu.
Không thay đổi dữ liệu mục tiêu khác khi lưu một mục.

Đã đối chiếu `LearnerProfileService.load`: hồ sơ tổng hợp LearnerMastery,
LearningObservation và lịch sử Quiz/Flashcard đã lưu, theo user/workspace.
Không đọc Conversation/messages, không dùng lịch sử xem trang hoặc đánh
dấu hoàn thành để suy ra năng lực. Phân tích là tổng hợp hồ sơ trên toàn kho,
chưa tách bằng chứng theo từng mục tiêu và chưa có suy luận từ chat. Ghi
nguồn và giới hạn này ngay trong mục Phân tích; nối ngữ cảnh Chat/hành trình
vẫn thuộc LEARN-BE-02/05/09, không tự coi mọi tin nhắn là bằng chứng đã học.

Browser API doubles **34/34** kiểm nhiều mục tiêu, sửa riêng, đổi mục tiêu có bản nháp,
reload, thu/mở, provenance, cold start và mobile; receipt/ảnh:
`fe/test-results/workspace-2026-11-04T19-11-10.110Z` (UTC, địa phương 05/11).
Lint/build đạt, bundle lớn là cảnh báo có sẵn. Không sửa backend hoặc gọi AI.

## 55. Chat, hoạt động thật và Phân tích có căn cứ (05/11)

- Đã đọc DeepTutor `deeptutor/capabilities/mastery/tools.py` (mastery_profile)
  và `learning/service.py` (record_learner_profile): tách tự khai/quan sát,
  nguồn phiên/lượt, đính chính có revision; không suy ra hiểu bài từ im lặng.
- Thêm LearnerContextService đọc tối đa 100 tin user trong 30 ngày của đúng
  user/workspace. Yêu cầu dạy học VI/EN được nhận diện bằng quy tắc bảo thủ,
  có ID tin/hội thoại, ưu tiên yêu cầu mới và phủ định. Bỏ nội dung trợ lý,
  kho khác/người khác, hội thoại xóa, trích dẫn/code, giả định và tin quá dài.
  Chỉ trả nhãn kiểm soát + ID, không gửi raw chat sang provider hoặc ghi bộ
  nhớ tự động. Xóa tin/hội thoại có hiệu lực khi tải lại hồ sơ.
- Hoạt động gần đây gồm bài có câu trả lời/checklist thật đã lưu và việc học
  tự đánh dấu hoàn tất. Không tính chỉ sinh output, lên lịch hoặc mở trang
  thành học thành thạo. Nội dung này tách khỏi signals/mastery; Agent đọc cùng
  hồ sơ bổ sung nhưng policy đánh giá năng lực không lấy số chat làm điểm.
- Phân tích gọn: yêu cầu hỗ trợ gần đây (link hội thoại), chủ đề cần ôn/
  tích cực/thiếu bằng chứng, hai lượt cùng Quiz nếu cùng thang điểm, bước học
  tiếp từ LearningDecisionEngine hiện có và tối đa hai hoạt động mới nhất.
  Nguồn/giới hạn nằm trong Cơ sở nhận định thu gọn; chưa có dữ liệu không bịa.
  Điều kiện nhận định thêm >=2 lượt và source ID, không chỉ confidence.
- Item Kiến thức đã luyện bỏ đường ngang, nền nhẹ bo 6px và chữ nhỏ hơn nhóm;
  Về bạn hiển thị mục tiêu gọn, phút/hạn cùng dòng. Quay lại Học tập tải lại
  dữ liệu cá nhân mà không hủy viewer/bài làm đang mở.

Kiểm: **57 backend tests** (DB/HTTP thật + unit, ACL user/workspace, sửa/xóa
chat, giới hạn lịch sử, không ghi mastery từ chat/hoạt động, trend và policy),
**41/41 browser checks** với API doubles, **7/7 browser checks với API/DB thật**
trên kho Demo. Hội thoại/bài thử đã xóa và phiên tạm đã thu hồi. Receipts:
`fe/test-results/workspace-2026-11-04T19-34-29.675Z`,
`fe/test-results/learning-demo-live-2026-11-04T19-32-37.925Z`;
JUnit backend: `/tmp/learner-context-20261105.xml` trong container API.
FE **119 unit tests**, typecheck, lint, structural parity và build đạt; vẫn có cảnh báo
bundle lớn. API restart riêng sau khi xác nhận 0 job active, worker giữ nguyên.

Phạm vi trung thực: đây là ngữ cảnh có quy tắc và dữ liệu thực, **không phải
LLM suy luận toàn văn hay toàn bộ DeepTutor mastery_profile**. Chưa tự ghi
ưu tiên lâu dài, chưa gắn toàn bộ bằng chứng theo từng mục tiêu, chưa đánh
giá learning gain. LEARN-BE-02/05/09 chỉ tiến thêm một phần, không tích hết.

## 56. Cài đặt cá nhân thống nhất và menu workspace (09/11)

- Tham khảo rail/detail của DeepTutor `web/components/settings/WorkspaceShell.tsx`.
  Cài đặt dùng một header 52px/14px thường, nội dung bên phải cuộn riêng:
  hồ sơ, giao diện, bảo mật, workspace, models, Cloud Code, API key, hoạt động,
  lưu trữ và kết nối hệ thống. Không còn trang AI ba cột hoặc mục Quản trị.
- Di chuyển phần tài khoản sang `components/settings/AccountSettings.tsx`;
  giữ OTP/đổi mật khẩu, logout, language/theme, lịch sử và hội thoại lưu trữ.
  Bỏ nhãn vai trò trong hồ sơ/sidebar. `WorkspaceSettings.tsx` tạo/đổi tên/xóa
  qua API self-service, kiểm owner và xác nhận xóa; không dùng API admin.
  API lỗi không xóa item hoặc bản nháp. Tạo kho nằm trong Cài đặt / Workspace.
- `AIConfig.tsx` hiển thị từng mục models/accounts/keys trong khung chung;
  giữ nguyên controller state/effect/OAuth/cache và các handler mutations.
  Giữ tìm/lọc, nhiều key, kiểm Account ID, test key và quyền account theo API.
  Quota đổi sang Dialog accessible, Escape đóng; Enter trên nút con không mở
  kèm quota. Các icon có tên/tooltip, model quota được làm tròn khi hiển thị.
- Workspace popover có danh sách kho/dấu chọn, dòng Quản lý workspace và
  Cài đặt theo DeepTutor; bỏ hai nút footer cũ và bánh răng ngoài sidebar.
  Vị trí ngoài để dành Agent, chưa có nút/Agent giả. Dòng quản lý/cài đặt nằm
  ngoài vùng cuộn danh sách kho. Mobile đóng drawer khi đổi mục cùng trang.
- URL `/ai-config` chuyển tới `/settings?section=models`; `/users` và
  `/workspaces` tới `/settings?section=workspaces`. Không mount Users cũ.
  Backend role/schema và ACL vẫn giữ, không cấp admin cho mọi người hoặc
  khẳng định đã xóa mô hình quyền server. UI thành viên/chia sẻ nhóm để sau.

Kiểm: Settings **57/57 browser checks** với API doubles, ảnh desktop/mobile
320/390px, theme/language, lỗi lưu key/xóa kho, xác nhận, quyền và link cũ:
`fe/test-results/workspace-2026-11-09T11-29-25.626Z`.
Menu workspace có lượt riêng **15/15** keyboard/mobile/route, trước bổ sung
stress danh sách dài: `fe/test-results/workspace-2026-11-09T11-34-27.437Z`.
Sau bổ sung, **17/17** với 26 workspace; cuộn danh sách thật bằng mouse wheel
và đo vị trí Cài đặt không đổi, desktop/mobile vẫn thao tác được:
`fe/test-results/workspace-2026-11-09T11-36-49.752Z`.
Các lượt lỗi trước vẫn được giữ, gồm lỗi code đã sửa và race harness khi
chưa đợi menu/dialog hoàn tất. Không xóa receipt để đổi thống kê.

FE 119 unit tests, typecheck, lint, structural parity và build đạt. Parity
so sánh AST toàn controller AI trước nhánh render và giữ handler/value/disabled,
không ép JSX cũ phải còn nguyên. Build còn cảnh báo bundle lớn có sẵn.
Không sửa `.env`, không restart backend/worker, không đổi key/tài khoản/dữ
liệu thật. Đây là kiểm UI/doubles, không phải live Google/SMTP/provider hoặc
nghiệm thu lại toàn campaign/research; không cộng tick vào 644 tiêu chí.

## 57. Cài đặt chi tiết và chuông nhắc học có căn cứ (09/11)

- Đối chiếu các mục navigation/Appearance/Workspace/Models của DeepTutor;
  áp dụng theo contract TheDocAI, không nhập backend auth/SQLite hoặc dựng
  cấu hình CLI/network/Agent chưa hoạt động. Rail chia Cá nhân, AI & model,
  Dữ liệu & hệ thống; header/điều hướng giữ kích thước cũ đã thống nhất.
- `AppearanceSettings.tsx` có preview sáng/tối, ngôn ngữ, cỡ chữ/giãn dòng
  nội dung Markdown Chat, số dòng và ngắt dòng code. Theme/ngôn ngữ giữ
  cơ chế browser-local; chữ/code lưu theo tài khoản qua `/preferences`.
  `PersonalDisplay.tsx` chỉ áp dụng token nội dung, không phóng to navigation.
- Models/API keys dùng registry trái và chi tiết phải; hiển thị ID/provider,
  loại/status và mô tả nếu catalog có. Không tự bịa context window/capability.
  Quota, nhiều key, Account ID, test key và controller AI giữ nguyên. Workspace
  mở chi tiết ngày tạo/policy và số liệu overview thật, tải khi được mở.
  Hoạt động có tìm/lọc trong tối đa 50 bản ghi API gần nhất, không gọi là toàn
  bộ audit history hoặc thống kê năng lực.
- Thêm `UserPreference`, migration `personal_preferences_v1` sau
  `learning_planner_v1`, schema/API GET/PUT `/preferences`. Chủ thể lấy từ
  phiên đăng nhập; không nhận user ID tùy ý. PUT khóa theo user và kiểm revision;
  ghi đè từ tab cũ trả 409. Chỉ chấp nhận các trường/giá trị hiển thị, múi giờ
  IANA và giờ 0..23 đã định nghĩa. Không sửa `.env` hoặc schema quyền.
- `NotificationSettings.tsx` lưu bật/tắt, giờ, múi giờ và từng loại nhắc:
  ôn thẻ/chủ đề, mục tiêu, việc học, bài đang làm dở, buổi học. Mặc định tắt;
  không tự chuyển cờ localStorage cũ thành chấp thuận mới. Bật và Lưu trong
  Cài đặt / Thông báo để dùng. Không thay cấu hình người thật khi kiểm thử.
- `/notifications/sync` phát riêng từng đối tượng/revision; một mục tiêu chưa
  đọc không chặn mục tiêu khác. Tên bài/mục tiêu/việc học, hạn/trạng thái hoặc
  mốc đã lưu và workspace có trong nhắc tương ứng. Nhắc buổi học đúng lịch đã
  cấu hình, không chờ giờ tổng hợp; kiểm tất cả workspace đang có quyền.
  Đồng bộ cùng giao dịch, ID ổn định chống phát lặp qua ngày/đã đọc.
  Chỉ nhắc bài có câu trả lời/checklist thật đã lưu, không nhắc chỉ tạo/mở bài;
  không đưa bài làm vào thông báo và không suy ra mastery từ hoạt động.
- `NotificationBell.tsx` thay polling/render cũ trong Header: lọc loại/chưa đọc,
  20 item mỗi lượt và tải thêm, thời điểm đầy đủ, mở rộng chi tiết, đọc một/tất
  cả, mở nội dung và tới cấu hình. API lỗi giữ danh sách và có thử lại; lỗi
  ghi đã đọc không giả thành công hoặc tự chuyển trang. Link chỉ nội bộ, các
  response bị chặn khi đổi phiên. Chỉ đồng bộ mỗi phút lúc tab đang hiển thị;
  không tuyên bố push/email khi đóng app. Inbox sắp xếp thêm ID để phân trang
  ổn định khi nhiều bản ghi cùng thời gian tạo.

**Kiểm chứng của snapshot mới:**

- FE **85/85 browser checks**, 28 ảnh, desktop/mobile 320/390px, không có
  uncaught error hoặc API không khai báo. Có kiểm lưu/reload, 409, timezone sai,
  lỗi key/xóa workspace, quota, model detail, lọc/tải thêm/đọc/retry và Escape.
  Lượt dùng API doubles: `fe/test-results/workspace-2026-11-09T12-09-07.291Z`.
  Hash source trước/sau bằng nhau; các receipt lỗi/harness trước vẫn giữ.
- Backend **34 tests** đạt, có PostgreSQL/HTTP trong process: tách user, schema,
  lưu cấu hình, revision, nhiều mục tiêu, bài chưa bắt đầu/đã nộp, chống lặp,
  category/ACL, lịch nhiều workspace trước giờ tổng hợp, cùng timestamp phân
  trang. JUnit: `evidence/2026-11-09-personal-settings.xml`.
- Smoke **15/15 kiểm API/DB local đang phục vụ** qua
  `evaluation.personal_settings_smoke`: hai tài khoản/workspace tạm, login,
  lưu/đọc, 409/422, sync ba nhắc cụ thể, lọc, chống lặp, foreign read 404 và
  đọc tất cả. Dọn tài khoản/workspace và dữ liệu cascade sau lượt thử.
  Receipt sau API reload cuối: `evidence/2026-11-09-personal-settings-live.json`.
- FE **119 unit tests**, typecheck, lint, structural parity, build đạt.
  Build vẫn cảnh báo chunk >500 KB. Password smoke có cảnh báo tương thích
  version metadata bcrypt/passlib sẵn có; login vẫn đạt, không đổi dependency
  trong container đang phục vụ chỉ để tắt cảnh báo.

Migration đã áp dụng; API được nạp lại riêng sau khi kiểm 0 job active và
không có key stream Chat active trong Redis. Worker, cổng FE **5174**, key/
tài khoản provider và dữ liệu học thật giữ nguyên. Cold start đầu tiên chưa
sẵn sàng đã làm smoke kết nối thất bại; chỉ lượt sau API healthy mới đạt,
không tính lần thất bại thành PASS.

Giới hạn: nhắc là snapshot theo dữ liệu/thời điểm phát, không phải Agent hiểu
toàn bộ hành vi. Giữ thông báo lịch sử, không viết lại/xóa hàng loạt thông báo
cũ; chưa có bộ giải quyết tự động mọi nhắc cũ khi đích thay đổi. Truy vấn có
giới hạn (tối đa 200 deck, 100 chủ đề/mục tiêu/việc/bài mỗi loại; lịch theo
contract planner), không phải soak/load hoặc cam kết phủ dữ liệu vô hạn.
Legacy reminder endpoints còn cho client cũ, FE mới không poll chúng. Agent
Manager, model routing theo tác vụ và learner preferences đầy đủ vẫn thuộc
plan xây Agent; không tích thêm 644 tiêu chí hoặc đánh đồng nghiên cứu/SLO.

## 58. Rà soát cache/state trước khi bỏ frontend cũ (09/11)

**Chưa thể xóa `frontend/`.** Không sửa runtime, Docker hoặc `.env` trong
lượt này. Thêm probe `--state-cache-only` và
[báo cáo audit](../../reports/acceptance/FE_STATE_CACHE_RETIREMENT_REVIEW_2026_11_09.md),
backlog FE-RETIRE-01..06 ở implementation plan.

Probe **18/20**, còn hai FAIL đã tái hiện: tab khác đăng nhập tài khoản mới
không vô hiệu hóa phiên/cache của tab cũ; Learning giữ list artifact cũ khi
rời trang rồi quay lại. Logout trực tiếp/cross-tab, chặn response cũ, abort
stream, reset cache/timer/Studio/Bubble và giữ Chat draft/tab Learning đạt.
Receipt `fe/test-results/workspace-2026-11-09T12-21-33.461Z`; API doubles,
StorageEvent thật giữa hai tab, source hashes không đổi, không lỗi JS/API
ngoài fixture. Receipt trước có lỗi singleton Vite trong probe, không dùng
phần cross-tab đó làm bằng chứng; lỗi probe đã sửa trước lượt kết luận.

Chạy cả **14 file unit test: 132/132 đạt**, parity đạt 11 route/16 Study types.
Hai FAIL tích hợp không được miễn vì unit/parity đạt. Compose mặc định,
mount contract tests và parity vẫn phụ thuộc frontend cũ; `fe/` còn là dev
service tùy chọn. Chưa chuyển default deployment hoặc nghiệm thu toàn bộ FE.

## 59. Chuyển default sang fe và gỡ dần mã cũ (09/11)

Mục 58 là snapshot trước sửa; giữ nguyên receipt FAIL. Đã sửa **state FE**:
đổi auth từ tab khác tách phiên/cache cũ nhưng giữ token mới ở storage;
response auth đến muộn có generation fence. Learning tải lại list/detail
khi quay về, giữ runtime/tab/bài làm. Chat xóa cache sau 401/403/404/410,
Reader không hiện bản gốc/đoạn trích cũ khi query lỗi; đều có retry rõ ràng.
Không đổi RAG, chunk, embedding, scoring hoặc ACL. `Login.tsx`, `.env` và
chính sách tracking giữ nguyên. Các thay đổi BE preferences/notifications ở
mục 57 không phải phần bắt buộc của việc thay UI.

Default Compose hiện build `fe/Dockerfile.production`, chạy bundle tĩnh qua
Nginx trên **5173**, dev 5174 giữ nguyên. Có `/healthz`, API proxy không
buffer SSE/upload, HTML no-store và asset hash immutable. Chỉ reload FE,
không restart API/worker trong lượt chuyển này. Container tạm 5175 đã dọn.
Image Vite cũ giữ tag `thedocai-frontend-rollback:20261109`, chưa diễn tập
rollback; cần Compose/port cũ, không dùng mapping Nginx 80 cho image Vite.

Parity chuyển sang baseline Git pin 144 file/checksum, không dùng cây
frontend đang sửa làm chuẩn. npm test tự tìm tất cả test: **134/134**; thêm
CI FE đầy đủ (chưa chạy trên GitHub). Chuyển 51 backend contract tests, gate
FE/quality và nguồn báo cáo hiện hành sang fe/. Audit npm dùng lockfile
trong Node container riêng vì Nginx không có npm. Không chạy lại scanner
để chứng nhận image/OS trong lượt này.

**Mới xóa 5 file unit trùng**, sau đối chiếu đúng bản fe/: mathSecurity,
modelDisplay, providerStatus, citationParser, sourceUrls. Runtime/config cũ
còn giữ cho các gate chuyển đổi chưa đóng. Mount cũ đã bỏ trong Compose,
API container đang chạy vẫn giữ đến lần recreate có kiểm soát sau; contract
tests lần này dùng source snapshot copy vào `/fe/src`, không phải mount live.

Receipt/phạm vi chi tiết tại
[báo cáo chuyển FE](../../reports/acceptance/FE_STATE_CACHE_RETIREMENT_REVIEW_2026_11_09.md):
state/cache **21/21**, cache resource **22/22**, current Chat **12/12**,
16 viewer tabs **58/58**, Settings **85/85**, Sources **47/47**, Memory
**47/47**, Notebook **62/62** đều là browser/API doubles, khác snapshot.
Password/change-password thật **10/10**, Google return **86/86** có Google
doubles, không phải consent thật. HTTP deployment **14/14**, unit/lint/
typecheck/parity/build đạt, backend contracts **51 passed**.

Không tuyên bố toàn bộ FE/644 tiêu chí/production đã đạt. Còn auth race rộng,
offline/reconnect, remote deletion/progress và live provider/media/upload,
Google consent/mail, phân loại script lịch sử và diễn tập rollback. Build
vẫn cảnh báo chunk >500 kB. Chỉ gỡ tiếp phần runtime sau gate tương ứng.

## 60. Gỡ Hết Runtime Frontend Cũ Theo Yêu Cầu (09/11)

Đã xóa **143 file tracked**, toàn bộ `frontend/src`, `public`, `node_modules`,
`dist`, cấu hình build và tsbuildinfo cũ. Chỉ còn `.env`, `.env.example`,
`.gitignore` cũ và README bảo toàn cấu hình theo yêu cầu tracking trước đó;
không còn app cũ chạy song song. Không sửa Login.tsx, .env hoặc logic BE.
Các nội dung “còn giữ runtime” ở mục 58/59 là snapshot trước lượt gỡ này.

Đã đối chiếu 144 file baseline với fe/; parity dùng Git/checksum nên vẫn chạy
sau xóa. 15 probes UI cũ có guard và historical closeout/batch từ chối chạy
nhầm trên checkout mới trước side effects; không đổi bằng chứng lịch sử.
Thêm `test:retirement` vào CI FE. Không cần restart API/worker hoặc đổi port.

Sau xóa: **134/134 unit**, lint/typecheck/parity/build đạt, **28/28** removal
boundaries, **51** backend contracts, **12/12** Chat browser/API doubles và
**14/14** HTTP deployment. Docker image build từ fe/ thành công. Build còn
cảnh báo chunk >500 kB/glob deprecated; không coi là scanner production đạt.

[Báo cáo gỡ mã và receipt](../../reports/acceptance/LEGACY_FRONTEND_REMOVAL_2026_11_09.md)
ghi ngoại lệ cấu hình và giới hạn kiểm chứng. FE-RETIRE-06 chỉ tích việc gỡ mã;
các gate rộng/644/nghiên cứu không đổi. Tiếp tục Agent tại BUILD-01..03 trong
implementation plan, duy nhất trên fe/, không khôi phục cây UI cũ.

## 61. Chuyển Cấu Hình Và Xóa Hẳn Thư Mục Frontend (09/11)

Theo yêu cầu tiếp theo của chủ repo, đã chuyển byte-for-byte `.env` và
`.env.example` từ frontend/ sang fe/. Không có file đích trùng để ghi đè;
không đổi giá trị hoặc in cấu hình ra log. Mọi ignore rule cũ đã có trong
fe/.gitignore, giữ nguyên file đó. README cũ chuyển thành
`fe/LEGACY_FRONTEND_RETIREMENT.md` để giữ README hiện hành. Sau khi kiểm rỗng,
đã **xóa cả thư mục frontend/**; không còn ngoại lệ giữ cấu hình ở đường dẫn cũ.

Cập nhật `test:retirement` kiểm folder không tồn tại, file mẫu/notice ở fe/,
ignore rules và Docker loại `.env` khỏi build context: **31/31 đạt**.
Kiểm load cấu hình Vite, API health HTTP 200 và CORS cho dev 5174 đạt;
HTTP deployment 5173 vẫn **14/14**. Vite local có thể nạp file mới, còn bản
Docker đang phục vụ không đổi. Không sửa server/.env, Login.tsx hoặc backend.

Snapshot mục 60 và receipt 28/28 được giữ nguyên; trạng thái cuối là toàn bộ
folder đã xóa. Chi tiết và receipt cập nhật ở báo cáo gỡ runtime.
Sau di chuyển, unit **134/134**, lint/typecheck/parity/build đạt; gate receipt
`20261109_final_frontend_folder_removal_v1`, source hash trước/sau không đổi.

## 62. Nhóm Agent Trên Chat Hiện Hành (10/11)

Ghép Agent Manager vào Settings rail và thêm cấu hình kỹ năng, học liệu, bộ nhớ
riêng. Header Chat mở khung nhóm trong right dock hiện có, không modal/đen nền;
member, điều phối, shared skills/files/memory được lưu bằng API CAS thật.
Chọn Agent không ép Chỉ học liệu; đã bỏ chip/checkbox constraint nguồn và nhãn
Hybrid/RAG cũ. Cấu hình model nhóm hiển thị Theo Agent; @ dùng UUID/revision.
Thread lưu tác giả, người nhận, request/reply và tồn tại sau reload.

Browser static 5173: nhóm **17 đạt**, Chat hiện có **12 đạt**, deployment
**14 đạt**, FE unit **134 đạt**, lint/typecheck/build/parity/retirement đạt.
Browser là API/SSE doubles, không bằng chứng model thật. Backend bổ sung
**330 regression đạt** và HTTP thật **33 đạt**; provider planning smoke thật
được ghi riêng, không suy thành toàn bộ group workspace/644/production đã xong.

[Review và phần còn thiếu](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md)
đối chiếu đúng bộ 5 ảnh Phòng Marketing: Chat, Files, Tasks, Data, Context.
Chưa đủ các group tabs/task board/artifact/context explorer như ảnh gốc.
Chỉ dùng fe/, không khôi phục frontend/ và không đổi port cũ.

## 63. Danh Bạ Agent/Nhóm Và Kỹ Năng Markdown (10/11)

Bot ở vị trí Settings ngoài sidebar cũ mở `/agents`: Cá nhân/Nhóm/Skills,
header 52px, thẻ gọn theo DeepTutor, mobile 390/320px không cuộn ngang.
Agent cá nhân mở typed Chat; nhóm đặt tên/tạo thành viên + điều phối + tài
nguyên chung lưu nguyên tử. Nhóm cũ hiện trong danh bạ. Settings giữ trong
workspace popover, không quản trị/global role. Built-in `SKILL.md` thật;
custom nhập/sửa/xuất Markdown, CAS và content-hash snapshot qua API riêng.

431 backend regressions đạt, HTTP thật 54 đạt; browser directory 18 và
Chat groups 17 đạt trên static 5173. Xem review tích hợp mục 6; chưa đóng các
gate group Tasks/Data/Context explorer, continuation hoặc memory extraction.

## 64. F5 Không Được Tự Xóa Phiên Còn Refresh Token (10/11)

Sau phản hồi Google tại localhost:5173, tái hiện bootstrap xóa phiên do expiry
metadata cũ. Đồng bộ token rotation vào record reload, kiểm identity server
trước UI riêng, refresh access hết hạn và serialize giữa tab. Outage/429/5xx
giữ credentials + retry; revoked/401/403 vẫn chặn; đổi tài khoản vẫn hủy cache.
Không đổi `Login.tsx`, `.env`, port hoặc nới server ACL.

139 unit + lint/typecheck/build đạt; auth browser 16, state/cache 21,
deployment 14 đạt. Phiên thật trên localhost/127.0.0.1 kiểm 22 bước đạt;
Google exchange là double, không gọi là đã kiểm consent Google thật.
Chi tiết receipt FAIL trước sửa và PASS sau sửa ở review tích hợp mục 7.

## 65. Chat Agent Độc Lập Và Tệp Nhóm (10/11)

Đường Chat có Agent/nhóm chuyển từ role loop sang actor sessions riêng, dùng
chung engine giữa direct/group. Thêm preset Assistant độc lập, chọn được làm
trưởng nhóm. UI vẫn là fe/ ở 5173, không phục hồi ba chế độ hoặc frontend/.
Public exchanges gắn đúng author/run/session; file Markdown draft được server
lưu mới có nút tải, hồ sơ nhóm có danh sách phân trang. Reload hồ sơ tải lại cả
file. Draft file không chen vào danh sách bài luyện tập. Direct Beta trong nhóm
phải hiện tên Beta, đã bổ sung hồi quy sau lỗi phát hiện ở E2E thật.

Xem [review tích hợp mục 9](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#9-sửa-kiến-trúc-agent-độc-lập)
và plan chính revision 3. Các receipt lỗi giữ nguyên; đây chưa phải đầy đủ group
Tasks/Data/Context, background worker hoặc toàn bộ tools Chat/Study trong actor.

Chốt 11/11: backend 440/440 (23 actor cases), FE 139 unit + typecheck/lint/build;
browser target/mention/race 23, group 18 đạt (doubles). Hai lượt model thật xác
nhận Alpha gọi Beta để lưu/tải Markdown, rồi Beta dùng lại đúng history/session.
Receipt v5 giữ một FAIL geometry kiểm ngay sau resize; v6 kiểm tiếp read-only
13/13 từ đúng Message/run/file, chờ layout ổn định 1440/390/320 và không gọi
model lại. Có sửa target-selection race, không để gửi bằng Agent cũ lúc đang
xác nhận Agent mới. Receipt/ảnh và các giới hạn được ghi ở mục 9 review tích hợp.

## 66. Agent Có Avatar Và Tin Trả Lời Riêng (11/11)

Đối chiếu Partners/GroupRound/PartnerSeat và skill runtime DeepTutor, actual
recipient call của xiajiao, skill package/completion contracts OpenAgents.
Không nhập nguyên backend tham khảo hoặc bỏ ACL/provider TheDocAI.

- Thêm ảnh đại diện raster/màu/fallback riêng cho Agent ở danh bạ, picker, nhóm
  và trả lời; ảnh gắn revision/clone, không đưa base64 vào model context.
- Trả lời/tệp mỗi actor run hiện riêng, có tác giả/avatar và copy. Bỏ phần
  discussion gập và trace vai trò cũ dưới câu trả lời Agent; không xóa dữ liệu
  trace backend. Peer work product không mượn nguồn của final answer.
- Sidebar có Agent/Nhóm/Hội thoại; trang chi tiết có Chat/Cấu hình/Lịch sử,
  header 52px. API lịch sử owner-scoped, có phân trang và mở đúng conversation.
- Sửa header cấu hình bị lặp, route chi tiết thừa padding, cập nhật sidebar
  sau navigation/mutation, target selection qua F5. Cache chỉ lưu ID/revision
  theo principal/workspace/conversation; server kiểm lại trước khi khôi phục,
  không âm thầm gửi bằng Agent mặc định nếu khôi phục lỗi. Bỏ chọn cũng xóa cache.
- Skill Markdown mới theo slug/frontmatter chuẩn, built-in khớp thư mục;
  tương thích đọc dữ liệu cũ. `read_skill` nạp riêng skill đã binding, không
  cấp tool/script/credential. Giới hạn peer call chuyển vào Nâng cao.

Backend hồi quy cuối 489/489, focused actor 38/38 và guardrails/quality 49/49;
FE 143 unit, tsc/lint/build đạt. Bổ sung sửa topic/toxicity rail chặn nhầm
`kill` trong `skill`, `die` trong `gradient`; không tắt kiểm tra an toàn.
Browser doubles cuối: picker/mention/race 23/23, group 19/19, directory 18/18.
Live v8 **23/23** trên hai lượt model thật: avatar upload/F5, Alpha gọi Beta,
file Markdown thực 80 byte, Beta dùng lại session, lịch sử và mobile. Live v9
**19/19** kiểm tiếp read-only trên dữ liệu v8, gồm target F5/clear cache, cấu
hình 1440/390/320, sidebar và file bytes; không gọi model lại.
V7 FAIL do icon Bot sót đã sửa; các receipt lỗi vẫn giữ. Các lượt mở rộng riêng
được ghi tại [review tích hợp mục 10](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#10-danh-tính-trả-lời-riêng-và-skills-1111).
V13 **22/22** kiểm thêm một lượt model thật gọi `read_skill` đúng actor, không
tạo file mới. V10/V11 lỗi chờ harness, V12 phát hiện guardrail false positive;
giữ cả refusal cũ, không xem SSE `saved` là proof có Agent run.

Không tuyên bố full DeepTutor parity, Channels/Sync browsers, tự trích memory,
mailbox chạy nền hoặc toàn bộ group Tasks/Data/Context đã hoàn tất. Plan chính
revision 3.1 giữ rõ phần này; không tăng tick checklist 644 từ các số test trên.

## 67. Wizard Agent Và Thanh Công Cụ Hội Thoại (11/11)

Đọc wizard Partners/new, Groups/new, trang Partner và ComposerTray/AnswerModeMenu
của DeepTutor v1.7.2; chuyển pattern vào FE mới, không nhập Next.js/file-store
hoặc dựng Channels/Sync browsers chưa có backend.

- Tạo Agent năm bước, giữ draft, ảnh/màu, hướng dẫn, model/tool, ngôn ngữ/phong
  cách, tài nguyên và Review trước lưu. Sửa Next tái sử dụng thành submit gây
  lưu sớm; kiểm browser bắt buộc không có API write khi chỉ đến Review.
- Nhóm có ảnh/màu, chọn thành viên/điều phối và preview đúng người đã chọn;
  lưu appearance cùng group config. Không đưa base64 avatar vào model prompt.
- Header Agent 52px có Chat/Cấu hình/Lịch sử, hội thoại mới và menu liên kết
  riêng, xuất cấu hình có cảnh báo, tải hội thoại, clone, pause/enable và xóa.
  Lịch sử có lưu trữ/khôi phục. Bỏ nút clone/delete lặp trong form chi tiết.
- Form giữ draft khi chuyển tab, đồng bộ revision sau save và pause/enable;
  chặn lifecycle khi dirty. Sửa lỗi form còn revision cũ sau bật/tạm dừng.
- Thanh dưới composer có Sources, kiểm tra skill/tool được cấp, chọn Agent/nhóm,
  lối tạo Agent/nhóm và model. Popover đóng khi rời Chat; không phục hồi ba mode
  cũ, không tự cấp grant hoặc gọi group link là mời nhóm vào room hiện tại.
- Ngôn ngữ/phong cách lưu thật qua schema/API/snapshot/runtime riêng; default
  tương thích config cũ. Markdown download giữ tác giả metadata, không gán mọi
  tin cho Agent hiện tại. Không sửa Login/auth hoặc port **5173**.

Backend 502/502, HTTP thật 65/65, FE unit 143/143, typecheck/lint/build đạt.
Browser directory mở rộng **63/63**, API doubles với ảnh 1440/390/320, có
assert revision/draft/conflict. Các receipt lỗi trước sửa được giữ nguyên.
Parity structural 11 routes/16 Study types và retirement31 đạt; đây không
phải full behavior parity/SLO/644 acceptance. Receipt và phần chưa chuyển
nằm ở [review tích hợp mục 11](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#11-wizard-nhóm-và-thanh-công-cụ-chat-1111),
backlog chính là [plan revision 3.2](../../IMPLEMENTATION_PLAN.md).

Hồi quy cuối: picker23, group19, Chat core12 đạt (doubles). Live read-only
v15 **19/19** đối chiếu dữ liệu model thật v8, actor/session, file bytes/hash,
F5 và mobile; không gọi thêm model. V14 giữ lỗi harness chưa chờ Chat mount.
13 dịch vụ healthy, không có job/run đang chạy; container pytest đã dừng.

## 68. Phân Công Agent Và Bộ Nhớ Nhóm Có Nguồn (11/11)

- Hồ sơ nhóm có phân công theo thành viên, lưu riêng trong conversation, không
  sửa private Agent config. Agent nhận đúng assignment của mình trong inbox.
- Dưới final answer có icon ghim, mở popover không modal, quote nguyên văn và
  xác nhận. Server lấy Message trong đúng room, tác giả/hash/thời điểm; client
  không giả provenance. Ghim/bỏ ghim dùng group revision; config PUT giữ pins.
- Overview có câu đã ghim, tác giả/ngày/nhãn chưa kiểm chứng và icon bỏ ghim.
  Header52, chữ nhỏ regular, item6px; kiểm 1440/390/320. Không thêm nguồn này
  vào Sổ tay, private memory hoặc coi là citation đã xác minh.
- Nguồn bị sửa/xóa làm Agent chặn lượt mới/publication, không dùng quote stale
  âm thầm; vẫn cho mở hồ sơ/bỏ ghim để xử lý. Max16, 4000 ký tự/mục, tổng16000.
- Route exit đóng popover và fence response muộn. Query nhóm revalidate theo
  user/workspace/conversation khi quay lại Chat hoặc có directory mutation,
  tránh giữ revision cũ nếu pin đã commit lúc đang ở trang khác.
- Khi đọc bị 401/403/404/410, ẩn hồ sơ/nút ghim và xóa private state trong panel;
  outage503 giữ dữ liệu. Revalidate thành công mới phục hồi; không sửa auth.

Backend527/527, HTTP thật43/43, FE143 unit và build/typecheck/lint đạt. Browser
doubles cuối **34/34**, API thật v19 **25/25** xác nhận trên model output đã có; không
gọi AI mới. V16 giữ FAIL timing và cleanup pin thành công, không sửa receipt.
Receipt late-response/route-cache/ACL cuối `workspace-2026-11-11T14-29-52.811Z`
đạt34/34; lần `14-21-57.674Z` giữ FAIL do kiểm trước exit animation kết thúc.
Chat core12/12 tại `workspace-2026-11-11T14-30-35.089Z`, đều dưới `fe/test-results/`.
Xem [review tích hợp mục12](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#12-hợp-nhất-ngữ-cảnh-nhóm-và-provenance-1111)
và [plan revision3.3](../../IMPLEMENTATION_PLAN.md). UAG khác còn mở; hai repo
tham khảo chưa xóa vì chưa hoàn thành kế thừa và archive sửa local.

## 69. Bộ Nhớ Agent/Nhóm Có Duyệt Và State Pane (12/11)

- Agent detail có icon Brain, hồ sơ nhóm có bộ nhớ chung riêng với whiteboard
  và config memory. List search/status cùng hàng, tạo manual với expiry, nguồn
  proposal, approve/reject, xác nhận xóa và audit metadata; header52, item6px,
  chữ regular, kiểm1440/390/320. Không thêm page Memory cũ hoặc tab giả.
- API owner/workspace/target, grant memory tools rõ ràng; pending không recall,
  expiry/delete/revision được recheck trước publication. View chỉ đọc không ghi.
- Link chuông mở đúng pending, consume group intent một lần và giữ room/sidebar;
  đóng rồi mở lại không tự lặp URL/pending cũ. Notification không chứa private quote.
- Sửa list loading làm textarea disabled/mất chữ khi đang gõ; tách saving khỏi
  background loading. Sửa pane remount khi đổi mobile/desktop làm mất filter/draft:
  dùng một Radix nonmodal tree, desktop push Chat, mobile full, không dim/overlay.
  Vẫn chuyển pane loại trừ nhau, Escape và tương tác Chat bình thường trên desktop.
- Browser memory28, pane42, group34, Chatcore12 đạt với API doubles. Browser/API
  thật34 đạt; tạo/xóa hai memory synthetic, audit/F5/scope/mobile, revoke session;
  không gọi model mới, chỉ đối chiếu hai lượt model cũ. FE143 unit và tsc/lint/build
  đạt; các run lỗi input/remount/timing giữ nguyên, không sửa receipt cho PASS.
- [Review mục13](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#13-bộ-nhớ-agent-và-nhóm-có-duyệt-1211)
  ghi tất cả receipt, migration/backup và các gói plan còn mở. Xiajiao/OpenAgents
  đã archive và giải nén đối chiếu byte/Git ngoài dự án, chưa xóa; giữ DeepTutor.
  Toàn plan chưa100%; API snapshot/Word/PDF cũ vẫn có docs gate cần tái xuất.

Hồi quy backend cuối559/559 tại `reviewed-agent-memory-regressions-20261112-v4.xml`
(server/evaluation/results), gồm xóa/expiry trong model call. Migration serving
đã ở `reviewed_agent_memory_v1`, có backup PostgreSQL ngoài Git trước upgrade.

## 70. Full-Flow Chat Và Memori Cá Nhân Có Quyền (12–13/11)

- AssistantAgent có lựa chọn “Tìm Memori cá nhân (Chat riêng)” trong cấu hình
  công cụ; mặc định tắt, không lấy skill làm grant. Backend dùng semantic recall
  Memori sẵn có, không tạo thêm page/kho memory, không quảng bá quyền này trong nhóm.
- Actor v3 nhận public Chat context đúng current/Edit boundary; lịch sử riêng
  chỉ dùng run có response parent đã công bố còn trong nhánh hiện hành.
- Output sanitizer chung cho Chat/peer events/Markdown, trước lưu/phát công khai.
  Không đổi Login/auth/.env, không phục hồi selector mode hoặc nút Studio ở Chat.
- FE143 unit, typecheck/lint/build đạt; backend633/633 là regression test riêng,
  không chứng minh model quality. Trạng thái deploy/E2E mới ghi ở
  [review mục14](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#agent-full-flow-2026-11-13).
- [Đọc trước khi tiếp nhận](../../READ_FIRST_CURRENT_WORK.md) là điểm bắt đầu cho
  người/AI làm tiếp; plan3.5 vẫn là nguồn kế hoạch duy nhất, UAG tổng còn mở.

## 13/11 — Stop có xác nhận và khôi phục run sau F5

- Chat đọc metadata root theo principal/workspace/conversation; sau F5 không
  resubmit prompt. Stop chờ server ack trước abort, outage giữ retry; late ack
  của room cũ không xóa state stream/draft của room mới.
- AgentTracePanel drain mọi page cursor, khử trùng, tiếp tục khi mở lại, chỉ
  poll khi open/visible/chưa terminal. Card có vùng cuộn cho mobile320.
- Kết quả trước audit13/11: browser `--agent-lifecycle-only` dùng doubles15/15;
  Chat core12/12, FE143
  unit, typecheck/lint/local build đạt. Deployment/receipt cuối và giới hạn tại
  [báo cáo13/11](../../agent-build-2026-11-13/README.md), plan chính3.6.
- Không đổi Login/auth/.env/cổng hoặc mở lại Studio/source modes. Durable
  human continuation và các gói chưa tích vẫn còn mở.

## 14/11 — Audit Stop và trace terminal, FE mới đã phục vụ5173

- Chỉ map independent v2/v3 vào server Stop; fixed-P3/Chat thường giữ local
  abort, kể cả cache còn root independent running cũ. Agent chưa xác nhận root
  báo retry, không abort hoặc tự nhận đã dừng. ACK phải đến trước transport abort.
- Trace terminal hơn1.000 events tiếp tục bounded passes cho tới hết; kiểm1.206
  events, không resubmit model. Giữ scope fences, mobile320 và ACL cache hiding.
- Source cuối: FE143/143 unit, lint/TypeScript, parity11 route/16 types và
  retirement31/31 đạt. Browser doubles23/23 lifecycle,12/12 Chat core,34/34 nhóm;
  HTTP Docker25/25 không gọi AI. Receipt và lỗi cũ giữ tại
  [báo cáo14/11](../../agent-build-2026-11-13/VERIFICATION_2026_11_14.md).
- Docker FE image `64b9169e...` đã phục vụ5173, deployment14/14,13 dịch vụ
  healthy. Không restart API/workers cho FE build; helper/Vite/browser đã dừng.
  Durable wait/reply/resume và toàn bộ UAG vẫn còn mở; không sửa login/env/cổng.

## 14/11 Notebook Assistant: Persisted History And Shared Stream Transport

- NoteCompanion now uses the scoped notebook-assistant GET/stream/DELETE API,
  latest20 completed pairs, revision CAS, idempotency keys and existing Chat SSE
  transport. Manual model/language controls are compact; all16 Study actions stay.
- Local Stop/unmount abort fetch; scope fences cover principal/session/workspace/
  page. Interrupted turns retain input and reload history without resubmission.
  Only saved+done completes a stream. Explicit insertion compares source text or
  raw UTF-8 SHA-256 and confirms changed/unknown provenance; no auto-overwrite.
- FE typecheck/lint and151/151 unit tests pass (8 new assistant helper tests).
  Standalone `fe/scripts/notebook-assistant-browser.mjs` passes36/36 with explicit
  API/SSE doubles on existing Vite5174: history/follow-up/CAS/retry/cancellation,
  scope fences, keyboard/pointer model controls and1440/390/320 geometry.
  Receipt: `fe/test-results/notebook-assistant-2026-11-14T11-39-21.422Z/result.json`;
  pane and model-menu screenshots include1440 and320. Earlier failed receipts
  remain unchanged. The old AI-edit browser fixture is unchanged, not a pass for
  this contract; update it separately before whole-notebook acceptance.
- Isolated component evidence only, not BlockNote/live auth/DB/provider quality.
  No rebuild, serving deployment, server/port/env/dependency/auth changes or real
  model calls were performed for this frontend slice.
