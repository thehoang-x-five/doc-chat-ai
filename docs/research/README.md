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
| `05_Ma_tran_thuc_nghiem` | 9 nhóm thực nghiệm, kết quả thật, phần còn thiếu và receipt |

Sáu nhóm paper gồm đa phương thức, bằng chứng/RAG, Agent tự chủ, phối hợp đa
tác tử, trạng thái/quyết định học tập, và đánh giá/độ tin cậy/an toàn. Một số
bài nền tảng được chọn lại vì vẫn phù hợp; nội dung không còn xoay quanh riêng
Evidence-Critic RAG. Metadata và nguồn gốc được rà, nhưng việc có tên trong
danh mục không phải xác nhận người dùng đã đọc toàn văn hoặc đã tái lập bài.

Năm phương pháp đối sánh đánh giá các phần khác nhau của dự án, không phải
năm model cloud cùng nhiệm vụ. SAKT đo learner-state; RAG đo trả lời có nguồn;
ReAct đo Agent dùng tool; MM-ReAct đo điều phối tool đa phương thức;
Magentic-One đo điều phối lead/chuyên gia. Bản điều chỉnh phải ghi `adapted`,
không được gọi là tái lập nguyên bản. Self-RAG, CRAG và MAIN-RAG vẫn nằm trong
related work và ba mục đối sánh RAG bổ sung, không bị xóa vì dự án rộng hơn.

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

Trạng thái hiện hành: SAKT và Critic150 đã có phép đo thành phần; các canary
Agent/Team và ảnh sau sửa có kết quả được lưu. EX02 QA được chốt
`INCOMPLETE_NO_RETRY`, không còn đang chạy; M02 đã thử nhưng chưa đủ cohort,
M03/M04/M05 vẫn chưa có đối sánh. Xem [biên nhận đóng QA](results/2026-11-27/public_qa_no_retry_closure_v1.json)
và [kết quả chạy lại lõi](results/2026-11-27/final_current_core_repeat_v2.json).

Đợt tiếp tục sau đó: M03/M04/M05 đã có adapter read-only điều chỉnh theo paper,
nhưng pilot V7 dừng do hợp đồng JSON có fence, chưa phải đối sánh hoàn tất.
Wrapper định dạng V8 đã qua108 bài kiểm tra offline; chưa gọi AI cho V8 và
đang chờ xác nhận chạy đợt mới140 câu x7 cấu hình. Workbook ghi
`PREPARED_AWAITING_EXECUTION_APPROVAL`, không phải đang chạy hoặc đã đạt.
Xem [biên nhận chuẩn bị](results/2026-11-27/public_qa_v8_prepared_only_v1.json).
