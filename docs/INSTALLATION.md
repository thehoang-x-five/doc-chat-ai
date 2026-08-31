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

Các service mặc định:

| Service | Container | URL/port host |
|---|---|---|
| Frontend | `thedocai-frontend` | `http://localhost:5173` |
| Backend | `thedocai-backend` | `http://localhost:8000` |
| Swagger | backend | `http://localhost:8000/docs` |
| PostgreSQL | `thedocai-postgres` | `5432` |
| Redis | `thedocai-redis` | `6380` |
| Neo4j Browser | `thedocai-neo4j` | `http://localhost:7474` |
| MinIO API | `thedocai-minio` | `9000` |
| MinIO Console | `thedocai-minio` | `http://localhost:9001` |

Worker bắt buộc:

| Worker | Queue | Trách nhiệm |
|---|---|---|
| `thedocai-celery-ocr` | `ocr,convert` | Parse file, OCR và ASR/media extraction |
| `thedocai-celery-index` | `index,default` | Chunk, embedding và pgvector index |
| `thedocai-celery-enrichment` | `enrichment` | Neo4j/knowledge graph enrichment |

## Cấu hình tối thiểu

Không commit `server/.env`. Trước production cần thay đổi ít nhất:

```env
APP_ENV=prod
JWT_SECRET_KEY=<random-secret>
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://...
MINIO_ENDPOINT=...
NEO4J_URI=...
NEO4J_USERNAME=...
NEO4J_PASSWORD=...
```

API key Gemini, Groq và DeepSeek phải được từng người dùng cấu hình qua `/api/v1/apikeys`; key được mã hóa khi lưu. CloudCode account được quản lý qua `/api/v1/cloudcode`. Không đặt API key nhà cung cấp AI trong `.env`; biến môi trường chỉ chứa bí mật hạ tầng như JWT, database, Redis, MinIO và Neo4j.

## Kiểm tra sau khi chạy

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
Invoke-RestMethod http://localhost:8000/api/v1/health/ready
docker compose logs --tail 100 backend
docker compose logs --tail 100 celery-worker-ocr
docker compose logs --tail 100 celery-worker-index
docker compose logs --tail 100 celery-worker-enrichment
```

Pass khi frontend mở được, backend healthy, migration ở head và ba Celery worker đều kết nối Redis.

## Lệnh vận hành

```powershell
# Rebuild riêng backend/frontend
docker compose up -d --build backend frontend

# Restart worker
docker compose restart celery-worker-ocr celery-worker-index celery-worker-enrichment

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

Mỗi Celery queue phải có worker riêng tương tự command trong `docker-compose.yml`.

## Production checklist

- Đổi toàn bộ secret/password mặc định.
- Không expose PostgreSQL, Redis, MinIO hoặc Neo4j ra Internet.
- Đặt reverse proxy TLS trước frontend/backend.
- Giới hạn CORS theo domain thực.
- Bật backup cho PostgreSQL, MinIO và Neo4j.
- Theo dõi hàng đợi, retry, dead task và dung lượng object storage.
- Chạy migration trước khi chuyển traffic sang backend mới.
