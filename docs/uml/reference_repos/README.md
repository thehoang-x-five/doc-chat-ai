# Full Flow Chat Và Agent Của Ba Repo Tham Khảo

Đối chiếu source local ngày **14/11/2026, Asia/Bangkok**. Đây là tài liệu về
**ba repo bên ngoài**, không phải thiết kế mục tiêu hay trạng thái đã tích hợp
vào TheDocAI. Không thay [flow Chat của dự án](../06_chat_full_flow.puml).

## Ba File Chính

| Repo | PlantUML đầy đủ | SVG để phóng to | PNG tổng quan |
|---|---|---|---|
| DeepTutor | [01_deeptutor_chat_agent_full_flow.puml](01_deeptutor_chat_agent_full_flow.puml) | [SVG](deeptutor_chat_agent_full_flow.svg) | [PNG](deeptutor_chat_agent_full_flow.png) |
| xiajiao | [02_xiajiao_chat_agent_full_flow.puml](02_xiajiao_chat_agent_full_flow.puml) | [SVG](xiajiao_chat_agent_full_flow.svg) | [PNG](xiajiao_chat_agent_full_flow.png) |
| OpenAgents | [03_openagents_chat_agent_full_flow.puml](03_openagents_chat_agent_full_flow.puml) | [SVG](openagents_chat_agent_full_flow.svg) | [PNG](openagents_chat_agent_full_flow.png) |

Cùng loại activity/partition như Flow06, nhưng chia thành các tiểu luồng có
nhãn để đọc riêng admission, shared engine, group và lifecycle. `CALL DT-*`,
`CALL XJ-*`, `CALL OA-*` là tham chiếu tới section trong cùng file, **không**
phải tên API mới hoặc lệnh chạy trùng một turn. Nhiều start/stop thể hiện các
entrypoint/routine riêng, không có nghĩa một request chạy tất cả section.

PNG giới hạn khoảng3800px để xem toàn bộ không bị cắt; chữ nhỏ vì nhiều bước.
SVG là vector, phù hợp phóng to đọc. Output basename lấy từ tên `@startuml`,
không phải tiền tố01/02/03 của file nguồn.

## Phiên Bản Đối Chiếu

| Repo | Commit local | Source được pin SHA-256 | Working tree lúc đối chiếu |
|---|---|---|---|
| DeepTutor | `60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db` |17 file |Clean |
| xiajiao | `b0b391ddda5e81d3229840cd0f122a7ac5ce159e` |14 file |`community-topics.json` sửa local, không dùng làm runtime source |
| OpenAgents | `e1b90295a2bb7ff00c6ccb07d3b620626a33cf47` |11 file |`workspace/frontend/next.config.mjs` sửa local, không dùng làm routing source |

[source_manifest.json](source_manifest.json) ghi42 path, kích thước, hash source
thực tế và trạng thái Git. Không đọc/copy `.env`, database, credential, Soul hay
private memory của người dùng. Không fetch/pull/sửa/xóa repo tham khảo trong
lượt tạo sơ đồ. Commit OpenAgents ở máy khác có thể khác; không gán mapping
này cho checkout `8343425` hoặc container tham khảo mà chưa kiểm lại.

## DeepTutor

Đường dẫn đầy đủ nằm trong manifest; bảng source map viết gọn prefix chung
`deeptutor/` ở một số file cùng ô để dễ đọc.

| Tiểu luồng | Source chính dưới root DeepTutor | Nội dung đã đối chiếu |
|---|---|---|
| DT-00 / DT-WEB | `deeptutor/api/routers/unified_ws.py`, `api/contracts/turn_protocol.py`, `core/turn_request.py` |Typed start/subscribe/resume/cancel/reply/regenerate commands |
| DT-WEB admission | `deeptutor/services/session/turns/request_preparer.py` |Workspace binding, language/model/persona, session/branch, submission, ownership lease, scheduling |
| DT-WEB execution | `deeptutor/services/session/turns/executor.py` |Assemble context, engine call, events/history/artifacts, partial/cancel/error và cleanup |
| DT-ENGINE | `deeptutor/runtime/turn_engine.py`, `runtime/orchestrator.py`, `agents/chat/capability.py`, `agents/chat/agentic_pipeline.py` |Một turn engine; capability routing/handoff; Chat binding của agent loop |
| DT-ENGINE tools/pause | `deeptutor/agents/loop/pipeline.py`, `runtime/agentic/loop.py` |Tool scope/deferred schemas, labeled/native tool rounds, repair, pause/reply, settlement |
| DT-PARTNER | `deeptutor/services/partners/runtime.py` |Partner identity/model/session, private/bound content scope, relationship memory, IM streaming và persistence |
| DT-GROUP | `deeptutor/services/partner_groups/manager.py`, `modes.py`, `api/routers/partner_groups.py` |Mentions, public snapshot, parallel/sequential/debate, invocation proposals, retry/summary/whiteboard/live controls |
| DT-MEMORY | `deeptutor/tools/partner_memory.py` |Partner read/own-write/history-search, không đồng nhất với product memory tools |
| DT-CONTROL | `deeptutor/services/session/turns/lifecycle.py` cùng transport/group manager |Ownership command loop, seq replay, reply/inbox, cancel-and-wait và giới hạn trạng thái RAM |

Điểm cần đọc kỹ: mặc định group không mention là toàn bộ members; mọi mention
không resolve cũng có fallback all kèm unknown_mentions. Group invocation là
**proposal cần duyệt từng hop**, không phải cơ chế `call_agent` tự động như
xiajiao. Web có live reply waiter; Partner/IM không có cùng waiter nên câu hỏi
ask_user có thể là kết quả kết thúc lượt. Durable event/approval/lease không
chứng minh mọi Python coroutine đang pause có thể phục hồi sau restart.

## xiajiao

| Tiểu luồng | Source chính dưới root xiajiao | Nội dung đã đối chiếu |
|---|---|---|
| XJ-BOOT / XJ-WS | `server/index.js` |Mode direct/gateway, injected callbacks, WebSocket join/chat/stop, role checks, history và active snapshot |
| XJ-ROUTE | `server/services/chat.js` |Custom group, __all__, mentions, leader/chain-first/default/direct target |
| XJ-LLM / XJ-FINALIZE | `server/services/llm.js` |Resolve/fallback model, own prompt/history, SSE/JSON, tool rounds, errors, final persistence, chain next |
| XJ-CONTEXT | `server/services/storage.js`, `llm.js`, `rag.js` |SQLite message scope, own Agent history, Soul/model identity, optional RAG và memory injection |
| XJ-TOOLS | `server/services/tool-engine.js`, `tool-registry.js`, `tools/call-agent.js`, `mcp-manager.js` |Native tool calls, schema selection, parallel handlers, loop detection, nested real recipient execution, MCP timeout |
| XJ-MEMORY | `server/services/memory.js`, `tools/memory-write.js` |Semantic/episodic/procedural entries, embedding dedup, search/decay/eviction |
| XJ-WORKFLOW / chain | `server/services/workflow.js`, `collab-flow.js` |Configured steps/conditions/retry/wait/stop, active RAM và completed flow history |
| XJ-GATEWAY / control | `server/services/gateway.js`, `llm.js` |Gateway RPC/events, run mappings, direct/gateway cancel và partial output |

Hai cơ chế khác nhau: `collabChain` là relay cấu hình sẵn, `call_agent` là model
chọn gọi Agent khác và chờ kết quả thật. Không ghép chúng thành một scheduler.
Code có model fallback, memory ghi trực tiếp và nhiều Map/timer trong process;
không thêm owner-review/CAS/outbox/permission fences của TheDocAI vào sơ đồ
upstream. Registry metadata `requireApproval` không đủ để kết luận mọi tool
đều đi qua một approval gate. File upload trong WS được đưa tên vào content;
không tự khẳng định bytes ảnh/file đã được model đọc.

## OpenAgents Workspace

| Tiểu luồng | Source chính dưới root openagents | Nội dung đã đối chiếu |
|---|---|---|
| OA-BOOT / OA-API | `workspace/backend/app/pipeline_factory.py`, `routers/events.py` |Auth -> routing -> persistence; event post, identity attribution, receipts, commit/publish/notifications |
| OA-API dedup | `workspace/backend/app/services/message_delivery.py` |Workspace/sender/key identity, payload hash, PostgreSQL transaction advisory lock |
| OA-ROUTE | `workspace/backend/app/mods/workspace_mod.py` |Human/Agent/session checks, DM/private/personal/service/workflow/thread policies, target_agents sentinel |
| OA-ROUTE access | `workspace/backend/app/services/thread_agent_requests.py` |Global rights khác thread sharing/approval; không cấp quyền chỉ từ model routing |
| OA-API persist | `workspace/backend/app/mods/persistence.py` |EventRecord flush + router commit, channel activity, skip heartbeat |
| OA-DELIVERY external | `packages/agent-connector/src/adapters/base.js` |Polling/cursor/dedup, per-channel queues, pinned/history/shared context, stop generation, final correlation |
| OA-DELIVERY cloud | `workspace/backend/app/services/cloud_agent.py` |Provider chat/media, Yumi tool loop, same event pipeline reply, depth/DM guards |
| OA-COMPLETE | `workspace/backend/app/services/completion_routing.py` |Completed/in_reply_to/root validation, consumed keys, bounded router, permission recheck, next/ask/wait/stop |
| OA-CHOICE | `workspace/backend/app/routers/events.py` |Human recipient choice, dismiss/assign, revalidate latest root/grants/workflow |
| OA-APPROVAL | `workspace/backend/app/services/approvals.py`, `routers/approvals.py` |Saved allow/block/role policy, pending card/inbox, human resolution và subsequent routing |

Đây là full flow của **Workspace application và connector**, không phải hợp
nhất mọi network/mod/SDK thành một implementation duy nhất. External CLI có
engine/model/tools/history riêng; cloud Agent là đường chạy khác trong backend.
Completion routing chỉ chạy khi feature flag/channel/payload đủ điều kiện và
final có correlation đúng. `ask` chọn người cho việc đã được phép, khác `wait`
cần human input/permission và khác approval endpoint.

Các giới hạn được giữ đúng source: router failure thì wait; Stop-state lookup
trong `_agent_chat_stopped` lỗi lại fail-open; tool exactly-once không được suy
từ message idempotency/cursor. Approval chỉ chặn hành động khi Agent/runtime
thực sự dùng integration tương ứng; không mô tả như universal tool sandbox.

## Kiểm Chứng Và Giới Hạn

- Cả3 file qua PlantUML `-checkonly`, render `-tsvg` và `-tpng` bằng jar local
  của extension `jebbs.plantuml-2.18.1`; không tải PlantUML từ mạng.
- SVG được parse XML để kiểm kích thước/text nodes; cả3 PNG đã mở xem, có
  nội dung và section cuối, không phải ảnh trống hay screenshot lỗi cú pháp.
- Hash42 source files và HEADs được ghi để kiểm lại drift. Cú pháp/render đạt
  không thay cho việc chạy mọi model/tool/channel/permission race của upstream.
- Chỉ thêm tài liệu/preview/source manifest và đăng ký mục này trong generator
  inventory để lần sinh lại không làm mất index. Không sửa FE/BE, cổng, auth,
  `.env` hoặc migration; không tuyên bố đã triển khai thêm các gói UAG.
- Luồng ingest/book/video/RAG engine/consolidation/CLI engine sâu hơn được dẫn
  qua interface và note giới hạn; không tuyên bố đây là mọi dòng code của repo.

Lệnh kiểm/render, chạy từ root TheDocAI và thay đường dẫn jar nếu máy khác:

```powershell
java -Djava.awt.headless=true -jar C:/Users/THINKPAD/.vscode/extensions/jebbs.plantuml-2.18.1/plantuml.jar -checkonly docs/uml/reference_repos/*.puml
java -Djava.awt.headless=true -Xmx768m -jar C:/Users/THINKPAD/.vscode/extensions/jebbs.plantuml-2.18.1/plantuml.jar -charset UTF-8 -tsvg docs/uml/reference_repos/*.puml
java -Djava.awt.headless=true -Xmx768m -jar C:/Users/THINKPAD/.vscode/extensions/jebbs.plantuml-2.18.1/plantuml.jar -charset UTF-8 -tpng docs/uml/reference_repos/*.puml
```
