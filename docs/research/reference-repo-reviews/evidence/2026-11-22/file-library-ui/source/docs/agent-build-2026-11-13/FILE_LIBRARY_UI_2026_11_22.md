# Kho Tệp Và UI Agent/Nhóm

Chốt kiểm thử ngày23/11/2026, Asia/Bangkok; đợt sửa bắt đầu22/11.

## Thay Đổi

- Header Chat, Agent và nhóm dùng icon thư mục thay icon ảnh. Panel phải
  có combobox tất cả/ảnh/DOCX/PDF/XLSX/PPTX/CSV/TXT/MD, refresh, phân trang,
  tải tệp và mở hội thoại nguồn. Bong bóng dùng cùng component; Sổ tay chỉ
  liệt kê file của trang hiện tại, không lấy ảnh toàn workspace.
- Bỏ phần **Tệp Agent đã tạo** trong hồ sơ nhóm. Hồ sơ dùng4 icon tổng quan,
  thành viên, cấu hình và bộ nhớ. Footer lưu xuất hiện khi cấu hình thay đổi;
  giữ nháp khi chuyển view, giữ label chưa kiểm chứng trên nội dung ghim.
- Tạo Agent/nhóm là form liền trang: hai cột desktop, một cột mobile; bỏ
  wizard tạo Agent cũ. Thành viên chọn qua menu, tối đa8; công cụ tối đa16.
  Giữ field/payload/CAS, owner access và bảo vệ bản nháp, không tự cấp quyền.
- Lượt lỗi trong ảnh user **không phải đáp án đạt**. Ngoài chặn file mới,
  nay cả file lỗi lịch sử cũng bị ẩn link/export và từ chối download/export
  bằng409. Không sửa/xóa message, receipt hoặc tệp lỗi để biến lịch sử thành pass.

## Phạm Vi Dữ Liệu

`GET /api/v1/study/files` trả metadata owner/workspace, filter format/page_key,
cursor offset và no-store. Tối đa100 ứng viên/page, mỗi file được kiểm lại
source/branch/session/hash trước hiện. File Agent legacy phải có public outbox
và nhánh còn tồn tại, không lộ draft failed/unpublished. Download kiểm độc lập.
Ảnh chỉ từ hội thoại owner chưa xóa, loại staged Edit. Không có filesystem,
web, grant mới, thay model hoặc nới32.000 input. Gợi ý tài liệu không thành
citation mới chỉ vì được liệt kê trong kho tệp.

## Kiểm Thử

| Phạm vi | Kết quả |
|---|---|
| Backend file/catalog/policy/workspace |189/189; DB cô lập, parser thật, provider doubles. Có filter/page-more/khác owner/nguồn đổi/nhánh xóa/tệp chưa công bố/lỗi lịch sử |
| FE unit |172/172; typecheck/lint/build đạt |
| Browser kho tệp và form |36/36 ở source cuối, API doubles; tải đúng byte renderer,7 filter, error/page-more, tạo Agent/nhóm,4 view, giữ cấu hình và320/390/1440 |
| Browser Sổ tay |52/52; thêm page-only file library và7 định dạng, giữ50 ca history/reset/safety/Stop/source/Vision trước đó |
| Serving huhuhu |22/22 ở bundle v3 cuối, đọc-only, không gửi model hoặc thay dữ liệu; smoke triển khai15/15 |

Browser minh chứng chính:
`workspace-2026-11-22T17-12-06.530Z`,
`notebook-assistant-2026-11-22T16-53-52.667Z`.
JUnit: `file-library-regression-20261122-v2.xml`.
Serving cuối: `file-library-serving-1795367594563`;
smoke: `deployment-2026-11-22T17-13-27.555Z.json`.
Các con số trên không cộng thành điểm chất lượng AI. Không chạy lại campaign644;
LIB26-01..04 đều chưa tích. Bộ browser directory/group cũ theo wizard không
được dùng để nhận đã chạy hết; probe mới kiểm đúng UI mới, raw lỗi checker
và dependency/server startup được giữ nguyên.

## Triển Khai

FE5173 bundle `20261122-file-library-v3`, source SHA
`4407a550da1dfd11954d929674cefd30684621ba4b8f730d6d37bd725bfaf0e0`;
image `sha256:d7feac224b96c44bba080a53bf69d3ec3ea5a97ea1f9b64c7fd21a850f6ec539`.
V3 chỉ bỏ dòng trắng thừa so với v2; bundle byte không đổi.
Backend/agentic nạp sau guard0 run/job,6 worker rảnh. Không migration hoặc
thay grants/model cũ, không xóa hội thoại. Phiên QA serving được revoke;
protected hashes tài liệu/phiên bản/Agent/skills/memory không đổi.
Đã dừng Vite5174 và container test tạm; các service ứng dụng5173/8000 healthy.
Unit/lint/typecheck cuối có log riêng trong pack; guard cuối0 run/job,6 worker rảnh.

Pack minh chứng riêng `2026-11-22/file-library-ui`; giữ nguyên các pack cũ.
Môi trường Docker bị tắt giữa các lượt tiếp tục đã được khởi động lại;
không coi lỗi môi trường/browser timing là lỗi model hoặc kết quả đạt.

## Giới Hạn

Đây là sửa UI/quyền quản lý tệp, **không sửa được quota provider**. Không gửi
model mới trong đợt này; ca tạo Word đầy đủ và trả lời nối tiếp bằng model
thật từ báo cáo Chat trước vẫn chưa nghiệm thu. Không tuyên bố ngang chất
lượng Chat/Agent/Sổ tay hoặc learning gain từ parser/UI/regression.
