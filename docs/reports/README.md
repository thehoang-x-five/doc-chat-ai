# Báo cáo và minh chứng

Các tài liệu ở đây có ngày/phạm vi riêng, **không phải mô tả runtime luôn cập nhật**.
Đọc [trạng thái source](../DOCUMENTATION_STATUS.md) trước khi dùng kết quả lịch sử.

## Nghiệm thu đang theo dõi

| Tài liệu | Vai trò |
|---|---|
| [Hợp nhất Chat 02/11](acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md) | Gỡ hai chế độ riêng ở FE/BE; hồi quy trên DB cô lập và browser dùng API/SSE giả lập, không cộng thành tiêu chí nghiệm thu mới |
| [Plan 24/10, bản 1.3 cập nhật 02/11](acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md) | Checklist 644 mã, contract Chat thống nhất và truy vết W00–W10; tiêu chí đã đổi không kế thừa PASS cũ |
| [Campaign 25/10, tiếp nối 01/11](acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md) | Snapshot trước đổi contract Chat: 210 PASS, 3 FAIL, 7 BLOCKED, 424 chưa nghiệm thu đủ; không phải tổng nghiệm thu theo plan 1.3 |
| [Study 26/10](acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md) | 11/16 generation ban đầu; retry và bản vá riêng, không thay kết quả gốc |
| [Round 1](acceptance/FINAL_PROJECT_VERIFICATION_ROUND1_2026_10_24.md), [2](acceptance/FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md), [3](acceptance/FINAL_PROJECT_VERIFICATION_ROUND3_2026_10_24.md) | Kết quả tại từng snapshot, không cộng chồng |
| [Email confirmation](acceptance/EMAIL_DELIVERY_CONFIRMATION_2026_10_24.md) | Xác nhận thư thật có phạm vi, không chứng nhận toàn bộ auth |

## Các nhóm còn lại

| Thư mục | Nội dung và cách dùng |
|---|---|
| [midterm](midterm/README.md) | Báo cáo giữa kỳ CNTT hai thành viên theo mẫu khoa; bảy chương tích hợp UC, thiết kế dữ liệu/ERD và API; ghi chú biên tập tách riêng |
| [weekly](weekly/) | Tuần 4–10 và sơ đồ tuần 8; [tuần 10](weekly/WEEK_10_RESEARCH_PROGRESS_REPORT.md) tổng hợp 25–31/10, giữ nguyên tiến độ và phạm vi tại ngày báo cáo |
| [history](history/) | Audit, model probe, recheck 55, sửa Chat/video/learner; đọc đúng revision |
| [submission](submission/) | Báo cáo tổng hợp, handoff, DOCX/ZIP/SHA-256, workbook và figure đã nộp |
| [archive](archive/) | Template 13/09 có nội dung mẫu, không phải runtime TheDocAI |

[Danh mục đầy đủ](../DOCUMENTATION_CATALOG.md) liệt kê từng tệp, kể cả ảnh và binary.
Các đường dẫn cũ được ánh xạ trong [manifest](../documentation_manifest.json).
`SUBMISSION_STATUS_2026_10_23.docx` hiện được Word/ứng dụng khác giữ mở nên còn ở
[vị trí cũ](SUBMISSION_STATUS_2026_10_23.docx); SHA-256 không thay đổi. Không ép đóng
hoặc ghi đè tài liệu đang mở. Bản Markdown/v2 và các gói nộp nằm ở `submission/`.

## Không suy rộng kết quả

- Study follow-up ghi **1723 PASS, 2 skip** tại snapshot đó. Source cleanup sau
  audit tài liệu có lượt mới **1735 PASS, 2 skip** với hash ổn định, cùng FE
  43 test/TypeScript/lint/build; xem [Installation](../INSTALLATION.md).
  Hai lượt khác source/scope, không ghi đè hoặc cộng chồng kết quả.
- Scan ghi nhận **72 advisory records/5 package**; chưa đạt gate sạch dependency.
- Human/expert review, learning gain, benchmark end-to-end và soak/fault vẫn là
  các gate riêng; nhãn AI và fixture tự tạo không thay người chấm/người học thật.
- Video script/plan/image thành công không chứng nhận MP4 hoàn chỉnh của revision mới.
- Không tái sinh Word/ZIP/workbook chỉ để cập nhật vị trí; binary được giữ nguyên.

Mục lục cũ được giữ tại [Reports Index Snapshot](history/REPORTS_INDEX_2026_10_26.md).
