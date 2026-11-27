# Phương Pháp Đánh Giá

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
Manifest chỉ rõ `workbook_current_receipt` cho bản workbook đang có; các receipt
trước đó giữ SHA-256 và bản sao lưu của từng phiên bản. Metadata thư mục không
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
lần gọi logic; không tự dùng phần còn lại để thử lần ba. Workbook đã ghi
kết quả gốc và phần phục hồi riêng, giữ `scientific_benchmark_complete=false`.
