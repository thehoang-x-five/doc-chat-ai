# Cài Đặt TheDocAI

## Yêu Cầu

- Docker Desktop hoặc Docker Engine với Compose v2.
- Đủ dung lượng cho image và model OCR/ASR; khuyến nghị máy demo có 16 GB RAM.
- Kết nối AI hợp lệ và kết nối mạng cho provider được chọn.
- Node không bắt buộc trên host khi chạy giao diện bằng Docker.

## Khởi Tạo

Từ root repository, tạo cấu hình nếu chưa có:

```powershell
if (-not (Test-Path server/.env)) {
    Copy-Item server/.env.example server/.env
}
```

Điền cấu hình phù hợp trên máy chạy. Không ghi đè file đã có; không đưa key,
token, mật khẩu hoặc database cá nhân vào source chia sẻ.

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose exec backend alembic upgrade head
docker compose ps
```

Lệnh migration thay đổi schema; sao lưu dữ liệu trước khi nâng phiên bản trên
một hệ thống đã có người dùng. Không dùng thao tác reset DB để thay migration.

| Thành phần | Địa chỉ |
| --- | --- |
| Ứng dụng | <http://127.0.0.1:5173> |
| Swagger | <http://127.0.0.1:8000/docs> |
| Frontend health | <http://127.0.0.1:5173/healthz> |
| Backend health | <http://127.0.0.1:8000/api/health> |

Đăng ký/đăng nhập, cấu hình kết nối AI trong Cài đặt, tạo workspace và upload
học liệu. Chờ nguồn xử lý xong trước khi kiểm tra truy hồi.

## Các Dịch Vụ

Compose có frontend Nginx, backend FastAPI, sáu worker Celery, PostgreSQL với
pgvector, Redis cache, Redis broker, Neo4j và MinIO.

| Worker | Công việc |
| --- | --- |
| `celery-worker-ocr` | OCR và chuyển đổi/chuẩn hóa |
| `celery-worker-index` | Chỉ mục và công việc mặc định |
| `celery-worker-enrichment` | Làm giàu nguồn |
| `celery-worker-agentic` | Công việc Agent và continuation đủ điều kiện |
| `celery-worker-study` | Tác vụ học liệu |
| `celery-worker-memori` | Xử lý bộ nhớ |

Worker không tương ứng một-một với từng Agent trong nhóm. Số tác nhân logic
và số task đồng thời được ràng buộc bởi cấu hình nhóm và ngân sách runtime.

## Frontend

Bản Docker dùng `fe/Dockerfile.production`: Node build bundle, Nginx phục vụ
tại cổng 5173. Khi chỉ cập nhật giao diện:

```powershell
docker compose up -d --build --no-deps frontend
```

Không chạy npm trong Nginx đang phục vụ. Phát triển host dùng `cd fe`,
`npm ci`, `npm run dev` tại cổng 5174; xem [hướng dẫn FE](../fe/README.md).

## Kết Nối Và Bảo Mật

- AI: cấu hình tài khoản/key theo quyền trong ứng dụng; không đặt secret vào
  biến `VITE_*` vì đó là cấu hình public của browser.
- Google OAuth là tùy chọn. Cần client Web hợp lệ, callback đúng backend và
  allowlist origin tương ứng; không bỏ kiểm nonce/origin để xử lý lỗi.
- Khi thêm CloudCode qua frontend Docker, proxy phải giữ nguyên `Host` kèm
  cổng công khai (`proxy_set_header Host $http_host`). Với cổng mặc định,
  callback có địa chỉ `http://127.0.0.1:5173/api/v1/cloudcode/oauth/browser-callback`;
  không bỏ `:5173` hoặc chuyển về cổng ngẫu nhiên trong container. Sau khi
  sửa cấu hình, đóng cửa sổ OAuth cũ và bắt đầu kết nối mới trong ứng dụng.
- Email OTP cần SMTP thật, TLS và địa chỉ From được phép gửi. Kết nối socket
  thành công chưa chứng minh email đã đến hộp thư.
- Sửa biến môi trường của container cần recreate dịch vụ liên quan sau khi
  kiểm không có công việc đang chạy, không chỉ restart để mong nạp giá trị mới.
- Compose mặc định là cấu hình local/dev có source mount, không phải triển
  khai production hoàn chỉnh. Production cần cấu hình riêng cho secret, TLS,
  public ports, backup, malware scanner và quan sát vận hành.

## Dữ Liệu Và Sao Lưu

Giữ database/volume, object storage và dữ liệu trong `server/storage`.
File khóa mã hóa và các tài khoản AI là tài nguyên thật, không phải cache rác.
`server/sqlite.db` và `faiss.index` có thể thuộc semantic cache đang dùng.

Hai tokenizer chuẩn trong `server/config/tokenizers` phải được đóng gói cùng
backend. Loader kiểm SHA-256 và seed cache offline; không tải ngầm trong request.

```powershell
docker compose logs --tail 100 backend
docker compose logs --tail 100 celery-worker-agentic
```

`docker compose down` dừng stack. Không thêm `-v` nếu cần giữ volume.
Không prune image hoặc xóa storage khi chưa xác định tài nguyên cần giữ.

## Kiểm Tra

Frontend dùng `npm run typecheck`, `npm run lint`, `npm run build` sau
`npm ci`. Healthcheck chỉ xác nhận khả năng phục vụ, không kiểm chất lượng AI.
Các bài hồi quy được thực hiện trên môi trường dữ liệu cô lập; dùng
[hồ sơ nghiệm thu](reports/acceptance/README.md) để đọc đúng phạm vi.
