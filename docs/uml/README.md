# PlantUML Runtime Flows

Đây là bộ sơ đồ source-of-truth ở mức flow. Mỗi miền chỉ có một file chi tiết;
không duy trì thêm overview hoặc target diagram trùng nội dung.

Đối chiếu source gần nhất: 14/10/2026 cho Flow 03 (probe xác thực/số dư dùng chung cho key và catalog, nguồn model rõ ràng, gỡ Together AI, CloudCode Daily -> Sandbox -> Prod, fallback và SSE error). Các flow khác giữ mốc đối chiếu 04/10/2026 khi contract không đổi. Kết quả test và gate còn mở nằm tại [báo cáo trạng thái](../reports/CURRENT_PRODUCT_STATUS_2026_10_04.md).

## Thứ tự đọc

| # | File | Nội dung sở hữu | Source chính |
|---|---|---|---|
| 01 | `01_system_architecture_full.puml` | Thành phần, storage, queue và ranh giới runtime | `frontend/src`, `server/app`, compose |
| 02 | `02_identity_workspace_admin_full_flow.puml` | Auth, token, account, workspace, member và admin | auth/workspace/admin API + UI |
| 03 | `03_ai_model_management_full_flow.puml` | Model catalog, API key, CloudCode, quota và Auto rotation | AIConfig + provider services |
| 04 | `04_knowledge_ingestion_full_flow.puml` | File/URL/text, OCR/ASR, normalize, chunk, index, graph publication và document lifecycle | documents API/services + document workers |
| 05 | `05_retrieval_rag_full_flow.puml` | Progressive Search, vector/PostgreSQL FTS/graph/native visual/table, RRF, fallback, rerank và citation | search/retrieval/RAG services |
| 06 | `06_chat_full_flow.puml` | Ba mode Chat, image, tool, Edit, SSE, quality, persistence và background work | chat API + ChatPipeline |
| 07 | `07_agent_full_flow.puml` | P0-P3, four-Agent DAG, tools, verification, finalizer, recovery và 1:1 source map | agentic + agents + agent_runs |
| 08 | `08_memory_full_flow.puml` | Recall, pending approval, notebook, graph evidence, stats và invalidation | memori API/services/tasks/UI |
| 09 | `09_study_tasks_full_flow.puml` | Durable Study run, 16 tác vụ, Học ngay, progress và export | Transformations + study services/workers |
| 10 | `10_operations_analytics_full_flow.puml` | Analytics, feedback, notification, health và utility operations | analytics/feedback/notification/health APIs |

## Ranh giới Agent

| Thành phần | Quyền quyết định | Không sở hữu |
|---|---|---|
| CoordinatorAgent | Typed topology, draft và bounded re-plan | DB/tool trực tiếp |
| MultimodalEvidenceAgent | Chọn semantic/lexical/relational tool; neutral query vẫn khám phá text/image/table rồi hợp nhất Evidence | OCR/ASR trực tiếp, final answer |
| LearningDecisionAgent | Đọc learner profile qua tool và xếp hạng hành động | Tự tạo artifact hoặc ghi kế hoạch |
| CriticVerificationAgent | Verify claim/citation/decision và accept/revise/retrieve/refuse | Publish response |

OCR, ASR, retrieval, reranking, graph, TTS và artifact generation là Tool/Service,
không phải Agent. P3 là bounded typed DAG qua registry, validator và scheduler.

## Quy ước chính xác

- `Current` chỉ mô tả code đang tồn tại; target nghiên cứu nằm trong protocol/report.
- Không lưu hoặc hiển thị chain-of-thought; chỉ lưu action summary, evidence,
  verification, timing, error và provenance.
- Chat sở hữu auth, mode policy, Edit transaction và SSE; Agent chỉ sở hữu nhánh
  reasoning phức tạp rồi trả kết quả cho finalizer.
- Search và Analytics kiểm tra membership ở backend trước cache/query.
- P3 recovery chỉ resume non-edit run; Edit fail closed.
- Human approval stage một Study Job idempotent cho action được hỗ trợ; reject không có side effect.

## Kiểm tra

1. Đối chiếu endpoint/class/method với source.
2. Mọi đường thành công phải có persistence/finalization rõ ràng.
3. Mọi đường lỗi phải có cleanup, rollback hoặc recovery policy.
4. Render toàn bộ `*.puml` bằng PlantUML trước khi commit.
