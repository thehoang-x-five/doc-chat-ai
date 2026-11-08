# Khảo sát frontend và kế hoạch workspace học tập thống nhất

**Ngày khảo sát:** 02/11/2026. **Trạng thái thiết kế:** TARGET / PROPOSED, chưa triển khai.

**Bổ sung triển khai:** đã có [bản FE song song trong `fe/`](FE_WORKSPACE_IMPLEMENTATION_2026_11_02.md)
giữ các business view và thêm shell/nguồn/reader. Phần dưới vẫn là kế hoạch
đích; không đồng nghĩa toàn bộ F0-F7, contract BE và UI đã hoàn tất.

**Ưu tiên mới sau port UI:** theo [plan triển khai revision 2.0](../../IMPLEMENTATION_PLAN.md),
giữ shell/Notebook/Studio hiện có và xây Agent Manager trong Settings, participant
picker/@mention trong Chat, rồi work thread/interaction/replay theo API thật.
`fe/` là đích phát triển, `frontend/` là compatibility/deployment cũ trước rollout.
Không bắt đầu lại F0-F7 hoặc campaign 644 ô chỉ để được code; baseline nào đã có
thì review phần bị ảnh hưởng, không tuyên bố UI fixture đã nghiệm thu Agent mới.

## 1. Quyết định kiến trúc

**Bổ sung 04/11 — Trợ lý Sổ tay làm sau:** backlog duy nhất là **NOTE-01..08**
trong [plan xây Chat/Agent, giai đoạn 6A](../../IMPLEMENTATION_PLAN.md#giai-đoạn-6a--trợ-lý-sổ-tay-dùng-chung-runtime-chatagent).
Dùng chung runtime Chat, thread theo trang/block, proposal có duyệt và Study
artifact hiện có. Không nhân bản checklist tại đây; chưa đánh dấu triển khai
chỉ vì đã có UI Trợ lý Sổ tay.

Nên chuyển TheDocAI từ các trang nghiệp vụ khá độc lập sang **một không gian học tập có ngữ cảnh xuyên suốt**: chọn học liệu, trao đổi với AI/Agent, kiểm tra nguồn, học và luyện tập mà không phải liên tục mở lại dữ liệu ở trang khác.

Không chuyển toàn bộ sản phẩm thành một component hoặc một URL duy nhất. Giữ nhiều route trong một shell bền vững; các màn hình quản lý và cấu hình vẫn có không gian riêng. Không bỏ các chức năng hiện có để làm giao diện trông giống DeepTutor.

Hai nhánh công việc phải được tách rõ:

| Nhánh | Phạm vi | Điều kiện |
|---|---|---|
| A. Thống nhất trải nghiệm hiện có | Layout, navigation, state, controller, nguồn, viewer, Study, Memori, dashboard và test FE | Chủ yếu FE; giữ các API và invariant nghiệp vụ hiện hành |
| B. Nâng cấp năng lực hệ thống | Supervisor/handoff, hỏi làm rõ có lưu trạng thái, knowledge tree, locator resolver và học tương tác | FE + BE + worker/schema/evaluation theo từng capability; không thể hoàn thành bằng ghép giao diện |

Nhánh A phục vụ sản phẩm hiện tại và chuẩn bị nền cho nhánh B. Không cần chờ toàn bộ nhánh B mới đưa shell mới vào thử nghiệm. Nhánh B theo [kiến trúc tích hợp năm repo](INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md), không phải các API đã tồn tại.

## 2. Phạm vi và căn cứ khảo sát

Đã đọc hướng dẫn `AGENTS.md`, inventory, các entrypoint routing/layout/auth/cache/store và những đường xử lý chính của Chat, KnowledgeBase, Transformations, Memori, analytics, provider configuration, viewer, trace và approval. Đối chiếu thêm API client, Chat API, event pagination và shell của DeepTutor local.

Đây là **khảo sát source và baseline tĩnh/tiện ích**, không phải kiểm từng nhánh JSX, audit bảo mật toàn bộ hay nghiệm thu browser/live AI. Chưa thay source runtime, chạy migration, tạo tài khoản hoặc gọi provider trong lượt lập kế hoạch này.

HEAD TheDocAI: `df456503f9d2be413023a821b757df0b6d39dc7d`; working tree đang có nhiều thay đổi chưa commit. Hiện trạng dưới đây lấy từ working tree, không suy ra chỉ từ HEAD hoặc kết quả lịch sử.

Khi rà cuối lượt, hash `Chat.tsx` đã thay đổi trong working tree ngoài các chỉnh sửa tài liệu của lượt này; số dòng và các điểm contract được đọc lại vẫn khớp nhận định. Bảng snapshot giữ hash lần khảo sát ban đầu; hash đọc lại là `be9f687ae177653e5eb00f71c0c7512671a25f2989e43d18960bdefd95bb0ac4`. Không coi baseline dưới đây là chứng nhận cho mọi thay đổi đồng thời hoặc một bản release bất biến.

### 2.1. Bản đồ source

Đường dẫn trong bảng là file hiện có. Các tên module đề xuất ở mục 9 chưa tồn tại do tài liệu này.

| Miền | Source đã đối chiếu | Kết quả liên quan thiết kế |
|---|---|---|
| App và routing | [App.tsx](../../../frontend/src/App.tsx), [Sidebar](../../../frontend/src/components/layout/Sidebar.tsx), [Header](../../../frontend/src/components/layout/Header.tsx) | Có shell chung nhưng page body được key theo pathname; Header có workspace selector, search, notification và quản lý workspace |
| Identity | [authStore](../../../frontend/src/lib/authStore.ts), [AuthProvider](../../../frontend/src/lib/auth.tsx), [ProtectedRoute](../../../frontend/src/components/auth/ProtectedRoute.tsx) | Auth riêng; `/users` yêu cầu admin. Không được biến mọi route cấu hình thành admin-only khi di chuyển menu |
| Server state | [queryClient](../../../frontend/src/lib/queryClient.ts), [useMessages](../../../frontend/src/lib/hooks/useMessages.ts), [useConversations](../../../frontend/src/lib/hooks/useConversations.ts) | Query cache dùng chung; message còn có bản sao localStorage; conversation có pagination và cache active/archive |
| Chat | [Chat](../../../frontend/src/routes/Chat.tsx), [chatStore](../../../frontend/src/stores/chatStore.ts), [FloatingChatBubble](../../../frontend/src/components/chat/FloatingChatBubble.tsx) | Stream state dùng chung theo conversation nhưng xử lý gửi/reconcile nằm ở cả main Chat và bubble |
| Agent và nguồn | [AgentTracePanel](../../../frontend/src/components/chat/AgentTracePanel.tsx), [LearningDecisionCard](../../../frontend/src/components/chat/LearningDecisionCard.tsx), [CitationModal](../../../frontend/src/components/chat/CitationModal.tsx), [citationParser](../../../frontend/src/utils/citationParser.ts) | Đã có trace, quyết định, approval và nguồn; chưa phải thread trao đổi Agent có task/handoff như mục tiêu mới |
| Học liệu | [KnowledgeBase](../../../frontend/src/routes/KnowledgeBase.tsx), [DocumentViewer](../../../frontend/src/components/common/DocumentViewer.tsx), [sourceUrls](../../../frontend/src/utils/sourceUrls.ts) | Upload file/text/URL, danh mục, archive, retry enrichment, download, preview; viewer hiện là modal toàn màn hình |
| Study | [Transformations](../../../frontend/src/routes/Transformations.tsx), [ArtifactViewer](../../../frontend/src/components/study/ArtifactViewer.tsx), [StudyRunStatusCard](../../../frontend/src/components/study/StudyRunStatusCard.tsx), [LearningReviewPanel](../../../frontend/src/components/study/LearningReviewPanel.tsx) | 16 loại tác vụ, durable run, render nhiều loại kết quả, luyện tập/progress và media; không chỉ vài nút tạo quiz |
| Draft Study | [transformationsStore](../../../frontend/src/stores/transformationsStore.ts) | Snapshot sessionStorage theo workspace, gồm cả input và lựa chọn nguồn/model |
| Memori | [MemoryManagement](../../../frontend/src/routes/MemoryManagement.tsx), [useMemori](../../../frontend/src/hooks/useMemori.ts), [MemorySidebar](../../../frontend/src/components/memori/MemorySidebar.tsx) | Có pending review, facts, graph, stats và thao tác quản lý; phải giữ user scope trong workspace chung |
| Tổng quan và kết quả học | [Dashboard](../../../frontend/src/routes/Dashboard.tsx), [Analytics](../../../frontend/src/routes/Analytics.tsx) | Nạp nhiều tập dữ liệu giao nhau; có shortcut tới học liệu, hội thoại, Study và phần luyện tập |
| Provider và tài khoản | [AIConfig](../../../frontend/src/routes/AIConfig.tsx), [Settings](../../../frontend/src/routes/Settings.tsx), [Users](../../../frontend/src/routes/Users.tsx), [modelDisplay](../../../frontend/src/lib/modelDisplay.ts), [providerStatus](../../../frontend/src/lib/providerStatus.ts) | Giữ quản lý key/account, model/status, profile và admin; không chuyển secret hoặc quyền provider thành state dùng chung workspace |
| API và transaction | [api.ts](../../../frontend/src/lib/api.ts), [chat.py](../../../server/app/api/v1/chat.py), [agent_runs.py](../../../server/app/api/v1/agent_runs.py) | Send/Edit dùng chung parser SSE; có đọc run/steps/events/approvals; transaction và ACL do server quyết định |

### 2.2. Snapshot các file lớn

Số dòng là kích thước tại thời điểm đọc, không phải tiêu chí chất lượng hay ước lượng chính xác công sức.

| File | Dòng | SHA-256 |
|---|---:|---|
| `frontend/src/App.tsx` | 170 | `72c439dd5b14f1667893edef1468709ce7406c878b377432b6e60c822d0b33d6` |
| `frontend/src/routes/Chat.tsx` | 2999 | `c98e832e8d2f776aa729c866ec0b1e1d86f2b93a87ae31844f2593791384bd34` |
| `frontend/src/routes/KnowledgeBase.tsx` | 2299 | `a98108130e5acfe00453c844cfd4d2b7252a88eae4c5198715f338768b6569be` |
| `frontend/src/routes/Transformations.tsx` | 2695 | `8f024e9213f051bb228d44a5a8a76a923738f089727e6a37c7c2ec28e93529c3` |
| `frontend/src/components/study/ArtifactViewer.tsx` | 3782 | `3246b5d8e367b9b7edb164dc4d721bda4d70dbb2d4a9b0232fa7ff288c275805` |

### 2.3. DeepTutor được kế thừa ở mức nào

DeepTutor local đặt `ChatRuntimeProvider` và `ReadingProvider` bên trên page trong `web/app/(workspace)/layout.tsx`. Source có ghi rõ việc chuyển route sau tin nhắn đầu tiên không được làm chết tài liệu đang mở. Đây là nguyên tắc phù hợp để kế thừa.

DeepTutor vẫn có nhiều route learning/reading/practice và utility; không phải tất cả chức năng nằm trong một trang Chat. TheDocAI giữ React + Vite + React Router, TanStack Query, Zustand và Radix hiện có; không chuyển sang Next.js chỉ để sao chép layout. `react-resizable-panels`, Sheet, Dialog và Tabs đã có trong dependency/UI primitives.

## 3. Những điểm phải giải quyết trước khi ghép giao diện

| Ưu tiên | Quan sát từ source | Rủi ro khi nâng cấp | Hướng xử lý |
|---|---|---|---|
| P0 | Query keys của models/workspaces không chứa user; message cache có `messages_<conversationId>` trong localStorage. Logout/clearLocalSession được đọc chưa có bước reset tập trung các cache/store này | Shell sống lâu có thể giữ dữ liệu hoặc callback từ phiên cũ; chưa có browser reproduction trong lượt này để kết luận rò dữ liệu | Session boundary, principal-scoped keys, xóa dữ liệu riêng khi logout/đổi user; thử race bằng hai account disposable trước rollout |
| P0 | Workspace hiện dùng localStorage + `workspace-changed`, nhiều route giữ bản sao state và tự load | Đổi workspace trong khi upload/stream/poll có thể cập nhật nhầm view nếu thiếu fencing | Một controller workspace được xác thực; mọi request mang scope snapshot và generation guard |
| P1 | Chat và bubble cùng tự dựng optimistic messages, stream callbacks và reconcile | Ghép shell nhưng giữ hai đường gửi làm tăng nguy cơ khác hành vi, duplicate pending hoặc khó Stop | Một Chat controller/reducer, hai view adapter trong giai đoạn chuyển tiếp |
| P1 | `App.tsx` key page theo pathname; nhiều state nằm trong page | Mở reader/Study bằng điều hướng có thể remount body; global stream store không tự giữ toàn bộ draft/viewer | Đưa controller/runtime lên trên các child routes, giữ view lazy; không giữ sống mọi trang lớn |
| P1 | `DocumentViewer` render fixed overlay; CitationModal chủ yếu xem đoạn trích/locator | Không thể chỉ gắn nguyên component vào cột phải để có reader liền mạch | Tách document content khỏi modal shell; dùng wrapper modal/panel/fullscreen chung |
| P1 | StudyRunStatusCard tự poll từng run; Transformations có polling riêng | Cùng run xuất hiện ở Chat và inspector có thể gọi lặp | Shared run query theo ID, polling policy một nơi; snapshot và terminal state do server sở hữu |
| P1 | Chat lọc nguồn theo category/all; Study chọn document IDs và manual text | Một control nguồn chung có thể âm thầm đổi semantics của request | SourceSelection có kiểu, adapter theo từng API, snapshot khi bấm gửi/tạo |
| P1 | AgentTracePanel fetch một trang events khi mở; API có cursor và mặc định 100 event | Trace dài không được bảo đảm tải đầy đủ chỉ bằng request hiện tại | Cursor loop có bound, dedup event/sequence, tách snapshot terminal khỏi tiến độ |
| P2 | Dashboard/Analytics/Transformations nạp một số resources giao nhau | Nhiều panel mở đồng thời làm tăng fan-out, dữ liệu tổng hợp dễ lệch thời điểm | Resource queries dùng chung, aggregate selector; API summary chỉ thêm nếu có phép đo cần thiết |
| P2 | Nhiều type metadata/message còn `any`; chưa có component-test runner trong package scripts | Di chuyển callback/state thiếu regression dễ bỏ sót lỗi runtime dù typecheck đạt | Typed DTO tại ranh giới bị chạm, reducer tests, component tests và browser workflows |

Không coi mọi rủi ro trong bảng là lỗi đã tái hiện. Các quan sát source là cơ sở chia việc và thiết kế phép thử. Không sửa đồng thời toàn bộ style, schema, routing và business logic trong một patch.

**Lưu ý contract hiện tại:** `Chat.tsx` gửi `executionMode: 'auto'`, `agentVariant: 'p3'`; API client hiện không gửi `rag_only`/`llm_only`. Không mang bộ ba mode từ lịch sử trao đổi hoặc phần mode mục tiêu trong thiết kế tổng vào mô tả FE đang chạy. Nếu muốn phục hồi selector mode phải có quyết định sản phẩm và một đợt thay contract riêng.

## 4. Kiến trúc giao diện mục tiêu

```text
Application
  Identity/session boundary + QueryClient + i18n/theme/toast
  Utility layout: settings, providers, admin
  LearningWorkspaceLayout: workspace đã kiểm quyền
    Navigation rail + workspace switcher
    Resource pane: nguồn / hội thoại / kết quả học
    Main work area: chat hoặc đọc hoặc luyện tập
    Inspector: nguồn trích / hoạt động Agent / quyết định / kết quả
    Runtime controllers nằm trên child route; view tải theo nhu cầu
```

### 4.1. Bố cục và điều hướng

- Thanh điều hướng ứng dụng gọn; không giữ sidebar hiện tại 270 px rồi thêm ba cột đầy đủ bên cạnh.
- Resource pane chuyển tab **Học liệu / Hội thoại / Kết quả**; không xếp ba danh sách dài cùng một lúc. Có tìm kiếm, chọn nguồn, tạo mới và trạng thái xử lý.
- Main work area ưu tiên công việc chính: Chat, đọc, luyện tập hoặc xem artifact. Không bắt quiz/video chạy trong inspector quá hẹp.
- Inspector chỉ mở khi cần: nguồn của claim, trace, proposal, thông tin tài liệu hoặc preview kết quả. Có thể mở rộng thành main view/fullscreen.
- Giữ workspace selector một nơi. Search tách phạm vi rõ: tìm trong nguồn, hội thoại hay kết quả; không dùng một ô nhập để âm thầm lọc nhiều miền khác nhau.
- Dashboard thành điểm tiếp tục học và chọn công việc, không phải trang quảng cáo. Analytics đầy đủ vẫn có route riêng.
- AIConfig, Settings và Users giữ view chuyên dụng; vị trí menu không được thay đổi ACL. Header/member dialogs tiếp tục phục vụ owner/member đúng quyền.

### 4.2. Responsive và accessibility

| Không gian | Bố trí mục tiêu |
|---|---|
| Rộng, đủ chỗ cho ba vùng nội dung | Rail + resource pane thu gọn được + main linh hoạt + inspector tùy chọn; resize có min/max |
| Laptop/tablet không đủ chỗ | Main + một pane phụ; nguồn và inspector chuyển đổi, không ép cả hai cùng mở |
| Mobile | Một vùng nội dung; nguồn/hoạt động dùng tab hoặc drawer; reader/practice mở view đầy đủ |

Mốc khởi đầu để thử: dưới 768 px một vùng, 768-1279 px tối đa một pane phụ, từ 1280 px mới cân nhắc cả resource và inspector. Kích thước tối thiểu từng pane quyết định có mở đủ được hay không; không chỉ dựa breakpoint.

Kiểm 360/390/768/1024/1280/1440/1920 px và zoom 200%. Không có horizontal overflow toàn trang; bảng/code được cuộn riêng. Focus/Back/Escape hoạt động đúng khi chuyển drawer/dialog; bàn phím resize được, icon có accessible name/tooltip. Composer hỗ trợ IME tiếng Việt, không gửi khi đang composition. Panel close và Stop là hai hành động khác nhau.

## 5. Mọi chức năng hiện có được bố trí ở đâu

| Hiện tại | Vị trí đích | Nội dung phải giữ |
|---|---|---|
| Dashboard | Home của workspace + shortcut tiếp tục | Overview, tình trạng học liệu, hoạt động gần đây, run đang xử lý và luyện tập |
| Chat | Main view trong workspace | History, phân trang, search, pin/archive/note/bulk delete, gửi/Stop/Edit, ảnh, citations, model và metadata |
| Chat nổi | Adapter của cùng controller trên các utility/legacy views | Không sinh thêm một stream hoặc một bộ optimistic state cho cùng conversation; trong workspace mới không hiện composer thứ hai |
| Kho học liệu | Resource pane + view quản lý đầy đủ | File/text/web/YouTube admission, category, original/extracted preview, trạng thái index/enrichment, retry, archive/restore/delete/bulk/download |
| Trích dẫn | Inspector hoặc reader chính | Đúng chunk/source identity, display numbering, trang/sheet/cell/bbox/timestamp khi có; fallback excerpt khi chưa mở được locator |
| Transformations | Kết quả + action launcher + practice view | Đủ 16 action, lựa chọn nguồn/model/ngôn ngữ/count/instruction, run lifecycle, retry/delete/download/notebook, progress |
| Quiz/flashcard/mock exam | Main practice view; inspector chỉ preview | Chấm điểm/phản hồi, attempt, timer, flashcard status, resume/progress và cập nhật learner theo API hiện có |
| Lesson/podcast/audio/video output | Artifact main/fullscreen | Player, scene, seek, subtitle, export readiness và quality gate; job DONE không được coi là MP4 sẵn sàng |
| Memori | Tab bộ nhớ trong workspace + màn hình quản lý đầy đủ | Pending approve/reject, CRUD/pin/importance, recall, graph và stats; không biến candidate chưa duyệt thành fact |
| LearningDecision | Inspector quyết định + liên kết luyện tập | Evidence, alternatives/confidence nếu payload có, approval/rejection và job/result thực sau approval |
| Analytics | Overview nhỏ + route đầy đủ | Định nghĩa metric, phạm vi, partial/error states; không coi tổng một trang 50/100 item là tổng toàn kho |
| AIConfig | Utility view cho chính người dùng | Key/account ownership, OAuth, refresh, catalog/available/verified/quota states và thống kê đúng nguồn |
| Settings/Users | Utility/admin routes | Profile/avatar/password/preferences, session safety và admin ACL; không mất deep link sau login |

16 action hiện có: `summary`, `study_guide`, `key_concepts`, `faq`, `quiz`, `flashcards`, `compare_sources`, `mind_map`, `audio_script`, `mock_exam`, `study_plan`, `annotated_reading`, `canvas_board`, `case_study`, `exam_outline`, `five_min_lesson`.

Video **đầu vào** hiện bị chặn; YouTube là transcript source. Viewer có nhánh render video và Study có video **đầu ra** không đồng nghĩa upload/phân tích video đã được hỗ trợ. Shell không được bật control đầu vào mới trước capability admission BE và kiểm chứng tương ứng.

## 6. State, cache và vòng đời

### 6.1. Phân quyền sở hữu state

| Loại | Nơi giữ đề xuất | Vòng đời |
|---|---|---|
| Session/principal | Auth store + session generation boundary | Logout/đổi user hủy request cũ, reset private stores/cache, thu hồi blob URL và draft riêng |
| Workspace đang xem | Workspace controller + URL | Chỉ hợp lệ sau membership check; storage là gợi ý, không phải nguồn quyền |
| Documents/categories/conversations/messages/runs/artifacts | TanStack Query resources | Key gồm principal/scope phù hợp; server là nguồn chuẩn; invalidation có định danh miền |
| Panel/tab/resize | UI store nhỏ | Có thể persist preference, không persist credential hoặc toàn bộ response để dựng UI |
| Draft composer/Study và selection | Scoped draft store | Theo user/workspace và conversation hoặc action; có schema version và giới hạn kích thước |
| Stream đang chạy | Chat runtime/controller | Theo principal + workspace + conversation + request; view subscribe, không sở hữu execution |
| Tiến độ học/approval/terminal | Server records + query cache | Không chỉ lưu local; optimistic phải reconcile/rollback khi thất bại |

Không gom tất cả domain data vào một Zustand store lớn. Không dùng `localStorage.currentWorkspaceId` làm khóa định danh người dùng. Không tự chuyển cache `messages_<id>` cũ sang user mới khi chưa xác thực quyền; lựa chọn mặc định là ngừng persist response nhạy cảm trên disk, chỉ giữ draft có scope khi cần.

Token refresh cùng user không được vô cớ xóa mọi draft. Đổi principal/logout mới là boundary reset; callback async kiểm identity/generation trước khi ghi. Cross-tab logout phải được xử lý. Nếu sau này persist query cache phải có policy riêng về TTL, encryption threat model và revoke; không coi đổi tên key là giải quyết toàn bộ bảo mật.

### 6.2. SourceSelection không được mơ hồ

Thiết kế nội bộ đề xuất: `{kind: 'all'}` hoặc `{kind: 'selected', documentIds: [...]}` hoặc `{kind: 'none'}`; category là một cách chọn, không phải cách cấp quyền. Mỗi adapter quyết định mapping sang API tương ứng, không dùng chung phép `ids || undefined` để suy luận mọi tình huống.

Hiện Chat chọn all hoặc không chọn category gửi `documentIds=undefined`; category rỗng được chặn trước gửi. Study có manual text và tập READY documents riêng. Giữ behavior đó ở bước refactor đầu; thay sản phẩm selection chỉ sau test và công bố behavior mới. Nguồn có thể được chọn cho cả Chat/Study từ resource pane, nhưng form Study vẫn cho override rõ trước khi tạo.

Mỗi Send/Edit/Create chụp snapshot gồm user/workspace, source IDs, source version khi API hỗ trợ, requested model và options. Người dùng đổi pane/category/workspace sau đó không được thay request đã gửi. Không tự áp source filter mới vào approval đang chờ hoặc output lịch sử.

### 6.3. Invalidation và polling

Tạo các resource hooks dùng chung trước; không thêm một event bus tổng quát mới. Trong chuyển tiếp, bridge `workspace-changed` và `workspace-data-changed` vào controller/query invalidation ở một nơi, rồi bỏ từng listener route sau test.

| Hành động | Resource cần đồng bộ |
|---|---|
| Upload/confirm/index/enrichment/archive/delete | Documents, capabilities, category counts, overview và source selection hợp lệ |
| Study create/terminal/retry/delete | Run detail/list, artifact/quiz/deck tương ứng, kết quả và overview |
| Quiz attempt/flashcard/progress/notebook save | Output detail, review queue/notebook, learner view và analytics đúng user |
| Memori approve/reject/update/delete | Pending/facts/graph/stats và recall liên quan theo user/workspace |
| Provider key/account add/update/remove/check | Private key/account views, models/capabilities/status và mọi selector đang mở |
| Send/Edit/archive/delete conversation | Messages, conversation detail/list active/archive, summary/count liên quan |

Một run có nhiều subscriber nhưng chỉ một lịch polling theo resource trong một tab; không tự thêm leader election đa tab ở phase đầu. Hủy polling khi terminal, khi không còn subscriber hoặc phiên không còn quyền. Paused/hidden/offline có backoff; quay lại revalidate. Mutation đang chạy không được tự replay chỉ vì browser online trở lại.

## 7. Chat, Agent và reader: các hợp đồng phải giữ

### 7.1. Stream controller

Tách xử lý hiện có thành request lifecycle/reducer/controller trước, vẫn dùng `apiClient.sendMessageStream`, `editMessageStream` và parser SSE hiện tại. Main Chat và bubble dùng cùng controller; không viết parser thứ hai.

Reducer kiểm request ID và scope cho TOKEN, CITATIONS, METADATA, SAVED, DONE, ERROR và Agent events. Lưu riêng transport state, publication state và run terminal verdict; `step completed` hoặc đóng SSE không tự đổi run thành thành công. Dedup theo event ID hoặc `(run_id, sequence)`; replay không nhân đôi final bubble.

Send/Edit thành công reconcile với server messages. Edit lỗi/FAILED/cancel/conflict giữ nhánh cũ theo transaction BE; view không tự ghép response staging vào lịch sử. Study tạo qua Edit không được dispatch sớm bởi launcher mới. Không đổi idempotency/retry thành gửi lại POST/PUT tự động sau mất kết nối.

Rời pane không mặc định là Stop. Đổi workspace có thể tiếp tục theo dõi Send của scope cũ nhưng không hiển thị vào scope mới; Edit disconnect vẫn theo hợp đồng BE hiện có. Browser F5 không được hứa tiếp tục SSE hoặc retry LLM: đọc lại message/run đã lưu, phản ánh trạng thái thật. Durable continuation mới thuộc nhánh B.

### 7.2. Trace và cộng tác Agent

Phase đầu tái sử dụng trace/decision hiện có, bổ sung read model dùng chung cho snapshot/events/approvals. API events hiện có `after_sequence`, `next_sequence` và pagination; đọc các trang có giới hạn tổng, có nút tải thêm cho lịch sử dài, không vòng lặp vô hạn.

Chỉ khi BE có versioned task/message contract mới render thread Supervisor/handoff/waiting. Không dựng hội thoại Agent giả từ step label. Public work summaries phải được lọc phía server; client không nhận rồi tự giấu chain-of-thought, private prompt, key hay learner profile của người khác.

Làm rõ, phê duyệt và Stop là ba loại control. Không suy ra đã lưu kế hoạch hoặc tạo quiz từ việc bấm approve; hiển thị execution job/result thực tế. User không có quyền chỉ nhận UI/response theo ACL, không được lộ pending proposal qua cache chung.

### 7.3. Reader đa phương thức

Tách `DocumentContent` dùng lại renderer hiện có và các wrapper `DocumentDialog`/`ReaderPane`; tên chỉ đề xuất. Content nhận document/version và authenticated blob loader, không tự dựng URL có bearer token. Object URL được revoke khi đổi tài liệu, đóng hoặc logout.

Đích mở nguồn có kiểu: document/version + locator trang, bbox, sheet/cell, asset hoặc timestamp. Mở và highlight chính xác chỉ khi locator, version và renderer hỗ trợ. Thiếu tọa độ thì hiện excerpt/metadata và nói rõ giới hạn; không đoán vị trí từ số citation.

PDF/image/bảng/Excel/audio/text và DOCX có nhu cầu zoom/scroll khác nhau. Sheet/cell giữ alignment, merged-cell behavior và horizontal scroll riêng; text/PDF không đẩy composer khỏi viewport. Renderer HTML vẫn phải giữ boundary an toàn. Locator resolver canonical là mở rộng BE có kiểm ACL/version, không chỉ một callback FE.

## 8. URL và tương thích ngược

Đề xuất route mục tiêu để chốt trong phase 0:

```text
/w/:workspaceId                         Tổng quan/tiếp tục học
/w/:workspaceId/chat/:conversationId?   Hội thoại trong shell
/w/:workspaceId/sources                 Quản lý nguồn
/w/:workspaceId/study                   Tạo/xem kết quả, run hoặc artifact qua query
/w/:workspaceId/practice                Luyện tập trong không gian chính
/w/:workspaceId/memory                  Bộ nhớ cá nhân
/w/:workspaceId/analytics               Thống kê đầy đủ
/ai-config, /settings, /users           Utility/admin giữ đường dẫn
```

Đây chưa phải các route hoạt động. Reader/inspector có thể dùng query state (`document`, `run`, `panel`, locator hợp lệ) để hỗ trợ Back/Forward và mở trực tiếp. Không ghi prompt, API key, raw memory hoặc toàn bộ danh sách nguồn dài vào URL. URL ID không thay authorization.

| URL cũ đang dùng | Cách chuyển tiếp bắt buộc |
|---|---|
| `/chat?workspace_id=...&conversation_id=...` | Validate conversation thuộc workspace được phép, rồi mở đúng phiên trong shell |
| `/knowledge?docId=...` | Resolve document và workspace bằng API được phân quyền, mở reader; không mở bằng workspace cuối trong localStorage một cách mù quáng |
| `/transformations?tab=...&run=...` | Preserve tab/run; resolve scope từ run được phép; status card, notification và approval link tiếp tục hoạt động |
| `/dashboard`, `/memory`, `/analytics` | Adapter chọn workspace hợp lệ hoặc màn hình chọn workspace; không tự tạo workspace khi page mount |
| `/account`, `/help`, `/workspaces` | Giữ nghĩa redirect và phân quyền hiện tại cho tới quyết định thay riêng |
| OAuth/login return URL | Giữ return path nội bộ đã validate; chống redirect loop/open redirect |

Vẫn hỗ trợ vào thẳng URL/F5 qua reverse proxy production, không chỉ Vite dev server. Không bỏ route cũ trước khi kiểm toàn bộ nguồn phát link: Chat, bubble, Dashboard, Analytics, notification, Study card, approval và dữ liệu link đã lưu.

## 9. Cấu trúc source đích và phạm vi toàn dự án

Theo pattern hiện có, giữ `routes/`, `components/`, `lib/hooks/`, `stores/`. Chỉ tạo abstraction khi có consumer thật; không chuyển toàn FE sang một cây feature mới trong cùng đợt.

| Module đề xuất | Trách nhiệm | Source tách/reuse |
|---|---|---|
| `components/workspace/LearningWorkspaceLayout` | Rail/panes và nested outlet | AppLayout/Header/Sidebar, primitives resize/sheet |
| `lib/hooks/useWorkspaceContext` | Workspace hợp lệ, membership và context generation | Workspace load/listener đang nằm ở nhiều route |
| `lib/sessionBoundary` | Reset private data/requests đúng principal | authStore, QueryClient, persisted drafts, AbortControllers |
| `lib/hooks/useChatSession` + stream reducer | Send/Edit/Stop/reconcile dùng chung | Chat callbacks, bubble, useMessages/chatStore |
| `lib/hooks/useSourceSelection` | Selection có kiểu, snapshot và adapter | Chat category filters, Study document selection |
| `lib/hooks/useStudyRun`, resource hooks | Run lifecycle và polling; artifact/practice mutations | Transformations/StudyRunStatusCard/LearningReviewPanel |
| `components/workspace/ResourcePane`, `InspectorPane` | Hiển thị resource/nguồn/trace, không tự gọi mutation trùng | Danh sách nguồn, history, source modal/trace/decision |
| Reader content + wrappers | Renderer tái sử dụng ở modal/pane/fullscreen | DocumentViewer; không viết lại PDF/XLSX parser |
| Artifact renderers theo kind | Tách từng loại ở nơi có ranh giới thật, giữ progress contract | ArtifactViewer; không đổi payload Study trong đợt UI |
| Legacy route adapters | Chuyển URL và view cũ sang controller mới | Các route/links hiện hữu |

### 9.1. Backend cần chạm đến đâu

| Hạng mục | Mức ảnh hưởng | Quyết định |
|---|---|---|
| Shell + shared FE state/controller | FE lớn, BE thấp | Không cần migration hay sửa thuật toán Agent/retrieval để có trải nghiệm thống nhất |
| Reader inline với excerpt/metadata hiện có | FE vừa | Dùng API gốc và ACL hiện có; không hứa full locator chưa hỗ trợ |
| Exact locator/version resolver | FE + BE vừa | Schema response/permission/version/renderer contract; migration chỉ nếu source thiếu dữ liệu cần thiết |
| Dashboard aggregation/pagination | FE trước, BE tùy đo | Không thêm BFF/GraphQL hoặc summary endpoint trước khi đo request fan-out và độ đúng counts |
| Supervisor/handoff/wait/resume/Stop durable | FE + BE/worker lớn | Versioned DTO/events, persistence/lease/outbox/approval và test race riêng |
| Knowledge tree/guided learning/video input | Nhiều miền, lớn | Các phase của thiết kế tích hợp; admission/index/evidence/learner/research không được bỏ qua |
| Auto/provider | FE consumers và regression | Reuse backend Auto; không đổi scorer/model policy trong đợt layout. Manual/Auto và call verification vẫn đúng hiện trạng |

Không gọi đây là nâng cấp FE nhỏ. Nhưng cũng không cần viết lại auth, provider manager, database, ingestion hay toàn bộ Agent engine chỉ để đổi trải nghiệm sử dụng.

## 10. Lộ trình thực hiện và điểm dừng an toàn

Quy mô dưới đây là tương đối, chưa phải cam kết số ngày hoặc số file. Đợt FE/core trải nghiệm và các đợt runtime mới phải có backlog/receipt riêng.

| Phase | Deliverable | Quy mô | Điều kiện hoàn tất |
|---|---|---|---|
| F0. Chốt baseline và phạm vi | Route/feature/state/API inventory; hành trình và hình UI hiện tại; URL policy; map tiêu chí nghiệm thu | Vừa | Mọi feature ở mục 5 có owner và regression; đo network/latency/bundle; chốt bản source/hash |
| F1. Session và resources | Session boundary, private query keys, workspace controller, typed selection, invalidation adapters | Lớn | Hai user/đa workspace/cross-tab logout và stale callbacks không trộn dữ liệu; legacy routes chưa đổi UX |
| F2. Chat controller | Main/bubble dùng chung request lifecycle; reducer typed, terminal/reconcile/Stop/early citations | Lớn | Send/Edit/error/FAILED/cancel/conflict/duplicate events và saved reload giữ invariant; không đổi BE transaction |
| F3. Shell + nguồn/reader | LearningWorkspaceLayout, nested routes, resource pane, inline viewer và legacy links | Lớn | Một vertical slice upload -> chọn nguồn -> Chat -> citation -> reader đạt desktop/mobile; không cần copy mọi feature vào shell ngay |
| F4. Study + Memori + review | Shared run polling, đủ 16 action, practice/media/notebook, pending memory/graph và approval | Lớn | Cross-view state thống nhất; progress/attempt/approval/side-effect không nhân đôi; export readiness đúng |
| F5. Toàn bộ bề mặt sản phẩm | Dashboard/Analytics selectors, AIConfig/model refresh, Settings/Users, notification/search và accessibility | Vừa-lớn | Không mất feature/link/ACL; counts có semantics rõ, trạng thái lỗi/partial không giả success |
| F6. Ghép năng lực mới | Adapter Supervisor/handoff/wait, knowledge navigation và learning session theo BE capability đã đạt | Nhiều đợt độc lập | Contract version + API/worker tests + browser journey + research gate tương ứng; capability chưa có thì không quảng bá |
| F7. Rollout và dọn legacy | Cohort thử nghiệm, full impact regression, build/proxy/mobile checks, rollback và docs | Vừa-lớn | Có receipt ổn định; chỉ xóa legacy view khi mọi consumer dùng controller mới và không còn link hỏng |

Dependency chính: `F0 -> F1 -> F2 -> F3 -> F4 -> F5 -> F7`. F6 có thể nghiên cứu BE song song sau khi chốt contract F0, nhưng tích hợp UI chỉ khi F1/F2 và capability BE tương ứng sẵn sàng. Không chặn nhánh A vì tất cả nghiên cứu video/Agent chưa xong.

**Cách chia cho hai thành viên:** một người chịu trách nhiệm session/workspace/controller/contract; một người phụ trách shell/panes/viewer và browser fixtures. Review chung tại source-selection, streaming/reconcile, Study progress và approval. Không để hai người đồng thời tách cùng `Chat.tsx` hoặc `Transformations.tsx` ở các patch lớn.

Mỗi phase có cờ rollout đề xuất, chưa phải config hiện có. Controller mới phục vụ cả view cũ/mới để tránh hai đường nghiệp vụ. Tắt shell mới không xóa output, cache schema version hay run đã lưu; tuyệt đối không rollback bằng reset DB. Chỉ remove listener/store legacy sau khi consumer inventory và regression xác nhận không còn dùng.

## 11. Ma trận kiểm thử bắt buộc

Các mã `FEW-*` dưới đây là **test design đề xuất**, không phải mã mới được cộng vào sổ 644 tiêu chí. F0 ánh xạ vào tiêu chí nghiệm thu hiện có; chỉ mở rộng bộ tiêu chí nếu nhóm chấp thuận phạm vi mới.

| Nhóm | Ca tối thiểu | Bất biến/điều kiện đạt | Loại bằng chứng |
|---|---|---|---|
| FEW-01 Session | Login A -> load -> logout -> B; request A về muộn; cross-tab logout | Không hiện cache, draft, private model/key/memory/approval của A cho B | Unit + browser + API ACL |
| FEW-02 Workspace | Đổi workspace khi stream/upload/poll; leave/revoke membership; workspace rỗng/xóa | Không cập nhật nhầm view, không tự tạo workspace do mount; server rechecks quyền | Browser + integration |
| FEW-03 Routing | URL cũ/mới, F5, Back/Forward, link notification/approval/run, stale ID | Mở đúng scope/object, no loop, denied/404 rõ; production proxy phục vụ deep link | Browser + deployment |
| FEW-04 Selection | All/selected/none, category rỗng/đổi/xóa, source archived/non-ready, manual text | Payload đúng semantics từng API, snapshot không đổi giữa execution | Unit + API + browser |
| FEW-05 Chat | Text, follow-up, ảnh đọc/tạo theo capability, tool metadata, tạo Study, stop/retry | Một user turn và một final answer; không gọi tool/provider dư từ view mới | Integration + browser; live AI tách riêng |
| FEW-06 Edit | Error/FAILED/disconnect/Stop trước commit, concurrent Send/Edit, branch conflict | Nhánh cũ giữ nguyên khi thất bại, không assistant staging mồ côi hay Study dispatch sớm | DB nhiều session + browser |
| FEW-07 SSE | Chunk split, duplicate/out-of-order events, early citations, REPLACE_RESPONSE, saved/done/error | Request/sequence fencing, nguồn sớm không sai identity, terminal verdict không đổi giả | Reducer + parser + integration |
| FEW-08 Replay | Run trên 100 event, nhiều cursor, trùng trang, reconnect, denied | Đủ trang trong bound, dedup, thứ tự đúng; không retry execution để đọc trace | Unit + API + browser |
| FEW-09 Dual view | Main/bubble đổi qua lại, close pane khi chạy, Stop | Một stream owner cho cùng request, không hai bộ placeholder hoặc mutation | Browser + network receipt |
| FEW-10 Upload | File/text/web/YouTube, batch partial, duplicate, confirm lỗi, retry enrichment | Giữ admission/cleanup, status đúng, source pane cập nhật không F5 | API/storage/worker + browser |
| FEW-11 Viewer | PDF/DOCX/PPTX extracted/XLSX/image/audio/text theo support hiện có | Auth blob đúng, revoke URL, bảng thẳng hàng, không broken preview khi đổi version | Browser + fixtures |
| FEW-12 Citation | Sparse IDs, nhiều marker, source mất quyền/xóa/version đổi, bbox/cell/time có/thiếu | Không bịa locator/citation, chip/popover/reader cùng identity, fallback rõ | Unit + integration + browser |
| FEW-13 Study | Đủ 16 action, options VI/EN, manual model/Auto, nguồn thiếu, compare dưới hai nguồn | Không mất form option, payload đúng, không create lại khi mount/reconnect | Contract + browser; live generation riêng |
| FEW-14 Run/poll | Chat card + inspector + Study cùng run, background tab/offline, terminal/retry | Một resource policy; không poll vô hạn hoặc hiển thị DONE cũ cho retry mới | Unit + browser/network |
| FEW-15 Practice | Quiz/flashcard/mock exam, timer, double submit, reload/navigate | Attempt/progress đúng owner; chấm điểm server giữ nguyên; không cộng hai lần | API/DB + browser |
| FEW-16 Artifact | Summary/map/plan/canvas/lesson/podcast; notebook double click; download | Renderer đầy đủ, idempotent save, progress không mất; output private có ACL | Integration + browser |
| FEW-17 Media | Play/pause/seek/fullscreen, missing asset, stale export, download MP3/MP4 | Readiness do policy thật; preview/pass fixture không được tính export thật | Browser + media file validation |
| FEW-18 Memori | Candidate approve/reject, facts CRUD/pin, graph, shared conversation | Chỉ recall fact hợp lệ, đúng user, invalidation đủ scope, no private leak | API/DB + browser |
| FEW-19 Decision | Proposal pending/approve/reject, double approve, expired/revoked quyền | Phân biệt được duyệt với job thực thi; không tự duyệt hoặc lộ dữ liệu riêng | API race + browser |
| FEW-20 Provider | Add/update/remove key/account, OAuth return, quota/error/unverified | Mọi selector cập nhật không F5; key hợp lệ khác model call verified; manual model không đổi ngầm | Browser + provider contract; live probe riêng |
| FEW-21 Metrics | Data partial, trên page limit, lỗi một resource, learner/workspace scope | Tổng/cửa sổ đo đúng; unknown không thành 0/success; không lẫn learner khác | API fixtures + browser |
| FEW-22 Utility | Settings, avatar/password/session, Users admin/non-admin | Quyền và local draft fencing giữ nguyên; không exposed user/admin data do shell | API + browser |
| FEW-23 UI | Viewport/zoom, VI/EN, dark/light, IME, focus/keyboard, resize, long table/code | Không overlap, nút/bảng đọc được, composer không nhảy, dialog focus trả đúng | Browser screenshots + assertions |
| FEW-24 Performance | Nhiều tài liệu/hội thoại/run, stream dài, đổi pane lặp | Không request fan-out vô hạn, không leak listener/blob/timer; main input vẫn đáp ứng | Network/performance profile |
| FEW-25 Target Agent | Handoff/wait/Stop/resume, event schema cũ/mới, unsupported capability | Chỉ mở sau BE contract; không public raw reasoning, một final verdict | Backend fault injection + browser |

Fixtures không thay real-provider generation; mock error không thay worker recovery. Nghiên cứu độ đúng evidence, Critic và hiệu quả học tập giữ protocol riêng. Sau mỗi phase chạy regression BE bị tác động, không chỉ test FE.

### 11.1. Công cụ và quality gate

Giữ test tiện ích Node hiện có. F0 chốt component-test setup tối thiểu (đề xuất Vitest + Testing Library) nếu cần test hooks/components; kiểm version tương thích dependency trước khi thêm. Browser E2E kế thừa các campaign probes hiện có, chuẩn hóa fixture/config để không phụ thuộc hardcoded cache path hoặc tài khoản cá nhân. Có thể đưa vào Playwright runner ổn định; không cần giữ hai browser stack cho cùng một bộ ca lâu dài.

Một phase chỉ hoàn tất khi có: test contract/reducer cần thiết, lint/typecheck/build, browser flow ảnh hưởng, source hash + config + fixture scope và bằng chứng đã làm sạch secrets. Đo baseline trước rồi đặt budget cho request count, render/TTFT và bundle; không tự cam kết giảm latency AI bằng thay layout.

## 12. Tài liệu phải cập nhật khi triển khai

Tài liệu này không thay mô tả runtime bằng TARGET. Khi phase thực sự đổi behavior, cập nhật các tài liệu sở hữu cùng lúc:

| Thay đổi | Tài liệu |
|---|---|
| Source/module/controller mới | `AGENTS.md` phần cây nếu cần, `docs/CODEBASE_INVENTORY.md`, mục lục/catalog |
| Navigation/route/permission | API/UI đặc tả use case, Manual Chat Test Plan và flow UML 01/02/10 |
| Chat/state/source/terminal | `chat_modes_matrix.md`, Agent architecture và UML 06/07 |
| Reader/upload/native locator | Preprocessing, API Reference và UML 04/05 |
| Study/practice/export | API Reference/Study, UML 09, acceptance test matrix |
| Memori/learner/approval | Memori Guide, decision protocol và UML 07/08 |
| Provider refresh/manual/Auto consumers | Auto Router docs và UML 03 nếu contract thay đổi |
| Backend schema/event/task mới | ERD, migration/API contracts, target-to-runtime status và research protocol |

Render lại hình/HTML báo cáo tương ứng khi PUML source thực sự đổi. Báo cáo tuần, DOCX/PDF và receipt có ngày vẫn là snapshot; không tự đổi lịch sử thành đã triển khai. Không cập nhật tất cả 10 flow chỉ bằng sửa ngày.

## 13. Baseline thực chạy trong lượt lập plan

| Phép kiểm ngày 02/11/2026 | Kết quả | Giới hạn |
|---|---|---|
| Năm file test Node: providerStatus, modelDisplay, mathSecurity, citationParser, sourceUrls | **75 pass, 0 fail, 0 skip** | Tiện ích/contract với fixtures, không phải 75 hành trình sản phẩm |
| `npx --no-install tsc --noEmit -p tsconfig.app.json` | PASS | Static typecheck theo cấu hình hiện tại, không strict toàn bộ |
| `npx --no-install tsc --noEmit -p tsconfig.node.json` | PASS | Tooling config, không phải browser |
| `npm run lint` | PASS | Không chứng nhận correctness runtime |
| `python -B scripts/test_documentation_maintenance.py` | **14 test đạt** | Kiểm công cụ bảo trì tài liệu, không kiểm chức năng ứng dụng |
| `python scripts/maintain_documentation.py --catalog --check` | Chưa đạt toàn repo | Đã sinh catalog; kiểm 1447 liên kết, còn ba liên kết thiếu và một preservation error do PDF thiếu |

Node `v22.14.0` phát ExperimentalWarning cho type stripping; các test vẫn pass. Lượt này không chạy lại build, backend suite, browser campaign, live provider, upload hoặc media generation. Bằng chứng runtime cũ phải đọc theo đúng receipt, không suy rộng từ baseline trên.

Các lỗi docs còn lại nằm ngoài plan mới: hai link tương đối trong `docs/reports/history/CHAT_MODES_MATRIX_BEFORE_UNIFICATION_2026_11_02.md`, và `docs/research/README.md` trỏ đến `52300082_52300065_52300038.pdf` đang thiếu. Lượt kiểm không báo contract error hoặc missing local evidence. Không tạo PDF thay thế giả hoặc xóa hồ sơ để làm gate đạt.

## 14. Việc nên triển khai đầu tiên sau khi duyệt plan

**Đính chính cùng ngày 04/11:** người dùng không muốn một danh sách lọc tác vụ
đổi tên. UI mới port cấu trúc LearningDashboard/NewLearningPage/LearningCard
của DeepTutor: bốn khu Books/Mastery/Practice/Reading, trang bắt đầu riêng và
navigation con; trang chính chỉ có hoạt động đã học/ôn đến hạn. Books/path
creation chưa kết nối và bị vô hiệu hóa; mục tiêu hiện có không giả thành
path. Backend hoãn trong LEARN-BE-01..11 (thêm hợp đồng sách có chương/trang).
Phần điều chỉnh trước bên dưới giữ làm lịch sử, không là layout hiện hành.

**Điều chỉnh UI Học tập 04/11:** người dùng yêu cầu bỏ trang Tiến độ, dùng bố cục thư viện học tập theo DeepTutor trước. `/learning` thay dashboard bốn tab; `/analytics` giữ redirect cùng query/hash để không đứt liên kết cũ. Thẻ học liệu/kết quả, bộ lọc nhóm/loại, ôn đến hạn và các viewer dùng API hiện có; không dựng Mastery Path giả. Backend theo mục tiêu, đề cương, phiên học, bằng chứng và chọn bước kế được bổ sung thành **LEARN-BE-01..10** trong [plan chính](../../IMPLEMENTATION_PLAN.md#giai-đoạn-6--vòng-học-tập-và-quyết-định-cá-nhân), chưa làm trong lượt UI. F21 và BUILD-65 không tự thành hoàn tất vì thay bố cục.

Chọn **F0 + F1**, rồi tách controller Chat trong F2 trước khi đổi bố cục diện rộng. Vertical slice đầu tiên là **chọn workspace -> chọn nguồn -> Chat/P3 -> bấm citation -> xem tài liệu cạnh câu trả lời**. Slice thứ hai là **Chat tạo Study -> theo dõi một run -> mở luyện tập -> lưu progress -> cập nhật thống kê/Memori đúng user**.

Đây là hai đường xuyên miền thể hiện đúng trọng tâm phân tích học liệu và hỗ trợ quyết định học tập. Hoàn thành hai đường này với state/ACL/transaction đúng sẽ có nền chắc để mở thêm Supervisor, knowledge navigation và học tương tác, thay vì chỉ tạo một màn hình mới bên trên các luồng rời rạc cũ.
