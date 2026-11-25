# Hồ Sơ Agent Và Dừng Lượt Chạy

**Tiếp22/11:** [panel/cấu hình liền trang và preview gợi nhớ](AGENT_PANEL_RECALL_2026_11_22.md)
thay UI bốn tab phụ bên dưới. Phần chưa triển khai trong báo cáo21/11 là trạng
thái lịch sử; preview mới không phải danh sách nội dung đã dùng theo receipt.

Ngày21/11/2026, Asia/Bangkok. Phạm vi: giao diện Agent riêng và điều khiển
Stop trong Chat; không thay model, ngân sách32.000, grants, API hoặc schema.

## Thay Đổi

- Agent chưa có hội thoại riêng đang hoạt động có nút bắt đầu ở giữa.
  Agent có lịch sử mở phòng riêng gần nhất chưa lưu trữ, kiểm metadata phòng
  để bỏ qua nhóm; có phân trang nếu các phòng đầu chỉ là archive/nhóm.
- Header Chat Agent còn một nút hồ sơ; Ảnh/Tìm kiếm/Sổ tay giữ phạm vi cũ.
  Bỏ Chat/Cấu hình/Memory/Lịch sử dạng nút rời rạc trên header.
- Hồ sơ dùng một panel phải; ba nút icon Cấu hình/Bộ nhớ/Lịch sử ở cùng hàng
  header của panel, có tooltip và trạng thái chọn. Theo sửa cuối của user đã
  bỏ hàng tab chữ bên dưới; nút panel26px, công cụ header chính28px.
  Ở mobile panel lấp vùng khả dụng, không overlay tối. Giữ content tree qua resize.
  Cấu hình và form Memory giữ draft khi đổi tab; cấu hình chưa lưu được giữ
  khi hủy đóng/chuyển phòng. Tắt Agent quay về hồ sơ của nó, bật lại mở chat.
- Cấu hình chia Danh tính/Hướng dẫn/Năng lực/Tài nguyên. Tools/Skills/Học
  liệu chọn nhiều qua menu có tóm tắt; giữ payload và giới hạn hiện có.
  Hội thoại mới chuyển vào tab Lịch sử, không có nút Chat trên header.
- Stop trước khi root độc lập tồn tại/hiển thị hủy transport request đang
  chờ. ASGI disconnect hủy stream task; không gọi Stop cho ID đoán hoặc
  tuyên bố đã dừng tính toán từ xa. Root đã biết vẫn chờ ACK server.
  Server lỗi giữ trạng thái/retry;409 do đã terminal kiểm lại đúng root và
  tải history thay vì báo lỗi không xác nhận được. Abort chỉ controller
  đã chụp lúc bấm, không lấy controller mới cùng conversation.

## Bộ Nhớ

Runtime memory không đổi trong lượt UI này. `recall_actor_memory` tự chọn mục
liên quan khi Agent có `memory_read:v1` hoặc `memory_search:v1`; direct dùng
scope Agent, nhóm dùng scope room. Chỉ approved, chưa hết hạn, còn source
lineage hợp lệ; index local vector/lexical fallback và budget hiện có.
Pending phải duyệt, Edit bỏ recall tự động. Panel là kho quản lý, không phải
danh sách bảo đảm đã được nạp toàn bộ vào prompt.

History/summary/episode xử lý ngữ cảnh hội thoại riêng; không đồng nhất với
memory dài hạn. Personal Memori chỉ qua grant riêng ở direct Chat, không tự
chuyển sang nhóm. Không thay kết quả model parity hoặc nghiên cứu.

## Gợi Nhớ Trên UI

Đề xuất theo câu hỏi tiếp của user, **chưa triển khai trong bản UI này**:
thêm phần "Được gợi nhớ cho lượt này" ở view Bộ nhớ, bên cạnh kho quản lý.
Metadata hiện có `context_usage.memory_items` ghi ID/revision của auto-recall,
không có private text. UI cần lấy nội dung qua quyền owner/Agent hiện tại,
phân biệt preview tìm kiếm với receipt đã nạp; mục đổi revision/xóa không được
hiện nội dung mới như thể đã dùng ở lượt cũ. Không đưa private memory vào
public group payload. Metadata recall không chứng minh fact được câu trả lời
sử dụng hoặc đúng; tool memory reads cần receipt riêng nếu muốn bao phủ chúng.

## Kiểm Chứng

Lệnh: `node scripts/workspace-browser.mjs --agent-profile-only` ở `fe/`.
Browser dùng API/SSE doubles và native AbortSignal/ReadableStream; kiểm launcher,
header, scope memory, tab draft, menu payload, layout1440/390/320, Stop sớm,
ACK/outage/terminal race và tắt/bật. Đây không phải live-model acceptance.

Source cuối: `workspace-2026-11-21T14-37-22.179Z` đạt29/29 (API/SSE doubles).
Hồi quy memory riêng/nhóm `workspace-2026-11-21T14-33-26.577Z` đạt34/34
trước chỉnh icon header cuối; nghiệp vụ memory không đổi sau lát cắt đó.
FE170/170 unit, TypeScript/lint/build đạt; build còn warning chunk lớn hiện có.
`test:parity` không đạt so sánh baseline cũ ở AIConfig controller: file này
không được sửa trong lượt UI Agent. Không đổi baseline hoặc sửa ngoài scope
để biến phép so sánh đó thành pass.

Bundle `20261121-agent-profile-v1` đã nạp riêng frontend5173; smoke15/15:
`fe/test-results/deployment-2026-11-21T14-41-48.013Z.json`.
Source SHA256 `689a81388d80b78d43002e4a48371025c12f37ac23c52488d49d603b2b1db7dd`.
Bundle SHA256 `a8fb2bc864b877f52d5e81a61a8705771f8df4a384fa923a94371db529737fe8`.
Image `sha256:599f949f16d5127632b921fe945c2bbcb7e33116df4b59388f479d102baabd2a`.
Backend/schema không đổi. Guard trước rollout0 run/job và6 worker rảnh.

Serving read-only trong `huhuhu`:20/20,
`fe/test-results/huhuhu-workspace-1795272184403/result.json`. Kiểm panel/header,
direct-room resume, ba view, mobile và Notebook preview; không model/web POST.
Phiên QA đã revoke. Receipt `huhuhu-workspace-1795272111262` giữ assertion lỗi
URL cũ trước khi đổi sang kiểm đúng ID ở request Memory API.
Vite5174 kiểm thử được dừng sau kiểm tra; FE5173 vẫn phục vụ bundle mới.
Các receipt lỗi harness trước đó được giữ nguyên, không ghi đè:
`workspace-2026-11-21T14-26-57.678Z`, `14-28-03.010Z`, `14-29-58.669Z`.
Lỗi đầu do chờ ngữ cảnh header; tiếp theo do menu animation và selector
Lịch sử trùng nút phiên bản cấu hình. Đã chuyển sang selector list cụ thể.
`workspace-2026-11-21T14-31-43.044Z` đạt27 checks trước bổ sung ca tắt/bật.
`14-33-12.878Z` và `14-35-50.162Z` lỗi bước harness mở Memory rồi đợi field
Cấu hình, không phải lỗi Stop; giữ raw receipt. Sau chọn đúng view đạt29/29.

Không chạy lại campaign644, sửa Agent/tài liệu cũ hoặc gửi model/web.
API/ERD/source-policy không đổi; UML cập nhật note UI/Stop, inventory cập nhật
hai component mới. Checklist AGUI26 là tiêu chí bổ sung, giữ chưa tích.

[Receipt và ảnh portable](../research/reference-repo-reviews/evidence/2026-11-21/agent-profile-ui/README.md).
