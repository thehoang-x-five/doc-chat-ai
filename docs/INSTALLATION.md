# Cài đặt TheDocAI

## Frontend hiện hành

Từ 09/11, service Compose `frontend` build `fe/Dockerfile.production` và chạy
Nginx/bundle tĩnh tại cổng 5173. Thư mục `frontend/` đã xóa hoàn toàn;
`.env` và ví dụ đã chuyển nguyên trạng sang `fe/` theo yêu cầu chủ repo.
README cũ ở `fe/LEGACY_FRONTEND_RETIREMENT.md`, ignore rules đã có đủ trong
`fe/.gitignore`. Vite local nạp `.env`; Docker loại nó khỏi build context.
FE tĩnh không cần `node_modules` hoặc bind mount lúc chạy.
Chạy `cd fe`, `npm ci`, `npm run dev` để mở `http://127.0.0.1:5174`.
Vite proxy `/api` tới backend local 8000; không cần chép `.env`/key thật.
Docker tùy chọn dùng `docker-compose.fe.yml` cùng Compose gốc và profile
`workspace-fe`. Xem [README FE mới](../fe/README.md) để cấu hình proxy,
OAuth origin allowlist và chạy các kiểm tra. Không tự bỏ nonce/origin validation
hoặc restart backend đang phục vụ chỉ để mở giao diện mới.

## Yêu cầu

- Docker Desktop hoặc Docker Engine có Compose v2.
- Tối thiểu 8 GB RAM; OCR/ASR local và enrichment cần nhiều tài nguyên hơn.
- Một AI account/key được cấu hình qua trang Cấu hình AI sau khi đăng nhập, hoặc biến môi trường cho bootstrap.

## Khởi chạy bằng Docker

Tokenizer BPE `cl100k_base` và `o200k_base` được đóng gói tại
`server/config/tokenizers/` cùng license và SHA-256 upstream. Giữ thư mục này
khi đóng gói image; runtime seed cache chuẩn của tiktoken từ file đã kiểm hash,
không tải HTTP ngầm trong request hoặc constructor LightRAG. File thiếu/hỏng hoặc
cache không ghi được sẽ có lỗi rõ, không coi Graph đã sẵn sàng. Không cấu hình
`TIKTOKEN_CACHE_DIR`/`DATA_GYM_CACHE_DIR` thành chuỗi rỗng để vô hiệu hóa cache.

```powershell
cd C:\Users\THINKPAD\Documents\GitHub\doc-chat-ai
if (-not (Test-Path server\.env)) { Copy-Item server\.env.example server\.env }
docker compose up -d --build
docker compose exec backend alembic upgrade head
docker compose ps
```

Đăng nhập Google là tùy chọn, nhưng mỗi máy chạy Docker độc lập phải được cấu hình bằng OAuth client hợp lệ loại **Web application** trong Google Cloud. `server/.env.example` để trống `GOOGLE_CLIENT_ID` và `GOOGLE_CLIENT_SECRET`; người cài đặt điền hai giá trị thật vào `server/.env` trên chính máy đó. Với địa chỉ local, đăng ký chính xác `http://127.0.0.1:8000/api/v1/auth/google/callback` trong **Authorized redirect URIs**. Nếu màn hình consent còn ở chế độ Testing, thêm tài khoản đăng nhập vào danh sách test users.

Sau khi sửa `.env`, chạy `docker compose up -d --no-deps --force-recreate backend` để nạp lại biến môi trường. Thiếu ID/secret sẽ hiện thông báo cấu hình trên trang đăng nhập, không gửi người dùng tới trang lỗi `401 invalid_client` của Google. ID đã bị xóa hoặc không thuộc OAuth client đang dùng phải được thay bằng ID hợp lệ từ Google Cloud; ứng dụng không thể tự tạo client.

`docker-compose.yml` mặc định `APP_ENV=dev` và có bind mount phục vụ phát triển. Không dùng cấu hình này làm bằng chứng production readiness. Ở `APP_ENV=prod`, backend từ chối khởi động nếu `MALWARE_SCAN_MODE` khác `required` hoặc không kết nối được ClamAV; cần triển khai scanner và cấu hình kết nối trước khi đổi môi trường.

Frontend Docker mặc định không dùng Vite/polling/hot reload. Khi sửa UI, chạy
`docker compose up -d --build --no-deps frontend`; không restart API/worker.
Healthcheck là `/healthz`; `/api/health` kiểm backend qua proxy. Entry HTML
không cache; chỉ `/assets/` có hash được cache immutable. `fe/nginx.conf` giữ
API buffering tắt cho SSE, giới hạn request 100 MB; giới hạn nghiệp vụ backend
vẫn được thực thi riêng. Dev server ngoài Docker vẫn có hot reload tại 5174.

Email OTP cần SMTP thật trong `server/.env`: host, tài khoản, App Password hoặc
credential do nhà cung cấp cấp và From được phép gửi. Không dùng giá trị mẫu.
`SMTP_ENABLE_SSL=true` sử dụng STARTTLS ở cổng 587, TLS trực tiếp ở cổng 465;
`SMTP_TIMEOUT_SECONDS=15` giới hạn mỗi thao tác socket. Sửa `.env` cần recreate
backend như hướng dẫn phía trên, không chỉ restart. Kết nối/TLS thành công nhưng
bị ngắt ở bước login chưa chứng minh email gửi được; cần kiểm credential/chính
sách SMTP, sau đó gửi thử và xác nhận thư đến hộp thư. Không tắt TLS hoặc ghi
password/OTP vào báo cáo để chẩn đoán.

Các route đăng nhập/đăng ký/refresh và OTP cần Redis khả dụng để áp dụng giới
hạn theo IP/action; khi Redis lỗi, API trả 503 thay vì bỏ qua bảo vệ. Lỗi 429 có
`Retry-After`, cửa sổ tự hết hạn sau tối đa 60 giây. Không xóa bộ đếm dùng chung
để vượt giới hạn khi test. Nếu có reverse proxy, cấu hình trusted proxy đúng
phạm vi; không tin tùy ý `X-Forwarded-For` từ Internet.
Compose đặt `FORWARDED_ALLOW_IPS` rỗng theo mặc định, kể cả trên loopback.
Nếu thực sự có reverse proxy, khai báo danh sách IP cụ thể trong biến môi trường
shell hoặc `.env` ở gốc Compose, không dùng `*`. Sau khi đổi cần recreate riêng
backend. Image cũng dùng allowlist rỗng khi chạy ngoài Compose.

Nếu cache build lớp CPU/OCR đã mất, có thể phát hành lớp vá dependency nhỏ bằng
`server/Dockerfile.security-patch` trên image CPU **đã kiểm chứng và sao lưu**.
Truyền `--build-arg BASE_IMAGE=<tag-sao-luu>` và lưu digest thực tế của image đó;
helper không có base mặc định. Nó cài `requirements-extra.txt`, bắt buộc
`pip check` và kiểm CPU Torch, không thay thế build đầy đủ bằng `Dockerfile`
khi cài mới. Kiểm image mới bằng tag riêng trước khi chuyển image chung của
backend/Celery; giữ image cũ để rollback. Không `pip install` vào container đang phục vụ.

Lớp vá tương thích 26/10 dùng FastAPI `0.162.0`, Starlette `1.7.0`, Docling
`2.142.1` và Torch `2.13.0+cpu`. Chạy `pip check` và regression trên container
thử trước khi phát hành. `scripts/deploy_verified_security_candidate.py` kiểm
receipt/source, job/Agent/worker đang rảnh, dependency và health rồi mới đổi
image chung. Nó không in env/credential hoặc xóa volume. Cảnh báo Python còn
ở Pillow/filelock/GPTCache/python-jose/ecdsa; giới hạn Python 3.10 và Surya cũ
chưa cho phép nâng tất cả lên bản vá mới một cách tương thích. Không bỏ qua
resolver bằng `--no-deps`, hạ policy audit hoặc gọi đây là scan sạch.
App Password Gmail được hiển thị thành bốn nhóm để dễ đọc; nhập liền 16 ký tự.
Client chỉ bỏ dấu cách khi giá trị khớp đúng định dạng nhóm của Gmail; không tự
thay đổi mật khẩu của nhà cung cấp SMTP khác. Xem
[hướng dẫn cấu hình Gmail](https://learn.microsoft.com/en-us/exchange/mailbox-migration/migrating-imap-mailboxes/prepare-gmail-or-g-suite-accounts).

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

Provider runtime hiện tại: OpenRouter dùng key cá nhân trên trang Cấu hình AI cho chat text `openrouter/free` (chỉ route miễn phí được công bố sau khi API xác nhận). Hugging Face SDXL không còn là provider tạo ảnh; tạo ảnh dùng CloudCode, Cloudflare FLUX, Pollinations nếu cấu hình hoặc Stability. Các hướng dẫn Hugging Face phía dưới thuộc cấu hình cũ và không áp dụng cho bản hiện tại.

Không commit `server/.env`. Trước production cần thay đổi ít nhất:

Theo yêu cầu của chủ repo ngày 25/10, `server/.env` và FE `.env` được theo
dõi Git; ngày 09/11 chủ repo yêu cầu chuyển `frontend/.env` sang `fe/.env`.
Không tự thêm ignore, bỏ theo dõi hoặc sửa nội dung trong quá trình chuyển.
Kiểm tra secret trước khi commit/push; `.env.example` dùng để hướng dẫn cấu hình.
Bỏ theo dõi file không xóa secret khỏi lịch sử
Git hoặc remote cũ. Nếu từng chia sẻ secret thật, phải xoay credential liên quan
và đánh giá lịch sử/bản sao; không tự viết lại lịch sử repo đang làm chung.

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

API key Gemini, Groq và Cloudflare Workers AI phải được từng người dùng cấu hình qua `/api/v1/apikeys`; key được mã hóa khi lưu. CloudCode account được quản lý qua `/api/v1/cloudcode`; OAuth access/refresh token được mã hóa AES-GCM `enc:v3` bằng `CREDENTIAL_ENCRYPTION_KEY`, ghi atomically và đặt quyền file `0600` trên Linux. Bản ghi v3 chứa `key_id` không bí mật để chọn đúng khóa. Khi xoay khóa, đặt khóa cũ tạm thời trong `CREDENTIAL_ENCRYPTION_PREVIOUS_KEYS`; bản ghi sẽ được mã hóa lại bằng khóa active khi được đọc/lưu. Có thể xoay `JWT_SECRET_KEY` độc lập sau khi credential v1 cũ đã migration. Không đặt API key nhà cung cấp AI trong `.env`; biến môi trường chỉ chứa bí mật hạ tầng như JWT, credential encryption, database, Redis, MinIO và Neo4j.

Stability dùng key cá nhân cho tạo ảnh; OpenRouter dùng key cá nhân cho chat text. Hugging Face image, Together AI và DeepSeek đã được gỡ khỏi các provider hỗ trợ. Trang cấu hình dùng chung kết quả kiểm tra cho ô key và catalog. Stability cần số dư để gọi; key xác thực thành công vẫn có thể hiện “Quota hoặc số dư không đủ”. Catalog chỉ tạo model từ nguồn account/API đang kết nối hoặc adapter ảnh đã cấu hình; chưa có nguồn thì không có row. Model được công bố nhưng hết quota/số dư vẫn hiện. Các mapping đời cũ/speculative đã bị xóa; lựa chọn cũ không tự chuyển sang model khác.

Cloudflare Workers AI: tại Cấu hình AI, thêm Cloudflare, nhập **Account ID**
(32 ký tự hexadecimal) và **API token** có quyền Workers AI trên account đó.
Lấy Account ID từ dashboard Cloudflare và tạo token theo
[hướng dẫn Workers AI REST](https://developers.cloudflare.com/workers-ai/get-started/rest-api/).
Giao diện dùng chung 5 trạng thái cho mọi provider: **Sẵn sàng**, **Chưa cấu hình**,
**Hết quota/số dư**, **Không khả dụng**, **Chưa xác minh**. Sẵn sàng chỉ nghĩa là
đủ điều kiện để thử gọi; mã lỗi chi tiết vẫn nằm trong API/log, không có badge
quyền gọi riêng cho CloudCode.

Token được mã hóa theo user, không đặt trong `.env`. Các token luân phiên phải
thuộc cùng Account ID; đổi account sẽ thay bộ token cũ. Runtime đọc token và
Account ID nguyên tử từ cùng bản ghi để không ghép credential giữa hai account.
`CLOUDFLARE_MODEL`
mặc định `@cf/qwen/qwen3-30b-a3b-fp8`, cấu hình trong `.env.example`.
Llama 3.3 70B đã bị gỡ; catalog nhận Qwen3 30B A3B, GPT-OSS 20B, GLM-4.7 Flash,
FLUX.1 Schnell, FLUX.2 Klein 4B và Llama 3.1 8B fallback khi API công bố đúng ID.
`CLOUDFLARE_REASONING_EFFORT=medium` cấu hình GPT-OSS (`low|medium|high`).
Kiểm tra model list không chứng minh còn daily allocation hoặc được phép sinh
nội dung; cần smoke generation riêng sau khi cấu hình. Không coi Workers AI
là dịch vụ miễn phí không giới hạn. Adapter chat chỉ nhận text; ảnh được xử lý
bởi adapter FLUX riêng. Schnell nhận JSON, xuất ảnh vuông; Klein nhận multipart,
hỗ trợ các tỷ lệ ảnh và một ảnh tham chiếu. Ảnh tham chiếu được kiểm tra và thu
nhỏ dưới 512x512 trước khi gửi. Chọn Klein trong Chat Image mode + đính kèm ảnh
để gửi reference thật; Auto Chat/CloudCode giữ nhánh phân tích ảnh cũ. Hạn mức
Workers AI là chung theo account, không riêng từng model.

Adapter ảnh cũng kiểm tra model được upstream cung cấp. Stability SD 1.6 đã bị bỏ; dùng `STABILITY_IMAGE_MODEL=stable-diffusion-xl-1024-v1-0`. OpenRouter Free dùng key cá nhân; `/key` phải hợp lệ và `/models` phải công bố `openrouter/free` với giá text bằng 0. Các kiểm tra model/engine chỉ gửi GET, không tạo ảnh tính phí.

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
cd fe
npm ci
npm run dev
```

Vite chạy mặc định tại `http://127.0.0.1:5174`; không chiếm cổng bản tĩnh 5173.

## Chạy backend ngoài Docker

Backend local vẫn cần PostgreSQL, Redis, MinIO và Neo4j hoặc các cấu hình thay thế hợp lệ.

```powershell
cd server
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-extra.txt
alembic upgrade head
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Dependency kiểm thử và đánh giá khoa học được tách khỏi runtime:

```powershell
pip install -r requirements-test.txt
pip install -r requirements-evaluation.txt
```

Mỗi Celery queue phải có worker riêng tương tự command trong `docker-compose.yml`.

Xuất Podcast/MP4 cần `edge-tts>=7.3.1,<8.0.0` trong image của worker Study
(handshake Sec-MS-GEC v2). Sau khi cập nhật requirements-extra phải build image
và recreate worker; chỉ restart source không cập nhật thư viện đã cài.
Lỗi HTTP 403 của TTS vẫn là lỗi export, không được lưu như media hoàn chỉnh.
Video lesson còn cần Tesseract với `eng+vie`, FFmpeg và ffprobe trong worker Study.
Explainer renderer cần font Unicode DejaVu Sans hoặc Liberation Sans; image đang
chạy đã có DejaVu. Thiếu font thì báo lỗi, không dùng bitmap font làm hỏng dấu VI.
Lớp ảnh AI qua OCR trước khi ghép chữ nguồn; MP4 được đo cả hình/tiếng sau encode
trước khi publish. Sau thay source explainer, restart backend và worker Study,
không cần rebuild nếu các dependency/font trên đã có.
Sau cập nhật media policy 21/10/2026, restart backend và worker Study; MP4 cache
policy cũ cần tạo lại ảnh nếu chưa qua chốt mới rồi export, không được sửa metadata
policy để biến file cũ thành kết quả đạt.

## Production checklist

### Dọn file sinh tự động

Lượt dọn 26/10/2026 chỉ xóa cache bị Git bỏ qua: `__pycache__`, `.pytest_cache`,
`.ruff_cache`, TypeScript build-info và `.deepeval` rỗng. Transcript thử cũ
`recent-video-text.json` ở root không phải JSON/config và không được source dùng
nên đã bỏ. Office lock file đang mở được giữ nguyên; ignore bổ sung chỉ ngăn
lock file mới vào Git, không tự untrack file cũ. Frontend Docker context không
chép build-info hoặc cache test/lint.

Không dùng `git clean -xfd` hoặc Docker volume prune để dọn dự án. Giữ `.env`,
API key/account, database/FAISS index, storage, raw dataset, log và mọi receipt
thành công/thất bại ở `server/evaluation/results/`. `node_modules`, môi trường
Python, model cache và bản build hiện có cũng không bị xóa trong lượt này.
Cache có thể tự xuất hiện lại khi chạy ứng dụng/test; đây không phải lỗi.

Rà source FE/BE tiếp theo ngày 26/10 loại năm file frontend không còn được entry,
route hoặc test dùng: `CitationNote`, hook `useCitations`, `TokenUsageDisplay`,
`components/common/Card` và barrel `components/memori/index.ts`. Chat hiện dùng
`CollapsibleCitations`/metadata thực; các thành phần Memori được import trực tiếp.
Backend bỏ ba utility không có caller: `app/utils/files.py`, `text.py` và
`rag_logger.py`; file validation/cleaning/logging hiện hành ở các module chuyên
trách vẫn giữ nguyên. Đã kiểm cả lazy registry, script và test, không chỉ đếm
absolute import. Các UI primitive dùng chung, Surya legacy, task Celery và utility
được test/script dùng không bị xóa hàng loạt. Chỉ dọn unused import rõ ràng,
không gỡ dependency hoặc bật/tắt tính năng trong lượt này.

Đây là cleanup source/bind mount, không phải rebuild image đã phát hành; bản
image bất biến cũ có thể vẫn chứa file cũ. Khi phát hành image tiếp theo phải
kiểm nội dung image như quy trình deployment bên trên.

Sau source cleanup: FE TypeScript/lint/build và bốn file test (43 case) đạt.
Backend chạy toàn suite trong container dùng DB acceptance/Redis14 riêng:
**1735 passed, 2 skipped, 1 FAISS/NumPy warning**, 505,50 giây; source hash trước/
sau đều `8677734d82392c19784590a34ad224c2104c4253451f72676814803f61a4f705`.
Receipt: `server/evaluation/results/final_verification_campaign/20261026_source_cleanup_v1/`.
Hai skip là thiếu `word2number` evaluation và export podcast live chưa opt-in,
không phải thiếu FFmpeg. Đây là regression với provider doubles, không phải
live Chat/Study/benchmark mới hoặc thêm mã PASS vào ledger nghiệm thu.

Đối chiếu tài liệu/kiểm liên kết trên host (cần `markdown-it-py`, dependency dev
của công cụ xuất báo cáo; không cài vào service đang phục vụ):

```powershell
python scripts/generate_codebase_inventory.py
python scripts/test_documentation_maintenance.py
python scripts/maintain_documentation.py --catalog --check
```

Lệnh này không gọi AI, không chạy lại toàn backend và không nâng mã nghiệm thu.
Checklist/receipt hiện hành ở `docs/reports/acceptance/`; xem
[trạng thái tài liệu](DOCUMENTATION_STATUS.md) để phân biệt source với evidence.

- Đổi toàn bộ secret/password mặc định.
- Không expose PostgreSQL, Redis, MinIO hoặc Neo4j ra Internet.
- Đặt reverse proxy TLS trước frontend/backend.
- Giới hạn CORS theo domain thực.
- Bật backup cho PostgreSQL, MinIO và Neo4j.
- Theo dõi hàng đợi, retry, dead task và dung lượng object storage.
- Chạy migration trước khi chuyển traffic sang backend mới.
