# Kết Quả Bổ Sung Ngày 28/11/2026

## Kiểm Tra Sản Phẩm

[Ca nhóm sau sửa](product_team_postfix_v5_audit.json) đạt kiểm tra riêng cả
ba thành viên và trưởng nhóm. Requirements trả đúng giới hạn 3 phiếu/14 ngày;
DataDesigner nêu đủ Loan liên kết Reader/Copy và Reservation liên kết Reader/Book;
QA xác định mức phạt chưa quyết định, không tự gán bằng 0. Các câu trả lời có nguồn,
không có gap. Ba worker chồng thời gian và từng thành viên công bố phản hồi riêng.

Dùng 46.419 input/3.766 output token, 6 tool call, 14 bước và khoảng 156 giây;
giữ nguyên Auto và trần 64.000 input/8 tool/240 giây. Usage gồm 13 lần có số
liệu provider và một lần ước lượng. Đây là một ca tích hợp trên dữ liệu phát triển,
không phải chứng minh độ ổn định thống kê hoặc nghiệm thu tất cả các flow.

89 fixture offline, 18 fixture module production trong Docker và 10 fixture
review đều đạt sau bản sửa cuối. Verifier trong fixture là giả lập, không phải
model cloud; các con số không được cộng thành số mẫu QA độc lập.

## Đối Sánh Bổ Sung

| Đợt | Model / Endpoint | Dự kiến | Đã Thử | Đáp Án | Từ Chối | Lỗi | Kết Cục |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| V17 | Gemini Flash Low / daily | 156 | 7 | 0 | 0 | 7 | 4 protocol, 3 HTTP 503; dừng circuit |
| V18 | Sonnet / production | 49 | 1 | 0 | 0 | 1 | HTTP 429; dừng ngay |
| V19 | Gemini Flash High / daily | 49 | 12 | 7 | 1 | 4 | 3 HTTP 503, 1 timeout; dừng circuit |

V19 có hai shard với ngân sách rời, tổng cap 203 lần gọi. Khi circuit dừng sau
ba lỗi dịch vụ liên tiếp, một request đã gửi ở shard kia còn đang xử lý; request
này kết thúc timeout và được ghi lại. Không có request mới sau circuit; không
hủy bằng chứng hoặc coi lần gọi chưa rõ usage là miễn phí.

Tổng bổ sung **50 lần gọi đối sánh**, đưa campaign lên **3.325/4.060**; không
tính lượt Agent Team sản phẩm vào cohort QA công khai. Không còn worker thử nghiệm.
Mỗi request chỉ gửi một lần, không tự retry. Kết quả và mã lỗi ở
[summary](followup_summary.json) và [từng ca](cloud_followup_v17_v19_rows.jsonl).
Các kế hoạch khóa nguồn, cấu hình, model và giới hạn nằm trong [manifest](manifest.json).

## Cách Hiểu Kết Quả

- Sửa parser M05 cho phép marker gộp `[1, 2]`: chỉ tách các số đã có thành
  marker đơn rồi chạy validator nguồn/schema cũ; không tự thêm citation hoặc đáp án.
  11 fixture kiểm tra cả trường hợp hợp lệ, ngoài scope, thiếu nguồn và task ID sai.
  Có một đáp án M05 hợp lệ trong V19, nhưng chưa chứng minh mọi lỗi M05 cũ cùng nguyên nhân.
- [Scorer chính thức](cloud_followup_example_scores.json) chấm từng ví dụ có
  đầu ra hợp lệ; gold chỉ dùng sau sinh. Không công bố accuracy/ranking đầy đủ
  cho cohort bị dừng, không chỉ chọn câu thành công để tạo bảng điểm mới.
  Trong tám đầu ra hợp lệ đã chấm (chỉ hai ID câu hỏi, không phải tám câu
  độc lập), một đầu ra khớp chính xác gold; bảy đầu ra còn lại không khớp chính
  xác hoặc từ chối. Không dùng số có đáp án thay số trả lời đúng.
- Đã xem lại ảnh nguồn có đúng hash của câu hỏi logo: ảnh có một ngôi sao
  phía trên hình vương miện, còn nhãn chính thức là `crown`. Các câu trả lời
  nói về ngôi sao ở vị trí cao nhất không khớp gold; đây là trường hợp có khả
  năng mơ hồ về phạm vi từ "top", không đủ để kết luận mọi câu EM=0 là sai
  thị giác. Một số span còn quá dài so với nhãn. Giữ nguyên nhãn/điểm, không
  dùng gold sửa câu trả lời hoặc đổi rubric sau khi xem kết quả; cần đánh giá
  ngữ nghĩa độc lập nếu muốn kết luận thêm.
- 156 khóa lỗi Gemini Low cũ vẫn chưa được phục hồi thành công. V17 không có
  đáp án mới; V18/V19 khác model nên không được dùng để điền các khóa này.
- Bảng lượt đầu V10 và phục hồi V11 trong Excel giữ nguyên. Các kết quả mới
  được ghi phần D, không sửa lỗi lịch sử thành PASS. Chưa thể kết luận mọi
  thực nghiệm hoặc toàn bộ năm phương pháp đã hoàn tất không lỗi.

[Biên nhận Excel hiện hành](workbook_quality_receipt_v2.json) liên kết bản
trước/sau và phần điểm từng ví dụ. [Biên nhận bổ sung đầu tiên](workbook_followup_receipt.json)
lưu bản sao ngoài source và xác nhận giữ cấu trúc 60 bài/15 phân tích/5 phương
pháp/3 datasets/sáu sheet. Hai bảng điểm V10/V11 không đổi.
