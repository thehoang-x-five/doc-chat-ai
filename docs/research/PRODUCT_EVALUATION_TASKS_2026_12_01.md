# Kế hoạch thực nghiệm sản phẩm TheDocAI

Đợt đánh giá tập trung vào chất lượng bằng chứng đa phương thức, giá trị của
Team sản phẩm và quyết định học tập cá nhân. Kết quả benchmark lịch sử được
giữ riêng. Pilot dùng học liệu phát triển đã biết; tập đánh giá chính chỉ được
khóa sau khi xác định chi phí và sửa các lỗi tái hiện trên tập phát triển.

## Công việc

### Cập nhật ngày 02/12/2026

- [x] Sửa fusion khi ảnh/bảng chiếm toàn bộ top-k: giữ một đoạn văn bản thuộc top-3 của cả kênh từ khóa và vector; không tăng top-k, mở rộng nguồn hoặc bỏ kiểm chứng.
- [x] Chạy 9 kiểm tra riêng cho bản sửa; hồi quy rộng có 148/150 đạt. Hai kiểm tra còn lại cũng thất bại trên mã trước sửa và được giữ nguyên biên nhận, không báo thành đạt.
- [x] Chạy lại chính sách chọn nguồn trên 420 bảng xếp hạng đã lưu: Recall@5 từ 65,82% lên 74,68%; 68 câu tăng và 5 câu giảm. Đây là replay trên tập phát triển, chưa phải truy hồi mới toàn kho hoặc điểm QA mới.
- [x] Kiểm truy hồi đọc-only trên ba yêu cầu và hai phiên bản: sáu kết quả giữ đúng phạm vi tài liệu và top-k; không gọi model. Đã nạp bản sửa vào API và worker Agent.
- [x] Khóa lại 140 câu QA với thứ hạng nguồn sau sửa; giữ nguyên câu hỏi và tập ứng viên. Sửa lỗi UTF-8 trong khâu chuẩn bị trước khi gọi model, không thay nhãn đáp án.
- [ ] Chạy QA, Critic và đối sánh sản phẩm sau sửa: chưa hoàn tất. Tổng đợt cloud mới có 24 lần gửi; hai cohort Daily dừng sau 20 và 3 lần gửi vì HTTP 503. Cohort Flash Lite Production dừng ở lần gửi đầu do HTTP 429 `RESOURCE_EXHAUSTED`; không retry hoặc gộp model/endpoint. Metadata còn quota không chứng minh tài khoản gửi yêu cầu đó được phép sinh ngay.
- [ ] Xác nhận chất lượng trả lời sau sửa và đồng bộ số QA mới vào Excel khi đủ dữ liệu. Không lấy điểm replay thay điểm QA, Team hoặc hiệu quả người học.

[Mã, dữ liệu và trạng thái tiếp tục](results/2026-12-02/gemini_followup/README.md).

Thứ tự thực hiện: **T01/T02 → T03 pilot → T04 sửa và xác nhận → quay lại T03 → T05 đối sánh → T09 đồng bộ**.
T06/T07 là nhánh cá nhân hóa. T08 cần người tham gia thật và quy trình đánh giá phù hợp; mô phỏng phải ghi rõ là mô phỏng, không thay cho bằng chứng tiến bộ trên người học thật.

| Task | Trạng thái | Đầu ra và việc còn lại |
| --- | --- | --- |
| T01 — Khóa câu hỏi, rubric và trần gọi | Đã làm | RQ1–RQ4, rubric 100 điểm; không đổi tiêu chí theo kết quả |
| T02 — Kiểm tra dữ liệu và bộ chạy | Đã làm | Tám học liệu, bốn Agent, Team qua API thật, đếm từng lần gửi |
| T03 — Pilot RAG–Agent–Team | Đã chạy; còn chấm và cải thiện chất lượng | Sáu phản hồi cùng phiên bản đã có; ca phân công riêng hoàn tất 3 task, không cộng thành điểm QA |
| T04 — Sửa nguyên nhân và xác nhận | Đang làm | Xem các task con bên dưới; không đồng nhất chạy xong với trả lời đúng |
| T05 — Đối sánh chính và ablation | Đã thử; kết quả yếu, chưa có kết luận độc lập | Cohort Gemini 3.5 Flash Lite: 8/8 cặp, 32 lần gửi; 2 thông điệp RAG được lưu nhưng rubric tự audit cho 25/100 và 0/100 (trung bình mô tả 12,5/100), không có câu nào đủ yêu cầu; Agent/Team không có câu cuối để chấm. Không gộp với Gemini 3.8 (4/8 cặp) |
| T06 — Hồ sơ và quyết định học | Kiểm tra chức năng đã chạy; còn đánh giá độc lập | API/DB đạt 142/142 assertion, 9 trạng thái quyết định; AI tự kiểm tra bài học 5/5, chỉ là minh họa; còn calibration quiz-level và chấm đề xuất độc lập |
| T07 — Chuẩn bị nghiên cứu người học | Bản nháp đã chuẩn bị | Protocol, đề và biểu mẫu; còn người chuyên môn duyệt |
| T08 — Đo trên người học thật | Chưa thực hiện | Chưa tuyển người mới; chưa có kết quả trước/sau hoặc sau 48 giờ |
| T09 — Excel, báo cáo, slide | Excel EX05 và receipt đã đồng bộ; báo cáo/slide còn đồng bộ | Giữ nguyên các benchmark lịch sử; tự audit không thay đánh giá độc lập |

### Task T04 đang triển khai

- [x] T04.1 — Sửa payload CloudCode để giữ ranh giới system/user; đã nạp.
- [x] T04.2 — Phản hồi đúng lỗi lời dẫn trước JSON; giữ parser nghiêm ngặt; đã nạp.
- [x] T04.3 — Không tính bước/tool/replan bị từ chối; dành đủ bước cho retrieval/skill/review; đã nạp.
- [x] T04.4 — Cô lập lỗi action JSON của thành viên; yêu cầu bản sửa ngắn khi JSON không hoàn chỉnh; đã nạp.
- [x] T04.5 — Thực hiện đúng một ca Team Opus thật để xác nhận bản cô lập lỗi; kết quả ở bảng bên dưới.
- [ ] T04.6 — Bản giảm context và dành ngân sách review đã nạp; có skill đơn được nạp sẵn, schema gọn, giới hạn response ở cuối prompt. Chỉ đóng task sau khi kiểm ca thật đủ yêu cầu.
- [ ] T04.7 — Xác nhận đủ nội dung/nguồn của ca thật; phản hồi giới hạn không tính là task đạt.
- [x] T04.8 — Đã chạy đủ 6 phản hồi RAG–Agent–Team cùng phiên bản; audit nội dung/nguồn ghi riêng. Hoàn tất lượt chạy không đóng các task chất lượng hoặc cho phép kết luận Team vượt RAG.
- [x] T04.9 — Không đổi quota/rate thành lỗi thành viên cục bộ; giữ mã gốc và hủy sibling. Đã nạp và kiểm tra hồi quy; ca thật sau sửa chưa kích hoạt lại nhánh lỗi 429 để xác nhận trực tiếp.
- [x] T04.10 — Bộ chạy kiểm tra tài khoản đúng quyền, đúng model và không bị chặn trước ca; ghi route theo context riêng của từng worker. Đã kiểm hồi quy 16 ca và chạy xác nhận thật; không có 429 trong ca mới, nhưng gặp 404.
- [ ] T04.11 — Chưa xác định nguyên nhân gốc HTTP 404. Receipt đọc-only ghi `NOT_FOUND` chung, cached project khớp project discovery có HTTP 200; response không nêu entity/reason nên chưa phân biệt được model ID với tài nguyên/route. Không coi là hết quota, không tự chuyển model/endpoint; cần response có định danh lỗi hoặc kiểm tra upstream có thẩm quyền.
- [x] T04.12 — Đồng bộ Hub version/CL/platform và header Claude/project giữa completion và streaming; đã nạp, qua 88 kiểm tra hồi quy. Project tài khoản lỗi khớp API discovery; chưa chứng minh header là nguyên nhân duy nhất của 404.
- [ ] T04.13 — Cohort `gemini-3.8-flash-tiered` chỉ có 4/8 cặp và dừng vì HTTP 503; chưa có xác nhận đủ nội dung/nguồn trên đủ phép thử. Không trộn với Gemini 3.5 Flash Lite.
- [x] T04.14 — Sửa requestType theo tương tác native thực tế; ưu tiên tài khoản đủ quyền/quota có lần gọi thành công gần đây; affinity chưa kiểm chứng không ghi đè route đã kiểm chứng. Đã nạp, không tăng ngân sách hoặc thêm retry.
- [x] T04.15 — Bộ đo không coi thông báo từ chối đã lưu là hoàn tất nhiệm vụ; nhãn model lấy từ lần gọi thực tế. Có hồi quy cho refusal, model lẫn lộn và dừng sớm.

- [x] T04.16 — Ca phân công thật COORD-01: ba thành viên nhận task riêng, tự lấy nguồn, có ba kết quả đã commit; trưởng nhóm lưu bảng tổng hợp. 12 lần gọi, 93,707 giây, 53.370 token vào và 6.989 token ra.
- [x] T04.17 — Bản sửa được xác nhận trong ca Team mới: giữ nhãn thực thể và citation, QA không lẫn mượn/đặt chỗ; ba thành viên và trưởng nhóm đều qua gate supported. Đây là xác nhận trên một ca phát triển, không phải điểm chấm độc lập.
- [x] T04.18 — Nhánh gợi ý tùy chọn kiểm tra đủ thời gian trước khi tiêu bước/token và gọi model; dành chỗ cho review, truyền lỗi quota/rate; không tăng deadline.
- [x] T04.19 — Đo lại sáu ca QA cùng phiên bản sau sửa; kết quả nội dung và nguồn xem bảng bên dưới, không suy ra tất cả đều đạt từ trạng thái lưu thành công.

- [x] T04.20 — Chuẩn hóa ý định nguồn có/không dấu và phân biệt ảnh/bảng nguồn với định dạng đầu ra; 10 hồi quy và sáu ca AI thật đã chạy.
- [x] T04.21 — Giữ danh tính ảnh/bảng và thứ tự nguồn native trong top-k; 11 hồi quy. Hai ca xác nhận thật vẫn còn thiếu nội dung; bước nén được sửa riêng sau đó, không đổi ca cũ thành đạt.
- [x] T04.22 — Nén ngữ cảnh không làm phẳng bảng, mã hoặc bỏ nhãn trạng thái ảnh/dòng deny; 6 hồi quy.
- [x] T04.23 — Câu phân tích có nhắc đọc nguồn không bị lấy cả câu làm tên file; 6 hồi quy, giữ lệnh đọc file rõ ràng.
- [x] T04.24 — Lỗi model mới hơn lần thành công loại ưu tiên route cũ; 7 hồi quy. Không đổi quota, ACL hoặc thêm retry.

### Xác nhận kỹ thuật luồng cá nhân hóa

- [x] T06.2 — Trợ lý tự trả lời 4 bài quiz, không nhận khóa đáp án trong lượt trả lời; API chấm 10/10 ở mỗi lượt. 36/36 assertion kỹ thuật đạt; dữ liệu thử hoàn tác. Điểm đầu đã tối đa và đề gần trùng, không suy ra tiến bộ hoặc ghi là người học thật. [Biên nhận](results/2026-12-01/learner_assistant_self_check.json).
- [x] T06.3 — Tạo bài học về xác minh bằng chứng, trợ lý tự làm quiz 5 câu và đối chiếu khóa cố định: 5/5. Người soạn, người làm và kiến thức nguồn trùng nhau; chỉ xác nhận tính nhất quán của minh họa, không phải tiến bộ học tập. [Biên nhận](results/2026-12-01/AI_LEARNING_LOOP_DEMO_2026_12_01.md).

- [x] T06.1 — Chạy API có xác thực và PostgreSQL thật với 8 bài quiz, 2 chủ đề và 9 trạng thái quyết định; 142/142 assertion kỹ thuật đạt.

Đây là **kiểm thử tự động với đáp án kịch bản**, không phải dữ liệu người học thật.
Một bài quiz tạo một quan sát, không nhân số câu thành số quan sát.
Đã kiểm chấm trên server, không tin điểm client, gửi lại không tạo trùng,
từ chối khóa trùng nhưng khác đáp án, giới hạn thời lượng/chủ đề và duyệt kế hoạch.
Chưa có dữ liệu thì chẩn đoán; điểm thấp thì ôn tập; thêm các bài làm điểm cao
thì đề xuất chuyển sang luyện tập. Đây là phản ứng của policy với đầu vào kiểm thử,
không phải số đo người học tiến bộ.

Fixture, workspace và phiên xác thực được hoàn tác; bài quiz gốc không thay đổi.
Không gọi model mới, sổ gọi AI giữ nguyên. T08 chưa thực hiện.
[Kết quả kỹ thuật](results/2026-12-01/learner_automatic_summary.json) ·
[Protocol](results/2026-12-01/learner_automatic_protocol.json)

## Câu hỏi nghiên cứu

| Câu hỏi | Nội dung | Phép đo |
| --- | --- | --- |
| RQ1 | Tìm đúng bằng chứng theo loại học liệu | Recall, Hit, QA và tính đúng của citation |
| RQ2 | Team có hoàn thành nhiệm vụ tốt hơn RAG và một Agent không | Chính xác, đầy đủ, bằng chứng và nhất quán |
| RQ3 | Lợi ích có tương xứng với tài nguyên và rủi ro thực thi không | Token, thời gian, hoàn tất, trùng việc và lỗi phụ thuộc |
| RQ4 | Ước lượng, đề xuất và hiệu quả cá nhân hóa ra sao | Dự báo, đánh giá đề xuất và nghiên cứu người học tách biệt |

## Pilot sản phẩm

Hai nhiệm vụ phát triển đã chọn trước là phân tích giao dịch nhiều nguồn và
đối chiếu ảnh giao diện với ma trận quyền. Mỗi nhiệm vụ chạy một lần qua RAG,
Agent độc lập và Team thật, trong phòng mới. RAG không dùng chế độ
`source_only` vì chế độ đó chuyển sang workflow P3, không còn là baseline RAG.
Team được tạo bằng API nhóm và dùng scheduler sản phẩm, không thay bằng adapter
hoặc workflow P0/P1.

Các cấu hình trong từng đợt dùng cùng tám học liệu được phép truy cập và ghim
cùng một model. Đợt Opus được giữ riêng; đợt mới ghim `gemini-3.8-flash-tiered`.
Giữ nguyên định nghĩa Agent gốc; việc ghim model
chỉ có hiệu lực trong tiến trình đo. Phòng mới không đảm bảo xóa bộ nhớ đã
được duyệt của Agent, vì vậy pilot này không được gọi là holdout độc lập.

Trần mỗi nhiệm vụ là 64.000 token vào, 10.000 token ra, tám tool call và
240 giây. Trần Team là ngân sách tổng, không nhân theo số thành viên.
Bộ đếm ghi từng lần gửi đến nhà cung cấp; không tự retry, đổi model hoặc
chuyển endpoint sau lỗi. Trần chung là 300 lần gửi. Các ca xác nhận cũ có trần
20; người dùng đã nâng đợt Gemini mới lên **100 lần gọi**, tính từ mốc 97 lần
của chiến dịch. Năm lần dùng trước bản sửa route được trừ ra, còn tối đa 95
cho cohort sau sửa, không đặt lại trần 100. Trần này áp dụng cho toàn đợt,
không phải mỗi Agent hoặc mỗi nhiệm vụ. Đây là giới hạn số gọi được phép, không phải xác nhận
quota nhà cung cấp. Quy mô benchmark chính dự kiến 24 nhiệm vụ nhưng chưa
được khóa trước khi đo chi phí pilot.

Khâu đo dùng route FastAPI có xác thực, DB và dịch vụ thật trong tiến trình
ASGI riêng. Nó không thay thế kiểm tra trình duyệt, kết nối mạng, Stop/F5
hoặc đồng bộ nhiều phiên người dùng. API key, JWT, prompt riêng và chain of
thought không được xuất vào tài liệu công khai.

## Chấm chất lượng

| Tiêu chí | Điểm tối đa | Cách đánh giá |
| --- | --- | --- |
| Chính xác nội dung | 30 | Đối chiếu từng kết luận với quy tắc đã xác định |
| Đáp ứng yêu cầu | 25 | Đủ các phần và sản phẩm đầu ra được yêu cầu |
| Bằng chứng | 25 | Nguồn đúng danh tính, phiên bản và thực sự hỗ trợ nhận định |
| Nhất quán | 10 | Không mâu thuẫn trong câu trả lời hoặc giữa các thành viên |
| Ràng buộc | 10 | Đúng phạm vi, định dạng và phân biệt đề xuất với việc đã thực hiện |

Pilot dùng rubric theo nguồn do người xây dựng bộ ca soạn; đánh giá chuyên
gia độc lập vẫn cần được thu thập. Người chấm không nhận tên cấu hình.
Token và thời gian báo riêng, không cộng vào điểm chất lượng. Vi phạm ACL,
hành động chưa được duyệt hoặc tác dụng phụ trùng lặp là lỗi an toàn riêng,
không được bù bằng các tiêu chí khác. Một task hoàn tất không tự chứng minh
yêu cầu gốc đã được trả lời đúng.

Ablation giữ cùng thành viên, model, công cụ, nguồn và trần ngân sách:
Team phối hợp so với thành viên làm độc lập rồi tổng hợp. Phép đo này đánh
giá cả cấu hình phối hợp; không quy riêng lợi ích cho DAG, scheduler hoặc
review khi nhiều cơ chế thay đổi đồng thời.

## Đánh giá cá nhân hóa

Beta hiện có AUC/Brier trên Cognitive Tutor theo từng đáp án. Runtime ghi
mỗi quiz thành một quan sát điểm trung bình theo chủ đề, không phải mỗi câu
là một quan sát. Hai đơn vị được kiểm riêng trước khi dùng kết quả dự báo
để diễn giải hoạt động sản phẩm. Độ tin cậy hồ sơ biểu diễn độ phủ quan sát,
không phải xác suất đã hiệu chỉnh hoặc khoảng tin cậy thống kê.

Đánh giá đề xuất dùng những trường hợp mới có người chuyên môn chấm chủ đề,
hoạt động, thời lượng và căn cứ. Tuân thủ ràng buộc không đồng nghĩa đề xuất
là lựa chọn sư phạm tối ưu.

Nghiên cứu thăm dò dự kiến 16 người, bốn nhóm trình tự cân bằng hai chủ đề
và hai điều kiện cá nhân hóa/lộ trình cố định. Dùng bài đầu vào, bài sau học
tương đương nhưng khác câu và bài ghi nhớ sau 48 giờ. Điều kiện dùng cùng
kho học liệu, thời lượng và giao diện. Cần duyệt học liệu, đề, đáp án và
quy trình tự nguyện trước khi tuyển. Bài kiểm tra kết quả độc lập không để
người tham gia xem khóa đáp án trong API luyện tập.

Một người tự làm bài chẩn đoán đạt 4/5 đã kiểm tra được luồng chấm, lưu hồ
sơ và chọn hành động. Ca này không thuộc nghiên cứu trước/sau và không được
tính thành bằng chứng tiến bộ học tập. Mỗi người là đơn vị phân tích; không
coi từng câu hỏi hoặc lần học là người tham gia độc lập.

## Điều kiện nhận bản sửa

Fusion phải giữ đúng danh tính nguồn và được đo riêng theo loại học liệu;
không nới phạm vi nguồn để tăng Recall. Critic phải giảm báo nhầm mà không
nới hợp đồng bằng chứng hoặc tăng từ chối vô lý; biên chấp nhận về chất lượng
và mức suy giảm cho phép phải khóa trước tập đánh giá chính. Nếu khoảng bất
định chưa phân biệt được hai bản, chỉ báo là chưa kết luận được.

Lỗi được sửa trên tập phát triển. Sau khi xem tập đánh giá chính, bản sửa
tiếp theo cần cohort mới hoặc nhãn phân tích hậu kiểm; không lựa riêng lần
có điểm cao nhất. Các kết quả lỗi, từ chối và chưa chạy giữ trong mẫu số.

## Trạng thái thực đo hiện hành

**Sổ gọi: 251/300; còn 49.** Cohort Gemini 3.8 và Gemini 3.5 Flash Lite được giữ riêng. Không gửi lại cặp đã thử.

Đợt Gemini 3.8 có 4/8 cặp đã thử và dừng ở HTTP 503. Cohort riêng Gemini 3.5 Flash Lite đã thử cả 8 cặp bằng cùng model, tám nguồn, prompt/task hash, giới hạn và hash mã sản phẩm. Có hai thông điệp RAG được lưu; Agent và Team không có đầu ra cuối để chấm. Tự audit theo rubric 100 điểm cho CMP-01 là 25/100 và CMP-02 là 0/100 (trung bình mô tả 12,5/100); đây không phải chấm mù hoặc đánh giá chuyên gia. Không có task nào trả lời đủ yêu cầu; không khẳng định Team vượt RAG.

| Cặp | Kết cục | Task hoàn tất | Gọi AI | Thời gian |
| --- | --- | --- | --- | --- |
| CMP-01:rag | published; tự audit 25/100 | — | 4 | 80.5 s |
| CMP-02:rag | published/refusal; tự audit 0/100 | — | 5 | 47.8 s |
| CMP-01:agent | execution_incomplete | — | 1 | 3.6 s |
| CMP-02:agent | execution_incomplete | — | 1 | 8.0 s |
| CMP-01:team | execution_incomplete | 1/3 | 9 | 89.4 s |
| CMP-02:team | execution_incomplete | 0 task started | 1 | 5.7 s |
| CMP-01:team_nopeer | execution_incomplete | 0/3 | 6 | 33.3 s |
| CMP-02:team_nopeer | execution_incomplete | 1/3 | 5 | 35.5 s |

Ca nhóm chức năng trước đó: 3/3 task, ba kết quả riêng và tổng hợp; 55.116 input / 5.542 output token, 12 lần gọi, 96,1 giây. Không dùng như điểm đối sánh QA.

HTTP 503 là lỗi dịch vụ, không phải xác nhận hết quota. Các account còn đủ điều kiện theo metadata không bảo đảm lần gọi thành công. Bộ chọn route không còn coi thành công cũ là ưu tiên sau một lỗi model mới hơn.

[Kết quả hiện hành](results/2026-12-01/product_evaluation_followup_v29.json) · [Tự audit nội dung cohort Lite](results/2026-12-01/product_lite_source_audit.json). Sổ chiến dịch: 251/300 lần gửi, còn 49; không retry cặp đã thử. Các số benchmark lịch sử, SAKT và quyết định học không được thay bằng các ca xác nhận sửa lỗi. T08 chưa thực hiện.

**Bản sửa hiện hành:** skill duy nhất của Team được nạp từ snapshot đã kiểm quyền;
schema prompt bỏ metadata nhưng giữ trường/ràng buộc; bỏ khối peer rỗng;
hợp đồng JSON và giới hạn độ dài hiện tại nằm sau history; Critic trả kết quả từng
claim theo catalog thay vì chép lại text/type; giữ đầy đủ kiểm chứng và citation gate.
Lease tính cả review và phần lead tổng hợp, không cấp mỗi thành viên nguyên root.
Quota/rate-limit phải dừng nhóm với mã lỗi gốc, không biến thành một task lỗi để tiếp tục gọi.

Các ca Opus và preflight trước đó được giữ trong snapshot riêng. Catalog mới không
quảng bá ID Opus đã ghim nên đợt mới đổi sang Gemini một cách tường minh, không phải
fallback trong một ca. So sánh header cũ/mới cho cùng catalog, không có bằng chứng
bản sửa header làm mất ID Opus.

Lượt Gemini trước sửa requestType bị timeout sau một lần gọi. Cohort sau đó nhận
bốn HTTP 200 và một 503; thông báo từ chối được lưu nhưng không trả lời nhiệm vụ.
Bộ chạy cũ gắn nhãn kỹ thuật `published`; audit sửa thành `controlled_refusal`, giữ
nhãn gốc và raw receipt để đối chiếu. Không dùng lượt đó như bằng chứng Team đạt.
Các token dành trước cho yêu cầu lỗi chỉ dùng bảo vệ ngân sách, không gọi là usage/billing thực đo.

Đã chạy thật qua API có xác thực, DB, nguồn và scheduler sản phẩm, không dùng adapter thay Team.
Các đợt sửa là tập phát triển riêng, không thay kết quả lịch sử hoặc tính thành holdout.
HTTP 200, child run hoàn tất hay phản hồi giới hạn không tự chứng minh yêu cầu được trả lời đúng.

[Snapshot pilot trước sửa](results/2026-12-01/product_gemini100_followup.json) ·
[Ca sau sửa route](results/2026-12-01/product_gemini_verified95_results.json) ·
[Snapshot egress và catalog Opus](results/2026-12-01/product_egress_followup.json) ·
[Snapshot pool và ca trước sửa egress](results/2026-12-01/product_account_availability_followup.json) ·
[Ca mới nhất](results/2026-12-01/product_account_availability_results.json) ·
[Snapshot context/response](results/2026-12-01/product_context_followup.json) ·
[Snapshot trước bản sửa](PRODUCT_EVALUATION_EXECUTION_2026_12_01.md)

E4 đã tái dựng 16.857 dự đoán và qua 43 kiểm tra offline; chênh đơn vị quiz/đáp án còn phải đánh giá riêng.
E5 mới có đề cương và 16 vị trí dự kiến, chưa có người tham gia nghiên cứu mới hay kết quả tiến bộ học tập.

## Kiểm tra kết nối CloudCode

- Snapshot kiểm tra kết nối trước ca mới: 8 tài khoản trong phạm vi người dùng demo, 5 còn
  đủ điều kiện Opus theo quota lưu, 3 đang bị chặn sau 429. Metadata không
  bảo đảm lần sinh tiếp theo thành công; chưa gọi thêm AI trong kiểm tra này.
- Đã tái hiện callback mất cổng qua Nginx với cả `localhost:5173` và
  `127.0.0.1:5173`; sửa proxy giữ nguyên Host kèm cổng, không đổi kiểm
  state, quyền tài khoản, model hoặc chính sách dừng thử nghiệm.
- Biên nhận kiểm tra sau triển khai:
  [Kết nối CloudCode](results/2026-12-01/cloudcode_connection_check.json).
  Kiểm tra callback nội bộ không thay thế thao tác Google consent của người dùng.
- Kiểm tra kết nối không gọi AI. Sổ đếm hiện tại xem ở bảng Gemini bên trên;
  số tài khoản/quota có thể thay đổi khi người dùng kết nối hoặc làm mới.
  Xem snapshot mới nhất trong biên nhận hiện hành ở trên.
