# TheDocAI Archify Diagrams

Mở [index.html](./index.html) trực tiếp trong trình duyệt. Mỗi flow có đúng một
JSON nguồn, một HTML tự chứa và một PlantUML đối chiếu cùng số thứ tự.

Trong mỗi HTML, click vào bất kỳ node nào để mở `Semantic Passport`. Khung
`Giải thích lý thuyết và logic` trả lời bốn câu hỏi: node làm gì, cơ chế hoạt
động ra sao, vì sao kiến trúc cần bước đó, và bước đó phải bảo đảm điều gì hoặc
có rủi ro nào. Phần quan hệ vào/ra vẫn được lấy trực tiếp từ JSON để đối chiếu
vị trí của node trong flow.

Nội dung lý thuyết được quản lý tập trung trong `node-theory.vi.mjs`. `build.mjs`
không cho render thành công nếu có node mới chưa được ánh xạ tới giải thích ở
mức khái niệm riêng; nhờ đó tài liệu không âm thầm quay lại mô tả chung theo
loại node hoặc lane.

| # | Flow | JSON | HTML | PlantUML |
|---|---|---|---|---|
| 01 | Kiến trúc hệ thống | `01-system-architecture-full.architecture.json` | `01-system-architecture-full.html` | `../uml/01_system_architecture_full.puml` |
| 02 | Identity/workspace/admin | `02-identity-workspace-admin-full.workflow.json` | `02-identity-workspace-admin-full.html` | `../uml/02_identity_workspace_admin_full_flow.puml` |
| 03 | AI model/key/CloudCode | `03-ai-model-management-full.workflow.json` | `03-ai-model-management-full.html` | `../uml/03_ai_model_management_full_flow.puml` |
| 04 | Knowledge ingestion | `04-knowledge-ingestion-full.workflow.json` | `04-knowledge-ingestion-full.html` | `../uml/04_knowledge_ingestion_full_flow.puml` |
| 05 | Retrieval và RAG | `05-retrieval-rag-full.workflow.json` | `05-retrieval-rag-full.html` | `../uml/05_retrieval_rag_full_flow.puml` |
| 06 | Chat toàn bộ chế độ | `06-chat-full.workflow.json` | `06-chat-full.html` | `../uml/06_chat_full_flow.puml` |
| 07 | Bốn Agent | `07-agent-full.workflow.json` | `07-agent-full.html` | `../uml/07_agent_full_flow.puml` |
| 08 | Memory/notebook/graph | `08-memory-full.workflow.json` | `08-memory-full.html` | `../uml/08_memory_full_flow.puml` |
| 09 | Study tasks/Học ngay | `09-study-tasks-full.workflow.json` | `09-study-tasks-full.html` | `../uml/09_study_tasks_full_flow.puml` |
| 10 | Operations/analytics | `10-operations-analytics-full.workflow.json` | `10-operations-analytics-full.html` | `../uml/10_operations_analytics_full_flow.puml` |

## Render lại

```powershell
node docs/puml/build.mjs
```

Nếu Archify nằm nơi khác, đặt `ARCHIFY_ROOT` tới repo Archify. Script render
toàn bộ JSON, thêm CSS responsive, kiểm tra coverage lý thuyết và chạy
`archify check` cho từng HTML.
JSON/PlantUML và source code là nguồn kỹ thuật; HTML là artifact trình bày.

## Mức chi tiết bắt buộc

Archify không phải bản overview rút gọn. Mỗi JSON/HTML phải giữ cùng contract và
các checkpoint chính với PlantUML cùng số thứ tự, chỉ khác cách trình bày:

- `04` phải thể hiện extract, clean, normalize, structure, chunk, text/native
  image/table embedding, capability state, pgvector publication, graph
  staging/fence, Neo4j và document lifecycle.
- `05` phải thể hiện text vector/PostgreSQL FTS/graph/native visual/table, weighted RRF,
  artifact identity, fallback deadline, canonical parent-chunk citation,
  rerank, context contract và generation gate.
- `06` phải thể hiện đủ ba mode, image, tool, edit transaction, SSE, quality,
  persistence và background processing.
- `07` phải thể hiện typed DAG P0-P3, bốn Agent, tool contract, budgets,
  Critic gate, atomic finalizer, lease/checkpoint/recovery và Edit boundary.
- `08` phải tách rõ short-term messages, rolling summaries, approved long-term
  facts và personal graph; đồng thời có extraction, approval, enrichment và
  cache invalidation.
- `09` phải liệt kê đủ 16 Study action, durable job, parser/validator, renderer,
  Học ngay, download và delete.

Sơ đồ `01` là component map theo bounded flow. Sơ đồ `02-10` mới là nơi mô tả
từng bước runtime, nhánh lỗi, persistence và giới hạn bảo mật. Không suy luận
runtime chỉ từ một sơ đồ tổng thể.

## Coverage hiện tại

| Flow | Phần tử Archify |
|---|---:|
| 01 Architecture | 36 components |
| 02 Identity/workspace/admin | 38 nodes |
| 03 AI model management | 44 nodes |
| 04 Knowledge ingestion | 50 nodes |
| 05 Retrieval/RAG | 43 nodes |
| 06 Chat | 82 nodes |
| 07 Agent | 67 nodes |
| 08 Memory | 62 nodes |
| 09 Study | 62 nodes |
| 10 Operations/analytics | 53 nodes |
