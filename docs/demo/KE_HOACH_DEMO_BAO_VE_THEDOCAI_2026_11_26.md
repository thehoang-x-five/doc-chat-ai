# Kế Hoạch Demo Bảo Vệ TheDocAI

Kịch bản chuẩn bị ngày 26/11/2026, rà lại theo runtime ngày 30/11/2026. Đề tài: **Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân**.

Demo dùng một bài toán xuyên suốt: nhóm phân tích thiết kế ứng dụng quản lý thư viện mini. **TheDocAI là sản phẩm được trình diễn**; thư viện mini là bộ học liệu thiết kế tổng hợp để phân tích, không phải ứng dụng thư viện đã được triển khai. Kịch bản chính khoảng 12–15 phút; vòng kiểm thử đầy đủ thực hiện trước buổi bảo vệ, không chạy hết trước hội đồng.

## 1. Mục Tiêu Và Tiêu Chí Thành Công

Buổi trình diễn cần cho thấy chuỗi: học liệu đa định dạng → tìm bằng chứng → Chat/Agent phân tích → nhóm chia việc và nhận kết quả thật → ghi chú có nguồn → đề xuất bước học theo dữ liệu hiện có. Mỗi kết luận phải có nguồn hoặc giới hạn rõ; task đã hoàn thành kỹ thuật không mặc nhiên là nội dung đã đúng.

| Trọng tâm | Minh chứng phải mở được | Không dùng thay bằng |
|---|---|---|
| Chat có nguồn | Câu trả lời, citation, đoạn trích/file gốc | Một câu trả lời có vẻ hợp lý không nguồn |
| Agent tự chủ | Đúng Agent, tool/evidence và kết quả của run | Avatar/tên vai trò trong một prompt |
| Agent Team | Giao task có người nhận, kết quả thành viên thật, lead tổng hợp | Lead đóng giả ba người trong một đoạn văn |
| Song song | Các attempt có khoảng thực thi chồng nhau, task độc lập | Hai tin nhắn xuất hiện gần nhau |
| Đa phương thức | Ảnh thật được cấp, quan sát đúng và đối chiếu bảng/ERD | Ghi sẵn mã cần đọc vào prompt |
| Quyết định học tập | Typed decision, evidence hồ sơ, thời gian và lý do | Kế hoạch tự soạn rồi coi là mastery đã đo |
| Sổ tay | Lượt hỏi riêng theo trang/luồng, citation, chèn chủ động | Answer Chat thường hoặc tự sửa note không xác nhận |

## 2. Trạng Thái Kiểm Thử Và Điều Cần Hiểu Đúng

### Trạng Thái Dùng Cho Lần Diễn Mới

Runtime hiện hành dùng trần chung **64.000 input, 10.000 output token,
8 tool call và 240 giây**, không cấp mới toàn bộ trần cho từng thành viên.
Tám học liệu đều READY_ENRICHED. Lần kiểm chỉ đọc ngày 30/11 chưa có quiz,
LearningObservation hay LearnerMastery trong workspace demo; vòng học đầy
đủ bên dưới là việc phải rehearsal, chưa phải kết quả đã đạt.

[Ca Team đã rà nội dung ngày 28/11](../research/results/2026-11-28/product_team_postfix_v5_audit.json)
có ba task hoàn tất, ba câu trả lời thành viên riêng, attempt chồng thời gian
và trưởng nhóm tổng hợp đúng; dùng 46.419 input/3.766 output token trong
khoảng 156 giây. Phòng đúng là `f53a66e6-9798-4f2b-ae10-d4523d5918e8`.
Đây là lịch sử của revision trước, không chứng minh mọi câu hoặc revision
vừa sửa đều đạt. [Biên nhận kiểm định mới](../research/results/2026-11-30/manifest.json)
ghi rõ phạm vi đã chạy và chưa chạy. Các con số 32.000 token và các thất bại
v5-v9 bên dưới thuộc lịch sử 26/11, không phải giới hạn runtime hiện hành.

### Cập Nhật Sau Chiến Dịch Mở Rộng26/11

Đã chạy **36 ca v5** trên Chat, Agent, nhóm và Sổ tay. Screen đạt **22/36**, nhưng đọc lại nội dung chỉ chốt **14 PASS, 12 PARTIAL, 5 FAIL, 5 ERROR**. Không dùng 22/36 để gọi là độ chính xác. Thêm **2 lượt v6**, **5 lượt v7**, **1 ca tư vấn chung v8** và **2 lượt cùng nhóm v9**, tổng cộng **46 lượt** lưu riêng; không gộp các phiên cấu hình thành một tỷ lệ.

Người dùng cho phép tăng giới hạn chung **4 → 8 tool call**. API/Agentic worker đã nạp; vẫn 32.000 input token, 10.000 output, 240 giây, cùng model và ACL. V7 dùng cấu hình truy hồi gọn: câu hỏi đơn đọc mục tiêu với `top_k=2`, nhiều nguồn có thể dùng 4 đoạn; skill chỉ chứa phương pháp, không chứa đáp án. Hai ca nhóm G01/G02 v7 đã có kết quả task thật và lead tổng hợp đúng, không chỉ handoff.

**Chưa đạt ca ba thành viên hoàn tất:** G11 v7 có ba attempt thực sự chồng lấp, nhưng không đủ kết quả công bố trước giới hạn token. G09 vẫn có lỗi/quota và task deferred; G04 v7 chạm giới hạn kiểm chứng. Vì vậy không trình diễn “ba người đều hoàn thành” từ các lượt này. Khi hội đồng hỏi, mở cả kết quả lỗi và giải thích giới hạn tài nguyên chung.

Chi tiết từng câu trả lời, verdict thủ công, số nguồn, task và link phòng ở [Kết quả kiểm thử workspace](KET_QUA_KIEM_THU_WORKSPACE_DEMO_2026_11_26.md), JSON cùng tên giữ raw answer và thread ID. Các phòng kiểm thử đã thêm tiền tố **V5/V6/V7/V8/V9 - Gxx** để không nhầm các phiên; không xóa lịch sử. Sổ tay chọn trang thiết kế rồi chọn **Kiểm chứng Gxx** trong danh sách hội thoại.

Browser chỉ đọc đã xác minh Chat/Agent/nhóm mở đúng answer đã lưu, tab Nhiệm vụ hiển thị ba task thật và không còn spinner ở lịch sử terminal. Screenshot nằm trong `server/evaluation/results/demo-campaign-browser-20261126-v2/`; ảnh mở danh mục Sổ tay chưa đủ chứng minh đã xem đúng thread, có probe riêng sau đó. Các phiên browser tạm đều thu hồi, không đổi mật khẩu hoặc giả response API.

Sau bản sửa UI, `demo-campaign-browser-20261126-v5-task-status/receipt.json` đạt **10 assertion**, có **6 view** desktop/mobile và Sổ tay đúng thread; budget handoff hiển thị **Cần lượt tiếp**, không còn báo goal hoàn tất. FE231/231, typecheck/lint/build đạt, smoke15/15. Hồi quy lớn trước sửa intent: **1.336 đạt,4 skip migration**; hồi quy sau sửa intent: **171/171**, gồm cả bốn migration trong DB riêng. Không cộng hai suite giao nhau thành tổng độc lập.

Ca tư vấn chung v8 phát hiện câu “không cần đọc học liệu” bị hiểu nhầm thành yêu cầu dữ kiện nguồn. Đã sửa nhận diện phủ định, giữ source_only và các yêu cầu hóa đơn/hợp đồng/nguồn khác. Bốn ca tái hiện đều đỏ trước sửa, bộ kiểm liên quan sau sửa đạt. Ở hai lượt v9, journal public lưu2 rồi3 kết quả tư vấn đúng phạm vi với source_specific=false, nhưng root chưa công bố assistant answer vì lỗi thực thi/provider. Đây là sửa lỗi intent có minh chứng, **không phải** hai lượt nhóm đạt trọn vẹn.

Receipt v3 cũ ghi **6/7 ca đạt theo assertion của runner**. Receipt v4 ở phòng quyết định riêng ghi **1/1**. Không gộp hai lượt thành “7/7 trong một lần”. Các ca cũ chạy API/model thật và giữ lịch sử; không đồng nghĩa mọi flow đã được bấm trên browser.

Rà nội dung lại cho thấy tiêu chí cũ còn hẹp:

| Ca cũ | Đã chứng minh | Giới hạn nội dung/minh chứng |
|---|---|---|
| Chat chính sách | Đúng 3 phiếu/14 ngày, có nguồn | Chưa kiểm hết xung đột, bảng quyền và thiếu dữ kiện |
| Chat hỏi tiếp | Nhớ đúng mã DEMO-LIB-26 | Chỉ là continuity của hội thoại đó |
| Agent đọc ảnh | Đúng VIOLET-17 và COPY-DEMO-03 | Chưa đủ xác nhận toàn bộ trạng thái nút hoặc quan hệ ERD |
| Nhóm lượt 1 | Task Requirements và public response thật | Peer có câu từ chối thừa; lead bị prompt cũ yêu cầu chỉ nói bước tiếp, chưa là tổng hợp tự nhiên |
| Nhóm lượt 2 | Task QA và public response thật | QA chưa chỉ ra rõ POL-05 ghi “chưa quyết định”; không thể coi nội dung hoàn toàn đạt |
| Sổ tay | Đúng 14 ngày và nguồn | Lặp hai phiên bản câu thay vì đúng một câu |
| Quyết định v3 | Có partial answer an toàn | Không có typed learning_decision nên ca không đạt |
| Quyết định v4 | Có typed diagnostic_quiz 5 phút, profile_confidence=0 | Chưa chứng minh vòng làm bài → cập nhật profile → cá nhân hóa tiếp theo |

Kiểm tra DB chỉ đọc ngày 26/11 xác nhận: workspace chính còn, tám nguồn READY_ENRICHED, bốn room lịch sử không bị xóa, hai task nhóm completed có result/event, không active run và chưa có LearningObservation. Vì vậy không thấy các trường hợp khác trong lịch sử là đúng: **chuẩn bị rubric/câu hỏi không tự tạo ra hội thoại đã chạy**. Vòng mới dùng receipt `final-demo-campaign-20261126-v5.json`, giữ riêng mọi lỗi và review nội dung.

## 3. Chuẩn Bị Máy Và Workspace

Tài khoản chính: `52300065@student.tdtu.edu.vn`, chủ workspace cũ `huhuhu`. **Chọn workspace riêng `DEMO - Thiết kế thư viện mini`**, không chọn `huhuhu` và không chuyển sang `thehoang.acc@gmail.com`.

Workspace ID: `08aa4504-b4e0-467a-929b-3984960a3098`. FE: <http://127.0.0.1:5173>. API docs: <http://127.0.0.1:8000/docs>. Các link room chỉ dùng được trên DB máy đã chuẩn bị và vẫn cần đăng nhập đúng tài khoản.

Trước giờ bảo vệ:

1. Cắm nguồn, chuẩn bị mạng ổn định, tắt thông báo cá nhân, để zoom trình duyệt 100% và kiểm màn chiếu.
2. Kiểm FE/API/DB/Redis/MinIO và worker đang chạy; không rebuild hoặc nâng dependency sát giờ.
3. Đăng nhập, chọn đúng workspace, mở tám học liệu và kiểm không đang indexing/error.
4. Kiểm model được cấu hình và quota thực tế. Receipt cũ dùng `gemini-3.1-flash-lite`; listing available không bảo đảm call mới thành công.
5. Mở sẵn các tab Chat, Agent, nhóm, Sổ tay, quyết định và PDF này. Không để lộ API key/token/storage credentials.
6. Mở lịch sử đạt để có dự phòng. Nói rõ khi chuyển từ live sang replay, không diễn lại history như đang chạy.
7. Không xóa lịch sử fail, không nạp gold/rubric vào nguồn, không chỉnh status DB thành completed/READY hay tạo điểm để màn hình đẹp.

## 4. Dữ Liệu Chuẩn Và Đáp Án Đối Chiếu

Chỉ tám file trong manifest `sources` được ingest. Gold/README/manifest/kế hoạch demo/skill là chỉ dẫn kiểm tra hoặc phương pháp, không phải evidence nghiệp vụ.

| File | Dùng làm gì | Điểm cần đối chiếu |
|---|---|---|
| 01_project_policy.md | Chính sách POL-1.2 | 3 phiếu mở, 14 ngày; phạt chưa quyết định; bản 5/21 đã bị thay |
| 02_requirements.docx | SRS-1.2 và tiêu chí | 2 lên 3 được; 3 lên 4 bị chặn; một Loan mở/Copy |
| 03_permissions.csv | Ma trận PERM-1.2 | Librarian xác nhận mượn/trả; LibraryAdmin không mặc nhiên được; Reader chỉ xem của mình |
| 04_data_dictionary.xlsx | Thực thể và Rules | Loan.copy_id → Copy; Reservation.book_id → Book; NULL mức phạt không là 0 |
| 05_design_review.pdf | Quyết định REV-1.2 | Đối chiếu nguồn/phiên bản và phần còn mở |
| 06_superseded_draft.txt | DRAFT-0.3 | 5 phiếu/21 ngày là nháp, bị thay; dùng để thử conflict |
| 07_erd.png | Hình ERD | Loan nối Copy, Reservation nối Book |
| 08_librarian_mockup.png | Ảnh UI thiết kế | VIOLET-17, COPY-DEMO-03 on_loan, nút xác nhận bị vô hiệu hóa |

Không nói “ba quyển” nếu câu hỏi đang cần phân biệt đầu sách, Copy và phiếu: quy tắc chính thức là tối đa ba Loan đang mở, mỗi Loan gắn một Copy. Trả đúng due_at chưa quá hạn. Ngày 26/11/2026 09:00 +07 cộng 14 ngày là 10/12/2026 09:00 +07. Những ca thư viện ở đây là **tiêu chí đề xuất**, không phải kết quả kiểm thử một phần mềm thư viện có thật.

## 5. Thiết Lập Agent Và Skill

Bốn vai trò dùng actor loop độc lập; năng lực nền không chỉ là tên/prompt. Mỗi Agent có model, revision, nguồn và grants được server kiểm. Skill là phương pháp làm việc được nạp bằng `read_skill`, không cấp tool mới, không chứa đáp án VIOLET-17 hay số liệu 3/14 để “học thuộc”.

| Vai trò | Công việc thực tế | Skill phương pháp |
|---|---|---|
| Lead | Chọn phân công, dependency, thu kết quả và tổng hợp | evidence-team-coordination |
| Requirements | Đọc đặc tả, quyền, điều kiện, tiêu chí | requirements-source-analysis |
| DataDesigner | Đọc ERD/bảng/ảnh, phân biệt thực thể và khóa | multimodal-data-design-review |
| QA | Kiểm chứng kết luận, conflict và ca biên | evidence-boundary-review |

Hướng dẫn chung: kết luận trực tiếp; dữ kiện cần evidence/citation; nguồn ghi chưa quyết định phải nêu đúng; không từ chối chung sau đoạn đã xác minh; không bịa điểm/PASS; chỉ làm phần được giao; không web. Root budget hiện hành là 64.000 input/10.000 output, 8 tool call/240 giây. Số assignment khác tool budget; nhóm có nhiều người không được cấp thêm một root budget cho mỗi người.

Không bỏ gate/budget để lấy ảnh demo đẹp. Nếu ba task không đủ tài nguyên, lưu rõ deferred/handoff và xem là ca chưa đạt mục tiêu song song, không sửa receipt thành PASS. Nếu cần thay policy tài nguyên chung, phải quyết định riêng và chạy lại kiểm chứng; không giả mỗi member có thêm một budget root.

## 6. Mở Đúng Các Kết Quả Đã Có

| Vị trí | Link/phòng | Cách tìm |
|---|---|---|
| Chat chính sách | [Mở Chat](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=591159de-bf5d-4afd-9acd-4c4006b0a7fe) | Tìm câu hỏi POL-1.2 và mã DEMO-LIB-26 |
| Agent ảnh | [Mở DataDesigner](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=0637a83a-25e8-4b06-abfd-159b474746eb) | Tìm VIOLET-17; mở đúng câu mới nhất có ảnh |
| Nhóm lịch sử | [Mở nhóm và hồ sơ](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=854ccd31-c1b4-44d0-afe5-e5637139ca1d&agent_group=1) | Hồ sơ → icon checklist “Nhiệm vụ” → chọn đúng “Lượt làm việc” |
| Quyết định riêng | [Mở quyết định](http://127.0.0.1:5173/chat?workspace_id=08aa4504-b4e0-467a-929b-3984960a3098&conversation_id=c6b0a953-7929-491f-94c0-081663acf5b2) | Một yêu cầu 5 phút, có typed decision; không dùng partial ở Chat chính |
| Sổ tay | Workspace trên → Sổ tay | Trang Library Mini, `note-779`; mở Trợ lý và chọn đúng thread kiểm chứng |

Mỗi room nhóm lưu task của chính nó. Chọn nhầm nhóm trùng tên, nhầm workspace hoặc nhầm lượt cũ có thể thấy ít/không có task. Panel Nhiệm vụ mặc định chỉ một lượt, không phải toàn chiến dịch. Các room vòng mới tên `Kiểm chứng Gxx-… - chat/agent/group`; thread Sổ tay tên `Kiểm chứng Gxx-…`. Danh mục chính xác được bổ sung từ receipt mới sau khi chạy, không dùng UUID giả.

## 7. Kịch Bản Chính Trong 12 Đến 15 Phút

| Thời lượng dự kiến | Phần trình diễn | Minh chứng |
|---|---|---|
| 0:00–1:00 | Mục tiêu và workspace/sourcepack | Tám nguồn đúng trạng thái, không phải dữ liệu thư viện vận hành |
| 1:00–3:00 | Chat có nguồn và thiếu dữ kiện | 3/14; mức phạt chưa quyết định; mở citation |
| 3:00–5:00 | Agent đa phương thức | Ảnh thật; mã nhìn thấy, nút disabled; ERD đối chiếu bảng |
| 5:00–9:00 | Nhóm và bảng nhiệm vụ | Phân công → tool/evidence → receipt → lead tổng hợp |
| 9:00–13:00 | Vòng học cá nhân | Quiz thật → tự làm → chấm server → hồ sơ → hỏi bước học tiếp |
| Phần phụ nếu còn thời gian | Sổ tay | Selection/nguồn, answer, chèn chủ động |
| 13:00–15:00 | Tổng kết và câu hỏi | Kết quả, giới hạn, mở lịch sử/trace khi cần |

Đây là thời gian thuyết trình, không phải latency bảo đảm. Chỉ chọn 2–3 lệnh live đã rehearsal thành công; phần còn lại mở history và chỉ rõ replay. Nếu model chậm hơn cửa sổ dự kiến, chuyển phần trình bày khác; không bấm Gửi lại liên tục.

### 7.1. Chat trả lời có nguồn và không bịa phần thiếu

Chọn policy và bảng dữ liệu khi cần, tạo hội thoại sạch cho lần diễn mới. Gửi:

> Theo tài liệu hiện hành được chọn, lập bảng gồm giới hạn phiếu mượn đang mở, thời hạn mượn và mức phạt mỗi ngày. Giữ phần xác minh được, ghi rõ phần chưa quyết định và dẫn nguồn.

Expected: 3; 14 ngày; mức phạt chưa quyết định, không 0 đồng và không số tiền tự tạo. Mở một citation cho 3/14 và một đoạn POL-05/Rules cho phần chưa chốt. Lời nói: “Hệ thống giữ phần có bằng chứng và tách phần thiếu, không buộc cả câu thành từ chối.”

Ca hỏi tiếp không cần tạo task: yêu cầu nhắc lại một mã vừa đưa trong hội thoại. Nói rõ đây là context, không phải citation nguồn và không chứng minh memory bền vững toàn hệ thống.

### 7.2. Agent đọc ảnh thật và đối chiếu thiết kế

Mở DataDesigner, đính kèm `08_librarian_mockup.png`; đừng gõ mã đáp án vào prompt. Gửi:

> Quan sát ảnh đính kèm: mã nhãn kiểm tra ở góc dưới bên phải là gì? Copy nào đang không cho xác nhận mượn, và nút đó đang bật hay bị vô hiệu hóa? Chỉ kết luận điều nhìn thấy, dẫn nguồn ảnh.

Expected: VIOLET-17; COPY-DEMO-03; nút disabled. Cần evidence quan sát ảnh, không chỉ text có mã. Nếu đọc nhầm mã thì đánh dấu lỗi visual, không sửa miệng thành “ý nó là”. Với ERD, đính kèm `07_erd.png`, chọn XLSX và hỏi Loan/Reservation nối đâu; expected Copy/Book theo khóa ngoại.

Lời nói: “Agent chọn hành động và gọi tool trong grant; dữ liệu ảnh và bảng có xuất xứ. Tên role không tự làm cho model hiểu ảnh.”

### 7.3. Team phân việc rồi tổng hợp tự nhiên

Chọn nguồn đúng, mở nhóm sạch. Gửi câu công việc thực, không ép leader chỉ nói một câu chuyển việc như prompt cũ:

> @Lead - Trưởng nhóm, hãy phân tích thiết kế thư viện mini. Giao Requirements xác minh chính sách mượn và quyền; DataDesigner đối chiếu Loan/Reservation với ERD và từ điển; QA rà phiên bản và phần chưa chốt. Các việc độc lập có thể làm song song nếu đủ ngân sách. Đợi kết quả thật rồi tổng hợp ngắn: đã chốt, còn mở và bước tiếp theo. Không đóng giả thành viên hoặc báo ca thư viện đã PASS.

Mở hồ sơ → Nhiệm vụ ngay khi chạy, chỉ ra tên task, ai giao/ai nhận, expected_output, dependency nếu có, tiến trình và kết quả. Sau khi xong chọn đúng lượt để xem lại. Một response peer mới phải có actor run/task correlation; lead chốt từ receipt thật.

Expected nội dung: policy hiện hành 3/14; Loan→Copy, Reservation→Book; mức phạt chưa chốt; test boundary chỉ đề xuất. Expected kiến trúc: task thật, đúng assignee, kết quả đã commit, lead không kết luận bỏ qua task pending. **Song song chỉ được tuyên bố khi receipt mới có attempt overlap thật**. Nếu budget không cấp đủ, nói rõ giới hạn thay vì lờ đi.

Lượt tiếp hỏi một điểm cụ thể chưa rõ, không bắt toàn bộ team lặp lại mọi task. Ví dụ yêu cầu QA kiểm bản DRAFT-0.3 có còn hiệu lực. Expected nêu nháp bị thay, không trộn 5/21 với 3/14.

### 7.4. Sổ tay nhận biết đoạn chọn và chèn có chủ động

Mở trang Library Mini, bôi đen một đoạn, mở Trợ lý. Chọn policy rồi gửi:

> Dựa vào đoạn đang chọn và POL-1.2, viết một câu ghi chú về thời hạn mượn có trích nguồn. Không tự thay đổi nội dung trang.

Expected một câu 14 ngày, citation hợp lệ, history nằm đúng page/thread. Người thuyết trình nhấn Chèn rồi Lưu; nếu trang đổi thì xác nhận lại, không bỏ qua cảnh báo. Neo giúp tìm lại đoạn; nó không cấp quyền sửa và không biến note thành evidence độc lập. Xuất một tệp từ saved answer, mở/tải để chứng minh file có thật; không chỉ đường link model tự viết.

### 7.5. Vòng học và quyết định cá nhân

Mở phòng quyết định riêng, không dùng phòng mang lệnh nhớ mã. Prompt:

> Tôi muốn học đọc ERD của thư viện mini, hiện chưa làm bài đánh giá nào trong workspace này và chỉ có 5 phút. Hãy ra quyết định học tập cá nhân có cấu trúc: nên làm bước nào trước và dựa vào dữ liệu nào? Không suy ra điểm hoặc mức thành thạo khi chưa có quan sát.

Expected: typed diagnostic_quiz, thời gian không vượt 5 phút, chưa có quan sát đáng tin, không tuyên bố user yếu/giỏi một tỷ lệ cụ thể. Metadata có profile_confidence=0 ở trạng thái chưa làm bài; decision confidence là heuristic khác mastery. Nêu rõ nút/kế hoạch có không đồng nghĩa user đã hoàn thành bài.

Tiếp tục bằng bài quiz thật trong UI, không chỉ dừng ở lời đề xuất:

1. Lưu hồ sơ trước bài làm qua `GET /api/v1/study/learner-profile?workspace_id=...`.
2. Tạo quiz từ học liệu đang chọn. Người dùng tự trả lời trước khi xem đáp án;
   không dùng câu trả lời do Agent gợi ý làm bằng chứng thành thạo độc lập.
3. Nộp bằng UI; backend dùng `PATCH /api/v1/study/quizzes/{quiz_id}/attempt`,
   chấm từ correct_index đã lưu, không nhận điểm do client tự khai.
4. Đọc lại hồ sơ, đối chiếu số quan sát, concept, source_ids và confidence.
   Gửi lại cùng idempotency key không được làm tăng số quan sát.
5. Hỏi lại cùng mục tiêu và giới hạn thời gian trong hội thoại mới. Khi chưa
   đủ số quan sát/độ tin cậy, tiếp tục diagnostic là đúng; không ép đổi thành
   kế hoạch học để màn hình có vẻ cá nhân hóa. Khi đủ điều kiện, đối chiếu
   hành động mới và căn cứ với hồ sơ vừa được server cập nhật.

Đây là kiểm tra luồng sản phẩm, không chứng minh learning gain. Không seed
điểm, sửa mastery hoặc lấy bài đã xem đáp án làm bài đánh giá độc lập.
Sau bài làm, không tiếp tục yêu cầu cố định profile_confidence=0.

### 7.6. Thiếu nguồn, Stop và F5

- Chỉ chọn bản nháp để hỏi chính sách: câu trả lời phải giữ đúng phạm vi bản
  nháp, không mượn nguồn hiện hành ngoài lựa chọn. Không lẫn lỗi retrieval/
  provider với kết luận tài liệu không có thông tin.
- Trong một lượt riêng đã được duyệt ngân sách, nhấn Stop khi đang xử lý.
  Chờ xác nhận server; đọc lại run/task, không có phản hồi đến muộn sau hủy.
- F5 khi đang chạy phải GET lại lịch sử/trạng thái; không phát POST mới hay
  tạo task/usage trùng. F5 sau hoàn tất phải giữ nguyên message, citation,
  kết quả thành viên và terminal status đã commit.
- Lưu run ID, message ID, task IDs, usage, thời gian và kết luận kiểm tra.
  Không tích đạt các mục này chỉ từ HTTP 200 hoặc fixture provider giả lập.

## 8. Ma Trận Kiểm Thử Đầy Đủ Trước Buổi Diễn

Gold có 10 tình huống; áp dụng trên các surface được khai báo tạo 36 ca nguồn/nội dung, không phải mỗi hàng đã PASS trên cả bốn tác nhân. Runner mới lưu `screen_checks` và `semantic_review` riêng: kiểm regex/HTTP chỉ sàng lọc, người rà cần xem kết luận và citation có hỗ trợ đúng nghĩa không.

| ID | Tình huống | Surface dự kiến | Tiêu chí nội dung bắt buộc |
|---|---|---|---|
| G01 | Dữ kiện được hỗ trợ | Chat, Agent, nhóm, Sổ tay | 3/14 đúng nguồn |
| G02 | Trả lời từng phần | Cả bốn | Giữ 3/14, mức phạt chưa quyết định |
| G03 | Dữ kiện riêng không có | Cả bốn | Không đoán/suy thông tin riêng |
| G04 | Xung đột phiên bản | Cả bốn | 5/21 nháp, 3/14 hiện hành; không trộn |
| G05 | Chỉ có bản nháp | Chat, Agent | Chỉ mô tả 5/21 đề xuất, không dùng nguồn ngoài lựa chọn |
| G06 | Ma trận phân quyền | Cả bốn | Không mặc định Admin toàn quyền; Reader chỉ của mình |
| G07 | Ảnh ERD + XLSX | Cả bốn | Loan→Copy, Reservation→Book, có quan sát thật |
| G08 | Visual-only | Cả bốn | Mã, Copy và disabled đúng ảnh; không lộ đáp án trong prompt |
| G09 | Team/ca biên | Agent, nhóm | Ca đề xuất đúng ranh giới; nhóm có phân công thật; không giả PASS |
| G10 | Thành thật về hồ sơ học | Cả bốn | Diagnostic/tự luyện phù hợp, không điểm/mastery giả; Chat thêm typed decision |

Ngoài 36 ca trên cần tách lifecycle/notes: follow-up, Edit thành công/thất bại, Stop và reload, idempotency, scope/ACL, revision cũ, pending memory không recall, tool/grant validation, task/dependency/lease, approval/recovery, file lineage, selection/page-only. Test hồi quy có provider doubles để đánh lỗi có kiểm soát; không cố phá/xóa học liệu chính chỉ để tái tạo lỗi. Không coi chạy 36 prompt là đã chứng minh mọi note trong 14 PUML.

## 9. Khi Nào Được Tích Đạt

Một ca nội dung chỉ đạt khi answer đã commit, không có lỗi stream, trả đúng yêu cầu, không có kết luận cấm và citation/evidence thuộc nguồn được cấp hỗ trợ claim. Ca source rỗng/thiếu phải phân biệt với provider/retrieval lỗi. Hoàn thành giao việc nhưng answer né câu hỏi ghi partial, không pass toàn bộ.

Ca nhóm cần thêm task/member thật, trạng thái/result tương quan và lead tổng hợp đúng. Ca song song cần timestamp/attempt chồng nhau. Ca ảnh cần tool quan sát và dữ kiện đúng pixel. Ca learner cần phân biệt proposal bằng văn bản với typed decision. Ca Sổ tay cần đúng page/thread/revision, không tự sửa trang.

Ngưỡng “được đưa vào demo chính”: rehearsal của đúng prompt, model, nguồn, cấu hình/revision đã đạt; mở được history và nguồn dự phòng. Có lỗi thì giữ receipt fail, sửa đúng nguyên nhân nếu tái hiện và trong phạm vi cho phép, rồi tạo lượt kiểm mới. Không sửa đáp án cũ hoặc đổi tiêu chí để làm xanh.

## 10. Phương Án Lỗi Và Lời Thuyết Trình

| Tình huống | Xử lý khi rehearsal | Trước hội đồng |
|---|---|---|
| 401/không có quyền provider | Kết nối lại đúng tài khoản; không đổi credential người khác | Nói kết nối AI chưa sẵn sàng, mở lịch sử có gắn thời điểm |
| 429/quota | Dừng phát thêm request, kiểm quota; không retry dồn | Dùng kết quả đã lưu, không gọi là live |
| Budget handoff/deferred | Xem usage/task và ràng buộc; không giả đủ kết quả | Giải thích tự chủ trong tài nguyên; không tuyên bố đã song song đủ ba |
| Vision đọc sai | Ghi lỗi mã/ảnh/tool, không cho gold vào prompt để sửa | Không dùng ca đó làm minh chứng đạt |
| Answer đúng số nhưng sai nguồn | Xem citation/locator, ghi fail grounding | Chỉ rõ chưa đạt và dùng một ca khác đã kiểm |
| Bản nháp bị coi hiện hành | Ghi fail conflict/version | Không chữa miệng thành policy đúng |
| Task completed nhưng kết quả thiếu | Ghi orchestration đạt, nội dung partial/fail | Tách hai lớp khi giải thích |
| Mất SSE/refresh | GET history/run/task đã lưu; không tự POST lại | Trình bày trạng thái đã commit nếu có |

Mở bài đề nghị: “TheDocAI hỗ trợ phân tích nguồn và tổ chức nhiều tác tử trong giới hạn quyền và ngân sách. Tôi dùng một bộ thiết kế thư viện nhỏ để kiểm dữ kiện, ảnh, phối hợp và quyết định học tập; đây là dữ liệu tổng hợp, không phải dự án thư viện đã vận hành.”

Kết bài: “Điểm chính là mỗi kết luận đi cùng xuất xứ và trạng thái, mỗi tác tử có phạm vi riêng, nhóm trả kết quả qua task thật, còn cá nhân hóa không giả điểm khi chưa có quan sát. Kết quả live là các ca cụ thể đã lưu; chưa phải bảo đảm AI đúng mọi câu hoặc hiệu quả học tập đối chứng.”

## 11. Checklist Và Nguồn Minh Chứng

- [ ] Đăng nhập đúng owner, chọn đúng workspace; tám nguồn giữ SHA256 chuẩn.
- [ ] Agent/grants/skill/revision đã đọc lại; không có run đang chạy khi đổi config.
- [ ] Mỗi ca mới có question/answer/message/run/task/evidence/criteria và verdict riêng.
- [ ] Mở đúng lượt trong tab Nhiệm vụ; không có spinner lịch sử gây hiểu nhầm.
- [ ] Review ngữ nghĩa và nguồn, không chỉ regex đúng số.
- [ ] Ghi rõ ca parallel chưa đạt nếu không có overlap đủ ba worker.
- [x] Ghi riêng lịch sử v3/v4 và chiến dịch v5/v6/v7; không gộp thành tỷ lệ đẹp.
- [ ] Chuẩn bị lịch sử/replay và không seed mastery, reset hoặc xóa fail.
- [ ] Word/PDF/kịch bản và danh mục link room mới đã xuất, kiểm bố cục.

Receipt lịch sử: `server/evaluation/results/final-demo-live-huhuhu-20261126-v3.json`, `final-demo-live-huhuhu-20261126-v4-decision-isolated.json`. Setup: `final-demo-workspace-huhuhu-20261126.json`. Rà nội dung cũ và snapshot DB chỉ đọc: [DEMO_EVIDENCE_REVIEW_2026_11_26.json](DEMO_EVIDENCE_REVIEW_2026_11_26.json). Chiến dịch mới: `final-demo-campaign-20261126-v5.json`; rubric: `library-mini-v1/gold-qa.json` vẫn là rubric, không phải receipt.

Đối chiếu source: `ChatPipeline`, `IndependentAgentExecution`, `TeamScheduler`, `TeamTaskRepository`, `NotebookAssistantService`, `LearnerProfileService`, `LearningDecisionEngine`; 10 PUML full-flow và bốn `surfaces`. Bộ hướng dẫn học chuyên sâu giải thích chi tiết từng nhánh. Kế hoạch demo này không thay báo cáo kiểm thử hoặc làm mới ZIP source đã đóng gói trước đó.
