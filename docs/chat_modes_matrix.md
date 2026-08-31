# Ma trận chế độ Chat

## Hai khái niệm không được trộn lẫn

- `chat_mode` quyết định nguồn tri thức và policy của một lượt chat: `rag_only`, `hybrid`, `llm_only`.
- `execution_mode` là kiến trúc mục tiêu của đề tài: `fast`, `rag`, `multi_agent`. Field này chưa có trong `ChatStreamRequest` hiện tại.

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
| Auth, ACL, rate limit | Có | Có | Có |
| Dedup cache | Có; key chứa mode, model, docs/tags và conversation | Có | Có |
| Guardrails + PII | Có | Có | Có |
| Universal intent detection | Có | Có | Có |
| Greeting/conversational bypass | Greeting và social/system chitchat có `direct_response` được trả trực tiếp vì không chứa factual claim; conversational knowledge không bypass policy tài liệu | Có thể direct | Greeting direct; conversational dùng Direct LLM branch |
| Document tools | Có, internal only | Có, internal only | Bỏ qua toàn bộ tool layer |
| Utility/external tools | Không trong chat policy hiện tại | Không trong chat policy hiện tại | Không |
| Recent history | Có, chỉ giải ngữ cảnh | Có | Có |
| Rolling summary | Có, không phải nguồn factual | Có | Có, chỉ giữ continuity |
| Memori/graph | Chỉ giải tham chiếu, không làm factual source độc lập | Có thể tham gia context | Không làm nguồn factual |
| Document retrieval | Bắt buộc cho document factual answer | Khi intent/query cần; evidence thiếu không biến Hybrid thành RAG-only | Không |
| Citation | Bắt buộc khi answer dựa trên docs | Có khi dùng docs | Không |
| Corrective RAG | Không fallback ra ngoài docs | Chỉ sửa các claim gắn với tài liệu; không được xóa phần kiến thức AI hợp lệ chỉ vì phần đó không nằm trong docs | Không |
| Output safety | Có cho mọi early return và full path | Có | Có |

## Đổi mode trong conversation

1. Mỗi user message lưu request metadata: mode, model requested, docs/tags, image flags và request source.
2. Mỗi assistant message lưu runtime metadata: provider/model used, tool calls, quality, cache, trace và latency.
3. Cache key phải có `conversation_id` và mode để không trả nhầm answer giữa hai context.
4. Citation gắn với assistant message, không gắn chung conversation.
5. Edit/reprocess dùng mode hiện tại được frontend gửi và tái sử dụng user message ID cũ.
6. Summary/history giúp nối mạch, nhưng không biến dữ kiện cũ thành citation mới.

## Target execution mode

Sau khi triển khai Multi-Agent:

| Execution mode | Dùng khi | Quan hệ với chat mode |
|---|---|---|
| `fast` | Greeting, direct LLM, metadata đơn giản | Vẫn phải tuân thủ chat mode |
| `rag` | Một lượt retrieval/generation có citation | RAG-only hoặc Hybrid |
| `multi_agent` | Mục tiêu nhiều bước cần plan, tool, evidence và decision | Supervisor vẫn áp chat mode cho từng step |

Không tự động gửi mọi câu hỏi qua Multi-Agent vì làm tăng latency và chi phí.
