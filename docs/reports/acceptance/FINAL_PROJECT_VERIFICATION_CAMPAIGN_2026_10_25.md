# Kiểm chứng mở rộng ngày 25/10/2026

## Kết luận

**210 PASS, 3 FAIL, 7 BLOCKED, 424 NOT_RUN / 644 mã. Chưa nghiệm thu toàn bộ.**
Trong 424 mã chưa đủ để nghiệm thu, **207 mã có evidence kiểm một phần**,
217 mã chưa có coverage mới đầy đủ/được gắn partial. Không gọi toàn bộ 424
mã là chưa từng được chạy test, cũng không tích một phần thành PASS.
Tăng 179 mã đạt so với lượt 3. Ba nhóm A/B/C phân công đủ 644 mã, không có
nghĩa đã chạy đủ 644 flow. Sửa lại cách phân loại: các mục trước đây bị chặn
chung bởi gate/provider nhưng chưa có blocker riêng chuyển về NOT_RUN;
không mất kết quả PASS cũ và không tính subcheck thành một mã nghiệm thu.
Mục Google thật từng FAIL theo phản ánh của người dùng. Sau sửa, người dùng
xác nhận đăng nhập Google thành công trên cả hai origin loopback, nên tích `OAUTH-01`
với phạm vi này; không suy rộng sang mọi origin hoặc toàn bộ kiểm bảo mật OAuth.

- [Checklist hiện hành](FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).
- [Sổ 644 mã và evidence](../../../server/evaluation/results/final_verification_campaign/20261025_three_batches/case_ledger.json).
- [Bảng CSV để lọc từng mục](../../../server/evaluation/results/final_verification_campaign/20261025_three_batches/case_ledger.csv).

## Tiếp tục ngày 01/11

- Nhóm mục tiêu 199→255 chốt thêm **11 mã**, tổng **210/644**, chưa đạt 255.
  Sửa Study dùng lại khóa với yêu cầu khác: trước sửa có bảy ca trả nhầm Job cũ;
  sau sửa yêu cầu khác bị từ chối, retry đúng giữ snapshot nguồn ban đầu.
  Full backend **1.893 PASS, 2 skip**; kiểm công cụ chốt **99/99** đạt.
- Probe riêng đạt **22/22 Study**, **11/11 approval**, **5/5 index fault** và
  **10/10 browser đổi mật khẩu/hủy phiên**. OTP thử không gửi thư; model/broker
  được giả lập và ghi nhãn. Hai yêu cầu duyệt đồng thời tạo một Job, không phải
  đã tạo xong học liệu. Có thêm đối chiếu đủ 55 dòng ma trận cũ với mã trong plan,
  không kế thừa trạng thái đạt của ma trận cũ.
- Còn 27 mã của nhóm chỉ kiểm một phần, không tích. Bản sửa source chưa được
  build/deploy lại; ba FAIL và bảy BLOCKED không đổi. Chi tiết tại
  [nhóm 199→210](FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md#nhóm-từ-199-lên-210-ngày-0111).
- Nhóm mục tiêu 170→200 chốt được **29 mã**, tổng **199/644**. `OAUTH-08` vẫn
  BLOCKED: mô phỏng hủy consent/mất mạng không thay kiểm Google thực tế.
  Xem [nhóm 170→199](FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md#nhóm-từ-170-lên-199-ngày-0111).
- Sửa hai lỗi source: chunk không được tiêu ngân sách dành cho query/prompt;
  transcript từ chối timestamp sai/đảo thứ tự trước publication. Full backend
  **1.882 PASS, 2 skip**; 13 test biên mới đều đạt, giữ receipt 10 lỗi trước sửa.
  Probe kiểm tokenizer/chunker và một embedding local, upload âm, context tool,
  credential concurrency và browser có phạm vi riêng. Không thay bằng benchmark.
- Bản source đã sửa chưa được build/deploy lại trong lượt này. Hai mục nghiên
  cứu mới tích chỉ xác nhận bài toán/protocol và cách phát biểu đóng góp, không
  xác nhận hiệu quả, gold chuyên gia hay kết quả đối sánh mới.
- Chốt thêm **25 mã**, từ **145 lên 170/644**: mười mục chuẩn bị/inventory,
  năm mục quyền workspace/bulk, tám mục Memory và hai mục Agent.
  Cụ thể từng mã và giới hạn ở [nhóm 145→170](FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md#nhóm-từ-145-lên-170-ngày-0111).
- **55/55 API/DB**, **11/11 browser Memory**, **320/320 hồi quy** trong DB/Redis
  thử riêng; kiểm bổ sung pending/graph/planner có receipt riêng. Dữ liệu learner,
  run kết thúc và tài liệu metadata được tạo để kiểm chức năng, không phải
  đầu ra AI mới, upload Enriched hoặc benchmark nghiên cứu.
- Đã thực sự dump/restore database nghiệm thu vào DB thử mới; version schema
  và số dòng chọn kiểm trùng. Dump giữ riêng, không đưa vào gói nộp. Chưa kiểm
  khôi phục toàn bộ DB phục vụ/MinIO/Neo4j. Không reset hoặc xóa volume người dùng.
- SETUP-03 đã đạt từ trước nên không tính tăng lần hai; ENV-10 có receipt mới.
  Giữ lỗi harness cũ và đối chiếu lại trước tích. Thu hồi session thử của 12
  principal, giữ dữ liệu và các lần lỗi để truy vết. Không sửa runtime, `.env`,
  `.gitignore`, requirements hoặc restart backend trong nhóm này.
- `TASK-VIDEO-01`, `SEC-12`, `GATE-E` vẫn FAIL; bảy BLOCKED không đổi. Không có
  kết luận mới về học tập hiệu quả, người chấm độc lập, MP4 hoặc SLO production.

## Tiếp tục ngày 31/10

- Nhóm hợp đồng quyết định/routing/citation/tool bổ sung **20 mã**, tổng **145/644**:
  `READY-08`, `CHAT-07/08`, `AGENT-05`, `DECISION-05/08/09/10/11/12/13`,
  `APPROVAL-01/02`, `CITE-11/12/13/14/15`, `TOOL-01/04`.
  **437/437 test** trong DB/Redis thử riêng, **27/27 kiểm metadata** và
  **13/13 kiểm công cụ chốt** đạt. Đây là contract/preflight với learner và
  verifier/provider double có nhãn, không phải 20 journey/provider run mới.
  Chi tiết assertion/receipt nằm ở nhóm 125→145 trong follow-up.
- Nhóm fixture/role/upload/citation bổ sung **10 mã**, tổng **125/644**:
  `SETUP-01/02/05/06/09/11`, `UPLOAD-03/05`, `CITE-04`, `ENV-05`.
  Sáu mã là chuẩn bị principal/fixture, không phải sáu journey học đã hoàn tất.
- API/DB **46 kiểm đạt**, ba browser context riêng và kiểm file lỗi **12/12**;
  fixture review **4/4**, inventory **4/4**. Không gọi provider hoặc tạo job học.
- Sửa citation legacy nhận nhầm cùng basename khác extension; frontend **75/75**,
  lint/typecheck/build đạt; hồi quy Chat lưu sẵn **172/172** trên 20 viewport/locale/
  theme views. Guard nghiệm thu mới **12/12**; chi tiết receipt trong follow-up.
- Bản plan 1.2 đã nối đủ 49 mã phát hiện/thiết kế từ tổng hợp giữa kỳ vào W00–W10
  và các mã nghiệm thu hiện có. Giữ nguyên 644 mã; không cộng ô công việc thành PASS.
- Sửa FE phân loại hostname YouTube và protocol: **66/66 test frontend**, lint,
  typecheck/build đạt. Browser upload/URL **50/50** kiểm đạt, trong đó mười URL dùng
  POST-error double có nhãn, không lấy transcript hoặc tạo job. `UPLOAD-16` còn partial.
- Sửa hai điểm hẹp trong canonical Chat/Agent: rerank/corrective và bootstrap
  tool count/version; đồng bộ lời mô tả neutral discovery với source. Chưa triển
  khai W03 hoặc telemetry DB, chưa kết luận toàn bộ mười flow đã đúng semantic.
  Tổng vẫn **115/644**; receipt/giới hạn trong follow-up.
- Ưu tiên nhóm dễ xác minh, không chạy lại video: sửa response profile cũ ghi đè
  user mới/khôi phục sau logout, xóa draft nhạy cảm khi đổi user và giới hạn health
  tám giây. Settings đạt **25/25** kiểm browser/API; toàn bộ route tĩnh đạt
  **52/52** kiểm mở trực tiếp, refresh, auth gate và 404 trên Vite local.
- Kiểm đủ chín đuôi video bị chặn: FE loại khỏi picker/từ chối trước POST, API
  trả 415, DB/object store không tạo dữ liệu rác. Bỏ toast tổng kết lặp lỗi từng
  file và dùng bản dịch sẵn có cho file rỗng; nhóm này đạt **40/40** kiểm. Không suy kết quả này thành toàn bộ
  upload, audio, reverse proxy production hoặc toàn bộ trạng thái của mọi trang.
- Chốt thêm `OPSUI-10` đến `OPSUI-13`, `FE-01`, `UPLOAD-11`: **115/644**.
  Receipt và giới hạn kiểm trong [follow-up](FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md).
- Full backend snapshot v21 đạt **1.809 test**, hai skip ghi riêng. Sau đó sửa
  hẹp planner v14 để chặn công thức viết bằng lời, **257 test media contract đạt**;
  ba test encode chậm không chạy lại trong bộ lọc. Không cộng hai bộ thành số mã.
- Bản v22 đã triển khai sau idle guard, app/test khớp image. Probe chỉ đọc trên
  hai MP4 cache v2 đạt **10/10**, status không ready/download 409, object và
  metadata không đổi. Kết hợp kiểm actual-service regeneration/invalidation và
  concurrent winner bằng doubles có nhãn, chốt riêng `MEDIA-11`: **109/644**.
- Video mới vẫn chưa đủ ảnh và chưa có MP4. `TASK-VIDEO-01` vẫn FAIL; lỗi PDF
  gốc bị thiếu và các gate nghiên cứu/production còn mở không bị che hoặc tự tích.
  Chi tiết nguồn, version, skip và receipt trong follow-up Study.

## Tiếp tục ngày 30/10

- Khởi động Docker Desktop; 13 dịch vụ healthy. Không xóa volume hoặc đổi `.env`.
- Chẩn đoán storyboard trên bản sao, không ghi visual plan hoặc đổi job:
  `20261030_storyboard_readonly_diagnosis_v2.json` có sáu call thật và vẫn bị
  chặn do yêu cầu vẽ công thức. Lượt v1 lỗi harness trước provider được giữ riêng.
- Sửa correction để nhận lại các shot bị từ chối và cụm từ gây lỗi, dưới dạng
  dữ liệu không tin cậy. Giữ một correction/batch, gate chữ/OCR và atomic publish.
  Không coi chẩn đoán hoặc bản sửa source là video/MP4 đã hoàn thành.
- Đề cương mới đã sửa từ ba lên năm chủ đề nhưng vẫn bị kiểm chứng nguồn chặn
  do nhận định Newton không được các chunk đã chọn hỗ trợ. Giữ `TASK-OUTLINE-01`
  FAIL ở snapshot này, không mô tả lỗi số lượng cũ như thể chưa được sửa.
- Retry công khai tiếp theo sinh đề cương thành công, API đọc lại đúng output;
  browser desktop/mobile đạt **18/18** kiểm cấu trúc, công thức, nội dung cuối và
  lưu/reload tiến độ. Tích `TASK-OUTLINE-01`, tăng **106 lên 107/644**; không dùng
  kết quả này thay đánh giá coverage/ngữ nghĩa của toàn bộ nguồn.
- Bản correction v12 đạt **454/454** hồi quy Study và triển khai image v16b
  khớp **369 file app/test**, health **15/15** mẫu. Retry video vẫn ERROR 0/15,
  lần này số nhãn không khớp layout. Không gọi lỗi này là quota/model ảnh.
- Sửa tiếp ví dụ JSON thành layout/count hợp lệ; lỗi ghi rõ shot và số nhãn
  cần có/thực tế, không tự đổi layout. Storyboard v13 đạt **102/102** hồi quy
  tập trung; 55 test ngoài bộ lọc không được tính đạt. Không gọi đây là lượt
  full backend hay xuất MP4 mới.
- Retry video sau sửa dịch đã dựng **3/15 ảnh** nhưng vẫn bị OCR chặn; job giữ
  ERROR và đủ hai attempt. Chưa có bằng chứng MP4. Rà artifact thật còn phát
  hiện fallback/shot cắt ngang câu và công thức; đã sửa cách chia/ghép, không
  bù phần nguồn thiếu. Hồi quy tập trung và chẩn đoán chỉ đọc được ghi trong
  [follow-up Study](FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md), không đổi
  `TASK-VIDEO-01` thành PASS từ các kiểm này.
- UI đề cương bổ sung kiểm bullet/nhãn không thô hoặc lặp, master toggle và
  nội dung cuối trên cùng output sinh thật; browser **20/20 PASS**, xem screenshot
  desktop/mobile. Tích riêng `TASK-OUTLINE-03`, tổng **108/644**. Không gộp với
  đánh giá độ bao phủ hoặc chất lượng giáo dục của đề cương.
- Sau sửa chia câu/đoạn fallback, hồi quy Study đạt **472/472** với source trước/
  sau trùng (`20261030_study_sentence_final_v3`). Đây là regression có provider
  double và encoder tổng hợp, không phải 472 tiêu chí hoặc MP4 live đã đạt.
- Video mới v14 vẫn ERROR **2/15 ảnh**. Diagnostic sau đó qua OCR nhưng làm mất
  một đoạn đường cong; đã bổ sung kiểm độ thay đổi so với ảnh gốc và chặn bản
  edit đó. Policy ảnh/export đều lên v3 để ảnh/cache cũ không bỏ qua kiểm mới.
  Giữ `TASK-VIDEO-01` FAIL; diagnostic hỗ trợ không phải tạo video tự chủ hay MP4.
  Chi tiết trước/sau sửa trong follow-up, không đổi tổng **108/644 PASS**.

## Tiếp tục ngày 28/10

- Chốt riêng `TASK-PLAN-04`: cùng kế hoạch sinh thật đã có kiểm tick/lưu/reload
  desktop/mobile; API bổ sung xác nhận nội dung/provenance không đổi, sổ tay đúng
  nguyên văn và không trùng, tải Markdown đúng bytes. Viewer cùng kho, người ngoài
  và ẩn danh đều không ghi được tiến độ/sổ tay. Lượt API gồm cả đề cương đạt
  **15/15**. Đề cương sau đó cũng đạt **11/11** kiểm tick/lưu/reload browser
  desktop/mobile trên chính output sinh thật; đủ chốt riêng `TASK-OUTLINE-04`.
- Kiểm thử mới để chặn planner yêu cầu vẽ nhãn/công thức đang triển khai. Lượt
  đầu sai fixture thiếu shot_counts được giữ riêng, không coi là lỗi runtime.
  Không đổi video ERROR thành DONE hoặc giảm gate OCR.
- Sửa công thức LaTeX hiện thô ở các bullet đề cương bằng renderer Markdown/
  KaTeX sẵn có; browser sau sửa **15/15** kiểm, công thức đọc được và không tràn.
  Không dùng việc này để chốt toàn bộ nội dung/coverage của đề cương.
- Storyboard v11 đã qua **441/441** hồi quy và deploy image v13 khớp source,
  guard trước deploy xác nhận job/Agent/worker đều rảnh. Health sau deploy đạt
  **15/15** mẫu. Lượt video mới `20261028_native_lesson_live_v8.json` vẫn ERROR
  ở **dịch nguồn thay số liệu**, chưa tới ảnh; không lấy lượt này để kết luận
  bản sửa planner đã qua model ảnh hoặc đã xuất MP4.

## Tiếp tục ngày 27/10

- Sửa race lưu sổ tay cho artifact/quiz/flashcard bằng khóa hàng và refresh
  metadata. Trước sửa tái hiện ba ca lỗi; sau sửa **357/357** test Study đạt.
  API thật: bốn request chỉ tạo một note, retry và quyền viewer đúng, tiến độ
  không làm mất marker đã lưu; **12/12** kiểm đạt, có nhãn dữ liệu thử.
- Image mới khớp **367 file app/test**, deploy sau khi job/Agent/sáu worker
  rảnh; backend và worker cùng image v9, health đạt. Audit image cũ bị chặn
  vì ba module đã xóa còn tồn tại; giữ receipt lỗi, không dùng bind mount
  thay kiểm image. Không thay đổi `.env`.
- Tích thêm bốn mục đủ phạm vi: `TASK-COMPARE-01`, `TASK-POD-04`,
  `TASK-PLAN-01`, `TASK-PLAN-03`. Podcast tải và decode MP3 thật, không chỉ
  script DONE; kế hoạch học có **15/15** kiểm browser/API trên output sinh thật.
- Video retry cũ còn lỗi OCR ảnh; ghi rõ `TASK-VIDEO-01` là FAIL. Job mới
  trên bản native-edit đang kiểm riêng, chưa được dùng làm bằng chứng MP4.
  Hai FAIL khác vẫn là dependency gate. Chi tiết và receipt ở
  [Study follow-up](FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md).
- Bản v9 full backend **1744 đạt, 2 skip**; bản sửa tiếp tokenizer offline/
  storyboard v10 đạt **435 test liên quan**. Tokenizer tải HTTP đồng bộ là
  nguyên nhân backend treo được xác định qua stack, không quy sang DB/quota.
  Cụm BPE offline kiểm hash và chạy trong image tắt mạng; gate chất lượng không
  hạ. Các lượt health và retry video sau deploy lưu bằng chứng riêng.
- Bản v10 full backend **1759 đạt, 2 skip** trên source cố định; health **15/15**,
  Graph prewarm hoàn tất. Bản correction riêng tiếp theo đạt **437/437** kiểm
  liên quan; không gọi đó là full suite mới. Bộ ánh xạ 245 mã có 221 mã đang
  kiểm một phần, không được đổi thành 221 PASS.
- Bản v12 full backend **1761 đạt, 2 skip**, source trước/sau trùng;
  `20261027_all_backend_storyboard_final_v3`. Video mới và retry vẫn ERROR,
  cuối cùng dừng ở OCR của ảnh gốc/native edit, **0/15 ảnh**; chưa có MP4.
  Download của 12 loại output văn bản sinh thật khớp bản lưu. Không lấy các
  phép kiểm download hoặc tổng test để tích thay các flow còn thiếu.

## Tiếp tục ngày 26/10

- Sửa identity graph bằng API custom-chunk có journal của SDK, giữ chunker
  cấu hình và text gốc. Hai PPTX cùng nội dung đều Enriched; xóa bản đầu không
  mất graph/chunk/file của bản thứ hai: 12/12 kiểm đạt.
- Phát hành image CPU chung sau khi xác nhận job/Agent/worker rảnh. FastAPI,
  Starlette, Docling, NLTK và OpenTelemetry được nâng theo bộ phiên bản đã kiểm.
  `pip check`, CPU assertion và health đạt. Scan giảm 109 xuống **72 advisory
  records ở 5 package**, chưa sạch; không bỏ `SEC-12`/`GATE-E`.
- Upload mới 10 file: PDF/DOCX/PPTX/XLSX/PNG/TXT/MD/CSV/JSON đều Enriched,
  10 file tải lại đúng hash, 12 text vector và 4 native vector hợp lệ, không
  có job lỗi. Đây là fixture, chưa thay đủ 28 extension hoặc benchmark.
- Quét 238 operation, không có kết quả ẩn danh ngoài policy cần xem xét;
  operations API 135/135 và resilience browser 27/27 đạt. FE tests/lint/
  TypeScript/build đạt. Full backend trước vá Tool Registry: 1.664 đạt,
  2 skip, 634,74 giây, source trước/sau trùng.
- Phép kiểm âm tính phát hiện Tool Registry chưa enforce schema, gọi trùng
  trong tiến trình, cache thiếu scope và lỗi handler có thể lộ payload.
  Đã sửa và thêm regression. Lượt đầu sai nhánh Evidence-only được giữ lại;
  lượt sửa tiếp theo đạt 7/7 kiểm âm tính và 279 test Agent/workflow.
  Không gọi khóa local là khóa phân tán, hoặc giữ verdict lỗi thành đạt giả.
- OAuth đạt 18 kiểm HTTP/Redis: state thiếu/sai/hết hạn/replay không thêm phiên
  hoặc grant. State tồn tại sau tiến trình tạo kết thúc; ba tiến trình mới
  chỉ có một bên consume. Tích `OAUTH-03`, `OAUTH-04`, không giả consent Google.
- Đối chiếu ZIP người chấm: 20 mẫu nguồn/response và 12 mẫu Chat còn trống,
  không chứa key/model/gold; nhãn AI ở thư mục riêng. Tích phần chuẩn bị và
  phân loại nhãn `HUMAN-01`, `HUMAN-05`, không tích người chấm/chuyên gia.
- DAG validator/scheduler đạt 24 kiểm; tích `AGENT-02`, `AGENT-03` đúng phạm vi
  contract. Không xem handler double hoặc scheduler local là recovery phân tán.
- Quiz và flashcard sinh mới đã mở qua browser. Sửa lỗi hiện kết quả và khóa
  đáp án dù API lưu thất bại; retry giữ khóa idempotency, làm lại dùng khóa mới.
  16/16 kiểm đạt: cố ý làm sai 0/3, làm lại 3/3, reload và review thẻ. Tích
  `JOURNEY-04`; tại snapshot này chưa tích chấm server vì API còn nhận tổng client.
  Đọc DB xác nhận hai quan sát quiz và một review thẻ vào đúng hồ sơ, không seed điểm.
- Full backend sau sửa Registry: **1.683 đạt, 2 skip**, 609,42 giây; FE có
  43 test/lint/typecheck/build đạt sau sửa quiz. Image phải xóa thư mục code
  cũ trước COPY: phép audit đầu phát hiện hai module dư từ base image; bản sửa
  khớp đủ 368 file app/test. Không dùng hash bind mount thay hash image bất biến.
- Hỏi Agent sau lượt làm bài thật tái hiện lệch policy: ranker cá nhân hóa khi
  confidence tổng là 30%, nhưng Critic yêu cầu 40%, khiến trả refusal dù claim
  có nguồn. Ranker v11 đồng bộ ngưỡng tổng; **283 test Agent đạt** sau sửa.
  Giữ receipt lỗi `20261026_learning_agent_live_v1`, không nới kiểm chứng.
  Sau phát hành image v4: lượt live v2 hoàn tất trong 67,36 giây, hai citation,
  diagnostic 5 phút, đúng confidence 30%, đúng một recommendation/decision và
  không tạo approval cho lời khuyên chỉ đọc; **9/9 kiểm HTTP/DB đạt**.
- Browser tải lại quyết định thật ở desktop/mobile 320–1440px, VI/EN, sáng/tối:
  **20/20 kiểm đạt** sau khi mở rộng bubble AI trên mobile. Mẫu lý do chẩn đoán
  được dịch khi đổi UI sang tiếng Việt. Không gọi một profile là kiểm hết cache
  khác user hoặc toàn bộ trace/approval; các mã rộng hơn vẫn để trống.
- Replay v11 trên Cognitive Tutor: 16.857 tương tác/587 người/12 kỹ năng,
  tách người học train/dev/test. 32 ca ràng buộc cũ đạt 32/32 với Agent, hai rule
  baseline đều 4/32. Brier estimator cũ 0,2763 kém prior kỹ năng 0,2209; Beta
  0,2328, logistic 0,2152. Đây là kiểm triển khai trên dữ liệu đã xem, không phải
  main benchmark mới, ground truth chuyên gia hoặc bằng chứng learning gain.

Evidence: các thư mục `20261026_*` trong
`server/evaluation/results/final_verification_campaign/`. Lỗi harness đọc
metadata ORM sai được sửa bằng đọc structured JSON trong object store;
lượt đầu đối chiếu nhầm bản Chat cũ đã sửa sang bản current-review khớp ZIP.
Các receipt cũ vẫn giữ; không thay source/gold để làm đẹp số liệu.
`FINAL-01` hết lỗi PPTX tái hiện nhưng vẫn để trống vì rộng hơn các phép kiểm này.
Chưa chạy đủ mọi format/state/journey/export/fault/load, năm paper baseline
và main benchmark; không gộp test function/subcheck thành số item nghiệm thu.

## Chấm quiz bằng server

- API yêu cầu mảng đáp án theo thứ tự câu hỏi; đọc khóa từ quiz đã khóa/refresh
  rồi tự tính điểm. `null` là chưa trả lời, sai kiểu/index/số câu hoặc thiếu
  answers trả 422. Tổng điểm client không được dùng để chấm.
- Lưu answers và `server-quiz-grading:v1` ở attempt/observation. Ba request
  đồng thời cùng key chỉ ghi một lần; đổi answers nhưng dùng key cũ bị từ chối.
  Học ngay và bảng ôn tập Analytics cùng dùng điểm server; lỗi lưu không hiện
  kết quả giả, retry giữ key, làm lại có key mới. Không sửa attempt cũ.
- **344 test backend đạt**, source trước/sau trùng; **43 test FE, lint,
  TypeScript và build đạt** ở snapshot chấm server. Kiểm HTTP/DB live **15/15**,
  Học ngay quiz sinh thật **20/20**, đối chiếu observation **7/7**, bảng ôn tập
  Analytics **8/8**. Profile và raw mastery khớp điểm nộp, không sửa DB cho khớp.
- Image v5 khớp **369 file app/test**, triển khai chỉ khi job/Agent/worker rảnh;
  backend và sáu worker dùng chung image. Khóa câu hỏi vẫn có trong dữ liệu
  tự luyện nên không coi đây là bài thi có giám sát hoặc expert content review.
- Đủ tích thêm `TASK-QUIZ-02`, `JOURNEY-05`, `JOURNEY-06` (lượt hỏi bước học tiếp
  đã kiểm trước đó). Không suy thành hoàn tất toàn journey, 16 task hay main
  benchmark. Hồi quy Chat sau mở rộng mobile đạt **172/172**, 20 view; không
  dựng footer nguồn khi câu trả lời không dùng marker.

Evidence: `20261026_server_grading_regression_v1`, `20261026_quiz_grading_live_v1`,
`20261026_generated_server_grading_v1`, `20261026_server_grading_records_v1`,
`20261026_analytics_server_grading_v1`, `20261026_final_release_v5` và
`20261026_chat_width_regression_v1`. Mốc 1.683 test toàn backend trước sửa
confidence/chấm server vẫn là lịch sử; không trình thành full suite mới.

## Batch sửa và kiểm 235 mã

- [Bảng đối chiếu từng mã](../../../server/evaluation/results/final_verification_campaign/20261025_product_fix_batch/review.json): **3 PASS, 232 PARTIAL**. Đây không phải 235 flow đã nghiệm thu; mỗi mã ghi test, kiểm tra live và phần còn thiếu. Ba mã mới đủ phạm vi là `AUTH-07`, `OAUTH-05`, `ADMIN-06`.
- Sửa quyền object Study ở lúc tạo, đọc, render, xóa và dùng cache. Client không được gắn manifest nội bộ; metadata cũ cũng bị kiểm namespace owner/artifact. **98/98 kiểm tra API đạt**, chỉ dùng tài khoản và marker thử.
- Sửa refresh đua nhau: 8 request hết hạn phục hồi bằng đúng 1 refresh. Dashboard/Analytics không hiển thị số 0 hoặc đánh giá từ dữ liệu tải lỗi; Kho học liệu có lỗi/thử lại thay vì báo kho rỗng. **27/27 kiểm tra browser đạt**, gồm desktop EN/sáng và mobile VI/tối.
- Avatar phải giải mã ảnh hoàn chỉnh và giới hạn số pixel trước ghi storage/profile. **135/135 kiểm tra API đạt**. Hội thoại rollback ghim/lưu trữ/ghi chú khi HTTP 503: **15/15 kiểm tra browser đạt**.
- Hồi quy cuối: **1.653 test backend đạt, 2 skip**, source trước/sau trùng; **43 test FE, lint, TypeScript, build đạt**. Hai skip là adapter thiếu `word2number` trong image sản phẩm và export podcast live cần opt-in. Adapter đã có bằng chứng đánh giá riêng trước đó; lượt này không sinh podcast mới.
- Đã xử lý 10 mã FAIL theo nguyên nhân tái hiện: 2 mã đủ PASS, 8 mã chuyển sang chưa kiểm đủ thay vì tích. `OAUTH-05` được kiểm contract verified identity, không giả làm một lượt Google consent mới. Còn FAIL ở `FINAL-01`, `SEC-12`, `GATE-E`.

Evidence mới: `20261025_product_fixes_backend_v2`, `20261025_product_fixes_frontend_v2`, `20261025_product_fixes_study_v3`, `20261025_product_fixes_operations_v1`, `20261025_product_fixes_conversations_v2`, `20261025_product_fixes_resilience_v5`. Các lượt lỗi trước sửa giữ nguyên, không đổi verdict hoặc xóa để làm đẹp số liệu. Không sửa `.env`, dependency hoặc dữ liệu người dùng thật.

## Đã chạy

Bảng dưới là lịch sử các snapshot trước batch sửa mới; kết quả hiện hành nằm ở phần trên và sổ từng mã.

| Phạm vi | Kết quả | Giới hạn |
|---|---|---|
| Toàn bộ test backend | 1.559 đạt, 2 skip; 729,81 giây | Snapshot trước sửa guard admin cuối; không phải 644 flow live |
| Sau sửa guard admin | 43 test liên quan đạt | Database/Redis thử; không thao tác admin thật cuối cùng |
| Frontend sau sửa layout | 43 test, ESLint, TypeScript, build đạt | Không thay kiểm tất cả control/state |
| API tổng trước lượt sửa cuối | 54/54 subcheck đạt | Không generation/OAuth/email mới |
| Admin API cuối | 41/41 subcheck đạt | Principal mới, quyền ADMIN được seed rõ rồi gỡ; không UI admin |
| OpenAPI | 238 operation; 213 request ẩn danh bị từ chối | Bốn danh mục model optional-auth rỗng kiểm riêng; không thay ma trận mọi role |
| Browser | 128 tổ hợp route/viewport/VI-EN/theme; thêm 16 tổ hợp sau sửa Transformations | Ready/empty với fixture ghi chú thủ công, không phải mọi trạng thái FE |
| Upload mới | 10/10 có chunk, file tải lại đúng SHA-256 | 9 Enriched, 1 Basic; không phải đủ 28 extension |
| Index mới | 12 vector text và 4 vector native, dimension 768, hữu hạn và khác vector zero | Corpus tự viết; không đo retrieval benchmark |
| Chat thật trên kho mới | 4/4 kiểm protocol; đối chiếu fixture bằng AI | Không chấm độc lập và không đại diện mọi câu hỏi |
| Learner replay | 16.857 lượt, 587 người học, 12 kỹ năng | Replay dữ liệu đã xem; không learning gain/benchmark mới |
| Bộ nhớ, luyện tập và thông báo | 77/77 subcheck API đạt | Tài khoản mới và fixture seed có nhãn; không phải người học thật |
| Contract mở rộng | 624 test đạt | Sau sửa quyền cá nhân/race điểm; trước sửa hội thoại RAG và URL cuối |
| Sổ tay qua browser | 71 kiểm tra đạt, 16 viewport/VI-EN/theme | Một lỗi HTTP 503 giả lập có nhãn; không thay mọi flow Memory |
| Hồi quy hội thoại RAG | 180 test đạt | Sau sửa ngữ cảnh câu nối tiếp; DB/Redis thử, không phải benchmark |
| Ba chế độ với model thật | 8/8 kiểm chức năng đạt | Hội thoại mới, Auto model; chưa chấm ngữ nghĩa độc lập hoặc đạt SLO |
| Biên upload/URL sau sửa | 52/52 subcheck HTTP và 213 test đạt | Không thay scanner thật, redirect/DNS rebinding hoặc mọi định dạng |
| Citation/RAG sau sửa cuối | 225 test đạt; source trước/sau trùng | Có test DB/Redis và provider double; không phải full suite mới |
| Chọn nguồn/đổi mode/reload | 11/11 ca HTTP đạt, 11 đối chiếu source/route đạt | Một kho Scikit-learn, Auto model; không chấm entailment độc lập |
| Đối chứng nguồn khác kho có index | Truy hồi đúng kho 1, khác kho 0; 2/2 ca Chat đạt | Chunk/vector seed có nhãn, không phải upload/Enriched |
| Chat responsive và footer nguồn | 172/172 kiểm tra browser, 20 tổ hợp; 43 test FE, lint, TypeScript, build đạt | Một hội thoại đã lưu; đối chứng bỏ marker là GET giả lập có nhãn, không phải kiểm mọi control/locator |
| Backend tổng hiện tại | 1.629 đạt, 2 skip; 480,49 giây; source trước/sau trùng | DB/Redis thử, có provider/fault doubles; không phải 564 flow live |
| API phân trang và mutation | 60/60 subcheck đạt | Tài khoản mới, conversation/notification seed có nhãn; không generation |
| OAuth state/exchange | 14/14 subcheck đạt | Redis thật và HTTP local; exchange payload từ phiên mật khẩu của tài khoản thử, không consent Google |
| Trace/approval ACL | 54/54 subcheck đạt | Run/decision/approval tạo qua repository có nhãn, không phải output AI; không tạo Study Job |
| Browser danh sách hội thoại | 10/11 đạt; 1 FAIL rollback ghim | 101 conversation rỗng seed; một HTTP 503 giả lập có nhãn |
| Browser thông báo | 10/10 đạt | Desktop EN/sáng và mobile VI/tối; notification seed, không chứng minh giao thư/push |
| Tài nguyên và embedding cục bộ | 6/6 đạt; vector 768 chiều hợp lệ | Kiểm inventory/readiness, không phải tải lớn hoặc mọi định dạng OCR; chỉ còn khoảng 4,4 GB đĩa trống |
| Analytics, feedback, monitoring và avatar | 134/135 đạt; 1 FAIL avatar | Usage/message seed có nhãn; quyền admin thử đã gỡ; không phải hóa đơn provider hay người chấm độc lập |
| Browser lỗi đọc và hết hạn phiên | 13/18 đạt; 5 assertion FAIL | 503 và JWT hết hạn có nhãn; 5 assertion ánh xạ vào 4 mã, không phải 5 lỗi độc lập |
| Vòng đời Study và quyền object | 93/95 đạt; 2 FAIL mức S1 | 14 artifact thủ công, quiz/deck seed; không phải generation; marker object chỉ thuộc hai tài khoản thử |
| Học ngay | 85/85 đạt, 28 lượt desktop/mobile | Fixture có nhãn; FAQ/đề thi/quiz/flashcard tương tác thật, không thay factual review hoặc kiểm audio/video |
| Tiến độ và tải Markdown | 8/8 đạt | Kế hoạch/đề cương tick, lưu, reload, Tab và file browser đúng hash; chưa kiểm notebook ở lượt này |
| Đổi/reset mật khẩu | 28/28 đạt | HTTP/DB/Redis thật, hai phiên cũ bị thu hồi; OTP không gửi thư, Google linkage là fixture |
| Admin đổi user khi request chậm | 8/8 đạt | GET chậm hai chiều, cancel và double-click/API 503 có nhãn; role/names tài khoản thử đã khôi phục |
| Scorer MultiModalQA từng skip | 1/1 đạt trong container đánh giá | Chỉ test adapter upstream với word2number tạm thời; không phải benchmark/inference mới |

Chat thực tế trả đúng phiên Alfa 5 phút kèm citation; LLM-only và câu hỏi
không liên quan kho trong Hybrid trả Paris không gắn nguồn. Agent đọc đúng
hình đỏ bên trái và hai hình tròn xanh bên phải. Đây là pilot chức năng,
không phải bằng chứng kiến trúc tốt hơn baseline hoặc mọi citation đều đúng.

## Đã sửa

1. Hai admin chuyển chủ workspace đồng thời có thể để lại hai OWNER.
   Các mutation dùng chung khóa hàng workspace và đọc lại membership;
   ba lượt race qua API và regression DB đã đạt.
2. Hai admin hạ quyền/khóa nhau đồng thời có thể làm mất hết admin hoạt động.
   Thêm khóa transaction toàn cục, kiểm lại quyền caller sau khi chờ và chỉ
   đếm admin còn hoạt động. Ba ca trước sửa fail, sau sửa đạt.
3. Transformations mobile ép nhiều panel vào chiều cao cố định, làm các ô
   tác vụ chồng nhau. Đổi sang bố cục dọc dưới `lg`, giữ chiều cao hàng;
   kiểm lại 16 tổ hợp và xem ảnh thực tế.

Bộ kiểm cũng được sửa hai kỳ vọng sai: navigation cache có thể trả 304;
tài khoản bị khóa bị từ chối 403 theo contract hiện tại. Giữ nguyên các lượt
fail cũ; không sửa verdict trong evidence lịch sử để biến thành pass.

## Bổ sung theo phản ánh hội thoại

- Câu “vậy bạn có thể lên plan học tập k” bị mất chủ đề của lượt trước:
  truy hồi câu gốc có 20 ứng viên nhưng không còn nguồn sau lọc; truy hồi có
  ngữ cảnh tìm được nguồn Scikit-learn. Đã nhận diện thêm câu nối tiếp tự nhiên
  trước retrieval/rerank, đánh dấu lịch sử là dữ liệu chưa kiểm chứng và tăng
  cache policy lên v11. Không hạ ngưỡng citation hoặc mở tri thức ngoài kho.
- RAG-only được giải thích, tóm tắt và lập kế hoạch từ nguồn; lịch và thứ tự là
  đề xuất có thể điều chỉnh, không giả làm yêu cầu từ nguồn hay mastery đã đo.
  Lượt model thật trả kế hoạch 6 buổi, có 5 nguồn; câu GPT-9 không có trong kho
  vẫn từ chối, Chỉ AI/Hybrid trả câu ngoài kho không gắn nguồn, chọn rỗng xử lý riêng.
- **Chưa chứng nhận chất lượng mọi câu:** bộ kiểm 8 ca đo protocol/hành vi,
  không tự chấm mọi khẳng định. Metadata cũ của câu kế hoạch giữ nguyên cảnh báo
  score 0,22 và 7 numeric mismatches. Sau sửa parser cấu trúc, chấm lại đúng
  answer/source đã lưu được 0 numeric mismatches, score proxy khoảng 0,55;
  vẫn còn 2 ý tương đồng thấp. Đây là replay, không phải đáp án sinh lại hoặc
  chấm ngữ nghĩa độc lập. Chưa tích các mục Chat rộng
  chỉ vì SSE thành công. Evidence: `20261025_rag_dialogue_before`,
  `20261025_rag_dialogue_regression`, `20261025_three_modes_live` cạnh chiến dịch.

Các lỗi cá nhân đã sửa: recall mặc định theo user đăng nhập; quiz từ chối điểm
vượt tổng hoặc tổng khác đề đã lưu; khóa hàng có refresh ORM để không mất lần
review/điểm tốt khi cạnh tranh. Sổ tay dùng modal chung, giữ focus và cuộn nội
dung trong viewport, không báo index xong chỉ vì lưu nội dung thành công.
Evidence lỗi trước sửa, API 77 subcheck, race, browser và regression được giữ riêng.

API URL trước sửa nhận loopback vào hàng đợi rồi worker mới từ chối trước tải.
Đã đưa kiểm public URL lên API, timeout DNS 5 giây và giữ kiểm lại ở worker.
Lượt HTTP sau sửa chặn đủ sáu nhóm URL, không thêm Document/Job; các đường
video/signature/archive âm tính cũng đạt. Tích riêng `UPLOAD-14`; không suy
rộng sang scanner/redirect hoặc mọi upload. Evidence:
`20261025_upload_boundaries_v2` (lỗi trước sửa), `20261025_upload_boundaries_v3`
và `20261025_url_admission_regression_v2`. Sổ tay được kiểm thêm chiều cao dùng
được, không chỉ tránh tràn; ảnh và 71 kiểm tra ở `20261025_notebook_after_v2`.

## Kiểm tiếp ba chế độ và citation

- Sửa monitor nhận nhầm số thứ tự buổi học thành số liệu nguồn. Dùng parser
  Markdown để xác nhận cột `1..N`; chỉ miễn đúng số đếm khớp bảng ở tiêu đề có
  nhãn đề xuất/gợi ý. Số dữ liệu khác, yêu cầu của nguồn, số thiếu/lặp vẫn kiểm.
  Đồng thời ánh xạ nguồn bằng `display_index` thực, không lấy vị trí mảng.
- Tái hiện test legacy bị kẹt: tự tải NLTK trong lúc khởi tạo. Bỏ download ngầm,
  thiếu dữ liệu cục bộ thì dùng splitter dự phòng, giữ dấu tiếng Việt/offset.
  Chỉnh đúng registry `hybrid` cho streaming legacy, thêm deadline dọn worker/store.
  Sau sửa, `20261025_alignment_after_v5` đạt 225 test trên source không đổi.
- `20261025_chat_selection_live_v3`: 11 ca gồm một nguồn, nguồn ngoài kho,
  nguồn trộn, câu không có đáp án, đổi mode và xã giao; tất cả đạt cả kiểm reload
  và lazy citation. `20261025_chat_selection_source_review` đối chiếu chunk thật,
  quote, workspace và route; không thay chấm đúng/sai mọi suy luận.
- Bổ sung nguồn ngoài kho có chunk/vector thật, seed từ nguồn công khai được
  phép để kiểm ACL. `20261025_chat_indexed_foreign_control_v2` tìm được 1 nguồn
  trong kho sở hữu và 0 trong kho caller. `20261025_chat_indexed_selection_live`
  đạt 2 ca: chỉ nguồn ngoài kho không trả nguồn; trộn nguồn chỉ trả nguồn hợp lệ.
  Tích `RAG-03` và `CHAT-04`; các mục entailment/model/manual/FE khác giữ trống.
- Giữ các lượt script sai fixture/response và test bị ngắt riêng; không ghép
  chúng thành một lượt đạt. Các thư mục `alignment_after`, `alignment_after_v2`
  đến `v4` không phải kết quả hồi quy hoàn tất. Backend và worker đã restart khi
  không có job đang chạy để dùng code mới; không rebuild image hoặc sửa `.env`.

## Kiểm bổ sung giao diện Chat

Đã tái hiện lỗi mobile: panel hội thoại/bộ nhớ chiếm hết chiều ngang, khiến
khung trả lời bị che dù trang không có thanh cuộn ngang. Chuyển panel sang Sheet
khi vùng Chat dưới 840 px hoặc viewport dưới 768 px; đo chiều cao sau header,
cho ô nhập co lại và giới hạn chiều rộng popover nguồn. Giữ bố cục desktop và
không đổi policy của ba mode.

Lượt `20261025_chat_sources_browser_after_v4` có 100 kiểm tra đạt trên 12 tổ hợp,
kèm đối chứng GET có nguồn thật nhưng bỏ marker: không sinh footer nguồn từ
từ khóa trùng. Đây là response giả lập có nhãn, không sửa câu trả lời trong DB.
Mở rộng sang tablet phát hiện lỗi chiều rộng còn lại sau menu chính; bản sửa
tiếp theo dùng ResizeObserver theo container. Các lượt browser cũ vẫn giữ nguyên.
Lượt `after_v2` lỗi biến ở harness, `after_v3` gặp DOM thay đổi khi click;
`after_v5` dừng vì harness yêu cầu Sheet desktop rộng gần hết màn hình, trái
với thiết kế `max-w-sm`. Không tính các lượt đó thành kết quả đạt hoàn tất.

Lượt cuối `20261025_chat_sources_browser_after_v6` đạt 172/172 kiểm tra trên
20 tổ hợp: desktop, tablet, ngang, mobile và 320 px; Việt/Anh, sáng/tối. Nguồn
được dẫn mở đúng quote; câu không dẫn nguồn không có footer, kể cả đối chứng
giữ nguyên từ ngữ câu trả lời và nguồn thật nhưng bỏ marker. Không có lỗi JS
hay request ghi dữ liệu; source digest trước/sau trùng nhau.

Lượt `20261025_frontend_chat_responsive_v2` đạt 43 test, ESLint, TypeScript và
build (3.984 module), source digest không đổi. Tích thêm riêng `CITE-01` lên
60 mã đạt. Các mục FE toàn dự án và mọi loại locator vẫn chưa tích; không tính
172 subcheck thành 172 mã nghiệm thu hoặc thành benchmark nghiên cứu.

## Xác nhận Google sau sửa

- **Đăng nhập Google thật:** người dùng gặp thông báo thất bại nhưng vẫn vào
  ứng dụng ở `127.0.0.1:5173`. Source xác nhận trang login tự redirect bằng
  token cũ dù có `google_error`; log lượt đó có callback nhưng không có request
  đổi code lấy phiên. Chưa đủ dữ kiện kết luận vì sao callback ban đầu thất bại.
  Đã sửa redirect phiên cũ, dọn auth cục bộ khi verifier/exchange lỗi, bind origin
  vào OAuth state và che query trong log. Kết quả: 96 test backend, 42 subcheck
  browser và 9 subcheck API/Redis đạt; frontend 43 test/lint/typecheck/build đạt.
  Browser dùng Google double có nhãn, API chỉ kiểm start/cancel/replay/allowlist;
  các lượt tự động này không chứng nhận consent/login Google thật. Evidence trong các thư mục
  `20261025_google_backend_return_final`, `20261025_google_return_fix`,
  `20261025_google_return_live_api`, `20261025_google_frontend` cạnh chiến dịch.
  Ngày 25/10, người dùng xác nhận Google thật đăng nhập được tại
  `http://localhost:5173`; `OAUTH-01` đạt theo xác nhận người dùng, lưu tại
  `20261025_google_user_confirmation.json`. Sau đó người dùng xác nhận
  `127.0.0.1:5173` cũng đăng nhập được, lưu riêng trong
  `20261025_google_user_confirmation_127.json`; không thay đổi kết quả lịch sử
  hoặc tích các mục OAuth khác.

## Chưa đạt và việc tiếp theo

- **Quyền object Study (`SEC-02`, `ACL-12`, `MEDIA-15`, `STUDY-14`, S1):**
  API tạo artifact thủ công chấp nhận `meta.export_assets` từ client. Manifest
  giả trỏ tới key của user khác khiến download đọc được marker và delete xóa
  object đó, dù GET artifact của user khác trực tiếp trả 404. Chỉ thử bằng hai
  tài khoản và object tự tạo; đã dọn object marker, không đọc dữ liệu thật.
  Cần bảo vệ metadata nội bộ và kiểm namespace/owner ở object read/delete.
  **Chưa vá; không triển khai cho người dùng không tin cậy trước khi sửa và retest.**
- **Refresh phiên (`AUTH-07`, S2):** burst tám request có token hết hạn tạo hai
  lượt refresh thật; chỉ ba request thành công, năm request bị từ chối. Tái hiện
  trên hai tài khoản thử. Rotation/reload và logout khi refresh không hợp lệ vẫn
  đạt riêng. Cần đồng bộ thế hệ token khi xử lý các response 401 đến trễ.
- **Trạng thái lỗi đọc (`FE-02`, `OPSUI-01`, `OPSUI-02`, S2):** Dashboard,
  Analytics và Kho học liệu hiển thị rỗng/zero khi GET trả 503, không có thông báo
  unavailable/partial. Dashboard có ba hội thoại thật trước phép kiểm nhưng hiển
  thị zero khi lỗi đọc. Số liệu API trong điều kiện bình thường vẫn đúng.
- **Avatar (`ADMIN-06`, S2):** PNG header kèm dữ liệu không giải mã được vẫn
  được upload với HTTP 200 và cập nhật profile. Các ca rỗng, HTML, sai MIME, quá
  dung lượng và thiếu quyền bị chặn; ảnh hợp lệ đọc/xóa đúng. Chỉ đụng avatar
  tài khoản thử và đã xóa sau kiểm. Cần decode ảnh trước khi lưu.
- **State ghim hội thoại (`FE-05`, S2):** khi PUT pin trả HTTP 503, icon vẫn
  hiện đã ghim dù GET server xác nhận `is_pinned=false`; reload mới đồng bộ.
  Đã tái hiện ở `20261025_remaining_conversation_browser_v2/probe.json` và ảnh
  `labelled_pin_failure.png`. Giữ FAIL để sửa sau theo yêu cầu; không sửa runtime.
- **Graph enrichment PowerPoint:** ba lần bị LightRAG từ chối vì `content_hash`
  trùng nguồn đã có. Cần adapter quản lý identity/provenance và vòng đời nguồn
  dùng chung; không gán Enriched giả, thêm salt vào dữ kiện hay xóa graph của
  nguồn khác. Basic index, dữ liệu trích xuất và download vẫn đúng; job ERROR
  được giữ nguyên. Witness nằm trong `ingestion_graph_identity_review/review.json`.
- **Dependency:** scan Python lượt 3 còn 109 advisory record/11 package;
  chưa có scan mới chứng minh đã sạch. `SEC-12`, `GATE-E` vẫn FAIL.
- Chưa chạy đủ các extension, journey học qua browser, 16 task/media mới,
  fault/recovery và load/soak theo checklist. Không gọi các mục này là đã test.
- Các ca bảo mật OAuth còn lại, người chấm độc lập/chuyên gia và thực nghiệm đối sánh
  khóa đầy đủ vẫn cần evidence riêng. Replay và AI tự review không thay thế.

Workspace upload mới: **final-acceptance-20261025-ingestion**,
ID `3ba54067-7943-4367-ab25-b668fd14ff4b`; mở Kho học liệu trong workspace này
để xem 10 nguồn. Không sửa `.env`, không đổi ignore, không commit/push.
Full suite cũ và hồi quy sau sửa được ghi riêng; source/config/image và lệnh
chạy có trong thư mục evidence, không gọi chúng là một snapshot đồng nhất giả.

## Lượt tiếp tục kiểm, chưa sửa lỗi

`20261025_remaining_backend` chạy toàn bộ backend trên DB acceptance và Redis14.
`criterion_review_v2.json` ánh xạ assertion vào 236 mã còn mở: 12 mã đủ phạm vi
contract đạt, 224 mã chỉ kiểm một phần. Review đầu đã được thu hẹp ba mã:
router chống source đổi task chưa thay mọi kiểm quyền/tool; null chunk chưa
thay audit mọi omission; sparse/dense flags chưa thay graph/native-only. Giữ
review cũ, không trình unit test thành provider/browser hoặc benchmark thật.

Lượt này chốt thêm 18 PASS so với mốc 60, gồm 12 contract, baseline workspace,
fixture phân trang, quyền trace, exchange nonce/TTL, hội thoại và inbox. Mở khóa
`OAUTH-06` bằng kiểm control plane HTTP/Redis; không suy rộng sang consent,
restart/replica hoặc Google identity. Hai skip có lý do trong XML: dependency
đánh giá không có trong product image và live audio export chưa opt-in.

Lượt API đầu thiếu query `is_pinned/is_archived`; lượt OAuth đầu thiếu trường
response trong fixture; browser đầu đếm cả dòng note khi kiểm title. Đây là lỗi
harness, giữ nguyên thư mục và kiểm lại bằng lượt `_v2`, không tính là ba lỗi sản
phẩm. Lỗi rollback ghim vẫn tồn tại sau khi sửa harness nên giữ là defect thật.
API/worker không restart, `.env` không thay đổi; chưa chạy benchmark/model/video
mới, không xóa job ERROR hoặc dọn dữ liệu cá nhân.

## Kiểm tiếp tài nguyên và trạng thái lỗi

- `20261025_remaining_environment_v2` kiểm CPU/RAM/đĩa, FFmpeg/FFprobe,
  Tesseract Việt/Anh, model cache, worker/queue và embedding offline. Đủ bằng
  chứng inventory cho `ENV-03`, `ENV-07`; không coi scanner production đạt vì
  `MALWARE_SCAN_MODE=disabled` ở môi trường dev. Snapshot image/lock không chứa
  secret ở `20261025_remaining_environment_release`.
- `20261025_remaining_operations_v2` có 135 subcheck: tổng usage/provider/model/
  daily và UTC/+07 khớp fixture, workspace/feedback/admin ACL đạt. `OPSUI-05`
  đủ phạm vi; `ADMIN-06` FAIL. Admin thử được trả về USER, không để lại avatar.
- `20261025_remaining_frontend_resilience_v2` kiểm browser desktop có dữ liệu,
  lỗi đọc và hồi phục; kèm hai burst refresh thật. Không có lỗi JS hoặc request
  ghi ngoài allowlist. Năm assertion FAIL tương ứng bốn mã; không đổi chúng
  thành PASS chỉ vì reload khôi phục được giao diện.
- Lượt operations đầu dừng do harness mong DELETE trả 200 thay vì contract 204.
  Browser đầu nhận nhầm chữ “retry a quiz” là cảnh báo lỗi; lượt v2 sửa matcher
  và ánh xạ đúng `FE-02`. Giữ nguyên evidence cũ, không tính lỗi harness thành
  lỗi sản phẩm. Refresh race vẫn tái hiện sau sửa harness.

Tại mốc trước lượt Study, tăng 21 PASS so với mốc 60. Chín mã FAIL khi đó gồm dependency hai
mã, graph enrichment một mã và sáu mã UI/avatar/session; các mã có thể cùng
một nguyên nhân. Lỗi mới được giữ để sửa sau theo yêu cầu kiểm trước, không có
bản vá sản phẩm trong lượt này. Các mã còn mở không đồng nghĩa đều chưa có test,
nhưng cũng không được coi là đã nghiệm thu đủ từ tổng số test/subcheck.

## Kiểm tiếp Study, mật khẩu và admin

`20261025_study_lifecycle` có 95 subcheck; hai lỗi object cùng một nguyên nhân
S1 làm bốn mã nghiệm thu FAIL. Các đường create/progress/reload/text download,
lọc loại, owner/member/outsider/anonymous và bulk mixed-owner còn lại đạt. Quiz,
deck và artifact đều có nhãn fixture; native media chưa dựng phải trả 409.

`20261025_study_interactions_v2` đạt 85/85 subcheck, 28 lượt mở Học ngay trên
desktop EN/sáng và mobile VI/tối. FAQ ẩn đáp án trước khi mở, có ô trả lời và gợi
ý; đề thi có MCQ/tự luận, lưu cả hai câu và mở đáp án/rubric sau nộp. Quiz lưu
3/3 và flashcard lật/review/chuyển thẻ qua API thật. Chỉ đủ tích riêng
`TASK-FAQ-02`, `TASK-EXAM-02`; không tích toàn bộ generation hoặc đúng nội dung.

`20261025_study_progress_extra_v3` đạt 8/8: tick/save/reload kế hoạch và đề
cương, giữ focus trong modal khi Tab và tải hai file Markdown khớp SHA-256.
Chưa đủ đóng task persistence tổng vì notebook/version/phân quyền vẫn riêng;
`MEDIA-15` vẫn FAIL do lỗi object, dù hai file tải bình thường đúng.

`20261025_password_lifecycle` đạt 28/28. Đổi mật khẩu đúng thành công; sai mật
khẩu hiện tại, sai OTP và mật khẩu mới yếu không đổi hash/thu hồi phiên một phần.
Hai phiên cũ bị vô hiệu và mật khẩu mới đăng nhập được. OTP do service cấp với
`send_email=False`, không giả đã kiểm hộp thư. Google ID được seed có nhãn để
kiểm nhánh reset, không phải đăng nhập Google thật. Tích `AUTH-13`, `AUTH-14`;
giữ các mục email thật và logout hai browser chưa kiểm đủ.

`20261025_admin_browser_v6` đạt 8/8: hai chiều GET chậm giữ đúng user/workspace
cuối, Escape không submit, double-click thật chỉ có một PATCH lỗi và dialog cho
thử lại. Mobile được reload ở viewport mới. Tích `ADMIN-09`; kiểm một loại xác
nhận chưa thay toàn bộ mutation của trang. Role admin và tên hai user thử đã
khôi phục; không dùng admin thật cuối cùng.

`20261025_official_scorer` bổ sung word2number 1.1 dưới `/tmp` của container thử,
chạy đúng test adapter MultiModalQA từng skip: 1 passed, không còn skip ở test
này. Kết hợp test gold/refusal/denominator đã đạt trước đó để tích `STAT-01`.
Không sửa product dependency hoặc cộng phép kiểm này thành benchmark mới.

Các lỗi harness đã giữ riêng: kiểm heading đề thi phân biệt hoa/thường; admin
response là object có `workspaces`, chờ row/dialog animation và dùng double-click
browser thật thay vì gọi `.click()` hai lần trong cùng một evaluate. Lượt tải
đầu chặn nhầm POST export Markdown, sau đó giả định sai tên file; lượt v3 kiểm
file thực browser tải. Không coi các lỗi harness này là lỗi sản phẩm.

So với đầu lượt này, thêm **6 PASS**, từ 81 lên 87. Tăng từ 9 lên **13 mã FAIL**
do một lỗi object S1 ảnh hưởng bốn tiêu chí, không phải bốn lỗ hổng độc lập.
Không chạy lại những mục đã đạt ngoài phạm vi harness cần kiểm lại; không sửa
runtime/`.env`, không restart Docker hoặc sinh benchmark/model/media mới.
