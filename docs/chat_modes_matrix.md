# Ma Trận Cấu Hình Chế Độ Chat (Chat Modes Matrix)

Tài liệu này định nghĩa chi tiết 3 ma trận hoạt động của hệ thống **TheDocAI** đối với các chế độ chat (`RAG-only`, `Hybrid RAG + AI`, `LLM-only`), các loại đầu vào (Input) và phân quyền tương ứng theo các bước xử lý trong pipeline (flow).

Luồng chat chính hiện chỉ dùng endpoint streaming **`POST /api/v1/chat/stream`**. Endpoint direct cũ **`/api/v1/chat/direct`** đã được loại bỏ; `LLM-only` cũng đi qua cùng pipeline streaming với `llm_only=true`.

## 1. Ma Trận Chế Độ Thường (Khi tắt Chế độ tạo ảnh)

| Loại đầu vào (Input) | RAG-only (Chỉ tài liệu nội bộ) | Hybrid RAG + AI (Tài liệu + AI) | LLM-only (Chỉ AI) |
| :--- | :--- | :--- | :--- |
| **Input thường** | RAG bắt buộc nếu hỏi factual. Docs là nguồn factual duy nhất. | Intent đầy đủ, dùng docs + AI + memori + internal docs tool khi cần. | Direct AI text. Không RAG/tool/citations docs. |
| **Input kèm ảnh** | Vision đọc ảnh. Nếu hỏi ảnh thì trả lời bằng vision; nếu hỏi tài liệu thì phải dựa docs + citations. | Vision đọc ảnh, có thể kết hợp docs/RAG context nếu user hỏi tài liệu. Không dùng OCR, không dùng Memori/tool trong nhánh ảnh. | Vision đọc ảnh trực tiếp. Không docs/tool. |
| **Input tạo ảnh** | Không tạo ảnh. Gợi ý bật chế độ tạo ảnh. | Không tạo ảnh. Gợi ý bật chế độ tạo ảnh ở nút +. | Không tạo ảnh. Gợi ý bật chế độ tạo ảnh. |
| **Input tạo ảnh kèm ảnh** | Chặn tạo ảnh, gợi ý bật mode. RAG-only không tạo ảnh. | Không tạo ảnh ở mode thường; ảnh chỉ được đọc bằng vision. | Không tạo ảnh ở mode thường; ảnh chỉ được đọc bằng vision. |
| **Chỉ có ảnh** | Vision mô tả ảnh. Không bắt citations docs nếu không hỏi tài liệu. | Vision mô tả ảnh; optional docs nếu user hỏi. | Vision mô tả ảnh trực tiếp. |

---

## 2. Ma Trận Khi Bật Chế Độ Tạo Ảnh (`image_generation_mode = true`)

| Loại đầu vào (Input) | RAG-only (Chỉ tài liệu nội bộ) | Hybrid RAG + AI (Tài liệu + AI) | LLM-only (Chỉ AI) |
| :--- | :--- | :--- | :--- |
| **Input thường** | Chặn tạo ảnh. | Tạo ảnh từ prompt; có thể enrich bằng RAG/docs nếu prompt cần tài liệu. Không dùng Memori/tool trong nhánh tạo ảnh. | Tạo ảnh trực tiếp, không docs/tool. |
| **Input kèm ảnh** | Chặn tạo ảnh. | Vision đọc ảnh làm reference rồi tạo ảnh; optional docs/RAG context nếu prompt cần tài liệu. | Vision đọc ảnh làm reference rồi tạo ảnh, không docs/tool. |
| **Input tạo ảnh** | Chặn tạo ảnh. | Tạo ảnh; nếu prompt nhắc tài liệu thì lấy context docs. | Tạo ảnh trực tiếp. |
| **Input tạo ảnh kèm ảnh** | Chặn tạo ảnh. | Ảnh reference + prompt + optional docs. | Ảnh reference + prompt, không docs/tool. |
| **Chỉ có ảnh** | Chặn/hỏi thêm prompt. | Hỏi thêm prompt tạo ảnh. | Hỏi thêm prompt tạo ảnh. |

---

## 3. Phân Quyền Theo Bước Flow (Permission by Flow Step)

| Bước xử lý (Flow Step) | RAG-only (Chỉ tài liệu nội bộ) | Hybrid RAG + AI (Tài liệu + AI) | LLM-only (Chỉ AI) |
| :--- | :--- | :--- | :--- |
| **Intent detection** | Chạy đầy đủ, nhưng mode policy kiểm soát output. | Chạy đầy đủ. | Chạy đầy đủ. |
| **Greeting/chitchat** | Không bypass RAG policy nếu có yêu cầu factual/docs. | Có thể direct. | Direct AI. |
| **Document query** | Bắt buộc RAG/docs/citations. | RAG nếu cần. | Chặn RAG, trả AI thuần nếu phù hợp. |
| **Metadata docs query** | Cho internal docs tool. | Cho internal docs tool. | Chặn. |
| **Tool calling** | Chỉ internal docs tools: count_documents, list_documents, get_document_info, search_document_content, get_document_chunks, get_recent_documents, get_document_stats. | Tương tự. | Bỏ qua toàn bộ tool layer; không import/khởi tạo/chạy FunctionCallingService. |
| **Utility/external tools** | Không. | Không trong chat policy hiện tại. | Không. |
| **Upload ảnh** | Vision AI đọc ảnh, không OCR. | Vision AI đọc ảnh, không OCR. | Vision AI đọc ảnh, không OCR. |
| **Tạo ảnh** | Luôn chặn. | Chỉ khi `image_generation_mode=true`. | Chỉ khi `image_generation_mode=true`. |
| **Conversation history** | Có. | Có. | Có. |
| **Rolling summary** | Có, để hiểu ngữ cảnh. | Có. | Có thể dùng để nối mạch hội thoại. |
| **Memori facts/preferences** | Chỉ giúp hiểu ngữ cảnh, không là source factual. | Có thể làm context bổ sung. | Không dùng Memori facts/preferences. |
| **GraphSearchService** | Chỉ hỗ trợ RAG/ngữ cảnh, không source độc lập. | Có. | Không. |
| **Docs/RAG context** | Nguồn factual bắt buộc. | Dùng khi cần. | Không. |
| **Citations** | Bắt buộc khi trả lời từ docs/chunks. Metadata tool không nhất thiết cần citation nội dung, nhưng metadata phải ghi `source=workspace_db`. | Có nếu dùng docs/tool context. | Không citations tài liệu. |
