# TUẦN 5 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân  
**Ngày cập nhật:** 13/09/2026

> **Snapshot lịch sử:** Báo cáo giữ nguyên trạng thái tại ngày 13/09/2026. Các câu như “P1 chưa triển khai” chỉ đúng ở mốc tuần 5; trạng thái runtime hiện hành nằm trong `docs/AGENTIC_RUNTIME_AUDIT.md`.

## 1. Yêu cầu/góp ý của giảng viên từ tuần trước

> Nhóm cần chuyển sang giai đoạn thực nghiệm và đối sánh kết quả để kiểm chứng các claim đã tuyên bố; đồng thời tiếp tục hoàn thiện danh sách paper.

## 2. Nội dung đã chỉnh sửa theo góp ý

- Chọn **Multimodal QA và kiểm chứng bằng chứng** làm hướng thực nghiệm chính.
- Chuyển đề xuất thành hai claim cần kiểm chứng:
  1. Evidence có định vị và kiểm chứng từng claim giúp tăng Faithfulness và Citation F1.
  2. Critic kết hợp bounded re-plan giúp giảm Hallucination Rate và tăng Task Completion Rate.
- Chốt thứ tự đối sánh: `B0 -> B1 -> B2 -> B3 -> P0 -> P1`.
- Xác định hệ thống Hybrid RAG hiện tại là baseline `B3`; chưa xem P1 là đã triển khai.

## 3. Nội dung đã thực hiện trong tuần

- Rà soát các thành phần có thể tái sử dụng: xử lý PDF/Office, OCR/ASR, chunking, hybrid retrieval, Graph RAG, citation và quality checking.
- Chốt phạm vi pilot khoảng `20` tài liệu và `100-150` câu hỏi có đáp án cùng evidence locator chuẩn.
- Chốt metrics chính: Answer F1, Faithfulness, Citation F1, Hallucination Rate, Task Completion, latency và token/cost.
- Kiểm thử nền tảng hiện tại:

| Hạng mục | Kết quả |
|---|---:|
| Backend runtime/regression | `325/325` pass |
| Static Chat contract | `17/17` pass |
| Frontend build và ESLint | Pass |
| Production dependency audit | `0 vulnerability` |

- Xác nhận corpus hiện có `15` tài liệu đã index với `1.843` chunks; pipeline PDF, ảnh, audio và video hoạt động.
- Đồng bộ workbook: sửa ID dataset, loại `RQ4/RQ5` cũ, bổ sung `B5` và baseline `D2`.

Các kết quả trên chỉ xác nhận nền tảng phần mềm đủ để làm baseline. Nhóm chưa có kết quả khoa học `B0-P1` và chưa kết luận các claim đã được chứng minh.

## 4. Nội dung làm thêm

- Quy định tách tập development và test, khóa checksum để hạn chế data leakage.
- Thiết kế ablation: bỏ Critic, bỏ re-plan và bỏ từng kênh retrieval.
- Lưu model, prompt, retrieval config, commit SHA, raw output, latency và token cho mỗi lần chạy.

## 5. Kế hoạch tuần tiếp theo

- Chọn, upload và kiểm tra chất lượng `10-20` tài liệu pilot.
- Annotation `100-150` câu hỏi cùng đáp án và evidence ground truth.
- Xây evaluation runner dùng chung.
- Chạy `B0-B3` trên cùng dữ liệu và phân tích lỗi của B3.
- Từ kết quả baseline, triển khai P0 rồi bổ sung Critic và bounded re-plan để hình thành P1.

**Chi tiết kiểm thử hiện hành:** `docs/AGENTIC_RUNTIME_AUDIT.md`  
**Protocol:** `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`
