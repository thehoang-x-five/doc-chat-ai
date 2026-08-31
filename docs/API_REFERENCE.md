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

Các field tùy chọn gồm `document_ids`, `tags`, `model`, `has_image`, `image_data` và `image_mime_type`.

SSE có thể phát các event: `progress`, `token`, `citations`, `quality_warning`, `replace_response`, `metadata`, `saved`, `done` và `error`. Client phải xử lý `saved` để đồng bộ message ID và refetch conversation sau khi stream kết thúc.

Edit/reprocess dùng:

```http
PUT /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit
```

Backend cập nhật user message tại chỗ, xóa các message phía sau và chạy lại pipeline với cấu hình request mới.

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

Upload file audio/video đi qua upload file. `upload-url` dành cho trang Web và YouTube; direct `.mp3`/`.mp4` URL không phải flow được khuyến nghị.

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
| `GET` | `/api/v1/study/artifacts/{artifact_id}/download` | Xuất đúng định dạng hỗ trợ |
| `PATCH` | `/api/v1/study/artifacts/{artifact_id}/progress` | Lưu tiến độ học |
| `GET/POST` | `/api/v1/study/quizzes` | Quiz |
| `GET/POST` | `/api/v1/study/flashcards` | Flashcard |
| `POST` | `/api/v1/study/outputs/notebook` | Lưu output vào sổ tay học tập |

`POST /api/v1/study/runs` nhận thêm `output_language` (`vi`/`en`). Với `mock_exam`, client truyền `multiple_choice_count` và `essay_count`; với `summary`, client truyền `summary_level` (`short`/`standard`/`detailed`). Đây đều là trường có kiểu nên backend không dựa vào prompt tự do để xác định contract. System contract theo artifact được backend quản lý, còn `instruction` chỉ là tùy chỉnh cấp người dùng.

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

## Error contract

FastAPI trả mã HTTP phù hợp cho lỗi request/auth/access. SSE có thể đã trả HTTP `200` trước khi lỗi runtime xuất hiện; trong trường hợp đó lỗi được gửi bằng event `error`. Frontend phải hiển thị thông báo từ payload thay vì chỉ dựa vào status HTTP.

## Quy tắc đồng bộ tài liệu

`server/app/api/v1/__init__.py` là danh sách router thực tế. Khi endpoint thay đổi, OpenAPI là nguồn chuẩn; file này chỉ cần cập nhật nếu contract chính hoặc flow nghiệp vụ thay đổi.
