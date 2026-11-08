# TheDocAI Documentation

Trang `/login` có cột giới thiệu gọn theo luồng lưu học liệu, hỏi có nguồn, tạo bài ôn và duyệt bộ nhớ cá nhân. Khung đăng nhập bên phải chỉ giữ các thao tác đăng nhập Google/email, quên mật khẩu và đăng ký; không hiển thị thêm ghi chú CloudCode hoặc quyền học liệu ở dưới form. Trang bỏ checkbox "Ghi nhớ đăng nhập" từng không điều khiển phiên và cho phép cuộn form trên mobile. Chủ đề sáng/tối được lưu cùng tùy chọn giao diện của ứng dụng. Google consent vẫn thể hiện các scope thực tế trước khi người dùng đồng ý.

Chuông thông báo hiện phản ánh kết quả Study Job, trạng thái xử lý tài liệu và đề xuất Agent cần duyệt. Nhắc ôn tập là lựa chọn riêng trên thiết bị, mặc định tắt; ứng dụng chỉ kiểm tra sau 18:00 khi đang mở, không gửi push/email khi đóng trình duyệt. Xem [API](../../API_REFERENCE.md) và [flow operations](../../uml/10_operations_analytics_full_flow.puml) để biết điều kiện tạo, chống trùng và quyền truy cập.

Thư mục này chỉ giữ tài liệu hiện hành hoặc tài liệu nghiên cứu còn được sử dụng.
Source code và migration vẫn là nguồn quyết định khi tài liệu có sai khác.

**Kế hoạch nghiệm thu tổng:** [Checklist toàn dự án 24/10/2026](../acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md)
bao phủ identity/email/quyền, FE, ingestion, RAG/Chat/Agent/Memory/Study,
recovery và nghiên cứu. Bản 1.1 chốt phạm vi, quyền, input/gold, endpoint matrix,
tiêu chí đạt và protocol/ngân sách trước chạy.
[Lượt kiểm 1](../acceptance/FINAL_PROJECT_VERIFICATION_ROUND1_2026_10_24.md) và
[lượt sửa an toàn 24/10](../acceptance/FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md)
được tiếp nối bởi [lượt identity/workspace](../acceptance/FINAL_PROJECT_VERIFICATION_ROUND3_2026_10_24.md):
tại snapshot lượt 3 đủ tích 31/644 mã sau đánh giá ảnh hưởng. Đã sửa ACL danh mục, marker OTP,
SMTP, dependency frontend và layout Kho học liệu mobile. Người nhận xác nhận thư
đến Spam, hiển thị bình thường. Lượt 3 sửa form/giới hạn auth, race logout,
membership và triển khai image vá chung; scan Python còn 109 advisory records
ở 11 package, chưa sạch. Các ô còn lại có lỗi,
bị chặn hoặc chưa kiểm đủ; không dùng báo cáo lịch sử thay nghiệm thu mới.

[Chiến dịch 25/10](../acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md)
tiếp nối, hiện 100/644 mã đủ evidence; 2 FAIL, 7 BLOCKED, 535 mã chưa nghiệm thu
đủ (287 mã có kiểm một phần). Đã sửa race owner/admin và khung tác vụ
mobile; có regression, API, browser và upload mới. Lượt 26/10 đã sửa lỗi
LightRAG trùng nội dung: hai PPTX giữ đúng identity và xóa độc lập;
10 nguồn mới đều Enriched, tải lại đúng hash. Những mục chưa chạy không còn bị gom thành
blocker chung. Batch sửa mới đối chiếu 235 mã, gồm 3 PASS và 232 PARTIAL; đã sửa
refresh đồng thời, trạng thái lỗi đọc, avatar và rollback ghim/lưu trữ/ghi chú.
Lỗi S1 metadata artifact đã được chặn ở lúc tạo lẫn truy cập/xóa object, kể cả
metadata cũ; 98 kiểm tra API Study và 1.653 test backend ở snapshot trước đạt.
Image CPU vá tương thích đã qua 1.664 test; Tool Registry được bổ sung schema,
scope cache, khóa local và che exception. Full snapshot sau sửa đạt 1.683 test,
2 skip. Lượt tiếp theo sửa lệch ngưỡng confidence giữa ranker và Critic, có
283 test Agent đạt: hồ sơ tổng dưới 40% phải chẩn đoán, không suy luận cá nhân hóa.
Live sau phát hành v4 đạt 9 kiểm HTTP/DB; browser decision reload đạt 20 kiểm,
giữ 5 phút/confidence gốc và không yêu cầu duyệt cho lời khuyên chỉ đọc.
Bubble AI dùng đủ chiều rộng trên mobile; mẫu lý do chẩn đoán theo ngôn ngữ UI.
Quiz hiện bắt buộc gửi từng đáp án, backend chấm theo khóa lưu trong DB và lưu
answer vector/grading version; không tin tổng điểm client. Bản v5 qua 344 test,
15 kiểm HTTP/DB, 20 kiểm browser Học ngay, 7 đối chiếu observation và 8 kiểm bảng
ôn tập Analytics. Đây là tự luyện, không phải thi có giám sát hoặc expert grading.
Các attempt lịch sử không được viết lại. Image phát hành xóa code cũ trước COPY;
v5 khớp đủ 369 file app/test, không giữ module đã bị loại.
Scan Python giảm từ 109 xuống 72 advisory records nhưng vẫn chưa sạch.
Phiếu mù và nhãn AI đã đối chiếu riêng; chưa có chấm độc lập/người học thật.
Không tuyên bố đã kiểm đủ 644 flow
hoặc production-ready; xem sổ evidence thay vì suy từ số test backend đạt.

**Bản tổng hợp mới nhất:** [Chốt sản phẩm và thực nghiệm 23/10/2026](../submission/SUBMISSION_STATUS_2026_10_23.md).
**Bổ sung sau snapshot:** [Quyết định học tập và sửa nguồn Chat](LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md)
có dữ liệu Cognitive Tutor, đối sánh cố định và regression cho ranker v10/cache v10;
[protocol riêng](../../research/LEARNING_DECISION_PROTOCOL.md) phân biệt dự đoán trạng thái,
tuân thủ ràng buộc và hiệu quả học tập chưa được đo.
Kết quả regression, browser và nghiên cứu được tách riêng; dùng bản này cùng
[tuần 9](../weekly/WEEK_09_RESEARCH_PROGRESS_REPORT.md) khi chuẩn bị báo cáo.

**Audit tổng thể có ngày:** [04/10/2026](CURRENT_PRODUCT_STATUS_2026_10_04.md).
Các thay đổi và lượt kiểm mới hơn được ghi trong [bàn giao 21/10](../submission/FINAL_HANDOFF_2026_10_21.md);
không coi audit 04/10 là trạng thái mới nhất. Inventory và các flow bị ảnh hưởng
được đồng bộ khi sửa code; giới hạn kiểm chứng được ghi riêng theo từng lượt.
Báo cáo tuần và báo cáo smoke test là snapshot có ngày, không thay thế trạng thái hiện hành.
[Lượt Chat E2E 07/10](CHAT_E2E_RECHECK_2026_10_07.md) đạt 12/12 ca trên workspace tái sử dụng; không thay thế phép kiểm tra upload mới hoặc benchmark khóa.
[Sửa lỗi 19/10](FULL_FLOW_FIX_REPORT_2026_10_19.md) ghi Chat 12/12, MP3 export thực tế và các giới hạn còn lại của Study/video; không thay thế audit tổng thể hoặc kiểm thử đủ 55 tiêu chí.
[Sửa video 21/10](LESSON_VIDEO_FIX_2026_10_21.md) đối chiếu visual plan, chốt ảnh không chữ và thời lượng MP4 thực; phân biệt test fixture với provider/TTS thật.
[Nâng chất lượng hình video 21/10](LESSON_VISUAL_DIRECTION_2026_10_21.md) mô tả storyboard/bố cục/phong cách mới và phạm vi kiểm ba ảnh thật; không gộp với kết quả MP4 của phiên bản trước.
[Khung hình explainer 21/10](LESSON_EXPLAINER_FRAMES_2026_10_21.md) là hướng hiện tại sau khi chốt mẫu: minh họa flat, tiêu đề/nhãn trích nguồn và font Unicode, thay thử nghiệm hình 3D trước đó.
[Nghiệm thu sản phẩm 20/10](PRODUCT_ACCEPTANCE_RECHECK_2026_10_20.md) ghi riêng upload mới, Chat trước/sau sửa, browser có đăng nhập thật, Study và file media thực. Các lượt retry không được cộng thành 55/55; benchmark nghiên cứu được hoãn.
[Kiểm tra bàn giao 21/10](../submission/FINAL_HANDOFF_2026_10_21.md) tổng hợp lượt chạy mới, sửa công cụ chấm/provenance và phiếu kiểm tra độc lập; không phải chứng nhận toàn bộ sản phẩm hoặc kết quả benchmark chính thức.
[Rà soát AI 21/10](../submission/AI_ASSISTED_REVIEW_2026_10_21.md) ghi đánh giá nguồn riêng cho 32 mẫu và các sửa đổi sau đó. Phiếu người thật vẫn chưa được chấm; nhãn AI không hoàn thành gate đánh giá độc lập.

Trang `/settings` gộp hồ sơ, hoạt động gần đây, ngôn ngữ UI, giao diện sáng/tối lưu ở trình duyệt, đổi mật khẩu qua OTP và kiểm tra kết nối API. Trang dùng toàn bộ chiều rộng vùng nội dung và cuộn theo trang; hai tab và nút làm mới nằm bên phải cùng hàng tiêu đề. Bố cục desktop xếp hai cột độc lập, cân chiều cao theo cột dài hơn và phân bổ phần chênh lệch vào form bảo mật để không hở dưới khung này; không ép toàn trang giãn theo viewport. Cột trái có hồ sơ rồi bảo mật/đổi mật khẩu; cột phải có trạng thái hệ thống, giao diện rồi các mục quản lý. Trong form bảo mật, ô OTP, nút gửi mã và nút đổi mật khẩu nằm cùng hàng khi đủ chỗ và tự xuống hàng trên màn hình hẹp. Dải hướng dẫn cuối trang nêu cách xử lý sự cố OTP, đổi mật khẩu và kết nối/AI bằng cả tiếng Việt và tiếng Anh; không có trang Trợ giúp riêng. Màn hình nhỏ xếp các panel theo chiều dọc. Panel “Tổng quan học tập” đã bỏ. Cấu hình model và học liệu vẫn nằm ở trang chuyên trách; các điều khiển OCR không lưu đã được gỡ. Trang Tài khoản và Trợ giúp độc lập đã bỏ; `/account` và `/help` cũ chuyển về `/settings`.

Trong khung Bảo mật, hai chế độ nằm bên phải tiêu đề. Ô mật khẩu hiện tại luôn hiển thị: bắt buộc và được xác minh khi chọn Đổi mật khẩu; có nhãn "tùy chọn" và không được dùng để xác minh khi chọn Đặt qua email (chế độ này chỉ dùng OTP email). Tài khoản tạo qua Google mặc định mở chế độ đặt qua email. OTP chỉ báo gửi thành công khi Redis lưu mã khả dụng, nếu không API trả 503. Khi đăng xuất chủ động mà server chưa xác nhận thu hồi phiên, token trên thiết bị vẫn bị xóa và trang đăng nhập hiển thị cảnh báo tương ứng.

Tab hoạt động lấy tối đa 20 bản ghi gần đây từ `/api/v1/auth/recent-activity`: lần đăng nhập cuối, thời điểm `WorkspaceUser.joined_at`, thông báo nhận và tài liệu/bài tập/tin nhắn của chính người dùng trong workspace còn quyền truy cập. Nó không tải toàn bộ nội dung quiz/flashcard và không giả ngày tạo workspace là ngày tham gia. Đây không phải audit log bất biến hoặc lịch sử đầy đủ sau khi dữ liệu bị xóa. `/api/health` chỉ phản ánh API còn đáp ứng; `/api/v1/health/ready` kiểm tra các phụ thuộc runtime và báo riêng evaluation tùy chọn. Sau khi đổi mật khẩu thành công, trình duyệt xóa phiên và chuyển về đăng nhập; refresh session bị thu hồi khiến access JWT gắn với phiên đó bị từ chối ngay.

## Tài liệu vận hành

| Tài liệu | Phạm vi |
|---|---|
| [Cài đặt](../../INSTALLATION.md) | Docker, môi trường phát triển và cấu hình |
| [API](../../API_REFERENCE.md) | Contract API chính; schema đầy đủ ở Swagger/OpenAPI |
| [Kiến trúc Auto model router](../../AUTO_MODEL_ROUTER_ARCHITECTURE.md) | Hai tầng chọn provider/model; OpenRouter Free cho chat text, Cloudflare/CloudCode cho ảnh; Hugging Face SDXL đã gỡ |
| [Inventory](../../CODEBASE_INVENTORY.md) | Danh mục backend/frontend được sinh từ source |
| [Kiến trúc hệ thống](../../SYSTEM_ARCHITECTURE_DIAGRAM.md) | Thành phần runtime và ranh giới hệ thống |
| [ERD](../../ERD_DIAGRAM.md) | Mô hình PostgreSQL hiện hành |
| [Tiền xử lý tài liệu](../../DOCUMENT_PREPROCESSING_PIPELINE.md) | Extract, clean, normalize, structure, text/native image-table index và quality gate |
| [Ma trận Chat](../../chat_modes_matrix.md) | RAG-only, Hybrid, LLM-only, image, Edit và Agentic |
| [Audit Agentic](../../AGENTIC_RUNTIME_AUDIT.md) | P0-P3, kiểm thử, recovery và các gate còn mở |
| [Kiến trúc bốn Agent](../../FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md) | Trách nhiệm Agent, tool boundary và transaction |
| [Memory/Memori](../../MEMORI-FRONTEND-GUIDE.md) | Bộ nhớ dài hạn, sổ tay và knowledge graph |
| [Kế hoạch test Chat](../../MANUAL_CHAT_TEST_PLAN.md) | Tin nhắn, hướng dẫn và kỳ vọng regression |
| [Protocol nghiên cứu](../../RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md) | Bài toán, baseline, dataset, metric và thực nghiệm |
| [Quy trình benchmark công khai](../../../server/evaluation/README.md) | Chuẩn bị MultiModalQA/RAGTruth, manifest và lệnh chạy pilot |
| [Kiểm tra mù tuần cuối](../../research/BLIND_REVIEW_GUIDE_2026_10_21.md) | Phiếu người thứ hai chấm câu trả lời và nguồn; tách key/nhãn model khỏi biểu mẫu |

## Sơ đồ chuẩn

- [PlantUML source](../../uml/README.md): 10 flow chi tiết, mỗi file sở hữu một miền.
- [PNG exports](LEGACY_DIAGRAM_EXPORTS.md): ảnh Agent/Memory hiện không có trong worktree; PlantUML là nguồn để render lại.

| # | Flow đầy đủ |
|---|---|
| 01 | [Kiến trúc hệ thống](../../uml/01_system_architecture_full.puml) |
| 02 | [Identity, workspace và admin](../../uml/02_identity_workspace_admin_full_flow.puml) |
| 03 | [Quản lý model, API key và CloudCode](../../uml/03_ai_model_management_full_flow.puml) |
| 04 | [Knowledge Base và ingestion](../../uml/04_knowledge_ingestion_full_flow.puml) |
| 05 | [Search, retrieval và RAG](../../uml/05_retrieval_rag_full_flow.puml) |
| 06 | [Chat toàn bộ chế độ](../../uml/06_chat_full_flow.puml) |
| 07 | [Bốn Agent và ánh xạ source](../../uml/07_agent_full_flow.puml) |
| 08 | [Memory, notebook và graph](../../uml/08_memory_full_flow.puml) |
| 09 | [Tác vụ học tập và Học ngay](../../uml/09_study_tasks_full_flow.puml) |
| 10 | [Analytics, feedback, notification và operations](../../uml/10_operations_analytics_full_flow.puml) |

## Báo cáo

`reports/` chứa báo cáo tiến độ, artifact nghiên cứu và snapshot được phân loại tại
[reports/README.md](../README.md):

- [Tuần 4](../weekly/WEEK_04_RESEARCH_PROGRESS_REPORT.md)
- [Tuần 5](../weekly/WEEK_05_RESEARCH_PROGRESS_REPORT.md)
- [Tuần 6](../weekly/WEEK_06_RESEARCH_PROGRESS_REPORT.md)
- [Tuần 7](../weekly/WEEK_07_RESEARCH_PROGRESS_REPORT.md)
- [Tuần 8](../weekly/WEEK_08_RESEARCH_PROGRESS_REPORT.md)
- [E2E và đối sánh cục bộ 06/10](E2E_COMPARISON_2026_10_06.md)
- [Trạng thái source và kiểm chứng 04/10](CURRENT_PRODUCT_STATUS_2026_10_04.md)
- [Smoke test prompt phức tạp 27/09](COMPLEX_PROMPT_RUNTIME_AUDIT_2026_09_27.md)
- [Template báo cáo lịch sử 13/09](../archive/PROJECT_REPORT_TEMPLATE_2026-09-13.docx)
- [Ma trận paper](../submission/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx)

## Research

`research/` chứa ghi chú lý thuyết và tài liệu tham khảo. Các file này không được
dùng để khẳng định trạng thái runtime nếu chưa đối chiếu source.

## Khoảng trống runtime đã xác nhận

- Google OAuth state lưu Redis TTL và consume đúng một lần; mã đổi ngắn hạn còn bị ràng buộc với verifier trong tab bắt đầu đăng nhập. Frontend gọi `/auth/google/exchange` để nhận session. Application token không nằm trong URL; callback qua replica khác hoặc restart API không phụ thuộc RAM process. Login yêu cầu email Google đã xác minh, không tự ghép email đang thuộc Google ID khác. Google consent vẫn xin scope CloudCode để liên kết account AI; trải nghiệm Google thật cần được kiểm tra trên domain triển khai.
- Standalone Search và nhóm AI usage/cost Analytics kiểm tra `WorkspaceUser` trước cache/query; chi tiết chunk cũng được ràng buộc workspace.
- Monitoring dashboard yêu cầu admin; feedback kiểm tra user/message/conversation/workspace và summary yêu cầu admin; voice yêu cầu JWT. Feedback collector vẫn dùng storage trong RAM nên chưa phải nguồn telemetry bền vững.
- Upload kiểm tra chữ ký nội dung, archive bomb/macro/executable và hỗ trợ ClamAV. Production bắt buộc `MALWARE_SCAN_MODE=required`; môi trường dev mặc định tắt scanner.
- Runner đã hỗ trợ B0-B3/P0-P3 nhưng chưa có kết quả test split, expert evaluation hoặc live-provider soak đủ để kết luận P3 tốt hơn baseline.
- `POST /images/generate` trả ảnh base64 và metadata trong response, chưa lưu vào thư viện ảnh độc lập.

Các mục này là mô tả source hiện tại, không phải tính năng đã đạt chuẩn product. Chi tiết nằm trong flow 02, 05 và 10.

## Quy tắc cập nhật

1. Một miền runtime chỉ có một file PlantUML chi tiết.
2. Không giữ sơ đồ overview riêng nếu flow đầy đủ đã bao quát nội dung đó.
3. Mọi tên endpoint, class, worker, queue và transaction phải được đối chiếu source.
4. Ghi rõ gap đang tồn tại; không biến target nghiên cứu thành tính năng đã hoàn thành.
5. Khi đổi source quan trọng, cập nhật flow sở hữu miền đó và chạy lại kiểm tra sơ đồ.
6. Sinh lại inventory bằng `python scripts/generate_codebase_inventory.py`.
7. Render và kiểm tra PlantUML trước khi commit.
