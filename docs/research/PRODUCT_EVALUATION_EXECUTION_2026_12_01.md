# Tiến độ kiểm chứng sản phẩm

## Bản sửa hiện hành

- CloudCode giữ hướng dẫn `system` trong `systemInstruction`, không ghép vào câu hỏi người dùng.
- Agent nhận phản hồi sửa đúng lỗi lời dẫn trước JSON; parser vẫn từ chối phần thừa, không tự cắt để chạy tool.
- Lần xin thêm bước/tool/replan bị từ chối không được tính là công việc đã thực hiện.
- Scheduler nhận diện cả công cụ truy hồi native và giữ đủ bước đọc skill, tìm nguồn, trả lời, kiểm chứng trước khi giao việc.

Đã chạy 11 kiểm tra request CloudCode, 7 kiểm tra giao thức, 9 kiểm tra parser,
8 kiểm tra cô lập lỗi, 14 kiểm tra ngân sách và 14 kiểm tra bộ chạy. Các kiểm tra này không phải điểm QA
hoặc bằng chứng Team ổn định trên nhiều nhiệm vụ. API và worker Agent đã nạp source;
13 dịch vụ healthy và hai endpoint health trả 200.

## Kết quả ca thật mới nhất

Ca 8 bước sau sửa tiền tố đã đi qua schema repair và tạo ba task, nhưng hết bước.
Ca riêng tiếp theo dùng **20 bước**, nằm trong mức tăng người dùng duyệt và trần API;
không sửa giới hạn mặc định 8 bước hoặc các trần 64k input/10k output/8 tool/240 giây.

Ca xác nhận cô lập lỗi giữ 20 bước: **execution_incomplete**; task: **{'deferred': 2, 'failed': 1}**.
Ca này gửi **10 lần Opus**, mã lỗi kết thúc **['MAX_INPUT_TOKENS']**;
nhà cung cấp báo **56283 token vào / 6705 token ra**.
Đây là tổng sử dụng đã quan sát, không bao gồm token ước tính cho lần gọi bị chặn trước khi gửi.
Một phản hồi thành viên là giới hạn do chưa kiểm chứng được, không phải đáp án đã đạt yêu cầu.
Chưa có ASSISTANT cuối được công bố. Chưa chứng minh riêng nhánh cô lập `AGENT_ACTION_INVALID`
được kích hoạt trong ca mới này; chỉ ghi nhận lỗi cục bộ không ngăn trưởng nhóm thực hiện hành động sau đó.
Chi tiết phản hồi, trạng thái task và lần gọi nằm trong biên nhận JSON. Chưa chấm
chất lượng độc lập hoặc xác nhận toàn bộ yêu cầu dựa riêng vào trạng thái thực thi.

Bộ đếm cộng dồn: **73/300**, còn **227**. Riêng ca xác nhận mới gửi 10 lần.
Các cohort bổ sung từ snapshot 46 đến bản cập nhật này có tổng cộng 27 lần gửi.
Các cohort giữ riêng; không trộn điểm của cấu hình 8 và 20 bước hoặc thay lần lỗi bằng lần tốt hơn.
Hai lượt sau sửa CloudCode dùng cùng model và tài khoản định tuyến đã băm như lượt
Chat thành công trên UI, đều HTTP 200. Không có căn cứ kết luận mọi tài khoản hết quota.

## Phần còn lại

- [ ] Chốt pilot đủ cấu hình và chấm từng yêu cầu theo nguồn.
- [ ] Giảm ngữ cảnh lặp; dành đủ input/output cho review thành viên và phần tổng hợp cuối trong cùng trần gốc.
- [ ] Đối sánh RAG–Agent–Team cùng model, nguồn và ngân sách đã khóa; sau đó ablation phối hợp.
- [ ] Kiểm chứng Beta theo đơn vị quiz và thu nhận đánh giá đề xuất độc lập.
- [ ] Duyệt học liệu/đề, tuyển người tự nguyện và đo trước/sau/48 giờ; hiện chưa có người tham gia mới.
- [ ] Cập nhật Excel, báo cáo, slide bằng kết quả thực đo hợp lệ.

Điểm benchmark cũ và số liệu Excel không được sửa trong đợt sửa lỗi này.
Một bài chẩn đoán thật 4/5 không phải nghiên cứu tiến bộ học tập.

[Biên nhận mới](results/2026-12-01/product_execution_update.json) ·
[Kế hoạch và rubric](PRODUCT_EVALUATION_TASKS_2026_12_01.md)
