# Trạng thái thực nghiệm sản phẩm

## Đã thực hiện

- [x] Khóa câu hỏi nghiên cứu, rubric pilot và bộ đếm chung.
- [x] Kiểm tra tám học liệu sẵn sàng, bốn Agent và nhóm sản phẩm thật.
- [x] Chạy các pilot qua API có xác thực, DB và model Opus thật; lưu riêng từng cohort.
- [x] Bổ sung giới hạn đầu ra mỗi lần gọi và phản hồi sửa schema có vị trí lỗi.
- [x] Nạp source vào API/worker Agent; 13 dịch vụ healthy và hai health endpoint trả 200.
- [x] Tái kiểm chứng 16.857 dự đoán người học cũ bằng 43 kiểm tra offline.
- [x] Chuẩn bị protocol, lịch phân bổ và cấu trúc dữ liệu cho nghiên cứu 16 người.

## Chưa đạt điều kiện chạy đối sánh chính

- [ ] Giải quyết lỗi action JSON của Agent/Team. Ca Team xác nhận sau sửa vẫn chưa hoàn tất.
- [ ] Xác định nguyên nhân lỗi stream RAG thật; fixture timeout riêng không tái hiện đầy đủ lỗi này.
- [ ] Hoàn tất pilot đủ cấu hình, chấm chất lượng và khóa quy mô theo chi phí thực tế.
- [ ] Chạy đối sánh RAG–Agent–Team cùng model, nguồn và ngân sách, sau đó ablation phối hợp.
- [ ] Đánh giá Beta đúng đơn vị quiz và thu nhận đánh giá đề xuất độc lập.
- [ ] Người chuyên môn duyệt đề/học liệu; tuyển tự nguyện và đo người học thật trước/sau/48 giờ.

## Lượt dò giao thức cuối

Đã thực hiện đúng một lần gọi được duyệt riêng. Opus trả HTTP 429 trước khi có
action, nên không có thêm bằng chứng về tiền tố JSON và không có điểm chất lượng.
Không tự gửi lại, đổi model hoặc kết luận toàn bộ tài khoản hết quota.

Bộ đếm cộng dồn là **46/300**, còn 254 lần trong trần cho phép. Trần cho phép
không phải quota sẵn có. Một request trước đó bị ngắt và không có usage đầy đủ;
không được coi lượng sử dụng chưa biết là bằng không.

Các JSON kết quả từng cohort và điểm benchmark cũ được giữ nguyên. Chưa có bằng
chứng mới để khẳng định Team vượt RAG hoặc cá nhân hóa làm người học tiến bộ.

[Kế hoạch và rubric](PRODUCT_EVALUATION_TASKS_2026_12_01.md) ·
[Biên nhận hiện tại](results/2026-12-01/product_evaluation_current.json)
