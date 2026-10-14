# Cài đặt TheDocAI

## Yêu cầu

- Docker Desktop hoặc Docker Engine có Compose v2.
- Tối thiểu 8 GB RAM; OCR/ASR local và enrichment cần nhiều tài nguyên hơn.
- Một AI account/key được cấu hình qua trang Cấu hình AI sau khi đăng nhập, hoặc biến môi trường cho bootstrap.

## Khởi chạy bằng Docker

```powershell
cd C:\Users\THINKPAD\Documents\GitHub\doc-chat-ai
Copy-Item server\.env.example server\.env
docker compose up -d --build
docker compose exec backend alembic upgrade head
docker compose ps
```

`docker-compose.yml` mặc định `APP_ENV=dev` và có bind mount phục vụ phát triển. Không dùng cấu hình này làm bằng chứng production readiness. Ở `APP_ENV=prod`, backend từ chối khởi động nếu `MALWARE_SCAN_MODE` khác `required` hoặc không kết nối được ClamAV; cần triển khai scanner và cấu hình kết nối trước khi đổi môi trường.

Các service mặc định:

| Service | Container | URL/port host |
|---|---|---|
| Frontend | `thedocai-frontend` | `http://localhost:5173` |
| Backend | `thedocai-backend` | `http://localhost:8000` |
| Swagger | backend | `http://localhost:8000/docs` |
| PostgreSQL | `thedocai-postgres` | `5432` |
| Redis cache | `thedocai-redis` | `6380` |
| Redis broker/result | `thedocai-redis-broker` | internal only |
| Neo4j Browser | `thedocai-neo4j` | `http://localhost:7474` |
| MinIO API | `thedocai-minio` | `9000` |
| MinIO Console | `thedocai-minio` | `http://localhost:9001` |

Worker bắt buộc:

| Worker | Queue | Trách nhiệm |
|---|---|---|
| `thedocai-celery-ocr` | `ocr,convert` | Parse file, OCR và ASR/media extraction |
| `thedocai-celery-index` | `index,default` | Chunk, text embedding, native image/table embedding và pgvector indexes |
| `thedocai-celery-enrichment` | `enrichment` | Neo4j/knowledge graph enrichment |
| `thedocai-celery-study` | `study` | Durable learning transformations and artifact generation |
| `thedocai-celery-memori` | `memori` | Conversation fact extraction, approval enrichment and cache invalidation |

## Cấu hình tối thiểu

Không commit `server/.env`. Trước production cần thay đổi ít nhất:

```env
APP_ENV=prod
MALWARE_SCAN_MODE=required
CLAMAV_HOST=<reachable-clamav-host>
CLAMAV_PORT=3310
JWT_SECRET_KEY=<random-secret>
CREDENTIAL_ENCRYPTION_KEY=<separate-stable-random-secret>
# Chỉ dùng tạm khi xoay khóa; xóa sau khi mọi bản ghi đã migrate sang v3.
CREDENTIAL_ENCRYPTION_PREVIOUS_KEYS=<old-key-1,old-key-2>
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://...
CACHE_REDIS_URL=redis://...
CELERY_BROKER_URL=redis://...
CELERY_RESULT_BACKEND_URL=redis://...
MINIO_ENDPOINT=...
NEO4J_URI=...
NEO4J_USERNAME=...
NEO4J_PASSWORD=...
ENABLE_NATIVE_MULTIMODAL_RAG=true
MULTIMODAL_VISUAL_MODEL=clip-ViT-B-32
MULTIMODAL_STORAGE_DIMENSION=768
MULTIMODAL_MAX_IMAGE_BYTES=15728640
MULTIMODAL_VISION_MAX_IMAGES=3
```

Index worker tải CLIP vào Hugging Face cache trong lần index/truy vấn visual đầu
tiên. Giữ volume model cache khi recreate container. `MULTIMODAL_STORAGE_DIMENSION`
phải khớp migration (`768`); thay đổi giá trị này cần migration/reindex, không
chỉ sửa `.env`. Native table/image failure được ghi thành capability degraded;
text index hợp lệ vẫn phục vụ. Audio dùng ASR text có timestamp. Hệ thống không
nhận upload video; nguồn YouTube chỉ khai thác transcript.

API key Gemini, Groq và DeepSeek phải được từng người dùng cấu hình qua `/api/v1/apikeys`; key được mã hóa khi lưu. CloudCode account được quản lý qua `/api/v1/cloudcode`; OAuth access/refresh token được mã hóa AES-GCM `enc:v3` bằng `CREDENTIAL_ENCRYPTION_KEY`, ghi atomically và đặt quyền file `0600` trên Linux. Bản ghi v3 chứa `key_id` không bí mật để chọn đúng khóa. Khi xoay khóa, đặt khóa cũ tạm thời trong `CREDENTIAL_ENCRYPTION_PREVIOUS_KEYS`; bản ghi sẽ được mã hóa lại bằng khóa active khi được đọc/lưu. Có thể xoay `JWT_SECRET_KEY` độc lập sau khi credential v1 cũ đã migration. Không đặt API key nhà cung cấp AI trong `.env`; biến môi trường chỉ chứa bí mật hạ tầng như JWT, credential encryption, database, Redis, MinIO và Neo4j.

Hugging Face và Stability dùng key cá nhân cho tạo ảnh; Together AI đã được gỡ khỏi các provider hỗ trợ. Trang cấu hình dùng chung kết quả kiểm tra cho ô key và catalog. DeepSeek/Stability cần số dư để gọi; key xác thực thành công vẫn có thể hiện “Quota hoặc số dư không đủ”. Catalog chỉ tạo model từ nguồn account/API đang kết nối hoặc adapter ảnh đã cấu hình; chưa có nguồn thì không có row. Model được công bố nhưng hết quota/số dư vẫn hiện. Các mapping đời cũ/speculative đã bị xóa; lựa chọn cũ không tự chuyển sang model khác.

CloudCode dùng khóa liên process và read-modify-write theo từng nhóm trường, nên backend và Celery dùng chung storage không ghi đè counter, quota hoặc token của nhau. Mọi container backend/worker phải mount cùng `STORAGE_DIR` và nhận cùng bộ biến `CREDENTIAL_ENCRYPTION_*`.

## Kiểm tra sau khi chạy

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/health/ready
docker compose logs --tail 100 backend
docker compose logs --tail 100 celery-worker-ocr
docker compose logs --tail 100 celery-worker-index
docker compose logs --tail 100 celery-worker-agentic
docker compose logs --tail 100 celery-worker-enrichment
docker compose logs --tail 100 celery-worker-study
docker compose logs --tail 100 celery-worker-memori
```

Pass khi frontend mở được, backend healthy, migration ở head và sáu Celery worker đều kết nối đúng broker.

## Lệnh vận hành

```powershell
# Rebuild riêng backend/frontend
docker compose up -d --build backend frontend

# Restart worker
docker compose restart celery-worker-ocr celery-worker-index celery-worker-agentic celery-worker-enrichment celery-worker-study celery-worker-memori

# Theo dõi toàn bộ log
docker compose logs -f

# Chạy migration
docker compose exec backend alembic upgrade head

# Dừng nhưng giữ volume
docker compose down
```

Không dùng `docker compose down -v` trừ khi chủ động muốn xóa PostgreSQL, Redis, MinIO, Neo4j và model cache.

## Chạy frontend ngoài Docker

```powershell
cd frontend
npm install
npm run dev
```

Vite chạy mặc định tại `http://localhost:5173`.

## Chạy backend ngoài Docker

Backend local vẫn cần PostgreSQL, Redis, MinIO và Neo4j hoặc các cấu hình thay thế hợp lệ.

```powershell
cd server
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Dependency kiểm thử và đánh giá khoa học được tách khỏi runtime:

```powershell
pip install -r requirements-test.txt
pip install -r requirements-evaluation.txt
```

Mỗi Celery queue phải có worker riêng tương tự command trong `docker-compose.yml`.

## Production checklist

- Đổi toàn bộ secret/password mặc định.
- Không expose PostgreSQL, Redis, MinIO hoặc Neo4j ra Internet.
- Đặt reverse proxy TLS trước frontend/backend.
- Giới hạn CORS theo domain thực.
- Bật backup cho PostgreSQL, MinIO và Neo4j.
- Theo dõi hàng đợi, retry, dead task và dung lượng object storage.
- Chạy migration trước khi chuyển traffic sang backend mới.
