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
    DOC --> Q[(Redis / Celery)]
    Q --> OCR[OCR/Media worker]
    Q --> INDEX[Index worker]
    Q --> ENRICH[Enrichment worker]

    OCR --> MINIO
    INDEX --> PG[(PostgreSQL + pgvector)]
    ENRICH --> NEO[(Neo4j)]

    CHAT --> GUARD[Guardrails + Safety]
    CHAT --> INTENT[Intent + Mode Policy]
    CHAT --> TOOLS[Document Tools]
    CHAT --> MEMORY[History + Rolling Summary + Memori]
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
    MEM --> PG
    MEM --> MQ[Redis / Celery memory queue]
    MQ --> MEMWORKER[Memori enrichment worker]
    MEMWORKER --> PG
    MEMWORKER --> NEO
```

## Frontend

Các route sản phẩm hiện tại:

| Route | Vai trò |
|---|---|
| `/dashboard` | Tổng quan học tập |
| `/chat` | Chat SSE theo ba mode |
| `/knowledge` | Kho học liệu, upload file và nguồn URL |
| `/transformations` | Tạo và học với study artifacts |
| `/memory` | Bộ nhớ dài hạn, sổ tay và knowledge graph |
| `/ai-config` | Model, CloudCode account và API key |
| `/workspaces` | Không gian học tập và thành viên |
| `/account` | Hồ sơ và hoạt động |
| `/users` | Quản lý người dùng dành cho admin |

Frontend dùng React Query cho server state và store/context cho auth, theme, locale và trạng thái chat theo conversation.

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

`/api/v1/chat/direct` và stateless chat không còn là flow sản phẩm.

## Document runtime

```text
Upload file or accepted URL
  -> validate MIME/size/ACL
  -> store original in MinIO
  -> OCR/media extraction worker
  -> normalized text/markdown/structured output
  -> chunk + embedding + pgvector
  -> READY_BASIC
  -> optional/strict graph enrichment
  -> READY_ENRICHED
```

- PDF/Office/image/text được route theo parser phù hợp.
- Audio/video file đi qua media extraction và ASR, không qua OCR ảnh thông thường.
- Web/YouTube URL đi qua source extraction; direct local media URL không thay thế file upload.
- Worker không chạy CPU/GPU-bound ASR trên FastAPI event loop.

## Data stores

| Store | Dữ liệu |
|---|---|
| PostgreSQL | User, ACL, document metadata, chunks, chat, citations, study, Memori metadata |
| pgvector | Embedding của chunk |
| Neo4j | Knowledge graph và graph retrieval |
| Redis | Cache, dedup lock và Celery broker/result |
| MinIO | File gốc, output parse và media/artifact |

## AI provider boundary

AI provider manager chịu trách nhiệm model selection, user API key/account, quota và failover cho Auto. Khi người dùng chọn model cụ thể, lỗi quota/provider phải được trả rõ; không âm thầm đổi sang model khác trái policy.

Các nhãn runtime như `guardrails`, `intent_direct`, `internal-docs` hoặc `auto-image` là tên luồng xử lý, không phải model hiển thị cho người dùng.

## Observability và safety

- Mỗi chat stream có `trace_id`.
- Message lưu request/runtime metadata theo lượt.
- Celery job có status/progress/error.
- Quality layer gồm grounding, faithfulness/hallucination, numerical fact check, policy và result validation.
- Citation phải trỏ document/chunk hợp lệ; graph context không được tạo foreign key giả.
- Optional stage phải báo degraded/error rõ, không silent-fail.

## Target Multi-Agent architecture

Kiến trúc mục tiêu bổ sung Supervisor, Planner, Evidence/Critic và Learning Decision Agent trên nền tool/service hiện tại. Module cố định như OCR, retrieval, quiz generation hay TTS vẫn là tool/service; chỉ thành Agent khi có state, lựa chọn hành động, quan sát và re-plan.

```mermaid
flowchart LR
    REQ[Complex user goal] --> SUP[Supervisor]
    SUP --> PLAN[Planner]
    PLAN --> EXEC[Tool/Agent Executor]
    EXEC --> EVID[Evidence Verifier]
    EVID --> CRITIC[Critic]
    CRITIC -->|pass| DECIDE[Learning Decision]
    CRITIC -->|retry/re-plan| PLAN
    DECIDE --> RESULT[Chat + Study Artifact]
    SUP --> TRACE[(Run/Step/Artifact/Evidence Trace)]
```

Yêu cầu chat đơn giản vẫn đi qua fast path hiện tại. Multi-Agent chỉ được kích hoạt cho mục tiêu nhiều bước hoặc khi người dùng chọn workflow tương ứng.

Chi tiết triển khai nằm tại [MULTI_AGENT_THESIS_UPGRADE_PLAN.md](./MULTI_AGENT_THESIS_UPGRADE_PLAN.md).
Sơ đồ PlantUML mục tiêu nằm tại [multi_agent_target.puml](./uml/multi_agent_target.puml).
