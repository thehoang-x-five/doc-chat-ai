# TUẦN 9 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.  
**Ngày cập nhật:** 24/10/2026; số liệu thực nghiệm đo ngày 23/10.

## 1. Góp ý của giảng viên

Tiếp tục góp ý trước, nhóm cần thực nghiệm trên các bộ dữ liệu đã chọn để kiểm chứng những cải tiến đề xuất, đối sánh trong cùng điều kiện và trình bày kết quả có bằng chứng.

## 2. Công việc đã thực hiện

- Sửa Chat hiển thị nguồn không được câu trả lời dẫn, trỏ nhầm số nguồn và bảng cắt dở. Bổ sung chặn kết luận phủ định toàn tài liệu khi chưa kiểm đủ nguồn.
- Hoàn thiện quyết định học tập: tôn trọng chủ đề, thời gian học ngắn và làm trơn trạng thái khi có ít lần làm bài. Điểm đề xuất được ghi là điểm heuristic, không phải xác suất thành công.
- Bổ sung dữ liệu lịch sử Cognitive Tutor; chia train/dev/test theo người học, dự đoán đáp án tiếp theo trước khi cập nhật lịch sử. Đối sánh sáu cách ước lượng trạng thái và bốn cách chọn hành động.
- Chạy kiểm chứng trên RAGTruth, truy hồi trên MultiModalQA và đối sánh cục bộ cùng model. Lưu cấu hình, prediction, lỗi và checksum; cập nhật bảng paper/dataset và sơ đồ theo code.

## 3. Kết quả

| Nội dung | Kết quả |
|---|---|
| Kiểm kỹ thuật | Snapshot trước bổ sung: backend 1.416 đạt/1 bỏ qua, frontend 36/36, browser 16/16. Sau sửa quyết định/nguồn: 104 test liên quan đạt; lượt chốt 55/55, 7/7 test citation mới, TypeScript/lint/build đạt. Không cộng các lượt giao nhau |
| Cognitive Tutor | 16.857 tương tác, 587 người học, 12 kỹ năng; test 3.200 tương tác/118 người. Brier của cách tính cũ 0,2763; Beta 0,2328; logistic 0,2152 (thấp hơn tốt hơn) |
| Chọn hành động học | 32 tình huống ràng buộc development: Agent/ranker 32/32, LLM cố định 29/32, weakest-only và due-first cùng 4/32. Không lỗi provider; bản ranker cuối kiểm riêng vẫn 32/32 |
| RAGTruth, 30 response test | Precision 35,71%; Recall 83,33%; F1 50,00%; báo nhầm 9/24 mẫu âm, không lỗi provider |
| MultiModalQA, 140 câu dev | Recall@5: BM25 65,83%; vector/kết hợp văn bản 68,89%; thêm ảnh/bảng 65,17%. Đủ 1.266 ảnh, không thiếu file |
| Đối sánh cục bộ | Tám cấu hình trên cùng ba câu: đủ 24 output, không lỗi provider; chưa đủ để kết luận phương pháp nào tốt hơn |
| Audio/video | MP3 370,872 giây và MP4 241,084 giây/15 ảnh đã tải, giải mã từ lượt 21/10. Không gán file cũ cho renderer mới |

Beta giảm sai số so với cách tính cũ nhưng chưa tốt bằng logistic. 32 tình huống
đo việc tuân thủ chủ đề/thời lượng/policy, không phải nhãn hành động tối ưu của
chuyên gia. Truy hồi đa phương thức cải thiện ở nhóm ảnh nhưng chưa cải thiện
chung; bộ kiểm chứng còn báo nhầm. Các lượt được giữ riêng, không gộp thành
một benchmark toàn hệ thống hoặc chứng minh kiến trúc vượt các paper.

## 4. Hạn chế và phần tiếp tục

Nhóm đã có sản phẩm và thực nghiệm cho ba phần: truy hồi đa phương thức, kiểm
chứng và hỗ trợ quyết định học. Chưa có thử nghiệm chứng minh người học tiến
bộ hơn, nhãn chuyên gia hoặc tái lập đủ năm mô hình paper. Video renderer mới
chưa có lần xuất đầy đủ sau sửa do quota ảnh. Phần còn lại cần bổ sung bằng
chứng đánh giá độc lập; không dùng kết quả tự chấm để thay thế.

**Minh chứng:** [Tổng hợp](../submission/SUBMISSION_STATUS_2026_10_23.md), [bổ sung quyết định/nguồn](../history/LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md), [protocol quyết định](../../research/LEARNING_DECISION_PROTOCOL.md). Prediction và manifest tại `server/evaluation/results/20261023_*`.
