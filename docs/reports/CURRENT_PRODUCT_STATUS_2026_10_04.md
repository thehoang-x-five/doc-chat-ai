# Trạng thái source và kiểm chứng - 04/10/2026

Phạm vi: đối chiếu repository tại commit `11a5a2f` với tài liệu vận hành, 10 flow PlantUML và 10 sơ đồ Archify có tại thời điểm audit. Bộ Archify đã được xóa khỏi repo ngày 05/10/2026 theo yêu cầu; các kết quả render dưới đây là bằng chứng lịch sử, không phải gate hiện hành. Đây là **source audit**, không phải chứng nhận sản phẩm đạt 100%. Báo cáo tuần và smoke test cũ giữ nguyên số liệu tại thời điểm chạy.

Audit bao phủ 26 file Markdown trong `docs/` ở mức liên kết và claim runtime nổi bật, 10 PlantUML, 10 JSON/HTML Archify, cùng inventory sinh từ source. Flow 02/03/04/07/09 được sửa theo thay đổi source; flow 01/05/06/08/10 giữ nguyên contract của đợt audit trước và đã qua kiểm tra cú pháp/render, **không** có nghĩa đã được E2E kiểm chứng lại. Ghi chú nghiên cứu, báo cáo tuần, DOCX/XLSX lịch sử và kết quả benchmark theo ngày không bị viết lại.

## Đã có trong source

| Miền | Trạng thái đối chiếu | Điểm cần đọc đúng |
|---|---|---|
| Identity | Google OAuth state Redis TTL 600 giây; callback phát mã đổi một lần TTL 90 giây; frontend xóa code khỏi URL rồi gọi `POST /auth/google/exchange` | Không chuyển application token trong redirect URL; exchange thiết lập refresh cookie HttpOnly. Agent Run API còn yêu cầu owner và membership workspace hiện hành. Xem `server/app/api/v1/auth.py`, `agent_runs.py` và `frontend/src/routes/AuthCallback.tsx`. |
| Ingestion | Upload kiểm tra loại file và trùng nội dung; durable OCR Job/DocumentVersion; dispatcher khép job `invalid_payload` nếu version bị thiếu | API trả `409` cho duplicate, `415` cho invalid file; nội dung dán được gửi dưới dạng file Markdown, không dùng document tag. Xem `server/app/api/v1/documents.py`, `server/app/services/documents/ingestion_dispatcher.py`, `frontend/src/routes/KnowledgeBase.tsx`. |
| Search/Chat/Agent | Ba phạm vi tri thức và P0-P3 tiếp tục qua ChatPipeline; request schema cho phép `p0..p3`, mặc định `p3`; finalizer Agentic đánh lại chỉ số citation đã xuất bản theo 1..N; usage ưu tiên số provider trả về, fallback ước tính | Không suy từ code rằng mọi câu trả lời đã đúng hoặc chi phí đã được đo chính xác tuyệt đối. Xem `server/app/schemas/chat.py`, `server/app/services/agentic/finalizer.py`, `token_usage.py`. |
| Study | Retry thủ công chuyển run lỗi về `QUEUED/retry_queued` với dispatch pending; model bị retire có một lần fallback sang Auto; bài giảng 5 phút có structural fallback sau correction; visual scene có `ready/partial/unavailable` | Chỉ tính `visual_count` từ asset thật, không coi mọi ảnh đã tạo. Xem `study_transformation_service.py`, `study_practice_service.py`. |
| Triển khai | Compose mặc định cho development; production yêu cầu `MALWARE_SCAN_MODE=required` và ClamAV truy cập được | `docker compose up` mặc định không phải bằng chứng cấu hình production. Xem `docker-compose.yml`, `server/app/main.py`. |
| Schema | Source migration head `ingestion_product_guards_v1` (sau `chunk_fts_index_v1`) | DB Docker local đã xác nhận ở head ngày 05/10; production/DB đích vẫn phải kiểm riêng. |

## Bằng chứng và gate còn mở

- Kiểm chứng tài liệu ngày 05/10: `python scripts/generate_codebase_inventory.py` hoàn tất; bộ Archify khi đó render/check 10/10 sơ đồ (build script đã bị xóa theo yêu cầu sau audit); PlantUML Docker 1.2026.8 `-checkonly -r /data` thành công. `docker compose exec -T backend alembic current` trả `ingestion_product_guards_v1 (head)` và `alembic check` trả `No new upgrade operations detected.` Đây là bằng chứng local cho schema và cú pháp sơ đồ tại thời điểm đó, không phải full regression/backend benchmark.

- Snapshot `server/evaluation/results/internet_course_e2e/20261003T_product_final_v4/summary.json` dùng schema `internet-course-e2e:v1`: `passed=true` cho 12 chat case nhưng `uploaded=[]`, tức không chứng minh vòng upload mới. Sáu kết quả có `quality.validation.status=fail` và faithfulness `0.2`; không thể dùng cờ `passed` này để kết luận RAG đạt chất lượng product.
- Runner hiện tại `server/evaluation/internet_course_e2e.py` đã lên schema `v2`, yêu cầu upload mới đủ 10 nguồn và không chấp nhận validation fail hoặc faithfulness dưới `0.5`. Chưa có artifact v2 trong thư mục kết quả được đối chiếu ở audit này; cần chạy lại trên workspace sạch, lưu summary và latency theo từng case.
- Chưa có bằng chứng trong audit này cho soak đa người dùng/provider thật, migration/rollback trên môi trường production, ClamAV production, hoặc quality benchmark B0-B3/P0-P3 đủ phân tách dataset. Các test lịch sử ghi trong `AGENTIC_RUNTIME_AUDIT.md` không tự động xác nhận commit hiện tại.
- Hai PNG Agent/Memory đang bị xóa trong worktree; source sơ đồ hiện hành là `docs/uml/*.puml`.

## Trình tự chốt release

1. Nâng DB đích lên `ingestion_product_guards_v1`; kiểm `alembic current` và `alembic check`.
2. Chạy backend suite, frontend lint/build và kiểm syntax PlantUML từ commit phát hành; ghi exit code thay vì kế thừa số liệu cũ.
3. Chạy E2E v2 trên workspace sạch với 10 nguồn, kiểm nguồn/citation, faithfulness, chất lượng và độ trễ; điều tra mọi `validation.status=fail`.
4. Kiểm OAuth one-time exchange, upload duplicate/invalid, Study retry/broker outage, scene failure, malware scanner và phân quyền trên cấu hình production.

Chỉ khi các gate này có artifact mới mới nên cập nhật kết luận product readiness.
