# Kế Hoạch Và Bằng Chứng Kiểm Thử

[Kế hoạch kiểm tra cuối](FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md) là
điểm bắt đầu khi chọn ca theo kiến trúc hiện hành. Dấu tích phải gắn với
kết quả và điều kiện chạy; không đánh dấu hoàn tất chỉ vì đã viết code.

## Hồ Sơ Đã Lưu

- [Campaign](FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md).
- [Lượt 1](FINAL_PROJECT_VERIFICATION_ROUND1_2026_10_24.md),
  [lượt 2](FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md),
  [lượt 3](FINAL_PROJECT_VERIFICATION_ROUND3_2026_10_24.md).
- [Study follow-up](FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md).
- [Xác nhận email](EMAIL_DELIVERY_CONFIRMATION_2026_10_24.md).
- [Retire frontend cache](FE_STATE_CACHE_RETIREMENT_REVIEW_2026_11_09.md).
- [Retire frontend cũ](LEGACY_FRONTEND_REMOVAL_2026_11_09.md).
- [Retire Unified Chat](UNIFIED_CHAT_REMOVAL_2026_11_02.md).
- [Snapshot kế hoạch trước Unified Chat](VERIFICATION_PLAN_BEFORE_UNIFIED_CHAT_2026_11_02.md).

Đây là bằng chứng có thời điểm, không phải mười một lần xác nhận hệ thống
hiện tại đều đạt. Không viết lại kết quả fail/skip, model, ngân sách hoặc
phạm vi chạy để tạo ấn tượng một lượt test mới. Tài nguyên lịch sử đã chuyển
ra [kho lưu](../../cleanup/ARCHIVE.md).

Kiểm tra schema/OpenAPI, cú pháp sơ đồ và liên kết ở
[audit tài liệu](../../cleanup/documentation_audit.json) độc lập với kiểm thử
runtime, độ đúng câu trả lời, thống kê thực nghiệm và E2E đa phương thức.
