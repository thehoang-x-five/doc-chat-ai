# API Reference TheDocAI

Hợp đồng REST/SSE của hệ thống. Bộ hiện hành có **328 thao tác, 271 đường
dẫn và 275 schema**, đối chiếu OpenAPI đang phục vụ.

## Tra Cứu

- [Bảng toàn bộ thao tác](specifications/API_TABLES_FULL_VI.md).
- [OpenAPI snapshot](specifications/openapi_snapshot.json): mọi tham số,
  request body, response và reusable schema.
- [Inventory máy đọc](specifications/api_inventory.json).
- [Đặc tả 70 use case](specifications/USE_CASE_SPECIFICATIONS_VI.md).
- Swagger trực tiếp: <http://127.0.0.1:8000/docs>.

Dùng HTTP method + path làm định danh, không dùng số thứ tự trong bảng.
Một use case có thể gọi nhiều endpoint.

## Các Nhóm Hợp Đồng

| Nhóm | Trách nhiệm |
| --- | --- |
| Auth/session | Đăng ký, đăng nhập, refresh, OTP và phiên |
| Workspace/tài nguyên | Thành viên, tài liệu, nhãn, nguồn và download có quyền |
| Chat | Hội thoại, Send/Edit/stream, Stop, trạng thái và kết quả đã lưu |
| Agent/nhóm | Cấu hình, skills, grants, snapshot, task và addressed messages |
| Run/control | Event, clarification, approval và recovery có điều kiện |
| Sổ tay | Page/thread/turn, stream, reset, promotion và passage anchors |
| Study/learning | Tác vụ, artifact, export, luyện tập, điểm server và tiến độ |
| Memory | Duyệt, sửa, xóa, recall và provenance theo phạm vi |
| Operations | Model/usage, diagnostics, feedback, notifications và health |

## Xác Thực Và Quyền

JWT hợp lệ không thay thế kiểm session, trạng thái tài khoản, membership hoặc
quyền trên tài nguyên. Backend kiểm quyền tại admission, đọc dữ liệu, ghi/lưu,
thực thi công việc và publication/download theo từng hợp đồng.

Agent configuration, skill prompt và dữ liệu do model trả về không phải grant.
Nguồn được chọn vẫn phải thuộc phạm vi được phép; không dùng ID hợp lệ của
workspace khác để truy cập.

Tham số bắt buộc khác với tham số cho phép null. Lỗi ở middleware hoặc service
có thể phát sinh ngoài các lỗi literal được mô tả tại handler.

## Streaming Và Điều Khiển Lượt

Chat và trợ lý Sổ tay có biên API riêng. Đọc response media type trong OpenAPI
và các flow để phân biệt SSE, JSON, file download hoặc redirect.

- Send/Edit có admission và định danh request/branch; client không tự tái chạy
  POST khi reconnect.
- Stop phải được server xác nhận. Callback cũ không được ghi sang lượt/phòng
  hoặc session mới.
- Event thực thi và output tạm thời không đồng nghĩa dữ liệu đã commit.
- Kết quả chỉ có identity/publication hợp lệ sau khi qua các cổng kiểm và
  transaction tương ứng.
- GET snapshot/event cursor là hòa giải trạng thái, không phải replay model/tool.

`GET /agent-runs?conversation_id=...` trả `request_source` là `new_message`,
`edit_reprocess` hoặc null khi dữ liệu cũ không xác định được nguồn lượt.
Client chỉ tạo khung trả lời tạm cho tin nhắn mới đang chạy và đúng tin nhắn
người dùng cuối cùng đã lưu. Nội dung `agent_message` đã commit được hiện
theo từng thành viên, khử trùng theo ID; không chờ kết luận của trưởng nhóm.
Tải lại trang đọc event bằng GET, không gửi lại yêu cầu AI. Khung tạm được
thay bằng phản hồi đã lưu theo run ID; nhánh Edit hoặc nguồn không rõ không
được tự tạo khung công khai.

Xem [Flow Chat](uml/06_chat_full_flow.puml),
[sequence mặc định](uml/design/sequence_default_chat.puml) và
[sequence nhóm](uml/design/sequence_agent_team.puml).

Trạng thái task nhóm không được suy ra chỉ từ việc đã lưu một phản hồi.
Thông báo hết ngân sách kiểm chứng được lưu với task/attempt `deferred`
(`AGENT_TEAM_TASK_BUDGET`); lỗi kiểm chứng hoặc truy xuất là `failed`.
Receipt của thông báo vẫn được giữ để quan sát, không phải chứng nhận hoàn
thành nhiệm vụ. Dependency chỉ được mở sau task `completed` hợp lệ.

Trong vòng điều phối, `create_tasks.wait_for_results=true` cho phép chờ kết
quả đầu tiên ngay sau khi giao việc, không tốn thêm một lần gọi model chỉ
để chọn `wait_for_tasks`. Mặc định `false` giữ tương thích và cho phép trưởng
nhóm hỏi lại hoặc thực hiện hành động tức thời. Bảng nhiệm vụ hiện hành nằm
trong inbox; lịch sử action result không lặp lại toàn bộ bảng đó.

`create_tasks.wait_for_results="all"` và
`wait_for_tasks.wait_for_results="all"` chờ toàn bộ kế hoạch hiện hành trước
khi gọi model tổng hợp. `wait_for_tasks` mặc định vẫn trả kết quả tiếp theo.
Barrier này không đổi scheduler `FIRST_COMPLETED`: task phụ thuộc vẫn mở
ngay khi đủ điều kiện. Câu hỏi của worker trả quyền điều phối về leader;
Stop, deadline và kiểm quyền vẫn chặn toàn queue. Leader cố kết thúc sớm
phải qua barrier trước khi sinh lại kết luận.

Admission dự trù cả retrieval/draft/review cho task có nguồn, giữ riêng
input/cost cho leader tổng hợp và Critic. Lease không chiếm hết phần khả dụng:
quỹ đệm chưa phân bổ phục vụ top-up input/cost, không mượn lease đang chạy.
Worker trả kết quả task hoặc giới hạn xác minh, không sinh thêm phần hướng
dẫn chung qua các call assistance. Input bị chặn ở preflight Critic do
output/cost/deadline không được tính như đã gửi provider.

Nếu gate chặn paraphrase về sự vắng mặt trong toàn tài liệu, chỉ có thể
thay bằng `source_quote` nguyên văn thực sự nằm trong evidence đã cite,
rồi kiểm chứng độc lập bản mới. Không dùng quote để miễn kiểm chứng cho
paraphrase; không suy vắng mặt từ đoạn trích im lặng.

Giới hạn nhà cung cấp có mã `AI_QUOTA_EXCEEDED` hoặc `AI_RATE_LIMITED`,
khác `MAX_INPUT_TOKENS` của ngân sách thực thi. Critic/review không chuyển
lỗi quota thành kết luận tài liệu thiếu thông tin. Không trả nội dung exception
riêng tư, không tự retry/switch model. Chỉ thử lại khi quota đã phục hồi hoặc
đã chốt một cohort model khác cho toàn bộ cấu hình đối sánh.

`source_policy` phân biệt câu trả lời có nguồn được kiểm chứng, một phần,
thiếu nguồn và lỗi dịch vụ. Run kết thúc hoặc HTTP 200 không phải xác nhận
độ chính xác. Sửa vị trí trích dẫn phải qua kiểm chứng lại trước publication.
Ngân sách token đầu vào của Agent/nhóm là tổng các lần gọi model trong lượt,
bao gồm ngữ cảnh gửi lại; không phải kích thước một tài liệu hay số vector.
Khi lease thành viên được bổ sung input từ phần chưa phân bổ, dự toán chi phí
tương ứng được chuyển cùng một lần, chỉ khi cả hai chiều còn đủ sau phần
dành cho trưởng nhóm. Không đổi giới hạn root hoặc mượn lease đang dùng.
Chỉ dẫn dùng “citation số hiện tại” trỏ tới các chỉ số nguồn trong inbox,
không tự tạo yêu cầu thông tin thời sự. Yêu cầu thông tin mới nhất trong
phần còn lại của câu hỏi vẫn giữ điều kiện freshness và kiểm nguồn.

## Clarification, Approval Và Recovery

Các yêu cầu chờ ràng buộc owner, workspace, room, actor, branch, revision,
nonce và thời hạn theo hợp đồng. Approval dùng nội dung/model/nguồn đã đóng
băng; không chấp nhận câu trả lời văn bản thay cho quyết định duyệt.

Continuation chỉ nhận checkpoint còn đủ điều kiện và ngân sách còn lại.
Không tự phát lại thao tác ghi có kết quả chưa xác định. Rejection, Stop,
expiry và thu hồi quyền phải được phản ánh nhất quán ở run/task/outbox.

## File, Sổ Tay Và Học Tập

File export dựa trên source/answer đã lưu và được phép đọc, không nhận đường
dẫn máy chủ tùy ý hoặc chạy mã do model tạo. Download kiểm lại scope và lineage.

Notebook giữ riêng page/thread/selection. Chèn câu trả lời là thao tác của
người dùng, có kiểm stale page/anchor. API proposal và một số workflow còn để
tương thích không đồng nghĩa UI hiện hành đang gọi chúng.

LearningJourney hiện chỉ xem dữ liệu đã lưu. Chấm quiz lấy answer vector và
khóa đáp án từ server; client không tự gửi điểm để tạo tiến độ.

## Tương Thích Và Giới Hạn

Các endpoint tương thích được kiểm kê theo source nhưng không phải tính năng
UI được khuyến nghị. Bỏ một panel không tự xóa API hoặc dữ liệu cũ.
OpenAPI không chứng minh endpoint đã qua E2E, cũng không chứng minh output
AI đúng. Xem [nghiệm thu](reports/acceptance/README.md).
