# Đặc tả bài toán nghiên cứu và protocol thực nghiệm

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân

**Phiên bản:** 0.4 - 23/10/2026

## Phạm Vi Hiện Hành 27/11/2026

Phần protocol 0.4 bên dưới là kế hoạch lịch sử, không phải mô tả đầy đủ sản
phẩm sau nâng cấp. Ma trận hiện hành nằm trong
[workbook nghiên cứu](research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx); trạng thái
và số liệu phải đối chiếu [manifest thực nghiệm](research/results/2026-11-27/manifest.json).
Không sửa các khóa và kết quả lịch sử để làm chúng giống đợt mới.

Đóng góp của đề tài là thiết kế và hiện thực một **hệ thống tích hợp có thể
quan sát, kiểm soát và kiểm nghiệm**, theo ba trục của tên đề tài:

1. **Tác tử tự chủ và phối hợp:** Agent có vòng lặp hành động và công cụ theo
   quyền riêng; Team có trưởng nhóm, bảng nhiệm vụ, phụ thuộc, claim độc quyền,
   thành viên làm song song và trả kết quả được kiểm chứng. Team khác cây
   subagent và khác research DAG P0-P3 của Chat. Đánh giá bằng mức hoàn thành
   đúng mục tiêu, giao việc lặp, nguồn, lỗi, token và độ trễ; không chỉ đếm task.
2. **Phân tích học liệu đa phương thức có căn cứ:** kết hợp văn bản, bảng,
   ảnh gốc và bằng chứng có định vị trong phạm vi được cấp quyền; kiểm claim
   và citation trước công bố. Đánh giá retrieval riêng với QA, khả năng đọc
   ảnh thật riêng với OCR, và tính hợp lệ ID nguồn riêng với entailment.
3. **Quyết định học tập theo trạng thái cá nhân:** dùng quan sát đánh giá,
   độ tin cậy, mục tiêu và thời gian để chọn hành động. Thiếu quan sát đáng
   tin cậy phải đề xuất chẩn đoán thay vì bịa mastery. Dự đoán câu trả lời kế
   tiếp, tuân thủ chính sách và hiệu quả học tập là ba phép đo khác nhau.

Chat LLM trực tiếp không truy hồi là một baseline cụ thể, không đại diện mọi
sản phẩm chat hiện đại. Hệ thống cung cấp luồng làm việc có công cụ, cộng tác,
bằng chứng và trạng thái người học; điều này **không tự chứng minh** trả lời
chính xác hơn, nhanh hơn hoặc rẻ hơn. Những kết luận đó cần đối sánh ghép cặp
cùng nhiệm vụ, nguồn, model và ngân sách, kèm kết quả âm và khoảng tin cậy.

Không nhận là đã phát minh RAG, Multi-Agent, Critic hay một mô hình tri thức
mới. Điểm bảo vệ là cách tổ chức và tích hợp các cơ chế vào bài toán học liệu,
ranh giới tin cậy/quyền, vòng đời thực thi và bằng chứng thực nghiệm tương ứng.
Sổ tay và xuất học liệu là chức năng hỗ trợ, không thay ba đóng góp cốt lõi.

Đối sánh hiện hành chọn SAKT, RAG, ReAct, MM-ReAct và Magentic-One để bao quát
các trục trên, với tám nhóm thực nghiệm EX01-EX08. EX09 bổ sung được loại
khỏi phạm vi theo quyết định chốt dự án; không diễn giải việc loại này là đã
thực nghiệm Self-RAG/CRAG/MAIN-RAG hoặc đã chứng minh kết quả hơn chúng.
Các paper này vẫn có thể dùng trong tổng quan nghiên cứu. Protocol lịch sử
bên dưới và các receipt cũ giữ nguyên phạm vi tại thời điểm được lập.

SAKT đã được đo ở thành phần learner-state; Critic150 đã hoàn tất và còn báo
nhầm đáng kể. Canary Agent/Team và ca ảnh thật không thay benchmark ổn định.
Năm phương pháp được chọn trong danh mục không đồng nghĩa đã thực nghiệm đủ
năm phương pháp; các reproduction và ablation chưa có số liệu vẫn để mở.

---

**Mục đích:** Khóa bài toán, baseline, dataset, metric và quy trình thực nghiệm sau khi runtime P0-P3 đã có vertical slice kỹ thuật.

**Kết quả đo ngày 23/10:** [Bản chốt sản phẩm và thực nghiệm](cleanup/ARCHIVE.md#archived-ce0c56bd49075291).
Kế hoạch khóa dưới đây được giữ nguyên; kết quả âm, lỗi provider và phép kiểm
chưa hoàn tất không được sửa thành kết luận đã đạt claim.

**Lưu ý:** Việc runtime Agent đã được triển khai và qua regression test không chứng minh mô hình tốt hơn baseline. Các giả thuyết, ablation và kết quả đối sánh chưa có artifact hợp lệ vẫn là kế hoạch nghiên cứu, không được trình bày như kết quả đã đạt.

**Rà soát 20/10/2026:** Runner đã tắt native image/table cho hai cấu hình BM25-only và vector-only để tránh trộn kênh baseline. Test split yêu cầu checksum JSONL đã duyệt cùng model chỉ định khi thực thi; đây chưa phải khóa đầy đủ corpus/index, môi trường và phiên bản model. Các smoke JSONL hiện có không thay thế benchmark chính thức. EM/F1 tổng quát, locator matching và điểm từ chính Critic chưa thay thế scorer MultiModalQA, đánh giá entailment hay nhãn độc lập. Pilot RAGTruth hiện đo phát hiện ở mức response trên train, không phải span-level held-out test. Cần hoàn tất các phần này trước khi kết luận claim khoa học; B0-B3/P0-P3 cũng không đồng nghĩa đã tái lập năm mô hình từ paper.

**Bổ sung công cụ 21/10/2026:** Đã có adapter gọi scorer list EM/F1 chính thức của MultiModalQA từ checkout cục bộ; yêu cầu đáp án dạng danh sách và khớp đúng tập câu đã khóa. Chưa có nghĩa các output prose của runner đã được chấm bằng scorer này. Pilot bổ sung manifest trước inference, model Critic chỉ định và lưu từng dự đoán. Phân tích paired bootstrap theo câu và phiếu kiểm tra mù được xuất bằng `evaluation.research_audit`; không dùng lỗi provider hoặc yêu cầu sửa citation/văn phong làm nhãn ảo giác. Các interval theo câu chưa hiệu chỉnh tương quan do dùng chung nguồn hoặc nhiều phép so sánh. Nhãn của người chấm, thực nghiệm held-out end-to-end, span-level RAGTruth và tái lập đủ năm mô hình vẫn phải có bằng chứng riêng.

---

## 1. Tóm tắt hướng nghiên cứu

### Khóa phép kiểm thành phần ngày 23/10, trước inference

Chạy riêng `evaluation.ragtruth_locked_check`: 30 nguồn QA khác nhau từ official
test, một response ngẫu nhiên mỗi nguồn, seed 20261023; chỉ quality good hoặc
không có quality. Không cân bằng bằng nhãn, không chọn lại sau khi xem kết quả.
Giữ nguyên file SHA-256 trong manifest dataset. Model `gemini-3.1-flash-lite`,
Critic v9 và prompt v8; không Auto/fallback khác model. Không cắt source quá dài:
ghi lỗi nếu hơn 16.000 ký tự. Lưu lựa chọn trước inference, raw verification,
token, latency, lỗi và fingerprint code trước/sau. Không sửa Critic theo các
output test này; sửa sau test phải có protocol và tập kiểm mới.

Metrics: response-level Precision/Recall/F1 và confusion matrix; always-accept,
always-reject chỉ là control, không gọi là baseline paper. Báo đầy đủ số lỗi,
không chỉ điểm trên mẫu hợp lệ. Đây là test subset cho module Critic, không phải
benchmark đầy đủ, span-level RAGTruth hay hiệu quả cá nhân hóa. MultiModalQA
được kiểm riêng bằng 140 câu dev (20 mỗi nhóm modality), candidate-scoped;
không dùng truy hồi này để tuyên bố đã có end-to-end QA trên corpus hoàn chỉnh.
Kết quả và phạm vi thực thi được cập nhật trong báo cáo bàn giao sau khi kết thúc.
Gold response dương khi có ít nhất một annotation không mang `implicit_true`,
nhất quán với pilot cũ. Dự đoán dương khi có factual claim không supported;
lỗi provider, model mismatch hoặc Critic hết budget là lỗi thực thi, không phải
nhãn hallucination. Không gọi đây là điểm word/span theo scorer gốc của paper.

**Bổ sung sau lượt model Lite, trước inference model thứ hai:** kiểm cùng 30 ID,
source, gold rule, prompt và budget với `gemini-3.8-flash-high`. Đây là đối sánh
model **thăm dò sau khi đã biết kết quả Lite**, không phải giả thuyết đã đăng ký
từ đầu. Giữ cả hai kết quả, không thay lượt Lite, không thử tiếp nhiều model để
chọn điểm cao nhất. Không chỉnh Critic theo output test. So sánh này thay đổi
model kiểm chứng, không chứng minh hiệu quả kiến trúc đa tác tử so với paper.

Lưu ý thực thi 21/10: runner Agentic dùng cùng settings ngân sách với Chat và ghi
đầy đủ vào config hash. Các lượt dùng bare `RunBudget()` trước sửa phải giữ riêng;
không ghép kết quả khác ngân sách/model. Đây là đồng bộ runtime, không phải thiết
kế đối sánh equal-compute. Bảng nghiên cứu vẫn cần báo chi phí/token/thời gian và
đối sánh khoa học trên tập chính thức theo protocol bên dưới.
Critic agent v6 giữ các câu trả lời ngắn có citation trong catalog kiểm chứng.
Critic v7 bổ sung phân biệt khẳng định phủ định toàn tài liệu với giới hạn của
đoạn truy hồi; prompt Draft/Critic v8 ghi rõ phạm vi bằng chứng. Đánh giá 32 mẫu
bằng AI được lưu riêng với `independent_human_review=false`, không thay nhãn
dataset hay hoàn tất gate chấm độc lập. Không gán điểm pilot cũ cho bản sửa mới.
Các pilot trước bản sửa phải giữ đúng version cũ; không gán lại metric hoặc
gộp prediction khác phiên bản vào cùng bảng kết quả.

Nhóm đề xuất một kiến trúc **Evidence-Critic Multi-Agent RAG** cho học liệu đa phương thức. Kiến trúc phân rã yêu cầu phức tạp, thu thập bằng chứng có định vị từ nhiều loại nguồn, kiểm chứng mức độ được nguồn hỗ trợ và chỉ sau đó mới đưa ra câu trả lời hoặc quyết định học tập cá nhân. Giả thuyết trung tâm là kiến trúc này cải thiện Faithfulness, Citation Accuracy, Task Completion và chất lượng xếp hạng hành động học tập so với LLM trực tiếp, RAG thông thường và Hybrid RAG hiện tại, với mức tăng latency/cost có thể đo và kiểm soát.

Tên hướng nghiên cứu rút gọn dùng trong paper:

> **Evidence-Critic Multi-Agent RAG for Trustworthy Multimodal Learning Analysis and Personalized Study Decisions**

---

## 2. Bài toán cụ thể

### 2.1. Input

Một yêu cầu nghiên cứu được biểu diễn bởi:

- Câu hỏi hoặc mục tiêu học tập `q`.
- Tập học liệu `D = {d1...dn}` gồm text, PDF/Office, table, image và transcript audio/video.
- Learner history `H` gồm lịch sử chat, quiz/exam, flashcard, note và tiến độ theo concept.
- Policy `P` gồm workspace ACL, mode, model budget, timeout và giới hạn tool/re-plan.

### 2.2. Output

Hệ thống phải trả một hoặc nhiều kết quả sau:

- `Answer`: câu trả lời cho yêu cầu học tập.
- `EvidenceBundle`: danh sách bằng chứng có modality, document/source ID, page/paragraph, bbox, sheet/cell hoặc timestamp.
- `Verification`: supported/partially-supported/unsupported/conflict, confidence và lỗi citation.
- `LearningDecision`: danh sách hành động học tập được xếp hạng, lý do, confidence và phương án thay thế.
- `ExecutionTrace`: plan, Agent step, tool call, latency, retry/re-plan và trạng thái kết thúc.

### 2.3. Ràng buộc thành công

1. Claim factual phải liên kết đến evidence hợp lệ.
2. Câu hỏi không đủ nguồn phải được từ chối hoặc nêu rõ giới hạn, không suy đoán như có nguồn.
3. Agent không vượt ACL, token budget, timeout, tool-call limit hoặc re-plan limit.
4. Learning decision không được dựa riêng vào memory hội thoại nếu không có learner signal/evidence tương ứng.
5. Fast query không bị ép chạy toàn bộ Multi-Agent workflow.

### 2.4. Phân rã tác vụ nghiên cứu

| Tác vụ | Mục tiêu | Đầu ra chính |
|---|---|---|
| T1 - Multimodal evidence QA | Truy xuất và trả lời từ text/table/image/audio-video transcript | Answer + citation + evidence locator |
| T2 - Multi-step task execution | Phân rã yêu cầu, chọn tool và hoàn thành workflow | Plan + tool trace + artifact/answer |
| T3 - Personalized learning decision | Phát hiện concept yếu và xếp hạng hành động tiếp theo | Ranked actions + confidence + rationale |

T1 và T2 là đóng góp nghiên cứu chính. T3 sử dụng output đã xác minh của T1/T2 và được đánh giá trong một protocol riêng để tránh trộn lẫn ba loại kết quả.

---

## 3. Sản phẩm web và đóng góp nghiên cứu khác nhau thế nào?

| Thành phần | Vai trò |
|---|---|
| Web TheDocAI | Prototype triển khai, thu thập input, hiển thị evidence/trace/artifact và phục vụ đánh giá người dùng |
| OCR/ASR/chunking/search/quiz/export | Tool hoặc hạ tầng tái sử dụng; không tự động trở thành đóng góp nghiên cứu |
| Kiến trúc Evidence-Critic Multi-Agent | Phương pháp đề xuất cần đối sánh và ablation |
| Evidence contract đa phương thức | Cơ chế chuẩn hóa provenance cần đánh giá citation accuracy |
| Critic + bounded re-plan | Cơ chế giảm unsupported claim cần đo hallucination/faithfulness |
| Learner-aware decision | Cơ chế xếp hạng hành động học tập cần expert label và ranking metrics |

Nhóm không huấn luyện foundation model mới. Nghiên cứu tập trung vào điều phối,
biểu diễn bằng chứng và kiểm chứng. Quyết định học tập đã có phép đo bổ sung
trạng thái học và tuân thủ policy; chưa đưa ra claim tăng learning gain.

---

## 4. Hiện trạng hệ thống TheDocAI

### 4.1. Năng lực có thể tái sử dụng

- Upload và xử lý PDF, Office, ảnh, text và audio; web/YouTube đi qua
  source extraction, trong đó YouTube chỉ cung cấp transcript.
- OCR/ASR, chunking, embedding, pgvector, PostgreSQL FTS/GIN (kênh tương thích
  `bm25`), graph retrieval, native image/table và rerank. BM25 thuần là baseline
  evaluation hoặc degraded fallback, không quét/tokenize toàn kho trên đường lexical chuẩn.
- Chat SSE thống nhất theo luồng kết hợp từ 02/11/2026; không còn selector ba chế độ nguồn.
- Citation, paragraph mapping, quality check và corrective flow.
- Memory graph, rolling summary và learner-related study artifacts.
- Transformations tạo summary, quiz, flashcard, exam, audio/video artifact.
- Auth, workspace ACL, provider routing, API key và background worker.

### 4.2. Baseline trước nâng cấp Agentic (mốc lịch sử)

- `chat_pipeline.py` là pipeline imperative lớn, chưa có workflow state bền vững và Agent/Tool contract rõ ràng.
- `trace_id` mới hỗ trợ request trace; chưa có persistent Agent Run/Step/Tool Call/Evidence/Decision.
- Citation hiện có nhưng chưa dùng một schema chung cho page, bbox, table cell và timestamp.
- Quality check chủ yếu tập trung answer RAG; chưa kiểm tra plan, tool selection và learning decision.
- Chat và Transformations chưa dùng một workflow Agent thống nhất.
- Chưa có evaluation harness khóa cấu hình để chạy các baseline trên cùng dataset.

### 4.3. Trạng thái runtime hiện hành

Các giới hạn ở mục 4.2 mô tả baseline trước nâng cấp, không phải trạng thái hiện tại. Runtime đã có Complexity Router và P0-P3 bốn Agent; P3 dùng capability registry, PlanValidator, DagScheduler, conditional parallel Evidence/Learner, bắt buộc Draft -> Critic -> Gate, persistent run/step/tool/evidence/decision/recommendation/approval/outbox và atomic finalizer. Non-edit stale run có checkpoint, CAS recovery lease và bounded Celery recovery; Edit được staging và fail closed.

Phần này xác nhận implementation và regression test; đối sánh đầy đủ trên MultiModalQA/RAGTruth, ablation và kết luận thống kê vẫn chưa hoàn tất. Initial execution vẫn chạy trong request; recovery worker không phải distributed initial scheduler và không resume giữa token. Approval cho action được hỗ trợ đã stage Study Job idempotent sau khi chủ run đồng ý. Usage ưu tiên metadata thật; fallback tokenizer và cost estimate không phải hóa đơn provider. `LearningDecisionAgent` có protocol bổ sung riêng: replay Cognitive Tutor đo dự đoán câu trả lời tiếp theo, tình huống đặc tả đo tuân thủ ràng buộc. Hai phép đo này không cung cấp nhãn hành động tối ưu hay bằng chứng learning gain; xem [protocol quyết định](./research/LEARNING_DECISION_PROTOCOL.md).

---

## 5. Hiện trạng nghiên cứu và khoảng trống dự kiến

### 5.1. Các hướng liên quan

| Hướng | Năng lực đã được nghiên cứu | Giới hạn cần kiểm chứng thêm trong phạm vi đề tài |
|---|---|---|
| Direct LLM | Sinh câu trả lời linh hoạt | Thiếu provenance, dễ unsupported claim |
| Standard RAG | Kết hợp parametric và non-parametric memory | Phụ thuộc retrieval; citation đúng chưa đồng nghĩa claim được hỗ trợ |
| Self-RAG | Mô hình tự quyết định retrieve và tự critique | Không trực tiếp giải quyết evidence locator đa modality và workflow sản phẩm hiện tại |
| Corrective RAG | Đánh giá retrieval và kích hoạt hành động sửa | Tập trung sửa retrieval; chưa phải workflow học tập nhiều bước hoàn chỉnh |
| GraphRAG | Hỗ trợ global question/sensemaking trên corpus lớn | Cost/indexing và provenance chi tiết cần đánh giá theo bài toán học liệu |
| Multimodal QA | Reasoning qua text, table và image | Chưa bao phủ đầy đủ workflow cá nhân hóa, audio/video và decision trace |
| Multimodal RAG | MuRAG và các nghiên cứu sau đã truy xuất ảnh, text, bảng, audio/video để hỗ trợ generation | Cross-modal alignment, fine-grained locator, hiệu quả và kiểm chứng claim vẫn là các vấn đề cần đánh giá theo từng miền |
| Multi-Agent RAG | Phân vai lọc/retrieve/verify và giải quyết nhiệm vụ phức tạp | Dễ tăng overhead; cần so với Hybrid RAG mạnh trong cùng ngân sách |
| Knowledge tracing | Mô hình hóa trạng thái kiến thức theo tương tác | Thường tách rời retrieval/citation và reasoning trên học liệu người dùng |

### 5.2. Khoảng trống nghiên cứu nhóm nhắm tới

Khoảng trống chính không phải là “chưa ai từng dùng Agent/RAG trong giáo dục” hoặc “Hybrid RAG chưa sử dụng dữ liệu đa phương thức”. MuRAG (EMNLP 2022) và các survey Multimodal RAG tại Findings of EMNLP 2023, Findings of ACL 2025 đã bác bỏ cách phát biểu quá rộng này. Phát biểu thận trọng của nhóm là:

> Chưa có đủ bằng chứng thực nghiệm trong phạm vi nhóm khảo sát cho thấy một workflow kết hợp evidence đa phương thức có định vị, Critic kiểm chứng và bounded re-plan luôn vượt một Hybrid RAG mạnh khi dùng cùng model, dữ liệu và budget.

Bốn câu hỏi còn mở cần thực nghiệm:

1. Multi-Agent có tạo cải thiện đủ lớn để bù latency/token overhead không?
2. Critic cải thiện Faithfulness/Citation Accuracy hay chỉ tăng số lần gọi LLM?
3. Graph và multimodal tools hữu ích ở loại câu hỏi nào, gây nhiễu ở loại nào?
4. Learner state giúp xếp hạng hành động tốt hơn rule-only/LLM-only đến mức nào?

Phát biểu này sẽ được cập nhật sau khi hoàn thành sheet 60/15/5 paper; không dùng từ “đầu tiên” hoặc “duy nhất” nếu chưa có systematic evidence.

---

## 6. Kiến trúc đề xuất

### 6.1. Ba tuyến thực thi

1. **Fast Chat:** greeting, chitchat đơn giản; không khởi chạy Agent graph. Baseline LLM-only trong thực nghiệm là phương pháp đối sánh, không là chế độ Chat phục vụ.
2. **Standard RAG:** câu hỏi tài liệu một bước; retrieve -> rerank -> generate -> verify.
3. **Multi-Agent:** yêu cầu đa nguồn, đa bước hoặc cần quyết định học tập; có plan, evidence, Critic và bounded re-plan.

Request Router phải được đánh giá bằng routing accuracy và latency. Tuyến Multi-Agent không được dùng mặc định cho mọi câu hỏi.

### 6.2. Bốn Agent cốt lõi

#### CoordinatorAgent

- Nhận goal và policy.
- Xác định task complexity.
- Tạo execution plan có dependency.
- Chọn Agent/Tool và cho phép chạy song song bước độc lập.
- Dừng khi đạt goal, hết budget hoặc cần human approval.
- Tối đa 2 re-plan trong protocol ban đầu.

#### MultimodalEvidenceAgent

- Chọn sparse/dense/graph/table/media retrieval.
- Kiểm tra relevance, coverage và conflict.
- Chuẩn hóa kết quả thành `EvidenceBundle`.
- Retrieval lại khi evidence không đủ trong giới hạn.
- Không sinh final answer.

#### CriticVerificationAgent

- Kiểm tra từng claim với evidence.
- Kiểm tra citation locator và answerability.
- Kiểm tra conflict, policy và decision consistency.
- Trả accept, revise, retrieve_more hoặc refuse.
- Không tự sửa vô hạn; mọi quyết định lưu trace.

#### LearningDecisionAgent

- Đọc learner state đã được backend cung cấp.
- Xác định weak concepts và mục tiêu gần nhất.
- Sinh candidate actions rồi xếp hạng.
- Trả confidence, supporting evidence và alternative.
- Không tự động thực hiện hành động tốn phí hoặc thay đổi dữ liệu quan trọng nếu thiếu policy/approval.

### 6.3. Những thành phần không phải Agent

OCR, ASR, source extraction, chunking, embedding, BM25, vector search, graph search, rerank, calculator, quiz generator, flashcard generator, TTS, image/video renderer và export là Tool/Service. Agent có thể chọn gọi chúng nhưng bản thân chúng không có goal/state/re-plan riêng.

### 6.4. Điểm mới cần ablation

- **Typed Multimodal Evidence:** page/bbox/sheet-cell/timestamp locator.
- **Critic Gate:** claim-evidence verification trước final output.
- **Bounded Re-plan:** sửa kế hoạch dựa trên lỗi có taxonomy.
- **Learner-aware Ranking:** xếp hạng hành động theo mastery, recency và mục tiêu.
- **Complexity Router:** tránh overhead Agent cho câu hỏi đơn giản.

Nếu ablation cho thấy module không cải thiện đáng kể hoặc cost quá cao, module đó phải được hạ thành optional/tool thay vì giữ chỉ để kiến trúc trông phức tạp.

---

## 7. Research questions và hypotheses

### RQ1 - Chất lượng trả lời và bằng chứng

**Câu hỏi:** Multi-Agent RAG có cải thiện Faithfulness và Citation Accuracy so với Hybrid RAG hiện tại không?

- H1: P1 có Faithfulness và Citation F1 cao hơn B3.
- H0: Không có khác biệt có ý nghĩa hoặc cải thiện không đủ bù overhead.

### RQ2 - Vai trò của Critic

**Câu hỏi:** Critic + bounded re-plan có giảm Hallucination Rate và tăng Task Completion trên trường hợp retrieval lỗi, thiếu nguồn hoặc nguồn mâu thuẫn đủ để bù latency/token/cost phát sinh không?

- H1: P1 giảm unsupported claims và tăng Task Completion so với P0 với overhead nằm trong ngân sách đã khóa.
- H0: Critic không cải thiện hoặc tạo false rejection quá cao.

RQ2 đồng thời đo Task Completion trên các trường hợp cần retrieve lại. Tool Selection Accuracy và Plan Success được giữ làm chỉ số chẩn đoán, không tách thành một RQ riêng.

### RQ3 - Quyết định học tập cá nhân

**Câu hỏi:** Learner-aware Decision Agent có xếp hạng hành động phù hợp hơn rule-only và LLM-only không?

- Đã bổ sung Cognitive Tutor example (16.857 tương tác, 587 người học), so sánh
  sáu cách ước lượng câu trả lời tiếp theo bằng split không trùng người học.
- Đã chạy Agent/tool, hai luật đơn giản và LLM cố định trên 32 tình huống đặc tả
  development về evidence, chủ đề, thời gian và phê duyệt. Đây không phải nhãn chuyên gia.
- Hai phép đo tách rời: dự đoán đúng/sai không chứng minh hành động học là tối ưu;
  tuân thủ policy không chứng minh tăng điểm học. Chưa kết luận hiệu quả học tập
  hoặc ưu thế sư phạm khi chưa có nhãn/chấp thuận của chuyên gia và thực nghiệm phù hợp.
- Thiết kế, baseline, kết quả và điều kiện tái lập nằm tại
  [LEARNING_DECISION_PROTOCOL.md](./research/LEARNING_DECISION_PROTOCOL.md).

Latency, token và cost là nhóm metrics trade-off bắt buộc cho RQ1-RQ2. Kết quả phải báo Pareto frontier thay vì tạo thêm RQ chỉ để chọn hệ thống có điểm chất lượng cao nhất.

---

## 8. Dataset và protocol dữ liệu

### 8.1. Dataset cốt lõi

#### D1 - MultiModalQA

- Mục đích: T1, câu hỏi kết hợp text/table/image và multi-hop.
- Quy mô công bố: 29.918 câu hỏi.
- Dùng split chính thức nếu khả dụng.
- Chỉ chuyển đổi format, không thay đổi gold answer.
- Nguồn: [MultiModalQA](https://arxiv.org/abs/2104.06039).

#### D2 - RAGTruth

- Mục đích: kiểm tra Critic/hallucination detector trên claim-level/word-level annotation.
- Quy mô công bố: 17.790 câu trả lời từ 2.965 nguồn ở QA, summarization và data-to-text.
- Dùng official train/test; lấy development sample từ train bằng seed cố định.
- Không dùng RAGTruth thay thế benchmark end-to-end citation trên MultiModalQA.
- Nguồn: [RAGTruth, ACL 2024](https://aclanthology.org/2024.acl-long.585/).

### 8.2. Chia dữ liệu

- Public dataset: ưu tiên official train/dev/test.
- Prompt/retrieval tuning chỉ dùng train/dev.
- Test set khóa checksum trước lần chạy chính thức.
- Mọi sampling lưu seed, script và manifest.
- Báo rõ mẫu bị loại và lý do; không loại mẫu chỉ vì hệ thống trả lời sai.

### 8.3. Kiểm tra license và dữ liệu cá nhân

- Lưu license/source URL/version/date download của mỗi dataset.
- Không đưa tài liệu cá nhân hoặc dữ liệu người học thật vào benchmark công khai khi chưa ẩn danh/được phép.
- Repository MultiModalQA không có LICENSE ở thư mục gốc; không phân phối lại ảnh/dữ liệu trước khi xác minh điều khoản với tác giả.
- RAGTruth có MIT License cho repository; vẫn phải giữ attribution và kiểm tra điều khoản của các source corpora trước khi phân phối lại dữ liệu.

---

## 9. Baseline, proposed model và ablation

### 9.1. Nhóm QA/RAG

| Mã | Cấu hình | Retrieval | Verification | Agent |
|---|---|---|---|---|
| B0 | Direct LLM | Không | Output safety cơ bản | Không |
| B1 | BM25 + LLM | Sparse | Không | Không |
| B2 | Vector RAG | Dense | Không | Không |
| B3 | Current Hybrid RAG | PostgreSQL FTS (kênh `bm25`) + text vector + graph + native image/table indexes qua weighted RRF; audio/video dùng timestamped transcript | Quality pipeline hiện tại | Không |
| B4 | Self-RAG hoặc CRAG adaptation | Retrieve + correction | Self/corrective check | Không |
| B5 | MAIN-RAG reproduction nếu khả thi | Theo cấu hình paper/source code được xác minh | Theo cấu hình paper | Có |
| P0 | Coordinator + Evidence | Agent chọn retrieval | Không có Critic | Có |
| P1 | Full Evidence-Critic Multi-Agent | Evidence Agent | Critic + bounded re-plan | Có |

`B3` hiện có chỉ mục ảnh native CLIP và chỉ mục bảng riêng bên cạnh sparse,
dense và graph; weighted RRF giữ artifact identity và locator trước khi ánh xạ
về citation chunk cha. Ở route Agent, ảnh được truy xuất có thể được nạp trực
tiếp vào vision draft. Audio/video vẫn là ASR transcript có timestamp, chưa có
native waveform hoặc continuous-video embedding. Pilot Week 07 đã chạy lại
adapter native trên 70 mẫu development candidate-scoped và lưu provenance trong
`server/evaluation/manifests/week07_public_dataset_pilot.json`; kết quả đó chưa
phải benchmark end-to-end trên toàn corpus và không chạy production graph,
cross-encoder reranker hoặc intent router.

### 9.2. Nhóm quyết định học tập

| Mã | Cấu hình | Learner state | Decision method |
|---|---|---|---|
| D0 | Rule-only | mastery/recency thống kê | Luật cố định |
| D1 | LLM-only | Summary lịch sử | LLM xếp hạng không retrieval |
| D2 | Hybrid RAG + learner context | Learner state | Prompt một bước |
| P2 | LearningDecisionAgent | Learner state + verified evidence | Candidate generation + ranking + Critic |

Các cấu hình D0-D2/P2 là thiết kế mục tiêu, không đồng nhất với bốn phương pháp
đã chạy trong protocol bổ sung: weakest-only, due-first, Agent/tool và LLM-only.
Đã có replay learner state và kiểm policy; chưa tuyên bố hoàn tất thí nghiệm
chuyên gia hoặc causal learning gain. MultiModalQA/RAGTruth vẫn là hai bộ chính;
Cognitive Tutor là bộ thứ ba bổ sung cho trạng thái học, không thay hai bộ đó.

### 9.3. Ablation bắt buộc

- `P1 - Critic`.
- `P1 - graph retrieval`.
- `P1 - bounded re-plan`.
- `P1 - modality-aware locator`.
- `P1 with always-agent routing` so với complexity router.

Không chạy mọi tổ hợp chéo. Chỉ chọn ablation trả lời trực tiếp từng research question.

---

## 10. Metrics

### 10.1. Retrieval

- Recall@k.
- Precision@k.
- Mean Reciprocal Rank.
- nDCG@k.
- Context Precision và Context Recall.
- Evidence coverage theo modality.

### 10.2. Answer và grounding

- Exact Match và token-level F1 cho câu trả lời ngắn có gold rõ.
- Answer Relevance.
- Faithfulness/claim support rate.
- Hallucination Rate = unsupported factual claims / total factual claims.
- Refusal correctness cho unanswerable questions.

### 10.3. Citation

- Citation Precision, Recall và F1.
- Document accuracy.
- Page/paragraph accuracy.
- Timestamp tolerance accuracy, ví dụ đúng trong cửa sổ ±5 hoặc ±10 giây theo protocol được duyệt.
- Table locator accuracy theo sheet/row/column.

### 10.4. Agent/workflow

- Task Completion Rate.
- Tool Selection Accuracy.
- Plan Success Rate.
- Invalid Tool Call Rate.
- Re-plan Rate và successful re-plan rate.
- Average Agent steps/tool calls.
- Budget violation/cancel recovery rate.

### 10.5. Learning decision (dành cho protocol mở rộng)

- Weak-concept prediction AUC/F1 hoặc log loss trên learner sequence task phù hợp.
- NDCG@k/Hit@k của ranked learning actions.
- Expert top-1 agreement và pairwise preference.
- Confidence calibration: Brier score hoặc Expected Calibration Error.
- Learning gain chỉ dùng nếu có study design và đủ người tham gia; không suy ra learning gain từ offline QA score.

### 10.6. Hiệu năng

- End-to-end latency p50/p95.
- Time-to-first-token.
- Input/output token.
- Cost/request theo bảng giá hoặc quota tại thời điểm chạy.
- CPU/GPU/RAM nếu chạy local model/embedding.

---

## 11. Thiết kế thực nghiệm công bằng

### 11.1. Biến kiểm soát

- Cùng generator model/version cho các cấu hình được so sánh trực tiếp.
- Cùng embedding/reranker khi mục tiêu không phải đánh giá retriever.
- Cùng temperature, max output tokens, context limit và system policy.
- Cùng corpus snapshot, chunking và ACL.
- Cùng top-k hoặc báo rõ khi phương pháp cần budget khác.
- Cache tắt hoặc làm warm-up giống nhau khi đo latency.
- Lưu commit SHA, Docker image, dataset manifest và config YAML.

### 11.2. Lặp và thống kê

- Với output stochastic, chạy nhiều seed/lần khi ngân sách cho phép.
- Báo mean, median, standard deviation và bootstrap 95% confidence interval.
- Dùng paired bootstrap/Wilcoxon cho metric liên tục theo cùng mẫu khi phù hợp.
- Dùng McNemar cho paired binary outcomes như đúng/sai hoặc hallucination/no-hallucination.
- Báo effect size và số mẫu; không chỉ dựa vào p-value.
- Nếu kiểm định nhiều giả thuyết, dùng hiệu chỉnh Holm.

### 11.3. Đánh giá bằng LLM-as-a-Judge

- Không dùng judge duy nhất làm ground truth tuyệt đối.
- Judge không được biết tên cấu hình.
- Đảo thứ tự answer để giảm position bias.
- Kiểm tra tương quan với human annotation trên một subset.
- Với faithfulness/citation, ưu tiên claim-level deterministic/human checks khi có thể.

### 11.4. Reproducibility

Mỗi run phải lưu:

- `run_id`, timestamp và commit SHA.
- Dataset/version/split/checksum.
- Workflow/Agent/tool/policy/retrieval/decision-algorithm version.
- Model requested và model/provider/account thực tế theo từng step.
- Full config, prompt template version và immutable hash/snapshot.
- Seed, container image/environment và budget policy.
- Retrieved evidence IDs.
- Agent/tool trace.
- Raw output, parsed output và metric output.
- Error/failure taxonomy.

Retry/resume của cùng run phải giữ nguyên provenance snapshot. Khi prompt, model policy, retrieval config hoặc decision algorithm thay đổi, hệ thống tạo run/config version mới thay vì sửa ngược metadata cũ.

---

## 12. Kế hoạch tổng quan paper

### 12.1. Cấu trúc sheet

Mỗi paper có các cột:

`ID`, `Title`, `Authors`, `Year`, `Venue`, `DOI/URL`, `Code`, `Dataset`, `Task`, `Method`, `Agent roles`, `Retrieval`, `Verification`, `Metrics`, `Main result`, `Limitation`, `Reproducibility`, `Relevance`, `Read depth`, `Notes`.

### 12.2. Mục tiêu đọc

- 60 paper đọc rộng và gắn tag.
- 15 paper đọc chi tiết, tái dựng architecture/experiment table.
- 5 phương pháp/model đại diện để đối sánh theo yêu cầu giảng viên:
  - một nền tảng trước 2020 hoặc knowledge tracing truyền thống;
  - RAG 2020;
  - ba hướng trong giai đoạn 2020-2024 như multimodal QA, Self-RAG/CRAG và GraphRAG;
  - ít nhất một hướng mới 2024-2025 như reliable/agentic RAG hoặc multi-agent filtering.

Con số và paper cuối cùng chỉ được khóa sau khi kiểm tra code, dataset, license và khả năng tái lập.

### 12.3. Paper nền tảng đã xác định ban đầu

1. Lewis et al., [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://papers.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html), NeurIPS 2020.
2. Talmor et al., [MultiModalQA](https://arxiv.org/abs/2104.06039), 2021.
3. Asai et al., [Self-RAG](https://openreview.net/forum?id=hSyW5go0v8), ICLR 2024.
4. Yan et al., [Corrective Retrieval Augmented Generation](https://arxiv.org/abs/2401.15884), 2024.
5. Edge et al., [From Local to Global: A Graph RAG Approach](https://www.microsoft.com/en-us/research/publication/from-local-to-global-a-graph-rag-approach-to-query-focused-summarization/), 2024.
6. Niu et al., [RAGTruth](https://aclanthology.org/2024.acl-long.585/), ACL 2024.
7. Choi et al., [EdNet](https://arxiv.org/abs/1912.03072), 2019.
8. Wang et al., [Towards Reliable Agents](https://aclanthology.org/2025.naacl-industry.53/), NAACL 2025.
9. Chang et al., [MAIN-RAG](https://aclanthology.org/2025.acl-long.131/), ACL 2025.
10. Katsis et al., [mtRAG](https://aclanthology.org/2025.tacl-1.36/), TACL 2025.

Danh sách trên là seed list, chưa thay thế systematic literature review.

---

## 13. Trạng thái cải tiến dự án TheDocAI

### 13.1. Nguyên tắc đã áp dụng

- Không viết lại toàn bộ `ChatPipeline`; fast/standard route vẫn tái sử dụng pipeline hiện tại.
- Complexity Router deterministic được đặt sau safety checks; chỉ multi-step route gọi workflow Agentic.
- Contract/state/evidence được version hóa trước khi mở rộng Agent.
- Tính năng Agentic có persistent trace, finalizer, recovery và regression test; không chỉ có UI demo.

### 13.2. Backend foundation hiện hành và phần còn mở

| Miền code | Trạng thái hiện hành |
|---|---|
| `server/app/services/conversation/chat_pipeline.py` | Tách route decision khỏi pipeline; giữ compatibility SSE và mode policy |
| `server/app/services/agents/` | Coordinator, Evidence, Learning Decision và Critic; Learning Decision chỉ chạy có điều kiện |
| `server/app/services/agentic/` | Typed contract, registry, validator, DAG scheduler, budget, persistence, finalizer, checkpoint và recovery lease |
| `server/app/services/tools/` | Tool Registry typed contract; adapter cho retrieval/graph/media/table/study/quality |
| `server/app/services/search/` | Trả evidence có modality locator và retrieval score |
| `server/app/services/quality/` | Claim-evidence verification, citation validation và decision validation |
| `server/app/services/learner/` | Learner state, concept mastery, observation và action ranking |
| `server/app/db/models.py` + Alembic | Agent runs, steps, tool calls, evidence, decisions và approvals |
| `server/app/api/v1/chat.py` | SSE events cho plan/step/evidence/verification/artifact |
| `server/app/api/v1/agent_runs.py` | API đọc run/step/event/decision/recommendation/approval theo ACL và approve/reject idempotent cho chủ run |
| `server/evaluation/` | Đã có schema, validation-only Research Gate, B0-B3/P0-P3 runner, metric, run manifest và JSONL/CSV export; run có prediction lỗi mặc định không được xem là thành công; B4-B5 và benchmark test split được duyệt vẫn chưa hoàn tất |

Các đường dẫn trên phản ánh code pilot hiện tại; phần chưa triển khai được ghi rõ và inventory/UML phải tiếp tục đồng bộ sau mỗi thay đổi.

### 13.3. Frontend

| Miền code | Trạng thái/phạm vi |
|---|---|
| `Chat.tsx` | Hiển thị multi-step trace, evidence, approval và Study run mà không lộ chain-of-thought |
| `components/chat/` | AgentTracePanel, LearningDecisionCard và trạng thái durable run |
| `Transformations.tsx` | Nhận Study artifact từ Chat qua run/deep link và mở cùng Học ngay viewer |
| `Analytics.tsx` | Hiển thị usage/cost/activity; learner benchmark vẫn thuộc protocol nghiên cứu |
| `lib/api.ts` | Typed contracts cho Agent events/run/evidence/decision |
| i18n | Loading, retry, error, approval và verification state |

### 13.4. Vertical slice kỹ thuật hiện hành

Một yêu cầu đa nguồn chạy theo luồng:

`Chat request -> Request Router -> Coordinator -> Evidence Agent -> retrieval tools -> EvidenceBundle -> Critic -> answer có citation -> SSE -> persistent trace -> reload vẫn xem được run`.

Vertical slice kỹ thuật đã đáp ứng các gate sau; benchmark so sánh vẫn là công việc nghiên cứu riêng:

- Cùng câu hỏi chạy được B3 và P1.
- Có evidence locator đúng.
- Critic có accept/retrieve_more/refuse.
- Có timeout/cancel/budget.
- Trace xem lại được sau reload.
- Có integration test và không regression fast/standard chat.

LearningDecisionAgent đã có regression, replay trên bộ Cognitive Tutor bổ sung
và đối sánh ràng buộc với LLM cố định. Đây chưa phải nhãn chuyên gia cho hành
động tối ưu hoặc thực nghiệm hiệu quả học tập; xem protocol quyết định riêng.

---

## 14. Lộ trình thực nghiệm và phát triển

### Giai đoạn A - Chốt nghiên cứu (đang thực hiện)

- Duyệt problem statement, RQ và hypothesis với giảng viên.
- Hoàn thành 60/15/5 paper matrix.
- Kiểm tra dataset/license và khóa split.
- Khóa baseline/config/metric protocol.

### Giai đoạn B - Baseline tái lập (pilot development đã chạy; full locked run còn mở)

- Tạo common JSONL schema và evaluation runner.
- Chạy B0, B1, B2, B3 trên pilot set.
- Lưu raw outputs/config/trace.
- Sửa protocol nếu có lỗi nhưng chưa được xem test set chính thức.

### Giai đoạn C - Proposed vertical slice (runtime hoàn thành; comparative experiment còn mở)

- Persistent workflow và typed tools.
- Evidence Agent, Coordinator và Critic.
- Chạy P0/P1 và ablation chính.

### Giai đoạn D - Full experiment và paper (chưa bắt đầu)

- Khóa code/config.
- Chạy test chính thức.
- Statistical test, confidence interval và error analysis.
- Viết manuscript, artifact appendix và reproducibility checklist.

---

## 15. Rủi ro và phương án giảm thiểu

| Rủi ro | Hệ quả | Giảm thiểu |
|---|---|---|
| Scope quá rộng | Không hoàn thành experiment | T1/T2 là chính; T3 dùng protocol riêng; không thêm Agent ngoài bốn Agent |
| Agent chỉ là đổi tên service | Đóng góp yếu | Agent phải có goal/state/action choice/evaluation/next-step decision |
| Baseline không công bằng | Kết quả không đáng tin | Khóa model, token, split, prompt protocol và lưu config |
| Data leakage | Metric tăng giả | Split theo document/time; checksum test; không tune trên test |
| LLM judge bias | Kết luận sai | Blind order, human subset và deterministic citation checks |
| Cost/latency cao | Không dùng được thực tế | Complexity router, budget, parallel tools và Pareto analysis |
| Hai public dataset chưa bao phủ tiếng Việt/audio-video | Khó khái quát sang toàn bộ sản phẩm | Giới hạn claim và ghi phần mở rộng thành future work |
| Recommendation thiếu gold label | Không đánh giá được | Không đưa chất lượng quyết định học tập vào claim hiện tại |
| Paper không kịp deadline | Không có submission | Viết manuscript song song từ protocol/method; chỉ chọn venue phù hợp sau kết quả |

---

## 16. Tiêu chí Go/No-Go

Nhóm chỉ giữ kiến trúc Multi-Agent đầy đủ nếu pilot cho thấy ít nhất một trong các điều kiện:

- Faithfulness/Citation F1 tăng có ý nghĩa so với B3.
- Hallucination giảm mà false refusal không tăng quá mức được duyệt.
- Task Completion/Tool Selection tăng trên multi-step tasks.
- Chất lượng tăng nằm trên Pareto frontier latency/cost.

Nếu không đạt:

- Hạ module không hiệu quả thành optional tool.
- Giảm số Agent hoặc số vòng re-plan.
- Chuyển đóng góp sang evidence verification/router nếu phần này có kết quả tốt hơn.
- Báo negative result trung thực, không thay metric sau khi nhìn test result.

---

## 17. Nội dung cần giảng viên xác nhận

1. Problem statement và việc chọn T1/T2 làm đóng góp chính đã đủ hẹp chưa?
2. Có giữ T3 personalized decision trong cùng paper hay tách thành experiment/phần mở rộng?
3. MultiModalQA và RAGTruth có đủ cho RQ1-RQ2, hay giảng viên yêu cầu thêm dataset thứ ba?
4. Bộ so sánh dự kiến B0-B5/P0-P3 đã đủ đại diện từ cũ đến mới chưa?
5. Metrics chính nên khóa là Faithfulness, Citation F1 và Task Completion hay bổ sung metric bắt buộc khác?
6. Có cần mở lại RQ3 bằng một protocol riêng sau khi hoàn thành RQ1-RQ2 không?
7. Giảng viên đề xuất venue/workshop nào phù hợp sau khi có pilot result?

---

## 18. Kết quả mong đợi cuối đề tài

- Một kiến trúc và implementation có thể tái lập, không chỉ là giao diện demo.
- Một protocol có version, seed và manifest rõ trên MultiModalQA và RAGTruth.
- Bảng đối sánh Direct LLM, sparse/dense/hybrid/corrective RAG và Multi-Agent RAG.
- Ablation chứng minh hoặc bác bỏ vai trò của Critic, graph và re-plan.
- Phân tích trade-off quality-latency-cost và failure taxonomy.
- Web prototype minh họa Chat, evidence, trace, artifact và quyết định học tập.
- Manuscript tiếng Anh và repository thực nghiệm có config, seed, manifest và hướng dẫn tái lập.
