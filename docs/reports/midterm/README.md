# Báo cáo giữa kỳ Dự án CNTT – TheDocAI

**Mốc đối chiếu16/11 theo xác nhận của nhóm:** V6 là tài liệu nền trước
đợt nâng cấp FE, hợp nhất Chat và thêm Agent riêng/nhóm hiện tại; một số
ghi chú chuyển tiếp không có nghĩa V6 đã bao phủ toàn đợt này. Đọc
[mô tả đề tài mới](../../MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.md) hoặc
[bản Word](../proposal/MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.docx) cho phạm vi
sau nâng cấp. Không ghi đè V6, sửa số liệu hoặc gọi bản mô tả là báo cáo V7.

Thực nghiệm nghiên cứu giữ mốc **23–26/10/2026**, bổ sung đối chiếu source,
kết quả hồi quy kỹ thuật ngày 27/10; kiến trúc Chat và hình liên quan cập nhật **02/11/2026**,
hai thành viên **Đặng Thùy Vân – 52300082** và
**Hoàng Công Tài Thế – 52300065**, giảng viên **TS. Lê Văn Vang**.

- [Báo cáo Word hiện hành V6](BAO_CAO_GIUA_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065_BIEN_TAP_V6.docx).
- [PDF kiểm tra và in bản V6](BAO_CAO_GIUA_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065_BIEN_TAP_V6.pdf).
- [Bản cũ V5](BAO_CAO_GIUA_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065_BIEN_TAP_V5.docx), [nội dung trước hợp nhất](MIDTERM_BEFORE_UNIFIED_CHAT_2026_11_02.md) và [manifest V5](report_manifest_v5.json) giữ nguyên để đối chiếu.
- [Bản thảo nội dung có thể review](BAO_CAO_GIUA_KY_THEDOCAI.md).
- [Ghi chú rà soát riêng](GHI_CHU_RA_SOAT.md), không phải nội dung kết quả đạt.
- [Tổng hợp phát hiện và lộ trình nâng cấp](TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md): lập ngày 28/10, mở rộng 31/10; giữ đầy đủ ba trụ cột, tên/mô tả ELIT, trạng thái mới, tám nhóm kiến trúc mục tiêu và 11 gói triển khai. Phân biệt phần đã có, lỗi còn mở và TARGET.
- [Manifest source, ảnh và artifact](report_manifest.json).
- [Phân tích hai mẫu Word](template_analysis.json).

## Nội dung

Bảy chương: tổng quan; cơ sở lý thuyết; phân tích yêu cầu và ca sử dụng;
kiến trúc/phương pháp/thiết kế dữ liệu; hiện thực/giao diện/API; thực nghiệm;
tiến độ và kế hoạch. Không còn phụ lục A–D trong báo cáo.

- Chương 2: bảng đối chiếu DrQA, RAG, Self-RAG, CRAG và MAIN-RAG;
  phân biệt adaptation nội bộ với tái lập phương pháp gốc.
- Chương 3: 54 Use Case, 13 sơ đồ theo nhóm, 16 biến thể Study và bảng quyền tài nguyên.
- Chương 4: thuật toán, sơ đồ lớp/trạng thái/hoạt động/trình tự, ERD liên miền
  và mười ERD nghiệp vụ; đủ 57 bảng, 655 cột, khóa chính, nullable, unique,
  105 FK cùng bội số và chính sách xóa.
- Bổ sung V4 ở Chương 4: các đường nạp nguồn (4.2.4), Docling/OCR/ASR
  (4.2.5), Neo4j/đồ thị học liệu (4.2.6), truy hồi và điểm số (4.3.1–4.3.7),
  Memori/recall/graph/cache (4.9.1–4.9.5); bốn sơ đồ chi tiết mới.
- Chương 5: công nghệ, triển khai, mười ảnh giao diện, một ca quyết định có
  kết quả lưu, vận hành/quyền riêng tư và 238 thao tác API theo nhóm.
- Chương 6: môi trường, cấu hình đo, công thức chỉ số, đối sánh chính và kế hoạch
  lấy mẫu; giữ phạm vi và số liệu thực nghiệm. Lời hướng dẫn biên tập,
  lệnh tái sinh và checklist sửa lỗi chỉ nằm ở tài liệu đi kèm.
- Chương 7: mốc công việc, ma trận ablation, thiết kế chấm độc lập/người học
  và bàn giao; không biến kế hoạch thành kết quả đã thực hiện.

## Phân bổ sơ đồ trong báo cáo

| Loại | Vị trí và nội dung |
|---|---|
| Ca sử dụng | Chương 3: tổng quan và 13 nhóm trước đặc tả nghiệp vụ |
| Thành phần/kiến trúc | Mục 4.1: giao diện, API, miền dịch vụ và lưu trữ |
| Hoạt động và luồng xử lý | Chương 4–5: upload, chỉ mục, truy hồi, Chat, P3, kiểm chứng, learner, bộ nhớ, Study, media và model |
| Lớp | Mục 4.5: bốn Agent, registry, scheduler và các hợp đồng dữ liệu |
| Trình tự | Mục 4.10 và 5.3: Chat/commit và upload/index |
| Trạng thái | Mục 4.10, 5.3, 5.5: AgentRun, tài liệu và Study Job |
| ERD | Mục 4.13: quan hệ liên miền, mười miền nghiệp vụ và từ điển đầy đủ |
| Triển khai | Mục 5.2: các dịch vụ trong Docker Compose |
| Giao diện và biểu đồ kết quả | Chương 5–6: ảnh sản phẩm và bốn biểu đồ thực nghiệm |

Định dạng theo mẫu `docs/research/52300082_52300065_52300038.docx`:
Times New Roman 13; Heading 1/2/3 là 16/14/14; A4, trái/trên 3,5 cm,
phải 2 cm, dưới 3 cm (giữ giá trị twip thực tế của mẫu). Bìa ngoài tiêu đề 24,
bìa trong 22, loại báo cáo/học phần 22. Đoạn nội dung căn đều, thụt dòng đầu
1,27 cm, khoảng dòng và khoảng đoạn theo đoạn nội dung mẫu. Bảng chữ 13,
header lặp; ảnh giữ tỷ lệ và nằm trong vùng in. Mẫu thứ hai chỉ tham khảo tổ
chức phân tích/thiết kế/hiện thực/giao diện, không lấy định dạng Letter của nó.

Mục lục, danh mục hình/bảng và số trang là trường Word thật. Phần đầu dùng số
La Mã, phần nội dung bắt đầu lại từ 1. Không đưa tên/thành viên/học phần của
mẫu cũ vào nội dung mới. Giữ nguyên hai DOCX mẫu, không đóng tài liệu người dùng.
Bản V6 giữ phần đầu từ V5 (đã bảo toàn chỉnh sửa của người dùng trong các bản trước),
thay nội dung từ Chương 1 trở đi; checksum nguồn V5 được lưu trong manifest.
V4, V3, V2 và các bản trước
được giữ nguyên. Mục lục được cập nhật theo nội dung mới, không ghi đè tài liệu
người dùng đang mở. Ngắt trang trước tiêu đề phần đầu được gắn trực tiếp vào
tiêu đề để tránh trang trắng khi danh mục hình/bảng dài thêm; nội dung và ảnh
phần đầu vẫn được giữ.

## Cách tái sinh

```powershell
python -B scripts/build_midterm_report.py --inspect
python -B scripts/build_midterm_report.py
python -B scripts/build_midterm_report.py --finalize-word
python -B scripts/build_midterm_report.py --check
python -B scripts/build_midterm_report.py --preview
python -B -m unittest discover -s scripts -p test_midterm_report.py -v
```

Xuất DOCX cần python-docx, Pillow, markdown-it-py và lxml trong môi trường dev;
cần giữ file V5 để tái sinh đúng phần đầu đã được người dùng biên tập.
các hình riêng dùng Java/PlantUML và PyMuPDF theo renderer hiện có. Các bản
chiếu trong `figure_sources/presentation/` được sinh lại từ schema/UC/lớp gốc;
phần chú giải biên tập không được đưa vào sơ đồ báo cáo, bản gốc vẫn giữ nguyên.
`--finalize-word` cần Word cài sẵn và pywin32, chạy một COM instance riêng để
cập nhật trường và xuất PDF; không attach/đóng các tài liệu đang mở của người dùng.
Không cài gói vào serving container hoặc thay dependency runtime cho việc xuất báo cáo.

Không chạy test nghiệp vụ/AI mới khi soạn báo cáo. Số liệu lấy từ receipt đã
lưu, giữ đúng model/version, dev/test scope, nhãn tự động và kết quả chưa đạt.
Việc sửa sản phẩm tiếp theo cần receipt mới trước khi đổi nhận xét trong báo cáo.

## Kiểm tra bản biên tập ngày 26/10/2026

- Số trang, hình, bảng và checksum của bản mới được ghi trong
  [manifest](report_manifest.json); mục lục/hình/bảng dùng trường Word thật.
- Bản V2 đã xuất: **257 trang, 183 bảng, 58 hình nội dung**, cùng hai logo bìa.
  **22/22 kiểm tra báo cáo đạt**, 13 kiểm tra công cụ tài liệu đạt và Ruff đạt.
  Đã xem bản PDF tại phần UC, ERD, thuộc tính dữ liệu và bảng API; cột kiểu
  dữ liệu được nới để nhãn SQL không bị ngắt thành nhiều dòng.
- Bộ kiểm tra bổ sung vị trí UC/API/schema theo chương, đủ mọi thuộc tính,
  đủ miền ERD/UC và loại bỏ lời hướng dẫn biên tập. Kết quả này chỉ kiểm
  artifact báo cáo, không phải lượt test AI mới.
- [Kết quả kiểm tra PDF](pdf_quality.json) ghi font thực tế, trang xem trước
  và không có text nằm ngoài trang; đã xem trực tiếp bìa, sơ đồ và bảng API.
- Gate toàn bộ docs vẫn báo thiếu PDF mẫu cũ
  `docs/research/52300082_52300065_52300038.pdf`; không có contract error hoặc
  local evidence bị thiếu. Hai DOCX mẫu được giữ nguyên.

## Kiểm tra bản V3 ngày 27/10/2026

- Word/PDF mới có **277 trang, 192 bảng và 65 hình nội dung**, gồm chín ảnh
  giao diện. Có thêm sáu hình ở phần đầu được giữ từ V2, tổng cộng 71 hình nhúng.
- **25/25 kiểm tra báo cáo đạt**: danh tính, mẫu định dạng, bảo toàn phần đầu,
  đủ UC/API/thuộc tính/FK, vị trí chương, nguồn minh họa và chất lượng PDF.
- Chạy chung cùng 18 kiểm tra sơ đồ, 16 kiểm tra API/Use Case và 13 kiểm tra
  công cụ tài liệu: **72/72 đạt**. Ruff cho ba script liên quan đạt.
- Đã cập nhật trường Word, kiểm PDF không còn trang chỉ có số trang, không có
  lỗi trường hoặc text ngoài trang; xem trực tiếp thêm trang phương pháp,
  công thức, quiz và Analytics. Đây không phải chấm chất lượng học thuật độc lập.
- Tổng số trang không giảm sau sửa đoạn rỗng cuối danh mục: dòng mục lục được
  giữ cùng đoạn đóng trường, thay vì để một trang chỉ có số trang.
- Các kiểm tra trên không gọi AI hoặc sửa trạng thái sản phẩm. Kết quả nghiên
  cứu và phạm vi nghiệm thu vẫn theo các nguồn đã lưu. Gate toàn bộ docs còn
  đúng lỗi thiếu PDF mẫu lịch sử nêu ở phần trước.

## Kiểm tra và tra cứu bản V4 ngày 27/10/2026

- Bản hiện hành có **301 trang, 199 bảng, 69 hình nội dung**, cùng sáu hình
  phần đầu giữ từ V3; không ghi đè V2/V3 hoặc thay số liệu nghiên cứu cũ.
- Lượt kiểm sau xuất từng **28/28 đạt**, gồm ba kiểm tra mới về chín pattern,
  cơ chế nạp nguồn/truy hồi/Memori và nguồn sơ đồ. **Kiểm bàn giao hiện tại:
  27/28 đạt, một kiểm checksum báo drift** vì campaign và Study follow-up tiếp
  tục được sửa sau khi xuất. Không sửa manifest hoặc tuyên bố V4 đã khớp những
  cập nhật đó; manifest vẫn giữ đúng snapshot dùng để tạo Word/PDF.
- 18 kiểm tra sơ đồ/ERD và 13 kiểm tra công cụ tài liệu đạt; Ruff ba script
  liên quan đạt. Bộ API/UC độc lập đạt 15/16, còn kiểm manifest báo source đã
  thay đổi từ lần sinh 26/10, được ghi riêng trong GHI_CHU_RA_SOAT.md.
- PDF có font/cỡ chữ theo mẫu, không có lỗi trường hoặc text ngoài trang,
  không có trang chỉ chứa số trang. Đã xem trực tiếp hình ghi fact, recall,
  pattern, ranking và các trang giải thích; tách hai hình Memori để tăng cỡ chữ.
- Lượt đầu checksum phát hiện tài liệu nghiệm thu cập nhật trong khi xuất;
  đã đọc phần bổ sung và tái sinh, không đổi hash của artifact cũ để che drift.
- Do tài liệu nghiệm thu tiếp tục thay đổi, V4 là bản theo snapshot đã ghi,
  không phải chứng nhận theo dõi mọi cập nhật runtime. Kiểm format/nội dung/
  PDF vẫn đạt; giữ lần kiểm drift để đối chiếu trước lượt cập nhật tiếp theo.

Số dưới đây là **số trang in trong báo cáo**, khác thứ tự trang PDF:

| Phần | Mục | Trang |
|---|---|---:|
| Các đường nạp nguồn | 4.2.4 | 88 |
| Docling, OCR và ASR | 4.2.5 | 90 |
| Neo4j và công bố graph học liệu | 4.2.6 | 91 |
| Các tầng router và phạm vi | 4.3.1 | 94 |
| RRF và ví dụ số | 4.3.3 | 96 |
| Candidate pool, top-k và rerank | 4.3.4 | 97 |
| Chín RAG pattern | 4.3.6 | 100 |
| Phân biệt các loại điểm | 4.3.7 | 104 |
| Các lớp bộ nhớ | 4.9.1 | 118 |
| Fact chờ duyệt và enrichment | 4.9.2 | 119 |
| Recall và công thức xếp hạng Memori | 4.9.3 | 121 |
| Graph bộ nhớ, notebook và cập nhật | 4.9.4 | 122 |
| Cache và chính sách Chat mode | 4.9.5 | 123 |

## Bản V5 sau đối chiếu source ngày 27/10/2026

- **302 trang, 199 bảng, 69 hình nội dung và sáu hình phần đầu**; Word đã cập
  nhật mục lục/danh mục/số trang và xuất PDF. Bảng tra trang phía trên thuộc
  V4; số trang hiện hành tra trong mục lục V5.
- Sửa mô tả kênh mặc định của Evidence Agent, thay hình tổng quan Standard RAG
  và chỉnh hình ranking theo thứ tự truy vấn DB thực tế. Không khẳng định P3
  tự khám phá ảnh/bảng với mọi câu hỏi trung tính.
- Cập nhật storyboard v10 và ngoại lệ fallback Study văn bản; thêm riêng
  hồi quy backend ngày 27/10 và trạng thái video chưa đạt, không đổi số liệu
  nghiên cứu hoặc ca lỗi lịch sử thành thành công.
- **28/28 kiểm tra báo cáo, 18/18 kiểm tra sơ đồ đạt**; Ruff hai script đạt.
  `--check` không có lỗi; 208 đầu vào và hash Word/PDF khớp manifest mới.
- Đã xem PDF các trang chứa phạm vi Agent, hình retrieval và storyboard;
  font theo mẫu, không text ngoài trang, không lỗi trường hoặc trang thân
  bài trắng. Các mục sửa có mặt tại trang PDF 120, 122, 159, 243 và 288.
- V4 Word/PDF giữ nguyên hash; manifest V4 lưu riêng tại
  [report_manifest_v4.json](report_manifest_v4.json). Phần đầu giữ đủ sáu ảnh
  tham chiếu cùng hash và số lần xuất hiện, không yêu cầu giữ ảnh thân bài cũ
  đã được thay bằng hình đúng nội dung.

Đây là sửa và kiểm artifact báo cáo. Chưa sửa mười PUML canonical, chưa tái
sinh bộ đặc tả API/UC độc lập và không chạy thêm inference hoặc nghiệm thu
sản phẩm. Các khác biệt còn lại được ghi trong GHI_CHU_RA_SOAT.md.

## Bản V6 cập nhật Chat ngày 02/11/2026

- Word/PDF hiện hành có **305 trang, 199 bảng, 70 hình nội dung** cùng sáu hình
  phần đầu. Giữ nguyên Word/PDF V5 và manifest V5; mục lục, danh mục và số trang
  V6 đã cập nhật bằng Word.
- Chương 4 thay bảng ba mode bằng chính sách nguồn/thực thi thống nhất; sửa
  mô tả source selection, learner, Memori và bốn hình riêng. Chương 5 bỏ mô tả
  selector, thêm screenshot mới có ghi rõ dữ liệu mô phỏng. Chương 6 ghi riêng
  hồi quy ngày 02/11, không đổi số nghiên cứu hoặc trạng thái lỗi lịch sử.
- Cập nhật cache v12, router v3 và storyboard v14 theo source. Kịch bản demo và
  plan 1.3 không yêu cầu chọn mode đã gỡ. Bộ flow canonical/API/UC độc lập đã
  được cập nhật ở lượt hợp nhất; các câu “chưa sửa” trong mục V5 ở trên chỉ mô tả
  snapshot V5, không phải tình trạng hiện hành.
- **29/29 kiểm báo cáo đạt**. Chạy chung report/plan/document maintenance/
  diagram/API-UC: **84/84 đạt**, hash đầu vào không đổi; `--check` báo cáo,
  sơ đồ và đặc tả không có lỗi. Receipt/log ở
  `server/evaluation/results/unified_chat_20261102/docs_followup_v2/`.
- Đã xem trang PDF 134 (chính sách Chat), 151 (Memori), 238 (giao diện mới);
  trang 291 ghi kết quả hồi quy. Đây là số trang PDF, không phải số in ở chân trang.
- Audit toàn docs vẫn báo một PDF mẫu gốc thiếu từ trước; không có contract
  error, evidence thiếu hoặc liên kết mới bị hỏng. Không tạo PDF giả để che lỗi.
