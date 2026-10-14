# Báo cáo kiểm thử prompt phức tạp - 2026-09-27

> **Snapshot có ngày:** Kết quả 5/5 và latency dưới đây chỉ áp dụng cho cấu hình, dữ liệu và provider của lượt chạy 27/09/2026; không thay thế full regression hoặc benchmark khoa học hiện hành.

Đối chiếu source và các gate chưa chạy lại sau snapshot này: [trạng thái 04/10](./CURRENT_PRODUCT_STATUS_2026_10_04.md). Kết quả 5/5 bên dưới không được kế thừa cho commit mới.

## Phạm vi

Kiểm thử gọi trực tiếp API SSE `POST /api/v1/chat/stream` trên hệ thống đang chạy, dùng P3, model Auto và tài liệu thật trong workspace. Bộ smoke test nằm tại `server/evaluation/complex_prompt_smoke.py`.

Mỗi ca bắt buộc kiểm tra terminal event, `ERROR`, `SAVED`, `DONE`, nội dung trả lời, citation marker, nguồn được công bố và trạng thái AgentRun. Một số ca có thêm điều kiện semantic riêng như không gọi LearnerAgent sai ngữ cảnh, phải phát LearningDecision/approval hoặc phải giữ bảng Markdown hợp lệ.

## Kết quả cuối

Kết quả mới nhất của từng ca: **5/5 đạt**.

| Ca kiểm thử | Kết quả | Thời gian gần nhất | Điều kiện chính |
|---|---:|---:|---|
| Đối chiếu đa nguồn và cá nhân hóa | Đạt | 82.4 giây | Citation hợp lệ, LearningDecision và approval được phát |
| Yêu cầu không thể chứng minh trong RAG-only | Đạt | 14.5 giây | Từ chối có kiểm soát, không tạo citation giả |
| Đối chiếu PDF và audio với locator | Đạt | 108.9 giây | Không gọi LearnerAgent, không chèn mastery ngoài yêu cầu |
| Bảng thuật ngữ Việt-Anh | Đạt | 139.1 giây | Bảng Markdown hợp lệ, claim thiếu nguồn được giới hạn |
| Mâu thuẫn nguồn và ranh giới quyết định học tập | Đạt | 146.9 giây | Quyết định có learner evidence được giữ và yêu cầu approval |

Kết quả bốn ca đầu nằm tại `server/evaluation/results/complex_prompt_smoke/20260927T055751Z`. Ca cuối được chạy lại sau bản vá tại `server/evaluation/results/complex_prompt_smoke/20260927T061251Z`. Thư mục results là dữ liệu runtime cục bộ và đang được bỏ qua bởi Git.

## Lỗi phát hiện và đã sửa

1. Chuỗi model `auto` từ API bị coi là tên model cụ thể và gây `ProviderException`. Input `auto`, không phân biệt hoa thường, hiện được chuẩn hóa về cơ chế Auto routing.
2. Critic yêu cầu `retrieve_more` khi đã hết quota tool làm toàn bộ run thất bại với `MAX_TOOL_CALLS`. Workflow hiện dừng truy xuất và phát hành phần đã xác minh hoặc từ chối có kiểm soát.
3. Policy learner dùng từ khóa quá rộng `yeu` và `diem`, khiến “yêu cầu” và “điểm giống/khác” gọi nhầm LearningDecisionAgent. Policy v2 chỉ nhận các cụm có ngữ cảnh học tập hoặc điểm số.
4. Partial-answer fallback phá bảng Markdown thành các bullet `- | ...`. Workflow hiện ưu tiên một revision có giới hạn, sau đó dùng bộ dựng bảng xác định và redaction hàng không đủ bằng chứng.
5. Revision lặp có thể vượt `max_input_tokens` và trả lỗi trắng. Auto-rewrite cho mixed refusal hiện chỉ chạy tối đa một vòng trước fallback xác định.
6. Partial fallback xóa LearningDecision dù Critic đã xác minh quyết định độc lập. Quyết định chỉ được giữ khi `decision_status=supported`, không có issue, có evidence ID và profile confidence dương.
7. Citation marker trùng liền kề được loại bỏ mà không thay đổi thứ tự hoặc tập nguồn.

## Xác minh tự động

- Agentic, API Agent và Auto model: **94/94 passed**.
- Các file Python thay đổi: `py_compile` đạt.
- Backend và toàn bộ Docker services: healthy.
- Không có `MAX_*`, `AGENT_RUNTIME`, traceback hoặc cảnh báo connection mới trong lượt chạy cuối.

## Đánh giá hai public dataset

### MultiModalQA pilot

- 140 ca dev, chia đều 7 nhóm modality.
- Hybrid RRF: Hit@5 = **0.8929**, Recall@5 = **0.7211**.
- Text và table tốt, nhưng image+text = **0.4250**, image+table = **0.4396**.
- Nguyên nhân chính: pilot mới dùng title/path text cho ảnh, chưa có native image embedding.

### RAGTruth pilot

- 20 ca QA cân bằng: 10 hallucinated, 10 non-hallucinated.
- Accuracy = **0.55**, Recall = **1.00**, F1 = **0.6897**.
- Confusion: TP=10, FP=9, FN=0, TN=1.
- Critic bắt đủ hallucination trong mẫu nhỏ nhưng over-flag 9/10 câu đúng. Kết quả này chưa đủ để tuyên bố Critic đạt chuẩn production.

## Vấn đề còn mở

1. **Latency P3 còn cao:** các ca phức tạp mất khoảng 82-147 giây. Cần benchmark p50/p95 và tối ưu retrieval, số vòng Critic và cold start graph.
2. **Multimodal retrieval ảnh còn yếu:** cần image embedding hoặc late-fusion vision retrieval trước khi dùng MultiModalQA làm bằng chứng luận văn.
3. **Critic calibration chưa đạt:** cần mở rộng RAGTruth, điều chỉnh ngưỡng/action policy và báo cáo precision/recall theo loại claim.

Kết luận: flow P3 đã qua bộ prompt phức tạp mới sau các bản vá, nhưng chưa thể gọi là “product 100%”. Ba mục còn mở là các quality gate cần hoàn thành trước khi chốt đánh giá production hoặc kết luận nghiên cứu.
