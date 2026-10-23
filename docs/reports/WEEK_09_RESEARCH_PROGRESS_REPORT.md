# TUẦN 9 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ trong việc ra quyết định và phân tích dữ liệu đa phương thức  
**Ngày cập nhật:** 23/10/2026

## 1. Góp ý của giảng viên

Tiếp tục góp ý trước, nhóm cần thực nghiệm trên các bộ dữ liệu đã chọn để kiểm chứng những cải tiến đề xuất, đối sánh trong cùng điều kiện và trình bày kết quả có bằng chứng.

## 2. Công việc đã thực hiện

- Kiểm tra lại hỏi đáp có nguồn, phân quyền và giao diện máy tính/điện thoại. Sửa lỗi trích dẫn thừa, hàng bảng chưa được kiểm chứng và câu trả lời có bảng bị cắt dở.
- Hoàn thiện kiểm tra xuất podcast/video, lưu kết quả và truy vết lỗi. Phân biệt file media đã xuất với ảnh mẫu và kết quả kiểm thử bằng dữ liệu giả lập.
- Chạy bộ kiểm chứng trên 30 nguồn QA khác nhau từ tập test RAGTruth; cố định model, prompt, dữ liệu và lưu từng dự đoán. Không dùng nhãn test để sửa bộ kiểm chứng sau phép đo.
- Chạy đối sánh tám cấu hình trên cùng ba câu hỏi cục bộ và cùng model; kiểm lại truy hồi văn bản, ảnh, bảng trên MultiModalQA. Đây là các phép đo thành phần và chạy thử, chưa phải benchmark toàn hệ thống.

## 3. Kết quả

| Nội dung | Kết quả |
|---|---|
| Backend sau bản vá cuối | 1.416 test đạt, 1 bỏ qua, không test lỗi; code/test giữ nguyên trong lượt. Gồm kiểm dựng MP4 bằng FFmpeg; ca bỏ qua cần bật riêng live podcast |
| Frontend và browser | TypeScript, lint, build đạt; 36/36 test frontend, 16/16 màn browser đạt trong phạm vi đã thử |
| Chat kiểm lại ba ca | 1/3 đạt tiêu chí script, không lỗi SSE. Bảng tổng hợp không còn cắt dở nhưng chỉ trả phần xác minh được; ca CSV còn kết luận quá rộng về metadata; prompt ảnh cũ gán sai địa danh |
| Kiểm riêng ảnh sau sửa prompt test | 1/1 đạt tiêu chí mô tả logo và tháp bên hồ, hai nguồn, 72,9 giây; không gộp với lượt ba ca trên hoặc coi là mọi chi tiết đều đúng |
| RAGTruth, 30 response test | Precision 35,71%; Recall 83,33%; F1 50,00%. Phát hiện 5/6 mẫu dương, báo nhầm 9/24 mẫu âm; không lỗi provider |
| Đối sánh cục bộ | Đủ 24 output trên tám cấu hình, không lỗi provider; có hai câu bị từ chối. Ba câu chưa đủ để kết luận phương pháp nào tốt hơn |
| MultiModalQA, 140 câu dev | Đủ 1.266 ảnh, không thiếu file, code giữ nguyên. Recall@5: BM25 65,83%; vector và kết hợp văn bản 68,89%; thêm ảnh/bảng 65,17% |
| Media đã kiểm | MP3 370,872 giây và MP4 241,084 giây/15 ảnh từ lượt 21/10; đã tải và giải mã. Không gán file cũ cho renderer mới |

Các số liệu tổng thể trong bảng là snapshot bàn giao, không phải chạy lại toàn
project sau mỗi sửa media. Follow-up explainer ngày 23/10 có **369 test phạm vi
đạt, 1 live opt-in bỏ qua**, planner V8 đã kiểm với CloudCode và bản xem thử chữ
dùng lại minh họa. Chưa tạo/xuất lại video V8 đầy đủ vì quota ảnh; xem
[báo cáo explainer](./LESSON_EXPLAINER_FRAMES_2026_10_21.md). Không thay số liệu
MP4 cũ hoặc benchmark trong bảng bằng kết quả fixture/ảnh dùng lại.

Bộ kiểm chứng phát hiện được nội dung thiếu căn cứ nhưng còn báo nhầm. Độ đúng tổng thể trên 30 mẫu là 66,67%, thấp hơn cách luôn chấp nhận 80% do dữ liệu lệch lớp. Truy hồi đa phương thức cải thiện ở nhóm ảnh nhưng giảm ở nhóm văn bản; kết quả tổng thể chưa tốt hơn baseline. Nhóm chưa có cơ sở khẳng định kiến trúc vượt các mô hình trong paper.

## 4. Hạn chế và phần tiếp tục

Nhóm đã có sản phẩm tích hợp và kết quả kiểm thử để trình diễn, nhưng chưa hoàn thành đối sánh held-out toàn hệ thống hoặc tái lập đủ năm mô hình paper. Hai dataset hiện đo truy hồi và kiểm chứng; chưa đánh giá hiệu quả quyết định học tập cá nhân. Đánh giá bằng AI được ghi riêng, không thay nhãn người chấm độc lập. Phần tiếp theo là hoàn thành các phép đo còn thiếu và phân tích nguyên nhân báo nhầm, không mở rộng thêm tính năng.

**Minh chứng:** [Báo cáo chốt và thực nghiệm](./SUBMISSION_STATUS_2026_10_23.md), [bàn giao chi tiết](./FINAL_HANDOFF_2026_10_21.md), [protocol](../RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md). Các prediction, lỗi và manifest được giữ tại `server/evaluation/results/20261023_submission_*`.
