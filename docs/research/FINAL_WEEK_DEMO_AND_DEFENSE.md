# Kịch bản demo và phân công tuần cuối

## Trước buổi báo cáo

- Đọc bản `docs/reports/submission/SUBMISSION_STATUS_2026_10_23.md` và bảng giới hạn trước
  khi trình bày. Đánh giá 32 mẫu bằng AI nằm ở báo cáo riêng, không gọi là chấm
  mù của thành viên hoặc chuyên gia. Chưa có cơ sở cam kết điểm 10 hay sạch mọi lỗi.

- Dừng các lượt benchmark hoặc tạo video không cần thiết để tránh tranh CPU/quota.
- Kiểm `docker compose ps`: các dịch vụ phải healthy; mở `http://localhost:5173`.
- Đăng nhập và kiểm tra model/key còn quota trong Cấu hình AI. Không đưa key,
  token, file `.env` hoặc email tài khoản cloud lên màn hình trình chiếu.
- Chọn workspace có tài liệu đã Enriched. `huhuhu-regression-20261019` có các
  kết quả đã kiểm; `final-handoff-20261021` có 10/10 Enriched. Lượt Chat mới
  23/10 có ca không qua tiêu chí script và phát hiện bảng cắt dở; xem kết quả
  kiểm lại riêng trong báo cáo chốt. Không gọi lượt 12/12 cũ là trạng thái mới
  hoặc một lượt upload-to-chat liền mạch đã đạt.
- Tải sẵn một MP4/MP3 đã kiểm thực tế để có phương án demo khi provider lỗi;
  nói rõ đó là kết quả lưu trước, không giả thành lượt vừa sinh trực tiếp.
- Gói gửi người chấm: `server/evaluation/results/final_handoff_reviewer_only_20261021.zip`;
  chỉ có 20 mẫu RAGTruth, 12 câu Chat ngày 21/10 và hướng dẫn, không kèm key.

## Demo 8-10 phút

1. **Kho học liệu:** mở một PDF, bảng Iris và ảnh; chỉ vị trí nguồn. Giải thích
   OCR/parse và embedding là tool/service, không gọi mỗi định dạng là một Agent.
2. **Hỏi có nguồn:** chọn metadata Iris, hỏi số mẫu/đặc trưng/lớp; bấm citation
   và đối chiếu đoạn gốc. Không lấy điểm tự chấm của hệ thống thay cho việc đọc nguồn.
3. **Yêu cầu phức tạp:** chọn CS229 và scaling, yêu cầu so sánh kiến thức, nêu
   giới hạn bằng chứng. Mở trace: kế hoạch, tool/evidence, kiểm chứng và kết quả.
   Không trình bày trace như chain-of-thought nội bộ của model.
4. **Giới hạn bằng chứng:** trong Chat thống nhất, yêu cầu đối chiếu một chi tiết
   chính xác chỉ từ nguồn được chọn nhưng nguồn không có chi tiết đó. Kiểm phần
   trả lời nêu thiếu căn cứ, không giả citation; không chọn chế độ nguồn đã bỏ.
   Giải thích từ chối đúng cũng là quyết định; không ép trả lời để demo đẹp.
5. **Tác vụ học tập:** mở kết quả Quiz/Flashcard hoặc kế hoạch đã lưu; cho thấy
   nguồn và trạng thái job. Nếu tạo mới, chờ đúng trạng thái hoàn tất.
6. **Đa phương thức:** mở video và tải file thật. Phân biệt khả năng tạo media
   đầu ra với bằng chứng nghiên cứu truy xuất ảnh/bảng đầu vào.

Không cần chạy hết 16 tác vụ trong buổi demo. Chuẩn bị một luồng dự phòng ngắn,
không lặp request liên tục khi gặp 429.

## Chia việc cho hai thành viên

| Người | Việc cần làm trước khi gửi báo cáo |
|---|---|
| Người 1 | Khóa source/config/dữ liệu, giữ raw prediction và lỗi; tổng hợp bảng đối sánh, thời gian xử lý và giới hạn; chuẩn bị demo kỹ thuật |
| Người 2 | Chấm mù 20 mẫu RAGTruth và 12 câu Chat theo hướng dẫn; ghi mệnh đề/đoạn nguồn, không xem key/model trước; đọc kiến trúc và diễn tập phần giải thích nghiên cứu |
| Cả hai | Sau khi khóa nhãn mới đối chiếu bất đồng; kiểm từng số trong báo cáo từ artifact; thống nhất phạm vi claim, không gán trạng thái pass cho phần chưa kiểm |

## Trả lời đúng trọng tâm khi thầy hỏi

- **Bài toán:** trả lời và xử lý yêu cầu từ học liệu có nhiều loại bằng chứng,
  chọn hành động phù hợp trong giới hạn tool/budget, kiểm nguồn trước khi kết luận.
- **Đóng góp cần kiểm chứng:** phối hợp Agent, evidence có định vị và vòng kiểm
  chứng/tìm thêm có giới hạn; không phải việc có nhiều trang web hay nhiều định dạng upload.
- **Agent khác tool:** Agent chọn hành động tiếp theo theo mục tiêu/state/kết quả
  quan sát; tool thực hiện chức năng theo contract. Bộ phân loại MIME đơn giản là tool.
- **Hai dataset:** MultiModalQA kiểm câu hỏi/bằng chứng văn bản-ảnh-bảng;
  RAGTruth kiểm nội dung không được nguồn hỗ trợ. Hai bộ này không chứng minh
  hiệu quả cá nhân hóa, tiếng Việt, audio hoặc cải thiện điểm học tập.
- **Tự chủ:** quyết định thực thi trong policy đã cho; những thay đổi cần sự
  đồng ý không được tự thực hiện. Có cơ chế từ chối khi thiếu nguồn/hết budget.
- **Kết quả:** tách test chức năng, pilot dev và benchmark held-out. Không gọi
  tám cấu hình nội bộ là năm mô hình paper đã tái lập; không gọi LLM tự chấm là chuyên gia.

Nếu chưa có bằng chứng vượt baseline, trình bày đó là kết quả chưa xác nhận hoặc
kết quả âm, cùng lỗi quan sát và bước thực nghiệm còn thiếu. Trao đổi thẳng với
giảng viên về điều kiện thực nghiệm chưa đáp ứng, không che bằng số lượng test.
