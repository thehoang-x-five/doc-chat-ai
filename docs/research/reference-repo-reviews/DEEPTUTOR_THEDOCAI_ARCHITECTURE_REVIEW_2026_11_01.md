# Đối chiếu kiến trúc DeepTutor và TheDocAI

Ngày đọc source và chạy thử: 01/11/2026.

## 1. Phạm vi và trạng thái chạy thử

- DeepTutor local: `C:/Users/THINKPAD/Documents/GitHub/DeepTutor`, commit `f7aed0744c36c5afef16a4261c31ebee1208cac2`, release `v1.7.1`.
- Image chính thức: `ghcr.io/hkuds/deeptutor:1.7.1`; OCI revision trùng commit local, không phải một bản `latest` chưa đối chiếu.
- Image index digest: `sha256:4982ca6bf43b98431366b43d1fec674a63656db3fbe49ba18c674bb6f19196dd`.
- Container thử riêng: `deeptutor-review-20261101`; volume `deeptutor-review-data-20261101`; giới hạn 2 CPU, 4 GiB RAM.
- UI: http://localhost:3782/chat ; API: http://localhost:8001 . Chỉ publish cổng trên loopback.
- `GET /health/ready`: HTTP 200, `{"status":"ready"}`. UI `/` chuyển sang `/chat`, trả HTTP 200.
- `GET /api/settings/readiness`: `ok=false`, Chat model chưa được chọn; không có KB. Điều này khác với API liveness/readiness.
- Chưa đưa API key, tài khoản CloudCode hoặc dữ liệu học liệu của TheDocAI sang DeepTutor. Chưa xác minh sinh câu trả lời, chất lượng truy xuất, video hay hiệu quả học tập bằng provider thật.
- Bản thử dùng coordinator in-memory, một backend worker; không phải thử cấu hình Redis nhiều worker hoặc sandbox sidecar.
- Không rebuild, restart, thay cấu hình hoặc mount dữ liệu từ các container TheDocAI.

## 2. Kiến trúc Agent thực tế

```text
Web / CLI / Python SDK
  -> TurnApplicationService
     - nhận yêu cầu, chống gửi trùng theo submission ID
     - quản lý turn/session, cancel và subscription
     - replay event theo sequence
  -> TurnRuntimeManager / TurnEngine
  -> ChatOrchestrator
     - chọn capability được yêu cầu; mặc định là chat
     - UnifiedContext và StreamBus riêng cho lượt chạy
  -> Capability
     - Chat / Deep Solve / Deep Research / Mastery / Video Lesson ...
  -> Agent loop hoặc pipeline chuyên biệt
  -> ToolRegistry + policy gắn tool + provider
  -> sự kiện, kết quả, usage và trạng thái lượt chạy
```

Không nên mô tả DeepTutor là bốn Agent cố định cùng chạy trong mọi câu hỏi. Source hiện tại dùng một engine dùng chung với nhiều capability; một số capability có nhiều giai đoạn hoặc nhiều nhánh công việc.

### Chat

`AgentLoop` gọi model theo từng vòng. Nếu model yêu cầu tool, runtime thực thi tool và đưa kết quả trở lại hội thoại. Không gọi tool thì có thể kết thúc. Mặc định pipeline có 8 vòng khám phá, có phần kết thúc có giới hạn; không phải được phép lặp vô hạn.

Nội dung ở vòng gọi tool có thể hiện như lời dẫn tiến trình. Chat mặc định không có một lượt Critic độc lập bắt buộc kiểm mọi claim trước khi phát hành giống P3 của TheDocAI. Các capability có thể bổ sung điều kiện kết thúc hoặc buffer riêng; không nên suy ra tất cả mode có cùng hành vi phát hành.

### Tools và Capabilities

- Tool là thao tác có đầu vào/kết quả: tìm nguồn, đọc tài liệu, hỏi người dùng, cập nhật trạng thái học, tạo hình, thực thi mã khi được phép.
- Capability sở hữu một quy trình: phân tích nghiên cứu, giải bài, dạy học theo mastery, tạo bài học hoạt hình.
- `compose_enabled_tools` kết hợp lựa chọn của người dùng, nguồn đã đính kèm, cờ khả dụng, tool sở hữu của capability và policy. Không đưa mọi tool vào mọi request.
- Registry/capability là ý tưởng TheDocAI đã có một phần. Công việc cần làm là củng cố contract và hành vi, không tạo thêm một registry trùng chức năng.

### Deep Solve

Dùng lại Chat Agent loop, bổ sung `solve_plan`, `solve_finish_step`, `solve_replan` và trạng thái kế hoạch. Capability này không còn một chuỗi nhiều Agent chuyên biệt riêng như có thể suy luận từ tài liệu cũ. Kế hoạch và ngân sách replan được giữ bởi engine/tool, không chỉ bởi lời nhắc.

### Deep Research

1. Hỏi làm rõ qua `ask_user`, có giới hạn số vòng.
2. Tách chủ đề, cho người dùng xem và xác nhận outline.
3. Mỗi chủ đề có một vòng tìm hiểu riêng; hàng đợi động cho phép bổ sung chủ đề. Scheduler chạy nối tiếp hoặc song song theo giới hạn.
4. Viết báo cáo từ bằng chứng và CitationManager theo từng phần.

Giá trị đáng học là phân rã mục tiêu và quản lý công việc có giới hạn. Việc có CitationManager hoặc nhiều nhánh không tự chứng minh mọi nhận định được nguồn hỗ trợ.

### Mastery Path

- Tách mục tiêu kiến thức khỏi giao diện Chat chung.
- Policy thuần quyết định mục tiêu tiếp theo từ tiến độ và bằng chứng, không cần gọi LLM cho mọi quyết định trạng thái.
- Memory/procedure có ngưỡng định lượng; concept/design có đánh giá định tính. Source hiện có ngưỡng 0,9 cho nhóm định lượng; đây là chính sách cấu hình trong code, không phải xác suất đã hiệu chỉnh cho mọi môn học.
- Phân biệt tự khai đã biết và năng lực được hệ thống đánh giá.
- Có trạng thái đã giải thích, thực hành có trợ giúp và chứng minh độc lập; một số nhiệm vụ hình ảnh yêu cầu bằng chứng thị giác riêng.
- Gói bằng chứng bài học kiểm phạm vi nguồn, phiên bản, mục tiêu và trang PDF; ảnh đưa vào request, không lưu toàn bộ pixel vào LearningStore.

### Subagent và Partner Group

Có cơ chế hỏi delegate như Claude Code/Codex hoặc Partner được cấu hình. Backend, thư mục và ngân sách được đưa vào server-side, không để model tự chọn tùy ý. Partner Group có giao thức đề xuất gọi peer, giới hạn hop và kiểm soát phần trả lời công khai.

Không cần đưa delegate CLI có quyền rộng vào TheDocAI để chứng minh multi-agent. Bốn vai trò của TheDocAI vẫn nên là ranh giới trách nhiệm chính; bổ sung trao đổi typed task/result và bằng chứng khi thực sự cần.

### Video Lesson

```text
Yêu cầu -> model viết Lesson.tsx + lời đọc
        -> TTS và chuẩn bị Remotion runtime
        -> compile + render khung mẫu trong JS WebAssembly sandbox
        -> kiểm bố cục bằng browser nếu khả dụng
        -> sửa có giới hạn
        -> HTML kèm Remotion Player
```

Source giới hạn 4 attempt và 2 vòng phản hồi bố cục. Runtime ghim dependency, không fallback thực thi mã model trực tiếp trong JavaScript host. Kiểm layout có đo vùng chữ, chồng lấn, nét vẽ và vùng phụ đề.

Đây không phải pipeline mã hóa MP4 phía server. Source cũng có nhánh giữ bundle đã build được nếu sửa sau thất bại; khi kiểm layout không khả dụng, có thể dừng sửa và xuất bản bản build được. Vì vậy compile thành công không đồng nghĩa bố cục đẹp, chính xác khoa học hoặc đã vượt kiểm ngữ nghĩa.

### Persistence và recovery

- Có submission identity, turn status, lease/fencing token, sequence và event replay.
- `TurnEventJournal` phát sự kiện lên coordinator rồi batch ghi durable; terminal flush giữ thứ tự. Đây không phải durable-write-before-publish cho mọi token trong mọi mode.
- `TurnRecoveryService` chuyển lượt mất worker sang `failed`, mã `WORKER_LOST`, cho phép regenerate. Event replay không phải tiếp tục tính toán từ checkpoint.
- TheDocAI đã có checkpoint/recovery P3 có giới hạn. Không nên thay bằng cơ chế yếu hơn chỉ vì DeepTutor có giao diện replay tốt.

### Knowledge và memory

`RAGService` gắn từng KB với pipeline: LlamaIndex, PageIndex, GraphRAG, LightRAG hoặc các kết nối KB ngoài. PageIndex đi qua bộ tool suy luận/đọc cây riêng, không qua cùng hàm semantic search. Có khai báo provider không có nghĩa bản cài mặc định đã sẵn dependency/credential hoặc đã đo chất lượng provider đó.

Memory có snapshot/trace/consolidation và learning journal riêng. Một hướng hữu ích là giữ mission/phiên gần nhất ngắn gọn, chỉ tải lịch sử chi tiết khi cần. Không thay Memori có phê duyệt và ACL hiện tại bằng cơ chế tự ghi/nhớ của một hệ thống khác mà chưa thiết kế lại consent, retention và quyền riêng tư.

## 3. Đối chiếu với TheDocAI hiện tại

Đối chiếu trực tiếp `workflow_engine.py`, `plan_validator.py`, `agent_registry.py`, `evidence_agent.py`, `study_visual_service.py` và sổ phát hiện W00-W10. Đây không phải full audit lại mọi module TheDocAI.

| Mảng | TheDocAI đã có | Nên cải thiện |
|---|---|---|
| Điều phối | Bốn vai trò, typed DAG, dependency scheduler, budget và registry | Mục tiêu nhiều phần tạo các nhiệm vụ có outcome rõ; replan dựa phần thiếu, không chỉ lặp lại nguyên prompt |
| Bằng chứng | Tool semantic/lexical/relational/visual/table/temporal, provenance | Khám phá capability theo nguồn; câu không nhắc hình/bảng vẫn tìm được nguồn native liên quan |
| Tương tác | Stream trace và human approval cho hành động được hỗ trợ | Clarification khác approval: thêm yêu cầu làm rõ có cấu trúc và trạng thái chờ an toàn |
| Kiểm chứng | Claim/evidence gate, Critic, partial answer | Chỉ sửa phần thiếu; cache verdict phải gắn claim hash, nguồn/version/scope và verifier policy |
| Cá nhân hóa | LearningObservation, LearnerMastery, profile/ranker | Khép vòng mục tiêu -> chẩn đoán -> bài học -> bài làm -> cập nhật -> quyết định tiếp |
| Độ bền | Outbox, atomic finalizer, bounded P3 recovery | Decouple vòng đời turn khỏi kết nối; replay tuần tự, chốt trạng thái cuối duy nhất, bảo toàn Edit |
| Video | AI illustration, text/công thức do renderer sở hữu, OCR/asset/export gate | Bổ sung renderer scene có cấu trúc cho bảng/công thức/quy trình; AI ảnh chỉ dùng ở cảnh cần minh họa |
| Vận hành | Trạng thái provider/model, usage và budget | Phân biệt module đã cài, cấu hình đủ và lượt gọi thực thành công; không hiển thị mọi khả năng là Ready |

Điểm thiếu rõ từ source TheDocAI: `_select_tool` mặc định chọn `search_semantic_evidence:v2` với vector/lexical; visual/table được bật theo intent rõ. Nhiều metadata/trang/asset không tự làm cho câu trung tính có native discovery. Đây là W03/A02 còn mở, không được ghi đã triển khai.

## 4. Kiến trúc đề xuất cho TheDocAI

```text
Chat / Study / Reading
  -> Turn Service + ownership + source policy + idempotency
  -> Supervisor P3
     -> Goal contract / clarification khi thực sự cần
     -> Typed task plan + PlanValidator + global budget
     -> Evidence branch(es) + Learner branch khi liên quan
     -> Draft có nguồn
     -> Critic: accept / sửa phần thiếu / truy xuất có mục tiêu
     -> Learning decision + approval nếu có side effect
  -> Atomic finalizer + outbox + event replay
  -> Study execution / practice / observation
  -> cập nhật learner state cho quyết định tiếp theo
```

Đây là kiến trúc mục tiêu, không phải thay đổi runtime đã thực hiện trong lượt đọc DeepTutor. Auto chọn model và Supervisor chọn nhiệm vụ là hai lớp khác nhau; không trộn độ khó chọn provider với policy bằng chứng và quyền truy cập.

## 5. Thứ tự thực hiện và phạm vi chạm

| Ưu tiên | Gói | Phạm vi dự kiến | Kiểm chứng bắt buộc |
|---|---|---|---|
| 1 | Native evidence discovery | Vừa: capability của nguồn, Evidence Agent, retrieval adapter, fusion/rerank và provenance | Câu trung tính về text/image/table/time; giới hạn nguồn, không có modality, index thiếu; so dev retrieval/answer trước bật default |
| 2 | Clarification + partial answer | Vừa đến lớn: contract, trạng thái run, Chat API/SSE, UI, TTL/cancel/Edit | Disconnect/reconnect, trả lời trùng, input đến muộn, đổi scope; không tự phê duyệt hay giữ transaction DB qua lúc chờ |
| 3 | Goal-driven P3 planning | Lớn: Coordinator, typed plan, scheduler, per-task artifact và budget/recovery | Plan sai schema/chu trình/tool, nhánh song song lỗi, replan, crash, duplicate delivery; không bỏ Critic để tăng completion |
| 4 | Closed-loop learner | Lớn: objective/concept, observation, ranking, Study/practice/UI | Không có dữ liệu phải chẩn đoán; tách self-report và assessed; quyền riêng tư; expert review và đánh giá riêng |
| 5 | Scene renderer cho video | Vừa đến lớn: scene contract, render worker, sandbox, audio timing, export | Chữ/công thức/bảng đúng; frame/overlap; A/V duration; MP4 thật. Không lấy HTML play được thay tiêu chí xuất MP4 |
| Nền tảng song song | Telemetry và turn replay | W02/W04: DB/outbox/session/API/UI, retention | CAS/lease/idempotency, seq không trùng, terminal đúng, Edit không có artifact mồ côi; không hứa exactly-once phí upstream |

Không nên triển khai toàn bộ trong một đợt. Giữ nguồn dữ liệu, ACL, ba mode Chat, lựa chọn model thủ công và atomic Send/Edit hiện có. Bật capability mới theo feature flag với receipt trước/sau và rollback.

## 6. Kiểm thử thực hiện trong lượt đọc

Nhóm A:

```text
tests/agents/video_lesson/test_runtime.py
tests/agents/video_lesson/test_isolation.py
tests/agents/video_lesson/test_layout_check.py
tests/services/session/test_turn_runtime_subscribe.py
tests/capabilities/test_partner_group_capability.py
```

Kết quả: **61 passed, 13 skipped, 11 warnings**. Các skip cần Node kèm bộ Remotion npm chưa cài. Cuối run có cảnh báo task `_flush_live_prefix` còn pending; không coi teardown là sạch hoàn toàn.

Nhóm B:

```text
tests/agents/chat/test_agent_loop.py
tests/services/session/test_turn_runtime.py
tests/runtime/coordination/test_journal_recovery.py
tests/multi_user/test_learning_policy.py
```

Kết quả ban đầu: **197 passed, 2 failed**. Cả hai lỗi là `ModuleNotFoundError: defusedxml` ở môi trường host; package này thuộc requirements/dev/parsing và đã có trong container đang chạy. Không phải bằng chứng rằng chức năng Chat trong container lỗi tương tự.

Kiểm lại đúng hai ca sau khi bổ sung `defusedxml==0.7.1` vào thư mục tạm: **2 passed in 6.23s**. Không cài vào Python global, không sửa source để làm test đạt. Kết quả nhóm B là 197 ca đạt ở lượt đầu và hai ca đạt ở lượt kiểm lại, không phải một lượt full suite sạch đã chạy lại toàn bộ.

Môi trường host: Python 3.13.2, `PYTHONDONTWRITEBYTECODE=1`, `DEEPTUTOR_HOME` trỏ vào thư mục tạm. Nhóm B và lượt kiểm lại tắt plugin pytest tự nạp, nạp riêng `pytest_asyncio.plugin`; lượt kiểm lại thêm thư mục dependency tạm vào `PYTHONPATH`. Cả hai lượt dùng `-p no:cacheprovider`; không ghi cache vào source repo.

Kết thúc: container DeepTutor healthy; 13 dịch vụ TheDocAI đang chạy vẫn healthy. `git status --short` của DeepTutor rỗng, không có thay đổi source do lần chạy thử.

Các test trên là kiểm thử thành phần với fixture/double, không phải benchmark hay E2E AI thật. Không chạy full test suite của hai dự án trong lượt này.

## 7. Nguồn mã chính để tự đối chiếu

Đường dẫn tính từ root DeepTutor:

- `deeptutor/app/service.py`: nhận lượt, chống gửi trùng, subscribe/replay.
- `deeptutor/runtime/turn_engine.py`, `orchestrator.py`: dispatch capability.
- `deeptutor/core/capability_protocol.py`: manifest và protocol.
- `deeptutor/agents/loop/agent_loop.py`, `pipeline.py`: vòng lặp và giới hạn.
- `deeptutor/agents/_shared/tool_composition.py`: policy tool theo context.
- `deeptutor/capabilities/solve/capability.py`: Deep Solve dùng lại loop.
- `deeptutor/agents/research/pipeline.py`: phân rã và hàng đợi chủ đề.
- `deeptutor/learning/policy.py`, `lesson_evidence.py`: mastery và nguồn bài học.
- `deeptutor/capabilities/subagent/capability.py`, `partner_group/capability.py`: delegate và peer protocol.
- `deeptutor/agents/video_lesson/{capability,runtime,layout_check}.py`: Remotion, bounded sửa và kiểm bố cục.
- `deeptutor/runtime/coordination/{journal,recovery}.py`: replay và giới hạn recovery.
- `deeptutor/services/rag/{service,factory}.py`: KB-bound retrieval engine.
- `deeptutor/services/config/readiness.py`: trạng thái cấu hình độc lập health.
- `docker-compose.ghcr.yml`, `Dockerfile`: image chính thức và khởi động.

Nếu tái sử dụng code, cần giữ license/attribution Apache-2.0 và kiểm license của dependency/asset riêng. Việc tham khảo hay khởi chạy một repo không tự tạo bằng chứng về novelty hoặc ưu thế nghiên cứu của TheDocAI.

## Kết luận

Nên kế thừa các cơ chế cụ thể, không thay toàn hệ thống bằng DeepTutor. Trọng tâm phù hợp đề tài là **lập kế hoạch có kiểm soát, bằng chứng đa phương thức và vòng quyết định học tập có phản hồi**. Giữ các chốt bằng chứng, privacy và transaction của TheDocAI; đo từng cải thiện trước khi khẳng định chất lượng.
