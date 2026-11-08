# Ma trận chế độ Chat

## Contract hiện hành đối chiếu 26/10

Chat cache `policy:v11`; P0/P1 v6, P2 v6/P3 v14 và Critic v9. Ranker v11
yêu cầu confidence tổng và concept liên quan đều >= 0,4, tối thiểu hai quan sát
có provenance trước cá nhân hóa; thiếu điều kiện thì diagnostic. Quiz mới chấm
ordered answers bằng khóa DB, không lấy score client làm learner observation.
Các bảng kiểm có ngày ở cuối giữ nguyên phạm vi lịch sử, không phải kết quả mới.

## Bổ sung lịch sử ngày 23/10: attribution và quyết định

Cache policy v10; P2 v6/P3 v14, Critic v9 không đổi. Standard RAG lọc nguồn theo
marker thật trước SSE và lúc lưu, giữ số gốc khi reload. UI không tự chèn citation
theo từ trùng, không lấy mọi nguồn truy hồi khi câu trả lời không dẫn nguồn;
không đổi ba chính sách nguồn. Phủ định toàn tài liệu trong tuyến Standard RAG
được thu hẹp thành limitation nếu chưa có kiểm coverage toàn nguồn. Điểm quyết
định là heuristic, không phải xác suất; ranker tôn trọng phút/chủ đề và profile
được làm trơn. Xem [bổ sung thực nghiệm quyết định](../../research/LEARNING_DECISION_PROTOCOL.md).

## Hai khái niệm không được trộn lẫn

- `chat_mode` quyết định nguồn tri thức và policy của một lượt chat: `rag_only`, `hybrid`, `llm_only`.
- `execution_mode` chọn kiến trúc thực thi: `auto`, `fast`, `rag`, `multi_agent`. Field đã có trong `ChatStreamRequest`; `auto` dùng Complexity Router deterministic, còn giá trị tường minh phục vụ kiểm thử/đối sánh.

Mode được lưu theo request/message, không khóa ở conversation-level. Người dùng có thể đổi mode giữa các lượt trong cùng conversation.

**Bố cục Chat (25/10):** Khi viewport dưới 768 px hoặc vùng Chat còn dưới 840 px,
danh sách hội thoại và panel bộ nhớ/tìm
kiếm/thư viện ảnh mở thành Sheet thay vì cùng chiếm chiều ngang. Nút danh sách
ở đầu khung Chat giữ đường vào các panel; chọn hội thoại đóng Sheet. Desktop
giữ các panel cạnh nhau. Chiều cao Chat tính theo phần viewport còn lại sau
header; ô nhập được phép co và popover nguồn bị giới hạn theo viewport.
Đây là thay đổi hiển thị, không thay mode, nguồn hay quyền truy cập.

Mốc coverage 21/10 (được các bổ sung 23/10 bên dưới cập nhật): RAG prompts không được coi các đoạn truy hồi
là audit toàn tài liệu, tự gán tên cho một lớp chưa xác định hoặc định vị ảnh chỉ
do giống hình. Ở tuyến Agent, Critic v8 giữ kiểm tra phủ định toàn nguồn của v7,
nhưng không nhầm lời từ chối khẳng định phủ định đó với chính phủ định factual;
gap trong các đoạn truy hồi vẫn là limitation. Draft/Critic
prompts v8 và Chat cache policy v7 ghi nhận bản sửa. Đây là contract và regression,
không phải bảo đảm mọi đầu ra LLM đã đúng hoặc benchmark đã đạt.

## Chế độ thường

Bổ sung chốt cấu trúc: workflow P0/P1 v6, P2 v5, P3 v13 và cache v9 không cho
xuất hàng Markdown thiếu dấu đóng/cột hoặc biến draft bị cắt thành partial prose.
Không đổi Critic v9 theo kết quả test dataset, không đổi ba chính sách nguồn UI.

Cập nhật 23/10: Critic v9 nhận diện gap trong "các đoạn trích"; workflow chỉ
giữ citation đã được xác minh cho chính mệnh đề đó, loại marker thừa và ẩn hàng
bảng factual chưa xác minh được. Context ảnh dùng cùng số Evidence với text.
Cache policy v8; không đổi ba mode hoặc SSE contract.

| Input | RAG-only | Hybrid | LLM-only |
|---|---|---|---|
| Text thường | Greeting và social/system chitchat có phản hồi xác định (ví dụ: “bạn là ai”, cảm ơn, tạm biệt) trả trực tiếp; câu hỏi factual bắt buộc tìm tài liệu và cần citation | Có thể direct cho greeting/chitchat; document query ưu tiên RAG, sau đó được bổ sung kiến thức AI khi evidence thiếu và phải tách rõ phần không có citation | Greeting trả trực tiếp; nội dung khác dùng LLM với history + latest rolling summary |
| Text + ảnh | Vision flow hiện có đọc ảnh; factual answer vẫn chỉ được dùng tài liệu canonical có citation | Câu hỏi đơn giản dùng vision flow hiện có; yêu cầu phức tạp có thể vào Multi-Agent, nơi ảnh được phân tích thành Evidence scope theo user/workspace và hợp nhất với evidence tài liệu | Vision trực tiếp, không docs/tool/citation |
| Chỉ ảnh | Vision mô tả ảnh do user cung cấp | Vision mô tả ảnh; không tự ép vào Multi-Agent nếu không có mục tiêu nhiều bước | Vision mô tả ảnh |
| Prompt yêu cầu tạo ảnh | Từ chối vì RAG-only không tạo ảnh | Nhắc bật Image Generation mode | Nhắc bật Image Generation mode |
| `document_ids=[]` | Trả thông báo không có tài liệu được chọn | Chuẩn hóa thành không filter cụ thể và tiếp tục | Bỏ qua documents và tiếp tục |
| Metadata tài liệu | Chỉ internal document tools | Internal document tools | Không document tools |

### Học liệu đa phương thức đã lưu

**Hội thoại nối tiếp và kế hoạch (25/10):** “Chỉ học liệu” không phải chế độ
chép nguyên văn. Người dùng có thể yêu cầu giải thích lại, tóm tắt, bài luyện
hoặc kế hoạch dựa trên nguồn. Câu nối tiếp như “vậy ...”, “thế thì ...”,
“this topic” được giải tham chiếu từ hội thoại giới hạn trước khi truy hồi và
rerank; câu trả lời cũ vẫn là dữ liệu chưa xác minh, không là bằng chứng mới.
Nội dung chuyên môn cần nguồn hiện tại; số buổi/thời lượng/thứ tự tự đề xuất
được ghi rõ là gợi ý có thể điều chỉnh, không phải quy định từ tài liệu hoặc
đánh giá năng lực người học. Không có evidence hợp lệ vẫn từ chối/giới hạn;
không tự chuyển sang Hybrid hay hạ ngưỡng citation. Cache policy v11 thay v10.

| Evidence trong kho | RAG-only | Hybrid | LLM-only |
|---|---|---|---|
| Ảnh/biểu đồ gốc | Native CLIP retrieval; câu factual chỉ phát hành khi có parent chunk/citation canonical | Native CLIP tham gia weighted RRF; route Agent phức tạp có thể nạp pixel của evidence đã chọn vào vision draft | Không truy cập kho tài liệu |
| Bảng/worksheet | Table embedding riêng, giữ page/sheet/cell locator và citation chunk cha | Table channel tham gia RRF cùng text/graph/visual | Không truy cập kho tài liệu |
| Audio/video | Truy xuất transcript ASR có timestamp | Transcript ASR có timestamp tham gia text retrieval | Không truy cập kho tài liệu |

`visual` và `table` có trạng thái capability độc lập theo document version. Một
kênh lỗi chỉ làm kênh đó `degraded/failed`; text hợp lệ vẫn phục vụ được. Hệ
thống chưa có native waveform hoặc continuous-video embedding.

## Khi bật Image Generation mode

| Input | RAG-only | Hybrid | LLM-only |
|---|---|---|---|
| Prompt tạo ảnh | Chặn | Tạo ảnh; có thể dùng tài liệu để enrich nếu intent cần docs | Tạo ảnh trực tiếp, không RAG |
| Prompt + ảnh reference | Chặn | Vision phân tích reference, có thể thêm RAG context, rồi tạo ảnh | Vision phân tích reference rồi tạo ảnh |
| Chỉ ảnh, không prompt | Chặn hoặc yêu cầu prompt rõ | Yêu cầu mô tả ảnh cần tạo/chỉnh | Yêu cầu mô tả ảnh cần tạo/chỉnh |

Image generation chỉ chạy khi `image_generation_mode=true`. Intent tạo ảnh không được tự phát sinh chi phí ở chế độ thường.

## Policy theo bước

| Bước | RAG-only | Hybrid | LLM-only |
|---|---|---|---|
| Auth, ACL, rate limit | Có; Redis dùng chung giữa replica; áp dụng cho stream, edit/reprocess và buffered send trước khi sửa DB | Có | Có |
| Dedup cache | Có; processing lock nguyên tử được lấy trước khi lưu user message, key chứa mode, model, document IDs và conversation | Có | Có |
| Guardrails + PII | Có; mặc định fail-closed khi checker lỗi | Có | Có |
| Universal intent detection | Có | Có | Có |
| Greeting/conversational bypass | Greeting và social/system chitchat có `direct_response` được trả trực tiếp vì không chứa factual claim; conversational knowledge không bypass policy tài liệu | Có thể direct | Greeting direct; conversational dùng Direct LLM branch |
| Document tools | Có, internal only; ACL workspace + source scope bắt buộc | Có, internal only; ACL workspace + source scope bắt buộc | Bỏ qua toàn bộ tool layer |
| Utility/external tools | Không trong chat policy hiện tại | Không trong chat policy hiện tại | Không |
| Recent history | Giải tham chiếu truy vấn; với câu nối tiếp rõ như “phần vừa trả lời”/“previous answer”, tối đa 6 lượt × 1200 ký tự được đưa vào JSON `conversation_reference_only`, không là bằng chứng. Vẫn chỉ dẫn nguồn tài liệu hiện tại | Có | Có |
| Rolling summary | Chỉ dùng để viết lại truy vấn/giải tham chiếu; không đưa vào prompt trả lời cuối | Có | Có, chỉ giữ continuity |
| Memori/graph | Không đưa vào factual answer hoặc prompt sinh câu trả lời cuối | Có thể tham gia context; conversational recall chỉ dùng fact/graph đã duyệt và có timeout ngắn | Không làm nguồn factual |
| Document retrieval | Bắt buộc cho document factual answer; có text/visual/table và temporal-text theo intent | Khi intent/query cần; weighted RRF hỗ trợ text vector, PostgreSQL FTS (`bm25` compatibility channel), graph, visual và table. Evidence Agent trung tính hiện dùng semantic vector/FTS; native theo intent, discovery trung tính là TARGET W03 | Không |
| Citation | Bắt buộc khi answer dựa trên docs | Có khi dùng docs | Không |
| Corrective RAG | Không fallback ra ngoài docs | Chỉ sửa các claim gắn với tài liệu; không được xóa phần kiến thức AI hợp lệ chỉ vì phần đó không nằm trong docs | Không |
| Output safety | Có cho mọi early return và full path | Có | Có |

## Đổi mode trong conversation

1. Mỗi user message lưu request metadata: mode, model requested, document IDs, image flags và request source.
2. Mỗi assistant message lưu runtime metadata: provider/model used, tool calls, quality, cache, trace và latency.
3. Cache key phải có `conversation_id` và mode để không trả nhầm answer giữa hai context.
4. Citation gắn với assistant message, không gắn chung conversation.
5. Edit/reprocess dùng mode hiện tại được frontend gửi và tái sử dụng user message ID cũ. Một PostgreSQL session advisory lock theo conversation được dùng chung bởi streaming Send, buffered Send và Edit; writer thứ hai nhận `409`. Đây là staged edit: mọi nhánh persistence trong `ChatPipeline` chỉ `flush`, pipeline chỉ thấy history trước message mục tiêu, và nhánh cũ chỉ bị thay thế sau `SAVED + DONE` không có `ERROR/FAILED`. Lỗi, cancellation hoặc ngắt stream khôi phục target cũ và xóa mọi assistant có tag staging.
6. Summary/history giúp nối mạch, nhưng không biến dữ kiện cũ thành citation mới.
7. Tool router chỉ tạo Study artifact khi có động từ yêu cầu rõ ràng; câu hỏi định nghĩa, ví dụ và câu phủ định phải đi tiếp chat/RAG.
8. Một lượt hỗ trợ tối đa bốn Study artifact; mỗi tool call có outcome và thời gian riêng để partial failure vẫn hiển thị đúng. Với Edit, `Job` được flush trong cùng branch transaction và chỉ dispatch sau commit; rollback không để lại artifact. Metadata dispatch trên `Job` là durable outbox, backend reconciler retry khi broker/process gián đoạn và worker giữ run-level advisory lock để delivery trùng không chạy song song.
9. `rag_only` và `llm_only` loại trừ nhau; backend trả `422` nếu cùng bật.
10. Memory/Memori và cache recall đều được scope bằng `user_id + workspace_id`; thành viên dùng chung workspace không thể đọc bundle cache của nhau. Cache recall là một bundle nguyên tử gồm history memory, semantic Memori và graph context để không mất từng phần khi cache hit.
11. CloudCode scope trong Chat, image và worker dùng grant `owner_id` trực tiếp hoặc Google ID đã xác minh trùng user, không mở rộng qua email/tài khoản khác. Mỗi lần chọn account kiểm tra lại grant trên file; thu hồi chia sẻ chặn lần thử tiếp theo nhưng không hủy request đã gửi upstream. Người thêm chỉ gỡ liên kết riêng; chủ Google có thể thu hồi chia sẻ hoặc ngắt credential.
11. `top_k` (`1..20`) giới hạn evidence sau rerank; retrieval có thể lấy tập ứng viên lớn hơn nhưng không được trả vượt giới hạn đã yêu cầu.
12. Processing lock có TTL 900 giây để phủ lượt RAG dài và luôn được xóa trong `finally`; request trùng đang chạy trả `DUPLICATE_IN_FLIGHT` trước khi tạo message.
13. Sau mọi phản hồi thành công không bị safety chặn, rolling summary, auto-title và trích xuất memory candidate được đưa vào queue. Safety-blocked input không được gửi tiếp qua background task. Worker đặt cả user API-key scope và CloudCode account scope; fact hội thoại chỉ trở thành candidate chờ duyệt.
14. Retrieval chính và fallback ladder dùng chung một ngân sách thời gian; query embedding chạy ngoài event loop. Memory recall timeout chỉ suy giảm một lần, không lặp toàn bộ bundle làm cộng dồn latency.
15. Mọi stream AI có deadline token đầu và idle giữa các token; completion không stream có deadline riêng. Lỗi provider chỉ trả mã/thông báo ổn định cho client, chi tiết kỹ thuật chỉ ghi server log.
16. Memory extraction chỉ đọc message của đúng tác giả, redaction PII trước provider và fail closed khi checker lỗi; candidate vẫn phải được user duyệt trước khi recall/graph enrichment.
17. Quiz answer và flashcard review ghi `LearningObservation` append-only và cập nhật `LearnerMastery` trong cùng transaction, có khóa theo user/workspace/concept để tránh lost update.

## Execution mode hiện tại

| Execution mode | Dùng khi | Quan hệ với chat mode |
|---|---|---|
| `fast` | Greeting, direct LLM, metadata đơn giản | Vẫn phải tuân thủ chat mode |
| `rag` | Một lượt retrieval/generation có citation | RAG-only hoặc Hybrid |
| `multi_agent` | Mục tiêu nhiều bước cần plan, evidence, claim verification và bounded re-plan | Coordinator vẫn áp chat mode và scope tài liệu cho từng step |

P0 chạy `CoordinatorAgent + MultimodalEvidenceAgent` và citation gate. P1 thêm `CriticVerificationAgent` kiểm chứng từng claim với bốn quyết định `accept`, `retrieve_more`, `revise`, `refuse`. Critic phân biệt factual claim với recommendation, limitation và procedural text: citation là bắt buộc cho factual claim, nhưng phần trả lời có căn cứ không bị xóa chỉ vì một sub-request thiếu dữ liệu. P2 thêm `LearningDecisionAgent` có điều kiện cho câu hỏi về điểm yếu, tiến độ, nội dung nên học và kế hoạch; quyết định dùng learner evidence, confidence, alternatives và approval gate. P3 giữ bốn vai trò đó nhưng đưa plan qua `AgentCapabilityRegistry + PlanValidator`, sau đó `DagScheduler` thực thi từng level có dependency sẵn sàng. Hai nhánh độc lập Evidence/Learner có thể chạy song song khi policy cho phép; Draft -> Critic -> Gate vẫn tuần tự bắt buộc. Nếu learner profile timeout nhưng nhánh tài liệu đã có evidence hợp lệ, P3 ghi step cá nhân hóa ở trạng thái degraded, trả phần tài liệu có citation, nêu rõ không thể kết luận điểm yếu cá nhân và chỉ đưa kế hoạch tạm thời; timeout tùy chọn này không được kéo toàn run sang `failed`. P3 là mặc định mới của nhánh Agentic; P0-P2 được giữ để regression và benchmark.

Learner profile chỉ được dùng để xếp hạng hành động cá nhân hóa khi concept có ít nhất 2 quan sát, confidence tối thiểu `0.40` và provenance tới nguồn assessment. Hồ sơ rỗng hoặc chỉ có một tín hiệu confidence thấp được chuyển sang `diagnose_learning_gaps:v1`; hệ thống không tạo study-plan approval từ tín hiệu yếu. UI hiển thị riêng confidence của đề xuất và confidence của hồ sơ. Nếu hành động cuối của Critic là `refuse`, factual partial đã kiểm chứng vẫn có thể được phát hành nhưng LearningDecision, StudyRecommendation và HumanApproval luôn bị loại bỏ.

Không tự động gửi mọi câu hỏi qua Multi-Agent vì làm tăng latency và chi phí. Fast Chat và Standard RAG giữ nguyên pipeline cũ; nhánh Multi-Agent chỉ được chọn sau guardrail/PII. Yêu cầu cá nhân hóa ở P3 vẫn dùng Learning Decision có điều kiện; image generation và Study tool command rõ ràng vẫn dùng flow chuyên biệt hiện có. Ảnh đính kèm của một yêu cầu Hybrid phức tạp có thể trở thành visual Evidence. Ảnh đã lưu trong kho được native visual retrieval chọn theo artifact trước khi Agent nạp lại pixel từ object storage. Raw bytes/base64 không được ghi vào AgentRun, ToolCall hay provenance; chỉ hash/MIME, artifact ID và locator đã giới hạn được lưu.

Trong Chat, câu trả lời giải thích ngắn gọn cơ sở đề xuất trong mạch trả lời; Learning Decision chỉ hiển thị bước tiếp theo gọn bên dưới. Lý do chi tiết, độ tin cậy đề xuất và độ tin cậy hồ sơ nằm trong mục mở rộng. Với bài chẩn đoán, nút `Bắt đầu` duyệt và tạo Study Job trong một lần bấm rồi mở trang tác vụ; các hành động khác vẫn hiển thị xác nhận khi policy yêu cầu.

## Ma trận Agentic P0-P3

| Thuộc tính | P0 | P1 | P2 | P3 mặc định |
|---|---|---|---|---|
| Coordinator plan | Có | Có | Có | Có; plan được normalize và validate trước khi chạy |
| Evidence Agent | Có | Có | Có | Có; tool phải có capability/version trong registry |
| Learning Decision | Không | Không | Có điều kiện | Có điều kiện; có thể chạy song song với Evidence |
| Critic | Không; citation gate deterministic | Bắt buộc | Bắt buộc | Bắt buộc sau Draft |
| Typed dependency DAG | Không | Không | Không | Có; reject cycle/dependency/tool sai, rồi scheduler claim task theo level đã validate |
| Step lease/heartbeat | Persistence hỗ trợ | Persistence hỗ trợ | Persistence hỗ trợ | Runtime acquire, heartbeat và release cho từng attempt |
| Run recovery lease | Không | Không | Không | CAS `resume_queued -> running`, token + expiry + heartbeat; delivery trùng thoát mà không chạy workflow |
| Durable recovery | Không; stale run fail | Không; stale run fail | Không; stale run fail | Có giới hạn cho non-edit: `result_ready` restore trực tiếp, phase sớm hơn replay với ID/key ổn định |
| Workflow version | `evidence-critic-p1:v4` | `evidence-critic-p1:v4` | `autonomous-learning-p2:v3` | `supervisor-dag-p3:v11` |
| Mục đích | Baseline evidence | Verification baseline | Learning baseline | Product runtime |

Re-plan bị giới hạn bởi step/tool/token, deadline tổng và chi phí ước tính theo rate cấu hình. Đây là budget guard, không phải billing chính xác từ provider. OCR, ASR, retrieval, reranking, graph search, quiz, flashcard và TTS vẫn là Tool/Service.

Source correction 01/11: `ContextBudgetManager` giới hạn phần chunk bởi ngân sách
còn lại sau query/prompt/memory, không cấp lại một hạn mức độc lập. Helper vẫn
ước tính theo ký tự; kiểm này không chứng minh toàn bộ system/history/evidence
được pack đúng cửa sổ hoặc Chat đã áp dụng mọi allocation rỗng. `RAG-13` vẫn mở.
Không đổi ba mode hoặc policy nguồn; bản sửa source không tự chứng nhận image
đang phục vụ đã được triển khai lại.

## Transaction, recovery và tính nhất quán

| Tình huống | Hành vi bắt buộc |
|---|---|
| Agent trả kết quả thành công/từ chối | `Message`, `Citation`, recommendation/approval, `AgentRun.response_message_id`, terminal state và terminal outbox event commit trong một transaction qua `AgenticResultFinalizer`. |
| Một prompt có cả phần đủ và thiếu bằng chứng | Phát hành partial answer với trạng thái `completed` khi mọi factual claim còn lại đều được kiểm chứng; nêu giới hạn đúng sub-request và không tạo learning decision/approval nếu learner profile không khả dụng. Chỉ `refused` toàn bộ khi không còn factual claim hữu ích, còn claim mâu thuẫn hoặc verification/policy fail closed. |
| Critic accept nhưng draft thiếu inline citation | Release gate vá citation trực tiếp trên prose/bảng Markdown từ Evidence ID đã được Critic xác nhận. Marker được chèn trước dấu câu kết thúc câu/mệnh đề để không làm thay đổi ranh giới và ID của các claim phía sau; sau đó gate kiểm tra lại claim contract rồi mới phát hành. Chỉ dùng verified partial reconstruction khi không thể vá an toàn. |
| Terminal outbox `completed` mang `status=refused` | Frontend lấy terminal status từ payload cho cả header và timeline, vì vậy không hiển thị thành công tạm thời trước khi chuyển sang `Không đủ bằng chứng`. |
| Finalizer được gọi lại | Trả message đã liên kết; không tạo assistant message hoặc terminal event thứ hai. |
| Hai recovery delivery cùng một run | Chỉ một delivery claim được token lease bằng CAS; delivery còn lại trả `already_claimed`/`already_finalized`, không gọi LLM/tool và không đóng step của owner. |
| Process chết trước `result_ready` ở P3 | Reconciler đóng attempt cũ, xóa lease, tăng `resume_attempts`, đặt `resume_queued`; worker replay trong cùng run. Evidence UUID5, Decision/event operation key và tool idempotency giữ cardinality ổn định. |
| Process chết sau `result_ready` ở P3 | Worker phục hồi typed `WorkflowResult` từ checkpoint và chỉ chạy deferred persistence/finalizer; không gọi lại provider/tool. |
| Edit/reprocess P3 thành công | Shared conversation-write lock serialize cả Send và Edit; finalizer chỉ flush; API CAS-check snapshot nhánh rồi commit USER mới + xóa nhánh cũ + assistant/citations mới + terminal AgentRun/outbox + staged Study Job trong cùng transaction. Study chỉ được dispatch sau commit. |
| Edit/reprocess ở cache/guardrail/sanitizer hoặc P3 lỗi | Commit gate buộc mọi đường sớm chỉ flush. `FAILED`, `ERROR`, cancellation hoặc disconnect đều không publish `SAVED`; cleanup khôi phục target/nhánh cũ và xóa assistant `edit_staged`. |
| Edit/reprocess lỗi trên frontend | Xóa local streaming placeholder/trace, phục hồi snapshot nhánh cũ và hiển thị toast; không ghép assistant lỗi vào danh sách message lấy lại từ server. |
| Process chết trong Edit | Stale assistant có tag staging không được đưa vào history và bị dọn ở request kế tiếp; stale edit run fail closed, không được recovery worker công bố. |
| Quá số lần recovery | Delivery cũ chỉ chuyển run sang `failed/AGENT_RESUME_EXHAUSTED_*` khi khóa được đúng trạng thái `resume_queued` chưa có lease. Nếu delivery khác đã claim, CAS thất bại và run đang chạy không bị thay đổi. |
| Client chủ động ngắt SSE | Run bị cancel có kiểm soát; không được mô tả là tự động tiếp tục nền. |
| Outbox event hết retry | Event đó và các successor còn pending của cùng run cùng chuyển `dead_letter`; không để hàng sau kẹt vĩnh viễn. |
| Graph đang publish hoặc publish thất bại | Reader fail closed, không đọc active graph; chỉ trạng thái fence `stable` được phục vụ. |
| Memori user thay đổi trong conversation dùng chung | Invalidate cache của mọi conversation mà user đã tham gia bằng message, không phụ thuộc `conversation.created_by`. |
| Broker Study tạm lỗi hoặc process chết sau commit | `Job` vẫn `QUEUED` với dispatch metadata `pending`; reconciler phát lại có backoff. Worker khóa theo run và bỏ qua terminal/duplicate delivery. |

## Phạm vi regression bắt buộc

Quality monitor Standard RAG dùng `citation-alignment:v2`: nguồn được ánh xạ
theo `display_index` thực; không lấy vị trí mảng để thay một chỉ số thiếu/sai.
Số thứ tự bảng chỉ được bỏ khỏi phép so số liệu khi cột thứ tự được parser
xác nhận đủ `1..N`. Tiêu đề buổi học chỉ được bỏ đúng số đếm khớp bảng khi ghi
rõ là đề xuất/gợi ý; các số liệu, yêu cầu từ nguồn và thứ tự sai vẫn kiểm.
Đây là proxy theo dõi, không phải chứng nhận entailment hay số đo faithfulness nghiên cứu.

Model Auto trong CloudCode phân tích tác vụ/độ khó bằng rule; khi general/writing
hoặc tín hiệu code/tài liệu bị lẫn có thể dùng semantic router local đã nạp sẵn
(giới hạn 1 giây, ngưỡng cao hơn khi rule đã gán task). Rule nhận tín hiệu toán,
code và tài liệu bằng tiếng Việt/Anh sau chuẩn hóa dấu. Các cặp model/account đủ quyền,
quota và giới hạn output được chấm bằng mức phù hợp cấu hình, latency/tỷ lệ thành công
đã đo; đây không phải điểm benchmark chất lượng. Cost của mọi model CloudCode là
trung tính vì chưa có giá đáng tin. Retry không lặp lại cặp đã thử, tối đa 12 lần
kể cả khi caller yêu cầu nhiều hơn; chuỗi Auto provider có deadline cứng 90 giây
cho completion hoặc đến token đầu tiên của stream. Sau token đầu, deadline này không
cắt câu trả lời và không đổi model/provider. CloudCode đứng trước BYOK theo
chính sách tránh chi phí API; chọn model thủ công vẫn nghiêm ngặt.
API công bố `display_id`, `upstream_id`, `is_alias`; quota được đối chiếu với
`upstream_id`. `access_status=verified_recently` chỉ xuất hiện sau lần gọi thành
công trong 24 giờ; quota dương không chứng minh quyền gọi. Auto chuẩn hóa alias
về upstream thực và ưu tiên task `general/coding/math/document/writing/vision`.

| Flow | Kỳ vọng sau nâng cấp P3 |
|---|---|
| Fast Chat / greeting | Không tạo `AgentRun`; hành vi cũ giữ nguyên. |
| Standard RAG | Retrieval, citation và persistence giữ nguyên contract; quality monitor có thêm citation alignment Việt-Anh và rerank ứng viên đa dạng nguồn. Điểm semantic proxy không phải faithfulness nghiên cứu. |
| LLM-only | Không khởi tạo RAG, document tool, Memori graph hay Agentic workflow. |
| Auto text ngắn | Ưu tiên model tier `fast` có quota; không mặc định model có priority cao nhất. |
| Auto RAG/code | Ưu tiên tier `balanced`; chat mode và citation policy không đổi. |
| Alias hiển thị / model thực | Manual và Auto cùng gọi `upstream_id` công bố; không cộng quota của alias khác ID. |
| Có quota nhưng chưa gọi thành công | Hiện `unverified`, không coi quota là benchmark hoặc xác nhận subscription. |
| Nhiều account cùng model | Dùng latency quan sát được sau >=3 lần thành công; không có dữ liệu thì dùng quota. |
| Câu ngắn nhưng khó | Proof, root-cause debugging hoặc so sánh nhiều nguồn chọn `capable`; lời chào ngắn vẫn `fast`. |
| 403 thiếu subscription/license | Loại account khỏi Auto; kiểm tra lại project qua `loadCodeAssist`. Refresh quota chỉ gỡ cờ cấm khi probe gọi model thành công với project đã xác minh. |
| 403 chỉ từ chối một model | Giữ quota; tạm ngưng cặp account-model 1 giờ, thử model/account khác trước token; catalog báo `model_access_denied` nếu không còn tuyến hợp lệ. |
| 403 không rõ phạm vi | Cooldown account 5 phút, không kết luận account bị khóa vĩnh viễn. |
| Auto kiểm chứng nhiều nguồn | Ưu tiên tier `capable`; fallback sang tier khác nếu cần. |
| CloudCode lỗi 5xx trước token đầu | Thử model/account khác chưa sử dụng; không ghi quota 0 vì 5xx. |
| CloudCode Auto gặp hai lỗi 429 liên tiếp | Tiếp tục thử account/model hợp lệ chưa dùng trong giới hạn attempt; cooldown 5 giây cho cặp bị 429, không khóa toàn provider. |
| Manual model mới | Gemini 3.7/3.8 chỉ có trong catalog khi account báo upstream. Claude 5.5 đã bị xóa khỏi priority/spec/Auto; alias GPT/Claude/Gemini đời cũ bị loại khỏi mapping. |
| Manual Cloudflare | Account ID và token riêng cho user, đọc nguyên tử từ cùng bản ghi; catalog nhận exact ID Llama từ `/ai/models/search`; manual gọi đúng route hoặc báo lỗi, không thay bằng model khác. Chọn DeepSeek cũ bị từ chối vì provider đã gỡ. |
| Cloudflare Auto và SSE | Sau CloudCode, trước Gemini/Groq; Qwen mặc định, GLM cho fast/docs, GPT-OSS cho capable theo task profile sẵn có; Llama 3.1 fallback, Llama 3.3 70B đã gỡ. Chỉ chọn text ID hỗ trợ được nguồn công bố; không suy diễn quota từ model list. Rotate token khi HTTP 401/403/402/429 trước output; lỗi/truncated stream sau token không replay. GPT hỗ trợ reasoning effort low/medium/high; không hiển thị reasoning delta. |
| Cloudflare ảnh | FLUX.1 Schnell JSON, chỉ ảnh vuông; FLUX.2 Klein multipart và một binary reference dưới 512x512. Model ảnh không lọt vào text Auto. Catalog/mode picker/Study dùng cùng source-backed IDs; manual pinned, Image Auto chỉ dùng nguồn được báo. Chat đính kèm ảnh với Klein selected gửi reference thật; các nhánh Auto/CloudCode cũ giữ vision-analysis flow. |
| Đồng bộ key/model | `/apikeys`, key test và `/models` dùng chung probe theo user và fingerprint key. UI dùng chung 5 nhãn Sẵn sàng/Chưa cấu hình/Hết quota-số dư/Không khả dụng/Chưa xác minh ở badge và toast; không thêm trạng thái quyền gọi riêng cho CloudCode. Xác thực thành công nhưng hết tiền vẫn hiện Hết quota/số dư (`isValid=true`, `status=no_quota` trong API). Timeout giữ Chưa xác minh, không vô hiệu key. |
| Model tạo ảnh bằng key | Stability yêu cầu engine SDXL trong `/engines/list` và kiểm tra số dư. Cloudflare FLUX dùng key cá nhân; CloudCode dùng account OAuth. OpenRouter Free chỉ chat text; Hugging Face image đã gỡ. |
| Nguồn catalog | Chỉ tạo row từ upstream account/API được công bố hoặc adapter ảnh đã cấu hình. Model thiếu trong nguồn không được tạo ở backend. Model được báo nhưng hết quota/số dư hoặc account tạm ngưng vẫn hiện. Timeout chỉ giữ các ID đã được chính bộ key đó công bố trước đó. |
| Hiển thị model/quota (2026-10-16) | UI bỏ hậu tố tên nhà cung cấp trong ngoặc và hiện upstream ID trực tiếp. Stability công bố ID thật; lựa chọn thủ công chỉ gọi model đó, alias đã lưu vẫn tương thích. CloudCode hiển thị quota theo model; Groq hiện % lượt/ngày khi có header; Cloudflare hiện % hạn mức Neurons miễn phí dùng chung khi đọc được Analytics; Stability hiện credits còn lại. `no_quota`/Groq 0% ghi "Hết quota"; Cloudflare 0% ghi "Hết hạn mức miễn phí" vì gói trả phí có thể gọi tiếp. Nếu chưa đo được số còn lại, chỉ model/nguồn có free tier đã đối chiếu mới ghi "Có mức dùng miễn phí"; model khác ghi "Theo hạn mức tài khoản". Không suy diễn 100% hoặc mặc định mọi model đều miễn phí. |
| Vision/Image Generation | Đi flow chuyên biệt; không bị Supervisor chiếm route. |
| Document/Study command | Đi Function Calling/Study durable outbox; không tạo P3 run. New message dispatch sau Job commit; Edit dispatch sau branch commit. |
| Edit/reprocess | Staged và atomic trên cache/guardrail/sanitizer lẫn P3; mọi concurrent Send/Edit writer thứ hai nhận `409`; `FAILED/ERROR/disconnect` giữ nhánh cũ và không để lại Study Job; chỉ `SAVED + DONE` sau branch CAS mới publish replacement. |
| Agent P0/P1/P2 | Contract/version cũ vẫn chạy để benchmark và regression. |
| Agent P3 | Plan validation, parallel branch, mandatory Critic, atomic finalizer và bounded recovery đều phải được test. |
| Upload/index | Chỉ pipeline Celery đã harden; router legacy `/process` không còn được mount và file router đã bị xóa. |
| Native multimodal upload/reindex | Stable asset key/UUID làm reindex idempotent; text fail-closed, visual/table independently degradable; captionless image vẫn có parent citation anchor. |
| Native multimodal retrieval | Workspace/document ACL áp trước query; RRF giữ artifact identity, cộng tín hiệu text/graph/FTS của chunk cha vào từng artifact và bỏ bản chunk cha trùng. Kênh visual/table của Evidence Agent được chọn theo intent, không tự bật cho mọi câu trung tính; Agent chỉ hydrate tối đa số ảnh cấu hình và không persist raw pixel/base64. |

## Ma trận kiểm chứng sau nâng cấp

Provider hiện tại: OpenRouter chỉ cung cấp `openrouter/free` cho chat text với key cá nhân và giới hạn lượt gọi; không có route tạo ảnh miễn phí được công bố. Hugging Face SDXL đã bị gỡ khỏi cấu hình, catalog và image fallback. Cloudflare/CloudCode/Stability giữ nguyên vai trò tạo ảnh. Các hàng Hugging Face phía trên phản ánh phiên bản trước khi thay provider.

| Gate | Phạm vi | Kết quả |
|---|---|---|
| Auto semantic/scoring (2026-10-17) | Rule + semantic router local có giới hạn thời gian; fit cấu hình, latency/reliability đo theo account/model; lọc quota/quyền/output; log quyết định chọn và retry tối đa 12 cặp/90 giây | 163 backend test liên quan provider/model pass, 5 warning cleanup async stream; Ruff pass; Docker backend healthy, `/api/health` 200. Chưa chạy full suite, chưa benchmark chất lượng, chưa nối feedback người dùng hoặc live E2E mọi model. CloudCode vẫn ưu tiên trước BYOK. |
| Auto deadline/semantic mở rộng (2026-10-17) | Chặn cứng 12 lần CloudCode, deadline Auto provider 90 giây tới completion/token đầu; semantic local xét writing và code/tài liệu lẫn; manual và stream sau token không bị ngắt bởi deadline trước-output; cancellation non-stream được ghi vào telemetry | 194/194 backend provider/model test pass trên host; 6 cảnh báo cleanup async HTTP mock. Ruff scoped pass, UML 03 qua PlantUML syntax; chưa chạy full suite hoặc live E2E mọi account. Fit vẫn là prior cấu hình, chưa chấm xuyên provider/giá thật/TTFT-p95. |
| Cloudflare five-model replacement (2026-10-14) | Gỡ Llama 3.3 70B; Qwen/GPT/GLM text + Schnell/Klein image; native reference, source gate, manual strict, GPT effort | Full backend 931 passed (1 FAISS warning), 24 regression mới; build/TypeScript/scoped lint/Ruff pass. Live completion/SSE cả 3 text và ảnh thật cả 2 FLUX thành công; Klein dùng binary reference. UI mock desktop/mobile pass. Xem [báo cáo và giới hạn](CLOUDFLARE_FIVE_MODEL_VALIDATION_2026_10_14.md); không phải quality benchmark hay full Chat persistence E2E cho từng model. |
| Shared provider UI states (2026-10-14) | Một mapping 5 trạng thái cho model/key/toast, không badge quyền gọi riêng CloudCode; giữ raw API và routing không đổi | `npm run test:provider-status`: 25 passed; backend model/provider/Cloudflare regression: 82 passed; build/TypeScript/scoped ESLint pass. Playwright mock: desktop vi/en và mobile vi có đủ 5 nhãn, badge/toast đồng bộ, không JS error hoặc tràn ngang. Không gửi generation probe. |
| Cloudflare thay DeepSeek (2026-10-14) | Account ID + token mã hóa riêng và đọc nguyên tử; source-backed Llama catalog; manual strict, Auto chỉ chọn route được báo; native SSE/token rotation; token phụ 403 không vô hiệu hóa token hợp lệ; HyDE timeout 10 giây | Full backend tại mốc đó `906 passed, 1 FAISS warning`; regression Cloudflare `33 passed`; nhóm provider/model/HyDE `94 passed`; build/TypeScript/scoped lint/Ruff pass. UI mock desktop/mobile xác nhận payload/refresh, không JS error hoặc tràn ngang. Runtime user probe: 19 model, không DeepSeek; Cloudflare `missing_key`. Chưa live-generation Cloudflare tại mốc đó vì chưa cấu hình credential. Các gate cũ bên dưới là snapshot lịch sử. |
| Source-backed catalog (2026-10-14) | Xóa mapping/spec/priority speculative và legacy; catalog chỉ từ nguồn đã kết nối; quota 0 vẫn hiện; timeout không sinh lại model tĩnh; image Auto kiểm tra upstream | Full backend `882 passed, 1 FAISS warning`; regression sau recreate `101 passed`; frontend build/TypeScript pass. Sau reload cấu hình, probe read-only của user kiểm tra trả 21 model (3 image), không `model_not_listed`; DeepSeek `no_quota`, HF/Stability `key_verified`. Không phải kiểm thử generation mọi model hoặc sinh ảnh có tính phí. |
| CloudCode Auto Router (2026-10-12) | Three task tiers; account scope/quota; alternate model on pre-token 5xx; strict manual model; RAG context in separate system prompt; no catalog quality score | Full backend suite `805 passed, 1 FAISS warning` via `docker compose exec -T backend pytest -q`; focused CloudCode suite `47 passed`; frontend lint/build pass. Upstream live probe returned 403 subscription despite positive quota, so cross-account live generation is not verified. |
| CloudCode quota/catalog reconciliation (2026-10-12) | Gemini 3.5 Flash Lite and 3.6 Flash reported quota IDs appear as direct routes; 3.7/3.8 tiered is not expanded into unreported variants; additional supported IDs appear only if a visible account reports them | Focused CloudCode/model tests `49 passed`; full backend suite `807 passed, 1 FAISS warning`. API availability is derived from the authenticated user's visible accounts; an absent quota ID is not a model quality judgment. |
| CloudCode mapping/Auto/telemetry (2026-10-12) | Alias công bố upstream thực; Auto task+difficulty, quota theo upstream, status quyền gọi tách biệt, latency theo account/model và fallback trước token | Focused CloudCode/model tests `67 passed`, gồm invariant toàn bộ catalog; full backend `816 passed, 1 FAISS warning`; frontend TypeScript/lint/build pass. Chưa xác minh live toàn bộ model; upstream trước đó trả `403 subscription` dù quota dương. |
| CloudCode 403/classifier (2026-10-13) | Phân biệt account subscription, model access denial và 403 mơ hồ; nhận diện prompt ngắn nhưng khó; SSE HTTP/event trước token dùng cùng policy | Focused CloudCode/model regression `77 passed`; full backend `830 passed, 1 FAISS warning`; frontend TypeScript/lint/build và scoped Ruff pass. Chưa có live upstream validation mới. |
| Focused Edit/recovery hardening | `ERROR/FAILED`, failed-result finalizer gate, flush-only early paths, concurrent Edit, successful publish, exhausted-recovery race | 9 regression cases; tất cả pass trong full suite |
| Full backend runtime | Toàn bộ suite, gồm static cross-repo, chạy trong backend container cô lập với PostgreSQL/Redis thật | `541/541` passed trong `468,60s` bằng `docker compose run --rm --no-deps backend pytest -q` ngày 2026-09-28; hai RAG integration test fake duy nhất external provider boundary để không phụ thuộc quota, còn DB/Redis/retrieval/persistence vẫn thật |
| Static cross-repo | Container mount read-only `/server` và `/frontend` | 8 contract tests chạy và pass trong cùng collection |
| Recovery concurrency | Hai DB session claim cùng `AgentRun` | Đúng một lease token; delivery còn lại không thực thi |
| Replay idempotency | Replay Evidence + verification cùng operation | Một Evidence, một Decision và một outbox event |
| DAG scheduler | Dependency levels, claim/complete | Không claim task khi dependency chưa hoàn tất; independent task cùng level được phép chạy |
| Edit/P3 atomicity | Flush-only toàn pipeline + shared Send/Edit advisory lock + branch CAS + staged cleanup | Send/Edit writer thứ hai nhận 409; `FAILED/ERROR/disconnect` không công bố replacement; success chỉ publish tại `SAVED + DONE` |
| Study/Edit atomicity | Staged Job + post-commit dispatch + pending reconciler + worker run lock | Edit rollback không còn Job/task; success dispatch sau commit; broker outage giữ Job pending với backoff; duplicate delivery không chạy generation song song |
| Mixed learner/document evidence | P2/P3 `top_k=5` với learner profile dày và document evidence | Giữ primary learner evidence, tối đa một learner phụ, dành ba vị trí cho document evidence và xếp document trước khi dựng câu trả lời |
| Cross-source routing | Prompt đối chiếu/mâu thuẫn có cả yêu cầu trích dẫn chính xác | Chọn relational tool (vector + FTS + graph + visual + table), không bị từ khóa “trích dẫn” hạ xuống lexical-only |
| Neutral multimodal routing | Prompt không chứa từ “ảnh/bảng” | Vẫn chạy vector + FTS + native visual + native table; test tool alias xác nhận flags đến `HybridRetriever` |
| Agentic collection | `server/tests/agentic` | 104 tests collected và pass trong full suite, gồm P3 degraded partial-answer, implicit multimodal discovery, Markdown citation repair, recovery lease và no-side-effect release gate |
| Frontend lint | Toàn bộ frontend | Passed |
| Frontend build | Vite production bundle | Passed; 3,981 modules transformed |
| Python quality | Ruff + `compileall` | Passed |
| Database schema tại mốc 28/09 | downgrade/upgrade + `alembic current` + `alembic check` | `chunk_fts_index_v1` khi chạy gate này; source head 04/10 là `ingestion_product_guards_v1`, cần kiểm riêng trên DB đích |
| PlantUML | 10 flow chuẩn trong `docs/uml` | Mỗi miền có một flow chi tiết; kiểm tra bằng PlantUML trước khi phát hành |
| Runtime services | Backend, frontend, PostgreSQL, Redis, broker, Neo4j, MinIO và Celery workers | Healthy |
| Legacy process exposure | OpenAPI route scan | Không có path chứa `/process` |
| Recovery worker wiring | Compose command + Celery registration | Queue `agentic` và task `resume_agent_run` đã đăng ký |

Giới hạn còn lại không được đánh dấu là lỗi đã giải quyết: chưa có live-provider soak dài hạn, chưa resume giữa token, client disconnect vẫn cancel, feedback telemetry chưa bền vững, và chưa có benchmark khoa học đủ để kết luận P3 tốt hơn các baseline. Approval cho action được hỗ trợ đã tạo Study Job idempotent sau khi chủ run đồng ý.
