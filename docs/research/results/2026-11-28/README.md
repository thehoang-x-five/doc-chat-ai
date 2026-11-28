# Kết Quả Bổ Sung Ngày 28/11/2026

## Kiểm Tra Tính Toàn Vẹn Bằng Chứng

Bản sửa hiện hành giữ cùng nội dung nguồn cho Draft và Critic, không cắt lần
hai còn 3.000 ký tự; giữ ảnh cùng nhãn nguồn khi sửa JSON của Critic; phát hiện
catalog thiếu/trùng/sai claim ID để dùng đúng một lần sửa hợp đồng có giới hạn;
và không tính nhãn ảnh thành một ảnh thứ hai khi dự trù token của Draft.
Không tăng ngân sách, bỏ kiểm chứng hoặc đổi nhãn chuẩn.

[Kiểm tra trước sửa](critic_context_regression_before.json) tái hiện năm lỗi
trong mười fixture ban đầu; [kiểm tra mở rộng sau sửa](critic_context_regression_after.json)
đạt 14/14, gồm chặn nguồn ngoài phạm vi, chặn ngữ cảnh vượt ngân sách trước
khi gọi model và từ chối sau hai hợp đồng lỗi. Đây là kiểm tra module production
với provider giả lập, không phải độ chính xác trả lời của model.

[Đợt đối chiếu riêng](quality_recheck_summary.json) đã thu đủ 14 đầu ra cho bảy
câu phát triển, một câu mỗi nhóm phương thức; 41 lần gọi, không retry, không đổi
model và không lỗi dịch vụ. Mỗi cặp dùng cùng model Gemini Flash Low, top-5
nguồn và ngân sách; thứ tự hai phương pháp được luân phiên. Câu được chọn bằng
hash ID cố định, không dựa trên đáp án hay kết quả cũ.

[Scorer chính thức](quality_recheck_scores.json) chấm toàn bộ bảy câu cho mỗi
phương pháp: RAG EM 42,86% / F1 50,00%; P1 EM 42,86% / F1 42,86%.
P1 trả lời bốn câu và từ chối ba câu, trong đó có một câu RAG trả lời đúng.
Vì vậy bản sửa **chưa chứng minh P1 tốt hơn RAG**. Không đổi điểm benchmark cũ,
không lấy bảy câu đã xem làm một bộ test độc lập, và không gán 14 fixture PASS
thành 14 câu QA đúng. [Kế hoạch](quality_recheck_plan.json),
[từng đầu ra](quality_recheck_rows.jsonl) và mã nguồn được liên kết bằng hash.

Trong đợt này, retrieval đối sánh khóa cùng top-5 cho cả truy vấn bổ sung;
do đó không đo được khả năng tìm nguồn mới của Agent trong sản phẩm. Phần
thiếu nguồn và phần định danh ảnh sai vẫn phải phân biệt với lỗi hợp đồng.
Không huấn luyện hoặc fine-tune LLM trên MultiModalQA; gold chỉ dùng khi chấm.

Sau đợt QA trên, đã thêm chặn chu kỳ truy hồi không có tiến triển.
[Trước sửa](retrieval_no_progress_before.json) tái hiện hai ca gọi lại model
không cần thiết. [Sau sửa](retrieval_no_progress_after.json) đạt 6/6 fixture
workflow production P1/P3: cùng bằng chứng chỉ dùng hai lần gọi thay vì bốn;
đổi nội dung hoặc provenance vẫn bắt buộc soạn và kiểm chứng lại. So sánh giữ
nguyên identity, scope, locator, thứ tự citation và nội dung, chỉ bỏ qua điểm
xếp hạng. Claim thiếu bằng chứng không được đưa vào câu trả lời.
[14 kiểm tra tính toàn vẹn chạy lại](critic_context_regression_current.json)
cũng đạt. Provider của các fixture là giả lập, không gán số đo bảy câu ở trên
cho revision mới này.

[Một ca AI thật sau chặn chu kỳ](retrieval_no_progress_live_summary.json) đã
đi qua hai lần truy hồi nhưng chỉ hai call Draft/Critic và một call chuẩn hóa,
không lỗi dịch vụ, không retry, không chạm ngân sách. [Đầu ra](retrieval_no_progress_live_rows.jsonl)
giữ tên album; [scorer](retrieval_no_progress_live_scores.json) cho EM/F1 100%
trên đúng một span của một câu đã xem. Tuy nhiên đoạn trả lời chỉ xác minh
album/ngày phát hành, chưa chứng minh quan hệ nghệ sĩ/bài hát trong câu hỏi.
Không coi đây là trả lời đầy đủ, bằng chứng ưu thế thống kê hoặc phép thay
kết quả từ chối trước đó thành PASS. Mã nguồn, model và trần bảy call được
khóa trong [kế hoạch ca kiểm tra](retrieval_no_progress_live_plan.json).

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
- Excel hiện hành chỉ có một bảng EX01-EX08 trên sheet cuối. Các bảng lượt
  đầu, phục hồi và bổ sung được bảo toàn trong minh chứng hoặc bản sao lịch sử,
  không lặp thành nhật ký trên Excel. Không sửa lỗi lịch sử thành PASS. Chưa thể kết luận mọi
  thực nghiệm hoặc toàn bộ năm phương pháp đã hoàn tất không lỗi.

[Biên nhận Excel hiện hành](workbook_local_links_removed_20261128T062023Z.json)
xác nhận đã bỏ 14 hyperlink tới file local, giữ 196 link nguồn công khai,
11 liên kết nội bộ và toàn bộ giá trị/số đo. Cấu trúc vẫn là 60/15/5/3/8.
[Biên nhận bản gọn trước khi bỏ link](workbook_compact_published_v5_receipt.json)
xác nhận sheet thực nghiệm chỉ có một bảng và cấu trúc tương ứng.
[Kiểm tra bằng Microsoft Excel](native_excel_open_v4.json) mở bản cùng mã kiểm tra
toàn vẹn của snapshot trước khi bỏ link ở chế độ chỉ đọc, không cần sửa file.
Bản bỏ link đã qua kiểm tra ZIP/OOXML và mở lại bằng openpyxl, chưa mở lại bằng Excel native.
[Biên nhận bản trước](workbook_submission_final_v3_receipt.json) cùng
[biên nhận điểm ví dụ](workbook_quality_receipt_v2.json)
liên kết bản trước/sau của lần bổ sung điểm. [Biên nhận bổ sung đầu tiên](workbook_followup_receipt.json)
lưu bản sao ngoài source và xác nhận giữ cấu trúc 60 bài/15 phân tích/5 phương
pháp/3 datasets/sáu sheet. Hai bảng điểm V10/V11 không đổi.
