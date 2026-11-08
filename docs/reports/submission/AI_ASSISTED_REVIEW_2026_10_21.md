# Rà soát nội dung bằng AI - 21/10/2026

**Bổ sung kiểm tra:** 23/10/2026. Nhãn gốc đã khóa giữ nguyên, không chấm lại theo kết quả sau sửa.

## Phạm vi

Theo yêu cầu của nhóm, trợ lý lập trình đã đọc nguồn và chấm 32 mẫu trong gói
phiếu. **Đây không phải chấm mù độc lập, đánh giá của người thật hoặc chuyên gia.**
Trợ lý đã tham gia sửa hệ thống và biết điểm tổng hợp trước đó. Không dùng key
gold để chọn nhãn; chỉ mở key sau khi đã lưu nhãn và hash. Không sửa nhãn theo
gold sau đối chiếu. Hai phiếu gốc và ZIP gửi thành viên vẫn giữ nguyên, chưa chấm.
Nhãn chuẩn có sẵn của dataset vẫn là cơ sở chấm thực nghiệm; không dùng lượt
đánh giá AI để thay gold. Rà soát người thật là phép kiểm bổ sung, không có nghĩa
phải gán nhãn lại toàn bộ hai dataset đã có đáp án chuẩn.

## Kết quả

| Bộ mẫu | Có nội dung thiếu căn cứ | Chưa phát hiện nội dung thiếu căn cứ | Chưa phân xử |
|---|---:|---:|---:|
| 20 câu RAGTruth | 10 | 8 | 2 |
| 12 câu Chat | 4 | 7 | 1 |

Nhãn thứ hai không đồng nghĩa câu trả lời hoàn chỉnh hoặc mọi citation đều đúng.
Ví dụ RAGTruth `review-0008` trả lời lạc sang câu hỏi về "bear"; đó là lỗi phù hợp
yêu cầu, dù phần nhận xét về các passage không bị chấm là factual unsupported.

Sau khi khóa nhãn, đối chiếu RAGTruth trên **18 mẫu đã phân xử**: đồng thuận
**12/18**, Precision **0,60**, Recall **0,75**, F1 **0,667**. Có 6 bất đồng với
dataset và 2 mẫu uncertain bị loại khỏi phép tính. Đây là điểm của **người chấm AI
so với nhãn dataset**, không phải điểm Critic của sản phẩm và không thay thế F1
0,80 từ pilot trước. Không có gold độc lập cho 12 câu Chat, nên không báo accuracy.

Các bất đồng: `review-0003`, `0008`, `0010`, `0014`, `0015`, `0016`. Chúng liên
quan đến gán nhầm chủ ngữ, ví dụ suy diễn, câu trả lời lạc đề và chi tiết không
hiện trong passage. Không tự kết luận nhãn dataset sai. Cần người thật phân xử
nếu sử dụng kết quả này trong luận văn.

## Vấn đề phát hiện

| Ca Chat | Vấn đề cần xử lý |
|---|---|
| 0002 | Đếm mỗi lớp có nguồn; metadata chỉ nói "one class", chưa nêu tên lớp tách tuyến tính. Prompt thử cũ còn mâu thuẫn giữa "chỉ CSV/XLSX" và yêu cầu metadata. |
| 0006 | Suy từ một số đoạn sang khẳng định toàn học liệu không có SVM/Decision Tree; bỏ qua ví dụ LogisticRegression trên Iris đã có trong ngữ cảnh trước. |
| 0008 | Suy từ một đoạn scaling sang khẳng định toàn tài liệu không có thuật toán tối ưu; cần giới hạn kết luận ở những đoạn đã truy hồi. |
| 0012 | Nhãn "Source 3" không khớp citation [2]; tên địa điểm không được metadata xác nhận. Ảnh thật đã được xem, không chỉ đọc OCR. |
| 0010 | LLM-only: phát biểu bảo đảm hình dạng hàm mất mát/cực trị cần kiểm tra chuyên môn; thiếu citation không tự nó là lỗi ở mode này. |

## Thay đổi kỹ thuật

- Công cụ `research_audit` xuất CSV/manifest riêng cho AI, không ghi kết quả AI
  vào `human_review.json`; yêu cầu ID đầy đủ, lý do và trích nguyên văn câu bị chấm.
- Critic v7 coi khẳng định phủ định về toàn tài liệu là mệnh đề factual cần kiểm
  chứng. Lời nêu giới hạn của các đoạn truy hồi vẫn là limitation. Không đổi verdict
  thiếu nguồn thành supported.
- Kiểm live v7 phát hiện lời "không thể khẳng định toàn tài liệu không có X"
  bị coi nhầm là phủ định factual. Critic v8 sửa phạm vi phủ định và phân loại
  hướng dẫn phương pháp nhận diện ảnh; không đổi nhãn các output v7 đã lưu.
- Prompt Draft/Critic v8 và RAG nhấn mạnh giới hạn coverage, không gán tên cho
  lớp chưa được xác định và không xác nhận địa điểm chỉ dựa vào giống hình.
  Chat cache policy v7 tránh tái dùng phản hồi theo policy cũ.
- Sửa prompt/selection của ca thử bảng để nêu rõ CSV/XLSX + metadata và không
  âm thầm kéo HTML/TXT vào phép thử đó. Các output cũ giữ nguyên.

Không thay API/SSE schema, migration, quyền truy cập hoặc giao diện trong lượt
sửa này. Inventory, mode matrix và hai flow Chat/Agent được đồng bộ theo code.

Kết quả test và live sau sửa được ghi ở [báo cáo bàn giao](FINAL_HANDOFF_2026_10_21.md).
Nhóm regression liên quan đạt 215 test, ca phạm vi bảng đạt 7 test. Full suite
bổ sung có 2 timeout FFprobe và source thay đổi trong lượt; hai ca media kiểm
lại riêng đều đạt, không gộp thành một full suite sạch.
Bản cuối Critic v8 được kiểm bằng nhóm gộp có 226 test đạt, không cộng các bộ
giao nhau. Hai flow Chat/Agent qua kiểm cú pháp; không thay cho kiểm mọi nhánh live.
Prompt hoặc regression đạt không bảo đảm mọi đầu ra LLM sẽ tuân thủ; chưa được
phép tuyên bố đã sửa toàn bộ lỗi nội dung hay đạt benchmark chính thức.

Kiểm riêng một câu CS229/scaling với Critic v8 ngày 23/10 đạt tiêu chí script,
108,8 giây, source không đổi. Đoạn giới hạn coverage được giữ lại, nhưng một
hàng liên hệ vẫn bị thay bằng thông báo thiếu bằng chứng. Đây chỉ là kiểm một
ca, không chứng minh đã sửa mọi lỗi citation hoặc đạt SLO.

## File Kiểm Tra

- [Nhãn và lý do cho từng mẫu](../../research/AI_REVIEW_LABELS_2026_10_21.json).
- [CSV RAGTruth đã chấm AI](../../../server/evaluation/results/final_handoff_ai_review_20261021/ragtruth/ai_review.csv).
- [CSV Chat đã chấm AI](../../../server/evaluation/results/final_handoff_ai_review_20261021/chat/ai_review.csv).
- [Đối chiếu nhãn dataset](../../../server/evaluation/results/final_handoff_ai_review_20261021/ragtruth_comparison/ai_review.json).
- [Gói kết quả AI riêng](../../../server/evaluation/results/final_handoff_ai_assessment_20261023.zip).

Phần có thể tự động hóa đã làm; xác nhận độc lập, chấm chuyên gia và điểm bảo vệ
vẫn không thể do trợ lý tự cấp. Không cam kết sản phẩm không còn lỗi hoặc đạt 10 điểm.
