# Kế hoạch xây Chat đa tác tử trên TheDocAI

**Điều hướng:** [Bảng kế hoạch chung](README.md#bảng-điều-hướng-kế-hoạch) ·
[Thiết kế tích hợp](research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md) ·
[Checklist 644 mục cũ](reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).

**Cập nhật:** 23/11/2026. **Revision:** 3.26 — sửa cỡ chữ/danh mục Agent, tệp theo nhóm và xem nội dung/xuất xứ. Nghiệm thu model và nghiên cứu không đồng nhất với kiểm thử kỹ thuật.
**Bổ sung 04/11/2026:** backlog Trợ lý Sổ tay dùng chung runtime Chat/Agent tại
[giai đoạn 6A](#giai-đoạn-6a--trợ-lý-sổ-tay-dùng-chung-runtime-chatagent).
Ghi chú04/11 chỉ lập kế hoạch; cập nhật14/11 có source theo phạm vi bên dưới,
không tự nghiệm thu mọi NOTE/UAG chỉ từ refactor.
**Trạng thái:** TARGET / NOT IMPLEMENTED đối với mọi ô chưa tích bên dưới.
Ghi chú chỉ-lập-kế-hoạch ngày 02/11 là lịch sử; các lát cắt triển khai tiếp được ghi theo ngày bên dưới.

**Mô tả đề tài hiện hành16/11:** [Bản mô tả chi tiết sau nâng cấp](MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.md)
giữ V6/mô tả cũ làm baseline tài liệu trước đợt FE/Chat/Agent theo mốc user xác
nhận. Không thay tên đăng ký, sửa metric lịch sử hoặc tạo plan thứ hai.

## Lộ Trình Hợp Nhất 11/11

### Danh Mục Và Xuất Xứ Tệp23/11

[Báo cáo](agent-build-2026-11-13/AGENT_DIRECTORY_FILES_UI_2026_11_23.md).
Sửa CSS chung đè header14px thành21px. Danh mục Agent mở launcher/hội thoại
hiện có; cấu hình dùng panel phải, không mở editor hai cột với danh sách.
Kho ngoài giữ toàn workspace; hồ sơ nhóm thêm view Tệp dùng cùng component,
API lọc conversation_id cho native/legacy file và ảnh, không nhận quyền mới.
Mỗi file hiện nguồn hội thoại/trang; tên mở nội dung đã lưu, tải riêng và mở
hội thoại gốc. Preview kiểm lại lineage như download, không hiện draft lỗi.
Tổng quan/Thành viên/Cấu hình gộp một tab Hồ sơ nhóm liền trang, Bộ nhớ/Tệp riêng;
title13px, Lưu/Phiên bản là nút viền icon+chữ ngắn cao28px cùng hàng, không icon
trần hoặc nút chữ lớn. Tạo Agent xong mở launcher.
Menu chung Chat/nhóm gồm liên kết/tải/xóa hội thoại; Agent giữ thao tác riêng,
xóa hội thoại khác xóa Agent, xác nhận/khóa khi chạy, dùng xóa mềm và cache hiện có.
Không xóa Agent/tệp QA hoặc gọi model; LIB26-05..08 để trống chờ nghiệm thu.
Cá nhân/Nhóm đổi thẻ lớn thành hàng danh sách gọn, tên13px/avatar/action28px,
mô tả một dòng có điều kiện, giữ tên đầy đủ qua tooltip và đường vào cũ.

### Kho Tệp Và UI Nhóm22/11

[Triển khai và kiểm thử](agent-build-2026-11-13/FILE_LIBRARY_UI_2026_11_22.md).
Header Chat/Agent/nhóm dùng icon thư mục, panel phải có combobox tất cả/ảnh/
7 định dạng native, tải và về hội thoại gốc. Bong bóng dùng cùng panel;
Sổ tay chỉ liệt kê file của trang. Bỏ phần Tệp Agent đã tạo trong hồ sơ nhóm.
Hồ sơ nhóm có icon tổng quan/thành viên/cấu hình/memory, lưu thay đổi chung;
form Agent/nhóm liền trang, hai cột desktop/một cột mobile, chọn thành viên
qua menu giới hạn8. Tool grants giữ schema16, không thay quyền/model32k.
API danh sách no-store, owner/workspace/session và source/branch recheck;
file lỗi lịch sử không hiện/tải/xuất tiếp, không sửa/xóa dữ liệu cũ. Ảnh chỉ
từ hội thoại owner còn tồn tại, không staged Edit. Không gọi model để test UI.
LIB26 bổ sung chưa tích; ca model tạo Word sau lỗi quota vẫn chưa nghiệm thu.

### Kiểm Chat Tạo File22/11

[Kết quả và giới hạn](agent-build-2026-11-13/CHAT_FILE_LIVE_2026_11_22.md).
Kiểm Chat thật trong huhuhu, cùng model3.1-flash-lite và nguồn Iris đã chọn.
Phát hiện partial review mất khung bảng; sửa giữ nguyên các hàng đã xác minh.
Lệnh tạo file có tối đa một lần soạn lại và kiểm chứng độc lập bằng cùng
nguồn/model/budget, không phát nội dung chưa kiểm hoặc tự truy xuất thêm.
Generation/review lỗi không tự xuất câu báo lỗi thành tài liệu. Công cụ Office
trong mẫu Agent phải chủ động chọn, giữ schema16 quyền và cấu hình cũ.
Quota503/429 ở model/Critic được giữ là lỗi, không tính pass hoặc retry ẩn.
Chưa nghiệm thu toàn bộ luồng model tạo Word sau sửa; FILE26-13..15 chưa tích,
không chạy campaign644 hay nhận parity AI từ hồi quy/parser/UI.

### Tạo File22/11

[Thiết kế, giới hạn và kiểm thử](agent-build-2026-11-13/DOCUMENT_FILES_2026_11_22.md).
Renderer xác định hỗ trợ MD/TXT/CSV/DOCX/XLSX/PDF/PPTX; không exec mã model,
filesystem tùy ý, macro hoặc tải URL/ảnh từ nội dung. Chat và Sổ tay đóng gói
phản hồi an toàn theo lệnh định dạng tường minh; Agent/nhóm có grant riêng
`create_document_file:v1`, không tự nâng quyền cũ. File cùng phản hồi/delivery,
không tạo bong bóng Agent thứ hai chỉ để tải tệp. Toolbar bốn bề mặt có xuất
phản hồi đã lưu; chỉ gửi ID, server tự lấy nội dung đã được phép.

Receipt idempotent, flush theo transaction publication/Edit; tải lại kiểm
owner/workspace, branch, trang/session/reset và source dependencies. Sổ tay
reset purge bản sao file của thread. Native export không enqueue media job.
ARCH26-F01 được nối một phần bằng7 định dạng trên, không tự đóng JSON,
export mọi dữ liệu ứng dụng hoặc mọi tiêu chí acceptance. FILE26 bổ sung
ở checklist644 giữ chưa tích; không chạy lại campaign644 hoặc nhận AI parity.

### Panel Và Gợi Nhớ22/11

[Chi tiết/kiểm thử](agent-build-2026-11-13/AGENT_PANEL_RECALL_2026_11_22.md).
AgentDetail dùng cùng ChatSidePanel với Chat: desktop đẩy cả header/nội dung,
mobile không overlay tối. Bỏ subtitle hồ sơ, bốn tab cấu hình cũ và câu nhắc
chọn Agent lúc tải; cấu hình có sẵn là form liền trang, wizard tạo mới giữ nguyên.
Memory Agent/nhóm thêm gợi nhớ theo câu hỏi gần nhất qua API preview owner-only,
dùng selector/budget của runtime. Không cấp grant, gọi LLM hay sửa memory;
preview khác receipt đã đưa vào ngữ cảnh. Không hiện nội dung mới như ký ức
đã dùng ở revision cũ. Giữ32k, source policy và toàn bộ checklist644 chưa chạy.

### Giao Diện Agent Và Stop21/11

[Báo cáo UI/kiểm thử](agent-build-2026-11-13/AGENT_PROFILE_UI_2026_11_21.md).
Trang Agent mở hội thoại riêng gần nhất chưa lưu trữ; chưa có thì nút bắt đầu
ở giữa. Header Chat Agent mở một panel hồ sơ bên phải, có cấu hình/bộ nhớ/
lịch sử; cấu hình chia mục và chọn nhiều qua menu. Memory auto-recall hiện có
vẫn yêu cầu grant đọc/tìm, chỉ dùng approved/còn hạn/đúng scope và lineage.
Stop chưa có root hủy transport hiện hành; root đã biết cần ACK server.
Terminal409 được hòa giải bằng history; outage vẫn giữ retry. Đây là thay
đổi FE, không đổi API/schema, nguồn, quyền hoặc tổng32k input.
Checklist AGUI26 bổ sung để trống cho nghiệm thu đầy đủ, không cộng vào644.

### Hoàn Thiện Agent Và Sổ Tay21/11

[Source, kiểm thử và triển khai](agent-build-2026-11-13/AGENT_NOTEBOOK_COMPLETION_2026_11_21.md)
là cập nhật mới nhất, thay các mô tả thiếu lifecycle/summary/Vision cũ bên dưới.

- [x] Memory Agent/nhóm có snapshot theo revision, owner preview/restore bằng
  CAS, hợp nhất2..10 mục với nội dung được duyệt và undo. Không tự overwrite
  theo similarity; xóa mục hợp nhất xóa cả nội dung gốc ẩn/snapshot/vector.
- [x] Persistent pgvector index bind scope/revision/hash/model, local-only;
  model embedding chưa warm/lỗi thì lexical fallback, không tự tải hoặc egress.
  Graph liên kết thực thể là context hint, không factual triples/citation.
- [x] Durable USER preference/goal/team agreement có thể thành pending proposal
  khi có grant; chỉ owner duyệt mới recall, không tự vào personal Memori.
- [x] Public request/result nhóm liên kết trạng thái; sửa tối đa một lần nếu
  reply gần nguyên văn public work trước đó, trong budget32.000/caller reserve.
  Không cắt prose mù hoặc coi peer agreement là bằng chứng mới.
- [x] Sổ tay có extractive rolling summary theo trang, tối đa64 mục/24KB,
  revalidate original turn/reset/source; recall ngoài256 lượt gần với budget.
- [x] Sổ tay nhận ảnh raster tường minh, Vision cùng model/runtime, Evidence
  ảnh và Critic, lưu/tải lại/reset. Không replay raw pixels ở lượt sau, không
  tự sửa trang, gọi web/Agent hoặc đưa memory cá nhân vào trang.
- [ ] Paired live-model long-context/team benchmark,16 Study outputs, image
  billing, exports đa định dạng và full Deep Research vẫn là gate riêng.

922 regression Agent/Chat đạt; UI memory34 và Sổ tay50 với doubles, FE170
unit đạt. Chiến dịch644 không chạy lại; CAP26/MEM26 tổng giữ mở ở phần chưa
đủ acceptance, không để mục tiêu nghiên cứu biến thành khẳng định sản phẩm.

### Năng Lực Chung16/11 — Mục Tiêu Sản Phẩm

Áp dụng [ma trận mục tiêu/kiến trúc](agent-build-2026-11-13/UNIFIED_AI_CAPABILITIES_2026_11_16.md)
cho Chat, Agent riêng, nhóm và Sổ tay: tương đương chất lượng trí tuệ, dùng
capability chung nhưng không kế thừa quyền hoặc tự chủ. Không nhân bản bốn
pipeline và không gọi lồng ChatPipeline. Chat không luôn bật research; nhóm
không luôn gọi mọi thành viên; Sổ tay không tự sửa trang/tìm web/gọi nhóm.

- [x] **CAP26-01 (P1 foundation):** readiness catalog chung từ server, phân biệt
  connected/bounded/separate_workflow/not_connected với effective grants;
  authenticated read-only, không gọi model/provider hoặc lộ private config.
- [x] **CAP26-02 (P1 UI):** composer phản ánh adapter thật và grant người nhận;
  Vision/tạo ảnh chỉ bật khi đủ quyền. Loading/error/room chưa rõ fail closed,
  vẫn gỡ/tắt state cũ; không hợp quyền peer, không dùng nút UI cấp quyền.
- [ ] **CAP26-03 (P1 policy):** hợp nhất policy user/workspace/task trên các
  authority hiện có; tách read/write/file/external; recheck grants/ACL/consent
  khi thực thi và publication. Không tạo grant store song song.
- [ ] **CAP26-04 (P0):** shared RAG/evidence/model/safety adapters và page-scoped
  ContextService cho Sổ tay; provenance trang/Chunk riêng, không tạo hidden
  Conversation hoặc đưa personal Memori vào trang mặc định.
- [ ] **CAP26-05 (P0):** paired same-model quality/coverage/citation/context/
  latency benchmark bốn surface theo rubric chốt trước. Chưa nhận parity từ
  unit tests hoặc dùng chung runtime; giữ lỗi partial Chat v11 làm gate.
- [ ] **CAP26-06 (P2):** hoàn tất MEM26-P3..P5; group structured state/pins/files,
  correction/merge/expiry/source invalidation, không trộn kho riêng thành viên.
- [ ] **CAP26-07 (P3):** nối Vision/image/Study/file adapters theo grant, model,
  scope, idempotency và budget; file không giới hạn ở Markdown confirmation.
- [ ] **CAP26-08 (P3):** full research workflow/report, web consent/policy và
  delegation có budget; tách bounded P3 DAG hiện có khỏi full Deep Research,
  không tự bật web hay mọi Agent chỉ vì capability có trong nền tảng.

P0 đồng bộ chất lượng vẫn ưu tiên chính; CAP26-01/02 là phần nền nhỏ làm trước
để UI không quảng bá năng lực chưa nối. Không tích các giai đoạn lớn từ đó.

**Nâng khoảng thiếu21/11:** [Vision và đối chiếu hiện tại](agent-build-2026-11-13/AGENT_VISION_2026_11_21.md).
Tiếp theo: [adapter hành động và giới hạn nghiệm thu](agent-build-2026-11-13/AGENT_ACTIONS_2026_11_21.md).
- [x] Agent riêng/nhóm dùng ảnh request qua `analyze_attached_image:v1`, đúng
  model/grant của người nhận, TurnRuntime và tổng budget32.000 không tăng.
  Observation thành Evidence ảnh, không citation tài liệu giả; hash/persisted
  tool output/ACL/config/Stop được kiểm khi xuất bản. Không lưu raw ảnh vào
  Agent checkpoint/tool input/outbox hoặc replay lại raw vào lượt sau.
- [x] Tạo ảnh actor có adapter riêng: explicit mode + generate_image:v1,
  USER prompt/reference, durable receipt theo nonce, Stop/scope/publication.
  Không chuyển Chat, không gửi memory/history riêng; uncertain operation không
  tự thử lại. Chi phí ảnh chưa được provider báo, không nhận đủ monetary cap.
- [x] Study actor chuẩn bị tối đa4 loại trong16 tác vụ, snapshot nguồn/model,
  Job cùng giao dịch Message và dispatch sau commit/Edit CAS. Failed peer không
  queue, nonce không tạo Job trùng; không nói artifact sẵn sàng khi mới chuẩn bị.
- [x] Câu USER yêu cầu nhớ rõ ràng tạo pending proposal khi actor có grant;
  duyệt mới recall, direct theo Agent/nhóm theo room, không tự vào personal
  Memori/graph. Capacity đầy không làm mất đáp án, ACL lỗi vẫn chặn.
- [ ] Nghiệm thu model thật Study/tạo ảnh cả hai surface, quota/cost và export
  đa định dạng; testdouble/Job QUEUED không thay nội dung artifact thành công.
- [x] Bộ nhớ: review/correction/merge/undo/index/scoped entity recall và page
  rolling summary đã nối21/11; benchmark dài lượt với model thật tách riêng.
- [ ] Cộng tác: paired model benchmark về đóng góp mới, giảm lặp, citation,
  hoàn tất nhiệm vụ qua nhiều lượt, không dùng testdouble làm bằng chứng ngang Chat.
CAP26-03..08 và checklist644 giữ mở. Source/deployment/test mới ghi trong
report Vision, không sửa hoặc lấy evidence pack tool21/11 làm receipt bản này.
Lượt actions cuối:908/908 broad,44/44 focused/HTTP, Sổ tay82, FE169 đạt;
bundle `20261121-agent-actions-v2` đã nạp5173, smoke15/browser24 đạt. Hai lỗi
browser citation-chip assertion giữ nguyên. Live Vision1/2 (nhóm Critic quota)
vẫn chưa đạt toàn phần, Study/image native chưa live đủ. Helper dừng, guard0;
report actions và pack mới ghi đầy đủ, không đóng CAP26 hoặc chạy lại644.

**Tiếp21/11:** [đối chiếu DeepTutor và nâng tool](agent-build-2026-11-13/AGENT_TOOLS_2026_11_21.md).
- [x] AssistantAgent thêm5 tool read-only: list_source_documents/read_source_chunks,
  list_agent_files/read_agent_file/search_agent_files. Đọc canonical chunk đúng
  phiên bản, citation vẫn qua Critic; tệp là draft, không biến thành evidence.
- [x] Hash receipt theo root cho nguồn/tệp đã đọc, kể cả peer và phần không cite;
  kiểm tới publication. Không đọc failed/staged/future-Edit files, raw tool
  results không replay vào private history lượt sau. Không mở filesystem/web/exec.
- [ ] Nghiệm thu model thật việc chọn tool và cộng tác tốt hơn: hồi quy với
  doubles không chứng minh giảm lặp/latency hoặc ngang Chat/DeepTutor.
Agent đã lưu không tự thêm quyền. Template Assistant mới có tool trong picker;
capability khác không tự kế thừa, budget32.000 và các CAP26-03..08 vẫn giữ.
Kiểm21/11: broad842 trước numeric normalization cuối, focused89 trên source
cuối, Sổ tay82 đạt. Catalog serving5/smoke15 đạt, không model turn hoặc room
mới, hash protected data không đổi. Đây chưa phải paired model benchmark.

**Tiến độ20/11:** [Báo cáo triển khai và kiểm thử](agent-build-2026-11-13/UNIFIED_QUALITY_2026_11_20.md).
- [x] Chuẩn trả lời `answer-quality:v1` chung cho Chat conversational/RAG,
  research draft, actor và Sổ tay; không thêm mode, nhãn AI hay web tự động.
- [x] Trần thực thi trên ToolRegistry: grant của đúng actor, không hợp quyền
  nhóm; Sổ tay chỉ được gọi adapter đọc nguồn tường minh. Giữ authority ACL,
  dispatch, consent và publication, không thêm grant store.
- [x] Sổ tay có nguồn chọn riêng, retriever và claim review dùng chung,
  citation lưu/tải lại và kiểm quyền/Chunk trước commit, history, replay;
  reset xóa receipt nguồn; trang người dùng không thành evidence đã xác minh.
- [x] Theo lựa chọn user: giữ32.000 input mỗi lượt nhóm, không nâng64.000.
  Khi preflight input hết và đã có peer hoàn tất, lưu thông báo vận hành cùng
  public work đã kiểm, chờ tin nhắn mới; `continuation` riêng, không nhận nhiệm
  vụ đã xong. Không tự gọi model/retry/resume hoặc đưa failed private draft vào
  lượt sau. Source/Stop/publication fences và Edit staging giữ nguyên.
- [ ] Nghiệm thu chia lượt bằng model thật, semantic-delta và full task completion;
  phát hiện/bàn giao không đồng nghĩa hết lặp hoặc đã làm xong nhiệm vụ nhiều bước.
- [x] Phân biệt review budget/review outage/retrieval outage trong notice và
  metadata, không phát unreviewed draft; cachev26 không tái dùng wording cũ.
 135 hồi quy source/provenance đạt; không tính live lỗi trước thành pass.
- [ ] Đóng CAP26-03: còn policy user/workspace/task đầy đủ và mọi adapter.
- [x] Sổ tay dùng chung bounded context selector: tối đa256 cặp ứng viên cùng
  trang,8 cặp gần +4 cặp cũ theo budget, không trộn trang/owner hoặc đọc trước
  reset. UI history vẫn20 cặp; source dependencies kiểm lại tới publication.
- [x] Handoff theo USER mới mang goal_message_id, receipt/hash của USER gốc;
  không lấy failed private draft. Draft/Critic của actor cùng excerpt giới hạn;
  assistance đã duyệt không kích hoạt vòng truy xuất thừa. Provider refusal
  không có model identity được phân loại review outage, không báo sai model.
- [ ] Đóng CAP26-04: còn page rolling summary, các hợp đồng thread/block/proposal
  và đầy đủ NOTE gates; old-episode recall không phải Chat memory parity.
- [ ] Đóng CAP26-05: smoke cùng model/nguồn không thay held-out/equal-budget
  benchmark dài lượt, đánh giá ngữ nghĩa, độ trễ và độ ổn định provider.
Các gate CAP26-06..08 và checklist644 vẫn mở. Không ghép các lượt thử thành
100% hoặc dùng việc tắt quyền để nói capability chưa nối đã hoàn thành.
Lượt tiếp20/11 có Sổ tay82/82 (gồm200 lượt,reset,revoke,concurrent source reads).
Live v11 team0/3, v12 continuation0/1 gặp provider503/429; giữ fail/rubric cũ.
Broad source cuối815/815, core83/83; smoke sau nạp cuối15/15. Xem report20/11
cho giới hạn từng receipt; chưa nhận full task completion hoặc parity model.
Source cuối helper v4 đã qua182 regression, Sổ tay79; bộ rộng trước helper
v4 đạt785. Live final v4:12/12 ca bốn surface trên huhuhu, gồm source đủ/partial/
general không chọn tài liệu. V1=6/8, v2=8/8, v3=7/12 được giữ riêng. Không lấy
functional smoke đó đóng CAP26-05 hoặc gate memory/media/research còn lại.
CAP26-01/02 lên5173 với `20261116-unified-capabilities-v1`: BE212, FE166,
browser76 và smoke15 đạt. Browser không tạo lượt AI mới; lỗi header-loading
assertion lần đầu giữ receipt, sửa wait đúng trạng thái rồi chạy lại.
[Ma trận trạng thái hiện tại](chat_modes_matrix.md) giữ tách khỏi mục tiêu.

**Kiểm tiếp workspace16/11:** [báo cáo thực chạy](agent-build-2026-11-13/WORKSPACE_TEST_CONTINUATION_2026_11_16.md)
giữ đúng owner/workspace cũ, lưu riêng live v12 và follow-up ngữ cảnh/điều phối.
BE344/FE166, browser76 và smoke15 đạt không đóng CAP26-05 hoặc MEM26-P5.
Phân biệt lỗi completeness/actor execution/delegation với giới hạn regex
của checker; không đổi raw fail thành pass sau khi đọc đáp án. Không restart
dịch vụ hoặc triển khai thêm capability trong lượt kiểm thử này.

**Chuyển workspace theo user:** [huhuhu, học liệu thực có sẵn](agent-build-2026-11-13/HUHUHU_WORKSPACE_TEST_2026_11_16.md).
User xác nhận xóa cả hội thoại/nhóm cũ tại workspace này;92 phòng xóa mềm qua
API, snapshot tài liệu/Agent/skills/memory không đổi. Phase test mới không
xóa tiếp, không upload hóa đơn QA vào corpus; giữ phòng TEST16 cho user đọc.
Các gate mới thấy trên học liệu thực: actor lấy hàng đầu của chunk thay vì
hàng đầu CSV; peer đúng nhưng final lead verification lỗi; group partial
vượt input budget. Giữ CAP26-05/PARITY mở, kiểm ordinal và budget/publication
riêng trước khi nhận ngang chất lượng Chat.

**Test rồi fix17/11:** [báo cáo source và receipt](agent-build-2026-11-13/HUHUHU_FIXES_2026_11_17.md).
Đã thêm source-order CSV/JSON anchors theo latest scoped version, bounded
actor excerpts, giữ ý định câu hỏi gốc qua tool rewrite và Chat source pack;
siết source-absence/assistance review. Baseline16/11 là10/24. Không nới ACL,
grants, ngân sách hoặc checker để lấy pass; giữ mọi lần fail và kiểm targeted
model thật tiếp trong huhuhu, không xóa thêm hội thoại.
Source cuối87 regression và live9/9 metadata/CSV/partial đạt; baseline cùng
9 ca4/9. Không dùng đó đóng CAP26-05, generic ordinal, long budget hoặc
naturalness; cần kiểm tiếp đa tài liệu/hai peer và các ca ngoài9 targeted.

**Cộng tác tiếp nối17/11:** [báo cáo](agent-build-2026-11-13/TEAM_CONTINUATION_2026_11_17.md).
Source thêm team-continuation:v1: public responses theo member/room được đặt
sau history trước mỗi actor call, không copy thêm vào action result. Phân
biệt task của actor và original goal; lead chốt phần còn lại thay vì bắt buộc
nhắc toàn bộ đáp án. Assistance v3 nhận cùng public context, review riêng
lặp verified/team content, thiếu cờ thì không phát hành candidate. Không
thêm grant, chia sẻ private history hay bỏ citation gate. Targeted regression
và model/live/serving có receipt riêng; không đóng gate parity từ prompt tests.
Tiếp19/11: bounded citation-alignment repair phải sinh draft và reverify,
không dùng Critic rewrite hoặc thay marker rồi bypass gate; cùng budget và
quota citation-repair cũ. Regression156 đạt. Live ASGI17/11 v4=0/3,v5=1/3
giữ nguyên; kết quả serving sau nạp source19/11 phải kiểm riêng.
Serving19/11 v1=1/3, còn provider empty response/MAX_INPUT_TOKENS và factual
recap lặp; browser một phòng14/14 không chứng nhận hết lặp. Guard bổ sung
kiểm lại input reserve sau Critic trước optional rewrite, regression157 đạt,
không tăng budget. Bản cuối nạp sau guard0; các gate chất lượng vẫn mở.
Live serving v2 cuối vẫn1/3: provider/actor lỗi và partial peer lặp150; input
budget không tái hiện trong3 ca nhưng chưa chứng nhận ổn định. Xem prose còn
recap/UUID công khai bị in vào response. Ưu tiên semantic-delta/packing và
provider reliability; không nhận vượt Chat hoặc đóng ADD26-21..24/CAP26-05.

### Bộ Nhớ Theo Phạm Vi16/11 — Đang Triển Khai

Yêu cầu đã duyệt: một ContextService cho Chat/Agent/nhóm, không gọi lồng
ChatPipeline; operational context tự cập nhật từ dữ liệu đã commit, semantic
memory có kiểm soát. Không trộn agent_id/user_id/room_id; group hiện là một
conversation đã cấu hình, chưa có group_id xuyên nhiều phòng. Không tự cho
phòng khác đọc ký ức chỉ vì có cùng thành viên. Kế thừa TurnRuntime, summary,
reviewed AgentMemoryEntry, Memori, public ledger và PostgreSQL hiện có.

- [x] **MEM26-P0:** scope/ACL trước prompt; không đưa agent.config.memory hoặc
  private recall vào nhóm; provenance và revalidation khi nguồn thay đổi.
- [x] **MEM26-P1:** ContextService chung, bundle bất biến, recent history,
  verified summary và recall lịch sử cũ; budget/ranking theo loại dữ liệu.
- [x] **MEM26-P2:** GroupContextAssembler lấy goal, assignments, user pins,
  public work và files; không diễn giải response là task thực tế đã hoàn tất.
- [x] **MEM26-P3:** lifecycle sau commit, phân biệt operational/semantic;
  tạo/duyệt/thay thế/thu hồi/hết hạn, source lineage và chống mất cập nhật.
- [x] **MEM26-P4:** semantic recall theo scope, ranking relevance/recency/
  importance/trust; không egress memory qua embedding provider không được phép.
- [ ] **MEM26-P5:** UI cho biết context đã sử dụng và benchmark 100–200 lượt,
  hai phòng, member tiếp nối, Edit/delete, concurrent updates, F5/restart,
  conflicting memory, latency và chống rò dữ liệu. Test doubles không thay
  cho paired same-model quality evaluation.

P0..P2 đã kiểm bằng scoped-context regression và lên serving16/11; xem
[báo cáo/giới hạn](agent-build-2026-11-13/SCOPED_CONTEXT_2026_11_16.md).
P3 có source-linked proposals, owner edit CAS/audit, revoke/expiry và21/11 thêm
restore/merge/undo, pending durable USER signals. P4 thêm persistent pgvector
và bounded entity-linked recall theo scope; không phải personal Neo4j graph
hoặc semantic truth guarantee. P5 đã có group
context receipt UI và ca200 lượt với model doubles, chưa paired live-model
benchmark. Không tích chiến dịch644 hoặc nhận tool/Notebook parity từ các test này.
P3/P4 tích theo chức năng và hồi quy/API thật21/11; P5 giữ mở cho paired model
acceptance dài lượt, không nhận đã nhớ đúng mọi tình huống từ các ô kỹ thuật.
Đối chiếu năng lực menu/Study/ảnh/Sổ tay hiện hành ở
[ma trận Chat](chat_modes_matrix.md#đối-chiếu-năng-lực-1611).

Đánh dấu từng phần theo receipt thực chạy, không nhận hoàn tất chỉ vì thiết
kế hoặc API đã có. Bản góp ý gốc được user gửi16/11, nội dung hợp nhất vào đây;
không yêu cầu người tiếp nhận truy cập attachment bên ngoài repository.

### Chính Sách Nguồn15/11

**Header theo ngữ cảnh16/11:** bỏ icon/popover thông tin nguồn; giữ evidence
gate/citation. Chat mở Memori cá nhân, Agent mở bộ nhớ riêng, nhóm mở bộ nhớ
chung trong hồ sơ nhóm. Không tự chuyển ký ức cá nhân vào nhóm hoặc nhận đã
có semantic recall parity. Chi tiết/receipt ở [báo cáo header](agent-build-2026-11-13/CHAT_HEADER_CONTEXT_2026_11_16.md).

**Tiếp nối UI16/11:** tách bốn lựa chọn lọc khỏi menu nhãn; archive hội thoại/
nhóm đặt cạnh chọn nhiều, không còn section Settings. Archive nhóm ẩn directory
đang dùng nhưng không xóa room/membership; restore hiện lại. Hàng tên và ba chấm
chung nền hover/active. Thu nhỏ tên nhóm/tiêu đề bong bóng, prompt user nền xám.
Fallback khẩn cấp không đòi upload theo mẫu; phản hồi bình thường do model viết,
giữ gate không đoán private/live facts. Không nhận mọi phản hồi model đều đúng.
Phụ lục [ADD26-01..17 trong checklist644](reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md#bổ-sung-1611-chat-agent-và-nguồn-yếu)
để trống toàn bộ cho lần nghiệm thu lại, không chạy lại toàn chiến dịch trong
lượt này và không đổi lịch sử 644 mã. Report16/11 là nguồn receipts hiện hành.

Tiếp nối sau live review: absence/exclusivity không dùng retrieval im lặng
làm audit toàn nguồn. Guard hữu hạn đòi literal assertion trong evidence đã
cite + Critic support, không chỉ quote có mặt (có thể phủ định chủ đề khác).
Paraphrase/dịch phủ định được xử lý bảo thủ; scoped help vẫn được review.
Citation ngoài visible set chỉ được rewrite tối đa1
lần trong budget/grants hiện có. Giữ receipt v4/v5 để thấy regression và đọc
report16/11 cho source/test/serving cuối, không đóng S6 chỉ vì sửa guard.
Lượt v7 phát hiện aggregate refusal bỏ cả claim đúng: giữ riêng original claim
đã verified trong mixed draft, không nhận rejected rewrite hoặc vượt contract/
conflict/outage/citation veto. Cache v18; lưu v7 thất bại và kiểm lại source mới.
v8 tiếp tục lộ câu partial thiếu tên trường và catalog cắt phép tính ngoặc đơn:
assistance v2 bỏ marker trong bản sao context, yêu cầu gọi tên ý chưa xác nhận
nhưng không kể corpus; Critic v12 giữ câu tính toán có ngoặc. Cache v19, không
giảm các gate an toàn hoặc thay rubric để nhận đạt; xem receipt hoàn tất.
v9 đạt22/23, một nhóm lỗi citation từ task giao việc: loại marker khỏi prose
task, không chuyển nguồn/quyền; literal code giữ nguyên. Peer lặp sai citation
fail riêng, caller nhận failure và tiếp tục với phần việc hợp lệ; root sai,
model mismatch/scope/Stop/budget vẫn fail closed. Không biến peer lỗi thành
peer đã kiểm chứng. Receipt v9 giữ nguyên, kiểm lại source sau sửa boundary.
Tiếp nối v10: câu đúng về hóa đơn khác vẫn không trả lời đúng mã được hỏi.
Guard ID tường minh VI/EN đối chiếu title/excerpt của cited evidence; ID gốc
người dùng ưu tiên task giao việc. Đây là guard hữu hạn, không entity resolver
cho mọi tên tài liệu/ngôn ngữ; cache v20, giữ general assistance và quyền cũ.

**Điều chỉnh được duyệt16/11:** chỉ một Chat mặc định, không tên/selector ba
mode trong trang chính hoặc bong bóng nhỏ. Không chèn nhãn AI hay câu dẫn mẫu;
model tự diễn đạt ranh giới nguồn khi cần. Thiếu học liệu vẫn giúp bằng khái
niệm/phương pháp/ví dụ giả định, không đoán dữ kiện riêng hoặc thông tin mới.
`natural-source-assistance:v2` bổ trợ sau gate, có review độc lập, ngân sách và
scope/cancel hiện có; review này là heuristic, không chứng minh mọi câu đúng.
Web backend giữ tùy chọn/tắt, không còn nút tìm hoặc lời mời tự động trên Chat.
Peer có citation payload riêng đã kiểm quyền; tệp và lời nói cùng delivery
gom một response. Xem [báo cáo16/11](agent-build-2026-11-13/NATURAL_SOURCE_RESPONSES_2026_11_16.md)
để phân biệt source đang sửa, test và serving, không lấy ghi chú này đóng gate.

**Người dùng đã duyệt triển khai.** Source đã có EvidencePolicy cho Chat RAG
text và mỗi independent actor/peer, web pack có xác nhận và capability UI.
Đọc [báo cáo triển khai](agent-build-2026-11-13/SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md)
cho receipt/rollout và giới hạn; không đồng nhất source với serving hay đóng toàn plan.
Agent/nhóm chưa ngang mọi năng lực Chat: chung runtime không đồng nghĩa đã có
toàn bộ memory/graph, ảnh, Study và adaptive source recovery. Đối chiếu code,
ma trận năng lực, căn cứ nghiên cứu và acceptance chi tiết ở
[phụ lục nguồn yếu](agent-build-2026-11-13/SOURCE_POLICY_RESEARCH_PLAN_2026_11_15.md).

Theo dõi S1..S6 trong phụ lục, ánh xạ vào các ID hiện có, không thêm một plan cạnh tranh:

- [ ] **BUILD-53/S1..S2:** phân biệt relevance/coverage/claim support/conflict/
  freshness/error; repair trong selected corpus có budget. `% khớp` không phải
  xác suất đúng; không dùng một ngưỡng70% chung để quyết định cho model đoán.
- [ ] **BUILD-73/PARITY-03/S3:** EvidencePolicy + compose/publication gate chung
  cho Chat/direct/mọi peer. Background giữ provenance nội bộ, model diễn đạt tự nhiên và không bịa citation;
  dữ kiện riêng thiếu thì hỏi đúng nguồn, explicit source-only không bị lách.
- [ ] **BUILD-71..72/S4:** grant/consent có revision/expiry, search/fetch và source
  snapshots, SSRF/injection/egress/Stop gates. Không có provider thì disabled;
  thiếu nguồn không đồng nghĩa được tự gửi tài liệu/chat riêng ra Internet.
- [ ] **BUILD-70/74/S5:** nhóm dùng coordinator + root research budget/ledger,
  dedup truy vấn và nguồn theo mục; chỉ mở outline/Research khi tác vụ cần.
- [ ] **PARITY-06/S6:** paired Chat/direct/group cùng model/nguồn/quyền;
  tests correctness/security riêng với live-model quality, có cost/latency và
  no-fabricated-citation/no-unauthorized-egress gates.

**Receipt16/11 và việc tiếp theo trong S3/S6:** source v20 đã kiểm465 backend,
FE163; full live v10 đạt20/23, targeted v11 đạt13/14, không full23 mới hoặc
same-model benchmark (Agent QA Auto dùng3.5, Chat/nhóm3.1). Giữ lỗi Chat partial
v11 làm regression: atomic claims/citation binding phải giữ tổng tiền dù cùng
câu có limitation; model rewrite chỉ được xuất sau verify lại trong budget.
Tiếp theo kiểm action-schema sau tool tạo file và source intro thừa; không
sửa rubric, không đánh dấu toàn S3/S6 từ số unit/browser đạt. ADD26-03/09/16
vẫn trống trong checklist644 cho lần nghiệm thu lại.

S1 contract và S3 gate đã nối ở standard text Chat/independent actors; fixed
P3 giữ contract riêng. S2 có bounded actor repair/root dedup và fallback Chat
cũ, chưa hợp nhất hoàn toàn. S4 có one-turn consent/fetch/expiry/revoke, chưa
có durable workspace policy/cancel ticket trước fetch. S5 chưa là full report
workflow. S6 đã kiểm correctness bằng doubles (regression749/targeted146,
browser20/nhóm34); serving HTTP22/deployment14 đạt ở5173, chưa có paired live benchmark.
Giữ BUILD-53/70..74 và PARITY-03..06 mở đến khi source/test/receipt đạt.

Tiếp nhận công việc qua [bàn giao phiên hiện hành](READ_FIRST_CURRENT_WORK.md),
không tạo plan rời. Tiếp nối12–13/11 đã nối public Chat context/ranh giới Edit
và published-parent actor history, dùng chung output sanitizer cho public Agent
events/Markdown, thêm `personal_memori_search:v1` opt-in tái sử dụng Memori cá
nhân. Direct-only, không Edit/nhóm, không cấp mặc định, recheck content hash
trước tool/model/publication. Đây không phải consolidation/graph adapter/undo,
không đưa private memory vào nhóm hoặc đóng UAG-01/03. Backend633/633 và FE143
unit đạt trong phạm vi hồi quy; trạng thái deploy/E2E mới ghi ở review mục14.

Đây là thứ tự triển khai hiện hành, ưu tiên hơn các ghi chú lịch sử bên dưới.
DeepTutor là trục UX và runtime theo ngữ cảnh; OpenAgents bổ sung delivery,
approval và work-thread; xiajiao bổ sung các pattern memory/tool/scheduling.
Không ghép ba backend, không thay auth/provider/storage của TheDocAI và không
biến nhiều Agent thành một model đóng nhiều vai. FE chỉ ở `fe/`, cổng5173.

### Ranh Giới Dùng Chung

Lượt14/11 mới: `TurnRuntime` dùng chung execution/deadline/cancel/provider cho
Chat standard/research, direct/group actor và Notebook assistant; mỗi delivery
vẫn có scope/model/history/grants riêng. Sổ tay thêm API/history theo trang,
CAS/idempotency và publication adapter riêng, không tạo Chat ẩn hoặc tự ghi
Memori. PUML06 gom bốn bề mặt. [Tổng hợp source/test/rollout](agent-build-2026-11-13/SHARED_TURN_RUNTIME_2026_11_14.md)
phân biệt phần mới với lịch sử bên dưới. Durable wait/resume, note block proposals
và tất cả tool parity không được suy ra từ executor chung.

Tiếp nhận trên máy `thuyv` tại HEAD `2cb4aad`: đã nối Stop root/children/outbox
nguyên tử, cancellation fence tại admission/model/tool/file/publication, metadata
khôi phục sau F5 và trace cursor nhiều trang. Chi tiết/receipt tại
[báo cáo13/11](agent-build-2026-11-13/README.md). Không thêm migration cho Stop;
durable wait/reply/approval/resume và supersede vẫn mở. Không đóng UAG-01 hoặc
đổi `wait` thành continuation chỉ từ Stop/reconnect.

Audit14/11 bổ sung frozen terminal checkpoints, khóa scope trước public peer
publication, phân biệt fixed-P3 Stop và retry trước khi có root. Trace terminal
tiếp tục sau1.000 events. [Receipt14/11](agent-build-2026-11-13/VERIFICATION_2026_11_14.md)
phân biệt source cuối, test doubles, serving HTTP và live-provider gate còn mở.

Tiếp nhận THINKPAD14/11 tại `bbd6809` (pull ff-only: đã đồng bộ): tái hiện và
sửa race Stop dùng quyền cũ sau auth ban đầu. Kiểm lại authenticated owner,
membership và room dưới khóa tới ACK; không đổi schema/API envelope. Backend
651/651 và Stop14/14 trên PostgreSQL cách ly, không gọi model trong suite.
[Review THINKPAD](agent-build-2026-11-13/PULL_REVIEW_THINKPAD_2026_11_14.md)
ghi receipt/deployment riêng, không dùng số kiểm máy khác hoặc đóng UAG-01.

- Cùng executor/tool contract cho các actor và các bề mặt Chat/Sổ tay/Học tập;
  mỗi actor vẫn có ID, session/history, config revision, model/grants riêng.
  Chat thường có executor chung nhưng không buộc actor JSON action loop; chuyển từng contract
  với parity/recovery test, không xóa workflow đang phục vụ trước khi thay được.
- Persona là phong cách; skill là hướng dẫn versioned; tool là executor có quyền;
  capability là hành vi theo ngữ cảnh. Chọn skill không tự cấp shell/web/MCP.
- Memory có provenance: cá nhân, quan hệ Agent–user, shared group, summary run
  và learner observation là các scope khác nhau. Không dùng summary/ghi nhớ làm
  citation hoặc bằng chứng đã học. Không tự chia sẻ private memory của thành viên.
- Group coordinator giao việc thực; không bắt chạy đủ bốn vai trò. Các cách
  thảo luận song song/tuần tự/phản biện là tùy chọn có budget chung, không phải
  ba mode nguồn cũ. Chỉ công khai work product, không công khai private reasoning.
- Approval/resume phải có record revision/expiry/actor/server acknowledgement.
  LLM có thể đề xuất hành động, không quyết định quyền. Đổi scope/revoke/Stop
  chặn tool/publication; mất mạng không tự retry thao tác có tác dụng phụ.

### Tiếp Nối Product 15/11: Chat Và Agent Cùng Nền Năng Lực

Yêu cầu mới: Agent phải dùng được các năng lực/context thông minh của Chat,
không chỉ chung provider wrapper. Nhóm làm việc có trưởng nhóm, giao việc thật,
thành viên đọc được ngữ cảnh công khai liên quan và nối tiếp kết quả đồng đội;
UI đếm người thực sự đang xử lý, không giả lập typing hoặc lộ private reasoning.
Tham khảo DeepTutor local `60fb3bd`: Partner gọi cùng TurnEngine/chat loop,
tool composition theo context; split memory và shared whiteboard giữ scope riêng.
Không sao chép default forced tools, global admin scope hoặc fail-open permissions.

Thứ tự triển khai và gate (chưa tích trước khi có source/test/receipt):

- [x] **PARITY-01 — Context và nhóm:** context builder dùng lại history/summary
  đã kiểm nguồn/ranh giới Edit; public work ledger có author/recipient/reply-to,
  trưởng nhóm và phân công. Không replay private tool results hoặc lấy tóm tắt
  chứa phần sau Edit làm context. Phong cách trao đổi ngắn, nối việc, không chào
  lại/giả lời đồng đội; không ép gọi đủ thành viên để tạo hoạt động.
- [x] **PARITY-02 — Activity thật:** actor activity có run/session/identity và
  trạng thái thinking/tool/waiting-peer/completed/failed; root event sequence
  persisted/replay được. FE tính số Agent distinct đang xử lý, không tính người
  đang chờ peer; kết thúc/Stop/lỗi/scope change xóa activity. Browser kiểm duplicate,
  out-of-order/reconnect, tên dài và mobile320; không hứa chạy song song khi chưa có.
- [ ] **PARITY-03 — Dịch vụ năng lực:** chuyển RAG/source/citation, ảnh, bounded
  Research, Study và artifact sang adapter dùng chung theo từng contract. Agent
  không tự hạ năng lực chỉ vì preset/role; quyền hiện có vẫn được giữ và không
  tự bật tool mới trên cấu hình đã lưu. Kiểm cùng input/model/nguồn/quyền, các
  lỗi thiếu nguồn/unsupported model/budget/cancel và kết quả lưu thật, không
  thay Quiz/media bằng Markdown hoặc đổi author thành trợ lý mặc định.
- [ ] **PARITY-04 — Memory theo scope:** dùng chung recall/ranking/graph services
  cho các kho có scope, summary có source lineage và invalidation, review/expiry/
  delete/undo. Cá nhân/Agent/nhóm không đọc lẫn tự động. Bỏ hook tự quyết định
  trích Memori cá nhân từ lượt independent Agent/nhóm; proposal phải xác định
  scope và được duyệt. Kiểm grant/revoke/Edit/PII và không dùng memory làm evidence.
- [ ] **PARITY-05 — Nhóm và artifacts:** cây ngữ cảnh là read model có ACL,
  nguồn/file đầu ra/version/ghi nhớ/pin/task/assignee/handoff; chia sẻ là binding,
  không raw filesystem. Mỗi file có tác giả và phạm vi; không tự index bản nháp.
- [ ] **PARITY-06 — Lifecycle và nghiệm thu:** durable ask/approval/reply/resume,
  root/child Stop, idempotency/restart và publication cùng source/model/budget
  gates. Chạy API/DB/FE/browser và live model riêng; không coi provider doubles
  là bằng chứng chất lượng hội thoại hoặc hoàn tất toàn UAG.

Các mục này làm rõ UAG-01..04/06, không thay các BUILD ID hoặc tạo plan song song.
Giữ Chat đang phục vụ cho đến khi adapter thay thế có regression tương đương;
không gom mọi nhánh vào một hàm lớn và không phục hồi ba mode nguồn cũ.

**Lát cắt15/11 đã có source:** PARITY-01 có public history/work ledger, vai
trưởng nhóm và verified summary; PARITY-02 có persisted activity, counter và
replay; PARITY-04 đã tách hook personal extraction. Response/action/inline-code
đã đồng bộ. PARITY-01/02 đã kiểm source/DB/API/browser; PARITY-03..06 và các ô
UAG tổng giữ mở, đặc biệt tool parity và live-model quality. Chi tiết
source/test/deploy tại [báo cáo15/11](agent-build-2026-11-13/TEAM_CONTEXT_2026_11_15.md).

### Các Gói Nghiệm Thu

Mỗi gói chỉ được chốt khi có FE + API/executor + fault/ACL tests + receipt.
Các số kiểm của lát cắt cũ không thay thế kiểm của gói mới.

| Gói | Kết quả cần có | Source chính / BUILD tương ứng | Trạng thái khi cập nhật |
|---|---|---|---|
| UAG-00 Nền và nguồn gốc | Manifest repo/commit/license/file mapping; không phụ thuộc runtime vào repo tham khảo; lưu thay đổi local trước retirement | Cả ba repo; BUILD-00..03/81/84 | Đã lưu manifest/license và archive hai repo, giải nén kiểm byte + Git; retirement/acceptance tổng còn mở |
| UAG-01 Runtime và vòng đời | Executor context dùng chung từng phần, submission idempotency, Stop ack, durable waiting/reply, reconnect cursor và supersede; không replay dynamic actor thành fixed DAG | DeepTutor app/service + TurnLifecycle; OpenAgents completion/message delivery/outbox; BUILD-14/21/23/24/30..34 | Actor riêng, Stop ack/fence, reconnect cursor và shared-turn core Chat/research/actor/Notebook đã nối source; durable wait/reply/continuation/supersede và mọi tool parity còn mở |
| UAG-02 Nhóm có ngữ cảnh | Hướng dẫn theo thành viên trong nhóm, whiteboard ghim public answer có tác giả/source hash, task/assignee/deadline/need-input, tổng quan và cây ngữ cảnh có ACL | DeepTutor group modes/memory; OpenAgents thread_collaboration/tasks; BUILD-20/25/40/41/45 | Instructions + whiteboard đã nối FE/API/actor và kiểm; task/explorer/modes còn mở |
| UAG-03 Memory và context | Agent đọc/ghi/tìm memory, duyệt provenance, dedup không ghi đè mù, retention/delete; trace→summary→profile có audit/undo; nén history giữ exact recall và source boundaries | DeepTutor partner_memory/memory/context_builder; xiajiao memory tools; BUILD-40/41/81 | Đã kiểm memory_read/search/propose, review/expiry/delete/audit FE/API/tool; consolidation/summary/profile/undo còn mở |
| UAG-04 Dito và artifacts | note_read/note_suggest, proposal block có CAS/accept/reject; thread neo selection; dùng Study executor và artifact refs/version; TXT/JSON/CSV rồi export Office/PDF thật | DeepTutor notes/proposals/file_tools; OpenAgents artifacts; NOTE-01..07/BUILD-42..45 | UI + Study cards, shared executor, page history/CAS/idempotency và explicit insertion đã nối source14/11; block-anchor replacement/multiple threads/Office export còn mở |
| UAG-05 Học cá nhân | Objective/session, giải thích→hint→luyện assisted→independent assessment→observation→ôn tập; profile phân biệt tự khai/engagement/bằng chứng; không dựng lại page Books/Reading đã bỏ | DeepTutor mastery/policy/assessment/scheduler; BUILD-60..65/LEARN-BE | UI planner/practice có; hành trình backend còn mở |
| UAG-06 Research | Clarification→outline approval→bounded subtopics→internal/external evidence→report; thiếu tài liệu không tự mở web; domain/egress consent/source snapshot/cancel | DeepTutor research pipeline/primitives; BUILD-50..56/70..74 | Internal bounded search có; full/web Research còn mở |
| UAG-07 Mở rộng có quyền | Persona Markdown; deferred schema loading; ZIP skill resources được kiểm bytes/path/symlink/bomb/hash/license; HTTP/MCP có secret/SSRF/approval; lịch chạy owner/timezone/idempotency/cancel | DeepTutor persona/deferred_tools/cron; OpenAgents skill installer; xiajiao HTTP/MCP/scheduler | Chưa hoàn tất; không bật exec/script từ skill |
| UAG-08 Channels và chốt | Channels phù hợp, Sync browsers opt-in theo account; E2E thật của các gói trên, restart/two-worker/cost/rollback và retirement reference | DeepTutor partner channels/web_continuity; OpenAgents connector; VERIFY-90..92 | Chưa hoàn tất |

### Điều Kiện Xóa Hai Repo Tham Khảo

Yêu cầu chủ repo được ghi trên máy THINKPAD ngày 12/11 (lịch sử): sau khi hoàn tất kế thừa, xóa đúng
`C:/Users/THINKPAD/Documents/GitHub/xiajiao` và
`C:/Users/THINKPAD/Documents/GitHub/openagents`; giữ nguyên DeepTutor.
Đây là bước cuối UAG-08, không phải xóa trước để coi là xong.

Máy `thuyv` hiện dùng các repo dưới
`C:/Users/thuyv/OneDrive/Tài liệu/GitHub/`. Đường dẫn và archive THINKPAD bên
dưới không phải đường dẫn thao tác hoặc chứng nhận backup local trên máy này.
Chưa có repo nào được xóa; trước retirement phải kiểm lại đúng absolute paths,
working tree và backup của máy thực hiện theo các gate sau.

1. Lưu manifest SHA/remote/license và mapping source→module TheDocAI; giữ notice
   MIT/Apache-2.0 khi sao chép đoạn đáng kể, lưu receipt và giấy phép ngoại lệ.
2. Bảo toàn commit và thay đổi chưa commit bằng archive ngoài hai thư mục, có
   hash/kiểm đọc lại. Tại lúc archive ngày 12/11 trên THINKPAD, xiajiao có
   `community-topics.json` sửa local và openagents có
   `workspace/frontend/next.config.mjs` sửa local. Không bỏ các bản đó; kiểm lại
   dirty state hiện hành trên máy thực hiện, không suy ra từ snapshot lịch sử.
3. Chốt các gói đã thống nhất, ghi rõ capability cố ý loại bỏ; kiểm không còn
   import/mount/process/runtime đọc source từ hai repo. Không đổi link lịch sử
   thành bằng chứng mới hoặc xóa các container/volume/dữ liệu ngoài yêu cầu.
4. Xác minh absolute paths không là symlink/junction hoặc trỏ ra ngoài đúng
   hai thư mục. Xóa bằng PowerShell `Remove-Item -LiteralPath` sau kiểm tra,
   không dùng glob/computed parent hoặc tác động `DeepTutor`/`doc-chat-ai`.

Gate bảo toàn đã thực hiện trên THINKPAD ngày 12/11: `scripts/archive_agent_reference_repos.mjs`
tạo archive ngoài GitHub, giải nén giữ lại và so SHA256 mọi file không thuộc
dependency/cache có thể cài lại, so HEAD + dirty Git state. Xiajiao271 file,
OpenAgents4819 file; giữ cả `.git`, local changes và ignored data/config. Manifest
chi tiết có thể chứa đường dẫn riêng tư nên chỉ nằm cùng backup; receipt công
khai chỉ hash/count/trạng thái tại
[archive receipt](research/reference-repo-reviews/evidence/2026-11-12/agent-reference-archives-20261112-v1.json).
Đây không phải xác nhận các gói UAG khác đã xong. Hai repo chưa xóa; DeepTutor
không được ghi/chuyển/xóa bởi script này.

Chưa đạt các gate này thì giữ repo và báo trạng thái thật. Không hứa đã hoàn
thành toàn hệ hoặc xóa dữ liệu chưa bảo toàn chỉ vì một lát cắt đã PASS.

**Tiếp nối 12/11 — reviewed memory:** `agent_memory_entries` tách riêng memory
runtime đã duyệt khỏi memory cấu hình revision Agent và whiteboard. Mỗi record
thuộc một Agent riêng hoặc một conversation nhóm, theo owner/workspace. Tool
`memory_read:v1`/`memory_search:v1` chỉ đọc approved chưa hết hạn; `memory_propose:v1`
chỉ đề xuất nguyên văn user request, không nâng private peer data thành group
memory. Không tự cấp ba tool mới cho Agent/template cũ; phải chọn grant rõ ràng.
Proposal có nguồn, chờ chủ sở hữu duyệt và thông báo cần duyệt không chứa quote.
Ghim whiteboard chưa kiểm chứng không tự thành reviewed memory hoặc mastery.

FE có icon Bộ nhớ Agent và Bộ nhớ đã duyệt của nhóm, tìm/lọc, tạo thủ công,
expiry, approve/reject/delete/CAS và metadata audit. Content/quote bị xóa khỏi
record khi delete; audit chỉ giữ hash/action/time. Không hứa xóa nội dung đã
xuất hiện trong tin nhắn hoặc private run trace cũ. Recall result không replay
nguyên văn trong history lượt sau; revision/expiry/revoke recheck trước calls/
publication. Migration thêm hai bảng; rollback chỉ diễn tập trên DB test.
Đây không phải tự consolidation L1→L3, semantic/vector recall, undo hoặc hoàn
thành toàn UAG-03. Receipt cuối được ghi tại review tích hợp mục13.

**Lát cắt hợp nhất 11/11 đã làm:** `member_instructions` theo UUID thành viên,
chỉ tới đúng actor trong room, không sửa private config/model/grants. Hồ sơ nhóm
có phân công; dưới public assistant answer có ghim vào bộ nhớ nhóm. Server đọc
Message thật trong cùng room, ghi tác giả/source hash/thời điểm/đoạn nguyên văn;
CAS cho ghim/bỏ ghim, không cho PUT config tự sửa provenance. Giới hạn 16 mục,
4.000 ký tự/mục, tổng 16.000; nguồn đổi/xóa chặn lượt mới và publication cho tới
khi bỏ ghim lỗi. Context ghim chưa phải evidence/citation hoặc memory tự trích.
Không ghim private actor history/reasoning và chưa ghim từng peer event riêng.

Backend regression **527/527**, HTTP thật **43/43**; browser/API thật v19
**25/25** kiểm ghim/F5/mobile/bỏ ghim trên câu trả lời model cũ, không gọi AI mới.
Chi tiết/source/receipt tại [review mục 12](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#12-hợp-nhất-ngữ-cảnh-nhóm-và-provenance-1111).
Đây là hoàn thành phần instructions + curated whiteboard, không đóng toàn bộ
UAG-02 hay UAG-00..08. Hai repo xiajiao/openagents vẫn giữ vì còn backlog và
thay đổi local chưa được archive có thể phục hồi. Manifest hash không phải backup.

**Tiếp nối 11/11 — tạo và sử dụng Agent theo Partners:** đối chiếu wizard
Identity/Soul/Mind/Library/Review, tạo nhóm, header Partner và ComposerTray
của DeepTutor v1.7.2. Tạo Agent có năm bước, ảnh/màu, hướng dẫn, model/tool,
ngôn ngữ/phong cách, tài nguyên riêng và xác nhận; chuyển bước không lưu sớm
hoặc mất bản nháp. Ngôn ngữ/phong cách là enum được kiểm schema, snapshot theo
revision và đưa vào system context của đúng actor, không sửa JSON tool contract.
Nhóm có ảnh/màu và preview thành viên thật; không dựng chế độ thảo luận giả.

Header Agent có tạo hội thoại, Chat/Cấu hình/Lịch sử và menu liên kết riêng,
xuất cấu hình có cảnh báo dữ liệu riêng, tải hội thoại, nhân bản, bật/tạm dừng,
xóa có xác nhận. Lịch sử có lưu trữ/khôi phục. Cấu hình giữ bản nháp khi đổi
tab nội bộ và đồng bộ revision cho header sau lưu. Thanh dưới ô Chat có nguồn,
kỹ năng/công cụ đã cấp, chọn Agent/nhóm và model; không phục hồi ba mode cũ.
Kỹ năng/công cụ tại đây là kiểm tra binding hiện tại, không phải UI cấp quyền
hoặc MCP connector chưa có backend. Nhóm trong picker mở đúng hội thoại nhóm,
không mặc nhiên mời toàn bộ nhóm vào một room khác.

Backend regression phạm vi này **502/502**; HTTP thật **65/65**, dùng dữ liệu
synthetic và kiểm cleanup. Receipt, browser cuối và các giới hạn tại
[review tích hợp mục 11](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#11-wizard-nhóm-và-thanh-công-cụ-chat-1111).
Channels/MCP, Sync browsers, persona tùy chỉnh của Chat mặc định, narrow tool
grant theo từng lượt, memory extraction, background mailbox/resume và toàn bộ
group Tasks/Data/Context vẫn mở. Không tích các BUILD tổng hoặc tuyên bố
100% DeepTutor parity chỉ từ lát cắt UI/runtime preferences này.

**Tiếp nối 11/11 — giao diện Partners và skills:** đã thêm ảnh/màu riêng theo
revision Agent; fallback chữ viết tắt ổn định. Sidebar có Agent, Nhóm và Hội thoại;
trang `/agents/:id` có Chat/Cấu hình/Lịch sử, Chat đang mở có lối vào cấu hình và
lịch sử Agent. Mỗi delivery thật hiển thị trả lời/tệp riêng có tác giả, không
gập vào khối bước đa tác tử cũ; dữ liệu trace vẫn giữ ở backend. API lịch sử chỉ
trả conversation do chính người gọi tạo, không suy quyền từ một UUID Agent.
`max_rounds` hiện là **tổng số lần gọi peer tối đa trong mỗi yêu cầu** (1–4),
không phải số Agent bắt buộc trả lời; điều khiển nằm trong Nâng cao.

Skill mới dùng YAML `name` dạng slug, `description`, các trường tùy chọn của
Agent Skills và Markdown body; built-in khớp tên thư mục. Skill cũ vẫn đọc được,
không sửa âm thầm dữ liệu DB; lần lưu mới phải dùng định dạng chuẩn. Actor chỉ
nhận manifest mô tả ban đầu và gọi `read_skill` đúng ID đã gắn khi cần. Không cấp
shell/tool/credential từ `allowed-tools` hoặc nội dung skill. Đây là hỗ trợ
**Markdown-only**, chưa có runtime thực thi `scripts/` hay nhập ZIP tài nguyên.

Nguồn đối chiếu: DeepTutor `PartnerSeat`, `PartnerAvatar`, trang Partners và
`services/skill/runtime.py`; xiajiao `llm.js`/`call-agent.js`; OpenAgents
`skill_catalog.py`, `skill_registry.py`, `custom_skills.py`. Đây là tích hợp vào
PostgreSQL/ACL/provider TheDocAI, không nhập nguyên ba backend. Channels bên
ngoài, Sync browsers, tự trích memory, mailbox/resume, group Tasks/Data/Context
và mọi công cụ Chat/Study chưa được chuyển hết. Các mục này vẫn mở, không
tuyên bố 100% tương đương DeepTutor hoặc đóng checklist 644. Xem review tích hợp
mục 10 cho source mapping, kết quả thật và lỗi đã phát hiện trong lượt này.
Đã sửa guardrails khớp chuỗi con `kill` trong `skill` (và output `die` trong
`gradient`): giữ rail, đổi sang Unicode word boundaries và thêm regression.
Kết quả chốt phạm vi này: backend 489/489, FE 143 unit, live v8 23/23 và v13
22/22 có kiểm `read_skill`/file/run thật; v9 19/19 read-only xác nhận cache/F5
và UI mobile. Đây không phải tick đủ các BUILD tổng hoặc 644 tiêu chí cũ.

**Chốt lại kiến trúc 10/11 theo yêu cầu chủ repo:** không coi một model điều
phối sinh các bước Reader/Planner/Critic là hệ nhiều Agent độc lập. Đường Chat
có Agent/nhóm nay dùng `IndependentAgentExecution` và `AgentActor`, không gọi
`GroupExecution`. Mỗi lần nhận việc có child run/inbox/model/tool loop riêng;
lịch sử phiên bền theo user + workspace + conversation + Agent. `call_agent`
gọi runtime thực của người nhận rồi trả work product có correlation/run ID.
Điều phối là một Agent được chọn, không phải chuỗi vai trò bắt buộc. Chọn trực
tiếp một thành viên thì thành viên đó nhận lượt đầu, không ép đi qua trưởng nhóm.
`AssistantAgent` là preset quyền tổng quát; các preset vai trò cũ vẫn tương thích.

Căn cứ: DeepTutor `services/partners/runtime.py` dùng cùng Chat engine cho
Partner; xiajiao `services/llm.js` + `services/tools/call-agent.js` chạy model,
tools và history của Agent đích; OpenAgents `completion_routing.py` đối chiếu
request/result và quyền. Không sao chép cơ chế file/RAM thiếu ACL của upstream.
Tool `create_text_file:v1` chỉ tạo bản nháp Markdown được lưu thật, có creator,
actor run, parent run, tải xuống và danh sách trong hồ sơ nhóm. Skill Markdown
không tự cấp quyền này. Bộ nhớ riêng chỉ đưa cho đúng Agent; tài liệu nhóm phải
chia sẻ/chọn rõ, không tự thừa hưởng toàn bộ kho riêng của thành viên.

Đây là **phiên Agent độc lập được gọi theo địa chỉ trong một request có giới
hạn**, chưa phải worker tự chạy nền vô hạn hoặc thực thi song song/phân tán.
Shared budget, kiểm chứng citation và một atomic finalizer vẫn bắt buộc.
Tự trích xuất memory, durable background inbox/resume, Tasks/Data/Context đầy đủ,
file tổng quát ngoài Markdown và benchmark nghiên cứu vẫn còn trong backlog;
không đóng toàn bộ BUILD hoặc checklist 644 từ lát cắt này. Receipt và giới hạn
mới nhất nằm ở [review tích hợp mục 9](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#9-sửa-kiến-trúc-agent-độc-lập).

**Triển khai tiếp 09/11/2026:** [bàn giao lát cắt Agent](agent-build-2026-11-09/README.md)
ghi phần đầu BUILD-00/01/10–13: cấu hình Agent/revision/membership và Agent Manager
ở Settings của `fe/`, cùng typed source constraint đã quy định ở mục 3.
Đây chưa phải toàn bộ M1: custom Agent direct/auto dispatch, Chat picker/@mention
và skill runtime vẫn còn việc. Các ô tổng chưa được tích chỉ vì có phần quản lý.
Kết quả thực chạy và giới hạn nằm trong [receipt](agent-build-2026-11-09/VERIFICATION.md).

**Đối chiếu sau pull 10/11/2026:** [source refresh và ảnh hưởng](research/reference-repo-reviews/REFERENCE_REFRESH_2026_11_10.md)
chốt DeepTutor `60fb3bdfd` (v1.7.2), OpenAgents `e1b90295a`; ba repo khác không
đổi HEAD so với baseline. Đây là cập nhật căn cứ/điều kiện triển khai, không
đánh dấu BUILD-14/15 hoặc cộng tác đã xong. Agent Manager đã ghép vào Settings
rail mới của `fe/`; thêm merge migration Agent/preferences, không khôi phục frontend/.
[Review tích hợp 10/11](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md)
ghi phần tích hợp và bản sửa đúng hướng nhóm sau phản hồi người dùng.
**Bản sửa 10/11:** đã nối cấu hình nhóm có điều phối, giao việc/hỏi/phản biện
theo Agent ID, thread công việc thật, tài nguyên/bộ nhớ nhóm tách Agent riêng,
ngân sách chung và atomic finalizer. Không ép Agent sang source-only hoặc trả
lại ba mode Chat. Các kết quả kiểm tra có scope được ghi trong review trên;
không đóng các ô BUILD tổng còn thiếu continuation, memory extraction,
artifact workflows, Stop acknowledgement và kiểm ngữ nghĩa model thật.

## 1. Quyết định và thứ tự ưu tiên

**Lịch sử 10/11 — danh bạ và Markdown skills (cơ chế nạp đã thay ở 11/11):** `fe/agents` nay là route
`/agents` với Cá nhân/Nhóm/Skills, lối vào Bot ở vị trí Settings ngoài sidebar
cũ; Settings vẫn trong workspace picker. Tạo nhóm có tên/thành viên/điều phối
và tài nguyên chung được lưu nguyên tử. Built-in là file `SKILL.md`, custom
Markdown nhập/sửa/xuất từ API riêng với revision/hash snapshot. Binding hiện
kích hoạt instruction trực tiếp trong ngân sách run, chưa phải tải skill theo
tool `read_skill`, plugin thực thi hoặc đầy đủ group Tasks/Data/Context như ảnh.
Không đóng các ô BUILD tổng từ số test. Review tích hợp mục 6–7 ghi cả sửa
lỗi F5/refresh được người dùng báo trong lượt này và giới hạn kiểm Google.

**Lịch sử trước sửa Agent độc lập 10/11 — hồ sơ nhóm và thiếu bằng chứng:** header chỉ có Hồ sơ nhóm
khi conversation có cấu hình nhóm đã lưu (revision > 0), không đặt trên Chat
thường. Hồ sơ mở tổng quan, cấu hình nằm sau icon riêng. Runtime nhóm tìm nguồn
được cấp quyền dù điều phối dừng giao việc sớm; tối đa ba query, không tự cấp
quyền Internet. Kiến thức nền không thay thế dữ kiện còn thiếu của tài liệu.
Chat riêng theo Agent đã nối, nhưng chưa phải nhiều phiên tự chủ nền đầy đủ.
Tạo/lưu file tổng quát bởi Agent vẫn thuộc BUILD-42..45, chưa được đóng nhờ
Study hoặc nội dung Markdown trong tin nhắn. Bốn SKILL.md mặc định là hướng
dẫn, không phải bốn Agent hay giới hạn số skill; có thể nhập skill Markdown
riêng nhưng không tự thêm quyền tool. Receipt mới tại review tích hợp mục 8.

Xây trên backend TheDocAI và **UI mới `fe/`**, không tạo ứng dụng thứ ba hoặc ghép
năm backend tham khảo. Mục tiêu đầu tiên là người dùng tạo Agent, thêm vào hội
thoại, giao việc và nhận kết quả thật được lưu; tiếp theo mới mở rộng cộng tác,
bộ nhớ, tri thức, đa phương thức và nghiên cứu sâu.

- Giữ auth/workspace/provider, PostgreSQL, Redis/Celery, MinIO, Neo4j và Study.
- `fe/` là UI hiện hành và deployment Compose mặc định tại 5173 từ 09/11;
  thư mục `frontend/` đã xóa ngày 09/11; cấu hình còn lại chuyển sang fe/
  theo yêu cầu chủ repo, không phục vụ hoặc phát triển app thứ hai.
- Giữ Chat thống nhất Học liệu + AI. Không khôi phục `rag_only`, `llm_only` hoặc
  combobox Strict/Hybrid/Open trong master prompt. Yêu cầu chỉ dùng nguồn đã chọn
  phải thành ràng buộc typed được server thực thi, không chỉ nhắc trong prompt.
- Chưa có quyền nguồn ngoài thì chỉ tìm sâu trong scope nội bộ. Thiếu nguồn
  không tự cho phép web, đổi model, bịa citation hoặc bịa năng lực người học.
- Ưu tiên xây các lát cắt sử dụng được. Mỗi lát cắt có smoke/regression hẹp để
  bảo vệ dữ liệu; không đợi chạy lại 644 mục mới được code. E2E tổng, load,
  đánh giá ngữ nghĩa và đối sánh nghiên cứu chuyển xuống cuối lộ trình.
- Không dỡ ACL, migration validation, rollback hoặc quality gate để đi nhanh.
  Không đánh dấu triển khai xong chỉ vì tạo file, mock UI hoặc có HTTP 200.

**Luồng đích:**

```text
fe/ Chat + Agent picker + @mention + Studio + Reader
  -> admission: user/workspace/conversation/source/model/permissions
  -> goal + requirements + budget + Agent config snapshots
  -> addressed delivery broker + shared bounded request budget
       -> Agent A: own inbox/session/history/model -> action/tool loop
       -> Agent B: own inbox/session/history/model -> action/tool loop
       -> call_agent(request ID) -> actual recipient -> correlated work product
       -> own grants + explicit shared sources, not fixed role stages
  -> publication gate: cited claims + evidence + action/source policy
  -> atomic finalizer: một final answer + citations + run + outbox
  -> FE: kết quả chính, thẻ Agent có định danh, nguồn, artifact thật
```

## 2. Căn cứ và hiện trạng đã đọc

Ưu tiên khi tài liệu xung đột: source hiện tại → contract đã triển khai → plan
này về **thứ tự xây mới** → thiết kế tích hợp về chi tiết → master prompt tổng quát.

| Căn cứ | Kết luận dùng trong plan |
|---|---|
| [Gỡ hai mode Chat](reports/acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md) | Một serving flow, cache/router mới; không sửa lịch sử message, receipt hoặc baseline nghiên cứu. |
| [Kiến trúc tích hợp](research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md) | Có thiết kế task/message/continuation/knowledge/learning; chưa phải runtime đã tích hợp. |
| [FE changelog](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md) và [App](../fe/src/App.tsx) | `fe/` có Chat bền qua route, Notebook BlockNote, Studio và tab kết quả; chưa có Agent Manager hoặc cộng tác động. |
| [Registry](../server/app/services/agentic/agent_registry.py), [contracts](../server/app/services/agentic/contracts.py), [engine](../server/app/services/agentic/workflow_engine.py) | Có bốn role/capability, typed plan, scheduler và Critic; không tương đương Agent tùy chỉnh từ DB hay hội thoại Agent-to-Agent. |
| [ORM](../server/app/db/models.py) | Có Conversation/Message, AgentRun/Step/Evidence/Decision/Outbox và learner/Study; cần mở rộng có migration, không tạo lại toàn bộ bảng. |
| [Tổng hợp giữa kỳ](reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md) | Telemetry E01–E09, evidence/learner/recovery và source lifecycle vẫn phải xử lý, không bị bỏ vì đổi UI. |
| Master prompt người dùng đính kèm 02/11 | Bổ sung Agent CRUD/clone, skills, group chat, memory và KB scope, artifacts, Deep Research. Không nhập nguyên quy tắc ba mode hoặc bật video trước admission. |

Đã xác nhận năm repo có trong `C:/Users/THINKPAD/Documents/GitHub/`: DeepTutor,
OpenKB, xiajiao, openagents, Multimodal-Video-RAG. Đối chiếu lại các entrypoint
liên quan, không tuyên bố đã audit lại toàn bộ từng repo trong lượt lập plan.
Trước port source phải lưu commit/hash và kiểm license tại file/package.

Đối chiếu lại **09/11/2026** tại `C:/Users/thuyv/OneDrive/Tài liệu/GitHub/`:
có DeepTutor, openagents và xiajiao. Lượt xây hiện tại đã đọc các đường Agent/
Partner/configuration/routing liên quan của ba repo này và ghi commit/license
trong [hồ sơ bàn giao](agent-build-2026-11-09/README.md). Không suy rằng hai repo
còn lại có source cục bộ ở đường dẫn mới hoặc đã được audit lại trong lượt này.

| Repo | Dùng để xây | Cách dùng / không nhập |
|---|---|---|
| DeepTutor | Shell/controller bền qua route, guided reading, learning session; Partners/config và group handoff | Đã đọc thêm Partners CRUD/tool allowlist và Partner Groups ngày 09/11; giữ React/Vite, PostgreSQL/revisions/ACL của TheDocAI, không copy file store/CLI quyền host hoặc Next.js transport/auth. [Chi tiết source](agent-build-2026-11-09/DEEPTUTOR_REVIEW.md). |
| xiajiao | Agent manager, group chat, addressed delegation | Port ý tưởng `server/services/tools/call-agent.js` sang scheduler có persistence; không gọi LLM đệ quy hoặc dùng RAM store làm chuẩn. |
| openagents | next/ask/wait/stop, request ownership, handoff và revoke | Tham khảo `workspace/backend/app/services/completion_routing.py`; không mở public network/CLI connector mặc định. |
| OpenKB | Catalog/tree/concept → đọc trang/ảnh gốc | Tham khảo `openkb/agent/query.py`, indexer/compiler; giữ ACL, dependency invalidation và canonical Evidence của TheDocAI. |
| Multimodal-Video-RAG | Frame/ASR/OCR/interval/cross-modal design | Chưa copy source khi chưa xác minh LICENSE; triển khai độc lập phần cần thiết, không nhập Qdrant/Milvus hoặc timestamp suy đoán. |

### 2.1. Điều kiện bổ sung từ source mới ngày 10/11

Giữ ID/backlog hiện có; các dòng dưới đây bổ sung điều kiện cho đúng công việc,
không tạo bản checklist song song. Chi tiết diff và baseline trong source refresh.

| Công việc hiện có | Điều kiện bổ sung phải thực hiện và kiểm |
|---|---|
| BUILD-13/14 | Agent ID độc lập tên Unicode/đụng tên; caller + membership + revision được kiểm trước model/tool và publication. Chỉ bật picker/mention khi direct dispatch đã chạy thật, không nhận field rồi bỏ qua. |
| BUILD-20/23/24/25 | Chống replay message/handoff cũ khi reconnect; đối chiếu correlation/request revision; một final owner. Không công khai private reasoning từ upstream transcript UI. |
| BUILD-31/33 | Stop cần server acknowledgement và giải phóng ownership trước khi cho lượt mới chạy; xử lý Stop khi lượt chưa nhận ID, reconnect lỗi và terminal đến muộn. Đóng pane không phải Stop. |
| BUILD-40/41 và NOTE-03/04/07 | Đọc Sổ tay không sửa ngầm; summary stream lỗi không cập nhật thành công. Kết quả trích xuất memory giữ provenance và scope riêng. |
| BUILD-50/53 | Regression lexical với dotted identifiers; thay embedding phải kiểm query/passage roles, dimensions và version/reindex. Không coi retrieval khác model trên index cũ là đối sánh công bằng. |
| BUILD-61/63/64 và LEARN-BE | Bài/card cũ, retry trùng và câu trả lời bổ sung cần revision/idempotency; chấm với ngữ cảnh đúng nhưng phân biệt assisted với independent. Citation/rubric mismatch chỉ sửa hữu hạn; thất bại giữ ungraded. |
| BUILD-11/14/23 | Router đọc đúng text block của provider; verdict rỗng/parse lỗi không coi là quyết định hợp lệ. Recovery token phải nằm trong cùng ngân sách, không tự tăng vì upstream có tùy chọn mới. |
| BUILD-12/14/40 | Nếu cache quyền: key gồm principal/scope/generation, invalidation sau commit và bypass khi có pending writes; vẫn recheck khi revoke giữa lượt. Không port nguyên ORM hooks của OpenAgents sang async ORM. |

Connector CLI/host shell, marketplace và Next.js shell không thành dependency
bắt buộc. Git source mới khác container tham khảo: DeepTutor đang chạy image
1.7.1; việc cập nhật runtime cần lượt vận hành riêng có bảo toàn data volume.

## 3. Hợp đồng cần chốt trước implementation

Đây là **thiết kế mục tiêu**, không phải bảng/field/endpoint hiện hành.

| Miền | Quyết định |
|---|---|
| AgentDefinition / AgentConfigRevision | ID, owner/workspace, tên/avatar, mô tả, role, prompt, model policy, generation settings, status, skills/tools, memory/knowledge grants. Sửa tạo revision; run chụp revision bất biến. |
| Built-in và user Agent | Bốn role nền vẫn có handler server-owned. Người dùng tạo persona/Agent động từ capability được cấp; không thay code handler bằng prompt, không tắt safety Critic/finalizer. |
| Skill / Tool / Workflow | Skill là gói hướng dẫn `SKILL.md` có metadata/version/hash; Tool là thao tác executor có schema và quyền riêng; Workflow là task/dependency/budget. Gắn skill không cấp tool hay quyền tạo file. DB chỉ tham chiếu registry server-owned, không nhận executable code/tool URL tùy ý. |
| ConversationAgentMembership | Invite/remove, quyền đọc/write/share, revision và trạng thái; khác thành viên người dùng của workspace. Không thay contract shared Chat hiện hành thành private mà thiếu migration/policy. |
| AgentMessage / Task | Sender/recipient ID, kind, run/task/request revision, correlation, artifact refs, audience, public summary, schema version, sequence, idempotency và deadline/hop count. Model không tự cấp sender/quyền. |
| Request execution | `auto`, `direct` và `collaborative` là giá trị đề xuất của trường mới `collaboration_strategy`, không dùng lại `execution_mode`/`chat_mode`. `auto` mặc định; @mention chọn Agent ID qua UI, server kiểm membership. |
| Nhiều Agent trong UI | Hiển thị tác giả và kết quả đóng góp có thật; peer work là record riêng, không nhân bản assistant chính. Mỗi user turn có tối đa một final answer đã chốt; direct reply ghi responding_agent_id. |
| Permission envelope | Quyền hiệu lực là giao của user hiện tại, workspace/conversation, selected sources, Agent grants, tool/policy và budget. Peer không hợp nhất quyền; kết quả private không được đưa vào final shared reply chỉ vì Supervisor đọc được. |
| Provider/model | Credential của authenticated execution user, không mượn key chủ Agent. Agent chọn manual phải giữ đúng model; Auto dùng router hiện có. Snapshot actual model/version theo từng call, không reset budget khi handoff. |
| Scope tài liệu | Conversation/Agent/User KB là binding tới nguồn đã có, không nhân bản object/index để biểu diễn thư mục. `[]` hiện vẫn normalize như Hybrid; nếu thêm scope none/selection mới phải version schema/adapter, không đổi âm thầm. |
| Memory | Run working memory, Agent memory, conversation shared memory, personal Memori và learner state tách scope. Chỉ dữ kiện đủ provenance/approval được nâng thành memory dài hạn; summary không phải nguồn độc lập. |
| Source policy | Goal có source constraints và provenance types internal/external/model-background. Explicit source-only cấm factual fallback ngoài kho; general explanation phải phân biệt phần chưa xác minh; web cần grant riêng. |
| State và continuation | Mở rộng lifecycle có waiting/superseded bằng schema/migration tương thích. Task có lease/fence/state_version; interaction có revision/expiry/actor; resume kiểm lại nguồn và quyền. |
| Artifact | Giữ StudyArtifact/Quiz/Deck; thêm generic file asset/binding khi cần. Metadata có creator_agent/run/task/conversation/source/version; object chỉ được công bố sau tồn tại và qua gate. |

Không lưu chain-of-thought, prompt riêng, key hoặc toàn bộ hồ sơ learner vào
thread công khai. Stop, trả lời làm rõ và duyệt side effect là ba thao tác khác
nhau. Không coi provider call là exactly-once nếu upstream không hỗ trợ.

### 3.1. Tham khảo UI nhóm Agent từ ảnh người dùng

Ảnh gửi ngày 02/11 là **tham khảo trải nghiệm**, không phải bằng chứng các
chức năng này đã có trong TheDocAI hoặc yêu cầu sao chép nguyên ứng dụng marketing.
Giữ phong cách DeepTutor và bố cục `fe/`; dùng cấu trúc nhóm để thể hiện công
việc học tập và tài nguyên của conversation, không tạo thêm một shell cạnh tranh.

| Vùng trong ảnh | Áp dụng vào TheDocAI | Việc triển khai liên quan |
|---|---|---|
| Danh sách hội thoại, tên nhóm và thành viên | Hội thoại có các Agent tham gia; header hiện tên và participant picker, composer hỗ trợ @mention | BUILD-12/13/14 |
| Trò chuyện với tác giả Agent rõ ràng | Đóng góp thật có avatar/tên Agent; kết quả chính đã kiểm chứng, work thread mở để xem giao việc/phản biện | BUILD-20/22/25 |
| Tệp → tài liệu nhóm / trợ lý soạn | Tách nguồn đã chia sẻ với output của Agent; tìm kiếm/phân trang, mở Reader/center tab, tải đúng file/version | BUILD-42/43/44/45 |
| Nhiệm vụ có người nhận, hạn và trạng thái | Tab công việc của conversation; lọc theo Agent/trạng thái, mở task để xem handoff/artifact/approval. Đây là công việc người dùng theo dõi, không biến mỗi AgentStep kỹ thuật thành một việc | BUILD-20/25/30/34 |
| Dữ liệu / tổng quan cần xem | Tổng hợp việc chờ người dùng, bị chặn, kết quả và tiến độ từ server; click đi tới record gốc. Không dựng số đẹp từ fixture hoặc tổng một trang | BUILD-25/34/65/80 |
| Thư mục nhóm: memory/docs/kb/files/tasks/handoffs | Cây **Ngữ cảnh nhóm** là read model có ACL của shared memory, nguồn, tri thức dẫn xuất, artifact, task và bàn giao; không mở raw filesystem/MinIO path | BUILD-40/41/42/45/50/51 |
| Lịch chạy | Để sau các mốc Chat/cộng tác; chỉ mở khi có job schedule/timezone/owner/approval/cancel contract và worker bền vững. Không bật tab/nút chưa có backend | Mở gói thiết kế bổ sung sau M2 nếu được ưu tiên |

Trong Chat có thể dùng các tab ngữ cảnh **Trò chuyện / Tệp / Nhiệm vụ / Ngữ cảnh**;
giữ Studio và Reader/center tabs hiện có để xem/làm kết quả. Trên mobile không
ép mọi tab/pane cùng xuất hiện. Chỉ hiện tab hành động khi backend capability
đã nối; không thêm tab rỗng để làm như đã đủ tính năng. Sổ tay cá nhân vẫn ở
Notebook, không bị đổi thành shared memory của nhóm.

Mục “ghi chú riêng của Agent” trong ảnh không có nghĩa mọi thành viên được đọc.
Ngữ cảnh nhóm không trả tên/snippet/count của private resource khi caller không
có quyền; shared summary không được vô tình chứa nội dung private. Handoff và
tri thức dẫn xuất không phải factual source độc lập nếu thiếu nguồn canonical.

## 4. Backlog triển khai theo thứ tự

**Runtime FE cũ đã gỡ (09/11); gate nghiệm thu rộng CHƯA ĐÓNG HẾT.**
[Báo cáo state/cache và dependency](reports/acceptance/FE_STATE_CACHE_RETIREMENT_REVIEW_2026_11_09.md)
giữ nguyên snapshot 18/20 ban đầu. Hai lỗi đã sửa; lượt mới state/cache 21/21,
cache mất quyền/tải lại 22/22. Unit 134/134, lint/typecheck/parity/build đạt.
Compose đã chuyển sang bản tĩnh `fe/` tại 5173; đã xóa 143 file runtime cũ,
node_modules/dist/metadata sau đối chiếu 144 file baseline (giữ .gitignore).
15 browser probes UI cũ được chặn trước khi chạy; closeout/batch cũ chỉ replay
ở checkout lịch sử, không đổi path trong receipt thành fe/ để giả nghiệm thu.
Các gate rộng dưới đây vẫn để mở nơi chưa đủ bằng chứng, không tick toàn bộ
chỉ vì đã đổi deployment. Chi tiết receipt và phạm vi nằm trong báo cáo.

- [ ] **FE-RETIRE-01** Sửa cross-tab identity/session boundary và các race
  login/refresh/logout, không nhận user từ storage làm bằng chứng xác thực.
  Đã sửa cross-tab và generation fences, kiểm logout/late request/token mới;
  còn ma trận refresh/logout đang chờ đồng thời và same-user/new-session.
- [ ] **FE-RETIRE-02** Revalidate Learning khi quay lại, giữ tab/bài chưa lưu;
  kiểm cập nhật/xóa từ client khác và các cache detail/list liên quan.
  Đã kiểm đổi tên khi quay lại, giữ quiz/case draft; còn remote deletion/progress.
- [ ] **FE-RETIRE-03** Kiểm cache khi mất quyền/401/403/404/offline/reconnect,
  response muộn và tất cả flow FE mới; tách doubles khỏi live acceptance.
  Đã kiểm Chat 403/404/410, Reader 403/404/503 và retry; Settings/Sources/
  Memory/Notebook/16 viewers có receipt UI. Chưa đủ toàn bộ offline/live-provider.
- [ ] **FE-RETIRE-04** Chuyển parity/contract tests và gate đang đọc frontend
  cũ sang fe/baseline đã pin, CI chạy đủ test files; giữ receipt lịch sử.
  Đã chuyển parity, 51 backend contracts, gate FE/quality/audit/build-report;
  thêm CI đầy đủ (chưa chạy trên GitHub). Script chiến dịch lịch sử còn phụ
  thuộc snapshot cũ, không đổi đường dẫn để giả nghiệm thu hệ thống mới.
- [ ] **FE-RETIRE-05** Chuyển Compose/build/mount/healthcheck/URL triển khai,
  xác minh OAuth/email/deep-links/SSE/upload/static cache và có rollback.
  Đã chuyển frontend/build/proxy, HTTP smoke 14/14, real password 10/10,
  Google return doubles 86/86; giữ image rollback. Chưa retest consent/mail
  thật hoặc diễn tập rollback. API đang chạy còn mount cũ đến lần recreate sau.
- [x] **FE-RETIRE-06** Theo yêu cầu gỡ mã cũ ngày 09/11, xóa runtime frontend
  sau đối chiếu baseline/thay thế và giữ nguyên `.env`/tracking. Đây là gỡ mã,
  không tự đóng các gate nghiệm thu FE-RETIRE-01..05 ở trên. Bản thay thế là
  fe/; rollback dùng Git/image, không giữ app cũ song song. Xem
  [receipt sau xóa](reports/acceptance/LEGACY_FRONTEND_REMOVAL_2026_11_09.md).
  Theo yêu cầu tiếp theo, .env/example đã chuyển nguyên trạng vào fe/, ignore
  rules gộp theo bản fe/ đã có đủ và README cũ đổi tên để không ghi đè README
  mới; thư mục frontend/ không còn. Server .env và Login.tsx không đổi.

Đây là backlog chuyển đổi/kiểm hồi quy FE, không cộng tick vào 644 tiêu chí
hoặc BUILD Agent. Lượt triển khai sửa state FE, tooling và deployment; không
đổi RAG/chunk/embedding/scoring/ACL. `.env` và Login.tsx giữ nguyên.

**Bổ sung 09/11, Cài đặt / nhắc học cá nhân:** giao diện chia nhóm Cá nhân,
AI & model, Dữ liệu & hệ thống; model/provider có list/detail, workspace có
thông tin và số liệu thật, lịch sử hoạt động có tìm/lọc. Tùy chọn chữ/code và
nhắc học lưu bằng `/preferences` theo tài khoản, có revision chống ghi đè;
theme/ngôn ngữ vẫn giữ cơ chế cục bộ. Chuông có lọc, tải thêm, xem chi tiết,
thử lại và liên kết cấu hình. `/notifications/sync` phát nhắc theo từng bộ thẻ,
chủ đề, mục tiêu, việc học, bài có tiến độ và buổi học, trong scope cá nhân/kho.
Thông báo không chứa bài làm, không suy ra năng lực từ hoạt động; chỉ kiểm
khi ứng dụng mở, không phải push/email nền. Migration `personal_preferences_v1`
chỉ thêm bảng cấu hình. Không tích thêm checklist 644 hoặc BUILD Agent từ
những kiểm thử Settings này. Kết quả kiểm và giới hạn tại changelog mục 57.

Các phần Settings của DeepTutor chưa có contract tương ứng vẫn để sau:
Agent Manager/công cụ của từng Agent thuộc BUILD-13/45, routing model theo
tác vụ và learner-preferences cần API riêng; không dựng công tắc giả hoặc
cho sửa điểm mastery. Không mở CLI/network/security controls tham khảo nếu
backend TheDocAI chưa thực thi được.

**Cập nhật 09/11, thay ưu tiên giao diện cũ:** `fe/` gom Cài đặt, cấu hình AI
và workspace cá nhân tại `/settings?section=...`, bố cục rail/detail và header
52px. Bỏ entry Quản trị/nhãn vai trò trong shell và Jump to; `/users` và
`/workspaces` chuyển tới workspace cá nhân, `/ai-config` chuyển tới models.
Workspace dùng API self-service, không dùng API admin để quản lý kho người
khác. Backend global-role/schema và membership ACL vẫn giữ cho tương thích
và bảo vệ dữ liệu; đây không phải migration xóa vai trò hay cấp quyền admin
cho mọi tài khoản. UI cá nhân không cung cấp quản lý thành viên/chuyển owner.
Các API cộng tác đang có không bị xóa; đưa UI chia sẻ vào group khi làm
BUILD-13/14 sau khi chốt quyền. Agent Manager vẫn chưa được triển khai.

**Tham chiếu menu DeepTutor:** trong menu chọn workspace có
danh sách kho, dấu chọn kho hiện tại, mục **Manage workspaces** và **Settings**.
Manage workspaces là nơi quản lý các kho, không phải nút mở danh sách hội thoại
hoặc Agent Manager. Nút quản lý hiện dẫn tới Cài đặt / Workspace thay dialog cũ.
Theo yêu cầu riêng tiếp theo, sách trên sidebar bật/tắt Studio bên phải; icon
header cũ dành cho thông tin chung, thành viên và cài đặt group chat (BUILD-13/14).
Hiện icon này vô hiệu hóa, chưa có dữ liệu/chức năng nhóm; không dựng panel giả.
Không port toàn bộ backend Settings của DeepTutor. Giữ create/update/delete
cá nhân, API member và kiểm quyền owner/member; đổi kho không làm rò
nguồn, bản nháp, memory hoặc request cũ. Chat hiện có một bộ chọn Nguồn ở composer;
danh mục giữ trong Kho, không lọc ngầm thêm ở Chat. Ảnh/bộ nhớ/tìm kiếm trên header
mới ở mức chuyển vị trí control hiện có; các tab Tệp/Ngữ cảnh nhóm sẽ bổ sung scope Agent/nhóm và
quyền khi thực hiện BUILD-13/40–45, không giả hiện tại đã có cộng tác động.

Các mã `BUILD-*` là **công việc xây mới**, không phải mã nghiệm thu/PASS. Tất cả
để trống trong lượt này. Cột kiểm sau là smoke/regression tối thiểu sau khi code;
nghiệm thu tổng ở giai đoạn 9, không chạy trước toàn bộ backlog.

### Giai đoạn 0 — Chốt điểm tích hợp, không chạy lại campaign

**Đầu ra:** schema/API/event delta đủ để hai người code cùng contract.

- [ ] **BUILD-00** Chụp source/working-tree và xác định các việc đang do luồng khác sửa; giữ receipt/history và tránh ghi đè `fe/`.
- [ ] **BUILD-01** Chốt DTO ở mục 3, migration expand/backfill và API mục tiêu; ghi riêng semantics @mention, sharing và xóa/vô hiệu Agent.
- [ ] **BUILD-02** Xác định feature flags tắt/mở từng capability, default chưa đổi; giữ đường Chat cũ để rollback, không reset DB/volume.
- [ ] **BUILD-03** Lập requirement map master prompt + E/P/R/D/A → các mã BUILD dưới đây; phần chưa có contract phải hiện rõ, không cộng vào 644 cũ.

**Chạm:** `services/agentic/contracts.py`, `agent_registry.py`, `db/models.py`,
`api/v1/chat.py`, `fe/src/lib/api.ts`, `fe/src/types.ts`, Alembic sau schema review.
**Kiểm sau:** DTO/event schema và migration trên DB thử; chưa mở feature phục vụ.

### Giai đoạn 1 — Agent Manager và lát cắt Chat thật đầu tiên

- [ ] **BUILD-10** Thêm AgentDefinition/config revisions/membership và repository: tạo, sửa, clone, disable, soft-delete; retained runs vẫn đọc đúng config lịch sử.
- [ ] **BUILD-11** Thêm skills catalog, skill/tool grants và model capability validation; seed template Agent idempotent, không hardcode danh sách Agent của user.
- [ ] **BUILD-12** Xây API quản lý Agent và thành viên Agent của conversation: validate scope, revision conflict, audit; avatar qua storage/validation hiện có.
- [ ] **BUILD-13** Agent Manager tại `/agents` của `fe/` (Settings ở workspace popover); Chat có picker/thành viên và @mention accessible, lưu Agent IDs thay vì parse tên làm quyền.
- [ ] **BUILD-14** Nối direct dispatch: @Agent → snapshot config/source/model → handler thật → stream → Message/AgentRun/citations; reload còn đúng Agent và kết quả.
- [ ] **BUILD-15** Nối gửi tự động tối thiểu: chọn Agent phù hợp có quyền từ DB; câu xã giao/metadata vẫn tuyến rẻ, không chạy đủ bốn role hoặc bốn LLM cho mọi câu.

**Chạm:** `db/models.py`, migration mới dưới `server/alembic/versions/`, API mới
`api/v1/agents.py` **TARGET** và route registration; `services/agentic/`;
`fe/src/App.tsx`, `routes/Settings.tsx`, `routes/Chat.tsx`,
`components/deeptutor/ChatComposer.tsx`, `lib/api.ts`, i18n VI/EN.
**Kiểm sau:** hai Agent khác cấu hình, direct call provider thật với budget nhỏ,
persist/reload; outsider và Agent disable bị chặn. Không cần full 644 để chuyển bước.

### Giai đoạn 2 — Cộng tác có nhiệm vụ thật

- [ ] **BUILD-20** Thêm AgentMessage/task artifact store và addressed dispatcher; request/result/question/challenge/handoff thành record bền vững. Có read model công việc theo conversation với assignee/status/due date khi được đặt; không chat giả từ step label hoặc đồng nhất mọi technical step với user task.
- [ ] **BUILD-21** Refactor executor theo task_type/capability handler từng phần; giữ registry hiện có, validation DAG, không xóa toàn bộ engine trước khi có lát cắt thay thế.
- [ ] **BUILD-22** Agent điều phối được chọn tạo requirement checklist/bounded plan và giao việc cho actor độc lập theo năng lực/grants; recipient tự chọn model/tool/history của mình. Review đọc đúng claim, observations quyết định việc tiếp; không áp chuỗi Supervisor/Evidence/Critic bắt buộc cho mọi yêu cầu.
- [ ] **BUILD-23** Dynamic task revision tạo cạnh mới hợp lệ; lease/fencing/idempotency, concurrency và deadline/token/cost/hop budgets dùng chung cho cả run.
- [ ] **BUILD-24** Giữ Send/Edit locking, branch CAS, stage result/Study intent, final response/citation/terminal/outbox cùng transaction; không peer nào tự publish câu trả lời chính.
- [ ] **BUILD-25** `fe/` hiển thị thread công việc theo Agent ID, task, nguồn và public result; tab Nhiệm vụ có lọc/người nhận/trạng thái và liên kết bàn giao/kết quả. Một final answer, progress khác terminal, lỗi/quota khác refusal; tổng quan lấy số thực từ server.

**Chạm:** `services/agentic/{workflow_engine,plan_validator,agent_registry,
tool_registry,persistence,finalizer,contracts}.py`, `services/agents/`,
`api/v1/agent_runs.py`, `api/v1/chat.py`, `services/conversation/chat_pipeline.py`,
`fe/src/components/chat/AgentTracePanel.tsx`, Chat store/client.
**Kiểm sau:** Supervisor + hai Evidence task + Critic tác động thật đến output;
duplicate delivery và peer spoof không tạo task/final answer thứ hai.

### Giai đoạn 3 — Chờ người dùng, Stop và tiếp tục nền

- [ ] **BUILD-30** Lưu clarification/approval với actor, proposal/question revision, expiry và checkpoint; đóng request/DB connection khi chờ.
- [ ] **BUILD-31** Resume và Stop idempotent, fence stale answer/worker; thêm cancel/supersede policy rõ khi người dùng gửi lượt mới hoặc đổi nhánh.
- [ ] **BUILD-32** Đưa công việc dài sang continuation worker/outbox có submit-ack; Chat ngắn giữ đường nhanh. Publish chỉ từ checkpoint đã commit, ghi cửa sổ upstream outcome chưa biết.
- [ ] **BUILD-33** FE dùng snapshot + event cursor/sequence để reconnect/dedup; một controller gửi/Stop/Edit cho main Chat và bubble, không tự retry POST khi mất mạng.
- [ ] **BUILD-34** UI câu hỏi làm rõ, proposal cần duyệt và task chạy nền nằm đúng ngữ cảnh; đóng pane không đồng nghĩa Stop. Quyền thay đổi phải chặn resume/publication.

**Chạm:** agentic `persistence.py`, `outbox_dispatcher.py`, `queue/tasks/agentic.py`,
`api/v1/agent_runs.py`, Chat API/schema; `fe/src/lib/hooks/useMessages.ts`,
`stores/chatStore.ts`, `components/chat/FloatingChatBubble.tsx`, trace/decision UI.
**Kiểm sau:** chờ rồi reload/answer, Stop muộn, cursor lặp, hai consumer và Edit
thất bại giữ nhánh cũ. Không hứa mid-token resume hoặc kill process dùng chung.

### Giai đoạn 4 — Memory, Knowledge scope và artifact trong Chat

- [ ] **BUILD-40** Thêm Agent-private memory và conversation-shared memory có provenance, dedup, retention, update/delete; giữ Memori cá nhân cần duyệt và learner state riêng.
- [ ] **BUILD-41** Agent mới nhận summary/phần lịch sử được chia sẻ; Agent bị remove không đọc tiếp. Private result không đi qua public thread hoặc shared summary/cache.
- [ ] **BUILD-42** Knowledge bindings user/Agent/conversation, folder/rename/move/share metadata; quyền ở tài liệu gốc, tool revalidate từng lần, không sao chép vector để chia folder.
- [ ] **BUILD-43** Nối Studio vào workflow tool và artifact refs có conversation/run/task/creator-agent; tiếp tục dùng durable `/study/runs`, quality, grading và notebook hiện có.
- [ ] **BUILD-44** Generic file exports theo loại: Markdown/TXT/JSON/CSV, rồi PDF/DOCX/XLSX/code file; lưu version/MIME/hash/source và download có ACL. Code là file tĩnh, không tự thực thi.
- [ ] **BUILD-45** Agent Memory manager trong Settings, shared memory/knowledge theo conversation và artifact/file cards trong tab kết quả của Chat. Thêm Tệp nguồn/Agent soạn và cây Ngữ cảnh nhóm có ACL theo mục 3.1; không thêm trang marketing, lộ private notes hoặc phá Sổ tay.

**Chạm:** `services/memori/`, `services/learner/`, `services/study/`, document/storage
services và schema/migrations theo delta; `fe/src/components/workspace/`, Studio,
Settings/MemoryManagement, Notebook adapters, API client.
**Kiểm sau:** Agent A/B cùng conversation vẫn không đọc private memory của nhau;
revoke nguồn chặn đọc/export; file tải có byte/MIME đúng và object tồn tại.

### Giai đoạn 5 — Knowledge navigation và đa phương thức

- [ ] **BUILD-50** Catalog theo document version/index capability; tree chapter/section/page/slide/sheet ưu tiên parser, bounded canonical page/asset read tools.
- [ ] **BUILD-51** Concept/entity compiler có dependencies, staging generation/active pointer và health/invalidation job; A+B → chỉ B không còn nội dung từ A.
- [ ] **BUILD-52** Corpus-aware native discovery cho câu trung tính; lexical/vector/graph/image/table candidates theo capability, modality-aware rerank và coverage/diversity trong budget.
- [ ] **BUILD-53** Adaptive internal search: evidence coverage/gaps → bounded rewrite/multi-query/multi-hop/read thêm; fallback selected corpus khi catalog thiếu/stale, không mở whitelist.
- [ ] **BUILD-54** Canonical locator resolver trả đúng page/bbox/image/sheet/cell/transcript interval; FE Reader/citation mở đúng nơi và giữ sau reload.
- [ ] **BUILD-55** Thiết kế rồi triển khai video input độc lập: media probe/codec/duration/frame/CPU/storage limits, worker ASR/keyframe/OCR/VLM candidate và cross-modal links; giữ admission disabled tới khi toàn lát cắt dùng được.
- [ ] **BUILD-56** Temporal around/before/after/overlap cùng media version; preserve timestamp 0/null end, video player seek theo locator thật, không timestamp giả hoặc nối chéo media.

**Chạm:** `services/documents/{source_extraction_service,chunking_service,multimodal_index_service}.py`,
`services/search/`, `services/agentic/adapters/retrieval_tools.py`,
`services/agents/evidence_agent.py`, `queue/tasks/{ocr,index,enrichment}.py`,
validation/capability/storage; `fe/src/components/workspace/ReaderPane.tsx`,
`SourceExplorer.tsx`, document/citation viewers. File module thực tế phải đối chiếu
inventory trước sửa; tên service mới chỉ là TARGET.
**Kiểm sau:** corpus nhỏ có câu buộc nhìn hình/đọc bảng, nguồn stale và thiếu tree;
video fixture kiểm byte/interval/seek. Không coi OCR text là đã hiểu nội dung ảnh.

### Giai đoạn 6 — Vòng học tập và quyết định cá nhân

- [ ] **BUILD-60** Guided reading theo trang/vùng đang xem và objective/source fingerprint; Tutor capability dùng Evidence, không Agent hóa OCR hoặc quiz renderer.
- [ ] **BUILD-61** Learning session: mục tiêu → chẩn đoán → giải thích/hint → luyện có hỗ trợ → bài độc lập → observation; teaching packet và assessment coverage tách riêng.
- [ ] **BUILD-62** Decision engine giữ deterministic estimator/candidate/ranker/constraints; Agent chọn tool/đọc dữ liệu, LLM giải thích bằng evidence, không tự đoán mastery.
- [ ] **BUILD-63** Source/rubric/hint/attempt provenance và alternative actions, thời gian/prerequisite; thiếu dữ liệu trả phần có nguồn và diagnostic/tạm thời, không refusal toàn bộ máy móc.
- [ ] **BUILD-64** Nối quyết định → approval khi cần → Study → làm bài → server grade → learner update → quyết định kế tiếp; preview không tự thành ghi kế hoạch dài hạn.
- [ ] **BUILD-65** Nối UI Học tập với hành trình thật theo user/workspace/goal/session; score heuristic phải ghi nghĩa, không quảng bá phần trăm như calibrated probability hoặc learning gain. UI hub đã thay trang Tiến độ ngày 04/11, nhưng việc đó chưa hoàn thành backend hành trình.

#### Bổ sung 04/11 — Backend hành trình học theo tham khảo DeepTutor, làm sau UI

**UI mới nhất 04/11:** theo chỉnh sửa tiếp của người dùng, `/learning` mở
thẳng danh sách bài bên trái + khung làm bài bên phải. Không tách trang chính
và Luyện tập. Tìm/bộ lọc cùng hàng, số kết quả đã tải/Xem thêm cùng hàng.
Hồ sơ đổi từ popover sang khung Về bạn, dùng dữ liệu thật đang có; không thêm
ô tuổi/lớp/sở thích chưa có API lưu. Tạo bài mở Studio ngay trên Learning.
Header Lịch/Việc chỉ còn đóng, bỏ phóng to và nút chuyển khung trên header tab.
Kho `Demo học tập` là dữ liệu tổng hợp xem UI, không dùng làm số liệu đối sánh.

**Bổ sung 04/11:** bỏ nút chuyển nội dung vào Sổ tay cạnh Đóng tất cả tab;
giữ nút trang nháp trên header và nút lưu ở từng item. Hồ sơ có nhận định/lượt
luyện/ngày gọn trong mỗi chủ đề và icon cấu hình mục tiêu ngay tại khung.
CRUD hẹp tạo/đọc/sửa LearningGoal qua planner có ACL, UUID retry và revision
conflict đã triển khai; chỉ sửa tên mục tiêu, phút/ngày, hạn. Không cho sửa
điểm hoặc quan sát, chưa hoàn thành LEARN-BE-02/các sở thích như DeepTutor.

**Quyết định mới nhất 04/11, thay bố cục bốn không gian bên dưới:** bỏ Books
và Reading khỏi Học tập, vẫn giữ kho nguồn/Reader. Trang chính có mục tiêu,
bài đến lịch ôn và hoạt động đã học; Luyện tập giữ đủ 16 loại. Lịch/Việc học
mở từ header như Chat, lưu dữ liệu thật; không đồng nhất bảng việc với Study
job hoặc năng lực đã chấm. Các phần hành trình/đối sánh LEARN-BE-01..10 vẫn
chưa hoàn tất; LEARN-BE-11 được bỏ khỏi phạm vi hiện tại theo yêu cầu mới.

- [x] **LEARN-PLAN-01:** API việc học cá nhân, trạng thái/hạn/link/archive,
  PostgreSQL + ACL, phân trang thật, UUID retry và version conflict.
- [x] **LEARN-PLAN-02:** lịch ngày/tuần/tháng/agenda, sự kiện cả ngày hoặc có
  giờ, recurrence theo múi giờ, sửa/xóa một lần hay cả chuỗi, xuất ICS.
- [x] **LEARN-PLAN-03:** panel 350px, header 52px, mở rộng chừa sidebar,
  biểu mẫu popover, xác nhận bỏ draft/xóa, liên kết mở đúng bài đã lưu.
- [x] **LEARN-PLAN-04:** nhắc buổi học đã cấu hình vào chuông khi app mở;
  chống trùng bền vững. Không triển khai push/email hoặc scheduler ngoài app.
- [x] **LEARN-PLAN-05:** migration/schema check, kiểm quyền và lưu thật bằng
  PostgreSQL/HTTP, browser desktop/mobile, lưu bài cũ và đủ 16 viewer.

Ưu tiên hiện tại là giao diện `/learning`: bài học đã có, bộ lọc, lịch ôn và mở đúng kết quả. Không dựng dữ liệu Mastery Path giả, không port SQLite/Next.js của DeepTutor. Các mục sau **chưa triển khai**, cần nối vào PostgreSQL, Study và agent runtime hiện có; không thay backend đang chạy trong lượt sửa UI.

- [ ] **LEARN-BE-01 — Hợp đồng hành trình:** goal → path → module → objective → session; ID ổn định, version/revision, owner + workspace ACL, nguồn học liệu và trạng thái active/archive. Dùng lại LearningGoal/LearningConcept khi phù hợp, tránh tạo hồ sơ song song. **Kiểm sau:** hai user chung kho không đọc/sửa tiến độ nhau; archive không xóa bằng chứng.
- [ ] **LEARN-BE-02 — Hồ sơ theo mục tiêu:** nền tảng, đích cần đạt, thời gian, cách học; phân biệt khai báo cá nhân, quan sát có bằng chứng và suy đoán tạm thời. Cho sửa/xóa, giữ phạm vi mục tiêu; không ghi mọi lời chat thành nhận định vĩnh viễn. **Kiểm sau:** cold start, đổi mục tiêu, sửa sở thích, không suy ra hiểu bài từ im lặng. **Phần hẹp 05/11 đã có:** đọc ngữ cảnh chat/hoạt động gần đây theo user/workspace, nhãn yêu cầu dạy học có nguồn và ưu tiên đính chính, UI Phân tích gọn với Quiz trend/bước tiếp; không ghi mastery từ chat. Chưa có learner_profile lâu dài theo goal hoặc suy luận LLM toàn văn; mục này vẫn chưa hoàn tất.
- [ ] **LEARN-BE-03 — Đề cương có phiên bản:** tạo từ mục tiêu + hồ sơ + học liệu được phép; preview/commit, prerequisite và nguồn theo objective. Đổi đề cương không âm thầm mất kết quả cũ; đổi nghĩa objective phải xử lý lại liên kết bằng chứng. **Kiểm sau:** retry, stale revision, đổi thứ tự và sửa module khi có bài đang làm.
- [ ] **LEARN-BE-04 — Phiên học tiếp nối:** lưu chỗ đang học, mục tiêu đang luyện, câu hỏi chờ, bàn giao phiên trước và bước tiếp theo; dừng/tiếp tục theo identity thật. **Kiểm sau:** reload, nhiều tab, ngắt SSE, chuyển workspace và replay không tạo bài/điểm trùng.
- [ ] **LEARN-BE-05 — Liên kết cả 16 tác vụ:** artifact/question/attempt → objective + source/rubric phiên bản. Reading locator, thời gian xem/nghe, checklist và tự xác nhận là engagement, không phải graded mastery. Chỉ kết quả chấm hợp lệ mới tạo observation về năng lực. **Kiểm sau:** quiz, flashcard, tự luận/case, đề thi, kế hoạch, bài đọc và media; không đếm việc sinh output là học.
- [ ] **LEARN-BE-06 — Chấm bài đáng tin:** đáp án server, rubric/bằng chứng gốc, hints/assistance, independent attempt, partial/ungraded, invalidation câu hỏi sai; đối chiếu nguồn trước khi sửa điểm. LLM bất định không tự cho đạt. **Kiểm sau:** lộ đáp án, gợi ý rồi trả lời, client giả score, sửa key, provider lỗi và retry idempotent.
- [ ] **LEARN-BE-07 — Policy chọn bước kế:** câu hỏi chờ → ôn đến hạn → prerequisite/kiến thức chưa đạt → hoàn thành; phân biệt đề nghị của policy với yêu cầu hiện tại của user. Tự khai đã biết/skip không giả thành assessed mastery. Tích hợp deterministic LearningDecisionEngine hiện có, không sao chép ngưỡng 0.9 thành chân lý nghiên cứu. **Kiểm sau:** đúng chủ đề, thiếu bằng chứng, thời gian 5/20 phút, learner override, sự kiện mới làm đổi action.
- [ ] **LEARN-BE-08 — Ôn tập dựa trên bằng chứng:** lịch theo objective, chất lượng lần luyện, trợ giúp và thời gian; replay thứ tự sự kiện, chống nhắc/ghi trùng, không kéo dài hạn ôn vô hạn do bấm lặp. **Kiểm sau:** timezone, event đến muộn, sửa kết quả, nhiều phiên và thông báo mở đúng bài.
- [ ] **LEARN-BE-09 — Nối Chat/Agent/UI:** tool đọc trạng thái mới mỗi lượt, tạo/sửa hành trình có quyền, resume session; agent chọn cách dạy còn engine kiểm điều kiện tiến bước. UI Học tập mới nhận path/module/objective thật và hội thoại con, không khôi phục dashboard vận hành. **Kiểm sau:** Chat → luyện → lưu → observation → đề xuất → tiếp tục; Stop/retry, data partial và foreign-account.
- [ ] **LEARN-BE-10 — Đối sánh quyết định:** chốt dataset tình huống có state/action/rationale, split cố định và baseline; so sánh correctness, constraint violation, evidence fidelity, utility và latency. Dữ liệu tổng hợp ghi rõ; learning gain cần dữ liệu người học theo thời gian/đánh giá người thật, không thay bằng screenshot hoặc số test pass. **Kiểm sau:** cùng input/config/budget, audit nhãn, seed/version, human review riêng và báo cáo cả kết quả không đạt.
- [ ] **LEARN-BE-11 — Sách học tập:** hợp đồng book → outline/chapter → page, nguồn/citation và phiên bản, tạo có checkpoint/cancel/retry, chỉnh đề cương trước khi sinh trang, vị trí đọc và liên kết observation có quyền. Study Guide hiện tại vẫn là artifact, không tự đổi tên thành book. UI Books đã có khung nhưng tạo sách bị vô hiệu hóa cho đến khi contract này chạy thật. **Kiểm sau:** đúng scope, partial generation, resume không ghi trùng, sửa chương không làm mất bài đã làm, nguồn bị thu hồi và tách tiến độ đọc khỏi năng lực.

**Chỉnh UI tiếp 04/11:** `/learning` không còn là danh sách lọc tác vụ. Port cách chia không gian của DeepTutor thành `/learning/new`, `/learning/books`, `/learning/mastery`, `/learning/practice`, `/learning/reading`; trang chính chỉ có lối vào, bài đến lịch ôn và hoạt động đã học gần đây. Books/path creation vẫn không khả dụng; mục tiêu hiện có không được đổi tên thành path, Study output không đổi thành book. Các ID LEARN-BE giữ nguyên, không tích hoàn tất do có màn hình preview.

Đối chiếu source DeepTutor: `web/components/learning/LearningDashboard.tsx`, `deeptutor/learning/{models,policy,mastery,scheduler,service}.py`, `deeptutor/capabilities/mastery/` và `deeptutor/tools/learning_journal_tools.py`. Học cách phân biệt tiến độ đọc, tự khai và bằng chứng độc lập; không coi việc port UI là đã có cá nhân hóa tương đương.

**Chạm:** `services/agents/learning_decision_agent.py`, `services/learner/`,
`services/study/`, `api/v1/study.py`, agentic adapters/contracts;
`fe/src/components/chat/LearningDecisionCard.tsx`, `LearningReviewPanel.tsx`,
`ArtifactViewer.tsx`, Analytics/Reader và center tabs.
**Kiểm sau:** cold start, wrong topic, request 5/20 phút, self-report khác bài độc
lập, observation làm đổi action hợp lệ. Expert utility/learning gain kiểm riêng.

### Giai đoạn 6A — Trợ lý Sổ tay dùng chung runtime Chat/Agent

**Bổ sung 04/11, làm sau:** đây là backlog chính của plan xây Agent, không phải
một hệ Chat mới hoặc một danh sách nghiệm thu độc lập. Ưu tiên hoàn thành lát
cắt Chat/runtime và hợp đồng quyền trước; sau đó tích hợp Sổ tay theo thứ tự
NOTE-01 → 08. Không phải chờ xong Deep Research mới làm hội thoại Sổ tay.

**Triển khai hẹp tiếp theo trong ngày 04/11:** Trợ lý Sổ tay đã thêm 16 nút
tạo Study run từ snapshot nội dung trang, cấu hình model/ngôn ngữ, thẻ tiến
trình dùng chung Chat và mở output ở Học tập. Đây là một phần tích hợp Study
của NOTE-05/06, không phải toàn bộ runtime Dito. Hỏi đáp văn bản vẫn qua API
AI-edit; thread bền vững, block anchors và proposal/revision ở NOTE-01..08
vẫn để trống. Thẻ run theo trang chỉ được giữ trong phiên trình duyệt;
job/output thật lưu bởi backend Study hiện có.

**Hiện trạng:** `fe/src/components/notebook/NoteCompanion.tsx` gọi
`aiEditStudyText` theo từng yêu cầu, gửi trang/đoạn chọn nhưng không gửi lịch sử
trao đổi. Danh sách hỏi đáp nằm trong state FE; Quiz/Flashcard ở đây mới là
văn bản Markdown, không phải tác vụ tương tác đã lưu. Không coi UI giống Dito
là đã có hội thoại bền vững, tool calling hoặc cộng tác đa Agent.

**Đích:** dùng lại Chat controller/transport và runtime Agent của TheDocAI,
thêm ngữ cảnh trang/đoạn và công cụ Sổ tay được cấp quyền. Mỗi thread có phiên
hội thoại riêng, không dùng chung active conversation của Chat chính. Giữ
React/Vite, PostgreSQL và auth/ACL hiện có; không chép nguyên Next.js, file
storage hoặc session store của DeepTutor.

- [ ] **NOTE-01 — Chốt hợp đồng trang và hội thoại:** đối chiếu cách Sổ tay đang lưu qua Memori/study note; xác định page ID ổn định, revision, block ID, thread/session binding, owner và workspace. Bản nháp chưa lưu không âm thầm tạo trang/hội thoại bền vững; chốt chính sách lưu hoặc chuyển đổi có xác nhận và migration tương thích. **Kiểm sau:** ghi chú cũ, bản nháp, xóa/khôi phục trang, hai người chung kho và API đọc/ghi trái quyền.
- [ ] **NOTE-02 — Hội thoại nhiều lượt có lưu:** adapter Sổ tay dùng cùng runtime Chat/Agent, lưu tin nhắn và thread qua backend, gửi tiếp đúng session; danh sách, tạo mới, mở lại và phân trang theo trang Sổ tay. Không tạo đường gọi model riêng hoặc lấy key của người khác. **Kiểm sau:** hỏi tiếp ý vừa trả lời, reload/mở lại, retry không trùng lượt, provider lỗi và giới hạn ngữ cảnh.
- [ ] **NOTE-03 — Ngữ cảnh theo đoạn/block:** gắn thread vào block/đoạn trích, hiển thị điểm mở lại, chuyển thread và cuộn đúng vị trí. Đọc nội dung mới có revision; trang dài đọc outline rồi block cần thiết, không nhồi toàn trang vào mọi lượt. Nội dung trang là dữ liệu, không phải chỉ thị hệ thống. **Kiểm sau:** sửa/di chuyển/xóa block, đoạn trích cũ, trang dài và prompt injection từ trang.
- [ ] **NOTE-04 — Công cụ đọc và đề xuất sửa:** tool server-owned tương đương `note_read`/`note_suggest`, hỗ trợ chèn, thay, xóa và nhận xét. Lưu proposal với block/revision gốc, preview và chấp nhận/bỏ qua; kiểm lại quyền và nội dung trước khi áp dụng, giữ block con không bị tác động. **Kiểm sau:** proposal không tự sửa trang, thay đổi đồng thời trả conflict, duyệt lặp idempotent, không mất bản nháp và không nhận đã sửa khi mới đề xuất.
- [ ] **NOTE-05 — Dùng lại Study và artifact:** nối lệnh tạo Quiz, Flashcard, sơ đồ và các loại phù hợp tới executor hiện có; lưu artifact/job thật rồi liên kết hoặc chèn block qua đề xuất. Giữ nguồn, citation, model, run và phiên bản; viewer/luyện tập dùng chung với Studio/Học tập, không tạo bản sao output hoặc điểm. **Kiểm sau:** tạo → xem → chèn → mở lại → làm bài/lưu; job lỗi/cancel, retry, nguồn bị thu hồi; không giả Markdown là Quiz tương tác hoặc kịch bản là media xuất thành công.
- [ ] **NOTE-06 — Giao diện trợ lý chuyên cho Sổ tay:** tái sử dụng hiển thị tin nhắn, streaming, chọn model, hỏi làm rõ và retry của Chat; composer có giải thích, viết tiếp, viết lại, tóm tắt và tạo học liệu. Hiển thị thread theo trang và đề xuất cần duyệt. Khung Sổ tay trong Chat chỉ dùng adapter tách phiên hoặc mở trang Sổ tay đầy đủ; không tráo session Chat đang dùng, không mở hai runtime cạnh tranh. **Kiểm sau:** giữ bản nháp/cuộn, pane độc quyền, header 52px, theme/VI-EN, bàn phím và mobile 320/390px.
- [ ] **NOTE-07 — Quyền, nguồn và vòng đời:** thread/proposal/artifact kiểm owner + workspace + page quyền hiện tại; tool grants là giao với quyền người dùng/Agent. Truy xuất ngoài trang chỉ khi được cấp scope, web không tự bật; rà soát thông tin không được tự nhận đã kiểm chứng khi không có bằng chứng. Stop/reconnect/revoke/switch user/workspace phải có fencing và không áp kết quả muộn sang trang khác. **Kiểm sau:** foreign account, ID đoán, thu hồi quyền giữa lượt, hai tab, ngắt stream và Stop thực sự theo contract server, không chỉ ẩn kết quả FE.
- [ ] **NOTE-08 — Tích hợp và nghiệm thu:** regression hẹp sau từng NOTE; cuối lát cắt chạy API/DB/browser và live-provider trên workspace thử. Đối chiếu nhiều lượt, thread/block, proposal conflict, Study và cách ly với Chat chính; ghi source/config versions và receipt đúng phạm vi. **Kiểm sau:** persistence sau restart test stack, dữ liệu cũ tương thích, không lộ transcript/private note qua nhóm Agent; chỉ tích khi có implementation và evidence, không tăng tick campaign 644 cũ bằng checklist mới này.

**Phụ thuộc:** BUILD-00/01 và lát cắt Chat dùng được ở giai đoạn 1; dùng lại
lifecycle/cancel/continuation giai đoạn 3 và quyền/artifact giai đoạn 4 cho các
phần tương ứng. Không bắt buộc mọi lượt Sổ tay phải chạy nhiều Agent; Supervisor
chỉ phân công khi cần và vẫn giữ budget, nguồn và finalizer chung.

**Căn cứ DeepTutor đã đọc ngày 04/11:**
`web/features/notes/components/NoteCompanion.tsx`, `useNoteThreads.ts`,
`NoteWorkspace.tsx`, `web/lib/notes-api.ts`,
`deeptutor/notes/threads.py` và `deeptutor/capabilities/notes/{tools,capability}.py`.
Dito dùng session Chat và transcript chung, thread gắn block, công cụ đọc rồi
đề xuất sửa có duyệt; trong viewer của Chat nó hướng về trang Sổ tay để tránh
đổi phiên đang hoạt động. Trước port source ghi commit/hash và giữ Apache-2.0
attribution; khảo sát source không thay cho kiểm chứng runtime.

**Chạm dự kiến:** `fe/src/components/notebook/`, Chat controller/adapters,
API client; notebook/study-note persistence hiện có, agentic tool registry,
conversation/session và migration nếu cần. API/schema cụ thể chốt ở NOTE-01,
không tuyên bố các endpoint hoặc bảng mục tiêu đã tồn tại.

**Trợ lý Học tập để làm sau (04/11):**
- [ ] **LEARN-ASSIST-01:** dùng chung runtime Chat/Agent, thread gắn bài/câu hỏi và phiên bản; lấy bài đang mở cùng bài làm hợp lệ làm ngữ cảnh, không lấy nhầm trang Sổ tay hoặc tráo phiên Chat chính. Không dựng một hệ gọi model riêng. **Kiểm sau:** nhiều lượt, reload, đổi bài/user/workspace, Stop/retry và quyền nguồn.
- [ ] **LEARN-ASSIST-02:** trợ lý giải thích/gợi ý theo mức, ghi lại hỗ trợ của từng attempt; không tiết lộ đáp án bài chưa nộp hoặc coi câu trả lời có trợ giúp là independent mastery. Kết quả liên kết Study và learner loop hiện có. **Kiểm sau:** quiz/case/flashcard, khóa đáp án, provenance, lưu trợ giúp và không nhân đôi điểm.

Hai mục này là thiết kế tương lai theo trao đổi, chưa triển khai trong đợt
chỉnh UI. Lịch/Việc học hiện tại là planner cá nhân gọn; không tuyên bố đã
port toàn bộ TimeGrid, nhiều calendar/layer hoặc reminder editor của DeepTutor.

### Giai đoạn 7 — Deep Research thích ứng và nguồn ngoài

- [ ] **BUILD-70** Research workflow có requirement/subquestion/outline/source coverage, ask/preview và điều kiện dừng; chỉ kích hoạt khi câu hỏi/budget cần, không cho mọi query qua research.
- [ ] **BUILD-71** Workspace/user research grant có revision/expiry/domain/budget; gửi dữ liệu nội bộ ra ngoài cần disclosure/consent, mặc định không gửi raw private documents.
- [ ] **BUILD-72** External search/fetch adapters có SSRF/redirect/body/resource limits, source snapshot/license/provenance và cancellation; không dùng utility tool không được cấp quyền.
- [ ] **BUILD-73** Evidence tách internal/external/background, conflict/unsupported/partial; source-only không được web fallback dù model nói cần, Research Agent không vượt Critic.
- [ ] **BUILD-74** Report builder có nguồn theo mục và file thực; UI outline/resume/source review trong Chat, không thêm ba source mode cũ hoặc fake download.

**Chạm:** tool registry/policy/adapters mới dưới agentic, external ingestion hiện có,
research/session schema sau review; `fe/` Chat interactions/trace/artifact/Settings.
**Kiểm sau:** revoke consent, injection từ web/source, thiếu nguồn sau budget,
không có model fallback giả danh citation. Thiếu provider search thì feature disabled.

### Giai đoạn 8 — Telemetry, media và chuẩn bị release

- [ ] **BUILD-80** Thực hiện E01/E02/E04/E06 trước E03: feedback/metric/usage lưu DB, server-resolved trace/pattern, tenant FK/uniqueness, restart/multi-worker consistent; không gọi RAM là durable.
- [ ] **BUILD-81** Version workflow/agent/prompt/tool/policy/model/retrieval/decision; per-call usage/cost có nguồn, unknown khác zero; audit không lưu secret hoặc CoT.
- [ ] **BUILD-82** Sửa các lỗi media/security còn mở theo cause; giữ gates nguồn/số/OCR, export MP3/MP4 thật, triage advisory theo immutable image, không reset Job ERROR.
- [ ] **BUILD-83** FE/BE API compatibility, lazy modules/session fences/draft/cross-tab và VI/EN/theme; parity là business actions, không ép layout `/fe` giống `frontend/`.
- [ ] **BUILD-84** Docker mặc định đã dùng `fe/`, runtime cũ đã gỡ theo yêu cầu 09/11; còn diễn tập rollback từ Git/image và kiểm deployment tổng, không tự đổi production origins.

**Chạm:** quality feedback/monitoring, db/migrations, providers usage, Study media,
Dockerfile/Compose khi tới rollout; docs current-state/API/ERD/UML theo source thật.
**Kiểm sau:** restart test stack không mất feedback/run; media byte/decode cơ bản,
build mới có rollback. Mỗi sửa phải có regression hẹp, chưa gọi production-ready.

### Giai đoạn 9 — Kiểm thử tổng và nghiên cứu sau tích hợp

- [ ] **VERIFY-90** Freeze source/config/migration/index/provider versions; lập acceptance v2 và ledger riêng, diff từng điều kiện với 644 cũ; tách reuse/retest/new/retired theo lý do, không ghi đè receipt cũ.
- [ ] **VERIFY-91** E2E workspace thử: login/role → hai Agent → invite/@mention → cộng tác → upload/read/cite → clarification/Stop/resume → artifact/notebook → học/grade/decision, reload và foreign account.
- [ ] **VERIFY-92** Security/fault/load: Agent/source/memory/audience isolation, migration rollback, stale lease, Send/Edit, queue/outbox/replay, capacity/p95/soak; secret scan và đúng image deployed.
- [ ] **VERIFY-93** Đối sánh cùng model/corpus/tools/budget: pipeline hiện tại, dispatcher không peer và có peer; navigation/native/critic/learner ablation; giữ prediction/failure/cost/latency đầy đủ.
- [ ] **VERIFY-94** MultiModalQA cho retrieval/QA/locator, RAGTruth cho detector/support đúng task; learner replay cho state và expert labels cho action utility. Video/temporal cần corpus có nhãn riêng, không giả hai dataset đã bao phủ mọi claim.
- [ ] **VERIFY-95** Chấm độc lập, CI/calibration nếu đủ điều kiện; human consent/expert không thay bằng AI tự chấm. Kết quả thua baseline vẫn ghi, không tune held-out rồi gọi test mới.
- [ ] **VERIFY-96** Chốt ba gate sản phẩm/vận hành/nghiên cứu riêng; xuất báo cáo/demo/gói bàn giao từ source đã freeze, nêu đúng capability chưa triển khai và blocker thực tế.

## 5. Phân công hai người và các mốc có thể dùng

| Mốc | Người 1 — BE/runtime | Người 2 — FE/integration | Sản phẩm sau mốc |
|---|---|---|---|
| M0: giai đoạn 0 | Chốt schema/permissions/DTO/migration plan | Chốt interaction/UI state/API mapping `/fe` | Hai bên dùng chung contract, chưa mở capability. |
| M1: giai đoạn 1 | Agent CRUD, DB registry, direct/auto adapter | Agent Manager, member picker, @mention, reload | Tạo hai Agent → mời vào Chat → phản hồi model thật có lịch sử. |
| M2: giai đoạn 2–3 | Bus/scheduler/lease/continuation/finalizer | Work thread, waiting/Stop, event reducer/replay | Có giao việc/phản biện làm đổi kết quả, không chat trang trí. |
| M3: giai đoạn 4–5 | Memory/grants/artifact/navigation/native | Scope picker/Memory/Reader/citation/file UI | Tìm đọc đa phương thức có locator, đúng quyền giữa Agent. |
| M4: giai đoạn 6–7 | Learner loop + bounded research/consent | Practice/decision/research interactions trong Chat | Nguồn → học → bài làm → quyết định; báo cáo nguồn thật. |
| M5: giai đoạn 8–9 | Telemetry/media/image/recovery + experiment runner | FE parity/browser + independent review coordination | Đánh giá và release, không hứa 100% từ số test. |

Không hứa xong trong một lượt hay một tuần khi chưa có tốc độ triển khai thực tế.
Người 2 không chỉ sửa CSS: sở hữu FE state/API/replay và giúp người 1 kiểm độc lập
nguồn/kết quả. Chỉ một người sửa đồng thời `db/models.py`, migrations và contracts;
thống nhất owner trước khi merge. Không cho hai luồng restart cùng stack thử.

**Bắt tay tiếp theo:** BUILD-00 → 01 → 10 → 11 → 12 → 13 → 14; hoàn thành M1
trước khi mở thêm knowledge compiler/video/research. Song song chỉ thiết kế các
module độc lập, không dựng trước hàng loạt placeholder hoặc viết lại UI đã có.

## 6. Theo dõi hoàn thành và tài liệu

- Dừng tăng tick campaign cũ trong đợt xây mới; **210/644 là snapshot trước đổi
  contract**, không phải tiến độ hệ thống mục tiêu. Các contract đã đổi cần retest.
- Mục BUILD có implementation và evidence kiểm hẹp thì mới tích triển khai;
  đó vẫn không phải PASS nghiệm thu. VERIFY chỉ tích khi có receipt đúng phạm vi.
- Giữ backlog 49 nhóm E/P/R/D/A qua các gói trên: E→BUILD-40/50/51/80/81;
  P→BUILD-23/24/30–34/55/81/82; R→BUILD-50–74 và VERIFY-93–95;
  D→BUILD-83/84 và VERIFY-96; A→BUILD-10–81. Ánh xạ nhóm không thay coverage
  từng tiêu chí; BUILD-03/VERIFY-90 phải tách điều kiện còn thiếu trước nghiệm thu.
- Sau mỗi lát cắt cập nhật [Inventory](CODEBASE_INVENTORY.md),
  [API](API_REFERENCE.md), [ERD](ERD_DIAGRAM.md), [Agent architecture](FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md),
  [Chat contract](chat_modes_matrix.md), [Preprocessing](DOCUMENT_PREPROCESSING_PIPELINE.md),
  [UML](uml/README.md), [research protocol](RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md)
  theo phần thực sự đổi; không vẽ sơ đồ mục tiêu vào current-state trước code.
- Giữ file license/NOTICE/commit/hash khi port upstream; không nhập Video-RAG
  source khi quyền phân phối chưa rõ. Không chép `.env`/key/user data giữa repo.
- Khi kết thúc một lượt, ghi mã BUILD, file thực sửa, trạng thái implementation,
  kiểm đã chạy và việc tiếp theo. Lượt lập plan 02/11 không được ghi đã xây M1.

## 7. Kết quả riêng của lượt lập plan 02/11

**Tiếp nối UI:** đã thực hiện đợt thống nhất presentation trong `fe/`, có
[phạm vi, file và receipt ở mục 12 FE changelog](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md#12-thống-nhất-giao-diện-mới-bỏ-phần-trình-bày-cũ-còn-trộn).
Không tích BUILD-10–15 hoặc các mục cộng tác chỉ vì có UI mới: Agent Manager,
membership và direct dispatch thật vẫn chưa được triển khai bởi đợt này.

Trang Tiến độ trong `fe/` đã đổi sang danh sách bài học/ôn đến hạn theo DeepTutor,
tách Tổng quan, Ôn tập và Hoạt động; dùng kết quả bài làm và đánh dấu thẻ hiện có.
Đây chưa phải BUILD-60–64 hay một thuật toán quyết định học tập mới. Phạm vi và
receipt riêng được ghi trong mục 13 FE changelog; không tích campaign 644 cũ.
Theo yêu cầu UI tiếp theo, bỏ component Dashboard cũ khỏi `fe/`, chuyển thống kê
sang tab thống nhất và dùng toolbar nhỏ như Chat, danh sách hàng phẳng. Mục 14
changelog ghi nhận thay đổi này; bản `frontend/`/deployment cũ không bị xóa.

Đã tạo 50 mục BUILD và bảy mục VERIFY trong mười giai đoạn; tất cả chưa tích.
Đồng bộ thứ tự với thiết kế tích hợp, kế hoạch FE, hướng dẫn agent và các mục
lục; đặt thông báo dừng campaign cũ nhưng giữ nguyên 644 ID và snapshot.
Không sửa app, migration, provider, `.env`, Docker hoặc năm repo tham khảo.

Kiểm cấu trúc xác nhận ID mới không trùng, đủ mười giai đoạn và không có ô
triển khai được tích sẵn. Bộ kiểm công cụ tài liệu đạt **14/14**, không phải test
Agent hay sản phẩm. Audit local links không có contract error hoặc local evidence
thiếu; còn PDF gốc `docs/research/52300082_52300065_52300038.pdf` bị thiếu từ trước.
Không tạo bản giả hoặc gọi toàn bộ audit đã sạch. Nghiệm thu runtime/benchmark
chưa chạy trong lượt này, đúng ưu tiên xây trước và đánh giá tổng sau tích hợp.
