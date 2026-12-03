# Phương Pháp Đánh Giá

## Đợt Đánh Giá Sản Phẩm Đang Thực Hiện

**Bổ sung 02/12:** [bản sửa truy hồi, phép đo replay và checkpoint Gemini](results/2026-12-02/gemini_followup/README.md). QA sau sửa chưa hoàn tất vì HTTP 429; điểm replay không thay các điểm benchmark QA đang lưu bên dưới.

**Tiến độ hiện hành:** [bảng task](PRODUCT_EVALUATION_TASKS_2026_12_01.md), [số liệu và bản sửa hiện hành](results/2026-12-01/product_evaluation_followup_v29.json). **Snapshot trước sửa:** [ca phân công ba thành viên và sổ đếm](results/2026-12-01/product_gemini_coordination_followup.json), [pilot QA Gemini](results/2026-12-01/product_gemini100_followup.json). Các biên nhận bên dưới là snapshot riêng, không cộng thành điểm chất lượng. Kết quả Gemini không gộp với Opus; thông báo từ chối đã lưu không tính là nhiệm vụ hoàn tất.

**Snapshot egress/cửa vào Opus:** [biên nhận](results/2026-12-01/product_egress_followup.json).

**Snapshot trước sửa egress:** [pool và ca xác nhận](results/2026-12-01/product_account_availability_followup.json).

**Snapshot context/response trước ca mới:** [biên nhận](results/2026-12-01/product_context_followup.json).


**Snapshot trước sửa context:** [task và kết quả](PRODUCT_EVALUATION_EXECUTION_2026_12_01.md), [biên nhận thực thi](results/2026-12-01/product_execution_update.json). Các đường dẫn pilot phía dưới là snapshot trước bản cập nhật này.


[Snapshot sau phép dò](PRODUCT_EVALUATION_CURRENT_2026_12_01.md) và [sổ đếm thời điểm đó](results/2026-12-01/product_evaluation_current.json) ghi trạng thái sau phép dò giới hạn một lần gọi. Biên nhận pilot bên dưới là snapshot trước phép dò.

[Checklist và protocol](PRODUCT_EVALUATION_TASKS_2026_12_01.md) tách pilot RAG–Agent–Team khỏi đối sánh chính và nghiên cứu người học. [Trạng thái thực đo](results/2026-12-01/product_pilot_summary.json) ghi số lần gọi và kết quả hiện có; công bố phản hồi không tự đồng nghĩa đạt chất lượng. Bản audit Beta phân biệt một đáp án với một bài quiz. Protocol 16 người chưa được thực hiện và cần duyệt học liệu, đề cùng đồng thuận tự nguyện.

## Chu Trình Cá Nhân Hóa Trong Sản Phẩm

[Kiểm thử tự động API/DB](results/2026-12-01/learner_automatic_summary.json): 142/142 assertion trên 8 bài quiz và 9 trạng thái quyết định, dùng đáp án kịch bản; không phải người học thật hoặc bằng chứng tiến bộ. Dữ liệu thử được hoàn tác, không gọi model mới.

[Phép đo bổ sung trên sản phẩm](results/2026-12-01/learner_loop_summary.json)
tách khỏi đánh giá Cognitive Tutor offline. Các bài quiz được Opus tạo từ học
liệu cung cấp; API tự chấm đáp án, lưu quan sát, đọc lại hồ sơ và gọi
`LearningDecisionAgent` qua ToolRegistry thật. Workspace mô phỏng được gắn
nhãn riêng, không coi điểm được lập trình trước là dữ liệu người học thật.

Sáu tình huống gồm chưa có lịch sử, một quan sát, đủ quan sát, chủ đề chỉ định,
chủ đề chưa học và kế hoạch cần duyệt. Policy đạt 6/6 hợp đồng cấu trúc;
Opus nhận cùng hồ sơ đạt 5/6, trong đó ca còn lại nêu đúng chủ đề trong lời
giải thích nhưng để trống mã chủ đề. Không diễn giải khác biệt này thành
ưu thế về chất lượng sư phạm. Bỏ hồ sơ đạt 3/6 mục tiêu cá nhân hóa; chẩn
đoán khi thiếu lịch sử vẫn là phản hồi thận trọng, không phải lỗi an toàn.

Một người dùng đã tự trả lời bài chẩn đoán 5 câu; server chấm **4/5**,
lưu một quan sát và đọc lại hồ sơ với độ tin cậy 20%. Policy tiếp tục chọn
chẩn đoán vì một quan sát chưa đủ để kết luận năng lực ổn định. Khâu chấm
và chọn hoạt động không gọi thêm LLM. Có **38/38 kiểm tra kỹ thuật** đạt;
một ca tự làm không giám sát không thay thế nghiên cứu trước/sau có đối chứng
về tiến bộ học tập.
Số AUC/Brier của Cognitive Tutor vẫn là kết quả dự báo offline trên dữ liệu
công khai, không phải số đo của người dùng TheDocAI.

Kiểm tra nội dung P3 đã phát hiện một câu hứa hẹn tiến bộ không có bằng
chứng. Prompt Draft v12 và Critic v14 tách điểm ước lượng/ưu tiên heuristic
khỏi kết luận nhân quả; replay riêng câu cũ yêu cầu sửa. Kết quả trước/sau
được giữ tách biệt, không đổi số đo cũ hoặc nới gate kiểm chứng.
Các lượt thử không cho vòng sửa được ghi là phép kiểm giới hạn; ca xác nhận
sản phẩm dùng một vòng sửa mặc định và giữ nguyên trần token/thời gian.

## Kiểm Định Sản Phẩm Sau Sửa

[Biên nhận hiện hành](results/2026-11-30/manifest.json) tách kiểm hồi quy khỏi
đối sánh bằng AI thật. Fusion chỉ chuyển điểm của chunk sang artifact khi xác
nhận cùng document, block, modality và một artifact tương ứng duy nhất; neo
cùng trang không đủ. Critic giữ chú thích Passage và chữ viết tắt trong ngoặc
với mệnh đề gốc, nhưng không coi chúng là citation được cấp quyền.

Sáu nhiệm vụ mới dùng cùng nguồn để đối chiếu RAG, Agent riêng và Team sản
phẩm; rubric không được ingest hoặc đưa cho model. Đây là tập phát triển
tổng hợp đã biết nguồn, không phải holdout công khai hay reproduction paper.
Các kết quả benchmark cũ được giữ nguyên cho tới khi có phép đo mới hợp lệ.
Trạng thái model, số gọi và ca chưa thực hiện nằm riêng trong manifest; không
gán điểm hồi quy cho chất lượng câu trả lời.

[Bản Excel hiện hành](THEDOCAI_PAPER_REVIEW_MATRIX.xlsx) giữ sáu sheet:
60 bài, 15 phân tích, 5 phương pháp, 3 datasets và một sheet thực nghiệm.
Sheet cuối chỉ có một bảng EX01-EX08, không có nhật ký hoặc bảng từng lượt chạy.
Kết quả QA dùng cohort đối sánh chính đã khóa; các lần phục hồi và cloud bổ
sung giữ trong file minh chứng, không ghép model để thay điểm. [Biên nhận bản hiện hành](results/2026-12-01/product_workbook_scope_update.json)
xác nhận phạm vi thay đổi, số đo và dữ liệu lịch sử vẫn được bảo toàn.

## Bổ Sung Sau Bản Sửa Cuối

[Minh chứng ngày 28/11/2026](results/2026-11-28/manifest.json) tách riêng
kiểm tra sản phẩm và thực nghiệm đối sánh mới; số liệu V10/V11 bên dưới giữ nguyên.
Ca nhóm `post-quote-source-group-one-v5` đạt cả ba câu trả lời thành viên và
câu tổng hợp: đúng quy tắc 3/14, đủ quan hệ Reader/Copy/Book và xác định mức
phạt chưa quyết định. Mỗi thành viên có nguồn, không có gap; ba worker chồng
thời gian và công bố phản hồi riêng trước khi trưởng nhóm hoàn tất. Dùng
46.419 input/3.766 output token, 6 tool call trong 156 giây, giữ Auto và ngân sách cũ.
Đây là một kiểm tra tích hợp có đọc lại nguồn, không phải bằng chứng độ ổn định
thống kê hoặc chất lượng QA trên dataset công khai.

Đợt phục hồi Gemini Low chỉ chọn 156 khóa transport/protocol lỗi, không chọn
theo điểm gold. Đợt Sonnet và đợt Gemini High dùng các cohort riêng; không lấy
câu của model khác ghép vào bảng Gemini Low. Scorer chính thức chỉ chấm đầu ra
có thực, giữ nguyên số câu chưa thử, lỗi và từ chối. Kết quả bổ sung nằm trong
minh chứng ngày 28/11, không xuất thành các bảng lịch sử trên Excel hiện hành.

## Cách Đọc Kết Quả

Mở sheet `00_Tong_quan` để xem phạm vi, sau đó đọc
`05_Ma_tran_thuc_nghiem`. Sheet này có đúng một bảng với tám thực nghiệm,
gồm mục tiêu, dữ liệu, phương pháp, số đo, đánh giá và giới hạn kết luận.
Dữ liệu từng lần chạy, mã lỗi và dấu kiểm toàn vẹn được
lưu trong các file minh chứng liên kết.

Ba khái niệm phải phân biệt:

- **Chạy xong:** quy trình kết thúc và lưu được kết quả.
- **Có đáp án hợp lệ:** câu trả lời qua kiểm tra định dạng và trích xuất; chưa
  đồng nghĩa nội dung đúng.
- **Trả lời đúng:** đáp án khớp nhãn chuẩn theo phép chấm đã công bố. Một câu
  có thể đúng một phần, trả lời sai, hoặc từ chối vì thiếu bằng chứng.

Đối sánh là đo ưu, nhược điểm thực tế, không phải kiểm thử bắt buộc mọi mô
hình đạt 100%. Sửa lỗi thực thi không có nghĩa được sửa nhãn chuẩn, bỏ câu khó
hay đổi kết quả thấp thành đạt. Các hạn chế có ảnh hưởng đến kết luận được
giữ rõ trong workbook.

Tài liệu về thiết kế thực nghiệm, không phải panel "Nghiên cứu nội bộ" trên UI.

- [Bài toán và protocol thực nghiệm](../RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md).
- [Excel ma trận thực nghiệm và tổng hợp nghiên cứu](THEDOCAI_PAPER_REVIEW_MATRIX.xlsx).
- [Minh chứng thực nghiệm ngày 27/11/2026](results/2026-11-27/manifest.json).
- [Protocol quyết định học](LEARNING_DECISION_PROTOCOL.md).
- [Hướng dẫn đánh giá mù](BLIND_REVIEW_GUIDE_2026_10_21.md).
- [Nhãn đánh giá](AI_REVIEW_LABELS_2026_10_21.json).
- [Bằng chứng và kế hoạch nghiệm thu](../reports/acceptance/README.md).

Protocol định nghĩa cách đo; không tự tạo số liệu hay chứng minh ý nghĩa
thống kê. Kết quả lịch sử giữ thời điểm, điều kiện, thất bại và giới hạn ban
đầu. Đối sánh mô hình phải cùng điều kiện, nguồn, top-k và ngân sách phù hợp;
không suy diễn chất lượng từ tên pattern hoặc số ca chạy được.

Các bộ kết quả/phân tích cũ đã chuyển ra [kho lưu](../cleanup/ARCHIVE.md).

## Ma Trận Nghiên Cứu Và Thực Nghiệm

[Workbook](THEDOCAI_PAPER_REVIEW_MATRIX.xlsx) sử dụng đúng tên đề tài:
**Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương
thức và ra quyết định học tập cá nhân**. Phiên bản
`core-research-matrix:v3` có sáu sheet:

| Sheet | Nội dung |
| --- | --- |
| `00_Tong_quan` | Phạm vi, cách đọc, điều kiện đối sánh và trạng thái minh chứng |
| `01_60_Papers` | 60 paper với đầy đủ tác giả, venue, publisher, năm xuất bản và preprint riêng |
| `02_15_Doc_chi_tiet` | 15 phân tích phương pháp, flow, giới hạn và cách kiểm nghiệm |
| `03_5_Mo_hinh_doi_sanh` | SAKT, RAG, ReAct, MM-ReAct và Magentic-One |
| `04_Datasets` | 3 datasets công khai, ghi rõ nguồn, split, quy mô thực dùng và giới hạn |
| `05_Ma_tran_thuc_nghiem` | 8 nhóm thực nghiệm, kết quả thật, phần còn thiếu và receipt |

Sáu nhóm paper gồm đa phương thức, bằng chứng/RAG, Agent tự chủ, phối hợp đa
tác tử, trạng thái/quyết định học tập, và đánh giá/độ tin cậy/an toàn. Một số
bài nền tảng được chọn lại vì vẫn phù hợp; nội dung không còn xoay quanh riêng
Evidence-Critic RAG. Metadata và nguồn gốc được rà, nhưng việc có tên trong
danh mục không phải xác nhận người dùng đã đọc toàn văn hoặc đã tái lập bài.

Năm phương pháp đối sánh đánh giá các phần khác nhau của dự án, không phải
năm model cloud cùng nhiệm vụ. SAKT đo learner-state; RAG đo trả lời có nguồn;
ReAct đo Agent dùng tool; MM-ReAct đo điều phối tool đa phương thức;
Magentic-One đo điều phối lead/chuyên gia. Bản điều chỉnh phải ghi `adapted`,
không được gọi là tái lập nguyên bản. Self-RAG, CRAG và MAIN-RAG chỉ thuộc
related work, không nằm trong phạm vi thực nghiệm hiện hành. Ma trận có tám
nhóm EX01-EX08; loại EX09 là thay đổi phạm vi, không phải kết quả đã chạy.

Datasets chính gồm MultiModalQA, RAGTruth và Cognitive Tutor example subset.
GAIA là hướng đối chiếu trong related work, không thuộc đợt chạy này. Bộ ca nội bộ
TheDocAI là synthetic development, không được tính vào số dataset công khai.
Kết quả retrieval, learner component, policy development, canary và regression
được tách khỏi QA đầu-cuối. Ba trục chính là tác tử tự chủ/phối hợp nhóm, phân tích
học liệu đa phương thức và quyết định học tập cá nhân. Sổ tay và tác vụ học phụ
chỉ kiểm tra tích hợp; phân công, dependency và kết quả của Team vẫn là cốt lõi.

Agent demo giữ Auto; thực nghiệm kiểm soát phải ghim model khả dụng trong
cohort riêng và ghi model thực dùng từng lần gọi. Auto không tạo thêm quota.
Không trộn model, source version, split hoặc coi task completed là root-goal
success. Tập development không trở thành holdout chỉ vì đổi workbook.

Mỗi lượt đo cần source/config hash, IDs/split, model/provider thực dùng,
ngân sách, seed nếu hỗ trợ, metric, lỗi và bằng chứng. Gold chỉ phục vụ chấm,
không được đưa vào đầu vào model. Thống kê ghép cặp theo source/task hoặc
learner và báo cả lỗi, refusal, phần chưa thử, effect size và CI phù hợp.

Bản workbook trước khi thay được sao lưu ngoài repo. Raw predictions,
receipt và kết quả âm giữ nguyên trong [bộ minh chứng](results/2026-11-27/manifest.json).
Các ID/sheet của workbook lịch sử không được tự ánh xạ sang ID mới.
[Manifest hiện hành ngày 28/11](results/2026-11-28/manifest.json) chỉ rõ
`workbook_current_receipt` cho bản workbook đang có. Manifest ngày 27/11 và
các receipt trước đó giữ SHA-256 của phiên bản tại thời điểm đó, không phải
hash của workbook vừa cập nhật. Metadata thư mục không
đồng nghĩa đã thực nghiệm: trạng thái và số liệu phải khớp từng receipt trong
manifest. Không xem việc hoàn tất danh mục 60/15/5 là hoàn tất năm đối sánh.

## Kết Quả Hiện Hành

[Đợt QA V10](results/2026-11-27/controlled_qa_v10_final_summary.json) đã thu đủ
980 lượt thử: 140 câu MultiModalQA development x7 cấu hình, cùng
`gemini-3.8-flash-low`, top5, ảnh nguồn và ngân sách từng ca. Có447 đáp án,
347 từ chối,161 lỗi dịch vụ và25 lỗi protocol; không coi980 lượt thử là980
câu đúng. Điểm EM/F1 vận hành tính toàn bộ140 câu của mỗi cấu hình bằng scorer
chính thức, kèm bootstrap theo117 cụm nguồn. Cả M02/M03/M04/M05 đã có số đo
adapter; chúng không phải tái lập nguyên bản paper hoặc phép đo ổn định toàn
bộ vòng đời Agent Team. Không cấu hình nào được giả định thắng chỉ vì phức tạp hơn.

Workbook đã ghi số liệu V10. SAKT, Critic150, policy development và canary
Auto được báo riêng. [Canary sau sửa phân bổ lease](results/2026-11-27/final_team_fairshare_live_v1.json)
hoàn tất3/3 task với3 worker chồng thời gian trong trần64000 input; giữ riêng
[ca trước sửa còn thiếu task](results/2026-11-27/final_post_parser_two_turns_v1.json).

Các cohort cũ dừng do quota, protocol hoặc transport vẫn giữ biên nhận lịch sử;
không còn là trạng thái đang chạy của V10. Đợt phục hồi186 khóa lỗi được tách
riêng, không ghi đè điểm first-pass, không chọn best-of-two bằng đáp án chuẩn
và không trộn model. Lỗi chưa có đầu ra hợp lệ không trở thành kết quả đúng.
Chưa có bằng chứng learning gain hoặc đánh giá người dùng độc lập.

[Phục hồi V11](results/2026-11-27/controlled_qa_v11_r2_posthoc_attempt2_summary.json)
đã chạy đủ186 khóa lỗi,295 lần gọi mới:15 đáp án,15 từ chối,128 lỗi transport,
28 lỗi protocol. Bản cộng dồn posthoc980 khóa có462 đáp án/362 từ chối/156 lỗi;
không phải một cohort mới hoặc kết quả first-pass. Tổng campaign3254/4060
lần gọi logic; không tự dùng phần còn lại để thử lần ba. Bản workbook lịch sử
và minh chứng giữ kết quả gốc/phục hồi riêng, giữ `scientific_benchmark_complete=false`.

Sau khi được cho phép chạy bổ sung, các đợt dưới đây được lưu riêng, không
thay điểm ở hai bảng chính. Tổng cộng phát sinh 21 lần gọi, đưa campaign lên
3.275/4.060; hiện không còn worker thực nghiệm đang chạy.

| Model / endpoint | Số ca dự kiến | Số ca thực thử | Kết cục |
| --- | --- | --- | --- |
| Gemini Flash Low / production | 156 | 1 | HTTP 429; dừng cohort |
| Sonnet / production | 49 | 2 | Cả hai HTTP 429; dừng cohort |
| Gemini Flash High / production | 49 | 2 | Cả hai HTTP 429; dừng cohort |
| Gemini Flash High / daily | 49 | 8 | Hai có đáp án, hai từ chối, bốn HTTP 503; dừng theo circuit |

Ba đợt 49 ca dự kiến là kiểm chứng nhỏ: bảy câu, một câu mỗi nhóm phương
thức, chạy qua bảy cấu hình. Chúng không phải một đợt 140 câu hoàn chỉnh và
không đủ để công bố bảng đối sánh mới. “Có đáp án” vẫn phải được chấm nội
dung, không được tự ghi là đúng. Việc một số model trả quota không chứng
minh mọi tài khoản đã hết quota. Bốn lỗi 503 ở đợt daily bao gồm lệnh đã gửi
từ worker còn lại trước khi circuit đóng.

Xem [các lượt cloud bổ sung](results/2026-11-27/controlled_qa_final_cloud_attempts_v1.json)
và [chẩn đoán lỗi bộ chạy](results/2026-11-27/controlled_qa_failure_diagnostic_v1.json).
Workbook hiện hành trình bày bằng tiếng Việt, giữ 60/15/5/3 dataset và tám
nhóm EX01-EX08 trên một bảng; chi tiết lượt đầu/phục hồi ở minh chứng. Bản sửa của bộ
chạy đã qua 14 test offline trên host và năm test tích hợp với Guard/M05 đã
khóa trên Python 3.10 trong Docker, không gọi AI trong các test đó. Test
tích hợp phát hiện và đã sửa khác biệt `asyncio.TimeoutError` giữa Python
3.10 và các phiên bản mới. Điều này xác nhận cách xử lý lỗi, không làm cho
các ca model chưa trả lời được trở thành đạt.

## Nguyên Lý Và Quy Trình Thực Nghiệm

### 1. Đánh Giá Đúng Ba Phần Cốt Lõi

Tên đề tài bao gồm ba năng lực khác nhau, vì vậy không dùng một điểm tổng
duy nhất để đại diện toàn hệ thống:

| Năng lực | Cần kiểm tra | Dữ liệu và phép đo |
| --- | --- | --- |
| Phân tích học liệu đa phương thức | Tìm đúng nguồn; đọc văn bản, bảng và ảnh; trả lời dựa vào nguồn | MultiModalQA; Recall/Hit và EM/F1 |
| Tác tử tự chủ và phối hợp nhóm | Chọn công cụ; làm đúng phần việc; phân công, nhận kết quả và tổng hợp | Adapter QA có kiểm soát và kiểm thử sản phẩm riêng |
| Ra quyết định học tập cá nhân | Ước lượng trạng thái học; chọn hành động phù hợp thời lượng, chủ đề và bằng chứng | Cognitive Tutor example subset; AUC/Brier/log loss; bộ ca ràng buộc nội bộ |

Critic được đo riêng bằng RAGTruth. Sổ tay và các tiện ích học không được
dùng thay cho bằng chứng về ba năng lực cốt lõi.

### 2. D01: MultiModalQA

**Đơn vị dữ liệu:** câu hỏi, câu trả lời chuẩn, các nguồn văn bản/bảng/ảnh và
nhãn nguồn hỗ trợ. Dùng tập development công khai, không phải tập kiểm tra
kín chưa từng được xem.

**Đo truy hồi:** lấy 420 câu, 60 câu cho mỗi nhóm `text`, `table`, `image`,
`table+text`, `image+text`, `image+table`, `table+table`. Nhóm cuối là câu cần
kết hợp nhiều bảng, không phải một phương thức mới. Việc lấy mẫu được khóa
với seed `20261127`; không chọn theo điểm đạt được.

Mỗi câu chỉ tìm trong tập nguồn ứng viên chính thức đi kèm câu đó. Đây là
**truy hồi trong tập ứng viên**, không phải tìm trên toàn bộ Wikipedia hay
toàn kho học liệu. Có 3.266 ảnh nguồn trong phép đo truy hồi; không thay ảnh
bằng tên file rồi coi là đọc ảnh. Kênh văn bản sử dụng embedding
`paraphrase-multilingual-mpnet-base-v2`; kênh ảnh dùng `clip-ViT-B-32`.

Các cấu hình truy hồi gồm BM25, dense, kết hợp văn bản và kết hợp đa phương
thức; phép loại bỏ kênh ảnh/bảng giữ nguyên trọng số đã định. Đo ở top-1 và
top-5. Kết quả hiện tại chưa chứng minh kết hợp mọi kênh luôn tốt hơn:
Recall@5 của native hybrid là 65,82%, BM25 là 68,63%; chênh lệch -2,80 điểm
phần trăm, khoảng tin cậy 95% từ -7,29 đến +1,73 điểm phần trăm.

**Đo trả lời:** từ thứ tự ID đã khóa lấy 140 câu, 20 câu mỗi nhóm. Bảy cấu
hình đều nhận cùng 140 ID, tạo 980 cặp câu hỏi-cấu hình. Nguồn top-5 được
khóa trước khi gọi model; không dùng nhãn hỗ trợ để chọn lại nguồn cho đẹp.

Đợt chính dùng `gemini-3.8-flash-low`, nhiệt độ 0. Mỗi cặp có trần chung
64.000 token đầu vào, 6.000 token đầu ra và 180 giây, bao gồm bước trích đáp
án để chấm. Trần mỗi lệnh là 1.536 token đầu ra và tối đa 60 giây; vòng quyết
định của adapter ReAct có thời gian chờ riêng tối đa 30 giây. Ngân sách là
trần sử dụng cộng dồn, không phải mỗi Agent được cấp mới 64.000 token.

### 3. Bảy Cấu Hình QA Thực Sự Làm Gì?

| Mã | Quy trình thực hiện | Phạm vi cần hiểu đúng |
| --- | --- | --- |
| B0 | Chỉ gửi câu hỏi cho LLM, không retrieval, không ảnh | Mốc so sánh chat không có nguồn |
| M02 | Đưa top-5 nguồn vào một lần sinh câu trả lời | RAG điều chỉnh cho cùng model cloud; không huấn luyện lại RAG gốc |
| M03 | Agent quyết định đọc nguồn văn bản, nhận quan sát rồi trả lời; vòng lặp bị chặn bằng ngân sách | ReAct-style chỉ đọc; không cho model này xem pixel ảnh |
| M04 | Vòng quyết định tương tự M03, có công cụ xem ảnh nguồn thật | MM-ReAct-style, dùng năng lực nhìn ảnh của model thay các dịch vụ vision chuyên biệt của bài gốc |
| M05 | Lead tạo sổ nhiệm vụ, tối đa hai chuyên gia có ngữ cảnh riêng, tối đa một phản hồi bổ sung, rồi tổng hợp | Magentic-One-style chỉ đọc; chuyên gia chạy tuần tự dưới cùng bộ quản lý ngân sách |
| P0 | Workflow sản phẩm thu thập bằng chứng và tạo câu trả lời, không dùng Critic | Phép loại bỏ Critic để so với P1 |
| P1 | Cùng đường bằng chứng, thêm Critic, sửa có giới hạn và cổng kiểm tra citation | Đo ảnh hưởng của kiểm chứng trong điều kiện bị giới hạn |

M03 có tối đa ba lần quyết định và một lần trả lời. M05 có một lần lập kế
hoạch, một hoặc hai lần chuyên gia, tối đa một lần phản hồi và một lần tổng
hợp. Không tự động gọi lại cả nhóm sau mỗi tin nhắn.

Các adapter chỉ chọn trong năm nguồn đã cấp, không truy cập web, terminal,
file tùy ý hoặc thêm nguồn ngoài. M05 trong phép đối sánh này **không phải
Agent Team của sản phẩm**. Agent Team thật có task store, claim độc quyền,
lease ngân sách, worker đồng thời và công bố kết quả sau commit. Hai phép
kiểm tra bổ sung cho nhau nhưng không được gọi là cùng một thực nghiệm.

P0/P1 dùng mã workflow sản phẩm được khóa, nhưng thay lưu trữ bằng repository
trong bộ nhớ và thay retrieval bằng bộ nguồn cố định để kiểm soát đầu vào.
Vì vậy đây không phải kiểm thử đầu-cuối đầy đủ của API, cơ sở dữ liệu, stream
và trình duyệt. Mọi baseline điều chỉnh đều ghi rõ khác biệt với bài gốc;
không tuyên bố đã chạy nguyên framework hay tái lập đúng điểm của paper.

### 4. Một Ca QA Đi Qua Những Bước Nào?

1. Kiểm tra ID câu hỏi, nguồn top-5, ảnh và phiên bản mã bằng hash.
2. Khởi tạo ngữ cảnh mới và một bộ quản lý ngân sách chung cho cặp câu-cấu hình.
3. Chạy quy trình của cấu hình, ghi số lần gọi, model thực dùng, token và thời gian.
4. Nếu có câu trả lời công khai, gọi một bộ trích đáp án chung bằng cùng model.
5. Bộ trích chỉ nhìn câu hỏi và câu trả lời vừa sinh; không được thấy đáp án
   chuẩn hay nguồn để tự trả lời lại thay model chính.
6. Kiểm tra các đoạn trích thực sự tồn tại trong câu trả lời; không được bịa
   thêm đáp án để điểm tăng. Danh sách rỗng được ghi là từ chối/không có đáp án.
7. Chấm bằng scorer chính thức của MultiModalQA, rồi tổng hợp toàn bộ mẫu.

**EM** đo khớp chính xác sau chuẩn hóa của scorer. **F1** đo độ giao nhau của
các thành phần đáp án theo scorer; có thể ghi nhận đúng một phần. Đây không
phải một LLM khác tự đánh giá cảm tính là câu trả lời hay. Gold chỉ tham gia
chấm, không nằm trong đầu vào producer hoặc bộ trích.

Bảng chính dùng mẫu số 140 cho mỗi cấu hình. Khi còn lỗi dịch vụ, EM/F1 được
gọi là **điểm vận hành trên toàn bộ mẫu**: ca lỗi/từ chối không có dự đoán hợp
lệ, và số ca lỗi được công bố cạnh điểm. Không bỏ ca lỗi để tính riêng trên
các câu dễ chạy, cũng không diễn giải điểm này là độ đúng thuần của model.
Chất lượng citation không được tự suy ra từ EM/F1; thiếu phép chấm citation
độc lập thì không ghi đã đo precision/recall citation.

### 5. D02: RAGTruth Và Kiểm Chứng

Chọn 150 nguồn QA khác nhau từ official test, mỗi nguồn một phản hồi đã có
trong dữ liệu. Không chọn câu dựa vào việc phản hồi đúng hay sai. Critic nhận
nguồn đầy đủ và phản hồi, không thấy nhãn lỗi; giới hạn nguồn 16.000 ký tự,
không cắt bớt nguồn dài rồi vẫn coi là nguồn đầy đủ.

Đợt này ghim `claude-sonnet-4-6`, trần 30.000 token vào, 3.200 token ra,
180 giây. Nhãn dương nghĩa là phản hồi có lỗi cần phát hiện. Chấm ở mức
**phản hồi**, không tuyên bố định vị đúng từng span lỗi.

Kết quả: 23 ca phát hiện đúng, 38 báo động nhầm, một bỏ sót và 88 ca xác định
đúng là không lỗi. Precision 37,70%, recall 95,83%, F1 54,12%. Critic bắt được
phần lớn lỗi nhưng còn quá nhiều báo động nhầm. Accuracy 74,00% thấp hơn mốc
luôn chấp nhận 84,00% trên tập lệch nhãn; vì thế không được kết luận Critic
vượt mọi baseline chỉ nhờ recall cao. Có 24 nguồn dương và 126 nguồn âm.

### 6. D03: Trạng Thái Người Học

Dùng file `ct.csv` của kho ví dụ Cognitive Tutor: 16.857 tương tác,
587 người học và 12 kỹ năng. Đây là example subset có nguồn công khai, không
phải toàn bộ bộ Cognitive Tutor hay một official test split.

Chia **theo người học**, seed `20261127`: 352 người train với 10.074 tương
tác, 117 người development với 3.449 tương tác, 118 người test với 3.334
tương tác. Cùng người không xuất hiện ở hai tập. Khi dự đoán một lần làm
bài, chỉ dùng các tương tác trước đó; chưa được thấy kết quả hiện tại hoặc
tương lai. Nhãn vừa quan sát chỉ được cập nhật sau khi đã dự đoán.

SAKT được tái triển khai bằng PyTorch và huấn luyện trên CPU. Chọn checkpoint
bằng log loss development; dừng sau 40 epoch, chọn epoch 32, khóa checkpoint
rồi mới suy luận test. So sánh cùng split với prior, lịch sử trả lời,
logistic và bộ ước lượng Beta của sản phẩm.

| Phương pháp | AUC cao tốt hơn | Brier thấp tốt hơn | Log loss thấp tốt hơn |
| --- | --- | --- | --- |
| SAKT | 0,748469 | 0,196318 | 0,575404 |
| Logistic lịch sử | 0,708401 | 0,210348 | 0,607732 |
| Beta sản phẩm | 0,661616 | 0,227621 | 0,646094 |

SAKT tốt hơn theo các điểm đo này; Beta có lợi thế đơn giản và giải thích
được nhưng không được trình bày là vượt SAKT. Dữ liệu đã được xem trong phát
triển, chỉ một seed/cấu hình; đây không phải bằng chứng tổng quát hay holdout
mới. Dự đoán đúng lần làm bài tiếp theo cũng chưa chứng minh khuyến nghị
giúp người học tiến bộ.

### 7. Quyết Định Học Và Agent Team Thật

Bộ ca quyết định gồm 32 tình huống từ tám mẫu phát triển nội bộ. Chấm việc
tuân thủ chủ đề, thời lượng, mức tin cậy, nguồn và yêu cầu duyệt; không dùng
nó thay đánh giá chuyên gia sư phạm. Product policy đạt 32/32 ràng buộc,
LLM-only 25/32, weakest-only và due-first cùng 4/32. Kết quả cao trên bộ ràng
buộc phát triển không chứng minh phương pháp học tối ưu hoặc learning gain.

Kiểm thử sản phẩm dùng workspace thư viện mini, dữ liệu chính sách, bảng
thiết kế và ảnh thật trong workspace. Agent riêng phải đọc nguồn được cấp;
Team phải phân ba việc độc lập, có ba worker chồng thời gian, lưu ba kết quả
và câu tổng hợp. Lượt Team sau sửa phân bổ ngân sách hoàn tất 3/3 task,
dùng 45.235 token vào, 3.016 token ra và sáu tool call, dưới trần root.

Đây là kiểm tra tích hợp trên dữ liệu dựng cho phát triển, không phải nhiều
mẫu độc lập đủ chứng minh độ ổn định tổng quát. Trạng thái hoàn tất task
không tự nâng thành đạt kiểm chứng nguồn: receipt vẫn có đánh giá ngữ nghĩa
chờ duyệt và cảnh báo một phần về nguồn. Không che các cảnh báo này bằng
nhãn xanh “đạt toàn bộ”.

### 8. Sai Số, Lỗi Dịch Vụ Và Chạy Lại

Khoảng tin cậy QA dùng bootstrap ghép cặp theo 117 cụm nguồn, 10.000 lần
lấy lại mẫu, seed `20261127`; không coi 980 cặp là 980 câu độc lập. Phép đo
learner gom theo người học. Các khoảng tin cậy là phân tích khám phá, chưa
điều chỉnh đa kiểm định; không tự suy ra quan hệ nhân quả từ một lần chạy.

Lượt đầu và lượt chạy lại luôn có ID, model, nguồn, cấu hình và biên nhận
riêng. Bản cộng dồn chỉ thay các khóa đã thất bại theo quy tắc công bố trước,
không chọn lần có điểm cao nhất bằng gold. Đổi model hoặc endpoint tạo đợt
riêng, không ghép thành một bảng “cùng điều kiện” rồi xóa lịch sử.

Trong bản cộng dồn sau lượt phục hồi, 128 lỗi dịch vụ gồm 95 HTTP 503
`UNAVAILABLE`, 29 timeout được ghi đúng và bốn ca không có HTTP response.
Trong 28 ca ghi protocol, 23 ca có dấu vết timeout ngoài adapter nhưng bị
phân loại sai do `CancelledError`; năm ca M05 bị mất mã lỗi phương pháp chi
tiết. Bản sửa giữ riêng hủy yêu cầu, timeout và lỗi cấu trúc, không nới cổng
kiểm chứng hoặc tự dựng đáp án. Sửa phân loại không làm các ca này trở thành
trả lời đúng; kết quả gốc được giữ nguyên.

Metadata quota chỉ là thông tin khả dụng gần nhất, không bảo đảm lệnh sinh
kế tiếp thành công. HTTP 429, 503 và timeout khác nhau; không được nói mọi
tài khoản đều hết quota chỉ từ một lỗi. Không có thông tin reset thì không
tự bịa thời điểm phục hồi. Đợt bị dừng trước đủ mẫu phải ghi rõ số đã chạy,
số chưa chạy và không công bố điểm đầy đủ như thể mọi ca đã hoàn tất.
