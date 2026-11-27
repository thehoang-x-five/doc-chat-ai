# Bàn giao dự án TheDocAI ngày 26 tháng 11 năm 2026

Phạm vi sản phẩm đã đóng băng để nộp. Chỉ sửa các lỗi tái hiện, kiểm chứng,
dọn dữ liệu QA có định danh và chuẩn bị minh chứng; không tiếp tục mở rộng tính năng.
Tài liệu này chỉ đường tới bản nộp, demo và kết quả thực tế, không xác nhận toàn bộ
644 ca acceptance hoặc chất lượng AI tuyệt đối.

## Tài liệu cần dùng

| Mục đích | Tệp chuẩn |
|---|---|
| Học dự án, kiến trúc, API, trace và 60 câu hỏi bảo vệ | [Hướng dẫn chuyên sâu Word](HUONG_DAN_HOC_VA_BAO_VE_THEDOCAI_CHUYEN_SAU_2026_11_26.docx), [PDF](HUONG_DAN_HOC_VA_BAO_VE_THEDOCAI_CHUYEN_SAU_2026_11_26.pdf), [nguồn biên soạn](HUONG_DAN_HOC_VA_BAO_VE_THEDOCAI.md) |
| Nộp báo cáo cuối kỳ | [Báo cáo Word](../reports/final/BAO_CAO_CUOI_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065.docx), [PDF](../reports/final/BAO_CAO_CUOI_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065.pdf) |
| Bảng kiểm thử và thực nghiệm | [Excel](BANG_KIEM_THU_VA_THUC_NGHIEM_THEDOCAI.xlsx), [evidence](evidence/manifest.json) |
| Kịch bản demo và nguồn đa định dạng | [Demo Library Mini](../demo/README.md) |
| Tái dựng môi trường | [Cài đặt](../INSTALLATION.md), [README](../../README.md) |
| Kiến trúc chuẩn | [Bốn surfaces](../uml/surfaces/README.md), [workflow](../uml/07_agent_full_flow.puml) |
| Chi tiết nghiệm thu và lịch sử | [File test canonical](../reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md) |

Hướng dẫn học chuyên sâu có 222 trang, 23 chương; chương 19–23 giải thích sâu Chat,
actor loop, trưởng nhóm/task/scheduler, Sổ tay/Study/learner và các luồng nền.
Có trace xuyên suốt, ví dụ JSON, công thức minh họa, thuật ngữ, 60 câu hỏi,
phụ lục 328 operation/110 request payload schema từ OpenAPI và đối chiếu 14 PUML
canonical với đầy đủ 189 note, 13 legend và 314 nhánh/điều kiện.
File `.uml-index.json` cạnh nguồn hướng dẫn giữ statement/số dòng/SHA256 để tra lại;
kiểm kê tài liệu không thay nghiệm thu runtime. Bản Word/PDF có hậu tố `CHUYEN_SAU`
là bản mới; bản không hậu tố vẫn giữ, không dùng thay bản chuyên sâu.
Việc dọn source không thay đổi chức năng sản phẩm hoặc dữ liệu demo.
Kiểm tra bộ biên soạn đạt 11/11; PDF có 619 bookmark, không có trang trắng,
ký tự thay thế hoặc từ nằm ngoài khổ trang theo kiểm tra tự động. Đã xem ảnh
các trang đại diện của chương mới, timeline nhóm, bảng schema và phụ lục PUML.
Đây là kiểm tra tài liệu, không phải lượt chạy lại acceptance hay model live.
Báo cáo cuối kỳ được nâng cấp từ toàn bộ bản Word giữa kỳ V6 (305 trang),
không dùng bản rút gọn 67 trang làm nội dung nộp. Bản mới có 375 trang, bảy chương,
70 ca sử dụng (giữ 54 đặc tả gốc, thêm 16 ca hiện hành), 241 bảng;
cập nhật 78 bảng dữ liệu/871 thuộc tính/139 khóa ngoại, 328 thao tác API trên
271 URL, kiến trúc Chat/Agent/nhóm/Sổ tay và ảnh giao diện hiện hành.
99 hình có đánh số gồm 88 sơ đồ, bảy ảnh UI và bốn hình thực nghiệm lịch sử.
Từng hình nhúng có nguồn/hash tại
[kiểm kê đồng bộ kiến trúc](../reports/final/architecture_consistency.json).
Các sơ đồ use case/API cũ ngày 02/11 được ghi nhãn snapshot lịch sử; không
dùng chúng thay bộ bản in hiện hành. Đã sửa hình triển khai Nginx, phân biệt
workflow P0–P3 với actor/team, nguồn rỗng ở Chat với page-only của Sổ tay,
và trạng thái chờ/tiếp tục actor với HumanApproval của workflow.
Phần kết quả giữ đúng phạm vi số liệu, không biến kiểm thử phần mềm thành
bằng chứng chất lượng AI. Nội dung học thuật không dẫn đường dẫn tài liệu
nội bộ hoặc kể nhật ký sửa lỗi. Số trang và kiểm Word/PDF nằm trong
`docs/reports/final/pdf_quality.json`; bộ kiểm biên soạn là
`scripts/test_final_report_revision.py` và `scripts/test_report_architecture_sync.py`.
Bộ kiểm tài liệu cuối đạt 45 bài và 13 kiểm tra con; không tính đây là kiểm thử
AI. PDF 375 trang không có lỗi trường Word, trang trắng hoặc từ vượt khổ theo
bộ kiểm; đã xem các trang sơ đồ mới và bảng đặc tả sau chỉnh bố cục.
Bản cuối được xuất vào cả đường dẫn Word ban đầu người dùng chỉ định và
`reports/final` là vị trí chuẩn để nộp. V5/V6 giữ nguyên; bản rút gọn được sao lưu
riêng ngoài source trước khi thay thế. Mục lục, danh mục hình/bảng và PDF được
cập nhật bằng Microsoft Word, không chỉ đổi tên hoặc ghép một phụ lục mới.

## Demo đã chuẩn bị

Đăng nhập tài khoản `52300065@student.tdtu.edu.vn`, chủ workspace `huhuhu`.
Chọn workspace mới **DEMO - Thiết kế thư viện mini**, không phải workspace cũ.
Ứng dụng: <http://127.0.0.1:5173>. API: <http://127.0.0.1:8000/docs>.

Có tám nguồn READY_ENRICHED: MD, DOCX, CSV, XLSX, PDF, TXT và hai ảnh
ERD/UI; bốn Agent Lead, Requirements, DataDesigner, QA; một nhóm; trang Sổ tay;
kế hoạch rà soát, bài tự luyện chưa làm và một mục tiêu thủ công. Không giả
điểm, attempt hoàn thành hoặc mastery. Gold/đáp án kiểm thử không ingest làm nguồn.
Ba tệp native từ answer đã lưu được tạo/tải thật: Chat DOCX, Agent DOCX, Sổ tay PDF.

Mở kết quả đã lưu để kiểm máy trước, sau đó chỉ chạy một vài câu live đủ minh họa.
Khi provider lỗi/quota, nói rõ rồi mở lịch sử; không trình bày lịch sử như đang chạy.
Không thay model, cập nhật dependency, dọn DB hoặc rebuild sát giờ trình bày.

## Kết quả chốt

Cập nhật kiểm thử mở rộng26/11: [kế hoạch demo](../demo/KE_HOACH_DEMO_BAO_VE_THEDOCAI_2026_11_26.md),
[review từng ca và link UI](../demo/KET_QUA_KIEM_THU_WORKSPACE_DEMO_2026_11_26.md).
V5 chạy36ca, review14 PASS/12 PARTIAL/5 FAIL/5 ERROR, khác screen22/36.
V6 hai lượt và V7 năm lượt được giữ riêng; G01/G02 nhóm ở V7 đã trả kết quả
đúng có task/nguồn, nhưng ca ba thành viên hoàn tất vẫn chưa đạt. Có ba
attempt thật chạy chồng nhau, không phải ba kết quả đều đạt.
Tool-call mặc định4→8 đã được cho phép,32k/model/ACL không đổi.
Các số dưới là receipt lịch sử trước đợt mở rộng, không thay kết quả mới này.

Đợt mở rộng cuối ghi46 lượt riêng; các phòng có tiền tố V5..V9 để tìm đúng phiên.
Đã sửa nhận diện “không cần đọc học liệu”/tư vấn chưa kiểm chứng, giữ source_only
và các yêu cầu nguồn khác. Hồi quy lớn1.336 đạt/4 skip trước sửa; sau sửa171/171
gồm bốn migration riêng. FE231/231, typecheck/lint/build đạt; smoke15/15;
browser10 assertion/6 view, budget handoff hiển thị **Cần lượt tiếp**.
Hai lượt v9 có public task results nhưng root vẫn lỗi, chưa chứng nhận toàn nhóm.
Không cộng các suite giao nhau hoặc lấy task completed thay đúng nội dung.

- FE: 229/229 unit, typecheck/lint/build đạt; build có cảnh báo chunk lớn.
- Core 436/436, learner 150/150, ingestion 100/100; fixture/DB QA, không là AI accuracy.
- Literal 85/85, repair citation/guidance 137/137, định tuyến quyết định Việt 47/47.
- Hồi quy surface cuối: 425 đạt, bốn skip migration cần DB riêng; không gọi bốn skip là PASS.
- Serving 53/53, smoke 15/15; không dùng GET metadata thay kiểm chất lượng model.
- Demo live v3: 6/7. Chat, follow-up, Agent ảnh, hai lượt team có task/result mới và Sổ tay đạt.
- Quyết định học tập ở room riêng v4: 1/1; diagnostic_quiz 5 phút,
  profile_confidence 0.0. V3 kế thừa context nhắc mã nên chỉ công bố partial,
  không lưu typed decision; verdict cũ vẫn giữ. Không gộp hai lượt thành một lần 7/7.
- Không cộng các suite giao nhau thành tổng số ca độc lập; Excel giữ cả lịch sử fail.

Các giới hạn còn lại: model/provider không luôn thành công; lịch sử có quota/401,
budget handoff và Vision đọc nhầm ký tự. Chưa đánh giá tải/SLA, security audit
độc lập, chất lượng audio/video trên held-out lớn hoặc hiệu quả học tập đối chứng.
Recovery khác nhau theo nhánh, không cam kết durable/exactly-once toàn hệ thống.

## Dọn dẹp và bảo toàn

Đã soft-delete 141 hội thoại QA và 12 Agent QA trong đúng hai workspace đã audit;
danh mục tài liệu không đổi. Không xóa workspace hoặc học liệu cá nhân, không
đổi mật khẩu, không xóa volume. Sáu báo cáo V2/V3/V4 Word/PDF cũ được archive
và đối chiếu hash. Đợt chốt source sau đó chuyển test/dataset/script phát triển
ra kho lưu ngoài repo theo yêu cầu mới. Tài liệu đã bỏ quá rộng được khôi phục;
giữ nội dung và cập nhật tại chỗ thay vì xóa theo tên thư mục.
Migration, mã sản phẩm, giấy phép, bộ demo và evidence vẫn được giữ.
Xem [biên bản và danh sách file](../cleanup/CLEANUP_2026_11_26.md) để khôi phục.

Backup riêng ngoài repo: `C:\Users\THINKPAD\Documents\TheDocAI_Submission_Backup_2026_11_26`.
Gồm source trước dọn, DOCX gốc và PostgreSQL dump. Dump đã restore thật vào DB
tạm: 79 bảng public, 282 user, 176 document; DB tạm đã xóa sau kiểm.
Backup này không bao gồm cam kết restore MinIO/Neo4j và không phải gói công khai.
Source backup có thể chứa `.env`: **không gửi backup riêng cho hội đồng**.
Đã lưu thêm PostgreSQL snapshot sau khi tạo demo tại `thedocai-final-demo-20261126.dump`
(54.505.179 bytes), đối chiếu SHA256 giữa container và bản ngoài repo:
`84747282fac79f922866603fe04e076e6254ad84bdb0e25a89efe915611ffd2d`.
Snapshot mới đọc được danh mục pg_restore; kiểm restore toàn phần nêu trên là
dump trước dọn, không nhận đã restore toàn phần lần hai hoặc backup bytes MinIO.

## Gói source nộp

Gói sạch đặt ngoài repo tại
`C:\Users\THINKPAD\Documents\TheDocAI_Submission_2026_11_26\TheDocAI_Source_2026_11_26.zip`.
Tệp manifest cạnh ZIP ghi hash archive và từng file. ZIP gồm working tree hiện tại,
migration, dependency lockfile, tài liệu chuẩn, Word/PDF/Excel và sourcepack.
Test/harness/dataset phát triển đã lưu riêng, không còn trong source sau dọn.
ZIP nêu trên là snapshot lúc tạo; cần đóng gói lại sau dọn để có snapshot mới,
không coi ZIP cũ tự cập nhật. Công cụ `scripts/package_submission.py` đã xóa
theo yêu cầu; khi đóng gói thủ công phải giữ các quy tắc loại dữ liệu riêng.
Không kèm `.git`, `.env`, token, dump cá nhân, venv/node_modules, cache/log,
runtime storage hoặc raw kết quả chứa hội thoại riêng. Đây là source tái dựng,
không phải bản sao toàn bộ môi trường/ảnh Docker/dữ liệu cá nhân.

Máy mới phải cấu hình provider và bí mật riêng theo `.env.example`, dựng các
service, migrate, đăng nhập và tạo/ingest demo. Các UUID room trong tài liệu demo
chỉ mở được trên DB máy đã chuẩn bị. Không gửi API key hoặc dùng key cá nhân
làm mặc định trong source nộp. Source tree hiện tại chưa được commit hoặc push.
