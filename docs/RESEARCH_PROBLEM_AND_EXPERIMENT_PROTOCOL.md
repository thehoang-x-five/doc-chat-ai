# Đặc tả bài toán nghiên cứu và protocol thực nghiệm

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân  
**Phiên bản:** Draft 0.1 - 29/08/2026  
**Mục đích:** Tài liệu xin ý kiến giảng viên trước khi triển khai rộng phần Multi-Agent và chạy thực nghiệm chính thức.  
**Lưu ý:** Những Agent, dataset nội bộ và kết quả đối sánh được mô tả bên dưới là kế hoạch nghiên cứu, không được xem là đã triển khai hoặc đã đạt kết quả.

---

## 1. Tóm tắt hướng nghiên cứu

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

Nhóm không huấn luyện foundation model mới. Nghiên cứu nằm ở kiến trúc điều phối, biểu diễn bằng chứng, policy kiểm chứng, learner-aware decision và kết quả thực nghiệm có kiểm soát.

---

## 4. Hiện trạng hệ thống TheDocAI

### 4.1. Năng lực có thể tái sử dụng

- Upload và xử lý PDF, Office, ảnh, text, web, YouTube, audio/video.
- OCR/ASR, chunking, embedding, pgvector, BM25, graph retrieval và rerank.
- Chat SSE với RAG-only, Hybrid và LLM-only.
- Citation, paragraph mapping, quality check và corrective flow.
- Memory graph, rolling summary và learner-related study artifacts.
- Transformations tạo summary, quiz, flashcard, exam, audio/video artifact.
- Auth, workspace ACL, provider routing, API key và background worker.

### 4.2. Giới hạn hiện tại liên quan trực tiếp đến nghiên cứu

- `chat_pipeline.py` là pipeline imperative lớn, chưa có workflow state bền vững và Agent/Tool contract rõ ràng.
- `trace_id` mới hỗ trợ request trace; chưa có persistent Agent Run/Step/Tool Call/Evidence/Decision.
- Citation hiện có nhưng chưa dùng một schema chung cho page, bbox, table cell và timestamp.
- Quality check chủ yếu tập trung answer RAG; chưa kiểm tra plan, tool selection và learning decision.
- Chat và Transformations chưa dùng một workflow Agent thống nhất.
- Chưa có evaluation harness khóa cấu hình để chạy các baseline trên cùng dataset.

### 4.3. Trạng thái triển khai pilot kỹ thuật ngày 16/09/2026

Các giới hạn ở mục 4.2 mô tả baseline trước nâng cấp. Code hiện đã có vertical slice đồng bộ cho Complexity Router, P0, P1, typed Evidence locator, persistent run/step/evidence/decision/outbox, SSE trace và evaluation runner B0-B3/P0-P1. `CriticVerificationAgent` kiểm tra claim và mọi nội dung do nhánh `revise` tạo ra phải được kiểm chứng lại trước khi phát hành. Citation cuối chỉ xuất evidence được câu trả lời tham chiếu; evidence retrieval đầy đủ vẫn nằm trong run provenance. Citation URL/graph/multimodal không có chunk được lưu trong message metadata để không mất locator sau reload. Failure/cancel đóng step đang chạy để trace không còn trạng thái treo.

Phần này mới xác nhận khả năng chạy phần mềm. Research Gate, benchmark được duyệt, khóa cấu hình, pilot B0-B3/P0-P1, ablation và kết luận thống kê vẫn chưa hoàn tất. Runtime hiện chạy đồng bộ trong request; distributed Agent worker, outbox dispatcher, cost metering chuẩn hóa và `LearningDecisionAgent` chưa được triển khai.

---

## 5. Hiện trạng nghiên cứu và khoảng trống dự kiến

### 5.1. Các hướng liên quan

| Hướng | Năng lực đã được nghiên cứu | Giới hạn cần kiểm chứng thêm trong phạm vi đề tài |
|---|---|---|
| Direct LLM | Sinh câu trả lời linh hoạt | Thiếu provenance, dễ unsupported claim |
| Standard RAG | Kết hợp parametric và non-parametric memory | Phụ thuộc retrieval; citation đúng chưa đồng nghĩa claim được hỗ trợ |
| Self-RAG | Mô hình tự quyết định retrieve và tự critique | Không trực tiếp giải quyết learner state và evidence locator đa modality trong sản phẩm hiện tại |
| Corrective RAG | Đánh giá retrieval và kích hoạt hành động sửa | Tập trung sửa retrieval; chưa phải workflow học tập nhiều bước hoàn chỉnh |
| GraphRAG | Hỗ trợ global question/sensemaking trên corpus lớn | Cost/indexing và provenance chi tiết cần đánh giá theo bài toán học liệu |
| Multimodal QA | Reasoning qua text, table và image | Chưa bao phủ đầy đủ workflow cá nhân hóa, audio/video và decision trace |
| Multi-Agent RAG | Phân vai lọc/retrieve/verify và giải quyết nhiệm vụ phức tạp | Dễ tăng overhead; cần so với Hybrid RAG mạnh trong cùng ngân sách |
| Knowledge tracing | Mô hình hóa trạng thái kiến thức theo tương tác | Thường tách rời retrieval/citation và reasoning trên học liệu người dùng |

### 5.2. Khoảng trống nghiên cứu nhóm nhắm tới

Khoảng trống chính không phải là “chưa ai từng dùng Agent/RAG trong giáo dục”. Phát biểu thận trọng của nhóm là:

> Chưa có đủ bằng chứng thực nghiệm trong phạm vi nhóm khảo sát cho thấy một workflow kết hợp evidence đa phương thức có định vị, Critic kiểm chứng, bounded re-plan và learner-aware decision luôn vượt một Hybrid RAG mạnh trong cùng model và budget, đặc biệt trên học liệu tiếng Việt có page/timestamp citation.

Bốn câu hỏi còn mở cần thực nghiệm:

1. Multi-Agent có tạo cải thiện đủ lớn để bù latency/token overhead không?
2. Critic cải thiện Faithfulness/Citation Accuracy hay chỉ tăng số lần gọi LLM?
3. Graph và multimodal tools hữu ích ở loại câu hỏi nào, gây nhiễu ở loại nào?
4. Learner state giúp xếp hạng hành động tốt hơn rule-only/LLM-only đến mức nào?

Phát biểu này sẽ được cập nhật sau khi hoàn thành sheet 60/15/5 paper; không dùng từ “đầu tiên” hoặc “duy nhất” nếu chưa có systematic evidence.

---

## 6. Kiến trúc đề xuất

### 6.1. Ba tuyến thực thi

1. **Fast Chat:** greeting, chitchat, LLM-only đơn giản; không khởi chạy Agent graph.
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

- H1: Decision Agent tăng expert agreement/NDCG@k trên decision cases.
- H0: Learner state không tạo khác biệt có ý nghĩa.

Latency, token và cost là nhóm metrics trade-off bắt buộc cho RQ1-RQ3. Kết quả phải báo Pareto frontier thay vì tạo thêm RQ chỉ để chọn hệ thống có điểm chất lượng cao nhất.

---

## 8. Dataset và protocol dữ liệu

### 8.1. Dataset cốt lõi

#### D1 - MultiModalQA

- Mục đích: T1, câu hỏi kết hợp text/table/image và multi-hop.
- Quy mô công bố: 29.918 câu hỏi.
- Dùng split chính thức nếu khả dụng.
- Chỉ chuyển đổi format, không thay đổi gold answer.
- Nguồn: [MultiModalQA](https://arxiv.org/abs/2104.06039).

#### D2 - EdNet

- Mục đích: xây learner state theo chuỗi thời gian và kiểm tra weak-concept prediction.
- Quy mô công bố: hơn 131 triệu interactions từ hơn 784 nghìn learners.
- Giai đoạn pilot dùng subset có seed cố định để kiểm soát tài nguyên.
- Split theo thời gian trong từng user; tuyệt đối không để future interaction vào input.
- EdNet không trực tiếp cung cấp gold “hành động học tốt nhất”; recommendation quality phải đánh giá thêm bằng decision cases có expert label.
- Nguồn: [EdNet](https://arxiv.org/abs/1912.03072).

#### D3 - TheDocAI Learning Evidence Benchmark

- Mục đích: kiểm tra end-to-end trên tiếng Việt và modality thực tế của sản phẩm.
- Nguồn: giáo trình/slide/tables/images/audio-video transcript có quyền sử dụng.
- Mỗi mẫu gồm `question`, `task_type`, `answerability`, `gold_answer`, `required_evidence`, `locator`, `difficulty` và `notes`.
- Locator bắt buộc: page/paragraph, bbox, sheet-cell hoặc timestamp.
- Mục tiêu pilot: 100-150 câu; sau pilot mới chốt quy mô chính thức.
- Ít nhất hai người annotation độc lập; giải quyết bất đồng và báo Cohen's kappa.
- Tài liệu test không dùng để chỉnh prompt/retrieval rule.

### 8.2. Dataset bổ trợ

#### D4 - RAGTruth

- Mục đích: kiểm tra Critic/hallucination detector trên claim-level/word-level annotation.
- Không dùng thay thế benchmark end-to-end citation của nhóm.
- Nguồn: [RAGTruth, ACL 2024](https://aclanthology.org/2024.acl-long.585/).

### 8.3. Chia dữ liệu

- Public dataset: ưu tiên official train/dev/test.
- Internal benchmark: chia theo document/topic, không chia ngẫu nhiên các chunk cùng tài liệu sang cả dev và test.
- Prompt/retrieval tuning chỉ dùng train/dev.
- Test set khóa checksum trước lần chạy chính thức.
- Mọi sampling lưu seed, script và manifest.
- Báo rõ mẫu bị loại và lý do; không loại mẫu chỉ vì hệ thống trả lời sai.

### 8.4. Kiểm tra license và dữ liệu cá nhân

- Lưu license/source URL/version/date download của mỗi dataset.
- Không đưa tài liệu cá nhân hoặc dữ liệu người học thật vào benchmark công khai khi chưa ẩn danh/được phép.
- EdNet được công bố cho mục đích nghiên cứu phi thương mại; nhóm phải kiểm tra lại điều khoản tại thời điểm tải.
- Internal benchmark chỉ phát hành phần có quyền chia sẻ; nếu không, phát hành schema/script và hash manifest.
- Learner data dùng cho nghiên cứu phải có consent/purpose, retention và deletion policy; export/reset dữ liệu sản phẩm không được làm rò dữ liệu benchmark hoặc user/workspace khác.

---

## 9. Baseline, proposed model và ablation

### 9.1. Nhóm QA/RAG

| Mã | Cấu hình | Retrieval | Verification | Agent |
|---|---|---|---|---|
| B0 | Direct LLM | Không | Output safety cơ bản | Không |
| B1 | BM25 + LLM | Sparse | Không | Không |
| B2 | Vector RAG | Dense | Không | Không |
| B3 | Current Hybrid RAG | BM25 + vector + graph/rerank theo cấu hình | Quality pipeline hiện tại | Không |
| B4 | Self-RAG hoặc CRAG adaptation | Retrieve + correction | Self/corrective check | Không |
| B5 | MAIN-RAG reproduction nếu khả thi | Theo cấu hình paper/source code được xác minh | Theo cấu hình paper | Có |
| P0 | Coordinator + Evidence | Agent chọn retrieval | Không có Critic | Có |
| P1 | Full Evidence-Critic Multi-Agent | Evidence Agent | Critic + bounded re-plan | Có |

### 9.2. Nhóm quyết định học tập

| Mã | Cấu hình | Learner state | Decision method |
|---|---|---|---|
| D0 | Rule-only | mastery/recency thống kê | Luật cố định |
| D1 | LLM-only | Summary lịch sử | LLM xếp hạng không retrieval |
| D2 | Hybrid RAG + learner context | Learner state | Prompt một bước |
| P2 | LearningDecisionAgent | Learner state + verified evidence | Candidate generation + ranking + Critic |

### 9.3. Ablation bắt buộc

- `P1 - Critic`.
- `P1 - graph retrieval`.
- `P1 - bounded re-plan`.
- `P1 - modality-aware locator`.
- `P2 - learner state`.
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

### 10.5. Learning decision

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

## 13. Dự kiến sửa dự án TheDocAI

### 13.1. Nguyên tắc triển khai

- Không viết lại toàn bộ `ChatPipeline` ngay.
- Thêm Request Router phía trước; fast/standard route vẫn tái sử dụng pipeline hiện tại.
- Chỉ multi-step route gọi workflow mới.
- Chốt contract/state/evidence trước khi code Agent.
- Mọi tính năng mới phải có persistent trace và test; không chỉ có UI demo.

### 13.2. Backend foundation

Các phần dự kiến thêm/sửa:

| Miền code | Thay đổi dự kiến |
|---|---|
| `server/app/services/conversation/chat_pipeline.py` | Tách route decision khỏi pipeline; giữ compatibility SSE và mode policy |
| `server/app/services/agents/` | Đã có Coordinator, Evidence và Critic cho P0/P1; Learning Decision Agent được hoãn |
| `server/app/services/agentic/` | Đã có typed contract, global budget, lifecycle, tool registry, request router và persistence đồng bộ |
| `server/app/services/tools/` | Tool Registry typed contract; adapter cho retrieval/graph/media/table/study/quality |
| `server/app/services/search/` | Trả evidence có modality locator và retrieval score |
| `server/app/services/quality/` | Claim-evidence verification, citation validation và decision validation |
| `server/app/services/learner/` | Learner state, concept mastery, observation và action ranking |
| `server/app/db/models.py` + Alembic | Agent runs, steps, tool calls, evidence, decisions và approvals |
| `server/app/api/v1/chat.py` | SSE events cho plan/step/evidence/verification/artifact |
| `server/app/api/v1/agent_runs.py` | Hiện có API đọc run/step/event theo workspace ACL; cancel/retry/approval endpoint chưa triển khai |
| `server/evaluation/` | Đã có schema, validation-only Research Gate, B0-B3/P0-P1 runner, metric, run manifest và JSONL/CSV export; run có prediction lỗi mặc định không được xem là thành công; chưa có benchmark đã duyệt |

Các đường dẫn trên phản ánh code pilot hiện tại; phần chưa triển khai được ghi rõ và inventory/UML phải tiếp tục đồng bộ sau mỗi thay đổi.

### 13.3. Frontend

| Miền code | Thay đổi dự kiến |
|---|---|
| `Chat.tsx` | Hiển thị trạng thái multi-step gọn, evidence và artifact; không lộ chain-of-thought |
| `components/agentic/` | Run panel, step timeline, evidence list, verification badge và approval card |
| `Transformations.tsx` | Nhận artifact từ Chat/Agent và gửi kết quả ngược lại Chat để phân tích |
| `Dashboard.tsx` | Hiển thị learner state, weak concepts và recommended actions |
| `lib/api.ts` | Typed contracts cho Agent events/run/evidence/decision |
| i18n | Đầy đủ loading, retry, cancel, error, approval và verification state |

### 13.4. Vertical slice đầu tiên

Một yêu cầu đa nguồn chạy theo luồng:

`Chat request -> Request Router -> Coordinator -> Evidence Agent -> retrieval tools -> EvidenceBundle -> Critic -> answer có citation -> SSE -> persistent trace -> reload vẫn xem được run`.

Vertical slice chỉ được xem là hoàn thành khi:

- Cùng câu hỏi chạy được B3 và P1.
- Có evidence locator đúng.
- Critic có accept/retrieve_more/refuse.
- Có timeout/cancel/budget.
- Trace xem lại được sau reload.
- Có integration test và không regression fast/standard chat.

LearningDecisionAgent chỉ triển khai sau khi vertical slice trên ổn định.

---

## 14. Lộ trình thực nghiệm và phát triển

### Giai đoạn A - Chốt nghiên cứu

- Duyệt problem statement, RQ và hypothesis với giảng viên.
- Hoàn thành 60/15/5 paper matrix.
- Kiểm tra dataset/license và khóa split.
- Khóa baseline/config/metric protocol.

### Giai đoạn B - Baseline tái lập

- Tạo common JSONL schema và evaluation runner.
- Chạy B0, B1, B2, B3 trên pilot set.
- Lưu raw outputs/config/trace.
- Sửa protocol nếu có lỗi nhưng chưa được xem test set chính thức.

### Giai đoạn C - Proposed vertical slice

- Persistent workflow và typed tools.
- Evidence Agent, Coordinator và Critic.
- Chạy P0/P1 và ablation chính.

### Giai đoạn D - Learner decision

- EdNet temporal preprocessing và learner state.
- Internal decision cases có expert label.
- Chạy D0/D1/D2/P2.

### Giai đoạn E - Full experiment và paper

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
| Internal dataset nhỏ | Khó khái quát | Kết hợp public benchmark, báo giới hạn và phát hành schema/script |
| Recommendation thiếu gold label | Không đánh giá được | Expert annotation; EdNet chỉ dùng đúng cho learner sequence task |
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
3. MultiModalQA + EdNet + internal benchmark có phù hợp, hay cần thay một dataset theo hướng bộ môn?
4. Bộ baseline B0-B5/P0-P1 đã đủ đại diện từ cũ đến mới chưa?
5. Metrics chính nên khóa là Faithfulness, Citation F1 và Task Completion hay bổ sung metric bắt buộc khác?
6. Quy mô annotation nội bộ tối thiểu và yêu cầu chuyên gia đánh giá decision cases là bao nhiêu?
7. Giảng viên đề xuất venue/workshop nào phù hợp sau khi có pilot result?

---

## 18. Kết quả mong đợi cuối đề tài

- Một kiến trúc và implementation có thể tái lập, không chỉ là giao diện demo.
- Một benchmark/protocol rõ cho học liệu đa phương thức tiếng Việt và citation locator.
- Bảng đối sánh Direct LLM, sparse/dense/hybrid/corrective RAG và Multi-Agent RAG.
- Ablation chứng minh hoặc bác bỏ vai trò của Critic, graph, re-plan và learner state.
- Phân tích trade-off quality-latency-cost và failure taxonomy.
- Web prototype minh họa Chat, evidence, trace, artifact và quyết định học tập.
- Manuscript tiếng Anh và repository thực nghiệm có config, seed, manifest và hướng dẫn tái lập.
