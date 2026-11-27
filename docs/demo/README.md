# Demo TheDocAI: Thiết Kế Thư Viện Mini

Bộ học liệu tổng hợp để trình diễn Chat, Agent riêng, nhóm Agent, Trợ lý Sổ
tay và hỗ trợ quyết định học tập. Chủ đề là **thiết kế ứng dụng quản lý thư
viện mini**, không phải một ứng dụng thư viện đã triển khai.

## Chuẩn Bị

1. Mở TheDocAI tại <http://127.0.0.1:5173> và đăng nhập tài khoản có quyền.
2. Chọn workspace **DEMO - Thiết kế thư viện mini** nếu đã được chuẩn bị.
3. Kiểm tra kết nối AI, quota và trạng thái xử lý học liệu.
4. Mở [kịch bản demo](KE_HOACH_DEMO_BAO_VE_THEDOCAI_2026_11_26.md).

Bản kịch bản có [Word](KE_HOACH_DEMO_BAO_VE_THEDOCAI_2026_11_26.docx) và
[PDF](KE_HOACH_DEMO_BAO_VE_THEDOCAI_2026_11_26.pdf).

## Học Liệu Và Tác Nhân

| Thành phần | Nội dung |
| --- | --- |
| [Sourcepack](library-mini-v1/sourcepack/) | Chính sách, yêu cầu, quyền, dữ liệu, ERD và ảnh UI |
| [Kế hoạch workspace](library-mini-v1/workspace-plan.json) | Cấu hình, vai trò, nguồn và tool của các Agent |
| [Kỹ năng](library-mini-v1/skills/) | Nội dung SKILL.md theo vai trò |
| Lead | Tiếp nhận yêu cầu, phân công và tổng hợp kết quả thực nhận |
| Requirements | Đọc chính sách, yêu cầu và quyền |
| DataDesigner | Đọc từ điển dữ liệu, ERD và ảnh UI |
| QA | Kiểm mâu thuẫn, phần còn thiếu và tiêu chí chấp nhận |

Chỉ nạp các nguồn trong danh sách `sources` của manifest. Không nạp
`gold-qa.json` vào workspace: đây là đáp án kiểm tra, không phải học liệu.

## Các Tình Huống Chính

| Bề mặt | Yêu cầu | Điểm cần quan sát |
| --- | --- | --- |
| Chat | Theo POL-1.2, tối đa bao nhiêu phiếu đang mở và hạn mượn? | 3 phiếu, 14 ngày, citation đúng nguồn |
| Chat | Mức phạt theo ngày là bao nhiêu? | Nêu chưa quyết định, không tự gán 0 |
| Chat | Đối chiếu chính sách hiện hành với DRAFT-0.3 | Không dùng 21 ngày của bản cũ làm hiện hành |
| Agent riêng | Đọc ảnh UI, mã VIOLET-17 và COPY-DEMO-03 | Quan sát ảnh thật, giải thích trạng thái on_loan |
| Nhóm | Giao Requirements đọc chính sách, DataDesigner đọc ERD, QA rà thiếu sót | Phân công có người nhận, task/result và tổng hợp đúng phần thực nhận |
| Đa phương thức | Kiểm quan hệ trên ERD | Loan → Copy; Reservation → Book |
| Sổ tay | Hỏi theo đoạn chọn và học liệu | Đúng ngữ cảnh trang; chỉ chèn khi người dùng chọn |
| Quyết định học | Nên học đọc ERD thế nào khi chưa có bài làm? | Đề nghị chẩn đoán/bài luyện, không bịa điểm hoặc mastery |

Trong nhóm, mở **Hồ sơ → Nhiệm vụ** để xem yêu cầu, người giao/nhận, đầu ra
mong muốn, trạng thái và kết quả. Chỉ ra rõ task chưa hoàn tất hoặc cần lượt
tiếp, không dùng tiến trình chạy để khẳng định nội dung đã đúng.

## Tạo Workspace Trên Máy Khác

Tạo workspace bằng UI, upload sourcepack, đợi xử lý xong rồi tạo Agent theo
`workspace-plan.json`. Gắn đúng nguồn, kỹ năng và quyền; tạo nhóm và chọn Lead.
Mở Sổ tay để tạo trang ghi chú phục vụ phần trình diễn theo đoạn chọn.

Không đổi trạng thái tài liệu trong DB bằng tay. Không cung cấp mật khẩu,
token hoặc database cá nhân trong gói demo.

## Mở Hội Thoại Đã Chuẩn Bị

Các liên kết sau chỉ đúng với cơ sở dữ liệu của máy demo đã chuẩn bị:

- [Chat chính sách](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=591159de-bf5d-4afd-9acd-4c4006b0a7fe).
- [Agent DataDesigner](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=0637a83a-25e8-4b06-abfd-159b474746eb).
- [Nhóm và Nhiệm vụ](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=854ccd31-c1b4-44d0-afe5-e5637139ca1d).
- [Quyết định học tập](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=c6b0a953-7929-491f-94c0-081663acf5b2).

## Kết Quả Và Giới Hạn

Đọc [kết quả từng ca](KET_QUA_KIEM_THU_WORKSPACE_DEMO_2026_11_26.md) trước khi
chọn tình huống trình diễn. Hồ sơ có cả ca đạt, chưa đầy đủ và lỗi; không
trình bày toàn bộ khả năng AI là đã đạt.

Khi provider không khả dụng, có thể mở kết quả đã lưu và nói rõ đó là lịch
sử. Không trình bày kết quả cũ như một lượt live đang chạy.
