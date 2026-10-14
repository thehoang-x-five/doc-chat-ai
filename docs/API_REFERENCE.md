# TheDocAI API Reference

Tài liệu này mô tả contract và các entry point chính. Danh sách endpoint đầy đủ được sinh trực tiếp từ FastAPI:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

Base path mặc định là `/api/v1`, ngoại trừ compatibility RAG router tại `/api/rag`.

## Authentication

Endpoint được bảo vệ nhận JWT access token:

```http
Authorization: Bearer <access_token>
```

Các flow auth chính:

| Method | Path | Mục đích |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Đăng ký tài khoản |
| `POST` | `/api/v1/auth/login` | Đăng nhập |
| `POST` | `/api/v1/auth/refresh` | Đổi refresh token lấy token mới |
| `POST` | `/api/v1/auth/logout` | Thu hồi phiên hiện tại |
| `POST` | `/api/v1/auth/otp/request` | Gửi OTP |
| `POST` | `/api/v1/auth/otp/verify` | Xác minh OTP |
| `POST` | `/api/v1/auth/forgot-password` | Khôi phục mật khẩu |
| `POST` | `/api/v1/auth/change-password` | Đổi mật khẩu |
| `GET` | `/api/v1/auth/me` | Lấy người dùng hiện tại |
| `GET` | `/api/v1/auth/recent-activity?limit=20` | Hoạt động gần đây của người đang đăng nhập (1..50 mục) |
| `GET` | `/api/v1/auth/google/login` | Bắt đầu Google OAuth |
| `GET` | `/api/v1/auth/google/callback` | Backend nhận Google code/state, tạo mã đổi một lần và redirect frontend |
| `POST` | `/api/v1/auth/google/exchange` | Đổi mã một lần lấy session; đặt refresh cookie HttpOnly |

Access JWT mới chứa `sid` trỏ đến hàng `refresh_tokens` của chính phiên đó. Mỗi request được bảo vệ kiểm tra hàng này còn hiệu lực, chưa bị thu hồi và thuộc user đang đăng nhập. `POST /api/v1/auth/logout` ưu tiên thu hồi phiên xác thực trong access JWT; JSON body `{"refresh_token":"..."}` hoặc cookie chỉ là đường tương thích. Client xóa token cục bộ kể cả khi request logout thất bại. Đổi hoặc đặt lại mật khẩu thu hồi toàn bộ refresh session, vì vậy access JWT gắn với các session ấy cũng bị từ chối ngay. Access JWT cũ không có `sid` trả `401`; client có thể dùng refresh token còn hiệu lực để đổi cặp token mới. Refresh token được tra bằng hash và khóa hàng khi xoay để ngăn dùng lại đồng thời.

Google OAuth state lưu Redis trong 600 giây và được consume nguyên tử. Callback chỉ đưa exchange code TTL 90 giây vào URL; frontend xóa query trước khi gọi exchange. Application token không nằm trong redirect URL; mã hết hạn hoặc đã dùng trả `400`.

`GET /api/v1/auth/recent-activity` trả `{items, limit}` với mỗi item có `id`, `type`, `occurred_at`, `title?`, `detail?`. API ghép các bản ghi hiện còn của chính user: lần đăng nhập gần nhất, `workspace_users.joined_at`, thông báo nhận, tài liệu/quiz/flashcard do user tạo và tin nhắn USER do user gửi trong workspace còn quyền truy cập. Mỗi nguồn được giới hạn trước khi sắp xếp toàn cục theo `occurred_at`. Đây là dòng thời gian gần đây, **không** phải audit log bất biến hoặc lịch sử đầy đủ của thao tác đã xóa, đổi mật khẩu hay các lần đăng nhập cũ.

OTP request requires a reachable Redis store. If Redis is unavailable before or during the request, `/auth/otp/request` returns HTTP 503 and does not report that an email was sent. Redis failures while verifying or consuming OTP also return 503. Settings offers two password flows: `password_change` requires the current password; `password_reset` uses email OTP and `/auth/forgot-password`, including for Google-created accounts without a known local password. Both revoke all existing sessions after a successful password update. On an explicit sign-out, the browser clears local credentials even if `/auth/logout` fails, then shows a warning on the login page that server revocation was not confirmed.

## Chat SSE

Endpoint chat chính là:

```http
POST /api/v1/chat/stream
Content-Type: application/json
Accept: text/event-stream
```

Request tối thiểu:

```json
{
  "question": "Tóm tắt nội dung chính",
  "workspace_id": "<uuid>",
  "conversation_id": "<uuid>",
  "top_k": 5,
  "rag_only": false,
  "llm_only": false,
  "image_generation_mode": false
}
```

Các field tùy chọn gồm `document_ids`, `model`, `has_image`, `image_data`, `image_mime_type`, `execution_mode`, `agent_variant`, `max_agent_steps`, `max_replans` và `approval_mode`. `execution_mode` nhận `auto|fast|rag|multi_agent`; `agent_variant` nhận `p0|p1|p2|p3` và mặc định là `p3`. P2/P3 chỉ gọi Learning Decision Agent khi policy xác định yêu cầu cần learner state; `max_agent_steps` cho hai variant này phải từ 4 trở lên nếu được truyền. `approval_mode=manual` buộc learning action đã kiểm chứng phải chờ người dùng duyệt; `auto` dùng policy theo loại action. `top_k` nhận giá trị `1..20` và được truyền xuyên suốt retrieval/rerank. Request có đồng thời `rag_only=true` và `llm_only=true` bị từ chối bằng `422`.

`image_data` chỉ chấp nhận base64 hợp lệ của JPEG, PNG, WebP hoặc GIF. Backend kiểm tra MIME khai báo khớp data URL và chữ ký file, đồng thời giới hạn kích thước decoded bằng `CHAT_MAX_IMAGE_BYTES` (mặc định 10 MiB); vi phạm trả `422` trước khi gọi provider.

Chat yêu cầu JWT và workspace membership. Rate limit dùng bộ đếm Redis dùng chung giữa các backend replica: tối đa 3 request sinh nội dung đồng thời mỗi user, 20 request/phút mỗi workspace và 30 request/phút mỗi IP. Chính sách này áp dụng đồng nhất cho SSE stream, edit/reprocess và endpoint buffered `POST /conversations/{id}/messages`. User ID dùng cho Memory/Memori và provider worker luôn là user đã xác thực của request, không phải người tạo conversation trong workspace dùng chung.

SSE có thể phát các event cũ: `progress`, `token`, `citations`, `quality_warning`, `replace_response`, `metadata`, `saved`, `done`, `error`. Nhánh Multi-Agent phát thêm envelope versioned: `run_started`, `step_started`, `evidence_found`, `verification`, `replanned`, `completed`, `failed`; mỗi event có `event_id`, `schema_version`, `run_id`, `sequence`, `occurred_at` và `payload`. Client phải xử lý `saved` để đồng bộ message ID và có thể tải lại trace đã lưu theo `run_id`. Request giống hệt đang chạy trả error code `DUPLICATE_IN_FLIGHT` trước khi lưu thêm user message. Guardrail/PII checker mặc định fail-closed và không chuyển query gốc tới provider khi checker gặp lỗi. `CHAT_RAG_RETRIEVAL_TIMEOUT_SECONDS` là ngân sách chung của truy xuất chính và toàn bộ fallback ladder, không phải timeout được nhân lại cho từng lần thử. Stream provider bị chặn bởi `CHAT_LLM_FIRST_TOKEN_TIMEOUT_SECONDS` và `CHAT_LLM_STREAM_IDLE_TIMEOUT_SECONDS`; completion không stream dùng `CHAT_LLM_COMPLETION_TIMEOUT_SECONDS`. Chi tiết exception không được gửi ra client.

Trace P0-P3 yêu cầu JWT, chủ sở hữu run và membership workspace còn hiệu lực; duyệt approval khóa hàng membership trong transaction để tránh race với thao tác xóa thành viên:

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/api/v1/agent-runs/{run_id}` | Trạng thái, plan, budget và provenance của run |
| `GET` | `/api/v1/agent-runs/{run_id}/steps` | Các step đã thực thi theo thứ tự |
| `GET` | `/api/v1/agent-runs/{run_id}/events?after_sequence=0` | Event versioned để reload/reconnect và khử trùng theo sequence |
| `GET` | `/api/v1/agent-runs/{run_id}/decisions` | Claim verification và learning decision đã lưu |
| `GET` | `/api/v1/agent-runs/{run_id}/recommendations` | Đề xuất học tập cùng confidence, alternatives và trạng thái |
| `GET` | `/api/v1/agent-runs/{run_id}/approvals` | Approval thuộc run theo workspace ACL |
| `POST` | `/api/v1/agent-runs/{run_id}/approvals/{approval_id}` | Chủ run approve/reject; thao tác idempotent và được ghi event |

Trace chỉ lưu summary có cấu trúc, evidence, quyết định, timing và error; không lưu hoặc trả chain-of-thought. Assistant message, citation rows, learning recommendation/approval, terminal AgentRun và đúng một outbox event `completed` hoặc `failed` được commit trong cùng transaction; `AgentRun.response_message_id` liên kết run với câu trả lời đã lưu. Outbox được phát theo sequence của từng run vào Redis stream `agent-workflow-events:v1`; event hết retry cascade các successor pending sang `dead_letter`. P3 khởi chạy trong request nhưng stale non-edit run có bounded Celery recovery. Worker phải CAS-claim tokenized run lease trước khi restore `result_ready` hoặc replay bằng stable Evidence/operation IDs; delivery trùng không chạy workflow. Không resume giữa token và client disconnect vẫn cancel.

Multi-Agent P2 phân biệt ba phạm vi evidence nội bộ: `selected_documents`, `all_documents` và `learner_only`. API vẫn nhận `document_ids` như trước; backend xác định và lưu phạm vi trong AgentRun để audit, không chuyển `None` (toàn bộ kho) thành danh sách rỗng.

Trong kết quả Multi-Agent, mảng citation công khai chỉ chứa evidence thực sự được câu trả lời cuối tham chiếu bằng `[n]`. Finalizer ánh xạ lại marker và `display_index` liên tiếp từ 1 theo danh sách nguồn được xuất bản; frontend dùng field này thay vì tự suy vị trí hoặc loại citation theo score. Việc chọn nguồn thuộc backend quality/citation gate. Citation có chunk được lưu trong bảng quan hệ; toàn bộ mảng công khai đồng thời được lưu ở `message_metadata.agent_citations`, nên evidence URL/graph/multimodal không có chunk vẫn được khôi phục khi reload hoặc lazy-load. Response citation có thể có `chunk_id=null` và giữ `evidence_id`, `modality`, `locator`, `display_index`; modal nguồn hiển thị URL và timestamp khi locator cung cấp. Toàn bộ evidence đã truy xuất vẫn được giữ trong Agent Run để audit provenance, nhưng không bị trình bày nhầm như tài liệu đã được trích dẫn.

Edit/reprocess dùng:

```http
PUT /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit
```

Backend dùng staged edit: kiểm tra quyền, rate limit và provider scope trước nhưng vẫn giữ nguyên nhánh hiện tại trong lúc sinh lại. Pipeline chỉ đọc history đứng trước message mục tiêu và không dùng rolling summary hoặc memory cache có thể chứa nhánh cũ. Agentic finalizer chỉ flush, không commit riêng. Khi nhận đủ `saved` rồi `done` mà không có `error`, backend mới commit nguyên tử việc cập nhật user message, xóa đúng các message cũ phía sau, công bố assistant/citations mới, terminal AgentRun/outbox, sửa summary và đưa các job nền vào queue. Nếu provider lỗi, stream bị ngắt, client hủy hoặc process chết trước commit, nhánh cũ được giữ nguyên; stale edit run fail closed và không được recovery worker công bố về sau.

Quản lý danh sách hội thoại hỗ trợ xóa nhiều bằng một request:

```http
GET /api/v1/chat/workspaces/{workspace_id}/conversations?limit=100&offset=0&include_archived=false
```

Response `total` là tổng số hội thoại phù hợp trong workspace, không phải số item của trang hiện tại. Web client tải tuần tự các trang 100 item và hợp nhất theo ID nên danh sách không bị giới hạn ở 50. Sau xóa đơn hoặc xóa nhiều, client loại cache của message/conversation đã xóa và revalidate cả danh sách active lẫn archived để bù item từ trang kế tiếp.

```http
POST /api/v1/chat/conversations/bulk-delete
Content-Type: application/json

{"conversation_ids":["<uuid>","<uuid>"]}
```

Request nhận từ 1 đến 100 ID, kiểm tra quyền với toàn bộ hội thoại trước khi xóa mềm trong một transaction.

## Documents và nguồn học liệu

| Method | Path | Mục đích |
|---|---|---|
| `POST` | `/api/v1/documents/upload` | Upload file qua backend |
| `POST` | `/api/v1/documents/upload-url` | Thêm nguồn Web/YouTube |
| `POST` | `/api/v1/workspaces/{workspace_id}/documents/presigned-upload` | Tạo direct upload tới MinIO |
| `POST` | `/api/v1/documents/{document_id}/presigned-confirm` | Xác nhận direct upload và dispatch worker |
| `GET` | `/api/v1/documents` | Danh sách học liệu theo workspace/filter |
| `GET` | `/api/v1/documents/{document_id}` | Chi tiết học liệu |
| `GET` | `/api/v1/documents/{document_id}/text` | Nội dung đã trích xuất |
| `GET` | `/api/v1/documents/{document_id}/chunks` | Chunk đã index |
| `GET` | `/api/v1/documents/{document_id}/download` | Tải file gốc |
| `POST` | `/api/v1/documents/{document_id}/reindex` | Chạy index lại |
| `POST` | `/api/v1/documents/{document_id}/retry-enrichment` | Chạy lại riêng Graph RAG enrichment cho tài liệu `READY_BASIC` |

Upload file hỗ trợ audio nhưng không nhận video đầu vào. `upload-url` dành cho
trang Web và YouTube; YouTube được xử lý như nguồn transcript, không phải luồng
hiểu hình ảnh video. Video cũ vẫn có thể xem nhưng endpoint `reindex` từ chối
xử lý lại.

Hai flow upload file đều so checksum trong workspace. Nội dung đã tồn tại trả
`409 Conflict`, xóa placeholder/object mới và không dispatch thêm OCR job.
Frontend chỉ fallback từ presigned sang FormData khi direct upload thực sự
không khả dụng; lỗi quyền, định dạng hoặc duplicate không bị gửi lại lần hai.

`retry-enrichment` dùng structured output của phiên bản mới nhất, không OCR, chunk hay tạo phiên bản tài liệu mới. Endpoint yêu cầu quyền ghi trong workspace, tái sử dụng job `ENRICHMENT` đang hoạt động để chống bấm trùng và trả `409` nếu tài liệu không ở `READY_BASIC` hoặc chưa có structured output.

`ChunkResponse` gồm page range, bounding box, section title/path, timestamp
audio/video, parser, chunk type và source metadata. Đây là contract provenance
cho citation; client không được suy ra số trang từ thứ tự chunk.

`GET /api/v1/documents` và `GET /api/v1/documents/{document_id}` trả thêm
`index_capabilities`. Mỗi key `text|visual|table|temporal|graph` có `status`,
`model_name`, `item_count`, `error_code` và `details_json`. Trạng thái gồm
`pending`, `ready`, `degraded`, `failed`, `not_applicable`. Đây là readiness
theo từng kênh, không thay thế `Document.status`: text có thể `ready` trong khi
visual `degraded`, và UI phải hiển thị đúng tình trạng này.

Ảnh/bảng được truy xuất bằng chỉ mục native riêng nhưng kết quả luôn mang
`artifact_id`, modality, locator và một `parent_chunk_id` canonical. Vì vậy SSE
citation và bảng `citations` chỉ công bố nguồn có chunk thật; Agent trace có thể
giữ locator ảnh/bảng đầy đủ. Audio/video hiện được biểu diễn bằng transcript có
timestamp (`temporal`), chưa có native waveform/video embedding.

Chat citation responses and SSE citation metadata include `page`, `page_end`
and `provenance[]`. Exact duplicate content therefore remains one ranked
source while clients can display every page/layout/timestamp occurrence.
Page ranges are resolved from `provenance[]` at read time, including existing
schema-v2 chunks whose stored range predates this contract.

### Organization and retrieval scope

Document tags are retired. Each role previously served by tags now has one
explicit contract:

- `Document.source` identifies how a document entered the system.
- `Document.category_id` organizes learning materials in the UI.
- `document_ids` scopes Chat, Study, vector, PostgreSQL full-text (`bm25`
  compatibility channel), native visual/table and Graph retrieval.
- `document_ids` plus `source_chunks_json` preserve Study artifact provenance.
- `Chunk.topics` remains AI-extracted content metadata; it is not a user tag or
  an authorization boundary.

In Chat, a selected category is resolved to the current ready document IDs
before submission. In Transformations, category narrows the source list and
the request carries the document IDs explicitly selected from that list. The
backend still validates every document against the authenticated workspace.
Without a source selection, retrieval uses the permitted workspace scope.

## Study artifacts

Các transformation dùng API `/api/v1/study` và lưu kết quả vào PostgreSQL:

| Method | Path | Mục đích |
|---|---|---|
| `POST` | `/api/v1/study/runs` | Tạo transformation run bền vững và enqueue Celery Study |
| `GET` | `/api/v1/study/runs` | Khôi phục danh sách run và tiến độ sau reload |
| `GET` | `/api/v1/study/runs/{run_id}` | Đọc trạng thái, trace, quality và result reference |
| `POST` | `/api/v1/study/runs/{run_id}/cancel` | Hủy run đang hoạt động theo checkpoint |
| `POST` | `/api/v1/study/runs/{run_id}/retry` | Chạy lại run thất bại trong giới hạn attempt |
| `DELETE` | `/api/v1/study/runs/{run_id}` | Xóa run đã kết thúc |
| `GET/POST` | `/api/v1/study/artifacts` | Liệt kê hoặc lưu artifact |
| `POST` | `/api/v1/study/artifacts/generate` | API sinh đồng bộ tương thích cũ; UI Transformations dùng `/runs` |
| `DELETE` | `/api/v1/study/artifacts/{artifact_id}` | Xóa artifact |
| `POST` | `/api/v1/study/results/bulk-delete` | Xóa tối đa 100 run đã kết thúc, artifact, quiz hoặc bộ flashcard trong một transaction |
| `GET` | `/api/v1/study/artifacts/{artifact_id}/download` | Xuất đúng định dạng hỗ trợ |
| `PATCH` | `/api/v1/study/artifacts/{artifact_id}/progress` | Lưu tiến độ học |
| `GET/POST` | `/api/v1/study/quizzes` | Quiz |
| `GET/POST` | `/api/v1/study/flashcards` | Flashcard |
| `PATCH` | `/api/v1/study/quizzes/{quiz_id}/attempt` | Lưu attempt với `idempotency_key`; retry không tạo observation trùng |
| `PATCH` | `/api/v1/study/flashcards/{deck_id}/cards/{card_id}` | Lưu trạng thái ôn với `idempotency_key`; cập nhật cả card JSON và `LearnerMastery.next_review_at` |
| `POST` | `/api/v1/study/outputs/notebook` | Lưu output vào sổ tay học tập |

`POST /api/v1/study/runs` nhận thêm `output_language` (`vi`/`en`). Với `mock_exam`, client truyền `multiple_choice_count` và `essay_count`; với `summary`, client truyền `summary_level` (`short`/`standard`/`detailed`). Đây đều là trường có kiểu nên backend không dựa vào prompt tự do để xác định contract. System contract theo artifact được backend quản lý, còn `instruction` chỉ là tùy chỉnh cấp người dùng.

Khi trả `mock_exam` qua API artifact, `render_payload` được tách lại từ `content_markdown` gốc để đáp án cũ giữ đúng Markdown nhấn mạnh và không gộp nhầm tiêu đề phần tiếp theo vào lời giải. Không ghi đè bản gốc trong DB.

Trong Xưởng học tập, `output_language` được chọn riêng cho từng workspace (Vi/En), mặc định theo ngôn ngữ giao diện nếu chưa chọn. Video bài giảng kiểm tra cả lời dẫn và chữ cảnh trước khi xuất; giọng MP4/MP3 chọn theo ngôn ngữ đã lưu trong artifact.

Retry run chỉ chấp nhận `ERROR` và attempt còn lại; backend đặt `QUEUED/retry_queued`, xóa Celery task ID cũ và ghi dispatch `pending` trước khi enqueue. Với model Study đã ngừng hỗ trợ, generation thử lại tối đa một lần qua Auto routing; lỗi khác không bị che. Bài giảng 5 phút có structural fallback bám nguồn sau một lượt correction không đạt; vẫn phải qua quality gate. Scene ảnh lỗi không bị tính vào `visual_count`; `visual_status` là `ready`, `partial` hoặc `unavailable`. API tạo lại ảnh đơn lẻ trả `429` cho quota/rate-limit từ provider.

## Memory review API

Các sự kiện do AI trích từ hội thoại không trở thành bộ nhớ dài hạn ngay. Worker chỉ ghi ứng viên vào `memori_pending_facts`; ứng viên không tham gia recall hoặc knowledge graph cho đến khi người dùng duyệt.

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/api/v1/memori/pending-facts/{entity_id}` | Liệt kê ứng viên chờ duyệt theo user/workspace |
| `POST` | `/api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve` | Duyệt với `importance_score` từ 0 đến 10, tạo long-term fact và xếp enrichment vào queue |
| `DELETE` | `/api/v1/memori/pending-facts/{entity_id}/{candidate_id}` | Bỏ ứng viên, không tạo fact hoặc quan hệ graph |
| `POST` | `/api/v1/memori/facts/bulk-delete` | Xóa tối đa 100 sự kiện và dọn quan hệ graph không còn bằng chứng |

Ba endpoint đều yêu cầu JWT, membership của workspace và quyền sở hữu `entity_id`. Response ứng viên có `content_vi`, `content_en`, `source_language` bên cạnh `content` tương thích ngược. Việc duyệt tạo fact với `memory_type=memory`, `source_type=conversation`; embedding và semantic triples được xử lý nền sau khi transaction đã commit. Triple được liên kết tới fact nguồn, vì vậy xóa fact không còn dựa trên phép so khớp chuỗi.

`GET /api/v1/memori/knowledge-graph/{entity_id}` mặc định chỉ trả quan hệ có bằng chứng fact hoặc quan hệ được thêm trực tiếp (`source_type=direct`). Tham số quản trị `include_unlinked=true` mở thêm các quan hệ legacy chưa có provenance để kiểm toán. `POST /api/v1/memori/triples/{entity_id}` gắn `source_type=direct` theo mặc định.

## Các nhóm API khác

| Prefix | Chức năng |
|---|---|
| `/api/v1/workspaces` | Workspace, thành viên và quyền |
| `/api/v1/memori` | Bộ nhớ dài hạn, sổ tay và knowledge graph |
| `/api/v1/search` | Progressive/hybrid search |
| `/api/v1/tools` | Document metadata và analytics tools |
| `/api/v1/apikeys` | API key theo người dùng |
| `/api/v1/cloudcode` | CloudCode OAuth, account, quota và generation |
| `/api/v1/models` | Model catalog và availability |
| `/api/v1/providers` | Trạng thái provider/account |
| `/api/v1/images` | Image generation |
| `/api/v1/voice` | Speech-to-text |
| `/api/v1/feedback` | Like, dislike và report |
| `/api/v1/notifications` | Notification inbox |
| `/api/v1/admin` | Quản lý người dùng dành cho admin |
| `/api/v1/health` | Health cơ bản và chi tiết |

Chuông thông báo đọc `GET /api/v1/notifications/inbox` và đánh dấu đã đọc bằng `PUT /api/v1/notifications/{id}/read` hoặc `PUT /api/v1/notifications/read-all`. Khi Study Job hoàn tất/thất bại, Index Job hoàn tất hoặc OCR/Index thất bại ở lần cuối, notification được ghi cùng transaction với trạng thái Job. Agent chỉ tạo notification phê duyệt khi kết quả completed đã được finalizer lưu; liên kết mở đúng workspace và conversation. Bản ghi có ID ổn định theo sự kiện/người nhận để retry không tạo trùng và không chứa lỗi provider thô. Chỉ người còn quyền workspace mới nhận thông báo Job.

`POST /api/v1/notifications/review-reminder?timezone_name=Asia/Bangkok` dành cho tùy chọn nhắc ôn tập trong chuông, trả `{ "created": boolean }`. Tùy chọn được lưu trên thiết bị theo user, mặc định tắt. Khi mở ứng dụng sau 18:00 giờ địa phương, frontend kiểm tra tối đa mỗi giờ; API chỉ tạo một thông báo/ngày nếu có LearnerMastery đến hạn trong workspace còn quyền và không có thông báo ôn tập chưa đọc. Không có push/email hoặc lịch chạy nền khi trình duyệt đóng.

CloudCode uses Daily -> Sandbox -> Prod for generation, streaming and account metadata. The egress User-Agent and request `userAgent` use the Antigravity Hub 2.17.0 signature with the runtime OS/architecture; stale `x-client-name` and `x-client-version` headers are not sent. This is a compatibility setting, not a subscription workaround: a confirmed `403 SUBSCRIPTION_REQUIRED` is an upstream account entitlement failure. Only 404, 408, 5xx and network failures try the next endpoint; 400/403/429 do not. A generic 429 without a reset timestamp gets a short account/model cooldown (5 seconds); Auto can rotate to another eligible account/model within the bounded request attempt limit, even after two such failures. A CloudCode quota error does not disable the whole provider for other users or models. An explicit individual-quota reset retains the upstream reset time. HTTP 200 responses carrying an upstream error, SSE error events and empty SSE streams are failures, not assistant text. Streaming is never retried after any assistant output was emitted. `/models` builds CloudCode rows only from supported upstream IDs reported by a visible account, including aliases whose exact upstream is reported. No account/source means no CloudCode rows; a reported ID remains present with zero quota or a paused account. Each row reports its real availability. `/models/available` further requires an active account with usable quota. Retired routes remain hidden, and the API does not infer 3.7/3.8 low/medium/high variants from a tiered quota ID. Absent quota fractions are treated as zero. A reported quota is not proof that generation is authorized.

CloudCode account onboarding resolves `cloudaicompanionProject` using `loadCodeAssist` with Antigravity IDE metadata; `fetchAvailableModels` is only the model/quota catalog and cannot supply a project ID. A missing project fails onboarding instead of persisting `cloudcode-default`. Account quota refresh re-resolves and persists the project before fetching quotas. For a previously forbidden account with quota, refresh sends one bounded 16-token generation probe using that account and resolved project; it clears `is_forbidden` only after a successful response. A failed or timed-out probe leaves the account blocked while retaining the refreshed project and quota. Refreshing healthy accounts does not send a generation probe. Thus an upstream `403 SUBSCRIPTION_REQUIRED` with a stale/default project is not proof of missing entitlement; inspect the resolved project and retry verification before classifying the account. The probe consumes provider quota and is never triggered by a read-only catalog request.

Legacy accounts with a missing or `cloudcode-default` project are re-resolved from `loadCodeAssist` before their next generation request; project resolution failure stops that request instead of sending a placeholder project upstream.

`GET /api/v1/models` no longer returns model `quality_score`, `quality_tier`, `ranking_reason`, or `ranking_source`. No reproducible, comparable quality benchmark is attached to the catalog. `priority` remains an internal routing hint, not a quality ranking; the configuration UI lists available models first, then alphabetically. `quota` describes capacity only and does not imply response quality.

Each catalog row publishes `id`/`display_id`, the exact `upstream_id` sent to its provider, and `is_alias`. CloudCode quota and routing eligibility are checked against `upstream_id`, not a similarly named display alias. `access_status=verified_recently` means an authorized account completed a call to that upstream ID within 24 hours; `unverified` means no such recent success. Other providers return `not_applicable`. This status is separate from `availability_status`: a quota-bearing model can still fail authorization or require a subscription. These detailed fields remain in the API for diagnostics; the UI now uses one common five-state badge without a separate CloudCode call-verification label. Rendering the catalog sends no generation probe; keyed providers use bounded authentication/model-list/balance GETs.

AIConfig uses `getProviderDisplayStatus` for model badges, credential badges and
save/test toasts, regardless of provider: **Ready** (`available`, `listed`,
`key_verified`), **Not configured** (missing key/account/configuration),
**Quota/balance exhausted** (`no_quota`), **Unavailable** (invalid credentials,
paused account, denied/unsupported model/provider), and **Not verified**
(inconclusive check, configured-but-unverified service or unknown status).
Explicit denial takes precedence over readiness; insufficient capacity remains
visible even when authentication succeeds. The mapping changes presentation
only, not provider access checks, routing eligibility or the `available` flag.
Ready means eligible to try the connection, not successful generation guaranteed.

CloudCode text/code Auto uses a deterministic three-tier request router (`fast`, `balanced`, `capable`) based on the latest user request and document-evidence context. It does not call a classifier model or invent a quality/cost score. Candidate lists are capability/routing preferences, not benchmark rankings. Selection filters the request-scoped accounts, reported per-model quota, disabled accounts and retired models. Retries exclude attempted account/model pairs and prefer an untried model; HTTP 5xx does not zero stored quota. A manual model selection remains strict and newer CloudCode catalog IDs map to CloudCode in `AIProviderManager`. Streaming never switches model after an output chunk was emitted. Vision and image generation keep their separate capability routes.

Auto also assigns a rule-based task (`general`, `coding`, `math`, `document`, `writing`, `vision`) and a coarse difficulty value; these are routing hints, not evaluated scores. Auto candidates are normalized to actual upstream IDs, so Auto and manual routes cannot disagree about an alias target. When several eligible accounts can serve the same candidate, observed latency breaks ties after at least three successful samples; otherwise reported quota remains the tie-breaker. Each CloudCode request records the selected display/upstream IDs, latency, outcome and available token counts; per-upstream aggregates survive account reload and exclude credentials. Cost remains unavailable until a reliable provider price source is configured. A 403 from an upstream account is still possible despite positive quota and is not treated as a successful access check.

Short but demanding prompts (proof/derivation, debugging races or root causes, cross-document comparison) now route to `capable` even without a long prompt; ordinary greetings remain `fast`. This is still a deterministic classifier, not a learned quality score. A `403` explicitly indicating missing subscription/license disables the account; an ambiguous `403` cools the account for five minutes. An explicit model-level access denial instead pauses only that account/upstream-model pair for one hour; its reported quota is retained. The same policy applies to non-streaming errors, HTTP stream errors and pre-output SSE error events. The catalog then reports `availability_status=model_access_denied` and `access_status=temporarily_denied` when no eligible account can call that model; after the cooldown it is eligible again. A stream is never replayed after any output has been emitted.

`/models` builds rows from connected sources rather than publishing the entire metadata template. CloudCode aliases require their exact upstream in a visible account's quota; Gemini/Groq/Cloudflare text entries require a source-reported ID. Reported models remain present with `no_quota`, `account_disabled`, `model_access_denied` or `check_failed` when appropriate. A successful provider list omitting a model removes its backend row. An inconclusive probe can retain only IDs previously reported for that exact user/provider/key fingerprint, with `check_failed` and `available=false`; it never revives a static template. Unconfigured providers create no rows. Hugging Face/Stability image adapters require a configured personal key; Pollinations requires server configuration. `catalog_source` distinguishes account/provider reports from configured image adapter metadata.

`provider_availability.py` supplies one cached authentication/capacity result to `GET /apikeys`, `POST /apikeys/{provider}/test` and `/models`. Cache entries are isolated by user/provider/credential fingerprint; concurrent readers share the same pending probe. `refresh=true` on either GET bypasses the cache; the UI refreshes both together after saving/testing/deleting keys. `ApiKeyInfo` adds `status` and `checkedAt`; test responses add `status` and return `valid=null` when authentication is inconclusive. Timeouts/429/5xx produce `check_failed` and do not mark credentials invalid. A definitive authentication rejection produces `invalid_key`. Validation is persisted only if the tested credential set still matches the saved one.

Hugging Face authenticates through `/api/whoami-v2`; Stability authenticates through `/v1/user/account` and checks `/v1/user/balance`. Hugging Face also verifies that `HUGGINGFACE_IMAGE_MODEL` has a live `text-to-image` mapping for `HUGGINGFACE_IMAGE_PROVIDER` (default `fal-ai`); generation uses the installed `huggingface_hub.AsyncInferenceClient`, replacing the retired api-inference endpoint. Stability also checks `/v1/engines/list`; its SD 1.6 route is removed and the configured engine is `stable-diffusion-xl-1024-v1-0`, published as `stable-diffusion-xl`. A configured key alone cannot create an image row without the corresponding upstream model/engine report. Image Auto applies the same checks before dispatch. These image routes use `key_verified` after authentication/capacity checks, without claiming successful image generation. A funded account is still subject to model entitlement and runtime errors. Pollinations uses `configured_unverified` to indicate server configuration only, and is omitted until the server has `POLLINATIONS_API_KEY`. The legacy `available` boolean means routing eligibility, not a successful generation test. The UI counts routing-eligible models. Together AI has been removed from accepted key providers, configuration, catalogs and image fallback; stale Together/`flux-schnell` requests fail without dispatching another provider.

`GET /api/v1/images/models` now filters the same authenticated catalog to image routes, including `available`, `availability_status`, `upstream_id` and `catalog_source`. It supplies the required `aspect_ratios` and `max_images=1` (current provider implementations generate one image per call) and removes the old independent quality/free-tier catalog. `free_tier` is retained as an empty compatibility field rather than inventing a free allowance. `POST /api/v1/images/generate` runs under `user_ai_provider_scope` and selects from configured routes through `auto-image`, so it cannot borrow another user's keys/accounts.

Image aliases `sdxl` and `stable-diffusion-xl` publish the exact configured Hugging Face model / Stability engine as `upstream_id`, rather than claiming those UI aliases are upstream IDs. The old `stable-diffusion` selection is rejected without fallback.

Unsupported model declarations are removed from runtime source: legacy catalog/priority/mapping tables, speculative Claude 5.5 routing priorities/specs, old GPT-to-Gemini substitutions and retired Claude/Gemini aliases. Gemini 3.6/3.7/3.8 rows are no longer manufactured from version/tier loops: supported exact IDs appear only when reported. Current model metadata remains a presentation template, not evidence of account access. DeepSeek has been removed and replaced by account-scoped Cloudflare Workers AI text routes. The unsupported legacy Gemini image route (`gemini-2.0-flash-img` / Imagen through generateContent) and its configuration have been removed from image fallback.

Cloudflare Workers AI replaces the DeepSeek provider. `POST /apikeys` accepts
`{provider:"cloudflare", api_key:"TOKEN", account_id:"32_HEX_CHARACTERS"}`.
The token is encrypted per user; `GET /apikeys` exposes `accountId`, never the
token. Switching Account ID replaces the token rotation set instead of merging
tokens from two accounts. Probe cache identity and validity CAS include Account
ID. Token/account are read atomically from the same locked credential snapshot,
so concurrent account changes cannot mix the previous token with the new account.
Cloudflare model probes use account-scoped `/ai/models/search` for each
supported exact model; a successful list is not a generation/quota guarantee.
No fabricated remaining-quota percentage is published. Supported text routes
are `@cf/qwen/qwen3-30b-a3b-fp8`, `@cf/openai/gpt-oss-20b`,
`@cf/zai-org/glm-4.7-flash`, and `@cf/meta/llama-3.1-8b-instruct` fallback,
only when reported. Llama 3.3 70B is removed, not silently remapped. Auto reuses
the deterministic task classifier: capable requests prefer GPT-OSS, document/fast
requests prefer GLM, remaining requests prefer configured Qwen; an absent route
falls through to other reported supported text routes. These are policy preferences,
not benchmark grades. Manual selection is strict. Completion and SSE
use `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions`.
Token rotation handles HTTP 401/403/402/429 before output; 403 is not mislabeled
as missing balance. An interrupted or malformed SSE fails without replay after
output. GPT-OSS accepts `reasoning_effort=low|medium|high` with configured default
`CLOUDFLARE_REASONING_EFFORT`; reasoning deltas are not exposed as answer content.
The Cloudflare chat adapter remains text-only. CloudCode/Gemini/Groq vision
and existing image routes remain unchanged. HyDE uses the scoped provider manager
with its existing 10-second deadline instead of a direct DeepSeek call. Saved DeepSeek selections now fail explicitly
at the API instead of silently being mapped to Cloudflare. See the official
[OpenAI-compatible API](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/)
and [model search](https://developers.cloudflare.com/api/resources/ai/subresources/models/methods/list/).

Cloudflare image routes are `@cf/black-forest-labs/flux-1-schnell` and
`@cf/black-forest-labs/flux-2-klein-4b`. They use a separate account-scoped `/ai/run/{model}`
adapter, never chat completions. Schnell takes JSON (`prompt`, four steps), supports
square output and a maximum 2048-character prompt. Klein uses multipart even for
text-only requests, with prompt/width/height and optional binary `input_image_0`.
Reference images are validated and reduced below 512x512; this integration accepts
one reference, not all four supported upstream. Native output base64 is decoded,
verified as an image and returned with its actual PNG/JPEG/WebP MIME data URI.
Negative prompt is appended as a textual avoidance instruction, not sent as an
unsupported provider parameter. Manual FLUX requests never silently switch provider.
Image Auto filters each exact reported ID; text Auto excludes both image IDs.
`POST /images/generate` additionally accepts optional `model` and
`reference_image_data` (base64/data URI, max 10 million characters). Explicit
model is pinned; an unspecified/Auto model with reference selects Klein or fails
if it cannot be used. `/images/models` advertises Schnell with `aspect_ratios=["1:1"]`.
Chat with Klein selected + an uploaded image forwards the native reference after
the existing vision/prompt-analysis stage; other Chat image paths keep their prior
analysis behavior. Backend source checks and key rotation apply before any image
generation. A model list is not a successful-generation or free-quota guarantee.
Official contracts: [Schnell](https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/),
[Klein multipart/reference](https://developers.cloudflare.com/changelog/post/2026-01-15-flux-2-klein-4b-workers-ai/).
The AI configuration page lists routing-eligible models first; authentication, quota and recent generation success have distinct labels. A positive CloudCode quota can still receive an upstream 403 when the account lacks an active subscription; that account is marked forbidden and excluded from subsequent routing.

`GET /api/v1/workspaces` luôn trả `member_count` hiện tại cho từng workspace. Bộ
chọn workspace trên Header làm mới contract này sau thao tác thêm, xóa hoặc đổi
vai trò thành viên nên không cần tải lại trang.

Mọi endpoint `/api/v1/tools` yêu cầu JWT và membership trong `workspace_id`; workspace ngoài quyền truy cập trả `403`. Các endpoint danh sách hỗ trợ `limit/offset`, trả `total` của toàn bộ tập phù hợp và chỉ dùng phiên bản mới nhất để tính metadata. `GET /documents/count` mặc định dùng `status=ACTIVE`, cùng phạm vi với Knowledge Base: loại `ARCHIVED` và `DELETED`. `status=READY` gồm `READY`, `READY_BASIC` và `READY_ENRICHED`.

`GET /api/v1/health/ready` báo riêng `checks.evaluation_service`; thiếu `ragas`/`datasets` làm check này `false` nhưng không chặn readiness của runtime chat/upload. Database, Redis cache, Celery broker, RAG cache và timeline được bật vẫn là các điều kiện bắt buộc.

Các endpoint CloudCode account/quota/model/generation yêu cầu JWT và chỉ nhìn thấy account liên kết với user hiện tại; thao tác reload toàn bộ account chỉ dành cho admin. OAuth callback trình duyệt được ràng buộc bằng `state` của session. Health cơ bản, readiness và liveness là public để phục vụ probe nhưng chỉ trả trạng thái/cấu hình không nhạy cảm; readiness kiểm tra riêng PostgreSQL, Redis cache và Redis Celery broker. Health chi tiết/provider cần JWT và không công bố email/token/quota account ngoài phạm vi user.

Sau khi `GET /cloudcode/oauth/status/{session_id}` trả `completed=true, success=true` kèm account, AIConfig hiển thị account đó ngay, hủy truy vấn danh sách account cũ rồi tải lại danh sách và model catalog. Kết quả danh sách account được render ngay khi về, không chờ truy vấn model hoặc API key. Đây là cập nhật UI; callback chỉ báo thành công sau khi account đã được lưu.

Chat chỉ gọi internal document tools trong RAG-only/Hybrid. Sau guardrail và PII redaction, router luật chạy trước IntentDetector; câu lệnh tool rõ ràng vì vậy không chờ lần phân loại LLM dư thừa. Router từ chối câu hỏi giải thích/phủ định, hỗ trợ tối đa bốn Study artifact trong một lượt và lưu outcome, thời gian, arguments cùng result trong `message_metadata.tool_calls`. Nhiều Study outcome được batch presenter kết hợp thành một phản hồi gồm một câu mở đầu, danh sách kết quả, một liên kết theo dõi và thông báo lỗi từng phần nếu có; không nối lặp câu trả lời của từng tool. Tìm tên và nội dung học liệu hỗ trợ tiếng Việt có/không dấu, dấu phân cách trong filename và acronym nhiều từ. Metadata tool trả câu tự nhiên theo ngôn ngữ người dùng cùng `result.evidence={kind,workspace_id,observed_at,citation_policy=database_provenance}`; frontend hiển thị provenance này bằng popover nguồn Kho học liệu. Metadata DB không được giả làm numbered chunk citation. Hai context tool trả canonical chunk citations; pipeline giữ nguyên thứ tự evidence và bỏ qua memory/Graph retrieval, pattern planning, query rewrite và reranker. Câu trả lời context vẫn qua một lượt LLM, output quality, lưu citation và lưu tool trace. Document tool có outer timeout 8 giây và timeout từng lệnh 7 giây.

Các API quản trị workspace theo tài khoản nằm dưới `/api/v1/admin`:

| Method | Path | Mục đích |
|---|---|---|
| `GET/POST` | `/api/v1/admin/users/{user_id}/workspaces` | Liệt kê hoặc tạo workspace cho user |
| `GET` | `/api/v1/admin/users/{user_id}/avatar` | Đọc ảnh đại diện công khai để hiển thị trực tiếp trong trình duyệt |
| `POST/DELETE` | `/api/v1/admin/users/{user_id}/avatar` | Tải lên hoặc xóa ảnh đại diện JPEG/PNG/WebP tối đa 5 MB; yêu cầu quyền admin |
| `PATCH/DELETE` | `/api/v1/admin/workspaces/{workspace_id}` | Đổi tên hoặc xóa workspace |
| `PATCH/DELETE` | `/api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership` | Đổi quyền hoặc gỡ thành viên |
| `POST` | `/api/v1/admin/workspaces/{workspace_id}/transfer-owner` | Chuyển quyền sở hữu workspace |
| `POST` | `/api/v1/workspaces/{workspace_id}/leave` | Thành viên hiện tại rời workspace; owner phải chuyển quyền hoặc xóa |

## Error contract

FastAPI trả mã HTTP phù hợp cho lỗi request/auth/access. SSE có thể đã trả HTTP `200` trước khi lỗi runtime xuất hiện; trong trường hợp đó lỗi được gửi bằng event `error`. Frontend phải hiển thị thông báo từ payload thay vì chỉ dựa vào status HTTP. Lỗi nội bộ chỉ được ghi đầy đủ trong server log; response chat không trả raw exception cho client.

## Quy tắc đồng bộ tài liệu

`server/app/api/v1/__init__.py` là danh sách router thực tế. Khi endpoint thay đổi, OpenAPI là nguồn chuẩn; file này chỉ cần cập nhật nếu contract chính hoặc flow nghiệp vụ thay đổi.
