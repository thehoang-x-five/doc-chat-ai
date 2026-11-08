# TUẦN 10 - BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.  
**Ngày cập nhật:** 31/10/2026; tiến độ giai đoạn 25–31/10.

## 1. Góp ý của giảng viên

Cập nhật tên đề tài trên ELIT cho cụ thể, phù hợp với nội dung đã thực hiện; làm rõ mô tả tóm tắt và đóng góp chính. Nhóm đã chuẩn bị tên gắn với hệ thống TheDocAI, giữ ba trọng tâm: đa tác tử tự chủ có kiểm soát, phân tích học liệu đa phương thức và hỗ trợ quyết định học tập dựa trên bằng chứng.

## 2. Công việc đã thực hiện

Tiếp nối tuần 9, tuần này tập trung hoàn thiện và kiểm chứng hệ thống, chưa chạy thêm benchmark nghiên cứu mới.

- Sửa lưu sổ tay và tiến độ học tập khi có thao tác đồng thời; kiểm quyền, lưu/reload và tải nội dung trên quiz, flashcard, kế hoạch và đề cương đã sinh.
- Hoàn thiện kiểm nguồn, số chủ đề và hiển thị công thức của đề cương. Sửa Chat nhận nhầm citation khi hai nguồn cùng tên nhưng khác phần mở rộng; ngăn dữ liệu hồ sơ cũ ghi đè sau đổi tài khoản hoặc đăng xuất.
- Nâng storyboard tới v14, kiểm bản dịch giữ đúng số liệu, ghép lời dẫn trọn câu và chia cảnh phù hợp. Bổ sung kiểm ảnh chỉnh sửa không làm mất chi tiết lớn; đồng bộ policy ảnh và cache MP4, chưa coi sửa từng bước là đã tạo video hoàn chỉnh.
- Rà mã nguồn, ERD và báo cáo giữa kỳ; lập lộ trình nâng cấp có tiêu chí kiểm chứng. Bổ sung kiểm đầu vào, phân quyền và giao diện; sửa hẹp sơ đồ Chat/Agent theo cơ chế thực thi.

## 3. Kết quả

| Nội dung | Kết quả |
|---|---|
| Kiểm kỹ thuật | Backend snapshot v21: 1.809 đạt, 2 bỏ qua. Sau sửa hẹp planner: 257 kiểm media contract đạt, không chạy lại ba kiểm encode chậm. Frontend cuối nhóm citation: 75/75, lint/typecheck/build đạt. Không cộng các lượt giao nhau |
| Sổ tay và đề cương | Sổ tay: 12 kiểm API đạt sau sửa race. Đề cương retry sinh thật DONE; browser 18/18 kiểm cấu trúc/tiến độ và lượt trình bày bổ sung 20/20 đạt |
| Trích dẫn và giao diện | Browser Chat đã lưu: 172/172 kiểm trên 20 tổ hợp hiển thị; Settings 25/25 đạt. Không có lượt sinh AI hoặc chấm entailment mới từ các kiểm này |
| Nghiệm thu | 125/644 tiêu chí đạt; 3 FAIL, 7 BLOCKED và 509 chưa nghiệm thu đầy đủ, gồm 273 tiêu chí có kiểm một phần. Số test không thay số tiêu chí nghiệm thu |
| Video | Retry mới nhất vẫn ERROR, 1/15 ảnh đạt policy hiện hành; chưa có MP4 mới. Kiểm cache cũ 10/10 đạt, nhưng không thay kết quả tạo video |

Các kết quả MultiModalQA, RAGTruth và Cognitive Tutor tiếp tục thuộc lượt đo ngày 23/10 đã trình bày ở tuần 9. Hồi quy phần mềm tuần này không chứng minh điểm nghiên cứu hoặc hiệu quả học tập đã tăng.

## 4. Hạn chế và phần tiếp tục

Video chưa hoàn tất; dependency và gate bảo mật/vận hành vẫn còn phần chưa đạt. Fusion đa phương thức và false positive của Critic cần được cải thiện, đo lại trên tập phù hợp; chưa có đánh giá chuyên gia hoặc bằng chứng learning gain.

Tuần tiếp theo, nhóm xác nhận tên/mô tả với giảng viên, tiếp tục sửa video và dependency; triển khai telemetry bền vững, chuẩn bị nâng cấp lựa chọn kênh đa phương thức và bộ tác vụ tích hợp từ phân tích nguồn đến quyết định học tập. Cấu hình và cách chấm được khóa trước thực nghiệm; tài liệu được cập nhật theo đúng phiên bản source.

**Minh chứng:** [Campaign](../acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md), [Study follow-up](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md), [ledger nghiệm thu](../../../server/evaluation/results/final_verification_campaign/20261025_three_batches/case_ledger.json), [lộ trình nâng cấp](../midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md).
