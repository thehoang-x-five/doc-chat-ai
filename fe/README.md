# TheDocAI Frontend

Giao diện web của TheDocAI, tổ chức theo workspace cho Chat, Agent riêng, nhóm
Agent, học liệu, Sổ tay và học tập. Ứng dụng dùng React, TypeScript và Vite;
bản Docker phục vụ bundle tĩnh bằng Nginx.

## Chức Năng

| Khu vực | Vai trò |
| --- | --- |
| Chat | Hội thoại, chọn nguồn/model, phản hồi streaming, trích dẫn và điều khiển lượt |
| Agent | Danh sách tác nhân, cấu hình, kỹ năng, học liệu, bộ nhớ và trò chuyện |
| Nhóm Agent | Hội thoại nhóm, hồ sơ chung và theo dõi phân công/kết quả nhiệm vụ |
| Học liệu | Tải nguồn, tổ chức nhãn, theo dõi xử lý và mở tài liệu/đoạn trích |
| Sổ tay | Soạn ghi chú, quản lý trang và trao đổi với trợ lý theo trang/đoạn chọn |
| Học tập | Tác vụ học liệu, luyện tập, tiến độ và xem hành trình đã lưu |
| Cài đặt | Tài khoản, workspace, giao diện và kết nối AI theo quyền |

Giao diện chỉ hiển thị dữ liệu người dùng được phép truy cập. Quyền thao tác,
chấm điểm, trạng thái nhiệm vụ và lưu kết quả do backend quyết định.

## Chạy Bằng Docker

Từ thư mục gốc dự án:

```powershell
docker compose up -d --build frontend
```

Mở <http://127.0.0.1:5173>. Backend và các dịch vụ phụ thuộc cần được cấu hình
theo [hướng dẫn dự án](../README.md).

Khi backend đã hoạt động và chỉ cần cập nhật giao diện:

```powershell
docker compose up -d --build --no-deps frontend
```

`Dockerfile.production` dùng Node 22 để build và Nginx để phục vụ. Không cần
`node_modules` hoặc `dist` trên máy host khi chạy bản Docker. Thay đổi mã giao
diện cần build lại frontend; container Nginx không chạy Vite hot reload.

## Phát Triển Local

Dùng Node 22.12 trở lên trong nhánh 22 và npm. Từ thư mục gốc:

```powershell
cd fe
npm ci
npm run dev
```

Vite mở tại <http://127.0.0.1:5174>, dùng `strictPort`. Khi cổng bận, chọn một
cổng khác bằng `npm run dev -- --port 5175`.

| Cấu hình | Ý nghĩa |
| --- | --- |
| `THEDOCAI_API_TARGET` | Đích proxy của Vite cho `/api` và `/health`; mặc định `http://127.0.0.1:8000` |
| `VITE_API_BASE_URL` | Base URL API phía trình duyệt khi cần cấu hình khác origin |

Ví dụ đổi đích backend:

```powershell
$env:THEDOCAI_API_TARGET = 'http://127.0.0.1:8000'
npm run dev
```

Biến `VITE_*` được đưa vào mã trình duyệt, không dùng để giữ API key hoặc
secret. OAuth và CORS cần allowlist đúng origin; không bỏ kiểm nonce để xử lý
lỗi đăng nhập.

## Lệnh Phát Triển

Chạy trong `fe/` sau `npm ci`:

| Lệnh | Chức năng |
| --- | --- |
| `npm run dev` | Dev server với hot reload |
| `npm run typecheck` | Kiểm kiểu cho ứng dụng và cấu hình |
| `npm run lint` | Kiểm quy tắc ESLint |
| `npm run build` | Tạo bundle tại `dist/` |
| `npm run build:dev` | Build với mode development |
| `npm run preview` | Xem bundle đã build, không thay backend hoặc Nginx triển khai |

Kiểm kiểu, lint và build không thay thế kiểm thử nghiệp vụ hay đánh giá chất
lượng câu trả lời AI. Phạm vi nghiệm thu nằm trong
[kế hoạch kiểm chứng](../docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).

## Cấu Trúc

```text
fe/
  public/                 Tài nguyên tĩnh
  src/
    components/           Thành phần UI theo miền và UI dùng chung
    hooks/                Hook giao diện
    lib/                  API client, điều khiển lượt và tiện ích nghiệp vụ
    pages/                Trang phụ trợ
    routes/               Màn hình ứng dụng
    stores/               State dùng chung
    types/                Kiểu dữ liệu
    utils/                Tiện ích
    App.tsx               Router và khung ứng dụng
    index.css             Token và style nền
    workspace.css         Bố cục workspace
  Dockerfile.production   Build frontend và đóng gói Nginx
  nginx.conf              SPA fallback, proxy API/SSE và cache
  vite.config.ts          Dev proxy và cấu hình build
```

## API Và Streaming

Nginx chuyển `/api/` tới backend và tắt buffering/cache cho luồng API.
`/healthz` kiểm frontend; `/api/health` kiểm backend qua proxy.
HTML entry không cache, tài nguyên build có hash được cache dài hạn.

Các bề mặt Chat chia sẻ admission và điều khiển Send/Edit/Stop. Callback bị
ràng buộc theo tài khoản, workspace, phòng và lượt để tránh ghi kết quả sang
phiên khác. Reconnect lấy trạng thái/event đã lưu, không tự gửi lại yêu cầu AI.

## Tài Liệu

- [Tổng quan dự án](../README.md)
- [Kiến trúc bốn bề mặt AI](../docs/uml/surfaces/README.md)
- [API](../docs/API_REFERENCE.md)
- [Demo](../docs/demo/README.md)
