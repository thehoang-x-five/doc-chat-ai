# Báo cáo kiểm thử tự động luồng Chat

Ngày chạy ban đầu: 2026-08-25  
Ngày sửa và chạy xác nhận gần nhất: 2026-09-14
Phạm vi: Chat contract, ba Chat Mode, Full RAG, Graph retrieval, quality,
dependency runtime, Docker health và frontend production bundle.

## 1. Kết luận

- Backend deterministic runtime/regression latest run: **325/325 pass**; còn một warning deprecation từ FAISS/NumPy.
- Credential/CloudCode concurrency regression: **9/9 pass**.
- Static cross-frontend/backend Chat contract: **17/17 pass**.
- Static và backend latest run: **342 pass, 0 fail**.
- Frontend: production build ngày 2026-09-13 pass với **3.930 module**, ESLint sạch và `npm audit --omit=dev --audit-level=high` báo **0 vulnerability**.
- Full RAG E2E phát câu trả lời thật, có `DONE`, không có SSE `ERROR`, không còn
  trường hợp test pass với nội dung `[System Error: ...]`.
- Các lần đo lịch sử của cold Full RAG đạt **48,65–60,39 giây**; lượt hardening
  hiện tại có thời gian suite **227,82 giây** do tải model/fixture và không được dùng
  như một phép đo latency tương đương. Cần benchmark warm/cold tách biệt.
- Frontend production build pass; chunk JavaScript lớn nhất là **428,15 kB**,
  không còn chunk JavaScript vượt 500 kB.
- Backend, frontend, năm Celery worker, PostgreSQL, Redis cache, Redis broker,
  Neo4j và MinIO đều healthy sau khi các ingestion job dài hoàn tất.
- Dependency runtime đã dùng RAGAS collections, DeepEval thật và Pydantic V2;
  image không còn package `google.generativeai` cũ hoặc Ollama.
- Kiến trúc Multi-Agent trong tài liệu vẫn là kiến trúc đích. Runtime hiện tại là
  pipeline Chat + deterministic tool router; chưa tuyên bố đã có
  `execution_mode=fast|rag|multi_agent`, Agent state hoặc bounded re-plan.

Kết luận kỹ thuật: ba vấn đề P1–P3 trong báo cáo cũ đã được xử lý ở cấp kiến
trúc và deployment. Tuy nhiên cold-run vẫn chưa phải latency lý tưởng cho tương tác;
đây là giới hạn hiệu năng cần tiếp tục đo bằng warm-run/SLO riêng biệt, không
được che bằng cách tăng timeout.

## 2. Kết quả xác nhận

### Runtime verification 2026-09-14

- Document preprocessing: **81/81 pass**.
- Graph processing và hybrid graph retrieval: **15/15 pass**.
- Contract hồi quy riêng cho 8 mục audit ngày 2026-09-14: **7/7 pass**.
- Study quality, product security và tool contracts: **92/92 pass** khi chạy với
  PostgreSQL `thedocai` và Redis cache Docker trên port `6380`.
- Full RAG document query dùng provider thật: **1/1 pass**, có phản hồi hoàn chỉnh;
  tổng thời gian **224,18 giây**. Tính đúng đã đạt nhưng latency cold-run này chưa
  đạt SLO tương tác và vẫn phải được tối ưu riêng.
- Frontend ESLint sạch cho `Analytics`, `ArtifactViewer` và toàn bộ các file sửa;
  production build pass với **3.930 module**.
- Toàn bộ 12 container hiện `healthy` sau khi các worker hoàn tất khởi động.
- Lần chạy contract đầu trên Windows lỗi do `TEST_DATABASE_URL` trỏ tới database
  `ragdb` không tồn tại, Redis port `6379` và comment UTF-8 trong `.env`; chạy lại
  với đúng hạ tầng Docker đã pass. Đây là lỗi cấu hình test, không được tính thành
  lỗi nghiệp vụ.

| Nhóm | Kết quả | Ghi chú |
|---|---:|---|
| Static Chat contract | 17/17 pass | Chạy từ repo root để đọc cả FE và BE. |
| Backend runtime | 325/325 pass | Lần deterministic regression gần nhất ngày 2026-09-13. |
| Live-provider smoke 2026-09-08 | 2 fail | Hai test lịch sử bị upstream CloudCode trả `429 RESOURCE_EXHAUSTED`; không tính vào deterministic suite 2026-09-13. |
| Credential/CloudCode hardening | 9/9 pass | Key rotation, credential quarantine, interprocess usage/token/quota và delete race. |
| Full RAG E2E riêng | 1/1 pass | Sinh token thật sau khi sửa parser account; suite cô lập 5 test mất 227,82 giây gồm model/fixture startup. |
| Focused RAG/Graph/quality | 41/41 pass | Orchestration, streaming, quality, Graph timeout và graph status. |
| Frontend lint/build/audit | Pass | Build 2026-09-13 có 3.930 module; ESLint sạch và production audit có 0 vulnerability. |
| Docker runtime | Healthy | 12 service/container; 5 worker phản hồi ping và bind đúng queue. |

### Runtime verification 2026-09-13

- Static Chat contract: `17/17` pass trong `2,63 giây`.
- Toàn bộ backend `tests/`: `325/325` pass trong `174,82 giây` sau khi backend nhận cấu hình hiện hành.
- Frontend production build pass, Vite transform `3.930` module; ESLint pass và production dependency audit có `0` vulnerability.
- HTTP smoke test: frontend trả `200`; backend `/api/v1/health` trả `200` và `status=healthy`.
- PostgreSQL có `15` tài liệu `READY_ENRICHED`, `1` tài liệu `INDEXING`; `1.843` chunks từ `15` tài liệu đã index, toàn bộ có embedding, `409` chunks có timestamp.
- Một MP4 dài `324,523 giây` tạo `20` đoạn transcript có timestamp và hoàn thành local ASR trong `393,11 giây` trên CPU.
- Một PDF số hóa `29` trang tạo `32.046` ký tự và `339` blocks; Docling conversion mất `1.047,28 giây` trên CPU.
- Lần chạy đầu có một test Whisper fail vì container cũ còn giữ `WHISPER_LANGUAGE=vi`. Compose và `server/.env` đã là `auto`; sau khi tái tạo backend, test riêng và toàn suite đều pass. Không sửa test để che sai lệch cấu hình.
- OCR worker từng chuyển `unhealthy` khi health check hết hạn trong lúc worker concurrency 1 chạy Docling/ASR dài; worker vẫn xử lý job và trở lại `healthy` sau khi hoàn tất. Cần tách liveness khỏi workload responsiveness trước batch benchmark.

Các số liệu trên là **kiểm thử phần mềm và tiền kiểm ingestion**, không phải kết quả scientific baseline `B3`; chưa được dùng để kết luận các research claim `RQ1-RQ3`.

### Hardening verification 2026-09-08

- Chat stream buffers user-visible output until output safety and durable assistant/citation save complete.
- Edit/reprocess uses a staged assistant row, then atomically publishes or discards it.
- Tool execution follows one workspace policy and one validated tool contract; natural study commands
  share that same route.
- OAuth state is TTL-backed in Redis. Provider credentials use AES-GCM `enc:v3` with a key identifier,
  a dedicated active key and an explicit retired-key migration ring independent from JWT rotation.
- CloudCode account writes use a shared interprocess lock, unique temporary files and field-scoped
  read-modify-write updates. Token, quota and usage writes cannot overwrite unrelated newer state;
  process-local account views refresh from the shared durable directory.
- An unreadable historical API key is quarantined as invalid instead of failing `/api/v1/models`;
  authenticated runtime smoke verification returned HTTP 200 with 18 catalog models, 10 available.
- CloudCode parser regressions (`hashlib` import and obsolete encryption-prefix symbol) were found by
  the E2E run and fixed; encrypted accounts reload successfully.
- Memory extraction runs only for durable user facts on a dedicated `memori` queue. Trigger-message
  hashes and a PostgreSQL advisory lock suppress duplicate LLM extraction on retry/concurrent enqueue.
- Auto routing persists the provider-selected runtime model instead of the literal `auto` request value.
- Knowledge-graph contradiction checks skip complementary multi-value relations and invalidate edges
  only inside the owning Memori entity; runtime LLM responses are no longer written to debug text files.
- Redis cache eviction is isolated from the durable Celery broker/result store.

## 3. P1 – Full RAG latency và tính đúng của stream

### Đã sửa

- Multi-RAG giữ vai trò bắt buộc nhưng chuyển sang **evidence-first plan**:
  router chọn pattern/strategy mà không gọi LLM trung gian ở normal path.
- Retrieval chạy một lần qua HybridRetriever; evidence được orchestration,
  rerank và pack context trước khi gọi model cuối.
- Final generation stream trực tiếp qua `AIProviderManager`; Chat không gọi lại
  legacy `RAGService.query_stream()`, nên không retrieve/generate lần hai.
- Legacy RAGAnything và pattern facade được lazy-init, chỉ tải khi API legacy gọi.
- Reranker đổi sang model đa ngôn ngữ nhẹ hơn, giới hạn 8 candidate, lấy top 5,
  chạy ngoài event loop và fallback về thứ tự RRF nếu timeout/lỗi.
- Memory/Memori/Graph vẫn chạy song song. Import nặng được đưa sang thread để
  timeout không khóa FastAPI event loop.
- Corrective loop dùng evidence đã có để revision; không chạy một retrieval
  pipeline thứ hai.
- Thêm stage timing cho memory, orchestration, retrieve, rerank, generation và
  post-quality.

### Lỗi streaming phát hiện và sửa

- `CloudCodeProviderManager` từng gọi nhầm `_convert_messages_to_gemini` và
  `_extract_content` trên manager thay vì client.
- Endpoint có thể trả HTTP 200 nhưng token parser lỗi, sau đó chuỗi lỗi lại bị
  xem như câu trả lời thành công.
- Hai helper đã được gọi đúng qua client. Khi mọi attempt thất bại, provider nay
  `raise ProviderException`; không còn yield `[ERROR: ...]` như token thường.
- E2E bắt buộc không có `StreamEventType.ERROR`, answer tối thiểu 40 ký tự và
  không chứa `[System Error:`/`[ERROR:`.

### Giới hạn còn đo được

- Pytest tạo process lạnh nên phải load embedding/reranker và import stack quality.
- CloudCode Auto có thể xoay account khi gặp 429; thời gian generation vì thế
  biến động giữa các lượt.
- Production đã prewarm embedding, reranker và workspace Graph. Cần theo dõi p50,
  p95 theo warm/cache-hit thực tế trước khi đặt SLO cuối cùng.

## 4. P2 – Dependency và runtime warnings

### Đã sửa

- RAGAS 0.4.3 dùng `ragas.metrics.collections`; adapter LLM gọi provider router
  của ứng dụng, adapter embedding dùng model cache chung.
- DeepEval 3.8.9 được cài thật; không còn chỉ dùng heuristic vì thiếu package.
- `ascii_colors` nâng lên 0.12.3; `instructor` 1.16.0.
- Pydantic 2.11.7, pydantic-settings 2.10.1 và python-dotenv 1.1.1 đồng bộ với
  DeepEval/RAGAS hiện tại.
- UTC helper dùng timezone-aware datetime và vẫn tương thích Python 3.10.
- Runtime check: `google.generativeai=False`, `google.genai=True`, `ollama=False`.
- `server/requirements.txt` vẫn được giữ frozen; dependency bổ sung nằm trong
  `server/requirements-extra.txt` theo quy ước repository.

### Cảnh báo còn lại

- FAISS phát một DeprecationWarning từ nội bộ thư viện về namespace NumPy private.
  Đây không phải lỗi ứng dụng và không làm fail test; cần xử lý bằng nâng FAISS
  trong một đợt dependency riêng thay vì suppress toàn cục.

## 5. P3 – Frontend bundle và Neo4j isolation

### Frontend bundle

Vite tách các nhóm vendor: React/router, state, Radix UI, Markdown, document
viewer, charts, motion, syntax, math, icons, forms và date utilities.

Các chunk lớn nhất trong build xác nhận:

| Chunk | Kích thước | Gzip |
|---|---:|---:|
| `vendor-misc` | 418,48 kB | 138,53 kB |
| `vendor-charts` | 331,91 kB | 83,44 kB |
| `index` | 262,55 kB | 81,98 kB |
| `vendor-math` | 258,25 kB | 77,50 kB |
| `Transformations` | 164,54 kB | 41,13 kB |
| `Chat` | 91,60 kB | 25,27 kB |

### Neo4j isolation

- Neo4j Community dùng một physical database, phù hợp giới hạn edition.
- Mỗi workspace có namespace ổn định `ws_<uuid_hex>` và mọi graph query phải
  mang workspace scope.
- Graph retrieval có ACL prefilter/postfilter, mapping chunk thật và không lưu
  synthetic chunk UUID vào bảng citation.
- Test Graph timeout, workspace status và graph/vector merge đều pass.

Đây là **logical tenant isolation**, không được mô tả sai thành physical
database-per-workspace. Nếu yêu cầu compliance bắt buộc physical isolation thì
cần Neo4j Enterprise hoặc tách instance theo tenant.

## 6. Ma trận kiểm thử công cụ Chat

Quy ước phạm vi:

- **DB/API thật**: chạy với FastAPI contract và PostgreSQL Docker thật; transaction test được rollback.
- **Executor contract**: chạy trọn `process_question()` nhưng mock bước enqueue để không tạo hàng loạt
  tác vụ học tập và không tiêu tốn quota model.
- Tool metadata chỉ đọc số liệu không gắn citation `[n]` giả. Nó trả `database_provenance`;
  hai tool đọc nội dung mới trả chunk citation thật.

### 6.1. Công cụ kho học liệu

| # | Prompt | Tool/kết quả mong đợi | Kết quả |
|---:|---|---|---|
| 1 | `Trong kho có bao nhiêu tài liệu?` | `count_documents`; đếm tài liệu active từ DB | Pass, DB/API thật |
| 2 | `Liệt kê 10 tài liệu trong kho.` | `list_documents(limit=10)`; trả tên, loại, trạng thái và báo tổng số | Pass, DB/API thật |
| 3 | `Tìm tài liệu "hoc ml" trong kho.` | `search_documents`; tìm không dấu vẫn khớp `học ml` | Pass, DB/API thật |
| 4 | `Thông tin chi tiết tài liệu "hoc ml".` | `get_document_info`; trả đúng metadata tài liệu | Pass, DB/API thật |
| 5 | `Liệt kê tài liệu mới nhất trong kho.` | `get_recent_documents`; sắp theo thời gian mới nhất | Pass, DB/API thật |
| 6 | `Thống kê tài liệu trong workspace.` | `get_document_stats`; tổng tài liệu/chunk/dung lượng/trạng thái | Pass, DB/API thật |
| 7 | `Mở tài liệu "hoc ml".` | `get_document_chunks`; đưa context vào RAG và citation theo chunk/trang thật | Pass, DB/API thật |
| 8 | `Tìm trong tài liệu đoạn nói về tiền xử lý dữ liệu.` | `search_document_content`; đưa các đoạn khớp vào RAG, giữ provenance | Pass, DB/API thật |

### 6.2. Công cụ tạo nội dung học tập

| # | Prompt | `artifact_type`/kết quả | Kết quả |
|---:|---|---|---|
| 1 | `Tóm tắt học liệu đang chọn.` | `summary`; enqueue tác vụ bền vững | Pass, executor contract |
| 2 | `Tạo sổ tay học tập.` | `study_guide` | Pass, executor contract |
| 3 | `Tạo bảng khái niệm chính.` | `key_concepts` | Pass, executor contract |
| 4 | `Tạo FAQ từ tài liệu.` | `faq` | Pass, executor contract |
| 5 | `Tạo quiz 10 câu.` | `quiz`, `count=10` | Pass, executor contract |
| 6 | `Tạo 15 flashcards.` | `flashcards`, `count=15` | Pass, executor contract |
| 7 | `So sánh tài liệu đang chọn.` | `compare_sources` | Pass, executor contract |
| 8 | `Tạo sơ đồ tư duy.` | `mind_map` | Pass, executor contract |
| 9 | `Tạo podcast học tập.` | `audio_script` | Pass, executor contract |
| 10 | `Tạo đề thi thử.` | `mock_exam` | Pass, executor contract |
| 11 | `Tạo kế hoạch học tập.` | `study_plan` | Pass, executor contract |
| 12 | `Tạo bản đọc và chú thích.` | `annotated_reading` | Pass, executor contract |
| 13 | `Tạo bảng vẽ học tập.` | `canvas_board` | Pass, executor contract |
| 14 | `Tạo case study.` | `case_study` | Pass, executor contract |
| 15 | `Tạo đề cương thi.` | `exam_outline` | Pass, executor contract |
| 16 | `Tạo bài giảng 5 phút.` | `five_min_lesson` | Pass, executor contract |

### 6.3. Nhiều yêu cầu và chống gọi nhầm

| Prompt | Kết quả |
|---|---|
| `Tạo quiz và flashcard cho tôi.` | Gọi đúng 2 tool theo thứ tự; trả **một** lời dẫn, một danh sách, một liên kết Công cụ học tập. Pass. |
| `Create 8 questions for a quiz and 12 flashcards.` | Giữ đúng count 8/12, ngôn ngữ `en`, idempotency key riêng; lỗi một tác vụ không làm mất kết quả tác vụ còn lại. Pass. |
| `Quiz là gì?` | Không gọi tool, chuyển sang hội thoại/RAG. Pass. |
| `Đừng tạo flashcard, chỉ giải thích thôi.` | Không tạo side effect. Pass. |
| `Bạn có thể tạo quiz không?` | Câu hỏi khả năng, không tự enqueue. Pass. |
| `Có bao nhiêu loại mạng neural?` | Không nhầm thành `count_documents`. Pass. |
| Yêu cầu hơn 4 nội dung trong một lượt | Không thực thi một phần; yêu cầu người dùng chia nhỏ. Pass. |

## 7. Lệnh xác nhận

```powershell
# Static contract, chạy từ repo root
python -m pytest server/tests/chat_flow_contract.py -q

# Runtime, chạy trong Docker /app
docker compose exec -T `
  -e TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/thedocai `
  -e TEST_REDIS_URL=redis://redis:6379/0 `
  -e TEST_NEO4J_URI=bolt://neo4j:7687 `
  backend python -m pytest `
  tests/test_01_dedup.py tests/test_02_guardrails.py tests/test_03_intent.py `
  tests/test_04_function.py tests/test_chat_modes_matrix.py tests/test_05_memory.py `
  tests/test_05d_orchestration.py tests/test_06_rag_stream.py tests/test_07_quality.py `
  tests/test_08_postprocess.py tests/test_09_monitoring.py tests/test_e2e_pipeline.py `
  tests/test_hybrid_retriever_graph.py tests/test_graph_processing_status.py -q

cd frontend
npm run build

cd ..
docker compose ps
```

## 8. Phạm vi vẫn cần test tay

Automated test không thay thế các ca UX trong `MANUAL_CHAT_TEST_PLAN.md`: đổi
conversation khi stream, edit/regenerate, floating bubble, citation popover,
ảnh upload, trạng thái optimistic/refetch và phục hồi phiên sau khi refresh token.

## 9. Bổ sung P0/P1 ngày 16/09/2026

- `docker compose exec -T backend python -m pytest tests/agentic tests/test_chat_modes_matrix.py -q`: **37 passed**.
- `docker compose exec -T backend python -m pytest tests/test_06_rag_stream.py tests/test_e2e_pipeline.py tests/test_08_postprocess.py -q`: **27 passed**.
- `python -m pytest tests/chat_flow_contract.py -q`: **17 passed**.
- Có integration test PostgreSQL cho P0/P1, ordered outbox trace, `revise -> re-verify -> accept`, step-budget exhaustion và provider failure cleanup.
- Có unit test cho Complexity Router, typed contract, evidence merge/provenance, Critic fail-closed, global deadline/token budget, tool idempotency, citation publication đồng nhất cho baseline/P0/P1, khôi phục citation không có chunk sau reload, benchmark Research Gate (template/scope/version/ID) và locator-aware evaluation metrics.
- Có API contract test cho workspace ACL và event cursor; B3 evaluation dùng conversation tạm và tắt cache/background task để tránh nhiễu giữa các cấu hình.
- `npm run build`: pass, `3931` modules transformed; `AgentTracePanel` khử event trùng và chỉ tải persistent trace một lần cho mỗi `run_id`.
- Alembic current/head: `remove_document_tags_v1`, đã bao gồm `agentic_workflow_v1`.

Đây là software regression/pilot verification, không phải kết quả thực nghiệm chứng minh P1 tốt hơn B0-B3. Chưa chạy benchmark khoa học vì repository mới có schema template, chưa có tập annotation được duyệt và khóa split.
