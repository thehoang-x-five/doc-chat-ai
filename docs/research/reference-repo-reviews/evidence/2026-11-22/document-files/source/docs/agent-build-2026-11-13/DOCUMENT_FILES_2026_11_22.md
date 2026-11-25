# Tạo Và Xuất File Native

Ngày22/11/2026, Asia/Bangkok; plan3.23. Phạm vi là tạo/xuất tài liệu,
không phải tăng chất lượng model hoặc hoàn tất mọi capability trong plan.

## Đã Nối

- Renderer chung: MD, TXT, CSV, Word DOCX, Excel XLSX, PDF và PowerPoint PPTX.
  Dùng markdown-it, python-docx, openpyxl, ReportLab, python-pptx, không chạy
  Python/shell do model viết. Không truy cập đường dẫn hoặc tải URL trong bài.
- Chat/Sổ tay đóng gói lời đáp an toàn khi lệnh hiện tại chỉ rõ một định dạng.
  Không biến câu hỏi hướng dẫn, lệnh phủ định hoặc định dạng mơ hồ thành ghi file.
  Lỗi render hiện rõ; không báo thành công khi chưa có receipt.
- Agent/nhóm có tool riêng `create_document_file:v1`, nhận tên file + Markdown.
  Grant Markdown cũ không cấp quyền Office; không sửa Agent/model/grant đã lưu.
  File là draft cùng delivery/lời nói, không bong bóng avatar thứ hai hay citation mới.
- Toolbar Chat, Agent/nhóm, bong bóng nhỏ và Sổ tay có xuất phản hồi đã lưu.
  Client gửi ID; server lấy đúng public answer. Peer được đối chiếu run/exchange,
  không xuất private reasoning/tool history. Nội dung file không mở thêm quyền.
- Excel giữ mã có số0 đầu, ô text công thức không thực thi; CSV escape formula.
  Nhiều bảng Excel thành nhiều sheet. PDF nhúng font Unicode tiếng Việt;
  DOCX có heading/bảng/code; PPTX chia nội dung theo slide, không cắt âm thầm.

## Vòng Đời

`StudyArtifact` lưu Markdown đã kiểm, định dạng, content hash và source binding.
Native bytes được render lại khi tải, không ghi file tạm/object-store mồ côi.
ID dựa owner/workspace/source/hash/format/version, có advisory lock chống retry
trùng. Caller sở hữu commit: Message/outbox/Edit CAS hoặc cặp hỏi đáp Sổ tay.
Metadata file được gán lại để ORM lưu đúng sau flush; reload vẫn có liên kết.

Download kiểm owner/membership, branch còn tồn tại, source chunk hash/status;
Sổ tay kiểm session/trang/thread/reset. Đổi/xóa nguồn, xóa nhánh hoặc reset
không tiếp tục tải bản cũ. Reset Sổ tay purge cả bản sao file của thread.
File actor cần parent public run đúng lineage; failed/cancelled/future branch
không được dùng như public file. Native prepare không enqueue MP3/MP4 job.
Response no-store/nosniff, tên file UTF-8; chặn path traversal/reserved names.
Tải muộn sau đổi scope/principal không tự mở download. Giữ trần nhóm32k.

## Kiểm Thử

| Phạm vi | Kết quả |
|---|---|
| Backend file/actor/Study/context/Sổ tay |302 đạt,2 migration skip do thiếu DB migration riêng; PostgreSQL cô lập, model doubles |
| File + Sổ tay cuối sau sửa layout PPTX |61/61, gồm Chat/Edit/blocked/cancel và reset purge |
| Chat auto-file / Edit rollback / blocked / cancel |4/4; không gọi model |
| FE unit |170/170; typecheck/lint/build đạt |
| Browser xuất file |30/30 gồm bytes7 định dạng, scope payload, mobile320, source lỗi và late-download fencing; API doubles |
| Browser Sổ tay hồi quy |50/50; transport/API/model doubles, không BlockNote acceptance |
| Serving trong huhuhu |42/42;28 create/prepare/download thật trên4 bề mặt |
| Mở file serving bằng parser native |28/28 DOCX/XLSX/PDF/PPTX/CSV/text |
| Deployment smoke |15/15 sau healthy |

Suite302 chạy trước sửa layout PPTX cuối; suite61 kiểm lại renderer/publication
cuối. Không cộng hai suite chồng lấn. Đã xem PDF tiếng Việt và slide bảng sau
LibreOffice conversion; UML check/render đạt. Serving FE là
`20261122-document-files-v2`, source `540c6e52fe769f2ffa0a50e922b985fefe67d671b5b2e106052b04702e93f653`,
image `sha256:5f2135ce2bcf3a93af12961d74dbe4a7148087ee62c18bd07b7c2370da00e8c1`.

Serving dùng phản hồi Chat/Agent/nhóm có sẵn và một Notebook storage fixture
riêng, không model answer giả danh kết quả nghiên cứu. Notebook fixture được
xóa và evaluation session bị revoke; không xóa thêm phòng/tài liệu, đổi model
hoặc cấp tool cho Agent cũ. File export Chat đã tạo được giữ đúng source.
Giữ raw receipts lỗi ban đầu, gồm môi trường Alembic bị thư mục local che,
fixture16k không đủ cho kịch bản cộng tác32k và truy vấn test không theo scope.
Sửa test không nới quyền nguồn; không xóa lỗi model/metric lịch sử.

Receipt và sample được đóng ở
`docs/research/reference-repo-reviews/evidence/2026-11-22/document-files/`.
Manifest ghi hash source/test/native samples/browser/deployment; không thay
pack panel-recall hoặc kết quả thực nghiệm cũ. FILE26 trong checklist644 giữ
chưa tích cho campaign nghiệm thu riêng, không cộng test kỹ thuật thành AI parity.

## Giới Hạn

Tối đa64KiB Markdown,1000 block,1001 hàng/bảng,20 cột; XLSX tối đa20 sheet,
CSV một bảng. PPTX tối đa50 slide,8 cột/bảng,200 ký tự/ô; output10MiB,
render deadline10s. Vượt giới hạn trả lỗi; không tự cắt dữ liệu hoặc chạy mã.
Đây không phải Office editor/chart engine, macro, JSON export mọi cấu trúc,
template tùy ý hoặc nhúng ảnh/link từ mạng. Không làm mới thông tin thời sự,
không biến bản xuất thành nguồn chứng minh và không đo learning gains.
