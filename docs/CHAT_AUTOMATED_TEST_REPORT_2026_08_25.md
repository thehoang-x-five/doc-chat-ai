# Báo cáo kiểm thử tự động luồng Chat

Ngày chạy ban đầu: 2026-08-25  
Ngày sửa và chạy xác nhận gần nhất: 2026-08-29  
Phạm vi: Chat contract, ba Chat Mode, Full RAG, Graph retrieval, quality,
dependency runtime, Docker health và frontend production bundle.

## 1. Kết luận

- Static Chat contract: **17/17 pass**.
- Backend runtime suite: **99/99 pass**.
- Tổng phạm vi xác nhận gần nhất: **116 pass, 0 fail, 0 skip**.
- Full RAG E2E phát câu trả lời thật, có `DONE`, không có SSE `ERROR`, không còn
  trường hợp test pass với nội dung `[System Error: ...]`.
- Cold Full RAG giảm từ **194,76 giây** xuống mức đo được **48,65–60,39 giây**.
  Độ trễ còn dao động theo cold model load và quota/provider CloudCode.
- Frontend production build pass; chunk JavaScript lớn nhất là **418,48 kB**,
  không còn chunk JavaScript vượt 500 kB.
- Backend, frontend, bốn Celery worker, PostgreSQL, Redis, Neo4j và MinIO đều healthy.
- Dependency runtime đã dùng RAGAS collections, DeepEval thật và Pydantic V2;
  image không còn package `google.generativeai` cũ hoặc Ollama.

Kết luận kỹ thuật: ba vấn đề P1–P3 trong báo cáo cũ đã được xử lý ở cấp kiến
trúc và deployment. Tuy nhiên cold-run 48–60 giây vẫn chưa phải latency lý tưởng
cho tương tác; đây là giới hạn hiệu năng cần tiếp tục đo bằng warm-run/SLO, không
được che bằng cách tăng timeout.

## 2. Kết quả xác nhận

| Nhóm | Kết quả | Ghi chú |
|---|---:|---|
| Static Chat contract | 17/17 pass | Chạy từ repo root để đọc cả FE và BE. |
| Backend runtime | 99/99 pass | Chạy trong Docker với PostgreSQL, Redis và Neo4j thật. |
| Full RAG E2E riêng | 1/1 pass | 48,65 giây ở lượt xác nhận sau sửa streaming; lượt kiểm tra tiếp theo 60,39 giây do provider/cold runtime. |
| Focused RAG/Graph/quality | 41/41 pass | Orchestration, streaming, quality, Graph timeout và graph status. |
| Frontend build | Pass | 4.381 module; build 1 phút 12 giây. |
| Docker runtime | Healthy | 10 service/container thuộc stack ứng dụng đều chạy khỏe. |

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

## 6. Lệnh xác nhận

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

## 7. Phạm vi vẫn cần test tay

Automated test không thay thế các ca UX trong `MANUAL_CHAT_TEST_PLAN.md`: đổi
conversation khi stream, edit/regenerate, floating bubble, citation popover,
ảnh upload, trạng thái optimistic/refetch và phục hồi phiên sau khi refresh token.
