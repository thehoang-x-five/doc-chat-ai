# Bài tự luyện thư viện mini

Bài luyện chuẩn do nhóm demo soạn thủ công trước phiên trình bày. Chưa có bài
làm, điểm số hay kết luận năng lực người học. Không ghi đây là quiz đã chấm.

## Câu hỏi

1. Reader có 2 Loan mở có thể mượn thêm một Copy available không? Nếu có 3 thì sao?
2. Mượn ngày 26/11/2026 lúc 09:00 +07:00 thì hạn trả là thời điểm nào?
3. Vì sao Loan gắn Copy còn Reservation gắn Book?
4. LibraryAdmin có mặc nhiên được xác nhận mượn/trả theo PERM-1.2 không?
5. Khi thấy DRAFT-0.3 ghi 5/21 và POL-1.2 ghi 3/14, cần trình bày thế nào?
6. Có thể kết luận tiền phạt bằng 0 từ ô trống DATA-R3 không?

## Hướng đối chiếu, không phải kết quả đánh giá

1. Có thể từ 2 lên 3; ở 3 phải từ chối theo POL-02, REQ-02.
2. 10/12/2026 lúc 09:00 +07:00 theo REQ-06 AC-03.
3. Copy là bản vật lý được cho mượn; đặt chỗ xếp hàng ở cấp đầu sách theo REV-02.
4. Không, PERM-03 ghi false; không suy quyền từ tên vai trò.
5. Nêu hai phiên bản, nháp đã bị thay thế, chính sách hiện hành là 3/14 theo POL-02.
6. Không. Null là chưa quyết định, không phải số 0 theo DATA-R3 và REV-04.

Chỉ phát sinh bài làm/đánh giá khi người dùng thực sự thực hiện luồng luyện tập
của ứng dụng. Tài liệu này không tạo StudyQuizSet, LearningObservation hay LearnerMastery.
