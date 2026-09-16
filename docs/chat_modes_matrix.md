# Ma trận chế độ Chat

## Hai khái niệm không được trộn lẫn

- `chat_mode` quyết định nguồn tri thức và policy của một lượt chat: `rag_only`, `hybrid`, `llm_only`.
- `execution_mode` chọn kiến trúc thực thi: `auto`, `fast`, `rag`, `multi_agent`. Field đã có trong `ChatStreamRequest`; `auto` dùng Complexity Router deterministic, còn giá trị tường minh phục vụ kiểm thử/đối sánh.

Mode được lưu theo request/message, không khóa ở conversation-level. Người dùng có thể đổi mode giữa các lượt trong cùng conversation.

## Chế độ thường

| Input | RAG-only | Hybrid | LLM-only |
|---|---|---|---|
| Text thường | Greeting và social/system chitchat có phản hồi xác định (ví dụ: “bạn là ai”, cảm ơn, tạm biệt) trả trực tiếp; câu hỏi factual bắt buộc tìm tài liệu và cần citation | Có thể direct cho greeting/chitchat; document query ưu tiên RAG, sau đó được bổ sung kiến thức AI khi evidence thiếu và phải tách rõ phần không có citation | Greeting trả trực tiếp; nội dung khác dùng LLM với history + latest rolling summary |
| Text + ảnh | Vision đọc ảnh; nếu hỏi factual về tài liệu thì phải có docs/citation | Vision + tài liệu khi cần | Vision trực tiếp, không docs/tool/citation |
| Chỉ ảnh | Vision mô tả ảnh do user cung cấp | Vision mô tả ảnh | Vision mô tả ảnh |
| Prompt yêu cầu tạo ảnh | Từ chối vì RAG-only không tạo ảnh | Nhắc bật Image Generation mode | Nhắc bật Image Generation mode |
| `document_ids=[]` | Trả thông báo không có tài liệu được chọn | Chuẩn hóa thành không filter cụ thể và tiếp tục | Bỏ qua documents và tiếp tục |
| Metadata tài liệu | Chỉ internal document tools | Internal document tools | Không document tools |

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
| Recent history | Có, chỉ giải ngữ cảnh | Có | Có |
| Rolling summary | Có, không phải nguồn factual | Có | Có, chỉ giữ continuity |
| Memori/graph | Chỉ giải tham chiếu, không làm factual source độc lập | Có thể tham gia context; conversational recall chỉ dùng fact/graph đã duyệt và có timeout ngắn | Không làm nguồn factual |
| Document retrieval | Bắt buộc cho document factual answer | Khi intent/query cần; evidence thiếu không biến Hybrid thành RAG-only | Không |
| Citation | Bắt buộc khi answer dựa trên docs | Có khi dùng docs | Không |
| Corrective RAG | Không fallback ra ngoài docs | Chỉ sửa các claim gắn với tài liệu; không được xóa phần kiến thức AI hợp lệ chỉ vì phần đó không nằm trong docs | Không |
| Output safety | Có cho mọi early return và full path | Có | Có |

## Đổi mode trong conversation

1. Mỗi user message lưu request metadata: mode, model requested, document IDs, image flags và request source.
2. Mỗi assistant message lưu runtime metadata: provider/model used, tool calls, quality, cache, trace và latency.
3. Cache key phải có `conversation_id` và mode để không trả nhầm answer giữa hai context.
4. Citation gắn với assistant message, không gắn chung conversation.
5. Edit/reprocess dùng mode hiện tại được frontend gửi và tái sử dụng user message ID cũ. Đây là staged edit: pipeline chỉ thấy history trước message mục tiêu; nhánh cũ chỉ bị thay thế nguyên tử sau `saved + done` không lỗi, còn lỗi/ngắt stream giữ nguyên lịch sử.
6. Summary/history giúp nối mạch, nhưng không biến dữ kiện cũ thành citation mới.
7. Tool router chỉ tạo Study artifact khi có động từ yêu cầu rõ ràng; câu hỏi định nghĩa, ví dụ và câu phủ định phải đi tiếp chat/RAG.
8. Một lượt hỗ trợ tối đa bốn Study artifact; mỗi tool call có outcome và thời gian riêng để partial failure vẫn hiển thị đúng.
9. `rag_only` và `llm_only` loại trừ nhau; backend trả `422` nếu cùng bật.
10. Memory/Memori được scope theo user gửi request. Cache recall là một bundle nguyên tử gồm history memory, semantic Memori và graph context để không mất từng phần khi cache hit.
11. `top_k` (`1..20`) giới hạn evidence sau rerank; retrieval có thể lấy tập ứng viên lớn hơn nhưng không được trả vượt giới hạn đã yêu cầu.
12. Processing lock có TTL 900 giây để phủ lượt RAG dài và luôn được xóa trong `finally`; request trùng đang chạy trả `DUPLICATE_IN_FLIGHT` trước khi tạo message.
13. Sau mọi phản hồi thành công không bị safety chặn, rolling summary, auto-title và trích xuất memory candidate được đưa vào queue. Safety-blocked input không được gửi tiếp qua background task. Worker đặt cả user API-key scope và CloudCode account scope; fact hội thoại chỉ trở thành candidate chờ duyệt.
14. Retrieval chính và fallback ladder dùng chung một ngân sách thời gian; query embedding chạy ngoài event loop. Memory recall timeout chỉ suy giảm một lần, không lặp toàn bộ bundle làm cộng dồn latency.
15. Mọi stream AI có deadline token đầu và idle giữa các token; completion không stream có deadline riêng. Lỗi provider chỉ trả mã/thông báo ổn định cho client, chi tiết kỹ thuật chỉ ghi server log.

## Execution mode hiện tại

| Execution mode | Dùng khi | Quan hệ với chat mode |
|---|---|---|
| `fast` | Greeting, direct LLM, metadata đơn giản | Vẫn phải tuân thủ chat mode |
| `rag` | Một lượt retrieval/generation có citation | RAG-only hoặc Hybrid |
| `multi_agent` | Mục tiêu nhiều bước cần plan, evidence, claim verification và bounded re-plan | Coordinator vẫn áp chat mode và scope tài liệu cho từng step |

P0 chạy `CoordinatorAgent + MultimodalEvidenceAgent` và citation gate. P1 thêm `CriticVerificationAgent` kiểm chứng từng claim với bốn quyết định `accept`, `retrieve_more`, `revise`, `refuse`; re-plan bị giới hạn bởi step/tool/token và deadline tổng. Cost có trong contract/provenance nhưng chưa được enforce vì provider usage chưa chuẩn hóa. OCR, ASR, retrieval, reranking, graph search, quiz, flashcard và TTS vẫn là Tool/Service.

Không tự động gửi mọi câu hỏi qua Multi-Agent vì làm tăng latency và chi phí. Fast Chat và Standard RAG giữ nguyên pipeline cũ; nhánh Multi-Agent chỉ được chọn sau guardrail/PII và không xử lý image generation hay Study tool commands trong vertical slice hiện tại.
