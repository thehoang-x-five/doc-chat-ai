# Đối chiếu kiến trúc Xiajiao IM và TheDocAI

Ngày khảo sát source và kiểm thử: **02/11/2026**.

## 1. Kết luận

Xiajiao hữu ích để tham khảo **trải nghiệm cộng tác Agent**: chat nhóm, chọn người
nhận, bàn giao công việc, trạng thái tool, chuỗi xử lý và điểm chờ xác nhận.
Không đề xuất thay P3, Memori hoặc Hybrid RAG của TheDocAI bằng implementation này.

Đây là ứng dụng một tiến trình cho người dùng/nhóm tin cậy, không phải nền tảng
nghiên cứu phân tích học liệu đa phương thức và quyết định học tập đã được kiểm chứng.
Các so sánh sản phẩm và nhãn “production-grade” trong README không thay cho bằng chứng.

## 2. Snapshot và phạm vi

- Repo: `C:/Users/THINKPAD/Documents/GitHub/xiajiao`.
- Commit: `b0b391ddda5e81d3229840cd0f122a7ac5ce159e`, 30/03/2026.
- `package.json` ghi `1.0.0`; thông điệp commit tài liệu nhắc v1.1.0. Khi đối chiếu
  dùng commit, không suy ra version runtime chỉ từ tiêu đề tài liệu.
- Không có `AGENTS.md` trong danh sách file được khảo sát. Đọc README, kiến trúc,
  entrypoint, routing, workflow, tool engine/registry, LLM, RAG, memory, storage,
  auth, MCP, HTTP tool, channel và scheduler liên quan.
- Node thử: `22.14.0`. Sao chép code cần kiểm vào Temp, cài dependency bằng
  `npm ci --omit=dev --ignore-scripts --no-audit --no-fund` theo package lock.
- Không sửa source repo gốc, không dùng key/tài khoản hoặc DB của TheDocAI.
- Không chạy toàn bộ UI/server hay model thật. Entry gốc bind `0.0.0.0` và gọi
  `killPortHolder` để giết tiến trình đang giữ port; không thực thi cơ chế đó trên
  máy có các dịch vụ khác. Các test/helper không cần chạy entrypoint.

## 3. Kiến trúc tổng thể

```text
Vanilla JavaScript UI
  -> HTTP REST: cấu hình, Agent, workflow, file
  -> WebSocket: chat, token, tool và tiến trình cộng tác
  -> Node HTTP/router trong một process
       -> Chat routing: @agent / @all / leader / chain
       -> Direct LLM hoặc gateway
       -> Tool loop + registry + MCP/HTTP custom tools
       -> Workflow và collaboration flow
       -> Memory + RAG
  -> SQLite WAL/FTS5 + JSON config + file workspace
```

Entrypoint hiện hành là `server/index.js`. `server.js` ở root chỉ là wrapper
legacy. Tài liệu nhắc `server/storage.js`, `server/test/` hoặc memory DB riêng
không hoàn toàn trùng snapshot: implementation chính nằm trong `server/services/`,
test trong `server/tests/`, và memory dùng `agent_memories` trong DB chung.

### Các loại trạng thái

| Thành phần | Cách giữ trạng thái được đọc |
|---|---|
| Messages và một số state | SQLite, WAL, FTS5 và migrations |
| Agent/model/settings | File JSON; có bộ đệm trong process |
| Prompt riêng Agent | `SOUL.md` trong workspace được cấu hình |
| RAG | `.rag-index.json` chứa vector, bảng FTS5 và cache trong RAM |
| Lượt LLM/workflow đang chạy | `Map` trong RAM |
| Collaboration flow | Theo dõi trong RAM; lưu snapshot khi hoàn tất/thất bại |
| Auth session | Bearer token trong `Map`, TTL bảy ngày |

Lưu kết quả workflow/flow không đồng nghĩa khôi phục chính xác lượt LLM/tool
đang chạy khi process chết. Không thấy cơ chế distributed lease/checkpoint/outbox
tương đương serving P3 trong các đường thực thi này.

## 4. Chat và cộng tác Agent

### Định tuyến

`chat.js` chọn Agent theo mention, tất cả thành viên, leader hoặc Agent đầu chuỗi.
`@all` gọi từng Agent cách nhau khoảng 500 ms nhưng không đợi toàn bộ kết quả của
Agent trước rồi mới gọi Agent sau. Đây không phải vòng hội ý có hợp nhất bằng chứng.

Không mention trong nhóm có chain sẽ chọn Agent đầu chain; trả lời xong có thể
truyền nội dung sang Agent kế tiếp. Prompt bàn giao mang đầu ra bằng văn bản, chưa
phải typed handoff với evidence IDs, dependency và tiêu chí nghiệm thu bắt buộc.

### Lượt LLM

```text
Agent/model/provider + SOUL
  -> recall memory + tìm RAG
  -> lịch sử gần đây + câu hỏi
  -> gọi model, stream token
  -> nếu tool_calls: thực thi, đưa kết quả về model
  -> tối đa 10 vòng tool, phát hiện 3 call liên tiếp giống nhau
  -> có thể gọi cuối không kèm tool để lấy văn bản
  -> lưu message, broadcast, kích hoạt bước kế tiếp
```

Có AbortController với timer 120 giây cho lượt direct text. Tool context không
truyền signal này vào mọi handler; không suy ra Stop sẽ hủy được mọi side effect.
Giới hạn vòng tool không giới hạn toàn cục số token, tiền và fan-out của các Agent con.

`call_agent` chặn tự gọi và giới hạn độ sâu. Nó vẫn dùng cùng dịch vụ LLM, channel
và registry; Agent “khác” không mặc nhiên là một sandbox hoặc người kiểm chứng độc lập.

### Workflow

Workflow là state machine tuần tự có bước Agent, điều kiện, branch, retry tối đa
ba lần, skip, quay lại bước trước và chờ xác nhận. Tổng vòng chạy giới hạn theo
`steps.length * 4`; bước Agent có timeout năm phút và chờ người dùng tối đa 30 phút.

`rollback` ở đây là **chạy lại bước trước**, không phải rollback database, công
cụ bên ngoài hoặc chi phí API đã phát sinh. Không phải typed DAG scheduler và
không có Critic claim–citation bắt buộc trước khi publish.

## 5. Tool, MCP và ranh giới tin cậy

Registry có schema, handler, risk/category, `requireApproval`, allow/deny theo
Agent. Có auto-discovery JS nội bộ/custom, HTTP tool và MCP qua stdio/HTTP.

**Khác biệt quan trọng:** `getToolsForAgent` lọc schema gửi cho model, nhưng
`executeToolCalls` tìm handler theo tên trong registry toàn cục. Trong helper được
đọc không có kiểm lại allow/deny, JSON Schema hay approval trước khi gọi handler.
Fixture đã xác nhận cả ba giới hạn; đây là probe tầng executor, không phải khai
thác API hay tài khoản thật.

HTTP custom tool cho cấu hình URL/header/body động. Nó cần thêm ràng buộc host,
redirect, mạng riêng và kích thước/timeout body nếu áp dụng vào dịch vụ nhiều tenant.
Timer hiện được clear sau khi nhận header, trước khi đọc hết body. Không kiểm thử
SSRF thực tế hoặc gọi vào mạng riêng trong khảo sát này.

MCP stdio có thể spawn command và kế thừa environment. Custom JS được require
trong process. Chỉ phù hợp plugin được operator tin cậy; không coi schema hoặc
nhãn risk là sandbox cho code tùy ý do người học tải lên.

## 6. Memory và RAG

### Memory

Ba loại semantic/episodic/procedural được lưu cùng content, tags, importance,
embedding và access metadata. Dedup cosine trên 0,85 có thể cập nhật bản có sẵn;
recall phối hợp vector, keyword, độ mới với half-life 30 ngày và importance.
Có giới hạn khoảng 1.000 memory/Agent và eviction theo batch.

Auto injection lấy một số memory liên quan/quan trọng vào system context. Scope
chính là `agent_id`, không phải hợp đồng bộ nhớ cá nhân theo authenticated user
của TheDocAI. `memory_write` lưu trực tiếp; không thay được pending facts và bước
duyệt của Memori. Phân loại memory cũng không chứng minh dữ kiện đúng.

### RAG

```text
Text/PDF có text -> parent/child chunks -> embedding + FTS5
Câu hỏi -> vector cosine + BM25 -> RRF(k=60)
         -> tùy chọn LLM rerank tối đa 20 candidate
         -> trả parent context, top_k, tổng context tối đa 2.000 ký tự
```

Mặc định RAG tắt, topK=3; child/parent mặc định 200/800 ký tự. Có hash để kiểm
thay đổi nguồn, giới hạn file/chunk và kiểm embedding model mismatch.

Giới hạn thực tế:

- `search` cần embedding model và query embedding trước khi tiếp tục; BM25 chưa
  là đường fallback độc lập khi embedding không có.
- Vector lưu JSON và so cosine bằng JavaScript, không phù hợp thay pgvector ở tải lớn.
- `shouldIndex` từ chối ảnh và Office, PDF scan bị từ chối ở nhánh trích text.
  Image generation/attachment không biến RAG này thành native multimodal ingestion.
- Context LLM chủ yếu ghép text; không có contract canonical page/bbox/cell/time
  citations và Critic như yêu cầu của TheDocAI.
- LLM rerank cộng điểm vào score gốc là heuristic, không phải xác suất câu trả lời đúng.

## 7. Các phát hiện cần tránh kế thừa

| Mức/phạm vi | Phát hiện | Cách xử lý nếu áp dụng |
|---|---|---|
| Cao, executor helper đã probe | Tool bị deny vẫn gọi được khi được truyền trực tiếp cho executor | Revalidate capability và scope tại execution boundary |
| Cao, executor helper đã probe | `requireApproval` chỉ là metadata ở đường này | Approval phải server-owned, ràng buộc action/input/version |
| Cao, workflow helper đã probe | Provider lỗi ở điều kiện trả `true`; câu “No, this is not true.” cũng trả `true` | Parse verdict typed, fail closed; không dùng substring làm gate |
| Vừa, source review | State đang chạy trong RAM, retry/rollback không đảo side effect | Lease/checkpoint/outbox và idempotency theo run/step |
| Vừa, source review | Model ID upstream lấy phần cuối sau `/` | Giữ mapping display/upstream riêng; không làm mất namespace model |
| Vừa, kiến trúc | Memory theo Agent và config dùng chung operator | Không thay personal memory hoặc tenant ACL hiện tại |
| Vừa, source review | Key model lưu qua `models.json`, khác mô tả SQLite trong tài liệu | Dùng secret store và scope provider đã có; không chép cách lưu key này |
| Vận hành | Entry có cơ chế giết process chiếm port và bind toàn interface | Không dùng trên serving host; chọn port khác, loopback trong thử nghiệm |

Các giới hạn này không tự chứng minh lỗi tương ứng đang tồn tại trong TheDocAI.

## 8. TheDocAI nên kế thừa

1. **Trace dễ hiểu:** hiển thị Agent đang làm việc gì, đầu vào/đầu ra công khai,
   tool đang chạy và lý do đang chờ; dùng event/schema P3 hiện có, không lưu CoT.
2. **Handoff rõ:** task, current result, evidence IDs, next role, tiêu chí hoàn
   thành và budget còn lại; không chỉ nối chuỗi output văn bản.
3. **Human checkpoint:** hỏi làm rõ hoặc xin duyệt đúng chỗ; resume từ dữ liệu
   đã lưu và scope hiện tại, không cho model tự tạo dấu “đã phê duyệt”.
4. **Agent profile có version:** prompt/capability cấu hình được trong whitelist;
   giữ bốn vai trò P3 và quyền tool cố định theo contract, không tùy ý require JS.
5. **Lịch học chủ động về sau:** chỉ nhắc/giao tác vụ theo lựa chọn của người dùng,
   qua job/outbox, timezone và chống lặp; không dùng cron để tự suy ra nhu cầu học.

Phần đáng làm trước là trace/handoff, phạm vi vừa ở API/schema/UI. Scheduler,
plugin runtime hoặc cộng tác nhóm mở là thay đổi lớn và không cần để chứng minh
trọng tâm nghiên cứu đa phương thức/ra quyết định cá nhân.

## 9. Kiểm chứng trong lượt này

- Ba file test upstream: **53 passed, 0 failed, 0 skipped** trên bản sao riêng.
- Sáu quan sát fixture: deny không được kiểm lại, approval metadata không được
  enforce, input type không được validate, condition lỗi fail-open, negated
  `true` bị hiểu sai, native ảnh/Office bị từ chối. Không gọi là sáu chức năng đạt.
- Không chạy AI/provider thật, browser E2E, upload toàn định dạng, benchmark,
  kiểm tải hoặc audit bảo mật đầy đủ. Không có URL app mới từ lượt khảo sát này.
- Test upstream dùng `--test-force-exit` đúng script project; kết quả không
  chứng minh mọi timer/socket đã tự cleanup.

Receipt và harness được lưu trong [evidence](evidence/2026-11-02/README.md).

## 10. Bản đồ source

Các đường dẫn tính từ root `xiajiao/`:

| File | Vai trò |
|---|---|
| `server/index.js`, `config.js`, `router.js` | HTTP/WS, cấu hình, bootstrap và dispatch |
| `server/services/chat.js`, `llm.js` | Định tuyến nhóm, context, provider, stream và chain |
| `server/services/workflow.js`, `collab-flow.js` | State machine và trace cộng tác |
| `server/services/tool-engine.js`, `tool-registry.js` | Tool loop, handler, schema và allowlist hiển thị |
| `server/services/tools/call-agent.js` | Gọi Agent con với depth cap |
| `server/services/http-tool-engine.js`, `mcp-manager.js` | Tool HTTP và bridge MCP |
| `server/services/memory.js`, `rag.js` | Memory, parent/child retrieval, fusion/rerank |
| `server/services/database.js`, `storage.js`, `server/migrations/` | SQLite, JSON và state |
| `server/middleware/auth.js`, `server/routes/auth.js` | Shared-role keys và bearer sessions |
| `server/services/task-scheduler.js`, `channel-engine.js` | Lịch chạy và tích hợp IM |

License root: **MIT**. Nếu sao chép code cần giữ thông báo bản quyền/giấy phép;
khảo sát không cấp quyền dùng provider hay dữ liệu bên thứ ba.
