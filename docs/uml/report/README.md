# Hình Chèn Báo Cáo

**Contract Chat 02/11/2026:** bộ hình hiện hành chỉ mô tả luồng kết hợp;
hình 02/08/16/17 và flow canonical liên quan đã được tái sinh sau khi bỏ hai
chế độ nguồn riêng. Đây là cập nhật sơ đồ, không phải nghiệm thu runtime toàn hệ thống.

## Mở bộ hình

- [Thư viện xem trước](index.html): mở trực tiếp trong trình duyệt, không cần server.
- [PDF khổ A4](report_figures.pdf): một hình mỗi trang, tự chọn ngang/dọc.
- [Word tiếng Việt đã chèn hình](report_figures_vi.docx): dùng để đưa vào báo cáo của nhóm.
- [Một ảnh ERD toàn bộ](posters/erd_all_tables.png): 57 bảng, mọi cột và 105 FK;
  khoảng 8.427 x 7.121 px, không cắt thành nhiều ảnh.
- [Rà soát các loại sơ đồ](DIAGRAM_TYPES.md): tám nhóm góc nhìn, giới hạn còn lại.
- [ERD mục tiêu cho bốn bảng telemetry chưa dùng](../targets/README.md): thiết kế
  tham khảo triển khai riêng, không phải phần đã có trong runtime hiện tại.
- [Ma trận phạm vi và source](coverage.md): từng hình đối chiếu flow nào, file
  nào và thể hiện những phần nào; không coi đây là chứng nhận bao phủ mọi nhánh.
- [PNG 300 dpi](figures/): ảnh chèn Word/PowerPoint; không dùng PNG preview cũ
  3800 px của cả flow để ép xuống một trang.

## Ba mức chi tiết

| Loại | Khi dùng | Giữ/không giữ |
|---|---|---|
| `report_*.png` | 28 hình tiếng Việt cho cả 10 miền và các góc nhìn bổ sung | Giữ bước chính, thành phần và ranh giới; nhánh chi tiết còn lại tra flow gốc, không phải mọi early return |
| `plate_*.png` | ERD chia theo miền, tối đa ba bảng/plate | Giữ mọi PK/FK và hai cột nghiệp vụ mỗi bảng; cột khác/quan hệ liên miền tra dictionary/full ERD |
| `svg/*.svg`, `pdf/*.pdf` | Đọc đầy đủ, phụ lục điện tử, zoom hoặc in poster | Toàn bộ flow canonical, hoặc toàn bộ cột/105 FK của ERD; không ép giới hạn 3800 px |

Một flow Chat tự nhiên khoảng **12.955 x 29.935** đơn vị SVG không thể vừa giữ
mọi chữ, vừa in rõ trên một trang A4. Tăng dpi chỉ chống vỡ nét, không làm chữ
to hơn khi vẫn ép toàn flow vào một trang. Dùng hình theo miền ở phần chính,
dẫn SVG/PDF đầy đủ ở phụ lục. Nếu cần in từng chi tiết, dùng chia ô bên dưới;
đường nối qua biên ô phải đọc cùng trang kế tiếp và bản toàn cảnh.

## Nội dung được bổ sung

- 10 flow gốc giữ nguyên nội dung; bộ xuất bỏ riêng lệnh `scale` trong bản tạm.
- 28 hình tiếng Việt có source tại `../report_sources/`, không phải runtime
  flow mới. Khi behavior đổi, cập nhật flow canonical trước rồi phép chiếu tương ứng.
- Bộ mặc định có 50 hình A4: 28 hình theo miền / góc nhìn và 22 plate ERD. Mười flow
  canonical, các miền ERD và ERD toàn bộ có thêm bản vector riêng, tổng 71 sơ đồ.
- Đã tách rõ Send/Edit, các mode Chat, kế hoạch P3, Critic / partial answer,
  recovery / approval, nạp nguồn / index / Graph, sinh Study / luyện tập / media,
  Auto / catalog, memory, identity, operations và các lớp dịch vụ.
- Bổ sung use case, deployment theo Compose, sequence Chat/upload, state của
  Document/Agent/Study và class diagram lõi Agent. Không tạo kế thừa hoặc hạ tầng giả.
- Tiêu đề, bước, điều kiện và chú giải của bộ trình bày dùng tiếng Việt. Tên
  bảng/cột/hàm/endpoint/model giữ nguyên theo code. Mười flow kỹ thuật tham chiếu
  vẫn giữ nguyên ngôn ngữ gốc, không giả vờ đã dịch toàn bộ từng ghi chú của chúng.
- ERD sinh từ `server/app/db/models.py`: **57 bảng, 105 constraint FK**.
  [Từ điển schema](schema_dictionary.md) giữ mọi cột, nullable, PK, unique key và
  FK; [schema.json](schema.json) giữ metadata có cấu trúc.
- Các quan hệ mới được thể hiện: version/chunk, graph mapping/publication fence,
  Agent request/response, approval/execution job, learner/observation/goals/
  recommendation và fact-graph provenance.
- Không vẽ ID trong JSON/ARRAY thành SQL FK. CloudCode/key file, Redis, Neo4j và
  MinIO không được tự biến thành bảng SQL. Đây là ORM, không phải live DB audit.

## Cách chèn

1. Word hỗ trợ SVG: chọn `svg/plate_...svg` hoặc `svg/report_...svg` để nét ở
   mọi mức zoom. Với Word cũ hoặc xuất PDF không giữ SVG, dùng PNG 300 dpi.
2. Giữ tỷ lệ ảnh. Hình ngang dùng section A4 landscape, hình dọc dùng portrait.
   PDF/Word trong bộ đã chọn orientation tương ứng.
3. Không giảm hình xuống nửa chiều rộng trang mà vẫn kỳ vọng chữ giữ kích thước.
   Bộ xuất chặn hình report có chữ nhỏ nhất dưới 8 pt tại A4; chữ nghiệp vụ thường lớn hơn.
4. Sơ đồ gốc dài dùng liên kết phụ lục, không chèn poster đầy đủ vào một trang.

## Sinh lại

Nếu Word đang giữ khóa file cũ, exporter ghi bản tiếng Việt riêng thay vì đóng
ứng dụng hoặc sửa file đang mở. Khi bản tiếng Việt cũng bị khóa, tên có hash được
ghi trong manifest và liên kết chính xác tại thư viện. `report_figures.docx`
cũ không phải bản tiếng Việt hiện hành, được giữ để không ảnh hưởng phiên đang mở.

Development tools đã có trên máy kiểm: Java + PlantUML, SQLAlchemy/pgvector,
PyMuPDF, Pillow và python-docx. Không thêm dependency vào image runtime.
Không import app settings, đọc secret hoặc kết nối DB khi sinh ERD.

```powershell
python -B scripts/test_report_diagrams.py
python -B scripts/render_report_diagrams.py --reuse
python -B scripts/render_report_diagrams.py --check
python -B scripts/generate_codebase_inventory.py
python -B scripts/maintain_documentation.py --catalog --check
```

Nếu không tự tìm được tool:

```powershell
python -B scripts/render_report_diagrams.py --java 'C:/path/to/java.exe' --jar 'C:/path/to/plantuml.jar'
```

`--reuse` chỉ tái dùng SVG khi hash source và jar khớp manifest. Muốn ảnh 150 dpi
nhẹ hơn dùng `--dpi 150`; bản cho báo cáo mặc định 300 dpi.
`--detail 08_memory_full_flow` tạo `details/08_memory_full_flow/detail.pdf` và
các PNG A4 300 dpi theo ô, giữ tỷ lệ 1:1, chồng lề 32 pt và không bỏ ô chỉ có
đường nối. Tác vụ có thể sinh rất nhiều trang: Chat đầy đủ khoảng 1206 ô A4,
không nên dùng `--detail all` cho báo cáo thông thường. Mặc định không sinh các
phụ lục ô này và không giả vờ đó là một sơ đồ A4 duy nhất dễ đọc.
Lệnh có guard 100 trang chi tiết/sơ đồ; cần chủ động tăng
`--max-detail-pages` nếu thực sự muốn xuất nhiều hơn. Tránh sinh hàng GB ảnh
chỉ để kiểm một flow.

[Manifest](manifest.json) ghi source/hash, kích thước vector, số text label,
kích thước chữ in của từng plate và công cụ render. Không ghi kết quả kiểm
nghiên cứu/product, credential hay dữ liệu trong DB. Kiểm extraction thêm toàn
bộ nhãn Unicode của hình tiếng Việt / ERD, không chỉ ASCII. Font Arial và font
nhúng PDF hỗ trợ dấu tiếng Việt; đặt REPORT_FONT_FILE nếu hệ thống không có font
phù hợp. Kiểm ảnh thực tế vẫn cần thiết với công thức/glyph và đường nối.
