# Phạm Vi Bản Chốt

Sản phẩm đang ở giai đoạn kiểm chứng và bàn giao, không có yêu cầu phát triển
thêm tính năng mặc định. Tài liệu này xác định phạm vi làm việc, không phải
nhật ký fix hoặc danh sách PASS.

## Trọng Tâm

- Chat thống nhất, nguồn và trích dẫn đa phương thức.
- Agent độc lập với loop, context và quyền riêng.
- Nhóm Agent với lead, shared tasks, thực thi đồng thời và kết quả có tương quan.
- Trợ lý Sổ tay theo page/thread/selection và thao tác chèn/xuất tường minh.
- Phân tích học liệu, luyện tập và quyết định học tập có bằng chứng.
- An toàn phiên, ACL, ngân sách, Stop, approval và recovery có điều kiện.

## Ngoài Phạm Vi Tự Mở Rộng

Không tự khôi phục web-search UI, Internal Research panel, Notebook edit-proposal
UI, form setup Hành trình học hoặc mở rộng connector/cron/channels.
API/dữ liệu tương thích còn trong source không có nghĩa các UI đó phải được dựng lại.

## Điều Kiện Bàn Giao

Dùng [kế hoạch nghiệm thu](reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md)
để xác định ca đạt/chưa đạt và giới hạn thật. Không coi source hoàn thiện,
sơ đồ đầy đủ hay build thành công là chứng nhận mọi output AI đều đúng.

Thay đổi phát sinh phải có phạm vi, kiểm chứng và cập nhật tài liệu tương ứng.
Giữ dữ liệu cá nhân, demo, báo cáo và các kết quả chưa đạt; không đổi cấu hình
model/quyền/ngân sách chỉ để làm đẹp kết quả.

## Chốt Thực Nghiệm Ngày 27 Tháng 11

Hạn báo cáo là **14:00 ngày 27/11/2026**, múi giờ Asia/Bangkok. Mục tiêu khóa
bản nộp lúc **13:00**, dành một giờ kiểm tra máy và di chuyển. Không mở thêm
tính năng. Phân biệt ba điều kiện: sản phẩm hoàn tất đúng mục tiêu, thực
nghiệm có dữ liệu và đối sánh hợp lệ, tài liệu nộp khớp minh chứng.

### Trình Tự Thực Hiện

| Thứ tự | Công việc | Điều kiện hoàn tất |
| --- | --- | --- |
| 1 | Chốt workbook 60 bài, ít nhất 15 phân tích, 5 đối sánh đúng khoảng năm, ít nhất 2 datasets | Đủ danh sách tác giả, venue, publisher và năm; tách preprint; URL gốc; phân biệt lựa chọn với đã thực nghiệm |
| 2 | Khóa protocol, source/split/selection/model và ngân sách | Gold không vào prompt; mọi cấu hình so sánh cùng task dùng cùng điều kiện; công bố adaptation thay vì giả reproduction |
| 3 | Chạy ca thật Chat, Agent, Team, Notebook theo nguồn demo | Có final answer được lưu, đáp ứng yêu cầu và citation hỗ trợ; task completed không thay root success |
| 4 | Chạy benchmark public QA, Critic và learner; policy riêng | Per-case predictions, errors, usage/model lineage, denominator, metrics và giới hạn; không chỉ summary tự khai |
| 5 | Phân tích lỗi, sửa đúng nguyên nhân và hồi quy | Không bỏ gate/ACL/Stop; sửa nguồn thì tạo cohort phiên bản mới; chạy lại phần bị ảnh hưởng |
| 6 | Tổng hợp thống kê, workbook, nghiệm thu và báo cáo | CI theo đơn vị source/task/learner phù hợp; không cộng suite trùng hoặc trộn model/split |
| 7 | Diễn tập và đóng gói trước 13:00 | Source/receipt/report nhất quán; demo thật; gói không chứa credentials, private storage hay cache |

Metadata, benchmark learner CPU và chuẩn bị harness có thể làm song song.
Các ca provider dùng chung quota được điều phối có giới hạn; không khởi chạy
nhiều chiến dịch tốn token mà chưa smoke-test. Trong lúc benchmark chạy,
không thay source đang được đo; sửa lỗi sau khi lượt đó kết thúc hoặc được
dừng có kiểm soát và đã lưu receipt.

### Phạm Vi Đo

Ma trận chính tập trung vào truy hồi và QA đa phương thức, kiểm chứng câu
trả lời, Agent tự dùng tool, Team phối hợp, dự đoán trạng thái người học và
quyết định hành động học. Ablation có mục tiêu gồm bỏ kênh ảnh/bảng, bỏ Critic
trong cấu hình cho phép, và tuần tự so với song song. Kiểm thử vận hành
Stop/ACL/reconnect/approval/Notebook nằm trong kế hoạch nghiệm thu, không tính
thành benchmark nghiên cứu riêng.

Ba đóng góp chính theo tên đề tài là **đa tác tử tự chủ**, **phân tích học
liệu đa phương thức** và **quyết định học tập cá nhân**. Sổ tay, công cụ biên
soạn và các tác vụ học tập phụ chỉ kiểm tra tích hợp tối thiểu; không dành
thời gian mở thêm benchmark hoặc tính năng riêng. Shared tasks, phân công,
phụ thuộc và trả kết quả của Agent Team vẫn thuộc cơ chế phối hợp cốt lõi,
không bị loại cùng những tiện ích phụ.

Năm phương pháp SAKT, RAG, ReAct, MM-ReAct, Magentic-One có phạm vi đo khác
nhau. Không xếp hạng AUC learner với QA F1 trong cùng một bảng điểm tổng.
RAG/ReAct/MM-ReAct/Magentic-One dùng model/tool khác bản gốc phải ghi rõ bản
điều chỉnh. Phạm vi thực nghiệm chốt ở tám nhóm EX01-EX08 và năm phương pháp
trên; người dùng đã loại EX09 khỏi kế hoạch. Self-RAG/CRAG/MAIN-RAG chỉ giữ
trong tổng quan nghiên cứu, không nhận đã đối sánh hoặc đã đáp ứng phản biện
về ba phương pháp này. Số liệu gốc, lỗi và giới hạn không đổi; không tích hợp
framework mới vào sản phẩm để mở thêm đối sánh.

### Ngân Sách Và Quota

- Agent demo giữ **Auto**; ghi model/provider thực dùng, không diễn giải như
  đợt đối sánh cùng model. Benchmark kiểm soát dùng cohort ghim model riêng.
- Giữ root budget 64.000 input tổng, 10.000 output, 8 tools, 240 giây theo
  cấu hình hiện tại; không nhân ngân sách theo worker. Notebook giữ hạn riêng.
- Một lỗi quota/auth mở circuit breaker của chiến dịch đó; giữ lỗi và phần
  chưa thử. Kiểm tra reset hoặc kết nối tài khoản hợp lệ, không retry mù.
- Đổi model cho đối sánh phải tạo cohort riêng cho toàn bộ cấu hình liên
  quan; không nối predictions của hai model thành một kết quả cùng điều kiện.
- Lỗi quota không phải thiếu bằng chứng hay lỗi chuyên môn. Nâng token không
  giải quyết quota provider. Không mua thêm dịch vụ hoặc cài local model như
  thao tác phụ của kiểm thử.

### Quy Tắc Chốt

Kết quả âm vẫn là kết quả hợp lệ nếu protocol và đo đúng. Không sửa để ép
benchmark thành thắng; chỉ sửa lỗi phần mềm hoặc thực nghiệm có chứng cứ.
Sau khi dùng một tập để sửa/tune, không gọi tập đó là holdout độc lập. Dùng
fresh task/source khi có thể và ghi rõ development exposure còn lại.

Hiện có minh chứng retrieval MMQA-420, learner 3.334 test interactions,
32 ca policy development và hồi quy 307 tests dùng provider doubles. Chúng
không thay QA đầu-cuối hoặc độ ổn định Team. Các kết quả mới được cập nhật
trong [workbook](research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx) và
[manifest thực nghiệm](research/results/2026-11-27/manifest.json).
