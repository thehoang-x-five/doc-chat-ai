# Đối chiếu Multimodal-Video-RAG và TheDocAI

Ngày đọc source và kiểm tra: **01/11/2026**.

## 1. Kết luận chính

**Có thể kế thừa ý tưởng liên kết đa phương thức theo thời gian, nhưng không nên tích hợp nguyên repo.**

Điểm phù hợp với đề tài TheDocAI là đưa lời giảng, hình vẽ trên video, slide và trang PDF vào cùng một gói bằng chứng có locator. Điều đó giúp trả lời các câu như: “Giảng viên giải thích gì khi hình này xuất hiện?” hoặc “Ngay sau ví dụ này là bước nào?”.

Repo không cung cấp bằng chứng rằng các khả năng trên đã chạy đúng end-to-end ở revision được đọc. Source có các điểm nối bị thiếu hoặc không nhất quán; không dùng nhãn “production-ready” trong README để thay kết quả kiểm chứng.

Phân biệt hai hướng tham khảo:

- **DeepTutor:** capability, vòng Agent tương tác, hỏi làm rõ, mục tiêu học tập và bài học Remotion.
- **Multimodal-Video-RAG/VidQuery:** phân tích video đầu vào, tìm ảnh/slide và nối với transcript theo thời gian.

Repo này không giải quyết trực tiếp việc tạo video bài học đầu ra hay lỗi MP4 của TheDocAI.

## 2. Snapshot và thử khởi động

- Repo local: `C:/Users/THINKPAD/Documents/GitHub/Multimodal-Video-RAG`.
- Commit: `8045810`, ngày commit 03/12/2025, thông điệp `Added Reports`.
- Worktree sạch trước và sau kiểm tra; không sửa source, không reindex dữ liệu.
- Đã đọc README, ARCHITECTURE, các module Python liên quan, compose, requirements, hai script alignment/reindex và phần trình bày của hai PDF trong `Report/`.
- Đã thử `python -B app/gradio_app.py`, tắt Gradio analytics và đưa đường dẫn data/log/cache vào thư mục tạm.
- **Khởi động thất bại:** `ModuleNotFoundError: No module named 'pymilvus'`, từ import adapter Milvus. Không có UI chạy thành công để cung cấp URL.
- `requirements.txt` khai báo `qdrant-client`, nhưng chưa khai báo `pymilvus` dù orchestrator đang import Milvus.
- Host chưa có một số dependency như Qdrant client, faster-whisper và EasyOCR; không tự tải model GPU lớn hoặc cài đè môi trường đang phục vụ TheDocAI.
- Không cài full requirements, không khởi tạo Milvus/Qdrant/Ollama, không chạy model thật, không xác minh retrieval/VLM end-to-end.
- Host không tìm thấy executable ffmpeg trong PATH ở lượt kiểm này. Đây **không phải** kết luận container TheDocAI thiếu ffmpeg.

## 3. Kiến trúc ingest được triển khai trong source

```text
Video local
  -> VideoExtractor
     -> metadata: FPS, thời lượng, độ phân giải
     -> lấy mẫu frame, mặc định 1 frame/giây
     -> tách audio WAV 16 kHz
  -> SlideDetector
     -> histogram HSV giữa frame liên tiếp
     -> điểm đổi cảnh + thời lượng tối thiểu
     -> ảnh đại diện cho từng đoạn slide
  -> AudioTranscriber
     -> Whisper/faster-whisper
     -> segment/word có timestamp
     -> gom text chunk
  -> OCRProcessor
     -> OCR ảnh slide, giữ text/bbox/confidence
  -> JSON metadata/frame/slide/transcript
  -> script build index
     -> vector transcript
     -> vector ảnh frame
     -> vector slide + OCR ở nhánh Qdrant
```

### Ý nghĩa các biểu diễn

| Biểu diễn | Vai trò | Giới hạn |
|---|---|---|
| Transcript | Truy xuất điều giảng viên nói | Không chứng minh hình, màu, đường cong hoặc thao tác đang diễn ra |
| OCR slide | Tìm chữ/công thức xuất hiện trên màn hình | OCR có thể sai; không thay hiểu bố cục/hình vẽ |
| Vector ảnh frame/slide | Tìm hình bằng câu hỏi hoặc đặc trưng thị giác | Một ảnh tĩnh không mô tả đầy đủ hành động/chuyển động |
| VLM trên ảnh đã tìm | Đọc nội dung thị giác có mục tiêu | Nhận định của model vẫn cần nguồn và kiểm chứng |
| Timestamp | Nối nguồn và điều hướng | Sắp theo thời gian không tự chứng minh quan hệ nhân quả hay thứ tự giữa các bài giảng khác nhau |

Đây chủ yếu là **keyframe/image retrieval + transcript**, không phải một video encoder hiểu chuyển động liên tục. Audio được chuyển thành text; không thấy nhánh native audio embedding trong luồng đọc.

### Slide detection

`SlideDetector` dùng histogram màu HSV và cosine similarity. Cách này rẻ để đề xuất điểm đổi cảnh, nhưng không phải semantic detector: hai slide khác chữ có thể gần histogram, còn người thuyết trình/camera chuyển động có thể làm đổi histogram khi nội dung chính không đổi.

Một giờ video ở 1 FPS tạo khoảng 3.600 ảnh trước lọc. Không nên lấy cấu hình này làm mặc định production mà chưa đo chi phí, dung lượng và khả năng bỏ sót nội dung ngắn.

### PDF-to-video alignment

`align_pdf_fast.py` render trang PDF rồi so với frame bằng MSE ảnh xám. Nó dò thư mục theo tên, lấy mỗi frame thứ 30 và chọn frame giống nhất.

Các điểm không được kế thừa nguyên trạng:

- Lấy mỗi frame thứ 30 chỉ tương đương khoảng 30 giây khi dữ liệu đúng 1 FPS.
- Khớp tên file không phải xác nhận hai nguồn thuộc cùng bài học.
- Không có ngưỡng từ chối đủ chặt hoặc xác nhận quan hệ trang-frame trước khi ghi timestamp.
- Khi không có video, script gán `timestamp = page_index * 60`; đây là timestamp giả định, không được dùng làm citation đã xác minh.
- Kết quả lưu `pdf#page=...` không phải một đường dẫn ảnh thông thường cho hàm VLM mở bằng PIL.

TheDocAI nên để trạng thái **chưa căn chỉnh** thay vì tự bịa mốc thời gian.

## 4. Kiến trúc truy vấn thực tế

```text
Câu hỏi
  -> QueryEnhancer: mở rộng acronym theo bảng quy tắc
  -> LLM phân tích JSON:
     modalities / temporal / visual_analysis / cross_modal
  -> tìm text, visual, slide theo lựa chọn
  -> rerank từng modality
  -> VLM đọc một số frame/slide đầu nếu cần
  -> [nhánh sync] sắp thời gian và thử nối text-slide
  -> LLM tổng hợp
  -> trả answer + nguồn/timestamp/thumbnail
```

### Agent ở đâu?

`src/agent/graph.py` hiện là một orchestrator Python tuần tự. Không có `StateGraph` hay runtime LangGraph trong file này. Dù requirements có LangGraph và tài liệu gọi là “agentic”, luồng hiện tại không phải nhiều Agent độc lập trao đổi nhiệm vụ, cũng không có vòng Critic/replan/approval như P3.

Có một lượt LLM phân tích kế hoạch truy xuất, có thể có các lượt VLM, rồi một lượt LLM tổng hợp. Không nên chuyển từ P3 hiện tại sang luồng này để “nâng cấp multi-agent”.

### Multimodal selection

Analyzer có chủ ý thêm slide vào câu hỏi text/concept để không chỉ tìm transcript. Đây là ý tưởng phù hợp với khoảng trống neutral native discovery của TheDocAI.

Tuy nhiên, luôn thêm slide không tự đảm bảo đúng modality hoặc relevance. Cần kết hợp capability nguồn, loại câu hỏi, ngân sách và kết quả thực tế; không buộc mọi câu trả lời phải dùng đủ modality.

### Temporal và cross-modal

Ý tưởng là lấy các nguồn quanh một mốc thời gian và nối text với slide trong cùng lecture. Nhưng implementation hiện còn thiếu:

- Adapter Milvus không có `get_temporal_context` mà tool đang gọi.
- Adapter Qdrant có hàm tương tự, nhưng nhận `lecture_id`; tool đang truyền `lecture_filter`.
- Kiểm `if not timestamp` bỏ nhầm mốc hợp lệ `0.0`.
- Temporal hiện chủ yếu sắp kết quả theo timestamp, không tạo bộ truy vấn before/after/during với anchor được kiểm chứng.
- Nhánh sync tạo `temporal_order` và `cross_modal_links`, nhưng tổng hợp cuối không sử dụng riêng hai trường này.
- Nhánh streaming bỏ qua cả hai bước. Streaming ở đây chủ yếu là cập nhật giai đoạn; tổng hợp vẫn nhận toàn bộ câu trả lời từ lời gọi đồng bộ.

## 5. Các vấn đề phải biết trước khi tái sử dụng

| Mức | Phát hiện từ source/probe | Hệ quả |
|---|---|---|
| Cao | Build index mặc định ghi Qdrant; Agent query đọc Milvus | Chạy đúng hướng dẫn chưa đảm bảo tìm được index vừa tạo |
| Cao | Requirements thiếu `pymilvus`; compose mặc định chỉ dựng Qdrant | Không khởi chạy được ứng dụng hiện tại chỉ bằng thiết lập được hướng dẫn |
| Cao | Chuyển `RetrievalResult` sang dict bỏ `frame_path`, `slide_path`, các trường chuyên biệt và timestamp end | VLM không lấy được ảnh ở nhánh thông thường; thumbnail và nguồn có thể thiếu |
| Cao | Tool gọi temporal method không tồn tại ở Milvus | Cross-modal lookup không thực hiện được; lỗi có thể bị bắt rồi tiếp tục với links rỗng |
| Cao | Gom transcript lấy start của segment đang chốt chunk, không phải segment đầu | Text cũ có thể bị gắn mốc thời gian muộn, làm citation/lookup sai |
| Cao | Analyzer gặp provider exception trước khi gán `response`, rồi fallback đọc chính biến này | Phát sinh `UnboundLocalError`, không fallback an toàn |
| Vừa | Nhánh streaming bỏ temporal/link và không cập nhật history như sync | Hai chế độ trả hành vi khác nhau |
| Vừa | Text slide query vẫn gửi `embedding_type="visual"` | Trộn không gian embedding, có thể sai chiều hoặc sai retrieval |
| Vừa | Milvus insert kỳ vọng `chunk_index`, `embedding`, `frame_index`, `slide_index` mà schema không định nghĩa tương ứng | Các API insert không thống nhất với đối tượng document công khai |
| Vừa | Điểm rerank chuẩn hóa theo tập ứng viên, UI gọi là confidence | Một nguồn rất yếu vẫn có thể đạt 1,0; không phải xác suất câu trả lời đúng |
| Vừa | History lưu trong list; prompt tổng hợp không nạp nó | Có danh sách chat không đồng nghĩa follow-up đã được giải ngữ cảnh |
| Vừa | Chưa có tenant/workspace ACL, transaction/job/outbox và recovery như TheDocAI trong luồng đã đọc | Không thể đưa trực tiếp vào hệ thống nhiều người dùng |
| Vừa | Lời gọi Ollama chính không có timeout HTTP rõ; lỗi trả chuỗi rỗng | Có nguy cơ chờ lâu hoặc xử lý thất bại như nội dung bình thường |
| Minh chứng | `tests/test_queries.json` chứa chuỗi docstring trước JSON; không có test Python được collect | Chưa có bộ regression chạy được như README gợi ý |
| Minh chứng | README trỏ tới `scripts/evaluate.py`, nhưng không có file này trong snapshot | Chưa có evaluation runner tương ứng để xác minh metric nêu trong README |

Không coi mọi điểm trong bảng là lỗi bảo mật đã khai thác hoặc lỗi ở TheDocAI. Đây là các khác biệt/defect trong repo tham khảo, có mức kiểm tra khác nhau.

README ghi MIT nhưng không tìm thấy LICENSE trong file được git theo dõi. Cần xác minh thông tin giấy phép trước khi chép code; đọc và tham khảo kiến trúc không đòi hỏi phải sao chép implementation.

## 6. Đối chiếu với TheDocAI hiện tại

Đã đọc lại source các vùng ingest, native indexing, Evidence Agent, retrieval adapter và upload validation liên quan. Không suy diễn từ sơ đồ lịch sử.

| Vùng | Trạng thái source TheDocAI | Cần làm thêm nếu triển khai hướng này |
|---|---|---|
| Admission video | FE/BE chặn upload video mới; video legacy chỉ đọc, reindex cũng từ chối | Thiết kế lại policy và feature flag trước khi bật; không mở bằng cách chỉ thêm đuôi file |
| YouTube | Nguồn transcript có locator, không phải download và phân tích mọi frame | Tách capability transcript-only với frame-enabled; xem quyền sử dụng, SSRF/redirect và ngân sách |
| Media OCR cũ | Có helper lấy mẫu frame có giới hạn, OCR và lưu object key | Không coi helper tồn tại là luồng upload video đang mở hoặc scene understanding đã hoàn tất |
| Native assets | Có image/table, object key, parent chunk, locator và embedding riêng | Mở rộng keyframe/scene asset có time range và source version, không tạo kho index song song vô chủ |
| Temporal capability | Được ghi là `timestamped_text` | Cần tool temporal có anchor/direction/interval thật, không chỉ tên tool có chữ temporal |
| Evidence Agent | Temporal tool ép vector/lexical; native chọn theo intent rõ | Capability-aware retrieval và source-aware cross-modal expansion có giới hạn |
| P3 | Có các vai trò Evidence, Coordinator, Critic và LearningDecision | Dùng lại plan/budget/verification hiện có; không thay bằng orchestrator tuần tự của repo này |
| Citation/UI | Có canonical chunk và public provenance | Thumbnail + mở đúng video/time range qua route có quyền; không lộ local path hoặc ghép timestamp tự đoán |

Nguồn quan trọng:

- TheDocAI `server/app/utils/validation.py`: `ALLOWED_EXTENSIONS` và từ chối video.
- `server/app/services/documents/document_service.py`: video legacy read-only.
- `server/app/queue/tasks/ocr.py::_extract_video_frame_text`: helper có giới hạn.
- `server/app/services/documents/multimodal_index_service.py`: asset spec và temporal capability.
- `server/app/services/agents/evidence_agent.py::_select_tool`.
- `server/app/services/agentic/adapters/retrieval_tools.py`: mapping temporal sang vector/lexical.

## 7. Các phần nên kế thừa và cách làm phù hợp

### 7.1. Đồng bộ transcript-frame-slide theo interval

Đây là ưu tiên phù hợp nhất với nghiên cứu đa phương thức.

Mỗi đơn vị bằng chứng phải gắn với nguồn thật và phiên bản thật:

```text
Media source/version
  -> transcript segment [start_ms, end_ms]
  -> scene interval [start_ms, end_ms]
     -> keyframe asset/object key
     -> OCR blocks/bbox
     -> optional PDF page link có trạng thái căn chỉnh
  -> canonical parent chunk + modality + provenance
```

Ưu tiên mở rộng schema/locator/asset hiện có; chỉ thêm bảng scene/alignment khi cần biểu diễn nhiều quan hệ và vòng đời riêng. Không mặc định phải thêm Milvus hay Qdrant.

Phải giữ timestamp 0 hợp lệ, đơn vị millisecond nhất quán, offset khi cắt audio, bản gốc và source version. Chưa xác định thì lưu unknown, không gán timestamp suy đoán.

### 7.2. Lấy mẫu có chọn lọc

Kết hợp lấy mẫu thưa để bao phủ toàn video với phát hiện thay đổi nội dung và khử trùng lặp. Giữ riêng các khoảng camera/slide, hỗ trợ nội dung xuất hiện ngắn và giới hạn ảnh/thời lượng/resolution/chi phí.

Scene detector tạo candidate; quality và provenance mới quyết định asset được publish. Không OCR/embed mọi frame trước khi loại trùng. Không tăng số ảnh để che lỗi truy xuất.

### 7.3. Truy xuất hai bước và bounded VLM

1. Tìm transcript/OCR/ảnh trong các nguồn người dùng được phép và đã chọn.
2. Mở rộng một số hit sang scene cùng thời gian hoặc trang PDF đã căn chỉnh.
3. Rerank/fuse có kiểm soát, giữ provenance và chống lặp.
4. Chỉ đưa một số ảnh nguồn thật vào model vision khi câu hỏi cần đọc thị giác.
5. Critic kiểm nhận định trên đúng nguồn, không dùng mô tả VLM như một nguồn độc lập đã được chứng minh.

Không ép VLM đọc mọi frame, không thêm một lượt LLM router cho mọi câu hỏi nếu capability/rule đã đủ. Không coi text cross-encoder chấm placeholder “Frame at 10s” là rerank thị giác.

### 7.4. Temporal tools có ngữ nghĩa rõ

Có thể thiết kế tool nhận:

```text
source IDs/version + anchor evidence ID
relation = before | after | overlaps | around
bounded window + top_k + requested modality
```

Tool phải chọn đúng bài/scene, kiểm interval overlap, xử lý mốc đầu/cuối và anchor mơ hồ. Khi so nhiều video, thứ tự trong mỗi video khác với quan hệ giữa các bài; không gom tất cả rồi sort số giây chung.

### 7.5. UI nguồn có thể kiểm tra

Hiển thị thumbnail, loại nguồn, đoạn thời gian, trang PDF liên quan và hành động mở đúng vị trí. Dùng endpoint/object URL có kiểm quyền hiện tại và TTL phù hợp. Không đưa local filesystem path ra client hoặc đọc file tùy ý theo payload.

Chỉ gọi điểm là relevance/ranking nếu chưa calibration; không hiện “độ tin cậy 100%” vì đứng đầu danh sách. Giữ ID evidence để inline citation và popover cùng nguồn.

## 8. Kiến trúc mục tiêu trên TheDocAI

```text
Nguồn video được phép
  -> Admission + ACL + resource/codec limits + Job
  -> Ingestion worker
     -> media metadata/timebase
     -> ASR segment
     -> scene/keyframe + OCR
     -> alignment tùy chọn với PDF được chọn rõ
  -> Index worker
     -> canonical chunks + native assets
     -> version/capability publication an toàn
  -> Evidence Agent
     -> source/capability discovery
     -> text + native search
     -> temporal/cross-modal expansion có giới hạn
     -> VLM đọc nguồn khi cần
  -> Coordinator tổng hợp -> Critic kiểm claim/locator
  -> Atomic finalizer -> nguồn có thumbnail/time range
  -> LearningDecision khi có đủ dữ liệu người học
```

**Đây là đề xuất, chưa triển khai bởi lượt khảo sát này.** Giữ nguồn dữ liệu PostgreSQL/pgvector/MinIO và hệ thống worker của TheDocAI. Không đổi sang Milvus/Qdrant hoặc local Llama chỉ vì repo tham khảo dùng chúng.

## 9. Thứ tự triển khai đề xuất

| Bước | Phạm vi | Điều kiện đạt |
|---|---|---|
| 1. Chốt source contract và fixture | Vừa: media/source/locator, corpus thử | Có source IDs, version, timebase và gold interval; phân biệt transcript-only/native |
| 2. Ingest scene/keyframe | Vừa đến lớn: OCR/media worker, storage, job/version | Video ngắn/dài/im lặng/không audio, codec lỗi, cancel/retry; không orphan và không publish một phần sai |
| 3. Native discovery + temporal linking | Lớn: Evidence Agent, retrieval/fusion/adapter | Câu trung tính, visual, before/after/during và cross-source đúng scope, không giả timestamp |
| 4. UI và chốt citation | Vừa: API/source schema, viewer, Critic | Nhấn citation mở đúng nguồn/time range; reload, revoke quyền, URL hết hạn và Edit vẫn đúng |
| 5. Đánh giá trước bật mặc định | Riêng: dev/test split và nhãn | So text-only, frame-only và fusion cùng corpus/model/budget; giữ raw failure |

Phạm vi toàn bộ là **vừa đến lớn**, tập trung ingest/retrieval/provenance/UI. Không phải một thay đổi nhỏ ở prompt hoặc chỉ thêm ffmpeg. Có thể triển khai incrementally trong W03/W07, dùng telemetry W02 và P3 W04; chưa tự đổi trạng thái nghiệm thu.

## 10. Kiểm chứng cần có

- Ingest: FPS bất thường, file hỏng, video thiếu audio, transcript rỗng, slide chỉ một khung, cảnh xuất hiện ngắn, thay slide tương tự màu, nguồn đổi phiên bản.
- Temporal: 0 ms, cuối video, segment chạy qua hai scene, timestamp thiếu, offset khác, before/after/during, cùng mốc ở hai lecture.
- Cross-modal: hình cần thiết nhưng prompt không nói “ảnh”, slide không có OCR, OCR sai, ảnh đúng nhưng text không liên quan, PDF không căn chỉnh được, nhiều video dùng cùng slide.
- Safety: membership bị thu hồi, whitelist tài liệu, đường dẫn/object khác tenant, source injection, cancel/retry/duplicate delivery và xóa nguồn.
- Product: progress/timeout/degraded states, thumbnail/viewer/seek, reload/citation đúng ID, không làm lệch ba Chat modes hoặc atomic Edit.
- Retrieval: Recall@k/MRR hoặc nDCG theo modality và câu trung tính, cùng candidate budget; không dùng max-normalized score làm accuracy.
- Temporal: interval IoU, sai số mốc, độ đúng anchor và quan hệ thời gian trên nhãn có nguồn.
- Answer: claim support, locator accuracy, false refusal và completeness; AI judge không thay mọi nhãn chuyên gia.
- Vận hành: thời gian ingest/truy vấn, ảnh/GB mỗi giờ video, token/vision calls, CPU/GPU, queue và retry.

Không tuyên bố tốt hơn từ vài câu demo hoặc danh sách model lớn. Khóa split và config; điều chỉnh trên dev, không tune test đã công bố.

## 11. Kết quả probe trong lượt khảo sát

Đã biên dịch kiểm cú pháp **30 file Python** dưới `src/`, `app/`, `scripts/`; không tải model và không ghi bytecode vào repo.

Chạy harness ở thư mục tạm trên các class/method nguyên bản, bỏ qua import khởi tạo model/DB và dùng double có nhãn. **18 phép kiểm xác nhận quan sát**, gồm cả kiểm cú pháp và các phản ví dụ lỗi; không được gọi là “18 ca chức năng đạt”.

Các phản ví dụ chạy được bao gồm:

- Mất `frame_path`/`slide_path` ở adapter.
- Timestamp 0 bị loại.
- Text gồm segment 0–5 giây và 10–15 giây nhưng chunk ghi start=10 giây.
- Provider phân tích lỗi làm fallback phát sinh `UnboundLocalError`.
- Chuỗi `"false"` không được kiểm kiểu và vẫn truthy.
- Streaming không đi qua temporal/link và không lưu history như sync.
- Nội dung riêng của temporal/link không được đưa vào synthesis.
- Một kết quả cross-encoder được chuẩn hóa thành 0; một kết quả score gốc 0,01 có thể thành 1 ở heuristic.
- Query text slide bị gửi vào trường visual.

Kiểm AST/schema cũng xác nhận adapter temporal thiếu, schema insert lệch, backend index/query khác nhau và không có LangGraph trong orchestrator hiện tại.

`pytest --collect-only -q -p no:cacheprovider tests`: **không thu thập được test nào**, exit 5. File câu hỏi JSON không phải test runner và không parse JSON được ở trạng thái gốc.

Artifact được lưu trong thư mục `evidence/` cạnh tài liệu này:

- [Harness](evidence/probe_multimodal_video_rag_20261101.py).
- [Receipt JSON và SHA-256 source](evidence/multimodal_video_rag_probes_20261101.json).

Lệnh chạy lại:

```powershell
python -B docs/research/reference-repo-reviews/evidence/probe_multimodal_video_rag_20261101.py
```

Đường dẫn repo đang được ghim trong harness để không chạy nhầm dự án. Không có model/API call thật, benchmark hay thay đổi runtime TheDocAI trong lượt này.

## 12. Bản đồ source tham khảo

Đường dẫn tính từ `Multimodal-Video-RAG/`:

| File | Nội dung |
|---|---|
| `scripts/preprocess_videos.py` | Điều phối tách frame/audio, slide, ASR, OCR |
| `src/preprocessing/video_extractor.py` | Frame sampling và audio extraction |
| `src/preprocessing/slide_detector.py` | Histogram scene/slide candidate |
| `src/preprocessing/transcription.py` | ASR và chunk timestamp |
| `src/preprocessing/ocr_processor.py` | OCR text/bbox |
| `scripts/build_index.py` | Nhánh index Qdrant |
| `reindex_direct.py` | Nhánh reindex Milvus khác model/config |
| `align_pdf_fast.py` | Matching PDF-frame heuristic và fallback timestamp |
| `src/agent/graph.py` | Sequential query orchestration/synthesis |
| `src/agent/tools.py` | Retrieval, temporal wrapper, VLM và cross-modal wrapper |
| `src/vector_store/milvus_client.py` | Adapter active khi query |
| `src/vector_store/qdrant_client.py` | Adapter dùng bởi build script |
| `src/vector_store/schemas.py` | Public document/result schemas |
| `src/utils/reranker.py` | Rerank và chuẩn hóa score tương đối |
| `src/inference/ollama_client.py` | Provider HTTP và xử lý lỗi |
| `app/gradio_app.py` | UI nguồn/thumbnail/progress |

## Chốt hướng

**Kế thừa cách tổ chức bằng chứng theo trục thời gian; không kế thừa nguyên backend, Agent wrapper hay điểm confidence.** Giữ bốn Agent của TheDocAI, nâng Evidence Agent và ingestion để thực sự nối lời giảng với hình/slide, rồi kiểm chứng bằng corpus và locator đúng nguồn.
