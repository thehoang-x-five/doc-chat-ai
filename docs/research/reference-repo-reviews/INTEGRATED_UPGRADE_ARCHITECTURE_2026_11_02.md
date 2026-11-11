# Kiến trúc nâng cấp TheDocAI tích hợp năm repo tham khảo

**Điều hướng:** [Bảng kế hoạch chung](../../README.md#bảng-điều-hướng-kế-hoạch) ·
[Plan triển khai](../../IMPLEMENTATION_PLAN.md) ·
[Checklist 644 mục cũ](../../reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md).

**Ngày đối chiếu:** 02/11/2026. **Trạng thái:** TARGET / PROPOSED, chưa triển khai bởi báo cáo này.

**Ưu tiên hiện hành 11/11:** [plan chính revision3.3](../../IMPLEMENTATION_PLAN.md)
và [review tích hợp mục12](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#12-hợp-nhất-ngữ-cảnh-nhóm-và-provenance-1111)
thay các giả định lịch sử bên dưới. Agent có runtime/session/model riêng, không
ép chuỗi bốn vai; FE phục vụ chỉ còn `fe/`, `frontend/` đã gỡ. Có group-local
assignment và curated public-answer whiteboard; các UAG khác còn mở. Giữ DeepTutor;
chỉ xóa xiajiao/openagents sau hoàn thành kế thừa và archive sửa local.

Đây là bản thiết kế tổng hợp sau khi đọc năm báo cáo khảo sát và đối chiếu các đường source liên quan trong DeepTutor, Xiajiao, OpenAgents, OpenKB, Multimodal-Video-RAG và TheDocAI. Năm báo cáo gốc được giữ nguyên làm hồ sơ nguồn; tài liệu này thống nhất quyết định kiến trúc và thứ tự triển khai, không cộng kết quả kiểm thử upstream thành kết quả tích hợp.

Bổ sung [khảo sát FE và kế hoạch workspace thống nhất](FRONTEND_UNIFIED_WORKSPACE_PLAN_2026_11_02.md)
để triển khai trải nghiệm theo từng phase. Tài liệu FE đối chiếu contract client hiện tại;
mode/capability mục tiêu bên dưới không đồng nghĩa selector hoặc API đó đang được FE sử dụng.

**Cập nhật ưu tiên 02/11:** [Plan triển khai chính revision 2.0](../../IMPLEMENTATION_PLAN.md)
thay thứ tự phase cũ: xây Agent động và Chat thật trên `fe/` trước, cộng tác,
memory/knowledge, đa phương thức, learning/research tiếp theo; nghiệm thu tổng
và benchmark sau tích hợp. Các phần TARGET bên dưới không trở thành đã triển khai
do cập nhật plan. UI `fe/` đã port riêng; `frontend/`/default deployment vẫn được giữ.

Ảnh UI nhóm Agent người dùng gửi tiếp ngày 02/11 được quy về mục 3.1 của plan:
conversation header/@mention, Tệp nguồn/Agent soạn, Nhiệm vụ và Ngữ cảnh nhóm.
Đây là view trên record có quyền thật, không raw filesystem hoặc mock dialogue;
lịch chạy cần contract riêng sau mốc cộng tác, không là capability đã triển khai.

## 1. Kết luận thiết kế

Hướng nâng cấp phù hợp là **một hội thoại đa tác tử có Supervisor điều phối, truy xuất theo cấu trúc tri thức và bằng chứng đa phương thức, kết nối với vòng hỗ trợ học tập cá nhân**.

Không ghép năm ứng dụng thành năm dịch vụ bắt buộc. TheDocAI tiếp tục sở hữu tài khoản, workspace, phân quyền, provider/model, dữ liệu gốc, bộ nhớ cá nhân, job, phê duyệt và xuất bản kết quả. Kế thừa có chọn lọc giao thức, thuật toán và thành phần; không thay toàn bộ nền tảng đang có.

| Repo | Đóng góp vào kiến trúc mục tiêu | Không áp dụng nguyên trạng |
|---|---|---|
| Xiajiao | Hội thoại nhóm, Agent giao nhiệm vụ cho Agent khác, giao diện luồng cộng tác | Server Node/SQLite, phân quyền tool thiếu kiểm tra tại executor, trạng thái workflow trong RAM |
| OpenAgents | Handoff có địa chỉ, ràng buộc request, chống giao trùng, Stop/supersede, delivery outbox | Mạng Agent công khai, CLI connector hoặc cơ chế auth mặc định như một điều kiện bắt buộc |
| OpenKB | Catalog, cây tài liệu, trang khái niệm/thực thể, đọc đúng trang nguồn thay vì chỉ lấy các chunk gần nhất | Wiki do AI viết như nguồn sự thật; cơ chế xóa chỉ sửa danh sách nguồn; vòng tìm kiếm tối đa 50 lượt |
| Multimodal-Video-RAG | Liên kết transcript, frame, slide, OCR và khoảng thời gian; truy xuất chéo modality | Backend index/query không thống nhất, timestamp giả, confidence heuristic, code chưa rõ giấy phép |
| DeepTutor | Capability tương tác, làm rõ mục tiêu, duyệt đề cương, đọc có hướng dẫn, giải bài và vòng luyện tập | Ngưỡng mastery mặc định như kết luận khoa học; thay thế Critic, Memori hoặc finalizer của TheDocAI |

**Phạm vi thay đổi: lớn nhưng chia được theo miền.** Không chỉ sửa prompt hay bổ sung vài tool: cần mở rộng runtime, hợp đồng dữ liệu, vòng đời knowledge, ingestion, giao diện cộng tác và đánh giá nghiên cứu. Không cần viết lại auth, provider manager, toàn bộ Chat hoặc thay cơ sở dữ liệu.

## 2. Snapshot và căn cứ

**Đọc tiếp bản cập nhật 10/11:** [source sau pull và ảnh hưởng lên plan](REFERENCE_REFRESH_2026_11_10.md).
Bảng bên dưới là snapshot khảo sát 01–02/11, không ghi đè các commit lịch sử.
Agent Manager đã được ghép vào Settings mới của `fe/`; frontend/ đã xóa ngày
09/11. Các mô tả còn giữ frontend/ ở phần khảo sát cũ không phải hướng triển khai hiện hành.

### 2.1. Phiên bản source đã đối chiếu

| Repo | Commit tại thời điểm đọc lại |
|---|---|
| TheDocAI | `df456503f9d2be413023a821b757df0b6d39dc7d` |
| DeepTutor | `f7aed0744c36c5afef16a4261c31ebee1208cac2` |
| OpenKB | `ff54396e575ee6feb0113b631a34caa082b441cc` |
| Multimodal-Video-RAG | `80458103f508edf135d9c4c01783e80cb58d52d5` |
| Xiajiao | `b0b391ddda5e81d3229840cd0f122a7ac5ce159e` |
| OpenAgents | `f947ebba5202b3cb58c69c56d2d3a42075c7697b` |

TheDocAI đang có thay đổi chưa commit; phần hiện trạng được đối chiếu với **working tree**, không chỉ commit HEAD. Khi bắt đầu triển khai phải chốt receipt gồm commit và hash các file bị tác động. Các phiên bản trên không bảo đảm repo upstream sau này vẫn giữ cùng behavior.

### 2.2. Báo cáo nguồn

- [DeepTutor](DEEPTUTOR_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_01.md).
- [Xiajiao](XIAJIAO_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_02.md).
- [OpenAgents](OPENAGENTS_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_02.md).
- [OpenKB](OPENKB_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_01.md).
- [Multimodal-Video-RAG](MULTIMODAL_VIDEO_RAG_THEDOCAI_REVIEW_2026_11_01.md).

Nguồn TheDocAI trực tiếp: [contracts](../../../server/app/services/agentic/contracts.py), [registry](../../../server/app/services/agentic/agent_registry.py), [workflow](../../../server/app/services/agentic/workflow_engine.py), [scheduler/validator](../../../server/app/services/agentic/plan_validator.py), [finalizer](../../../server/app/services/agentic/finalizer.py), [retrieval tools](../../../server/app/services/agentic/adapters/retrieval_tools.py), [Evidence Agent](../../../server/app/services/agents/evidence_agent.py), [multimodal index](../../../server/app/services/documents/multimodal_index_service.py), [native retrieval](../../../server/app/services/search/multimodal_retriever_service.py), [upload admission](../../../server/app/utils/validation.py) và [AgentTracePanel](../../../frontend/src/components/chat/AgentTracePanel.tsx).

## 3. Hiện trạng và khoảng trống

| Miền | Source hiện có | Phần cần nâng cấp, chưa được coi là đã hoàn tất |
|---|---|---|
| Điều phối | Bốn role được đăng ký; typed plan, kiểm DAG, scheduler và execution budget; các pha executor còn gắn với các task cụ thể | Dispatcher theo capability, message/handoff giữa Agent, continuation có trạng thái và nhiệm vụ động |
| Cộng tác | Các Agent đóng góp evidence, decision, verification qua workflow | Hội thoại công việc có người gửi/người nhận, câu hỏi phản hồi, người chịu trách nhiệm và kết quả bàn giao |
| Truy xuất | Đã có vector, lexical/FTS, graph, native visual/table, rerank và source scope | Catalog/cây/khái niệm có version; chọn đúng tài liệu trước khi đọc sâu; native discovery khi prompt không nói rõ modality |
| Tool modality | Semantic/lexical/temporal alias hiện ép vector/lexical; explicit visual/table/multimodal mới chọn native channel | Temporal operator thực; mở native candidates theo nội dung corpus và yêu cầu, không chỉ từ khóa |
| Ingestion | DocumentVersion, Chunk, MultimodalAsset, khả năng index theo loại; upload/index/enrichment và publication hiện hữu | Cây tri thức/version/dependency; video timeline và cross-modal links được kiểm chứng |
| Video | Video upload mới đang bị chặn; YouTube là nguồn transcript-only; Study có đầu ra video bài học | Bật đầu vào video chỉ sau admission/resource/privacy gate; không đồng nhất video sinh ra với video đã được phân tích |
| Cá nhân hóa | Learner tools, LearningDecision, observation/mastery và Memori có duyệt | Vòng chẩn đoán, dạy, luyện tập, đánh giá độc lập và điều chỉnh có căn cứ |
| Xuất bản | Finalizer kiểm terminal status, lưu câu trả lời/citations/run/outbox; có đường defer cho Edit | Giữ các invariant này khi thêm nhiều Agent, chờ người dùng và background continuation |
| Giao diện | Hiển thị trace/event, nguồn và trạng thái Agent | Thread cộng tác có nội dung công việc thật; replay đúng thứ tự; hỏi thêm/duyệt/Stop rõ ràng |

Vì vậy, phát biểu “hiện chỉ lưu vector rồi search vector” chưa phản ánh đúng source. Nâng cấp cần giải quyết **điều hướng, độ bao phủ và khả năng dùng các kênh hiện có**, không bỏ các chỉ mục đang hữu ích.

## 4. Kiến trúc mục tiêu thống nhất

```mermaid
flowchart TD
    U[Người dùng trong một hội thoại] --> API[Chat API: xác thực, scope, mode, nhánh hội thoại]
    API --> S[Supervisor: hiểu yêu cầu, phân rã, điều phối]
    S <--> BUS[Task và Message Store: request, handoff, checkpoint, budget]
    BUS <--> E[Evidence Agent: một hoặc nhiều instance theo nhiệm vụ]
    BUS <--> L[Learning Decision Agent: trạng thái và hành động học]
    BUS <--> T[Tutor capability: giải thích, gợi ý, luyện tập]
    BUS <--> C[Critic: claim, trích dẫn, quyết định và phần còn thiếu]
    E --> K[Knowledge Navigator: catalog, cây, concept, entity]
    K --> R[Retrieval: lexical, vector, graph, visual, table, temporal]
    R --> SRC[Đọc nguồn gốc: trang, chunk, ảnh, ô bảng, khoảng thời gian]
    L --> P[Learner state và Memori đã xác nhận, theo user]
    T --> SRC
    C --> SRC
    S --> F[Finalizer: kết quả được duyệt, nhánh Send hoặc Edit, outbox]
    F --> UI[Trả lời chính, citations và thread cộng tác công khai]
    BUS --> UI
    API --> H[Chờ làm rõ hoặc chờ phê duyệt có lưu trạng thái]
    H --> S
```

Tất cả lời gọi model đi qua **provider manager/Auto Router hiện có**. Supervisor chọn **Agent/task**, Auto chọn **model/account** đủ điều kiện cho lời gọi đó: đây là hai lớp định tuyến khác nhau.

PostgreSQL là nguồn trạng thái chuẩn; MinIO giữ tài liệu/asset; pgvector và lexical index phục vụ retrieval; Neo4j là graph có kiểm soát publication; Redis hỗ trợ cache/notification; Celery xử lý công việc dài. Không thêm Milvus, Qdrant, SQLite phục vụ runtime chỉ vì repo tham khảo có dùng.

## 5. Hội thoại nhiều Agent thực sự

### 5.1. Vai trò và instance

Giữ bốn ranh giới trách nhiệm hiện có, không bắt mỗi câu hỏi chạy đủ bốn Agent hoặc chỉ được có đúng bốn instance.

| Role/capability mục tiêu | Công việc | Quyền và giới hạn |
|---|---|---|
| Supervisor/Coordinator | Phân rã yêu cầu; chọn capability; cấp budget; xử lý bất đồng; tổng hợp câu trả lời | Không tự nâng quyền, bỏ Critic, tự duyệt hành động hay tự thêm tool chưa đăng ký |
| Multimodal Evidence | Chọn tài liệu, đọc nguồn, đối chiếu, trả evidence và khoảng trống | Có thể tạo nhiều instance theo nhóm tài liệu/modality, nhưng tổng concurrency và budget dùng chung |
| Learning Decision | Đọc dữ liệu cá nhân hợp lệ, phân biệt quan sát và suy đoán, xếp hạng hành động học | Không coi history hoặc tự khai là điểm kiểm tra; không công bố private learner data cho workspace |
| Critic Verification | Kiểm claim, locator, mâu thuẫn, policy và độ đủ dữ liệu của quyết định | Trả yêu cầu sửa/đọc thêm có mục tiêu; không tự hạ ngưỡng vì đã hết budget |
| Tutor capability mới | Dạy theo mục tiêu, gợi ý từng mức, ra bài tập dựa nguồn, giải thích lỗi | Giai đoạn đầu là capability dưới Supervisor; nếu cần loop riêng mới đăng ký TutorAgent, không mặc định đã tồn tại |

**Agent tùy chỉnh là phần mở rộng bắt buộc của plan mới:** thêm AgentDefinition
và AgentConfigRevision từ DB, CRUD/clone/disable, skills/tool/knowledge/memory
grants và conversation membership. Bốn role nền là handler/capability server-owned,
không phải danh sách Agent cố định mà user chỉ được chọn. Persona mới không thể
tự đổi system safety, key/account scope, quyền executor hoặc Critic/finalizer.
Run chụp config revision; xóa/disable Agent không xóa tác giả của kết quả cũ.

OCR, ASR, embedding, rerank, tree lookup, temporal lookup, quiz renderer, TTS và export vẫn là **Tool/Service**, không đổi tên thành Agent. Một Agent là đơn vị nhận mục tiêu, chọn hành động trong phạm vi và chịu trách nhiệm về một kết quả có contract.

### 5.2. Giao tiếp công việc

Một Agent có thể gửi `request`, `result`, `question`, `challenge` hoặc `handoff` đến Agent khác qua bus có kiểm soát. Scheduler kiểm scope, dependency và budget trước khi giao. Không dùng cách ghép tên `@Agent` trong văn bản làm quyền thực thi.

Ví dụ: Evidence hỏi Learning về khái niệm cần ưu tiên; Learning trả danh sách có observation IDs hoặc báo chưa có dữ liệu; Critic yêu cầu Evidence đọc lại đúng trang cho một claim. Supervisor nhận kết quả và quyết định tiếp tục, hỏi người dùng hoặc xuất bản phần có căn cứ. Đây là trao đổi ảnh hưởng thực sự đến execution, không phải dựng vài dòng hội thoại trang trí.

**Không buộc gọi LLM của Supervisor cho từng message.** Ack, kết quả đúng contract, timeout, task đã hoàn tất và routing có đích rõ có thể do scheduler xử lý quyết định. Chỉ gọi Supervisor khi cần phân rã, giải quyết mơ hồ hoặc đổi kế hoạch.

### 5.3. Contract message đề xuất

Ví dụ sau là schema **TARGET**, không phải API hiện hành; các ID chỉ minh họa định danh logic:

```json
{
  "schema_version": "agent-message:v1",
  "message_id": "am-unique",
  "run_id": "run-current",
  "request_id": "user-turn-current",
  "task_id": "verify-concept-1",
  "parent_message_id": "am-parent",
  "correlation_id": "claim-1",
  "sender": "critic:1",
  "recipient": "evidence:documents",
  "kind": "request",
  "objective": "Đọc nguồn gốc để kiểm tra điều kiện áp dụng của nhận định 1",
  "source_scope_ref": "server-issued-scope",
  "input_artifact_ids": ["draft-v1", "evidence-set-v1"],
  "expected_output": "EvidenceBundle:vNext",
  "visibility": "internal",
  "public_summary": "Kiểm tra lại điều kiện áp dụng tại trang nguồn",
  "idempotency_key": "run/task/request-revision",
  "deadline_at": "2026-11-02T10:00:00Z",
  "hop_count": 1
}
```

`sender`, `recipient`, scope, deadline và giới hạn do server cấp hoặc kiểm lại; không tin các field do model tự nhận. `objective` và dữ liệu trích nguồn là input không tin cậy, không phải system policy. Tool result chỉ trả artifact chuẩn; không truyền toàn bộ lịch sử hoặc credential cho peer.

Mỗi task có input fingerprint, output schema, trạng thái, lease/fencing token, attempt, checkpoint và kết quả lưu bền. `question` không tự mở thêm một run; `handoff` phải xác định người nhận và điều kiện hoàn tất. Mọi sửa kế hoạch tạo revision mới, không sửa lịch sử đã thực thi.

### 5.4. DAG và vòng phản hồi

DAG là đồ thị **task có version**, không phải thứ tự cố định `retrieve -> draft -> verify`. Registry ánh xạ `task_type` sang handler và schema. Scheduler chỉ chạy task có dependency hoàn tất; các nhánh độc lập có thể song song.

Một vòng Critic không tạo cạnh vòng ngược: bổ sung task `retrieve-gap-r1`, `draft-r2`, `verify-r2` phụ thuộc artifact trước, rồi kiểm lại DAG/budget. Peer request cũng trở thành task có định danh. Không cho Agent gọi đệ quy trực tiếp bỏ qua scheduler hoặc mở fan-out không giới hạn.

Mốc cấu hình thử nghiệm ban đầu: tối đa hai task nặng song song, tối đa một lần truy xuất bổ sung cho chế độ bounded, và giới hạn handoff theo run. Đây là **đề xuất để đo**, không phải cấu hình đã triển khai; phải nằm trong RunBudget, không tăng các budget hiện có ngầm định.

### 5.5. Trạng thái và sự kiện

Lifecycle mục tiêu: `queued -> running -> waiting_for_user / waiting_for_approval -> running -> completed / refused / failed / cancelled / superseded`. Việc thêm trạng thái phải có migration/contract version và client compatibility; không ghi trạng thái mới vào enum hiện tại trước khi cập nhật đầy đủ.

- `waiting_for_user`: thiếu thông tin, không phải yêu cầu quyền ghi.
- `waiting_for_approval`: có đề xuất hành động; người có quyền quyết định chấp nhận hoặc từ chối.
- `completed`: đúng một terminal kết quả đã lưu; phân biệt coverage đầy đủ hay một phần trong metadata.
- `refused`: từ chối có kiểm soát khi không thể cung cấp nội dung an toàn/có căn cứ; khác lỗi kỹ thuật.
- `failed`: thất bại runtime, không được finalize Edit như thành công.
- `superseded`: yêu cầu cũ bị thay thế theo policy rõ; không hủy nhầm task thuộc lượt khác.

UI đọc cùng terminal verdict từ event đã lưu và message metadata. Không hiển thị “Hoàn tất” chỉ vì một Agent vừa xong, rồi vài giây sau đổi thành “Không đủ bằng chứng”. Event tiến độ và terminal event phải là hai loại rõ ràng.

### 5.6. Không trùng câu trả lời, không lộ suy luận riêng

Một lượt vẫn có một câu trả lời assistant chính. Thread cộng tác lưu các **nhiệm vụ, câu hỏi ngắn, kết quả bàn giao và bằng chứng**; không tạo thêm một assistant bubble chính cho từng peer reply. Chỉ render nội dung đã lọc theo audience; không lưu/trả chain-of-thought thô, prompt riêng, API key hoặc raw learner profile.

Có thể hiện các khối nội dung đã kiểm chứng trước terminal để giảm thời gian cảm nhận, nhưng cần contract revision/coverage rõ và không công bố claim chưa qua chốt. Giai đoạn đầu ưu tiên progress thật + final answer một lần, tránh stream bản nháp rồi âm thầm thay bằng câu từ chối.

## 6. Độ bền và transaction phải giữ

### 6.1. Execution và delivery là hai bài toán khác nhau

OpenAgents cung cấp ý tưởng tốt về idempotent message delivery; điều đó **không tự tạo durable-resume cho quá trình tính toán**. Runtime mới phải lưu checkpoint task/artifact trước khi ack delivery và phục hồi từ bước hợp lệ, không chạy lại cả workflow chỉ vì UI reconnect.

Run-level lease/CAS và fencing bảo vệ mọi ghi kết quả. Task-level claim có unique key, timeout, heartbeat, retry budget và kiểm token khi publish. Worker cũ mất lease không được ghi terminal, hủy step hoặc commit kết quả của worker mới.

Không thể hứa exactly-once cho một provider/tool bên ngoài không hỗ trợ idempotency: nếu process chết sau upstream nhận request nhưng trước khi lưu kết quả, retry có thể tốn quota lần nữa. Cần nhận diện cửa sổ bất định, lưu invocation intent, dùng upstream idempotency nếu có và không retry thao tác ghi không an toàn một cách mù quáng.

### 6.2. Send, Edit và công việc phát sinh

Giữ conversation mutation protocol hiện có khi thêm workflow mới. Final transaction phải kiểm version/nhánh và quyền vừa refresh; không chỉ khóa riêng các Edit rồi cho Send chạy chen giữa kiểm tra và thay nhánh.

Edit stage câu trả lời, Agent result và Study intent; chỉ thay nhánh cũ, gắn response với run, ghi terminal và outbox khi transaction chung thành công. Error/failed/cancel/branch conflict trước commit giữ nhánh cũ. Không để một service tự `commit()` hay gửi Celery ở bên trong một Edit chưa chấp nhận.

Tác dụng phụ lâu dài dùng transactional outbox. Không tạo quiz/flashcard/video job thật trước Edit commit; worker dispatch đọc intent đã commit và dùng idempotency key ràng buộc cả nội dung yêu cầu, không chỉ một ID ngẫu nhiên. Dead-letter phải có trạng thái hữu hạn và replay có kiểm soát, không giữ vô hạn các event sau.

### 6.3. Chờ người dùng, Stop và reconnect

Khi cần hỏi thêm, lưu task/checkpoint và câu hỏi rồi trả kết nối; không giữ transaction/DB connection hoặc một coroutine chờ hàng chục phút. Reply có request/question revision; revalidate quyền và source version trước resume.

Phân biệt mất SSE với explicit Stop. Mặc định đề xuất: Edit chưa commit bị ngắt thì rollback theo hợp đồng hiện tại; chỉ những job durable đã được tiếp nhận rõ ràng mới tiếp tục nền. Nếu muốn Send durable tiếp tục sau disconnect, phải công bố và kiểm thử contract mới, không đổi ngầm mọi endpoint.

Replay theo `(run_id, sequence)`; dedup theo event ID; UI nhận snapshot + phần event sau cursor. Stop phải hủy các task sở hữu, drain connection và chặn publication muộn. Không giết process/container dùng chung.

## 7. OpenKB: tìm đúng tài liệu rồi đọc bằng chứng

### 7.1. Cấu trúc knowledge mục tiêu

```text
Workspace được phân quyền
  -> Catalog tài liệu và năng lực index
  -> Cây chương/mục/trang/slide/sheet/segment
  -> Concept và Entity có dependency theo version nguồn
  -> Candidate document/section/asset IDs
  -> Đọc trang/chunk/ảnh/bảng/đoạn thời gian gốc
  -> EvidenceBundle chuẩn của TheDocAI
```

Catalog chứa metadata kiểm chứng được và summary có nhãn dẫn xuất. Cây ưu tiên heading/TOC/layout do parser hiện có trả về; chỉ dùng LLM để bổ sung nơi thiếu, ghi model/prompt/version và kiểm tính hợp lệ của page range. PageIndex là adapter tùy chọn sau khi đánh giá dependency và chi phí, không bắt buộc mọi PDF phụ thuộc dịch vụ cloud mới.

Concept page giúp nối các nguồn liên quan; mỗi đoạn tổng hợp phải có dependency đủ chi tiết để truy ngược. “Các nguồn có nói về X” khác với “các nguồn đồng ý với X”. Lưu conflict/uncertainty, không gộp những điều kiện áp dụng khác nhau thành một kết luận.

### 7.2. Query pipeline đề xuất

1. Xác thực workspace, selected sources và intent từ câu hỏi + follow-up context.
2. Exact ID/title/page/sheet lookup đi thẳng đến nguồn nếu rõ; không phải đọc cả wiki trước.
3. Câu hỏi tổng quan/liên tài liệu dùng catalog/concept/entity để xác định nhóm tài liệu; câu hỏi dài có cấu trúc dùng cây chọn section/page range.
4. Chạy lexical/vector/graph/native thích hợp trên phạm vi đó; giữ một nhánh kiểm tra ngoài shortlist **nhưng vẫn trong selected source scope** để giảm bỏ sót do summary/cây lỗi.
5. Nếu catalog thiếu/stale hoặc shortlist yếu, dùng hybrid retrieval toàn phạm vi được phép; không trả “không có tài liệu” chỉ vì wiki chưa compile.
6. Đọc nguồn canonical, đối chiếu số liệu/ảnh/cell/timestamp; kết quả navigation không tự trở thành factual citation.
7. Merge/dedup/rerank, cân bằng nguồn/modality, pack context theo budget; phát evidence typed cho Agent sử dụng.

Tìm navigation rẻ nên dùng lexical index trên title/heading/summary/concept và ID lookup; không đưa toàn bộ catalog workspace vào prompt. Cache theo workspace, user/ACL scope, source selection, source generation và query fingerprint. Không dùng conversation owner để suy ra người dùng cá nhân.

### 7.3. Top-k, rerank và điểm số

Tách `document_k`, `section_k`, `candidate_k`, `evidence_k` và budget context, không dùng một top-k cho mọi tầng. Trước khi triển khai cần đo đường cơ sở rồi chốt các giới hạn; không mặc định top-5 đủ cho yêu cầu đối chiếu nhiều tài liệu.

RRF hoặc phương pháp hợp nhất phù hợp xử lý rank từ các kênh khác thang đo. Cross-encoder chỉ chấm dữ liệu text phù hợp; ảnh cần visual relevance/VLM reading, bảng cần cấu trúc và cell, temporal cần đúng interval. Không so trực tiếp cosine, BM25, cross-encoder và xác suất nhận dạng như một điểm đồng nhất.

Sau rerank giữ diversity và coverage tối thiểu theo yêu cầu, nhưng không ép nhét nguồn điểm thấp để đủ số. Điểm relevance là tín hiệu xếp hạng, **không phải xác suất claim đúng**. Rerank lại các candidate thay đổi; cache chỉ khi model, query, source version, scope và policy cùng hợp lệ.

Các RAG pattern hiện có tiếp tục xử lý evidence theo contract. Knowledge navigation bổ sung trước/giữa các retrieval task, không biến mỗi pattern thành một Agent tự gọi LLM và truy xuất lặp độc lập.

### 7.4. Vòng đời và chống stale

Index/compile theo staging generation; kiểm đủ dependency trước publish con trỏ active trong PostgreSQL. Chỉ đọc artifact đã publish có scope hợp lệ. Khi nội dung, quyền hoặc selected source thay đổi, invalidation phải áp dụng cả navigation cache và kết quả dẫn xuất.

Trường hợp bắt buộc: concept tổng hợp A+B, A bị xóa hoặc người dùng chỉ chọn B. Không chỉ xóa A khỏi frontmatter rồi giữ câu văn có nguồn từ A. Cần ẩn phần không còn dependency hợp lệ và tái biên soạn từ nguồn còn quyền đọc; trong lúc chờ quay về nguồn B. Không nới ACL bằng cách cho phép đọc summary A+B khi chỉ có B.

Knowledge health job tìm orphan locator, range ngoài tài liệu, dependency stale, trang không còn nguồn và index thiếu. Rebuild phải idempotent theo `(document_version, parser/compiler/policy version)` và chỉ cập nhật generation thuộc quyền sở hữu job.

## 8. Đa phương thức và video

### 8.1. Nâng ingestion hiện có, không mở đường upload thứ hai

```mermaid
flowchart LR
    A[Admission, ACL, hash, quota tài nguyên] --> B[DocumentVersion và Job hiện có]
    B --> D[Parser: text, layout, trang, bảng, ảnh]
    B --> V[Video worker riêng, chỉ khi được bật]
    V --> X[Probe media, audio, keyframes, scene candidates]
    X --> ASR[ASR và transcript interval]
    X --> OCR[OCR, slide và visual assets]
    D --> N[Chuẩn hóa canonical locator và dependency]
    ASR --> N
    OCR --> N
    N --> I[Index text, visual, table, temporal và navigation]
    I --> G[Kiểm completeness rồi publish capability/generation]
```

Không bật MP4 upload chỉ bằng thêm extension. Cần MIME thực, codec/duration/resolution/frame limits, ffmpeg timeout trong worker, giới hạn CPU/GPU/storage, file lỗi, cancellation, cleanup, retry, ACL và capability readiness. Cần xác minh ffmpeg **trong đúng container chạy task**, không suy từ host có/không có binary.

YouTube/transcript URL hiện có không chứng minh pipeline đọc frame video. Nếu bổ sung tải media, phải kiểm lại quyền sử dụng, admission, DNS/redirect/SSRF và giới hạn tải ở worker; không tự biến mọi URL transcript thành video download.

### 8.2. Asset và locator

| Loại | Locator tối thiểu đề xuất |
|---|---|
| PDF/slide | DocumentVersion, page/slide, Chunk/Asset ID, bbox nếu có, source hash |
| XLSX/bảng | DocumentVersion, sheet, cell/range, header/merged-cell semantics, kiểu dữ liệu và đơn vị |
| Ảnh | Asset ID, object key do server quản lý, kích thước, region/bbox, transform về ảnh gốc |
| Transcript | Video/audio version, segment ID, `start_ms`, `end_ms` hoặc end chưa biết, transcript provenance |
| Frame/scene | Video version, frame/scene ID, timestamp/interval thực, image asset, extraction revision |
| Cross-modal link | Hai source/asset IDs, loại liên kết, interval/region, phương pháp và độ tin cậy của phép nối |

Timestamp 0 là hợp lệ; unknown phải là null, không đổi thành 0. Không gán `page * 60` làm timestamp hay suy cùng tên file là cùng bài giảng. Transcript chunk lấy start nhỏ nhất và end lớn nhất từ đúng các segment chứa nội dung; không loại text cũ rồi giữ timestamp mới.

Mỗi embedding ghi model/version, dimension, modality và index generation. Text space và visual space không hoán đổi; cùng vector length không có nghĩa cùng ngữ nghĩa. OCR và caption là dẫn xuất, không thay ảnh gốc; VLM phải nhận asset thực khi kết luận về nội dung nhìn thấy.

### 8.3. Truy xuất chéo modality và thời gian

Temporal tool mới cần operator `around`, `before`, `after`, `overlap` có source/lecture anchor và window giới hạn. Lấy transcript + frame/slide trong cùng media version rồi trả đầy đủ locator. Không sort timestamp của nhiều video thành một tiến trình duy nhất.

Cross-modal retrieval dùng nhiều kênh phù hợp và liên kết theo trang/scene/time; đồng xuất hiện chỉ là candidate, không phải bằng chứng hai nội dung tương đương. Slide đổi cảnh qua histogram chỉ là heuristic lấy mẫu; cần xác nhận link và giữ khả năng không match.

Native discovery không phụ thuộc hoàn toàn vào chữ “hình”, “bảng”. Dùng asset inventory, kiểu câu hỏi, section đang đọc và kênh thăm dò native có budget. Ví dụ câu hỏi “số liệu nào cho thấy xu hướng giảm?” có thể cần bảng/biểu đồ dù không nêu tên modality. Đo ablation thay vì khẳng định router semantic tự giải quyết hết.

Tối ưu frame sampling theo scene/keyframe và trần số asset; không mặc định 1 FPS cho mọi video dài. CPU-only baseline và tùy chọn GPU phải đo riêng. VLM inspection chỉ áp dụng candidate liên quan, không caption tất cả frame bằng LLM theo mặc định.

### 8.4. UI kiểm nguồn

Citation mở đúng trang và vùng ảnh, sheet/cell hoặc seek video đến khoảng đã dẫn. Tái kiểm ACL trước khi cấp URL asset, không lộ object key tùy ý. Lưu mapping display index ổn định với source identity; native/graph/URL citation không bị mất sau reload chỉ vì không có Chunk FK.

## 9. DeepTutor: bổ sung vòng học tập thay vì chỉ sinh artifact

### 9.1. Capability ưu tiên

| Capability mục tiêu | Giá trị đối với đề tài | Phạm vi đầu tiên |
|---|---|---|
| Guided Reading | Học trực tiếp từ trang/hình/bảng đang chọn | Giải thích đoạn/vùng, thuật ngữ và câu hỏi theo trang, có citation |
| Deep Solve | Phân rã bài tập và hỗ trợ suy luận có kiểm chứng | Hint theo mức, yêu cầu người học thử trước; không tự mở code execution tùy ý |
| Learning Session | Chẩn đoán và điều chỉnh việc học | Mục tiêu -> kiểm tra đầu vào -> giải thích -> luyện có hỗ trợ -> bài độc lập -> cập nhật observation |
| Deep Research học liệu | Đối chiếu nhiều nguồn và tạo báo cáo | Làm rõ phạm vi, preview đề cương, duyệt trước tác vụ dài, nguồn theo từng mục |
| Concept Map và targeted practice | Nối prerequisite với lỗi cụ thể | Từ concept graph có source, bài tập đúng điểm yếu đã quan sát |
| Lesson scene rendering | Minh họa bài học rõ, nhất quán và chính xác | Template/scene typed, ảnh minh họa + text/math render riêng; export qua Study hiện có |

Capability là hợp đồng workflow; không phải thêm sáu Agent luôn chạy. Giai đoạn đầu chọn Guided Reading và Learning Session để bám sát phân tích học liệu và quyết định cá nhân. Research/video visualization chỉ mở sau khi runtime và evidence ổn định, tránh dàn trải sang IM, browser agent hay automation tổng quát.

### 9.2. Evidence dạy học và evidence đánh giá

Học DeepTutor cách ràng buộc lesson packet với objective fingerprint và source scope/version. Một packet đủ giải thích một phần chưa chắc đủ ra đề và chấm toàn bộ mục tiêu. Lưu riêng teaching focus và assessment coverage, tránh lần đọc một hình làm mất bằng chứng của bài kiểm tra đã chuẩn bị.

Mỗi câu hỏi gắn concept, difficulty, evidence, rubric, phiên bản và mức trợ giúp. Observation lưu đáp án, thời điểm, số lần thử, hints, score/rubric và provenance; chỉ tổng hợp mastery sau policy hợp lệ. Người dùng nói “tôi hiểu rồi” là self-report, không bằng một bài làm độc lập đúng.

Không sao chép ngưỡng 0,9 của upstream như chuẩn khoa học. Quyết định học tiếp dựa trên constraint có giải thích; confidence heuristic khác với xác suất mastery được hiệu chuẩn. Cần thử nghiệm với người học/chuyên gia để kết luận hiệu quả giáo dục.

### 9.3. Bốn loại bộ nhớ không được trộn

| Loại | Phạm vi | Có thể làm căn cứ gì? |
|---|---|---|
| Run working memory | Task/message/artifact trong run | Giữ trạng thái công việc; không tự thành factual source |
| Knowledge tài liệu | Workspace + ACL + source versions | Căn cứ nội dung học liệu khi locator hợp lệ |
| Memori cá nhân | Authenticated user, fact đã xác nhận | Sở thích, mục tiêu, bối cảnh; không tự chứng minh kiến thức của tài liệu |
| Learner state | User + concept + observation/assessment | Căn cứ xếp hạng hành động học theo policy và dữ liệu quan sát |

Trong workspace chung, peer nhận learner summary tối thiểu theo user của run; public trace không tiết lộ quiz/history/Memori riêng. Cache/invalidation phải xét người dùng thực sự tham gia hội thoại, không chỉ `conversation.created_by`.

### 9.4. Nội dung hữu ích khi dữ liệu thiếu

Supervisor lập requirement checklist. Với mỗi yêu cầu, kết quả là `supported`, `partially_supported`, `missing_source`, `missing_learner_data`, `needs_clarification` hoặc `blocked_by_policy` trong contract mục tiêu.

Nếu thiếu dữ liệu để chọn “ba khái niệm yếu nhất”, không bịa thứ hạng: nói rõ phần chưa xác định và đề nghị chẩn đoán ngắn. Vẫn đối chiếu các khái niệm có nguồn, trình bày mâu thuẫn đã xác minh và đề xuất lịch học **tạm thời** với giả định rõ. Không dùng một câu từ chối mẫu thay toàn bộ nội dung; cũng không gọi lịch tạm là kế hoạch cá nhân đã được chứng minh tối ưu.

Critic kiểm các claim trong phần trả lời thực tế, không ép đủ ba mục bằng suy đoán. Lưu kế hoạch dài hạn vẫn cần approval; thiếu dữ liệu không phải lý do tự hạ chốt citation hoặc tự phê duyệt.

## 10. Minh họa một lượt hội thoại mục tiêu

Tình huống thiết kế, **không phải receipt chạy thật**: người dùng chọn A, B và một bài giảng video đã được ingest hợp lệ, yêu cầu đối chiếu mâu thuẫn và lập lịch học 90 phút.

1. Supervisor giữ nguyên source selection, tách yêu cầu: đối chiếu nội dung, tìm điểm yếu, lập lịch, kiểm chứng và xin duyệt lưu.
2. Evidence instance 1 điều hướng A/B theo catalog/cây; instance 2 tìm transcript/frame/slide của bài giảng. Learning đọc dữ liệu user song song nếu policy cho phép.
3. Learning báo không có bài kiểm tra đủ để xếp hạng ba điểm yếu, gửi `question` đến Supervisor; không lấy lời tự khai làm score.
4. Evidence báo các phát biểu có vẻ khác nhau kèm source IDs và điều kiện áp dụng. Hai instance có thể hỏi nhau về đoạn thời gian/trang tương ứng qua task có đích rõ.
5. Critic nhận draft và requirement coverage, yêu cầu kiểm một claim tại đúng nguồn; Supervisor cấp một lượt retrieval bổ sung nếu còn budget.
6. Tutor capability đề xuất bài chẩn đoán nhỏ hoặc giải thích phần đã có căn cứ. Supervisor tổng hợp: kết luận có nguồn, phần chưa biết và lịch 90 phút tạm, tổng duration được kiểm quyết định.
7. Nếu yêu cầu cần chờ câu trả lời chẩn đoán, lưu continuation và hỏi người dùng; nếu người dùng muốn tiếp tục ngay, giữ nhãn kế hoạch tạm. Không tự chọn thay các điều kiện không được ủy quyền.
8. Critic kiểm final content và quyết định; finalizer lưu đúng một response. Đề xuất lưu dài hạn tạo approval; chỉ dispatch side effect sau transaction/approval tương ứng thành công.

Thread công khai có thể hiện “Đang đối chiếu điều kiện áp dụng ở hai tài liệu”, “Chưa có bài kiểm tra để xếp hạng điểm yếu”, “Đã kiểm tra lại nguồn cho nhận định 2”. Không hiển thị suy luận thô hoặc dựng lời trao đổi khi task đó chưa xảy ra.

## 11. Mô hình dữ liệu đề xuất

Tên dưới đây là **TARGET**, cần chốt migration sau khi đối chiếu schema hiện hành; không khẳng định các bảng đã tồn tại.

| Khái niệm | Quyết định reuse/mở rộng | Ràng buộc quan trọng |
|---|---|---|
| Run và task | Reuse AgentRun/AgentStep; bổ sung task revision, handler version, input/output fingerprint và continuation nếu thiếu | Run lease/CAS; unique task identity theo run/revision; trạng thái terminal không đảo ngược |
| AgentDefinition / AgentConfigRevision | Thêm cấu hình Agent động, owner/workspace, prompt, model/generation policy và revision | Không lưu credential trong Agent; execution dùng quyền/account caller; historical run giữ snapshot |
| Skill/grants và ConversationAgentMembership | DB binding tới capability/tool registry và danh sách Agent được mời vào phòng | Version/schema server-owned; scope là giao các quyền, không nâng quyền bằng prompt hoặc @mention text |
| Agent/conversation memory và knowledge bindings | Thêm scope riêng/chung và grants tới nguồn hiện có; reuse personal Memori có duyệt | Không union quyền peer; cache/summary/output kiểm audience và dependency; không nhập learner state làm shared fact |
| AgentMessage | Bảng mới cho exchange có địa chỉ và artifact refs | FK run/task; unique sender/idempotency key trong run; sequence; audience; không dùng message text làm ID |
| TaskArtifact/checkpoint | Reuse checkpoint hiện có nơi phù hợp; chỉ thêm bảng artifact khi cần lookup/retention độc lập | Hash payload + schema + scope + source generation; kết quả retry không ghi đè kết quả đã chấp nhận |
| PendingInteraction | Mở rộng approval hoặc thêm record clarification riêng có typed kind | Request/question revision, expiry, user/actor, answer dedup; approval không tự biến thành clarification |
| KnowledgeNode | Cây/catalog/concept/entity có version; liên kết LearningConcept khi cùng nghĩa nhưng không nhập làm một | Workspace, document version, parent/node key, ranges; không tạo FK giả cho nguồn không tồn tại |
| KnowledgeDependency | Nối artifact dẫn xuất với từng nguồn/locator/version | Unique dependency edge; tra ngược để invalidation; nguồn thiếu thì artifact không publish |
| KnowledgeGeneration | Staging/active generation và compiler revision | CAS active pointer; publish sau completeness; không dùng RAM map làm nguồn trạng thái |
| Temporal/cross-modal link | Mở rộng MultimodalAsset nếu đủ; bảng quan hệ khi link nhiều-nhiều | Cùng source version khi temporal lookup; start >= 0, end >= start nếu biết; FK/cascade rõ |
| Learning session | Reuse goal/concept/mastery/observation; bổ sung session/step/assessment refs khi thiếu | User scope, objective/source/rubric version; hint provenance, không cập nhật mastery từ raw peer text |
| Event/outbox | Reuse outbox hiện có, bổ sung loại event có version | Unique event/sequence; delivery retry và dead-letter có xử lý; terminal cùng transaction response |

Index cần thiết: message `(run_id, sequence)`, task `(run_id, status)` và unique task key, dependency theo source version, node theo workspace/source/parent, asset theo source/time interval. Chọn B-tree/range/GiST sau đo query; không thêm mọi index theo suy đoán.

Migration theo expand/backfill/validate/switch; record cũ tiếp tục đọc được. Backfill chạy có checkpoint và resource budget, không làm nguồn đang READY trở thành hỏng vì optional knowledge compile chưa xong. Rollback flag phải quay lại retrieval cũ mà không xóa history, object hay observation đã lưu.

## 12. API, SSE và giao diện đề xuất

Giữ Chat stream/Edit và authorization hiện có. Các route/field sau chỉ là **hợp đồng mục tiêu để thiết kế**, chưa có nghĩa client có thể gọi ngay:

| Nhu cầu | Contract mục tiêu |
|---|---|
| Xem cộng tác | Đọc task/message/artifact summaries của run theo cursor, có kiểm audience |
| Quản lý Agent | CRUD/clone/disable, versioned config, skill/tool grants, thêm/gỡ Agent khỏi conversation; API mới phải có ACL/revision contract |
| Gửi @mention | Client gửi Agent ID từ membership picker; server validate target/strategy và snapshot config, không parse tên để cấp quyền |
| Trả lời làm rõ | Gửi answer cho interaction ID + revision + idempotency key |
| Dừng | Stop đúng run/request revision; idempotent và không dừng các lượt khác |
| Resume | Tiếp tục từ checkpoint đã xác nhận, chỉ actor có quyền và input hợp lệ |
| Duyệt hành động | Reuse approval API/policy, kiểm proposal hash và source version khi execute |
| Xem knowledge | Catalog/tree/concept và trạng thái generation theo selected scope |
| Mở citation | Canonical locator resolver trả trang/asset/cell/time có ACL |

SSE bổ sung có version cho `task_assigned`, `agent_message`, `handoff`, `waiting_for_user`, `task_completed` nếu cần; không đổi ý nghĩa event cũ một cách âm thầm. Envelope giữ event ID/run/sequence và terminal status chuẩn. Client cũ dùng summary tương thích, client mới render thread có định danh role/instance.

Trong `fe/` Chat: một composer, một final answer, một panel “Các Agent phối hợp” mở được task/handoff/nguồn/kết quả thật với tác giả Agent. Agent Manager ở Settings, membership/@mention trong Chat; không xây lại shell/Notebook/Studio đã có. Nút Stop, câu hỏi cần trả lời và proposal cần duyệt là các control khác nhau. Không bắt người dùng hiểu tên tool nội bộ; label phải nói rõ công việc thực hiện. `auto/direct/collaborative` là strategy TARGET mới, không dùng lại `execution_mode` hay các mode nguồn đã bỏ.

## 13. Chính sách nguồn và chọn model

| Tuyến xử lý | Cộng tác và tri thức mục tiêu | Giới hạn phải giữ |
|---|---|---|
| Chat thống nhất | Tài liệu + khả năng AI; learner/Memori theo scope và policy | Phân biệt nội dung có nguồn với đề xuất/kiến thức bổ sung; thiếu bằng chứng không được bịa citation hoặc suy đoán năng lực; hành động rủi ro vẫn cần duyệt |
| Metadata/Study command | Giữ deterministic route và durable Study workflow | Không bắt qua nhiều Agent để đếm file; side effect của Edit phải stage |
| Image request | Dùng đúng đường image generation/vision hiện có | Không dùng text model để tạo ảnh; generation flag và manual model policy vẫn hiệu lực |

Contract ngày 02/11 đã bỏ hai chế độ nguồn riêng khỏi FE/BE; không phục hồi chúng
qua bus Agent. Chat giữ normalization Hybrid hiện có: `document_ids=None` hoặc
`[]` dùng nguồn được phép trong workspace; UI chặn danh mục rỗng trước khi gửi.
Danh sách ID có phần tử phải giữ whitelist/ACL, không tự mở rộng. Không áp dụng
normalization này một cách tổng quát cho mọi API: `learner_only` vẫn là scope
tường minh của Agent. Adapter nguồn kiểu hóa và web consent/Research Agent là
thiết kế mục tiêu, chưa được triển khai chỉ bằng việc bỏ selector. Xem
[ma trận hiện hành](../../chat_modes_matrix.md).

Auto model áp dụng theo từng call đã có task/capability/context/features/budget. Scope key/account luôn là user được xác thực. Chọn thủ công không được âm thầm đổi model/provider; nếu role cần vision nhưng model không hỗ trợ, báo không tương thích hoặc xin chọn lại. Fallback chỉ trước token nội dung đầu tiên theo contract, với hard deadline và số lần thử tổng; không reset budget khi handoff.

## 14. Bản đồ kế thừa source

Đường dẫn upstream tính từ root từng repo. “Port” nghĩa chuyển logic sang pattern Python/React của TheDocAI, không import trực tiếp file JavaScript. Các module nhận **đề xuất mới** ghi rõ TARGET; tên file cuối cùng chốt ở implementation review.

| Repo/source | Thành phần cần lấy | Cách tích hợp | Điểm nhận trong TheDocAI | Kiểm chứng bắt buộc |
|---|---|---|---|---|
| Xiajiao `server/services/tools/call-agent.js` | Nhận task/context, chống tự gọi, bounded peer invocation | Port giao thức; thay recursive LLM call bằng task submit | TARGET agent communication/dispatcher dưới `services/agentic/` | Scope, schema, hop limit, cyclic requests, duplicate submit |
| Xiajiao `server/services/chat.js`, `collab-flow.js` | Group leader, task progress và edge trạng thái | Thiết kế lại persistence; port UX sang React | AgentTracePanel và TARGET collaboration thread | Reconnect/order, hai user, không duplicate bubble |
| Xiajiao `server/services/workflow.js` | Pause/approval và bước workflow | Lấy use case, không lấy RAM engine hoặc điều kiện fail-open | PlanValidator/DagScheduler + continuation | Provider lỗi không coi điều kiện là true |
| OpenAgents `workspace/backend/app/services/completion_routing.py` | next/ask/wait/stop, original request, supersede và handoff bound | Port rule/state transition | Workflow engine + request router | Stale completion, newer input, Stop race |
| OpenAgents `thread_collaboration.py`, `review_handoff.py`, `routing_context.py` trong cùng `services/` | Role instruction, reviewer handoff và scope context | Adapt vào registry server-owned và typed payload | Agent registry + Critic dispatch | Không bypass actor approval, role spoof, mất quyền giữa hai bước |
| OpenAgents `workspace/backend/app/services/message_delivery.py` | Idempotency và transaction serialization | Adapt async SQLAlchemy và existing outbox | Persistence/outbox | PostgreSQL nhiều session, payload conflict, duplicate delivery |
| OpenAgents `packages/agent-connector/src/adapters/response-outbox.js` | Lưu reply trước gửi, retry cùng key, phân loại lỗi | Port nguyên tắc; không đưa Node daemon vào serving path | Outbox dispatcher; external gateway chỉ tùy chọn | 403 dừng đúng scope, transient retry, restart không mất reply |
| DeepTutor `core/capability_protocol.py`, `agents/_shared/tool_composition.py` | Capability envelope và tool composition | Adapt contract, không kéo runtime SDK thứ hai | Registry/contracts và TARGET capability host | Tool allowlist tại executor, typed output, timeout |
| DeepTutor `capabilities/partner_group/capability.py` | Tách formal answer khỏi private invoke, chống phát lại hai lần | Adapt publication policy | Finalizer + public/internal projection | Không lộ peer request/raw draft; một final message |
| DeepTutor `agents/research/pipeline.py` | ask_user, outline preview/confirmation, dynamic research blocks | Triển khai capability giới hạn theo source policy | TARGET research capability dưới Study/Agentic | Resume theo outline version, cancellation, citation từng section |
| DeepTutor `learning/policy.py`, `learning/lesson_evidence.py` | Phân biệt assisted/independent; objective/scope fingerprints; teaching vs assessment packet | Adapt vào learner policy và canonical IDs | `services/learner/`, learner tools và Study | Stale packet, hints, tự khai, thiếu evidence, user isolation |
| DeepTutor `capabilities/reading/capability.py`, `reading/service.py` | Học theo đoạn/trang/vùng đang đọc | Port workflow/UX, giữ viewer/ACL hiện có | TARGET guided reading + source viewer | Page/region identity, ngôn ngữ, tài liệu thay version |
| DeepTutor `agents/video_lesson/layout_check.py` và runtime cùng miền | Scene/layout review trước công bố | Adapter tùy chọn sau khi chọn renderer; không thay export ngay | Study visual/video pipeline | Text/math overflow, missing browser, audio-duration, MP4 thực |
| OpenKB `openkb/agent/query.py` | index -> summary/concept/entity -> bounded page/image read | Adapt navigation tools vào ToolRegistry | TARGET knowledge navigator + Evidence Agent | Full-source scope, stale tree, missing wiki, bounded reads |
| OpenKB `openkb/indexer.py` | Normalize page/tree, renderer cho summary | Chỉ trích helper độc lập sau license/dependency review; PageIndex qua adapter nếu chọn | Document preprocessing + TARGET knowledge indexing | PDF range, vector-only figure, parser/model versions |
| OpenKB `openkb/agent/compiler.py` | Compile concept/entity và incremental context | Thiết kế lại dependency/publication; không copy removal semantics lỗi | TARGET knowledge compiler/health task | A+B -> B, delete/ACL/version, crash staging/publish |
| Video-RAG `src/preprocessing/{video_extractor,slide_detector,transcription,ocr_processor}.py` | Mô hình frame/scene/ASR/OCR và interval | **Chưa sao chép code**; triển khai độc lập/đợi xác minh license | TARGET video worker trong ingestion hiện có | Timestamp 0, chunk boundary, corrupt media, resource/cancel |
| Video-RAG `src/agent/tools.py`, `src/vector_store/schemas.py` | Temporal/cross-modal tool shape và locator | Thiết kế lại trên PostgreSQL/MinIO; không lấy adapter đang lệch | Retrieval adapters + multimodal services | Giữ frame path/asset ID/end time, same-media join, parity sync/stream |

### 14.1. Giấy phép và xuất xứ code

Xiajiao khai báo MIT; DeepTutor và OpenKB có LICENSE Apache-2.0; OpenAgents root Apache-2.0, connector khai báo MIT. Trước khi trích source phải kiểm file/package/dependency, giữ copyright/license/NOTICE tương ứng và lưu commit/hash, phạm vi thay đổi, test port trong hồ sơ third-party của dự án.

Multimodal-Video-RAG không có LICENSE tracked được tìm thấy tại snapshot khảo sát, dù README nói MIT. **Chưa đưa source repo này vào TheDocAI cho tới khi xác minh quyền sử dụng.** Có thể thiết kế hệ thống từ bài toán và các nguyên tắc đã phân tích, nhưng không coi một dòng README là đủ giải quyết việc phân phối code. Không nhập model weights, dataset hay asset minh họa theo giấy phép của source code một cách mặc định.

## 15. Những phần chủ động không kế thừa

- Không mở network Agent/CLI/MCP tùy ý hoặc shell execution để đáp ứng một yêu cầu học tập thông thường.
- Không dùng prompt “bạn chỉ được dùng tool X” thay kiểm allowlist/schema/ACL tại executor.
- Không copy Xiajiao condition parsing hoặc fail-open khi LLM lỗi; không cho generic reviewer thay Critic nguồn/learner policy.
- Không lấy SQLite fixture test của OpenAgents để kết luận lease/advisory lock PostgreSQL đã đúng.
- Không dùng wiki AI, memory tự trích hoặc output của peer làm nguồn độc lập cho một claim.
- Không mang nguyên Qdrant/Milvus backend khác nhau, timestamp suy đoán và confidence normalization của Video-RAG vào serving path.
- Không thay provider manager bằng cấu hình key rải ở các repo; không để một external worker truy cập toàn bộ tài khoản.
- Không xem render được hình/HTML là đã xuất MP4 đạt thời lượng, đọc được nguồn hoặc có hiệu quả học tập.

## 16. Phạm vi source phải chạm khi triển khai

| Miền TheDocAI | Thay đổi mục tiêu | Blast radius |
|---|---|---|
| `services/agentic/` và `services/agents/` | Message/task contracts, capability dispatcher, dynamic scheduling, continuation, projection | Cao: mọi đường P3, recovery, event và budget |
| `api/v1/chat.py`, `services/conversation/chat_pipeline.py` | Admission/scope, Send/Edit staging, interaction/reconnect integration | Cao: giữ fast/standard/Agent/image/Study routes trong Chat thống nhất, không phục hồi LLM-only route |
| `db/models.py`, Alembic | Message/dependency/generation/interaction schema sau schema review | Cao: migration, FK, uniqueness, backfill, rollback compatibility |
| Queue agentic/index/enrichment và outbox | Durable continuation, compiler/index worker, staged side effects | Cao: lease, broker retry, crash/replay và tài nguyên |
| `services/documents/`, `services/search/` | Knowledge navigation, native discovery, video temporal và canonical locator | Cao: source completeness/ACL, recall, latency, capability publication |
| `services/learner/`, `services/memori/`, `services/study/` | Learning loop và lesson packet, reuse approval/extraction policy | Vừa đến cao: dữ liệu cá nhân, grading, side effects |
| `fe/` Chat/trace/viewer/learning và Agent Manager mới | Collaboration thread, membership/@mention, interactions, native citation navigation | Vừa đến cao: optimistic state, reload/replay và accessibility; `frontend/` chỉ sửa tương thích cần thiết trước rollout |
| Provider/Auto | Truyền task/features/budget; telemetry theo call | Có giới hạn: không viết lại routing chỉ để thêm agent dialogue |

Không cần đổi auth nền tảng, frontend framework hoặc storage stack. Số file/ước lượng công sức chính xác cần work breakdown sau phase 0; chưa có căn cứ để hứa hoàn tất trong một lượt sửa hoặc vài ngày.

## 17. Lộ trình triển khai và rollback

Thứ tự dưới đây thay phase cũ; việc cụ thể/file/phân công/checklist nằm trong
[plan triển khai chính](../../IMPLEMENTATION_PLAN.md). Không chạy lại campaign
644 mục trước khi được bắt tay code. Mỗi lát cắt chỉ kiểm hẹp cần thiết; gate
nghiệm thu rộng và benchmark ở giai đoạn 9. Mở feature cho người dùng vẫn cần
kiểm an toàn tương ứng; không coi ưu tiên code là bỏ validation/ACL.

| Giai đoạn mới | Xây trước | Rollback / giới hạn |
|---|---|---|
| 0 | Chốt DTO, migration delta, quyền và vị trí tích hợp `/fe` | Không sửa runtime chỉ để lập plan |
| 1 | Agent CRUD/config/skills/membership, @mention, direct và auto reply thật | Flag capability mới; giữ handler cũ và lịch sử config |
| 2 | Message bus, dynamic tasks, Supervisor/Evidence/Critic cộng tác, work thread | Tắt collaboration; không xóa task/message đã lưu |
| 3 | Durable waiting/approval/Stop/resume, event replay/controller | Giữ read-only lịch sử và nhánh Edit chưa commit |
| 4 | Agent/shared memory, KB grants/folders, Study và generic artifact | Tắt binding mới; không xóa nguồn/notes/observation |
| 5 | Catalog/tree/dependency, native discovery, locator; video/temporal sau admission | Hybrid fallback cùng scope; video upload vẫn disabled tới khi đủ pipeline |
| 6 | Guided reading, learning session, deterministic decision và vòng Study/grade | Giữ Study/learner đã có; không tự duyệt lưu dài hạn |
| 7 | Bounded Deep Research, external consent/provenance/report | Nguồn ngoài mặc định disabled nếu chưa grant/adapter |
| 8 | Durable telemetry, media/security fixes, build `fe/` và release compatibility | Giữ image/default app trước rollout được duyệt |
| 9 | E2E tổng, security/load/recovery, đối sánh và người chấm, tài liệu release | Ledger v2 riêng, không biến snapshot cũ thành PASS mới |

Mốc giao đầu tiên: **tạo hai Agent từ DB → thêm vào conversation → @mention →
phản hồi model thật → reload lịch sử trên `fe/`**. Mốc kế tiếp mới là Supervisor
với hai Evidence task và Critic cộng tác thật. Knowledge/video/research không
được mở đồng loạt để làm chậm lát cắt này. Telemetry minimal và auth/scope cần
cho từng phase làm ngay trong phase, không chờ đợt hardening cuối.

## 18. Chi phí, latency và quan sát

Mỗi run giữ một hard deadline và tổng budget cho LLM/tool/token/cost; task deadline lấy phần còn lại. Không cộng mặc định 60 giây cho mỗi Agent hoặc mỗi lần fallback. Chặn admission tác vụ video vượt tài nguyên thay vì nhận rồi để chờ vô hạn.

Telemetry tối thiểu: request/task/run/attempt, role/instance, chosen/upstream model, scope fingerprint, candidate/read counts, cache hit, time-to-first-useful-output, TTFT, total latency, tokens/cost có nguồn dữ liệu, error/403/429, budget spent, retry và terminal reason. Không lưu nguyên prompt chứa dữ liệu cá nhân trong log mặc định.

Tối ưu có điều kiện: batch tool reads cùng nguồn; song song Evidence/Learning khi độc lập; cache tree/page/evidence theo version/scope; kiểm lại claim thay đổi và dependencies của chúng thay vì vô điều kiện verify tất cả. Chỉ reuse verdict khi claim, evidence, policy, scope và verifier version đều còn hợp lệ. Không cache phê duyệt như một quyền dùng lại vô hạn.

Đặt SLO từ baseline đã đo trên phần cứng/provider thực, báo p50/p95 và số lượt gọi; chưa tuyên bố OpenKB “nhanh hơn” hoặc multi-agent “đúng hơn” khi chưa có phép đo đối chứng.

## 19. Ma trận kiểm thử và nghiệm thu mục tiêu

Toàn bộ hàng dưới đây là **chưa kiểm thử tích hợp trong báo cáo này**. Mỗi hàng cần test selector, input/expected, source hash, môi trường, receipt và owner; unit pass không thay một hành trình người dùng thật.

| Nhóm | Ca bắt buộc | Tiêu chí chức năng/an toàn |
|---|---|---|
| Dialogue | Agent hỏi peer, peer không đủ dữ liệu, challenge, đổi kế hoạch | Có task/message thật; đúng người nhận; kết quả thay execution; không giả dialogue |
| Scheduling | Independent tasks, dynamic tasks, duplicate/cycle/unknown role, expired deadline | Đúng dependency/schema; không vượt concurrency/budget; fail closed |
| Recovery | Hai delivery, worker mất lease, kill trước/sau provider/result/commit | Một kết quả được chấp nhận; worker stale không publish; uncertainty của call được ghi |
| Send/Edit | Send đua Edit; hai Edit; cache/guardrail/sanitizer; FAILED/DONE; disconnect | Nhánh cũ giữ khi Edit thất bại; không orphan response; không dispatch Study trước commit |
| Waiting | Clarification/approval, trả lời trùng hoặc revision cũ, hết hạn, thu hồi quyền | Resume đúng checkpoint và actor; không giữ DB transaction trong lúc chờ |
| Event/UI | Reconnect nhiều lần, cursor cũ, event out-of-order, Stop, refetch | Một final bubble; một terminal verdict nhất quán; source/trace không mất khi reload |
| Navigation | Exact lookup, cây thiếu, summary sai, chưa compile, catalog lớn | Vẫn có fallback trong selected scope; không tải toàn corpus vào prompt |
| Lifecycle | A+B -> B, xóa/thay version, đổi ACL, crash khi publish | Không lộ nội dung A; stale artifact không thành source; generation nhất quán |
| Lexical/native | VI/EN, câu không nêu modality, bảng số/merged cells, hình không có OCR | Tìm được candidate đúng bằng kênh thích hợp; giữ source locator |
| Temporal | Timestamp 0, end unknown, before/after/overlap, nhiều video, scene change | Không timestamp giả; không nối chéo media; sync/stream cùng evidence semantics |
| Upload/media | File hỏng/đổi đuôi/giới hạn dài, ffmpeg task container, cancellation/retry | Từ chối trước side effect không hợp lệ; cleanup/idempotency; capability đúng |
| Teaching | Thiếu learner data, self-report, hint, rubric/source đổi, independent attempt | Không bịa mastery; teaching slice không tự đủ assessment; observation có provenance |
| Policy/model | Chat thống nhất, source constraints, @mention/strategy, image flags, tool/Study command, Auto/manual, 403/429/5xx | Không phục hồi hai source mode; giữ policy; không đổi model sau nội dung stream; bounded fallback và đúng user account |
| Privacy | Conversation chung, outsider, peer spoof, private artifact, source prompt injection | ACL kiểm ở từng tool/read/publish; không lộ Memori/learner/key qua peer hoặc UI |
| Video output | Bài học có hình/text/math/audio và MP4 | Đúng nội dung/layout, thời lượng đo trên file xuất; không lấy render preview thay export |

Trước mở rộng cohort, chạy regression FE/BE toàn phạm vi bị ảnh hưởng trong môi trường cách ly. Live calls dùng tài khoản được phép, input công khai/disposable, budget nhỏ và báo riêng lỗi quota/upstream với lỗi logic sản phẩm.

## 20. Đánh giá nghiên cứu và tiêu chí quyết định

Không coi “tích hợp năm repo” là đóng góp nghiên cứu tự thân. Ba trọng tâm cần đo là **cộng tác có kiểm soát**, **phân tích học liệu đa phương thức có nguồn**, **quyết định học tập dựa trên dữ liệu cá nhân**.

| Câu hỏi | Đối chứng/ablation | Metric và kiểm soát |
|---|---|---|
| Dialogue có hữu ích hơn pipeline cố định? | P3 hiện tại; dispatcher không peer dialogue; dispatcher có bounded dialogue | Task completion/coverage, claim precision, citation correctness, chi phí, p50/p95; cùng task/source/model budget |
| Knowledge navigation có tìm đúng tài liệu hơn? | Hybrid hiện tại; +catalog/tree; +concept; navigation không fallback | Document/section Recall@k, MRR/nDCG, evidence precision, source read/token cost; full selected corpus, không chỉ candidate-scoped |
| Đa phương thức có thực sự được dùng? | Text-only; text+native; +temporal/cross-modal; router keyword vs corpus-aware | Visual/table evidence retrieval, region/cell accuracy, temporal overlap/seek correctness, answer faithfulness; tách câu bắt buộc nhìn ảnh khỏi câu chỉ cần OCR |
| Quyết định học có đúng hơn? | Không learner state; rule/constraint baseline; +observations; +learning loop | Expert policy review, prerequisite/risk violations, calibration nếu có gold, usefulness; learning gain cần thiết kế nghiên cứu riêng |

Chốt dataset split, manifest, gold locator/claim và ngưỡng go/no-go **trước đợt đánh giá**; không chỉnh ngưỡng sau khi thấy kết quả để báo đạt. Dev/pilot hiện có không tự trở thành held-out test. Ghi rõ model/provider/version và thực hiện paired comparison khi phù hợp; không đổi model giữa baseline và treatment rồi quy toàn bộ chênh lệch cho Agent.

Điều kiện bất biến: không rò ACL/nguồn, không thay nhánh Edit sai, không publish claim không qua policy, không mất correlation hoặc phát hai final answers. Chỉ mở rộng khi bộ kiểm tra an toàn tương ứng không có lỗi tái hiện; không suy ra “100% đúng với mọi prompt”. Cải thiện chất lượng/latency cần ngưỡng định lượng từ protocol và kết quả mới.

## 21. Những gì đã được kiểm tra ở các repo, không phải nghiệm thu tích hợp

| Repo | Kết quả lịch sử trong báo cáo riêng | Giới hạn cần giữ |
|---|---|---|
| DeepTutor | Nhóm A 61 pass/13 skip; nhóm B ban đầu 197 pass/2 fail, sau bổ sung dependency tạm kiểm lại đúng hai ca đều pass | Không phải full suite sạch mới; health/UI không phải AI/KB generation; có teardown/dependency limitations |
| Xiajiao | 53 upstream tests pass và helper probes | Không chạy provider/UI thật; probe còn phát hiện executor/condition boundaries |
| OpenAgents | Connector 220 pass/1 skip; ONM 65 pass; backend chọn lọc 219 pass | SQLite fixtures, môi trường thử không hoàn toàn độc lập; chưa PostgreSQL distributed/provider/browser E2E |
| OpenKB | 635 pass/3 fail ở lượt cuối được ghi; HTTP smoke và boundary probes | Còn Windows permission/symlink failures; không chứng minh AI search nhanh/đúng trên corpus thực |
| Multimodal-Video-RAG | 30 file syntax check; 18 quan sát/probe gồm phản ví dụ | Không có pytest suite thu thập được; app bị dependency chặn; không E2E và không phải 18 chức năng đạt |

Receipt, lỗi môi trường, negative controls và giới hạn đầy đủ ở năm báo cáo nguồn. Lượt tổng hợp này không chạy lại model/account, không tạo video, không sửa serving DB, không nâng dependency và không triển khai chức năng mới.

## 22. Tài liệu phải đồng bộ khi bắt đầu triển khai

Khi mỗi phase thực sự thay source, cập nhật cùng phase: [Codebase Inventory](../../CODEBASE_INVENTORY.md), [API Reference](../../API_REFERENCE.md), [ERD](../../ERD_DIAGRAM.md), [Agent architecture](../../FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md), [Chat modes](../../chat_modes_matrix.md), [preprocessing](../../DOCUMENT_PREPROCESSING_PIPELINE.md), [Auto Router](../../AUTO_MODEL_ROUTER_ARCHITECTURE.md) nếu routing bị chạm, [manual test plan](../../MANUAL_CHAT_TEST_PLAN.md), [research protocol](../../RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md) và các flow tương ứng trong [UML](../../uml/README.md).

Sơ đồ current-state và bản xuất HTML/PNG/Word chỉ đổi sang kiến trúc mới sau khi có implementation phù hợp. Bản thiết kế này không thay thế ERD/API đang chạy. Giữ các receipt cũ và bổ sung post-change evidence; không sửa lịch sử để biến đề xuất thành kết quả đã đạt.

**Quyết định cuối:** nâng TheDocAI theo hướng **Supervisor + typed collaborative tasks/messages + source-backed knowledge navigation + canonical multimodal/temporal evidence + adaptive learning capabilities**, trên nền tảng hiện có. Kế thừa cách làm và phần source phù hợp từ năm repo, nhưng quyền, dữ liệu gốc, kiểm chứng và transaction vẫn do TheDocAI kiểm soát.

## 23. Phạm vi hoàn tất của lượt tổng hợp

Đã tạo bản thiết kế này, cập nhật mục lục research và catalog, sinh lại inventory từ working tree và đối chiếu literal cache policy với source. Không sửa application runtime, schema, cấu hình provider hay năm báo cáo khảo sát gốc.

Kiểm thử công cụ duy trì tài liệu: `python -B scripts/test_documentation_maintenance.py` đạt **14/14**. Đây là test của công cụ tài liệu, không phải test chức năng tích hợp năm repo.

Gate `python scripts/maintain_documentation.py --catalog --check` vẫn chưa sạch do file `docs/research/52300082_52300065_52300038.pdf` đang thiếu, dẫn đến cả lỗi link và preservation. Không sửa manifest hoặc giả tạo PDF để bỏ lỗi này. Các liên kết và literal contract của bản thiết kế được kiểm riêng; không dùng kết quả đó để tuyên bố toàn bộ hồ sơ đã đầy đủ.
