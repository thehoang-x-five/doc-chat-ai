# TheDocAI System Architecture

## Trạng thái tài liệu

- **Current:** kiến trúc đang chạy trong source hiện tại.
- **Target:** kiến trúc Multi-Agent dự kiến, chưa được mô tả như tính năng đã hoàn thành.

## Current architecture

```mermaid
flowchart LR
    U[Người dùng] --> FE[React + TypeScript\nVite 5173]
    FE -->|JWT + REST/SSE| API[FastAPI\n8000]

    API --> AUTH[Auth / ACL]
    API --> CHAT[ChatPipeline]
    API --> DOC[Document APIs]
    API --> STUDY[Study APIs]
    API --> MEM[Memori APIs]
    API --> MODEL[AI Provider Router]

    DOC --> MINIO[(MinIO)]
    API --> CACHE[(Bounded Redis cache)]
    DOC --> Q[(Durable Redis broker / Celery)]
    Q --> OCR[OCR/Media worker]
    Q --> INDEX[Index worker]
    Q --> ENRICH[Enrichment worker]
    Q --> STUDYWORKER[Study worker]
    Q --> MEMWORKER[Memori worker]

    OCR --> MINIO
    INDEX --> PG[(PostgreSQL + pgvector)]
    ENRICH --> NEO[(Neo4j)]

    CHAT --> GUARD[Guardrails + Safety]
    CHAT --> INTENT[Intent + Mode Policy]
    CHAT --> ROUTER[Complexity Router]
    ROUTER -->|fast / rag| CHAT
    ROUTER -->|multi_agent| AGENT[P0/P1 Workflow Engine]
    AGENT --> COORD[CoordinatorAgent]
    AGENT --> EVIDENCE[MultimodalEvidenceAgent]
    AGENT --> CRITIC[CriticVerificationAgent]
    AGENT --> TRACE[(Agent Run/Step/Evidence/Decision/Outbox)]
    EVIDENCE --> SEARCH
    COORD --> MODEL
    CRITIC --> MODEL
    CHAT --> TOOLS[Document Tools\nIntent guard + ACL + source scope]
    CHAT --> MEMORY[Latest History + Rolling Summary\nAtomic Memori/Graph Cache]
    CHAT --> RAG[RAG Orchestration]
    RAG --> SEARCH[Hybrid Retrieval + Rerank]
    SEARCH --> PG
    SEARCH --> NEO
    CHAT --> QUALITY[Grounding + Hallucination + Fact + Policy]
    CHAT --> MODEL
    MODEL --> CLOUD[CloudCode / user API-key providers]
    CHAT --> PG
    STUDY --> MODEL
    STUDY --> PG
    STUDY --> Q
    MEM --> PG
    MEM --> Q
    MEMWORKER --> PG
    MEMWORKER --> NEO
```

## Frontend

Các route sản phẩm hiện tại:

| Route | Vai trò |
|---|---|
| `/dashboard` | Tổng quan |
| `/chat` | Trợ lý AI dùng Chat SSE theo ba mode |
| `/knowledge` | Kho học liệu, upload file và nguồn URL |
| `/transformations` | Xưởng học tập tạo và học với study artifacts |
| `/memory` | Bộ nhớ dài hạn, sổ tay và knowledge graph |
| `/ai-config` | Model, CloudCode account và API key |
| `/account` | Hồ sơ và hoạt động |
| `/users` | Người dùng và không gian: quản lý user/workspace theo tài khoản dành cho admin |

Người dùng tạo, chọn và quản lý workspace hiện tại trực tiếp từ workspace switcher
trên Header. API `/api/v1/workspaces` vẫn là ranh giới ACL dùng chung cho Chat,
Kho học liệu, Bộ nhớ và Xưởng học tập; chỉ route giao diện `/workspaces` độc lập
được loại bỏ để tránh trùng chức năng.

Frontend dùng React Query cho server state và store/context cho auth, theme, locale và trạng thái chat theo conversation.
Sau xác thực, frontend tải trước toàn bộ module route được bảo vệ trong một initial
gate. Sidebar phân nhóm Học tập, Học liệu & tri thức, Quản trị và Thiết lập & hỗ
trợ. Nền active dùng trạng thái tĩnh, còn vùng nội dung giữ fade/slide ngắn khi đổi page.

## Chat runtime

Entry point chính là `POST /api/v1/chat/stream`. `ChatPipeline` xử lý:

1. Auth, workspace ACL và rate limit tại API layer.
2. Conversation validation và privacy-safe dedup key.
3. Guardrails, PII redaction và universal intent detection.
4. Mode policy cho RAG-only, Hybrid, LLM-only và image generation.
5. Document tool routing ngoài LLM-only.
6. History, rolling summary, Memory/Memori và context budget.
7. RAG pattern orchestration, rewrite, hybrid retrieve, fallback và rerank.
8. Streaming generation, citation, quality checks và corrective response.
9. Persist message/citation/metadata, background memory jobs và monitoring.

Sau safety/PII và mode policy, `ComplexityRouter` quyết định `fast`, `rag` hoặc `multi_agent`. Hai route đầu tiếp tục dùng pipeline hiện hữu. Route Multi-Agent chạy vertical slice P0/P1 đồng bộ trong request: Coordinator lập plan có giới hạn, Evidence Agent gọi Hybrid Retrieval như tool, Coordinator tạo draft, P1 Critic kiểm chứng claim và chỉ được chọn `accept|retrieve_more|revise|refuse`. Mọi re-plan bị chặn bởi ngân sách step, tool call, token và một deadline tổng. Contract có trường cost nhưng chưa thực thi giới hạn tiền cho đến khi mọi provider trả usage chuẩn hóa.

Run P0/P1 lưu state/provenance và event outbox trong PostgreSQL. Frontend nhận event versioned qua SSE, khử trùng bằng `event_id/sequence`, và tải lại trace từ `/api/v1/agent-runs/{run_id}/events`. Trace không chứa chain-of-thought.

`/api/v1/chat/direct` và stateless chat không còn là flow sản phẩm.

Conversation memory extraction chạy sau SSE trên Celery nhưng chỉ tạo `MemoriPendingFact`. Mỗi ứng viên mới có nội dung Việt/Anh được sinh trong cùng một lần trích xuất và chưa được đưa vào recall hoặc graph. Người dùng duyệt/bỏ từng ứng viên tại `/memory`, có thể chỉnh importance; chỉ thao tác duyệt mới tạo long-term fact và xếp embedding/triple enrichment vào queue. Enrichment tạo canonical predicates theo từng fact và lưu `MemoriFactGraphLink` để sửa/xóa fact đồng bộ chính xác với graph. Read model của graph chỉ công bố cạnh có evidence hoặc cạnh `direct`; cạnh legacy không liên kết không còn làm sai graph và thống kê người dùng.

## Document runtime

```text
Upload file or accepted URL
  -> validate MIME/size/ACL
  -> store original in MinIO
  -> OCR/media extraction worker
  -> DocumentCleaner (Unicode, PDF line repair, repeated margin/noise dedup)
  -> canonical content schema v2 (page/bbox/section/timestamp/parser metadata)
  -> document/page/block quality gate
  -> structure-aware chunking with the embedding-model tokenizer
  -> pgvector chunks with citation provenance
  -> READY_BASIC
  -> optional/strict graph enrichment
  -> READY_ENRICHED
```

- PDF/Office/image/text được route theo parser phù hợp.
- Audio/video file đi qua media extraction và ASR, không qua OCR ảnh thông thường.
- Parser-native page/layout blocks are preferred; rebuilding a whole document
  from Markdown is only the final fallback.
- Partial layout is reconciled with only missing page-text fragments and an
  explicit reading order; existing headings/tables are not duplicated.
- Long tables are split by row with repeated headers. Exact duplicate chunks
  are embedded once with all occurrences retained in `provenance[]`; image
  captions are typed chunks and adjacent small OCR blocks are coalesced by
  page/section.
- Multimodal captions do not bypass minimum-content or page-coverage gates.
  Retrieval and citations preserve provenance-derived page ranges end to end.
- Web/YouTube URL đi qua source extraction; direct local media URL không thay thế file upload.
- Worker không chạy CPU/GPU-bound ASR trên FastAPI event loop.

## Data stores

| Store | Dữ liệu |
|---|---|
| PostgreSQL | User, ACL, document metadata, chunks, chat, citations, study, Memori metadata |
| pgvector | Embedding của chunk |
| Neo4j | Knowledge graph và graph retrieval |
| Redis cache | Bounded cache, rate limit, dedup lock and transient search/memory values |
| Redis broker | Durable Celery broker/result data; isolated from cache eviction |
| MinIO | File gốc, output parse và media/artifact |

## AI provider boundary

AI provider manager chịu trách nhiệm model selection, user API key/account, quota và failover cho Auto. CloudCode account được scope theo user đã xác thực và token lưu đĩa được mã hóa AES-GCM. Khi người dùng chọn model cụ thể, lỗi quota/provider phải được trả rõ; không âm thầm đổi sang model khác trái policy. Khi stream đã phát token, lỗi giữa chừng kết thúc request hiện tại; manager không nối tiếp output từ provider khác.

Các nhãn runtime như `guardrails`, `intent_direct`, `internal-docs` hoặc `auto-image` là tên luồng xử lý, không phải model hiển thị cho người dùng.

## Observability và safety

- Mỗi chat stream có `trace_id`.
- Auth/ACL chạy trước pipeline; rate limit chat dùng Redis dùng chung giữa worker/replica.
- Memory/Memori gắn với user gửi request, kể cả conversation thuộc workspace nhiều thành viên.
- Message lưu request/runtime metadata theo lượt.
- Celery job có status/progress/error.
- Quality layer gồm grounding, faithfulness/hallucination, numerical fact check, policy và result validation.
- Citation phải trỏ document/chunk hợp lệ; graph context không được tạo foreign key giả.
- Optional stage phải báo degraded/error rõ, không silent-fail.

## P1 hiện tại và nhánh target tiếp theo

P1 hiện tại dùng đúng ba Agent: Coordinator, Multimodal Evidence và Critic Verification. Coordinator kiêm lập kế hoạch; không có SupervisorAgent hoặc PlannerAgent độc lập. Module cố định như OCR, retrieval, reranking, graph search, quiz, flashcard hay TTS vẫn là tool/service.

```mermaid
flowchart LR
    REQ[Question] --> ROUTE[Complexity Router]
    ROUTE --> COORD[CoordinatorAgent]
    COORD --> EVID[MultimodalEvidenceAgent]
    EVID --> DRAFT[Draft Answer]
    DRAFT --> CRITIC[CriticVerificationAgent]
    CRITIC -->|accept / revise| RESULT[Answer + Citation]
    CRITIC -->|retrieve_more, bounded| EVID
    CRITIC -->|refuse| REFUSE[Controlled Refusal]
    COORD --> TRACE[(Structured Trace + Provenance)]
    EVID --> TRACE
    CRITIC --> TRACE
```

`LearningDecisionAgent` là nhánh nghiên cứu tiếp theo và chưa tham gia P1, vì vậy không làm tăng latency của P1. Chưa có kết quả benchmark để kết luận P1 tốt hơn B3.

Chi tiết triển khai nằm tại [MULTI_AGENT_THESIS_UPGRADE_PLAN.md](./MULTI_AGENT_THESIS_UPGRADE_PLAN.md).
Sơ đồ PlantUML mục tiêu nằm tại [multi_agent_target.puml](./uml/multi_agent_target.puml).
