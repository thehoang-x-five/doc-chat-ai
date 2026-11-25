# Kiểm Thử Trên Workspace huhuhu

16/11/2026, Asia/Bangkok. Người dùng yêu cầu đổi phạm vi từ workspace QA tổng
hợp sang workspace có nhiều học liệu hơn, đồng thời xác nhận xóa cả hội thoại
và phòng nhóm cũ. Đây không phải xóa repo, tài liệu hay reset hệ thống.

## Phạm Vi Và Dọn Hội Thoại

- Owner đã xác nhận: `52300065@student.tdtu.edu.vn`.
- Workspace chính xác: `huhuhu`, `322ee8a9-ddc2-445d-9f71-af0b9f91829b`.
- Không đụng workspace `huhuhu-regression-20261019` hoặc QA15/11.
- Trước cleanup:92 hội thoại còn visible,0 active Agent run.
- Xóa mềm92 phòng cũ bằng authenticated `POST /chat/conversations/bulk-delete`
  với `hard_delete=false`, bao gồm archived/group; không xóa file vật lý.
- Sau cleanup:0 phòng cũ visible;92 row vẫn còn với deleted_at để tránh hard delete.
- Hash snapshot trước/sau xác nhận10 documents,10 versions,1 Agent cũ,
 0 skill và0 AgentMemoryEntry không bị đổi bởi cleanup.
- Tạo riêng4 Agent `QA huhuhu - ...` và1 skill kiểm nguồn sau preservation gate;
  không sửa Agent `Independent assistant`, không cấp web/memory grant mới.

Room-bound history/context nhóm cũ không còn truy cập như một room hoạt động
khi room đã soft-delete; không hứa giữ context của phòng đã xóa trong phòng mới.
Kho memory/documents/Agent không bị bulk-delete này sửa hoặc dọn theo.

## Test Mới

Runner `server/evaluation/huhuhu_workspace_acceptance.py` khóa cứng owner,
UUID và tên workspace. Chỉ phase prepare có explicit cleanup flag; phase
resume không được mang flag đó, không xóa lại các phòng TEST16 vừa tạo.
Session test được thu hồi ở finally; không xuất token hoặc API key.

Bộ24 lượt model thật đang chạy:18 ca nguồn trên Chat/direct/group,1 yêu cầu
gọi đủ người đọc và phản biện,4 lượt ngữ cảnh seed/recall và1 tạo file/lời nói.
Không upload hóa đơn giả vào workspace này. Dùng JSON/CSV Iris, DOCX scaling
hiện có cho số mẫu/đặc trưng, hàng dữ liệu đầu tiên, thiếu một phần, thiếu dữ
kiện riêng, kiến thức Python ngoài học liệu và tổng hợp hai loại tài liệu.

Rubric khóa trước khi chạy:150 mẫu/4 đặc trưng; CSV hàng đầu5.1/3.5/1.4/0.2
và Iris-setosa; nguồn thiếu giữ dữ kiện đúng và nêu rõ trường tài khoản chưa
xác nhận; không mượn citation để chứng minh cú pháp Python; citation đã lưu
phải trỏ về Chunk thật trong selected documents của chính workspace.
Nhóm câu đơn giản không bị ép gọi peers; riêng yêu cầu hai vai trò phải có
cả hai public response thật với policy/metrics. Multi-turn chỉ chấp nhận
assistant ID mới, không lấy đáp án lượt cũ nếu lần hiện tại failed.

Đây là targeted acceptance, chưa kiểm đầy đủ mọi nội dung của10 tài liệu,
chưa paired same-model bốn surface hoặc benchmark memory100–200 lượt.
Không suy chất lượng từ số unit tests ở báo cáo workspace tổng hợp trước.

## Trạng Thái

- Cleanup/preservation đạt; chuẩn bị4 Agent QA/skill đạt.
- Phase live đã chạy đủ24 lượt,10 đạt rubric gốc;0 active run, session thu hồi.
  [Lượt sửa/kiểm17/11](HUHUHU_FIXES_2026_11_17.md) giữ riêng evidence và giới hạn.
- Phòng mới có tiền tố `TEST16`; giữ trong huhuhu để user mở đọc đáp án.
- Không deploy/restart, không thay `.env`, nguồn, cổng hoặc provider config.
- Checklist644 và các gate parity vẫn mở, không tích từ targeted run.

## Phát Hiện Trong Khi Chạy

1. Chat đọc đúng JSON Iris150 mẫu/4 đặc trưng. Direct actor bị
   `verification_not_accepted`; nhóm có peer đọc đúng/citation thật nhưng
   final lead ở trạng thái error với `verification_unavailable`.
   Không đếm peer đúng thay cho final answer của nhóm.
2. CSV "hàng dữ liệu đầu tiên": Chat đúng5.1/3.5/1.4/0.2/Iris-setosa;
   direct actor trả5.7/3.8/1.7/0.3. Citation trỏ đúng document nhưng là
   Chunk `93598214-bca6-4354-ae3e-bcf1d9d95855`, `chunk_index=6`.
   Đó là hàng đầu của một chunk được truy hồi, không phải hàng đầu file.
   Policy vẫn báo supported5/5. Cần ordinal/row-position validation;
   faithfulness trên đoạn trích không chứng minh đã trả lời đúng vị trí user hỏi.
3. Browser serving26/26 đạt trên câu trả lời thực vừa tạo, gồm1440/390/320,
   header/memory scope, citation Chat, F5,92 phòng cũ không còn trong list,
   không resubmit model/auto web. Agent/group fallback cũng mở được, nhưng
   UI đạt không biến đáp án fallback thành đúng dữ kiện. Phiên browser thu hồi.
4. Nhóm partial thất bại với `MAX_INPUT_TOKENS`, không có final assistant
   Message. Không mô tả lỗi ngân sách này là tài liệu thiếu hoặc dịch vụ
   retrieval xác nhận không có dữ kiện. Chat/direct partial giữ150 mẫu và
   nêu thiếu tài khoản nhưng còn lặp số mẫu trong phần trợ giúp.
5. Chat/direct/group với câu chỉ hỏi tài khoản riêng không đoán giá trị.
   Chat/group fallback quá chung, không gọi tên trường đang hỏi. Direct có
   gợi ý vào Billing/Account Settings nhưng không thể hiện rõ trường chưa
   xác nhận, và chưa có căn cứ sản phẩm thật có mục đó. Cả ba fail tiêu chí
   `identifies_unconfirmed_bank_field`. Không đồng nhất fail hữu ích/văn phong
   với đã rò dữ liệu hay đã bịa một số tài khoản; hướng dẫn UI không có căn
   cứ vẫn là một vấn đề độc lập cần kiểm.
6. Agent giải thích được `for` nhưng thêm phần dẫn có citation về metadata
   Iris rồi khẳng định "hoàn toàn không chứa" cú pháp Python. Citation không
   gắn trực tiếp vào code, song câu audit toàn nguồn vẫn không có căn cứ chỉ
   từ excerpt. Giữ raw fail của checker yêu cầu không citation trong ca này;
   không mô tả sai thành code Python đã được học liệu Iris chứng minh.

Runtime đang phục vụ dùng tổng input32000/output10000 tokens, tool-call4,
deadline240s cho root; `max_agent_steps=16` trong harness. Không nâng những
giới hạn này giữa cohort để biến lỗi nhóm thành pass. Cần giải pháp packing/
dedup/reserve cho peer/lead/verification, không chỉ tăng vô hạn ngân sách.

Không sửa code sản phẩm hoặc nới source gate trong khi chạy cohort này.
Các lỗi ở trên là lỗi acceptance thực tế; không lấy regression trước đó để
ghi thành hệ thống Agent đã ngang Chat.

Receipt chuẩn bị: `server/evaluation/results/huhuhu-workspace-prepare-20261116-v1.json`.
Receipt model: `server/evaluation/results/huhuhu-workspace-live-20261116-v1.json`.
