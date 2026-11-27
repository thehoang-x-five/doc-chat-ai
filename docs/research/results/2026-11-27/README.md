# Thực nghiệm phiên bản hiện tại ngày 27 tháng 11 năm 2026

Kết quả được phân biệt theo thành phần, model thực dùng, ngân sách và loại dữ liệu.
Các job chưa hoàn tất không được điền số liệu ước lượng. Bảng tổng hợp nằm trong
[workbook thực nghiệm](../../THEDOCAI_PAPER_REVIEW_MATRIX.xlsx), sheet
`05_Ma_tran_thuc_nghiem`. Workbook hiện tại có sáu sheet được chọn lại theo
toàn bộ đề tài; các sheet nhật ký 06-19 thuộc bản workbook lịch sử đã sao lưu.
Raw kết quả ở thư mục này không bị thay bằng số liệu của thiết kế mới.

## Cách Đọc Bản Nộp

Workbook giữ sáu sheet, bảng tổng hợp tám thực nghiệm ở đầu sheet 05, rồi
đến bảng điểm lần đầu, bảng phục hồi và bảng các lần thử cloud riêng biệt.
Mỗi thực nghiệm có mục tiêu, số mẫu, cách đo, kết quả, nhận xét và giới hạn;
không lặp hash, mã trạng thái máy hoặc nhật ký sửa lỗi trong phần kết quả chính.

[Chẩn đoán mới](controlled_qa_failure_diagnostic_v1.json) xác định 23/28 ca
protocol của bản cộng dồn có dấu vết timeout bị phân loại sai, năm ca M05
bị mất mã lỗi chi tiết. Bản sửa cuối đạt 14 test offline và năm test tích hợp
trên Python Docker; không sửa hồi tố raw predictions hoặc điểm số.

[Các đợt cloud bổ sung](controlled_qa_final_cloud_attempts_v1.json) đã kết
thúc: production trả 429 cho Gemini Low/Sonnet/Gemini High; Flash High daily
ghi hai đáp án, hai từ chối và bốn lỗi 503 trước khi circuit dừng. Chỉ dùng
21 lần gọi mới; tổng campaign 3.275/4.060. Các đợt bị dừng không có điểm
đối sánh đầy đủ, không ghép model và không biến phần chưa chạy thành đạt.
Chi tiết nguyên lý và dữ liệu ở [phương pháp thực nghiệm](../../README.md).

## Đợt Chốt Theo Ba Trục Đề Tài

Workbook hiện hành có **60 paper, 15 phân tích chi tiết, 5 phương pháp được
chọn, 3 datasets và 8 nhóm thực nghiệm**. Chọn đủ năm phương pháp không có
nghĩa đã tái lập nguyên bản năm paper. M02/M03/M04/M05 đã có phép đo adapter
trong cohort V10 cùng model/top5/ngân sách; P0/P1 vẫn là workflow sản phẩm,
không đổi tên chúng thành các phương pháp trên. EX09 đã loại khỏi phạm vi
hiện hành, không ghi là đã chạy hoặc đã đạt; receipt lịch sử không sửa hồi tố.

- **Learner-state:** SAKT được huấn luyện thật, chọn epoch32 theo dev rồi đo
  3.334 tương tác test của118 người học. AUC0,748469, Brier0,196318; Beta của
  sản phẩm là0,661616 và0,227621. Đây là phép đo dự đoán tương tác kế tiếp,
  không phải chứng minh tăng kết quả học tập. Xem [summary](sakt_final_summary.json)
  và [CI theo người học](sakt_final_learner_cluster_bootstrap.json).
- **Critic:** đủ150 nguồn QA khác nhau, Sonnet cố định, không lỗi dịch vụ;
  TP23/FP38/FN1/TN88, precision0,3770, recall0,9583, F1=0,5412. CI95 của recall
  là[0,7976;0,9926]; tỷ lệ báo nhầm38/126=0,3016, CI95[0,2283;0,3866].
  Accuracy0,74 thấp hơn control luôn chấp nhận0,84 do lớp mất cân bằng; không
  kết luận thắng mọi tiêu chí. Xem [summary](critic_sonnet_150_v1_summary.json)
  và [phân tích bất định](critic_sonnet_150_v1_uncertainty.json).
- **Agent/Team thật:** [canary Auto](final_auto_agent_team_v1.json) có một
  Agent dùng tool và nhóm ba thành viên chạy chồng thời gian, có kết quả task
  và root được lưu. Hai lượt hỏi tiếp sau sửa đều giữ nguồn canonical, kiểm
  quyền/phiên bản và review mới, không giao việc hoặc retrieval lặp:
  [lượt một](final_team_source_reuse_live_v2.json),
  [lượt hai](final_team_source_reuse_live_v4.json). Đây chưa phải benchmark
  ổn định nhiều lần hay đối sánh Magentic-One. Giữ riêng
  [lượt cũ mất citation](final_auto_team_followup_v1.json).
- **Ảnh và bảng:** [hai ca sau sửa](final_mixed_source_live_v3.json) trả đúng
  Loan→Copy, Reservation→Book, nhãn VIOLET-17 và nút COPY-DEMO-03 bị vô hiệu
  hóa. Cả hai run P3 completed, có citation được lưu; input19.233/9.377 token
  trong trần64.000. G07 chỉ citation XLSX ở kết quả cuối nên chưa xác nhận đầy
  đủ coverage citation chéo ảnh/bảng. G08 có nguồn ảnh đính kèm và ảnh đã lập
  chỉ mục. [Ca lỗi DB trước sửa](final_mixed_source_pre_key_fix_failed_v2.json)
  được giữ nguyên, không biến thành pass.
- **QA140 V10:** đã thu đủ980 lượt thử cho7 cấu hình,447 đáp án,347 từ chối,
  161 lỗi dịch vụ và25 lỗi protocol. Có điểm EM/F1 vận hành trên toàn bộ140 câu
  mỗi cấu hình, không chỉ phần thành công. Lỗi giữ ở mẫu số và báo riêng;
  `canonical_benchmark_complete=false`. Xem [summary](controlled_qa_v10_final_summary.json),
  [điểm từng ca](controlled_qa_v10_final_scores.json) và
  [CI ghép cặp](controlled_qa_v10_final_paired_ci.json).

### Canary Và Các Cohort Trước V10

Phục hồi sau V10 đã chạy đủ186 khóa lỗi bằng cùng model/cấu hình:295 lần gọi,
15 đáp án,15 từ chối,128 lỗi transport và28 lỗi protocol. Mỗi khóa chỉ có một
lần thử mới, không tự retry HTTP. Bản cộng dồn posthoc980 khóa có462 đáp án,
362 từ chối và156 lỗi; giữ nguyên điểm gốc V10 và mọi lỗi trước đó.
Xem [summary phục hồi](controlled_qa_v11_r2_posthoc_attempt2_summary.json) và
[kiểm chứng publication](controlled_qa_v11_r2_posthoc_attempt2_publication_receipt.json).
Điểm dưới đây là vận hành trên toàn bộ140 câu mỗi cấu hình, không phải chỉ
những câu dịch vụ trả thành công; cột posthoc không thay first-pass:

| Cấu hình | First-pass EM/F1 (%) | Posthoc EM/F1 (%) |
| --- | ---: | ---: |
| B0 | 18,57 / 24,87 | 20,71 / 27,06 |
| M02 | 35,00 / 42,23 | 35,71 / 42,94 |
| M03 | 20,71 / 21,40 | 21,43 / 22,47 |
| M04 | 32,86 / 38,89 | 33,57 / 39,61 |
| M05 | 27,14 / 33,49 | 27,86 / 34,20 |
| P0 | 22,86 / 27,82 | 22,86 / 27,82 |
| P1 | 27,14 / 31,64 | 29,29 / 34,01 |

Vẫn chưa đủ điều kiện công bố canonical benchmark không lỗi. Bản phục hồi
không chứng minh nhiều Agent tốt hơn RAG hoặc các canary Auto có cùng model.
Các đoạn dưới mô tả ca phát triển và cohort lịch sử, không phải trạng thái
đang chạy. Chi phí/latency không được đối sánh nhân quả giữa các cấu hình chạy
đồng thời; usage provider chưa báo được giữ là unknown.

[Lượt lặp trên source hiện hành](final_current_core_repeat_v2.json) hoàn tất
cả Agent riêng, nhóm một nhiệm vụ và nhóm ba nhiệm vụ. Nhóm ba thành viên có
ba worker chạy chồng thời gian, ba kết quả task và câu trả lời cuối được lưu;
dùng45.412 input,2.894 output,6 tool call, không handoff vì ngân sách. Đây là
canary development với Auto, không phải đối sánh cùng model hoặc chứng nhận
mọi yêu cầu đều ổn định. Có13 lần ghi usage nhà cung cấp và1 lần ước lượng.

[Hồi quy trên source cố định](regression_source_fixes_v2_receipt.json) có
653 pass,4 skip,0 fail/error; không gọi model thật. Không cộng kết quả này
vào độ chính xác AI.

[QA được chốt chưa hoàn tất](public_qa_no_retry_closure_v1.json) theo lựa chọn
không retry của người dùng. Bốn cohort riêng có35/560,68/560,6/560 và2/560
bản ghi, lần lượt dừng do quota, guard ngân sách harness, chuẩn hóa span và
bộ chặn HTTP retry. Mã HTTP đầu tiên của cohort cuối không được lưu, nên
không kết luận mọi tài khoản/model Auto hết quota. Không công bố EM/F1 cuối,
không gộp các cohort hoặc đổi lỗi nhà cung cấp thành đáp án sai. Việc đóng
biên nhận và cập nhật workbook không gọi thêm AI.

Sau yêu cầu tiếp tục, pilot V7 giữ34/980 bản ghi và62 lần gọi:13 answered,
4 abstained,15 lỗi protocol và2 lỗi transport. Đợt này bị dừng thủ công khi
parser baseline không nhận JSON được bọc trong fence, không phải do hết quota.
[V8 mới chỉ được chuẩn bị](public_qa_v8_prepared_only_v1.json): sửa đúng lớp
định dạng đó,108 test offline đạt,0 lần gọi AI; đang chờ xác nhận quyền chạy
đợt mới980 ca. Không dùng pilot V7 hoặc các bài test thay số liệu QA hoàn chỉnh.

Đợt V8 sau đó được xác nhận nhưng dừng60/980 ca,113 lần gọi; HTTP503 và
binding manager trong harness làm kết quả chưa hợp lệ để đối sánh. Sau sửa
boundary, cohort3.5 trên endpoint production nhận429 ở3 lần gọi, không retry.
[Đợt V10](controlled_qa_v10_live_admission_v1.json) dùng riêng
Gemini3.8FlashLow cho toàn bộ bảy cấu hình, cùng140 ID/top5/native assets/caps;
đã kết thúc thu thập980 lượt thử với2843 lần gọi logic, cộng116 lần gọi các
cohort trước là2959/4060. Điểm và lỗi ở summary V10, không lấy trạng thái của
cohort cũ làm trạng thái hiện hành. Phục hồi186 khóa lỗi là đợt posthoc riêng;
không thay first-pass hoặc tự bỏ các lỗi lặp lại.
Các bước admission V9 lỗi import trước inference có0 lần gọi, giữ log ngoài repo.

Canary trên dữ liệu thư viện mini là synthetic development. Chất lượng ngữ
nghĩa do AI hỗ trợ rà, không có nhãn chuyên gia độc lập. Auto có thể dùng
nhiều model; không so chi phí/chất lượng nhân quả với cohort ghim model.
Metadata `supported` là kết quả kiểm chứng theo claim, không phải xác suất
câu trả lời đúng. Kiểm thử code, API, UI và benchmark được báo riêng.

## Kết quả đã hoàn tất

### Trạng thái người học

Cognitive Tutor **example subset** có 16.857 tương tác của 587 người học và
12 kỹ năng. Seed 20261127 chia theo người học thành train/dev/test:
352/117/118 người, tương ứng 10.074/3.449/3.334 tương tác. Đặc trưng của mỗi
dự đoán chỉ dùng lịch sử trước tương tác đó; mô hình được ước lượng từ train.
Đây là tái kiểm trên nguồn dữ liệu đã tiếp xúc khi phát triển, không phải tập
kiểm hoàn toàn mới và chưa quan sát.

| Mô hình | AUC | Brier, thấp hơn tốt hơn | Log loss |
| --- | ---: | ---: | ---: |
| Global prior | 0,5000 | 0,2405 | 0,6740 |
| Skill prior | 0,6559 | 0,2208 | 0,6322 |
| Last response | 0,6229 | 0,3409 | 4,2259 |
| Empirical không làm trơn | 0,6443 | 0,2676 | 1,9648 |
| Beta smoothing hiện tại | 0,6616 | 0,2276 | 0,6461 |
| Logistic history | 0,7084 | 0,2103 | 0,6077 |

Beta tốt hơn empirical không làm trơn nhưng chưa thắng logistic history hoặc
skill prior về Brier. Bootstrap bổ sung theo người học, trọng số bằng nhau,
10.000 mẫu lặp, seed 20261127 cho chênh lệch Brier của Beta trừ đối chứng:

| Đối chứng | Mean delta | CI 95% |
| --- | ---: | --- |
| Skill prior | +0,0114 | [+0,0014; +0,0205] |
| Logistic history | +0,0193 | [+0,0127; +0,0254] |
| Empirical | -0,0455 | [-0,0526; -0,0390] |

Phân tích này không chứng minh chất lượng hành động khuyến nghị hoặc learning
gain. Mean delta tính với trọng số bằng nhau giữa người học nên không đồng
nhất với hiệu của hai Brier trung bình theo tương tác trong bảng đầu.

Minh chứng: [summary](learner_summary.json),
[bootstrap](learner_cluster_bootstrap.json),
[predictions](learner_predictions.jsonl).

### Ràng buộc quyết định

Trên 32 tình huống đặc tả development, Agent hiện tại đạt mọi ràng buộc ở
32/32 ca; weakest-only và due-first cùng đạt 4/32. Baseline LLM-only mới bằng
`claude-sonnet-4-6` đạt 25/32, có đủ 32 đầu ra hợp lệ, không có lỗi provider.
LLM nhận cùng profile và quy tắc ràng buộc, không nhận đáp án kỳ vọng; giới hạn
300 token đầu ra, 35 giây mỗi ca, không retry. Đây là tám họ template đã
được sử dụng khi phát triển, không phải 32 đánh giá chuyên gia độc lập.
Không suy ra hành động tối ưu hoặc hiệu quả sư phạm từ chỉ số này.

Minh chứng: [đặc tả](learner_scenario_specification.json),
[kết quả từng ca](learner_decision_predictions.jsonl).

### Hồi quy kỹ thuật

| Bộ kiểm thử | Đạt | Fail | Error | Bỏ qua |
| --- | ---: | ---: | ---: | ---: |
| Agent, Team, lifecycle, evidence, Notebook, multimodal | 653 | 0 | 0 | 4 |
| Turn contract, chấm điểm, provenance, idempotency, quyền nguồn | 220 | 0 | 0 | 0 |

Tổng cộng 873 ca đạt và 4 ca bỏ qua trong hai bộ riêng. Các ca dùng database
test riêng và provider doubles, không phải 873 câu trả lời AI được xác nhận.
Hai lỗi ở receipt đầu do harness chưa tham chiếu thư mục migration được giữ
lại; bộ chạy sau đã tham chiếu migration hiện tại và kiểm tra lại thành công.

## Các đợt AI thật và quota

- Cohort Gemini Lite ban đầu giữ nguyên cả lỗi `Empty response from provider`
  của nhóm và lỗi `MODEL_RATE_LIMITED`/429 của Sổ tay. Không gộp chúng thành
  một nguyên nhân và không coi quota hiển thị 100% là bảo đảm gọi được.
- Preflight Gemini thay thế có HTTP success nhưng nội dung rỗng không được
  tính là kiểm tra chức năng đạt. Hai preflight có danh mục rỗng do working
  directory của harness cũng không được diễn giải thành hết quota.
- Một đợt gửi Sonnet nhưng Agent thực thi Gemini bị loại khỏi đối sánh cùng
  model. Agent có model ghim riêng, không mặc nhiên dùng model gửi ở Chat.
- Cohort `live-sonnet-matched-d` dùng bản sao Agent có cùng cấu hình gốc,
  chỉ đổi model sang Sonnet; Agent gốc không bị sửa. Screening tự động và
  đánh giá nội dung cần được đọc riêng. Run hoàn tất hoặc task có kết quả
  chưa đồng nghĩa yêu cầu người dùng đã được đáp ứng.
- `MAX_INPUT_TOKENS` là giới hạn tích lũy của hệ thống, khác lỗi quota 429.
  Cohort 32.000 token giữ điều kiện cũ. Cấu hình 64.000 token được người dùng
  cho phép sau đó phải được ghi thành cohort khác, không ghi đè kết quả cũ.

Minh chứng: [các ca đã khử thông tin riêng](live_sanitized_cases.json).
Trạng thái từng job và các ca chưa đạt nằm trong workbook; một screening pass
không thay thế semantic review độc lập.

## Phạm vi thực nghiệm mở rộng

### Kiểm chứng câu trả lời và ngân sách nhóm

Các ca `G01` của Chat, Agent riêng và Sổ tay trong cohort `live-publication-e`
đã trả lời đúng giới hạn 3 bản và thời hạn 14 ngày, có nguồn, cùng model
`claude-sonnet-4-6`; source policy là `supported`. Đây là kiểm tra một tình
huống development sau sửa lỗi, không phải tỷ lệ chính xác trên benchmark.
Lượt cũ chỉ đưa hướng dẫn chung hoặc thông báo chưa xác nhận không được tính
là đã trả lời. Sheet `19_Publication_27_11` tách đánh giá này khỏi screening.

Ca ba thành viên `G11` ở cohort `live-publication-team-f` vẫn **chưa đạt**:
9 lần gọi model đã dùng 59.977 token đầu vào, các thông báo hết ngân sách
kiểm chứng bị ghi thành task hoàn tất. Bộ đếm ba task completed của lượt đó
không chứng minh ba kết quả nhiệm vụ hợp lệ. Bản sửa phân biệt thông báo được
lưu với kết quả đã hoàn tất: kiểm chứng hết ngân sách là `deferred`, lỗi dịch
vụ là `failed`; không tự chạy lại và không sửa receipt lịch sử.

Giới hạn input hiện hành là 64.000 token tích lũy trên cả nhóm; giữ nguyên
8 tool call, 10.000 token đầu ra và 240 giây. Vector phục vụ tìm kiếm, không
phải dữ liệu vector được gửi cho LLM. Chi phí input gồm cả chỉ dẫn, schema,
lịch sử, đoạn nguồn và các lần kiểm chứng gửi lặp. Bản sửa giảm projection
ngữ cảnh trùng và không gửi ảnh đại diện trong bảng task cho model. Chỉ số
token sau tối ưu phải lấy từ lượt mới, không suy ra từ độ ngắn của prompt.

Hai lượt ba thành viên tiếp theo (`live-publication-compact-g` và
`live-team-optional-wait-h`) vẫn chưa đạt yêu cầu đầy đủ. Lượt sau có câu trả
lời một phần, nhưng ba task còn `deferred`; không tính phần trưởng nhóm tự
đọc lại nguồn thành ba kết quả thành viên hợp lệ. Bản sửa task-status đã
qua hồi quy; bản có lựa chọn chờ ngay sau giao việc đạt 306/306 ca với provider
doubles, không phải 306 câu trả lời AI thật.

Hai ca tái hiện ngân sách chi phí đều thất bại trước bản sửa: bổ sung input
cho lease thành viên chưa chuyển dự toán cost tương ứng và chưa kiểm tra
đủ cost root cùng lúc. Bản sửa chuyển cả hai chiều từ phần chưa phân bổ,
giữ phần publication của trưởng nhóm và không nâng trần root. Kết quả sau
sửa phải đọc receipt hồi quy và cohort live riêng; không sửa nhãn các lượt
trước thành đạt.

Bộ `regression-team-final-lease-compact` đạt 55/55 ca sau sửa, giữ nguyên
source trong toàn lượt: có top-up token/cost, giữ reserve trưởng nhóm,
từ chối khi cost không đủ, chờ kết quả có lựa chọn, hỏi lại/Stop và nhóm bảy
thành viên với ngân sách 32.000. Các suite có ca trùng nhau; không cộng 55
với 306 hay 873 thành tổng số kiểm thử độc lập. Ca sát ngưỡng 32.000 từng
thất bại trong receipt trước vẫn được giữ, không ghi đè.

Cohort `live-team-lease-cost-i` giữ source không đổi trong lượt và không có
lỗi quota, nhưng vẫn **không đạt**: ba task kết thúc bằng thông báo thiếu
freshness, không phải kết quả nghiệp vụ được hỏi; trưởng nhóm chỉ trả handoff
ngân sách. Cụm giao việc “citation số hiện tại” đã kích hoạt nhầm quy tắc
freshness. Hai ca tái hiện lỗi này được giữ trong receipt trước sửa; ba ca
yêu cầu giá/chức vụ/thông tin mới nhất vẫn phải yêu cầu freshness. Sửa phân
loại không tự biến kết quả cohort I thành đạt.

Bản sửa freshness đạt 241/241 ca trong
`regression-freshness-publication-final`, nhưng cohort xác nhận
`live-team-citation-freshness-j` vẫn **không đạt**. Source giữ nguyên trong
lượt và phiên test đã thu hồi; không có lỗi quota. Tổng input là 60.149 trên
trần 64.000 qua 12 lần gọi provider; call tiếp theo vẫn có thể không đủ
ngân sách. Requirements và DataDesigner còn `deferred` do kiểm chứng hết
ngân sách; QA chỉ có kết quả một phần, chưa trả lời đủ trạng thái mức phạt;
trưởng nhóm trả `refused`, không có đáp án nguồn hợp lệ cho toàn yêu cầu.
Không coi ba worker chạy song song hoặc task có phản hồi là hoàn thành ca.

Trước đợt đối sánh Team đầy đủ cần chốt cấp ngân sách cho toàn vòng
đọc nguồn/draft/Critic và phần kết luận của trưởng nhóm, đồng thời kiểm tra
phát biểu phủ định về tài liệu bằng trích đoạn nguồn tương ứng. Không bỏ
Critic, nới citation gate hoặc tăng trần tự động để đổi nhãn thành đạt.

MultiModalQA đã hoàn tất 420 câu và có ablation/bootstrap theo cụm nguồn.
Receipt vẫn giữ `runtime_source_unchanged=false`: ba file publication/claim
parser thay đổi khi giai đoạn ảnh đang chạy. Các file retrieval/embedding và
runner không đổi theo fingerprint. Kết quả chỉ mô tả retrieval thành phần,
không được gọi là QA end-to-end trên phiên bản publication mới.

Minh chứng: [kiểm chứng publication](publication_verification_receipt.json),
[ablation MultiModalQA](mmqa-retrieval-bounded-cpu_paired_ablation.json).

### Admission và giới hạn provider

`regression-team-architecture-cycle-final` đạt 303/303 ca; bản bổ sung mã quota
đạt 307/307 trong `regression-team-architecture-quota-final`, không skip và
không đổi source trong mỗi lượt. Các suite có ca trùng nhau, không cộng tổng.
Đã kiểm tra full-cycle lease, quỹ đệm top-up, all-results barrier không chặn
dependency, human clarification/Stop, quote re-review và preflight token.

Cohort `live-team-cycle-admission-k-ready` có ba kết quả worker công khai với
core finding đúng nguồn: 3/14; khóa ngoại Loan/Reservation; mức phạt chưa quyết
định. QA còn câu phủ định thứ hai nên cần diễn đạt rõ phạm vi giá trị mức phạt.
Root vẫn **FAILED** vì `QuotaExceededException` khi leader gọi model tiếp;
40.112 input/64.000, không phải lỗi chạm trần input. Không có kết luận cuối được
lưu, không gọi đây là end-to-end PASS. Mã lỗi chung nguyên gốc được giữ trong
receipt; chẩn đoán và cách xử lý tại
[giới hạn provider](team_provider_limit_diagnostic.json).

Ở workbook lịch sử, sheet `05_Ma_tran_thuc_nghiem` cột M-P từng cập nhật từng
cấu hình; [phạm vi từng dòng](experiment_matrix_coverage.json) giữ nguyên
namespace và trạng thái tại thời điểm đó. Bản workbook v2 từng thay bằng31 mục theo
trục đề tài, không tái sử dụng mã cũ để giả là đã chạy đối sánh mới. Xem
[receipt workbook v2](research_matrix_rebuild_receipt.json).
Workbook hiện hành có8 nhóm EX01-EX08 sau khi chốt lại phạm vi; xem
`workbook_current_receipt` trong manifest. Bản chín nhóm trước đó được sao lưu.
Số liệu retrieval không được điền thay QA EM/F1. Bản mã quota mới truyền
`AI_QUOTA_EXCEEDED`/`AI_RATE_LIMITED` rõ ràng và không tự retry; chưa chạy lại
AI sau khi quota bị chặn. Bản đầu K lỗi kết nối trước khi gửi câu hỏi, không
có generation, được giữ riêng thay vì ghi đè.

### Đối sánh và giới hạn

- MultiModalQA: khóa 420 câu development, 60 câu mỗi tổ hợp phương thức,
  7.716 ứng viên duy nhất gồm 4.094 văn bản, 3.266 ảnh và 356 bảng. Đánh giá
  retrieval trong tập ứng viên theo câu, không phải QA trên toàn corpus.
- Ablation: giữ nguyên trọng số sản phẩm, chỉ bỏ đóng góp kênh ảnh hoặc bảng.
  Chỉ tính metric khi đã có predictions hoàn tất; không thêm số liệu giả.
- RAGTruth: có 150 nguồn QA test hợp lệ khác nhau. Mỗi nguồn lấy một response,
  không chọn theo nhãn. Đợt mới chưa có summary hoàn tất thì không dùng kết
  quả Critic cũ làm kết quả của phiên bản hiện tại.
- Self-RAG, CRAG và MAIN-RAG chỉ thuộc related work, ngoài phạm vi đối sánh
  hiện hành. Không đặt tên heuristic tự kiểm tra hoặc prompt nhiều vai thành
  baseline gốc, không nhận đã thực nghiệm hoặc đã vượt các phương pháp này.

Các file tổng hợp được kiểm tra bằng [manifest SHA-256](manifest.json).
Raw dữ liệu công khai, harness và bản sao trước chỉnh sửa được lưu ngoài
source sản phẩm tại `TheDocAI_Experiments_2026_11_27`.
