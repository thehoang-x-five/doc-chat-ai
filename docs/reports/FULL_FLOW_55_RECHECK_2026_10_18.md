# Recheck Chat, Study và model Auto - 18/10/2026

Workspace `huhuhu` (`322ee8a9-ddc2-445d-9f71-af0b9f91829b`), dùng lại 10 học liệu đã Enriched. Không upload mới. Lượt này kiểm lại các nhóm Chat/Study/model thuộc ma trận 55 tiêu chí; chưa chạy live toàn bộ 55 tiêu chí.

## Kết quả

| Nhóm | Kết quả | Phạm vi |
|---|---|---|
| Chat API E2E | **9/12 đạt** | Cả 12 ca không có error event; các ca cần sinh nội dung đã có phản hồi. Ba ca trượt mô tả bên dưới. |
| Study | **12/16 DONE + reload** | Bốn quality-contract errors sau correction; 12 output DONE đều còn semantic `warning`. |
| API probe | **9/9 đạt** | Owner và unauthenticated. Chưa kiểm lại sáu nhánh foreign account vì không có phiên đăng nhập ngoài workspace còn hạn. |
| Quiz/Flashcard | **4/4 checks liên quan đạt** | Tải kết quả, submit/review và idempotency. Probe tổng 4/5 vì AgentRun chọn kiểm thử không có approval; chưa kiểm approval live mới. |
| Backend regression | **987 passed, 1 failed** | Test cancellation dùng `asyncio.timeout`, không có trên Python 3.10 của container. Probe tương đương bằng `asyncio.wait_for` đạt riêng; không đổi kết quả suite gốc thành 988/988. |
| Frontend | Đạt | ESLint, build 3982 modules, 33/33 tests provider-status/model-display. |

Worker Study đang rảnh được restart trước lượt này để nạp sửa đổi router mới nhất. Tạo venv test tạm `/tmp/full55-tests-20261018` với `requirements-test.txt`, giữ nguyên runtime dependencies. Docker services healthy khi kiểm cuối. Không sửa source, prompt hoặc bộ chấm trong lượt chạy này.

## Chat chưa đạt

| Case | Kết quả thực tế |
|---|---|
| `linked_01_iris_facts` | Có 12 citation nhưng không nêu trực tiếp 150 mẫu, thiếu 4 đặc trưng và không gọi tên nhiệm vụ phân loại. Câu trả lời có 3 lớp x 50 mẫu nhưng nói chưa đủ thông tin số đặc trưng. Cần kiểm tra retrieval/context và tính đầy đủ câu trả lời. |
| `independent_07_pdf_formula` | Có công thức và 12 citation; chỉ trượt faithfulness proxy **0.49 < 0.5**. Alignment không có numeric mismatch, có hai low-similarity statements. Cần đối chiếu công thức/ý nghĩa ký hiệu bằng đánh giá độc lập; chưa đủ cơ sở coi fail này là bằng chứng công thức sai hoặc tự nâng thành pass. |
| `independent_12_rag_only_p3` | Trả từ chối vì chưa đủ bằng chứng, không citation. Critic chấp nhận chính câu từ chối (`supported_claims=1/1`), nhưng không đáp ứng yêu cầu tổng hợp hai nguồn của case. Đây là ca từ chối trên nguồn được kỳ vọng có thể trả lời, cần phân tích bước retrieve/draft/verify. |

Checklist bốn bước, context follow-up, so sánh P3, CSV, DOCX, ảnh, LLM-only, metadata và no-source refusal đạt. P95 12 turn tuần tự là **71.8 giây**; có đồng thời Study/regression, chưa phải benchmark latency hoặc soak/load.

Log quan sát các route CloudCode Auto `gemini-3.5-flash-lite` và `gemini-3.8-flash-high` gọi thành công. Các Chat output ghi provider CloudCode. **Bản sửa đã vượt lỗi không còn provider khả dụng trong lượt này**; chưa kiểm fault injection để chứng minh fallback xuyên mọi provider/account hoặc mọi route công bố.

## Study chưa đạt

| Tác vụ | Validation cuối sau correction |
|---|---|
| `audio_script` | `Source grounding is critically low.` |
| `mock_exam` | `Every mock-exam question must have an answer or scoring guide.` |
| `case_study` | `Source grounding is critically low.` |
| `five_min_lesson` | Ngôn ngữ narration/visible text chưa đạt `vi` ở các cảnh 2, 3, 5, 6, 7. |

Đọc chú thích và bảng vẽ đã DONE trong lượt này, trong khi Podcast script và đề thi lại ERROR. Tổng vẫn 12/16 nhưng không phải cùng bốn ca lỗi ngày 14/10; cần kiểm ổn định đầu ra qua nhiều lượt. Video dừng ở validation kịch bản, chưa kiểm tạo đủ ảnh/MP4. Chưa chạy lại MP3 export trong lượt này vì audio script mới ERROR; lỗi Edge TTS HTTP 403 của 14/10 chưa có bằng chứng được khắc phục. Không dùng DONE của script để xác nhận âm thanh/video tải về hoạt động.

## Regression và artifact

Suite gốc ghi fail tại `tests/test_cloudcode_auto_router.py::test_auto_cancellation_records_attempt_before_propagating`: `AttributeError: module 'asyncio' has no attribute 'timeout'`. Probe tương đương dùng `asyncio.wait_for` xác nhận timeout được truyền lên, ghi đúng một attempt thất bại với `Auto provider request cancelled`. Cần cập nhật test theo Python runtime được hỗ trợ; lượt này chỉ kiểm và ghi nhận.

- Chat: `server/evaluation/results/internet_course_e2e/20261018_huhuhu_chat_rerun/summary.json`.
- Study: `server/evaluation/results/full_flow_55/20261018_huhuhu_study_16.json`.
- API: `server/evaluation/results/full_flow_55/20261018_huhuhu_api_probe.json` (foreign selector được bỏ qua sau khi kiểm DB không có foreign session hợp lệ).
- Learning: `server/evaluation/results/full_flow_55/20261018_huhuhu_learning_probe.json`.
- JUnit: `server/evaluation/results/full_flow_55/20261018_huhuhu_backend_tests.xml`.
- Cancellation probe: `server/evaluation/results/full_flow_55/20261018_auto_cancellation_probe.json`.

**Kết luận:** Auto model sinh nội dung được trở lại trong bộ thử này. Chưa đạt gate product tổng thể do Chat còn thiếu thông tin/từ chối câu có nguồn, bốn Study contracts trượt và media export chưa kiểm chứng lại. Bước tiếp theo là xử lý các lỗi đầu ra và phép chấm đã nêu; không quy toàn bộ số fail còn lại cho lỗi provider.
