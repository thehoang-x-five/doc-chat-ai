<a id="chuong-21"></a>
## 21. Sổ Tay, Study Và Quyết Định Học Tập Từng Bước

### 21.1. Cách Đọc Kiến Trúc Và Phạm Vi Đã Kiểm Chứng

Ba phần liên quan nhưng không đồng nhất: **Notebook** lưu trang và trao đổi theo trang; **Study** tạo học liệu bằng tác vụ nền; **Learning** mở học liệu, ghi nhận luyện tập và trình bày hồ sơ. Một câu trả lời Notebook không mặc nhiên là bài kiểm tra; một tệp PDF không phải học liệu tương tác; đánh dấu đã đọc không chứng minh thành thạo.

Chương đối chiếu mã nguồn hiện tại ngày 26/11/2026 với `docs/uml/09_study_tasks_full_flow.puml` và `docs/uml/surfaces/04_notebook_assistant_architecture.puml`. Đây là kiểm chứng tĩnh, không chạy AI, worker, migration hay thao tác cơ sở dữ liệu. Các kiểm thử được dẫn là đặc tả đối chứng đã đọc, không phải kết quả chạy mới. Không suy diễn mã nguồn thành trạng thái triển khai hoặc chất lượng nhà cung cấp.

Sơ đồ Study mang tiêu đề rà soát 26/10 nhưng đã được bổ sung về sau. Có ba điểm cần sửa trong cách hiểu: tuyến `/transformations` hiện chuyển sang `/chat?...&study=1`; khối K nói model chỉ định không chuyển ngầm, trong khi `_call_llm()` có ngoại lệ quota/model ngừng hỗ trợ; chú giải “mọi generation đều là Job” chỉ đúng luồng durable đang mô tả, không bao trùm các API đồng bộ còn tồn tại.

**Đối chiếu:** [App.tsx:59](../../../fe/src/App.tsx#L59), `LegacyStudyRedirect`; [workspaceModel.ts:25](../../../fe/src/lib/workspaceModel.ts#L25), `studyChatUrl`; [study.py:406](../../../server/app/api/v1/study.py#L406), `create_quiz`, `generate_artifact`.

### 21.2. Trang, Bản Nháp Và Hội Thoại Là Ba Danh Tính Khác Nhau

Người mới có thể hình dung trang như tài liệu đang soạn, thread như cuộc trao đổi về tài liệu đó. Trang đã lưu có `page_key=note-{fact_id}`, thuộc `MemoriEntityFact` loại `study`, đúng người sở hữu và workspace. Trang chưa lưu dùng `draft-{UUID}`. Chuỗi khóa đúng định dạng không thay thế kiểm tra quyền: `authorize()` còn kiểm tài khoản, refresh session chưa thu hồi/hết hạn, workspace và thành viên.

Một trang lưu có thể chứa nhiều thread độc lập. Không truyền `thread_id` nghĩa là thread mặc định tương thích dữ liệu cũ; truyền ID thì phải đúng owner/workspace/page. Mỗi thread có revision, reset marker, lượt trao đổi và summary riêng. `create_thread()` dùng UUID xác định từ khóa yêu cầu, giới hạn kiểm tra 100 hội thoại/trang; danh sách phân trang tối đa 50. Đổi thread xác nhận bỏ câu hỏi/ảnh chưa gửi, không thay nội dung trang.

Khi bấm Lưu bản nháp, `NotebookNotes.save()` lấy revision rồi gọi `promote`. Payload chứa nội dung, SHA256, UUID idempotency và `confirmed=true`. `NotebookPageService.promote()` khóa trang, kiểm hash/revision, tạo study fact, chuyển các thread và binding tệp sang khóa note trong cùng transaction. Receipt giữ nguyên danh tính lượt; gọi lại cùng khóa/hash trả trang cũ. Draft đã chuyển bị chặn bằng `DRAFT_PROMOTED`, tránh tách lịch sử thành hai nơi. Đây là promotion tường minh, không tự lưu chỉ vì hỏi trợ lý.

**Đối chiếu:** [notebook_assistant_service.py:117](../../../server/app/services/study/notebook_assistant_service.py#L117), `authorize`, `_thread`; [notebook_workspace.py:54](../../../server/app/services/study/notebook_workspace.py#L54), `create_thread`; [notebook_page_state.py:32](../../../server/app/services/study/notebook_page_state.py#L32), `promote`; [NotebookNotes.tsx:129](../../../fe/src/components/notebook/NotebookNotes.tsx#L129), `save`.

### 21.3. Anchor Liên Kết Hội Thoại Với Đoạn Văn, Không Cấp Quyền Sửa

Anchor trả lời câu hỏi “cuộc trao đổi này nói về đoạn nào?”. `NoteThreadAnchor.bind()` yêu cầu trang đã lưu, nội dung editor bằng bản lưu, selection xuất hiện duy nhất. Nó gửi `thread_id`, revision của **page state**, hash toàn trang, `block_id` UUID, `start/end` theo Unicode codepoint và nguyên văn đoạn chọn. Frontend dùng `Array.from()` chuyển offset JavaScript sang codepoint tương thích phép cắt chuỗi Python.

Backend kiểm hash và `page.content[start:end] == text`, rồi cập nhật `anchors_json` theo thread. Một trang được kiểm giới hạn 100 anchor; ghi lại cùng anchor là idempotent. Revision anchor khác revision hội thoại: không dùng số vừa nhận sau gửi tin để đoán version anchor.

`locate_anchor()` tìm nguyên văn: không thấy trả `deleted_or_changed`; thấy nhiều lần trả `ambiguous`; đúng một lần trả `current` với offset mới. Ví dụ đoạn “Học truy hồi chủ động” chuyển xuống cuối trang vẫn tìm được; sao chép thêm lần nữa khiến vị trí mơ hồ; sửa một chữ khiến anchor không còn khớp. Không fuzzy matching, không đoán đoạn thay thế. `block_id` không có nghĩa toàn cây BlockNote được lưu với persistent block identity. Anchor cũng không tự trở thành selection của lượt hỏi: selection vẫn là trường gửi riêng.

**Đối chiếu:** [NoteThreadAnchor.tsx:23](../../../fe/src/components/notebook/NoteThreadAnchor.tsx#L23), `bind`; [notebook_page_state.py:10](../../../server/app/services/study/notebook_page_state.py#L10), `locate_anchor`, `anchor`; kiểm thử `test_exact_anchor_moves_but_never_guesses` trong [test_surface_workflows.py:31](../../cleanup/ARCHIVE.md#unavailable-0e654f30a8b88a51).

### 21.4. Một Lượt Hỏi Notebook: Trường Dữ Liệu, Context Và Evidence

`NotebookAssistantSend` cấm trường thừa. Hợp đồng gồm workspace/thread, câu hỏi tối đa 900 ký tự, trang 60.000, selection 20.000, model, ngôn ngữ `vi/en`, revision kỳ vọng, khóa idempotency và tối đa 20 document ID không trùng. Ảnh cần đồng bộ cờ/data/MIME; bộ kiểm tra chung nhận JPEG/PNG/WebP/GIF, kiểm base64 và chữ ký, dung lượng mặc định 10 MiB nhưng cấu hình được.

**Context** giúp hiểu điều đang soạn, không phải bằng chứng độc lập. `_prompt()` đưa question/page/selection qua guardrails, đóng gói trang và selection thành dữ liệu không đáng tin. `_context()` xét tối đa 256 cặp lượt cùng thread; selector chọn tối đa tám cặp gần và bốn cặp cũ theo budget byte `recent=10000`, `episode=6000`, `summary=4000`, mỗi item cộng 128 byte overhead. Không giữ nửa cặp. Rolling summary là đoạn trích gốc, không nhờ model bịa tóm tắt: tối đa hai đoạn/lượt, 64 mục và 24.000 byte tổng với overhead được tính trong `advance_summary()`.

**Evidence** có nguồn, quyền, locator và hash. `document_ids=[]` giữ page-only, không mở toàn thư viện. Khi chọn nguồn, `retrieve_sources()` gọi `search_lexical_evidence:v2`, top 6, kiểm Document/Chunk; nguồn Notebook còn chấp nhận `INDEXED`. Ảnh upload được `observe()` chuyển thành mô tả quan sát qua cùng model/runtime/budget, không fetch URL tùy ý. Raw ảnh cũ không đưa lại vào model; dependency ảnh vẫn kiểm theo thread. Backend có lưu attachment cho history, vì vậy không hiểu cờ provenance `raw_image_persisted=False` của observation là toàn Notebook không lưu ảnh.

Trang/history không tự được cấp citation. Nguồn đổi hash, bị xóa hoặc mất quyền làm answer phụ thuộc bị ẩn khi đọc history và bị loại khỏi recall.

**Đối chiếu:** [notebook_assistant.py:24](../../../server/app/schemas/notebook_assistant.py#L24), `NotebookAssistantSend`; [notebook_assistant_service.py:300](../../../server/app/services/study/notebook_assistant_service.py#L300), `_context`, `_prompt`; [notebook_context.py:37](../../../server/app/services/study/notebook_context.py#L37), `summary_item`, `advance_summary`; [notebook_evidence.py:30](../../../server/app/services/study/notebook_evidence.py#L30), `retrieve_sources`, `validate_receipt`; [notebook_vision.py:14](../../../server/app/services/study/notebook_vision.py#L14), `observe`.

### 21.5. Publication, CAS, Stop, Sửa Trang Và Tệp

`send()` lấy advisory transaction lock theo owner/workspace/page; các thread độc lập context nhưng thao tác ghi trên cùng trang vẫn tuần tự. Read dùng shared lock; thử sáu lần, cách 50 ms, rồi `THREAD_BUSY`. Admission kiểm revision và receipt trước AI. Cùng khóa khác request trả `IDEMPOTENCY_MISMATCH`; receipt sau reset không được replay. CAS, tức so-sánh phiên bản trước ghi, ngăn hai cửa sổ cùng dùng revision cũ ghi đè nhau.

`TurnRuntime` giới hạn tổng 32.000 input token, 10.000 output token, năm bước hoặc sáu khi có ảnh, 180 giây; draft completion riêng tối đa 4.096 output token. Vision/review cùng budget. Sau sinh, `review_answer()` và output guardrails chạy; trước commit kiểm lại session, nguồn và dependency dưới khóa. Transaction lưu cặp hỏi/đáp, tăng revision, page hash, evidence, context usage, summary và metadata tệp. SSE chỉ phát answer sau commit, theo thứ tự metadata/token/saved/done; progress có thể đến trước. Không phải token nhà cung cấp được công bố ngay.

Stop của `NoteCompanionSession` gọi `AbortController.abort()`: hủy chờ tại client, không có durable Stop endpoint kiểu Agent. Server nhận disconnect, kiểm cancellation trước commit và rollback; nếu commit đã xong, GET history hòa giải kết quả. Nhà cung cấp có thể tiếp tục xử lý. Không tự POST lại sau F5/lỗi. Reset dùng revision, xóa nội dung lượt/ảnh/summary/proposal và hàng `generated_document` cùng thread; giữ trang và thread khác, không khẳng định xóa mọi byte vật lý của storage.

Insert/Copy/Export là ba hành động reply hiện hành. Insert đổi bản editor khi người dùng chọn; trang đổi hash cần xác nhận lại. Lưu tay gửi `expected_content_hash`; API kiểm khi trường này có mặt, không phải mọi client legacy đều bắt buộc CAS. Tệp native MD/TXT/CSV/JSON/DOCX/XLSX/PDF/PPTX bám saved turn và thread thực; `export_source()` kiểm lại nguồn/reset. Menu “tệp của trang” lọc theo page, có thể gồm nhiều thread; lineage xuất/reset vẫn theo thread. Native export không dùng queue media hay chạy script model.

**Đối chiếu:** [notebook_assistant_service.py:460](../../../server/app/services/study/notebook_assistant_service.py#L460), `send`, `reset`; [notebook_assistant.py:186](../../../server/app/api/v1/notebook_assistant.py#L186), `send`, `_NotebookStream`; [NoteCompanion.tsx:163](../../../fe/src/components/notebook/NoteCompanion.tsx#L163), `send`, `stop`, `requestInsert`; [memori.py:962](../../../server/app/api/v1/memori.py#L962), `update_fact_content`; [document_file_repository.py:88](../../../server/app/services/study/document_file_repository.py#L88), `export_source`, `list_generated_files`.

### 21.6. Hồ Sơ Học Tập Và Công Thức Mastery Thực Sự

`LearnerProfileService.load()` chỉ đọc dữ liệu đúng user/workspace: mastery snapshot, 200 observation gần nhất, mục tiêu active, quiz/deck và context giới hạn. Truy vấn riêng mọi canonical `source_id` tránh nhập lại legacy ngoài cửa sổ 200. Legacy quiz chỉ nhận tối đa 20 attempt cuối có score/total nguyên hợp lệ, thời gian có timezone, không tương lai, không assistance. Không lấy hội thoại dài làm điểm.

`_record_learning_observation()` khóa theo user/workspace/concept và chống trùng khóa. Với `s=clamp(score,0,1)`, snapshot đầu là `m=s`, `n=1`, `c=0,2`. Lần sau:

```text
m_new = round((m_old*n + s)/(n+1), 4)
n_new = n+1
c_new = round(min(1, n_new/5), 4)
correct_count += int(s >= 0.7)
```

Dù version tên `weighted-observation:v1`, đường ghi này dùng weight 1 và trung bình theo số observation. `correct_count` đếm observation vượt ngưỡng, không phải tổng câu đúng. Khi đọc canonical snapshot, `estimate_mastery()` làm trơn:

```text
M = round((clamp(m,0,1)*max(n,0)+1)/(max(n,0)+2), 4)
```

Ví dụ hai quiz cùng concept đạt 3/5 và 4/5: snapshot lần lượt `0,6`, `0,7`; `n=2`, confidence `0,4`, correct_count `1`. Hồ sơ trả `M=(0,7*2+1)/4=0,6`, không phải `0,7`. Đây là làm trơn Beta(1,1), không xác suất thành thạo đã hiệu chuẩn.

Concept chưa có snapshot được gộp signal: `M=(sum(score_i*weight_i)+1)/(sum(weight_i)+2)`, confidence `min(1,sum(weight_i)/5)`. Không làm trơn lần hai cho nhánh này. Nếu trộn legacy vào canonical, mã ghép trung bình với prior weight `max(1,n)`, cộng số legacy vào attempts, rồi mới smoothing canonical. Profile confidence là trung bình confidence các concept, không trọng số. Quiz thường dùng tiêu đề bộ làm concept; flashcard dùng mặt trước, nên không mặc nhiên có ontology kỹ năng chuẩn hóa.

**Đối chiếu:** [study_practice_service.py:119](../../../server/app/services/study/study_practice_service.py#L119), `_record_learning_observation`; [profile_service.py:87](../../../server/app/services/learner/profile_service.py#L87), `estimate_mastery`, `load`, `concept_key`, `quiz_trend`.

### 21.7. Chọn Học Gì Tiếp: Điều Kiện, Xếp Hạng Và Ví Dụ

`LearningDecisionPolicy.requires_decision()` nhận diện yêu cầu tiến độ, điểm yếu, lịch ôn bằng luật văn bản. `evidence_scope()` phân biệt nguồn chọn, toàn kho và learner-only. Agent gọi `get_learner_profile:v1`, rồi chọn rank hoặc diagnose; đây không phải model tự đoán mastery từ giọng văn.

Ranker v11 yêu cầu profile confidence ít nhất `0,4` và concept **liên quan mục tiêu** có ít nhất hai observation, confidence `>=0,4`, source ID không rỗng. Hồ sơ tốt nhưng khác chủ đề vẫn chẩn đoán. Tính liên quan là heuristic token/cụm từ; câu hỏi chung ngắn có thể dùng toàn profile. Khi có concept chủ đề hợp lệ, ưu tiên bỏ tên activity chung và tiêu đề kết thúc dấu hỏi; nếu không có, vẫn fallback danh sách reliable.

Với `M` mastery đã đọc, `C` confidence concept, `D=1` khi `next_review_at<=now`, công thức là:

```text
priority = min(1, 0.65*(1-M) + 0.20*(1-C) + 0.15*D)
expected_benefit = min(1, 0.35 + 0.55*(1-M))
decision_confidence = min(0.95, 0.35 + 0.60*min(profile_confidence,C))
```

Ví dụ `M=0,6`, `C=0,4`, profile confidence `0,6`, chưa đến hạn: priority `0,38`, benefit `0,57`, decision confidence `0,59`. Đến hạn cộng thành `0,53`, action `REVIEW_FLASHCARDS`. Chưa đến hạn: `M<0,55` chọn `REVIEW_CONCEPT`, còn lại `PRACTICE_QUIZ`. Difficulty foundation nếu `<0,45`, standard nếu `<0,8`, ngoài ra advanced. Benefit là điểm heuristic, không mức tăng điểm dự báo đã đo.

Rank tối đa ba concept, hòa điểm theo tên. Yêu cầu kế hoạch chèn `CREATE_STUDY_PLAN` trước, cộng priority tối đa `0,05`, cần approval; không tự tạo Study Job. Phút lấy nhỏ nhất giữa giới hạn goal và số phút trong câu hỏi, chặn 1..180, mặc định 25. Diagnose tối đa 20 phút: không concept thì confidence `0,45`; có concept yếu bằng chứng thì `min(0,8,0,4+0,4*profile_confidence)`. Agent thay source IDs bằng assessment Evidence có provenance; manual approval đánh dấu cần duyệt.

**Đối chiếu:** [decision_engine.py:141](../../../server/app/services/learner/decision_engine.py#L141), `rank`, `diagnose`, `_minutes`, `is_reliable_concept`; [policy.py:27](../../../server/app/services/learner/policy.py#L27), `requires_decision`, `evidence_scope`; [learning_decision_agent.py:35](../../../server/app/services/agents/learning_decision_agent.py#L35), `decide`, `_profile_evidence`.

### 21.8. Study A-E: Mở Giao Diện, Chọn Nguồn Và Chụp Yêu Cầu

**A - Initialize/hydrate.** Component `Transformations` vẫn tồn tại trong StudyDock của Chat/Learning. Nó hiển thị cache rồi revalidate documents, categories, quiz, deck, artifact, models và 30 run. Đổi workspace bỏ response cũ; cache/busy của tác vụ tạo thuộc workspace xuất phát. Chat tool thành công invalidates cache; đường Chat tạo khóa `chat-study-{digest}` từ user/workspace/conversation/arguments/client request.

**B - Source policy.** Lọc category chỉ đổi danh sách, không chọn tài liệu. UI Study nhận `READY`, `READY_BASIC`, `READY_ENRICHED`; manual tối đa 60.000 ký tự; cho manual-only, documents hoặc mixed. So sánh cần hai document, không coi manual là document thứ hai.

**C - Task policy.** Có 16 loại: summary, study_guide, key_concepts, faq; quiz, flashcards, mock_exam, case_study; mind_map, canvas_board, compare_sources, annotated_reading, audio_script, five_min_lesson; study_plan, exam_outline. Ngôn ngữ đầu ra độc lập locale. UI quiz 3..20, flashcard 3..30; Notebook mock exam kiểm trắc nghiệm 1..30, tự luận 1..10, tổng không quá 30. Schema durable có count 3..30 và essay tối đa 30: giới hạn frontend/backend không hoàn toàn giống nhau.

**D - Model.** Chọn model văn bản không chọn model ảnh. `_call_llm()` thử model chỉ định; chỉ khi thông báo khớp quota/429 hoặc stale/retired model mới gọi Auto một lần. Lỗi khác truyền lên; không mô tả là failover mọi lỗi hay tuyệt đối không fallback.

**E - Snapshot.** Trước gửi, UI kiểm nguồn/model, chụp action, prompt, count, IDs/text, language/model và khóa yêu cầu, tạo pending card. `NoteStudyTasks.prepare/create` chụp cả trang, không tự lấy selection, và khởi tạo Study riêng với receipt riêng.

**Đối chiếu:** [Transformations.tsx:611](../../../fe/src/routes/Transformations.tsx#L611), `loadInitialData`, `runTransformation`; [NoteStudyTasks.tsx:53](../../../fe/src/components/notebook/NoteStudyTasks.tsx#L53), `prepare`, `create`; [study_practice_service.py:1306](../../../server/app/services/study/study_practice_service.py#L1306), `_call_llm`; [study.py:108](../../../server/app/schemas/study.py#L108), `CreateStudyTransformationRunRequest`.

### 21.9. Study F-I: Quyền, Job, Worker Và Điểm Hủy

**F - Auth/request.** `create_transformation_run()` xác thực JWT, resolve workspace, kiểm membership, schema và loại tác vụ. Capacity kiểm số run active: bốn/user toàn hệ thống, 20/workspace; vượt trả 429, lỗi nội dung 422. Đây là kiểm đếm admission, không phải chứng minh hard cap dưới mọi race đồng thời.

**G - Durable idempotency.** Job loại `TRANSFORMATION` lưu config, trace, request fingerprint, trạng thái `QUEUED`, attempt 0, max_attempts 2. Cùng workspace/user/key trả Job cũ nếu fingerprint khớp, bỏ riêng `parent_trace_id` khỏi fingerprint. Replay kiểm lại nguồn. Khác công việc bị từ chối, không thay config. Nếu không manual lẫn IDs, service snapshot tối đa 100 tài liệu ready mới nhất: khác UI yêu cầu chọn nguồn và khác Notebook page-only.

Commit Job trước enqueue. `dispatch_pending()` giữ trạng thái pending khi broker lỗi, backoff `min(300,2^min(attempts,8))` giây; đây là retry giao việc, không tự gọi lại model. Unique constraint bảo vệ yêu cầu trùng, không đảm bảo exactly-once nhà cung cấp.

**H - Worker.** `_process_study_transformation()` dùng advisory lock theo run, bỏ delivery trùng đang chạy/terminal, kiểm owner active và vào `study_user_ai_scope`. `execute()` tăng attempt, RUNNING/initializing 5%. Checkpoint output còn hợp lệ thì resume validation, không retrieval/generation lại; thiếu checkpoint mới sinh.

**I - Cooperative cancellation.** Worker refresh Job trước các giai đoạn và từng shot. CANCELED dừng workflow; exception cleanup xóa output đang giữ khi nhận hủy. Không ngắt cứng tức thì request provider đang chạy. Checkpoint giảm sinh lặp sau lỗi nhưng không cứu được mọi khoảng crash trước khi lưu.

**Đối chiếu:** [study_transformation_service.py:67](../../../server/app/services/study/study_transformation_service.py#L67), `create_run`, `dispatch_pending`, `execute`, `_check_not_canceled`; [study.py:50](../../../server/app/queue/tasks/study.py#L50), `_process_study_transformation`.

### 21.10. Study J-L: Retrieval, Sinh Nội Dung Và Render Contract

**J - Context.** Manual cắt 18.000 ký tự; manual-only trả ngay, không truy hồi. Nhánh document gọi HybridRetriever, RRF, `enable_hyde=False`, query tối đa 2.000; bỏ chunk UUID zero và kiểm whitelist. Chunk serialize tối đa 1.800 ký tự; gói cuối tối đa 22.000. Khi rỗng/lỗi, rollback rồi truy vấn chunk ready: ưu tiên topic nếu có, nếu không phân bổ mỗi document `max(2,limit//số_document)`, cuối cùng cắt theo limit. “Balanced” không bảo đảm mọi nguồn đều có chỗ khi quá nhiều.

Một khác biệt chưa thể bỏ qua trong sơ đồ: nhánh không manual-only còn gọi `MemoriRecall.search_facts(memory_type='study', entity_id=user)` nếu có query/user. Vì vậy context có thể gồm study notebook, không chỉ IDs đã chọn. `source_chunks_json` vẫn là chunk tài liệu, không đồng nhất với toàn prompt; comparison cố ý truyền `query=None`, nên không vào nhánh recall theo query này.

**K - Generation.** System contract thuộc backend; user_preferences, source_material và previous_output là JSON không đáng tin. Quiz/flashcard yêu cầu JSON; Auto lỗi có fallback xác định, model chỉ định lỗi sau cơ chế `_call_llm` thì không tự dùng fallback đó. Artifact thường tối đa 4.800 output token. Lesson tạo outline bảy chủ đề rồi bảy scene riêng, mỗi call 1.000 token: tổng allowance 8.000, không phải tám lần gọi luôn đủ thành công. Mỗi scene 40 giây, VI yêu cầu 115..135 âm tiết cách trắng, EN 85..105 từ; lưu provider/model từng call.

**L - Persist/render.** Quiz vào `StudyQuizSet`, thẻ vào `StudyFlashcardDeck`, loại khác vào `StudyArtifact`. `_build_render_payload()` version 8 chuyển Markdown thành nodes, columns, matrix, annotations, podcast turns, plan days, outline topics, lesson scenes, mock exam answers hoặc case/FAQ. Lưu output và checkpoint chưa đồng nghĩa Job DONE.

**Đối chiếu:** [study_practice_service.py:857](../../../server/app/services/study/study_practice_service.py#L857), `_build_context`, `_collect_source_chunks`; [study_practice_service.py:506](../../../server/app/services/study/study_practice_service.py#L506), `_generate_lesson_content`; [study_practice_service.py:1552](../../../server/app/services/study/study_practice_service.py#L1552), `_build_render_payload`.

### 21.11. Study M-N: Quality Gate Và Công Thức Không Nên Diễn Giải Quá Mức

**M - Validate/correct.** `StudyArtifactQualityService` kiểm cấu trúc theo loại: quiz bốn lựa chọn khác nhau và answer index hợp lệ; thẻ đủ hai mặt, không trùng front; Markdown có payload, tối thiểu 120 ký tự và mục bắt buộc. Plan cần ba ngày, duration dương; annotated reading cần hai cặp trích/chú giải; podcast cần hai speaker; lesson 6..8 scene, đủ lời dẫn/ngôn ngữ.

Mind map cần một root và ít nhất ba nhánh chính; canvas cần hai cột không rỗng; comparison có ít nhất ba header và ba tiêu chí. Podcast cần ít nhất bốn turn; FAQ có ba mục đủ question/hint/answer/explanation/example. Với lesson, số đơn vị cách trắng toàn bài phải `>= max(480, 2*total_seconds)`; từng scene phải `>= int(1.6*duration_seconds)`. Bảy scene 40 giây đòi ít nhất 560 đơn vị toàn bài và 64 mỗi scene. Đây là kiểm độ dài ước lượng, không đo speech thực; tiếng Việt đang đếm theo khoảng trắng, không bộ tách từ ngôn ngữ học.

Với tập token đã chuẩn hóa, overlap mỗi section là `|section_tokens giao chunk_tokens|/max(1,|section_tokens|)`. Chọn chunk lớn nhất; dưới `0,03` không gắn nguồn. Nếu có chunks, `coverage=số_section_supported/số_section_mapped`, `O` là overlap trung bình của phần supported:

```text
G = min(1, 0.65*coverage + 0.35*min(1, 3*O))
Q = round(0.40*S + 0.35*G + 0.25*C, 4)
```

Ví dụ 4 section, 3 supported, `O=0,2`: `G=0,6975`; `S=C=1` cho `Q=0,8941`. Có failure vẫn fail; không failure nhưng warning hoặc `Q<0,7` là warning; `Q<0,45` fail. Không có source chunks thì G được đặt 1 và semantic review có thể skipped: **không có nghĩa manual content đã được xác minh**.

Semantic checks tách biệt: faithfulness heuristic, token grounding, FactChecker kiểm phép tính số trong answer, không tự chứng nhận mọi con số khớp nguồn. Ngưỡng critical ban đầu `0,2`, sau correction `0,12`. Khi cần, review nguồn gốc yêu cầu verdict đủ mọi unit và quote/index hợp lệ; review pass không miễn lỗi numerical. Fail gây xóa output/checkpoint, regenerate một lần; lesson còn structural fallback bảy đoạn nguồn đủ dài, dịch có bảo toàn số và kiểm lại. Không lặp vô hạn hoặc bảo đảm luôn có kết quả.

**N - Metadata.** Lưu requested model riêng actual provider/model, trace/run ID, deterministic/semantic quality, evidence_map và citation_map theo unit. Citation deduplicate không biến overlap thành kiểm chứng ngữ nghĩa.

**Đối chiếu:** [study_quality_service.py:425](../../../server/app/services/study/study_quality_service.py#L425), `_report`, `_evidence_map`, `_evidence_score`; [study_transformation_service.py:943](../../../server/app/services/study/study_transformation_service.py#L943), `_run_semantic_quality`, `_review_source_support`, `_semantic_failures`, `_attach_runtime_metadata`.

### 21.12. Study O-P: Ảnh Bài Giảng Và Hoàn Tất Job

**O - Visuals.** Lesson dựng mặc định 15 shot, cấu hình chặn 15..20. `lesson_shot_counts(7,15)` trả `[3,2,2,2,2,2,2]`. `narration_parts()` chia ưu tiên câu rồi mệnh đề, fallback theo từ, giữ nguyên lời dẫn. Storyboard v14 xử lý nhóm tối đa năm shot, có một correction hữu hạn; slide labels được giải từ nguồn, không để model ảnh tự viết công thức.

Model ảnh chọn riêng qua `STUDY_LESSON_IMAGE_PROVIDER`, mặc định `auto-image`; explicit image route giữ pinned. AI layer phải vượt Tesseract eng+vie: ít hơn ba từ nhận diện mức thấp, không strong word và không notation. Chỉ sau đó renderer ghép typography có kiểm soát thành PNG 1280x720. OCR thiếu thì fail closed. Native reference edit khi đủ điều kiện phải giữ mean RGB error `<=0,08` và layout hash distance `<=0,12`. Các proxy này không xác minh khoa học hay thẩm mỹ.

Shot chỉ tái dùng khi prompt hash và policy hiện tại khớp. Sinh ngoài row lock, sau đó khóa/refresh, kiểm script revision và merge manifest. Lỗi giữ checkpoint/shot hoàn thành, `visual_status=partial`, Job ERROR; retry có thể làm tiếp phần thiếu.

**P - Finalize.** Khi hoàn tất, lưu result reference, DONE/completed/100%, finished time và notification người tạo nếu membership còn hợp lệ. ERROR cũng có notification; queued/retry/canceled không. DONE chứng minh workflow kết thúc theo contract, không chứng minh người học đã hiểu hoặc MP4 đã render.

**Đối chiếu:** [study_lesson_shots.py:11](../../../server/app/services/study/study_lesson_shots.py#L11), `lesson_shot_counts`, `narration_parts`; [study_visual_service.py:373](../../../server/app/services/study/study_visual_service.py#L373), `generate_lesson_shot`, `_check_image_text`, `_reference_edit_fidelity`; [study_transformation_service.py:414](../../../server/app/services/study/study_transformation_service.py#L414), `execute`.

### 21.13. Study Q-R: Polling, Khôi Phục, Hủy Và Retry

**Q - Reconciliation.** Transformations có timer hai giây nhưng không fetch vô điều kiện: tab ẩn bỏ tick, poll trước chưa xong bỏ tick, không active run thì throttle 15 giây. Response sai workspace bị bỏ. DONE mới khiến reload output, ERROR giữ lỗi; các tập ID chặn toast lặp. Refresh chỉ GET trạng thái, không tự sinh lại AI. Durable Job tồn tại ngoài vòng đời component; thẻ theo dõi Notebook giữ tham chiếu trong sessionStorage không phải nơi thực thi công việc.

**R - Controls.** Cancel kiểm owner/membership, revoke Celery với `terminate=False`, đặt CANCELED. Retry chỉ ERROR và `attempt<max_attempts`, mặc định hai lần thực thi, không phải hai retry cộng lần đầu. Nó đặt QUEUED/retry_queued, xóa task ID, commit rồi dispatch; không đặt RETRYING cho người dùng retry. Xóa run chỉ terminal, không đồng nghĩa xóa học liệu kết quả. Bulk delete tối đa 100 mục hỗn hợp, kiểm từng owner/workspace và từ chối active run chưa hủy.

Ví dụ lesson lỗi shot thứ 10: retry hợp lệ dùng output checkpoint, kiểm chất lượng lại, tái dùng shot đúng hash/policy; nếu kịch bản hoặc policy đổi, shot cũ không đủ điều kiện. Đây không phải cơ chế bỏ quality gate để cố hoàn tất.

**Đối chiếu:** [Transformations.tsx:900](../../../fe/src/routes/Transformations.tsx#L900), polling effect, `syncTransformationRuns`; [study_transformation_service.py:264](../../../server/app/services/study/study_transformation_service.py#L264), `cancel`, `retry`, `delete_run`; [study.py:637](../../../server/app/api/v1/study.py#L637), `bulk_delete_study_results`.

### 21.14. Study S: Học Ngay, Chấm Bài, Ôn Thẻ Và Xuất Media

Quiz gửi mảng answers theo thứ tự, số nguyên strict hoặc null và khóa idempotency. `record_quiz_attempt()` khóa/refresh row, dùng answer key lưu trên server; client score/total không là nguồn chấm. Sai count/index/type bị từ chối; null được 0. Lưu attempt tối đa 20 bản gần, cập nhật last/best và observation một lần cho attempt độc lập. Cùng key đổi answers bị lỗi. Đây không phải proctoring; score của quiz không được gán cho mock exam Markdown.

Flashcard Known tạo signal `1`, Review `0,25`. Known đầu có interval một ngày; Known tiếp dùng `max(1, round(interval * 2.2))`; Review đưa interval 0, đến hạn ngay. Chuỗi Known có thể là `1, 2, 4, 9` ngày. Reset xóa lịch/status thẻ và `next_review_at` mastery liên quan, không xóa observation hay đặt mastery về 0. Thiếu card ID trả 404.

`ArtifactViewer` mở sơ đồ, ma trận, chú giải, kế hoạch, lesson, case hoặc FAQ theo payload. Plan checkboxes, outline tự đánh dấu, case response/hints/rubric, mock exam nộp rồi hiện key là progress/engagement, không tự tạo observation chấm độc lập. `artifactLearningState()` phân biệt not_started/in_progress/completed; “Đã học” là self-report.

Lưu vào Notebook khóa output cùng `notebook_saved`, tạo study fact một lần rồi queue enrichment sau commit. Đáng chú ý, nội dung note lấy `payload.title/content`, không dựng lại nguyên bản server; không coi thao tác này là receipt bất biến của output.

Xuất media là lifecycle khác: Markdown sẵn ngay; podcast/lesson qua export Job, queued/processing/completed/failed, task-ID ownership và lease/advisory lock. Podcast Edge TTS hai giọng theo output_language rồi FFmpeg MP3; 403 báo lỗi rõ, lỗi tạm thời retry hữu hạn. Preview speech của trình duyệt không chứng minh MP3/MP4 đã sẵn.

MP4 cần shot đủ/đúng policy, ảnh khớp narration; đo audio thật bằng ffprobe. Với planned 280 giây, speech 300 giây, tempo `300/280=1,0714` hợp lệ trong `0,8..1,2`. Nếu lệch, chọn target theo speech chặn 241..359, vẫn quá mức thì fail, không thêm im lặng. Output phải H.264/AAC 1280x720; container/video/audio đều 240..360 giây, lệch target tối đa 0,5 giây và chênh nhau tối đa một giây. Chỉ một correction codec drift tối đa 2%; cache MP4 v3 và object key đúng namespace được kiểm lại khi download.

**Đối chiếu:** [study_practice_service.py:618](../../../server/app/services/study/study_practice_service.py#L618), `record_quiz_attempt`, `update_flashcard_status`, `reset_flashcards`; [study.py:1270](../../../server/app/api/v1/study.py#L1270), `update_artifact_progress`, `save_output_to_notebook`, `prepare_artifact_export`; [study_artifact_export_service.py:92](../../../server/app/services/study/study_artifact_export_service.py#L92), `_render_lesson_video`, `_lesson_timing_target`, `_validate_lesson_video`; [learningProgress.ts:6](../../../fe/src/lib/learningProgress.ts#L6), `artifactLearningState`.

### 21.15. Journey Và Các UI Đã Bỏ: Không Đọc Lịch Sử Thành Tính Năng Hiện Hành

LearningJourney hiện là GET-only: hiển thị path/progress/session đã lưu, draft chưa duyệt, lỗi và trạng thái rỗng; không setup, approve, start, pause, hint hay submit. Backend tương thích vẫn có outline/action/attempt: tối đa 32 history version, 100 session, 256 receipt; CAS và source/resource hash ngăn đổi nghĩa objective. Session có active, paused, waiting_question, assessed, assisted, engagement_only; archive chặn tiến trình. Chỉ quiz độc lập ghi progress assessed, ngưỡng `score>=0,7`, due sau một ngày; assisted không tạo observation, finish thường chỉ engagement. `automatic_advance=False`. Không nhầm ngưỡng này với mastery toàn hồ sơ.

UI đề xuất sửa Notebook đã bỏ theo source3.44: không mount/fetch proposal, không preview/accept/reject/history. File component/API/model cũ còn không chứng minh UI đang hoạt động. Legacy `suggest/resolve` vẫn lấy replacement từ saved answer, kiểm full-page hash/codepoint/source, accept nguyên tử; artifact link có frozen reference, không biến Markdown thành quiz tương tác. Không hướng dẫn người dùng hiện tại tìm nút này.

Internal Research panel đã bỏ theo source3.45. Learning chỉ loại tham số `panel=research`, giữ tham số khác; report/file/API cũ còn để tương thích, không phải Web Research tự động. Source3.46 làm Journey read-only. Hồ sơ loại `constraints.journey`; context tổng quát chỉ lấy nhãn yêu cầu dạy học và hoạt động giới hạn, không bơm journey history/receipt vào prompt.

Luồng thực hành đúng là: soạn/lưu trang; hỏi theo thread với selection và nguồn rõ ràng; kiểm answer rồi chủ động Insert; tạo Study riêng; chờ Job/quality/media; luyện quiz/thẻ; đọc profile đã smoothing; nhận khuyến nghị hoặc chẩn đoán. Mỗi bước có quyền, version và kết quả riêng, không phải một Agent tự quản toàn bộ việc học.

**Đối chiếu:** [LearningJourney.tsx:17](../../../fe/src/components/learning/LearningJourney.tsx#L17), `LearningJourney`; [journey_service.py:110](../../../server/app/services/learner/journey_service.py#L110), `act`, `attempt`, `read`; [Learning.tsx:80](../../../fe/src/routes/Learning.tsx#L80), chuẩn hóa research parameter; [context_service.py:64](../../../server/app/services/learner/context_service.py#L64), `LearnerContextService.load`; [fe/AGENTS.md:3](../../../fe/AGENTS.md#L3), ghi nhận source3.44..3.46.
