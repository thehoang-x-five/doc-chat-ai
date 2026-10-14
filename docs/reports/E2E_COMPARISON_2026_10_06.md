# Kiểm thử E2E và đối sánh cục bộ - 06/10/2026

## Luồng sản phẩm

Chạy `evaluation.internet_course_e2e` trên **workspace mới** `fda6c97e-8914-4e51-b8ce-83f3614d9e3d`: 10/10 file PDF, HTML, CSV, JSON, TXT, Markdown, PNG, JPG, XLSX, DOCX được upload mới và đạt `READY_ENRICHED`; không còn job hoạt động. Chat qua API thật đạt **6/12 ca**. Sáu ca RAG thông thường vẫn không qua `quality_validation` và `faithfulness`; các ca P3 so sánh, ảnh, LLM-only, metadata tool và từ chối khi thiếu nguồn đạt gate của runner. Đây là kết quả **E2E không đạt toàn bộ**, không phải chứng nhận sản phẩm hoàn thiện.

Artifact: `server/evaluation/results/internet_course_e2e/20261006_fresh_full/summary.json` (`fresh_upload_verified=true`, `passed=false`).

## Đối sánh trên cùng ba câu dev

Runner chạy model yêu cầu `gemini-pro-agent`, `top_k=5`, seed `20261006`, cùng ba câu về số liệu Iris (văn bản), cột Iris (bảng) và logo scikit-learn (ảnh) trên workspace 10 tài liệu đã xử lý từ 05/10. Các cấu hình có cùng checksum dataset `f41bb3934aa2acba4721d7aa5ca6a2699804a2c0b79f45d94c24d275aef2b6f4`. B0 không nhận tài liệu theo định nghĩa baseline. Các lượt chạy tuần tự; cache, tải máy và provider có thể ảnh hưởng latency. P3 được chạy lại sau khi sửa phân loại timeout, nên bảng này chỉ là chẩn đoán dev, chưa phải phép đối sánh cùng bản source đã khóa.

| Cấu hình | Token-F1 | Citation-F1 | P95 trên 3 câu | Nhận xét kiểm tra nội dung |
|---|---:|---:|---:|---|
| B0 - LLM trực tiếp | 0,078 | 0,000 | 32,2 s | Biết số liệu Iris từ kiến thức nền; không xem được logo nguồn. |
| B1 - từ khóa + LLM | 0,162 | 0,356 | 122,2 s | Trả đủ số liệu Iris và tên cột; không đọc được logo. |
| B2 - vector + LLM | 0,128 | 0,467 | 49,2 s | Trả đủ số liệu Iris và tên cột; không đọc được logo. |
| B3 - Hybrid RAG hiện tại | 0,106 | 0,000 | 96,0 s | Trả đúng cột; gọi đúng logo nhưng trích nguồn văn bản thay vì ảnh; số liệu Iris được bổ sung như kiến thức AI, không dựa trên nguồn được trích. |
| P0 - Agent không Critic | 0,084 | 0,333 | 36,0 s | Từ chối hai câu Iris, trả lời logo bằng ảnh. |
| P1 - Agent có Critic | 0,180 | 0,500 | 63,7 s | Đúng cột và logo; không tìm được 150 mẫu/3 lớp. |
| P3 - Agent DAG chạy lại | 0,220 | 0,556 | 42,5 s | Đúng cột và logo; vẫn không tìm được 150 mẫu/3 lớp trên toàn kho. |

**Không suy ra P3 tốt hơn baseline:** chỉ có ba câu do nhóm tự chọn và P3 chạy trên source mới hơn sáu cấu hình còn lại. Token-F1 phạt câu trả lời dài và biến thể Việt-Anh; citation-F1 dùng nhãn nguồn và modality chặt nên B3 không được điểm khi trích văn bản cho câu hỏi về ảnh/bảng hoặc không trích tài liệu metadata đã gán nhãn. Critic báo faithfulness `1,0` cho các claim P3 được kiểm tra, nhưng không phát hiện câu trả lời **thiếu** hai dữ kiện bắt buộc; faithfulness không thay thế task completion. Chi phí trong artifact là ước tính `0`, không phải hóa đơn provider. B3 đi qua `auto-router`, các cấu hình khác qua `cloudcode`, dù model trả về cùng tên. Provenance ghi `commit_hash=working-tree`; đây chưa phải điều kiện thực nghiệm khóa.

## Chẩn đoán lỗi Agent

Lượt P3 đầu tiên đạt 0,203 Token-F1, 0,556 Citation-F1 nhưng **không dùng để kết luận**: câu Iris bị `search_semantic_evidence` timeout sau 60,8 giây, workflow lại ghi `refused` với `error_code=null`. B2 trả lời được trên cùng tài liệu. Đã sửa workflow để trường hợp truy xuất thất bại mà không có bằng chứng được ghi `failed` với mã lỗi công cụ, không còn tính là từ chối vì thiếu nguồn; 6 test hồi quy đạt. Lượt P3 mới có 3/3 câu không lỗi, song câu Iris trên toàn kho vẫn chỉ nêu 4 đặc trưng. Thử chọn riêng tài liệu Iris: lượt đầu timeout 61,0 giây, lượt chạy lại trả đủ 150 mẫu, 3 lớp và 4 đặc trưng trong 46,1 giây. Vấn đề còn lại là độ trễ truy xuất biến động và chọn nguồn trên toàn kho; bản sửa chỉ làm lỗi timeout hiển thị trung thực, **không** giải quyết hiệu năng.

Runner B3 ban đầu tạo câu trả lời nhưng lỗi `MissingGreenlet` khi dọn conversation sau `rollback`. Đã giữ `conversation_id` trước khi chạy pipeline; lượt chạy lại có 3/3 prediction hợp lệ. Test tập trung `tests/agentic/test_evaluation_metrics.py` đạt **15/15**. Lượt B3 lỗi ban đầu là artifact chẩn đoán, **không** đưa vào bảng so sánh.

Artifact: `server/evaluation/results/local_e2e_comparison_20261006/` (B0-B3, P0-P1), `server/evaluation/results/local_e2e_comparison_20261006_after_fix/20261006T105101Z/` (P3), `server/evaluation/results/local_e2e_selected_source_20261006_after_fix/20261006T104941Z/` (P3 chọn tài liệu). Bộ câu hỏi: `server/evaluation/datasets/local_smoke_ready_20261006.jsonl`. Đây là **smoke test dev cục bộ**, không phải MultiModalQA/RAGTruth, chưa có nhiều seed, nhãn chuyên gia, tập test khóa hoặc đối sánh paper chính thức. Tiếp theo cần đo retrieval timeout theo từng kênh, cải thiện chọn nguồn Iris và chạy lại toàn bộ cấu hình trên cùng source đã khóa.
