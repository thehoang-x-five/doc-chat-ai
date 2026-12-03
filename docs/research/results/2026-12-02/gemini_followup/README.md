# Đo lại truy hồi và Gemini ngày 02/12/2026

Bản sửa ngăn ảnh/bảng chiếm hết top-5 khi cả tìm kiếm từ khóa và vector đều
xếp một đoạn văn bản vào top-3. Chỉ thay một nguồn có loại bị lặp; giữ nguồn
ảnh/bảng duy nhất, phạm vi tài liệu, top-k và kiểm chứng trích dẫn. Bản sửa
không ghi đè kết quả của cross-encoder hoặc truy hồi yêu cầu riêng ảnh/bảng.

## Kết quả đã đo

| Phép kiểm | Kết quả | Phạm vi |
| --- | --- | --- |
| Chọn lại nguồn từ thứ hạng đã lưu | Recall@5: 65,82% → 74,68%; 68 câu tăng, 5 câu giảm | 420 câu phát triển; replay, không phải truy hồi mới toàn kho |
| Nhóm ảnh và bảng | Recall@5: 70,36% → 68,45% | Kết quả bất lợi cần giữ khi đánh giá bản sửa |
| Truy hồi sản phẩm đọc-only | Sáu kết quả giữ đúng phạm vi và top-k | Ba yêu cầu × hai phiên bản; không đo chất lượng đáp án |
| Kiểm tra riêng bản sửa và kế hoạch câu hỏi | 10/10 đạt | Kiểm thử phần mềm, có kiểm nguyên vẹn UTF-8 và tập ứng viên |
| Hồi quy rộng | 148/150 đạt | Hai bài còn lại cũng thất bại trước sửa; giữ cả hai biên nhận XML |
| QA Gemini sau sửa | Chưa có đáp án để chấm | Lần gửi đầu bị HTTP 429; không thay số QA cũ |

Khoảng tin cậy bootstrap theo câu hỏi cho mức tăng Recall@5 là
6,67–11,08 điểm phần trăm, dùng seed 20261202 và 2.000 mẫu. Tập phát triển
đã được dùng để phân tích lỗi nên không diễn giải đây là kết quả holdout.

## Trạng thái cloud

Ba cohort đã gửi tổng cộng **24 yêu cầu sinh nội dung**. Gemini Tiered Daily
gửi 20 lần rồi dừng sau ba HTTP 503 liên tiếp; Flash Lite Daily gửi ba lần,
đều HTTP 503. Flash Lite Production sau sửa gửi một lần và nhận HTTP 429
`RESOURCE_EXHAUSTED`. Không retry, đổi tài khoản hay ghép kết quả model/endpoint.

Metadata của mười tài khoản vẫn báo đủ điều kiện trước lượt Production;
con số đó không chứng minh yêu cầu sinh nội dung sẽ thành công. Chưa có dữ
liệu để kết luận tất cả tài khoản đều hết quota hoặc xác định thời điểm reset.
Thời gian chọn mẫu và thống kê có seed; đầu ra dịch vụ LLM không được coi là
hoàn toàn tất định chỉ vì đặt temperature bằng 0.

Danh sách ca chưa thử nằm trong `cloud/flashlite_production/remaining_work.json`.
Sau khi model dùng được, tiếp tục ca chưa thử bằng cùng model và phiên bản
đã khóa. Ca đã lỗi giữ nguyên; chạy phục hồi phải là đợt riêng được ghi nhận.
Trần đợt hiện tại là 800 lần gửi vật lý, đã dùng 24; token/tool/deadline của
từng lượt sản phẩm không được tăng theo trần đợt.

## Chạy lại phép đo không dùng API

Từ thư mục này, chạy:

```powershell
python code/evaluate_anchor_candidate.py --source inputs/retrieval_predictions.jsonl --candidate code/hybrid_retriever_service.py --output replay_reproduced
python code/plot_anchor_replay.py replay_reproduced/summary.json replay_reproduced/per_modality.png
python -m unittest discover -s code -p "test_*anchor*.py" -v
```

Python chuẩn đủ cho phép replay. Vẽ biểu đồ cần matplotlib và numpy. Nhãn
đáp án chỉ được dùng để chấm sau khi chọn nguồn; không dùng chọn nguồn.
`manifest.json` lưu SHA-256 của mã, dữ liệu và biên nhận.

Mã cloud trong `code/cloud_campaign.py` dùng runtime thực nghiệm và các
harness đã khóa trên máy, cùng tài khoản được cấp quyền của ứng dụng; không
chứa khóa API và không tự chạy khi mở tài liệu. Các kết quả cloud, replay,
kiểm thử phần mềm và phân tích lỗi Critic lịch sử được lưu riêng.

Phân tích 38 false-positive response của Critic cũ có 36 claim bị đánh dấu
contradicted, 47 insufficient và 8 unverifiable. Đây là phân tích đầu ra cũ,
không phải phép đo Critic mới hoặc lý do để đổi nhãn/bỏ gate kiểm chứng.
