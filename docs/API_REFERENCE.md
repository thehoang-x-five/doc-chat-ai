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
| `GET` | `/api/v1/auth/google/login` | Bắt đầu Google OAuth |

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

Các field tùy chọn gồm `document_ids`, `model`, `has_image`, `image_data`, `image_mime_type`, `execution_mode`, `agent_variant`, `max_agent_steps`, `max_replans` và `approval_mode`. `execution_mode` nhận `auto|fast|rag|multi_agent`; `agent_variant` nhận `p0|p1|p2` và mặc định là `p2`. P2 chỉ gọi Learning Decision Agent khi policy xác định yêu cầu cần learner state. `approval_mode=manual` buộc learning action đã kiểm chứng phải chờ người dùng duyệt; `auto` dùng policy theo loại action. `top_k` nhận giá trị `1..20` và được truyền xuyên suốt retrieval/rerank. Request có đồng thời `rag_only=true` và `llm_only=true` bị từ chối bằng `422`.

`image_data` chỉ chấp nhận base64 hợp lệ của JPEG, PNG, WebP hoặc GIF. Backend kiểm tra MIME khai báo khớp data URL và chữ ký file, đồng thời giới hạn kích thước decoded bằng `CHAT_MAX_IMAGE_BYTES` (mặc định 10 MiB); vi phạm trả `422` trước khi gọi provider.

Chat yêu cầu JWT và workspace membership. Rate limit dùng bộ đếm Redis dùng chung giữa các backend replica: tối đa 3 request sinh nội dung đồng thời mỗi user, 20 request/phút mỗi workspace và 30 request/phút mỗi IP. Chính sách này áp dụng đồng nhất cho SSE stream, edit/reprocess và endpoint buffered `POST /conversations/{id}/messages`. User ID dùng cho Memory/Memori và provider worker luôn là user đã xác thực của request, không phải người tạo conversation trong workspace dùng chung.

SSE có thể phát các event cũ: `progress`, `token`, `citations`, `quality_warning`, `replace_response`, `metadata`, `saved`, `done`, `error`. Nhánh Multi-Agent phát thêm envelope versioned: `run_started`, `step_started`, `evidence_found`, `verification`, `replanned`, `completed`, `failed`; mỗi event có `event_id`, `schema_version`, `run_id`, `sequence`, `occurred_at` và `payload`. Client phải xử lý `saved` để đồng bộ message ID và có thể tải lại trace đã lưu theo `run_id`. Request giống hệt đang chạy trả error code `DUPLICATE_IN_FLIGHT` trước khi lưu thêm user message. Guardrail/PII checker mặc định fail-closed và không chuyển query gốc tới provider khi checker gặp lỗi. `CHAT_RAG_RETRIEVAL_TIMEOUT_SECONDS` là ngân sách chung của truy xuất chính và toàn bộ fallback ladder, không phải timeout được nhân lại cho từng lần thử. Stream provider bị chặn bởi `CHAT_LLM_FIRST_TOKEN_TIMEOUT_SECONDS` và `CHAT_LLM_STREAM_IDLE_TIMEOUT_SECONDS`; completion không stream dùng `CHAT_LLM_COMPLETION_TIMEOUT_SECONDS`. Chi tiết exception không được gửi ra client.

Trace P0-P3 yêu cầu JWT và quyền thành viên workspace:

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

Trong kết quả Multi-Agent, mảng citation công khai chỉ chứa evidence thực sự được câu trả lời cuối tham chiếu bằng `[n]`. `display_index` giữ nguyên số nguồn đã dùng trong câu trả lời, kể cả khi chỉ trích các nguồn như `[2]` và `[5]`; frontend ánh xạ theo field này thay vì vị trí mảng và không tự loại citation theo score. Việc chọn nguồn thuộc backend quality/citation gate. Citation có chunk được lưu trong bảng quan hệ; toàn bộ mảng công khai đồng thời được lưu ở `message_metadata.agent_citations`, nên evidence URL/graph/multimodal không có chunk vẫn được khôi phục khi reload hoặc lazy-load. Response citation có thể có `chunk_id=null` và giữ `evidence_id`, `modality`, `locator`, `display_index`; modal nguồn hiển thị URL và timestamp khi locator cung cấp. Toàn bộ evidence đã truy xuất vẫn được giữ trong Agent Run để audit provenance, nhưng không bị trình bày nhầm như tài liệu đã được trích dẫn.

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

`GET /api/v1/workspaces` luôn trả `member_count` hiện tại cho từng workspace. Bộ
chọn workspace trên Header làm mới contract này sau thao tác thêm, xóa hoặc đổi
vai trò thành viên nên không cần tải lại trang.

Mọi endpoint `/api/v1/tools` yêu cầu JWT và membership trong `workspace_id`; workspace ngoài quyền truy cập trả `403`. Các endpoint danh sách hỗ trợ `limit/offset`, trả `total` của toàn bộ tập phù hợp và chỉ dùng phiên bản mới nhất để tính metadata. `GET /documents/count` mặc định dùng `status=ACTIVE`, cùng phạm vi với Knowledge Base: loại `ARCHIVED` và `DELETED`. `status=READY` gồm `READY`, `READY_BASIC` và `READY_ENRICHED`.

Các endpoint CloudCode account/quota/model/generation yêu cầu JWT và chỉ nhìn thấy account liên kết với user hiện tại; thao tác reload toàn bộ account chỉ dành cho admin. OAuth callback trình duyệt được ràng buộc bằng `state` của session. Health cơ bản, readiness và liveness là public để phục vụ probe nhưng chỉ trả trạng thái/cấu hình không nhạy cảm; readiness kiểm tra riêng PostgreSQL, Redis cache và Redis Celery broker. Health chi tiết/provider cần JWT và không công bố email/token/quota account ngoài phạm vi user.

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
