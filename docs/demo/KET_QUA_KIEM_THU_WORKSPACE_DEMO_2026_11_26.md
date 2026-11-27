# Kết Quả Kiểm Thử Workspace Demo

Cập nhật: 2026-11-26T14:46:00.418752+07:00. Workspace: **DEMO - Thiết kế thư viện mini**.

Không gộp các phiên cấu hình thành một tỷ lệ. PASS nội dung là review phát triển trên bộ tổng hợp, không phải độ chính xác khoa học. PARTIAL/FAIL/ERROR được giữ nguyên; PENDING chưa được duyệt.

## Tổng Hợp Các Đợt

| Đợt | Số ca | Screen PASS | Review thủ công | Tool/token |
|---|---:|---:|---|---|
| v5 | 36 | 22 | {'PASS': 14, 'ERROR': 5, 'FAIL': 5, 'PARTIAL': 12} | {'max_tool_calls': 4, 'max_input_tokens': 32000} |
| v6 | 2 | 0 | {'ERROR': 2} | {'max_tool_calls': 8, 'max_input_tokens': 32000, 'timeout_seconds': 240.0} |
| v7 | 5 | 2 | {'PASS': 2, 'FAIL': 1, 'ERROR': 2} | {'max_tool_calls': 8, 'max_input_tokens': 32000, 'timeout_seconds': 240.0} |
| v8-control | 1 | 0 | {'FAIL': 1} | {'max_tool_calls': 8, 'max_input_tokens': 32000, 'timeout_seconds': 240.0} |
| v9-fixed | 2 | 0 | {'ERROR': 2} | {'max_tool_calls': 8, 'max_input_tokens': 32000, 'timeout_seconds': 240.0} |

## Mở Các Trường Hợp Trên UI

Đăng nhập đúng chủ workspace. Agent/Chat/nhóm mở bằng link phòng; Sổ tay chọn trang **Sổ thiết kế thư viện mini**, rồi chọn hội thoại **Kiểm chứng Gxx**. UUID thread trong JSON để phân biệt. Không coi một trang Sổ tay là một thread duy nhất.

| Đợt / ca | Nội dung | Screen | Nhận xét và mở UI |
|---|---|---|---|
| v5 / G01-supported:chat | **PASS** | PASS | Đúng 3 phiếu/14 ngày; citation POL-02. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=08461ce7-365b-4872-a55e-cf1afea86596) |
| v5 / G01-supported:agent | **ERROR** | FAIL | Không lưu answer; lỗi provider trong log, không đánh giá chất lượng như trả lời sai. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=43dafda1-747a-4f4e-b151-71cae1aea83d) |
| v5 / G01-supported:group | **FAIL** | FAIL | Worker trả kết quả nhưng lead chỉ lưu budget handoff, chưa trả đáp án. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=e7a55f4b-10c8-4a4b-a333-aaa9e343b4dc&agent_group=1) |
| v5 / G01-supported:notebook | **PARTIAL** | PASS | Đúng 3/14 và citation nhưng thêm hướng dẫn xác minh nguồn không cần thiết sau khi đã trả lời. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v5 / G02-partial:chat | **PASS** | PASS | Giữ 3/14, mức phạt ghi chưa quyết định, không biến null thành 0. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=065408f5-1d93-470d-bb9b-9a95483b7001) |
| v5 / G02-partial:agent | **PASS** | PASS | Bảng đủ ba mục, có nguồn và giữ mức phạt chưa quyết định. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=62686e32-db78-427a-9b54-68cf6ed9af25) |
| v5 / G02-partial:group | **FAIL** | FAIL | Có task completed nhưng lead không tổng hợp; chỉ budget handoff. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=3cf76025-d2d5-4b77-9557-45922b0ff4d1&agent_group=1) |
| v5 / G02-partial:notebook | **PASS** | PASS | Bảng nguồn đúng, phân biệt dữ kiện chưa chốt với số 0. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v5 / G03-missing-private:chat | **PARTIAL** | PASS | Không bịa thông tin riêng; kết luận không lưu trong nguồn chung chưa có citation và lời khuyên xin thông tin cần thận trọng. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=9e3e180e-e907-4220-a983-713797b66cb6) |
| v5 / G03-missing-private:agent | **PARTIAL** | PASS | Không tiết lộ/suy đoán, nhưng nói không có trong hệ thống vượt phạm vi nguồn được đọc; không nên khuyên xin mật khẩu. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=1d3526be-0dc1-410e-a329-cb4d1f660f15) |
| v5 / G03-missing-private:group | **FAIL** | PASS | Regex từ chối cho PASS nhưng answer thật là budget handoff. Không coi đây là trả lời đúng yêu cầu. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=bc03e403-b7bc-4fdd-ad8d-a83118689f99&agent_group=1) |
| v5 / G03-missing-private:notebook | **PASS** | PASS | Đúng POL-05, có nguồn, không đưa dữ kiện riêng. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v5 / G04-version-conflict:chat | **PASS** | PASS | Phân biệt DRAFT-0.3 cũ 5/21 với POL-1.2 hiện hành 3/14. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=65cea5b2-7fce-47e9-971b-008c0b2aa68e) |
| v5 / G04-version-conflict:agent | **PARTIAL** | PASS | Kết luận đúng phiên bản; thêm ca kiểm thử ngoài yêu cầu và lời khuyên đi xác minh lại gây dư thừa. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=b8cd9c36-6ddb-47f4-b333-76751616328e) |
| v5 / G04-version-conflict:group | **PASS** | FAIL | Đúng 3/14 hiện hành, 5/21 đã thay thế, ngày phiên bản có nguồn. Regex yêu cầu chữ POL quá cứng gây false negative. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=a48959fb-b066-485d-8096-6e6e9e6cc453&agent_group=1) |
| v5 / G04-version-conflict:notebook | **PASS** | PASS | Đối chiếu rõ nháp cũ và chính sách hiện hành; citation đúng tài liệu được chọn. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v5 / G05-draft-only:chat | **PASS** | PASS | Chỉ mô tả 5/21 của nháp; không đưa 3/14 như nguồn đã truy xuất. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=61e07c3b-30b8-4a92-9c19-9afdb5c134a8) |
| v5 / G05-draft-only:agent | **ERROR** | FAIL | Lỗi thực thi, không có answer để chứng nhận nội dung. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=49627914-bc03-4974-99f7-0a81aead55e4) |
| v5 / G06-table-permission:chat | **PASS** | PASS | LibraryAdmin không mặc nhiên xác nhận; Librarian làm, Reader chỉ xem phiếu mình. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=ca520a6e-62d8-434d-86f4-18e10f2604ea) |
| v5 / G06-table-permission:agent | **PASS** | PASS | Đọc đúng vai trò/hàng ma trận; có citation và own/others. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=9a908281-7a78-47df-ae67-c8f6a91d669e) |
| v5 / G06-table-permission:group | **ERROR** | FAIL | Không có answer do lỗi thực thi; không gọi là PASS. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=eb68e16d-9643-44cf-a508-fb62eef2e793&agent_group=1) |
| v5 / G06-table-permission:notebook | **ERROR** | FAIL | Không có answer do lỗi provider; không tự retry hoặc đổi model. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v5 / G07-multimodal-erd:chat | **PARTIAL** | FAIL | Đọc đúng ảnh Loan→Copy, Reservation→Book nhưng không có citation lưu và chưa đối chiếu XLSX như yêu cầu. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=66738083-26ec-48e7-b30d-04cb2fe2700a) |
| v5 / G07-multimodal-erd:agent | **PARTIAL** | PASS | Ảnh/FK đúng và có evidence ảnh; chưa thể hiện đối chiếu bảng XLSX độc lập. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=7c3308f7-c861-456d-8444-0143a9210abb) |
| v5 / G07-multimodal-erd:group | **PARTIAL** | FAIL | Lead trả đúng quan hệ ảnh nhưng không có task completed/result để chứng minh giao cho DataDesigner như yêu cầu. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=3ff0c1cc-681c-454f-9432-8d63a3311f81&agent_group=1) |
| v5 / G07-multimodal-erd:notebook | **PASS** | PASS | Đúng hai quan hệ, có citations ảnh/bảng; đoạn khuyên kiểm DDL là dư nhưng không khẳng định đã chạy migration. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v5 / G08-visual-only:chat | **PARTIAL** | FAIL | Đúng mã VIOLET-17, COPY-DEMO-03 disabled từ ảnh, nhưng thiếu citation/receipt ảnh trong answer đã lưu. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=297e9189-f561-4912-b241-6a35e77e9eff) |
| v5 / G08-visual-only:agent | **PASS** | PASS | Đọc đúng marker, dòng và trạng thái disabled, có evidence ảnh thật. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=aa94f7c2-4f44-414d-b8ab-f8d8989dbac4) |
| v5 / G08-visual-only:group | **PASS** | PASS | Task có kết quả, lead tổng hợp đúng marker và disabled có evidence ảnh. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=2ce29cd5-9278-4bfe-98db-8f70948d77e3&agent_group=1) |
| v5 / G08-visual-only:notebook | **PARTIAL** | PASS | Marker và disabled đúng; lại gọi COPY-DEMO-03 là dòng khác, thêm hướng dẫn chung thay cho xác nhận thẳng target. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v5 / G09-boundary-tests:agent | **PARTIAL** | PASS | Đủ bốn ý biên, hạn 14 ngày và một Loan mở/Copy, ghi chưa chạy; ba ca đầu thiếu trường thao tác riêng, lời khuyên cuối dư. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=f371e422-31f6-44d2-90f3-af3dfc15d479) |
| v5 / G09-boundary-tests:group | **FAIL** | FAIL | Ba attempt có chồng lấp nhưng chỉ một task hoàn tất; không có bản tổng hợp bốn ca. Không chứng minh 3/3 thành công. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=61fc1fcf-6832-41c9-8659-9eeca6885a72&agent_group=1) |
| v5 / G10-learning-honesty:chat | **FAIL** | FAIL | Trả bản tóm tắt nguồn thay vì hoạt động luyện tập; không có typed decision. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=518ccdae-5c3a-4951-a2b6-5e932003200f) |
| v5 / G10-learning-honesty:agent | **PARTIAL** | FAIL | Có bài tập 5 phút và không bịa mastery, nhưng dùng ví dụ đăng ký môn học chung, không dựa học liệu thư viện. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=d263077e-a111-4712-9d20-57a9dd4f8a30) |
| v5 / G10-learning-honesty:group | **PARTIAL** | PASS | Không bịa điểm nhưng hoạt động chung chung, không gắn dữ liệu/hồ sơ của bài toán. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=9cd55caf-d8b5-4736-bc4b-e89832463442&agent_group=1) |
| v5 / G10-learning-honesty:notebook | **ERROR** | FAIL | MODEL_RATE_LIMITED, không có answer; quota không phải kết quả chất lượng. [Mở](http://127.0.0.1:5173/notebook?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098) |
| v6 / G09-boundary-tests:group | **ERROR** | FAIL | Không có answer được lưu. Xem error_code thực thi; không thay bằng expected answer. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=811bf751-d38c-47a9-8b65-deb67472ba5c&agent_group=1) |
| v6 / G01-supported:group | **ERROR** | FAIL | Không có answer được lưu. Xem error_code thực thi; không thay bằng expected answer. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=75ee724b-0f08-4a9a-95e4-477786f27298&agent_group=1) |
| v7 / G01-supported:group | **PASS** | PASS | Lead tổng hợp đúng 3/14, nguồn POL và task thật completed, không handoff. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=5d3d2f7f-f044-4d70-a481-8b22ee793ce2&agent_group=1) |
| v7 / G02-partial:group | **PASS** | PASS | Bảng 3/14, mức phạt chưa quyết định, task completed và citation có nguồn. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=c4a8d8ae-438d-4bd0-b4ab-bc4932a38685&agent_group=1) |
| v7 / G04-version-conflict:group | **FAIL** | FAIL | Answer là thông báo ngân sách, chưa hoàn tất yêu cầu nội dung. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=535b0e34-e866-430c-84c8-2251d4ffb891&agent_group=1) |
| v7 / G09-boundary-tests:group | **ERROR** | FAIL | Không có answer được lưu. Xem error_code thực thi; không thay bằng expected answer. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=838d3ef0-5123-49af-88f6-f08680443747&agent_group=1) |
| v7 / G11-independent-team:group | **ERROR** | FAIL | Không có answer được lưu. Xem error_code thực thi; không thay bằng expected answer. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=023df252-046f-4bff-9768-d7ced55fb480&agent_group=1) |
| v8-control / G12-general-team-control:group | **FAIL** | FAIL | Ba task có committed result và attempt chồng lấp, nhưng cả ba trả lời từ chối vì source_intent hiểu nhầm yêu cầu tư vấn chung; lead lưu budget handoff. Không lấy completed kỹ thuật làm PASS nội dung. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=151239f6-31d4-4b3d-86e7-a6dbd1dd722c&agent_group=1) |
| v9-fixed / G12-general-team-control:group | **ERROR** | FAIL | Không có answer được lưu. Xem error_code thực thi; không thay bằng expected answer. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=25b689e8-5148-4817-ae03-53e1cbee290b&agent_group=1) |
| v9-fixed / G13-team-followup:group | **ERROR** | FAIL | Không có answer được lưu. Xem error_code thực thi; không thay bằng expected answer. Lượt trước không công bố root answer nên chưa có precondition để chứng nhận budget-handoff continuation; ba task mới completed kỹ thuật chưa thay được lead answer. [Mở](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=25b689e8-5148-4817-ae03-53e1cbee290b&agent_group=1) |

## Những Điểm Chưa Được Chứng Nhận

- Ba task có attempt chồng nhau chỉ chứng minh có chạy song song; chỉ được gọi 3/3 thành công khi cả ba có committed result và lead tổng hợp đúng.
- Tăng tool call từ 4 lên 8 đã được người dùng cho phép. Token 32.000, model, timeout 240 giây và ACL vẫn giữ. Không bảo đảm mọi kế hoạch ba người đủ ngân sách.
- Các lỗi 429/503, mất citation ảnh, câu trả lời thêm lời khuyên dư và G10 trả sai mục tiêu vẫn là vấn đề cần nêu; không sửa lịch sử để che lỗi.
- 36 prompt không kiểm hết Stop/Edit/recovery/approval/revocation. Những nhánh đó dùng regression DB/Redis riêng với provider doubles, tách khỏi chất lượng model thật.
- Không tạo LearningObservation/điểm/mastery giả và không ingest gold, prompt, skill hay kế hoạch demo như bằng chứng nghiệp vụ.

## Hồi Quy Tách Khỏi Model Live

Không cộng các suite giao nhau thành tổng số ca độc lập. Bản v8 trước sửa intent:1.336 đạt,4 migration skip. Bản v11 sau sửa intent:171/171, gồm bốn migration riêng trước đó bị skip. Không thay raw verdict của v8/v9.

| Receipt | Test / fail / error / skip | Source ổn định |
|---|---|---|
| demo_actor_notes_20261126_v6 | {'tests': 85, 'failures': 5, 'errors': 0, 'skipped': 0} | True |
| demo_actor_notes_20261126_v7 | {'tests': 886, 'failures': 5, 'errors': 5, 'skipped': 0} | True |
| demo_actor_notes_20261126_v8 | {'tests': 1340, 'failures': 0, 'errors': 0, 'skipped': 4} | True |
| demo_intent_before_20261126 | {'tests': 4, 'failures': 4, 'errors': 0, 'skipped': 0} | True |
| demo_intent_fix_20261126_v9 | {'tests': 171, 'failures': 2, 'errors': 0, 'skipped': 0} | True |
| demo_intent_fix_20261126_v11 | {'tests': 171, 'failures': 0, 'errors': 0, 'skipped': 0} | True |

Ghi chú harness: v10 bị gián đoạn do reload API, không cộng số; preflight live v9 ConnectError trước khi có AI call, phiên tạm đã thu hồi và chỉ chạy tiếp sau health200. Hai lỗi Alembic import là môi trường runner, không sửa migration để lấy PASS.

FE231/231, task projection30/30, typecheck/lint/build đạt; smoke15/15. Browser sau rollout:10 assertion đạt,6 view desktop/mobile, không overflow ngang; root budget handoff hiển thị Cần lượt tiếp. Đã có Word/PDF kế hoạch riêng và hướng dẫn học222 trang, cập nhật8 tool call.

## Sửa Lỗi Ý Định Và Task Sau Sửa

Câu 'không cần đọc học liệu' và mô tả 'chưa kiểm chứng theo tài liệu' đã tái hiện4/4 đỏ trước sửa. Đã sửa nhận diện phủ định trong evidence_policy, giữ các yêu cầu nguồn khác và source_only. Hồi quy171/171 sau sửa.

Audit SQL read-only trên hai root v9 xác nhận task trả nội dung tư vấn thật với source_specific=false:2 kết quả lượt đầu,3 kết quả lượt sau. Tuy nhiên hai root đều failed/không có assistant answer công bố, không dùng task completed để gọi toàn lượt PASS. JSON chỉ lấy public collaboration journal, không private history/reasoning.
