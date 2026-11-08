# Chat E2E recheck - 07/10/2026

## Kết quả

Lượt 06/10 upload mới 10/10 tài liệu thành công nhưng Chat đạt 6/12 ca. Cả sáu ca trượt đều có câu trả lời và citation; bộ chấm Standard RAG dùng trùng từ để so câu trả lời tiếng Việt với nguồn chủ yếu tiếng Anh, ghi faithfulness thấp và validation fail. Riêng ca checklist 4 bước còn thiếu nguồn về huấn luyện và đánh giá.

Sau sửa và restart backend, chạy lại **12/12 ca Chat đạt** trên workspace 10 tài liệu đã ingest `fda6c97e-8914-4e51-b8ce-83f3614d9e3d`. Ca checklist trả đủ 4 bước có citation: tải Iris, chia train/test, dựng pipeline và đánh giá accuracy/cross-validation. Ca RAG-only không có nguồn vẫn từ chối. Artifact: `server/evaluation/results/internet_course_e2e/20261007_chat_full_after_restart/summary.json`.

`summary.passed=false` vì runner yêu cầu **upload mới trong cùng lượt**; lần này dùng `--workspace-id` nên `fresh_upload_verified=false`. Không được trình bày lượt này là E2E upload mới thành công hoặc benchmark khoa học. Kết quả upload mới 10/10 vẫn thuộc lượt 06/10; chưa chạy lại ingestion sau thay đổi này.

## Thay đổi và giới hạn

- Standard RAG ghi thêm so khớp ngữ nghĩa đa ngôn ngữ giữa từng ý và citation của ý đó khi câu trả lời tiếng Việt, nguồn chủ yếu tiếng Anh. Kiểm tra số liệu chặn số không có trong nguồn, cho phép suy ra phép nhân đơn giản từ số có nguồn. Điểm lexical cũ vẫn lưu để chẩn đoán.
- Pool rerank giới hạn mảnh lặp từ cùng tài liệu, chấm toàn bộ ứng viên rồi chọn nguồn đa dạng. Trước đó các mảnh XLSX Iris chiếm chỗ, khiến đoạn hướng dẫn `fit/predict/evaluate` bị loại.
- Runner yêu cầu bốn bước checklist có nội dung, không tính bước placeholder “không có thông tin”.
- So khớp embedding chỉ là **proxy hỗ trợ**, không phải kiểm chứng entailment/claim-level. Điểm `quality.faithfulness` của Standard RAG trong lượt này dùng proxy, có `faithfulness_method=crosslingual_citation_alignment`; không được dùng nó làm metric faithfulness nghiên cứu. Cần đánh giá claim/citation bằng nhãn độc lập trước khi tuyên bố chất lượng tổng quát.

Test tập trung cho citation alignment, quality, Chat mode và rerank đã đạt **42/42** sau lượt API; lượt test có thêm Agent workflow bị gián đoạn bởi backend restart, không tính là pass. Các lỗi còn mở: độ trễ Chat dao động, hoàn chỉnh benchmark khóa và thử lại full E2E có upload mới.
