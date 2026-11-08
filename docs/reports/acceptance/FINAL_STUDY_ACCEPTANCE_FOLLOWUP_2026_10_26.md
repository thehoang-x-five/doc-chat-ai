# Kiểm tra tiếp và sửa Study ngày 26/10/2026

## Phạm vi

Giữ nguyên checklist 644 mã. Không đổi tổng test/subcheck thành số mã nghiệm thu,
không xóa job lỗi, không sửa `.env`. Chỉ retry những tác vụ lỗi trên phiên bản mới.

## Bằng chứng trước sửa

- Backend toàn bộ: **1701 đạt, 2 skip**, 566,04 giây; snapshot ổn định
  `f42d38352961fc05d71553fd3d5562df48d7c6e452e9542b9605d03dd7757350`.
  Receipt: `20261026_all_pending_backend_v1`.
- API: pagination 60, operations 135, personal 77, Agent scope 54 và upload
  boundary 52 subcheck đạt. Kiểm lifecycle chạy riêng có pacing đạt **98/98**.
  Lượt batch ban đầu bị giới hạn tạo tài khoản HTTP 429 được giữ lại; harness
  tôn trọng Retry-After, không xóa bộ đếm hoặc nới rate limit.
- Browser: **32/32** kiểm lỗi tải/reload ở Memory, AI Config, Transformations và
  Settings trên desktop EN/light và mobile VI/dark. Đây không phải mọi nút/state.
- Sinh mới 16 tác vụ, tuần tự trên PDF CS229: **11 DONE, 5 ERROR**. Receipt
  `20261026_all_tasks_live_v1.json` giữ nguyên, không thay kết quả cũ bằng kết quả retry.
- Flashcard bị chặn bởi điểm overlap thấp nhưng ORM không có artifact_type nên
  chưa chạy kiểm chứng nguồn gốc. So sánh nguồn bị gửi sai đầu vào chỉ một file;
  backend cũng thiếu điều kiện tối thiểu hai nguồn.
- Podcast và kế hoạch bị chặn cấu trúc. Diagnostic mới lưu một podcast có lời
  thoại và một kế hoạch **bị cắt giữa ngày 1**, không gọi chúng là output đạt.
  Receipt `20261026_study_format_diagnostic_v1.json`.
- Video qua gate nội dung nhưng chưa tạo ảnh nào: planner thiếu ID trong
  storyboard 15 shot. Lỗi chưa tới bước model ảnh, không quy thành thiếu quota.

## Sửa mã

- Flashcard: original-source-review v7 kiểm từng cặp front/back; giữ nguyên
  gate số liệu và từ chối khẳng định không có bằng chứng.
- Comparison: ít nhất hai ID khác nhau và có chunk đọc được; từ chối trước
  tạo Job/gọi AI. Lấy chunk cân bằng giữa các nguồn. Runner dùng nguồn thứ hai
  riêng cho comparison và trả exit code lỗi nếu còn tác vụ chưa đạt.
- Chuẩn hóa NFC, label Markdown tương đương và heading ngày bold; giữ lời thoại
  xuống dòng. Không tự dựng hai vai từ các đoạn văn thông thường.
- Gemini non-lite: bounded request <=8192 output token có thinking budget
  tường minh; không tăng maxOutputTokens của caller.
- Storyboard v9: tối đa năm shot/request, 5000 output token, một correction mỗi
  batch. Kiểm đủ toàn bộ ID và trùng mô tả xuyên batch trước khi lưu atomically.

## Điều kiện chốt

### Bản vá tiếp theo

- Bản v6: **336/336** kiểm Study/router trên snapshot cố định; image khớp 369
  file, deploy qua guard xác nhận job/Agent/sáu worker rảnh. Full backend sau đó
  **1723 đạt, 2 skip**, 622,50 giây, source trước/sau trùng.
- Live retry v2: flashcard và podcast DONE, reload đúng kết quả. Flashcard có
  ba cặp được verifier gắn nguyên văn nguồn, không chỉ chấp nhận overlap.
  So sánh và kế hoạch vẫn ERROR; video vẫn chưa có ảnh. Receipt giữ nguyên.
- Browser mở 11 output đã sinh trên desktop/mobile: **44/44** kiểm modal đạt;
  đây không phải mọi control/export hoặc đánh giá độc lập nội dung.
- Comparison admission: **4/4** kiểm HTTP/DB đạt; một nguồn/ID lặp trả 422,
  không có Job, hai nguồn giữ đúng snapshot không thêm nguồn thứ ba. Job
  comparison vẫn ERROR do chất lượng; không lấy admission PASS thay generation.
- Kế hoạch bị chặn bởi source_review_budget do quá 120 dòng: v8 gom toàn ngày,
  giữ nội dung và số liệu, không tăng ngân sách ký tự. Bảng comparison v13
  chuyển sang JSON kiểm đủ hàng/cột rồi server dựng Markdown.
- Storyboard lỗi có actual model `gemini-3.1-flash-image` vì chuỗi render trong
  JSON bị hiểu là image intent. Sửa bọc JSON nội bộ bằng Study text envelope.
  Chưa dùng kết quả unit để tuyên bố model ảnh/video chạy thành công.

Lượt Study đầu đạt 285 test nhưng source còn thay đổi trong lúc chạy, nên không
dùng làm bằng chứng snapshot cuối. Lượt cố định, deployment và retry live phải có
receipt riêng. Video/podcast chỉ được chốt export sau tải và decode media thật,
không dùng trạng thái script DONE thay kiểm MP3/MP4.

Chưa xác nhận 644/644. Bằng chứng người chấm độc lập, benchmark chính thức,
scanner production và soak/load không thể thay bằng các test phía trên.

## Tiếp tục ngày 27/10

- Snapshot backend sau sửa Study v7: **1733 đạt, 2 skip**, 659,43 giây;
  `20261026_all_backend_final_study_v2`. Không gọi đây là kiểm đầy đủ các flow live.
- Retry riêng comparison và kế hoạch đã DONE, reload được output. Browser kiểm
  kế hoạch sinh thật trên desktop/mobile đạt **13/13**: tick đúng dòng, phần trăm
  chỉ tính hoạt động, lưu API và reload giữ nguyên. Receipt:
  `20261027_plan_activity_progress_v2`. Đáp án tham khảo không là checkbox.
- Podcast sinh mới đã xuất MP3 thật: 2.241.957 byte, 299,976 giây, giải mã FFmpeg
  được và âm lượng trung bình -18,8 dB; **7/7** kiểm đạt. Receipt
  `20261026_podcast_export_v2/evidence.json`. Không thay bằng kiểm giọng tự nhiên
  hoặc mọi nút playback trong browser.
- Video vẫn giữ ERROR sau retry do ảnh chứa chữ, chưa có MP4 mới được xác nhận.
  Diagnostic dùng native image edit xóa chữ trên chính ảnh lỗi đã qua OCR; bản
  sửa giữ hash ảnh lỗi và kiểm lại cùng gate, không biến OCR fail thành PASS giả.
  Hồi quy riêng bản sửa này đạt **348/348**, snapshot ổn định.
- Audit image trước triển khai ngày 27/10 phát hiện ba module đã xóa khỏi source
  còn tồn tại trong image cũ. Dừng triển khai, giữ receipt
  `20261027_image_source_audit_v8`; cần đóng gói và kiểm lại source hiện hành.

### Lỗi bổ sung và bản sửa 27/10

- Lưu sổ tay: test hai session DB tái hiện lưu trùng trên cả artifact/quiz/deck
  (3 fail, 354 pass). Bản sửa khóa hàng và refresh metadata; note và saved marker
  commit cùng nhau, progress cũng khóa khi merge metadata. Sau sửa **357/357**
  test Study đạt; API live **12/12**, bốn request chỉ có một note. Không coi queue
  enrichment sau commit là đã enrichment xong.
- Full backend bản v9: **1744 đạt, 2 skip**, 764,08 giây, source trước/sau trùng.
  Receipt `20261027_all_backend_study_final_v1`; 245 mã có mapping test, không phải
  245 mục được nghiệm thu. Checklist hiện tại **104/644 PASS**.
- Backend sau khởi động bị treo nhiều phút: stack trace chỉ ra LightRAG khởi tạo
  tokenizer gọi `requests.get` không timeout ngay trên main event loop. Không phải
  lỗi DB lock hay bằng chứng model hết quota. Đã bổ sung BPE cl100k/o200k offline
  khớp SHA-256 upstream và seed cache atomically; LightRAG prewarm chạy phần seed
  trên thread. Kiểm image với `--network none` tải hai tokenizer và encode/decode
  thành công trong 3,15 giây. Cần kiểm hồi quy và health sau deploy riêng.
- Job mới `ba955c46-937d-4525-9f9a-7502c8492793` ERROR 0/15 do nhãn storyboard
  không khớp nguồn, chưa tới model ảnh. Probe polling bị timeout vì backend treo;
  receipt generation ban đầu còn QUEUED không được dùng thay trạng thái DB ERROR.
  Storyboard v10 chuyển sang `label_ids` từ cụm nguyên văn server cung cấp, giữ
  gate extractive và một correction/batch. Không tự nhận rằng sửa này đã xuất MP4.

- Sau sửa offline/storyboard: **435/435** kiểm liên quan đạt, source ổn định;
  `20261027_offline_storyboard_fix_v1`. Image v10 khớp **369 file app/test**,
  hai file BPE có hash upstream đúng và encode/decode được khi Docker tắt mạng.
  Deploy qua guard xác nhận mọi job/Agent/sáu worker rảnh. Đây chưa phải full
  backend mới hoặc media export; mỗi phần có receipt riêng.

- Full backend sau tokenizer offline: **1759 đạt, 2 skip**, 672,61 giây;
  `20261027_all_backend_offline_final_v2`, source trước/sau trùng. Health v10
  **15/15** mẫu trong khoảng 45 giây đạt, 6-71 ms; Graph prewarm hoàn tất.
  Đây không phải soak/load hoặc chứng minh SLO generation.
- Retry video v5 vẫn ERROR 0/15: planner thiếu ID; diagnostic riêng còn cho thấy
  comparison trả ba nhãn thay vì hai. Bản sửa tiếp chỉ correction shot sai/thiếu,
  giữ shot hợp lệ trong RAM rồi kiểm lại toàn batch; không tự đổi layout hoặc
  bỏ kiểm nguồn. Receipt lỗi giữ nguyên, chưa có MP4 mới.

- Hồi quy correction lượt đầu có một FAIL fixture: khi request chỉ còn một shot,
  fixture loại ID rồi echo chính ID ấy trở lại, nên không còn mô phỏng thiếu ID.
  Sửa fixture để trường hợp thiếu kéo dài thực sự giữ response rỗng. Lượt sau
  **437/437 đạt**, source ổn định (`20261027_storyboard_focused_repair_v2`). Không
  xóa lượt lỗi trước đó. Bản v12 chỉ được deploy qua guard idle và hash image.

- Full backend bản v12: **1761 đạt, 2 skip**, source trước/sau trùng
  `38023aa3bd1f5116f91fde004c2fdd3d11975968d63ca2c6ac8f2ee60eebc125`;
  `20261027_all_backend_storyboard_final_v3`. Hai skip không được tính đạt.
  Health sau deploy đạt **15/15** mẫu, đây chưa phải soak/load.
- Lượt video mới `d806acd3-595e-470e-9fef-dc3c75bd355f` ERROR do mô tả
  storyboard không hợp lệ. Chẩn đoán riêng dựng đủ 15 shot qua cùng validator,
  nhưng retry công khai tiếp theo vẫn ERROR **0/15 ảnh**: ảnh gốc và bản native
  edit đều không qua OCR. Không quy lỗi này thành quota hoặc gọi storyboard
  thành video hoàn tất. Receipt `20261027_native_lesson_live_v6.json`,
  `20261027_storyboard_diagnostic_v12.json`, `20261027_native_lesson_retry_v7.json`.
- Download API trên **12 loại output văn bản sinh thật** đạt: bytes UTF-8 khớp
  nội dung đã lưu, tên Markdown và MIME đúng; receipt
  `20261027_generated_text_downloads_v1.json`. Đây không thay kiểm notebook,
  mọi nút browser hoặc đánh giá nội dung độc lập. Checklist vẫn **104/644 PASS**.

## Tiếp tục ngày 28/10

- Bổ sung kiểm trên chính kế hoạch/đề cương đã sinh: **15/15** API kiểm tiến độ,
  nguyên văn sổ tay, retry không trùng và download. Viewer cùng kho, người ngoài,
  ẩn danh không ghi được tiến độ/sổ tay; gỡ thành viên thử và khôi phục tiến độ.
  `20261027_generated_planning_persistence_v1/api.json` kết hợp browser đủ chốt
  `TASK-PLAN-04`. Đề cương thật có thêm **11/11** kiểm browser desktop/mobile,
  đủ chốt `TASK-OUTLINE-04`. Checklist tăng **104 lên 106/644 PASS**.
- Xem screenshot phát hiện bullet đề cương hiện LaTeX thô. Sửa dùng
  `inlineMarkdown`/KaTeX sẵn có, không thay nội dung. Lượt browser sau sửa
  **15/15** kiểm, công thức hiện đúng và không tràn list trên desktop/mobile;
  `20261028_generated_outline_math_v2`. Frontend test/lint/TypeScript/build đều
  đạt, source trước/sau trùng (`20261028_outline_math_frontend_v1`).
- Planner trước đây chấp nhận mô tả yêu cầu vẽ bảng có nhãn/công thức dù chưa
  chỉ định chữ cụ thể, mâu thuẫn với raw-art policy. Lượt test đầu thiếu
  shot_counts là lỗi fixture, giữ nguyên receipt. Sau sửa fixture, tái hiện đúng
  **4 FAIL, 437 PASS** do validator không từ chối các mô tả này;
  `20261028_storyboard_written_surfaces_before_v2`.
- Storyboard v11 chặn các chỉ dẫn vẽ chữ trong description/composition, lỗi
  chỉ rõ shot/trường để correction đúng chỗ. Giữ một correction/batch, 5000
  output token và cùng gate OCR; không xóa hoặc viết lại chữ nguồn. Hồi quy
  sau sửa **441/441 PASS**, source ổn định
  `e8121668ca55c5b2e12dda9642c570a15b1082e5fd54f85a4ca31dd114303b3f`;
  `20261028_storyboard_written_surfaces_fix_v1`.
- Image v13 khớp **369/369** file app/test. Sơ đồ nguồn và bản xuất báo cáo đã
  đồng bộ; **71 sơ đồ** qua kiểm render. Các số này không được tính thành mục
  nghiệm thu mới. Video vẫn FAIL cho tới khi có generation/export thực tế đạt.

- Job video v8 dừng trước model ảnh: bản dịch nguồn thay số liệu. Lượt hồi quy
  trước sửa cơ chế thử lại tái hiện **5 FAIL, 10 PASS**;
  `20261028_translation_numeric_before_v1`. Sửa để chỉ dịch lại đoạn sai một lần
  với marker duy nhất cho từng literal số; thiếu/trùng marker hoặc thêm số vẫn
  bị chặn, không nới kiểm chứng nguồn. Ghi method và provider/model thực trong
  metadata. Sau sửa **15/15** test tập trung đạt.
- Chẩn đoán provider thật trên bản sao học liệu đạt bảy đoạn; batch đầu bị cắt
  nên dùng bảy lượt dịch riêng, ba đoạn sai số được sửa đúng bằng marker. Tổng
  **11 call**, không giấu chi phí/latency của fallback. Source ổn định; không
  ghi artifact/đổi trạng thái job, chưa kiểm nguồn ngữ nghĩa toàn video;
  `20261028_translation_numeric_live_v1.json`.
- Hồi quy Study sau sửa dịch **446/446 PASS**, source ổn định
  `15eea3dc57b19d0c65ec49969d3653c1e94640519a5de11b2a7cf2fdb54ca6ba`;
  `20261028_study_translation_final_v1`. Không gọi test double/diagnostic là
  full generation hoặc MP4 thật. Image v14 đã khớp **369/369** file app/test.

- Retry v9 qua bước dịch nhưng vẫn bị original-source review chặn; sự kiện cuối
  cho thấy fallback đưa OCR trục số vào lời dẫn rồi thêm câu cho đủ từ. Không
  giảm gate hoặc đổi ERROR thành DONE. Kiểm thêm đề cương sinh cũ phát hiện chỉ
  **3 chủ đề**, trong khi prompt yêu cầu **5-10**;
  `20261028_generated_outline_completeness_v3` giữ nguyên FAIL.
- Hai lỗi được tái hiện trong hồi quy **4 FAIL, 27 PASS**. Bản sửa dùng heuristic
  `narrative-prose:v1` chọn phần có thể đọc cho fallback, giữ nguyên toàn bộ chunk
  nguồn và ghi danh sách loại khỏi lời dẫn. Không đủ 560 từ thì từ chối. Đề cương
  được kiểm khoảng số chủ đề rõ trong prompt lưu; trường hợp vượt khoảng cũng
  fail, không chỉ cảnh báo. Hồi quy tập trung sau sửa **31/31 PASS**.
- Chẩn đoán provider thật sau lọc lấy đủ bảy đoạn trong **một call** trên bản sao,
  bảy chunk không dùng làm lời dẫn vẫn còn trong nguồn. Receipt
  `20261028_narration_prose_live_v2.json`. Đây không phải benchmark tốc độ hoặc
  kiểm chứng ngữ nghĩa toàn bộ; số call không so sánh công bằng hai model.
- Hồi quy rộng sau hai sửa cuối **453/453 PASS**, source trước/sau trùng
  `dde43287069382c7b0211e48cf6ba9a01117ef986a9413774f888b5f51f951d0`;
  `20261028_study_prose_outline_final_v1`. Image v15 khớp **369/369** file app/test.
  Flow PUML chi tiết và bản xuất báo cáo đồng bộ, **71 sơ đồ** đạt kiểm render,
  chữ nhỏ nhất 8,02 pt trên A4. Không tính các số test/sơ đồ thành mục nghiệm thu.

## Tiếp tục ngày 30/10

- Docker Desktop chưa chạy khi bắt đầu; khởi động lại, không xóa dữ liệu hoặc
  sửa `.env`. Chẩn đoán storyboard trên bản sao không ghi plan/trạng thái job:
  `20261030_storyboard_readonly_diagnosis_v1.json` lỗi harness trước provider,
  giữ nguyên; v2 có sáu call thật và bị chặn yêu cầu vẽ công thức.
- Storyboard v12 gửi lại đúng các shot bị từ chối như dữ liệu không tin cậy và
  chỉ rõ cụm từ gây lỗi. Chẩn đoán v3 đủ 15 shot trong năm call, không lưu plan;
  không so sánh số call này như benchmark hoặc dùng để báo video đã xong.
- Hồi quy `20261030_storyboard_correction_context_v1`: **454/454 PASS**, source
  trước/sau `b91d45a8cd46e4455060fa4d866cd5db7311f05a75a667d8cfba17460ac8cd99`.
  Image v16b khớp **369/369 file app/test**; guard không có job/Agent/worker bận;
  kiểm CPU-only, pip check và tokenizer offline đạt. Health **15/15** mẫu,
  không thay cho soak/load hoặc SLO. Audit dependency vẫn chưa sạch.
- Retry công khai video `20261030_native_lesson_retry_v11.json` giữ nguyên job
  và giới hạn hai attempt; vẫn ERROR 0/15, lần này do số nhãn không khớp layout.
  Bản sửa v13 dùng ví dụ JSON focus/một nhãn hợp lệ, lỗi chỉ rõ shot/layout/
  số nhãn; không tự sửa layout. Hồi quy tập trung
  `20261030_storyboard_cardinality_v2`: **102 PASS, 55 deselected**, source ổn
  định `ec46d68b973a8a099c390dd388e98a6e0273479f4136ee32826a35ce40569c8b`.
- Đề cương retry `20261030_outline_retry_v5.json` DONE và đọc lại đúng output
  `da19df92-7de5-435a-9dc2-dbb002837119`. Browser desktop/mobile
  `20261030_generated_outline_completeness_v5` **18/18 PASS**; xem screenshot
  xác nhận bullet/toán đọc được, đủ chủ đề và mở được nội dung cuối. Tiến độ
  thử được khôi phục. Đủ chốt riêng `TASK-OUTLINE-01`: **107/644 PASS**,
  còn **3 FAIL, 7 BLOCKED, 527 NOT_RUN**, trong đó 282 có kiểm một phần.
- Image v17 giữ gate OCR và layout; kiểm khớp 369 file, deploy idle, health
  15/15 mẫu. Video mới `20261030_native_lesson_live_v12.json` vẫn ERROR trước
  ảnh: fallback dịch trả đoạn ngắn/sai ngôn ngữ, không dùng lỗi này để kết luận
  bản sửa layout đã qua ảnh. Không xóa hoặc sửa lại attempt của job cũ.
- Bổ sung bốn regression cho đoạn dịch có JSON hợp lệ nhưng sai độ dài/ngôn ngữ:
  trước sửa **4 FAIL, 31 PASS** (`20261030_translation_contract_before_v1`).
  Một correction chung mỗi đoạn nay xử lý cả độ dài/ngôn ngữ/số, không sửa lại
  các đoạn đã đạt và không thêm vòng retry theo từng lỗi. Sửa vẫn sai thì từ chối,
  không padding lời dẫn. Metadata `passage-contract:v1` ghi reason/provider/model.
  Sau sửa **35 PASS, 87 deselected**, source trước/sau trùng
  `da14abc4b17917803112447447838f4293612d05753a654186545288fb8f7b0a`;
  `20261030_translation_contract_after_v2`. Đây không phải full backend hoặc MP4.
- Retry video v13 đã qua dịch/quality/storyboard, tạo **3/15 ảnh** thật rồi ERROR
  vì raw art của shot tiếp theo không qua OCR, kể cả correction. Job đã dùng hai
  attempt; giữ trạng thái và checkpoint `9efd94c6-7a14-4bc6-a2f6-e9a4f70ad4d0`,
  không reset attempt để chạy lại. Chưa có MP4 mới.
- Rà chính lời dẫn đã lưu phát hiện chia shot theo số từ cắt qua câu và công
  thức. Test trước sửa **5 FAIL, 109 PASS**; sau sửa ưu tiên ranh giới câu/mệnh
  đề, giữ số shot/từng từ, **114 PASS, 54 deselected**.
  `20261030_shot_boundaries_before_v1`, `20261030_shot_boundaries_after_v2`.
  `sentence-boundaries:v1` tham gia revision để không tái dùng storyboard cũ.
- Kiểm chỉ đọc trên artifact thật đạt **8/8** về số đoạn/từ/thứ tự và metadata
  không đổi (`20261030_lesson_shot_boundaries_live_v1.json`). Kiểm này cũng lộ
  fallback lấy cứng 80 từ làm cảnh kết thúc giữa công thức và cảnh sau bắt đầu
  bằng phần còn lại. Không coi việc chia shot đã sửa là đã sửa cả lỗi này.
- Hai regression fallback tái hiện **2 FAIL, 35 PASS**; bản sửa ghép bảy đoạn
  từ câu nguồn hoàn chỉnh, mỗi đoạn >=80 từ, trong cùng 22000 ký tự nguồn.
  Không nối đuôi chunk thiếu câu hoặc tự bù công thức; ghi reason và giữ nguyên
  bằng chứng. Sau sửa **37 PASS, 87 deselected**:
  `20261030_fallback_sentence_before_v1`, `20261030_fallback_sentence_after_v2`.
- Chẩn đoán dịch mới trên bản sao dùng **7 call**: một batch và sáu sửa số,
  đủ bảy đoạn qua kiểm độ dài/ngôn ngữ/literal số, source ổn định;
  `20261030_complete_sentence_translation_live_v1.json`. Chưa qua original-source
  review đầy đủ, chưa sinh ảnh hoặc MP4; không gọi đây là hiệu quả nghiên cứu.
- UI đề cương trên cùng output sinh thật kiểm thêm bullet/nhãn không lặp hoặc
  còn Markdown thô; **20/20 browser PASS** desktop/mobile, tiến độ được khôi phục.
  Receipt `20261030_generated_outline_presentation_v6` đủ chốt
  `TASK-OUTLINE-03`. Tổng **108 PASS, 3 FAIL, 7 BLOCKED, 526 NOT_RUN / 644**;
  trong số chưa đạt có 281 mã đã kiểm một phần.
- Hồi quy Study toàn bộ nhóm liên quan sau hai sửa cuối: **472/472 PASS**,
  237,63 giây; `20261030_study_sentence_final_v3`, source trước/sau
  `cd4e8ab90d6ec00c4a3433be4eac69a265acba03a8199d23ab1aa69b169c222b`.
  Image v19 khớp **370/370 file app/test**; đây không phải full backend hoặc
  full video. Bản dịch/shot mới không tự sửa lỗi model ảnh hay kết luận đã có MP4.
- Lượt video mới v14 giữ source cố định, tự chạy từ đầu đã qua fallback/dịch/
  review/storyboard nhưng ERROR ở **2/15 ảnh** do OCR; receipt
  `20261030_native_lesson_live_v14.json`. Sau khi job dừng, diagnostic riêng
  `20261030_failed_image_diagnosis_v1.json` dựng thêm một shot bằng native edit.
  Đây là hỗ trợ kiểm lỗi sau thất bại, không phải lần tạo video tự chủ thành công.
- Xem hai ảnh thật cho thấy bản edit qua OCR nhưng xóa một đoạn đường cong.
  Đã thêm `lesson-reference-fidelity:v1` so với chính ảnh đầu vào: sai khác RGB
  chuẩn hóa <=0,08 và khoảng cách hash bố cục <=0,12. Cả hai phải đạt trước upload;
  đây là proxy ngoại hình bảo thủ, không phải đánh giá ngữ nghĩa hoặc độ chính xác
  nghiên cứu. Kiểm chỉ đọc trên cặp ảnh lỗi trả RGB **0,098353**, nên bị chặn;
  không gọi provider hoặc sửa metadata: `20261030_reference_fidelity_real_pair_v1.json`.
- Regression native edit trước sửa **1 FAIL, 6 PASS**; sau sửa **15 PASS** trong
  bộ lọc (`20261030_native_edit_fidelity_before_v1`,
  `20261030_native_edit_fidelity_after_v2`). Policy ảnh `lesson-image-text:v3`
  dùng chung điều kiện cho reuse, tính số ảnh sẵn sàng và export. Ảnh cũ vẫn giữ,
  nhưng không được tính đạt policy mới chỉ vì trước đây đã qua OCR.
- Bộ Study v4 có **473 PASS, 8 FAIL**: fixture đồng thời chưa gắn metadata policy
  nhưng vẫn kỳ vọng tính sẵn sàng. Sửa fixture kiểm race sang ảnh đã kiểm chứng,
  bổ sung hai ca âm tính giữ nguyên ảnh cũ nhưng không tính sẵn sàng; không hạ gate.
- Kiểm thêm cache tái hiện MP4 `v2` vẫn báo sẵn sàng: **1 FAIL, 58 PASS**,
  `20261030_video_cache_before_v1`. Nâng cache export lên `lesson-mp4:v3` để
  status không báo ready và download trả 409 cho bản cũ; cần tạo lại ảnh/export
  hợp lệ, không xóa receipt hay đổi trạng thái job lỗi để làm đẹp số liệu.
- Sau sửa cache và fixture, nhóm Study liên quan đạt **485/485 PASS**, 200,69
  giây: `20261030_study_fidelity_final_v5`. Source app/test trước/sau trùng
  `ff02296645a166041eb0bf0e02d4691564ec73fe50aa5606ab27e00fa2d0b30a`;
  image ứng viên v21 khớp **370/370 file**. Không tính 485 test thành 485 tiêu chí.
  Bộ kiểm tài liệu đạt **14/14**, đối chiếu contract không lệch; còn PDF gốc
  `docs/research/52300082_52300065_52300038.pdf` thiếu trong worktree. Giữ cảnh
  báo/link và manifest, không tự khôi phục tài liệu đã bị xóa. **71 sơ đồ** render/
  kiểm đạt, chữ nhỏ nhất 8,02 pt A4; đây không phải kiểm chứng runtime mới.
- Image v21 đã triển khai sau idle guard (job/Agent/worker active/reserved/
  scheduled đều 0), pip check, CPU-only và tokenizer offline đạt. Backend và sáu
  worker cùng image; **15/15** mẫu health đạt (`20261030_study_release_v21`,
  `20261030_startup_health_v21`), không thay cho soak/SLO hoặc audit dependency sạch.
- Public retry `20261030_native_lesson_retry_v15.json` vẫn ERROR, **1/15 ảnh đạt
  policy v3**; bản mới không tính lại hai ảnh v2 cũ là đạt. Checkpoint ghi shot
  0:1 bị OCR loại sau correction. Job đủ **2/2 attempt**, giữ nguyên ERROR và
  lịch sử; không reset để chạy thêm hoặc gọi đây là MP4 thành công. Chưa có MP4
  mới; tổng nghiệm thu vẫn **108 PASS, 3 FAIL, 7 BLOCKED, 526 NOT_RUN / 644**.

## Tiếp tục ngày 31/10

- Hồi quy toàn backend trên snapshot v21: **1.809 PASS, 2 skip**, 456,72 giây,
  source app/test ổn định `ff02296645a166041eb0bf0e02d4691564ec73fe50aa5606ab27e00fa2d0b30a`;
  `20261030_backend_fidelity_release_v1`. Hai skip là adapter scorer thiếu
  `word2number` trong dependency sản phẩm và podcast live cần opt-in. Không gộp
  chúng vào PASS; đây chưa phải test 644 flow hoặc lượt benchmark mới.
- Rà checkpoint phát hiện mô tả `y equals zero` lọt validator vì viết bằng lời.
  Bốn ca trước sửa đều tái hiện: **4 FAIL, 114 PASS, 63 deselected**,
  `20261031_verbal_formula_before_v1`. Storyboard v14 chặn biểu thức biến/equals
  trước model ảnh, đổi ví dụ gợi ý từ data sheet sang thẻ trống. Không đổi nguồn,
  công thức renderer hoặc gate OCR; không khẳng định đây là nguyên nhân của shot
  0:1 bị OCR loại ở lượt v15.
- Sau sửa, **257/257 test media contract đạt**, ba test encode MP4 tổng hợp chậm
  được deselect, không gọi là đã chạy lại; chúng đã có kết quả trong full suite
  ngay trước sửa planner. Receipt `20261031_media_contracts_after_v2`, source
  app/test ổn định `45e88fdb0a661bf82f49a76cf46f1daab7935c794c34cc5f1f4e1af729a3920e`.
  Bộ 1.809 test phía trên là snapshot trước sửa hẹp này, không phải full suite
  của v14. Chưa chạy thêm video trả phí sau khi job v15 hết hai attempt.
- Probe chỉ đọc trên hai MP4 v2 thuộc tài khoản thử đạt **10/10**:
  `20261031_video_cache_live_v1.json`. API báo cần tạo lại, download trả 409,
  object và metadata giữ nguyên. Đây là kiểm cache cũ, không phải MP4 mới đạt.
- Image v22 khớp **370/370 app/test file** và đã triển khai sau idle guard; pip
  check, CPU-only và tokenizer offline đạt. Sáu worker/backend dùng chung image.
  Health **15/15** mẫu (`20261031_study_release_v22`, `20261031_startup_health_v22`)
  không thay cho soak/SLO; dependency audit vẫn chưa sạch.
- Probe lặp trên v22 `20261031_video_cache_live_v2.json` **10/10 đạt**. Kết hợp
  assertion actual-service của cache invalidation/regeneration và concurrent
  winner trong bộ 257 test (provider/storage/transaction doubles có nhãn), đủ
  chốt `MEDIA-11`. Tổng **109 PASS, 3 FAIL, 7 BLOCKED, 525 NOT_RUN / 644**,
  trong đó 280 mã chưa đạt có evidence kiểm một phần. Không dùng cache gate để
  tích video generation, ngữ nghĩa hình ảnh hoặc xuất MP4 mới.
- Adapter scorer đã chạy riêng với `word2number==1.1` chỉ trong container test:
  **1/1 PASS**, `20261031_official_scorer_followup_v1`. Không sửa dependency sản
  phẩm, không đổi số skip của full suite đã lưu, không gọi đây là benchmark mới.

### Nhóm Cài đặt, điều hướng và chặn video đầu vào

- Sửa `authStore.reloadUser` để chỉ request mới nhất của đúng user/token được
  lưu profile; response lỗi/cũ sau đổi user hoặc logout bị bỏ qua. Settings xóa
  panel cũ và password/OTP khi đổi user, giữ draft của user hiện tại khi refresh.
  Health có timeout tám giây và chỉ thể hiện kết nối API, không chứng nhận AI ready.
- Browser/API **25/25 PASS**: `20261031_settings_after_v12/probe.json`, source
  trước/sau trùng. Kiểm ngày tham gia thật, lỗi một panel/retry, draft, race đổi
  user/logout, hai request cùng user đảo thứ tự, theme/locale và link. Đã xem ảnh desktop/mobile và user chuyển đổi.
  Các mock lỗi/delay có nhãn; không gửi email hoặc gọi provider.
- Browser route **52/52 PASS**: `20261031_routes_live_v2/probe.json`. Mở trực tiếp
  và refresh mọi route tĩnh của `App.tsx`, kiểm user/admin/anonymous, auth gate và
  404. Role admin thử đã khôi phục. HTTP 304 chỉ được chấp nhận kèm DOM đúng.
  Không coi đây là kiểm mọi state của các trang hoặc reverse proxy production.
- Probe chặn video dùng chín multipart request thật và browser chọn file giả lập;
  API trả 415, picker không nhận video, không POST từ UI và không tăng document,
  version, job hoặc object. Qua ảnh còn phát hiện toast tổng kết lặp lỗi từng file
  và chữ tiếng Anh cố định; đã bỏ toast thừa, file rỗng dùng bản dịch hiện có.
  Sau sửa **40/40 PASS**, `20261031_disabled_video_v3/probe.json`, gồm thông báo
  đơn và file rỗng VI/EN; lượt trước sửa 29 kiểm boundary vẫn được giữ riêng.
- Frontend cuối đạt **43/43 test**, ESLint, typecheck và production build;
  `20261031_settings_frontend_final_v1/receipt.json`, source trước/sau trùng.
  Gate nghiệm thu có **9 test** âm/dương riêng; không tích nếu receipt thiếu/lỗi,
  source cũ, cleanup admin thất bại, upload tạo dữ liệu rác hoặc build không đạt.
  Bộ kiểm tài liệu đạt **14/14**, sơ đồ **71/71**, không lệch contract/evidence.
  Kiểm link vẫn báo PDF gốc `docs/research/52300082_52300065_52300038.pdf` bị thiếu;
  không tự phục hồi file đã xóa hoặc bỏ cảnh báo để làm kết quả xanh.
- Giữ nguyên các lượt harness lỗi: thiếu CORS, import một bản store Vite khác,
  giả định 304 là lỗi và sai đường dẫn file trong probe. Không tính các lỗi harness
  này thành lỗi sản phẩm hoặc xóa receipt cũ. Lượt Settings cuối dùng đúng module
  đang mount; không coi nó chứng minh toàn bộ cache ứng dụng đã cách ly user.
- Chỉ tích sáu mã `OPSUI-10..13`, `FE-01`, `UPLOAD-11`. Tổng hiện tại **115 PASS,
  3 FAIL, 7 BLOCKED, 519 NOT_RUN / 644**, trong đó 278 mã NOT_RUN đã kiểm một phần.
  Không có backend deploy/restart, sửa `.env` hoặc xóa job/evidence trong nhóm này.

### Tiếp nối bản tổng hợp giữa kỳ

- Đã đưa đủ 49 mã E/P/R/D/A vào ma trận phát hiện→công việc→nghiệm thu và 11 gói
  W00–W10 trong plan 1.2. **6/6 kiểm offline** xác nhận ID/coverage và hai contract
  sơ đồ hẹp (`scripts/test_midterm_acceptance_plan.py`); không phải sáu flow runtime.
- FE YouTube nhận nhầm ba hostname giả và hai protocol không phải HTTP(S):
  `20261031_midterm_url_before_v1` có **61 PASS, 5 FAIL / 66 test**, source ổn định;
  lint/typecheck/build vẫn đạt, nên không được dùng build để che lỗi phân loại.
  Helper sau sửa và toàn bộ frontend **66/66 PASS**, lint/typecheck/build đạt,
  `20261031_midterm_url_after_v2/receipt.json`, source trước/sau trùng.
- Browser `20261031_disabled_video_v5/probe.json` **50/50 PASS**: 40 kiểm video/file
  rỗng và mười URL. Bảy POST intent được trả 503 bằng double có nhãn để kiểm URL,
  source_type và workspace query; protocol/media không hợp lệ không POST. DB/object
  không tăng. Không gọi upstream, không chứng minh transcript hoặc upload-url E2E.
  Receipt v4 giữ **7 FAIL** do harness đọc workspace từ JSON thay vì query string;
  không gọi lỗi harness này là bảy lỗi sản phẩm.
- Bộ duyệt bằng chứng **10/10 PASS**, có ca riêng cấm đóng `UPLOAD-16` bằng
  browser double. Finalizer đối chiếu receipt/fingerprint mới, giữ **115 PASS,
  3 FAIL, 7 BLOCKED, 519 NOT_RUN / 644** và 278 mã partial.
- Đã sửa D03/D04 ở thân/legend/bootstrap theo source: candidate pool bounded,
  requested_top_k, bypass native/tool, revision cùng evidence, bảy retrieval v2
  và ba learner v1. Các mô tả neutral discovery sai trong current docs đã sửa;
  R03/A02/W03 vẫn là công việc runtime và thực nghiệm phải làm, không được tự tích.
- Không có migration, DB telemetry, paid provider/video run hoặc backend deploy
  mới trong nhóm này. Bản V5/binary nộp cũ, job ERROR, gold và attempt được giữ.

### Nhóm từ 115 lên 125

| Mã chốt | Bằng chứng và phạm vi |
|---|---|
| `SETUP-01` | Bảy principal mới qua register/login; owner/editor/viewer theo membership thật, outsider riêng, inactive bị chặn và admin thử được khôi phục USER. |
| `SETUP-02` | Learner mới có workspace riêng, observation/mastery ban đầu bằng 0; không seed hoặc sửa hồ sơ người dùng cũ. |
| `SETUP-05` | Owner thêm editor/viewer qua API; ba browser context riêng xác minh principal, storage ban đầu rỗng và danh sách workspace đúng quyền. |
| `SETUP-06` | Gói fixture tự viết khóa sáu câu gold: định nghĩa, số/đơn vị, bảng, mâu thuẫn cùng version và câu không có đáp án; có locator dòng. |
| `SETUP-09` | Mẫu corrupt/rỗng/trùng bytes/cùng tên khác bytes/tên Unicode dài và file quá cỡ có kiểm hash. Không trộn vào corpus nghiên cứu. |
| `SETUP-11` | Inventory 15 file của corpus chức năng này có source/license/SHA-256/modality/size/purpose/gold locator hoặc kỳ vọng từ chối. |
| `UPLOAD-03` | File rỗng/thiếu đuôi và bytes thực 50 MiB + 1 bị từ chối ở hai multipart endpoint; browser hiện lỗi trước POST. DB/version/job/object không tăng. |
| `UPLOAD-05` | Bốn archive an toàn: traversal, macro marker, embedded-executable marker và tỷ lệ nén vượt giới hạn đều bị từ chối trước extract ở hai endpoint. Không dùng malware thật. |
| `CITE-04` | Parser nhóm/range/semicolon và filename legacy đúng identity; giữ extension, không đoán nhãn thiếu extension mơ hồ, không dùng trang giống nhau để nhận nguồn. |
| `ENV-05` | Sáu worker/queue, task routes, startup reconciler, admin/legacy/floating Chat và dependency gồm SMTP/OAuth/web/YouTube/Edge TTS được kiểm kê. Không phải fault/load hoặc readiness upstream. |

- API/DB `20261031_to125_setup_v3`: **46/46 PASS**, admin thử đã khôi phục.
  Browser `20261031_to125_browser_v2`: **12/12 PASS**, session thử đã revoke.
  Session được giữ tạm bằng opt-in của harness để dùng ở browser, không phải
  login form/OAuth mới hoặc quyền truy cập user thật.
- Fixture-only `20261031_to125_fixtures_v2`: **4/4 PASS**, 15 file/sáu gold khóa
  trước generation. Bản này bổ sung định nghĩa tường minh so với gói API trước;
  không ghi đè manifest/gold cũ hoặc biến fixture thành benchmark/expert gold.
- Environment `20261031_to125_environment_v1`: **6/6 PASS**, có một embedding
  local với network model download tắt; inventory follow-up
  `20261031_to125_inventory_v1`: **4/4 PASS**, bổ sung dependency có điều kiện.
  Startup task names đọc từ AST; không tuyên bố đã thử kill/recovery hoặc soak.
- Citation trước sửa `20261031_to125_citation_before_v1`: **72 PASS, 2 FAIL / 74**,
  lỗi nhận nhầm basename khác extension và mượn nguồn sai extension. Sau sửa thêm
  ca nhãn thiếu extension mơ hồ: `20261031_to125_frontend_after_v2` **75/75 PASS**,
  lint/typecheck/build đạt, source trước/sau trùng. Browser Chat lưu sẵn
  `20261031_to125_chat_sources_v1`: **172/172 PASS**, 20 views; không có generation
  hoặc đánh giá entailment mới. Sơ đồ đã mô tả bảo toàn source identity vẫn áp
  dụng, không có bước workflow/API/DB mới từ sửa parser này.
- Guard closeout `scripts/test_fixture_boundary_followup.py`: **12/12 PASS**,
  không tích khi thiếu role, cleanup lỗi, source cũ, fixture/hash/license sai,
  có job rác hoặc regression frontend/browser lỗi.
- Giữ lỗi harness v1 do API probe đã logout session trước bước browser. V2 có
  một DB read ngay sau POST chưa thấy workspace; đọc đối chiếu sau đó owner/member
  đúng. Harness v3 chỉ poll DB tối đa một giây, giữ visibility từng lần, không
  retry POST. Không dùng phép đọc này chứng minh commit-before-response hoặc an
  toàn khi commit thất bại; các ca recovery/transaction vẫn mở.
- Tổng mới: **125 PASS, 3 FAIL, 7 BLOCKED, 509 NOT_RUN / 644**, trong đó 273 mã
  NOT_RUN có kiểm một phần. Sáu mã mới là setup, không phải sáu journey hoàn tất.
  Không sửa `.env`, restart/deploy backend, gọi AI sinh nội dung hoặc xóa lỗi cũ.
- Kiểm tra chốt nhóm: bốn bộ test công cụ tài liệu/nghiệm thu đạt **42/42**
  (14 + 12 + 10 + 6); đã sinh lại inventory và chạy lại closeout. Lần gọi unittest
  theo module ban đầu lỗi import do đường dẫn script; chạy từng entrypoint đúng
  đều đạt, không tính lỗi gọi lệnh này thành lỗi sản phẩm. `git diff --check`
  trong phạm vi sửa đạt; 13 container healthy tại thời điểm kiểm tra.
  Documentation check kiểm 1.297 liên kết, không thiếu local evidence hoặc sai
  contract, nhưng vẫn thất bại vì thiếu PDF gốc
  `docs/research/52300082_52300065_52300038.pdf`. Giữ nguyên cảnh báo bảo toàn
  tài liệu, không tự xóa tham chiếu hoặc thay PDF bằng nội dung khác.

### Nhóm từ 125 lên 145

| Mã chốt | Phạm vi đã kiểm |
|---|---|
| `READY-08` | Đối chiếu 644 ID/tick/trạng thái, expected và bảng quyền; mọi PASS có đường dẫn evidence và loại bằng chứng, mọi BLOCKED có điều kiện mở khóa. Không suy ra tính đúng của mọi nội dung lịch sử chỉ từ file tồn tại. |
| `CHAT-07/08` | Router phân tuyến xã giao/RAG/yêu cầu phức tạp và cá nhân hóa; explicit mode vẫn giữ LLM-only/RAG-only/image policy, plan sai capability bị chặn. Không có feature flag runtime riêng được quảng bá. |
| `AGENT-05` | Round-trip Evidence text/image/table/assessment giữ locator/provenance/scope; excerpt chứa chỉ dẫn giả chỉ ở user data, không thành system message. Không chứng minh mọi model chống được injection. |
| `DECISION-05/08/09` | Hồ sơ 0/1/2/50 quan sát, nguồn thiếu và confidence boundary; 2/5/20 phút VI/EN với giới hạn goal chặt hơn; lịch ôn trước/đúng/sau thời điểm khóa ở UTC/-07/+07. |
| `DECISION-10/11/12/13` | Candidate/alternative giữ nguồn, thời lượng, độ khó và nhãn heuristic; map assessment ID sang run Evidence và giữ trong top-k; chuyển diagnosis→review→practice theo state; learner-only/mixed và degrade đúng contract. Không phải learning gain. |
| `APPROVAL-01/02` | Auto không bắt duyệt các đề xuất diagnosis/review/practice/due-card; tạo kế hoạch vẫn có gate, manual chủ động yêu cầu duyệt. Chưa kết luận đã hoàn tất approval→job→Học ngay. |
| `CITE-11/12/13/14/15` | Phủ định toàn nguồn khác giới hạn excerpt; giữ phủ định khoa học hợp lệ; chặn row/clause không được xác minh và bảng cụt; partial/refusal đúng gate. Citation ID và verdict tự chấm không thay entailment độc lập. |
| `TOOL-01/04` | Count/list/search/info/recent/stats lấy số thật và provenance DB; timeout/lỗi VI/EN short-circuit, không xuống RAG tự bịa số và không lộ exception. |

**Bằng chứng:**

- `20261031_to145_contracts_v1`: **426/426 PASS**; sau bổ sung kiểm source-data,
  risk table và metric counterexample, `20261031_to145_contracts_v2`: **437/437 PASS**.
  Có **56 ca biên mới** trong `tests/test_acceptance_decision_boundaries.py`.
  Các test dùng PostgreSQL/Redis14 riêng và provider/verifier double có nhãn,
  không phải lượt cloud generation hay benchmark mới. Hai lượt giữ nguyên receipt.
- `20261031_to145_metadata_v1`: **27/27 PASS**, gồm sáu công cụ trên PostgreSQL thật,
  năm route HTTP × owner/outsider/anonymous và đối chiếu DB. Tài liệu được seed
  chỉ để kiểm metadata, key không có object; không gọi là upload/Enriched evidence.
- `scripts/review_to145_contracts.py` có danh sách từng mã→từng assertion; kiểm
  source hiện tại, không có test thiếu/fail/skip, số ca parameterized và receipt
  metadata trước khi xuất `criterion_review.json`. **13/13 test gate** đạt;
  lỗi/thiếu assertion không được bù bằng tổng số test lớn.
- Audit phát hiện MAIL-03 còn trỏ đường dẫn cũ và OAUTH-05 thiếu evidence-kind.
  Finalizer nối đường dẫn mới theo SHA-256 trong manifest, lưu cả đường dẫn cũ,
  và bổ sung loại UNIT/INTEGRATION từ selectors đã có. Không đổi kết quả thư
  vào Spam, không sửa receipt/đáp án, không tạo xác nhận người thật mới.
- Hai lỗi gọi/audit harness đã sửa: entrypoint unittest trước đó không đúng
  đường dẫn import; kiểm placeholder mới ban đầu nhận nhầm chữ “todo” trong
  chính mô tả READY-08. Không gọi đây là lỗi runtime sản phẩm.
- **Tổng hiện tại: 145 PASS, 3 FAIL, 7 BLOCKED, 489 NOT_RUN / 644**; 254 mã còn
  evidence một phần. `TASK-VIDEO-01`, `SEC-12`, `GATE-E` vẫn FAIL; không có
  provider/media run mới để tự tuyên bố đã sửa video hoặc dependency audit.
- Audit tài liệu: thay đổi chỉ ở tests, harness và sổ bằng chứng; không đổi
  runtime/API/SSE/schema hay kiến trúc nên không sửa UML/ERD/mode policy.
  Không chạm `.env`, `.gitignore`, requirements, restart dịch vụ hoặc xóa job cũ.
- Chốt cuối nhóm: **55/55 test công cụ** (14 tài liệu + 12 fixture + 10 UI gate +
  6 plan + 13 gate mới) đạt; đã sinh lại inventory, closeout vẫn 145/644 và
  13 container healthy, không còn container test rời. Documentation check kiểm
  1.306 liên kết, không sai contract/thiếu local evidence; vẫn còn cảnh báo PDF
  gốc thiếu đã nêu ở nhóm trước. Không đánh dấu documentation check là đạt sạch.

### Nhóm từ 145 lên 170 ngày 01/11

| Mã chốt | Phạm vi đã kiểm |
|---|---|
| `READY-01/04/05/07`, `ENV-02/04/12` | Snapshot source/config không chứa secret, kiểm kê 238 operation và 17 route FE, nhóm test/policy, ngân sách và điều kiện dừng. Đây là chuẩn bị cho lượt tiếp theo; manifest cập nhật không được gọi là đăng ký trước các pilot đã chạy. Inventory không chứng minh mọi endpoint đã kiểm đủ quyền. |
| `ENV-10` | Dump DB nghiệm thu và restore vào DB thử mới, version schema và số dòng chọn kiểm trùng; không reset DB phục vụ. Không phải chứng nhận khôi phục toàn stack. |
| `SETUP-12/14` | Tách dữ liệu debug/chức năng/dev/test đã từng xem; xác định bước hộp thư/OAuth cần người dùng thực hiện. Không tạo xác nhận người thật hoặc benchmark test chưa thấy. |
| `ACL-02/07/08/15/18` | Tạo/đổi tên/reload workspace; tên không hợp lệ bị chặn, trùng tên hiển thị vẫn khác UUID. Default chỉ theo membership. Outsider dùng UUID có thật không lấy được dữ liệu; bulk Memory/Study/conversation hỗn hợp bị từ chối nguyên khối, DB không đổi. |
| `MEM-01/02/04` | Browser chuyển hai tab, tạo đúng loại và lọc/reload đúng; API nhận ghi chú VI/EN dài, chặn rỗng/type/importance sai. Pin/unpin lặp giữ importance gốc và loại; browser có request/readback thật. Không quảng bá tag chưa có. |
| `MEM-06/08/09` | Scheduling gate chỉ queue một lần với tín hiệu dài hạn VI/EN; DB/task delivery ở kiểm này là double. Pending không nằm trong active facts, recall facts hoặc graph trước duyệt; sai owner bị chặn, reject không tạo fact, approve lặp chỉ tạo một fact. Không chứng minh worker đã trích xuất đúng ngữ nghĩa. |
| `MEM-13` | Hai người dùng, hai fact chung edge: xóa fact đầu vẫn còn edge, xóa fact cuối chỉ bỏ edge đó, dữ liệu người kia giữ nguyên. API/graph PostgreSQL thật, không phải kiểm Neo4j extraction. |
| `DECISION-01` | Gửi đáp án quiz/card qua API thật lưu observation đúng người làm, workspace/concept/source và điểm server; không gán cho chủ workspace/người tạo artifact. Learner tự tạo, không phải learning gain. |
| `AGENT-01/04` | Coordinator giữ mục tiêu/task/dependency/Critic cho ba yêu cầu; registry kiểm schema/version/timeout/retry/idempotency và scope adapter theo assertion riêng. Planner luật có giới hạn không được gọi là mô hình mới được huấn luyện; cache trong tiến trình không thay durable lease. |

**Bằng chứng và giới hạn:**

- Gate cuối [review v3](../../../server/evaluation/results/final_verification_campaign/20261101_to170_review_v3/review.json)
  liên kết từng mã tới receipt và selector; mười mã là chuẩn bị/inventory.
  Đợt tính đầu phát hiện SETUP-03 đã PASS từ trước nên chỉ tăng 24 mã. Giữ review
  cũ; sau kiểm backup ENV-10 mới đủ **25 mã tăng thực**, không tính trùng.
- `20261101_to170_live_v3`: **55/55 API/DB**, bốn principal/ba workspace mới,
  source trước/sau trùng. Tài liệu/chunk chỉ seed metadata, không có object;
  AgentRun bổ sung là fixture kết thúc, không phải tác tử chạy thành công.
- `20261101_to170_browser_v3`: **11/11 PASS**, xem hai ảnh desktop/mobile; tab,
  ghi chú, pin/unpin và reload qua API thật. Dùng session thử đã login, không phải
  OAuth/login form mới. Browser chỉ được ghi Memory trong workspace thử.
- `20261101_to170_pending_v2`: **2/2**, `20261101_to170_graph_v1`: **2/2**,
  `20261101_to170_gate_v1`: **7/7** đạt. Supplement v1 có bốn kiểm UUID đạt và
  một kiểm pending sai do dò cả query được echo; thay bằng kiểm riêng danh sách
  fact trả về. Giữ receipt **5 PASS, 1 FAIL**, không xóa hoặc sửa thành xanh.
- Browser v1/v2 có lỗi harness: hiểu nhầm `source_type=study_note`, dùng selector
  không có và click trước khi pin control sẵn sàng. Lượt API v1 có lỗi tên field
  observation và kỳ vọng khoảng trắng chưa trim. Đã sửa harness, không sửa runtime
  để đáp ứng giả định sai. Browser v1 dừng trước xuất JSON, không bịa receipt thiếu.
- `20261101_to170_contracts_v1`: **320/320 PASS**, không skip/error/fail; container
  thử riêng, DB nghiệm thu/Redis14. Bằng chứng conversation bulk trước đó được
  tái dùng có nhãn, không mô tả là một HTTP journey mới. `MEM-06` dùng save/queue
  doubles có nhãn. Không cộng số test thành số mã hoặc thí nghiệm nghiên cứu.
- `20261101_to170_backup_v1`: dump **202.211 byte** của
  `thedocai_acceptance_20261024_r1`, restore vào DB mới
  `thedocai_acceptance_restore_20261101_to170`; head schema và count một user,
  một workspace, không document/run/fact trùng. **Dump chứa dữ liệu DB: giữ
  riêng, không chia sẻ/nộp.** Không suy từ DB thử gần rỗng sang restore đầy đủ
  DB phục vụ/MinIO/Neo4j; giữ DB restore để kiểm tra, không xóa volume nào.
- `20261101_to170_cleanup_v1`: kiểm đủ **12 principal**, session còn hiệu lực
  bằng 0 sau logout. Giữ fixture, job lỗi và lịch sử để truy vết. Ghi Memory thủ
  công có thể queue enrichment; không tuyên bố đã đo chi phí downstream bằng 0
  hoặc enrichment/graph semantic đã đạt. Không chủ động chạy Study/ảnh/TTS/mail.
- **Tổng: 170 PASS, 3 FAIL, 7 BLOCKED, 464 NOT_RUN / 644**; 240 mã còn evidence
  một phần. `TASK-VIDEO-01`, `SEC-12`, `GATE-E` không đổi. Không sửa `.env`,
  `.gitignore`, requirements, runtime/API/schema/Agent policy, không restart
  backend hoặc thay kết quả nghiên cứu. Vì kiến trúc không đổi, không vẽ lại UML.
- Chốt lại checklist: **644 ID duy nhất, 170 ô tích, 474 ô trống**; ô công việc
  W00–W10 không tính vào tổng. Sáu bộ kiểm công cụ đạt **72/72** (14 tài liệu,
  12 fixture, 10 UI gate, 6 plan, 13 gate mốc 145, 17 gate mới). Inventory đã
  sinh lại, closeout vẫn 170. `git diff --check` trong phạm vi sửa đạt; 13 dịch
  vụ Docker healthy, không còn container test rời. Kiểm tài liệu đọc 1.305 link,
  không sai contract hoặc thiếu local evidence; vẫn lỗi PDF gốc bị thiếu
  `docs/research/52300082_52300065_52300038.pdf`. Không gọi audit tài liệu sạch.

### Nhóm từ 170 lên 199 ngày 01/11

- Mục tiêu ban đầu là 200; chỉ chốt **29 mã**. Công cụ chốt từ chối review v1
  vì `OAUTH-08` đang bị chặn bởi yêu cầu kiểm Google thực tế. Review v2 bỏ mục
  này khỏi PASS, giữ evidence browser mô phỏng ở mức partial. Không hạ điều kiện
  hoặc thay một mục khác chỉ để đủ số lượng.
- Các mã mới: `MODEL-05/07/08/10/14/15/16`, `UPLOAD-04/06/12`,
  `PIPE-01/04/07/08/10/13`, `INDEX-01`, `RAG-05/08`, `TOOL-03/06`,
  `MEM-16/17`, `OAUTH-02/07/09/10`, `RESEARCH-01/02`.
- [Review v2](../../../server/evaluation/results/final_verification_campaign/20261101_to200_review_v2/review.json)
  ánh xạ từng điều kiện gốc tới assertion/receipt và hash source. Hai mã RESEARCH
  chỉ xác nhận đã xác định bài toán, protocol và cách phát biểu đóng góp; không
  phải đã chứng minh tính mới, hiệu quả hay có gold chuyên gia. Danh sách kiểm
  chức năng được mở rộng sau preflight; không gọi là preregistration benchmark.

**Lỗi sửa trong source**

- `context_budget.py`: chunk không được tiêu ngân sách dành cho query/prompt
  hoặc Memory. Helper vẫn ước lượng bằng số ký tự; `RAG-13` chưa đóng vì còn
  toàn bộ context cuối và cách áp dụng allocation rỗng trong Chat. Ví dụ query
  28.000 ký tự của helper vượt giới hạn Chat 10.000 ký tự, không phải lỗi đã
  quan sát qua UI; test bổ sung có ngân sách nhỏ trong phạm vi helper.
- `document_cleaner.py`: kiểm thành phần timestamp và từ chối thứ tự giảm trước
  publication. Cho phép cùng thời điểm, giữ nguyên thứ tự/text; end cuối có thể
  chưa biết. Không tự sort, sửa lời nguồn hoặc bịa timestamp.
- Giữ receipt trước sửa: baseline cũ **427 PASS** nhưng bỏ sót hai lỗi; bộ biên
  bổ sung ban đầu **10 FAIL, 430 PASS**. Sau sửa full backend
  `20261101_to200_fixed_full_v1` đạt **1.882 PASS, 2 skip**, 874,84 giây; cả
  13 test biên mới đạt. Hai skip là adapter alignment cần môi trường upstream
  và live podcast export, không được đổi thành PASS.

**Bằng chứng bổ sung**

| Nhóm | Kết quả và phạm vi |
|---|---|
| Cleaner/chunker/embedding | `data_fixed_v3`: 11/11; tokenizer cached thực tế, 45/45 marker số, 7 text chunk và 5 table chunk giữ 30 dòng; một vector local hữu hạn 768 chiều. Không phải upload/OCR/ASR mới. |
| Credential concurrency | 3/3, bốn process độc lập trên file mã hóa tạm; giữ đúng scope/rotation, đã xóa store tạm. Không dùng key thật. |
| Upload/legacy video | 20/20 qua hai endpoint multipart thật; input âm không tạo document/version/job/object. MP4 fixture seed rõ ràng tải đúng byte theo quyền; reindex bị chặn. Không phải video ingestion hoặc kiểm preview. |
| Context tool | 6/6, ChatPipeline dùng đúng selected chunk/page, một generation double, không retrieval/Memory/rerank lặp. Không chứng minh chất lượng câu trả lời cloud. |
| Scanner | 3/3 trên adapter thật với socket double, ba chế độ disabled/optional/required; không phải ClamAV production/EICAR. |
| Partial Study batch | 4/4, DB thử lưu một quiz Job trước timeout mô phỏng ở tác vụ thứ hai; dispatcher double. Job fixture QUEUED không phải học liệu AI đã hoàn tất. |
| Browser Google return | 86/86, 14 phase ở localhost và 127.0.0.1; session password thử thật, start/exchange/denial/offline Google có nhãn double. URL được làm sạch, lỗi cho thử lại, session thử đã revoke. Không đóng consent thật. |

- Giữ các lỗi harness: context v1 hiểu sai cờ intent thành tool đã chạy;
  Study batch v1/v2 sai cách đọc DB config và đọc ORM sau rollback. Chúng được
  sửa trong probe, không gọi là lỗi sản phẩm hoặc xóa receipt cũ.
- Impact gate chỉ cho phép hai file app trên và một file test mới khác snapshot;
  mọi source/runner khác đổi sẽ chặn giữ bằng chứng cũ. Hồi quy mới chạy lại các
  assertion cũ liên quan, không biến receipt live lịch sử thành lượt live mới.
- Chưa build/deploy hai sửa source trong lượt này; không sửa `.env`, ignore,
  requirements, schema hoặc job lịch sử. `TOOL-08`, `MODEL-17`, `STUDY-09`,
  `AGENT-12` vẫn chưa được chốt; `TASK-VIDEO-01`, `SEC-12`, `GATE-E` vẫn FAIL.
- **Tổng: 199 PASS, 3 FAIL, 7 BLOCKED, 435 NOT_RUN / 644**; trong NOT_RUN có
  214 mã partial. Checklist có 199 ô tích và 445 ô trống, không tính checkbox
  work package thành mã nghiệm thu. Chưa có kết quả benchmark/human review mới.
- Kiểm công cụ chốt/tài liệu/fixture/145/170/nhóm mới: **89/89 PASS**, bao gồm
  hai kiểm không được ghi đè FAIL/BLOCKED. Đối chiếu lại đủ 644 ID duy nhất,
  từng ô tích khớp ledger và review v2/hash source còn hiệu lực. `git diff --check`
  trong phạm vi sửa đạt (cảnh báo CRLF riêng của Git); 13 dịch vụ Docker healthy,
  không có container test rời. Đây không phải soak hoặc chứng nhận SLO.
- Kiểm tài liệu đọc **1.308 link**, không sai contract/thiếu local evidence;
  vẫn lỗi bảo toàn PDF gốc `docs/research/52300082_52300065_52300038.pdf` không
  có trong worktree. Không tự tạo PDF thay thế hay ghi audit tài liệu sạch.

### Nhóm từ 199 lên 210 ngày 01/11

- Mục tiêu là 255; sau đối chiếu điều kiện gốc chỉ đủ thêm **11 mã**:
  `AUTH-16/17`, `MODEL-12/18`, `INDEX-03/09`, `APPROVAL-04/05`,
  `STUDY-09`, `FINAL-05/12`. **210 PASS, 3 FAIL, 7 BLOCKED, 424 NOT_RUN**;
  trong NOT_RUN có 207 mã kiểm một phần. Plan có **644 ID, 210 ô tích, 434 ô
  trống**. Không tính checkbox công việc hoặc số test thành số mã nghiệm thu.
- [Review từng mã](../../../server/evaluation/results/final_verification_campaign/20261101_to255_review_v1/review.json)
  lưu assertion, phạm vi và hash receipt. Preflight có 74 ứng viên, không có
  nghĩa đã thực thi đủ 74 điều kiện. 27 mã có kiểm bổ sung nhưng vẫn partial.
  FINAL-12 xác nhận kết luận tách ba gate, không phải ba gate đã đạt.

**Lỗi sửa**

- `study_transformation_service.py`: cùng khóa nhưng đổi model, số lượng,
  nguồn, chỉ dẫn, loại hoặc ngôn ngữ từng trả nhầm Job cũ. Probe trước sửa có
  **7 FAIL, 15 PASS**. Nay fingerprint của yêu cầu trước snapshot ràng buộc với
  khóa; yêu cầu khác trả ValueError/HTTP 422, không ghi đè hoặc dispatch lại.
  Chỉ loại `parent_trace_id` khỏi fingerprint vì đây là thông tin truy vết.
- Retry yêu cầu lấy toàn bộ nguồn giữ danh sách của lần đầu và kiểm lại nguồn
  còn sẵn sàng. Legacy Job chưa có fingerprint phải khớp config đã lưu; retry
  mơ hồ có thể bị từ chối thay vì tự đổi nguồn. Không sửa Job lịch sử/migration.

| Bằng chứng | Kết quả và giới hạn |
|---|---|
| Study trước/sau | `20261101_to255_study_before_v1`: 7 lỗi thật; `study_after_v1`: 22/22 đạt trên DB thử. Kiểm schema/count/source/key, không phải output AI đủ số câu. |
| Approval | `20261101_to255_approval_v1`: 11/11. ASGI và DB thật, session độc lập; hai yêu cầu duyệt trả cùng Job, một dispatch; reject/quyền/nguồn bị gỡ không tạo Job mới. Dispatch double, chưa expiry hoặc source-version/policy drift. |
| Index fault | `20261101_to255_index_faults_v1`: 5/5. Worker và PostgreSQL thật; sai số vector hoặc lỗi insert không công bố chunk dở, reindex lỗi giữ chunk cũ, duplicate delivery giữ ID. Storage/embedding/retry doubles; không chứng nhận native graph publication. |
| Password browser | `20261101_to255_password_browser_v3`: 10/10. Hai Chrome context đăng nhập form thật; đổi mật khẩu hủy access/refresh cũ, reload về login và xóa token local. OTP được cấp cho tài khoản thử, không gửi thư. AUTH-16 còn dùng receipt vòng đời mật khẩu cũ có Google identity seed rõ. |
| Hồi quy backend | `20261101_to255_fixed_full_v1`: **1.893 PASS, 2 skip**, 695,71 giây; hash source trước/sau trùng. 11 test idempotency mới đạt; hai skip alignment upstream/live podcast giữ nguyên. Test MP4 tổng hợp không thay video tạo bằng model thật. |
| Công cụ chốt | **99/99 đạt**; kiểm thiếu/sai receipt, hash source, session chưa revoke, rollback lỗi và DB sai bị từ chối. Review cũ vẫn khớp qua impact gate chỉ cho đúng một file app sửa và một file test thêm. |
| Ma trận cũ | `20261101_to255_legacy55_v1`: đủ 55 dòng ánh xạ tới mã hiện có. Chỉ là đối chiếu phạm vi, không kế thừa AUTO/LIVE/partial thành PASS. |

- Bộ focused 1.029 test v1 bị ngắt trước khi controller xuất receipt; giữ log/XML
  nhưng không tạo lại receipt giả. Lượt v2 chạy lại đủ **1.029 PASS** có receipt.
  Browser v1/v2 sai môi trường DB helper, không phải lỗi đăng nhập: Compose đọc
  env mới khác container đang phục vụ. V3 lấy cấu hình DB/Redis đang chạy vào
  bộ nhớ để helper thử đúng tài khoản; không sửa/in `.env`, không restart dịch vụ.
- Sửa source chưa được build/deploy lại; probe subprocess mới không chứng minh
  mọi worker phục vụ đã nạp code mới. Không có generation cloud/email/consent
  mới, benchmark chính thức, người chấm độc lập hoặc load/soak trong nhóm này.
  `TASK-VIDEO-01`, `SEC-12`, `GATE-E` vẫn FAIL; bảy BLOCKED giữ nguyên.
- Kiểm kết thúc: plan khớp từng trạng thái ledger; `git diff --check` trong phạm
  vi sửa đạt (cảnh báo CRLF riêng). 13 dịch vụ TheDocAI healthy, không restart;
  container `deeptutor-review-20261101` có sẵn ngoài lượt này được giữ nguyên.
  Kiểm tài liệu đọc **1.311 link**, không sai contract hoặc thiếu local evidence,
  nhưng còn thiếu PDF gốc `docs/research/52300082_52300065_52300038.pdf`.
  Không tạo bản thay thế hoặc tuyên bố audit tài liệu sạch.
