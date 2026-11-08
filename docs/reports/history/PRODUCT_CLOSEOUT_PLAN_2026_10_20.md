# Kế hoạch và kết quả chốt dự án - 20/10/2026

> Mốc kiểm tra trước đó trong ngày. Kết quả product kiểm lại sau mốc này ở
> [PRODUCT_ACCEPTANCE_RECHECK_2026_10_20.md](PRODUCT_ACCEPTANCE_RECHECK_2026_10_20.md),
> gồm upload mới, Chat sau sửa và các gate media thực tế chưa đạt.

## 1. Phạm vi

Chốt luồng hiện có, không mở rộng tính năng. Kiểm thử ghi dữ liệu trên workspace
`huhuhu-regression-20261019` (`f5234304-a9f0-4632-8813-eca5d6d81b1a`).
Giữ nguyên kết quả đã dọn trong `huhuhu`; chỉ đọc khi kiểm UI.
Không sửa trạng thái job, xóa lỗi hoặc nới kiểm chứng để làm đẹp kết quả.

## 2. Đã thực hiện

| Hạng mục | Kết quả | Bằng chứng |
| --- | --- | --- |
| Kế hoạch học tiếng Việt | API -> Celery -> DONE -> tải lại; đúng 3 ngày, mỗi ngày 30 phút. Cổng chất lượng pass nhưng bộ đo semantic overlap vẫn warning; chưa phải đánh giá chuyên gia | `20261020_plan_before.json`, run `508df03c-da4a-43d4-804a-c1e4f7b9257d` |
| Quiz và flashcard | Hai job tạo xong; nộp/ôn thật đạt 6/6 kiểm tra. Gửi lại cùng khóa không cộng trùng; mỗi nguồn có đúng một LearningObservation, đúng user/workspace/điểm | `20261020_learning_generation.json`, `20261020_learning_roundtrip.json` |
| Duyệt đề xuất trong Chat | Hybrid tạo approval pending; duyệt hai lần cùng một Study Job, job DONE và mở lại được kết quả, đạt 4/4 kiểm tra | `20261020_approval_roundtrip_ascii.json`; Agent run `51bbcb72-ca43-4f69-8efc-389ee2e72bd6`, Study job `ae2e45e1-1925-4a7e-bcbc-bef3c8df0414` |
| Kế hoạch học tiếng Anh | Contract v9 có mẫu Markdown chính xác, chuẩn hóa heading/dấu hai chấm, parser Việt-Anh. Live DONE + tải lại đúng 3 ngày x 30 phút, đủ mục tiêu/checklist; không bỏ kiểm chứng | `20261020_plan_en_v9.json`, run `3a53d1f5-fbb1-41fd-9448-777890c81ab1` |
| Baseline BM25/vector | Tắt các kênh native image/table bị bật mặc định; mỗi baseline chỉ dùng kênh text được chọn. Văn bản trích từ ảnh/bảng vẫn có thể nằm trong corpus text chung | Hai regression gọi runner với provider/retriever mock |
| Khóa dữ liệu test | Hai CLI yêu cầu checksum JSONL đã duyệt khi mở test split; runner từ chối Auto khi thực thi test. Chưa khóa toàn bộ corpus/index, môi trường hoặc revision model | `runner.py`, `model_comparison.py`, regression checksum/model gate |
| Backend | Bản cuối **1232 passed, 1 skipped**, một cảnh báo FAISS/NumPy, 229,86 giây. Test skip là live podcast export cần opt-in, không tính là pass; không dùng regression này thay benchmark | `20261020_closeout_discovery_full.xml`; lượt 1215 trước đó chưa tự thu thập file test render |
| Frontend | TypeScript, ESLint và production build đạt, 3982 modules | Lệnh `npx tsc -b`, `npm run lint`, `npm run build` |
| API và phân quyền | 15/15: owner đọc được, request không đăng nhập bị chặn, tài khoản ngoài workspace bị chặn ở tài liệu/tìm kiếm/memory/analytics/Agent/Study | `20261020_closeout_api_acl.json` |
| Browser đọc-only | 6 màn desktop/mobile: Transformations, Knowledge Base, modal tóm tắt. Không JS exception, không HTTP failure, không tràn ngang; focus/Escape hoạt động. Chặn 37 request ngoài phạm vi và dùng session injection, không phải đăng nhập qua form hay E2E toàn bộ sản phẩm | `20261020_closeout_authenticated_ui/probe.json` |
| Browser lịch học tiếng Anh | Thêm 6 màn trên workspace regression, modal có nội dung/checklist thật, focus/Escape hoạt động, không tràn ngang hoặc JS exception/HTTP failure. Có fixture catalog và chặn request ngoài phạm vi; ảnh chụp đã ẩn nội dung nguồn theo chính sách probe | `20261020_plan_en_authenticated_ui_cors/probe.json` |
| Dịch vụ cuối lượt | 13/13 Docker services healthy; không có Job PENDING/QUEUED/RUNNING hoặc AgentRun pending/running tại lúc kiểm | `docker compose ps`, truy vấn chỉ đọc PostgreSQL ngày 20/10 |

Các file evidence trong bảng nằm tại `server/evaluation/results/full_flow_55/`,
được giữ cục bộ và không đưa vào Git. Kết quả nhiều lượt không được cộng thành
một lượt 16/16 Study hoặc 55/55 tiêu chí.

Hai yêu cầu approval trước lượt thành công bị biến dạng ký tự tiếng Việt khi
đi qua PowerShell pipe; không kích hoạt LearningDecisionAgent. Giữ evidence
`20261020_manual_approval_request.json` và `20261020_approval_roundtrip.json`,
không tính là đã kiểm được approval. Lượt hợp lệ lưu nguyên request tiếng Anh.

Lượt kế hoạch tiếng Anh v8 bị chặn do thiếu ngày/thời lượng vẫn giữ ở
`20261020_plan_en_after.json`, kèm runtime events. Lượt v9 là job mới, không
sửa trạng thái job lỗi. Có một lần gọi lúc backend chưa sẵn sàng sau restart
bị ConnectError; lượt sau đợi health 200 mới chạy.

Đã đồng bộ README evaluation, protocol nghiên cứu, inventory và sơ đồ Study.
Không thay kiến trúc Agent, schema database hay requirements trong lượt này.
Đổi tên test render thành `tests/test_study_artifact_render_contract.py` để
pytest tự thu thập; tên cũ thiếu tiền tố `test_` và trước đó chỉ chạy khi chỉ định.
Probe browser đã sửa mặc định run bị xóa sau cleanup, cho phép đúng hai workspace
test và trả CORS preflight cho fixture catalog. Lượt probe trước sửa assertion
workspace/CORS được giữ riêng; không tính các request bị probe chặn thành lỗi
runtime ứng dụng. Chưa kiểm các nút ghi progress/xóa/tải xuống bằng browser trong lượt này.

## 3. Việc còn thiếu trước khi kết luận nghiên cứu

| Ưu tiên | Việc cần chốt | Điều kiện hoàn thành |
| --- | --- | --- |
| 1 | Khóa bộ đánh giá từ MultiModalQA và RAGTruth | Có manifest, split, câu trả lời/nhãn, nguồn và checksum; không dùng ba câu smoke hay test MMQA không có gold để báo kết quả chính thức |
| 2 | Hoàn thiện scorer | MMQA dùng scorer phù hợp đáp án danh sách/số; RAGTruth phân biệt response-level và span-level. Điểm từ chính Critic không thay nhãn độc lập; locator matching không thay citation entailment |
| 3 | Chạy đối sánh và ablation | Cùng case set, model cố định, cấu hình nguồn/index và budget được ghi; giữ cả lỗi, dự đoán và usage; có phân tích paired/độ bất định. Không gọi B0-B3/P0-P3 là năm mô hình paper đã tái lập |
| 4 | Rà yêu cầu năm mô hình của giảng viên | Có ánh xạ paper -> implementation -> dataset -> scorer -> kết quả tái lập. B4/B5 trong protocol chưa có implementation trong CLI hiện tại |
| 5 | Kiểm tra độc lập một phần kết quả | Người thứ hai kiểm nguồn, nhãn và lỗi; nếu chưa có chuyên gia thì không kết luận hiệu quả cá nhân hóa hoặc cải thiện học tập |

Rà soát dữ liệu xác nhận các hash file thô trong manifest hiện có khớp.
Pilot cũ gồm 70 ca MultiModalQA dev với candidate-scoped retrieval và 20 ca
RAGTruth train; đó không phải benchmark end-to-end held-out. Không chạy lại
pilot Auto rồi đổi tên thành thực nghiệm chính thức.

## 4. Kế hoạch tuần cuối

- **Ngày 1:** Chốt phạm vi, sửa lỗi tái hiện được, đóng băng revision và checklist; không thêm tính năng.
- **Ngày 2:** Người 1 chốt runner/scorer/cấu hình; người 2 chốt dữ liệu/nhãn và kiểm chéo nguồn. Lưu manifest trước khi chạy test.
- **Ngày 3-4:** Chạy baseline và kiến trúc đề xuất trên cùng bộ đánh giá; giữ lỗi provider, không chọn lại ca dễ sau khi thấy kết quả.
- **Ngày 5:** Phân tích kết quả, ablation, latency/token và các trường hợp thất bại; phân biệt baseline nội bộ với paper tái lập.
- **Ngày 6:** Hoàn thiện báo cáo, biểu đồ và kịch bản demo; rà số liệu từ evidence.
- **Ngày 7:** Chỉ sửa lỗi chặn demo; sao lưu và diễn tập. Kết quả chưa có bằng chứng ghi là giới hạn.

## 5. Điều kiện chưa được tuyên bố đạt

Chưa nghiệm thu toàn bộ 55 tiêu chí live, OAuth bên ngoài, production malware
scanner và soak/load/fault test dài hạn. Chưa chứng minh kiến trúc đề xuất tốt
hơn baseline hoặc đạt SLO production. Feedback telemetry bền vững nhiều replica
và đánh giá chuyên gia cho quyết định học tập vẫn là giới hạn đã ghi trước đó.

**Kết luận:** Các luồng đã kiểm có bằng chứng để demo và báo cáo tiến độ kỹ thuật.
Chưa đủ căn cứ chốt “product 100%” hoặc “claim nghiên cứu đã được chứng minh”.
