# Báo cáo tổng hợp hệ thống và kết quả thực nghiệm

**Ngày:** 23/10/2026  
**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.

**Bổ sung sau snapshot bàn giao ban đầu:** Đã sửa nguồn Chat không được dẫn,
chặn kết luận phủ định toàn nguồn chưa kiểm đủ, sửa chủ đề/thời lượng học và
làm trơn hồ sơ Beta(1,1). Có thực nghiệm Cognitive Tutor trên 16.857 tương tác:
test Brier cũ 0,2763, Beta 0,2328, logistic 0,2152. Trên 32 ca ràng buộc,
Agent/ranker đạt 32/32, LLM cố định 29/32; bản ranker v10 kiểm riêng 32/32.
Regressions liên quan 104 đạt, lượt chốt 55/55; frontend có thêm 7/7 test
citation, TypeScript/lint/build đạt. Các lượt này không thay lượt full cũ
hoặc chứng minh đã sửa mọi output live. Xem [báo cáo bổ sung](../history/LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md)
và [protocol](../../research/LEARNING_DECISION_PROTOCOL.md) để đọc đúng phạm vi,
checksum và giới hạn. Nội dung đo trước bổ sung bên dưới giữ nguyên lịch sử.

## 1. Phạm vi đã triển khai

TheDocAI hỗ trợ lưu và phân tích học liệu văn bản, PDF/Office, bảng, ảnh và
audio; YouTube khai thác transcript. Hỏi đáp có nguồn, tác vụ ôn tập, bộ nhớ,
quản lý model và xuất audio/video là các chức năng của web. Video đầu vào bị
vô hiệu hóa; tạo video đầu ra không đồng nghĩa đã có hiểu video đầu vào.

Kiến trúc gồm điều phối, thu thập bằng chứng, kiểm chứng và quyết định học tập
có điều kiện. OCR, ASR, truy hồi và tạo bài tập là tool/service. Workflow có
trạng thái bền vững, quyền workspace, ngân sách, trace và phục hồi. Hệ thống
không huấn luyện mô hình nền mới; đóng góp đề xuất là cách điều phối và kiểm
chứng, cần được đo thay vì suy ra từ số lượng tính năng hoặc Agent.

## 2. Kiểm tra sản phẩm

| Phạm vi | Kết quả có bằng chứng |
|---|---|
| Backend sau vá bảng cuối | 1.416 đạt, 1 bỏ qua, không test lỗi; hash app/test/evaluation giữ nguyên. Có dựng MP4 thật bằng fixture; ca bỏ qua cần opt-in live podcast riêng |
| Frontend | TypeScript, lint, build 3.982 modules đạt; 36/36 test đạt; production audit 0 lỗ hổng |
| Browser đăng nhập thật | 16/16 màn desktop/mobile đạt với hai tài khoản tạm; kiểm quyền/thu hồi quyền, download, xác nhận xóa, theme/ngôn ngữ, logout |
| Chat 12 ca ngày 23/10 | 9/12 đạt script; không có lỗi SSE. Ca CSV có điểm grounding thấp; ca ảnh bị tiêu chí từ khóa sai; câu tổng hợp có bảng bị cắt dở |
| Sửa sau Chat | Chặn hàng bảng thiếu dấu đóng/cột, không flatten draft bị cắt thành partial answer. Nhóm liên quan đạt 192 test, đã nằm trong lượt full 1.416 đạt; API riêng sau sửa ghi ở phần bổ sung |
| Media lưu từ lượt 21/10 | MP3 370,872 giây, MP4 241,084 giây/15 ảnh; đã tải/giải mã. Không coi file cũ là video vừa tạo bằng renderer mới |

Trong lượt này đã sửa gate citation thừa, hàng bảng unverifiable và bảng cắt
dở. Không đổi verdict thành supported để qua test. Ca ảnh thật là tháp bên hồ,
không đủ nguồn xác nhận địa danh; việc không lặp nhãn “Vạn Lý Trường Thành”
của câu hỏi là hành vi đúng, không được ép model nhận sai để đạt từ khóa.

Lượt backend cuối mất 447,70 giây theo pytest; source app/test/evaluation
trước/sau cùng SHA-256 `89a4ce936a01dd85ce49678f2b0ffb2052cb72e99b4cf218cb476328b7c9ab20`.
XML: `20261023_submission_final_round/backend.xml`; manifest từng giai đoạn:
`20261023_submission_final_round/stages.json`. Không cộng 192 test giao nhau
vào tổng 1.416. Một cảnh báo FAISS/NumPy còn lại không phải failure.

**API sau vá:** chạy lại riêng ba ca, **1/3 đạt tiêu chí script**, không lỗi SSE,
source giữ nguyên. CSV mất 37,4 giây, faithfulness proxy 0,47: đếm đúng 50 mỗi
lớp, nhưng nói metadata không có phát biểu về separability là quá rộng. File
gốc có câu "One class is linearly separable from the other 2" nhưng không nêu
tên lớp; thiếu bằng chứng về tên không đồng nghĩa nguồn không nói về tính chất.
Ca ảnh với prompt cũ bị từ chối sau 97,6 giây. Ca tổng hợp trả bảng hoàn chỉnh,
ẩn hàng chưa xác minh, đạt tiêu chí script sau **142,4 giây**; đây là partial
answer, chưa chứng nhận đúng mọi mệnh đề hoặc đạt SLO.

Sau lượt full, chỉ sửa harness ảnh thành câu hỏi trung lập và lưu prompt thực
trong output. Xuất review lượt cũ vẫn giữ prompt cũ. Regression harness đạt
**36/36**, không cộng vào 1.416; code sản phẩm/Critic không đổi. Kết quả hỏi ảnh
trung lập được lưu riêng, không ghép thành 12/12 từ nhiều lần chạy.

Lượt ảnh trung lập đạt **1/1 tiêu chí script**, hai citation, mô tả logo và tòa
tháp bên hồ, không ép địa danh; 72,9 giây. App/runner giữ nguyên hash. Phạm vi
chỉ là ca ảnh trên kho có sẵn; `summary.passed=false` vẫn giữ vì runner yêu cầu
upload mới để đánh dấu toàn lượt upload-to-chat đạt. Không sửa field này để
làm đẹp thống kê. Evidence: `full_flow_55/20261023_submission_native_neutral/`.
Một mô tả suy đoán độ ẩm trong output chưa được xác minh độc lập; pass script
không đồng nghĩa mọi chi tiết diễn giải đều đúng.

## 3. Dữ liệu và thực nghiệm

| Dataset | Quy mô và loại dữ liệu | Phạm vi đo |
|---|---|---|
| MultiModalQA | 29.918 câu; văn bản, bảng, ảnh; 23.817 train/2.441 dev/3.660 test | Truy hồi trong candidate set từng câu, không phải hỏi đáp toàn corpus |
| RAGTruth | 17.790 response từ 2.965 nguồn; có annotation ảo giác | Phát hiện ở mức response; không thay thế đánh giá word/span gốc |

**RAGTruth test:** chọn trước 30 nguồn QA khác nhau, một response mỗi nguồn,
seed 20261023; không chọn theo nhãn. Các nguồn test không trùng train. Giữ
nguyên checksum dữ liệu, Critic v9/prompt v8, model `gemini-3.1-flash-lite` và
toàn bộ source. Chạy đủ 30/30, không lỗi provider, không thay model/source/code.

| Chỉ số chính | Kết quả |
|---|---:|
| Precision | 35,71% |
| Recall | 83,33% |
| F1 | 50,00% |
| TP / FP / FN / TN | 5 / 9 / 1 / 15 |

Model phát hiện 5/6 mẫu dương nhưng báo nhầm 9/24 mẫu âm. Độ đúng tổng thể
66,67%, thấp hơn control luôn chấp nhận 80% trên mẫu lệch lớp này; vì thế không
dùng accuracy riêng để tuyên bố tốt. Đây là kiểm module trên subset test nhỏ,
không phải chứng minh kiến trúc tốt hơn paper. Quy tắc gold loại `implicit_true`
đã khóa từ trước; phân tích hậu kiểm dùng mọi annotation cho F1 47,62% được
lưu riêng, không thay điểm chính. Không chỉnh Critic theo các output test này.

Một lượt thăm dò tiếp theo dùng `gemini-3.8-flash-high` trên cùng 30 ID chỉ có
9 output hợp lệ và 21 lỗi quota/provider. Không dùng điểm trên chín mẫu còn lại
để so sánh thắng/thua hoặc ghép với model Lite thành một lượt hoàn tất.

**MultiModalQA:** lượt đầu 140 câu dev dừng sau 30 phút, chưa có prediction;
không báo metric từ lượt lỗi. Sau sửa cách tìm file, lượt mới hoàn tất 140 câu
(20 mỗi nhóm), 1.266 ảnh, không thiếu file; hash code giữ nguyên. Giữ seed,
mẫu, nội dung ảnh và trọng số, ghi riêng cấu hình bốn luồng CPU.

| Truy hồi trên cùng candidate set | Recall@5 | Hit@5 |
|---|---:|---:|
| BM25 | 65,83% | 81,43% |
| Vector văn bản | 68,89% | 87,14% |
| Kết hợp văn bản có trọng số | 68,89% | 88,57% |
| Kết hợp văn bản + ảnh/bảng | 65,17% | 84,29% |

Chênh lệch Recall@5 là **-3,73 điểm phần trăm**, khoảng bootstrap 95%
**[-10,18; +2,61]**; tốt hơn ở 18 câu, kém ở 25, bằng ở 97. Phân tích theo câu
chỉ là thăm dò, chưa hiệu chỉnh nguồn dùng chung hoặc nhiều phép so sánh.
Nhóm chỉ ảnh tăng từ 45% lên 72,5%, nhưng chỉ văn bản giảm 77,5% xuống 25%.
Fusion cố định hiện không cải thiện chung; cần nghiên cứu chọn/hiệu chỉnh kênh
theo câu hỏi, không suy rằng cứ thêm modality hoặc Agent là tốt hơn. Chưa đổi
trọng số để làm đẹp kết quả này. Đây chưa phải đo đáp án QA hoặc corpus đầy đủ.

Evidence: `20261023_submission_mmqa_io_retry/20261023T085334Z/`,
`20261023_submission_mmqa_analysis/analysis.json`.

## 4. Đối sánh cục bộ

Ba câu văn bản/bảng/ảnh trên cùng kho Enriched, cùng model Lite và top-k 5;
tám cấu hình chạy đủ **24/24 output, không lỗi provider**, hash code giữ nguyên.
Đây là smoke/ablation chức năng trên ba câu, không phải benchmark hai dataset.

| Cấu hình | Tên đầy đủ | Token F1 | Citation F1 | Median thời gian |
|---|---|---:|---:|---:|
| B0 | LLM không truy hồi | 0,079 | 0,000 | 5,1 s |
| B1 | BM25 + LLM | 0,191 | 0,111 | 3,1 s |
| B2 | Vector RAG | 0,168 | 0,133 | 3,5 s |
| B3 | Hybrid RAG sản phẩm | 0,176 | 0,133 | 25,6 s |
| P0 | Điều phối + Evidence, không Critic | 0,126 | 0,267 | 14,0 s |
| P1 | Evidence + Critic có giới hạn | 0,122 | 0,133 | 26,2 s |
| P2 | Thêm quyết định học tập khi cần | 0,172 | 0,244 | 37,8 s |
| P3 | Điều phối DAG + kiểm chứng | 0,202 | 0,333 | 20,5 s |

Một câu bảng của cấu hình có Critic bị từ chối; không gọi 24/24 output là
24 câu đúng. Token F1 bị ảnh hưởng bởi câu trả lời dài so với đáp án ngắn.
Citation F1 ở đây chỉ khớp document/locator, không chứng minh entailment.
Điểm faithfulness do chính Critic trả về không phải đánh giá độc lập. Chi phí
0 trong runner là thiếu hạch toán, không được báo là miễn phí. P2 không có bài
toán learner ở ba câu này; không suy ra chất lượng quyết định học tập.

## 5. Kết luận

Đã có sản phẩm tích hợp và bằng chứng kiểm thử có thể trình diễn. Thực nghiệm
cho thấy bộ kiểm chứng tìm được nhiều lỗi nhưng còn báo nhầm và tăng thời gian;
chưa có bằng chứng kiến trúc vượt các phương pháp nghiên cứu hiện có. Không
gọi tám cấu hình nội bộ là năm mô hình paper đã tái lập. Đánh giá AI 32 mẫu
không phải chấm mù của thành viên, nhãn chuyên gia hoặc bằng chứng learning gain.

Nhóm bàn giao ứng dụng, báo cáo và minh chứng theo phạm vi đã kiểm. Việc kiểm
thử chưa bao phủ đủ 55 tiêu chí live, scanner production, soak/load hoặc
OAuth/OTP bên ngoài; chưa bảo đảm mọi đầu ra LLM đều chính xác. Các nội dung
này được ghi là giới hạn, không coi là đã hoàn tất chỉ từ số lượng test đạt.

**Minh chứng:** [Bàn giao chi tiết](FINAL_HANDOFF_2026_10_21.md),
[Protocol](../../RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md),
`server/evaluation/results/20261023_submission_*`,
`server/evaluation/results/full_flow_55/20261023_submission_*`.

## Phụ lục biểu đồ

Các biểu đồ đọc trực tiếp artifact JSON; cỡ mẫu và phạm vi được ghi trên hình.
Lệnh tái tạo nằm trong `scripts/plot_submission_evidence.py`.

![Ma trận nhầm lẫn trên 30 response test RAGTruth](submission_figures_20261023/ragtruth_test_confusion.png)

![Token overlap và thời gian trên ba câu chạy thử cục bộ](submission_figures_20261023/local_smoke_quality_latency.png)

![Truy hồi candidate trên 140 câu dev MultiModalQA](submission_figures_20261023/multimodalqa_dev_retrieval.png)
