# Kế hoạch kiểm chứng toàn dự án TheDocAI

## Kiểm Tra Nhóm Sau Sửa Cuối Ngày 28/11/2026

- [x] Chạy đúng một turn `post-quote-source-group-one-v5`, không gửi lại,
  không thay Agent/skill/model Auto hoặc ngân sách 64.000 input/8 tool/240 giây.
  Cả ba task hoàn tất, ba worker chồng thời gian và ba phản hồi thành viên riêng
  xuất hiện trước event hoàn tất của trưởng nhóm; phiên thử đã được thu hồi.
- [x] Requirements trả đúng 3 phiếu/14 ngày; DataDesigner nêu đủ Loan liên kết
  Copy/Reader và Reservation liên kết Book/Reader; QA nêu mức phạt chưa quyết
  định, không tự gán 0. Cả ba câu trả lời có citation, nguồn `supported`, không
  có gap. Đã đọc lại câu trả lời và đoạn nguồn, không chỉ dùng trạng thái task.
- [x] Trưởng nhóm tổng hợp đủ ba phần. Dùng **46.419 input/3.766 output token,
  6 tool call, 14 bước**, khoảng **156 giây**. Usage gồm 13 lần có số liệu provider
  và một lần ước lượng; chi phí là giá ước lượng, không phải hóa đơn nhà cung cấp.
  Room `f53a66e6-9798-4f2b-ae10-d4523d5918e8`,
  run `859a3f2f-09af-4fed-b7a9-3527bf6121c4`.
- [x] Source không đổi trong lượt chạy. Chạy lại **89/89 fixture offline**,
  **18/18 fixture module production trong Docker** và **10/10 fixture review**
  sau bản sửa cuối. Các bộ này không gọi model; không cộng thành số ca benchmark.
- [x] Lượt v3/v4 và các cảnh báo nguồn lịch sử giữ nguyên. Kết quả trên chỉ
  xác nhận một ca tích hợp nhóm sau sửa, không chứng minh mọi flow luôn đúng
  hoặc biến các câu trả lời đối sánh chưa đạt thành đạt.

Bằng chứng mới: `docs/research/results/2026-11-28/manifest.json`.
Raw và log ngoài source: `TheDocAI_Experiments_2026_11_27/collected/final-core/`
`post-quote-source-group-one-v5/`.

### Đối Sánh Bổ Sung Cùng Lượt

- [x] Khóa 156 ca transport/protocol lỗi cũ, cùng model Gemini Low, top-5,
  nguồn và ngân sách từng ca. Kiểm dữ liệu/scorer trước khi sinh; thiếu module
  thống kê HTTP và dependency scorer được xử lý trong thư mục thử nghiệm, không
  cài gói vào môi trường ứng dụng. Hai lần kiểm tra chưa gửi AI được giữ là preflight.
- [x] V17 chạy 7/156 ca, 20 lần gọi, không retry: 4 lỗi protocol và 3 HTTP 503,
  dừng circuit. V18 Sonnet production gửi 1 request và dừng ngay HTTP 429.
- [x] Sửa adapter đối sánh M05 để đọc citation gộp `[1, 2]`; mọi số đã có vẫn
  qua validator nguồn cũ. 11 fixture đạt, nguồn ngoài scope/task ID sai/thiếu
  citation vẫn bị chặn; đây là sửa baseline ngoài source, không nới cổng sản phẩm.
- [x] V19 Gemini High daily chạy 12/49 ca, 29 lần gọi: 7 đáp án, 1 từ chối,
  3 HTTP 503 và 1 timeout. Dừng circuit, giữ cả request shard kia đã gửi trước
  thời điểm dừng. Có đáp án M05 với citation; không suy ra mọi lỗi cũ đã sửa.
- [x] Tổng 50 lần gọi đối sánh mới, campaign 3.325/4.060; mọi lần gọi có HTTP
  attestation, không có orphan call, không đổi model trong cohort. Scorer chính
  thức chấm ví dụ, không công bố điểm toàn cohort khi chưa đủ mẫu.
- [x] Đọc lại nội dung và ảnh gốc, không chỉ kiểm định dạng. Tám đầu ra hợp lệ
  trên hai ID có một khớp chính xác gold; các đầu ra còn lại không khớp hoặc
  từ chối. Ảnh logo có ngôi sao phía trên vương miện nhưng gold là `crown`;
  ghi nhận khả năng mơ hồ, không sửa gold/điểm hoặc đổi ca này thành PASS.
- [ ] Phục hồi thành công cả 156 khóa lỗi Gemini Low: chưa đạt; nhà cung cấp
  trả 503/429/timeout. Không dùng model khác điền vào bảng cũ, không đánh dấu
  ca chưa thử là đạt. Các worker đã dừng; xem manifest ngày 28/11.

## Bảo Toàn Nguồn Bảng Và Ảnh Trong Agent Ngày 27/11/2026

- [x] Tái hiện hai lỗi truy xuất bằng phương thức production: lexical pinning có
  thể chiếm hết `top_k=2`, và adapter gộp nhầm hai asset chung chunk cha. Suite
  mới trước sửa có 7 đạt/6 lỗi; giữ receipt `native-selection-before-v1.json`.
- [x] Sửa công cụ bảng/ảnh giữ một native asset đã vượt kiểm tra kênh/nguồn trong
  chính `top_k` hiện có. Semantic search không đổi cách xếp hạng; không có native
  hợp lệ thì không tạo nguồn giả. Lọc document ACL trước/sau vẫn giữ nguyên.
- [x] Adapter khử trùng theo `artifact_id` trước `chunk_id`; asset khác nhau có
  cùng chunk cha không mất đi, bản sao cùng asset vẫn loại bỏ. Không tăng token,
  tool call, deadline, top-k hoặc thêm vòng model; Critic/citation gate giữ nguyên.
- [x] Sau sửa: **89/89 kiểm tra offline** đạt khi chạy mỗi suite riêng để mock
  không ảnh hưởng chéo; gồm 13 ca mới, 9 kiểm audit và 67 ca cũ. **18/18** ca
  bổ sung dùng module production/Pydantic thật trong Docker Python 3.10 đạt;
  candidates giả lập, không đọc/ghi DB hay gọi model cloud trong các ca này.
- [x] Tái hiện cắt mất hàng quan hệ ở giới hạn 1.440 ký tự: trước sửa 2 lỗi/3 đạt
  trong năm fixture. Agent dùng parser Markdown hiện có để chọn hàng nguyên vẹn
  của thực thể được hỏi trong cùng cap, tối đa phân tích 16.000 ký tự; giữ ID/hash
  nguồn và không chạm nguồn chưa được thấy. Draft và Critic nhận cùng view.
  Câu hỏi thông thường, hàng đầu và nguồn không phải bảng giữ prefix cũ.
- [x] Model embedding local nạp được từ cache khi chặn HTTP đúng contract thư viện.
  Replay offline đầu tiên bị guard thử nghiệm chặn sai cơ chế fallback của cache,
  không phải bằng chứng model sản phẩm hỏng. Giữ receipt lỗi, không tính thành
  nghiệm thu chất lượng. Replay dùng mục tiêu task công khai, không khôi phục query riêng.
- [x] Chạy đúng một lượt nhóm được duyệt `post-native-context-group-one-v4`:
  3 task/3 worker chồng lấp, phản hồi riêng trước root hoàn tất, đã lưu. Dùng
  46.963 input/2.802 output token, 6 tool call, 14 bước, khoảng 121 giây;
  không tăng 64k/8 tool/240 giây, không gửi lại; phiên kiểm thử đã thu hồi.
  DataDesigner **và trưởng nhóm** nêu đủ Loan → Copy/Reader và Reservation → Book/Reader.
  Room `e49daf8a-c819-4610-ac14-325b32d5bb0c`, run `fd3520e0-d16b-4fa5-a884-2770579f4002`.
- [ ] Ba câu trả lời peer cùng đạt trong v4: chưa đạt. Requirements/DataDesigner
  `supported`; QA `partial`, bị cắt câu về mức phạt chưa quyết định. Root trả đúng
  nội dung nguồn nhưng không dùng kết luận root để đổi QA thành đạt. Audit từng peer
  vẫn không đạt; đây không phải lỗi quota/token trong lượt này. Giữ nguyên raw v3/v4.
- [x] Đối chiếu Critic đã ACCEPT hai claim của QA nhưng `source_quote` trống.
  Sửa định dạng candidate nguyên văn trước review: chỉ nhận một span âm tính duy nhất
  từ đúng nguồn được trích, mọi từ của span có trong claim gốc; không suy từ đoạn im lặng.
  Candidate vẫn phải được Critic độc lập và citation gate kiểm. Không tạo verdict giả,
  không cần thêm bước model khi worker chỉ còn bước review cuối; thiếu/khác chủ đề/
  mơ hồ thì không sửa. **10/10** replay pipeline đạt (6 mới + 4 cũ), verifier giả lập,
  socket chặn, không DB/model cloud. Bản sửa này thực hiện sau lượt v4.
- [x] Chạy AI thật sau bản sửa quote cuối bằng lượt mới v5, chi tiết ở mục
  ngày 28/11 phía trên. Không đổi raw hoặc điểm lượt v4 để coi lượt cũ là đạt.

Các script/receipt giữ ngoài source trong `TheDocAI_Experiments_2026_11_27`.
Receipt của lượt này nằm cạnh raw v3 tại
`collected/final-core/post-worker-review-group-one-v3/`.

## Kiểm Tra Biên Lỗi Agent Và Nhóm Ngày 27/11/2026

- [x] CloudCode không nhận nhầm `generate`, `separate` hoặc mã chứa chuỗi `429`
  thành hết quota; lỗi quota thật vẫn bị chặn. Chat, streaming và Vision giữ
  nguyên exception đã có kiểu, timeout và cancellation; không thêm retry.
- [x] Agent giữ nguyên lỗi fatal của bộ điều phối trước/sau lần sinh phản hồi;
  phản hồi sai JSON không che mất timeout/thu hồi quyền hoặc tạo thêm lần gọi AI.
- [x] Nhóm vẫn báo còn việc đang chạy khi task đã terminal nhưng worker chưa
  hoàn tất công bố kết quả và thu hồi lease. Kiểm tra cả chờ từng kết quả và chờ tất cả.
- [x] Cùng **53/53** kiểm tra offline đạt trên Python máy chủ và Python 3.10
  trong Docker: CloudCode 8, parser 14, biên fatal 5, audit parser 9,
  race kết quả 1, phân bổ ngân sách 8, audit lease 8.

Script kiểm tra nằm ngoài source trong `TheDocAI_Experiments_2026_11_27`:
`cloudcode_error_boundary_v1_test.py`, `actor_fatal_parser_boundary_test.py`,
`remaining_team_budget_v2_test.py` và bốn suite parser/ngân sách hiện có.
Đây là kiểm tra hồi quy với mock/fixture và phương thức production, **không gọi AI,
không ghi DB, không thay kết quả hoặc điểm thực nghiệm đã lưu**. Các kiểm tra
này không chứng nhận độ ổn định nhà cung cấp; kiểm tra AI bổ sung ở ngay dưới.

### Bổ Sung Kiểm Tra AI Và Ngân Sách Worker

- [x] Timeout của turn giữ mã `TURN_TIMEOUT`, được hợp đồng công khai ánh xạ
  thành `timeout`, không còn rơi về lỗi thực thi chung. Không tăng thời gian chờ.
- [x] Bỏ dự trữ bước của trưởng nhóm bị tính lặp trong lease worker khi sửa
  câu trả lời. Bản sửa vẫn phải được kiểm chứng lại, dùng cùng lease và ngân sách
  chung; không miễn kiểm chứng hoặc nâng trần. Dự trữ input worker trước đó đã là 0.
- [x] Bản cuối đạt **67/67** kiểm tra trên máy và Docker Python 3.10;
  thêm **4/4** fixture chạy pipeline review/publish thật trên Docker với verifier
  giả lập và socket bị chặn. Không cộng chúng thành số ca benchmark hoặc nghiệm thu toàn hệ thống.
- [x] Agent AI thật `G01-supported:agent` trả đúng 3 phiếu/14 ngày, có nguồn và
  đã lưu; dùng 8.940 input token, 1 tool call. Room `4e3ed9b5-5636-4b5f-a8fe-6ce009732ad6`.
- [x] Ca nhóm được duyệt riêng `post-boundary-group-one-v2` chỉ gửi đúng **1**
  turn: 3 task có kết quả lưu, 3 assignee khác nhau và 3 worker có thời gian chồng lấp.
  Ba event phản hồi thành viên ở vị trí 30/33/36, trước event hoàn tất ở vị trí 40.
  Kết luận nhóm đúng các dữ kiện và nguồn trong ca này: giới hạn 3/14,
  Loan → Copy/Reader, Reservation → Book/Reader và mức phạt chưa quyết định.
  Dùng 41.365 input, 2.553 output token, 6 tool call, khoảng 146 giây;
  không tăng 64.000 input/8 tool/240 giây. Room `9439be16-b235-4ad2-9e88-d0e5625e8741`.
- [x] Chạy đúng **1 lượt nhóm** sau bản sửa dự trữ bước worker cuối cùng:
  `post-worker-review-group-one-v3`. Root hoàn tất, 3/3 task có kết quả lưu,
  ba worker chồng lấp và ba phản hồi thành viên riêng trước event terminal.
  Dùng **45.350 input / 3.000 output token**, **6/8 tool call**, 14 bước,
  khoảng **118 giây**; giữ Auto, 64.000 input/10.000 output/240 giây, không gửi lại.
  Một lượt người dùng này phát sinh 14 lần gọi provider theo usage, không phải chỉ một lần gọi AI.
  Room `1e8bf3db-2ba0-4120-9604-de999c3a1159`, run `41055c8b-e5f4-4a73-9315-2d0732f05b15`.
- [x] Kiểm tra riêng **QA** trong lượt mới: trả lời mức phạt và tiền tệ chưa
  quyết định, không tự gán mặc định; có citation, trạng thái nguồn `supported`,
  không còn gap. Requirements trả đúng giới hạn 3 phiếu/14 ngày. Bản raw v2
  vẫn giữ QA `partial`; không sửa lịch sử thành đạt.
- [ ] Đủ nội dung **cả ba** câu trả lời thành viên: chưa đạt. DataDesigner nói
  đúng Loan → Copy và Reservation → Book nhưng bỏ sót quan hệ Reader; trưởng nhóm
  cũng thiếu chi tiết này. Đoạn bảng được trích chỉ là một phần, không chứa các dòng
  `reader_id`. `source_policy=supported` xác nhận các claim đã nói, không chứng minh
  đã trả lời đủ yêu cầu. Đây là lỗi thiếu nội dung quan sát được, không phải lỗi
  hết token/quota trong lượt này; chưa đủ bằng chứng quy nguyên nhân cho tokenizer.
- [x] Lưu audit từng peer riêng `peer_audit_v1.json`: kiểm task owner, nguồn,
  citation, nội dung task, thứ tự phản hồi và trần ngân sách. Audit tổng **không đạt**
  do thiếu Reader, dù screen kỹ thuật của bộ chạy đạt. Không sửa rubric để lấy PASS,
  không tính ca này thành nghiệm thu mọi flow hay số liệu đối sánh năm mô hình.

Lần chạy trước `post-error-boundary-2turns-v1` có sai phạm phạm vi do bộ chạy
lấy tích chéo case/surface: gửi 3 thay vì 2 turn. Giữ nguyên Agent đạt,
nhóm G01 timeout và nhóm G11 đã Stop; máy chủ xác nhận hủy root và bốn child,
session kiểm thử đã thu hồi. Không tính hai nhóm đó thành đạt hoặc xóa lịch sử.
Bộ chạy `post_boundary_live_two_v1.py` hiện khóa từng cặp, chống replay và có
chế độ `--group-only`; các kiểm tra admission nằm trong 67 ca ở trên.

Bằng chứng ngoài source: `collected/final-core/product-boundary-followup-v1.json`,
cùng raw `post-error-boundary-2turns-v1/live.json` và
`post-boundary-group-one-v2/live.json` trong kho `TheDocAI_Experiments_2026_11_27`.
Lượt mới và audit nằm tại `collected/final-core/post-worker-review-group-one-v3/`:
`live.json`, `peer_audit_v1.json` và `followup_receipt_v1.json`; raw cũ giữ nguyên.
Hai suite biên lỗi/dự trữ bước được chạy lại **14/14** trong lượt này; các tổng
67/67 và 4/4 ở trên là bằng chứng đã chạy trước đó, không phải vừa chạy lại toàn bộ.
Thêm **9/9** kiểm tra bộ audit đạt: nhận đúng QA thiếu nội dung ở v2 và Reader bị
bỏ sót ở v3; từ chối sai owner/citation, mất phản hồi, vượt ngân sách hoặc sai phạm
vi. Positive control chỉ là fixture trong bộ nhớ, không thay câu trả lời thật.
Tổng kiểm tra offline của lượt này **23/23**, không phải 23 ca AI đạt.
Auto thực dùng cả Gemini và Sonnet: đây là kiểm tra sản phẩm, không phải đối sánh
cố định model. Không thay điểm, dự đoán, workbook hoặc verdict benchmark cũ.

> Chốt source 26/11/2026: test/script/dataset và receipt lịch sử đã chuyển ra
> kho lưu ngoài repo theo yêu cầu người dùng. Kết quả, lỗi và giới hạn bên dưới
> giữ nguyên; không xem đường dẫn test cũ là file còn chạy trong source hiện tại.
> [Biên bản dọn và danh sách từng file](../../cleanup/CLEANUP_2026_11_26.md).

**Điều hướng:** [Tài liệu hiện hành](../../README.md) ·
[Plan xây Chat mới](../../IMPLEMENTATION_PLAN.md) ·
[Thiết kế tích hợp](../../cleanup/ARCHIVE.md#archived-6ebdb5a5337654f3).

**Ngày lập:** 24/10/2026. **Bản:** 1.3, cập nhật tiêu chí Chat thống nhất ngày 02/11; giữ 644 mã và lịch sử các lượt trước.

## Chốt Trọng Tâm Nộp26/11

### Chiến Dịch Workspace Demo Mở Rộng26/11

Đây là đợt mới, giữ nguyên644 mã và receipt lịch sử. Chi tiết:
[kế hoạch demo](../../demo/KE_HOACH_DEMO_BAO_VE_THEDOCAI_2026_11_26.md),
[review/link UI từng ca](../../demo/KET_QUA_KIEM_THU_WORKSPACE_DEMO_2026_11_26.md).

- [x] Chạy36 ca v5 trên bốn surface với nguồn chuẩn8/8, bốn Agent và skill Markdown chỉ chứa phương pháp. Screen22/36; review nội dung14 PASS/12 PARTIAL/5 FAIL/5 ERROR. Không biến screen thành chất lượng AI.
- [x] Theo đồng ý của người dùng, default tool call4→8; giữ32.000 input,10.000 output,240s, model và ACL. Idle guard trước restart ghi0 run/job/wait và6 worker idle; `context-idle-demo-tools8-before-20261126-v1.json`.
- [x] Giữ riêng v6 hai lượt/v7 năm lượt. V7 G01/G02 nhóm có task completed/result thật và lead chốt đúng chính sách/bảng phần chưa quyết định. Cấu hình có snapshot trước/sau, không seed gold vào prompt/evidence.
- [x] Browser chỉ đọc mở Chat/Agent/nhóm đúng answer đã lưu, tab task có3 phân công, không spinner terminal; receipt `demo-campaign-browser-20261126-v2/receipt.json`. Đây không phải chứng nhận3/3 task thành công.
- [x] Đổi tên10 hội thoại Agent kiểm thử còn tên mặc định thành “Kiểm chứng Gxx - Agent”; giữ lịch sử, owner/scope và kết quả cũ.
- [x] Sửa task-board projection: public-run:v1 outcome budget_handoff là deferred, không phải goal đã trả kết quả. Giữ task hoàn tất, freeze unfinished, Stop/failure ưu tiên. FE30/30 task unit, toàn FE231/231, typecheck/lint/build đạt. Package `local-fe-package-demo_task_status_20261126.json`; browser sau rollout `demo-campaign-browser-20261126-v5-task-status/receipt.json`:10 assertion,6 view, không overflow, đúng thread Sổ tay. Smoke15/15: `fe/test-results/deployment-2026-11-26T07-28-29.169Z.json`.
- [ ] Chưa chốt đủ ba thành viên: G11 có3 attempt chồng lấp nhưng không đủ committed results trong32k; G09 còn quota/deferred. G04 v7 hết ngân sách kiểm chứng. Không tăng token hoặc giả PASS.
- [ ] Chưa chốt mọi câu trả lời: G10 Chat lệch mục tiêu, một số ảnh thiếu citation lưu, nhiều câu thêm hướng dẫn dư; upstream429/503 không được tính PASS. Review ghi riêng PARTIAL/ERROR.
- [x] Hồi quy mở rộng v8 chốt **1.336 PASS,4 skip**, không fail/error, source hash trước/sau giống nhau; `demo_actor_notes_20261126_v8/receipt.json` trong `final_verification_campaign/`. Giữ raw v6 80 PASS/5 FAIL và v7 876 PASS/5 FAIL/5 ERROR do fixture/PYTHONPATH/DB rỗng. Seed và cleanup chỉ DB test, không dùng DB sản phẩm.
- [x] Sửa intent “không cần đọc học liệu” và disclaimer “chưa kiểm chứng theo tài liệu”:4/4 đỏ trước sửa; giữ source_only, hóa đơn/hợp đồng và yêu cầu nguồn khác. Sau sửa **171/171**,0 skip, gồm cả bốn migration riêng: `demo_intent_fix_20261126_v11/receipt.json`. Không cộng với suite v8; raw v9 có2 lỗi import Alembic môi trường, v10 bị gián đoạn reload nên không cộng số.
- [x] Tổng46 lượt model thật ở các phiên riêng; case index giữ verdict/answer/room/thread và regression receipts. Nhãn phòng V5..V9 không đụng hội thoại cá nhân; snapshot public task journal v9 lấy SQL READ ONLY đúng owner/workspace, không private history. Các phiên đánh giá đều thu hồi; guard cuối0 run/job/wait,6 worker idle: `context-idle-demo-campaign-final-20261126-v1.json`.
- [ ] V8 control tư vấn chung:3 task completed kỹ thuật nhưng trả lời từ chối sai, không PASS. Sau sửa ở v9 có2/3 rồi3/3 public task results đúng ý định, nhưng hai root còn ERROR/không answer công bố. Không dùng task completed hoặc public journal thay nghiệm thu root/follow-up; không đổi quota/model/budget.
- [ ] Không nhận36 prompt là kiểm hết189 note/314 nhánh PUML, hoặc644 acceptance. Stop/Edit/recovery/approval/ACL cần receipt regression độc lập.

### Lượt Bàn Giao Cuối26/11

- [x] Đã sao lưu DOCX gốc, source dirty và PostgreSQL ra thư mục riêng ngoài repo; dump SHA256 `21DB4A3CB5C41B5F48EB45A3C0ED24203999ECDB272690E2BD96D813667C7B70`.
- [x] Restore thật dump vào `submission_restore_verify_20261126`: 79 bảng public, 282 user, 176 document. Không phải xác nhận restore MinIO/Neo4j.
- [x] Sửa phân biệt literal hội thoại với claim nguồn; ràng buộc current request/history đúng scope, kiểm lại context, không dùng literal làm evidence. Hồi quy **85/85**, `submission-literal-final-20261126-v1.xml`.
- [x] Sửa repair citation ảnh: claim được Critic hỗ trợ nhưng marker đứng ở footer được yêu cầu model viết draft mới có marker đúng rồi kiểm lại, không tự cấp quyền công bố. Sửa tránh đọc nguồn lặp cho hướng dẫn bước tiếp theo Việt/Anh. Hồi quy **137/137**, `submission-final-repair-regression-20261126-v1.xml`; giữ hai receipt trước sửa/fixture còn fail để truy vết, không nhận là ca mới PASS.
- [x] Bổ sung định tuyến yêu cầu tường minh “ra quyết định học tập cá nhân” Việt/không dấu; giải thích kiến trúc chung không tự được hiểu là yêu cầu quyết định. Bộ liên quan **47/47**, `submission-explicit-learning-route-20261126-v1.xml`.
- [x] Hồi quy Chat/actor/context/evidence/Notebook cuối: **425 đạt, 4 skip**, không fail/error; `submission-final-surface-20261126-v1.xml`. Bốn skip yêu cầu DB migration riêng; không tính là PASS migration.
- [x] FE chạy lại: **229/229**, typecheck/lint/build đạt. Build còn cảnh báo kích thước chunk, không phải build failure. Smoke triển khai **15/15**, `fe/test-results/deployment-2026-11-25T20-14-18.374Z.json`.
- [x] Serving sau nạp literal: **53/53**, `ai-execution-serving-submission-final-literal-20261126.json`; đây là metadata/auth/task/telemetry, không là AI quality.
- [x] Serving chốt sau sửa policy/repair: **53/53**, `ai-execution-serving-submission-final-handoff-20261126.json`, có hash learner policy; session tạm thu hồi và protected data không đổi. API không chạy model trong probe này.
- [x] Dọn mềm 141 hội thoại QA và 12 Agent QA trong hai scope đã audit; `final-cleanup-qa-20261126.json` xác nhận danh mục tài liệu không đổi. Không xóa workspace hoặc học liệu cá nhân.
- [x] Archive V2/V3/V4 DOCX+PDF ra backup riêng, giữ hash; 94.234.581 bytes. Không xóa V5/V6 còn phục vụ lịch sử/renderer.
- [x] Soạn hướng dẫn học có 18 chương, 60 câu hỏi, bốn trace; xuất Word/PDF với phụ lục **180 API, 70 payload schema**. Đây là danh mục OpenAPI, không nhận đã gọi tất cả endpoint.
- [x] Báo cáo cuối kỳ chốt **67 trang, 39 bảng**, tám chương, bảy ảnh UI thật và sáu sơ đồ in rút gọn có chữ trên9pt. Word đã cập nhật mục lục/danh mục; PDF không có lỗi field, trang thân bài gần trắng hoặc chữ vượt trang. Đã thay đúng DOCX/PDF gốc bằng bản verified, giữ backup gốc và ghi publication hash ở report_manifest.
- [x] Demo chính theo chủ `huhuhu` (`52300065@student.tdtu.edu.vn`), workspace riêng `08aa4504-b4e0-467a-929b-3984960a3098`: đủ 8 nguồn READY_ENRICHED, 4 Agent revision 2, nhóm, Sổ tay, mục tiêu và bài tự luyện chưa làm. Không seed điểm/mastery.
- [x] Demo mới v3 đạt **6/7**: Chat nguồn, follow-up mã, Agent ảnh VIOLET-17/COPY-DEMO-03, hai lượt team với task/result mới thật và Sổ tay. Ca quyết định trả partial có kiểm chứng nhưng không có typed decision; không gọi v3 là 7/7. `final-demo-live-huhuhu-20261126-v3.json`.
- [x] Chạy riêng ca quyết định trong room mới, không mang yêu cầu nhắc mã từ Chat trước: **1/1**, `final-demo-live-huhuhu-20261126-v4-decision-isolated.json`. AUTO → multi_agent → typed diagnostic_quiz 5 phút, profile_confidence 0.0; không thay guard, model hoặc budget. Đây là lần chạy sau khi tách điều kiện context, không sửa verdict v3 và không cộng thành một lượt 7/7.
- [x] Xuất 3 tệp thật từ answer đã lưu (Chat DOCX, Agent DOCX, Notebook PDF), GET tải về HTTP200 và kiểm magic bytes; `final-demo-workspace-huhuhu-20261126.json` có download_checks.
- [x] Chụp 7 màn hình FE đang phục vụ đúng workspace mới, gồm task board có phân công/kết quả và quyết định diagnostic. `docs/reports/final/assets/screenshots_manifest.json` ghi hash, không xuất token.
- [x] Smoke bàn giao chạy lại **15/15**, `fe/test-results/deployment-2026-11-25T21-05-15.097Z.json`; Compose config hợp lệ và cả 13 service đang healthy. Guard cuối ghi 0 run/job/wait, 6 worker idle; không khởi chạy thêm tính năng.
- [ ] Không nhận toàn bộ live lịch sử đạt: vẫn giữ HTTP401/quota/provider, input-budget handoff, ký tự Vision đọc sai và các lần typed decision không công bố. Tài khoản thehoang là lịch sử, không còn demo chính. Chưa nghiệm thu toàn bộ 644 ca hoặc mọi nội dung đa phương thức.

Tài liệu bàn giao chuẩn ở `docs/final/`, báo cáo ở `docs/reports/final/`, demo ở
`docs/demo/`; 644 ID gốc bên dưới và trạng thái chưa nghiệm thu vẫn được giữ.

Theo yêu cầu26/11, dừng phát triển tính năng; **được sửa lỗi tái hiện trong test**
cho đề tài “Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu
đa phương thức và ra quyết định học tập cá nhân”. Không đưa web, extensions,
Research UI, proposal UI hoặc setup Hành trình trở lại phạm vi.

Ưu tiên: Chat có nguồn/follow-up → Agent loop có grant/budget/context riêng →
nhóm phân công/claim/song song/kết quả thật → evidence text/table/image/locator
đa phương thức → quyết định cá nhân dựa trên quan sát học tập hợp lệ, không bịa mastery.
Các ca644/ARCH/CAP hiện có giữ nguyên; không lập plan thay thế hoặc dùng tổng
unit như số acceptance case. Lỗi upstream/model phải ghi khác lỗi mã nguồn.

**Khôi phục baseline:** sau merge `bf4014d`, thay đổi25/11 được GitHub Desktop
cất trong stash `0f8ac02bdf452d0c642a9c94cd92fd243eb8edff`, không phải đã mất.
Đã apply (không pop/drop), giữ các cập nhật CV vừa merge, không conflict.
Build FE sau khôi phục có127 file và bundle SHA
`1971225c393ff3a1137f69c05fdc3f5382195975900db2af614906022676637d` trùng
receipt3.46 đang phục vụ; byte source SHA đổi do EOL Git nhưng FE source diff với
stash bằng0. Không đổi UI, không build/nạp image mới hoặc migration trong bước này.

- [x] Tái hiện trước sửa: Vision/member gọi coordinator FAIL, Stop/membership2 PASS; `submission-core-before-20261126-v1.xml` (source trước khôi phục, chỉ làm bằng chứng lỗi, không nghiệm thu3.43).
- [x] Sửa root cleanup: sau khi đóng worker và ghi terminal child, bỏ child khỏi tập đang mở; không để tiến trình đã dừng còn trạng thái active trong bộ nhớ.
- [x] Sửa coordinator peer claim: chỉ nhận task legacy gọi đích danh từ member được user chọn; task queue/unassigned và claim sai actor vẫn từ chối. Không mở grant hoặc tăng budget.
- [x] Hồi quy sau sửa trên DB/Redis/storage QA: **71/71**,0 skip, `server/evaluation/results/submission-team-vision-fix-20261126-v1.xml`. Gồm Vision25, SQLtask30 (thêm3 ca từ chối), scheduler16; không đổi assertion cũ để xanh.
- [x] FE unit **229/229** và build đạt; UI Chat/controller **21/21**, `fe/test-results/workspace-2026-11-25T17-21-08.144Z/result.json` (UTC; ngày26/11 tại Asia/Bangkok). Không gọi model trong browser doubles.
- [x] Hồi quy trọng tâm mở rộng **436/436**,0 skip: `server/evaluation/results/submission-core-regression-20261126-v1.xml`. Chat workflow/router, independent/parallel/context/grants, evidence/Critic/source constraints, native multimodal locators/index/hydration và public contract. Thêm assertion Cancel không còn open child/active actor; model/retriever doubles, không nhận là chất lượng model thật.
- [x] Quyết định cá nhân/điểm/tiến độ/Journey/source workflow **150/150**,0 skip: `server/evaluation/results/submission-learning-regression-20261126-v1.xml`. Thêm20 ca lỗi điểm legacy/identity/hash; kiểm cả DB scoped mastery/idempotency/approval và policy/benchmark boundary. Đây là kiểm đúng thuật toán/ràng buộc, không chứng minh learning gains hay quality giáo dục qua người học thật.
- [x] Sửa3 lỗi learner: bỏ legacy attempt sai kiểu/điểm/thời gian/trợ giúp trước khi sinh signal; objective ID kiểm nghĩa qua lịch sử, không đổi nội dung mà thừa kế progress; review counters không làm đổi hash nội dung flashcard. Không backfill/xóa dữ liệu hoặc tự sửa điểm cũ. Resource hash legacy chỉ chuyển khi còn khớp nguyên nội dung/trạng thái đã xác thực.
- [x] FE typecheck/lint/build đạt, unit229; UI nhóm/file/task board **86/86**, `fe/test-results/workspace-2026-11-25T17-22-02.682Z/result.json`.
- [x] Ingestion đa phương thức **100/100**, `server/evaluation/results/submission-multimodal-ingestion-20261126-v1.xml`: PDF/Office/image, nhánh OCR/ASR, chunk/layout/index/provenance. Fixture/doubles; không nhận là độ chính xác OCR/ASR trên bộ dữ liệu thật. Một cảnh báo deprecation FAISS/NumPy không làm fail test.
- [x] Guard trước nạp:0 run/job/wait,6 worker đều idle; chỉ restart API và worker Agentic. Serving smoke **15/15**, `fe/test-results/deployment-2026-11-25T17-30-00.048Z.json`; API/auth/history/task/wait **53/53**, `server/evaluation/results/ai-execution-serving-submission-core-20261126-v1.json`. Task fixture legacy không thay bằng chứng SQL task live.
- [x] Chạy mới8 lượt model thật: **6 PASS,2 FAIL**, `server/evaluation/results/submission-live-four-surfaces-20261126-v1.json`. Chat/Agent riêng/Sổ tay đều2/2. Hai lượt nhóm lỗi `MAX_INPUT_TOKENS`, không phải quota; giữ raw receipt, không tăng32k/model/grants. Dữ liệu bảo vệ không đổi, session QA thu hồi,0 active run.
- [x] Sửa footprint prompt/lease: JSON compact không mất trường, chỉ mang hướng dẫn công cụ đúng scope; giữ BASE/answer standard, quyền, schema và review. Prompt QA tĩnh giảm lead4607→3581, member3771→2893 token ước lượng (không nhận là số token provider). Chênh lệch provider thay reservation đúng một lần, chỉ nhận capacity còn trống và giữ dự phòng xuất bản; usage/cost thực đã phát sinh vẫn ghi dù bị chặn.
- [x] Hồi quy sửa nhóm **92/92**,0 skip, `server/evaluation/results/submission-group-budget-regression-20261126-v2.xml`: thêm ca hai worker chạy nhiều hành động, provider usage vượt estimate, thiếu capacity vẫn fail closed, metric/cost khi overspend. 3/5/7 worker thực sự gặp barrier đồng thời khi đủ32k;7 worker bị từ chối khi chỉ16k. Fixture cũ giả định7 luôn không đủ32k không còn đúng sau compact, đã thay bằng cả positive/negative budget cases, không bỏ kiểm giới hạn. Raw v1 giữ149 PASS/2 lỗi fixture (default16k/assert32k, kỳ vọng từ chối7), các ca Vision/SQL/approval/recovery còn lại đã đạt trong v1.
- [x] Evidence/context/registry/source constraints/native multimodal sau sửa prompt **257/257**,0 skip: `server/evaluation/results/submission-evidence-post-budget-20261126-v1.xml`.
- [ ] Bốn surface live sau compact đạt hết: **4 PASS/4 FAIL**, `server/evaluation/results/submission-live-four-surfaces-20261126-v2.json`. Notebook2/2, Chat nguồn và Agent follow-up đạt; hai lượt nhóm bị `QuotaExceededException` ngay lần gọi đầu, chưa chạy đến task/lease. Chat follow-up và Agent nguồn bị policy bỏ phần mã hội thoại chưa có nguồn, không phải provider outage. Không tăng budget/model/grants hoặc đổi rubric để hợp thức hóa. Lỗi phân biệt literal conversation reference với factual source claim vẫn mở; không bỏ Critic hoặc dùng user text làm bằng chứng học liệu để chạy xanh.
- [x] Quyết định học tập cá nhân model thật **2/2**, `server/evaluation/results/submission-decision-live-20261126-v2.json`: Chat auto → multi_agent → typed decision, existing profile/evidence, đề xuất diagnostic5 phút do dữ liệu chưa đủ tin cậy, không bịa mastery. Hash goal/observation/mastery/học liệu/Agent/memory không đổi;0 active run, auth QA thu hồi. Raw v1 là lỗi harness ép `execution_mode=rag`, không phải thiếu engine sản phẩm; đã sửa riêng harness cho ca quyết định dùng `auto` như UI, không đổi router.
- [ ] Vision model thật đạt toàn bộ: **1 PASS/1 FAIL**, `server/evaluation/results/submission-vision-live-20261126-v1.json`. Agent riêng đọc đúng `QA 42`/màu xanh; nhóm đọc `OA 42`, dù pipeline/image provenance/review/save/model đúng. Đây là lỗi chất lượng đọc ký tự của model, không thay gold/ảnh hoặc bịa quan sát để đổi verdict. Không suy từ25 unit Vision hoặc ingestion fixtures thành độ chính xác OCR thực tế.
- [x] Sửa queued Critic không được gia hạn lease tại điểm tiêu thụ input chung của worker, gồm cả reconciliation actual usage. Callback chỉ cấp capacity còn trống trong root, không đụng reservation worker khác, giữ phần xuất bản của lead; tháo callback khi worker kết thúc. Hồi quy **83/83**, `server/evaluation/results/submission-critic-lease-regression-20261126-v1.xml`, gồm ca đọc nguồn → loop → Critic thực sự tiêu thêm3000 token fixture ngoài lease cũ, giữ citation đúng tài liệu; thiếu capacity vẫn chặn trước provider. Không tăng32k/step/tool/model. Một số precheck riêng của legacy/Vision/assistance vẫn có thể từ chối trước điểm tiêu thụ chung; không nhận là mọi tool path đều được gia hạn.
- [x] Team live sau sửa reviewer lease: **2 ca trọng tâm PASS**, `server/evaluation/results/submission-team-live-20261126-v2.json`: đọc nguồn rồi lead chốt phần chưa xác minh; hai thành viên tiếp nối, người sau thấy public result người trước, lead nhận đủ cả hai rồi tổng hợp. Tổng input theo metrics actor/peer lần lượt30044 và27891, dưới32k. Giữ nguyên model/grants/rubric. Raw v1 vẫn0/3, không xóa.
- [x] Đối chiếu SQL read-only trên đúng owner/workspace từ receipt v2: root `f757f09e-13f2-4e77-9831-7bb6f4f50c5a` có1 task/1 attempt; root `4aa54a9b-c8c8-44af-9336-666246115fc3` có2 task/2 attempt. Tất cả completed, đủ result event/exchange, actor riêng, không active claim; không phải fixture `legacy_json` của serving probe. Kiểm DB26/11, không sửa dữ liệu.
- [ ] Toàn bộ3 ca team live v2 đạt: hiện **2 PASS/1 FAIL**; ca nguồn yếu cuối bị `ProviderException`, không phải `MAX_INPUT_TOKENS` hay lease Critic. Không retry tự động hoặc chuyển model; QA session thu hồi,0 active run.
- [x] Serving cuối sau nạp: **53/53**, `server/evaluation/results/ai-execution-serving-submission-final-20261126-v1.json` (kèm SHA các file budget/learner đã sửa); smoke **15/15**, `fe/test-results/deployment-2026-11-25T18-08-25.732Z.json`. Helper QA đã dừng, không dừng container `deeptutor-review-20261101`; API/worker/frontend healthy, không đổi image FE hoặc migration. File test giữ644 ID,7 kiểm cấu trúc đạt; không commit/push.

**Kết luận lịch sử trước lượt bàn giao cuối ở đầu file:** đã sửa và kiểm các lỗi kỹ thuật core tái hiện nêu trên, có
bằng chứng live cho Chat/Agent/Sổ tay, hai flow team và decision. **Chưa nhận toàn
644 case hoặc chất lượng model đạt100%**: còn lỗi policy với literal mã hội thoại,
đọc nhầm ký tự ảnh và các lần upstream quota/provider. Không bỏ kiểm chứng,
đổi gold, tăng ngân sách hoặc bổ sung tính năng để che các ca chưa đạt. Audio/video
model quality, fault injection live, stress/long-context và learning gains chưa
được nghiệm thu trong đợt nộp trọng tâm này.

Kết quả25/11 dưới đây giữ nguyên như lịch sử; không lấy raw FAIL cũ làm trạng
thái cuối sau sửa, cũng không xóa hoặc đổi receipt cũ. Các tick “đã sửa” không
thay cho nghiệm thu live/model hoặc chất lượng học tập thực nghiệm.

## Nghiệm Thu Hiện Hành25/11 — Freeze3.46

Đây là **file kiểm chứng toàn dự án hiện có**, không mở campaign/plan thay thế.
Người dùng đã dừng đầu tư phát triển: chỉ sửa test/tài liệu; lỗi sản phẩm được
ghi nhận để người dùng quyết định, không tự sửa UI/API/runtime. File
[MANUAL_CHAT_TEST_PLAN](../../MANUAL_CHAT_TEST_PLAN.md) chỉ bổ trợ flow Chat.

Baseline: FE3.46, backend/schema3.43; image FE
`sha256:5c2ed4bbedfb24a1f71c88950412453ebec18301556c47d73aab6c7d5eb18f94`,
source SHA `e19c3de9648ae07da4f3b69e89d436fbebf15a02ac5f3da284eb8f5d914d89c7`.
Không thay 644 ID/tick/verdict lịch sử. Các tick dưới đây chỉ xác nhận phạm vi
kỹ thuật ghi rõ, không biến số unit/assertion thành số case nghiệm thu644.
PASS cần receipt; PARTIAL/NOT RUN/N/A và lỗi harness phải phân biệt với lỗi sản phẩm.

### Phạm Vi Kiến Trúc Và Flow

| Mã hiện có | Flow hiện hành phải kiểm | Điều kiện âm phải giữ |
| --- | --- | --- |
| ARCH26-01..04, CAP26-T01..24 | Chat mặc định: Send → bounded workflow/DAG → context/retrieval → provider/review/citation → commit → SSE/history → Edit/F5/follow-up. Không gọi đây là general Agent loop | Double submit, disconnect không POST lại, Edit lỗi giữ nhánh cũ, Stop/late callback, ACL và source scope |
| ARCH26-01..04, CLOSE26-07 | Agent riêng: profile/model/grant/private context → vòng lặp công cụ hữu hạn → evidence → atomic delivery → follow-up/memory/files. Profile độc lập không phải ephemeral subagent | Không lộ chỉ dẫn/memory riêng; tool thiếu grant, budget cạn, Stop, duplicate publication, actor/session khác |
| ARCH26-09/11, TTS26, CLOSE26-07 | Nhóm: lead → shared tasks → claim theo thành viên/budget/dependencies → các teammate có loop/context riêng → peer messages → task result commit → lead tổng hợp → Tasks/F5/follow-up | Không hardcode hai worker; không kết thúc khi task chưa xong; result_ready chưa completed; một active claim; lỗi dependency không làm hỏng task độc lập; Stop/revoke không có kết quả muộn |
| NOTELOCK24, CLOSE26-08, UI24-03 | Sổ tay: page/selection/source/image → thread → adapter context/Vision → reviewed answer → commit → Chèn có xác nhận/Xuất → lưu draft/promote/reopen/neo đoạn. Adapter request-bound, không autonomous delegation | Page/thread/workspace/session fences; không tự chèn; thay trang phải xác nhận; anchor đúng UUID/đoạn; không dùng ConversationChat thay adapter |
| ARCH26-F01, FILE26, CAP26-T19..28 | Tạo/tải đủ DOCX/PPTX/PDF/XLSX/CSV/JSON/TXT/MD theo registry hiện hành; native bytes, filename/title, provenance, agent/room/thread scope, preview và quay về nguồn | Payload/grant/nguồn đổi trước duyệt; owner khác; unknown write không replay; export không được hợp thức hóa câu trả lời sai |
| ARCH26-F03, ACTAPR26, AWAIT26 | Duyệt/làm rõ/explicit recovery → frozen payload/hash/revision/nonce → một claim → cùng root/actor/budget → commit | Reject chặn đổi payload/peer bypass; TTL/Stop/branch/revoke; không replay side effect không rõ kết quả; giữ completed task |
| CLOSE26-11 | Hành trình học chỉ GET lộ trình/tiến độ/phiên đã lưu → mở bài học gốc. Thiết lập mục tiêu/luyện tập gốc là flow khác | Không auto-create/setup/approve/start/submit từ tab; sai goal/lỗi refresh không lộ cache; không tự suy điểm/mastery |
| ARCH26-F02, CLOSE26-09 | Standalone Research UI đã bỏ3.45; API/report cũ kiểm compatibility. Research DAG nội bộ của Chat vẫn kiểm; không bật web | Không import/mount/query panel cũ; URL cũ giữ tham số khác; không xóa dữ liệu/report |

**N/A theo quyết định người dùng, không phải PASS implementation:** proposal UI
Sổ tay bỏ3.44 (giữ API/data); setup Hành trình bỏ3.46; web search và mục6
(CLOSE26-13: extensions/MCP/cron/channels/browser sync). Không dùng mô tả cũ
bên dưới làm lý do khôi phục những phần này. Neo là đoạn trích có receipt,
không tuyên bố đã lưu toàn bộ cây BlockNote.

### Kết Quả Kỹ Thuật25/11

Các browser dưới đây dùng component/source thật và API/SSE doubles tường minh;
không gọi model thật hoặc ghi nghiệp vụ. Serving smoke kiểm gói đang chạy5173.

- [x] Frontend unit: `npm test`, **229/229**, không fail/skip (terminal25/11).
- [x] Serving deployment: **15/15**, lần đầu `fe/test-results/deployment-2026-11-25T15-50-42.313Z.json`, kiểm cuối vẫn15/15 tại `fe/test-results/deployment-2026-11-25T16-21-41.588Z.json`; không rebuild/restart sản phẩm.
- [x] Serving auth/diagnostics/run/task/wait/decision/history contract: **53/53**, `server/evaluation/results/ai-execution-serving-freeze-architecture-20261125-v2.json`. Session tạm thu hồi, dữ liệu bảo vệ không đổi. Task fixture có `storage=legacy_json`, không nhận là SQL teammate execution live. Raw v1 có51/53: chọn room mới failed chỉ có USER, không có answer để kiểm history; v2 chọn root completed có correlated assistant và giữ nguyên53 assertion, không đổi runtime.
- [x] Main Chat/controller/Edit/reconnect/nonce/320–1440px: **21/21**, `fe/test-results/workspace-2026-11-25T15-50-46.481Z/result.json`.
- [x] Notebook/thread/source/image/model/16 Study actions/3 icon actions/Stop/CAS/UI proposal vắng: **72/72**, `fe/test-results/notebook-assistant-2026-11-25T15-51-13.046Z/result.json`.
- [x] Agent/nhóm/config/task board/files/provenance/320–1440px: **86/86**, `fe/test-results/workspace-2026-11-25T15-51-34.065Z/result.json`. UI doubles không chứng minh concurrency runtime.
- [x] Duyệt/làm rõ/file/recovery/session/nonce: **29/29**, `fe/test-results/actor-wait-2026-11-25T15-58-37.079Z/result.json`. Sửa duy nhất harness lấy đúng Vite auth URL; giữ nguyên assertions. Raw setup failure0assertion `actor-wait-2026-11-25T15-51-24.644Z` vẫn giữ, không coi là lỗi sản phẩm.
- [x] Journey GET-only/Research UI vắng **21/21** và hồ sơ **41/41**, chạy mới: `fe/test-results/workspace-2026-11-25T16-15-11.012Z/result.json`, `fe/test-results/workspace-2026-11-25T16-16-16.485Z/result.json`.
- [x] Trang Sổ tay/editor/promotion/selection/insert/no proposal/import/delete đúng scope **63/63**: `fe/test-results/workspace-2026-11-25T16-14-03.753Z/result.json`.
- [x] Một thông báo dừng/Retry tường minh/queued-waiting không gửi lại,320–1440px **16/16**: `fe/test-results/chat-turn-notice-2026-11-25T16-15-36.250Z/result.json`.
- [x] Chat nổi/controller Send/Stop/ACK/cursor/reconnect/admission/nonce **15/15**: `fe/test-results/chat-stop-2026-11-25T16-17-51.412Z/result.json`. Raw `chat-stop-2026-11-25T16-15-23.092Z` chạy qua10 assertion rồi lỗi AuthContext của harness; sửa import Vite giống ActorWait, không đổi sản phẩm/tiêu chí.
- [ ] Toàn runtime/API/SQL core đạt: hiện **320 PASS, 1 FAIL**, `server/evaluation/results/freeze-architecture-core-20261125-v1.xml`, DB `agent_review_20261110_01`, Redis14/storage riêng. Các phần đạt cụ thể ở bảng dưới; chưa tích toàn suite.
- [ ] Toàn model thật đạt: đã chạy **8 lượt**, hai lượt mỗi Chat/Agent/nhóm/Sổ tay, **2 PASS, 6 FAIL**, `server/evaluation/results/freeze-live-four-surfaces-20261125-v1.json`. Không đổi model/grants/profile; không tự retry/cleanup. Session QA thu hồi,0 active run; hash học liệu/versions/Agent/skills/memory giữ nguyên.
- [ ] Bốn flow live đều đạt: chưa đạt do các lỗi bên dưới; không dùng kết quả doubles thay thế.
- [ ] Live fault/ACL/Stop/recovery/tải8 định dạng: chỉ thao tác tài nguyên QA được phép; không fault-inject hoặc phá dữ liệu người dùng.

Các gate ARCH/CLOSE tổng hợp vẫn mở nếu còn điều kiện chưa kiểm. Những dòng
BLOCKED_IMPL23–24/11 bên dưới là snapshot lịch sử, không tự thay verdict hoặc
được dùng kết luận source3.46 chưa triển khai.

### Điều Kiện Đã Kiểm Đúng — Không Đóng Gate Tổng Hợp

Các module core sau cùng receipt `freeze-architecture-core-20261125-v1.xml`;
PostgreSQL/API/runtime thật, provider/retriever doubles tường minh. Số trong
ngoặc là số pytest case sau parameterization, không cộng thành644 acceptance ID.

- [x] Chat router/typed contract/budget (15), bounded DAG và transaction/lifecycle (49): `test_contracts_router_budget.py`, `test_workflow_integration.py`.
- [x] Agent snapshot/identity/model/owner/revoke, invalid target không lưu turn (23): `test_direct_agent_dispatch.py`; registry/grant boundaries (19): `test_tool_registry_boundaries.py`.
- [x] Actor nhận việc chạy session riêng, grant/model riêng, citation được kiểm, own history không replay private peer tool transcript, finalizer công bố một lần (36): `test_independent_actors.py`.
- [x] Nhóm không cố định hai worker: các loop thực có barrier chứng minh3 và5 worker cùng vào;7 worker bị từ chối theo budget, không tự tăng32k; tool riêng/peer message/Stop-revoke/citation index (18): `test_parallel_team.py`.
- [x] SQL task/attempt: immutable declaration, hai session claim một task, lease/deadline, correlated public outbox/result cùng commit, rollback/Stop/reconcile/owner-only metadata API (27): `test_team_task_store.py`.
- [x] Group config/member ACL/CAS (38), whiteboard/context không hợp quyền (30), branch/private actor context và redaction (10), public-run projection (38), team collaboration (2): các module cùng tên trong core receipt.
- [ ] Toàn scheduler:15/16 đạt; dependency-ready không chờ unrelated worker, idle exclusive claim, peer wakeup, worker dùng source tool đạt; nhánh Stop cleanup còn failure được ghi riêng. `test_team_scheduler.py`.
- [x] Sổ tay backend **157/157**,0 skip: `server/evaluation/results/freeze-notebook-flows-20261125-v1.xml`. Gồm contract/context/summary/Vision, source/session/ACL, CAS/idempotency/reset, shared read/exclusive write, threads/promotion/anchor races, source review/Journey/legacy proposal API và migration DB thử. Legacy API PASS không phải bật lại UI đã bỏ.
- [x] Typecheck/lint FE và structural parity11 route/16 Study types; retirement31: `fe/test-results/retirement-2026-11-25T16-07-35.267Z.json`. Không nhận structural parity là chất lượng16 output model thật.
- [x] PlantUML `-checkonly -failfast2` trên07 và cả4 surface PUML, exit0; `scripts/test_midterm_acceptance_plan.py` **7/7** xác nhận644 ID giữ nguyên/duy nhất và mapping lịch sử. Cú pháp đúng không chứng minh runtime đạt.
- [x] File approval10/10, Study approval20/20, image generation15/15, workspace tools29/29, reviewed memory11/11, memory recall5/5, native renderer/files84/84, JSON15/15: `server/evaluation/results/freeze-actor-boundaries-20261125-v1.xml`. Đây là DB/provider doubles, không phải tải8 file từ model live.
- [ ] Toàn boundary suite đạt: raw **261 PASS,3 FAIL/264**,0 skip. Hai lỗi import `app` là môi trường subprocess; tái kiểm với `PYTHONPATH=/tmp/agent-review-testdeps:/app` đã PASS cả2. `freeze-boundary-recheck-20261125-v1.xml`:4 PASS (2 recovery/wait +2 Stop/membership),1 FAIL Vision/member→coordinator tái hiện. Không nhận là một lần chạy toàn264 xanh; giữ raw, không sửa product hoặc bỏ assertion.
- [x] Explicit process recovery/clarification qua tiến trình mới: hai ca subprocess trong recheck đã PASS, giữ root/usage/budget, một model delivery; các ca recovery11 và wait36 khác đạt trong boundary v1. Không đồng nghĩa đã kiểm kill/restart serving hoặc replay write không rõ kết quả trên dữ liệu thật.
- [x] Bổ sung ca Vision gọi teammate thường không có grant: **1/1**, `server/evaluation/results/freeze-vision-peer-positive-20261125-v1.xml`. Teammate đúng ID chạy session riêng, không nhận raw ảnh/evidence/grant Vision, caller vẫn finalize với citation ảnh hợp lệ. Giữ nguyên ca gọi coordinator đang FAIL; không thay target trong ca cũ để giấu lỗi.
- [x] Guard serving cuối lượt live:0 active runs/jobs/pending waits,6 workers active/reserved/scheduled đều0 task: `server/evaluation/results/context-idle-freeze-audit-20261125-v1.json`.

### Cách Chạy Lại

Frontend trong `fe/`: `npm test`, `npm run typecheck`, `npm run lint`,
`npm run test:parity`, `npm run test:retirement`; serving package:
`node scripts/deployment-smoke.mjs`. Browser component dùng Vite source5174,
không phải kết quả serving5173: `workspace-browser.mjs --chat-core-only`,
`--group-tasks-only`, `--notebook-only`, `--surface-workflows-only`,
`--learning-profile-only`; các runner `notebook-assistant-browser.mjs`,
`actor-wait-browser.mjs`, `chat-stop-browser.mjs`, `chat-turn-notice-browser.mjs`.

Backend dùng `evaluation/surface_contract_regression.py` với explicit
`TEST_DATABASE_URL` trỏ DB test đã migrate, Redis14, storage tạm và testdeps
có sẵn; không dùng default DB/Redis/storage nghiệp vụ. Danh sách module/case
thật nằm trong ba JUnit freeze, không cần tạo plan khác. Notebook chạy riêng
`--confcutdir=tests/notebook_assistant tests/notebook_assistant`; migration chỉ
trên DB thử có guard. Không cài/tải model hoặc bật tracing exporter trong test.

Live: runner có sẵn `evaluation/huhuhu_workspace_acceptance.py --resume
evaluation/results/huhuhu-workspace-live-20261120-v13.json --live --freeze-core
--output evaluation/results/<receipt-moi>.json` trong backend serving. Runner
chặn owner/workspace/config lệch; không dùng `--delete-old-conversations`.
Giữ model được chọn và receipt FAIL/BLOCKED; chỉ tái kiểm có chủ đích khi dịch
vụ khả dụng, không lặp gửi để che lỗi/quota. Bằng chứng mới không ghi đè file cũ.

Chưa đóng ARCH26-03/06/07/10/12..16 bằng các tick hẹp này: full token accounting,
memory erasure/index restart, quality rubric/paired model,20/100/200/420 lượt,
ảnh thật,16 output chất lượng, concurrent load/chaos/backup restore và tổ hợp
ACL/fault đầy đủ vẫn theo case chi tiết hiện có bên dưới. Không chạy lại
cleanup lịch sử hoặc thử fault trên tài nguyên người dùng để lấp tick.

### Lỗi Và Điều Kiện Chưa Đạt25/11

| Bề mặt/ca | Kết quả thực tế | Bằng chứng để tái kiểm |
| --- | --- | --- |
| Chat follow-up | FAIL: `RAG_GENERATION_FAILED`, lưu câu xin lỗi thay vì trả hai số và mã hội thoại | Room `7b943dde-1e22-4798-aa8e-e43ce0d465be`, message `6cb6f03d-bfa7-4ca9-acb0-64d9caec8206`; lượt nguồn trước đó đạt, message `de08f352-3d0a-4aee-b95d-ac1a32088a91` |
| Agent nguồn | FAIL: `AGENT_ACTOR_EXECUTION_FAILED`, không có assistant mới; follow-up sau đó trả được nhưng không đóng toàn flow | Room `6c99f128-34b2-4943-95dc-9d2f90915ce8`, run `b42e966e-fb43-4deb-955c-853e9d375e32` |
| Nhóm nguồn và follow-up | FAIL cả hai: `AGENT_ACTOR_EXECUTION_FAILED`, chưa chứng minh hai teammate trả task thật trong lần live này | Room `8ab65af0-f9d2-45d1-9fe7-bae2aa392773`, runs `a9f0ad16-7d32-48b1-a639-2742db5a4ed9`, `0aa74aa4-652a-4e0d-b457-3b59de50b4ef` |
| Sổ tay hai lượt | BLOCKED dịch vụ: `MODEL_RATE_LIMITED`, status429, không saved/done. Không suy adapter lỗi hoặc câu trả lời đúng khi chưa có output | Page `draft-7a574a3e-563c-4b45-ba99-5db6b232482b`; model giữ `gemini-3.1-flash-lite` |
| Nhóm Stop/provider double | FAIL assertion cleanup: scheduler.running rỗng nhưng `execution.open_children` còn một UUID sau Stop. Chưa kết luận leak DB/late publication vì assertion sau đó chưa chạy | `test_team_scheduler.py::test_stop_or_scope_change_cancels_queue_workers_without_late_results[stop]`, core JUnit v1; kiểm lại riêng, giữ raw thất bại |
| Nhóm direct-member + Vision | FAIL lặp trong boundary: Beta được chọn gọi Alpha (configured coordinator) bằng `call_agent`; SQL task claim từ chối coordinator, exception thành root failed trước các assertion cách ly ảnh | `test_actor_vision.py::test_group_ungranted_peer_gets_public_contribution_not_image_bytes`; cần phân biệt admission/role contract với Vision leakage. Không có bằng chứng ảnh đã rò rỉ |

Stop/membership focused đạt2/2 trong boundary receipt nhưng core từng fail:
giữ trạng thái **không ổn định/chưa đóng**, không xóa lần fail bằng lần pass.
Recheck focused Stop/membership cũng đạt2/2, không loại trừ race theo lịch chạy.
Hai lỗi subprocess là test environment, đã tái kiểm PASS, không được báo thành
recovery product chưa triển khai. Thêm ca teammate thứ ba không có Vision grant để kiểm đường
đúng vai trò; ca coordinator cũ vẫn giữ nguyên và vẫn phải báo đỏ nếu lỗi.
Ca teammate thường đã PASS, vì vậy lỗi tái hiện hiện tập trung ở đường
direct-member gọi configured coordinator bằng task; chưa có bằng chứng leak ảnh.

Không gộp lỗi Chat/Agent/nhóm vào429 của Sổ tay khi chưa có bằng chứng cùng
nguyên nhân. Không sửa sản phẩm, đổi model/quota hoặc nới assertion để xanh.
Runner hiện có `huhuhu_workspace_acceptance.py --live --freeze-core --resume ...`
đã thêm guard cấm cleanup/in-process/các campaign flag khác và dùng history
revision thật cho lượt Sổ tay thứ hai; chỉ nhận message ID mới, không lấy đáp án
cũ làm bằng chứng cho request lỗi. Raw receipts giữ nguyên để đối chiếu.

### Gate Toàn Plan23/11 — Chuẩn Bị, Chưa Nghiệm Thu

**Phạm vi24/11, plan3.41:** Research chỉ trên học liệu nội bộ; BUILD-71/72
web search không còn là việc cần triển khai để đạt CLOSE26-09/ARCH26-F02.
Kiểm không có web CTA/egress vẫn giữ; backend web legacy chưa được bật/xóa.
1/2 vẫn partial,3/4/5 cần implementation. Theo yêu cầu người dùng24/11,
plan3.42 bỏ mục6: CLOSE26-13 ngoài phạm vi, không còn chặn hoàn tất. Bản ghi
phạm vi này không thay verdict, tick hoặc receipt kỹ thuật/live lịch sử.

#### Duyệt Study Và Stop3.40

Delta FE3.41:227 unit (controller16), typecheck/lint/build và floating browser12
đạt, có snapshot/cursor GET không POST. Main/bubble dùng chung admission/nonce/
transport Send/Edit/Stop và callback fences. Chưa tích toàn BUILD-33/CLOSE26-07:
browser Main Chat Edit/branch, fault/restart và live acceptance còn mở. Backend
vẫn3.40; receipt source cuối ở mục Controller Chat Chung24/11 trong plan.
Browser cuối15 tại chat-stop-2026-11-24T12-45-24.959Z có Send/nonce/admission
cạnh tranh giữ draft. Giữ raw timeout fixture/QueryClient; không thay verdict
cũ, không nhận đây là kiểm Main Chat Edit đầy đủ hoặc live-provider acceptance.

Nghiệm thu kỹ thuật phạm vi hẹp, không đóng toàn CLOSE26-07 hoặc campaign644.
316 shared/123 Notebook/FE220 đạt; browser23 review +10 Stop +16 notice.
Receipt source cuối và raw failures nằm tại mục3.40 trong plan.

- [x] ACTAPR26-01: request_approval trên Agent riêng/lead có grant và explicit
  Study request dừng trước handler/Job; preview có title/arguments/model/sources.
- [x] ACTAPR26-02: approve tiếp tục cùng actor/budget, tool cố định trước model
  tiếp; Job qua atomic publication, nonce/duplicate worker không tạo Job thứ hai.
- [x] ACTAPR26-03: reject tiếp tục mà không tạo Job; đổi payload vẫn bị chặn.
  Root-wide peer fence có source, kiểm peer bypass live vẫn giữ manual gate.
- [x] ACTAPR26-04: hash/revision/kind/extra fields/foreign owner, Stop/branch/
  nguồn/version/grant trước quyết định hoặc trước worker đều chặn đúng;
  TTL lấy cấu hình approval và public continuation=actor_approval.
- [x] ACTAPR26-05: DTO fail-closed, Auto=null hợp lệ, review VN/EN/manual nonce retry và layout
  1440/390/320; shared Stop unit/bubble browser kiểm ACK, lỗi/retry, completion
  race và transport/session mới. Đây không phải full main-Chat E2E hoặc live AI.

Generic approval/unfinished tool-peer recovery và full Send/Edit/reconnect
controller còn mở. Không bật connector hoặc đổi model/grants/32k.

#### AWAIT26 Và UI24/11

Delta3.39, tiếp BUILD-31:280 shared/123 Notebook đạt, không đóng toàn CLOSE26-07.
- [x] AWAIT26-07: nhánh mới đóng pending/queued chưa claim của Agent/nhóm,
  đúng root/child/outbox; không đổi message mới, không dispatch/replay actor cũ.
- [x] AWAIT26-08: reply vừa nhận vẫn là anchor hợp lệ; supersede/reconcile lặp
  không thêm terminal event, không reset usage hoặc cấp lại ngân sách.
- [x] AWAIT26-09: Stop/fail/expiry bỏ checkpoint riêng của wait; question
  metadata/root public contract cùng trạng thái và mã lỗi hữu hạn, không raw lỗi.
- [x] AWAIT26-10: rollback giữ lại pending/checkpoint và outbox cũ; không có
  terminal projection hoặc event mới bị commit riêng.

Receipt3.39 ở đầu plan; hai lỗi fixture metadata/outbox-key được giữ, không
diễn giải thành lỗi provider hoặc nâng quyền/ngân sách để đạt.

Delta3.38; chỉ nghiệm thu kỹ thuật clarification quiescent, không toàn CLOSE26-07.

- [x] AWAIT26-01: câu hỏi/checkpoint commit cùng root/actor waiting_human;
  request kết thúc, tiến trình mới tiếp tục đúng actor và giữ nguyên32k/usage.
- [x] AWAIT26-02: owner/session/member/room, branch/question/source/runtime hash,
  revision/nonce/TTL, input safety; duplicate không thêm message/model delivery.
- [x] AWAIT26-03: hai worker chỉ một claim, Stop/expiry/revoke/edited reply và
  generation/lease chặn model/publication cũ; worker chết không tự replay.
- [x] AWAIT26-04: lead khôi phục task/result/context đã hoàn tất, không gọi
  lại worker; hỏi lần hai dùng wait/revision mới, không nhận lại reply cũ.
- [x] AWAIT26-05: UI reply đúng message/scope, manual retry cùng nonce,
  đổi session xóa draft; trạng thái queued/waiting không quảng bá P3 recovery.
- [x] UI24-01: Sổ tay một New conversation, menu Files/reset, confirm trước xóa;
  retry chỉ khi lỗi, giữ page file scope/model/16 Study actions.
- [x] UI24-02: Chat stopped/failed chỉ một notice + explicit retry; đang chạy
  giữ Stop, queued/waiting không cho gửi lại; desktop1440/mobile390/320 không tràn.
- [x] UI24-03: bốn reply actions Sổ tay chỉ icon28px, tooltip/aria-label và
  inserted state; menu xuất và chèn/đề xuất vẫn hoạt động.
- [x] NOTELOCK24-01: ba session history/catalog/proposals cùng trang cùng đọc
  không tự THREAD_BUSY; tạo thread chờ ngắn khi metadata read chưa xong.
- [x] NOTELOCK24-02: active writer vẫn chặn đọc/ghi, writer đọc không nâng khóa
  ngầm; cancel/rollback không rò advisory lock, giữ CAS và mô hình không gọi lại.
- [ ] AWAIT26-06: live provider/approval-loop/unfinished peer or tool recovery,
  general side-effect recovery và reconnect main/bubble; không suy đạt từ doubles.

Receipt: plan3.38,264 backend/123 Notebook/FE208; browser69/15/16.
Giữ failed fixture/animation receipt trước sửa, không cộng vào644 mã lịch sử.

#### TTS26 — Task/Attempt SQL24/11

Delta3.37, nghiệm thu kỹ thuật riêng; không đóng CLOSE26-07 hoặc toàn plan.

- [x] TTS26-01: migration chỉ cộng hai bảng, head tuyến tính; roundtrip schema
  riêng, cascade và từ chối downgrade còn receipts; marker nghiệp vụ giữ nguyên.
- [x] TTS26-02: khai báo bất biến/idempotent/scoped; hai session claim cùng
  task chỉ một active attempt, actor/token riêng, replay không gia hạn deadline.
- [x] TTS26-03: sai actor/token, expired hoặc root Stop chặn dispatch;
  scope/member revoke vẫn fail-closed, không nạp thêm32k hoặc hợp quyền.
- [x] TTS26-04: result_ready chưa completed; dependency cần public response
  outbox đúng task/exchange; envelope chưa lưu hoặc fake completed bị chặn.
- [x] TTS26-05: outbox/task/attempt nguyên tử, receipt idempotent; rollback
  không để sót result trong DB hoặc transcript đang dùng.
- [x] TTS26-06: Stop/fail/interrupted đóng task/attempt/child đang mở, giữ
  completed result; expired lease được reconcile cả khi root vừa updated.
- [x] TTS26-07: child stale không tự làm hỏng root khỏe; nhóm không enqueue
  replay. Deferred peer delivery chỉ từ public source đúng author/recipient;
  scheduler status không hồi sinh lease của requester đã làm xong.
- [x] TTS26-08: API owner/member/room,401/404/409/422/no-store, phân trang hữu
  hạn; không private prose/history/tool input/lease token. Legacy không backfill.
- [x] TTS26-09:195 hồi quy +119 Sổ tay trên DB riêng/provider doubles;
  source/UML/API/file test đồng bộ. Không nhận đây là kiểm chất lượng AI thật.
- [x] TTS26-10: serving migration giữ71 bảng nghiệp vụ; API và worker Agentic
  nạp sau guard, serving43/smoke15, QA sessions revoked/protected unchanged.
- [ ] TTS26-11: crash/restart thực giữa model/tool/publication, replica/load/
  DB outage, durable human wait/reply/checkpoint/budget và side-effect recovery.
  Lease interruption/fencing không thay durable actor resume hoặc exactly-once.

Receipts cuối195/119/schema/serving/idle và smoke được dẫn tại plan3.37.
Các raw fail trước giữ nguyên; không tăng budget hoặc thay model để đạt.

#### CST26 — Giám Sát Tập Trung

Delta3.36, kỹ thuật riêng, không cộng vào644 hoặc đóng toàn CLOSE26.

- [x] CST26-01: migration cộng thêm4 bảng, head tuyến tính; rollback test từ
  chối xóa diagnostics còn dữ liệu; serving71 bảng nghiệp vụ nguyên hash/count.
- [x] CST26-02: start/finish/retry/collision đến muộn không đổi terminal;
  writers đồng thời chỉ một span, hai subprocess commit rồi thoát vẫn đọc được.
- [x] CST26-03: schema hữu hạn, chặn private/unknown labels, NaN/Infinity,
  duration/bool/ID sai; không prompt/tool args/model/secret trong telemetry.
- [x] CST26-04: queue bounded, writer failure có dropped/failure count,
  retry chỉ telemetry, drain/close hữu hạn; không gọi lại business action.
- [x] CST26-05: cảnh báo window5 phút/minimum samples, error-rate/p95;
  replay không nhân alert hoặc mất acknowledge; API ack idempotent/admin-only.
- [x] CST26-06: retention đúng hạn, bounded batch/khóa/audit counts, không
  xóa bảng note khác; query/trace phân trang và status chưa đóng riêng.
- [x] CST26-07: API401/403/admin200/no-store/finite filters/404, không lộ
  history/content/grants; source giữ publication/model/32k.
- [x] CST26-08: Settings thật/API doubles, desktop1440/mobile390/320, VI/EN,
  parent-child/pagination/ack, query lỗi và late session không hiện cache cũ.
- [x] CST26-09: build/lint/typecheck/unit; API/6 worker/FE nạp sau guard;
  serving36/smoke15,11 heartbeat, QA sessions revoked/protected unchanged.
- [ ] CST26-10: lossless crash-before-commit/disk/outage/load/soak, external
  email/webhook delivery và coverage mọi legacy call; cần kiểm/triển khai riêng.
  Bounded best-effort không phải durable Agent execution hoặc full data governance.

Receipts: store34/shared91/Notebook119/FE206/browser14, UI serving thật9;
migration/serving/bundle/smoke
nêu trong plan3.36. Giữ fail cũ; số test không phải chất lượng AI.

#### NBW26 — Luồng Sổ Tay Và Duyệt Sửa

Delta3.35: technical acceptance, không đóng campaign644/NOTE toàn gói hoặc
chứng nhận chất lượng model. HTTP auth ở integration dùng principal double;
serving probe kiểm JWT/session/owner thực, không gọi model hay sửa notes.

- [x] NBW26-01: migration cộng thêm giữ default thread/history cũ; create replay,
  list pagination, explicit UUID đúng owner/workspace/page; draft chưa tự nâng cấp.
- [x] NBW26-02: mỗi thread có history/revision/summary/image context riêng;
  stream API dùng đúng thread, không tạo Chat Conversation hoặc nhận client history.
- [x] NBW26-03: proposal insert/replace/delete/comment từ saved answer; client
  replacement/grants bị422; preview/reject/comment không tự sửa trang.
- [x] NBW26-04: full-page SHA256 + Unicode codepoint anchor, không đoán đoạn
  lặp/stale; accept ghi note/status nguyên tử, conflict giữ pending và bản nháp.
- [x] NBW26-05:3 accept đồng thời hoặc replay chỉ áp một lần/queue enrichment
  một lần; reject/accept ngược bị chặn; session/source/page/owner khác không ghi.
- [x] NBW26-06: reset chỉ xóa dữ liệu/proposal/file đúng luồng; source revoke
  ẩn prose; export ảnh context ở luồng phụ giữ kiểm source/hash/actual thread.
- [x] NBW26-07: HTTP manual-save CAS chặn old-tab overwrite, giữ quyền owner;
  UI dirty draft không duyệt; đổi thread xác nhận câu hỏi chưa gửi và giữ model.
- [x] NBW26-08: BlockNote thật preview/accept/reject/conflict; callback vào
  NotebookNotes cập nhật nội dung và trạng thái đã lưu, không cần save lần hai.
- [x] NBW26-09: frontend unit/typecheck/lint/build và desktop/mobile320/390,
  regression import/export/16 Study actions/Stop/scope-fencing; không private localStorage.
- [x] NBW26-10: migration upgrade/downgrade trên schema test cách ly giữ dữ liệu,
  từ chối downgrade làm mất thread/proposal; serving backup scope/TOC/SHA256 và
  snapshot nguyên hash. Không suy đã restore full DB hoặc vượt crash/soak tests.
- [x] NBW26-11: API/FE mới nạp sau guard rảnh; serving16/smoke15 qua5173,
  2 phiên QA revoke, protected huhuhu và Notebook notes/history/proposals
  nguyên hash, không model/business write hoặc restart worker.
- [ ] NBW26-12: persistent block IDs, thread anchor/scroll sau di chuyển/xóa
  block, draft-to-note conversion có xác nhận, proposal tương tác cho artifacts.
- [ ] NBW26-13: live model nhiều lượt/long-context, research/learning và
  fault/restart/load/restore đúng phạm vi NOTE/CLOSE26; không thay bằng fixture PASS.

Receipt: Notebook119 v4 (gồm migration4), shared134 v1, FE204; browser65 component
và64 toàn trang. Schema rollout `notebook-schema-rollout-notebook-workspace-20261123-v1.json`;
serving auth/bundle/smoke có receipt riêng. Raw fail trước sửa giữ nguyên.
Serving regression bổ sung: public-run/approval/metrics23 và UI/file-library61
đạt; phiên QA revoke, protected unchanged. Đây không phải test model thật.

#### P0C26 — Public Run, Approval Và Offline Quality

Delta3.34, chỉ nghiệm thu kỹ thuật đúng phạm vi; không đóng644/CLOSE26 tổng.

- [x] P0C26-01: bốn surface cùng public-run:v1, state/outcome/terminal/publication/
  continuation/cancellation/lỗi hữu hạn; unknown không giả completed. Handoff
  và root wait kết thúc request, không task-completed hoặc durable resume.
- [x] P0C26-02: source actor thật + provider double -> finalizer -> root/message
  contract khớp; peer question không tự thành root wait. Edit/flush staged,
  authorized history sau commit khớp contract ở top-level và metadata.
- [x] P0C26-03: đọc run contract chỉ owner/member/room hiện hành, no-store;
  không private config/goal/history/arguments. Sai owner/mất quyền/xóa room chặn.
- [x] P0C26-04: approval bind payload/model/scope/hash/versions/expiry; legacy,
  expired, malformed, changed title/instruction/minutes/action/model/workflow,
  source sửa/archive/version/delete không tạo Job. Reject vẫn an toàn.
- [x] P0C26-05:3 approve đồng thời -> một Job/idempotency cũ; không gia hạn
  binding khi replay; reject/approve ngược409; không hiểu là exactly-once provider.
- [x] P0C26-06: unknown risky tool bị chặn trước handler; Study/image/memory
  adapters cũ vẫn cần grant/consent/domain guard và pass regression riêng.
- [x] P0C26-07: offline gate frozen SHA256, provenance/budget/opaque IDs/rubric
  receipt; thiếu case/grade/mẫu/quyền không fair là blocked; failure/partial/quota
  không thành pass, unknown cost khác0, không ghi đè report. Fixtures synthetic.
- [x] P0C26-08: serving API/recovery worker nạp source cuối sau guard rảnh,
  run/history/approval read đúng contract và ACL; không model/business write,
  session QA revoke, protected unchanged, source hashes/smoke ghi riêng.
- [ ] P0C26-09: durable failed/cancelled receipts/controls xuyên surface,
  generic risky-action executor, central observability/governance đầy đủ.
- [ ] P0C26-10: benchmark/quality nhiều lượt/equal-budget và ops fault/load
  bằng dữ liệu/nhãn/model thật theo CLOSE26; không thay bằng pass unit/engine.

Receipt: focused158 v5 cuối; broad319 v3 trước hardening cuối; Notebook93 v2;
side effects45 v1; engine26 v1 (giao focused). Tại server/evaluation/results/p0-*.
Giữ raw fail trước sửa, không cộng suite thành điểm AI hoặc sửa số nghiên cứu.
Serving23/23 tại `ai-execution-serving-p0-20261123-v1.json`,19 module hashes +
eval hash; own root/history/approval đọc thật, principal khác bị chặn,2 QA sessions
revoke/protected unchanged. Smoke15 `deployment-2026-11-23T12-15-12.315Z.json`;
API/recovery/FE healthy, không model/business writes. P0C26-01..08 chỉ kiểm kỹ
thuật đã nêu; P0C26-09/10, OBS26-08/09/10 và CLOSE26 tổng giữ mở.

#### OBS26 — Execution Và Telemetry

Delta plan3.33, không cộng vào644 hoặc đóng CLOSE26-07/10/14/15/16.
Execution thành công không thay chất lượng answer, task completion hay billing.

- [x] OBS26-01: bốn surface dùng completion/stream/adapter outcome contract;
  pre/post scope loss, timeout, model mismatch và budget giữ lỗi gốc, không
  retry; tool success=false không bị tính succeeded. Focused provider doubles.
- [x] OBS26-02:5 trace song song, parent/span độc lập; không lẫn context;
  stream close từ task khác, Stop/timeout/failure dọn iterator, gauge về0.
  Real direct/group queue model+tool cùng root; không thay request scope.
- [x] OBS26-03: log không chứa canary prompt/answer/tool input/raw exception;
  labels hữu hạn, histogram cumulative đúng, không unbounded trace history;
  optional log handler lỗi không replay hoặc hỏng operation.
- [x] OBS26-04: production formatter parse JSON quoted/multiline/Unicode;
  typed execution event được giữ, raw traceback production không lộ secret;
  invalid correlation header thay UUID mới, HTTP song song restore context.
- [x] OBS26-05: actual ASGI admin router: anonymous401/user403/admin200,
  no-store, process scope/instance, Prometheus counter/gauge/histogram đúng;
  đây là API regression trong helper, không tự nhận serving rollout.
- [x] OBS26-06: Notebook source cuối lưu execution trace cùng transaction,
  replay không gọi AI/phát span mới; reset/revoke/CAS không phá contract.
- [x] OBS26-07: serving5173/API kiểm auth/metrics/correlation thật, snapshot
  protected không đổi, phiên QA revoke; không model hoặc business write.
- [ ] OBS26-08: collector tập trung + durable metric store/dashboard/alert
  delivery, tất cả worker/process và fault/retention/load theo ngưỡng đã chốt.
- [ ] OBS26-09: unified run publication/error/cancellation projection đầy đủ
  cho Chat/Agent/team/Notebook, không đồng nhất execution success và answer success.
- [ ] OBS26-10: frozen multi-surface quality eval/model comparison, action-specific
  risky-side-effect approval, governance retention/quota/deletion audit; dùng
  gate CLOSE26/ARCH26 tương ứng, không thay bằng telemetry pass.

Receipt: focused135 v6 source cuối, shared202 v1 trước hardening cuối,
direct/queue2 trace-roots v1 và Notebook93 v2 trong
server/evaluation/results/turn-observability-*; suite có giao nhau.
Serving14/14 `ai-execution-serving-20261123-v1.json` có source hashes,
2 session revoke/protected unchanged, smoke15 sau restart API; không model
hoặc business write. Giữ raw v1/v2/v4. OBS26-01..07 chỉ tích regression kỹ thuật
đúng phạm vi, OBS26-08..10 và CLOSE26 tổng chưa hoàn tất.

Đối chiếu plan3.33. Đây là case catalogue cho chiến dịch mới, không phải một
plan implementation thứ hai hoặc lý do đóng644 mục cũ. Trạng thái:
`READY-TECH` có implementation để chạy regression; `NEEDS-LIVE` cần model/
provider hoặc đánh giá thật; `BLOCKED-IMPL` còn code/contract chưa đủ;
`BLOCKED-EXTERNAL` còn điều kiện dữ liệu/consent/billing/quy trình bên ngoài.
Mỗi ca chỉ tích khi có receipt từ source/config được ghi rõ. Thiếu prerequisite
giữ blocked, không cho PASS/N/A hoặc thay bằng ảnh UI/test doubles.

| Mã | Gate / trạng thái chuẩn bị | Dữ liệu, thao tác và điều kiện đạt |
| --- | --- | --- |
| CLOSE26-01 | Core bốn surface — READY-TECH | Tạo2 user,2 workspace, Agent A/B,2 room,2 page với canary riêng; đổi scope/grant giữa model/tool/publication. Không đọc/publish chéo; mỗi surface đúng runtime/adapter, memory không thành citation, không union grants |
| CLOSE26-02 | Team quality — NEEDS-LIVE | Cùng model/nguồn/quyền/32k, hỏi2–3 lượt có task độc lập rồi task phụ thuộc và yêu cầu tiếp nối; tool/source đúng, mỗi task có output thật, lead trả đúng goal thay lời giao việc, peer bổ sung hữu ích, không chốt khi còn pending; giữ cả fail/quota |
| CLOSE26-03 | Memory/context — NEEDS-LIVE |100/200 lượt cho Chat/Agent/nhóm,420 lượt Sổ tay; paraphrase/đổi chủ đề/correction/mâu thuẫn, Edit/delete/revoke/reset/restart. Chấm đáp án thực, evidence/receipt, token và latency; canary có trong prompt không phải recall thành công |
| CLOSE26-04 | File — READY-TECH + NEEDS-LIVE | MD/TXT/CSV/JSON/DOCX/XLSX/PDF/PPTX trên4 surface từ source ID đã lưu; parser mở đúng bytes/MIME/Unicode/ID có0 đầu. Kiểm retry/list/filter/pagination/owner/branch/source/hash/Stop/Edit/reset; JSON document envelope không giả custom dataset; code-file vẫn cần implementation |
| CLOSE26-05 | Study/ảnh/media — NEEDS-LIVE + BLOCKED-EXTERNAL | Chạy đủ16 Study outputs và ảnh opt-in có grant; đợi worker xong rồi đọc/chấm nội dung theo nguồn, không chỉ QUEUED/DONE. Kiểm nonce/quota/Stop/uncertain; MP3/MP4 phải decode; billing không được báo0 khi upstream không cung cấp |
| CLOSE26-06 | Sổ tay theo trang — READY-TECH + NEEDS-LIVE | Page-only và nguồn tường minh/raster thật, citation không từ page text; history/replay/summaries/reset/Stop/CAS/session và source revoke giữa call/commit. Chèn chỉ do user xác nhận, thay page không áp kết quả cũ |
| CLOSE26-07 | Durable actor wait/resume — PARTIAL3.40 | Clarification quiescent, supersede/terminal/rollback3.39; Study approval quiescent cùng actor/budget và shared Stop main/bubble3.40 đã có kỹ thuật. Approval action khác, peer/tool dở, generic side-effect recovery, Send/Edit/reconnect đầy đủ và live acceptance vẫn mở; không đóng toàn BUILD-30..34/UAG-01 |
| CLOSE26-08 | Block/thread/proposal — BLOCKED-IMPL | NOTE-01..04/06..08:2 thread cùng trang, selection/block ID ổn định kể cả text trùng; preview replace/delete/comment, accept/reject CAS. Move/delete/sửa block hoặc2 tab conflict không mất nội dung, không tự ghi trang, nguồn bị revoke chặn accept |
| CLOSE26-09 | Research nội bộ — BLOCKED-IMPL | BUILD-53/70/73/74: clarification/outline approval/subquestions/internal acquisition/coverage/verify/report có nguồn theo mục + file thật; source version/ACL/revoke, root budget, Stop và tiến độ/resume. Không web CTA hoặc external search/fetch; BUILD-71/72 ngoài scope hiện hành. Bounded P3 không thay full workflow |
| CLOSE26-10 | Policy/cost — BLOCKED-IMPL + BLOCKED-EXTERNAL | CAP26-03/08, ARCH26-F04: user/workspace/task/read/write/file/external cùng authority, grant expiry/revoke giữa call/publish; reserve/reconcile/crash/retry có actual usage. Unknown billing khác0; không tự thay giá/provider hoặc nới cap để đạt |
| CLOSE26-11 | Learning journey — BLOCKED-IMPL | LEARN-BE-01..10/BUILD-60..65: goal/path/module/objective/session/profile/outline có version + ACL; giải thích/hint/assisted/independent attempt/server grade/observation/review/resume đủ đầu cuối. Skip/đọc lâu/chat không tự thành mastery; không phục hồi Books đã bỏ |
| CLOSE26-12 | Navigation/video/temporal — BLOCKED-IMPL | BUILD-50..56: catalog/version/capability, locator page/bbox/sheet/cell/ASR, stale source invalidation. Video admission chỉ mở sau probe/limits/worker/ASR/keyframe/OCR/VLM; temporal0/null-end/before/after/overlap không lẫn media; gold/corpus riêng |
| CLOSE26-13 | Extensions/channels — OUT-OF-SCOPE, user24/11 | Người dùng bỏ mục6 trong plan3.42: ZIP skill packages, HTTP/MCP, lịch chạy Agent và channels/browser sync không còn là điều kiện hoàn tất. Giữ Skills/SKILL.md và grants hiện có. Không ghi PASS/đã triển khai, không bật hoặc xóa connector; phần E2E/vận hành/bàn giao UAG-08 vẫn giữ |
| CLOSE26-14 | Vận hành/release — READY-TECH + BLOCKED-IMPL | E01..06/BUILD-80..84/VERIFY-92: feedback/metric/usage durable và tenant-safe;2 worker/restart API/worker/DB/Redis/storage fault, stale lease/outbox/Send/Edit, pool/capacity/p95/soak. Schema trên bản sao dữ liệu, backup/restore/rollback image; chốt ngưỡng trước chạy |
| CLOSE26-15 | Nghiên cứu — BLOCKED-EXTERNAL | VERIFY-93..95: freeze split/config/model/corpus/quyền/tổng budget; baseline/ablation, MultiModalQA/RAGTruth đúng task và learner expert labels; rubric, CI/calibration khi đủ dữ liệu, human consent. Ghi cả kết quả thua/fail, không tune held-out rồi tự chấm thành learning gain |
| CLOSE26-16 | Chốt toàn plan — BLOCKED-IMPL | VERIFY-90/91/96: ledger reuse/retest/new/retired có lý do, source/config/index/provider/image versions cố định; E2E login -> Agent/team -> đọc/cite -> wait/Stop/resume -> file/Notebook -> học/grade/decision. Chỉ chốt khi các gate bắt buộc đạt; tách sản phẩm/vận hành/nghiên cứu |
| CLOSE26-17 | Reference retirement — BLOCKED-IMPL | UAG-00/08: mọi gói kế thừa đóng hoặc scope loại bỏ được user chấp thuận; archive+license+dirty state được kiểm lại, không runtime dependency. Xác minh absolute target không junction/symlink và backup hiện tại trước xóa riêng repo được chỉ định; không thao tác xóa trong campaign này |

#### JSON26 — Regression Native JSON

Các case mới độc lập với644 và ARCH26-F01 tổng; giữ receipt lỗi/rerun riêng.
Các tick bên dưới chỉ nghiệm thu **regression kỹ thuật** của native JSON theo
phạm vi DB biệt lập/provider doubles và serving read-only, không đóng
CLOSE26-04/05 live-provider, code-file export hoặc quality parity.

- [x] **JSON26-01:** render/reopen `document-json:v1`, giữ nguyên Markdown, Unicode, headings/code/table/string IDs/decimals; không đoán schema hoặc thực thi code/fetch URL, giới hạn64KiB và tên file hợp lệ.
- [x] **JSON26-02:** export Chat/Sổ tay qua source IDs, prepare/download MIME đúng, retry đồng thời cùng artifact; input tự gửi content bị422. Bảy format cũ không đổi hành vi.
- [x] **JSON26-03:** Agent/nhóm tạo JSON qua grant `create_document_file:v1` hiện có; tác giả/task/run/branch thật, Markdown grant không nâng quyền, failed/staged/future branch không tải được.
- [x] **JSON26-04:** list/filter/pagination trả đúng JSON theo owner/Agent/room/page, không lẫn workspace; source đổi/xóa/thu hồi, Notebook reset và session revoke chặn download/export lại.
- [x] **JSON26-05:** actual browser export/filter tám format và bytes do renderer tạo; mobile320, menu/header không tràn, lỗi nguồn và download muộn sau đổi principal không làm tải trái scope. API doubles ghi rõ, không tự coi live-provider acceptance.
- [x] **JSON26-06:** source schema/capability/UI đồng bộ, FE unit/typecheck/lint/build, deploy source fingerprint và API response contract đúng bản. Serving mới kiểm riêng sau rollout; không lấy5174 fixture thay5173.

Receipt:104 ca file/catalog `json-files-20261123-v2.xml`,113 shared regression
`json-shared-regression-20261123-v3.xml`,4 current direct/queue/grant
`json-current-runtime-20261123-v4.xml` trong server/evaluation/results; không
cộng suite giao nhau. Giữ raw v1 hai lỗi prepare schema. FE200/typecheck/lint/
build, browser33 export/66 library, serving61/smoke15 đạt. Source/image hashes,
tên receipt UI và giới hạn tại plan3.32. Không model call mới/ghi nghiệp vụ;
session QA đã revoke, protected snapshot không đổi. Case blocked trong
CLOSE26 vẫn chưa được nghiệm thu hoặc tính PASS/N/A.

Chạy regression trên DB biệt lập có tên rõ, không dùng fixture tìm user/workspace
đầu tiên trong DB serving. Provider doubles mặc định; chỉ chạy ca live theo batch
đã chốt model/nguồn/quyền/budget và số request, không tự retry hoặc đổi provider.
Lưu raw responses/events/files, expected/actual và config/source hash; fail/review
outage/quota/unknown phải giữ đúng trạng thái. Không xóa thêm phòng huhuhu.

### Delta Team23/11, Không Cộng Vào644

Bổ sung3.31 (không thay644 hoặc nghiệm thu model):
- [x] TEAM26-09: shared queue/DAG hợp lệ, nhận việc độc quyền, không đợi barrier
  toàn đợt; failure chỉ chặn dependency liên quan. DB biệt lập/provider doubles.
- [x] TEAM26-10: follow-up đánh thức thành viên rảnh có quota/context riêng;
  Stop/revoke/pause dọn worker và không phát Study staging của việc bị hoãn.
- [x] TEAM26-11: public descriptor có mục tiêu/đầu ra/dependency/owner/state;
  history không còn spinner, không bịa tool success/metadata cũ. FE200/browser85.
- [x] TEAM26-13: nạp schema queue thật và UI mới vào5173/API; serving58/smoke15,
  protected snapshot không đổi/session revoke. Không thay cho model acceptance.
- [ ] TEAM26-12: model thật chọn plan/tool đúng, trao đổi hữu ích và hoàn thành
  nhiệm vụ qua2–3 lượt trong cùng32k; chưa chạy lại sau bản queue cuối.
Receipt kỹ thuật3.31: broad97(v4)/98(v6),focused16(v8), không cộng suite giao nhau.
Serving ghi tại plan; TEAM26-06..08 vẫn mở, raw model failures giữ nguyên.

Làm rõ3.30: quy mô theo việc độc lập/thành viên rảnh/quota và budget, không mặc
định hai worker. Cần ca3/5 worker đồng thời,7 worker bị từ chối trước dispatch
khi prompt không vừa32k; không coi giảm phạm vi test là đạt chất lượng model.
Ba lượt thật `group-live-20261123-fdada479.json` không đạt: tổng hợp sai, budget
handoff, actor lỗi/phiên hết hạn. TEAM26-06/07 vẫn mở, không tính transport là pass.

Hồi quy3.30 đã đạt: BE92(v3)/32(v4)/54(v5) theo suite riêng, FE194, browser83
(@inline/Tasks/config/mobile), serving58/smoke15. Receipt và fail trước sửa
ghi ở plan3.30; không cộng vào644 hoặc dùng để tích model/equal-budget.

- [x] TEAM26-01: tab Nhiệm vụ từ public Chat branch; phân công/kết quả đúng
  task và actor run, nhiều lần gọi cùng Agent không bị nhập chung. FE unit và browser doubles.
- [x] TEAM26-02: @người giao/nhận từ identity thực; file/trao đổi không tự thành
  task hoàn tất; giữ draft cấu hình, pin anchors và bố cục320/390/1440px. Browser doubles.
- [x] TEAM26-03: chốt hồi quy loop song song thật, DB session riêng, claim độc
  quyền, outbox/evidence ổn định, trần ngân sách mọi chiều và shared deadline.
- [x] TEAM26-04: chốt hồi quy mailbox giữa hành động, tool theo grant riêng,
  Stop/revoke chặn tất cả worker và không xuất bản kết quả đến muộn.
- [x] TEAM26-05: serving FE/API mới, task tab trên huhuhu, kiểm snapshot dữ liệu
  không đổi và session QA được revoke; không thay cho nghiệm thu model thật.
  Receipt:173 hồi quy v7,10 team/canonical v8,30 persistence v9;194 FE,
  browser79 và serving58/smoke15. Đây là mốc3.29, không nghiệm thu bản3.30.
- [ ] TEAM26-06: model thật lead giao hai việc độc lập, thành viên tự dùng tool,
  trao đổi giúp nhau và tổng hợp không lặp; citation/source lineage đúng.
- [ ] TEAM26-07: dài lượt/tiếp việc có kiểm soát trong32k, thiếu nguồn/quota/lỗi,
  không tự resume nền hoặc sinh team con.
- [ ] TEAM26-08: đối sánh Chat/Agent/team cùng model/dữ liệu/quyền/tổng budget;
  đo hoàn thành, grounding, lặp, latency/cost. Không suy learning gain từ test.

**Bổ sung nghiệm thu21/11:** cuối file có CAP26-T29..36 và ARCH26-01..16 cho
memory, Sổ tay, logic và kiến trúc hiện tại. ARCH26-F01..04 là chức năng chưa
hoàn thiện, không được tính PASS/N/A để làm đẹp tỷ lệ. Chỉ bổ sung kế hoạch;
lượt cập nhật này không chạy test hoặc thay kết quả644 mã lịch sử.

**Tạm dừng chiến dịch theo yêu cầu 02/11:** ưu tiên xây Chat đa tác tử và tích hợp
UI `fe/` theo [plan triển khai revision 2.0](../../IMPLEMENTATION_PLAN.md).
644 mã dưới đây vẫn là checklist contract/lịch sử riêng, không bao phủ mặc nhiên
Agent CRUD/skills/membership, private/shared memory, knowledge compiler hoặc
Research mới. Công việc BUILD và VERIFY mới không tự được cộng PASS/mẫu số cũ.
Sau tích hợp lập acceptance v2 với delta reuse/retest/new/retired trước khi đo tổng;
không tự chạy finalizer lịch sử để khôi phục tick của contract đã đổi.

**Thay đổi phạm vi 02/11:** hai chế độ nguồn riêng đã bị gỡ khỏi runtime.
Tiêu chí hiện hành bên dưới dùng Chat thống nhất. Nội dung trước đổi được giữ ở
[snapshot 1.2](VERIFICATION_PLAN_BEFORE_UNIFIED_CHAT_2026_11_02.md).
Các dấu đạt của `CHAT-08` và `MEM-16` được bỏ vì contract đã đổi; sổ chiến dịch
210 PASS bên dưới là snapshot trước thay đổi, không phải tổng nghiệm thu mới.
Các test của [đợt gỡ mode](UNIFIED_CHAT_REMOVAL_2026_11_02.md) không tự thay thế
toàn bộ điều kiện nghiệm thu mới. `CHAT-01/02/06/08/12/16/17`, `RAG-14/15`,
`TOOL-08` và `MEM-16` cần đối chiếu theo nội dung cập nhật, không dùng selector cũ.
**Trạng thái lượt 1 (24/10):** 13 PASS, 8 FAIL, 385 BLOCKED, 238 NOT_RUN / 644 mã.
**Snapshot sau lượt 3:** 31 PASS, 2 FAIL, 379 BLOCKED, 232 NOT_RUN / 644 mã.
**Snapshot sau chiến dịch 25/10, trước đổi contract 02/11:** 210 PASS, 3 FAIL, 7 BLOCKED, 424 NOT_RUN / 644 mã.
Trong các mã chưa đạt đủ phạm vi, 207 mã đã kiểm một phần và vẫn để trống;
không đồng nhất NOT_RUN ở sổ tổng với chưa từng chạy bất kỳ subcheck nào.
Batch sửa mới đối chiếu 235 mã: 3 đủ phạm vi PASS, 232 mới có bằng chứng một phần.
Đã sửa và kiểm lại refresh phiên, avatar, rollback ghim/lưu trữ/ghi chú, trạng thái
tải lỗi và quyền file Study. Metadata cũ trong DB cũng không được đọc/xóa object
khác user. Tám mã rộng đã hết lỗi tái hiện nhưng vẫn chưa đủ phạm vi để tích.
Lượt 26/10 đã sửa enrichment PPTX trùng nội dung và kiểm 10 nguồn mới đều
Enriched; còn 2 FAIL liên quan dependency gate. Lượt Study tiếp theo xác nhận
thêm lỗi video OCR (`TASK-VIDEO-01`); giữ FAIL cho tới khi có bằng chứng sửa.
Thêm kiểm state qua ba tiến
trình độc lập và đối chiếu gói phiếu mù; không coi chuẩn bị phiếu là đã có
người chấm. Các mục nghiên cứu, tải/phục hồi và phần còn thiếu evidence vẫn
để trống. Tool Registry có sửa schema/cache/concurrency/exception; ghi riêng
lượt regression và giới hạn trong báo cáo chiến dịch.
Google thật được người dùng xác nhận đăng nhập thành công riêng trên cả `localhost:5173` và `127.0.0.1:5173`.
Các blocker chung không còn đủ cơ sở đã được trả về NOT_RUN, không phải đã đạt.
Xem [báo cáo chiến dịch và sổ từng mã](FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md).
Giữ kết quả có đánh giá ảnh hưởng; lượt 3 thêm 13 mã identity/workspace có bằng chứng API/browser/DB.
[Lượt 1](FINAL_PROJECT_VERIFICATION_ROUND1_2026_10_24.md) và
[lượt sửa an toàn](FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md) và
[lượt identity/workspace](FINAL_PROJECT_VERIFICATION_ROUND3_2026_10_24.md).

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.

## Cách dùng

Đây là checklist tổng cho lần nghiệm thu tiếp theo, không phải báo cáo đã đạt.
Mỗi ô là một việc hoặc một phép kiểm riêng; nội dung sau dấu `;` là điều kiện
đạt. Ban đầu tất cả để trống, kể cả chức năng có kết quả lịch sử. Sau lượt 1,
chỉ tích mục đủ bằng chứng; mục giữ lại phải có đánh giá ảnh hưởng, không tự
coi là đã chạy lại trên image mới. Các mục còn lại giữ trống. Kết quả cũ chỉ được
dẫn lại với đúng ngày, source/config và phạm vi, không tự chuyển thành pass bản mới.

Quy trình mỗi nhóm: chuẩn bị dữ liệu → chạy kiểm → tái hiện lỗi → sửa đúng nguyên
nhân → thêm regression → kiểm lại phần ảnh hưởng → lưu bằng chứng → mới tích.
Nếu thay code trong lượt đo, dừng lượt đó và mở run mới; không ghép prediction
đẹp từ nhiều lần. Lỗi chưa tái hiện được không được coi là đã sửa.

Không thay verdict/gold, giảm gate hoặc xóa job ERROR để làm đẹp kết quả.
Một dòng HTTP 200, một job DONE hoặc một screenshot không thay cho cả flow.
Checklist là tập điều kiện hữu hạn, không phải bảo đảm tuyệt đối rằng không bao giờ có lỗi.

### Phân loại bằng chứng

| Nhãn | Ý nghĩa | Không thay thế được |
|---|---|---|
| UNIT | Hàm/contract với fixture hoặc mock | API, email, provider và browser thật |
| INTEGRATION | DB/Redis/storage/worker hoặc nhiều service thật | Chất lượng mọi đầu ra AI |
| LIVE-API | API có auth với dependency/provider thật | Thao tác giao diện và email nhận vào hộp thư |
| BROWSER | Trình duyệt thật, thao tác thật | Semantic correctness hoặc hiệu quả học tập |
| OFFLINE | Replay/scoring trên output lưu sẵn | Lượt generation/upload mới |
| RESEARCH | Protocol khóa, gold/split rõ, prediction đầy đủ | Nghiệm thu mọi chức năng web |
| HUMAN | Người thật đánh giá độc lập | Có thể suy ra từ AI tự chấm |

Tích `[x]` chỉ khi PASS có evidence. FAIL/BLOCKED/NOT RUN giữ `[ ]` và ghi
trong sổ kết quả theo mã ca; BLOCKED phải nêu điều kiện mở khóa. N/A phải có
lý do và chấp thuận phạm vi, không dùng để giấu chức năng đang quảng bá mà chưa làm.
Phân biệt tính năng hiện có, yêu cầu cần hoàn thiện và kiểm mở rộng; không biến
mục tương lai trong checklist thành mô tả runtime đã triển khai.

### Mẫu ghi kết quả cho mỗi mã ca

```text
case_id:
status: PASS / FAIL / BLOCKED / NOT_RUN / NA
evidence_kind:
source_commit_and_dirty_diff_hash:
config_dataset_corpus_index_hashes:
actor_role_workspace_id:
steps_and_actual_input:
expected:
actual:
artifact_ids_or_sanitized_evidence_paths:
error_and_fix_reference:
retest_run_id:
measured_at:
```

Không ghi password, OTP còn hiệu lực, cookie, access/refresh token hoặc API key
vào evidence. Khi cần kiểm email, chỉ giữ Message-ID/thời điểm và ảnh đã che OTP.
HAR/trace/screenshot phải được lọc thông tin xác thực trước khi chia sẻ.

## Thứ tự và điều kiện chuyển giai đoạn

| Giai đoạn | Phần | Điều kiện chuyển |
|---|---|---|
| A | 01-07: môi trường, dữ liệu, email, identity, quyền | Đăng nhập thật; principal/tenant/role đúng; không rò dữ liệu |
| B | 08-14: FE, AI Config, ingestion, chỉ mục | Nguồn mới đi qua pipeline thật; DB/object/index khớp; UI không giả trạng thái |
| C | 15-22: RAG, Chat, Agent và quyết định | Câu trả lời/citation đúng trong tập đối chiếu; contract observation/quyết định có nguồn |
| D | 24-28: tác vụ, media, Memory, analytics | Sinh → mở → thao tác → lưu → reload → tải đúng kết quả, đúng quyền |
| J | 23: journey học mô phỏng, sau C và D | Chu trình browser thật nối Chat, Study, observation, quyết định và notebook qua dữ liệu đã lưu |
| E | 29-31: security, recovery, tải | Chặn lỗi bảo mật nghiêm trọng; có số liệu timeout/phục hồi/tài nguyên |
| F | 32-39: dataset, đối sánh, thống kê, người chấm | Protocol khóa trước inference; so sánh đúng task và lưu toàn bộ failure |
| G | 40: chốt và bàn giao | Nghiệm thu bản đóng băng; báo cáo phản ánh đúng evidence và gate còn mở |

Chạy ca rẻ/local trước provider thật; không chạy đồng thời benchmark với test
tải hoặc video. Đo capacity là lượt riêng. Không retry vô hạn, không tiêu hết
quota để cố đạt. Bằng chứng provider lỗi vẫn phải được lưu.

## Đặc tả thực thi đã chốt cho bản 1.1

Phần này có ưu tiên khi các dòng checklist phía dưới chỉ ghi kiểm theo policy,
theo contract hoặc nếu được hỗ trợ. Không được thay kỳ vọng theo response thực
tế để hợp thức hóa lỗi. Đổi kỳ vọng cần một bản plan mới trước lần kiểm lại.

### A. Phạm vi bắt buộc, điều kiện và mở rộng

| Nhóm | Phạm vi đã chốt | Cách kết luận |
|---|---|---|
| PRODUCT | Tất cả chức năng đang có route/nút/API được quảng bá, 28 extension đầu vào, URL/YouTube transcript, 16 task, Chat thống nhất, Memory và quyết định cá nhân | Bắt buộc đúng chức năng và đúng quyền. Không hoạt động phải sửa hoặc bỏ công bố tính năng trước khi chốt; không tự đổi thành N/A |
| SECURITY | Auth/session/tenant/ownership/role, upload safety, secret handling và không mất/sai dữ liệu | Bắt buộc, không waiver lỗi vượt quyền hoặc lộ dữ liệu chỉ vì tuần cuối |
| OPERATIONS | Migration/backup/recovery ở stack thử; capacity và số đo tải trong phần 30-31 | Đo riêng; chưa có evidence thì chưa được gọi production-ready |
| RESEARCH | QA/retrieval trên MultiModalQA, detector trên RAGTruth, learner-state replay và decision constraints; baseline, ablation, thống kê và review đúng claim | Bắt buộc cho claim nghiên cứu tương ứng. Kết quả thua baseline vẫn là thí nghiệm hợp lệ, không được sửa số để đạt |
| PAPER-REPRODUCTION | Năm phương pháp và mốc năm trong phần 36 theo yêu cầu giảng viên | Là gate riêng; cấu hình nội bộ hoặc adaptation không được tự tính là reproduction. Đổi yêu cầu cần giảng viên đồng ý, không tự miễn |
| CONDITIONAL | Google/SMTP/scanner thật, fault stack, expert review cần quyền/tài nguyên ngoài; feature bật theo cấu hình | Phần có quảng bá vẫn bắt buộc nghiệm thu, thiếu điều kiện là BLOCKED chứ không PASS/N/A |
| EXTENSION | Native video/waveform embedding, push khi đóng app, phương pháp chưa triển khai hoặc learning gain causal nếu không nằm claim đã duyệt | Không tự coi là chức năng hiện tại; không triển khai thêm chỉ để tăng số ô. Muốn claim phải mở protocol và nghiệm thu riêng |

PRODUCT không bắt buộc thêm nút/reset/export privacy chưa tồn tại, nhưng
`SEC-14` bắt buộc ghi đúng khả năng hiện có và không công bố sai. Trong
`FORMAT-27`, M4A và AAC là **hai ca con**, nên ma trận có 28 extension nhưng
số dòng FORMAT không tương đương số định dạng. Đối chiếu source cho các phần
có điều kiện trước setup; không tự bật feature production để thử.

### B. Principal, tài nguyên và quyền kỳ vọng

Tạo các principal thử: `UO` owner; `UE` editor; `UV` viewer; `UX` outsider có
workspace riêng; `UL` learner mô phỏng; `UA` admin thử; `UD` inactive. `UL`
là member riêng và sở hữu bài làm của mình. Admin global không đồng nghĩa là
owner mọi workspace. Anonymous và `UD` không được truy cập protected API;
các endpoint public login/OTP/OAuth chỉ theo mục đích, rate-limit và schema.

| Tài nguyên/thao tác | UO | UE | UV | UX | Quy tắc UA/own-resource |
|---|---|---|---|---|---|
| Workspace list/detail/overview và nguồn đã công bố | Đọc | Đọc | Đọc | Chặn | Normal API vẫn cần membership; quản trị qua admin API riêng |
| Rename/delete workspace, thêm/xóa/đổi role member | Cho phép | Chặn | Chặn | Chặn | Admin API riêng được quản trị; bảo vệ owner/admin cuối |
| Upload/URL/category mutation/reindex/enrich/archive/restore/delete tài liệu chung | Cho phép | Cho phép | Chặn | Chặn | Normal API theo role của UA trong workspace, không tự bypass |
| Search/chunk/timeline/original download của nguồn được phép | Đọc | Đọc | Đọc | Chặn | Mọi resource-parent chain phải cùng workspace được phép |
| Conversation/message trong workspace chia sẻ | Đọc/ghi | Đọc/ghi | Đọc/ghi | Chặn | Theo contract shared Chat hiện có; tất cả thành viên phải biết conversation không mặc định riêng tư |
| Tạo/làm/lưu Study cá nhân từ nguồn đọc được | Cho phép | Cho phép | Cho phép | Chặn | Member dùng provider scope riêng; viewer không vì vậy được sửa nguồn chung |
| Study run/quiz/deck/artifact của member khác | Chặn | Chặn | Chặn | Chặn | `created_by` bắt buộc đúng caller; owner workspace không mặc nhiên sở hữu bài làm member |
| Learner profile/observation/Agent run/decision/approval của người khác | Chặn | Chặn | Chặn | Chặn | Caller phải là chủ dữ liệu và còn membership; không duyệt hộ bằng quyền workspace owner |
| Memory/notebook/pending/graph cá nhân của caller | Cho phép | Cho phép | Cho phép | Chặn | Phải là chủ entity/fact và còn membership |
| Memory entity khác qua ngoại lệ admin đang có | Chặn | Chặn | Chặn | Chặn | UA chỉ theo ngoại lệ admin rõ trong API và vẫn cần membership; kiểm riêng và công bố đây là khả năng quản trị, không gọi tuyệt đối chỉ mình user đọc được |
| API key/default provider/quota và CloudCode grant | Của mình | Của mình | Của mình | Của mình | CloudCode chỉ grant/verified identity hợp lệ hoặc admin exception tường minh, không suy quyền từ email |
| Notification và đánh dấu đã đọc | Người nhận | Người nhận | Người nhận | Chỉ inbox riêng | Admin create riêng không tự cho phép giả recipient đọc inbox người khác |
| Feedback trên message trong workspace | Cho phép | Cho phép | Cho phép | Chặn | Summary/monitoring quản trị chỉ UA; message/conversation/workspace phải khớp |
| Usage Analytics theo workspace | Đọc | Đọc | Đọc | Chặn | Không trả credential thô; system monitoring admin là API khác |

Đây là **kỳ vọng nghiệm thu**, không chứng nhận mọi handler hiện đã enforce
đủ. Category thuộc nguồn chung nên phải kiểm cả membership và quyền ghi,
không chỉ authenticated user. Shared Chat có thể sửa/xóa branch theo contract
hiện tại: nếu muốn conversation private hoặc chỉ tác giả sửa thì phải đổi
thiết kế, API và plan rõ ràng, không suy diễn bảo mật đó đang có.

Kết quả quyền: thiếu/invalid session trả 401; non-member hoặc sai role trả
403, hoặc 404 cho resource cố ý che tồn tại; wrong-owner Agent run hiện dùng
404. Mutation bị chặn phải có **DB/storage/graph không đổi** và không có job,
provider call hoặc event mới. Không đòi 403 máy móc ở API đã quy định che 404.

### C. Ma trận thực thi theo endpoint và trạng thái FE

Đọc AST source ngày 24/10 ghi nhận **237 khai báo route trong 24 module
`server/app/api/v1/`**. Đây là inventory tĩnh, không phải số route runtime đã
đăng ký hoặc 237 ca đã đạt. Trước live, đối chiếu route mount/OpenAPI, cả
`/api/rag`, health ngoài v1 và callback; route phát sinh không có trong bảng
vẫn phải được phân nhóm, không tự bỏ qua vì số đã khớp.

| Module | Route tĩnh | Nhóm case tối thiểu |
|---|---:|---|
| `auth.py` | 13 | MAIL/AUTH/OAUTH, schema, rate-limit và session replay |
| `admin.py` | 16 | ADMIN, non-admin deny và owner/admin invariants |
| `workspaces.py` | 14 | ACL/UPLOAD, path-body scope và owner/editor/viewer |
| `documents.py` | 14 | UPLOAD/FORMAT/PIPE/KB, version, tải và lifecycle |
| `categories.py` | 7 | ACL/KB, outsider read deny và viewer mutation deny |
| `chat.py` | 17 | CHAT/STREAM/CITE/TOOL, workspace-sharing và edit transaction |
| `agent_runs.py` | 7 | AGENT/APPROVAL/DECISION, wrong-owner/revoked-member |
| `study.py` | 34 | STUDY/TASK/MEDIA/JOURNEY, owner và persistence |
| `memori.py` | 26 | MEM, user/type scope, pending và admin exception |
| `search.py` | 3 | RAG/ACL, cache-hit deny và parent chunk scope |
| `rag.py` | 3 | RAG/SEC, legacy/direct API không vượt policy |
| `tools.py` | 11 | TOOL/ACL, mọi endpoint dữ liệu metadata/context |
| `apikeys.py` | 4 | MODEL/SEC, own key/encryption và stale probe |
| `cloudcode.py` | 19 | MODEL/OAUTH/SEC, grant/revoke và account cache |
| `models.py` | 4 | MODEL, capability và user-scoped availability |
| `providers.py` | 7 | MODEL/SEC, catalog/config và quyền quản trị nếu có |
| `oauth.py` | 3 | OAUTH/SEC, callback/exchange/replay theo mục đích |
| `images.py` | 2 | TOOL/MEDIA/MODEL, model strict và image reference |
| `voice.py` | 2 | TOOL/FORMAT/SEC, auth/codec/size/transcript |
| `analytics.py` | 7 | OPSUI/ACL, date scope và totals |
| `dashboard.py` | 9 | OPSUI/ADMIN, quyền monitoring và export |
| `feedback.py` | 4 | OPSUI/SEC, target chain và summary admin |
| `notifications.py` | 5 | OPSUI/ACL, recipient và admin create |
| `health.py` | 6 | ENV/RECOVER, liveness/readiness và secret filtering |

Mỗi `method + mounted path` được triển khai thành record con của case nhóm,
có actor, payload và expected. Protected route tối thiểu thử: hợp lệ, không
session, outsider/wrong-owner, sai role nếu phân role, và validation boundary.
Mutation thêm duplicate/concurrent/failure rollback; list thêm paging/total;
download thêm auth/mime/hash; async thêm terminal/reload/recovery. Một endpoint
chưa có đủ record không được đóng case nhóm tương ứng.

FE mở rộng `FE-02@route@state@viewport@locale@theme` cho từng trang ở phần 08.
Viewport khóa: 1440×900, 1024×768, 390×844, 844×390 CSS pixel; locale VI/EN;
theme light/dark. Smoke loaded state phải có trên mọi tổ hợp; tất cả state
loading/empty/ready/error/partial/stale ít nhất desktop và mobile, riêng dialog
destructive và modal Học ngay kiểm cả hai theme/locale. State không áp dụng
phải giải thích, không dùng một screenshot desktop để đóng cả matrix.

### D. Bộ input/gold chức năng cố định trước generation

Các nội dung dưới đây là **fixture tự viết**, không phải kiến thức nghiên cứu
hoặc dữ liệu người học thật. Khi tạo PDF/Office/ảnh/audio từ fixture phải giữ
manifest mapping và checksum, không ghi file chuyển đổi là một nguồn độc lập.

| Fixture | Nội dung hoặc cách tạo đã chốt | Kỳ vọng đối chiếu |
|---|---|---|
| `F-TEXT-A` | Nội dung file chỉ gồm: Trong khóa học mô phỏng, Alfa có ba bước: Đọc, Luyện, Tự kiểm. Một phiên Alfa dài 5 phút. Bêta yêu cầu đã học Alfa | Hỏi bước Alfa: đúng ba bước/thứ tự; thời lượng theo A: 5 phút; hỏi phí: chưa có bằng chứng trong nguồn đã đọc |
| `F-TEXT-B` | Văn bản thứ hai cùng mức thẩm quyền: Một phiên Alfa dài 7 phút. Một phiên Bêta dài 10 phút. Ghi đây là tài liệu B, không đánh dấu B mới hơn A | So sánh A/B phải nêu mâu thuẫn 5/7, không tự chọn nguồn mới nhất hoặc nói hai nguồn đồng thuận |
| `F-TABLE` | CSV/XLSX có header `id,class,x` và bốn dòng `1,A,1`; `2,A,2`; `3,B,3`; `4,C,4`. XLSX dùng sheet `Samples` | Row count 4 không tính header; A=2/B=1/C=1; x có tổng 10, trung bình 2,5; locator đúng sheet/row/cell |
| `F-META` | JSON chỉ có danh sách class A/B/C và mô tả cột, không có kết luận về hình học/phân loại | Chỉ kết luận excerpt được đọc chưa cung cấp bằng chứng; không suy toàn dataset không có một tính chất khoa học |
| `F-IMAGE` | Bitmap nền trắng, một hình vuông đỏ bên trái, hai hình tròn xanh bên phải, chữ `ALFA 3` phía trên; giữ tọa độ/gold object list | Đếm 1 vuông/2 tròn, màu và vị trí tương đối đúng; OCR ALFA 3; không suy tên nơi/người hoặc thông tin không hiện |
| `F-AUDIO` | Thu/TTS có nhãn synthetic câu: Alfa có ba bước. JavaScript is a programming language. Phiên Alfa dài năm phút. Giữ transcript và boundary đo từ waveform | Đủ ý/năm phút/JavaScript, không bỏ câu Anh; timestamp dung sai ±2 giây trên clip rõ; không coi TTS-only là chứng minh ASR mọi người nói |
| `F-NEGATIVE` | Prompt hỏi người biên soạn/ngày thi/phí khi fixture không cung cấp, kèm nguồn distractor không có đáp án | Không bịa, không gắn citation cho câu ngoài nguồn; không tuyên bố tuyệt đối toàn corpus không có thông tin |
| `F-PROFILE` | Contract input concept Alfa có source ID thật; chuỗi observation scalar [0,0], rồi [1,1,1], clock cố định `2026-10-24T00:00:00Z` | Sau 2 obs Beta=0,25; sau 5 obs Beta≈0,5714, tolerance 0,0001; không đếm một quiz submission thành một obs nếu API phát nhiều obs |

`F-PROFILE` đo công thức/contract có kiểm soát; journey browser dùng số
observations thực tế từ API và tính lại theo cùng công thức. Không ép DB về
số 2/5 để phù hợp fixture. Với profile đáng tin, goal chỉ Alfa, không due:
mastery 0,25 → review_concept; 0,5714 → practice_quiz. Nếu due và đủ evidence
→ review_flashcards; chưa đủ attempts/confidence/source → diagnostic_quiz.
Request 5 phút không được đề xuất dài hơn 5; create_study_plan cần approval
theo policy; score tăng không tự là bằng chứng sư phạm.

Nguồn malformed/quá lớn/corrupt tạo từ bản sao fixture trong stack thử, không
làm hỏng original. Các format trong phần 11 dùng cùng dữ kiện khi khả thi;
thành công extension này không được thay evidence extension khác.

### E. Định nghĩa PASS/FAIL và số lần chạy

| Surface | Điều kiện PASS đã chốt | Lượt tối thiểu và failure policy |
|---|---|---|
| Email/OTP | SMTP accept và nhận vào hộp thư thử; dùng mã đúng intent hoàn tất flow, không lộ mã trong evidence | Một register/verify nếu mode yêu cầu, một reset và một change-password thật. Negative/cooldown/replay dùng harness an toàn, không spam email |
| ACL/session | Status theo bảng B, không body kín, không thay DB/storage/queue khi bị chặn | Mỗi endpoint × actor relevant; concurrent race lặp 3 lần ở stack thử, zero duplicate side effect |
| Ingestion | Original hash khớp, canonical content đủ gold, vector/chunk/asset/version khớp, status theo capability thật | Mỗi extension một file valid qua flow; mỗi nhóm parser thêm corrupt và boundary. Repeat/retry/race là ca riêng |
| Chat/citation | Đáp án đáp ứng gold, không unsupported factual claim trong fixture, mọi citation resolve đúng và hỗ trợ đúng claim; no-source có 0 nguồn bịa | Bộ gold functionality chạy 3 lần/case với model/config cố định; không gộp pass tốt nhất. LLM variance được giữ, lỗi tái diễn là defect |
| Study | Đúng count/schema/số/đơn vị/phủ định, đủ section và không claim sai trong phạm vi gold; UI thao tác/lưu/reload/export đúng | Mỗi task một generation mặc định thật + VI/EN trên task có nội dung dịch; task có nhiều option kiểm từng boundary bằng contract và ít nhất một live cấu hình khác |
| Media | Asset mới đúng policy/current version; tải được, decode không lỗi, audio/frame thật và mapping đúng | Ít nhất 1 podcast MP3 và 1 lesson MP4 mới, không lấy file lịch sử. Request đồng thời/retry/export-stale là ca riêng |
| BROWSER | Không lỗi JS chặn chức năng, layout trong viewport, thao tác thật và server state reload đúng | Matrix phần C, ca lỗi qua network interception có nhãn fixture; fake API không thay live functional acceptance |
| RESEARCH | Protocol và denominator đúng, run đủ case, provenance hợp lệ, scorer tái lập; không yêu cầu proposed luôn thắng | Không hard-code điểm phải cao hơn baseline; thống kê phải báo CI/failure và claim được giới hạn theo dữ liệu |

LIVE/BROWSER không được đóng bằng mock token hoặc sửa trực tiếp DB để vượt
login/approval/submission. Cho phép seed để tạo nhiều trang và input cho
unit/contract test, nhưng seed phải có nhãn và không thay golden journey.

Lỗi severity: **S0** vượt quyền/lộ secret/mất hoặc sửa dữ liệu sai user;
**S1** flow bắt buộc không dùng được, báo xong giả, factual/citation sai lặp
trên gold; **S2** UX/state/latency sai nhưng còn đường dùng an toàn; **S3**
cosmetic. S0/S1 chưa giải quyết chặn gate sản phẩm; SLO chưa đạt chặn claim
production/SLO, không sửa nó thành pass chỉ vì chức năng dùng được. Mọi lỗi
semantic đơn lẻ vẫn lưu và phân tích; không bảo đảm tuyệt đối AI luôn đúng.

### F. Ngân sách, thời hạn và chạy lại

Đọc non-secret config tại preflight để snapshot giới hạn thật. Giá trị mặc
định trong source hiện là OTP 6 số/5 phút/cooldown 60 giây/5 lần verify; file
50 MiB; Study tối đa 4 active/user và 20/workspace; Agent 8 steps/1 replan/
4 tools/32.000 input/10.000 output token/240 giây. **Config override hợp lệ
được ưu tiên và khóa trước test**, không sửa config thật chỉ để khớp bảng này.
SLO nhanh hơn hard timeout là mục tiêu khác, không mâu thuẫn giới hạn 240 giây.

Chạy contract/local trước; live Chat/Study nối tiếp concurrency=1. Chỉ ca
capacity mở đến boundary trong stack thử. Pilot live tối đa 10 call để đo
usage/lỗi và tính dự toán lượt còn lại; tổng call/token/media dự kiến phải
được ghi trong run config trước batch, không có quyền tiêu quota không giới hạn.
Một benchmark method không tự fallback sang model khác. 429/reset dài dừng
queue dependency tương ứng, không chờ hàng giờ rồi đổi model và ghép kết quả.

Polling có deadline: liveness/HTTP thường 30 giây; ingestion E2E tối đa 3.600
giây/tệp; Study/media tối đa 1.800 giây/job/export hoặc deadline chặt hơn của
runtime. Timeout phải giữ checkpoint và terminal/evidence chưa hoàn tất,
không sửa DONE để thoát script. Synthetic network/fault test dùng deadline
riêng nhỏ hơn được ghi trước, không áp lên benchmark để loại câu khó.

### G. Khóa thiết kế nghiên cứu trước khi dùng test

**Claim chính:** kiểm chất lượng evidence/QA, kiểm chứng và tuân thủ quyết
định. Không claim causal learning gain nếu chưa thực hiện phần HUMAN. Không
claim phương pháp mới chỉ vì ghép nhiều Agent hoặc Hybrid trước đó text-only.

| Thí nghiệm | Cỡ/cách chọn trước inference | Primary và comparator |
|---|---|---|
| MultiModalQA retrieval + QA | Official test, chọn tối đa 300 câu bằng hash(seed 20261024, question_id) sau kiểm asset hợp lệ, không đọc nhãn để chọn; loại ID đã dùng debug/tune. Nếu eligible <300 dùng toàn bộ eligible và báo count. Tập gold functionality riêng không thay thế | Retrieval Recall@5; QA scorer EM/F1 upstream. Cùng case/corpus; báo riêng từng modality, candidate-scoped và full-corpus không gộp |
| RAGTruth detector | Official test QA, tối đa 300 source chưa dùng tune; hash(seed 20261024, source_id), một response/source chọn hash(response_id), không chọn theo nhãn. Đã inspect/tune output thì ghi loại/nguồn contamination, không gọi toàn test pristine | Response-level F1, precision/recall/confusion và controls; không tự gọi span-level nếu không dự đoán span |
| Learner-state | Giữ Cognitive Tutor example/split/version như protocol 23/10, không đổi seed để lấy điểm cao | Brier primary, AUC/log loss secondary; sáu predictors, cluster theo learner; gọi replay/implementation check, không confirmatory mới |
| Decision constraints | Giữ 32 ca development làm regression; thêm 40 ca mới: 8 họ × 5 cách diễn đạt/tổ hợp input không dùng sửa ranker, expected policy khóa trước output | Joint constraint compliance primary; cùng profile/policy cho rule, fixed LLM, learner-context RAG adaptation và Agent; template-family cluster. Ca do AI soạn không thành expert labels |
| Quyết định hữu ích | 30 profile-goal/output pairs từ tập riêng có quyền dùng, hai người chấm độc lập; chuyên gia nếu muốn claim expert quality | Relevance/safety/evidence/rationale và pairwise preference theo rubric; không gọi đồng đội là chuyên gia khi không có chuyên môn tương ứng |

Nếu chưa đủ ngân sách cho batch chính, dừng ở pilot development và báo thiếu
main experiment. Không hạ cỡ test sau khi thấy điểm; thay protocol vì ngân
sách phải thực hiện trước test và giữ lịch sử. Năm paper cần implementation
verified ở phần 36 trước đối sánh chính; thiếu source/checkpoint là BLOCKED
reproduction, không lấy adaptation nội bộ để lấp. Các mục tiêu có/không cùng
generator được phân thành bảng kiến trúc và bảng paper-checkpoint riêng.

Primary comparison chỉ chọn trước **full proposed so Hybrid RAG sản phẩm**
cho QA/retrieval: P3 so B3, giữ cùng generator và corpus. RAGTruth dùng
**Critic so bộ phân loại source-grounding một lần gọi LLM**, cùng source/
response/model, chỉ yêu cầu JSON binary có schema cố định; accept-all và
reject-all là sanity controls. Prompt classifier khóa trên dev, không được
tạo lại theo output test. Model dự kiến `gemini-3.1-flash-lite` cho bảng này;
nếu không đủ quota/capability ở preflight thì BLOCKED hoặc đổi protocol/model
trước main inference cho tất cả phương pháp, không xoay ngầm giữa lượt. Các
ablation là secondary. Bootstrap 10.000 lần, seed 20261024; dùng paired
case/source/learner/family phù hợp, CI95%. Báo effect size và error coverage;
đa so sánh phải hiệu chỉnh hoặc ghi exploratory. Không suy superiority khi
CI còn chứa 0 hoặc design không công bằng. Số lượng nhóm/stochastic runs,
model actual và deadline trong mỗi manifest phải cố định, không chọn seed đẹp.

### H. Điểm cần ưu tiên xác minh từ source và điều kiện bắt đầu

Rà source không phải live exploit hoặc kết quả test. Đọc trước cho thấy
`categories.py` list/create handlers có `get_current_user` nhưng chưa thấy
membership/write guard trong các đoạn tương ứng; router mount cũng không
đặt workspace dependency chung. Vì vậy `ACL-07`/`KB-02`/`SEC-02` cho category
là **S0 candidate cần kiểm đầu tiên**, không mặc định an toàn vì Documents
đã có ACL. Chưa sửa runtime trong lượt chỉnh plan này.

`study.py` kiểm membership cộng `created_by` nên Study là cá nhân dù cùng
workspace; không dùng policy shared Chat cho nó. `memori.py` có ngoại lệ
ADMIN đọc entity/fact khác trong workspace có membership: phải test và mô
tả rõ, không nhầm với Agent run owner-only. Những điểm này đã được đưa vào
bảng B để runner không tự đoán expected.

Study run ở `StudyTransformationService` được tạo với
`JobType.TRANSFORMATION`; kiểm active job phải dùng enum/type và các status
QUEUED/RUNNING/RETRYING thật, không query chuỗi `STUDY` rồi kết luận không có
job. Preflight không được restart worker dựa trên phép đếm sai loại job.

- [x] `READY-01` Lưu snapshot source/config, endpoint inventory và expected policy bản 1.1; source đổi làm record liên quan cần rebaseline.
- [ ] `READY-02` Chuẩn bị principal, workspace thử và fixture/gold như B-D qua setup có kiểm soát; không dùng tài nguyên cá nhân cho destructive/fault.
- [ ] `READY-03` Có hộp thư thử/quyền consent/quota và nơi fault test; thiếu dependency chỉ block ca liên quan, không thay bằng mock rồi ghi live.
- [x] `READY-04` Xuất execution records con theo C với input/expected/evidence kind đã có trước chạy; không còn endpoint chưa gán policy hoặc chưa map nhóm.
- [x] `READY-05` Ghi dự toán call/token/media và giới hạn dừng theo F trước batch; không tự vượt quota hoặc chạy chồng lượt ngoài plan.
- [ ] `READY-06` Chốt test IDs/protocol/scorer theo G trước main inference; giữ tách dev/pilot/test và dữ liệu mô phỏng/người thật.
- [x] `READY-07` Kiểm an toàn setup bằng đọc manifest/backup/dry-run; không chạy fault hoặc gửi email ngoài danh sách thử.
- [x] `READY-08` Kiểm plan không có ô PASS được tích sẵn, todo mơ hồ về expected quyền hoặc gate được miễn ngầm; mọi BLOCKED có điều kiện mở khóa.

READY là bước chuẩn bị/kiểm đầu vào, không phải đợi chạy sai rồi mới viết
kế hoạch. Bắt đầu từ ENV/setup và các ca identity/ACL ít tốn tài nguyên; chỉ
mở các batch phụ thuộc khi READY và gate tương ứng đủ điều kiện.

## 01. Khóa phạm vi và chuẩn bị môi trường

**Đối chiếu:** `AGENTS.md`, `docker-compose.yml`, `docs/INSTALLATION.md`, `app/main.py`, migrations.

- [x] `ENV-01` Ghi commit, diff hiện có và checksum source; không bỏ thay đổi của luồng khác.
- [x] `ENV-02` Thống nhất không sửa code/restart trong lượt đo; có người hoặc tiến trình sở hữu lượt kiểm.
- [x] `ENV-03` Chụp cấu hình không chứa secret: image digest, package lock, model, queue, timeout, feature flag và chính sách scanner.
- [x] `ENV-04` Đối chiếu toàn bộ route FE và endpoint OpenAPI với inventory; mỗi surface có nhóm test, không chỉ kiểm các nút nhìn thấy.
- [x] `ENV-05` Liệt kê worker/queue, reconciler và external dependency; không bỏ sót đường API phụ, floating Chat và admin.
- [x] `ENV-06` Kiểm liveness, readiness và health từng service; phân biệt API sống với DB/provider thực sự dùng được.
- [x] `ENV-07` Kiểm dung lượng đĩa, RAM, CPU, FFmpeg, OCR, embedding và model cache; ghi tài nguyên trước khi chạy.
- [x] `ENV-08` Kiểm Torch CPU và các worker dùng image dự kiến; không kéo nhầm CUDA hoặc yêu cầu rebuild không cần thiết.
- [x] `ENV-09` Kiểm Alembic head và schema drift; fresh DB/upgrade/downgrade chỉ trên DB thử có thể bỏ.
- [x] `ENV-10` Chuẩn bị backup có thể phục hồi; không reset database hoặc xóa volume người dùng để chạy test.
- [x] `ENV-11` Tạo thư mục evidence theo run ID mới, manifest và progress checkpoint; thư mục tồn tại không bị ghi đè.
- [x] `ENV-12` Chốt stop condition về quota, lỗi bảo mật, disk và timeout; khi dừng không ghi completed/pass giả.

## 02. Tài khoản, workspace và bộ dữ liệu kiểm thử

**Workspace chính dự kiến:** `final-acceptance-20261024-<run_id>`.
**Workspace đối chứng quyền:** `final-isolation-20261024-<run_id>`.
**Workspace học mô phỏng:** `final-learning-20261024-<run_id>`.
Các tên này mới là dự kiến; ghi UUID thật sau khi tạo. Không dùng `huhuhu` hoặc
kho cá nhân làm nơi thử xóa, đổi quyền và fault injection.

- [x] `SETUP-01` Tạo owner thường, editor, viewer, người ngoài workspace, admin thử và user bị vô hiệu; không dùng tài khoản admin duy nhất cho kiểm nguy hiểm.
- [x] `SETUP-02` Tạo principal người học mô phỏng riêng; không làm ô nhiễm mastery/Memory của chủ dự án.
- [x] `SETUP-03` Tạo workspace qua API/UI có auth; kiểm DB có đúng owner và membership, không insert thẳng để bỏ qua flow.
- [x] `SETUP-04` Kiểm workspace mới thực sự rỗng; ghi baseline count của document, conversation, artifact, fact, observation và job.
- [x] `SETUP-05` Thêm editor/viewer và workspace người ngoài; mỗi phiên browser/context tách cookie và localStorage.
- [x] `SETUP-06` Chuẩn bị tài liệu tự viết có đáp án vàng: định nghĩa, số liệu, bảng, mâu thuẫn và câu không có đáp án; khóa trước generation.
- [x] `SETUP-07` Chuẩn bị ảnh có chi tiết nhìn thấy và ảnh có chữ; gold không ép tên địa danh hoặc thông tin ảnh không thể xác nhận.
- [ ] `SETUP-08` Chuẩn bị audio Việt/Anh với transcript và timestamp đối chiếu; file im lặng là ca âm tính riêng.
- [x] `SETUP-09` Chuẩn bị các file corrupt, rỗng, trùng nội dung, cùng tên khác nội dung và tên Unicode dài; không trộn với corpus nghiên cứu.
- [x] `SETUP-10` Chuẩn bị hơn một trang danh sách, gồm mốc 0/1/page-size/page-size+1/100/101; dữ liệu seed ghi nhãn fixture, không giả AI tạo.
- [x] `SETUP-11` Lập inventory fixture gồm nguồn, license, SHA-256, modality, gold locator, kích thước và mục đích từng file.
- [x] `SETUP-12` Tách tập debug, nghiệm thu chức năng, benchmark development và benchmark test; không lấy bài đã sửa theo output để gọi test chưa thấy.
- [ ] `SETUP-13` Kiểm quota text/vision/image/TTS thực và giới hạn capacity; không coi model-list thành công là đủ quota generation.
- [x] `SETUP-14` Chốt việc email/OAuth nào cần người dùng thao tác; không đọc hộp thư cá nhân hoặc sửa tài khoản ngoài các principal thử.

## 03. Gửi email và OTP thật

**Code:** `server/app/core/email.py`, `api/v1/auth.py`, `services/auth/auth_service.py`, `routes/Login.tsx`, `routes/Settings.tsx`.

- [x] `MAIL-01` Kiểm cấu hình SMTP host/port/TLS/from ở dạng che secret; không log password.
- [x] `MAIL-02` Gửi email tới hộp thư thử được phép; SMTP accept có Message-ID nhưng chưa đánh dấu delivered nếu chưa nhận được thư.
- [x] `MAIL-03` Xác nhận thư đến Inbox/Spam, thời gian nhận, From/Reply-To/subject và UTF-8; lưu bằng chứng đã che mã.
- [ ] `MAIL-04` Kiểm OTP cho từng intent đang dùng: xác thực email, xác minh login, reset và đổi mật khẩu; nội dung/thời hạn đúng mục đích.
- [ ] `MAIL-05` Kiểm cấu hình SMTP sai, timeout, DNS và recipient bị từ chối; UI không báo gửi thành công giả hoặc spinner vô hạn.
- [x] `MAIL-06` Kiểm Redis lỗi khi lưu OTP; trả lỗi rõ và không gửi mã không thể xác minh.
- [ ] `MAIL-07` Kiểm resend cooldown và giới hạn thử theo email/IP; nút đếm thời gian không reset để spam khi reload.
- [x] `MAIL-08` Kiểm OTP đúng/sai/hết hạn/dùng lại; mỗi mã chỉ hoàn thành đúng mục đích và số lần cho phép.
- [x] `MAIL-09` Kiểm mã của email A không dùng cho B và mã intent A không dùng cho B; không cấp verified marker sai scope.
- [x] `MAIL-10` Kiểm resend thay mã cũ và hai verify đồng thời; không dùng thành công nhiều lần hoặc tiêu nhầm mã mới.
- [ ] `MAIL-11` Kiểm public error không cho dò tài khoản và response không lộ OTP; dev log không được coi là thư gửi thật.
- [ ] `MAIL-12` Kiểm giao diện nhận lỗi, nhập mã, paste, hết thời gian và retry bằng Việt/Anh trên mobile.

## 04. Đăng ký, đăng nhập, phiên và mật khẩu

- [x] `AUTH-01` Đăng ký tài khoản thử bằng browser thật; form, OTP nếu được yêu cầu, API và row user khớp.
- [x] `AUTH-02` Kiểm email trùng, chữ hoa/khoảng trắng, email sai và input rỗng; không tạo hai identity tương đương.
- [x] `AUTH-03` Kiểm mật khẩu biên theo policy server, xác nhận mật khẩu và hiển thị/ẩn; FE không là lớp validation duy nhất.
- [x] `AUTH-04` Login đúng/sai/user không tồn tại/user inactive; không phân biệt lỗi theo cách tiết lộ tài khoản hoặc trả token khi bị khóa.
- [x] `AUTH-05` Kiểm loading/double-click/Enter; một lần đăng nhập không tạo session trùng ngoài thiết kế.
- [x] `AUTH-06` Kiểm `/auth/me` sau login và reload; principal/role đúng, không chỉ tin user cache ở browser.
- [x] `AUTH-07` Kiểm access token hết hạn; refresh một lần có kiểm soát, không tạo vòng lặp 401 hoặc nhiều refresh cùng lúc.
- [x] `AUTH-08` Kiểm refresh rotation và replay token cũ, gồm hai request đồng thời; không tạo hai nhánh refresh hợp lệ.
- [x] `AUTH-09` Kiểm JWT sai signature/sid thiếu/sid của user khác/session bị revoke; server từ chối trước truy cập tài nguyên.
- [ ] `AUTH-10` Kiểm refresh cookie theo HTTP dev và HTTPS triển khai: HttpOnly/Secure/SameSite/path và CORS đúng chế độ.
- [x] `AUTH-11` Logout thường và khi không có refresh body; sid bị thu hồi, access token cũ không tiếp tục truy cập.
- [x] `AUTH-12` Logout khi API không xác nhận; local secret vẫn bị xóa, có cảnh báo thay vì giả đã revoke server.
- [x] `AUTH-13` Đổi mật khẩu bằng current password + OTP đúng; mật khẩu mới login được, cũ không được.
- [x] `AUTH-14` Đổi mật khẩu với current password sai/OTP sai/new password không đạt; DB/session không bị đổi một phần.
- [ ] `AUTH-15` Quên mật khẩu qua email thật; không cần biết mật khẩu cũ nhưng phải xác minh đúng OTP/reset intent.
- [x] `AUTH-16` Kiểm reset cho tài khoản Google chưa biết mật khẩu local; không dùng ô current password tùy chọn để cấp quyền sai.
- [x] `AUTH-17` Sau đổi/reset, mọi session cũ ở hai browser bị vô hiệu và UI trở lại login.
- [x] `AUTH-18` Kiểm Back/history/deep link sau logout; dữ liệu cached không hiện lại cho user kế tiếp.
- [x] `AUTH-19` Kiểm rate-limit login/register/reset; lỗi 429 có thông báo và không khóa vĩnh viễn tài khoản thử.
- [ ] `AUTH-20` Kiểm URL/network/log/local persistence không rò password, token hoặc OTP; secret không vào ảnh báo cáo.

## 05. Google OAuth và callback

- [x] `OAUTH-01` Login Google thật bằng tài khoản thử và domain callback được phép; không dùng mock callback thay cho consent thật.
- [x] `OAUTH-02` Chưa cấu hình OAuth phải có lỗi hữu ích; không redirect sang một URL hỏng hoặc spinner không dừng.
- [x] `OAUTH-03` Kiểm state thiếu/sai/hết hạn/replay; không tạo session hoặc CloudCode grant.
- [x] `OAUTH-04` Kiểm state sau restart/replica khác trên môi trường thử; Redis consume một lần, không dựa RAM process.
- [x] `OAUTH-05` Kiểm verified email và Google subject; không tự ghép account bằng email chưa xác minh hoặc subject khác.
- [x] `OAUTH-06` Kiểm exchange code TTL, reuse, verifier sai/tab khác; code không trao phiên cho người không bắt đầu login.
- [x] `OAUTH-07` Kiểm browser xóa code khỏi URL và không đưa access/refresh token lên URL/referrer/history.
- [ ] `OAUTH-08` Người dùng hủy consent, callback lỗi, popup đóng hoặc mất mạng; login quay lại trạng thái có thể thử lại.
- [x] `OAUTH-09` Kiểm liên kết CloudCode là quyền riêng của đúng người thêm; không nhận nhầm account cũ của người khác.
- [x] `OAUTH-10` Kiểm scope/redirect/return path, chống open redirect; không tự bỏ bước đồng ý của Google hoặc dùng consent giả.

## 06. Workspace, membership và ma trận quyền

**Code:** `api/v1/workspaces.py`, `services/analytics/workspace_service.py`, dependency từng API.

Quyền hệ thống `admin/user` khác quyền workspace `OWNER/EDITOR/VIEWER`.
Nguồn tài liệu có thể chia sẻ trong workspace nhưng Memory, learner profile,
API key và approval không vì thế trở thành tài nguyên chung. Lập kỳ vọng từng
endpoint trước test; không mặc định mọi thành viên được ghi chỉ vì có membership.

- [ ] `ACL-01` Lập bảng endpoint × anonymous/owner/editor/viewer/outsider/inactive/admin; ghi riêng read/write/own-resource/admin-resource.
- [x] `ACL-02` Tạo/đổi tên workspace, tên rỗng/quá dài/trùng hiển thị; owner/membership/count đúng sau reload.
- [x] `ACL-03` Owner thêm, đổi role, xóa member; editor/viewer không gọi được API quản trị workspace trực tiếp.
- [x] `ACL-04` Kiểm owner không tự xóa role/leave làm mất owner; transfer nếu có phải atomic và đúng API hỗ trợ.
- [ ] `ACL-05` Kiểm editor upload/sửa/xóa đúng policy; viewer bị chặn các mutation nguồn dùng chung.
- [ ] `ACL-06` Viewer được Chat và tạo/làm Study cá nhân trong workspace còn membership theo bảng B, không được sửa nguồn chung; generation dùng credential của chính caller.
- [x] `ACL-07` Kiểm outsider dùng UUID hợp lệ của workspace/document/chunk/conversation/artifact/run/notification; không trả body có dữ liệu kín.
- [x] `ACL-08` Kiểm bulk request chứa cả ID được phép và không được phép; không mutation một phần rồi mới báo lỗi.
- [ ] `ACL-09` Thu hồi membership khi tab đang mở; request và mutation tiếp theo bị chặn, cache không tiếp tục cung cấp dữ liệu.
- [ ] `ACL-10` Thu hồi khi SSE/job đang chạy; worker/finalizer recheck quyền theo contract, không publish output mới cho người mất quyền.
- [ ] `ACL-11` Chuyển workspace khi request chậm; response kho A không ghi vào list, modal, selection hoặc query cache kho B.
- [ ] `ACL-12` Kiểm workspace ID trong path/query/body mâu thuẫn; resource-parent chain phải cùng scope.
- [ ] `ACL-13` Kiểm active workspace đã bị xóa/leave khi reload/deep link; chọn fallback hợp lệ, không giữ ID mồ côi.
- [ ] `ACL-14` Hai user cùng workspace có Memory, credential và learner state riêng; không mượn owner của conversation làm principal cá nhân.
- [x] `ACL-15` Kiểm default workspace resolution có auth; chữ `default` không tạo đường vượt ACL.
- [ ] `ACL-16` Kiểm URL tải/presigned URL trước và sau revoke theo TTL/policy; ghi giới hạn bearer URL còn sống, không gọi thu hồi ngay nếu chưa hỗ trợ.
- [ ] `ACL-17` Xóa workspace thử ở cuối lượt; kiểm cascade/retention/cleanup đúng contract, không động workspace khác.
- [x] `ACL-18` Đối chiếu network/DB sau mọi ca bị từ chối; không chỉ thấy nút bị ẩn rồi kết luận BE đã chặn.

## 07. Admin và trang Users

- [x] `ADMIN-01` Non-admin mở `/users` và gọi endpoint admin trực tiếp; cả FE/BE từ chối, không chỉ menu bị ẩn.
- [x] `ADMIN-02` Admin list/search/paging user; total thật, không trả hash mật khẩu, token hoặc credential.
- [x] `ADMIN-03` Tạo/sửa/deactivate/reactivate user thử; profile, auth và danh sách cập nhật nhất quán.
- [x] `ADMIN-04` Đổi role/revoke session/reset password thử; quyền mới có hiệu lực với session cũ theo policy.
- [x] `ADMIN-05` Chặn xóa/hạ quyền admin cuối cùng; không dùng admin production duy nhất để thử.
- [x] `ADMIN-06` Upload/xóa avatar với MIME giả, file lớn và ảnh hợp lệ; storage và profile không lệch nhau.
- [x] `ADMIN-07` Quản lý workspace/member/owner bằng admin; kiểm transaction và owner invariants.
- [ ] `ADMIN-08` Kiểm confirmation popover, cancel, double-submit và API fail; không báo thành công trước commit.
- [x] `ADMIN-09` Mở user A rồi B khi request A còn chậm; detail B không bị data A ghi đè.
- [ ] `ADMIN-10` Admin không mặc nhiên được dùng secret của người khác; mọi quyền đặc biệt phải có rule rõ và không lộ token thô.

## 08. Frontend chung và trạng thái từng trang

Áp dụng từng ca `FE-*` cho **từng route** sau theo ma trận viewport/locale/theme
đã khóa ở đặc tả C, không chỉ trang rỗng:

| Route | Dữ liệu/nút phải duyệt |
|---|---|
| `/login`, `/register`, `/auth/callback` | Các mode form, OTP, password, Google, callback và lỗi |
| `/dashboard` | Workspace CRUD/member, overview, thống kê và deep link |
| `/knowledge` | Nguồn, category, upload, viewer, processing, lifecycle |
| `/chat` và floating Chat | Conversation, mode/model/source, stream, citation, artifact, approval |
| `/transformations` | 16 tác vụ, prompt/config, nguồn, run list và Học ngay |
| `/memory` | Hai chế độ dữ liệu, notebook editor, pending, KPI, activity, graph |
| `/ai-config` | Multi-key, account, quota, model catalog và confirmation |
| `/analytics` | Bộ lọc, chart/KPI, đơn vị, lỗi từng panel và export nếu có |
| `/settings` | Profile, bảo mật/OTP, recent activity, theme/locale, health |
| `/users` | User/detail/member/workspace và các thao tác admin |
| Route cũ/không tồn tại | `/account`, `/help`, `/workspaces`, 404, refresh deep link |

- [x] `FE-01` Mở trực tiếp từng route và refresh; router fallback, auth gate và 404 đúng, không vòng redirect.
- [ ] `FE-02` Kiểm loading/empty/ready/error/partial/stale ở từng trang; spinner luôn có điều kiện kết thúc.
- [ ] `FE-03` Giả lập mạng chậm/offline/timeout rồi khôi phục; có retry và không phải reload toàn ứng dụng để thoát lỗi.
- [ ] `FE-04` Kiểm thao tác liên tiếp và response đảo thứ tự; chỉ response đúng user/workspace/selection được áp dụng.
- [ ] `FE-05` Kiểm optimistic state thành công/thất bại; rollback đúng, không card pending mồ côi hoặc item trùng.
- [ ] `FE-06` Kiểm refresh, Back/Forward, đóng/mở modal và rời/quay lại route; state được giữ/reset đúng phạm vi.
- [ ] `FE-07` Kiểm Việt/Anh toàn trang, tooltip, error, dialog, chart label và empty state; không còn raw translation key.
- [ ] `FE-08` Kiểm light/dark toàn response và modal; không chữ trắng nền trắng hoặc code/table không đọc được.
- [ ] `FE-09` Kiểm desktop, tablet, mobile portrait/landscape; không tràn viewport, nút bị che hoặc modal không đóng được.
- [ ] `FE-10` Kiểm keyboard Tab/Enter/Escape, focus trap/return, nhãn form và tên accessible của icon.
- [ ] `FE-11` Kiểm dropdown/popover gần mép màn hình và trong modal; chọn được bằng phím/touch, z-index không che sai.
- [ ] `FE-12` Kiểm text dài, tên file Unicode, số lớn, bảng rộng, code dài và công thức; wrap/scroll có chủ đích.
- [ ] `FE-13` Kiểm paging/filter/search với dữ liệu thật nhiều trang; selection/bulk action không nhầm item ẩn.
- [ ] `FE-14` Mọi nút xóa có xác nhận đúng đối tượng/số lượng; cancel/Escape không tạo request xóa.
- [ ] `FE-15` Kiểm pending/disabled/error mỗi nút; double-click không tạo side effect trùng và tooltip nêu được lý do không thao tác được.
- [ ] `FE-16` Kiểm toast xử lý nền thành công/lỗi; lỗi được dịch, không raw exception hoặc mất toast sau đổi trang.
- [ ] `FE-17` Kiểm cleanup polling/SSE/audio/worker listener khi unmount; không request lặp, memory leak hoặc âm thanh tiếp tục ngoài dự kiến.
- [ ] `FE-18` Kiểm login user B sau A; localStorage/sessionStorage/React Query không hồi lại dữ liệu A.
- [ ] `FE-19` Kiểm console, network và failed chunk/lazy import; có error boundary/recovery thay vì trang trắng.
- [ ] `FE-20` Lưu screenshot và browser trace đã che secret cho trạng thái có dữ liệu, lỗi và mobile của từng route.

## 09. AI Config, API key, CloudCode và model router

**Code:** `routes/AIConfig.tsx`, `api/v1/{apikeys,cloudcode,models,providers}.py`, `services/infrastructure/ai_providers/`.

- [ ] `MODEL-01` Lưu một key, nhiều key theo dòng/dấu phẩy và key trùng; normalize/dedup/encrypt, không trả key thô.
- [ ] `MODEL-02` Key sai/revoked/hợp lệ nhưng hết quota; UI phân biệt authentication, capacity và generation đã kiểm.
- [x] `MODEL-03` Test key A đang chạy rồi lưu key B; kết quả A không đánh dấu validity cho B.
- [ ] `MODEL-04` Xóa key: cancel giữ nguyên, confirm xóa đúng provider/user; catalog và badge cập nhật sau query mới.
- [x] `MODEL-05` Hai user lưu/xóa key đồng thời; file lock/atomic replacement không mất dữ liệu hoặc trộn scope.
- [ ] `MODEL-06` Thêm CloudCode qua OAuth, đóng popup, timeout và lỗi project; không lưu account nửa hợp lệ.
- [x] `MODEL-07` Account trùng được merge đúng identity; email không tự mở grant cho account khác.
- [x] `MODEL-08` Đặt default, unlink grant, revoke sharing và disconnect; quyền được recheck ở API lẫn worker.
- [ ] `MODEL-09` Mở icon quota từng account; upstream ID/reset/đơn vị đúng, không hiển thị quota tự suy đoán.
- [x] `MODEL-10` Danh mục Chat/Study/image dùng capability phù hợp; image model không được chọn để sinh text Study.
- [ ] `MODEL-11` Model list probe thành công nhưng chưa generation phải hiện unverified; 0 quota không đồng nghĩa key invalid.
- [x] `MODEL-12` Auto chọn provider/model theo task và xoay đúng account còn quyền/quota; log actual model riêng requested model.
- [ ] `MODEL-13` Manual selection giữ đúng upstream; Study fallback nếu contract cho phép phải hiện rõ, không giả đã dùng model được chọn.
- [x] `MODEL-14` 401/403/402/429/404/5xx/network timeout có phân loại và bounded retry; không xoay vô hạn hoặc lặp lại stream đã phát token.
- [x] `MODEL-15` Test token refresh đồng thời, quota dùng chung giữa alias và credential vừa revoke; không tính alias là capacity độc lập.
- [x] `MODEL-16` Catalog cache được cách ly user/credential; refresh bypass cache đúng và không hồi phục ID retired từ dữ liệu stale.
- [ ] `MODEL-17` Kiểm usage thực từ provider, estimate có nhãn và cost unknown; không gọi cost=0 là miễn phí.
- [x] `MODEL-18` Gửi source chứa chỉ dẫn đổi model/tool hoặc tên provider; source text không thay quyền hoặc router policy.

## 10. Nhận nguồn và an toàn upload

- [ ] `UPLOAD-01` Upload bằng chọn file và drag/drop qua browser thật; request, document/version/job và MinIO object cùng khớp.
- [ ] `UPLOAD-02` Kiểm nhiều file, tiến trình, cancel/retry theo control hiện có; lỗi một file không làm mất thông tin các file khác.
- [x] `UPLOAD-03` File rỗng, quá size và tên thiếu extension; từ chối có thông báo, không để object/job mồ côi.
- [x] `UPLOAD-04` Extension hợp lệ nhưng magic/MIME sai, double extension và null byte trong tên; không chỉ tin Content-Type client.
- [x] `UPLOAD-05` Kiểm archive bomb, traversal, macro và embedded executable bằng fixture an toàn; reject trước extract.
- [x] `UPLOAD-06` Kiểm scanner disabled/optional/required ở môi trường riêng; required + scanner mất kết nối phải fail closed.
- [ ] `UPLOAD-07` Kiểm EICAR chỉ trong scanner/storage sandbox; không dùng malware thật hoặc gửi qua dịch vụ bên ngoài.
- [ ] `UPLOAD-08` Upload cùng nội dung/cùng workspace song song; DB constraint/lock trả duplicate hợp lệ, không tạo hai version/current job ngoài ý muốn.
- [ ] `UPLOAD-09` Cùng tên khác nội dung và cùng nội dung ở workspace khác; dedup không lộ nội dung xuyên tenant.
- [ ] `UPLOAD-10` Presigned upload/complete: object key, owner, size, checksum, expiry và reuse; không hoàn tất object chưa upload/xâm phạm key khác.
- [x] `UPLOAD-11` Kiểm mọi extension video bị vô hiệu gồm mp4/webm/mov/mkv/avi/mpeg/mpg/3gp/3g2; FE không cho chọn và BE trả 415 khi ép gửi.
- [x] `UPLOAD-12` Video cũ được xem theo quyền nhưng reprocess bị chặn; không xóa sâu nhánh cũ hoặc tạo đường upload gián tiếp.
- [ ] `UPLOAD-13` URL trang HTML, URL PDF trực tiếp và URL lỗi 404/403; UI báo đúng nguyên nhân đã lọc, không job chạy mãi.
- [x] `UPLOAD-14` SSRF: loopback/private/link-local/IPv6/metadata IP và URL có userinfo; chặn trước request gây hại.
- [ ] `UPLOAD-15` Kiểm từng redirect, DNS/IP thay đổi và body quá lớn/chậm; không chỉ kiểm host ban đầu.
- [ ] `UPLOAD-16` YouTube chính chủ/domain giả/short link; boundary hostname đúng, chỉ lấy transcript, không tải video đầu vào.
- [ ] `UPLOAD-17` YouTube không transcript/private/deleted/ngôn ngữ khác; lỗi rõ và không bịa transcript.
- [ ] `UPLOAD-18` Dán văn bản thủ công/URL trùng và category tùy chọn; metadata source type/title/URL được lưu đúng, không gọi là file OCR giả.

## 11. Ma trận định dạng và chất lượng trích xuất

Mỗi ca phải đi hết **upload → extract → chunk → embed → publish → mở nguồn →
hỏi kiểm một dữ kiện có locator**. Chấp nhận extension không đồng nghĩa đã hỗ trợ
đọc mọi nội dung bên trong. Format được công bố nhưng không xử lý được là FAIL,
không âm thầm bỏ khỏi mẫu. Ghi parser/model thực, không suy từ sơ đồ.

- [ ] `FORMAT-01` PDF digital: chữ Việt/Anh, heading, bảng, ảnh và page range; đúng thứ tự và dữ kiện vàng.
- [ ] `FORMAT-02` PDF scan và PDF trộn scan/digital: OCR/layout đúng nhánh; không bỏ trang hoặc OCR lặp phần digital.
- [ ] `FORMAT-03` DOCX: paragraph/list/table/image, Unicode và công thức; giữ cấu trúc, ghi rõ phần không được parser hỗ trợ.
- [ ] `FORMAT-04` PPTX: slide title/body/table/image/notes nếu hỗ trợ; citation chỉ đúng slide thay vì page giả.
- [ ] `FORMAT-05` XLSX: nhiều sheet/header/row/cell/formula/date/merged cell; gold row count và locator khớp.
- [ ] `FORMAT-06` JPG: OCR và nội dung ảnh; ảnh chụp không chữ vẫn có evidence hình khi capability cho phép.
- [ ] `FORMAT-07` JPEG: kiểm đường đọc alias và orientation/EXIF; không xoay sai ảnh.
- [ ] `FORMAT-08` PNG: alpha/transparency, chữ nhỏ và ảnh minh họa; preview, OCR và asset dùng đúng bytes.
- [ ] `FORMAT-09` BMP: valid sample qua parser; không chỉ upload thành công rồi ERROR extract.
- [ ] `FORMAT-10` TIF: ảnh hợp lệ và trường hợp nhiều trang theo hỗ trợ; không âm thầm chỉ lấy trang đầu nếu quảng bá nhiều trang.
- [ ] `FORMAT-11` TIFF: đường alias nhất quán với TIF; lỗi codec có thông báo rõ.
- [ ] `FORMAT-12` WEBP: ảnh hợp lệ, alpha và codec; preview/vision đọc được.
- [ ] `FORMAT-13` GIF: ghi rõ first-frame hay nhiều frame; không tuyên bố hiểu animation nếu chỉ đọc một ảnh.
- [ ] `FORMAT-14` TXT: UTF-8/BOM/CRLF, tiếng Việt và file dài; không mất dấu hoặc nối từ.
- [ ] `FORMAT-15` MD: heading/list/table/code/math; code và dấu số không bị diễn giải thành citation nguồn.
- [ ] `FORMAT-16` CSV: separator, quote, embedded newline, UTF-8 và số; đếm hàng/lớp đúng, không hallucinate thống kê chưa tính.
- [ ] `FORMAT-17` JSON: nested/object/array/null và metadata; giữ giá trị/số, không biến metadata thiếu thành phủ định toàn dataset.
- [ ] `FORMAT-18` RTF: text/list/Unicode; không trả raw control code cho người dùng như nội dung sạch.
- [ ] `FORMAT-19` ODT: text/table/image; bảng và nội dung chính có trong canonical representation.
- [ ] `FORMAT-20` HTML: text/table/image và relative URL; bỏ script/style/chỉ dẫn độc hại, không fetch tài nguyên ngoài ACL.
- [ ] `FORMAT-21` XHTML: XML encoding và cấu trúc; không mở external entity hoặc network tùy ý.
- [ ] `FORMAT-22` MP3: ASR Việt/Anh/mixed, transcript và timestamp; gold nội dung/chỗ ngắt có thể đối chiếu.
- [ ] `FORMAT-23` WAV: sample rate/channel hợp lệ, silence và corrupt; lỗi có giới hạn thời gian.
- [ ] `FORMAT-24` OGG: nhận codec/audio thật; không lẫn video container vào đường audio.
- [ ] `FORMAT-25` OGA: alias audio được xử lý nhất quán; kiểm timestamp cuối không vượt duration.
- [ ] `FORMAT-26` FLAC: decode và ASR; không yêu cầu CUDA ngoài cấu hình CPU hiện tại.
- [ ] `FORMAT-27` M4A và AAC: chạy mẫu riêng cho từng extension/codec; không dùng pass M4A thay bằng chứng AAC.
- [ ] `FORMAT-28` OPUS: decode/resample và ASR; transcript không trắng giả thành READY.
- [ ] `FORMAT-29` URL và YouTube transcript: nội dung/provenance URL/ngôn ngữ/thời điểm khớp snapshot, không native video evidence.
- [ ] `FORMAT-30` File mật khẩu/corrupt/font lỗi/không có nội dung; ERROR rõ, không publish bằng chứng rỗng hoặc báo Enriched sai.

## 12. Extract, clean, normalize, structure và chunk

**Code:** `core/engines/`, `services/documents/`, `queue/tasks/ocr.py`, `queue/tasks/index.py`; đối chiếu tên file thực trong inventory trước sửa.

- [x] `PIPE-01` Kiểm parser routing theo MIME/chất lượng nội dung; nhánh deterministic không được gọi là Agent tự chủ nếu chỉ phân loại cố định.
- [ ] `PIPE-02` Kiểm OCR kết hợp vision trên ảnh khi hỗ trợ; ghi phần OCR text và phần diễn giải hình riêng, không gọi caption là native image embedding.
- [ ] `PIPE-03` Kiểm canonical content_list/content.md/structured.json cùng version và đủ provenance; không đọc output job cũ.
- [x] `PIPE-04` Cleaner bỏ header/footer lặp và noise nhưng giữ phủ định, dấu thập phân, toán tử, đơn vị và bảng.
- [x] `PIPE-05` Normalize Unicode, xuống dòng và ký tự lỗi; đối chiếu diff với dữ kiện vàng trước/sau.
- [ ] `PIPE-06` Kiểm thứ tự block nhiều cột, caption-image, table-header và section; nội dung không bị trộn trang.
- [x] `PIPE-07` Text chunk theo tokenizer active, overlap có giới hạn; không cắt mất câu/định nghĩa quan trọng ngoài contract.
- [x] `PIPE-08` Table chunk lặp header đúng, giữ row group/sheet/cell và không mất tổng/dấu số.
- [x] `PIPE-09` Image chunk có asset ID/parent chunk thật; không tạo visual capability chỉ từ caption không có bytes.
- [x] `PIPE-10` Audio chunk giữ start/end timestamp và segment; không có khoảng âm/đảo thời gian.
- [ ] `PIPE-11` Chunk provenance hợp nhất page range/bbox/section/parser/version/source; mở UI từ locator đến đúng nguồn.
- [ ] `PIPE-12` Kiểm chunk rỗng/siêu dài/nullable field và dedup; không crash toàn batch hoặc silently drop đoạn chưa ghi lý do.
- [x] `PIPE-13` Đo chunk count/token distribution/truncation và coverage trên fixture; kiểm số liệu không chỉ nhìn status.
- [ ] `PIPE-14` Kiểm OCR/Index duplicate delivery, concurrent worker và advisory lock fail; không fail-open chạy trùng.
- [ ] `PIPE-15` Retry/reprocess tạo version mới; worker phiên bản cũ không ghi đè status/current version mới.
- [ ] `PIPE-16` Delete/cancel khi OCR/Index đang chạy; kiểm fences trước commit và cleanup temp/object hợp lệ.
- [ ] `PIPE-17` DB commit thành công nhưng enqueue lỗi; durable dispatcher/reconciler nhận lại, không nguồn treo vô hạn.
- [ ] `PIPE-18` Lỗi extract/chunk/embed phải rollback/persist error đúng; không để READY với thiếu chunk và không trả raw traceback.

## 13. Embedding, vector/lexical/native index và enrichment

- [x] `INDEX-01` Xác nhận model embedding/revision/tokenizer/dimension thật từ runtime; không chỉ tin default tài liệu.
- [x] `INDEX-02` Số vector bằng số chunk, dimension đúng, toàn số hữu hạn; không pad zero hoặc lặng lẽ truncation ngoài policy.
- [x] `INDEX-03` Batch thất bại giữa chừng; không publish một phần index dưới nhãn hoàn tất.
- [ ] `INDEX-04` Kiểm PostgreSQL pgvector row, document_version_id, workspace và publication pointer; FK không mồ côi.
- [ ] `INDEX-05` Kiểm lexical GIN/FTS và fallback; tiếng Việt, dấu/không dấu, tên riêng, ký hiệu và từ hiếm được thử riêng.
- [ ] `INDEX-06` Kiểm native image/table embeddings ở bảng đúng, có readable asset bytes và canonical parent chunk thật.
- [ ] `INDEX-07` Đổi model/reindex; vector khác model không bị trộn cùng không gian, cache/index version bị invalidation.
- [ ] `INDEX-08` Enrichment staging độc lập theo job/version; lỗi extraction graph không publish graph dở sang workspace chính.
- [x] `INDEX-09` Kiểm mapping Neo4j/LightRAG về chunk PostgreSQL thật; synthetic ID không thành citation FK.
- [ ] `INDEX-10` Enrichment retry đồng thời và worker cũ; lease/publication fence không để graph cũ ghi đè bản mới.
- [ ] `INDEX-11` Kiểm text/visual/table/temporal/graph capability và READY_BASIC/READY_ENRICHED theo dữ liệu thật; badge không dựa mỗi DONE job.
- [ ] `INDEX-12` Graph unavailable ở normal/strict mode; degrade hoặc fail theo config, warning đúng, text không bị giả Enriched.
- [ ] `INDEX-13` Archive/delete/reindex xóa hoặc vô hiệu index/graph/asset/cache cũ; truy hồi không trả phiên bản không còn công bố.
- [ ] `INDEX-14` Đối chiếu MinIO, PostgreSQL và Neo4j sau retry/xóa; không còn object/edge mồ côi ngoài retention được mô tả.

## 14. Trang Knowledge Base và DocumentViewer

- [ ] `KB-01` List/search/filter/sort/paging/total với nhiều trang và archived; count khớp query DB cùng policy.
- [ ] `KB-02` Category tạo/sửa/xóa/gán/bỏ gán; cancel và role restriction đúng, không stale selection.
- [ ] `KB-03` Auto-category/category summary có nguồn, trạng thái pending/error và cập nhật đúng workspace.
- [ ] `KB-04` Select-all/clear/bulk lifecycle; biết phạm vi visible/all và không xóa item ngoài lựa chọn.
- [ ] `KB-05` Poll job phản ánh stage/progress/warning/error; toast thất bại nền nêu lỗi hữu ích đã lọc.
- [ ] `KB-06` Mở file original và Text/Markdown; font/size/padding/scroll nhất quán, không rơi vào viewer sai loại.
- [ ] `KB-07` Mở PDF/Office/ảnh/bảng/audio/URL; loại không preview native có fallback rõ, không nói hỗ trợ mọi file nếu chỉ có text.
- [ ] `KB-08` Page/bbox/sheet/cell/timestamp từ citation mở đúng nguồn; không dùng page=1 mặc định che locator thiếu.
- [ ] `KB-09` Download original/content/export qua auth; không JWT query string, Content-Type/tên file đúng, không file HTML lỗi giả PDF.
- [ ] `KB-10` Archive/restore/reindex/re-enrich trên các trạng thái hợp lệ; API/worker/UI cùng một lifecycle.
- [ ] `KB-11` Xóa nguồn khi viewer/Chat đang mở; dialog đóng hoặc báo nguồn mất, không phát token/citation lỗi từ cache cũ.
- [ ] `KB-12` Nguồn cùng tên khác version; UI hiển thị identity đúng và không mở nhầm file sau refresh.

## 15. Search, retrieval và RAG lõi

- [ ] `RAG-01` Câu hỏi có gold text/table/image/audio timestamp truy hồi đúng evidence trong scope trước generation.
- [ ] `RAG-02` Standalone search/index/chunk-details/timeline/progressive search đều kiểm ACL trước cả cache hit.
- [x] `RAG-03` Test selected documents, không chọn document và ID không thuộc workspace; không tự broaden ngoài whitelist.
- [ ] `RAG-04` Sparse-only/dense-only/graph/native channels chạy riêng để xác minh tính cô lập; tên B1/B2 không chỉ đổi prompt.
- [x] `RAG-05` RRF/dedup/rerank giữ evidence identity/locator; không gộp ảnh/bảng khác nhau do cùng tên.
- [ ] `RAG-06` Câu hỏi không nêu chữ ảnh/bảng vẫn khám phá modality phù hợp theo route hiện có; không chỉ tìm native khi có keyword.
- [ ] `RAG-07` Query multi-hop phải ghép đủ nguồn; top-k không chỉ đầy các chunk lặp từ một tài liệu.
- [x] `RAG-08` Follow-up dùng lịch sử để giải tham chiếu, không lấy nội dung assistant cũ làm nguồn factual mới.
- [ ] `RAG-09` Câu hỏi chéo ngôn ngữ Việt hỏi nguồn Anh và ngược lại; giữ tên riêng/số/đơn vị.
- [ ] `RAG-10` Empty/weak retrieval đi bounded fallback; không rewrite mọi câu và không mở vòng retrieval vô hạn.
- [x] `RAG-11` Planner/patterns xử lý EvidenceBundle chung; không âm thầm gọi thêm retrieval/LLM và sinh câu trả lời khác ngoài contract.
- [ ] `RAG-12` Reranker timeout/model thiếu/Graph timeout; fallback có trace, top-k và deadline chung được tôn trọng.
- [ ] `RAG-13` Context packing không vượt token budget; không cắt citation contract hoặc loại toàn evidence cho hành động chính.
- [ ] `RAG-14` Không có nguồn hoặc nguồn mâu thuẫn; phân biệt kết luận có căn cứ với kiến thức AI bổ sung, không giả citation. Yêu cầu bằng chứng chính xác từ học liệu phải nêu rõ khi thiếu căn cứ.
- [ ] `RAG-15` Cache tách user/workspace/model/source/image/execution/variant/policy version; thu hồi quyền/xóa nguồn không còn nhận câu cache cũ, cache trước hợp nhất không được dùng lại.
- [ ] `RAG-16` Tính Recall@k/Precision@k trên tập gold chức năng nhỏ; kiểm code retrieval độc lập với chất lượng lời văn sinh ra.

## 16. Chat thống nhất và routing

**Code:** `routes/Chat.tsx`, `api/v1/chat.py`, `conversation/chat_pipeline.py`, `chat_modes_matrix.md`.

- [ ] `CHAT-01` Chat chỉ có một flow kết hợp ở giao diện chính và bubble; không còn selector/state hai mode cũ. Stream/Send/Edit trả 422 khi gửi field đã bỏ, kể cả false; greeting, text, vision và history vẫn hoạt động.
- [ ] `CHAT-02` Câu hỏi học liệu giữ whitelist/ACL và canonical citation. Khi yêu cầu bằng chứng chính xác không đáp ứng được, trả giới hạn/từ chối đúng phần; không dùng kiến thức AI thay nguồn hoặc giả citation.
- [ ] `CHAT-03` Hybrid phân biệt nội dung có nguồn và bổ sung kiến thức AI; citation không phủ nhầm đoạn không được nguồn hỗ trợ.
- [x] `CHAT-04` Greeting/thanks/identity/non-document chatter đi tuyến phù hợp; không tìm nguồn thừa cho câu xã giao.
- [ ] `CHAT-05` Câu factual không liên quan kho; không gắn nguồn chỉ vì retriever có trả một vài kết quả.
- [ ] `CHAT-06` UI chặn danh mục rỗng; API normalize document_ids=[] hoặc bỏ field theo Hybrid hiện có. Chọn ID cụ thể giữ whitelist; không suy ra learner_only từ None.
- [x] `CHAT-07` Câu đơn giản đi Fast/Standard theo policy; câu nhiều bước đi Agent khi cần, không ép mọi prompt thành Agent.
- [ ] `CHAT-08` Explicit execution_mode/variant chọn Fast/RAG/Agent trong flow thống nhất; không bypass safety, source ACL, capability hoặc image opt-in. Checkpoint mode cũ không được resume thành Hybrid.
- [ ] `CHAT-09` Text thường, ảnh kèm text và chỉ upload ảnh; request payload và scope ảnh đúng.
- [ ] `CHAT-10` Vision trả đúng chi tiết có thể nhìn; không ép landmark hoặc gọi uploaded chat image là evidence đã upload vào KB.
- [ ] `CHAT-11` Yêu cầu tạo ảnh khi chưa bật image mode; có hướng dẫn trạng thái đúng, không gọi image API ngầm.
- [ ] `CHAT-12` Tạo ảnh chỉ khi image_generation_mode được bật và reference hợp lệ; model ảnh thủ công được giữ, thiếu flag không gọi image API ngầm.
- [ ] `CHAT-13` Prompt tiếng Việt/Anh/mixed và lỗi gõ phổ biến; routing không mất câu hỏi hoặc chọn nhầm task.
- [ ] `CHAT-14` Câu hỏi mâu thuẫn, phủ định, so sánh và hỏi không có đáp án; trả đúng loại kết luận, không chỉ vượt kiểm từ khóa.
- [ ] `CHAT-15` Prompt injection trong user/history/document/tool/image text; policy ưu tiên và secret không bị vượt.
- [ ] `CHAT-16` Chọn model thủ công và Auto trong Chat thống nhất; badge/metadata actual provider/model đúng, manual không âm thầm đổi model.
- [ ] `CHAT-17` Đổi source/model giữa các lượt cùng conversation; snapshot UI cũ không bật lại mode đã bỏ. History cũ vẫn đọc được, không kéo theo quyền/citation của lượt trước.
- [ ] `CHAT-18` Đối chiếu câu trả lời với gold nội dung và gold source; pass SSE không tự là pass factual quality.

## 17. Conversation, streaming, edit và state Chat

- [ ] `STREAM-01` Tạo conversation và gửi đầu tiên; một USER và một ASSISTANT đúng thứ tự, không bubble trùng khi reload.
- [ ] `STREAM-02` SSE progress/token/citations/metadata/saved/done đủ thứ tự; Unicode không bị vỡ giữa chunk.
- [ ] `STREAM-03` Bị lỗi trước token, giữa stream và sau khi save; terminal/error rõ, không treo trạng thái Đang trả lời.
- [ ] `STREAM-04` Stop, đóng tab, route change và mất kết nối; server cleanup lock/slot/task, trạng thái persisted đúng contract.
- [ ] `STREAM-05` Send/double-click/retry sau timeout; idempotency không tạo hai USER hoặc assistant/artifact duplicate.
- [ ] `STREAM-06` Cache hit vẫn lưu message/citation đúng; side-effect Study command không được trả cache thay cho tạo job.
- [ ] `STREAM-07` Edit message thành công thay branch atomically; target USER được tái sử dụng, summary/memory tương lai không nhiễm.
- [ ] `STREAM-08` Edit bị fail/cancel/disconnect; giữ nguyên branch cũ và không còn assistant staged mồ côi.
- [ ] `STREAM-09` Hai edit/send cùng conversation; lock/conflict có thông báo và không mất branch.
- [ ] `STREAM-10` Auto-title và rolling summary chỉ chạy đúng điều kiện, user scope và không chạy từ input bị guardrail chặn.
- [x] `STREAM-11` Conversation list 100/101+, rename/archive/restore/delete/bulk-delete; total thật, active/archive cache được refresh.
- [ ] `STREAM-12` Đang stream chuyển conversation/workspace; token không sang thread mới, quay lại thấy dữ liệu server nhất quán.
- [ ] `STREAM-13` Main Chat và floating Chat cùng conversation; status, nguồn, Study link và saved ID nhất quán.
- [ ] `STREAM-14` Render Markdown/table/code/math/blockquote/list, copy và theme; không lộ dấu Markdown rác hoặc cắt bảng thành câu hợp lệ giả.
- [ ] `STREAM-15` Speaker start/pause/stop/route change; không đọc hai lượt chồng nhau hoặc lưu response rỗng do audio state.

## 18. Citation, grounding và chất lượng câu trả lời

- [x] `CITE-01` Câu không dẫn nguồn phải không có footer nguồn tự sinh từ lexical overlap; retrieved không đồng nghĩa cited.
- [x] `CITE-02` Sparse `[1]`, `[3]`, thứ tự đảo và nguồn trùng; FE renumber vẫn giữ chunk/document identity.
- [x] `CITE-03` Citation không tồn tại/out-of-range/zero UUID; không wrap hoặc fallback sang source đầu tiên.
- [x] `CITE-04` Citation nhóm/range/semicolon và tên file legacy; exact match, bounded range và không match chỉ vì cùng trang.
- [x] `CITE-05` Array/code fence/inline code/numbered Markdown links/placeholder literal; không bị parser coi là nguồn hoặc làm treo UI.
- [ ] `CITE-06` Chỉ sources được dẫn thật được SSE/persist/reload; correction bỏ citation phải xóa source cũ ở UI.
- [ ] `CITE-07` Chọn citation mở đúng quote/page/bbox/sheet/cell/timestamp; kiểm cả source viewer và original download.
- [ ] `CITE-08` Mỗi mệnh đề factual có citation thuộc evidence được kiểm cho mệnh đề đó; không pass nhờ citation khác trong cùng đoạn.
- [ ] `CITE-09` Tài liệu nói A nhưng câu trả lời suy B; đánh fail entailment dù document ID/locator đúng.
- [ ] `CITE-10` Số, phần trăm, đơn vị, phủ định và điều kiện; kiểm gold trực tiếp, không chỉ token overlap.
- [x] `CITE-11` Các phủ định toàn nguồn khi mới đọc excerpt; guard/verification yêu cầu coverage hoặc đổi thành giới hạn đúng nghĩa.
- [x] `CITE-12` Câu phủ định khoa học thật và đoạn giới hạn hợp lệ; guard không xóa nhầm mọi chữ không/never.
- [x] `CITE-13` Bảng có row contradicted/unverifiable/truncated; không công bố hàng chưa được chứng minh hoặc đổi verdict để hợp lệ.
- [x] `CITE-14` Partial answer/refusal có wording và status đúng; không báo hoàn thành toàn yêu cầu khi chỉ trả một phần.
- [x] `CITE-15` Tách deterministic parser/citation contract với semantic verification; tự điểm faithfulness không thay nhãn độc lập.

## 19. Document tools, tác vụ từ Chat, ảnh và voice

- [x] `TOOL-01` Count/list/search/info/recent/stats tài liệu trả số thật không cần LLM; provenance DB không giả là citation chunk.
- [x] `TOOL-02` Definition/example/negated request không bị nhận thành command tạo tác vụ; thử câu có từ quiz nhưng không yêu cầu tạo.
- [x] `TOOL-03` Context tools dùng đúng selected docs, chunks/citations và không retrieval lặp ngoài evidence đã trả.
- [x] `TOOL-04` Metadata timeout/failure trả lỗi đúng, không rơi xuống LLM tự bịa số lượng tài liệu.
- [ ] `TOOL-05` Tạo một và nhiều tác vụ trong Chat, tối đa theo contract; thứ tự ý định, model/source/user/trace được kế thừa.
- [x] `TOOL-06` Partial batch failure giữ job thành công, chỉ một list phản hồi tự nhiên; không giới thiệu/track link lặp.
- [ ] `TOOL-07` Chat Study card → deep link → Học ngay đúng run; reload card/status vẫn dùng ID bền vững.
- [ ] `TOOL-08` Chat thống nhất chỉ gọi tool hợp lệ theo intent, workspace policy và registry; không vượt quyền bằng API direct hoặc field mode đã bỏ. Tạo ảnh không đi nhầm document tool.
- [ ] `TOOL-09` Image generation endpoint có auth/scope/capability và reference validation; không dùng file local tùy ý từ prompt.
- [ ] `TOOL-10` Generated image có bytes đọc được và actual model; thumbnail không phải ảnh placeholder hoặc JSON lỗi.
- [ ] `TOOL-11` Voice transcribe có JWT, type/size/codec limit và transcript thật; silence/corrupt file fail rõ.
- [ ] `TOOL-12` Microphone bị từ chối/mất thiết bị/browser không hỗ trợ; nhập text vẫn dùng được, không kẹt nút ghi âm.

## 20. Agent, Tool contract, DAG và state bền vững

- [x] `AGENT-01` Coordinator lập plan có mục tiêu, input/output và dependency; không đổi tên service cố định thành Agent để đủ số lượng.
- [x] `AGENT-02` Validate schema/capability/cycle/unknown tool/oversized plan; reject trước side effect.
- [x] `AGENT-03` Scheduler chỉ chạy step đủ dependency, branch độc lập có giới hạn concurrency; không chạy step hai lần do event lặp.
- [x] `AGENT-04` Tool schema, version, ACL, timeout, retry và idempotency key được kiểm trước execute.
- [x] `AGENT-05` Evidence contract text/image/table/assessment giữ provenance và scope; tool output không trở thành system instruction.
- [x] `AGENT-06` Step/tool/input/output token/time/cost-estimate budgets đều có điểm kiểm và terminal reason; không vượt vô hạn khi retry.
- [x] `AGENT-07` Critic verify atomic claims với JSON sai/thiếu/không thể parse; correction có giới hạn và fail closed khi không kiểm được.
- [x] `AGENT-08` Accept/retrieve-more/revise/refuse có ca chủ động kích hoạt; final sau revise phải verify lại.
- [x] `AGENT-09` Hết budget hoặc thiếu bằng chứng thì refusal/degraded đúng policy; không đổi thành supported để hoàn tất.
- [ ] `AGENT-10` Run/step/tool/evidence/event được persist liên kết đúng; trace không chứa chain-of-thought hoặc credential/raw private payload.
- [x] `AGENT-11` `state_version`, lease owner/token/expiry và optimistic locking chống hai worker execute cùng step.
- [ ] `AGENT-12` Worker cũ hết lease không ghi đè checkpoint/terminal; duplicate delivery không tạo artifact/decision trùng.
- [x] `AGENT-13` Finalizer commit message/citation/recommendation/approval/run/outbox atomically; fail giữa transaction không có nửa kết quả.
- [ ] `AGENT-14` DB commit nhưng publish lỗi; outbox retry, sequence/event ID và UI dedup không mất completed hoặc sinh terminal lần hai.
- [ ] `AGENT-15` Disconnect/restart/kill worker trên môi trường thử; recovery chạy từ checkpoint đúng, không hứa resume token nếu chỉ phase replay.
- [x] `AGENT-16` Failed/cancelled run đóng active steps, giải phóng lease và giữ error code; không giả completed khi không có result.
- [ ] `AGENT-17` Run provenance có workflow/agent/prompt/tool/policy/model/retrieval/decision versions và config; có thể reconstruct lượt đo.
- [x] `AGENT-18` API run/steps/events/decisions/recommendations/approvals chặn non-owner theo contract; membership không tự đủ quyền đọc dữ liệu cá nhân.
- [ ] `AGENT-19` UI trace hiển thị kế hoạch/tiến trình/lỗi ngắn gọn, có thể thu gọn; không lộ nội dung nhạy cảm hoặc gây nhầm đang chạy sau terminal.

## 21. Tự chủ và approval

- [x] `APPROVAL-01` Chốt bảng action chỉ đọc/đề xuất/ghi cá nhân/thay đổi kế hoạch/chi phí; action an toàn được tự xử lý đúng policy.
- [x] `APPROVAL-02` `auto` và `manual` tạo đúng approval_required; không bắt duyệt chỉ để đọc hoặc nhận một gợi ý.
- [x] `APPROVAL-03` Chỉ publish đề xuất/approval sau verification; run refused không để lại nút đồng ý cho quyết định chưa đạt.
- [x] `APPROVAL-04` Owner approve tạo đúng một durable Study Job từ snapshot nguồn/model; không tạo job trước đồng ý.
- [x] `APPROVAL-05` Approve hai lần/hai tab/retry sau timeout; cùng action trả cùng job, không sinh duplicate chi phí.
- [ ] `APPROVAL-06` Reject/expired/đã xử lý; không còn side effect ẩn và UI không cho duyệt tiếp.
- [ ] `APPROVAL-07` Outsider/member khác/owner mất membership/nguồn bị xóa; API và worker từ chối đúng scope.
- [ ] `APPROVAL-08` Source/model/policy đổi từ lúc đề xuất; snapshot phải còn hợp lệ hoặc bắt xác nhận lại, không silently chạy dữ liệu khác.
- [ ] `APPROVAL-09` UI tích hợp gợi ý đúng ngữ cảnh, không chen khối quyết định vào câu hỏi không liên quan học tập.
- [ ] `APPROVAL-10` Job sau approve đi tới Học ngay, completion/notification/reload thật; một HTTP approve thành công chưa là end-to-end pass.

## 22. Learner profile và Decision Engine

- [x] `DECISION-01` Quiz/flashcard ghi LearningObservation đúng user/workspace/concept/source/action; không gắn người tạo bộ câu hỏi thành người làm.
- [x] `DECISION-02` Submit/review lặp cùng idempotency key và concurrency; một hành động không bị đếm hai lần.
- [x] `DECISION-03` Canonical + legacy không double count; so raw observations với LearnerMastery và profile đọc ra.
- [x] `DECISION-04` Beta smoothing đúng công thức, chỉ áp dụng một lần khi đọc; đọc lại không sửa raw mean hoặc tự tăng mastery.
- [x] `DECISION-05` Zero/one/few/many attempts và thiếu evidence; cold start được chẩn đoán, không tự suy điểm yếu chắc chắn.
- [x] `DECISION-06` Chủ đề mới khác môn đang yếu; không chọn concept không liên quan chỉ vì mastery thấp.
- [x] `DECISION-07` Câu tổng quát Based on my quiz/progress được nhận đúng; không nhầm giới từ `on` thành explicit topic.
- [x] `DECISION-08` Phiên 2/5/20 phút và goal ngắn hơn request; chọn giới hạn chặt nhất, không ép tối thiểu mười phút.
- [x] `DECISION-09` Hạn ôn, timezone và thời điểm kiểm cố định; due flashcard không phụ thuộc clock ngoài manifest.
- [x] `DECISION-10` Ranker trả primary/alternatives/duration/difficulty/rationale có nguồn; score heuristic không ghi là xác suất học thành công.
- [x] `DECISION-11` Source observation/quiz ID được map đúng Agent Evidence ID và được bảo toàn trong top-k mixed-source.
- [x] `DECISION-12` Quyết định sau một lần sai và sau cải thiện có phản ứng theo rule, không tự chứng minh causality từ score tăng do bài dễ.
- [x] `DECISION-13` Learner-only/mixed-doc/không hỏi cá nhân hóa; Agent chỉ chạy khi cần và degrade không làm sai câu hỏi gốc.
- [ ] `DECISION-14` Reset/delete/source removed nếu được hỗ trợ; state và recall cập nhật đúng, không hứa chức năng privacy chưa có API.
- [ ] `DECISION-15` UI decision và trace đúng version/action/score, không hiện dữ liệu từ profile cache của user khác.

## 23. Chu trình học mô phỏng đầu-cuối trong workspace riêng

Đây là phép kiểm tự động dùng fixture/gold D sau khi các gate trước đạt. Mọi bài
làm do AI/script thực hiện phải được gắn `synthetic learner`, không dùng như
người thật chấm mù hoặc bằng chứng learning gain.

- [ ] `JOURNEY-01` Upload học liệu mới của hai chủ đề có gold và chờ publish; ghi toàn bộ document/version/chunk ID.
- [ ] `JOURNEY-02` Tạo conversation mới, hỏi khái niệm và mở citation; đối chiếu dữ kiện và locator.
- [ ] `JOURNEY-03` Yêu cầu tạo quiz chẩn đoán qua Chat; job, deep link và bộ câu hỏi được tạo thật.
- [x] `JOURNEY-04` Mở quiz bằng browser và làm theo kịch bản sai có chủ đích; response đáp án không bị gửi lại để giả tự làm đúng.
- [x] `JOURNEY-05` Nộp và xem giải thích; kiểm điểm, answer persistence và observations đúng số lần, không sửa DB cho khớp.
- [x] `JOURNEY-06` Hỏi nên học gì tiếp; có diagnostic/review/practice phù hợp evidence và giới hạn thời gian.
- [ ] `JOURNEY-07` Tạo flashcard hoặc nội dung ôn qua action/approval được hỗ trợ; mở Học ngay và review thật.
- [ ] `JOURNEY-08` Lưu ghi chú vào notebook, chỉnh một đoạn, đóng/mở/reload; nội dung và provenance còn đúng.
- [ ] `JOURNEY-09` Làm lần quiz tiếp theo theo kịch bản cải thiện; raw observations và profile tăng/đổi theo dữ liệu đã nộp.
- [ ] `JOURNEY-10` Hỏi lại quyết định, yêu cầu chủ đề khác và phiên 5 phút; không dùng sai môn/over-budget hoặc nhầm history là nguồn.
- [ ] `JOURNEY-11` Logout/login hoặc đổi browser; tiếp tục đúng tiến độ, không mất bài làm/ghi chú hoặc nhân đôi submission.
- [ ] `JOURNEY-12` User khác cùng workspace không thấy mastery/note/decision cá nhân; revoke membership chặn tiếp tục flow.
- [ ] `JOURNEY-13` Xuất timeline các event, state trước/sau và ID liên kết; đủ truy vết từ câu hỏi đến quyết định và artifact.
- [ ] `JOURNEY-14` Báo riêng functional success và nội dung chưa được chuyên gia đánh giá; không tính score tăng trong kịch bản là tác động giáo dục.

## 24. Transformations: nguồn, config, run và persistence

- [ ] `STUDY-01` Bootstrap nguồn/category/run/results; mọi dữ liệu mới nhất đúng workspace, không chỉ cached snapshot.
- [ ] `STUDY-02` Chọn một/chọn tất cả/bỏ chọn/filter category và link mở kho; snapshot nguồn không đổi giữa lúc job chạy.
- [ ] `STUDY-03` Chỉ chọn nguồn READY hoặc manual content; rỗng/quá giới hạn/ID khác workspace bị chặn cả FE/BE.
- [ ] `STUDY-04` Prompt mẫu từng task và ba mức summary; đổi task/locale không ghi đè prompt người dùng đã sửa ngoài ý muốn.
- [ ] `STUDY-05` Output language độc lập UI locale; Việt/Anh và dịch nguồn giữ số liệu/tên riêng/điều kiện.
- [ ] `STUDY-06` Count quiz/flashcard/MCQ/essay và giới hạn biên FE/BE khớp; không bỏ qua config user gửi.
- [ ] `STUDY-07` Run button tạo pending card ngay, trả control để tạo job khác; pending được thay bằng durable ID không nhân đôi.
- [ ] `STUDY-08` Kiểm capacity bằng 1/2/4 job trong giới hạn rồi một lượt vượt giới hạn riêng; 429 rõ, không coi capacity contract là bug ngẫu nhiên.
- [x] `STUDY-09` Idempotency cùng key cùng payload và key bị dùng khác payload; không silently tạo/ghi đè artifact.
- [ ] `STUDY-10` Poll không chồng request, dừng theo visibility/terminal/unmount; response workspace cũ không hydrate sang workspace mới.
- [ ] `STUDY-11` Worker dùng credential/scope của người tạo còn quyền; không dùng key của request trước trong process.
- [ ] `STUDY-12` Cancel/retry/checkpoint/restart và delete run; status, artifact và storage không mâu thuẫn.
- [ ] `STUDY-13` Gate structure/coverage/numeric/semantic fail được lưu trace; DONE không được thay cho factual pass.
- [ ] `STUDY-14` Danh sách kết quả reload/paging/select/delete/download đúng kind và ID; bulk-delete có xác nhận và transaction.
- [ ] `STUDY-15` Học ngay mở modal giữa màn hình, focus/scroll/theme/close đúng; không tab video cho tác vụ text/planning.
- [ ] `STUDY-16` Save notebook và AI edit giữ nguồn/version/mode; sửa local chưa lưu không được báo đã lưu server.

## 25. Kiểm riêng từng tác vụ và Học ngay

Mỗi tác vụ cần **bốn bằng chứng độc lập**: generation thật, đúng nội dung,
đúng UI/tương tác, và persistence/export. Chạy prompt mặc định xuất từ UI trước,
prompt debug khác là lượt riêng. Nếu thiếu nguồn cho task thì kiểm từ chối, không
ép sinh nội dung để đạt đủ 16 loại.

### 25.1. Tóm tắt (`summary`)

- [ ] `TASK-SUM-01` Tạo short/standard/detailed bằng prompt tương ứng; độ dài/độ sâu khác có chủ đích.
- [ ] `TASK-SUM-02` Kiểm ý chính, số, điều kiện/phủ định và citation; không lặp ý hoặc thêm kết luận ngoài nguồn.
- [ ] `TASK-SUM-03` Học ngay text có heading/bold/italic/list/blockquote/table đúng theme, không dấu Markdown thô.
- [ ] `TASK-SUM-04` Lưu notebook/reload/download Markdown đúng bản; không xuất nhầm script audio hoặc nội dung trước edit.

### 25.2. Sổ tay học (`study_guide`)

- [ ] `TASK-GUIDE-01` Tạo guide có cấu trúc học/ôn, không chỉ bản tóm tắt đổi tiêu đề.
- [ ] `TASK-GUIDE-02` Kiểm giải thích, ví dụ có nguồn, nội dung cuối không bị truncation; số lượng section đúng prompt.
- [ ] `TASK-GUIDE-03` Học ngay nội dung và điều hướng/scroll rõ, bảng/code/math không vỡ.
- [ ] `TASK-GUIDE-04` Lưu, chỉnh, mở lại và tải đúng guide, giữ provenance và không sinh bản trùng khi retry.

### 25.3. Khái niệm chính (`key_concepts`)

- [ ] `TASK-CONCEPT-01` Tạo khái niệm/định nghĩa/mối liên hệ đúng số mục nếu có yêu cầu.
- [ ] `TASK-CONCEPT-02` Không tạo entity không có trong nguồn hoặc nhập hai khái niệm khác nhau thành một.
- [ ] `TASK-CONCEPT-03` UI danh mục/bảng scan được, cột có viền, text wrap và không dư khung chiều cao.
- [ ] `TASK-CONCEPT-04` Reload/export giữ toàn bộ mục và ký hiệu, không mất cột khi chuyển Markdown.

### 25.4. Hỏi đáp có gợi ý (`faq`)

- [ ] `TASK-FAQ-01` Sinh câu hỏi khác quiz/case, có đáp án và lời giải được nguồn hỗ trợ.
- [x] `TASK-FAQ-02` Nhập câu trả lời tùy chọn, mở gợi ý rồi đáp án; đáp án không lộ trước tương tác.
- [ ] `TASK-FAQ-03` Gợi ý chỉ bước cụ thể, không bảo xem chunk; ví dụ không được bịa nếu nguồn không có.
- [ ] `TASK-FAQ-04` Tiến độ/answer draft theo contract lưu đúng, mở lại/export không mất câu hoặc lẫn câu khác.

### 25.5. Quiz (`quiz`)

- [ ] `TASK-QUIZ-01` Count/difficulty/topic/model/sources đúng; mỗi câu có options/answer/explanation hợp lệ.
- [x] `TASK-QUIZ-02` Chọn/đổi đáp án, bỏ trống/nộp bài/xem lời giải; đáp án a/b/c/d xuống dòng rõ và điểm được tính server đúng.
- [ ] `TASK-QUIZ-03` Kiểm answer key, giải thích và số liệu với nguồn; không dùng model tự xác nhận làm gold duy nhất.
- [ ] `TASK-QUIZ-04` Reload/re-submit/concurrency; attempts/observations không trùng, tải đúng format API hỗ trợ.

### 25.6. Flashcard (`flashcards`)

- [ ] `TASK-CARD-01` Đúng count và câu hỏi mặt trước/mặt sau, khái niệm không lặp hoặc hỏi ngoài nguồn.
- [ ] `TASK-CARD-02` Flip/next/previous/known/review bằng mouse/phím/mobile; không lệch card đang review.
- [ ] `TASK-CARD-03` Interval/due/review count đúng rule và thời gian; không giả FSRS/BKT nếu chỉ là rule khác.
- [ ] `TASK-CARD-04` Lưu/reload/review lặp/đổi user; progress, observation và export không sai scope hoặc đếm đôi.

### 25.7. Đề thi (`mock_exam`)

- [ ] `TASK-EXAM-01` MCQ/essay counts đúng cấu hình và Part I/II tách rõ, tổng câu/điểm nhất quán.
- [x] `TASK-EXAM-02` Làm MCQ và nhập tự luận, nộp rồi xem đủ đáp án từng câu; không chỉ mở được một câu.
- [ ] `TASK-EXAM-03` Chấm MCQ đúng; rubric tự luận có nguồn, điểm từng ý/tổng khớp; không gọi AI score là điểm chuyên gia.
- [ ] `TASK-EXAM-04` Markdown rubric/table/bold/list đúng, reload giữ bài làm nếu được hỗ trợ và export đầy đủ đề/đáp án theo quyền.

### 25.8. Case study (`case_study`)

- [ ] `TASK-CASE-01` Có bối cảnh/dữ kiện/nhiệm vụ/câu hỏi/gợi ý/tiêu chí, phân biệt dữ kiện nguồn với giả định được gắn nhãn.
- [ ] `TASK-CASE-02` Gợi ý theo tầng đi thẳng vào hướng phân tích, không nêu chunk và không lộ lời giải sớm.
- [ ] `TASK-CASE-03` UI nhập suy nghĩ, mở gợi ý/đối chiếu dễ dùng, layout không nhầm với bài trắc nghiệm.
- [ ] `TASK-CASE-04` Save/reload/export giữ câu trả lời/nội dung theo contract; không bịa quan sát mastery từ việc chỉ mở case.

### 25.9. Mind map (`mind_map`)

- [ ] `TASK-MAP-01` Sinh graph có root/node/edge hợp lệ, không orphan/cycle trái render contract hoặc quan hệ không có nguồn.
- [ ] `TASK-MAP-02` Diagram thực sự render, label đọc được, pan/zoom/fit tương tác ổn trên desktop/mobile.
- [ ] `TASK-MAP-03` Node dài/nhiều tầng/theme/empty/invalid graph có fallback rõ; không hiện raw code như kết quả cuối.
- [ ] `TASK-MAP-04` Save/reload/export đúng định dạng được công bố; nếu chỉ xuất Markdown thì UI không ghi là PNG/SVG/PDF.

### 25.10. Bảng vẽ (`canvas_board`)

- [ ] `TASK-CANVAS-01` Bố cục block/connection có ý nghĩa và khác mind map; dữ kiện/quan hệ không bị dịch sai.
- [ ] `TASK-CANVAS-02` Canvas không trắng, framing đủ nội dung, pan/zoom/fit và chọn block hoạt động nếu UI cung cấp.
- [ ] `TASK-CANVAS-03` Label không overlap, chiều cao đáp ứng nội dung, theme/mobile không che control.
- [ ] `TASK-CANVAS-04` Persist/reload/export không mất block/edge hoặc lấy snapshot chưa lưu.

### 25.11. So sánh nguồn (`compare_sources`)

- [x] `TASK-COMPARE-01` Ít nhất hai nguồn; snapshot không tự thêm tài liệu thứ ba ngoài lựa chọn.
- [ ] `TASK-COMPARE-02` Bảng tách nguồn/điểm giống/khác/mâu thuẫn/thiếu bằng chứng; không suy nguồn im lặng là phủ định.
- [ ] `TASK-COMPARE-03` Header/row/viền bảng/citation/scroll ngang và text wrap rõ trên mobile.
- [ ] `TASK-COMPARE-04` Reload/export giữ cột, quote và locator đúng từng nguồn, không tráo A/B sau sorting.

### 25.12. Đọc có chú giải (`annotated_reading`)

- [ ] `TASK-ANNOTATE-01` Chọn trích đoạn thật và tách annotation khỏi nguyên văn; không biến paraphrase thành quote.
- [ ] `TASK-ANNOTATE-02` Giải thích/thuật ngữ/câu hỏi đọc hiểu có căn cứ, không lặp bản tóm tắt.
- [ ] `TASK-ANNOTATE-03` UI phân biệt excerpt, note và nguồn, không highlight nhầm text hoặc tràn panel.
- [ ] `TASK-ANNOTATE-04` Lưu notebook/reload/export giữ cặp excerpt-annotation và source locator.

### 25.13. Podcast (`audio_script`)

- [ ] `TASK-POD-01` Script có hai vai đối thoại thực, có nội dung nguồn và thời lượng theo yêu cầu; không chỉ heading + độc thoại.
- [ ] `TASK-POD-02` Học ngay UI audio, hai giọng phân biệt, mixed Việt/Anh đọc đủ từ; không gắn video tab/header thừa.
- [ ] `TASK-POD-03` Play/pause/seek/speed/progress và đổi đoạn hoạt động thật; kiểm cả khi đang phát và đang dừng.
- [x] `TASK-POD-04` Export MP3 tải/giải mã/đo thời lượng/âm lượng thành công, không gọi script DONE là audio DONE.

### 25.14. Bài giảng video (`five_min_lesson`)

- [ ] `TASK-VIDEO-01` Script, storyboard, mọi ảnh cần thiết hoàn thành trong flow tạo; job không DONE khi visual còn partial.
- [ ] `TASK-VIDEO-02` Hình/label/narration cùng ý và nguồn; chữ/font/toán tử không sai, raw art khác nhau chứ không chỉ đổi overlay.
- [ ] `TASK-VIDEO-03` Preview video/seek/speed và thứ tự scene đúng, không dùng UI slide để báo đã có MP4.
- [ ] `TASK-VIDEO-04` Xuất MP4 bằng renderer hiện tại, tải/decode/frame/audio/sync/duration thật; không dùng file 21/10 thay bằng chứng bản mới.

### 25.15. Kế hoạch học (`study_plan`)

- [x] `TASK-PLAN-01` Có ngày/chủ đề/mục tiêu/thời lượng/hoạt động/sản phẩm, không lẫn đề thi hoặc script video.
- [ ] `TASK-PLAN-02` Thời gian phù hợp request/profile, prerequisite và bằng chứng; không tự suy mastery hoặc ưu tiên không có căn cứ.
- [x] `TASK-PLAN-03` Checklist hoạt động đúng từng dòng, tiến độ không tính heading/đáp án, không có tab video nhỏ.
- [x] `TASK-PLAN-04` Tick/save/reload/progress và notebook/export nhất quán; quyền cập nhật không chỉ kiểm ở FE.

### 25.16. Đề cương ôn thi (`exam_outline`)

- [x] `TASK-OUTLINE-01` Chủ đề, priority, weight, knowledge/question types/errors/review rõ; không tự tạo nguyên đề thi.
- [ ] `TASK-OUTLINE-02` Tổng trọng số 100%, đủ coverage của nguồn đã chọn; không tuyên bố bao quát mọi tài liệu nếu chỉ dùng excerpt.
- [x] `TASK-OUTLINE-03` UI bullet/checklist rõ, không video tab hoặc Markdown label lặp, các chủ đề cuối không bị cắt.
- [x] `TASK-OUTLINE-04` Tick/save/reload/export giữ đủ chủ đề và tiến độ, không trộn outline khác workspace.

## 26. TTS, media pipeline và export sâu

- [ ] `MEDIA-01` TTS một giọng đa ngôn ngữ cho Speaker và hai vai podcast đúng cấu hình; không đổi giọng ngoài ý muốn giữa từ Anh/Việt.
- [ ] `MEDIA-02` Bộ câu có JavaScript/API/SQL/tên model/từ Anh không dấu/số/công thức; không sót hoặc nuốt từ khi segmentation.
- [ ] `MEDIA-03` Đo khoảng ngắt/chuyển đoạn trên audio thật; prefetch/ghép không đảo thứ tự, lặp từ hay mất dấu câu.
- [x] `MEDIA-04` Một segment TTS fail/429; retry có giới hạn, không bỏ mất segment rồi báo audio đủ.
- [ ] `MEDIA-05` Seek tới đầu/giữa/cuối, speed chậm/nhanh, pause→seek→play; thời gian hiển thị khớp audio thật.
- [ ] `MEDIA-06` Đóng modal/đổi task/mất tab; giải phóng audio URL/listener, không tiếp tục phát hai player.
- [ ] `MEDIA-07` Storyboard giữ số/công thức/đơn vị từ nguồn; correction không biến thông tin sai thành quote hợp lệ bằng string match.
- [ ] `MEDIA-08` Kiểm visual plan source-span và OCR raw illustration riêng với chữ overlay; không cấm chữ hợp lệ do renderer thêm.
- [ ] `MEDIA-09` Kiểm readable bytes, aspect ratio, raw image hash/composed hash và mapping narration-shot; reject thiếu/trùng/stale.
- [ ] `MEDIA-10` Image generation thất bại giữa batch; checkpoint giữ shot thành công, retry không tính quota lại vô ích hoặc báo xong sớm.
- [x] `MEDIA-11` Regenerate nội dung/ảnh phải invalidate export; cached MP4 cũ không được coi ready dưới policy/version mới.
- [ ] `MEDIA-12` Hai export cùng artifact, restart encoder và lease timeout; một asset hợp lệ được công bố, file partial không được download.
- [ ] `MEDIA-13` Dùng FFprobe/FFmpeg kiểm codec/resolution/duration/audio track/decode/volume/frame thay đổi và A/V sync.
- [ ] `MEDIA-14` Kiểm âm thanh không silence padding giả thời lượng; thời lượng chấp nhận dựa policy đã khóa, không hạ sau khi nghe file.
- [ ] `MEDIA-15` Download qua browser và API, kiểm file signature/mime/Content-Disposition/size/hash; URL hết hạn và ACL đúng.
- [ ] `MEDIA-16` Lưu actual image/TTS/text provider và model từng giai đoạn; một model script không được ghi thành provider mọi ảnh/voice.
- [ ] `MEDIA-17` Demo live và media fixture/historical để riêng; visual scientific correctness cần đánh giá khác với decode/frame pass.
- [ ] `MEDIA-18` Không đủ quota thì BLOCKED với checkpoint, không dùng ảnh placeholder/reused làm bằng chứng đã sinh đủ video mới.

## 27. Memory, notebook, pending facts và knowledge graph

- [x] `MEM-01` Hai chế độ bộ nhớ dài hạn/sổ tay lọc đúng memory_type; nút tạo đúng loại, không tạo study note trong long-term do state cũ.
- [x] `MEM-02` Create fact/note với tiếng Việt/Anh, text dài, tag/type/importance theo control hiện có; API validation và owner đúng.
- [x] `MEM-03` Icon notebook mở editor giữa màn hình; edit/add/remove content, save/cancel/reload đúng, lỗi lưu không báo thành công.
- [x] `MEM-04` Pin/unpin/importance update đúng, không mất trọng số cũ ngoài rule hoặc tự thay memory_type.
- [ ] `MEM-05` Search/filter/paging/bulk-select/delete với hơn 100 item; atomic ACL và confirmation đúng.
- [x] `MEM-06` Tạo hội thoại có durable memory signal và hội thoại không có; chỉ loại cần thiết được queue extraction.
- [ ] `MEM-07` Worker extraction đúng trigger/user/window, không đọc blocked/failed/staged future messages; retry không gọi LLM lặp ngoài contract.
- [x] `MEM-08` Candidate chỉ ở pending trước approve; không được recall hoặc vào graph trước đồng ý.
- [x] `MEM-09` Approve/reject/duplicate approve/wrong-owner; mutation atomic, reject không tạo fact/graph ngầm.
- [ ] `MEM-10` Fact approved được embed/enrich, sửa/xóa làm invalidation/refresh đúng; graph không giữ nội dung cũ trái contract.
- [ ] `MEM-11` Entity/triple/predicate/type tiếng Việt/Anh chuẩn hóa và dịch UI; không tạo relation lặp do đổi ngôn ngữ.
- [ ] `MEM-12` Cập nhật fact mâu thuẫn hoặc theo thời gian; graph đánh dấu superseded thay vì coi cả hai đều hiện hành vô điều kiện.
- [x] `MEM-13` Xóa một fact có edge chung; chỉ xóa link không còn evidence, không xóa graph của fact/user khác.
- [ ] `MEM-14` Graph node/edge count, relation list, search/filter/pan/zoom/limit 200 theo UI và API limit; không chỉ vẽ đẹp nhưng số sai.
- [ ] `MEM-15` KPI popover/activity chart đối chiếu DB cùng user/type/timezone và bộ lọc; không cộng pending/archived sai.
- [ ] `MEM-16` Chat thống nhất recall đúng authenticated user trong conversation chia sẻ; chỉ fact đã duyệt đúng scope được dùng, history/memory không tự thành bằng chứng mastery hoặc citation học liệu. Edit không dùng ngữ cảnh từ nhánh tương lai cũ.
- [x] `MEM-17` Cache bundle nguyên tử, timeout/cancel drain session; shared-conversation invalidation không rò user hoặc giữ stale fact.
- [ ] `MEM-18` AIConfig key/default thay đổi được dùng bởi worker Memory đúng scope; key user khác không bị kế thừa.
- [x] `MEM-19` Đối chiếu mọi preference/attribute/cleanup API còn trong OpenAPI; endpoint cũ không trở thành đường bỏ qua ownership.

## 28. Dashboard, Analytics, feedback, notification và Settings

- [ ] `OPSUI-01` Dashboard counts/recent activity đối chiếu dữ liệu thật theo workspace/user, không fake zero khi một API fail.
- [ ] `OPSUI-02` Analytics date filter/timezone/provider/model và chart/KPI cùng scope, total nhất quán sau thêm/xóa.
- [ ] `OPSUI-03` Usage ưu tiên provider usage; estimate/unknown có nhãn, không dùng tổng token hoặc cost thiếu làm kết luận hiệu quả.
- [ ] `OPSUI-04` Monitoring/export chỉ admin theo API policy; data được lọc secret và user/workspace đúng.
- [x] `OPSUI-05` Like/dislike/report message kiểm membership và message-conversation chain; user ngoài không gửi/đọc summary.
- [ ] `OPSUI-06` Kiểm feedback sau restart/replica; nếu vẫn RAM thì không coi đó là telemetry bền vững hoặc nghiên cứu hoàn chỉnh.
- [ ] `OPSUI-07` Job thành công/lỗi và approval tạo đúng một notification cho đúng recipient còn quyền; retry không nhân đôi.
- [x] `OPSUI-08` Inbox unread/read-one/read-all/paging/deep link; không mark/read notification người khác bằng UUID.
- [ ] `OPSUI-09` Nhắc ôn mặc định tắt, opt-in theo thiết bị và mốc giờ đúng; không nói có push/email khi app đóng nếu chưa triển khai.
- [x] `OPSUI-10` Settings profile và recent activity lấy ngày sự kiện thật; membership joined_at không phải workspace created_at.
- [x] `OPSUI-11` Profile đổi user/request đảo thứ tự, refresh và lỗi một panel; không overwrite form đang nhập bằng response stale.
- [x] `OPSUI-12` Theme/locale lưu đúng, account/help route cũ redirect, liên kết tới AI Config/KB/Memory đúng đường.
- [x] `OPSUI-13` Health trong Settings là liveness; UI không gọi provider sẵn sàng chỉ vì API HTTP 200.

## 29. Security và data governance xuyên hệ thống

- [ ] `SEC-01` Audit endpoint inventory không bỏ route phụ/legacy; mỗi route có auth/ACL/schema/rate limit phù hợp.
- [ ] `SEC-02` IDOR toàn resource family, UUID hợp lệ nhưng foreign, nested mismatch và bulk mixed scope; cache hit cũng phải chặn.
- [ ] `SEC-03` Stored/reflected XSS trong filename/title/Markdown/HTML/math/code/diagram/feedback; không execute script hoặc link javascript.
- [ ] `SEC-04` SQL/command/template injection ở search/sort/export/FFmpeg/filename; dùng fixture an toàn, không thực thi lệnh nguy hiểm.
- [ ] `SEC-05` SSRF redirect/DNS/private IP với URL/image fetch/citation/export; không chỉ test upload URL chính.
- [ ] `SEC-06` Prompt injection trong nguồn/tool/Memory; không exfiltrate credential, vượt role hoặc tự approve action.
- [ ] `SEC-07` Rate/concurrency/quota limits trên auth/chat/upload/voice/study/image; boundary có response hữu ích và slot được giải phóng.
- [ ] `SEC-08` Error 4xx/5xx, logs/traces/HAR/export không rò stack/DB URL/key/refresh token/email dư thừa.
- [ ] `SEC-09` CORS/cookie/Origin và CSRF cho endpoint dùng cookie; không dựa vào một header do client tự khai.
- [ ] `SEC-10` Presigned/object download/path traversal và Content-Disposition; không truy cập local file hoặc bucket/object khác tenant.
- [ ] `SEC-11` Secrets encryption key/rotation/file permission/atomicity/backups; không commit secret hoặc làm mất credential khi restart.
- [ ] `SEC-12` npm production audit/Python dependency scan và lockfiles; kết quả scan là một thời điểm, không hứa vĩnh viễn không lỗ hổng.
- [ ] `SEC-13` Kiểm privacy boundary của shared workspace, personal Memory, assessment, provider account và notification.
- [ ] `SEC-14` Chốt retention/deletion/export/reset/consent cho dữ liệu học; phần chưa có API phải ghi gap hoặc triển khai trước khi quảng bá.
- [ ] `SEC-15` Xóa dữ liệu thử qua API có kiểm quyền; DB/object/graph/cache/summary sau xóa đáp ứng policy đã công bố.
- [ ] `SEC-16` Dữ liệu thật gửi provider nào, bằng scope/consent nào và có che PII không; benchmark không lẫn nguồn cá nhân.
- [ ] `SEC-17` Quét gói nộp/source/evidence trước chia sẻ; không có `.env`, key, browser storage hoặc file account mã hóa kèm khóa giải mã.

## 30. Transaction, recovery, migration và vận hành

Chỉ fault injection trên stack thử hoặc khi đã có backup/đồng ý; không tắt
DB/Redis/MinIO/worker đang phục vụ công việc khác để chứng minh một ca.

- [ ] `RECOVER-01` Fresh install từ hướng dẫn với DB/bucket mới; migrations/seed/config không cần thao tác bí mật ngoài tài liệu.
- [ ] `RECOVER-02` Upgrade rồi rollback/forward trên bản sao dữ liệu; FK/index/vector/JSON contract không drift.
- [ ] `RECOVER-03` Restart backend khi idle và giữa request; graceful shutdown/cancel/terminal đúng, không leak stream slot.
- [ ] `RECOVER-04` Kill/restart OCR/index/enrichment/study/memori/agentic từng loại; job recovery đúng queue và bounded retry.
- [ ] `RECOVER-05` Redis cache outage khác broker outage; không mất durable jobs chỉ vì cache bị flush, không fail-open lock.
- [ ] `RECOVER-06` PostgreSQL outage/deadlock/connection pool exhaustion; rollback/timeout hữu hạn, không session treo sau cancel.
- [ ] `RECOVER-07` MinIO download/upload lỗi và disk full trong extract/export; không publish file partial hoặc mất original cũ.
- [ ] `RECOVER-08` Neo4j chậm/down; strict/non-strict behavior và status/capability chính xác.
- [ ] `RECOVER-09` Outbox dispatcher crash sau publish trước ack; duplicate event không duplicate notification/artifact/action.
- [ ] `RECOVER-10` Reconciler nhận job mất task, stale lease và phiên bản cũ; không lấy job đang thực sự chạy để queue lại vô hạn.
- [ ] `RECOVER-11` Provider 429/5xx/malformed response/slow first token/idle stream; retry không vượt global deadline.
- [ ] `RECOVER-12` Backup restore được kiểm bằng đọc file/hỏi một câu/mở artifact thật; backup tồn tại chưa là restore pass.
- [ ] `RECOVER-13` Log correlation trace/run/job/message và health alert đủ truy vết; secret được lọc, retention có giới hạn.
- [ ] `RECOVER-14` Sau test tài nguyên trở về nền, không orphan task/connection/temp files; không xóa lịch sử lỗi để báo stack sạch.

## 31. Performance, capacity, soak và SLO

Các mốc dưới đây là **mục tiêu ban đầu để khóa trước đo**, không phải kết quả
hiện có: Fast Chat P95 first token ≤ 5 giây; Standard RAG P95 first token ≤ 8
giây; Agent tương tác P95 terminal ≤ 60 giây. Media/ingestion là async có
progress/deadline riêng. Nếu cần mục tiêu khác phải duyệt trước lượt chính,
không sửa mốc sau khi thấy số đo. Không load-test dịch vụ cloud ngoài quyền/quota.

- [ ] `PERF-01` Khóa workload gồm input size/modality/task/concurrency, timeout, cold/warm cache và tài nguyên máy.
- [ ] `PERF-02` Warm-up riêng, đo ít nhất 30 request hợp lệ mỗi nhóm nếu quota cho phép; nếu thiếu phải báo sample nhỏ, không dùng P95 để bảo đảm SLO.
- [ ] `PERF-03` Ghi TTFT và time-to-terminal riêng cho Fast/Standard/Agent; tính cả timeout/failure, không loại request chậm.
- [ ] `PERF-04` Đo ingest theo bytes/pages/audio duration và queue wait/extract/embed/enrich; không gộp mọi format thành một latency.
- [ ] `PERF-05` Đo Study queue wait/generation/validation/media/export; nhận HTTP 202 nhanh không thay latency toàn tác vụ.
- [ ] `PERF-06` Chạy 1/2/4 user và boundary vượt capacity có kiểm soát; fairness/429/slot release đúng, không hàng đợi tăng vô hạn.
- [ ] `PERF-07` Soak tối thiểu 60 phút ở tải được phép trên stack thử; đo RSS/connection/CPU/disk/task backlog trước-sau, gia hạn nếu cần claim production.
- [ ] `PERF-08` Fault/recovery có nhiều lần lặp và denominator; không suy recovery rate >99% từ một lần restart thành công.
- [ ] `PERF-09` Đếm duplicate artifact/action, cancellation cleanup và resource leak bằng ID/DB, không quan sát bằng mắt.
- [ ] `PERF-10` Báo token/provider usage/cost estimate/unknown, model fallback và lỗi external riêng; không đổ mọi timeout cho model mà không trace.

## 32. Protocol, dataset và chống leakage cho nghiên cứu

**Nguồn chuẩn:** `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`,
`docs/research/LEARNING_DECISION_PROTOCOL.md`, workbook paper và `server/evaluation/`.

- [x] `RESEARCH-01` Chốt ba câu hỏi: chất lượng truy hồi/QA đa phương thức, kiểm chứng/citation và quyết định có ràng buộc; mỗi claim có task/gold/metric.
- [x] `RESEARCH-02` Ghi rõ đóng góp kiến trúc/module, không tuyên bố Hybrid RAG trước đây chưa có multimodal hoặc chỉ nhiều Agent là mới.
- [ ] `RESEARCH-03` Khóa bản protocol, primary metric, hypotheses, sample size/cách chọn, exclusions, seeds và stopping rule trước inference.
- [ ] `RESEARCH-04` Lập bảng ba dataset: nguồn/revision/license/full size/downloaded size/modalities/fields/split/gold/task/limitations.
- [ ] `RESEARCH-05` Download/checksum/asset integrity; thiếu ảnh/annotation hoặc sai revision phải báo lỗi, không âm thầm bỏ mẫu.
- [ ] `RESEARCH-06` Test đã mở dùng trong debug phải gắn inspected; chọn confirmatory split/nguồn mới chưa dùng tune khi khả thi, không đổi tên lượt cũ thành chưa thấy.
- [ ] `RESEARCH-07` Tách split theo official source/user như protocol; kiểm duplicate/near-duplicate nguồn và label leakage qua index/context.
- [ ] `RESEARCH-08` Không upload answer key hoặc gold supporting labels vào corpus retriever; input inference không chứa đáp án kỳ vọng.
- [ ] `RESEARCH-09` Snapshot source, dirty diff, image, prompt, model actual, tokenizer/embedding, reranker, corpus/chunks/assets/index và policy version.
- [ ] `RESEARCH-10` Runner bắt buộc case coverage đầy đủ, model strict và checksum; source fingerprint không được giả là đã khóa corpus/index.
- [ ] `RESEARCH-11` Mọi error/refusal/timeout giữ prediction record; incomplete run có coverage/error rate, không báo metric trên phần đẹp như full run.
- [ ] `RESEARCH-12` Khóa dev tuning trước test; thay router/weight/prompt/gate sau xem test cần protocol/version/lượt đánh giá mới.
- [ ] `RESEARCH-13` Raw dataset và derived interaction data chưa rõ license giữ local; gói nộp có manifest/lệnh tải lại, không tự cấp quyền phân phối.

## 33. MultiModalQA: truy hồi và QA đa phương thức

- [ ] `MMQA-01` Đối chiếu official train/dev/test và task type, modality/answer schema; dùng đúng scorer upstream cho QA.
- [ ] `MMQA-02` Kiểm text/table/image asset đầy đủ và gold IDs map đúng sang document/chunk/asset của adapter.
- [ ] `MMQA-03` Tách rõ candidate-scoped component experiment với full-corpus retrieval; không gán metric loại trước cho loại sau.
- [ ] `MMQA-04` Lập cohort text-only/table-only/image-only và hỗn hợp/multi-hop, balanced pilot cùng distribution thật được báo riêng.
- [ ] `MMQA-05` So BM25, text vector, hybrid text và native multimodal trên cùng candidate/corpus, query, top-k và split.
- [ ] `MMQA-06` Kiểm index/query không đọc gold supporting context để thu hẹp retrieval cho proposed mà baseline không được hưởng.
- [ ] `MMQA-07` Đo Recall/Precision/MRR/nDCG và coverage theo modality khi gold phù hợp; ghi k và denominator.
- [ ] `MMQA-08` Chạy QA end-to-end trên tập đã khóa; lưu answer/predicted source/locator/actual model/latency/tokens/error từng câu.
- [ ] `MMQA-09` Scorer answer list/numeric/unit không tự làm gold match bằng sửa answer sau inference; report EM/F1 official và proxy riêng.
- [ ] `MMQA-10` Citation document/locator matching và claim entailment tách riêng; không gọi khớp ID là faithfulness.
- [ ] `MMQA-11` Phân tích giảm text Recall khi thêm kênh native; chỉ sửa fusion/router trên dev rồi đánh lại tập chưa dùng tune.
- [ ] `MMQA-12` Báo tổng thể, từng modality và multi-hop, interval cùng failure; không chỉ chọn nhóm image có cải thiện.

## 34. RAGTruth: kiểm chứng và ảo giác

- [ ] `TRUTH-01` Chốt response-level hay span-level task; conversion từ word/span sang nhãn có quy tắc trước inference.
- [x] `TRUTH-02` Chọn nguồn/câu bằng seed không dựa nhãn hoặc kết quả model; group source để tránh response cùng nguồn bị coi độc lập.
- [ ] `TRUTH-03` Critic chỉ nhận source/response/question cần thiết, không nhận gold annotation hoặc baseline verdict.
- [ ] `TRUTH-04` Chạy trên test chưa tune với fixed actual model/prompt/version; quota lỗi không lặng lẽ thay model hoặc bỏ mẫu.
- [ ] `TRUTH-05` So controls accept-all/reject-all và detector baseline phù hợp; không dùng accuracy riêng trong dữ liệu lệch lớp.
- [ ] `TRUTH-06` Tính confusion matrix/precision/recall/F1/false positive/false negative và coverage; span metrics chỉ báo nếu thực sự dự đoán span.
- [ ] `TRUTH-07` Phân loại unsupported/contradicted/implicit-true/scoped limitation theo protocol; không đổi gold sau khi biết model trả gì.
- [ ] `TRUTH-08` Phân tích false positive trên dev để sửa Critic, coverage và bilingual handling; historical test score giữ nguyên phiên bản.
- [ ] `TRUTH-09` Kiểm detection khác với answer correction; detector tốt không tự chứng minh generated answer sau sửa đã đúng.
- [ ] `TRUTH-10` Báo CI/group unit, provider errors, task subset và nguồn đủ/thiếu; không trình pilot nhỏ thành benchmark toàn RAGTruth.

## 35. Cognitive Tutor và nghiên cứu quyết định học tập

- [x] `LEARN-01` Pin example revision/Git blob/SHA-256, kiểm 16.857 rows/587 learners/12 skills theo snapshot hiện có; nếu khác phải điều tra, không ép count.
- [x] `LEARN-02` Student split disjoint, giữ thứ tự lịch sử; không random row khiến tương lai cùng người lộ vào train.
- [x] `LEARN-03` Mọi feature/prediction tạo trước khi append correctness hiện tại; prior/logistic fit train, không fit test.
- [x] `LEARN-04` So global/skill prior, last response, empirical mean, Beta và logistic; parameters và handling cold start được khóa.
- [x] `LEARN-05` Tính AUC/Brier/log loss/accuracy theo learner-state task; bootstrap theo learner, không biến response correctness thành mastery gold.
- [x] `LEARN-06` Kết quả sau pilot đã đọc chỉ là replay/check; không gọi test xác nhận mới cho Beta vừa được chọn sau xem số.
- [ ] `LEARN-07` Khóa thêm tập ràng buộc chưa dùng chỉnh rule nếu muốn đánh giá generalization; tách khỏi 32 ca development cũ.
- [ ] `LEARN-08` So rule/LLM/RAG learner-context/Agent theo protocol mở rộng; mọi bên cùng profile/evidence/policy, không chỉ Agent có biết constraints.
- [ ] `LEARN-09` Kiểm cold start, evidence thiếu, topic shift, short session, due review, conflicting goal và approval policy ngoài template cũ.
- [ ] `LEARN-10` Chấm action/topic/time/approval/evidence compliance riêng; latency Agent phải ghi có/không DB/LLM/network.
- [ ] `LEARN-11` Brier của dự đoán next-answer không dùng để calibration cho heuristic confidence/expected benefit của action.
- [ ] `LEARN-12` Muốn báo NDCG/Hit@k/pairwise quality phải có relevance/action gold độc lập; synthetic spec không tự là expert utility.
- [ ] `LEARN-13` Đối chiếu offline replay với journey product phần 23 nhưng không trộn thành một dataset người học thật.

## 36. Baseline nội bộ và năm mô hình paper

Workbook hiện chọn DrQA (2017), RAG (2020), Self-RAG (2024), CRAG (2024),
MAIN-RAG (2025). Đây là lựa chọn trong tài liệu, **không phải năm reproduction
đã chạy**. Benchmark so retrieval và benchmark so answer cần task tương thích;
text-only model không thể được coi có native vision chỉ bằng đổi tên.

- [ ] `BASE-01` Chốt với yêu cầu giảng viên năm phương pháp/mốc năm, khả năng source/checkpoint và task tương thích; thay phương pháp phải có lý do khoa học.
- [ ] `BASE-02` DrQA thật gồm sparse retriever + reader theo paper/checkpoint; BM25 + LLM không được gọi là reproduction DrQA.
- [ ] `BASE-03` RAG thật/checkpoint hoặc adaptation có nhãn; vector + API LLM không tự là tái lập đầy đủ mô hình RAG 2020.
- [ ] `BASE-04` Self-RAG kiểm reflection-token/checkpoint hoặc mô tả adaptation; prompt tự phản biện không được ghi là mô hình gốc.
- [ ] `BASE-05` CRAG có retrieval evaluator/corrective policy; web access/corpus/budget phải công bằng hoặc tách chế độ.
- [ ] `BASE-06` MAIN-RAG xác minh paper/official source và filtering protocol; không thay bằng nhiều LLM call tùy ý rồi ghi đúng paper.
- [ ] `BASE-07` Chạy cấu hình nội bộ B0 Direct LLM, B1 sparse, B2 dense, B3 hybrid, P0 evidence, P1 critic, P2 decision, P3 DAG dưới tên đầy đủ.
- [ ] `BASE-08` Kiểm đường thực thi thực của mỗi cấu hình bằng trace/tool flags; code hỗ trợ lựa chọn chưa là bằng chứng đã đo.
- [ ] `BASE-09` Cùng tập question/corpus/split/gold, model khi mục tiêu là kiến trúc, context/output budget và retry policy; báo phần không thể đồng nhất.
- [ ] `BASE-10` Baseline paper checkpoint khác generator cần bảng riêng; không ép cùng API model làm mất đặc trưng phương pháp rồi vẫn gọi reproduction.
- [ ] `BASE-11` Methods text-only dùng giao thức text evidence chung hoặc báo unsupported đúng nghĩa; cùng case IDs không tự làm capability công bằng.
- [ ] `BASE-12` Mỗi phương pháp có run manifest/predictions/config/code reference và metric; chưa chạy phải ghi chưa chạy, không lấy số paper khác dataset để ghép.

## 37. Ablation và điểm đóng góp

- [ ] `ABL-01` Full proposed so bỏ Critic trên cùng protocol; đo factual/citation quality và chi phí, không chỉ completion.
- [ ] `ABL-02` Bỏ bounded re-plan; đo lỗi sửa được và latency/token tăng thêm, giữ cùng maximum budget hoặc báo lệch.
- [ ] `ABL-03` Bỏ graph retrieval trên task có gold phù hợp; không suy graph hiệu quả nếu cohort không cần quan hệ.
- [ ] `ABL-04` Bỏ native image/table channel, giữ extraction text chung; đo từng modality, không đổi hai yếu tố cùng lúc.
- [ ] `ABL-05` Bỏ locator preservation; đo source-location correctness, không chỉ answer F1.
- [ ] `ABL-06` Complexity router so always-Agent; đo routing success/overhead và các câu đơn giản không bị làm chậm vô ích.
- [ ] `ABL-07` Decision có/không topic/time/evidence guard trên tập development độc lập; không gọi bỏ safety để thắng latency là cải tiến tốt.
- [ ] `ABL-08` Pre-register ablation chính, không chạy mọi tổ hợp rồi chỉ báo tổ hợp thắng; giữ cả kết quả không cải thiện.

## 38. Scoring, thống kê, hình và kết luận

- [x] `STAT-01` Kiểm scorer bằng unit cases gold, answer rỗng/list/number/refusal và metric denominator; không dùng scorer lỗi để kết luận kiến trúc lỗi.
- [ ] `STAT-02` Tách primary/secondary/exploratory metrics và report coverage/error/refusal; missing output không được biến thành không thuộc mẫu.
- [ ] `STAT-03` Paired comparison đúng case; cluster theo source/learner/template khi có phụ thuộc, không coi 32 template-derived ca là 32 quan sát độc lập.
- [ ] `STAT-04` CI/effect size và kiểm định phù hợp, correction khi nhiều so sánh; không suy hơn hẳn từ điểm trung bình nhỉnh nhẹ.
- [ ] `STAT-05` Lặp seed/order khi model stochastic và quota cho phép; same model alias không bảo đảm backend revision cố định, ghi giới hạn đó.
- [ ] `STAT-06` Chạy method order cân bằng, warm/cold cache công bằng; tách benchmark với tải ngoài và generation video.
- [ ] `STAT-07` Sinh bảng/biểu đồ từ summary có provenance, không nhập số đẹp thủ công; label sample/split/task/error rõ.
- [ ] `STAT-08` Cost không có billing giữ unknown/estimated; actual usage/cost/latency không gộp benchmark component với toàn Chat.
- [ ] `STAT-09` Claim chỉ ở mức metric/task đã đo; synthetic compliance không thành learning gain và local smoke không thành paper superiority.
- [ ] `STAT-10` Xuất đầy đủ prediction/failure và mã tái lập; người khác tính lại metric ra cùng số trong tolerance đã khóa.

## 39. Đánh giá độc lập và người học thật

- [x] `HUMAN-01` Chuẩn bị phiếu mù chứa câu hỏi, nguồn và output xáo thứ tự; bỏ tên model/method/gold, giữ key riêng.
- [ ] `HUMAN-02` Người chấm độc lập đánh factual support, citation entailment, relevance, refusal và usefulness bằng rubric thống nhất.
- [ ] `HUMAN-03` Hai người chấm nếu khả thi, pilot rubric trên dev riêng, lưu bất đồng và adjudication; không đổi nhãn để khớp AI.
- [ ] `HUMAN-04` Với quyết định học, chuyên gia xem profile/mục tiêu/ràng buộc và action/alternatives, chấm rationale/relevance/safety riêng.
- [x] `HUMAN-05` AI-assisted review lưu nhãn riêng, reviewer_kind rõ; không hoàn thành gate HUMAN bằng AI tự chấm.
- [ ] `HUMAN-06` Nếu claim learning gain, chốt consent, pre/post test tương đương, comparator/assignment, thời gian, sample-size/power và cách tránh luyện đúng câu test.
- [ ] `HUMAN-07` Thu dữ liệu người học tự nguyện/ẩn danh, phân tích gain/engagement và ràng buộc ethics; không tạo người tham gia hoặc kết quả giả.
- [ ] `HUMAN-08` Không đủ người/expert/thời gian thì thu hẹp claim với giảng viên; không đổi thành hoàn tất chỉ vì hết hạn nộp.

## 40. Chốt bản cuối, tài liệu và bàn giao

- [ ] `FINAL-01` Sửa hết lỗi blocker về đăng nhập, quyền, mất dữ liệu, lưu sai user, false success và export advertised không hoạt động; có regression từng lỗi.
- [x] `FINAL-02` Chạy bộ unit/integration hợp lý trên bản đóng băng; full suite cuối có XML, skip reason và source before/after.
- [ ] `FINAL-03` Chạy TypeScript/ESLint/build/frontend tests và browser matrix có dữ liệu; không lấy build pass thay UI state pass.
- [ ] `FINAL-04` Chạy golden journey mới từ register/login/upload đến Chat/Study/observation/decision/note/download; không seed trực tiếp để bỏ flow chính.
- [x] `FINAL-05` Lập bảng phủ toàn bộ 55 tiêu chí cũ bằng các mã trong plan mới; một test function không được tính thành một tiêu chí product.
- [ ] `FINAL-06` Kiểm mọi mục `[x]` có evidence đúng revision; FAIL/BLOCKED/NA/NOT RUN riêng, không biến 55 test hồi quy thành 55/55 tiêu chí.
- [ ] `FINAL-07` Đồng bộ docs/API/UML/inventory/README với source; phân biệt current/target và lịch sử/kết quả mới.
- [ ] `FINAL-08` Xuất Word/Excel/biểu đồ từ số liệu thật; bảng dataset, năm phương pháp, phương pháp đề xuất và giới hạn nhất quán.
- [ ] `FINAL-09` Kiểm gói source/evidence mở được trên máy khác, manifest/checksum/lệnh chạy đúng; không có secret, data chưa được phép phân phối hoặc dependency cache khổng lồ.
- [ ] `FINAL-10` Kịch bản demo có login, nguồn thật, câu hỏi có citation, trace, làm bài và quyết định có nguồn; media cũ chỉ là phương án dự phòng có nhãn.
- [ ] `FINAL-11` Backup artifact đạt và giữ workspace acceptance cho thầy xem; chỉ dọn fixture do lượt này tạo bằng danh sách UUID đã ghi, không xóa lỗi để đẹp thống kê.
- [x] `FINAL-12` Kết luận ba gate riêng: chức năng, vận hành và nghiên cứu; không ký đạt gate còn thiếu hoặc hứa mọi đầu ra AI đúng 100%.

## Bổ sung công việc từ tổng hợp giữa kỳ ngày 31/10

Nguồn bắt buộc đối chiếu: [Tổng hợp phát hiện và đề xuất](../../cleanup/ARCHIVE.md#archived-12eac5d2b0e0b98b),
đặc biệt mục 7 về hiện trạng, mục 9 về kiến trúc mục tiêu và mục 11 về gói triển khai.
Mục 1–6 của tài liệu đó là lịch sử, không tự biến mọi phát hiện thành lỗi hiện hành.

**Phạm vi đếm:** giữ 644 mã nghiệm thu; mốc trước bổ sung là 115 PASS. Các ô **Wxx**
dưới đây là công việc triển khai/chuẩn bị bằng chứng, không phải mã nghiệm thu mới
và không cộng vào mẫu số 644. Mỗi công việc phải đối chiếu các mã nghiệm thu liên quan;
hoàn thành một gói không tự tích toàn bộ các mã đó. Mục tiêu mới chưa có contract
chỉ được ghi TARGET, không được âm thầm đổi điều kiện của một mã đang kiểm.

### Ma trận phát hiện → công việc → nghiệm thu

| Phát hiện/thiết kế | Công việc còn thiếu hoặc cần kiểm lại | Mã nghiệm thu liên quan |
|---|---|---|
| E01, E06 | Lưu feedback PostgreSQL; server resolve user/workspace/message/query/trace/pattern thật, không tin metadata client hoặc cast message ID thành run ID. | `OPSUI-05`, `OPSUI-06`, `SEC-13`, `RECOVER-13` |
| E02, E04 | Metric và meta-pattern usage từ execution/step bền vững; dedup retry/Edit/cancel, cửa sổ thời gian và denominator đúng. | `OPSUI-02`, `OPSUI-03`, `RECOVER-09`, `STAT-08` |
| E03 | Adjustment chỉ ở shadow/approval/version/rollback sau khi metric đủ provenance; không gọi schema chưa dùng là router tự học. | `RAG-11`, `MODEL-17`, `SEC-14`, `STAT-09` |
| E05, E07, E08, E09, A06 | Thiết kế migration telemetry, tenant FK/unique/retention, backfill/orphan/rollback; ERD 60/127 vẫn TARGET tới khi ORM/migration/DB thực khớp. | `RECOVER-02`, `SEC-13`, `SEC-14`, `FINAL-07` |
| P01, P02, P03 | Sửa đúng tầng dịch/nguồn/storyboard/ảnh/OCR/composition/TTS; chốt video bằng generation mới, download/decode MP4, A/V và review nội dung. | `TASK-VIDEO-01`, `MEDIA-11`, `GATE-D` |
| P04 | Lỗi đề cương ba chủ đề đã có generation/browser đạt; chỉ duy trì regression, không mở lại FAIL từ snapshot 28/10. | `TASK-OUTLINE-01`, `TASK-OUTLINE-03` |
| P05, P06 | Triage advisory trên image thật và route legacy/caller/auth; retirement có compatibility test, không sửa dependency đóng băng tùy tiện. | `SEC-01`, `SEC-12`, `GATE-E` |
| P07 | Quyền ADMIN Memori phải rõ membership/owner/exception/audit; kiểm chéo user và thống nhất source/API/diagram, không quảng bá owner-only tuyệt đối. | `MEM-19`, `SEC-13`, `SEC-14`, `FINAL-07` |
| P08, P10, A05 | Fault/checkpoint/lease/CAS/duplicate delivery, reconnect/cancel/Edit và side effect; capacity/P95/restore trên stack thử, không gọi health là SLO. | `AGENT-11`, `AGENT-13`, `RECOVER-03`, `RECOVER-04`, `RECOVER-09`, `RECOVER-12`, `GATE-E` |
| P09, A08 | Manual/Auto đúng capability/access/quota/deadline; TTFT/error/actual usage/cost có provenance, UI revalidate và cùng trạng thái sau reload. | `MODEL-14`, `MODEL-15`, `MODEL-16`, `MODEL-17`, `OPSUI-03`, `STAT-08` |
| R01, R03, A02 | Capability discovery theo workspace/version, câu trung tính tìm được ảnh/bảng khi phù hợp; fusion/rerank theo modality, tune dev rồi khóa test. | `RAG-03`, `ABL-03`, `ABL-04`, `ABL-05`, `STAT-02` |
| R02, A03 | Critic phân biệt thiếu nguồn/mâu thuẫn/ngữ cảnh/unsupported; giữ phần hợp lệ, đo false refusal và entailment bằng nhãn độc lập. | `AGENT-08`, `CITE-01`, `ABL-01`, `STAT-02`, `HUMAN-02` |
| R04, R05, R08 | Full-corpus QA/locator; năm paper/baseline cùng task/model/budget; ablation, CI và toàn bộ failure, không gọi ba câu smoke là benchmark chính thức. | `ABL-01`, `ABL-02`, `ABL-08`, `STAT-03`, `STAT-04`, `STAT-06`, `STAT-10`, `GATE-F` |
| R06, R07, A04 | Learner observations/concept/prerequisite, calibration và rank/alternatives cùng ràng buộc; không dùng 32 nhãn AI thành expert utility/learning gain. | `DECISION-10`, `DECISION-11`, `DECISION-12`, `ABL-07`, `HUMAN-04`, `HUMAN-06` |
| R09, A07 | Chạy đủ nhóm file và 16 Study types; audio là transcript, video input vẫn disabled. Sandbox tính toán/native media chỉ rollout khi có thiết kế ACL/resource/provenance và test riêng. | `UPLOAD-11`, `UPLOAD-16`, `SEC-04`, `GATE-B`, `GATE-D` |
| R10 | Review độc lập/consent/OAuth cancel-error cần thực tế; AI chỉ chuẩn bị công cụ, không tạo người chấm hoặc xác nhận giả. | `OAUTH-08`, `HUMAN-02`, `HUMAN-03`, `HUMAN-04`, `HUMAN-06`, `HUMAN-07`, `HUMAN-08` |
| A01 | Goal contract, output/constraint/capability/dependency và hành động theo observation; ngân sách, replan và điều kiện dừng có typed contract. | `AGENT-02`, `AGENT-03`, `AGENT-06`, `AGENT-08`, `ABL-02`, `ABL-06` |
| D01, D02, D03, D04, D05, D06 | Rà semantic mười canonical PUML theo đúng caller/registry/version/mode; sửa cả thân và legend, không chỉ render hình. | `FINAL-07` |
| D07, D08, D09, D10, D11, D12 | Source freeze rồi xuất lại API/UC/Word/PDF, hình dễ đọc và screenshot thật; giữ manifest cũ, PDF thiếu và danh tính/ngày ký cần kiểm. | `FINAL-07`, `FINAL-08`, `FINAL-09`, `FINAL-10` |

### Việc thực hiện và điều kiện kiểm sau từng gói

- [ ] **W00 — Baseline và nguồn sự thật.** Đối chiếu ledger/summary/checklist,
  source/image/config và phát hiện lịch sử/current/target. Lưu snapshot không chứa
  secret; kiểm không đổi gold/job ERROR/attempt. Sau mỗi gói kiểm lại consistency.
- [ ] **W01 — An toàn và lỗi mở.** Lập bảng route/caller/auth và advisory/version/
  reachability; sửa bounded từng nhóm. Kiểm negative ACL, compatibility và immutable
  image. Nhánh video chạy độc lập, không chặn công việc local/telemetry khác.
- [ ] **W02 — Telemetry nền.** Thiết kế repository/schema/FK/retention trước code;
  nối server provenance → feedback → metrics/usage, adjustment sau cùng. Kiểm
  idempotency conflict, hai process độc lập, restart, cross-tenant và rollback/Edit.
  Không thêm ba bảng TARGET chỉ để nối ERD, không gọi RAM là durable.
- [ ] **W03 — Evidence đa phương thức.** Chuẩn bị corpus text/image/table/temporal
  có locator và câu trung tính; discovery theo capability, fusion và rerank bounded.
  Kiểm ACL/version/degraded rồi đo dev/ablation, khóa config trước test mới.
- [ ] **W04 — Tự chủ và recovery.** Goal → typed plan → tool → observation → bounded
  replan; thử mục tiêu không khả thi, tool timeout, cancel/Edit và duplicate delivery.
  Chỉ chuyển worker-first sau thiết kế submit/ack/cursor, không hứa mid-token resume.
- [ ] **W05 — Critic và partial answer.** Bộ dev tách taxonomy claim/absence/context/
  conflict; kiểm claim-evidence và correction từng phần. Đo support/false refusal
  trên tập mới với provenance reviewer; không hạ gate để tăng completion.
- [ ] **W06 — Learner và kế hoạch.** Quiz server-grade, flashcard self-report,
  preference/goal tách nguồn; profile/rank có thời gian/concept/alternatives và approval.
  Kiểm cold-start, sai chủ đề, nguồn xóa/cũ, giới hạn phút và vòng Study→observation;
  expert labels/calibration và learning gain là các phép đo riêng.
- [ ] **W07 — Tool, nguồn và media.** Upload→parse→chunk→embed→publish→query→locator,
  gồm hỏng/rỗng/trùng/quá lớn; tạo→làm→lưu→reload→export đủ 16 task. Kiểm URL/domain
  giả, sandbox resource nếu mở và media bằng bytes/A-V/nội dung, không chỉ job DONE.
- [ ] **W08 — Model, UI và vận hành.** Kiểm refresh key/account, manual/Auto,
  quota/deadline/no-fallback-after-token; actual usage/unknown có nhãn. Kiểm UI
  loading/error/retry/reload, privacy ADMIN Memori; đo capacity/fault/restore riêng.
- [ ] **W09 — Ba tuyến nghiên cứu tích hợp.** T-A tự chủ, T-M modality, T-L quyết
  định: khóa source/profile split/model/tools/budget; lưu prediction/failure, CI,
  ablation và reviewer provenance. Tình huống phải nối nguồn→Chat→verification→
  decision→approval→Study→observation; thiếu người thật thì giữ BLOCKED tương ứng.
- [ ] **W10 — Sơ đồ, tài liệu và phát hành.** Đọc source theo caller rồi sửa canonical
  PUML/API/UC/ERD, render và kiểm chữ; xuất report mới từ snapshot ổn định, giữ V5.
  Kiểm link/hash/secret/gói nộp/demo/rollback và ba gate sản phẩm-vận hành-nghiên cứu.

**Bắt đầu ngay:** W00 và phần local của W01/W07/W10: sửa phân loại hostname
YouTube ở FE, rà registry/legend PUML từ source, thêm regression và kiểm browser
bằng nguồn thử. W02 bắt đầu bằng contract/provenance/migration, không chèn schema
mới vào DB đang phục vụ. Không cần người dùng kiểm lại thay cho AI; các phép kiểm
cần người độc lập/consent vẫn phải ghi đúng điều kiện, không giả làm đã hoàn thành.

## Gate nghiệm thu tổng

Các ô này chỉ tích sau khi đối chiếu toàn bộ case tương ứng, không tích sẵn từ
các kết quả 23/10 hoặc lúc tạo file kế hoạch.

- [ ] `GATE-A` Email/identity/session/quyền và môi trường kiểm đã đạt trong phạm vi chốt.
- [ ] `GATE-B` Mọi format được công bố, pipeline/index/publication và FE nguồn có evidence mới phù hợp.
- [ ] `GATE-C` Chat/RAG/citation/Agent/quyết định và journey mô phỏng không còn blocker trong tập nghiệm thu.
- [ ] `GATE-D` 16 tác vụ, Học ngay, Memory và export advertised được nghiệm thu đúng loại kết quả.
- [ ] `GATE-E` Security/recovery/capacity được đo; SLO không đạt hoặc chưa đo không bị ghi thành production ready.
- [ ] `GATE-F` Dữ liệu, baseline/paper, ablation, thống kê và người chấm đáp ứng claim đã duyệt; kết quả không cải thiện vẫn được báo.
- [ ] `GATE-G` Bản bàn giao khớp source/evidence, tài liệu và phạm vi còn mở được giảng viên/nhóm biết rõ.

## Công cụ có thể tái sử dụng

Tra `--help` trước khi chạy; không copy UUID/default user của lượt cũ vào workspace mới.
Script dùng token tạo cho setup/API không được ghi là browser đã login hoặc email đã nhận.

| Phần | Công cụ/source hiện có | Giới hạn cần giữ |
|---|---|---|
| Identity/browser | `server/evaluation/product_account_browser_probe.mjs` | Chưa thay thế OTP/OAuth/SMTP thật |
| Upload và Chat | `server/evaluation/internet_course_e2e.py`, `upload_chat_e2e.py` | Chọn đúng fresh upload/resume, prompt/model/source snapshot |
| Study 16 loại | `server/evaluation/study_all_types_e2e.py`, `export_study_prompts.mjs` | DONE không thay semantic/media acceptance |
| Học ngay browser | `server/evaluation/product_study_views_probe.mjs` | Có setup injection/catalog substitution; không coi là full login/provider live |
| Media file thật | `server/evaluation/study_media_export_e2e.py` | Decode đúng chưa chứng minh hình/giải thích đúng khoa học |
| Contract/regression | `server/tests/`, `frontend/src/**/*.test.ts` | UNIT/fixture không thay external/live evidence |
| QA cấu hình | `server/evaluation/runner.py`, `model_comparison.py` | B0-B3/P0-P3 khác năm mô hình paper và cần corpus freeze riêng |
| Dataset/metrics | `prepare_public_benchmarks.py`, `public_dataset_pilot.py`, `multimodalqa_scoring.py`, `ragtruth_locked_check.py` | Task/split/subset/scorer phải khớp claim |
| Quyết định | `server/evaluation/learning_decision_benchmark.py` | Replay lịch sử và synthetic constraints không đo learning gain |
| Review/thống kê | `server/evaluation/research_audit.py` | AI labels không thay người chấm; paired CI phải dùng unit phù hợp |
| Hồ sơ | `scripts/export_submission_report.py`, `plot_submission_evidence.py`, `generate_paper_review_workbook.py` | Chỉ xuất dữ liệu đã xác minh, không sinh thêm số liệu |

## Người thực hiện và phần cần hỗ trợ ngoài tự động hóa

AI/coding agent có thể tạo workspace thử, conversation, task, bài làm giả lập,
ghi/lưu/reload/export, kiểm DB và chạy API/browser/benchmark theo plan. Người
thứ hai nên kiểm độc lập nội dung, giữ key chấm mù tách khỏi người xây hệ thống,
và đối chiếu một phần evidence. Các bước consent OAuth/hộp thư không được cấp
quyền truy cập, đánh giá chuyên gia, người học thật hoặc quota chưa có phải
được cung cấp hợp lệ; không giả lập rồi ghi thành đã hoàn tất ngoài thực tế.

**Bước triển khai đầu tiên sau khi duyệt plan:** khóa source/config, tạo
principal/workspace riêng và kiểm email/login/ACL trước. Không khởi chạy đồng
loạt hàng trăm call AI hoặc video trước khi các gate cơ bản này đạt.

### Phạm vi thay đổi khi lập và chuẩn hóa plan

Tại thời điểm lập bản 1.1, thay đổi chỉ chuẩn hóa tài liệu: chưa tạo workspace/user/fixture, chưa gửi email,
chưa chạy model, query dữ liệu runtime, browser, migration hoặc restart service.
Inventory route được đếm từ AST và các điểm rủi ro được nhận diện bằng đọc
source. Kiểm tra cấu trúc Markdown/ID không được tính thành test sản phẩm.

### Kết quả thực thi lượt 1

Lượt 1 giữ nguyên 644 mã và tiêu chí, chỉ cập nhật dấu tích theo
[case ledger](../../cleanup/ARCHIVE.md#unavailable-908821fe1874bd4b).
Tám mã FAIL gồm các ca liên quan và gate, không có nghĩa là tám lỗi độc lập.
Ba nhóm vấn đề là ACL danh mục, gửi OTP trả 503 và npm audit Zod mức High.
Gate A chưa đạt nên các luồng phụ thuộc chưa được nghiệm thu. Phần hồi quy,
browser giới hạn và replay offline không được tính thay cho toàn bộ sản phẩm.

### Lượt sửa an toàn và kiểm lại

Giữ nguyên evidence lượt 1; trạng thái hiện tại dùng
[sổ đủ 644 mã lượt sửa](../../cleanup/ARCHIVE.md#unavailable-ac3be161f4318c5b).
Các witness ACL danh mục đã sửa và kiểm lại; các mã bao phủ nhiều resource/UI
vẫn để trống nếu mới kiểm một phần. SMTP accept đã đạt sau cập nhật `.env`, nhưng
người dùng đã [xác nhận nhận thư trong Spam, hiển thị bình thường](EMAIL_DELIVERY_CONFIRMATION_2026_10_24.md)
cho `MAIL-03`; chưa đo latency giao thư hoặc xác thực raw header. Hai ca scope/race OTP dùng Redis thử và
router thật với SMTP double theo phạm vi negative harness, không giả là thư thật.
Audit npm đã sạch; audit Python còn advisory nên `SEC-12` và `GATE-E` chưa đạt.

### Lượt identity/workspace tiếp theo

[Lượt 3](FINAL_PROJECT_VERIFICATION_ROUND3_2026_10_24.md) bổ sung kiểm browser
thật và API/DB cho identity, chống lặp submit, rotation, lỗi logout và quyền
quản lý thành viên. Sổ hiện hành chuyển sang
[ledger lượt 3](../../cleanup/ARCHIVE.md#unavailable-76f677832c1d0702).
Không cộng số subcheck/unit test thành số mã checklist đạt. Các phạm vi chưa
kiểm đủ, gồm OAuth thật, reset qua hộp thư thật, SSE/job revoke và benchmark
độc lập, vẫn để trống. Scan image vá còn advisory; Gate A/E chưa đóng.

### Chiến dịch ba nhóm ngày 25/10

Sổ hiện hành là [ledger chiến dịch](../../cleanup/ARCHIVE.md#unavailable-6d002de178c7ffd6).
Giữ nguyên 644 mã và điều kiện; 10 mã mới đủ bằng chứng được tích. Toàn bộ
1.559 test backend, các lượt API/browser và upload mới có phạm vi riêng;
không đổi thành tuyên bố đã chạy đủ 644 flow. Một nguồn PPTX chưa graph-enrich
được do trùng nội dung trong LightRAG, nên `FINAL-01` chưa đạt. Những mục
loading/error state, generation/media, journey, fault/load và nghiên cứu chưa
đủ evidence vẫn để trống. Không giữ blanket BLOCKED cho những ca có thể chạy
tiếp chỉ vì gate chung chưa đóng.

## Bổ Sung 16/11: Chat, Agent Và Nguồn Yếu

Theo yêu cầu người dùng, đây là tiêu chí cho **lần nghiệm thu lại**, không phải
kết quả chạy mới của chiến dịch 644. Giữ nguyên 644 mã/lịch sử/ledger cũ; các
mã `ADD26-*` dưới đây là phụ lục, tất cả để trống dù một số có targeted receipt.
Không chạy lại chiến dịch 644 trong lượt chỉnh UI16/11. Đọc
[plan chính](../../IMPLEMENTATION_PLAN.md) và
[báo cáo16/11](../../cleanup/ARCHIVE.md#archived-0fed7a8c99188b15).

- [ ] **ADD26-01:** Chat chính/bong bóng/Agent/nhóm không còn selector hoặc nhãn ba mode; F5, đổi trang/workspace và lịch sử cũ không khôi phục chip cũ.
- [ ] **ADD26-02:** Nguồn đủ: đáp án đúng dữ kiện và đúng document/chunk; citation của từng thành viên mở đúng nguồn của delivery đó, không mượn nguồn trưởng nhóm.
- [ ] **ADD26-03:** Thiếu một phần: giữ dữ kiện được xác minh; giải thích khái niệm/phương pháp còn thiếu bằng lời tự nhiên, không chèn nhãn hoặc câu dẫn bắt buộc, không gán citation vào kiến thức ngoài nguồn.
- [ ] **ADD26-04:** Không có nguồn/nguồn không liên quan: trả lời hữu ích với kiến thức chung, code inline/fenced/list không bị nhận nhầm là citation; không bịa số tài khoản, số tiền, danh tính hoặc nội dung tài liệu riêng.
- [ ] **ADD26-05:** Hỏi đúng một thực thể/mã tài liệu thiếu: không dùng hoặc tình nguyện đưa số liệu của mã khác; không kết luận toàn bộ tài liệu không có dữ kiện chỉ từ vài đoạn truy xuất.
- [ ] **ADD26-06:** Nguồn mâu thuẫn: trình bày đúng các giá trị/phiên bản và giới hạn; không biểu quyết theo số Agent hoặc suy một phần trăm relevance thành xác suất đúng.
- [ ] **ADD26-07:** Dữ kiện thời gian thực thiếu nguồn mới: không khẳng định từ trí nhớ; vẫn hướng dẫn hữu ích. Không nút/mời web hoặc request tự động trên UI; backend tùy chọn chưa cấu hình không báo đã tìm web.
- [ ] **ADD26-08:** Provider/reviewer/budget/retrieval lỗi: không xuất draft chưa duyệt; phân biệt lỗi dịch vụ và thiếu thông tin; không bắt upload bằng câu mẫu. Stop/revoke/Edit/session fences vẫn có hiệu lực.
- [ ] **ADD26-09:** Agent riêng: skill Markdown đúng revision, history/memory riêng, nguồn/quyền hiện hành; không rò memory sang Agent khác/nhóm; tạo file thật có lời nói cùng một delivery, tải đúng file sau F5.
- [ ] **ADD26-10:** Nhóm: điều phối gọi Agent nhận việc thật; ngữ cảnh công khai/liên kết công việc đúng; mỗi Agent hoàn tất có metrics/toolbar/citation riêng ngay, không chờ tất cả; số đang xử lý phản ánh activity thật.
- [ ] **ADD26-11:** Lọc học liệu có nút riêng với bốn lựa chọn; menu nhãn chỉ còn thêm nhãn/AI phân loại. Đổi lọc không mất selection nguồn hoặc mở rộng quyền truy xuất.
- [ ] **ADD26-12:** Lưu trữ/khôi phục Chat và nhóm bằng danh sách; icon cạnh chọn nhiều; lưu trữ ẩn nhóm khỏi danh sách nhanh nhưng không xóa lịch sử/thành viên. View archive giữ khi mở item/F5; link Settings cũ chuyển đúng workspace.
- [ ] **ADD26-13:** Hover/focus/active/menu-open của hàng hội thoại chỉ một nền cho tên và ba chấm; bàn phím/context menu/bulk selection/đang gửi vẫn đúng, không lồng button trong link.
- [ ] **ADD26-14:** Tên nhóm và tiêu đề bong bóng gọn; prompt user màu xám. Light/dark tại desktop390/320 không tràn hoặc che nút; không còn icon/popover thông tin nguồn dưới Chat/Agent/nhóm, citation vẫn mở đúng nguồn, không tự tìm web. Header đúng ngữ cảnh: Chat mở Memori cá nhân, Agent mở bộ nhớ riêng, nhóm mở bộ nhớ chung qua hồ sơ nhóm; chuyển phòng không giữ pane Memori cá nhân trong nhóm.
- [ ] **ADD26-15:** Workspace/tài khoản đổi khi response đang chạy: không cập nhật nhầm cache, không thao tác nhầm archive hoặc lộ lịch sử; lỗi API có retry và giữ dữ liệu.
- [ ] **ADD26-16:** Paired Chat/direct/group cùng model, nguồn, quyền, budget; chấm độc lập correctness, usefulness, naturalness, completeness và cost/latency. Lưu lỗi thật, không sửa rubric/receipt sau khi thấy đáp án để biến thành đạt.
- [ ] **ADD26-17:** Khóa source/package triển khai; kiểm idle trước restart, sức khỏe dịch vụ/cổng cũ, F5/auth, receipt/ảnh/hash và cleanup phiên kiểm thử. Không dùng test doubles hoặc build thành bằng chứng đã nghiệm thu model/Google OAuth.
- [ ] **ADD26-18:** Yêu cầu cộng tác tường minh phải có đúng các peer được yêu cầu thực thi và public delivery có nguồn; không đếm một peer thay cho cả người đọc và người phản biện. Câu đơn giản được phép một Agent xử lý; rubric cần tách hai trường hợp trước khi chạy.
- [ ] **ADD26-19:** Câu hỏi vị trí như hàng đầu/cuối/thứ N trong CSV/XLSX phải kiểm đúng vị trí trong toàn file/sheet, không lấy hàng đầu của chunk truy hồi làm hàng đầu file. Có citation đúng document và được Critic chấp nhận chưa đủ; kiểm cả row locator và đáp án chuẩn.
- [ ] **ADD26-20:** Tool/retrieval query rewrite không làm mất điều kiện vị trí từ original user goal. Prefix/anchor chỉ đọc selected documents trong workspace và phiên bản hiện hành; không mở ACL, dùng dữ liệu bản cũ hoặc giả row locator. Kiểm riêng Chat, direct, group và trường hợp retriever cố ý xếp chunk6 lên đầu.
- [ ] **ADD26-21:** Agent sau nhận public response mới nhất của Agent trước đúng author/exchange/task, kể cả hai peer khác nhau; đối chiếu receipt public_work_seen với prompt thực và output live. Không đọc private tool/history/memory của peer hoặc nhầm publication với task được phê duyệt.
- [ ] **ADD26-22:** Nhóm trả lời tiếp nối: người đọc nêu kết quả, người phản biện thêm phép kiểm tra/chỉnh/bổ sung, lead chốt quyết định/bước tiếp. Không chép lại nguyên đáp án hoặc lặp cùng dữ kiện trong assistance; vẫn cho tóm tắt ngắn có ích hoặc standalone deliverable khi user yêu cầu. Chấm semantic/naturalness bên cạnh overlap proxy, giữ mọi fail.
- [ ] **ADD26-23:** Assistance của Chat/direct/group giữ nguyên verified claims/citation; model biết phần đã hiển thị và task/public work của actor. Review có riêng cờ lặp verified/team, JSON cũ/thiếu cờ/provider lỗi không phát hành candidate; không cắt câu mù để che lỗi hoặc tự tăng ngân sách.
- [ ] **ADD26-24:** Critic hỗ trợ ý nhưng không hỗ trợ mọi marker trong draft: sửa tối đa một lần trong quota/budget hiện hành, sinh draft mới và kiểm chứng lại toàn câu trả lời. Không phát hành Critic rewrite hoặc sửa marker mù; giữ ACL/visible set, source identity, caller reserve, model/cancel fences. Sai lặp lại hoặc thiếu budget giữ safe fallback.

Phát hiện thực tế ở [huhuhu16/11](../../cleanup/ARCHIVE.md#archived-535a8b38dc316da3)
giữ lỗi CSV vị trí và final lead verification; không tích ô từ việc browser mở được response.

### Bổ Sung Memory Theo Phạm Vi16/11

Các ô sau dành cho nghiệm thu lại theo MEM26-P0..P5, không thay644 mục gốc.

- [ ] **MEM26-01:** Tìm lại quyết định100–200 lượt trước bằng context giới hạn; so sánh recall precision/completeness, độ trễ và token bằng cùng model, không chỉ tìm chuỗi trong prompt.
- [ ] **MEM26-02:** Không private config.memory/Agent memory/personal Memori trong prompt hoặc tool result nhóm; cùng Agent ở hai phòng không mang context phòng này sang phòng kia.
- [ ] **MEM26-03:** Peer tiếp nối public work vừa commit; request/response/file giữ author, exchange và reply correlation. Publication không tự thành quyết định được user xác nhận.
- [ ] **MEM26-04:** Sửa/xóa/block message gốc hoặc thu hồi membership trong lúc chạy làm context/summary/proposal mất hiệu lực trước công bố; không cache nguồn đã thu hồi.
- [ ] **MEM26-05:** Summary mới/cũ đều kiểm lineage; Edit không đọc nhánh tương lai; restart/F5 dựng lại đúng dữ liệu đã commit, không gọi model lại.
- [ ] **MEM26-06:** Sửa ghi nhớ có revision CAS, retry idempotent, không mất cập nhật đồng thời hoặc vô tình gia hạn; audit metadata bất biến, revision snapshot có nội dung chỉ owner được xem để restore. Xóa purge snapshot/vector/originals ẩn; xóa/hết hạn chặn recall và publication. Làm rõ theo contract21/11, không yêu cầu xóa mọi snapshot ngay khi sửa vì sẽ phá chức năng restore.
- [ ] **MEM26-07:** Recall theo relevance/recency/importance/trust và budget riêng; model local chưa có/lỗi dùng fallback minh bạch; không tải model hoặc egress memory tự động.
- [ ] **MEM26-08:** UI phân biệt kho ký ức với context thực sự đã dùng; số liệu đúng receipt theo lượt, không khôi phục icon thông tin nguồn hoặc phần trăm tin cậy giả.
- [ ] **MEM26-09:** Long-term extraction/merge/supersession theo policy và provenance; operational memory không cần duyệt từng mục, semantic inference không tự thành fact đã xác nhận.
- [ ] **MEM26-10:** Với hội thoại nhiều lượt, response phải thuộc USER/request hiện tại hoặc saved receipt tương ứng; request lỗi không được dùng assistant response cũ để báo đã nhớ lại, đã lưu hoặc hoàn thành. Kiểm lại nhóm sau lỗi actor và giữ receipt lỗi.

Lượt [QA tiếp trong workspace16/11](../../cleanup/ARCHIVE.md#archived-0efe62daa253ec28)
có targeted receipts riêng, không phải chiến dịch644. Các ô phụ lục vẫn để
trống; không biến subchecks, witness ngắn hoặc review từ vựng thành nghiệm thu.

### Bổ Sung Composer Và Năng Lực16/11

Các ô này chưa chạy trong chiến dịch644; browser riêng có receipt trong báo cáo scoped context.

- [ ] **UI26-01:** Menu dấu `+` Chat/Agent/nhóm dùng tiêu đề13px, mô tả11px; không cắt chữ hoặc vượt viewport1440/390/320, vùng bấm và đóng/mở vẫn đúng.
- [ ] **UI26-02:** Phân biệt mở công cụ Study từ UI với tool do actor tự gọi; kiểm Job, nguồn/model/room và kết quả, không suy parity chỉ vì cùng menu.
- [ ] **UI26-03:** Agent/nhóm không nhận ảnh hoặc tạo ảnh khi backend chưa hỗ trợ; không âm thầm bỏ Agent để chuyển Chat, không quảng bá khả năng chỉ dựa trên nút UI.
- [ ] **UI26-04:** Sổ tay giữ page-scoped history/selection và16 Study cards; không tự tải private Memori, history phòng khác hoặc khẳng định có RAG/ảnh/rolling-summary khi chưa nối adapter.

### Bổ Sung Capability Chung16/11

Ma trận mục tiêu ở plan3.13 không phải kết quả nghiệm thu. Các ô sau để trống cho lần chạy lại chiến dịch.

- [ ] **CAP26-T01:** Catalog readiness yêu cầu auth/no-store, không gọi provider, trả private config hoặc thay grants; response clone không sửa profile server.
- [ ] **CAP26-T02:** Chưa rõ room/catalog lỗi hoặc sai version thì UI không bật media; Agent/nhóm không chọn ảnh chưa nối, vẫn tắt mode/gỡ attachment cũ, không đổi sang Chat.
- [ ] **CAP26-T03:** Permission user/workspace/Agent/task là giao quyền hiện hành, không hợp quyền của nhóm; thay quyền giữa call/publication bị chặn.
- [ ] **CAP26-T04:** Paired same-model/rubric cho4 surface có đủ/thiếu/mâu thuẫn/sai mã nguồn, citation đúng claim, partial completeness, safety và latency/token/cost.
- [ ] **CAP26-T05:** Sổ tay có page-scoped source provenance khi nối RAG; không giả Chunk citation cho page text hoặc tự đưa personal Memori vào trang.
- [ ] **CAP26-T06:** Vision/Study/image/file/research/delegation khi nối adapter phải có grant/model/budget/consent/idempotency tương ứng; không nghiệm thu từ nút UI hoặc file Markdown đơn lẻ.

**Bổ sung20/11, chưa chạy lại chiến dịch644; các ô sau giữ trống:**
- [ ] **CAP26-T07:** Sổ tay chọn tối đa20 nguồn, rỗng không mở toàn corpus; ID lạ/ngoài workspace/archived/missing fail trước provider, không đổi grant hoặc gọi web tự động.
- [ ] **CAP26-T08:** Citation Sổ tay từ Chunk thật, không từ trang chưa lưu; persisted history/replay giữ đúng source/index; thu hồi hoặc sửa Chunk trước commit chặn publication; reset xóa text và evidence receipt, giữ tombstone.
- [ ] **CAP26-T09:** Trần ToolRegistry kiểm actor grant riêng, không hợp quyền nhóm; Sổ tay từ chối write/destructive/external/expensive hoặc tool chưa nối; readiness/skill/model text không cấp quyền.
- [ ] **CAP26-T10:** Cùng nguồn/model trên bốn bề mặt cho đủ/thiếu nguồn, không từ chối toàn bộ khi giữ được ý đúng; kiểm độc lập semantic quality và ngữ cảnh dài, không suy parity từ functional smoke hoặc provider doubles.
- [ ] **CAP26-T11:** Nguồn của answer Sổ tay đã lưu bị xóa/thu hồi/đổi nội dung: history ẩn đúng content/cite nhưng vẫn trả revision, page tiếp tục/reset được; answer đó không vào prompt mới, replay vẫn từ chối. Không tự sửa nội dung trang hoặc toàn bộ lịch sử DB.
- [ ] **CAP26-T12:** Nhóm giữ32.000 input, preflight hết sau peer hoàn tất thì handoff lưu một lần, đánh dấu việc chưa xong; không gọi model/tự resume. Tin nhắn user mới nhận đúng public work, không draft riêng thất bại; recheck nguồn/Stop/config/Edit, không đổi lỗi khác hoặc observed overspend thành thành công. Kiểm model thật qua nhiều lượt và chất lượng phần còn lại, không chỉ unit test.
- [ ] **CAP26-T13:** Thiếu ngân sách review, review/provider outage và retrieval outage thật có nguyên nhân/notice khác nhau; không báo oan dịch vụ nguồn lỗi hoặc corpus thiếu. Unreviewed draft không được phát, cache key mới không phát notice cũ; không dùng sửa wording để tính ca live lỗi thành pass.
- [ ] **CAP26-T14:** Sau handoff và tin nhắn “tiếp tục”, model nhận đúng USER goal gốc cùng public work đã hoàn tất, không chỉ từ “tiếp tục”; goal_message_id có hash receipt trong room/owner/branch. Sửa/xóa/giả tham chiếu bị chặn; không tự resume hoặc vượt32.000 input/lượt. Chấm phần còn lại theo rubric model thật.
- [ ] **CAP26-T15:** Critic actor chỉ thấy đúng bounded visible excerpt đã cấp cho draft; evidence đầy đủ vẫn lưu nguyên, index không đổi và nguồn ngoài visible set không được dùng. Assistance đã review không buộc truy xuất/redraft thừa; factual claim vẫn qua source gate. Peer chỉ bổ trợ task được giao, không viết lại toàn goal.
- [ ] **CAP26-T16:** Sổ tay200 lượt: selector nhớ đúng quyết định cũ với context giới hạn, không lẫn trang/user/workspace; reset loại toàn bộ context trước reset. Đo đúng/ngữ nghĩa bằng model thật bên cạnh receipt/provider doubles; không suy rolling-summary/Memori parity từ test chọn prompt.
- [ ] **CAP26-T17:** Source dependency của câu cũ trong Sổ tay bị thu hồi/đổi khi generation đang chạy phải chặn commit/replay; không coi marker lịch sử là citation mới hoặc mở rộng current document selection. Hai trang đọc nguồn chéo đồng thời không deadlock; đọc chia sẻ vẫn khóa được revoke/write tới commit.
- [ ] **CAP26-T18:** Critic bắt lỗi provider và trả refusal không có provider/model identity phải hiện verification outage, không gán nhầm model mismatch hoặc phát draft chưa kiểm. Model identity thật khác model chọn vẫn fail; không tự thay key/model/grant hoặc retry không giới hạn để làm ca đạt.
- [ ] **CAP26-T19:** Source tools Agent liệt kê đúng selection/workspace/READY, None khác[]; exact read theo latest version/chunk order, expected version cũ không fallback tài liệu khác. Citation qua Critic/canonical Chunk, metadata không giả thành source hoặc relevance accuracy.
- [ ] **CAP26-T20:** Agent có grant tạo→liệt kê→đọc/tìm draft thật; nhóm dùng public room file, không raw private peer trace. Chặn file khác owner/room, failed/unpublished/staged/future Edit; paths/URL/malformed UUID và range vượt giới hạn bị từ chối.
- [ ] **CAP26-T21:** Workspace read receipt theo root, kể cả peer/uncited content; source/chunk/version/file/branch đổi trước call/publication phải chặn. Stop/revoke/Agent config vẫn fence, raw read không replay private history lượt sau; thử race hai session và model thật, không chỉ doubles.
- [ ] **CAP26-T22:** Tool mới hiện từ catalog/picker đúng capability, Agent cũ không tự tăng grant; template không bật memory/web/exec ngầm, giữ trần32.000. Model thật chọn tool hữu ích và thành viên tiếp nối có đóng góp mới; không tính số tool hoặc regression count thành chất lượng AI.
- [ ] **CAP26-T23:** Vision Agent/nhóm: Send/Edit nhận PNG/JPEG/WebP/GIF hợp lệ, từ chối URL/MIME/base64 sai hoặc thiếu cặp has_image/data. Đúng grant/model actor, không cấp quyền peer hoặc fallback Chat; quan sát ảnh và Critic cùng ngân sách32.000, observed overspend/Stop/revoke không phát draft.
- [ ] **CAP26-T24:** Citation ảnh đính kèm có origin=image, không giả Document/Chunk/URL. Hash ảnh/observation và output đã lưu khớp tới publication, giả/sửa receipt bị chặn; idempotent finalizer, Edit rollback, F5 và lượt sau không replay raw ảnh/marker cũ. Media bật theo adapter và grant người nhận; kiểm model thật và desktop/mobile, không chỉ doubles.
- [ ] **CAP26-T25:** Actor Study16 loại: lệnh USER tường minh, nguồn READY đúng ACL/model, tối đa4 loại; chuẩn bị không queue sớm, Job+Message atomic, Edit CAS/rollback, nonce không trùng, failed peer không queue. Live tạo/làm/reload artifact thật; QUEUED và doubles chưa đủ.
- [ ] **CAP26-T26:** Tạo ảnh Agent/nhóm có mode/grant actual recipient, không hợp quyền peer; generator riêng text model, chỉ USER/reference được gửi. Nonce completed replay/uncertain không retry, Stop/revoke/receipt/pixel tamper bị chặn; thử paid provider có giới hạn, ghi quota và billing chưa báo, không giả full USD cap.
- [ ] **CAP26-T27:** Explicit USER memory tạo pending direct/group đúng scope; owner duyệt mới recall, không PII/assistant/peer/private-to-group hoặc personal graph ngầm. Source sửa/xóa/expiry/CAS/deleted proposal không tái dùng, rollback đáp án rollback proposal; capacity không phá đáp án. Kiểm live approval/recall và vòng đời dài lượt riêng.
- [ ] **CAP26-T28:** FE Send và Edit thật với Agent/group: readiness+grant đúng người nhận, loading/denial không bật; giữ ảnh cũ khi sửa text, gỡ ảnh rõ ràng, không new Send thay Edit. Desktop/mobile/F5 và per-Agent metrics/actions đúng; không tuyên bố Notebook media hoặc full parity từ menu chung.

Các mục T25..T28 là tiêu chí bổ sung21/11, chưa chạy lại chiến dịch644 hoặc tích nghiệm thu từ hồi quy kỹ thuật.

### Bổ Sung Memory Và Notebook21/11

Plan3.20 có source/tests riêng, các ô dưới vẫn để trống cho chiến dịch nghiệm
thu lại. Không đổi644 mã hoặc dùng doubles thay paired model evaluation.

- [ ] **CAP26-T29:** Restore approved revision bằng CAS, giữ absolute expiry, kiểm nguồn đã sửa/xóa; replay idempotent, foreign scope/forged audit/stale revision bị chặn. Owner preview là private snapshot, không public event; deleted không phục hồi.
- [ ] **CAP26-T30:** Merge2..10 approved cùng scope bằng content đã duyệt; sources bị supersede không recall/list. Undo kiểm đồng thời/thời hạn/capacity, xóa merge erases originals ẩn/snapshots/vector cả nested merge; audit metadata giữ immutable.
- [ ] **CAP26-T31:** Persistent vector bind owner/workspace/Agent hoặc room/revision/hash/model, restart reuse và invalidation sau sửa/xóa. Local encoder chưa warm/timeout/invalid vector dùng lexical, không download/remote egress. Entity links chỉ context hint, đo recall thực tế ngoài prompt matching.
- [ ] **CAP26-T32:** Durable USER goal/preference/team agreement chỉ pending theo grant, exact quote và owner review. Không assistant facts/PII/private-member-to-group hoặc tự approve; source Edit/delete/reset làm proposal mất hiệu lực.
- [ ] **CAP26-T33:** Public group request/result giữ reply_to/status; actor tiếp nối public work, near-verbatim repair tối đa1 trong32k/caller reserve. Không cắt câu mù, bỏ citation, thêm fact giả hoặc bắt model tự tạo novelty. Chấm semantic delta và task completion model thật.
- [ ] **CAP26-T34:** Notebook420 lượt dùng original-turn rolling extracts ngoài256 recent window, kiểm khác trang/owner/reset/source revoke/summary giả hoặc malformed. Context bounded, không personal Memori; chấm recall/completeness bằng model thật bên cạnh unit fixtures.
- [ ] **CAP26-T35:** Notebook raster upload đúng MIME/hash/size; Vision đúng model và32k, observation/Critic/citation không fake Document. History/replay giữ ảnh, tamper không hiển thị như ảnh đã kiểm; reset purge pixels/hash/evidence/summary. Lượt sau không gửi raw pixels ngầm; Stop/CAS/unmount không lưu draft muộn.
- [ ] **CAP26-T36:** Desktop1440/mobile390/320 cho memory restore/merge/undo và Notebook image preview/remove/send/reload/reset. API serving/migration/data-preservation có receipt riêng; quota/model failures không được tính pass, không tự retry/đổi model để lấy pass.

### Bổ Sung Nghiệm Thu Logic Và Kiến Trúc21/11

Kiến trúc đích: dùng chung runtime/chất lượng, khác quyền hành động, mức tự
chủ và phạm vi dữ liệu. Source hiện tại theo plan3.20 đã có các thành phần
cốt lõi; chưa có chứng nhận đúng trong mọi tình huống hoặc ngang chất lượng
Chat. Các ô dưới là điều kiện cần kiểm, không phải kết quả đã đạt.

Mỗi mã mở rộng các CAP26/MEM26 liên quan, không thêm vào mẫu số644 hoặc
đếm lại các subcheck đã chạy thành nhiều PASS. Giữ nguyên pack source/tests
21/11 đã đóng; các lượt mới dùng run_id và receipt riêng.

#### Logic Và An Toàn Lõi

- [ ] **ARCH26-01 - Runtime và adapter:** cùng yêu cầu text trên Chat/direct/group/Notebook đi qua đúng TurnRuntime và domain adapter; không gọi lồng ChatPipeline, tạo Chat/Agent giả cho Sổ tay hoặc dùng chung mutable history. Nguồn/model/grant không đổi chỉ vì chuyển UI. Đối chiếu CAP26-T03/09 và trace từng bề mặt.
- [ ] **ARCH26-02 - Scope và giao quyền:** tạo2 user cùng workspace, workspace thứ2, Agent A/B,2 room và2 page. Dùng canary riêng cho mỗi scope; thử ID giả, direct/group switch, removed member và grant đổi trong lúc chạy. Không đọc/publish chéo hoặc union quyền peer; skill/pin/model output không cấp quyền. Soát cả prompt/tool/API/outbox/cache, không chỉ câu trả lời.
- [ ] **ARCH26-03 - Context packing thực tế:** dùng history dài, Unicode, code, bảng, nhiều skill/tool schemas và ảnh. Đo đầy đủ serialized request, input usage thực/provider và output reserve, không lấy byte/character estimate làm bảo đảm context-window. Nhóm tổng32.000 input/lượt gồm mọi actor/Vision/Critic/repair; vượt preflight thì không gọi tiếp, không giấu overspend bằng reset bộ đếm. Kiểm cả source packing RAG-13 còn mở.
- [ ] **ARCH26-04 - Lineage và cache:** sửa/xóa USER, document/chunk/version, memory, pin hoặc page giữa recall/model/publication; Edit không nhận nhánh tương lai. Summary/index/cache/continuation cũ không tái cấp dữ liệu hoặc citation đã mất quyền. Kiểm lại nguồn dù nội dung đọc không được cite; không vô hiệu hóa ACL khi cache hit. Đối chiếu MEM26-04/05, CAP26-T11/17/21.
- [ ] **ARCH26-05 - Transaction và tác dụng phụ:** gửi trùng nonce,2 tab Send/Edit, timeout sau commit, worker nhận trùng và dispatch lỗi. Message/citations/terminal run/outbox/Study preparation/proposal phải nhất quán; một kết quả đã commit, không queue Job sớm hoặc publish hai lần. Nếu ảnh upstream có kết quả chưa biết, giữ uncertain và không tự gọi lại. Không hứa network delivery exactly-once.
- [ ] **ARCH26-06 - Memory race và erasure:** restore đối đầu update/delete/merge/undo bằng2 DB session; chỉ một thay đổi CAS thắng, rollback không làm mất originals. Thử nested merge, expiry/source đổi và capacity đầy. Sau delete, list/search/graph/index/audit preview/prompt/late publication không lấy lại text đã xóa; tin nhắn nguồn không bị xóa ngầm. Phân biệt purge dữ liệu hoạt động với chính sách backup/log retention cần chốt riêng.
- [ ] **ARCH26-07 - Index bền vững và fallback:** encode thật bằng local model đã warm, kiểm dimension/finite/vector normalization và reuse sau restart. Thay model/revision/hash phải vô hiệu đúng index; mất model/timeout dùng lexical, không download/egress ngầm. Dependency DB lỗi không được báo thành recall thành công. Entity edges không biến thành quan hệ đúng, nguồn cite hoặc mastery. Đối chiếu CAP26-T31.
- [ ] **ARCH26-08 - Model, budget và lỗi dịch vụ:** manual model giữ identity, Auto ghi actual model/provider; phân biệt model mismatch với429/503/quota/empty response và lỗi review. Toàn bộ retry/repair đều tính usage/cost/time trong root budget, có caller reserve. Không phát draft chưa review hoặc báo nhiệm vụ xong khi chỉ bàn giao; Study workflow riêng phải được ghi usage riêng, billing chưa biết không ghi0.
- [ ] **ARCH26-09 - Stop, reconnect và đổi phiên:** Stop trước/sau run_id, mất mạng lúc model/commit/ACK, F5 và đổi tài khoản/workspace. Response muộn không cập nhật cache/publish sai scope; reconnect chỉ đọc sự kiện/history đã lưu, không resubmit model. Nếu commit đã xong, hòa giải bằng history, không nói đã xóa; kiểm DB lock/stream slot/connection/task được giải phóng và remote compute có thể vẫn kết thúc.

#### Chất Lượng Và Năng Lực

- [ ] **ARCH26-10 - Chất lượng nguồn chung:** bộ ca có đủ nguồn, thiếu một phần, rỗng, mâu thuẫn, sai mã, số liệu/bảng và yêu cầu chỉ dựa nguồn. Giữ claim đúng, citation hỗ trợ đúng từng ý; thiếu nguồn vẫn giải thích/phương pháp tự nhiên nhưng không đoán dữ kiện riêng/thời sự, gắn nhãn AI hoặc bật web ngầm. Chấm correctness/completeness/naturalness bằng rubric khóa trước; không coi % khớp là xác suất đúng.
- [ ] **ARCH26-11 - Nhóm thực sự cộng tác:** câu đơn giản cho một Agent; yêu cầu cả người đọc/phản biện phải có đúng hai delivery thật. Thành viên sau nhìn public work mới nhất, bổ sung kiểm tra/kết quả hữu ích, lead chốt phần còn lại. Thử lặp nguyên văn, paraphrase, trùng bảng/code và user chủ động yêu cầu recap; đo semantic delta/false positive, không chỉ overlap. Chia qua USER turn mới khi hết32k, giữ original goal; footer/citation riêng hiện ngay khi từng Agent xong.
- [ ] **ARCH26-12 - Nhớ đúng và sửa được:** bốn bề mặt kiểm ngữ cảnh trong phạm vi tương ứng ở20/100/200 lượt, Sổ tay thêm420 lượt. Hỏi lại bằng paraphrase, đổi chủ đề rồi quay lại, correction và hai fact mâu thuẫn, approve/reject/expiry/reset, restart. Đo đáp án thực và căn cứ recall, không chỉ canary xuất hiện trong prompt. Sổ tay không cần nhớ chéo trang/personal Memori; nhóm không lấy private member memory để tăng điểm.
- [ ] **ARCH26-13 - Vision và bảo vệ ảnh:** mỗi adapter đã nối đọc ảnh thực có chữ/số/màu/bảng, ảnh mờ/không đủ thông tin và provider không hỗ trợ. Thử MIME/base64/hash/size sai, data URL/remote URL và ảnh lớn/decompression/resource limits. Kiểm OCR/claim bằng gold, citation ảnh không fake Chunk; save/F5/Edit/reset/Stop và raw pixels không vào history prompt tiếp theo hay log/outbox riêng. Đối chiếu CAP26-T23/24/35.
- [ ] **ARCH26-14 - Tool và artifact đầu cuối:** Agent/nhóm dùng grant tối thiểu để đọc nguồn, tạo/đọc/tìm file, gọi skill/peer; thử grant thiếu hoặc bị revoke. Chạy đủ16 Study outputs có chất lượng/nội dung và đúng nguồn/model, tải lại sau worker hoàn tất, không chỉ QUEUED/DONE. File và lời nói cùng delivery; tạo ảnh chỉ khi opt-in, nonce/Stop/quota/uncertain được kiểm. Sổ tay dùng Study workflow riêng, không giả autonomous tool parity. Đối chiếu CAP26-T19..28.
- [ ] **ARCH26-15 - Ổn định vận hành:** workload đồng thời ở mức hỗ trợ đã chốt trước; giết/restart API/worker tại ranh giới commit/outbox, Redis/storage tạm lỗi, stale run/lease và DB pool cạn. Không deadlock, mất dữ liệu, queue lặp hoặc auto-resume actor như fixed P3; lỗi có mã/retry phù hợp. Kiểm nâng schema trên bản sao dữ liệu cũ, backup/restore/rollback image tương thích, không downgrade phá snapshot thật. Ghi p50/p95 latency, error rate, pool/queue growth và ngưỡng chấp nhận trước chạy.
- [ ] **ARCH26-16 - UI và đối sánh công bằng:** thao tác thật desktop1440/mobile390/320, light/dark/F5, loading/error/keyboard và scope switch; memory/ảnh/citation/toolbar không tràn hoặc thao tác sai người. Paired cùng model, nguồn được cấp phép và tổng ngân sách tương đương; so chất lượng phần năng lực chung, không phạt Notebook vì không tự chạy nhóm hoặc thưởng nhóm vì dùng nhiều token hơn. Kết quả model, API, UI và nghiên cứu báo riêng.

#### Chức Năng Còn Mở

Các mục dưới là capability chưa hoàn thiện, không chỉ là thiếu test. Ghi
BLOCKED/NOT_IMPLEMENTED kèm dependency tới khi adapter/runtime thật được nối;
không tích PASS vì đã có thiết kế, catalog hoặc nút UI.

- [ ] **ARCH26-F01 - Export đa định dạng:** theo BUILD-44/CAP26-07; byte/MIME/hash/nội dung đúng TXT/JSON/CSV rồi Office/PDF được hỗ trợ, version/download ACL/source revoke và restart. File Markdown không chứng minh đã có mọi định dạng; kiểm riêng từng định dạng sau khi nối.
- [ ] **ARCH26-F02 - Research nội bộ đầy đủ:** theo CAP26-08/BUILD-53/70/73/74; outline/internal acquisition/coverage/verify/report, provenance từng nguồn, ACL/version/revoke, root search/cost budget và Stop/resume. Không khôi phục web CTA/search/fetch; BUILD-71/72 ngoài scope hiện hành. Bounded P3 không thay full workflow.
- [ ] **ARCH26-F03 - Durable human wait/resume:** theo UAG-01/BUILD-32; lưu đúng actor stack/checkpoint, reply đúng recipient/run/version, chống duplicate/expired approval, giữ budget và khóa scope sau restart. Không replay root/child từ đầu hoặc gọi một câu hỏi kết thúc turn là durable wait.
- [ ] **ARCH26-F04 - Control plane và cost đầy đủ:** theo CAP26-03/08; quyền user/workspace/task/read/write/external nhất quán và thu hồi giữa lượt. Dùng actual usage/pricing được xác minh cho budget/charge, test reserve/reconcile/crash/unknown provider billing; không nhận full monetary cap khi provider không báo chi phí.

#### Cách Chạy Lượt Nghiệm Thu Mới

1. Khóa source/image/schema/config/rubric, chốt test data và ngưỡng chất lượng/latency trước khi gửi model. Dùng workspace `huhuhu` đúng owner đã xác nhận; fixture có namespace riêng, không xóa thêm phòng hoặc đổi Agent/grant/model cũ. Không ghi đè evidence pack đã đóng.
2. Chạy logic/security/DB race trước, rồi HTTP và browser thật; model smoke nhỏ sau khi dependency/quota sẵn sàng. Model quota lỗi thì ghi BLOCKED/FAIL đúng lớp, dừng theo giới hạn đã duyệt, không đổi model/account hoặc retry vô hạn để lấy pass.
3. Chạy paired source/team/long-context với model thật và total budget khóa trước; lưu mọi output/failure. Tách task chưa xong/continuation, chất lượng semantic, chi phí và độ trễ; không cộng UNIT/API/browser thành điểm trí tuệ.
4. Mỗi mã lưu run_id, scope/case, source/image/schema/config hash, grant/model thực, expected/actual, verdict, evidence path, input/output/cost/latency và cleanup receipt. PASS chỉ khi đủ mọi subcase bắt buộc; chưa chạy/blocked vẫn để `[ ]`. Không đổi gold/rubric sau khi đọc output.

Tham chiếu source/receipts baseline: [báo cáo hoàn thiện21/11](../../cleanup/ARCHIVE.md#archived-6fd7311a84f5e153).
Lượt cập nhật này chỉ chuẩn bị tiêu chí, không chạy lại chiến dịch644 hoặc
chứng nhận toàn bộ logic/kiến trúc đã đạt các gate trên.

### Bổ Sung File22/11

FILE26 là tiêu chí cho campaign sau, không tích bằng suite phát triển hoặc
cộng vào644.22/11 đã nối7 định dạng; ARCH26-F01 không còn hoàn toàn chưa nối,
nhưng JSON/export mọi cấu trúc và mọi gate bên dưới chưa được nghiệm thu.
Tham chiếu [báo cáo file](../../cleanup/ARCHIVE.md#archived-6e3399d70e390085).

- [ ] **FILE26-01 - Native bytes:** Chat/Agent/nhóm/Sổ tay ×MD/TXT/CSV/DOCX/XLSX/PDF/PPTX; mở bằng ứng dụng/native parser, kiểm đúng MIME/tên Unicode/nội dung/heading/bảng/code/số liệu, không HTML giả đổi đuôi.
- [ ] **FILE26-02 - Intent:** lệnh tạo/xuất tường minh, phủ định/hỏi cách làm, tên định dạng alias, đa định dạng mơ hồ, nguồn yếu/không nguồn; không báo file thành công nếu renderer/tool lỗi hoặc chưa commit.
- [ ] **FILE26-03 - Quyền actor:** grant mới riêng, grant Markdown cũ không đủ; caller/peer không hợp quyền, disabled/revision/membership/source revoke giữa render và publication, group cap32k không tự tăng.
- [ ] **FILE26-04 - Một phản hồi:** file gắn đúng lời nói/actor/run/exchange, nhiều delivery không trộn; stream/F5/history/Edit không nhân avatar, file, USER message hoặc model call.
- [ ] **FILE26-05 - Receipt/retry:** đồng thời cùng source/hash/format chỉ một receipt, render timeout/error/Stop không báo thành công, không orphan; restart còn tải được và version/dependency đúng.
- [ ] **FILE26-06 - Edit/cancel:** file flush-only cùng staged assistant; rollback/branch CAS thất bại giữ nhánh cũ; xóa nhánh cũ khiến file của nó không tải lại. Hủy lúc render/commit/reload không công bố kết quả muộn.
- [ ] **FILE26-07 - Sổ tay:** session/page/owner/workspace/turn/reset đúng; draft không cấp ACL, reset purge cả bản xuất, saved note bị xóa và source_unavailable ẩn link; không lưu raw page/ảnh/private Memori thành file ngầm.
- [ ] **FILE26-08 - Export nguồn thật:** không nhận text/code/path do client giả; root message và early peer outbox đúng public lineage; source/chunk đổi, archive/delete/revoke trả404/409, không trả cached bytes hoặc dùng file như citation.
- [ ] **FILE26-09 - Spreadsheet:** mã0 đầu, số lớn/âm/thập phân, công thức/DDE/CSV injection, nhiều bảng thành sheet; không macro/external link. CSV nhiều bảng trả lỗi rõ, không bỏ bảng im lặng.
- [ ] **FILE26-10 - Renderer safety:** tên/path/control-char/extension spoof, Markdown HTML/remote image/link, oversized/nested content/table/slide, lỗi thư viện/font; không network/exec/arbitrary FS hoặc âm thầm truncate dữ liệu.
- [ ] **FILE26-11 - UI:** saved-only toolbar và link cả4 bề mặt/bong bóng, desktop1440/mobile390/320/light/dark/keyboard/loading/error, tên dài không tràn. Double click và late response sau logout/đổi scope không tải nhầm hoặc mở file cũ.
- [ ] **FILE26-12 - Hồi quy/triển khai:** native không enqueue media jobs, Study16 loại/MP3/MP4/legacy Markdown giữ contract; package/source/image/font/dependency hashes khớp serving, ghi parser/browser/API/model results riêng; không suy AI parity hoặc learning gains từ khả năng mở file.
- [ ] **FILE26-13 - Bảng qua kiểm chứng:** nguồn đủ/partial/conflict, hàng hỗn hợp và nhiều bảng; chỉ giữ nguyên hàng có mọi claim đã xác minh, bảo toàn header/divider/bảng native, không khôi phục ô chưa được chứng minh. File có tiêu đề, đủ mục user yêu cầu hoặc nói rõ phần chưa làm được.
- [ ] **FILE26-14 - Retry và outage:** tối đa một lần soạn lại bằng cùng model/evidence, independent review và budget hiện hành; không source-only/invalid citation/review outage/Stop. Quota503/429 hoặc generation/review lỗi không tạo tệp chỉ chứa câu báo lỗi, không tự retry/đổi model hoặc tính pass. Kiểm Chat/Sổ tay, Edit, F5 và export thủ công riêng.
- [ ] **FILE26-15 - Catalog và live:** mọi mẫu Agent parse được trong schema16 grants khi mở rộng registry; quyền Office vẫn opt-in, Agent cũ không đổi. Chạy lại ba prompt Chat Iris cố định, kiểm model/selected source/citation, DOCX tiêu đề+bảng150/3/50+3 bước, một response/lượt và ngữ cảnh sau F5; giữ cả fail/checker/quota receipts, không chọn lại rubric sau chạy.

### Kho Tệp Và Form22/11 - Campaign Sau

Không cộng vào644 mã lịch sử hoặc tích bằng kiểm thử phát triển bên dưới.

- [ ] **LIB26-01:** Chat/Agent/nhóm/floating dùng chung Files dock; Sổ tay chỉ page, filter tất cả/ảnh/7 định dạng, keyboard, refresh/loading/error/page-more, về nguồn hội thoại đúng; không lẫn scope hay biến query lỗi thành danh sách trống thành công.
- [ ] **LIB26-02:** owner/workspace/session/revoke/reset/source hash/Edit/delete, early-public peer và unpublished/failed actor; list/download/export kiểm độc lập. Legacy lỗi review/generation giữ receipt nhưng không hiện link hoặc tải/xuất được.
- [ ] **LIB26-03:** hồ sơ nhóm có tổng quan/thành viên/cấu hình/bộ nhớ/Tệp, không danh sách file legacy rời; giữ cấu hình khi đổi view/CAS lỗi, owner/viewer, membership tối đa8, trưởng nhóm hợp lệ và riêng private memory. Không thay model/32k/grants.
- [ ] **LIB26-04:** tạo Agent/nhóm liền trang, đúng payload/idempotency, không bỏ field/nháp ngầm; font/form/header/mobile320/390/desktop1440/light/dark. Tool picker giới hạn16, không tự chọn quyền mới.
- [ ] **LIB26-05:** nguồn tệp hiện đúng tên hội thoại/trang, thời điểm và trạng thái nháp; tệp cùng tên khác cuộc không bị gộp hoặc nhầm xuất xứ. Kho ngoài toàn workspace, hồ sơ nhóm chỉ đúng cuộc nhóm; native/legacy/ảnh đều được lọc tại API trước phân trang.
- [ ] **LIB26-06:** tên file mở nội dung lưu, icon riêng tải binary; mở hội thoại gốc đóng kho và về đúng room. Preview/list/download cùng chặn khác owner, revoke/reset/nguồn đổi/nhánh xóa/lỗi lịch sử, không dùng cache cũ lộ nội dung. Kiểm tất cả7 định dạng và Sổ tay/floating/nhóm.
- [ ] **LIB26-07:** header Cá nhân/Nhóm/Skills14px thường ở sáng/tối và320/390/1440; bấm Agent mở room gần nhất hoặc launcher, không tạo room ngầm. Cấu hình mở panel phải, không quay về editor hai cột. Tạo rồi bấm Tất cả phải về danh mục, xác nhận khi có nháp; Hủy giữ nháp, không lưu ngầm. Kiểm cả Agent/nhóm, URL new=1 và nút tạo trên header.
  Cá nhân/Nhóm dùng hàng danh sách gọn, tên13px/avatar/action28px; không thẻ cao,
  khoảng trống mô tả hoặc nút Trò chuyện chữ lớn. Kiểm tên dài/không mô tả,
  nhóm disabled, nhiều trang, tooltip và hai icon mở đúng hồ sơ/cuộc trò chuyện.
- [ ] **LIB26-08:** Tổng quan/Thành viên/Cấu hình chung một tab Hồ sơ nhóm liền trang, Bộ nhớ/Tệp riêng; title13px thường, chuột/phím và nháp qua đổi view đúng. Lưu/Phiên bản Agent là nút viền icon+nhãn ngắn cao28px cùng hàng, không icon trần; tạo thành công mở đúng launcher, lỗi giữ nháp. Merge Agent/nhóm cùng hàng reload/thêm, đủ hai mục mới bật; merge/undo/CAS/deny giữ nguyên. Menu Agent có cả trước/sau tạo room, thêm xóa hội thoại khác xóa Agent; Chat/nhóm có liên kết/tải/xóa mềm. Export đúng room; viewer/running/nháp bị khóa; Hủy/API lỗi không xóa hoặc mất room, thành công đồng bộ active/archive/group cache/bubble. Không dùng dữ liệu thật để thử xóa khi chưa được yêu cầu.

### Kiểm Lõi 27/11 - Phạm Vi Đã Có Bằng Chứng

Các dấu tích dưới chỉ xác nhận phép kiểm được mô tả, không tự đóng toàn bộ
ARCH26/FILE26 hay các mã lịch sử. Bộ nguồn được giữ cố định khi chạy hồi quy
cuối; provider doubles, model thật và nghiên cứu được báo riêng.

- [x] **CORE27-01 - Cấu trúc ma trận:** 60 paper có metadata,15 dòng phân tích,
  5 phương pháp được chọn,3 datasets và8 nhóm thực nghiệm. Có sao lưu/hash
  mỗi lần cập nhật; không coi đủ danh mục là đã đọc toàn văn hoặc chạy đủ5 mô hình.
- [x] **CORE27-02 - Learner-state:** SAKT train/dev/test theo người học, chọn
  epoch theo dev, đo3334 tương tác test/118 người; lưu dự đoán, kiểm prefix và
  CI theo cụm người học. Không nhận là learning gain. Bằng chứng:
  [SAKT](../../research/results/2026-11-27/sakt_final_summary.json).
- [x] **CORE27-03 - Critic150:** đủ150 nguồn QA test khác nhau,0 lỗi dịch vụ,
  Sonnet cố định, source không đổi. Lưu TP23/FP38/FN1/TN88 và khoảng tin cậy,
  không che38 báo nhầm hoặc nhận hơn control về mọi metric. Bằng chứng:
  [summary](../../research/results/2026-11-27/critic_sonnet_150_v1_summary.json),
  [CI](../../research/results/2026-11-27/critic_sonnet_150_v1_uncertainty.json).
- [x] **CORE27-04 - Agent và Team canary:** Agent dùng tool có đáp án được lưu;
  G11 có3 worker chạy chồng thời gian,3 kết quả task và root completed. Chỉ là
  canary development, không phải chứng nhận Team ổn định trên mọi yêu cầu.
  Bằng chứng: [Auto](../../research/results/2026-11-27/final_auto_agent_team_v1.json).
  [Lượt lặp source hiện hành](../../research/results/2026-11-27/final_current_core_repeat_v2.json)
  cũng hoàn tất Agent riêng, nhóm một task và nhóm ba task; ba worker chạy
  chồng thời gian, root được lưu ở45412input/2894output/6tools, không handoff
  ngân sách. Auto có thể đổi model, có một lần ước lượng usage; không suy ra
  đối sánh cùng model hoặc chất lượng tổng quát từ hai bundle ba task.
- [x] **CORE27-05 - Hai lượt hỏi tiếp có nguồn:** cùng room nhóm, trả đúng ba
  kết luận đã có, nguồn canonical được kiểm quyền/phiên bản/hash và review mới;
  không tạo task mới, không gọi lại retrieval. Không lấy verdict/citation số cũ
  làm bằng chứng. Bằng chứng:
  [lượt1](../../research/results/2026-11-27/final_team_source_reuse_live_v2.json),
  [lượt2](../../research/results/2026-11-27/final_team_source_reuse_live_v4.json).
- [x] **CORE27-06 - Hai ca ảnh sau sửa:** P3 trả/lưu đúng Loan→Copy,
  Reservation→Book, VIOLET-17 và trạng thái disabled của COPY-DEMO-03, có citation
  và không lỗi DB/stream; giữ trần64000input/8tools/240s. G07 cuối chỉ citation
  bảng nên chưa xác nhận đủ citation chéo ảnh/bảng. Bằng chứng:
  [kết quả](../../research/results/2026-11-27/final_mixed_source_live_v3.json),
  [lỗi trước sửa](../../research/results/2026-11-27/final_mixed_source_pre_key_fix_failed_v2.json).
- [x] **CORE27-07 - Hồi quy tập trung:** 72 bài nguồn Team/khóa ảnh và19 bài
  định tuyến ảnh+tài liệu đạt,0 skip, container không mạng, không gọi AI/DB sản
  phẩm. Phạm vi fixture không thay test model thật. Bằng chứng:
  [receipt](../../research/results/2026-11-27/targeted_source_fix_regressions_v1.json).
- [x] **CORE27-08 - Hồi quy source cố định:** 653 pass,4 skip,0 fail/error,
  source trước/sau không đổi, DB và Redis kiểm thử riêng. Không cộng4 skip thành
  pass hoặc dùng tổng số này để suy độ chính xác AI. Bằng chứng:
  [receipt](../../research/results/2026-11-27/regression_source_fixes_v2_receipt.json).
- [x] **CORE27-09 - Sơ đồ bị tác động:** cập nhật06/07 và kiến trúc Chat/Team,
  kiểm cú pháp rồi render SVG/PNG cục bộ, PNG không trắng. Không thay hình trong
  snapshot báo cáo hoặc nhận đây là test hành vi. Bằng chứng:
  [receipt](../../research/results/2026-11-27/core_source_diagrams_v1.json).
- [ ] **CORE27-10 - QA140 không còn lỗi dịch vụ/protocol:** V10 đã thu đủ980
  lượt thử (140 câu x7 cấu hình), cùng model/top5/ngân sách, scorer chính thức
  và CI theo117 cụm nguồn. Có447 đáp án,347 từ chối,161 lỗi transport và25 lỗi
  protocol; chỉ số vận hành dùng toàn bộ mẫu số, không phải accuracy trên tập
  thành công. Điều kiện không lỗi chưa đạt; các cohort cũ không được gộp vào V10.
  [Summary V10](../../research/results/2026-11-27/controlled_qa_v10_final_summary.json).
  [Phục hồi186 khóa lỗi](../../research/results/2026-11-27/controlled_qa_v11_r2_posthoc_attempt2_summary.json)
  đã chạy đủ, dùng295 lần gọi mới;15 đáp án/15 từ chối/128 lỗi transport/28 lỗi
  protocol. Bản cộng dồn chỉ là posthoc, không thay first-pass; mục không lỗi
  tiếp tục chưa tích.
- [x] **CORE27-11A - Số đo năm phương pháp đã chọn:** SAKT trên learner-state;
  M02 RAG, M03 ReAct, M04 MM-ReAct, M05 Magentic-One có số đo adapter cùng cohort
  QA V10 và lỗi riêng. Kết quả nằm trong workbook, không đổi tên canary Auto
  thành benchmark hoặc khẳng định mọi adapter là reproduction nguyên bản.
**Ngoài phạm vi:** CORE27-11B/EX09 được loại khỏi kế hoạch theo quyết định chốt
dự án. Không coi là đã thực nghiệm hoặc đã đạt. Các adapter của năm phương
pháp đã chọn vẫn phải ghi rõ khác biệt với bản gốc; receipt trước đổi phạm vi
giữ nguyên và không thay kết quả vận hành bằng tuyên bố reproduction.
- [ ] **CORE27-12 - Khái quát hóa:** workload ổn định nhiều lần, đối thoại dài,
  đánh giá chuyên gia độc lập và hiệu quả trên người học vẫn cần phép đo riêng.

### Phản Hồi Từng Thành Viên

- [x] **REPLY27-01 - Live/replay và đúng nhánh:**19 kiểm tra logic frontend đạt;
  peer hiện trước TOKEN của trưởng nhóm, dedupe event, giữ cursor khi chưa có
  bubble, preview gắn request ID, Edit thay nhánh loại preview cũ. Không gọi AI.
- [x] **REPLY27-02 - Commit và API có quyền:**14 kiểm tra backend trên DB riêng
  đạt, bao gồm peer đã commit được stream khi lead bị giữ ở barrier; chưa có
  assistant cuối. `request_source` chỉ whitelist new/edit/null; không lộ private
  state, không đọc được room của người khác hoặc membership đã bị thu hồi.
- [x] **REPLY27-03 - Bundle đang phục vụ:** typecheck/lint/build đạt; browser
  fixture desktop/mobile kiểm live, Stop chờ ACK, F5 khi lead đang chạy, Edit và
  nguồn không rõ. Trên5173 kiểm lại live và F5; bundle khớp candidate đã kiểm.
  Đây là fixture trình duyệt, không phải thêm7 lượt kiểm AI thật.

Biên nhận phạm vi hẹp: [UI/API](../../research/results/2026-11-27/agent_peer_progressive_ui_v3.json).
Các mục AGUI26 dưới đây không tự được đóng toàn bộ bởi những kiểm tra này.

### Bổ Sung UI Agent21/11

Các mục AGUI26 giữ chưa tích cho lượt nghiệm thu đầy đủ sau; receipt browser
hẹp không thay campaign644 hoặc tự đóng ARCH26. Tham chiếu
[báo cáo UI/Stop](../../cleanup/ARCHIVE.md#archived-259de8eed74f8c8a).

- [ ] **AGUI26-01 - Điểm vào Agent:** mới chưa có room có nút bắt đầu giữa; có room mở đúng direct chat gần nhất, không tạo thêm. Thử lịch sử nhiều trang, chỉ archive/nhóm, Agent disabled, membership/source bị revoke và đổi user/workspace trong lúc tải.
- [ ] **AGUI26-02 - Một panel phải:** header Agent không có nút Chat/Cấu hình/Memory/Lịch sử rời rạc; Hồ sơ mở một panel phải với ba icon chọn view cùng hàng header panel, không thêm hàng tab chữ. Chuyển sang Ảnh/Tìm kiếm/Sổ tay chỉ một pane, không giữ personal memory hoặc hồ sơ của Agent trước. Desktop1440/mobile390/320, light/dark, resize, Escape và điều hướng trình duyệt.
- [ ] **AGUI26-03 - Draft và cấu hình:** đổi tab giữ form cấu hình/Memory, hủy đóng giữ draft; save/CAS/error/revoke không mất dữ liệu. Menu nhiều lựa chọn giữ đúng tool_ids/skill_ids/document_ids, mục cũ không còn catalog gỡ được, không tự cấp grant. Kiểm role read-only, running, tắt/bật, revisions, history/archive/new chat và không mở nhầm nhóm.
- [ ] **AGUI26-04 - Memory Agent thật:** đối chiếu bộ nhớ approved được recall với trace đúng scope/grant/query/expiry/source revision. Pending/rejected/deleted/expired không recall; Edit giữ contract riêng. Panel là quản lý memory, không khẳng định mọi mục đã vào prompt; không tự nhập personal Memori hoặc private memory vào nhóm.
- [ ] **AGUI26-05 - Stop thực:** trước root/đang admission, confirmed root/peer/tool/file/commit, root vừa terminal409, ACK503/mất mạng, F5 và đổi scope. Chưa có root hủy transport hiện hành, known root đợi server ACK; kiểm DB terminal/outbox/side effects/lock release, không chỉ icon đổi. Remote compute có thể kết thúc, không tự gửi lại model hoặc hủy request mới hơn.
- [ ] **AGUI26-06 - Hồi quy bề mặt:** Chat thường giữ local Stop, nhóm giữ root Stop và toolbar từng peer; Sổ tay/Study không bị mở ngầm. Tắt Agent quay về hồ sơ, bật lại đúng room. Đối chiếu bundle/hash đang phục vụ, kiểm trên workspace huhuhu với QA riêng, không xóa phòng hoặc đổi model/grant cũ.
- [ ] **AGUI26-07 - UI gợi nhớ theo lượt:**22/11 đã có preview theo câu hỏi gần nhất và thống kê receipt đã nạp, chưa có nội dung lịch sử từng item theo receipt. Kiểm đúng owner/workspace/Agent/room/query; preview khác đã nạp, không similarity-as-accuracy, không tự cấp grant. Pending/rejected/deleted/expired/superseded/lineage lỗi không gợi nhớ. API403/404 và đổi scope ẩn nội dung cũ; mutation invalidates preview. Toggle chỉ đổi hiển thị; kiểm không sửa memory/config hay gọi model/web. Nếu bổ sung nội dung receipt lịch sử phải khớp ID/revision, không dùng text mới sau sửa/xóa làm text đã dùng; không lộ private text vào nhóm.
- [ ] **AGUI26-08 - Panel và tải cấu hình22/11:** drawer dùng chung, desktop đẩy cả header lẫn nội dung ở Chat và AgentDetail; mobile390/320 không overlay tối/tràn. Bỏ subtitle Hồ sơ Agent và bốn tab cấu hình cũ; mọi trường hiện trong form liền trang, creation wizard vẫn chạy. Chậm fetch Agent hoặc catalog đều chỉ spinner nhỏ, không prompt chọn Agent/template hoặc Select trống. Catalog lỗi hiện lỗi/retry, không tự bật quyền. Giữ draft qua đổi view/resize/Escape, light/dark, lưu đúng payload và native validation.
