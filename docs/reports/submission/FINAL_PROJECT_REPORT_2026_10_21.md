# Tổng hợp dự án và kết quả thực nghiệm

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ trong việc ra quyết định và phân tích dữ liệu đa phương thức.  
**Ứng dụng:** Hỗ trợ phân tích học liệu và đề xuất hành động học tập.  
**Ngày:** 21/10/2026. Bản tổng hợp theo bằng chứng đã lưu, chưa phải chứng nhận nghiệm thu của giảng viên.

**Bổ sung:** kiểm tra và giới hạn cập nhật đến 23/10/2026.

**Dùng khi nộp:** [Bản chốt 23/10](SUBMISSION_STATUS_2026_10_23.md) và
[tuần 9 ngắn gọn](../weekly/WEEK_09_RESEARCH_PROGRESS_REPORT.md). Các bảng trong bản
tổng hợp này giữ những lượt lịch sử có ngày; kết quả cũ không tự trở thành
kết quả của bản vá mới. Lượt RAGTruth test mới đạt F1 50% trên 30 nguồn,
không dùng F1 80% của mẫu train cân bằng làm kết quả test.

## 1. Bài toán và phạm vi

Người học có tài liệu văn bản, bảng, hình ảnh và audio, cần đặt câu hỏi, đối chiếu
nguồn và tạo nội dung ôn tập. Hệ thống cần lựa chọn công cụ phù hợp, quản lý trạng
thái thực thi và chỉ kết luận trong phạm vi bằng chứng có thể kiểm tra.

Nhóm không xây dựng mô hình nền từ đầu. Nhóm phát triển kiến trúc điều phối trên
LLM có sẵn, kết hợp truy hồi, công cụ xử lý học liệu và kiểm chứng từng mệnh đề.
Khả năng nhận nhiều loại file hoặc có nhiều Agent không tự nó là đóng góp mới.
Đóng góp đề xuất cần được kiểm chứng bằng đối sánh và ablation.

## 2. Hệ thống đã triển khai

- Frontend React/TypeScript; backend FastAPI; PostgreSQL/pgvector, Redis,
  Celery và MinIO; đồ thị kiến thức và bộ nhớ có phạm vi truy cập.
- Tải và xử lý PDF/Office/văn bản/bảng/ảnh/audio; video đầu vào bị vô hiệu hóa,
  YouTube khai thác transcript. Khả năng tạo video đầu ra là chức năng riêng.
- Chat có ba chính sách nguồn: chỉ AI, chỉ học liệu và học liệu kết hợp AI.
  Định tuyến thực thi đơn giản/RAG/đa tác tử không phải thêm ba mode nghiên cứu vào UI.
- Coordinator lập kế hoạch có giới hạn; Evidence Agent chọn đường truy hồi;
  Critic kiểm từng mệnh đề; Learning Decision chạy khi yêu cầu cần cá nhân hóa.
  OCR, ASR, retrieval, tạo quiz và TTS vẫn là tool/service, không gắn nhãn Agent.
- Workflow lưu run/step/evidence, ngân sách, lease/idempotency, trace và outbox;
  có kiểm quyền workspace, từ chối thiếu nguồn và phê duyệt hành động theo policy.
- Xưởng học tập có 16 dạng tác vụ, xem kết quả theo loại, xuất văn bản/audio/video.

## 3. Dữ liệu và cách đánh giá

Số liệu quy mô dưới đây lấy từ manifest cục bộ, không phải số mẫu đã thực nghiệm.

| Dataset | Quy mô đã thống kê | Đặc trưng | Phép kiểm đã chạy |
|---|---|---|---|
| MultiModalQA | 29.918 câu: train 23.817, dev 2.441, test 3.660 | Văn bản, bảng, ảnh; câu hỏi cần một hoặc nhiều nguồn | 280 câu dev cân bằng bảy nhóm modality; truy hồi trong candidate set của từng câu |
| RAGTruth | 17.790 response, 2.965 nguồn; train 15.090, test 2.700 response | QA, tóm tắt và Data2txt; có nhãn đoạn nội dung không được nguồn hỗ trợ | 20 response QA từ train, cân bằng 10 mẫu mỗi lớp; phát hiện ở mức response |

Manifest: `server/evaluation/manifests/public_datasets.json`, gồm revision và SHA-256.
Hai dataset không đánh giá hiệu quả học tập cá nhân, audio hay tiếng Việt.

Các cấu hình nội bộ gồm LLM trực tiếp, BM25 + LLM, vector RAG, RAG sản phẩm,
điều phối chưa có Critic, thêm Critic, thêm quyết định học tập có điều kiện và
workflow DAG. Đây là đối sánh/ablation của hệ thống, **không phải đã tái lập đủ
năm mô hình paper** theo yêu cầu giảng viên.

Recall@5 đo tỷ lệ bằng chứng gold được tìm trong năm kết quả đầu. Precision,
Recall và F1 của Critic đo phát hiện response thiếu căn cứ. Độ đúng nội dung,
trích dẫn, từ chối, thời gian và lỗi provider phải được báo riêng. Scorer list
EM/F1 MultiModalQA đã có adapter nhưng chưa có kết quả QA held-out chính thức.

## 4. Kết quả đã có

| Phép kiểm | Kết quả và giới hạn |
|---|---|
| Backend chốt 23/10 | **1416 passed, 1 skipped**, không failure; app/test/evaluation Python giữ nguyên hash. Skip là live podcast opt-in riêng; gồm bản vá bảng cắt dở và dựng MP4 thật bằng fixture. Evidence: `20261023_submission_final_round/` |
| Backend trước lượt chấm AI | 1.349 passed, 1 skipped; code không đổi trong lượt. Bản sửa phát sinh sau đó có lượt kiểm riêng trong báo cáo bàn giao |
| Backend full sau chấm AI | 1.396 passed, 2 timeout FFprobe, 1 skipped; source thay đổi trong lượt, chưa phải regression đóng băng đạt |
| Kiểm lại hai ca media lỗi | 2 passed khi chạy riêng, không tăng deadline/bỏ assertion; source trước/sau không đổi. Không ghép thành full suite đạt |
| Kho tải mới | 10/10 tài liệu Enriched; 30 job xử lý hoàn tất. Có hai lượt chờ timeout, không đạt bằng chứng latency/SLO |
| Chat trên kho Enriched | 12/12 tiêu chí script đạt; đọc nguồn bằng AI phát hiện thêm vấn đề, không gọi là 12/12 câu hoàn toàn đúng |
| Xem kết quả học tập | 32/32 màn desktop/mobile thuộc 16 loại output có sẵn từ nhiều lần chạy; không gộp thành một batch 16/16 |
| Media thực | MP3 370,872 giây; MP4 241,084 giây, 15 ảnh. Đã tải và giải mã; chưa có đánh giá người nghe/chuyên gia từng nội dung |
| MultiModalQA dev | Recall@5 fusion ảnh/bảng 65,36%, thấp hơn weighted text 70,89%; source chưa đóng băng toàn lượt |
| RAGTruth train pilot | Critic phiên bản trước đạt F1 0,80 trên 20 mẫu; không gán điểm này cho phiên bản sửa mới |
| Đối sánh ba câu smoke | 24 lượt trên tám cấu hình còn 1 lỗi quota và 2 từ chối; manifest invalid, chưa dùng kết luận khoa học |
| API kiểm lại 23/10 | 6/6 ca qua tiêu chí script trên kho Enriched có sẵn; source giữ nguyên, dùng Auto. Đọc nội dung vẫn thấy citation/diễn đạt cần cải thiện; không phải 6/6 câu hoàn toàn đúng |
| Regression bản cuối | 226 test liên quan đạt. Kiểm riêng một câu CS229/scaling với Critic v8 giữ được giới hạn coverage, nhưng vẫn có hàng thiếu bằng chứng; 108,8 giây, không chứng nhận SLO |
| Rà soát AI riêng | Đã chấm 32 mẫu; nhãn có rationale và hash. Không phải chấm người thật hoặc đánh giá độc lập |

Kết quả truy hồi đa phương thức hiện là kết quả âm ở mức tổng thể; không đủ cơ
sở nói kiến trúc mới vượt các phương pháp nền. Điểm Critic và các tiêu chí chức
năng không thay thế câu trả lời end-to-end trên tập test khóa.

## 5. Các sửa đổi sau rà soát

Đã sửa lỗi bỏ sót câu trả lời ngắn có citation, schema review của tác vụ học tập,
ngân sách evaluation khác Chat và cân thời lượng MP4. Rà soát AI tiếp tục phát
hiện lỗi coi sự vắng mặt trong đoạn trích là sự vắng mặt trong toàn tài liệu;
đã bổ sung phân loại factual và prompt có giới hạn coverage. Ca thử bảng cũ
được sửa phạm vi nguồn cho nhất quán. Kết quả cũ không bị ghi đè thành pass.

## 6. Kết luận và giới hạn

Nhóm đã có hệ thống tích hợp có thể trình diễn các luồng đã kiểm, cùng công cụ
lưu bằng chứng và phân tích lỗi. Chưa đủ cơ sở xác nhận nghiệm thu toàn bộ sản
phẩm, SLO production hoặc claim khoa học vượt baseline. Nhãn AI không thay người
thứ hai, nhãn chuyên gia và benchmark chính thức. Cần thống nhất với giảng viên
phạm vi nghiệm thu dựa trên bằng chứng này; không cam kết điểm số.

**Tài liệu đối chiếu:** [Bàn giao và raw evidence](FINAL_HANDOFF_2026_10_21.md),
[Rà soát AI từng mẫu](AI_ASSISTED_REVIEW_2026_10_21.md),
[Protocol](../../RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md),
[Kịch bản demo và phân công](../../research/FINAL_WEEK_DEMO_AND_DEFENSE.md).
