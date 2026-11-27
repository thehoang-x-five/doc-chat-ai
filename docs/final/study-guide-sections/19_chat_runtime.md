<a id="chuong-19"></a>
## 19. Giải Phẫu Một Lượt Chat

### 19.1. Đọc sơ đồ như một chương trình có điều kiện

Chương này đối chiếu mã nguồn trong worktree ngày 26/11/2026, không xác nhận hệ thống đang phục vụ hay chất lượng model thật. Hai bản đồ chính là `docs/uml/06_chat_full_flow.puml` và `docs/uml/surfaces/01_default_chat_architecture.puml`; nhánh Agent đối chiếu thêm `docs/uml/07_agent_full_flow.puml`. Sơ đồ kiến trúc cho biết trách nhiệm; sơ đồ hoạt động cho biết điều kiện chuyển bước. Không phải mọi ô đều chạy trong mỗi request.

Hãy theo ví dụ giả định: người dùng chọn học liệu A rồi hỏi “Theo tài liệu A, cache hoạt động thế nào?”. Đây không phải kết quả thực nghiệm. Ta lần lượt theo dấu câu hỏi, phạm vi nguồn, bản nháp, bằng chứng và bản ghi đã lưu. Nếu đổi thành câu chào, yêu cầu tạo quiz hoặc chọn Agent, đường đi sẽ rẽ sớm.

Ba khái niệm cần tách: **context** giúp hiểu cuộc trò chuyện; **evidence** cung cấp căn cứ có xuất xứ; **publication** quyết định nội dung nào được công bố. Một câu trả lời trước đây nằm trong context không tự trở thành evidence cho lượt mới. Một bản nháp đã sinh xong cũng chưa phải câu trả lời được phép lưu và phát hành.

### 19.2. Từ nút Gửi đến quyền sở hữu một request

Điểm bắt đầu là `fe/src/routes/Chat.tsx:handleSend`. Hàm đọc input, workspace, lựa chọn học liệu, model, ảnh và Agent hiện tại. Input trống, đang gửi, workspace lệch hoặc lựa chọn học liệu rỗng làm thao tác dừng tại FE. Nếu chưa có conversation, FE tạo phòng trước; stream chính không phải cuộc gọi hỏi đáp vô trạng thái.

`fe/src/lib/chatTurnControl.ts:beginChatTurn` nhận quyền sở hữu một lượt trước khi ghi các bubble lạc quan vào cache. Nó tạo `AbortController` và nonce `idempotencyKey`, đồng thời từ chối lượt chồng lên transport đang được giữ. Bubble có ID tạm chỉ biểu thị thao tác người dùng, chưa chứng minh PostgreSQL đã lưu.

`fe/src/lib/chatTurnControl.ts:executeChatTurn` dùng chung cho Send/Edit, gắn nonce và signal của lượt, rồi bọc callback bằng kiểm tra ownership/session. Vì vậy, callback đến muộn từ request đã bị thay thế không được tùy tiện cập nhật giao diện. Chat chính và chat nổi dùng chung controller, không có hai hợp đồng gửi riêng.

Người mới nên phân biệt hai chống trùng: FE ngăn gửi chồng trong trình duyệt; BE vẫn cần khóa vì người dùng có thể mở nhiều tab hoặc gửi HTTP trực tiếp.

### 19.3. Đọc payload thật, không đoán từ tên biến FE

`fe/src/lib/api.ts:ApiClient.sendMessageStream` gửi `POST /api/v1/chat/stream`, JSON và `Accept: text/event-stream`. `hasImage`, `imageData`, `imageMimeType` trong TypeScript được đổi thành `has_image`, `image_data`, `image_mime_type` trên HTTP. Không chép nguyên tên camelCase từ ghi chú PUML thành payload API.

Một payload minh họa, không phải lệnh cần chạy:

```json
{
  "question": "Theo tài liệu A, cache hoạt động thế nào?",
  "workspace_id": "11111111-1111-4111-8111-111111111111",
  "conversation_id": "22222222-2222-4222-8222-222222222222",
  "document_ids": ["33333333-3333-4333-8333-333333333333"],
  "execution_mode": "auto",
  "agent_variant": "p3",
  "image_generation_mode": false,
  "idempotency_key": "example-turn-0001"
}
```

`server/app/schemas/chat.py:ChatStreamRequest` bắt buộc câu hỏi 1-10.000 ký tự và UUID workspace/conversation; `top_k` mặc định 5, trong 1-20. `extra="forbid"` từ chối field ngoài schema, gồm cờ mode nguồn đã loại bỏ. Agent phải có cả `agent_id` và `agent_revision` nguyên dương. `MessageCreate` dùng `content` thay `question` cho Edit. Schema hợp lệ chỉ chứng minh hình dạng request, chưa chứng minh quyền đọc UUID đó.

Đặc biệt, schema nhận cả `None` và `[]`, nhưng `ChatPipeline._stream_with_context` chuẩn hóa `document_ids=[]` thành `None`. Vì vậy, ở ordinary Chat hiện tại, `[]` không phải lệnh “cấm đọc tài liệu”; retrieval có thể tìm trong workspace được phép. FE chặn lựa chọn rỗng là một lớp khác. Ghi chú `document_ids=[]` trong sơ đồ surface không được dùng để phủ nhận normalization này; Notebook page-only và nguồn actor còn có ràng buộc riêng.

### 19.4. Ba tầng “mode” dễ nhầm nhất

Không có selector ba mode nguồn cũ trong Chat hiện hành. `Chat.tsx:handleSend` gửi `executionMode: 'auto'`, `agentVariant: 'p3'`; không vì vậy mà mọi câu đều chạy P3.

| Tầng | Giá trị và ý nghĩa |
| --- | --- |
| HTTP `execution_mode` | `auto`, `fast`, `rag`, `multi_agent`: yêu cầu định tuyến |
| Capability runtime | `standard`, `research`, `independent`: chọn bộ thực thi; Notebook có adapter riêng |
| Workflow variant | `p0`-`p3`: biến thể của workflow nghiên cứu cố định |

`server/app/services/agentic/request_router.py:ComplexityRouter.route` dùng quy tắc xác định, không gọi LLM để chọn route. Khi Auto: câu xã giao đi `fast`; điểm phức tạp từ 4 đi `multi_agent`; còn lại đi `rag`. Nhiều bước cộng 3, nhiều nguồn/kiểm chứng/đầu ra phức tạp cộng 2 theo từng nhóm quy tắc. Đây là heuristic, không phải phép đo trí thông minh của câu hỏi.

Trong `server/app/services/conversation/chat_pipeline.py:ChatPipeline._stream_with_context`, source-only ép P3; snapshot Agent/nhóm ép đường Agentic. `server/app/services/conversation/turn_runtime.py:select_turn_capability` ưu tiên `independent` khi có Agent/nhóm, chọn `research` cho source-only hoặc research không bị Study/tạo ảnh giữ lại, còn lại `standard`. Chữ “workflow” ở đây cần nói rõ workflow nào; không đồng nhất research DAG với nhóm Agent.

### 19.5. Cửa API: xác thực, hạn mức, khóa và provider scope

`server/app/api/v1/chat.py:stream_query` nhận user qua `get_current_user`, kiểm membership workspace bằng `check_workspace_access`. Sau đó `_check_rate_limit` giới hạn 3 stream đồng thời/user, 20 request/phút/workspace, 30/phút/IP. Redis dùng bộ đếm chung; khi Redis lỗi có fallback nội bộ process, không còn bảo đảm hạn mức toàn cụm tương đương.

`_acquire_conversation_write_lock` lấy advisory lock PostgreSQL dùng chung với Edit. Hiểu đơn giản: cùng một phòng chỉ một thao tác ghi Send/Edit được giữ khóa tại thời điểm đó. Nếu phòng bận, HTTP 409 và không khởi động pipeline; vượt hạn mức trả 429. `_get_cloudcode_account_scope` lỗi có thể trả 503 trước stream.

Generator tạo `AsyncSessionLocal` riêng suốt vòng đời SSE, đặt context user/provider rồi gọi `ChatPipeline.stream_response`. Session này không dựa vào tuổi thọ ngắn của dependency HTTP. Khối `finally` giải phóng provider context, khóa phòng và slot stream, kể cả hủy.

`server/app/services/conversation/turn_runtime.py:TurnScope` là scope bất biến; `TurnRuntime.execute` kiểm cancel/validation và đóng capability khi kết thúc. Runtime chung không phải singleton chứa history mọi người, không cấp quyền tool, cũng không tự quyết định transaction công bố.

### 19.6. Lưu USER, chống trùng, cache và kiểm đầu vào

`ChatPipeline._stream_with_context` kiểm conversation tồn tại, workspace khớp và user xác thực; resolve snapshot Agent/nhóm theo quyền/revision trước khi thực thi. Memori phải thuộc người gửi hiện tại, không lấy mặc nhiên `conversation.created_by` làm chủ ký ức.

Pipeline thử khóa xử lý Redis trước khi thêm USER mới. Request đang chạy trả `DUPLICATE_IN_FLIGHT`; Redis không sẵn sàng thì code ghi nhận và tiếp tục, không hứa exactly-once tuyệt đối. USER được commit sớm cho Send; Edit tái sử dụng USER cũ. Vì vậy có thể còn câu hỏi đã lưu dù chưa có answer thành công.

Answer cache khác khóa đang xử lý. `ChatPipeline._build_dedup_cache_query` băm câu hỏi, kèm conversation, anchor, model, nguồn, ảnh và phiên bản policy. Cache hit tạo/lưu answer từ cache, khôi phục citation hợp lệ và vẫn kiểm output safety; không phải lần suy luận độc lập. Study side effect, Agent/nhóm và source-only không dùng shortcut answer cache này.

Khi không hit cache, input guardrails chạy trước shortcut intent; sau đó `SafetyChecker.check_pii` tạo query đã che PII cho downstream. USER gốc đã được lưu trước, nên “che trước model” không có nghĩa “không lưu input gốc”. Checker lỗi với `fail_open=false` trả lời an toàn, không gọi model downstream; lượt bị chặn không được xếp AI summary/title/memory nền.

### 19.7. Các lối ra sớm của standard

Sau quyết định capability, chỉ nhánh standard mới tiếp tục các shortcut tương ứng trong `ChatPipeline._stream_with_context`. Câu chào/xã giao có direct response đi thẳng đến save, không bắt buộc tìm chunk. Nhánh conversational dùng lịch sử/bộ nhớ để trả lời trao đổi, không giả citation tài liệu.

Lệnh tài liệu hoặc Study tường minh được nhận diện trước intent classifier LLM. `server/app/services/tools/function_calling_service.py:FunctionCallingService.process_question` định tuyến và thực thi tool. Không phải câu nào chứa chữ “quiz” cũng là lệnh tạo quiz; nhánh này có guard cho câu định nghĩa, ví dụ và phủ định.

Có ba kết quả khác nhau. Metadata tool như đếm/liệt kê tài liệu có thể trả lời ngay với provenance `workspace_database`, không bịa Chunk citation. Context tool như đọc chunk giữ evidence chuẩn rồi tiếp tục sinh/kiểm answer; không truy hồi, recall và rerank lại vô ích. Study tạo Job bền vững, trả thông tin theo dõi; queued chưa có nghĩa quiz hoặc học liệu đã hoàn tất.

`ChatPipeline._should_run_tools` bỏ lớp document/Study tools khi `image_generation_mode` bật. `function_registry.py` còn trong repo nhưng không phải executor Chat hiện hành. Với ví dụ cache trong tài liệu A, nếu không khớp lệnh tool hoặc shortcut, ta mới đi tiếp xương sống RAG.

### 19.8. Chuẩn bị context mà không biến ký ức thành nguồn

`server/app/services/conversation/context_service.py:ContextService.build` kiểm scope, chỉ đọc lịch sử đúng user/phòng/workspace và trước anchor của lượt. Nó chọn recent messages, summary có lineage hợp lệ và episode cũ liên quan; bundle bất biến có receipt chứa ID/hash/revision. `ContextService.validate` kiểm lại khi ghi để ngăn dùng context đã thay đổi.

Lịch sử cũ được bỏ citation marker trước khi tái dùng. Nếu lượt trước viết `[2]`, số đó chỉ có nghĩa trong bộ nguồn cũ. Khi người dùng hỏi “giải thích ý trên”, context giúp xác định chủ đề; retriever vẫn phải tìm evidence hiện hành cho claim tài liệu mới.

RAG standard còn recall memory, Memori và graph theo scope; exact tool context bỏ recall không cần thiết. Edit bỏ memory/cache và summary có thể bắt nguồn từ tương lai của nhánh đang sửa. `server/app/services/core/context_budget.py:ContextBudgetManager` phân bổ context với mức 8.000 ở call site, nhưng chunk/summary còn được ghép ở bước sau. Không diễn giải con số này thành chứng minh toàn bộ prompt cuối luôn dưới 8.000 token.

Bộ nhớ giúp biết sở thích hoặc mục tiêu; graph có thể giúp tìm quan hệ. Chúng không tự có quyền đứng trong danh sách `[Source N]` như một đoạn tài liệu đã kiểm.

### 19.9. RAG: từ câu hỏi đến tập đoạn trích có danh tính

`server/app/services/rag_patterns/orchestration/evidence_first.py:EvidenceFirstRAGOrchestrator.build_plan` chọn tối đa hai pattern tương thích, không tự truy hồi hoặc gọi LLM ở pha lập kế hoạch. Pattern xử lý cùng evidence đã lấy, không được tự tạo answer cuối. Planning lỗi có đường legacy/degraded, không phải mọi request luôn chạy đúng một pattern cố định.

`ChatPipeline._retrieve_hybrid_chunks` gọi hybrid retrieval; `server/app/services/search/hybrid_retriever_service.py:HybridRetriever.retrieve` phối hợp vector, lexical và graph theo đường truy xuất, hợp nhất bằng RRF. RRF cộng đóng góp theo thứ hạng, không biến score thành xác suất đúng. `BM25Index._search_postgres_fts` cho thấy lexical dùng PostgreSQL FTS, không nên chỉ đọc tên lớp rồi kết luận luôn dùng BM25 Python.

Call site lấy pool ứng viên `min(60, max(20, top_k*3))`. Nguồn yếu/rỗng kích hoạt retry query gốc nếu đã đổi, rồi step-back có giới hạn; các lần dùng chung deadline retrieval, mặc định 60 giây trong config. Mở rộng câu hỏi không mở rộng ACL hoặc tự chuyển sang web. Hết ladder được ghi nhận; policy sau đó quyết định giới hạn trả lời.

Điều kiện yếu ở ladder là top score chuẩn hóa dưới 0,30. Graph chỉ bật theo routing kênh; graph timeout ghi degraded, không mặc nhiên làm mất kết quả vector/FTS. Nếu chính hybrid lỗi, `_retrieve_hybrid_chunks` còn fallback vector. Đây là suy giảm có ghi nhận, không được báo đã chạy đủ mọi kênh thành công.

`ChatPipeline._filter_persistable_citations` loại chunk giả/mất; rerank chọn tập liên quan và đa dạng, lỗi giữ thứ tự fused, tool/native-table có thể giữ thứ tự riêng. Sau lọc cuối mới đánh `display_index`. Graph text không có Chunk chuẩn không được “đúc” UUID giả để thành citation.

### 19.10. Sinh bản nháp rồi kiểm, không phát raw token ngay

`server/app/services/generation/prompt_builder.py:PromptBuilder.build_rag_prompt` ghép câu hỏi, context và nguồn; call site thêm hợp đồng chỉ dùng `[1]..[N]`. `TurnRuntime.completion_stream` nhận history giới hạn và query, sinh bản nháp; regex giữa stream chỉ phát hiện dấu hiệu secret/PII/độ dài, không chứng minh đúng ngữ nghĩa.

Điểm dễ đọc sai PUML: token được yield bên trong `_stream_with_context`, nhưng `ChatPipeline.stream_response` bên ngoài **buffer** token và `replace_response`, giữ lại citation/metadata/warning. Browser không mặc nhiên nhìn thấy từng mảnh provider vừa sinh. Progress vẫn phát; văn bản được giải phóng tại ranh giới `saved` sau kiểm safety. Edit còn có ranh giới commit riêng ở API.

Sau sinh, nhánh RAG thử hallucination, grounding, số liệu, alignment; corrective revision dùng cùng evidence và được kiểm lại. Một số checker có thể lỗi rồi được ghi nhận/bỏ qua, nên không gọi mọi score là hard gate. Publication dựa thêm policy evidence riêng.

`server/app/services/conversation/evidence_review.py:review_answer` cùng `server/app/services/conversation/evidence_policy.py:publish_answer` phân biệt supported/partial/missing/conflict/unavailable/error. Retrieval hỏng khác retrieval rỗng; reviewer hỏng khác tài liệu thiếu thông tin. Không có căn cứ thì không được lấp số liệu riêng bằng kiến thức model.

### 19.11. Workflow P0-P3: bốn vai trò, không phải bốn actor tùy ý

Khi capability là research, `ChatPipeline._stream_agentic_response` chọn `server/app/services/agentic/workflow_engine.py:AgenticWorkflowExecution`, tạo execution context và budget. Workflow có các vai trò cố định:

- `server/app/services/agents/coordinator_agent.py:CoordinatorAgent.create_plan`: chọn chiến lược và khai báo bước/phụ thuộc bằng code; không phải một LLM lead tự tuyển đồng đội. Bước synthesize được engine thực hiện qua `_draft`.
- `server/app/services/agents/evidence_agent.py:MultimodalEvidenceAgent`: điều phối tool lấy evidence, giữ locator và xuất xứ đa phương thức.
- `server/app/services/agents/learning_decision_agent.py:LearningDecisionAgent`: chỉ tham gia P2/P3 khi có yêu cầu quyết định học tập phù hợp; source-only không tự gọi learner để bù thiếu nguồn.
- `server/app/services/agents/critic_agent.py:CriticVerificationAgent`: kiểm claim/citation và quyết định học tập thuộc phạm vi của nó.

| Variant | Khác biệt cần nhớ |
| --- | --- |
| P0 | Thu evidence, draft, citation gate; không có vòng Critic như P1-P3 |
| P1 | Thêm Critic và retrieve-more/revise có giới hạn |
| P2 | Thêm nhánh learner có điều kiện, acquisition tuần tự |
| P3 | Typed DAG; evidence/learner có thể acquisition song song, draft rồi Critic vẫn có thứ tự |

`server/app/services/agentic/plan_validator.py:PlanValidator.validate` kiểm dependency, chu trình và capability; `DagScheduler.claim_ready` chỉ nhận việc đủ phụ thuộc. Source hiện gọi validator cho cả plan các variant, không chỉ P3. Chữ Planner trên sơ đồ nên được hiểu theo vai trò lập kế hoạch này, không đồng nhất trưởng nhóm independent.

### 19.12. Evidence, Critic và quyền từ chối kết luận

`AgenticWorkflowExecution.stream` canonicalize evidence, draft theo danh sách đánh số rồi chia claim để kiểm. Critic có thể accept, retrieve_more, revise hoặc refuse. Mỗi lần thêm evidence/sửa answer cần kiểm lại claim cuối và còn step/tool/token/time/cost budget; không có vòng “sửa đến khi đúng” vô hạn.

P0 có citation contract không đồng nghĩa đạt mức kiểm chứng P1-P3. Với P1-P3, marker thuộc nguồn có thật vẫn chưa đủ: nguồn phải hỗ trợ đúng claim. Nhận xét “không tìm thấy trong đoạn trích” không cho phép nâng thành “toàn tài liệu không có”. Answer hỗn hợp có thể giữ claim gốc đã được hỗ trợ, nhưng không vượt veto về conflict, contract hoặc outage.

Kiến thức khái quát không bị cấm toàn bộ. `publish_answer` cho phép background phù hợp khi không yêu cầu nguồn riêng/cập nhật; phần assistance có kiểm riêng, không bịa sự kiện riêng hoặc thời sự. `source_constraint="source_only"` thì không được lách bằng background/web; schema cũng chặn ảnh và yêu cầu tối thiểu bốn bước khi khai báo budget.

Các token limit là ngân sách, không phải thước đo chất lượng. Config hiện có input cộng dồn 32.000, output cộng dồn mặc định 10.000; không lấy ghi chú “5.000 toàn cục” cũ trong PUML làm hằng số mọi nhánh.

Ngay cả confidence cao hoặc `PatternMonitor` nhận tham số tên `accuracy` cũng không phải accuracy đã đo. Metadata ghi rõ heuristic, không xác suất đúng. Khi chỉ trích lại nguyên văn lời người dùng hoặc lịch sử, `review_answer` có literal-reference receipt riêng; lời được trích không nhờ vậy trở thành sự thật tài liệu đã xác minh.

### 19.13. Independent là đường thực thi khác dù dùng chung cửa Chat

Nếu có snapshot Agent/nhóm, `_stream_agentic_response` đổi execution class sang `server/app/services/agentic/actor_execution.py:IndependentAgentExecution`, không gọi P3 để đóng giả Agent. `AgentActor.run` chọn typed action theo model, grants, skill và history riêng. Chọn Agent không cấp quyền mọi tool và không mặc nhiên ép source-only.

Nhóm có coordinator đã lưu làm lead, kể cả khi người dùng gọi một thành viên khác. `server/app/services/agentic/team_scheduler.py` và `team_task_store.py` quản lý task/dependency/claim; worker có session và context riêng, chia ngân sách root, không mỗi worker thêm 32.000. Public work của đồng đội là context có tác giả, không phải evidence miễn kiểm.

So sánh nhân quả: research biết trước loại vai trò và dependency template; independent để actor chọn hành động trong phạm vi được cấp. Hai bên dùng chung TurnRuntime và có publication adapter chung ở một số điểm, nhưng không chia mutable private history hay hợp nhất quyền nhóm.

Notebook cũng không phải conversation Chat ẩn: `server/app/api/v1/notebook_assistant.py` dùng page/thread/revision riêng. Việc PUML tổng hợp cả bốn surface không cho phép mang hợp đồng memory, Stop hoặc persistence của một surface sang surface khác.

### 19.14. Finalization: lưu answer không chỉ là INSERT một chuỗi

Standard RAG lưu `Message` và Chunk-backed `Citation` trong cùng transaction nhánh answer; lỗi trả `CHAT_PERSISTENCE_FAILED`. USER đã lưu trước không cùng một transaction từ đầu. `_commit_or_flush` chọn commit cho Send, flush cho Edit: flush gửi SQL trong transaction, chưa công bố bền vững ra ngoài như commit.

Research/independent đi `server/app/services/agentic/finalizer.py:AgenticResultFinalizer.finalize`. Nó khóa run, kiểm scope/snapshot/model contract và nguồn liên quan, tái kiểm quyền/context theo nhánh, rồi liên kết `AgentRun.response_message_id` với Message. Citation chỉ lưu FK khi Chunk hợp lệ; nguồn công khai không có Chunk được giữ bằng metadata `agent_citations` theo hợp đồng tương ứng.

Finalizer công bố Message, citations, terminal run/outbox cùng các staged domain rows liên quan. Nếu run đã có response, nó trả kết quả đã final hóa thay vì tạo answer thứ hai. Đây là tính idempotent của publication, không chứng minh provider chưa từng chạy trùng.

`server/app/services/agentic/outbox_dispatcher.py:WorkflowOutboxDispatcher.dispatch_once` chuyển event đã lưu sang Redis, retry có giới hạn/dead-letter. Retry chuyển event không phải retry AI. `completed(status=refused)` là workflow đã kết thúc bằng từ chối có kiểm soát, không phải đã trả lời đầy đủ.

### 19.15. SSE và đọc lại: ba mốc không được gộp

`server/app/services/conversation/chat_pipeline.py:StreamEvent.to_sse` đóng gói `event:` và JSON `data:`. `fe/src/lib/api.ts:ApiClient.consumeChatStream` đọc buffer, phân dispatch callback; gặp `error` ghi nhận lỗi, cancel reader và ném lỗi. HTTP thành công chỉ mở được stream, chưa chứng minh nghiệp vụ thành công.

`progress` là tiến độ; `token` là nội dung được nhánh cho phép phát; `citations` là danh sách nguồn; `metadata` chứa model/quality/provenance. `saved` xác nhận Message theo ranh giới transaction; `done` chỉ kết thúc pipeline. Một thông báo lỗi cũng có thể được lưu rồi mới phát `error`, nên có `saved` không đồng nghĩa answer đúng hoặc task thành công. Agent còn có `run_started`, `step_started`, `evidence_found`, `verification`, `replanned`, `completed/failed`.

`Chat.tsx:handleSend` ghi nhận saved ID rồi GET messages để đối soát, thay cache bằng lịch sử server. Không tùy tiện ghép bubble USER tạm vào nhánh Edit đã thay. `fe/src/utils/citationParser.ts:canonicalizeCitationOrder` đổi số hiển thị theo lần xuất hiện đầu, vẫn giữ danh tính chunk. `paragraph_citations` dựa overlap chỉ là tín hiệu phụ, không tạo quyền gắn một nguồn chưa được cite.

### 19.16. Stop, disconnect và reload không phải một thao tác

`fe/src/lib/chatTurnControl.ts:stopChatTurn` kiểm ownership trước khi dừng. Không biết independent root thì có thể hủy transport hiện hành; khi có root cần server ACK. Lỗi ACK giữ khả năng thử lại, không giả báo đã dừng. HTTP 409 được đối soát root terminal để xử lý cuộc đua “vừa hoàn tất trước lệnh Stop”.

`server/app/services/agentic/lifecycle.py:stop_independent_run` kiểm owner/membership/phòng dưới khóa, hủy root và child đang mở cùng outbox. Endpoint Stop này dành cho independent, không lấy run research P3 để gọi thay. Stop/disconnect đóng iterator và chặn publication muộn theo nhánh; không cam kết nhà cung cấp bên ngoài đã ngừng compute/billing.

`server/app/services/conversation/turn_runtime.py:bounded_turn_stream` giới hạn first item, idle và tổng thời gian, đóng iterator trong `finally`. Config Chat mặc định lần lượt 90/45/180 giây; đó là cấu hình source, không đo serving. `chat.py:stream_query` có thể lưu notice cancelled nếu đã có USER mà chưa save assistant.

`fe/src/lib/hooks/useMessages.ts:useChatRunControl` đọc snapshot/cursor event khi reload/reconnect; `replayChatRunEvents` phân trang, dedup ID, giữ sequence. Nó không POST lại prompt, không tự tiếp tục model/tool. Khôi phục giao diện khác khôi phục thực thi.

### 19.17. Edit là thay nhánh nguyên tử, không xóa trước rồi cầu may

`fe/src/lib/api.ts:ApiClient.editMessageStream` gửi PUT đến `/api/v1/chat/conversations/{id}/messages/{message_id}/edit`. `server/app/api/v1/chat.py:edit_message_and_reprocess` kiểm target thuộc phòng và role USER, lấy cùng write lock, snapshot danh sách ID phía sau target. Nhánh cũ vẫn nằm trong DB trong khi sinh replacement.

Pipeline nhận `user_message_id`, cắt history trước target, dùng flush-only và gắn `edit_staged`; không tạo USER thứ hai. Bản nháp có thể đã xuất hiện tạm trên UI nhưng chưa thay lịch sử bền vững. API giữ `saved` và terminal `completed` để chưa công bố sớm.

Khi có `saved` cộng `done`, không thấy `error/failed`, hàm lồng `finalize_edit` so sánh nhánh hiện tại với snapshot. Đây là CAS: chỉ đổi khi trạng thái vẫn đúng như lúc bắt đầu. Nó cập nhật USER, xóa đúng các ID nhánh cũ, bỏ staged flag, xử lý summary và commit replacement cùng dữ liệu staged. Study chỉ dispatch sau commit.

Nếu lỗi, Stop hoặc mất kết nối trước thành công, cleanup rollback, phục hồi target, xóa assistant staged; FE phục hồi `messagesBeforeRequest`. Không tuyên bố xóa cả branch ngay khi bấm Edit. Sau commit rồi mới mất mạng, phải đọc lại history; mất ACK không tự đảo ngược transaction đã commit.

### 19.18. Ảnh, tệp, hậu xử lý và cách tự kiểm chứng

Ảnh upload được `server/app/schemas/chat.py:_validate_chat_image` kiểm base64/MIME/signature/kích thước. Standard có vision riêng; research có thể tạo observation Evidence từ ảnh; Agent cần grant của recipient. Tạo ảnh cần cờ tường minh, không chỉ câu có chữ “vẽ”. Vision và image generation là hai hành động khác nhau, không giả ảnh user thành Document/Chunk.

Case “chỉ upload ảnh” trong PUML không xóa điều kiện input: `ChatStreamRequest.question` vẫn không được rỗng, `handleSend` vẫn chặn input trắng. Đây là khác biệt giữa tình huống ý tưởng và request hợp lệ hiện hành.

Web trong PUML là backend tùy chọn, không phải CTA hiện hành của Chat. `web_research_id` tham chiếu pack đã có consent và scope; không tự gửi history/tài liệu riêng ra Internet. Với ordinary text có pack, pipeline chọn standard RAG; source-only/ảnh/Edit không được dùng pack để vượt giới hạn. Không suy từ code legacy rằng UI tìm web cần được khôi phục.

`server/app/services/study/document_file_repository.py:stage_answer_document` đóng gói câu trả lời đủ điều kiện; `export_source` lấy saved source ID, không tin replacement text client. MD/TXT/CSV/JSON/DOCX/XLSX/PDF/PPTX không đồng nghĩa chạy script model. Tệp kiểm lineage/quyền khi đọc lại; lỗi generation/review không tự biến thành tài liệu thành công. Study/media có worker/lifecycle riêng.

`server/app/services/conversation/document_answer_repair.py:repair_document_answer` chỉ thử tối đa một draft mới cùng model/evidence khi partial đủ điều kiện và còn budget, rồi review mới; chỉ nhận candidate supported. Không repair trên review outage, source-only hoặc lỗi identity/contract. Xuất tệp không phải cách bỏ qua gate nội dung.

`ChatPipeline._emit_saved_and_schedule_summary` xếp summary/title; chỉ khi có tín hiệu bền vững phù hợp mới xếp Memori extraction. Candidate là pending, chưa recall cho tới khi duyệt. Queue thành công không chứng minh worker/model đã hoàn tất.

Cuối cùng, đánh dấu lịch sử ngay cạnh điều cần học: PUML còn “stream-first”, disclaimer policy cũ và câu tuyệt đối về actor interruption. Source hiện buffer publication; policy scores không tự nối disclaimer; `server/app/services/agentic/actor_recovery.py:suspend` và `actor_wait.py:submit_reply` có recovery/continuation tường minh theo checkpoint, không replay side effect bất định. `server/app/queue/tasks/agentic.py:_resume_agent_run` vẫn tách fixed P3 recovery, chặn Edit/dynamic actor bị phát lại như DAG.

Tự luyện bằng bốn thay đổi ví dụ: bỏ nguồn; ép source-only; chọn Agent; sửa USER cũ. Với mỗi trường hợp, ghi route, context/evidence được phép, chủ transaction và điều kiện dừng. Đọc assertion trong `server/tests/chat_flow_contract.py` và `server/tests/test_unified_chat.py`; test văn bản source không thay live acceptance. Audit này không chạy AI, không truy vấn hay biến đổi DB, và không tạo số liệu benchmark mới.
