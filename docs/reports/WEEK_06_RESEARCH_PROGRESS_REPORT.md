# TUẦN 6 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân  
**Ngày cập nhật:** 20/09/2026

> **Snapshot lịch sử:** Số test và trạng thái tính năng trong báo cáo này thuộc mốc 20/09/2026. Kết quả quality gate mới nhất nằm trong `docs/AGENTIC_RUNTIME_AUDIT.md`.

## 1. Yêu cầu/góp ý của giảng viên từ tuần trước

> Báo cáo tiến độ cần đi thẳng vào vấn đề, tránh viết dài dòng. Nội dung do AI hỗ trợ phải được nhóm kiểm tra và chỉnh sửa lại đúng văn phong sinh viên.

## 2. Nội dung đã chỉnh sửa theo góp ý

- Rút gọn báo cáo, chỉ giữ các việc đã thực hiện, kết quả kiểm tra và kế hoạch tuần tiếp theo.
- Đối chiếu nội dung với source code và kết quả test trước khi đưa vào báo cáo.
- Tách rõ **kiểm thử phần mềm** và **thực nghiệm khoa học**, không dùng số lượng test pass để kết luận mô hình tốt hơn baseline.

## 3. Nội dung đã thực hiện trong tuần

- Hoàn thành prototype `P0` và `P1` trên luồng Chat hiện tại:
  - `P0`: lập kế hoạch, truy xuất evidence có định vị và kiểm tra citation trước khi trả lời.
  - `P1`: bổ sung Critic kiểm tra từng claim và cho phép retrieve/revise trong giới hạn bước và thời gian.
- Xây dựng contract cho Agent, Tool, Evidence và lưu trace gồm run, step, tool call, evidence, quyết định và trạng thái lỗi.
- Tích hợp luồng mới với Fast Chat và Standard RAG để các câu hỏi thông thường không bắt buộc chạy Multi-Agent.
- Xây dựng evaluation runner dùng chung cho `B0-B3/P0-P1`, có kiểm tra schema dữ liệu và xuất prediction, metrics, manifest và summary CSV.
- Kiểm tra hồi quy trên môi trường PostgreSQL/Redis hiện tại:

| Hạng mục | Kết quả |
|---|---:|
| Toàn bộ backend | `415/415` pass |
| Nhóm test Agentic | `68/68` pass |
| Frontend production build | Pass |
| Migration và kiểm tra mã nguồn | Pass |

Kết quả trên xác nhận prototype hoạt động ổn định ở mức phần mềm. Nhóm **chưa chạy đối sánh B0-P1 trên benchmark đã gán nhãn**, nên chưa kết luận hai claim nghiên cứu đã được chứng minh.

## 4. Nội dung làm thêm

- Bổ sung kiểm soát quyền truy cập trace theo người dùng và workspace; chỉ phát hành citation đã vượt qua bước kiểm chứng.
- Bổ sung cơ chế rollback để message, citation và kết quả Agent không bị lưu dở khi request thất bại.

## 5. Kế hoạch tuần tiếp theo

- Chọn và kiểm tra quyền sử dụng `10-20` tài liệu cho tập pilot.
- Gán nhãn trước `30-50` câu hỏi development gồm đáp án và evidence locator; chưa mở tập test cuối.
- Chạy Research Gate và một lượt smoke test `B0-B3/P0-P1` trên tập nhỏ để kiểm tra toàn bộ quy trình.
- Ghi nhận lỗi dữ liệu, lỗi citation và thời gian chạy; điều chỉnh runner trước khi mở rộng lên `100-150` câu hỏi.

**Audit implementation:** `docs/AGENTIC_RUNTIME_AUDIT.md`  
**Protocol thực nghiệm:** `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`
