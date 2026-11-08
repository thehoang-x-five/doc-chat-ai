# Hướng dẫn bàn giao ngày 23/10/2026

Bổ sung hồ sơ ngày 24/10; số liệu quyết định học tập đo ngày 23/10 được giữ
nguyên, không đổi ngày hoặc gộp với các lần kiểm khác.

## Hồ sơ

**Cập nhật quyết định/nguồn Chat:** đọc trước
`LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md` và
`docs/research/LEARNING_DECISION_PROTOCOL.md`. Word tuần 9 cập
nhật xuất tên `_v2.docx`; không dùng Word/ZIP cũ như bằng chứng cho code mới.
ZIP bổ sung `THEDOCAI_DECISION_SUPPLEMENT_2026_10_23.zip` tách khỏi ZIP snapshot
ban đầu, giữ prediction, nguồn cấu hình và báo cáo, không kèm dữ liệu thô/key.

1. `WEEK_09_RESEARCH_PROGRESS_REPORT_v2.docx`: báo cáo tiến độ ngắn đã bổ sung quyết định học tập.
2. `SUBMISSION_STATUS_2026_10_23_v2.docx`: tổng hợp kiến trúc, kiểm thử, thực nghiệm,
   ba biểu đồ và hạn chế; bản Markdown cùng tên có liên kết để tra cứu.
3. `THEDOCAI_PAPER_REVIEW_MATRIX.xlsx`: danh mục 60 paper, 15 bài đọc chi tiết,
   năm mục mô hình và ba dataset (thêm lịch sử Cognitive Tutor). Danh mục không phải bằng chứng đã tái lập.
4. `THEDOCAI_SUBMISSION_2026_10_23.zip`: hồ sơ, mười flow PlantUML, số liệu,
   prediction chọn lọc và MP3/MP4 demo từ 21/10. `submission_manifest.json`
   trong ZIP có SHA-256 từng file; file `.zip.sha256` kiểm toàn gói.
5. `LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.docx` và
   `THEDOCAI_DECISION_SUPPLEMENT_2026_10_23.zip`: báo cáo bổ sung, số liệu
   quyết định, cấu hình, regression và nguồn code liên quan. Gói bổ sung không
   phải toàn bộ source có thể chạy độc lập. Dataset gốc và prediction cấp tương
   tác Cognitive Tutor được giữ cục bộ; tải lại bằng revision/checksum trong protocol.

ZIP không bao gồm toàn bộ source, database, ảnh dataset thô, `.env`, key hoặc
phiên đăng nhập. Nộp mã nguồn từ repo `doc-chat-ai` riêng theo yêu cầu môn học;
working tree còn thay đổi chưa commit, không coi HEAD cũ là bản source đã kiểm.
Không đưa thông tin xác thực vào repo hoặc màn hình trình chiếu.

## Chạy và trình diễn

- Theo `docs/INSTALLATION.md`; ứng dụng cục bộ: `http://localhost:5173`.
- Kiểm tra Docker và quota trong Cấu hình AI. Dùng kho đã Enriched; hỏi có
  citation rồi mở nguồn, mở trace, thử từ chối khi thiếu nguồn và xem một Quiz.
- Video/audio trong gói là đầu ra lưu từ 21/10, đã tải và giải mã, không phải
  video vừa sinh bởi renderer mới. Có thể dùng làm phương án demo dự phòng.
- Kịch bản 8-10 phút: `docs/research/FINAL_WEEK_DEMO_AND_DEFENSE.md`.

## Kết luận phải giữ đúng

Backend 1.416 đạt/1 bỏ qua là kiểm kỹ thuật, không phải mọi đầu ra đều đúng.
Lượt Chat cũ còn kết luận quá rộng trên metadata; bản sửa sau đó có regression
riêng, chưa chạy lại toàn bộ API. RAGTruth test subset
F1 50%, MultiModalQA dev fusion Recall@5 65,17% thấp hơn text 68,89%; chưa
chứng minh vượt baseline, chưa đủ năm paper reproductions hay đánh giá hiệu
quả học tập cá nhân. Replay lịch sử và 32 tình huống ràng buộc mới không thay
nhãn chuyên gia hoặc learning gain. Phiếu AI không được ghi thành người thật chấm mù.

Toàn bộ lượt lỗi và retry gốc được giữ trong `server/evaluation/results/`.
Các bản `public_chat_*.json` trong gói đã bỏ thông tin thành viên/tài khoản,
giữ output, checks và citation; không thay điểm hoặc gộp các lượt thành pass.
