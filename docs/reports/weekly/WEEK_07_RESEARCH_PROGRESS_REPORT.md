# TUẦN 7 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân  
**Ngày cập nhật:** 28/09/2026

## 1. Yêu cầu/góp ý của giảng viên từ tuần trước

- Xác định bộ dữ liệu dùng để đánh giá mô hình, kiến trúc và các nhận định nghiên cứu.
- Bổ sung bảng thống kê quy mô, loại dữ liệu, nhãn, cách chia tập và độ đo của từng bộ dữ liệu.
- Làm rõ mức độ sử dụng dữ liệu đa phương thức trong các nghiên cứu Hybrid RAG và trong hệ thống hiện tại của nhóm.

## 2. Nội dung nhóm đã rà soát và điều chỉnh

- Sau khi tiếp thu góp ý, nhóm đã khảo sát thêm và ghi nhận nhiều công trình như MuRAG đã sử dụng dữ liệu đa phương thức trong RAG. Vì vậy, nhóm không xem việc hỗ trợ đa phương thức là điểm mới riêng của đề tài.
- Trong dự án hiện tại, nhóm đã bổ sung các kênh truy xuất trực tiếp cho văn bản, ảnh và bảng. Ảnh được lập chỉ mục bằng CLIP, bảng có embedding riêng; bộ định tuyến chọn các kênh phù hợp với truy vấn rồi hợp nhất kết quả bằng RRF. Với yêu cầu phức tạp, luồng Agent có thể tìm đồng thời trên văn bản, ảnh và bảng.
- Nhóm chọn **MultiModalQA** để đánh giá truy xuất đa phương thức và **RAGTruth** để đánh giá khả năng phát hiện nội dung không được nguồn hỗ trợ.
- Nội dung cần thực nghiệm là khả năng phối hợp bằng chứng có định vị, kiểm chứng câu trả lời và truy xuất lại khi bằng chứng chưa đủ so với các mô hình RAG đối sánh.
- Audio hiện được chuyển thành transcript có timestamp, chưa có truy xuất trực tiếp waveform. Hệ thống không nhận upload video mới; YouTube chỉ lấy transcript. Hai loại này chưa nằm trong phạm vi đánh giá của hai dataset đã chọn.
- Chất lượng quyết định học tập cá nhân chưa được đưa vào kết luận nghiên cứu chính vì chưa có dataset người học và nhãn chuyên gia phù hợp.

## 3. Nội dung đã thực hiện trong tuần

### 3.1. Chuẩn bị dữ liệu thực nghiệm

| Bộ dữ liệu | Mục đích | Quy mô và loại dữ liệu | Cách chia | Nhãn và độ đo |
|---|---|---|---|---|
| **MultiModalQA** | Đánh giá truy xuất và hỏi đáp đa phương thức | 29.918 câu hỏi; 218.285 văn bản; 10.042 bảng; 57.058 thông tin ảnh | 23.817 train, 2.441 dev, 3.660 test | Đáp án và ngữ cảnh hỗ trợ; Recall@k, Hit@k, EM/F1, Citation F1 |
| **RAGTruth** | Đánh giá tác tử kiểm chứng phát hiện ảo giác | 17.790 câu trả lời từ 2.965 nguồn; 7.010 câu có ảo giác và 12.361 đoạn từ được gán nhãn | 15.090 train, 2.700 test; tập phát triển lấy từ train | Nhãn mức câu và đoạn từ; Precision, Recall, F1, Accuracy |

Nhóm đã tải dữ liệu từ kho chính thức và lưu phiên bản, kích thước, SHA-256 trong manifest. Tập test chưa được dùng để điều chỉnh hệ thống.

### 3.2. Rà soát xử lý đa phương thức hiện tại

| Dữ liệu | Cách xử lý hiện tại | Giới hạn |
|---|---|---|
| Văn bản, PDF, Office | Trích xuất cấu trúc; truy xuất bằng từ khóa, vector và đồ thị | Phụ thuộc chất lượng parser |
| Ảnh, PDF scan | OCR và lưu ảnh gốc/bounding box; lập chỉ mục ảnh bằng CLIP | Chưa benchmark end-to-end trên toàn corpus |
| Bảng | Giữ page/sheet/cell; có text và embedding bảng riêng | Recall của câu kết hợp bảng-văn bản còn thấp |
| Audio | ASR tạo transcript có timestamp | Chưa truy xuất trực tiếp waveform |
| YouTube | Lấy transcript | Không phân tích chuỗi hình ảnh video |

Kết quả rà soát mã nguồn cho thấy Hybrid RAG hiện tại đã có khả năng truy xuất trực tiếp ảnh và bảng bên cạnh dữ liệu văn bản. Các kênh được bật theo loại truy vấn, không chạy đồng loạt cho mọi câu hỏi. Nhóm mới hoàn thành phần triển khai và thử nghiệm ban đầu; hiệu quả toàn trình vẫn cần được đối sánh trên cùng dữ liệu và cấu hình.

### 3.3. Kết quả thử nghiệm ban đầu trên tập phát triển

| Phương pháp truy xuất | Số mẫu | Recall@5 | Hit@5 |
|---|---:|---:|---:|
| BM25 | 70 | 0,668 | 0,814 |
| Dense text | 70 | 0,694 | 0,886 |
| Dense + BM25 bằng RRF | 70 | 0,699 | 0,843 |
| Text + ảnh CLIP + bảng | 70 | **0,761** | **0,943** |

Trên 20 mẫu QA cân bằng của RAGTruth, Critic dùng prompt `claim-decision-critic:v4` đạt Precision `0,714`, Recall `1,000`, F1 `0,833` và Accuracy `0,800`. Critic phát hiện đủ 10 mẫu có ảo giác nhưng báo nhầm 4/10 mẫu không có ảo giác. Runtime hiện đã chuyển sang prompt v5 để giảm false positive; lần chạy lại ngày 28/09 bị CloudCode trả `429 RESOURCE_EXHAUSTED`, nên chưa có metric v5 hợp lệ và không gán kết quả v4 cho v5.

Đây mới là thử nghiệm kiểm tra luồng dữ liệu: MultiModalQA chỉ chạy trên tập ngữ cảnh ứng viên có sẵn của từng câu hỏi, còn RAGTruth dùng mẫu nhỏ lấy từ train. Kết quả chưa đủ để kết luận kiến trúc đề xuất tốt hơn các mô hình đối sánh.

### 3.4. Nền tảng đã hoàn thiện

- Hoàn thiện workflow gồm Agent điều phối, Agent thu thập bằng chứng, Agent kiểm chứng và Agent hỗ trợ quyết định học tập. OCR, ASR, retrieval, rerank và tạo học liệu vẫn là tool/service.
- Bổ sung evidence có định vị, trace, giới hạn bước, checkpoint, phục hồi và manifest thực nghiệm.
- Mốc kiểm thử hồi quy toàn bộ ngày 28/09 đạt `541/541` test backend, gồm `104` test Agent. Sau các thay đổi gần nhất, nhóm chạy lại `135/135` test trọng tâm cho Agent, truy xuất đa phương thức, luồng dữ liệu thực nghiệm và chính sách upload video; frontend build thành công với `3.981` mô-đun. Đây là kiểm thử phần mềm, không phải kết quả thực nghiệm nghiên cứu.

## 4. Kết luận hiện tại

- Hai dataset được chọn tương ứng với hai nội dung đánh giá chính: truy xuất bằng chứng đa phương thức và phát hiện câu trả lời không được nguồn hỗ trợ.
- Ma trận bài báo chọn năm họ mô hình để khảo sát và đối chiếu gồm DrQA, RAG, Self-RAG, CRAG và MAIN-RAG. Công cụ thực nghiệm hiện mới chạy được các cấu hình từ LLM trực tiếp đến Hybrid RAG và kiến trúc nhóm đề xuất trên cùng cấu trúc dữ liệu. Self-RAG/CRAG và MAIN-RAG vẫn là kế hoạch có điều kiện, chưa có kết quả chạy. Các cấu hình dùng trong kết luận sau này phải sử dụng cùng dữ liệu, mô hình sinh, top-k và ngân sách.
- Đóng góp dự kiến cần kiểm chứng là cách phối hợp bằng chứng có định vị với Agent kiểm chứng và cơ chế truy xuất/lập kế hoạch lại có giới hạn.
- Chưa có kết quả đối sánh chính thức. Nhóm cần hoàn thành truy xuất toàn trình, khóa cấu hình trên tập phát triển và chỉ mở tập test sau khi chốt hệ thống.

**Tài liệu kiểm chứng:**

- `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`
- `docs/reports/submission/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx`
- `server/evaluation/manifests/public_datasets.json`
- `server/evaluation/manifests/week07_public_dataset_pilot.json`
- `docs/AGENTIC_RUNTIME_AUDIT.md`
