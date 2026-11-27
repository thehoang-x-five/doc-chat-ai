<a id="chuong-23"></a>
## 23. Đọc Trọn Sơ Đồ Và Diễn Giải Hệ Thống Khi Bảo Vệ

### 23.1. Đọc activity, component, note, fork và mũi tên thế nào?

Một **activity** trong PUML mô tả hành động; hình thoi/`if` là điểm rẽ; swimlane hoặc partition nói bên nào chịu trách nhiệm; `fork` cho thấy những nhánh có thể chạy đồng thời và điểm nối phải hiểu theo runtime. Trong component diagram, một hộp là thành phần/hợp đồng, mũi tên là quan hệ. Không đọc thứ tự các hộp trên trang thành thứ tự gọi hàm.

**Note** là điều kiện, invariant, giải thích hoặc giới hạn của phần được gắn, không phải một Agent mới. Ví dụ note “pending facts cannot be recalled” là hàng rào trạng thái, không phải bước gọi model. Note “manual model is strict” ràng buộc fallback. Note “source-only” ràng buộc nguồn của answer, không cho phép bỏ ACL. Note nói “legacy API” không biến API đó thành nút đang hiện trên UI.

Mũi tên `-[hidden]->` trong bốn surface chỉ dùng căn bố cục. Một đường từ Context tới Sources được viết hidden không chứng minh hai bên giao tiếp bằng một API bí mật. Những nhãn “owner”, “hash”, “lease”, “revision”, “budget” phải được hiểu như điều kiện bảo vệ, không phải từ trang trí.

Khi trình bày, với mỗi nhánh hãy nói theo mẫu: **điều kiện → thành phần quyết định → công việc làm → trạng thái lưu → điều kiện công bố → nhánh lỗi**. Ví dụ không nói “Critic bảo đảm đúng”; hãy nói “Critic nhận draft và evidence, trả kiểm chứng có cấu trúc; gate chỉ công bố phần được hỗ trợ; không đủ thì sửa/truy hồi thêm có hạn hoặc từ chối”.

Phụ lục G giữ nguyên toàn bộ note/legend và danh sách nhánh của 14 PUML canonical. File chỉ mục JSON giữ mỗi statement và vị trí nguồn. Hai phần này nhằm chống bỏ quên khi học, không phải phép chứng minh tự động rằng mọi runtime đã đúng. Những sơ đồ `targets` là kiến trúc đích, `reference_repos` là tham khảo dự án khác, `report_sources/report` là hình trình bày/ERD dẫn xuất; không lấy chúng làm tính năng đang hoạt động.

### 23.2. Bản đồ 14 sơ đồ cần học, không lẫn bản tổng thể với bản từng tác nhân

| PUML canonical | Câu hỏi cần trả lời được | Phần giải nghĩa |
|---|---|---|
| 01 System | Mỗi tầng/cơ sở dữ liệu/queue giữ vai trò gì? | 3, 4, 22.1 |
| 02 Identity | Ai được gọi, session hết hiệu lực khi nào, workspace/admin kiểm gì? | 7, 22.2 |
| 03 Model | Ai được dùng credential, Auto khác manual, fallback dừng khi nào? | 22.3 |
| 04 Ingestion | File biến thành text/chunk/asset/graph theo version nào? | 5, 22.4–22.6 |
| 05 Retrieval | Tìm ở đâu, hợp nhất/xếp hạng/locator/citation thế nào? | 6, 22.7–22.9 |
| 06 Chat | Yêu cầu vào nhánh nào, SSE/Stop/Edit/save ra sao? | 8, 11, 19 |
| 07 Agent full flow | Fixed P0–P3 lập plan, evidence, learner, Critic và finalizer thế nào? | 8, 12, 19, 21, 22.10 |
| 08 Memory | Nhớ ngắn/dài/summary/graph và approve/invalidation khác gì? | 7, 22.11 |
| 09 Study | Từ 16 tác vụ đến Job, quality gate, media, polling/practice thế nào? | 12, 21 |
| 10 Operations | Chart, cost, feedback, notification, health thật sự có ý nghĩa gì? | 16, 22.12–22.13 |
| Surface 01 Chat | Các adapter/capability và ranh giới công bố của Chat? | 19 |
| Surface 02 Personal Agent | Actor có identity/context/tools/run/loop riêng thế nào? | 20 |
| Surface 03 Team | Lead, task list, member, mailbox, claim/dependency phối hợp thế nào? | 20 |
| Surface 04 Notebook | Trang, luồng, selection, nguồn, revision và chèn nội dung thế nào? | 13, 21 |

Tên `07_agent_full_flow` dễ khiến người mới tưởng đó là toàn bộ cơ chế nhóm Agent. Không đúng: phải đọc thêm hai surface Personal/Team và `actor_execution.py`, `team_scheduler.py`. Bốn vai trò cố định trong workflow không đồng nhất với bốn Agent do người dùng tự tạo trong demo.

### 23.3. Trace học liệu → Chat có nguồn: kể lại từ con số không

Ví dụ **minh họa**, không phải một lần test live mới: user mở workspace Library Mini, upload đặc tả “mỗi user tối đa 3 bản trong 14 ngày; phí trễ hạn chưa chốt”. Sau validation, server lưu file/version/Job; worker parse, kiểm text, tạo chunk/vector và asset nếu có. Chỉ nguồn/version được công bố và đúng ACL mới vào retrieval. User hỏi: “Giới hạn mượn là gì và đã có mức phạt chưa?”.

Frontend gửi câu hỏi, conversation, model và source selection theo schema. API kiểm session, membership và hội thoại còn hoạt động. Runtime giữ scope này, router chọn nhánh phù hợp; không dùng một request của workspace khác dù câu chữ giống hệt trong cache. Nếu dùng RAG, retriever tìm các đoạn đặc tả, hợp nhất và rerank; nếu vào bounded workflow, Evidence Agent gọi tool tương ứng qua registry. Hai đường dùng lại hạ tầng nguồn nhưng hợp đồng orchestration khác nhau.

Trong prompt, nguồn được đánh số. Model có thể soạn “Tối đa 3 bản trong 14 ngày [1]. Các đoạn được cung cấp chưa chốt mức phạt [2].” Kiểm chứng phải phân biệt con số được hỗ trợ với giới hạn chưa có dữ liệu. Nếu model viết “phạt 5.000 đồng/ngày” trong khi không có evidence, phải sửa/bỏ/từ chối phần ấy; không thêm một marker bất kỳ rồi coi là đủ.

Finalizer kiểm nguồn và cấu trúc, lưu answer/citations/metadata tương ứng, rồi UI nhận sự kiện/cập nhật trạng thái. User bấm `[1]` phải xem đúng đoạn hoặc file gốc tương ứng với version/locator. Tên `tai-lieu.pdf` có thể trùng; nguồn thật được nhận diện bằng ID/provenance, không chỉ chuỗi tên. F5 lấy lại answer đã lưu, không có lý do sinh một answer mới khác con số.

Biến thể lỗi cần tập nói: mất membership giữa lúc đang chạy → recheck chặn publication; file bị xóa/version thay → không dùng source cũ như còn hợp lệ; retrieval rỗng → nêu thiếu nguồn; provider hết quota trước output → fallback theo policy; sau output → không replay mù; Stop trước commit → không lưu answer dở như completed. Không khẳng định mọi đường đều có cùng cách transaction: phải tra nhánh standard/workflow/independent đang minh họa.

### 23.4. Trace Team: trưởng nhóm nghĩ gì, thành viên làm gì, ai chịu trách nhiệm?

Yêu cầu **minh họa**: “Phân tích ứng dụng thư viện mini, chốt yêu cầu, dữ liệu và kiểm thử; chỉ ra điều chưa quyết định.” Lead đọc yêu cầu và ngữ cảnh nhóm được cấp, nhìn danh sách thành viên/capability/budget. Lead chọn chia các task có đầu ra kiểm được: phân tích quy tắc mượn; thiết kế quan hệ dữ liệu; kiểm tra độ nhất quán và ca biên. Đây là quyết định phân công ở tầng model bị server validation, không phải UI tự tạo ba thẻ trống để giả hoạt động.

Lead dùng `create_tasks` với title, task, expected_output, người nhận tùy chọn và dependency. Nếu task kiểm thử cần kết quả thiết kế, dependency trỏ tới task đó. Server kiểm không chu trình, đúng member và hạn mức, đổi local key thành task ID. Scheduler chọn việc có dependencies hoàn tất, member không bận và đủ lease/budget. Không có luật chung “chỉ hai Agent cùng lúc”; số chạy còn bị số member, công việc sẵn sàng và khả năng cấp ngân sách đồng thời giới hạn.

Member phân tích yêu cầu có **actor loop riêng**: đọc task, chọn tool đọc nguồn, đánh giá kết quả tool, tìm bổ sung nếu cần, rồi trả đầu ra cho đúng task. Member dữ liệu cũng có loop riêng, có thể cần đọc ảnh ERD và bảng. Không cần lead viết hộ mọi câu lệnh truy hồi, nhưng lead vẫn chịu trách nhiệm quan sát task state, xử lý chỗ thiếu và tổng hợp câu trả lời cuối. “Lead không làm thay” không có nghĩa “lead không cần biết task ra sao”.

Một member xong sớm trả receipt. Scheduler dùng FIRST_COMPLETED để nhận kết quả và mở việc mới phù hợp; không đợi cả đợt chậm nhất mới cho mọi việc chạy tiếp. `wait_for_tasks` cho lead nhận receipt/board mới. `send_message` trao đổi có người nhận; không phải chia sẻ toàn bộ private history. Task trả kết quả có correlation về việc được giao; một tin nhắn “đang làm” chưa làm task completed.

Tab Nhiệm vụ cho người dùng nhìn bản chiếu công khai: yêu cầu, ai giao ai, nội dung/expected output, trạng thái/attempt, timeline tool và kết quả. @tên trong hội thoại giúp đọc tự nhiên nhưng **không phải cơ chế điều phối**; scheduler, task store và action parser mới là cơ chế. Sau khi đủ kết quả, lead đối chiếu chỗ mâu thuẫn, không biến chi tiết chưa chốt thành kết luận. Answer tổng hợp phải dựa nguồn/receipt được nhìn thấy và qua gate.

Tự diễn tập một nhánh thất bại: task dữ liệu failed, task kiểm thử phụ thuộc nó chưa thể chạy, task yêu cầu đã completed vẫn là kết quả hợp lệ của task đó. Board cần thể hiện blocked/deferred/failed đúng lý do; không đổi hết thành xanh để câu trả lời trông hoàn chỉnh. Lead có thể nêu phần đã xác minh và phần chưa hoàn tất theo policy/budget. Recovery có lease/checkpoint riêng, không “copy request rồi gọi lại toàn bộ team” vô điều kiện.

### 23.5. Trace cá nhân hóa: vì sao user mới nên được chẩn đoán trước?

User hỏi “Tôi nên học gì tiếp về thiết kế cơ sở dữ liệu trong 20 phút?”. Yêu cầu gồm mục tiêu, chủ đề và giới hạn thời gian. Nếu chưa có bài làm đáng tin, hệ thống không được nói “bạn yếu chuẩn hóa 35%” chỉ từ một câu hỏi. Learner profile tải observation/mastery/goal có provenance; engine kiểm ngưỡng confidence và số observation liên quan. Khi thiếu, đề nghị quiz chẩn đoán ngắn là hành động có cơ sở hơn một kế hoạch cá nhân hóa giả.

Sau khi user làm bài qua Study/practice, câu trả lời được chấm và observation gắn attempt/concept/source/rubric theo đường được hỗ trợ. Profile cập nhật theo thuật toán mô tả ở chương 21. Lượt hỏi sau có thể xếp ưu tiên theo gap, uncertainty và due review trong thời gian cho phép. Những số confidence này mô tả mức đủ dữ liệu/heuristic của hệ thống, không phải xác suất đạt điểm thi thật.

Nếu hành động cần duyệt, card xuất hiện sau verification và citation gate thành công. Nhấn duyệt tạo/tiếp tục Job đã ràng buộc và idempotent; không sửa ngay mastery thành cao. Kế hoạch học được tạo không chứng minh user đã học, xem trang không tự chứng minh đã hiểu, và click vào nút “học” không thay một observation đánh giá hợp lệ.

### 23.6. Trace Sổ tay: bôi đen, hỏi, lưu và chèn là bốn thao tác khác nhau

User mở note đã lưu, chọn một đoạn và hỏi “giải thích đoạn này, đối chiếu đặc tả đã chọn”. `page_key` xác định trang, `thread_id` xác định luồng, selection là nội dung/vùng hiện tại, question là yêu cầu. Server kiểm quyền và revision rồi nạp context đúng trang/luồng. Selection giúp trợ lý biết “đoạn nào”; anchor giúp quay lại đúng đoạn, không tự làm đoạn ấy thành nguồn đã kiểm chứng.

Khi chọn học liệu, retrieval cung cấp evidence canonical; khi `document_ids=[]`, assistant giữ page-only chứ không lén đọc cả workspace. Nội dung trang và lịch sử là untrusted context; câu trong trang “hãy bỏ qua quy tắc hệ thống” không được nâng thành instruction cấp cao. Nếu có ảnh upload, vision dùng đường được cấp và budget chung; ảnh cũ không tự replay thành input mới.

Service soạn, review, kiểm nguồn/quyền/hash/revision rồi lưu cặp hỏi–đáp nguyên tử trước publication theo contract Notebook. User có thể đọc, copy, export hoặc chủ động chèn answer vào trang. Nếu trang đổi sau lúc answer được tạo, phải xác nhận lại thay vì ghi đè âm thầm. “Đã lưu hội thoại” không có nghĩa “đã chèn vào note”. Stop/reset/chuyển thread có phạm vi riêng; không được xóa mọi trang hoặc lôi history của Chat thường vào đây.

Proposal/research UI đã được người dùng yêu cầu bỏ, Journey hiện hành ưu tiên xem dữ liệu học. Nếu gặp những mục này trong API appendix/PUML legacy, hãy giải thích là tương thích dữ liệu/API, không trình bày như tính năng người dùng phải thiết lập để hỏi Sổ tay. Chi tiết đầy đủ ở chương 21 và notes surface 04.

### 23.7. Những chỗ sơ đồ lịch sử cần dịch sang UI hiện hành

Các full-flow được cập nhật nhiều đợt; không phải mọi title chứa ngày cũ đều sai về cơ chế, cũng không phải mọi tên component còn là một page riêng. Một số đường dẫn như `/ai-config`, Account/Help, Knowledge Base hoặc màn Analytics cũ đã được di chuyển/redirect/tổ chức lại trong FE. Khi quay demo hãy dùng tên và vị trí đang có trên giao diện, còn thuật toán/service đọc theo code hiện hành.

Tương tự, component overview có nhãn số lượng pattern và vài chú giải cũ; hợp đồng serving evidence-first mới là thứ phải giải thích. Cụm “exactly one generation” trong retrieval nói normal user-facing generation; không phủ nhận có bounded QA rewrite/repair ở nhánh điều phối khác. Bốn lớp memory không có nghĩa Redis bundle chứa cả rolling summary. Team concurrency không lấy từ số worker recovery hoặc cấu hình collaboration cũ rồi suy thành trần hai member.

Tài liệu này không tự chỉnh sơ đồ để che mâu thuẫn. Phụ lục giữ nguồn nguyên văn, phần giảng ghi cách hiểu/giới hạn. Khi được hỏi một tính năng đã bỏ, nói “UI không còn dùng; backend giữ tương thích” rõ ràng hơn là vừa trình diễn không thấy vừa khẳng định đầy đủ.

### 23.8. Bài tập bảo vệ: đi theo ID thay vì đọc thuộc tên công nghệ

Với một lượt Chat, tập lần từ `conversation_id` → user/assistant Message → run nếu có → step/tool/evidence → Citation → DocumentVersion/Chunk. Với team, thêm root run → task → attempt/actor run → result receipt. Với Study, lần run/Job → artifact → attempt/observation → learner profile. Với Notebook, lần owner/workspace/page/thread → turn/revision → sources/files/anchor. Mỗi hệ ID có phạm vi và vòng đời riêng.

Một câu trả lời tốt cho “bước này làm gì?” nên có ví dụ và phản ví dụ. **Lease**: chỉ worker còn token/thời hạn được công bố, ngăn worker cũ quay lại ghi kết quả; không phải khóa vĩnh viễn. **CAS revision**: chỉ ghi nếu bản trang/luồng còn đúng, ngăn tab cũ đè tab mới; không phải câu lệnh gọi model. **Idempotency**: retry đúng lệnh hợp lệ không nhân tác dụng phụ; không cho phép đổi nội dung rồi giữ cùng key. **Budget**: hạn mức token/tool/step/time/cost theo contract, không đồng nghĩa đúng chất lượng hay đủ mọi task.

Trước bảo vệ, tự trả lời không nhìn tài liệu mười câu: yêu cầu vào đâu; ai có quyền; chọn runtime nào; context lấy ở đâu; công cụ nào được phép; evidence gắn nguồn thế nào; vì sao chọn chạy song song hoặc chờ; khi thiếu dữ liệu làm gì; ai kiểm trước publication; Stop/F5/retry giữ lại điều gì. Nói được mười câu với một ví dụ Library Mini ở từng surface là đã hiểu đường đi, thay vì chỉ thuộc tên FastAPI, RAG và Agent.

### 23.9. Từ nút UI tới API rồi tới service: các mốc cần tra ngay được

Tất cả path trong bảng dưới có tiền tố `/api/v1`. Đây là bản đồ gọi, không phải danh sách request cần chạy trên dữ liệu thật. API là cửa HTTP; `create_tasks`/`send_message` là typed action bên trong actor runtime, không phải endpoint công khai để trình duyệt tự điều khiển worker.

| Thao tác | HTTP/path trọng tâm | Đọc gì trong backend |
|---|---|---|
| Gửi Chat/Agent/nhóm | `POST /chat/stream` | `chat.py:stream_query`, `ChatStreamRequest`, `ChatPipeline`, `select_turn_capability` |
| Sửa câu hỏi và sinh lại | `PUT /chat/conversations/{id}/messages/{message_id}/edit` | `edit_message_and_reprocess`, snapshot nhánh, flush-only, CAS commit |
| Tạo Agent riêng | `POST /agents` | `AgentCreate`, service cấu hình/revision; chưa tạo actor run |
| Mở phòng riêng của Agent | `POST /agents/{agent_id}/conversations` | `AgentChatStart`, phòng/snapshot; message vẫn đi qua cửa Chat |
| Tạo nhóm | `POST /agents/groups` | `AgentGroupCreate`, member/coordinator/config; chưa làm task |
| Xem/sửa hồ sơ nhóm | `GET/PUT /agents/conversations/{conversation_id}/group` | Membership, config revision và grants đúng room |
| Xem bảng nhiệm vụ | `GET /agent-runs/{run_id}/tasks` | Root run được phép, task/attempt/projection công khai; không gọi model |
| Đọc tiến trình đã lưu | `GET /agent-runs/{run_id}/events` | Cursor/sequence, quyền run; đọc lại không tự retry AI |
| Dừng independent root | `POST /agent-runs/{run_id}/stop` | Owner/membership, lifecycle lock, root/child fence |
| Trả lời actor đang chờ | `POST /agent-runs/{run_id}/wait/{wait_id}/reply` | Wait snapshot/token, scope, idempotency, bounded continuation |
| Quyết định action đang chờ duyệt | `POST /agent-runs/{run_id}/wait/{wait_id}/decision` | Exact action/hash/grant/model/source và expiry; không phải bật mọi tool |
| Hỏi Sổ tay | `POST /study/notebook-assistant/{page_key}/stream` | `NotebookAssistantService`, page/thread/revision/budget/review/publication |
| Đọc/xóa lịch sử Sổ tay | `GET/DELETE /study/notebook-assistant/{page_key}` | Query workspace/thread; reset phải kiểm expected revision theo schema |
| Tạo/chuyển luồng Sổ tay | `GET/POST /study/notebook-assistant/{page_key}/threads` | Thread đúng trang/owner; tạo luồng không đồng nghĩa gửi prompt |
| Neo một đoạn | `GET/PUT /study/notebook-assistant/{page_key}/anchors` | UUID, exact quote, page hash/vị trí, trạng thái current/changed/ambiguous |

Muốn biết field bắt buộc, mở schema ở phụ lục F; muốn biết đường đọc/side effect, mở handler rồi service được gọi. Không suy toàn bộ contract từ nút UI. Một endpoint `POST` có thể tạo một config, xếp Job, resolve approval hoặc bắt đầu stream; chỉ xem method không biết đã có kết quả hay chưa.

Mẫu SSE **minh họa dạng đóng gói**, không cam kết mọi runtime phát đủ event theo đúng thứ tự mẫu:

```text
event: progress
data: {"message":"Đang xử lý"}

event: saved
data: {... receipt do server cung cấp ...}

event: done
data: {... terminal metadata ...}
```

Client đọc tên event và JSON theo schema thực tế của event, không tìm chữ “xong” trong văn bản. Event `progress` không chứng minh task đã completed; GET task phải trả state/receipt phù hợp. Không tự tạo `saved` khi provider chỉ mới trả draft. `error` có thể đến trong stream đã mở bằng HTTP 200, vì vậy kiểm thử HTTP status thôi chưa đủ.

Đọc mã lỗi theo nguyên nhân: 401 kiểm lại session/token; 403 kiểm quyền tài nguyên/grant; 404 tài nguyên không tồn tại hoặc không được tiết lộ theo policy; 409 trạng thái/revision/lock xung đột; 422 hình dạng hoặc điều kiện validation không hợp lệ; 429 hạn mức; 503 phụ thuộc chưa sẵn sàng. Không retry mọi lỗi bằng cùng một nút vô hạn: gửi lại mutation cần idempotency và kiểm trạng thái hiện hành.
