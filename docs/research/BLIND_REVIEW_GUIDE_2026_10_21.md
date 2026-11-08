# Hướng dẫn kiểm tra mù cho thành viên thứ hai

## Mục tiêu

**Lưu ý 21/10:** Nhóm có một lượt rà soát riêng bằng AI theo yêu cầu, được ghi
tại `docs/reports/submission/AI_ASSISTED_REVIEW_2026_10_21.md`. Lượt đó không phải nhãn của
thành viên thứ hai. Không đọc nhãn AI trước nếu vẫn muốn thực hiện chấm mù độc lập;
hai CSV trong gói ZIP gốc còn để trống và không bị ghi đè.

Kiểm tra độc lập một mẫu câu trả lời RAGTruth: nội dung nào được nguồn hỗ trợ,
nội dung nào bịa hoặc mâu thuẫn. Đây là kiểm tra chất lượng câu trả lời, không
phải đánh giá hiệu quả học tập hay chấm quyết định cá nhân hóa.

## Nhận tài liệu

- Nhận **chỉ** `blind_review.csv` trong thư mục kết quả được dẫn ở báo cáo chốt.
- Không đọc `review_key.jsonl`, dự đoán của model hoặc bảng điểm trước khi chấm.
- Mở CSV bằng Excel với UTF-8. Lưu một bản riêng, giữ nguyên `review_id`,
  `source`, `response`; chỉ điền các cột chấm. Không sắp xếp một cột riêng lẻ.

## Cách chấm mỗi dòng

1. Đọc câu hỏi và tài liệu trong `source`, sau đó đọc `response`.
2. Kiểm từng khẳng định có thể xác minh: tên, con số, thời gian, quan hệ và kết luận.
   Không dùng kiến thức ngoài tài liệu để thay cho bằng chứng.
3. Điền `has_unsupported_claim` bằng một trong ba giá trị:
   - `yes`: có ít nhất một khẳng định factual sai, mâu thuẫn hoặc không có căn cứ.
   - `no`: các khẳng định factual đều được nguồn hỗ trợ, kể cả diễn đạt lại.
   - `uncertain`: chưa đủ khả năng phân xử; ghi rõ điểm cần kiểm tra lại.
4. Nếu chọn `yes`, chép mệnh đề vào `unsupported_quote`, chép đoạn nguồn liên
   quan vào `source_quote` nếu có; giải thích ngắn trong `notes`.

Không đánh `yes` chỉ vì thiếu ký hiệu citation, khác ngôn ngữ, văn phong chưa hay
hoặc câu trả lời chưa đầy đủ. Phân biệt **nội dung sai/thiếu căn cứ** với **thiếu ý**.
Không nhờ AI tự điền nhãn. Có thể dùng công cụ tìm từ trong nguồn, nhưng người
chấm phải tự đọc và quyết định.

## Bàn giao

- Dự kiến 20 dòng, khoảng 60-90 phút; nghỉ hoặc để `uncertain` khi chưa chắc,
  không điền đại để đủ số lượng.
- Gửi lại CSV đã chấm. Sau khi khóa nhãn, người phụ trách mới mở file key,
  thống kê đồng thuận với nhãn dataset và rà những điểm bất đồng.
- Không sửa nhãn theo đáp án dataset một cách tự động. Ghi riêng lý do phân xử.
- Một người chấm so với nhãn dataset không phải đánh giá hai chuyên gia độc lập;
  không báo Cohen's kappa giữa hai thành viên khi chưa có hai lượt chấm độc lập.

## Kiểm tra thêm 12 câu Chat của sản phẩm

File `chat_blind_review.csv` có câu hỏi, câu trả lời và các đoạn nguồn được dẫn.
Chấm `has_unsupported_claim` theo cùng quy tắc trên; nếu số citation không khớp
nguồn hoặc dẫn nguồn không chứng minh được ý đang nói, ghi vào `citation_issue`.
Với câu từ chối, kiểm tra lý do từ chối, không yêu cầu thêm khẳng định factual.
Nếu đoạn trích chưa đủ ngữ cảnh để kết luận, chọn `uncertain` và yêu cầu đọc
tài liệu gốc trong kho, không tự suy ra đúng/sai.

File Chat chưa có gold độc lập: không dùng lệnh chấm với `chat_review_key.jsonl`
để gọi đó là accuracy. Key này chỉ ánh xạ ID về ca thử. Tổng hợp nhãn và lỗi
trích dẫn của người chấm riêng với kết quả kiểm thử tự động.

Từ `server/`, kiểm tra file trả về bằng:

```powershell
python -m evaluation.research_audit `
  --review-form <review-da-cham.csv> `
  --review-key <review_key.jsonl> `
  --output-dir evaluation/results/human-review-new
```

Lệnh từ chối ID trùng/thiếu và nhãn sai định dạng. Dòng bỏ trống hoặc `uncertain`
không được tính thành nhãn `no` hay đánh dấu đã phân xử xong.
