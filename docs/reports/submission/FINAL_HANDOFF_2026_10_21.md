# Kiểm tra bàn giao tuần cuối - 21/10/2026

Các lượt bổ sung sau mốc này giữ tên bộ artifact `20261021`; xem timestamp trong
XML/manifest. Lượt Chat kiểm lại sau rà soát AI nằm ở thư mục `20261023_ai_review_recheck`.

**Số liệu chốt mới hơn:** xem [bản 23/10](SUBMISSION_STATUS_2026_10_23.md).
Các bảng bên dưới giữ lịch sử phiên bản; không dùng điểm 20 mẫu train hoặc
12/12 script cũ thay cho phép kiểm mới. Test RAGTruth 30 nguồn đã hoàn tất,
F1 50%, còn 9 false positive; tám cấu hình cục bộ có đủ 24 output nhưng chỉ
ba câu và có hai từ chối. Bản vá cấu trúc sau đó là P0/P1 v6, P2 v5, P3 v13,
cache policy v9; Critic v9/prompt v8 không đổi sau phép đo test.
Lượt MultiModalQA đóng băng đã xong 140 câu dev, không thiếu ảnh: Recall@5
native fusion 65,17%, weighted text 68,89%; đây là kết quả âm về cải thiện tổng
thể, không được gán thành kết quả test QA hoặc thắng baseline.

## Kết luận theo bằng chứng

Các luồng đã kiểm có kết quả để demo. **Chưa chứng nhận toàn bộ sản phẩm,
55/55 tiêu chí live hoặc claim nghiên cứu tốt hơn baseline.** Báo cáo này tách
kiểm thử chức năng, chạy thử nghiên cứu và phần cần người chấm độc lập.

## Kết quả đã hoàn thành

### Đợt chốt ngày 23/10

- **Lượt sau cùng sau vá bảng v13:** 1.416 passed, 1 skipped, không failure;
  XML `20261023_submission_final_round/backend.xml`. Hash app/test/evaluation
  giữ nguyên trước/sau trong `stages.json`; hai test dựng MP4 thật bằng fixture
  nằm trong full suite. Skip là live podcast opt-in. Lượt 1.412 bên dưới thuộc
  phiên bản trước vá bảng, giữ để truy vết, không cộng vào tổng.
- Chat kiểm riêng sau vá: 1/3 tiêu chí script, không lỗi SSE; CSV còn kết luận
  quá rộng về metadata, ảnh prompt cũ bị từ chối, tổng hợp trả partial table
  hoàn chỉnh sau 142,4 giây. Sau đó chỉ sửa harness ảnh và lưu prompt, 36 test
  liên quan đạt; câu ảnh trung lập đạt 1/1 sau 72,9 giây. Không đổi Critic,
  không ghép thành 12/12 hoặc coi độ đúng nội dung đã được chứng nhận.

- Đã tái hiện bằng test lỗi citation thừa vẫn qua gate khi một citation đúng;
  hàng bảng có một mệnh đề supported còn mệnh đề unverifiable cũng từng lọt.
  Trước sửa: 3 fail/2 pass; sau sửa nhóm Critic/workflow đạt 165 test.
- Sửa release gate từ giao tập sang kiểm mọi citation factual thuộc evidence
  đã xác minh của chính claim. Repair bỏ marker thừa; bảng ẩn hàng chưa xác minh
  hoặc thiếu nguồn, bỏ hàng contradicted. Không đổi verdict thành supported.
- Critic v9 nhận dạng giới hạn "các đoạn trích"; text và ảnh dùng chung số
  Evidence. Workflow P0/P1 v5, P2 v4, P3 v12; cache policy v8.
- Full lượt đầu: 1409 passed, 1 failed, 1 skipped. Failure là assertion nhãn ảnh
  cũ `Source 1`; hai MP4 thực bằng fixture đều đạt. Assertion đã sửa theo nhãn
  Evidence. Full lượt cuối đạt **1412 passed, 1 skipped**, không có failure;
  app/test/evaluation Python giữ nguyên hash trước/sau. Ca skip là live podcast
  trên workspace `huhuhu` cần opt-in riêng, không phải lỗi đã chạy rồi thất bại.
  Evidence: `20261023_submission_backend_final_v2/junit.xml`, `manifest.json`.
- Frontend chạy lại: TypeScript, ESLint, build 3982 modules đạt; 36 test đạt,
  production audit 0 vulnerabilities. Evidence: `20261023_submission_frontend/`.
- Protocol riêng đã khóa 30 nguồn test QA RAGTruth, không chọn theo gold;
  140 câu dev MultiModalQA chỉ kiểm truy hồi candidate. Pipeline đợi full test
  kết thúc mới gọi inference, không chồng tải với FFmpeg.

Các lượt bên dưới là lịch sử, không cộng số test trùng hoặc thay kết quả lỗi.

| Hạng mục | Kết quả | Evidence cục bộ trong `server/evaluation/results/` |
|---|---|---|
| Backend trước rà soát AI | 1349 passed, 1 skipped; cảnh báo FAISS/NumPy. Gồm review Study v6, budget runner và Critic v6; hash app/runner trước-sau không đổi | `20261021_final_handoff_backend_v5.xml`, `20261021_final_handoff_backend_v5_manifest.json` |
| Backend sau rà soát AI, lượt v6 | 1396 passed, 2 failed, 1 skipped. Hai FFprobe timeout 30s; app/runner hash thay đổi trong lượt, không phải regression đóng băng đạt | `20261021_final_handoff_backend_v6.xml`, `20261021_final_handoff_backend_v6_manifest.json` |
| Kiểm bổ sung evaluation | 27 passed sau bổ sung checkpoint/chờ ingestion. Không cộng với bộ backend có giao nhau | `20261021_final_handoff_evaluation_delta.xml` |
| Scorer/provenance cuối | 49 passed, gồm workflow version, source hash, prompt riêng từng tác vụ và kiểm cấu hình resume; không cộng các bộ giao nhau | `20261021_final_handoff_evaluation_final.xml` |
| Kiểm chứng checklist | 48 passed cùng nhóm chat mode sau vá; giữ kiểm số liệu thật, sai số bước và số thứ tự trùng | `20261021_checklist_after_fix.xml` |
| Media/timing/auth regression | 133 passed, 1 skipped; kiểm cả giới hạn tốc độ và giữ từng đoạn lời dẫn. Không cộng với full suite | `20261021_final_media_timing_auth_fix.xml` |
| Review v4 sau full suite | 96 passed; giữ kiểm coverage/index/quote, số liệu và bounded repair. Lượt đầu 1 fail vì assertion còn version v3 giữ nguyên | `20261021_final_source_review_v4_v2.xml` |
| Adapter ID nguồn v5 | 104 passed sau bổ sung phản hồi ID dạng số nguyên và các ca âm; không cộng với full suite | `20261021_final_source_review_v5.xml` |
| Review chủ đề v6 | 108 passed; VI/EN, không mất dòng/số liệu, giữ từ chối unit unsupported; không cộng với full suite | `20261021_final_source_review_v6.xml` |
| Ngân sách runner | 40 passed cùng nhóm audit/metrics; Agentic dùng đúng giới hạn settings của Chat và lưu trong config hash | `20261021_runner_runtime_budget.xml` |
| Mệnh đề ngắn có citation | 182 passed cùng nhóm workflow/evaluation sau sửa; 7 ca tái hiện lỗi trước sửa giữ riêng. Không cộng với full suite | `20261021_short_claims_after_fix.xml`, `20261021_short_claims_before_fix.xml` |
| Frontend | TypeScript, ESLint, production build đạt; 3982 modules. Có cảnh báo thời gian build | Lệnh chạy lại trong lượt 21/10 |
| Test frontend | 36 passed; production npm audit không có vulnerability | Node test math/model/provider; `npm audit --omit=dev` |
| Tài khoản/browser | Hai tài khoản tạm, đăng nhập form thật; 16 màn desktop/mobile; phân quyền/thu hồi, tải file, hủy/xác nhận xóa, theme/ngôn ngữ và logout đạt | `full_flow_55/20261021_final_handoff_browser/probe.json` |
| Học ngay | 30/30 màn của 15 dạng kết quả; không lỗi JS/HTTP. Probe đọc-only, session setup và catalog fixture; không đánh giá playback/nội dung factual | `full_flow_55/20261021_final_handoff_study_views/probe.json` |
| API/ACL | 15/15 đạt, bao gồm tài khoản ngoài workspace và không đăng nhập | `full_flow_55/20261021_final_handoff_api_acl.json` |
| Video thực | Tải lại MP4 280,084 giây, 15 ảnh, H.264/AAC, giải mã và âm lượng đạt; hash trùng file đã có, không phải tạo video mới | `full_flow_55/20261021_final_handoff_mp4_download/evidence.json` |
| Video tạo mới | Script/15 ảnh tạo mới; export đầu lỗi pacing, sau vá xuất MP4 241,084 giây, H.264/AAC 1280x720, giải mã/âm lượng/khung hình đạt. Không chứng nhận khoa học từng ảnh | `full_flow_55/20261021_final_handoff_fresh_video_v2/evidence.json` |
| Podcast tạo mới | MP3 370,872 giây, HTTP 200, giải mã toàn bộ, âm lượng -18,7 dB. Không thay thế kiểm tra phát âm/đổi giọng bởi người nghe | `full_flow_55/20261021_final_handoff_fresh_podcast_resume/evidence.json` |
| Giao diện kết quả mới, lượt trước | 28/28 màn của 14 loại; không gồm FAQ/đề cương lúc đó còn lỗi; không kiểm playback | `full_flow_55/20261021_final_handoff_fresh_study_views/probe.json` |
| Giao diện sau sửa cuối | 32/32 màn của 16 loại đã có kết quả ở các lượt riêng; tua tiến/lùi khi dừng và chuyển cảnh đạt cả desktop/mobile. Không kiểm phát âm hoặc playback | `full_flow_55/20261021_final_handoff_all_study_controls/probe.json` |
| Migration | `ingestion_product_guards_v1 (head)`; lượt này không sửa schema | `alembic current` |
| Readiness | HTTP 200, `ready=true`; DB/Redis/broker/RAG cache đạt. `evaluation_service=false` là dịch vụ tùy chọn, không suy ra benchmark đã chạy | `/api/v1/health/ready` |
| Liveness dưới tải cục bộ | 40/40 HTTP 200 với concurrency 4, P95 41 ms. Chỉ đo `/api/health`, không phải tải Chat/RAG hoặc soak test | `full_flow_55/20261021_final_handoff_liveness.json` |
| Danh sách paper | Kiểm cấu trúc workbook: 60 bài, 15 bài chi tiết, 5 mục mô hình, 2 dataset, không có cột Owner/Trạng thái | `scripts/generate_paper_review_workbook.py::validate_workbook` |
| Critic model cố định | 20/20 mẫu QA từ train RAGTruth, không lỗi provider/model mismatch, source trước/sau không đổi. Accuracy/Precision/Recall/F1 đều 0,80; TP=8, FP=2, FN=2, TN=8 | `final_handoff_critic_frozen/20261021T015611Z/summary.json` |

Nguồn kết quả Critic: `gemini-3.1-flash-lite`, seed `20261021`, 10 mẫu mỗi lớp.
Đây là phát hiện ở mức câu trả lời trên mẫu train cân bằng, không phải span-level,
held-out benchmark hoặc hiệu quả cá nhân hóa. Lượt trước tính cả `revise` là
ảo giác cho F1 0,75; được giữ nguyên. Phân tích factual-only trên lượt cũ là
phân tích lại sau khi thấy kết quả, không dùng làm bằng chứng cải thiện độc lập.
F1 0,80 thuộc Critic agent v5 trước sửa bộ tách câu ngắn; không gán lại điểm
đó cho Critic v6 hoặc thay phiếu chấm sau khi đã gửi người chấm.

Full suite v4 (1341 passed) chạy trước bản vá budget của runner. Đã chạy lại
toàn bộ bằng v5 sau cả bản vá runner và Critic: **1349 passed, 1 skipped**,
source trước/sau không đổi. Không cộng các bộ có giao nhau thành tổng mới.
Mười flow PlantUML đã qua `-checkonly`; flow Study sau sửa đã render SVG riêng
tại `20261021_uml_validation_final/`, không ghi đè kết quả render cũ.

## Các lỗi công cụ đã sửa

- Nhóm test cạnh tranh ghi ảnh gọi OCR thật và timeout 5 giây: cô lập OCR trong
  fixture concurrency. Không bỏ assertion row lock; test OCR fail-closed và media
  thật vẫn chạy riêng. Lượt đầu 7 failed/1278 passed/1 skipped giữ nguyên tại
  `20261021_final_handoff_backend.xml`; không sửa thành pass.
- Pilot ghi manifest trước inference, model Critic chỉ định, hash nguồn và ảnh;
  lưu từng prediction. Không cắt nguồn dài âm thầm hoặc tính lỗi provider thành
  kết quả phát hiện ảo giác. Tách sửa citation/văn phong khỏi factual unsupported.
- Có adapter scorer list EM/F1 chính thức MultiModalQA, kiểm coverage và chuẩn
  số/list. Test parity không thay cho output QA thật; chưa có span scorer RAGTruth.
- Script E2E chạy tiếp phải chờ ingestion hoàn tất; ghi `progress.json` sau upload
  và mỗi câu Chat. Checkpoint chưa hoàn thành không được coi là pass.
- Runner lấy workflow version từ constant runtime, không dùng bản chép cũ;
  kiểm hash source và model yêu cầu. Các lượt trước sửa provenance không được
  đổi nhãn thành chạy bằng runner đã sửa.
- Ca checklist có citation bị coi số bước là số liệu nguồn; đã tái hiện bằng test
  lỗi, chỉ loại số đếm khi khớp danh sách liên tiếp. Test còn phát hiện tiêu đề
  không có citation có thể che số liệu thật; đã giữ các số đó trong kiểm chứng.
- Harness làm mới token trước tạo hội thoại, không chỉ trước gửi Chat. Lượt v2
  dừng 401 ở ca cuối giữ checkpoint, không tính là 12/12.
- Video đo tổng audio thực trước chọn mốc pacing. Nếu mốc dự kiến đòi chỉnh quá
  20%, chọn mốc theo audio trong 241-359 giây; vẫn chặn audio quá ngắn/dài,
  không thêm khoảng lặng, không cắt lời dẫn và vẫn kiểm A/V/container cuối.
- Review v4 bỏ chỉ dẫn mâu thuẫn yêu cầu chép quote khi sửa, cùng dùng schema
  object ID nguồn. Không nới parser hay biến phản hồi verifier lỗi thành pass.
- Debug tiếp xác nhận `gemini-3.5-flash-lite` trả evidence là mảng số nguyên.
  Review v5 chuẩn hóa dạng tương đương này rồi kiểm ID thật; không đổi verdict,
  không ép string/bool/null và không chấp nhận ID ngoài phạm vi.
- Review v6 gom đề cương theo toàn chủ đề thay vì từng dòng nhãn/bullet, giữ mọi
  dòng/số liệu và ngân sách cũ. Lượt đề cương model chỉ định trước đó vẫn ERROR
  `source_review_budget`, không đổi nhãn sau sửa.

## Lượt tải mới và đối sánh

Workspace `final-handoff-20261021`: `37e9ab28-7887-456e-8e93-d222b5c61a22`.
Đã tải đủ 10 file công khai, tạo 417 chunk và 13 asset/embedding; cuối cùng đủ
10/10 `READY_ENRICHED`, 30/30 job OCR/index/enrichment hoàn tất. Hai lượt chờ
**timeout sau 1200 giây** được giữ nguyên; ingestion chậm, không phải pass SLO.
Lượt resume trước sửa harness hỏi quá sớm và bị từ chối đúng; giữ riêng tại
`full_flow_55/20261021_final_handoff_chat_resume/interrupted.json`.

Lượt hỏi đáp sau Enriched đạt **11/12**: ca checklist trượt bộ đo số bước dù
các bước có nguồn. Evidence: `full_flow_55/20261021_final_handoff_enriched_chat/summary.json`.
Lượt v3 sau vá đạt **12/12 ca Chat**, không còn job ingestion hoạt động:
`full_flow_55/20261021_final_handoff_enriched_chat_v3/summary.json`.
`fresh_upload_verified=false` và `passed=false` tổng thể vì đây là resume trên
kho có sẵn, không phải upload mới liền mạch. Không sửa summary cũ thành pass.

Study tạo mới bằng hướng dẫn chung đạt **13/16** ở mức DONE + tải lại nội dung:
sổ tay thiếu checklist, FAQ có phát biểu chưa được nguồn hỗ trợ, đề cương sai
format. Chạy riêng bằng prompt UI: sổ tay đạt; FAQ và đề cương còn gặp phản hồi
kiểm chứng `Invalid source evidence`, kể cả lượt prompt v12. Review v4 đã giúp
FAQ hoàn tất, nhưng đề cương còn lỗi do dạng mảng ID; adapter v5 có regression
và đã kiểm lại tiếp: đề cương qua queue Auto với review v6 **DONE + reload**,
`source_unchanged=true`, review đủ bốn unit theo chủ đề. Evidence:
`full_flow_55/20261021_final_handoff_review_v6_outline.json`; FAQ v4 tại
`full_flow_55/20261021_final_handoff_review_v4.json`. Không cộng các
lượt lại thành 16/16, không dùng DONE để chứng nhận MP3/MP4. Evidence chính:
`full_flow_55/20261021_final_handoff_study16.json`. Source hash của batch thay đổi
do sửa harness/bản vá khi kiểm, nên không phải lượt đóng băng.

File `full_flow_55/20261021_final_handoff_completed_outputs.json` chỉ tập hợp
16 output đã hoàn tất để mở UI; có hash bốn nguồn đầu vào và nhãn
`assembled_from_separate_runs=true`. Không phải kết quả một batch 16/16.

## Chạy thử nghiên cứu trên hai dataset

MultiModalQA: **280 câu dev**, 40 câu mỗi nhóm modality, đọc đủ **2.382 ảnh**,
không thiếu ảnh. Truy hồi trong candidate set của từng câu, chưa phải QA toàn
corpus. Recall@5: BM25 **66,61%**, dense **71,73%**, RRF text **71,79%**,
weighted text **70,89%**, fusion thêm ảnh/bảng **65,36%**. So với weighted text,
chênh lệch **-5,54 điểm %**, CI95% thăm dò **[-10,65; -0,54]**. Nhóm ảnh tăng
nhưng nhóm text giảm mạnh; chưa có bằng chứng cải thiện chung, không chỉnh
trọng số sau khi xem kết quả rồi gọi là test độc lập.

Evidence: `final_handoff_retrieval/20261021T012603Z/summary.json` và
`final_handoff_combined_analysis_20261021/analysis.json`. Manifest ghi
`runtime_source_unchanged=false`: `study_visual_service.py` đã thay đổi trong
lượt chạy, không phải nguồn đóng băng. Bootstrap ở mức câu hỏi chưa hiệu chỉnh
phụ thuộc giữa các câu dùng chung nguồn. Kết quả RAGTruth 20 mẫu nêu trên là
pilot riêng, không biến hai pilot thành benchmark chính thức.

Đối sánh tám cấu hình trên ba ca smoke: lượt đầu có **1/24 lỗi**; lượt chỉ định
model sau có **12/24 lỗi quota**, manifest invalid. Không tính các lượt không
báo lỗi thành câu trả lời đúng, không xoay model ngầm để làm đẹp so sánh.
Evidence: `final_handoff_configurations/20261021T015906Z` và
`final_handoff_configurations_frozen/20261021T021100Z`.

Sau khi người dùng bổ sung quota, probe `claude-sonnet-4-6` đã trả lời và giữ
đúng model yêu cầu. Đã khởi chạy lại cùng ba ca dev/tám cấu hình tại
`final_handoff_configurations_after_quota/20261021T032324Z`: **3/24 lỗi**, ở
ca Iris table của ba cấu hình kiểm chứng. Trace có `MAX_INPUT_TOKENS`; runner
đang dùng bare `RunBudget()` 16.000 input, thấp hơn settings của Chat 32.000.
Đã sửa để dùng settings và ghi đủ ngân sách vào config hash; lượt cũ vẫn invalid.
Lượt mới nằm tại `final_handoff_runtime_budget_comparison/20261021T074912Z`,
có **21/24 lỗi quota** sau ba ca đầu, dù source/model không đổi; manifest invalid.
Quota hiện còn ở model khác không đồng nghĩa Sonnet còn quota. Đã mở một lượt
độc lập cố định `gemini-3.1-flash-lite`, cùng dataset/seed/top-k và ngân sách
settings, tại `final_handoff_runtime_budget_gemini/20261021T075241Z`.
Lượt đã hoàn tất: **24 prediction, 1 lỗi runtime**, source/model không đổi,
manifest **invalid**. Lỗi ở Iris table của cấu hình không có Critic:
`AGENT_RUNTIME_QUOTAEXCEEDEDEXCEPTION`. Năm lượt còn lại bị từ chối, không
đồng nghĩa 23 câu đúng.

Ba ca từ chối ở các cấu hình có Critic cùng bộc lộ lỗi tách mệnh đề: danh sách
tên cột một từ bị bỏ hết vì ngưỡng ba từ. Đã tái hiện bằng **7 test lỗi**, rồi
sửa Critic/registry v6 để giữ nội dung ngắn có citation và kiểm từng mục, không
tin lời xác nhận chung của verifier. Ca thiếu claim, mâu thuẫn và ID ngoài phạm
vi vẫn bị chặn. Lượt cũ giữ nguyên; kết quả v6 phải là lượt chạy riêng.

**Lượt cuối sau sửa Critic v6:**
`final_handoff_critic_v6_comparison/20261021T081457Z`, cùng ba ca smoke dev,
model/seed/top-k và ngân sách settings. Đã hoàn tất **24 prediction, 1 lỗi quota,
2 từ chối**; source/model giữ nguyên nhưng manifest vẫn **invalid** vì còn lỗi.

| Cấu hình | Số lượt | Lỗi runtime | Từ chối |
|---|---:|---:|---:|
| LLM trực tiếp | 3 | 0 | 0 |
| BM25 + LLM | 3 | 0 | 1 |
| Vector RAG | 3 | 0 | 0 |
| RAG sản phẩm hiện tại | 3 | 0 | 0 |
| Điều phối/truy hồi, chưa có Critic | 3 | 0 | 1 |
| Thêm Critic | 3 | 1 | 0 |
| Thêm quyết định học tập có điều kiện | 3 | 0 | 0 |
| Workflow DAG đa tác tử | 3 | 0 | 0 |

Ca Iris table đã trả đủ bốn tên cột và có từng claim được kiểm chứng ở hai
cấu hình cuối; không còn catalog trống ở các ca này. Cấu hình chỉ thêm Critic
bị `AGENT_RUNTIME_QUOTAEXCEEDEDEXCEPTION` trước bước kiểm chứng, nên chưa xác
nhận live ca đó. Hai ca từ chối là BM25/logo và cấu hình chưa có Critic/bảng.
Không coi các hàng không lỗi runtime là đáp án đúng, không dùng bộ ba câu này
để đánh giá cá nhân hóa hoặc chứng minh kiến trúc vượt baseline. Log RAG còn
cảnh báo vượt ngân sách latency; `cost_usd=0` trong CSV không phải chi phí đã
được đo bằng 0 hay bằng chứng equal-compute.

Không xoay model trong lượt, không ghép hàng từ nhiều lượt hoặc lấy probe quota
thay cho kết quả đối sánh. Ngân sách runtime được ghi lại nhưng chưa có nghĩa
compute/token của các phương pháp bằng nhau.

Đã kết thúc các CLI kiểm tra; cả 13 dịch vụ Docker healthy, readiness đạt.
Kho tải mới có 30 job DONE; kho regression Study có 69 DONE và 14 ERROR từ các
lượt trước, không có QUEUED/RUNNING trong hai kho này. Giữ nguyên job ERROR và
raw output, không đổi trạng thái hoặc xóa lỗi trong `huhuhu` để làm đẹp số liệu.

## Bổ sung rà soát nội dung bằng AI

Theo yêu cầu mới, đã đọc/chấm riêng 32 mẫu; xem
[báo cáo AI](AI_ASSISTED_REVIEW_2026_10_21.md) và
[bản tổng hợp dự án](FINAL_PROJECT_REPORT_2026_10_21.md).
20 mẫu RAGTruth có 10 nhãn yes, 8 no, 2 uncertain. Trên 18 mẫu đã phân xử,
AI đồng thuận với gold 12/18, F1 0,667; đây không phải metric Critic hay nhãn
người thật. 12 câu Chat có 4 yes, 7 no, 1 uncertain; không có gold accuracy.

Các lỗi coverage/named-class/location và citation được ghi từng mẫu. Critic v7
buộc kiểm chứng phủ định toàn tài liệu; prompts Draft/Critic v8 bổ sung giới hạn
coverage và Chat cache policy v7. Ca CSV/metadata sửa prompt + tập tài liệu chọn
cho nhất quán. Regression targeted **215 passed**, ca harness **7 passed**;
bộ attribution AI/evaluation **48 passed**, không cộng các bộ giao nhau. Lượt
đầu của nhóm coverage có một fixture vẫn dùng wording phủ định toàn nguồn,
giữ XML lỗi và sửa fixture thành gap của đoạn truy hồi trước khi chạy lại.

Bản cuối Critic/registry v8 sau sửa phạm vi phủ định có **226 passed** trong
nhóm Agent/workflow/RAG/review/mode/harness, lint đạt. Artifact:
`20261023_ai_review_final_regression.xml`. Đây là bộ targeted, không thay lượt
full v6 bị timeout/source drift và không gán lại metric nghiên cứu cũ.

Evidence: `20261021_ai_review_fixes_v2.xml`, `20261021_table_prompt_scope.xml`,
`20261021_ai_review_provenance.xml`. Bộ backend 1349 phía trên thuộc trước các
thay đổi này; không tự gọi là regression đầy đủ cho code sau sửa. Kết quả live
sau sửa phải ghi thành lượt riêng, không thay các output đã được chấm.

Lượt full v6 sau rà soát AI có **1396 passed, 2 failed, 1 skipped**, cả hai lỗi
ở test MP4 thực khi FFprobe vượt 30s (đo audio và kiểm container). Trong cùng
container còn test media/sinh ảnh từ luồng khác; manifest ghi
`source_unchanged=false`. Đây là lỗi cần kiểm lại độc lập, chưa đủ để khẳng định
chỉ do tải máy hay đã sửa hết. Không tăng timeout hoặc bỏ assertion để đổi thành
pass. Ổ C: còn khoảng 7,8 GB tại lúc kiểm; không tự xóa dữ liệu/volume của nhóm.

Sau khi các luồng test khác kết thúc, hai ca media trên được kiểm lại riêng:
**2 passed**, app/runner hash trước/sau không đổi, không đổi timeout/assertion.
Evidence: `20261021_media_isolated_after_ai_review.xml` và manifest cùng tên.
Không gộp lượt này thành một full suite đóng băng đạt; phép kiểm không chứng
minh SLO khi hệ thống chịu tải hoặc đủ tất cả chức năng sản phẩm.

### API sau rà soát, 23/10

`full_flow_55/20261023_ai_review_recheck/summary.json`: **6/6 ca qua tiêu chí
script**, không có error, source trước/sau giữ nguyên. Dùng Auto theo sản phẩm,
không phải fixed-model benchmark. `passed=false` tổng thể vì tái sử dụng kho
Enriched; không gọi là upload-to-chat mới đạt. Lượt này dùng Critic v7, trước
bản sửa phạm vi phủ định v8.

Thời gian từng ca: 32,5 / 34,1 / 147,5 / 33,7 / 89,8 / 103,0 giây. Không chứng
nhận SLO. Đọc lại nội dung phát hiện:

- Câu so sánh đã chặn/phân loại phát biểu thiếu coverage; phần còn lại vẫn có
  citation cho số đặc trưng Iris chưa khớp đúng đoạn trích trong kế hoạch.
- Câu CSV nêu phép suy ra từ dữ liệu thay vì gán tên lớp trực tiếp cho metadata.
  Parser CSV độc lập xác nhận 50 mẫu mỗi lớp và các min/max petal đã nêu. Phần
  diễn đạt về phạm vi metadata vẫn cần thận trọng, không suy từ một đoạn sang cả file.
- Câu ảnh không còn xác nhận tên cung điện cụ thể, nhưng vẫn xuất hiện nhãn
  `Source N` và một số citation thừa/không khớp. Không gọi là citation accuracy 100%.
- Câu tổng hợp dùng lời nêu giới hạn an toàn nhưng classifier v7 coi một đoạn
  giải thích giới hạn là factual, dẫn tới fallback hàng bảng không hữu ích.
  Đã sửa classifier v8 và thêm regression, không ghi đè response v7.

Các phát hiện này chứng minh tiêu chí script chưa thay được kiểm chứng nội dung.
Không lấy 6/6 hoặc hai test media kiểm lại làm căn cứ nói sản phẩm hết mọi vấn đề.

### Kiểm riêng bản Critic v8, 23/10

`full_flow_55/20261023_coverage_v8_recheck/summary.json`: ca tổng hợp CS229 và
scaling qua tiêu chí script, 108,8 giây, 6 citation, không có job còn chạy.
Manifest xác nhận source trước/sau không đổi. Lời giới hạn "không đồng nghĩa
tài liệu gốc hoàn toàn không nhắc tới" được giữ trong kết quả; không còn bị
loại toàn bộ đoạn giới hạn như ca v7. Tuy nhiên hàng liên hệ giữa hai tài liệu
vẫn bị thay bằng "Chưa đủ bằng chứng để xác minh hàng này". Không coi đây là
đã giải quyết chất lượng câu tổng hợp hoặc chứng minh quan hệ giữa hai nguồn.
Lượt này chỉ kiểm một ca, không phải chạy lại toàn bộ 6 ca với v8; sử dụng Auto
trên kho Enriched cũ nên `passed=false` tổng thể của harness là đúng phạm vi.

Đã đóng gói các phiếu AI, manifest, đối chiếu gold và bản báo cáo trong
`server/evaluation/results/final_handoff_ai_assessment_20261023.zip`.
Gói ghi rõ AI tự rà soát, không chứa private key/gold mapping hoặc thay thế gói
phiếu trống dành cho người chấm độc lập.

## Phiếu người thật chưa hoàn tất

- [Gói gửi người chấm](../../../server/evaluation/results/final_handoff_reviewer_only_20261021.zip): chỉ hai CSV và hướng dẫn, không có key/gold hay kết quả model.
- [Phiếu 20 mẫu](../../../server/evaluation/results/final_handoff_current_review_20261021/blind_review.csv).
- [Hướng dẫn chấm và lệnh tổng hợp](../../research/BLIND_REVIEW_GUIDE_2026_10_21.md).
- Chỉ gửi phiếu, giữ `review_key.jsonl` riêng đến lúc khóa nhãn. Biểu mẫu hiện
  chưa được chấm; không được báo đã có đánh giá độc lập.
- [Phiếu 12 câu Chat](../../../server/evaluation/results/final_handoff_current_review_20261021/chat_blind_review.csv)
  lấy từ lượt Chat v3 hoàn tất ngày **21/10** trên kho đã Enriched.
  Có câu hỏi, câu trả lời và đoạn nguồn; key chỉ ánh xạ ID, không phải gold accuracy.
- [Phân công và kịch bản demo](../../research/FINAL_WEEK_DEMO_AND_DEFENSE.md).

## Các điều kiện chưa thể tự tuyên bố đạt

1. Thực nghiệm held-out end-to-end và ablation trên dữ liệu/model/corpus cố định.
2. Tái lập đủ năm phương pháp paper. Năm dòng trong Excel hoặc tám cấu hình
   runner không có nghĩa đã tái lập năm mô hình của tác giả.
3. Nhãn kiểm tra nguồn của người thứ hai; nhãn chuyên gia cho quyết định học tập.
4. OAuth/OTP qua dịch vụ bên ngoài, scanner production thật, soak/load dài hạn
   và telemetry nhiều replica. Regression không thay thế những phép kiểm này.

Không mở rộng tính năng vào tuần cuối. Giữ phạm vi claim đúng với kết quả;
nếu số liệu không chứng minh cải tiến, báo kết quả âm và giới hạn thay vì đổi
dataset/metric sau khi xem test.
