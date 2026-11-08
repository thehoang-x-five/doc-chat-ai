# Đặc tả API và Use Case TheDocAI

Khởi tạo ngày 26/10, tái sinh theo source/OpenAPI ngày **02/11/2026**. Đây là tài liệu kỹ thuật, không phải
chứng nhận mọi endpoint đã kiểm thử E2E hoặc nghiệm thu sản phẩm.

Contract Chat cập nhật **02/11/2026**: chỉ còn luồng kết hợp; request Stream,
Send và Edit không còn hai cờ mode nguồn cũ, gửi field đã bỏ nhận 422.
Use Case và schema được tái sinh theo thay đổi; không suy ra mọi luồng nghiệp vụ
đã được kiểm lại chỉ từ việc sinh tài liệu.

## Tệp dùng ngay

| Tài liệu | Nội dung |
|---|---|
| [Bảng API đầy đủ, Word](API_TABLES_FULL_VI.docx) | 238 thao tác / 203 URL; Method, URL, mô tả tiếng Việt, xác thực; chi tiết request, response, schema, nguồn và lỗi trích từ handler |
| [Bảng tra API, Markdown](API_TABLES_FULL_VI.md) | Bảng tổng quan có URL và mô tả; chi tiết trường nằm trong Word và snapshot |
| [Đặc tả Use Case, Word](USE_CASE_SPECIFICATIONS_VI.docx) | 54 UC, tác nhân, tiền điều kiện, kích hoạt, luồng chính, ngoại lệ, hậu điều kiện, quy tắc và API/source tương ứng; ma trận 16 loại Study và 13 hình theo miền |
| [Đặc tả Use Case, Markdown](USE_CASE_SPECIFICATIONS_VI.md) | Cùng nội dung nghiệp vụ để review và liên kết source |
| [13 sơ đồ Use Case](diagrams/README.md) | PNG chèn báo cáo, SVG/PDF vector và PlantUML; không thu nhỏ 54 UC vào một ảnh |
| [OpenAPI snapshot](openapi_snapshot.json) | Request/response và schema do server công bố tại thời điểm đối chiếu |
| [API inventory](api_inventory.json) | Method/path, handler/source/line, dependency và dữ liệu OpenAPI có thể xử lý bằng máy |
| [Manifest](specification_manifest.json) | Số lượng và SHA-256 đầu vào để phát hiện source thay đổi |

Word API dùng A4 ngang, Word Use Case dùng A4 dọc; bảng là bảng Word thật,
có lặp header khi sang trang, không phải ảnh chụp chữ. Cột URL giữ đường dẫn
đầy đủ; base URL mẫu là `http://localhost:8000`, không ghép thêm `/api/v1` lần nữa.
UC thường mô tả nhiều API cùng một mục tiêu nghiệp vụ, không phải một UC cho
mỗi HTTP method. Vai trò cụ thể nằm trong từng đặc tả, không suy chỉ từ hình.

## Phạm vi và giới hạn

- Duyệt cây `include_router` từ source và đối chiếu tập Method/URL với OpenAPI:
  không lấy nhầm router legacy đã ngừng mount hoặc bỏ sót route đang public.
- Tham số, body, required/type/constraint và response/schema lấy từ OpenAPI;
  phụ lục Word giữ toàn bộ reusable schema. `required` khác với cho phép `null`.
- Xác thực được truy theo dependency router/handler; ACL nghiệp vụ còn ở service.
  Lỗi literal trong handler không phải mọi lỗi có thể phát sinh ở middleware/service.
  GET ảnh đại diện trong nhóm admin là public có chủ đích cho thẻ ảnh trình duyệt;
  các thao tác quản trị và ghi ảnh vẫn kiểm ADMIN.
- SSE/HTML/redirect/download có thể được OpenAPI mô tả thiếu content-type/schema;
  không gán response JSON mặc định thành cam kết thực tế. Xem thêm
  [API Reference](../API_REFERENCE.md) cho event và contract có điều kiện.
- **Legacy OAuth `/api/v1/oauth/*`** còn mount, không có JWT dependency và dùng
  state cố định trong source. Được kiểm kê riêng, không khuyến nghị thay flow
  `/api/v1/cloudcode/oauth/*` và không được coi là đã harden.
- **Compatibility `/api/rag/*`** còn public; ingest còn placeholder, query gọi AI
  với contexts rỗng. Không trình bày chúng như pipeline multimodal RAG hoàn chỉnh.
- Feedback/pattern telemetry hiện có giới hạn RAM; không đưa
  [ERD mục tiêu](../uml/targets/README.md) vào như chức năng DB đang chạy.
- Không gọi business API, không tạo dữ liệu, không gọi model hoặc kiểm quota thật
  trong quá trình sinh bộ tài liệu này. Lịch sử nghiệm thu vẫn nằm tại
  [mục lục báo cáo nghiệm thu](../reports/README.md).
- Mã API đánh theo thứ tự snapshot; khi thêm route, thứ tự mã có thể đổi.
  Method + URL và handler mới là định danh để đối chiếu source.

## Tái sinh và kiểm tra

Chạy từ root repo. Cần môi trường phát triển có `python-docx`, Pillow, PyMuPDF,
Java và PlantUML; generator dùng cùng renderer offline của bộ hình báo cáo.
Không thêm dependency vào container phục vụ ứng dụng chỉ để xuất tài liệu.

```powershell
# Chỉ tải schema; không gọi endpoint nghiệp vụ.
python -B scripts/generate_api_usecase_docs.py --capture
# Sửa nội dung tiếng Việt/UC có review trước khi sinh lại.
python -B scripts/generate_api_usecase_docs.py
python -B scripts/generate_api_usecase_docs.py --check
python -B -m unittest discover -s scripts -p test_api_usecase_docs.py -v
python -B scripts/generate_codebase_inventory.py
python -B scripts/maintain_documentation.py --catalog --check
```

Nguồn biên tập: [mô tả API](api_titles_vi.json) và [Use Case](use_cases_vi.json).
Manifest giữ hash router, schema, service, queue và frontend; source thay đổi
phải review lại mô tả nghiệp vụ, không chỉ chạy generator để đổi timestamp.
Generator từ chối route drift, thiếu mô tả API hoặc API chưa được ánh xạ UC.

## Kiểm tra khi bàn giao 26/10/2026

- 16/16 test đặc tả đạt: route parity, quyền dependency kể cả ngoại lệ avatar
  public, API/UC coverage, 16 loại Study, schema, bảng Word, kích thước hình,
  pixel ảnh không trống, link source và manifest đầu vào/đầu ra.
- 13/13 test công cụ maintenance đạt; Ruff của generator/test mới đạt.
- Gate toàn repo **chưa đạt**: thiếu tệp nghiên cứu cũ
  `docs/research/52300082_52300065_52300038.pdf`, dẫn tới một link thiếu và một
  lỗi preservation. Không sửa manifest hoặc tạo PDF giả để che lỗi; tệp DOCX
  cùng tên hiện còn không tự thay thế được nội dung PDF gốc.
- Các kiểm tra này không gọi AI, không tạo học liệu, không sửa dữ liệu người dùng
  và không chứng minh Chat/Study đã qua một lượt E2E mới.
