# TheDocAI System Architecture

## Frontend thay thế đang phát triển

`fe/` là ứng dụng React/Vite độc lập chạy song song với `frontend/`, dùng cùng
API hiện hữu và thêm workspace shell, source picker, inline reader cùng session
fencing phía client. Compose mặc định vẫn dùng `frontend`; override
`docker-compose.fe.yml` là tùy chọn. Đây không phải thay runtime Agent, schema
hay ingestion. Xem [ma trận triển khai FE](research/reference-repo-reviews/FE_WORKSPACE_IMPLEMENTATION_2026_11_02.md).
Trong `fe`, controller Study giữ cấu hình/polling/practice và dùng React Portal
để đặt danh sách vào Studio bên phải, còn viewer vào tab ở vùng giữa. Chat vẫn
mounted khi đổi tab; đóng drawer dưới 1100px không hủy controller. Dialog cấu hình
có Portal/Overlay riêng; tải từng item tái sử dụng API export hiện có, không đổi
contract hoặc quality gate backend. Chi tiết trong
[báo cáo UI tích lũy](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md).
Sổ tay dùng BlockNote raw view với controller side/slash menu: nút cộng, tay nắm
khối và bộ chọn block chỉ thao tác schema lưu được qua Markdown study-note.
Không đồng nhất các menu này với AI suggestions/media/reference của DeepTutor.
Presentation của `fe` dùng AppFrame/ChatComposer/NoteDocument được chuyển từ cụm
UI DeepTutor, không dùng Next.js transport/store. WorkspaceShell vẫn sở hữu nguồn
và reader; Chat/Study vẫn sở hữu mutation/SSE. Desktop không có header tài khoản
toàn cục; sidebar giữ workspace/thông báo, Cài đặt giữ ngôn ngữ/theme/đăng xuất.
Font Geist/Lora tự host; tiêu đề Sổ tay tách về UI nhưng vẫn là H1 đầu của cùng
Markdown, không có bảng/cột title mới. Xem attribution tại `fe/third-party/`.
Các sơ đồ serving dưới đây không chứng nhận mọi capability trong plan FE/Agent
đã được triển khai hoặc nghiệm thu.

## Trạng thái tài liệu

Đối chiếu contract bổ sung 26/10: xem [ma trận source/tài liệu](DOCUMENTATION_STATUS.md).
Quiz mới chấm ở backend theo answers/khóa DB; learner ranker v11 đồng bộ confidence
tổng/concept với Critic. Study prompt v13, source review v8 và storyboard v9
thay các version cũ, nhưng không biến kết quả media lịch sử thành MP4 mới đạt.

- **Current:** kiến trúc đang chạy trong source hiện tại, gồm ChatPipeline và nhánh bốn Agent P0-P3.
- **Target:** chỉ các khoảng trống được ghi rõ như mid-token resume, durable feedback telemetry và benchmark khoa học đã khóa; chúng không được mô tả như tính năng đã hoàn thành.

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
    ROUTER -->|multi_agent| AGENT[P0/P1/P2/P3 Workflow Engine]
    AGENT --> COORD[CoordinatorAgent]
    AGENT --> EVIDENCE[MultimodalEvidenceAgent]
    AGENT --> DECISION[LearningDecisionAgent]
    AGENT --> CRITIC[CriticVerificationAgent]
    AGENT --> TRACE[(Agent Run/Step/Evidence/Decision/Outbox)]
    EVIDENCE --> SEARCH
    DECISION --> LEARNER[(Learner Model + Recommendations)]
    LEARNER --> PG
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
| `/chat` | Trợ lý học tập dùng Chat SSE kết hợp thống nhất |
| `/knowledge` | Kho học liệu, upload file và nguồn URL |
| `/transformations` | Xưởng học tập tạo và học với study artifacts |
| `/memory` | Bộ nhớ dài hạn, sổ tay và knowledge graph |
| `/ai-config` | Model, CloudCode account và API key |
| `/settings` | Hồ sơ, hoạt động, tùy chọn giao diện và bảo mật; `/account` chuyển hướng về đây |
| `/users` | Người dùng và không gian: quản lý user/workspace theo tài khoản dành cho admin |

Người dùng tạo, chọn và quản lý workspace hiện tại trực tiếp từ workspace switcher
trên Header. API `/api/v1/workspaces` vẫn là ranh giới ACL dùng chung cho Chat,
Kho học liệu, Bộ nhớ và Xưởng học tập; chỉ route giao diện `/workspaces` độc lập
được loại bỏ để tránh trùng chức năng.

Frontend dùng React Query cho server state và store/context cho auth, theme, locale và trạng thái chat theo conversation.
Các route được lazy-load khi truy cập. Sidebar phân nhóm Học tập, Học liệu & tri thức,
Quản trị và Thiết lập; trang Trợ giúp độc lập đã gỡ, `/help` chuyển về `/settings`.
Nền active dùng trạng thái tĩnh, còn vùng nội dung giữ fade/slide ngắn khi đổi page.

## Chat runtime

Entry point chính là `POST /api/v1/chat/stream`. `ChatPipeline` xử lý:

1. Auth, workspace ACL và rate limit tại API layer.
2. Conversation validation và privacy-safe dedup key.
3. Guardrails, PII redaction và universal intent detection.
4. Một luồng Chat kết hợp; tạo ảnh vẫn cần `image_generation_mode`.
5. Document/Study tool routing, bỏ qua tool khi đang tạo ảnh.
6. History, rolling summary, Memory/Memori và context budget.
7. RAG pattern orchestration, rewrite, hybrid retrieve, fallback và rerank.
8. Streaming generation, citation, quality checks và corrective response.
9. Persist message/citation/metadata, background memory jobs và monitoring.

Sau safety/PII và mode policy, `ComplexityRouter` quyết định `fast`, `rag` hoặc `multi_agent`. Hai route đầu tiếp tục dùng pipeline hiện hữu. Route Multi-Agent mặc định P3: Coordinator tạo typed dependency DAG, capability registry/validator kiểm tra, rồi `DagScheduler` chỉ claim task theo dependency level sẵn sàng. Evidence và Learner chỉ chạy song song khi độc lập; Draft -> Critic -> Gate giữ thứ tự bắt buộc. P0-P2 vẫn là baseline versioned. Mọi re-plan bị chặn bởi ngân sách step, tool call, token, deadline tổng và chi phí ước tính; đây là guardrail estimate, không phải billing chính xác.

Run P0-P3 lưu state/provenance và event outbox trong PostgreSQL. P3 còn lưu checkpoint không chứa credential/raw image, lease theo step attempt và có bounded recovery worker cho non-edit run. Worker phải CAS-claim tokenized `AgentRun` lease; Evidence/Decision/event replay dùng ID hoặc operation key ổn định. Edit/reprocess terminal state được commit cùng transaction thay nhánh và stale edit fail closed. Frontend nhận event versioned qua SSE, khử trùng bằng `event_id/sequence`, và tải lại trace từ `/api/v1/agent-runs/{run_id}/events`. Trace không chứa chain-of-thought. Quyết định dài hạn tạo recommendation/approval chờ chủ run xác nhận; approve/reject được ghi lại thành event.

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
  -> canonical text pgvector chunks with citation provenance
  -> native image/table asset indexes + capability states
  -> READY_BASIC
  -> optional/strict graph enrichment
  -> READY_ENRICHED
```

- PDF/Office/image/text được route theo parser phù hợp.
- Audio upload đi qua media extraction và ASR, không qua OCR ảnh thông thường.
- Video upload mới bị từ chối; video cũ chỉ xem và không reprocess.
- Parser-native page/layout blocks are preferred; rebuilding a whole document
  from Markdown is only the final fallback.
- Partial layout is reconciled with only missing page-text fragments and an
  explicit reading order; existing headings/tables are not duplicated.
- Long tables are split by row with repeated headers. Exact duplicate chunks
  are embedded once with all occurrences retained in `provenance[]`; image
  captions are typed chunks and adjacent small OCR blocks are coalesced by
  page/section.
- Original image pixels are indexed with CLIP and typed tables use a separate
  multimodal embedding table. Both retain a canonical parent chunk, artifact ID
  and page/bbox/sheet/cell locator. Capability states expose partial degradation
  without presenting an incomplete modality as ready.
- Multimodal captions do not bypass minimum-content or page-coverage gates.
  Retrieval and citations preserve provenance-derived page ranges end to end.
- Web/YouTube URL đi qua source extraction; direct media URL bị từ chối.
- Worker không chạy CPU/GPU-bound ASR trên FastAPI event loop.

## Data stores

| Store | Dữ liệu |
|---|---|
| PostgreSQL | User, ACL, document metadata, chunks, multimodal assets/capabilities, chat, citations, study, Memori metadata |
| pgvector | Text chunk embeddings plus separate native image/table asset embeddings |
| Neo4j | Knowledge graph và graph retrieval |
| Redis cache | Bounded cache, rate limit, dedup lock and transient search/memory values |
| Redis broker | Durable Celery broker/result data; isolated from cache eviction |
| MinIO | File gốc, output parse và media/artifact |

Hybrid retrieval runs text vector, PostgreSQL full-text search (the compatibility
channel is still named `bm25`), graph, native visual and native table channels
under workspace/document ACL, then combines them with weighted RRF. The lexical
path uses an expression GIN index in production; pure-Python BM25 is only an
isolated-test/unmigrated-database fallback.
Complex Agent requests can hydrate only selected visual evidence from MinIO for
the vision drafting call. Public citations remain anchored to real chunk rows;
`artifact_id`, modality and fine-grained locator remain in Agent evidence.
Temporal retrieval currently means timestamped ASR text, not native audio/video
embeddings.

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

## Bốn Agent P0-P3 hiện tại và phần target còn mở

Đối chiếu source 04/10: callback Google chỉ đưa mã đổi một lần qua redirect (không đưa application token lên URL); Agent Run read yêu cầu cả owner lẫn membership workspace. Ingestion dispatcher khép job thiếu DocumentVersion với `ERROR/invalid_payload`. Study retry thủ công đặt lại `QUEUED/retry_queued` cho pending dispatch; bài giảng 5 phút có structural fallback và trạng thái hình ảnh `ready/partial/unavailable`. Các bước chi tiết thuộc flow [02](./uml/02_identity_workspace_admin_full_flow.puml), [04](./uml/04_knowledge_ingestion_full_flow.puml), [07](./uml/07_agent_full_flow.puml) và [09](./uml/09_study_tasks_full_flow.puml).

Runtime dùng bốn Agent: Coordinator, Multimodal Evidence, Learning Decision và Critic Verification. Coordinator kiêm lập kế hoạch; không có SupervisorAgent hoặc PlannerAgent độc lập. Learning Decision chỉ chạy khi policy xác định yêu cầu cần learner state, vì vậy câu hỏi tài liệu thông thường không chịu thêm latency. Module cố định như OCR, retrieval, reranking, graph search, quiz, flashcard hay TTS vẫn là tool/service.

```mermaid
flowchart LR
    REQ[Question] --> ROUTE[Complexity Router]
    ROUTE --> COORD[CoordinatorAgent]
    COORD --> EVID[MultimodalEvidenceAgent]
    COORD -->|P2 có điều kiện| LEARN[LearningDecisionAgent]
    EVID --> DRAFT[Draft Answer]
    LEARN --> DRAFT
    DRAFT --> CRITIC[CriticVerificationAgent]
    CRITIC -->|accept / revise| RESULT[Answer + Citation]
    CRITIC -->|retrieve_more, bounded| EVID
    CRITIC -->|refuse| REFUSE[Controlled Refusal]
    COORD --> TRACE[(Structured Trace + Provenance)]
    EVID --> TRACE
    LEARN --> TRACE
    CRITIC --> TRACE
```

`LearningDecisionAgent` tham gia P2/P3 với learner profile, deterministic action ranking, recommendation và approval gate. Initial runtime vẫn ở request, nhưng non-edit P3 stale run có bounded worker recovery với một run lease owner. Approve một action được hỗ trợ tạo Study Job idempotent trong transaction resolution và dispatch bền vững sau commit. Mid-token resume, expert evaluation, live-provider soak/fault và benchmark P2-P3 vẫn là giới hạn/target. Chưa có kết quả benchmark để kết luận P1 tốt hơn B3 hoặc P2/P3 tốt hơn các baseline quyết định.

Chi tiết triển khai nằm tại [báo cáo kiến trúc bốn Agent](./FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md) và [audit runtime](./AGENTIC_RUNTIME_AUDIT.md).
Sơ đồ thành phần nằm tại [01_system_architecture_full.puml](./uml/01_system_architecture_full.puml); flow Chat và Agent chi tiết lần lượt nằm tại [06_chat_full_flow.puml](./uml/06_chat_full_flow.puml) và [07_agent_full_flow.puml](./uml/07_agent_full_flow.puml). Các giới hạn nghiên cứu được duy trì trong [protocol thực nghiệm](./RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md), không tách thành sơ đồ target trùng runtime.

## Giao diện FE song song

Riêng `fe/`: Chat là điểm vào, Studio tác vụ nằm bên phải và kết quả ở dưới;
Sổ tay chỉ chứa ghi chú với editor trang trắng, sản phẩm nằm tại Studio chia
hai nửa cuộn riêng; Memori chuyển vào Cài đặt, thống kê cũ nằm trong
Tiến độ. `frontend/` và deployment mặc định không đổi theo bố trí này.
Xem [báo cáo thay đổi](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md).
