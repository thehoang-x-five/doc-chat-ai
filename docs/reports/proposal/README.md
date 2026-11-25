# Mô Tả Đề Tài Sau Nâng Cấp

Bản ngày16/11/2026, Asia/Bangkok. Theo mốc nhóm xác nhận, V6 và mô tả ELIT cũ
là tài liệu nền trước đợt đổi FE, hợp nhất Chat và thêm Agent riêng/nhóm đang
thực hiện. Không sửa số liệu lịch sử hoặc coi bản mô tả này là báo cáo V7.

- [Markdown nguồn](../../MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.md).
- [Word để đọc/trao đổi](MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.docx).
- `MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.manifest.json`: hash nguồn/bản
  Word/baseline cùng kết quả kiểm tra nội dung và liên kết.

Nội dung gồm20 mục: mô tả tóm tắt, bài toán, mục tiêu, bốn bề mặt, kiến trúc,
bằng chứng, memory, tự chủ, cá nhân hóa, đóng góp, RQ/dataset/baseline/metrics,
trạng thái đã làm/chưa xong và đối chiếu mô tả cũ. Tiến độ chỉ theo plan chính.

Word xuất bằng `scripts/export_submission_report.py` hiện có và định dạng
bằng python-docx: A4, Times New Roman13, bảng10.5, header bảng lặp, trang có
field PAGE. Không cài dependency, mở/đóng Word hoặc thay bản V6. Khi cần xuất
lại, dùng tên mới để không ghi đè chỉnh sửa Word của người dùng.

Kiểm nội dung:279 block Markdown có trong Word,5 bảng,12 liên kết nội bộ hợp
lệ; kiểm ZIP/XML, font và bề rộng bảng đạt. Chưa render Word/PDF để kiểm phân
trang trực quan, không báo số trang hoặc nhận kiểm thẩm mỹ chưa thực hiện.
Không chạy AI, backend/frontend tests hoặc benchmark mới cho tác vụ tài liệu.
