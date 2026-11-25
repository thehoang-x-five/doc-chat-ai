# Kiểm Chat Tạo File - 22/11/2026

## Phạm Vi

Kiểm UI Chat thật trên workspace **huhuhu**, model cố định
`gemini-3.1-flash-lite`, chỉ chọn `04_iris_metadata.json`
(`6572b09d-7672-43d1-805f-4da139164479`). Ba prompt cố định:
hỏi150/3/50, tạo Word có tiêu đề+bảng+3 bước kiểm nguồn, rồi hỏi nối tiếp
50 là mỗi lớp hay cả tập sau F5. Không đổi model, nguồn, prompt hoặc gold
để lấy pass; không mở web, sửa Agent cũ hoặc xóa hội thoại/tài liệu.

Đây là functional smoke, không phải paired benchmark hoặc nghiệm thu644.

## Lỗi Và Sửa

1. **Partial review mất bảng:** trước đây ghép từng claim bằng dòng trống,
   mất header/divider; DOCX mở được nhưng không có bảng, thiếu150. Nay dùng
   Markdown parser để giữ khung bảng quanh các hàng có toàn bộ claim đã được
   xác minh; không đưa lại giá trị chưa kiểm chứng.
2. **Lệnh tạo file chưa đầy đủ:** Chat có tối đa một lần soạn lại bằng đúng
   model/evidence, rồi kiểm chứng độc lập. Chỉ nhận kết quả `supported`;
   không dùng Critic prose làm đáp án, không thêm nguồn/quyền hoặc tăng budget.
   Outage, citation sai, source-only hoặc thiếu capacity không chạy nhánh này.
3. **Tệp chỉ chứa câu báo lỗi:** phát hiện khi Critic lỗi quota. Chặn auto-file
   nếu generation/review `error` hoặc `unavailable`; trả metadata
   `FILE_ANSWER_UNAVAILABLE`, không receipt hoặc bytes giả hoàn thành. Áp dụng
   Chat/Sổ tay, giữ thao tác export phản hồi đã lưu riêng của user.
4. **Catalog Agent500:** registry thêm Office tool làm mẫu Assistant có17
   grant, vượt schema16. Để Office opt-in trong mẫu, vẫn hiện tool cho owner
   chọn; không nới schema hoặc tự sửa grants/model của Agent cũ.

`policy:v29-document-answer-availability` ngăn tái dùng cache Chat cũ.
Publication/Edit CAS, source locks, Stop và trần nhóm32.000 giữ nguyên.

## Kết Quả Thật

| Receipt dưới `fe/test-results` | Kết quả |
|---|---|
| `chat-file-live-1795331139966` | Fixture nhập liệu không cập nhật React state;0 POST model. Sửa script dùng keyboard thật, không sửa app để vượt test |
| `chat-file-live-1795331245555` |3 POST. Hỏi nguồn và nối tiếp đúng; Word lỗi cấu trúc/thiếu dữ kiện.19 checks,16 đạt. Hai fail citation là checker dùng GET mặc định không kèm citation; sửa query `include_citations=true`, không sửa gold |
| `chat-file-live-1795331768760` |1 POST, provider503/429; bộ ghi CDP không đọc được SSE. Giữ raw receipt, đổi cách ghi sang tee stream thật, không mock response |
| `chat-file-live-1795333041504` |3 POST. Câu đầu đúng150/3/50 và citation đúng nguồn; Critic lượt Word lỗi quota, đã phát tệp chứa giới hạn kiểm chứng trước bản chặn cuối. Nối tiếp lỗi `RAG_GENERATION_FAILED`.12 checks,9 đạt; không tính tổng lượt là pass |

Tổng **7 POST Chat thật**,3 phòng QA (phòng trống đầu được dùng lại), không
tự retry sau lượt quota cuối. Không có lượt model thật xác nhận toàn bộ Word
sau bản sửa cuối; **ca này vẫn chưa nghiệm thu**. Việc tệp mở được không đủ
chứng minh đáp ứng đủ nội dung user yêu cầu. F5 và layout1440/390/320 đã đạt ở
lượt đầu hoàn tất3 prompt, không suy thành UI acceptance của mọi tình huống.

## Hồi Quy Và Serving

- `chat-file-live-regression-20261122-v4.xml`: **307/307**, gồm file parsers,
  catalog/ACL, partial table/mixed row, retry/capacity/unsafe/model mismatch,
  publication/Edit/cancel và chặn auto-file khi review/generation lỗi.
- `chat-file-live-notebook-20261122-v3.xml`: **94 đạt,2 bỏ qua**. Hai ca migration
  yêu cầu database migration riêng; không downgrade serving. Ca mới kiểm
  review error/unavailable không tạo file, cùng source/reset/history hồi quy.
- `chat-file-live-serving-20261122-v1.json`: **8/8**, catalog thật200,
  cả5 mẫu hợp schema, Office opt-in, source cache mới, dữ liệu bảo vệ không đổi.
  Không gửi model/web trong smoke này.
- `deployment-2026-11-22T07-45-44.534Z.json`: **15/15**. Backend/agentic đã nạp
  sau idle guard0 run/job,6 workers rảnh; FE5173 giữ bundle
  `20261122-document-files-v2`, không sửa source frontend ứng dụng ở lượt này.
- UML06/07 render lại SVG/PNG; inventory và checklist cập nhật. Giữ JUnit lỗi
  v1 (fixture capacity sai), Notebook v2 (fixture không khớp lệnh tạo file
  tường minh) và mọi browser fail; không ghi đè lịch sử.

Các suite dùng database cô lập và provider doubles ở ranh giới được chỉ rõ;
không cộng số ca thành điểm chất lượng AI. FILE26-13..15 vẫn **chưa tích**.

## Bảo Toàn Và Bước Tiếp

Hash học liệu/phiên bản, cấu hình Agent, skills và bộ nhớ Agent cũ không đổi
trong cả4 lượt browser và smoke serving; phiên QA được revoke. Không dọn thêm
hội thoại. Tệp sai cũ giữ làm minh chứng, không thay bytes hoặc kết quả lịch sử.
Pack [chat-file-live](../research/reference-repo-reviews/evidence/2026-11-22/chat-file-live/)
riêng; không sửa hai pack panel-recall/document-files đã đóng.
Guard cuối `context-idle-20261122-chat-file-final.json`:0 run/job,6 workers
rảnh; helper test đã dừng. Giữ ứng dụng5173, không migration serving.

Bước còn lại: khi model/Critic có quota, chạy lại đúng ba prompt trên phòng
QA mới, mở DOCX kiểm tiêu đề+bảng150/3/50+3 bước, citation, một response/lượt,
F5 và nối tiếp. Chưa nhận full parity Agent/Sổ tay hoặc hiệu quả học tập.
