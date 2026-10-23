# Sửa lỗi Chat, Study và media - 19/10/2026

> Kết quả tiếp ngày 20/10: [Kế hoạch và nghiệm thu](PRODUCT_CLOSEOUT_PLAN_2026_10_20.md). Kế hoạch học Việt/Anh đã có lượt DONE + reload đúng 3 ngày x 30 phút; vòng quiz/flashcard và approval -> Study đã kiểm live. Regression cuối 1232 passed, 1 skipped. Những kết quả này không thay thế một lượt đủ 55 tiêu chí hoặc benchmark chính thức; các số liệu bên dưới là snapshot 19/10.

Workspace `huhuhu` (`322ee8a9-ddc2-445d-9f71-af0b9f91829b`), dùng lại 10 tài liệu đã Enriched. Không thay dữ liệu hoặc sửa kết quả lịch sử để nâng tỷ lệ đạt.

## Dọn workspace theo yêu cầu người dùng (sau kiểm thử)

Đã xóa qua API 119 lượt Study và 66 output test cũ/lỗi/trùng trong riêng `huhuhu`. Giữ 16 lượt DONE và 16 output: 15 loại vừa kiểm thành công, cộng bản podcast đã xác minh xuất MP3. Không giữ kế hoạch học cũ để thay cho lượt mới còn lỗi. MP4/MP3 và toàn bộ 10 học liệu, 83 hội thoại được giữ nguyên; không sửa workspace `huhuhu-regression-20261019`.

Trước xóa đã lưu snapshot DB, manifest ID và object của các output bị xóa tại `server/evaluation/results/full_flow_55/20261019_huhuhu_cleanup_093601Z/`. Các evidence/test report gốc vẫn còn; một số ID lịch sử trong báo cáo nay chỉ tra được qua backup, không còn trên UI. Việc dọn theo yêu cầu không thay đổi tỷ lệ kiểm thử hoặc kết luận 55 tiêu chí bên dưới. Những dòng “giữ nguyên job ERROR” trong các vòng kiểm bên dưới mô tả thời điểm trước lần dọn này.

## Kiểm tiếp trong ngày 19/10

- Đã sửa thêm: sinh video theo dàn ý + bảy scene JSON, tổng giới hạn output vẫn 8000; giới hạn thinking cho Gemini request ngắn; CloudCode truyền đúng tỷ lệ ảnh; merge shot dưới row lock và loại kết quả stale; export có lease, advisory lock, task-ID fence và đường dựng lại object bị mất.
- Review nguồn v2 nhận source ID và gắn nguyên văn ở server, không yêu cầu model chép lại trích dẫn dài. Mọi unit vẫn phải có verdict, ID hợp lệ và semantic support; unsupported/thiếu coverage/kiểm số sai vẫn fail.
- **API owner/foreign: 15/15 bản v8** (`20261019_v8_api_acl_probe.json`); lượt v7 trước đó cũng 15/15. Probe chỉ chọn foreign user có phiên còn hạn, không tự bỏ qua ACL khi không đăng nhập được.
- **Auth/browser có scope: 80/80**, thêm 4 self-test (`20261019_live_auth_browser.json`): đăng ký/login thật, refresh/replay/logout, anonymous và foreign GET bị chặn; desktop/mobile trang login không tràn. Không bao gồm login bằng browser, OAuth thật, mutation ACL hoặc mọi màn hình sau đăng nhập. Hai tài khoản test mới được giữ nhãn test, phiên của chúng đã logout.
- **MP3 kiểm lại đạt** (`20261019_mp3_export_recheck/evidence.json`): API export dùng cache hợp lệ, tải HTTP 200, decode và âm lượng đạt. Đây không phải lượt sinh podcast mới.
- Regression v8 bản cuối đạt **1209 passed, 1 skipped**, 304,96 giây (`20261019_v8_final_regression.xml`); một cảnh báo FAISS/NumPy. Test skip là export podcast live yêu cầu opt-in; media live có bằng chứng riêng bên dưới. Lượt trước đạt 1203, không cộng các lượt thành tổng. Nhóm router từng có một fail do fixture deadline 5ms dưới tải; đã dùng clock kiểm soát và cancellation thật cho test, không nới deadline runtime. Frontend lint/TypeScript/build bản có Dialog/polling đạt, 3982 modules.
- **MP4 đã xuất thật:** `20261019_lesson_scene_review_final.json` có kịch bản DONE + reload, fallback dịch từ nguồn gốc và đủ 15 ảnh khác hash. `20261019_lesson_mp4_final/evidence.json` xác nhận POST export → Celery → download HTTP 200; MP4 3.800.642 byte, H.264/AAC, 1280×720, **243,466 giây**, mean volume −18,6 dB; decode toàn file và ba frame khác nhau/không rỗng đạt. TTS từng trả `NoAudioReceived`, retry sau đó hoàn tất; không che lỗi bằng trạng thái DONE của script. Kiểm bằng mắt thấy hình có nội dung nhưng còn chữ narration lặp/overlay dày ở một frame; chưa chứng minh chất lượng trình bày hay kiến thức tương đương NotebookLM.
- **UI sau đăng nhập:** các probe `20261019_authenticated_ui`, `20261019_video_authenticated_ui`, `20261019_podcast_authenticated_ui`, `20261019_v8_annotated_authenticated_ui` đều đạt sáu view desktop/mobile theo scope riêng: Kho học liệu, Transformations và modal summary/video/podcast/đọc chú giải; không tràn ngang, không JS exception/HTTP failure, Tab giữ focus, Escape đóng. Video tải/giải mã ảnh và cuộn thumbnail lazy-load. Session được nạp để setup, model catalog được thay fixture và request ngoài scope bị chặn; không phải form login, kiểm playback hay toàn bộ browser E2E. Lượt podcast đầu timeout và phép đo video đầu chưa cuộn lazy-load được giữ trong attempt JSON. Modal chuyển sang Radix Dialog. Vite Docker Windows bật polling 1 giây vì đã tái hiện cache mã cũ khi file thay đổi.
- **Lượt 16 tác vụ đạt 11/16 DONE + reload** (`20261019_locked_study16.json`). Mind map, kế hoạch học và đọc chú giải lỗi provider deadline; đề cương không qua quality gate sau correction. Video đã qua quality gate kịch bản nhưng lỗi nhà cung cấp ảnh ở `1/15`, giữ checkpoint thay vì báo hoàn tất (có lỗi kết nối và Stability HTTP 403 trong log, không quy toàn bộ cho quota). Source backend thay đổi và runner bị ngắt do container restart ngoài lượt kiểm, nên tên file `locked` không có nghĩa đây là một lượt khóa revision. Runner được resume bằng idempotency key, không tạo lại các output đã pass.
- **Sửa Auto theo task Study:** source dài/code trong nguồn và draft cũ không còn tự chọn coding/capable; classifier đọc `user_preferences` trong đúng JSON envelope. Yêu cầu coding/đối chiếu thật vẫn được giữ; không đổi nguồn dùng để generation, timeout hoặc quality gate. Kiểm lại riêng bốn loại lỗi, batch một job, đạt **2/4** (`20261019_task_only_study_recheck.json`, fingerprint không đổi): mind map và đề cương DONE + reload; kế hoạch học và đọc chú giải vẫn fail quality. Không cộng lượt này thành 16/16.
- **Sửa contract v8:** thời lượng kế hoạch là đề xuất, không phải dữ kiện phải xuất hiện trong nguồn; chỉ bỏ dòng metadata số dương đúng schema khỏi source review, không bỏ số trong task/blockquote. Prompt yêu cầu tối thiểu ba ngày và thời lượng hợp lệ; thời lượng thiếu/không dương là contract failure. Đọc chú giải nhận đúng blockquote theo prompt, vẫn cần ít nhất hai excerpt/annotation và các mục khác. **109 test tập trung đạt** (`20261019_plan_metadata_contract_retry.xml`); command trước gọi nhầm tên file nên không chạy test, không tính là pass. Live riêng hai loại đạt **1/2** (`20261019_v8_plan_reading.json`, fingerprint không đổi): đọc chú giải DONE + reload; kế hoạch học lỗi `Auto provider deadline exceeded before output` ở bước generation. Chưa có live thành công cho kế hoạch học sau sửa; không tăng deadline để đổi kết quả.
- **Upload mới đã 10/10 Enriched và Chat 12/12 đạt:** workspace `huhuhu-regression-20261019` (`f5234304-a9f0-4632-8813-eca5d6d81b1a`) giữ đúng 10 file đã upload, 417 chunks, 13 multimodal assets/embeddings; cả 30 job OCR/index/enrichment DONE. Backend restart làm runner đầu lỗi `httpx.ConnectError`; `20261019_fresh_upload_chat/interruption.json` ghi rõ gián đoạn. Lượt resume hết mốc 30 phút khi enrichment còn chạy (`resume_evidence.json`), nên không đạt gate thời gian đó. Sau đó cả 10 tài liệu Enriched, có audit riêng `post_timeout_ingestion.json`. Chat trong `resumed_chat/summary.json` đạt **12/12**, gồm native image và hai ca đa tác tử. Trường tổng `passed=false`, `fresh_upload_verified=false` của runner được giữ nguyên vì dùng workspace đã có; không đổi chuỗi có gián đoạn/timeout thành một lượt fresh-upload E2E liên tục đạt. Ca chậm nhất **185,449 giây**; đây không phải bằng chứng đạt SLO.

**Kết thúc vòng kiểm mới:** toàn bộ Docker services healthy; không còn job QUEUED/RUNNING trong hai workspace test. Các job ERROR và bằng chứng gián đoạn được giữ nguyên. MP4 thật đã xác minh, nhưng Study chưa có một lượt 16/16 ổn định; kế hoạch học vẫn gặp provider deadline. Approval live đầy đủ, scanner production, expert benchmark và soak/load chưa được xác minh lại trong vòng này, nên chưa chốt 55/55 hay product 100%.

Các probe video `20261019_staged_lesson_v7.json`, `20261019_staged_json_v7.json`, `20261019_lesson_original_v2.json`, `20261019_lesson_bounded_gemini.json` là những lượt fail trước đó, được giữ nguyên để truy vết.

Các số liệu/phần kết thúc bên dưới thuộc vòng kiểm trước. Chưa có kết luận 55/55; upload mới, approval live, các thao tác browser còn lại, scanner và soak/load vẫn cần bằng chứng riêng.

## Đã sửa và kiểm chứng

| Hạng mục | Thay đổi và bằng chứng |
|---|---|
| Chat thiếu metadata | Giữ context mở đầu và mô tả Target từ đúng version JSON đã truy xuất, có ACL workspace/document; prompt yêu cầu trả đủ số lượng và tên lớp. |
| Citation đa ngôn ngữ | Chuẩn hóa LaTeX/OCR, thêm cửa sổ field/value JSON, nhận `[Source n]`; kiểm số bằng token, không chấp nhận `50` từ chuỗi `150`. Số thứ tự bước và số lượng bước tự trình bày không bị coi là dữ kiện nguồn. |
| P3 từ chối sai | Không coi limitation-only là factual answer; hỗ trợ revision có giới hạn và kiểm chứng lại. Hàng bảng chứa factual có citation không bị phân loại toàn bộ là limitation chỉ vì ô khác thiếu bằng chứng. |
| Ngân sách draft | Mỗi draft tối đa 3200 token, vẫn không vượt ngân sách tổng còn lại; P0/P1 v4, P2 v3, P3 v11, Critic v5. |
| Study | Parser đáp án đề thi nhận các dạng đánh số/bảng tương đương; giữ dấu gạch dưới trong identifier; dialogue tiếng Anh nhận hai speaker; kiểm chứng nguồn gốc có quotation, đủ mọi unit và metadata tên tài liệu, không dùng bản dịch làm bằng chứng độc lập. Quote JSON chuẩn hóa escaped whitespace, không đổi số hoặc escape của file code. |
| Correction | Contract `study-artifact-v6` nhận draft cũ như dữ liệu không đáng tin để sửa đúng lỗi; không coi draft là nguồn. Kiểm chứng dài chia lô 12 unit, vẫn yêu cầu coverage đầy đủ. Verifier sai contract được sửa một lần trên nguyên nguồn/draft thay vì tự động sinh lại artifact; không đổi verdict unsupported thành pass. Riêng video được tối đa 8000 output token để đủ narration và các cảnh, các artifact khác giữ 4800; không nới validation. |
| Worker | Đóng HTTP pool CloudCode trước khi vòng lặp asyncio của mỗi Study job kết thúc. |
| Podcast MP3 | Cập nhật image dùng edge-tts 7.3.1; synthesis ghi file tạm, chỉ publish khi hoàn tất, retry có giới hạn, không cắt văn bản dài. |
| Regression | Test cancellation tương thích Python 3.10; test deadline dùng đồng hồ kiểm soát để tránh scheduling 5 ms gây fail giả. Fixture OAuth cập nhật nonce và email verified theo contract hiện tại. |

## Kết quả thực tế

- **Chat: 12/12 ca đạt** tại `internet_course_e2e/20261019_huhuhu_final_contract_v3/summary.json`. Không có error event; hai ca P3 đều có citation. Ca chậm nhất 77,3 giây, chưa phải bằng chứng đạt SLO. Trường tổng `passed=false` vì runner còn yêu cầu upload mới, trong khi lượt này dùng lại workspace (`fresh_upload_verified=false`).
- **Backend cuối: 1083 passed, 1 skipped**, 255,04 giây tại `full_flow_55/20261019_final_stable_worker.xml`. Chạy trong process riêng ở worker agentic, cùng image/source; thêm snapshot frontend và symlink server để các test contract xuyên FE/BE đọc đúng file. Một cảnh báo FAISS/NumPy bên ngoài. Lượt backend trước bị restart ngắt không được tính là pass; không cộng các lượt chồng lặp thành tổng test mới.
- **Frontend:** ESLint, TypeScript (`tsc --noEmit -p tsconfig.app.json`) và production build đạt (3982 modules); 33/33 test provider-status/model-display đạt bằng Node 22 trên host. Node trong image frontend chưa hỗ trợ `--experimental-strip-types` nên không dùng image đó cho lệnh test này.
- **MP3 live:** POST export -> Celery -> polling -> download HTTP 200. File 3.507.453 byte, 34 lượt thoại, dài 479,928 giây, mean volume -18,8 dB; ffprobe nhận MP3 và ffmpeg decode được. Bằng chứng: `full_flow_55/20261018_fix_audio_evidence.json` và `20261018_fix_audio_live.xml`.
- **Study không phải 16/16 ổn định:** lượt đầy đủ `20261018_huhuhu_study_final.json` đạt 11/16. Các lượt sửa có scope riêng xác nhận thêm summary, FAQ, compare_sources (`20261019_huhuhu_study_repair_v5.json`) và key_concepts (`20261019_huhuhu_study_final_repair.json`). Tổng hợp đã có ít nhất một output DONE + reload cho 15 loại, không được trình bày là một lượt 15/16 hay 16/16.
- **Lượt Study kiểm ổn định sau đó chỉ đạt 7/16** (`20261019_huhuhu_study_stable_final.json`): FAQ và mind_map không tạo được job vì capacity 429; summary, audio_script, annotated_reading, canvas_board, case_study, exam_outline và five_min_lesson bị gate chất lượng chặn. Bản sửa được tiếp tục trong quá trình này, không phải một lượt khóa source để đối sánh. Các sửa v6/verifier vừa nạp chưa có lượt live riêng chứng minh đã giải quyết hết các ca đó. Không được dùng regression pass hay kết quả từng thành công trước đó để bỏ qua các failure này.
- **Probe v6 riêng:** summary đạt 1/1 DONE + reload (`20261019_huhuhu_verifier_v6.json`). Video CS229 đạt 0/1 (`20261019_huhuhu_cs229_v6.json`), lỗi `Auto provider deadline exceeded before output` ở bước sinh kịch bản, chưa tới rendering. Không nới timeout để đổi kết quả và chưa kiểm được MP4 sau sửa.
- **Kiểm lại không chồng tải:** FAQ và mind map đều tạo được job, không còn HTTP 429 (`20261019_huhuhu_v6_capacity_isolated.json`, batch hai job). FAQ DONE + reload; mind map ERROR vì chưa kiểm chứng được phát biểu phủ định về nội dung nguồn sau correction. Lượt này đạt 1/2, không chứng minh toàn bộ Study đã ổn định.

Các đường dẫn evidence ở trên tương đối với `server/evaluation/results/`. File evaluation có thể bị gitignore; cần giữ bản sao khi bàn giao hoặc chạy CI.

## CloudCode account access (19/10/2026)

CloudCode đã bỏ liên kết quyền bắc cầu qua email. Với user thường, A thêm Google B thì A giữ grant trực tiếp và B đăng nhập bằng Google ID đã xác minh chỉ thấy account B cùng account chính B thêm; B không thấy các account khác của A. Admin giữ quyền toàn cục.

- Gỡ liên kết của người thêm chỉ thu hồi grant của họ. Chủ Google có thể thu hồi chia sẻ hoặc ngắt credential; API và UI phân biệt các thao tác này.
- Quyền được dùng thống nhất ở account list/detail, quota/catalog/statistics, direct generation, Chat, image và worker có user scope. Mỗi lần chọn account kiểm tra lại grant trên file. Request đã gửi upstream không bị hủy hồi tố.
- Các thao tác quyền giữ khóa account store. Relink stale không phục hồi grant hoặc tạo lại credential vừa ngắt. Token/usage save thường không sửa được quyền. Refresh token cũ không tự nhận lại grant đã thu hồi; cấp lại cần chủ Google hoặc lượt CloudCode OAuth consent mới.
- Import refresh token xác minh danh tính với Google trước khi lưu; email truyền vào phải khớp. Default riêng cho từng user. Legacy giữ grant `owner_id`, không được nhận bằng email; thiếu Google ID xác minh thì yêu cầu kết nối lại. Không có Alembic migration cho credential file-backed.

Regression Docker: **215 passed** (6 file test, gồm **25 ca account-access**). Bằng chứng: `server/evaluation/results/cloudcode_access_regression_20261019.xml`. Lệnh tái hiện sau khi có pytest/pytest-asyncio trong môi trường test:

```bash
docker compose exec -T backend python -m pytest -q tests/test_cloudcode_account_access.py tests/test_cloudcode_upstream_compat.py tests/test_cloudcode_usage_tracking.py tests/test_product_security_contracts.py tests/test_cloudcode_auto_router.py tests/test_model_availability.py --tb=short
```

Ruff cho phạm vi sửa, frontend TypeScript/ESLint và build đạt (3982 modules). API ACL được kiểm bằng ASGI với account store tạm và provider boundary giả lập; lần sửa này không chạy Google consent thật, không dùng test kết quả này làm chứng nhận mọi flow hoặc mọi tài khoản production.

Kiểm metadata runtime tại lúc bàn giao: 7 credential, 2 có Google subject đã xác minh và 5 cần kết nối lại để xác minh danh tính. Grant trực tiếp của người đã thêm vẫn giữ; không backfill quyền từ email. Không xóa hoặc đổi quyền credential thật trong kiểm thử. Backend, Agentic/Memori và Study đã được restart để nạp bản sửa; Study được dừng nhận job mới, chờ job đang chạy hoàn tất rồi restart và xác nhận nhận lại queue `study`.

## Còn mở ở vòng kiểm trước (đọc cập nhật mới ở đầu file)

- Bài giảng 5 phút trên Iris CSV/JSON vẫn có lượt bị chặn do kiểm chứng thiếu coverage hoặc bản dịch không giữ số liệu. Chưa có bằng chứng xuất MP4 thành công sau sửa; không dùng script DONE để thay cho kiểm tra ảnh/video/audio thực tế.
- Video trên PDF CS229 cũng dừng ở fallback dịch nguồn (`20261019_huhuhu_cs229_lesson.json`): thay đổi numerical evidence sau correction. Vì vậy chưa có cơ sở quy lỗi video chỉ cho bộ CSV/metadata ít thông tin. Lượt Study đầy đủ có HTTP 429 khi chạy đồng thời một job video độc lập và batch bốn job, đúng giới hạn capacity; cần kiểm lại không chồng tải và khóa source.
- Chưa chạy lại toàn bộ 55 tiêu chí qua browser/foreign-account, upload mới, approval live, production scanner hoặc soak/load. Các lượt dev trên không chứng minh benchmark nghiên cứu hay SLO production.
- Kết thúc kiểm tra: toàn bộ Docker services healthy, không còn Study job đang chạy. Các job ERROR được giữ nguyên để truy vết; không xóa hoặc sửa trạng thái nhằm làm đẹp thống kê.

**Kết luận:** Chat đã qua bộ 12 ca và MP3 đã xuất được. Chưa đủ cơ sở tuyên bố sửa hết mọi lỗi hoặc đạt product 100%; gate video, độ ổn định Study và các gate vận hành vẫn mở.
