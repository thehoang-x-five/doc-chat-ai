# Danh Mục Agent Và Xuất Xứ Tệp

Ngày23/11/2026, Asia/Bangkok. Bổ sung theo phản hồi UI, không thay chất lượng
model hoặc tuyên bố ca Word thật đã đạt.

## Sửa Gì

- CSS `.workspace-main h1` đè header Agent lên21px. Dùng selector đúng phạm
  vi để Cá nhân/Nhóm/Skills giữ14px, thường; không thay tiêu đề tài liệu Chat.
- Danh mục Agent không còn mở editor hai cột khi bấm tên. Tên/Trò chuyện
  đi qua launcher cũ: có direct room thì mở lại, chưa có thì nút bắt đầu;
  không tạo room ngầm. Icon cấu hình mở panel phải, form tạo mới giữ liền trang.
- Sửa bấm Tất cả khi đang tạo Agent/nhóm: URL đổi phải thoát form về danh
  mục; nháp có thay đổi thì xác nhận, Hủy giữ nguyên nội dung, không tự lưu.
- Theo ảnh phản hồi cuối: danh mục Cá nhân/Nhóm dùng hàng gọn thay thẻ cao.
  Tên13px, avatar/action28px, mô tả một dòng chỉ khi có, meta11px; không để
  khoảng trống hoặc nút Trò chuyện chữ lớn. Tên dài có tooltip, giữ entry/
  profile/phân trang. Không xóa nhóm/Agent trùng tên vì có thể khác ID.
  Nội dung căn giữa, tối đa1040px, giữ lề24px desktop/12px mobile; không đổi
  danh sách gọn thành layout sát mép. Ẩn editor/template cũ dưới danh mục.
- Kho Tệp ngoài là toàn workspace; hồ sơ nhóm có nút Tệp riêng, cùng renderer
  và bộ lọc nhưng API giới hạn conversation_id cho native/legacy/ảnh trước
  phân trang. Chuyển view không bỏ cấu hình/nháp memory.
- Theo làm rõ cuối: Tổng quan, Thành viên và Cấu hình chung một tab Hồ sơ nhóm
  liền trang, không chọn qua menu riêng; Bộ nhớ/Tệp vẫn độc lập. Không lặp phần
  danh tính/thành viên/tài nguyên chỉ đọc. Header13px, icon nhỏ, chuyển bằng phím.
- Lưu/Phiên bản cấu hình Agent là nút viền icon+nhãn ngắn cao28px cùng hàng,
  có tooltip/aria label; không icon trần hoặc nút chữ lớn xuống dòng.
  Tạo thành công mở launcher của Agent mới,
  không giữ form rồi hiện bốn nút; lỗi lưu vẫn giữ nháp.
- Bỏ dòng Cấu hình · vN khỏi form; phiên bản xem qua icon lịch sử. Revision
  vẫn có trong state/payload CAS, không bị bỏ kiểm tra đồng thời.
- Thanh Chưa lưu/Lưu của nhóm chỉ hiện trong Hồ sơ/Cấu hình, không xuất hiện
  ở Bộ nhớ/Tệp. Đổi tab giữ nháp; quay lại cấu hình mới hiện thanh lưu.
- Cấu hình trên item nhóm đi thẳng tới Chat đúng conversation_id và mở panel
  nhóm bằng deep-link hiện có; bỏ màn hình editor nhóm trung gian. Tên/nút
  Trò chuyện chỉ mở Chat, không tự bật cấu hình hoặc tạo cuộc trò chuyện khác.
- Menu Agent có7 thao tác, xóa hội thoại khác xóa Agent. Chat thường/nhóm có ba
  mục liên kết/tải/xóa hội thoại, không thêm chức năng AI giả. Xóa mềm xác nhận,
  khóa khi chạy hoặc thiếu quyền; dùng hook cache/archive/bubble hiện có. Không
  xóa dữ liệu thật để thử menu; kiểm thao tác bằng API doubles và Hủy trên serving.
- Nút hợp nhất bộ nhớ Agent/nhóm nằm cùng hàng tải lại/thêm; không đổi điều
  kiện chọn ít nhất hai mục, luồng duyệt hoặc hợp nhất/hoàn tác.
- Mỗi file có tên hội thoại hoặc page key Sổ tay, ngày/giờ, định dạng và nháp.
  Tên file mở nội dung đã lưu ngay trong panel; tải binary dùng icon riêng.
  Nút hội thoại gốc đóng kho, chuyển đúng room. Đây là preview nội dung nguồn,
  không phải trình hiển thị nguyên layout Office/PDF.
- GET preview kiểm lại owner/workspace/branch/source/session như download.
  File failed/unpublished/deleted/changed không được lộ lại qua preview/cache.
  Không xóa file/Agent QA hoặc sửa tên tệp/receipt cũ để giấu dữ liệu kiểm thử.

## Kiểm Thử

| Lớp kiểm | Kết quả |
|---|---|
| Backend hồi quy |191 passed, `group-file-origin-20261123-v2.xml` |
| FE |172 unit passed, typecheck/lint/build đạt; log `group-file-origin-unit-20261123-v8.log`; các chỉnh DOM sau đó kiểm bằng suite bên dưới |
| Danh mục/cấu hình/menu Agent |48/48, `workspace-2026-11-22T19-52-26.770Z`; cả lề hai bên và Lưu/Phiên bản có nhãn |
| Kho tệp/tạo Agent/nhóm/hồ sơ gộp |54/54, `workspace-2026-11-22T19-57-38.385Z`; gồm thanh lưu theo tab và cấu hình nhóm đi qua Chat |
| Menu Chat/Agent/nhóm |29/29, `workspace-2026-11-22T19-28-27.945Z`; API doubles cho xóa/Hủy/lỗi/đang chạy, không xóa thật |
| Memory |35/35, `workspace-2026-11-22T19-24-32.725Z`; merge/undo/CAS/deny/nháp |
| Sổ tay |52/52, `notebook-assistant-2026-11-22T18-51-46.175Z`; source preview không tự mở rộng scope |

Giữ raw lỗi trước sửa: checker NameError, fixture thiếu Router/revision,
animation/focus race và flex-basis khiến icon29px. Kiểm lỗi xóa cũng phát hiện
menu dùng toast provider không được mount; đã nối đúng queue của ứng dụng,
không che lỗi API. LIB26-05..08 chưa tích; không chạy campaign644, gọi model,
đổi grants/model hoặc nới32k. Đây là kiểm kỹ thuật, không thực nghiệm AI.

16 tệp thấy trên huhuhu là các đầu ra QA trước đó (Chat/Agent Iris và checklist),
không phải16 học liệu nhập mới. UI giữ nguyên tên/tệp/receipt, thêm xuất xứ.

## Triển Khai

FE5173 dùng `20261123-group-file-origin-v11` sau guard0 run/job và6 worker rảnh.
Source SHA256 `5fff8ca80bad82b67e7d1f0f22e49f121a463b91ca304215b52db3f1d04f08f3`.
Bundle SHA256 `17bfd5f4e4078b535132acbd20eb87e6a8317d2472028502e6bb027d59fc9ac7`.
Image `sha256:b38012860c809dfa1dd85387cb8e974cf76b0e3b40bbcf725a465623cdfd0a00`.
Smoke15/15: `deployment-2026-11-22T20-01-07.870Z.json`.
Serving huhuhu49/49: `file-library-serving-1795377657358`, đọc/xem/tải16 tệp,
kiểm danh mục/lề hai bên/config/menu và Hủy xóa, không có request ghi/model.
Snapshot cuối không đổi, QA session đã thu hồi. Giữ raw lần trước có snapshot
Agent đổi đồng thời (`1795377066908`), không suy ra actor gây thay đổi và không
hoàn tác dữ liệu. Giữ lỗi checker mobile pane/viewport và navigation chưa đợi.
Guard cuối0 run/job,6 worker rảnh; helper test và Vite5174 dừng, giữ5173 hoạt động.
Pack riêng `evidence/2026-11-23/directory-files-ui` kiểm SHA256 các bản22/11 trước
khi sao lưu; không ghi đè pack/receipt cũ hoặc dùng dropdown v4 chứng nhận UI gộp.

Pack file-library-ui22/11 đã đóng vẫn giữ nguyên. Việc trả lỗi generation/
verification trước đó và full Word live acceptance không được đóng bởi UI này.
Catalog vẫn có Agent mẫu; khi ẩn legacy editor/template dưới danh mục thì
selector mẫu chưa được nối vào form tạo. Hiện Tạo Agent dùng mẫu mặc định;
chưa nhận đã phục hồi lựa chọn mẫu trên UI.
