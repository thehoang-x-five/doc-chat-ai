# Report Artifacts

## Trạng thái

- `WEEK_04` đến `WEEK_06` là snapshot lịch sử tại ngày ghi trên từng báo cáo.
- `WEEK_07` là snapshot tiến độ tại mốc audit 28/09/2026, không phải trạng thái mới nhất.
- [WEEK_08](./WEEK_08_RESEARCH_PROGRESS_REPORT.md) là báo cáo tiến độ dựa trên kiểm thử ngày 05/10/2026; không phải kết quả đối sánh benchmark chính thức.
- [Sơ đồ đối sánh tuần 8](./WEEK_08_COMPARISON_DIAGRAM.md) phân biệt phép đo dev và các gate nghiên cứu còn thiếu.
- [E2E và đối sánh cục bộ 06/10](./E2E_COMPARISON_2026_10_06.md) ghi kết quả upload mới, 12 ca Chat và 7 cấu hình trên 3 câu dev; không phải benchmark chính thức.
- [Chat E2E recheck 07/10](./CHAT_E2E_RECHECK_2026_10_07.md) ghi 12/12 ca Chat trên workspace tái sử dụng sau sửa quality/retrieval; không phải lượt upload mới.
- [CURRENT_PRODUCT_STATUS_2026_10_04.md](./CURRENT_PRODUCT_STATUS_2026_10_04.md) là đối chiếu source mới nhất; phân biệt code, test và gate vận hành.
- `COMPLEX_PROMPT_RUNTIME_AUDIT_2026_09_27.md` là kết quả smoke test có cấu hình và ngày cụ thể, không phải benchmark khoa học tổng quát.
- `THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` được sinh và kiểm tra bởi `scripts/generate_paper_review_workbook.py`.
- `archive/PROJECT_REPORT_TEMPLATE_2026-09-13.docx` là template lịch sử còn nội dung mẫu NER/VLSP; không phải báo cáo TheDocAI hiện hành và không được dùng làm nguồn kiến trúc/runtime.

Lịch sử Agentic nằm trong `docs/AGENTIC_RUNTIME_AUDIT.md`; audit source tổng thể gần nhất nằm trong báo cáo 04/10, còn phép thử Chat mới nhất ở báo cáo 07/10. Protocol và kết quả
nghiên cứu chuẩn nằm trong `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md` cùng
các artifact evaluation có provenance ở `server/evaluation/`.
