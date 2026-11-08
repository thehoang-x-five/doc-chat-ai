# Ghi chú rà soát riêng trước khi nộp

Đây là checklist biên tập/kỹ thuật, không phải phần kết quả đạt của báo cáo.
Không chuyển mục chưa đạt thành đã đạt chỉ vì đang sửa. Sau sửa cần evidence
mới, giữ nguyên receipt cũ và ghi phiên bản/lượt chạy riêng.

## Đã xác định từ source và receipt

| Mục | Hiện trạng cần giữ đúng | Việc tiếp theo |
|---|---|---|
| Video phiên bản mới | Retry v3 báo ERROR, ảnh 0/15; MP4 lịch sử không phải output renderer mới | Sửa theo nguyên nhân thực, xuất/tải/decode lại và review hình/âm |
| Comparison/kế hoạch | Receipt v3 DONE, mới hơn bản Study follow-up v2 | Không sửa ngược v2; dùng v3 với phạm vi browser/content review thực có |
| Multimodal retrieval | Native image/table hiện thực; fusion dev chưa cải thiện chung | Chọn kênh trên train/dev, khóa lại trước test mới |
| Critic | Test subset 30 response: F1 50%, FP 9/24 mẫu âm | Đánh giá false refusal và nhãn độc lập, không tune rồi gọi cùng test là mới |
| Learner | 32 ca là nhãn đặc tả development; test lịch sử không cung cấp gold action tối ưu | Expert review/learner study riêng; không tuyên bố learning gain |
| Recovery | Non-edit P3 có lease/checkpoint; initial execution trong request | Đánh giá fault/soak và ranh giới replay; không quảng bá mid-token resume |
| Auto model | Scorer trong CloudCode, fallback provider có thứ tự; prior/cost còn giới hạn | Telemetry/đánh giá trước khi nói tối ưu toàn cục |
| Security | Endpoint legacy và advisory dependency còn trong source/scan | Retire/harden có kiểm soát, quét lại và lưu receipt |
| Tài liệu nghiên cứu cũ | Gate docs trước đó báo thiếu PDF `52300082_52300065_52300038.pdf` | Không tạo PDF giả hoặc xóa manifest để che lỗi; hai DOCX mẫu vẫn giữ nguyên |

## Thông tin cần nhóm xác nhận

- Tên đề tài và người hướng dẫn theo yêu cầu; hai thành viên lấy từ mẫu chính,
  loại người có MSSV 52300038. Kiểm chính tả tên trước ký/nộp.
- Bảng phân công là kế hoạch trách nhiệm tiếp nối, không phải số liệu commit
  hoặc phần trăm đóng góp đã được xác nhận. Nhóm có thể điều chỉnh theo thực tế.
- Phần nhận xét giảng viên để trống có nhãn; không tạo chữ ký/đánh giá thay thầy.
- Không khẳng định consent/hiệu quả học tập của người tham gia từ tài khoản
  synthetic. Screenshot kiểm thử được ghi đúng nguồn/phạm vi.
- Bản biên tập V2 tích hợp toàn bộ UC/API/dữ liệu vào Chương 3/5/4 theo yêu
  cầu. Khi in cần cân nhắc số trang; không lược bỏ nội dung trong bản điện tử.

## Kiểm tra file trước bàn giao

- DOCX phải mở bằng Word, mục lục/hình/bảng cập nhật được và có số trang thật.
- Kiểm bìa, chương dài, bảng nhiều trang, sơ đồ và thiết kế dữ liệu bằng PDF render.
- Đối chiếu 54 UC, 238 thao tác API, 57 bảng/655 cột/105 FK theo snapshot; không dùng
  ERD mục tiêu telemetry như schema runtime đã triển khai.
- Không đưa API key, token hoặc dữ liệu người dùng thật vào Word, PDF và manifest.

## Bản đồ đối chiếu chuyển ra ngoài báo cáo

Phần này giữ thông tin kỹ thuật của phụ lục D cũ, không chèn vào Word/PDF V2.

| Miền | Nơi đối chiếu | Nội dung |
|---|---|---|
| Phương pháp | `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md` | RQ, baseline, phạm vi đánh giá |
| P3 | `server/app/services/agentic/`, `server/app/services/agents/` | Plan, registry, scheduler, budget, recovery/finalizer |
| Đa phương thức | `server/app/services/documents/`, `server/app/services/search/` | Canonical, asset, capability, chỉ mục và truy hồi |
| Cá nhân hóa | `server/app/services/learner/`, `docs/research/LEARNING_DECISION_PROTOCOL.md` | Observation/profile, confidence, diagnostic/ranker |
| Thực nghiệm | `docs/reports/submission/SUBMISSION_STATUS_2026_10_23.md` | Dataset, model, version và kết quả |
| Study mới | `server/evaluation/results/final_verification_campaign/20261026_remaining_tasks_live_v3.json` | Comparison/plan DONE, video ERROR |
| Regression | `server/evaluation/results/final_verification_campaign/20261026_source_cleanup_v1/` | Receipt, checksum, JUnit và log |
| Đặc tả | `docs/specifications/` | 54 UC, 238 thao tác API và schema OpenAPI |
| Cơ sở dữ liệu | `server/app/db/models.py`, `docs/uml/report/schema.json` | 57 bảng, 655 cột, 105 FK |

Lệnh xuất và kiểm báo cáo nằm ở README cùng thư mục. Benchmark chạy lại cần
thư mục kết quả mới, model/cấu hình cố định và quyền sử dụng dữ liệu phù hợp;
không ghi đè kết quả lịch sử. Sơ đồ mục tiêu ở `docs/uml/targets/` không phải
lược đồ đang được mô tả trong V2. File Word cũ đang mở được giữ nguyên, không
tự đóng; dùng file có hậu tố `BIEN_TAP_V2` để đọc bản đã chỉnh.

## Rà soát độ đầy đủ của báo cáo V2 ngày 26/10/2026

Phạm vi đối chiếu: bản DOCX/PDF V2 257 trang, bản thảo, 54 UC, manifest 58
hình, source cấu hình đầu vào/quyền Memori và toàn bộ 40 nhóm của
[kế hoạch kiểm chứng](../acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).
Plan có 644 ô kiểm. Phần này đánh giá độ đầy đủ của tài liệu, không đánh dấu
644 tiêu chí đã đạt và không coi mọi yêu cầu nghiệm thu cuối kỳ là điều kiện
bắt buộc phải hoàn tất ngay ở giữa kỳ. Không chạy AI hoặc kiểm thử sản phẩm mới.

### Các điểm cần sửa hoặc bổ sung

| Ưu tiên | Phát hiện trong V2 | Bổ sung phù hợp |
|---|---|---|
| Cao | Chưa có bảng đối chiếu riêng năm phương pháp theo phần 36 của plan. DrQA không xuất hiện trong DOCX/PDF; mục 6.5 là tám cấu hình nội bộ, còn gói G5 ở mục 7.3 chưa thể hiện riêng việc xác minh/tái lập năm phương pháp | Chương 2 có DrQA, RAG, Self-RAG, CRAG, MAIN-RAG, nguyên lý, khác biệt với đề xuất, nguồn/checkpoint cần xác minh. Chương 6–7 tách kết quả đã có, adaptation và kế hoạch reproduction; không tự tạo điểm số |
| Trung bình | Vẫn có lời hướng dẫn kiểm thử trong UC-051, PDF trang 97: `Không thử destructive last-admin trên tài khoản quản trị duy nhất của deployment.` Câu lấy từ rules của UC gốc, không phải diễn giải nghiệp vụ | Loại hướng dẫn thao tác test khỏi bản chiếu báo cáo; diễn giải invariant quản trị bằng văn phong nghiệp vụ. Giữ ghi chú an toàn ở đặc tả/plan gốc |
| Trung bình | Chương 5 chỉ có hai ảnh giao diện: Hình 5.5 quyết định học tiếp, Hình 5.6 đối chiếu nguồn. Các hình khác là sơ đồ/biểu đồ, không phải ảnh các trang ứng dụng | Bổ sung ảnh thật có dữ liệu và mô tả ngắn của kho/viewer, Chat/citation/trace, Study/quiz, bộ nhớ/notebook/approval; nhóm Dashboard/AI Config/Analytics/Settings/Admin trình bày gọn |
| Trung bình | Đã có kiến trúc multimodal nhưng thiếu bảng phạm vi đầu vào và mức hỗ trợ ở từng phương thức. Config khai báo 28 extension; báo cáo chỉ mô tả một số nhóm ở mục 4.2 và 5.3 | Bảng loại nguồn, parser, biểu diễn/chỉ mục, locator, preview và giới hạn; phân biệt extension được nhận với chất lượng đã kiểm. Ghi rõ video mới bị chặn và audio chủ yếu ASR |
| Trung bình | Mục 5.8 là kịch bản sử dụng bảy bước, chưa có một trường hợp nghiên cứu minh họa xuyên suốt bằng dữ liệu và kết quả thực tế | Một ca có câu hỏi, nguồn, bằng chứng, verdict, trạng thái hồ sơ, action/approval và kết quả lưu. Chỉ minh họa các đoạn có receipt, không gọi đó là full journey đã đạt nếu còn thiếu bước |
| Trung bình | Chương 6 đã có điểm số, cỡ mẫu, seed và phiên bản ở nhiều đoạn, nhưng chưa có bảng thiết lập thực nghiệm đủ tập trung; các metric mới chủ yếu được nêu tên | Thêm môi trường đo, embedding/reranker/top-k/model/budget từng phép đo, cách chọn/split/exclude, nguồn và quyền dùng dữ liệu, định nghĩa Recall/Hit/F1/Brier, primary/comparator, cách tính CI và đơn vị bootstrap. Phân biệt 140/30/32 đã đo với batch chính và đánh giá độc lập còn trong kế hoạch |
| Trung bình | Mục 3.1 và 3.3 mô tả quyền tổng quát; chưa thể hiện rõ một số ngoại lệ của bảng B trong plan, đặc biệt ADMIN của Memori | Bảng tài nguyên × chủ thể: Chat chung, Study/learner/Agent cá nhân, VIEWER dùng Study nhưng không sửa nguồn chung, ADMIN chỉ theo API ngoại lệ. `require_memori_access` hiện cho ADMIN còn membership truy cập entity/fact khác; không diễn giải thành chỉ chủ dữ liệu đọc được trong mọi trường hợp |
| Thấp | Mục 5.2 có sơ đồ triển khai nhưng chưa mô tả riêng backup/restore, migration, mục tiêu SLO và tải/soak | Một tiểu mục vận hành: trách nhiệm từng kho, sao lưu/khôi phục, theo dõi lỗi, chỉ tiêu đo và hạn chế. Các mốc Fast TTFT P95 5s, RAG 8s, Agent terminal 60s trong plan là mục tiêu, không phải số đã đạt |
| Thấp | Mục 7.2 là phân công giai đoạn tiếp theo, chưa có bảng mốc công việc đã thực hiện theo thời gian | Tổng hợp mốc từ báo cáo tuần 4–9 và kết quả ngày 23–26/10; để nhóm xác nhận trách nhiệm thực tế, không suy tỷ lệ đóng góp từ số file/test |

### Ma trận nội dung theo 40 nhóm kiểm chứng

`Có` nghĩa là báo cáo đã có mô tả hoặc đặc tả tương ứng, không phải chức năng
đã PASS. `Một phần` nghĩa là đã nhắc đến nhưng cần nội dung/ảnh/phép đo rõ hơn.

| Nhóm plan | Vị trí trong V2 | Độ phủ tài liệu và phần còn thiếu |
|---|---|---|
| 01. Phạm vi/môi trường | 1.4, 5.1–5.2, 6.2 | Một phần: thêm bảng môi trường thực nghiệm và phân biệt cấu hình đo với mặc định |
| 02. Tài khoản/workspace/fixture | 3.1, 3.4, 6.2, UC-008–010 | Một phần: thiếu bảng fixture/gold và principal thử gọn |
| 03. Email/OTP | 3.8.1, UC-003–004 | Có đặc tả; thiếu ảnh trạng thái và diễn giải bảo mật OTP tập trung |
| 04. Auth/session/password | 3.8.1, 5.1, UC-001–007 | Có đặc tả và sơ đồ; thiếu minh họa UI tiêu biểu |
| 05. Google OAuth | UC-005, UC-025, 5.1 | Có đặc tả; nên phân biệt đăng nhập ứng dụng và cấp quyền CloudCode |
| 06. Workspace/quyền | 3.1, 3.3, UC-008–010 | Một phần: cần bảng quyền theo tài nguyên và ngoại lệ |
| 07. Admin/Users | UC-051–052, 5.7 | Có đặc tả; còn câu hướng dẫn test và thiếu ảnh trang |
| 08. FE/trạng thái/đa thiết bị | 3.3.3, 5.3–5.7 | Một phần: chưa có tổng quan điều hướng, ảnh mobile và trạng thái lỗi/rỗng |
| 09. AI Config/Router | 4.11, 5.7, UC-023–027 | Có logic và sơ đồ; thiếu ảnh cấu hình/trạng thái |
| 10. Nhận nguồn/an toàn | 3.3.1, 4.2, 5.3, UC-011–012 | Có luồng; thêm giới hạn nguồn và mô tả phạm vi scanner theo cấu hình |
| 11. Định dạng/trích xuất | 4.2, 5.3 | Một phần: thiếu bảng 28 extension theo nhóm/mức hỗ trợ |
| 12. Extract/clean/chunk | 4.2.1–4.2.2 | Có mô tả; thêm ví dụ canonical/locator trước–sau để dễ hiểu |
| 13. Index/enrichment | 4.2.3, 4.13 | Có hai nhánh chỉ mục, capability và công bố Graph |
| 14. Kho/DocumentViewer | 5.3, UC-013–016 | Có đặc tả; thiếu ảnh kho và viewer PDF/ảnh/bảng |
| 15. Search/RAG | 2.2, 4.3, UC-041–042 | Có truy hồi/RRF; thêm cấu hình thực nghiệm và ví dụ top-k |
| 16. Ba mode Chat | 4.4 | Có bảng chính sách và sơ đồ |
| 17. Conversation/stream/Edit | 4.10, 5.4, UC-017–019 | Có giao dịch, staging, outbox và recovery |
| 18. Citation/grounding | 4.3, 4.7, 5.4, 6.4–6.5 | Có hợp đồng và kết quả; thiếu ảnh mở citation/locator và ca nội dung minh họa |
| 19. Tool/ảnh/voice | 4.4, UC-042, UC-049–050 | Có đặc tả; thiếu mô tả UI và ví dụ metadata khác citation đoạn trích |
| 20. Agent/DAG/state | 4.5–4.7, 4.10 | Có vai trò, lớp, DAG, ngân sách, trạng thái, checkpoint |
| 21. Tự chủ/phê duyệt | 4.8.3, UC-022 | Có cơ chế; thiếu ảnh và ca action được duyệt nối sang Study |
| 22. Learner/decision | 4.8, 6.6 | Có thuật toán, điều kiện dữ liệu và kết quả theo phạm vi |
| 23. Journey mô phỏng | 3.4, 5.8 | Một phần: có kịch bản, chưa có worked example nối đầy đủ dữ liệu/kết quả |
| 24. Study lifecycle | 5.5, UC-028–030 | Có quy trình và trạng thái; thêm UI cấu hình/chọn nguồn/tiến độ |
| 25. Mười sáu tác vụ | 3.8.14, 5.5, 6.8 | Có đầy đủ biến thể; chọn một số màn Học ngay tiêu biểu để minh họa |
| 26. TTS/media/export | 5.5.2, UC-034–035, 6.8 | Có pipeline và tách kết quả lịch sử/phiên bản hiện hành |
| 27. Memory/notebook/graph | 4.9, 5.6, UC-036–040 | Có quy trình; thiếu ảnh và diễn giải ngoại lệ ADMIN |
| 28. Dashboard/Analytics/feedback/notification/Settings | 5.7, UC-007, UC-043–048 | Có UC/API; chính văn còn gộp ngắn và thiếu ảnh |
| 29. Security/governance | 3.3.1, 6.9 | Một phần: thiếu bảng luồng dữ liệu tới provider, retention/deletion và các giới hạn quyền |
| 30. Recovery/migration/vận hành | 4.10, 5.2, 6.9 | Có Agent recovery; thiếu backup/restore và vận hành toàn stack |
| 31. Hiệu năng/capacity/SLO | 3.3.3, 6.5, 7.4 | Một phần: có latency smoke, chưa có bảng workload/tải/P95/soak; tách mục tiêu và kết quả |
| 32. Protocol/dataset/leakage | 1.5, 6.1–6.2, 6.9 | Có nguyên tắc; thiếu bảng dataset/config/tính toán metric đầy đủ |
| 33. MultiModalQA | 6.3 | Có kết quả 140 dev candidate-scoped; chưa phải main QA end-to-end |
| 34. RAGTruth | 6.4 | Có 30 response, confusion/F1/lỗi; thiếu bảng kế hoạch comparator và batch chính |
| 35. Cognitive Tutor/decision | 6.6 | Có replay và 32 ca; cần tách kế hoạch 40 ca mới/nhãn độc lập |
| 36. Năm paper/baseline | 2.7, 6.5, 7.3 | Thiếu bảng riêng năm phương pháp; DrQA chưa có trong báo cáo |
| 37. Ablation | 2.8, 6.5, 7.3 | Một phần: P0–P3 smoke có; thiếu ma trận bỏ Critic/replan/graph/native/locator/router/decision guard |
| 38. Scoring/thống kê | 6.3–6.6, 6.9 | Có một số chỉ số/CI và giới hạn; thiếu công thức, primary/secondary và quy tắc tổng hợp tập trung |
| 39. Review độc lập/người học | 6.6.2, 6.9, 7.3 | Có nêu chưa hoàn tất; thiếu thiết kế rubric/người chấm/bất đồng và kế hoạch đánh giá cụ thể |
| 40. Bàn giao | 5.2, 5.8, 7.3 | Có định hướng; bổ sung bảng deliverable, môi trường tái lập và mốc đóng băng |

### Kết luận rà soát

V2 có khung báo cáo giữa kỳ, định dạng theo mẫu và nội dung cốt lõi về Agent,
multimodal, quyết định học tập, UC/API/ERD. Kiểm tra manifest hiện khớp, nhưng
chưa đủ cơ sở gọi báo cáo đã hoàn chỉnh về học thuật và minh họa sản phẩm.
22 kiểm tra artifact trước đó không đánh giá được mọi lời văn, độ sâu nghiên
cứu hoặc đầy đủ theo rubric của giảng viên. Chưa có rubric chấm giữa kỳ riêng
để đưa ra kết luận đạt chính thức.

Ưu tiên chỉnh: câu UC-051; bảng năm phương pháp; phương pháp thực nghiệm;
ma trận đầu vào; ảnh giao diện và ca minh họa tích hợp. Những phần vận hành,
review độc lập và timeline bổ sung theo phạm vi giữa kỳ. Không chép 644 checkbox
vào báo cáo và không biến kế hoạch/chức năng có source thành kết quả đã nghiệm thu.
Lượt này bổ sung ghi chú rà soát; chưa thay thế nội dung DOCX/PDF V2.

## Bổ sung sau rà soát ngày 27/10/2026 — bản V3

Phần kết luận V2 phía trên là lịch sử lượt rà soát. V3 được xuất riêng, giữ
phần đầu người dùng đã sửa trong V2; không ghi đè V2 hoặc hai mẫu gốc.

| Nhóm thiếu trong V2 | Bổ sung vào V3 |
|---|---|
| Năm phương pháp nghiên cứu | Mục 2.7.1 có DrQA/RAG/Self-RAG/CRAG/MAIN-RAG; G5a tách việc tái lập bài gốc với adaptation nội bộ |
| Quyền và định dạng nguồn | Mục 3.3.1 có bảng tài nguyên, ngoại lệ ADMIN Memori; 4.2.1 có 28 phần mở rộng, 50 MiB và trạng thái scanner |
| Minh họa sản phẩm | Chương 5 có chín ảnh: kho, Chat/citation, quyết định, so sánh nguồn, quiz, flashcards, notebook, AI Config, Analytics |
| Kịch bản tích hợp | Mục 5.8.1 dùng kết quả đã lưu cho quyết định chẩn đoán 5 phút khi hồ sơ thiếu độ tin cậy; không giả lập một hành trình người học hoàn chỉnh |
| Phương pháp đo | Mục 6.2.1–6.2.3 ghi môi trường/config, công thức, đơn vị thống kê và đối sánh; tách kế hoạch 300/300/40/30 với kết quả đã đo |
| Vận hành/hiệu năng | Mục 5.2.1–5.2.2 và 6.7.1 có sao lưu, migration, dữ liệu tới provider, nhóm kiểm chứng, mục tiêu P95 và workload dự kiến |
| Ablation/review/bàn giao | Mục 7.3.1–7.3.2 có ma trận bỏ thành phần, rubric chấm độc lập, điều kiện nghiên cứu người học và gói bàn giao |
| Văn phong UC-051 | Thay lời hướng dẫn destructive last-admin bằng quy tắc duy trì ít nhất một quản trị viên đang hoạt động |

Ảnh kho và AI Config được ghi là trạng thái rỗng/chưa cấu hình; notebook,
learner và Analytics dùng hồ sơ mô phỏng. Không coi ảnh, bộ kiểm tra tài liệu
hoặc receipt cũ là bằng chứng chạy AI mới hay hiệu quả học tập. Các khoảng trống
về review độc lập, full-corpus QA, tải dài hạn và video hiện hành vẫn cần công
việc thực tế; bổ sung phương pháp vào báo cáo không đồng nghĩa các mục đó đạt.

Những màn hình chưa có minh họa riêng gồm trang quản trị, OTP, viewer bảng/PDF
và phê duyệt sau quyết định dài hạn. Chúng đã có UC/API/mô tả tương ứng;
không dựng ảnh kết quả giả để lấp chỗ trống. Rubric chính thức giữa kỳ và phân
công thực tế vẫn cần nhóm xác nhận trước nộp.

Phần đầu V2 do người dùng biên tập có ngày ký 21/11/2026 và tên mục cam đoan
đã thay đổi. V3 giữ đúng phần này, không tự sửa ngày hoặc chèn lại tiêu đề cũ;
nhóm xác nhận ngày ký thực tế trước khi nộp.

Lượt xuất V3 đầu phát hiện một trang trắng sau danh mục hình. Công cụ chuyển
ngắt trang rời trước tiêu đề phần đầu thành thuộc tính ngắt trang trên tiêu đề,
tránh đoạn ngắt tự trôi sang trang trống khi danh mục dài thêm. Nội dung, ảnh
và bản V2 không thay đổi; kiểm PDF được chạy lại sau xuất.
Word còn giữ đoạn rỗng đóng trường ở cuối mỗi danh mục; đoạn này được thu về
1 pt sau cập nhật trường để không tự chiếm một trang trắng. Cỡ chữ nội dung,
tiêu đề và các dòng mục lục không thay đổi.
Khoảng sau dòng cuối danh mục được bỏ, dòng cuối được giữ cùng đoạn đóng
trường. PDF cuối không còn trang chỉ chứa số trang; tổng số trang vẫn 277.

Kết quả kiểm V3: 25/25 kiểm tra báo cáo và 47/47 kiểm tra sơ đồ/API/công cụ
tài liệu đạt (72/72 chạy chung). Có 192 bảng, 65 hình nội dung/chín ảnh giao
diện, cùng phần đầu giữ từ V2. Đã kiểm font/kích thước thực trong PDF, lỗi
trường, trang trống, giới hạn vùng in, mọi thuộc tính và FK; xem thêm các trang
phương pháp, công thức, quiz và Analytics. Chưa có chấm học thuật độc lập hoặc
xác nhận đầy đủ mọi tiêu chí của giảng viên; không dùng số kiểm tra artifact
để thay nghiệm thu sản phẩm hoặc kết quả nghiên cứu.

## Mở rộng cơ chế hoạt động ngày 27/10/2026 — bản V4

Theo yêu cầu bổ sung, V4 mở rộng nội dung từ source và
`docs/uml/06_chat_full_flow.puml`, không chỉ chép tên công nghệ vào danh sách:

| Mục mới | Phạm vi |
|---|---|
| 4.2.4–4.2.6 | Multipart/presigned/URL, admission/checksum/Job; PDF digital/scan/mixed, Docling/OCR/ASR; Neo4j, publication fence và Chunk ID |
| 4.3.1–4.3.5 | Ba lớp router, scope, vector/FTS/graph/native/temporal, RRF và ví dụ số, pool hai tầng, top-k/rerank, chuẩn hóa và fallback |
| 4.3.6 | Đủ chín pattern và hành vi processor thực: lựa chọn/rút gọn hoặc cờ/metadata; không mô tả tất cả như pipeline LLM độc lập |
| 4.3.7 | Phân biệt điểm nguồn, composite confidence, kiểm chất lượng Standard RAG, Critic P3 và confidence người học |
| 4.9.1–4.9.5 | Các lớp ngữ cảnh; pending/approve/enrich; cosine + lexical + decay/boost; graph bộ nhớ khác graph học liệu; notebook, invalidation và mode policy |

Bốn sơ đồ mới ở `figure_sources/` minh họa ranking, pattern, ghi fact và recall Memori.
Mọi số ngưỡng/top-k/timeout được ghi theo caller và cấu hình mặc định, không
khẳng định mọi deployment đang dùng cùng giá trị. Điểm RRF/relevance và
sigmoid cross-encoder không được diễn giải như xác suất claim đúng. Một số
pattern hiện chỉ xuất metadata/cờ; việc bổ sung mô tả không tạo thêm chức năng.

Lượt này không cập nhật các kết quả nghiệm thu hoặc suy ra thành công media
mới. Source và AGENTS có thay đổi của công việc khác ngày 27/10; các kết quả
lịch sử trong Chương 6 vẫn giữ mốc và phạm vi riêng. V4 xuất tên mới, giữ V3
làm nguồn phần đầu và không ghi đè V2/V3. Lưu ý date/người ký vẫn như ghi chú V3.

Kiểm thêm bộ đặc tả API độc lập: 15/16 đạt, một kiểm tra manifest báo input
source đã thay đổi sau mốc sinh 26/10. Các file khác checksum gồm token_usage,
study_visual_service, study_lesson_slide, api/v1/study, pattern legacy semantic,
embedding_service, RAG factory và tokenizer_cache. Chưa tái sinh bộ Word API/UC
riêng trong lượt mở rộng báo cáo này và không sửa manifest để che drift. Các
kiểm tra route/độ phủ vẫn đạt theo snapshot; điều đó không xác nhận mọi mô tả
API/UC phản ánh đầy đủ thay đổi hành vi ngày 27/10. Kiểm tra báo cáo V4 được
ghi riêng, không gộp kiểm tra manifest API lỗi vào số đạt.

Lần kiểm PDF đầu cho thấy hình Memori gom cả ghi và đọc bị nhỏ, nên tách hai
hình theo vòng đời, đồng thời gọn sơ đồ pattern; chi tiết bước vẫn giữ trong
chính văn và bảng. Trong lúc xuất Word, ba tài liệu nghiệm thu được cập nhật
bổ sung. Kiểm checksum đã bắt được drift; đã đọc phần bổ sung và tái sinh báo
cáo từ các đầu vào mới, không sửa checksum để coi artifact cũ là hiện hành.

Lần kiểm tiếp bắt thêm một cập nhật của Study follow-up (full backend offline
và retry video mới). Đã đọc và tái sinh lần cuối; không nhập số liệu 27/10 vào
các bảng thực nghiệm lịch sử 23–26/10. Bản cuối có 301 trang, 199 bảng, 69 hình
nội dung; 28/28 kiểm tra báo cáo đạt, checksum đầu vào và Word/PDF khớp. Bộ sơ
đồ 18/18 và maintenance 13/13 đạt, Ruff đạt. Bộ API riêng vẫn còn một kiểm
manifest drift như nêu trên; không mô tả tất cả gate tài liệu đều đạt.

Đã xem PDF các hình Memori sau tách, sơ đồ pattern/ranking và phần giải thích
RRF/top-k. Danh sách mục/trang V4 được cập nhật trong README của thư mục.
Các file Word/PDF V2/V3 và hai mẫu gốc được giữ nguyên.

### Trạng thái kiểm bàn giao V4

Sau lượt 28/28 đạt, campaign và Study follow-up tiếp tục được sửa, nên lần
`--check` cuối bắt lại input drift. Chạy lại đủ bộ: **27/28 đạt, một lỗi
manifest verification**; nội dung, template, nguồn hình, PDF và đối chiếu ORM
vẫn đạt. Giữ nguyên manifest đã sinh và không chỉnh hash để coi bản xuất là
đã đọc những thay đổi về sau. V4 bàn giao theo snapshot được ghi, không có
cam kết khớp mọi cập nhật mới trong hai tài liệu đang được biên tập đồng thời.
Con số 28/28 phía trên mô tả lượt kiểm trước drift, không phải gate hiện tại.

## Đối chiếu source và chỉnh báo cáo V5 ngày 27/10/2026

Lượt rà tiếp trước khi sửa ghi nhận 26/28 kiểm báo cáo đạt: một lỗi input drift
và một lỗi checksum ảnh report_14_media. Bản V4 không được chỉnh checksum để
che các thay đổi đó; manifest cũ được giữ tại report_manifest_v4.json.

V5 sửa các nội dung đã đối chiếu trực tiếp với mã thực thi:

- Mục 4.3 phân biệt khả năng đa phương thức của hệ thống với kênh thực sự
  được Evidence Agent chọn. Nhánh semantic mặc định chỉ dùng vector/lexical;
  không khẳng định Agent tự khám phá ảnh/bảng ở mọi câu hỏi trung tính.
- Hình tổng quan retrieval trong báo cáo dùng bản chiếu riêng tại
  figure_sources/retrieval_overview.puml. Vector, lexical và truy vấn asset
  nối tiếp trên cùng session; Graph có kết nối riêng. Hình ranking cũng sửa
  tương ứng, không tái dùng ảnh có phát biểu P3 neutral discovery chưa đúng.
- Mục 4.11 bổ sung ngoại lệ một lần Auto cho Study văn bản khi model thủ công
  hết quota/rate-limit hoặc không còn được hỗ trợ. Không áp ngoại lệ đó cho
  Chat thủ công hoặc mô hình ảnh thủ công.
- Bảng phiên bản Chương 5 và mục 5.5 cập nhật storyboard v10, label_ids do
  server sở hữu, năm shot/5.000 token và một correction chỉ cho shot sai/thiếu.
- Chương 6 giữ số liệu lịch sử, bổ sung riêng receipt 27/10: 1.761 đạt, hai skip;
  video mới/retry vẫn ERROR, chưa có MP4 mới. Đây không phải lượt test AI mới.

Nguồn có câu mô tả rộng hơn thực thi ở AGENTS.md và một số sơ đồ tổng chưa
được sửa trong lượt chỉ chỉnh báo cáo này. Khi khác nhau, nội dung V5 theo
evidence_agent.py, adapter retrieval và dịch vụ Study, không lấy mô tả cũ làm
bằng chứng tính năng. Mười PUML canonical vẫn cần lượt chỉnh riêng như kết
quả review đã nêu; V5 không phải tuyên bố các sơ đồ đó đều chính xác.

V5 giữ phần đầu từ V4 và xuất file mới, không ghi đè Word/PDF V4. Bộ kiểm báo
cáo bổ sung assertion về phạm vi kênh, phiên bản storyboard trong source,
nguồn sơ đồ, fallback và receipt 27/10. Kết quả xuất/kiểm được ghi sau khi chạy.

Lượt kiểm V5 đầu có 27/28 đạt. Kiểm bảo toàn ảnh phần đầu lấy mọi image
relationship trong gói V4, gồm 69 ảnh thân bài không còn được tham chiếu sau
khi cắt phần đầu. Do V5 thay hình retrieval sai nội dung nên một ảnh thân bài
cũ không còn tồn tại trong bản mới; đây không phải mất ảnh phần đầu. Đối chiếu
đúng các blip trước Chương 1 cho kết quả 6/6 ảnh giữ nguyên hash và số lần xuất
hiện. Bộ kiểm được sửa để so các ảnh thực sự được tham chiếu ở phần đầu,
không yêu cầu bảo tồn cả media thân bài đã thay thế; kiểm văn bản phần đầu
và checksum file V4 vẫn giữ nguyên.

### Kết quả kiểm V5 sau sửa

- 28/28 kiểm báo cáo đạt sau khi sửa phép so ảnh; 18/18 kiểm sơ đồ đạt.
  Ruff của build_midterm_report.py và test_midterm_report.py đạt.
- V5 có 302 trang, 199 bảng, 69 hình nội dung cộng sáu hình phần đầu. Hash
  Word/PDF và 208 đầu vào khớp manifest; V4 Word/PDF vẫn giữ nguyên hash.
- Các đoạn sửa đã có trong PDF: phạm vi Agent ở trang 120, hình Standard
  RAG ở trang 122, ngoại lệ Study ở trang 159, storyboard ở trang 243 và hồi
  quy 27/10 ở trang 288. Đây là thứ tự trang PDF, không phải số trang in.
- Kiểm PDF không có lỗi field, text ngoài trang hoặc trang chỉ chứa số trang;
  font chính thực tế Times New Roman 13, tiêu đề 14/16 theo mẫu. Đã xem trực
  tiếp trang phạm vi Agent, hình retrieval và storyboard sau xuất.

Các kết quả trên không xác nhận mười PUML canonical đã được sửa, không xóa
drift của bộ đặc tả API/UC độc lập và không tạo thêm kết quả AI/benchmark.

## Rà soát V6 ngày 02/11/2026

V5 và nội dung ba mode là snapshot cũ. V6 sửa policy Chat, source selection,
Memori, learner, UI và bốn sơ đồ riêng; cập nhật cache/router/storyboard theo
source. Bản cũ được giữ, không sửa số liệu hoặc đổi lỗi lịch sử thành đạt.

- V6: 305 trang, 199 bảng, 70 hình nội dung và sáu hình phần đầu.
- 29 test báo cáo và tổng 84 test tài liệu đạt; hash đầu vào ổn định. Kiểm Word,
  PDF, API/UC và 71 diagram không báo drift. V5 Word/PDF giữ nguyên hash.
- Plan 1.3 giữ 644 mã nhưng thay contract các tiêu chí Chat liên quan;
  CHAT-08/MEM-16 bỏ dấu đạt cũ. Campaign 210 PASS trước đây không phải tổng mới.
- Receipt chính: `server/evaluation/results/unified_chat_20261102/docs_followup_v2/`.
  Wrapper lượt v1 đã lưu kết quả kiểm nhưng lỗi in Unicode ra terminal Windows;
  sửa wrapper rồi chạy lại v2, không sửa sản phẩm để khớp harness.
- Audit toàn docs còn PDF mẫu gốc thiếu từ trước; không dùng kết quả 84 test
  để nói gate toàn docs đã xanh hoặc mọi dòng tài liệu đều được nghiệm thu.
