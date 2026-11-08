# TUẦN 4 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân  
**Ngày cập nhật:** 31/08/2026  
**Mục tiêu tuần:** Làm rõ hướng nghiên cứu, phương pháp đề xuất và kế hoạch thực nghiệm để xin giảng viên duyệt.

> **Snapshot lịch sử:** Báo cáo giữ nguyên trạng thái tại ngày 31/08/2026. Trạng thái runtime hiện hành nằm trong `docs/AGENTIC_RUNTIME_AUDIT.md` và `docs/reports/weekly/WEEK_07_RESEARCH_PROGRESS_REPORT.md`.

---

## 1. Phản hồi góp ý của giảng viên

> **Góp ý:** Nhóm cần xác định bài toán cụ thể, hiện trạng nghiên cứu, khoảng trống, cải tiến đề xuất, dataset, metrics và các baseline từ cũ đến mới để thực nghiệm trên cùng dữ liệu.

Nhóm xác định web TheDocAI hiện tại là **nền tảng triển khai và công cụ thực nghiệm**. Đóng góp nghiên cứu không phải toàn bộ chức năng web mà tập trung vào kiến trúc **Evidence-Critic Multi-Agent RAG** cho học liệu đa phương thức và quyết định học tập cá nhân.

### 1.1. Bài toán cụ thể

**Input:** câu hỏi/mục tiêu học tập; học liệu gồm text, PDF/Office, bảng, ảnh và transcript audio/video; lịch sử học tập của người dùng.  
**Output:** câu trả lời hoặc hành động học tập được đề xuất, kèm bằng chứng, vị trí nguồn, độ tin cậy và kết quả kiểm chứng.

Hệ thống cần giải quyết ba tác vụ:

1. Trả lời câu hỏi từ một hoặc nhiều loại học liệu và trích dẫn đúng trang, vùng ảnh, ô bảng hoặc timestamp.
2. Hoàn thành yêu cầu nhiều bước bằng cách lập kế hoạch và chọn đúng công cụ.
3. Phát hiện kiến thức còn yếu và xếp hạng hành động học tập tiếp theo.

### 1.2. Hiện trạng nghiên cứu

| Phương pháp | Năm | Nội dung đã giải quyết | Hạn chế liên quan đề tài |
|---|---:|---|---|
| [DrQA](https://aclanthology.org/P17-1171/) | 2017 | Retrieval và đọc đáp án trên kho văn bản | Extractive, text-only, không tự kiểm chứng |
| [RAG](https://papers.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) | 2020 | Kết hợp retriever và mô hình sinh | Phụ thuộc chất lượng retrieval |
| [Self-RAG](https://openreview.net/forum?id=hSyW5go0v8) | 2024 | Tự quyết định retrieve và tự critique | Cần model/checkpoint chuyên biệt |
| [CRAG](https://arxiv.org/abs/2401.15884) | 2024 | Đánh giá retrieval và thực hiện corrective retrieval | Web fallback khó kiểm soát trong kho riêng |
| [MAIN-RAG](https://aclanthology.org/2025.acl-long.131/) | 2025 | Multi-Agent lọc tài liệu nhiễu trước khi sinh đáp án | Tăng độ phức tạp và chi phí điều phối |

Các hướng GraphRAG, multimodal QA và knowledge tracing được dùng làm tài liệu hỗ trợ cho graph evidence, dữ liệu đa phương thức và learner state; không coi tất cả là baseline của cùng một bài toán.

### 1.3. Khoảng trống nghiên cứu dự kiến

Sau bước sàng lọc ban đầu, nhóm xác định ba khoảng trống cần tiếp tục kiểm chứng bằng 15 paper đọc chi tiết:

1. Bằng chứng từ text, image, table và audio/video chưa được chuẩn hóa thống nhất theo page, bounding box, sheet/cell và timestamp.
2. Chưa rõ Multi-Agent có thực sự tốt hơn một Hybrid RAG mạnh khi dùng cùng model, dữ liệu và ngân sách hay chỉ làm tăng latency/cost.
3. Quyết định học tập do LLM tạo thường chưa gắn với bằng chứng đã kiểm chứng, confidence và phương án thay thế.

Nhóm chưa tuyên bố đây là khoảng trống duy nhất hoặc chưa từng được nghiên cứu; kết luận cuối sẽ được cập nhật sau khi hoàn thành tổng quan tài liệu.

### 1.4. Kiến trúc cải tiến đề xuất

Nhóm đề xuất bốn Agent có quyền ra quyết định:

1. **CoordinatorAgent:** phân loại độ phức tạp, lập kế hoạch, chọn Agent/Tool và re-plan có giới hạn.
2. **MultimodalEvidenceAgent:** chọn chiến lược retrieval và trả `EvidenceBundle`; không tạo đáp án cuối.
3. **CriticVerificationAgent:** kiểm tra claim, citation, mâu thuẫn và quyết định chấp nhận, tìm lại hoặc từ chối.
4. **LearningDecisionAgent:** dùng learner state và bằng chứng đã xác minh để xếp hạng hành động học tập.

OCR, ASR, chunking, BM25, vector search, graph search, rerank, quiz và flashcard vẫn là **Tool/Service**, không đổi tên thành Agent.

Điểm cải tiến cần thực nghiệm:

- Evidence schema có định vị theo từng modality.
- Critic kiểm chứng trước khi trả kết quả.
- Bounded re-plan, persistent trace và giới hạn token/tool/latency.
- Router chọn Fast Chat, Standard RAG hoặc Multi-Agent để tránh overhead không cần thiết.
- Learning decision có evidence, confidence và alternative.

### 1.5. Ưu điểm và đóng góp kỳ vọng

Nhóm không xem “có nhiều Agent” hoặc “web có nhiều chức năng” là điểm mới. Đóng góp kỳ vọng tập trung vào ba mức sau:

1. **Đóng góp phương pháp:** chuẩn hóa bằng chứng đa phương thức bằng một typed evidence contract có thể định vị tới page/paragraph, bounding box, sheet/cell hoặc timestamp; sau đó Critic kiểm chứng từng claim và chỉ cho phép re-plan trong ngân sách giới hạn.
2. **Đóng góp thực nghiệm:** đối sánh kiến trúc đề xuất với Direct LLM, BM25, Vector RAG, Hybrid RAG, Self-RAG/CRAG và MAIN-RAG trên cùng dữ liệu, generator model, context limit và token budget. Điều này giúp xác định Multi-Agent cải thiện chất lượng thật hay chỉ làm tăng độ phức tạp và chi phí.
3. **Đóng góp ứng dụng:** triển khai kiến trúc trong một hệ thống học tập đa nguồn có citation theo vị trí, persistent trace và Complexity Router; yêu cầu đơn giản vẫn đi Fast Chat/Standard RAG, chỉ yêu cầu phức tạp mới khởi chạy Multi-Agent.

So với Self-RAG, nhóm không yêu cầu huấn luyện foundation model bằng reflection token; so với CRAG, hệ thống ưu tiên corpus học liệu riêng và nguồn được policy cho phép; so với MAIN-RAG, hệ thống không dừng ở lọc tài liệu mà còn kiểm chứng claim sau sinh và bounded re-plan; so với MultiModalQA, nhóm bổ sung audio/video timestamp, persistent trace và benchmark học liệu tiếng Việt.

Trọng tâm bảo vệ là **Typed Multimodal Evidence + Critic + bounded re-plan** và kết quả `P1` so với Hybrid RAG mạnh `B3`. Complexity Router là đóng góp về hiệu quả triển khai. LearningDecisionAgent là nhánh mở rộng, không dùng để làm loãng đóng góp chính.

Các nội dung trên hiện là **đóng góp đề xuất**, chỉ được khẳng định sau khi hoàn thành tổng quan 15 paper, chạy baseline và ablation. Nhóm không tuyên bố là hệ thống đầu tiên hoặc loại bỏ hoàn toàn hallucination trước khi có bằng chứng thực nghiệm.

### 1.6. Dataset và metrics

Thực nghiệm được tách thành hai nhánh; các baseline **trong cùng một nhánh** dùng cùng dataset/split và cấu hình kiểm soát.

#### Nhánh A - Multimodal QA và kiểm chứng bằng chứng

- **MultiModalQA:** benchmark text, table và image.
- **TheDocAI Learning Evidence Benchmark:** bộ tiếng Việt do nhóm xây dựng từ PDF/Office, bảng, ảnh và transcript audio/video, có gold answer và page/timestamp locator.
- **RAGTruth:** chỉ dùng bổ trợ để đánh giá Critic/hallucination detector, không thay thế benchmark end-to-end.

Metrics chính: Answer F1, Faithfulness, Citation Precision/Recall/F1, Hallucination Rate và Task Completion Rate. Metrics hiệu năng: latency, token và cost.

#### Nhánh B - Quyết định học tập cá nhân

- **EdNet:** xây learner state theo chuỗi thời gian; split theo thời gian để tránh nhìn thấy tương lai.
- **Decision cases nội bộ:** chuyên gia/giảng viên xếp hạng hành động phù hợp cho từng learner state.

Metrics chính: weak-concept prediction AUC/F1, NDCG@k của hành động đề xuất, expert agreement và confidence calibration.

Cơ sở lựa chọn metrics dựa trên các nghiên cứu đánh giá RAG như [RAGAS](https://aclanthology.org/2024.eacl-demo.16/) và [RAGTruth](https://aclanthology.org/2024.acl-long.585/), cùng protocol knowledge tracing trên [EdNet](https://arxiv.org/abs/1912.03072); công thức và cách tính chi tiết được khóa trước khi chạy test chính thức.

### 1.7. Baseline và protocol đối sánh

#### Nhánh A

| Mã | Cấu hình |
|---|---|
| B0 | Direct LLM, không retrieval |
| B1 | DrQA-style BM25 + reader/generator trên biểu diễn nguồn thống nhất |
| B2 | RAG 2020 / Vector RAG |
| B3 | Hybrid RAG hiện tại của TheDocAI |
| B4 | Self-RAG/CRAG adaptation |
| B5 | MAIN-RAG hoặc multi-agent filtering reproduction nếu code tái lập được |
| P0 | Kiến trúc đề xuất nhưng bỏ Critic |
| P1 | Evidence-Critic Multi-Agent RAG đầy đủ |

#### Nhánh B

| Mã | Cấu hình |
|---|---|
| D0 | Rule-only theo mastery và recency |
| D1 | LLM-only dùng lịch sử học tập |
| D2 | Hybrid RAG + learner context một bước |
| P2 | LearningDecisionAgent + verified evidence |

Trong từng nhánh, các cấu hình phải dùng cùng test split, generator model, temperature, context limit và token budget. Kết quả báo mean, confidence interval, failure cases và ablation; không chỉ báo một điểm trung bình.

---

## 2. Research questions cần giảng viên duyệt

1. **RQ1:** Evidence-Critic Multi-Agent RAG có cải thiện Faithfulness và Citation F1 so với Hybrid RAG hiện tại không?
2. **RQ2:** Critic và bounded re-plan có giảm Hallucination Rate, tăng Task Completion đến mức đủ bù latency/token/cost không?
3. **RQ3:** LearningDecisionAgent có xếp hạng hành động học tập phù hợp hơn rule-only, LLM-only và Hybrid RAG + learner context không?

---

## 3. Nội dung đã thực hiện trong tuần

- Rà soát TheDocAI và xác định phần có thể tái sử dụng: ingestion đa phương thức, Hybrid RAG, Graph RAG, citation, quality, memory và study artifacts.
- Chốt ranh giới Agent với Tool/Service và phạm vi bốn Agent cốt lõi.
- Hoàn thành bản đặc tả bài toán và protocol thực nghiệm.
- Tạo workbook gồm 60 paper sàng lọc, 15 paper chọn đọc chi tiết, 5 phương pháp đối sánh, dataset và ma trận thực nghiệm.
- Xác định baseline kỹ thuật hiện tại; báo cáo kiểm thử chat hiện có chỉ là regression test, chưa phải scientific baseline.

### Nội dung chưa hoàn thành

- Chưa đọc toàn văn và xác minh kết quả/source code của đủ 15 paper.
- Chưa tải, kiểm tra license và khóa split dataset.
- Chưa annotation benchmark tiếng Việt và decision cases.
- Chưa chạy baseline khoa học và chưa triển khai runtime Multi-Agent.

---

## 4. Kế hoạch thực hiện ngay sau khi được duyệt

1. Hoàn thành 15 paper đọc chi tiết và khóa năm baseline có khả năng tái lập.
2. Kiểm tra license, tải dataset và tạo manifest/split có seed cố định.
3. Xây evaluation harness chung, trước tiên chạy B0-B3 trên pilot 20-30 mẫu.
4. Annotation TheDocAI Learning Evidence Benchmark bằng hai người và đo mức đồng thuận.
5. Chốt Agent/Tool/Evidence contracts và persistent trace.
6. Triển khai vertical slice `Coordinator -> Evidence -> Critic -> answer có citation`.
7. Chạy P0/P1 và ablation; sau đó mới triển khai LearningDecisionAgent và Nhánh B.

---

## 5. Nội dung xin giảng viên xác nhận

1. Ba research questions trên đã đủ hẹp và đúng hướng đề tài chưa?
2. Có thống nhất chọn Nhánh A làm đóng góp chính, Nhánh B là phần mở rộng về quyết định học tập không?
3. Dataset và năm phương pháp đối sánh đã phù hợp chưa?
4. Sau khi được duyệt, nhóm sẽ khóa protocol và bắt đầu chạy pilot baseline trước khi phát triển Multi-Agent.

**Tài liệu chi tiết:** `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`  
**Danh sách paper/dataset/thực nghiệm:** `docs/reports/submission/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx`
