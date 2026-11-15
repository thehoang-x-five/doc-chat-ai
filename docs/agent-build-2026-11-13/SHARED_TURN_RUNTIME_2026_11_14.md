# Hợp Nhất Lõi Chat, Agent Và Sổ Tay

Ngày: 14/11/2026, THINKPAD. Phạm vi: source hiện tại, không phải chứng nhận đã
hoàn tất toàn bộ UAG-00..08. Plan duy nhất vẫn là [IMPLEMENTATION_PLAN](../IMPLEMENTATION_PLAN.md).

## Quyết Định

Một lõi thực thi, nhiều adapter theo ngữ cảnh. Không ghép mọi nhánh vào một
pipeline bắt buộc và không gom lịch sử/bộ nhớ của mọi Agent vào một phiên.
Chat thường không cần tạo AgentDefinition giả. Nhóm là lớp điều phối, giao
việc cho model/tool loop thật của từng thành viên qua cùng lõi.

```text
Chat thường -> Chat admission -> standard / research -----+
Agent riêng -> Chat admission -> independent actor -------+-> TurnRuntime
Nhóm Agent  -> Chat admission -> coordinator -> actors ---+   theo từng delivery
Sổ tay      -> Notebook admission -> page assistant ------+
```

Đọc toàn bộ bản đồ hiện hành trong [PUML06](../uml/06_chat_full_flow.puml).
[Ba flow upstream](../uml/reference_repos/README.md) chỉ là tài liệu tham khảo,
không phải ba backend được ghép vào sản phẩm.

## Source Đã Nối

- `server/app/services/conversation/turn_runtime.py`: `TurnScope` bất biến,
  `TurnRuntime.execute/completion/completion_stream/invoke`, kiểm scope trước/sau
  provider, model Auto chuẩn hóa, model chọn thủ công không đổi ngầm, deadline,
  cancellation và đóng iterator. Không chứa history hoặc registry toàn cục.
- `ChatPipeline`: giữ Send/Edit, cache, guardrails, PII, RAG, multimodal,
  Study, memory, quality và publication hiện có. Các primary generation calls,
  CloudCode stream adapter, rewrite và corrective generation đi qua lõi chung.
  Router chọn capability standard/research/independent, không khôi phục ba mode nguồn.
- `AgentActor`: mỗi delivery có scope/actor/session/model/grants riêng, dùng
  `TurnRuntime.completion`; giữ budget, recheck grant/revision, peer call thật,
  memory riêng/nhóm và finalizer nguyên tử. Skill Markdown không tự cấp tool.
- `AgenticWorkflowExecution` và `CriticVerificationAgent`: draft, vision và
  verification dùng cùng provider executor, không bỏ Evidence/citation gates.
  Research DAG vẫn là một capability, không giả làm nhóm Agent độc lập.
- Trợ lý Sổ tay dùng API/history riêng và cùng `TurnRuntime.completion`, thay
  vì gọi API sửa đoạn văn như một cuộc chat không có lịch sử. API `study/ai-edit`
  vẫn giữ tương thích cho công cụ chỉnh văn bản cũ, không phải entrypoint Chat mới.

Default thời hạn stream provider: first item90s, idle45s, absolute180s
(`CHAT_LLM_STREAM_TIMEOUT_SECONDS`). Đây là giới hạn một provider stream,
không phải cam kết toàn request kết thúc trong180s hoặc provider ngừng compute từ xa.

## Sổ Tay

API `/api/v1/study/notebook-assistant/{page_key}`:

| Thao tác | Contract |
|---|---|
| GET | `workspace_id`; history hiện hành tối đa20 cặp và revision |
| POST `/{page_key}/stream` | `workspace_id, question, page_content, selection, model?, output_language, expected_revision, idempotency_key` |
| DELETE | `workspace_id, expected_revision`; xóa nội dung trao đổi, tăng revision |

`page_key` là `note-{ID study fact}` hoặc `draft-{UUID}`. Saved note phải thuộc
người dùng/workspace; draft là ngữ cảnh người dùng cung cấp, không trao quyền đọc
trang khác. Quyền/phiên được kiểm lại trước model và dưới khóa tới publication.

Hai bảng additive `notebook_assistant_threads` và `notebook_assistant_turns`
lưu riêng history/provenance/idempotency. Không tạo Conversation/Message Chat,
không xếp vào summary hay tự trích Memori. Raw page/selection không lưu thành
history; chỉ câu hỏi/đáp đã qua safety cùng page hash và model/provider.
Các receipt vẫn tách khỏi giới hạn prompt/history để retry cũ không gọi lại model.
Reset xóa text và chặn replay receipt trước reset, không tuyên bố xóa log/provider.

Try-advisory transaction lock theo owner/workspace/page và revision ngăn hai
lượt ghi tranh nhau. Không tự gửi lại yêu cầu model sau F5/mất mạng. Lỗi hoặc
cancel tải history để hòa giải; nếu commit đã xong, Stop không xóa ngược đáp án.

UI giữ các tác vụ Study hiện có, thêm tải/retry history, trao đổi tiếp, model/
ngôn ngữ, hủy fetch và reset có xác nhận. Chỉ chèn khi người dùng bấm; trang đổi
so với snapshot hoặc provenance không xác nhận được thì hỏi lại trước khi chèn.
Chưa phải block replacement có revision/anchor bền vững.

## Schema Và Triển Khai

Migration mới `notebook_assistant_v1` nối `reviewed_agent_memory_v1`; không sửa
revision cũ. Phải kiểm upgrade/downgrade trên DB cách ly trước khi áp dụng
upgrade cho serving. Không downgrade serving hoặc xóa history người dùng.
Không đổi Login/Google, `.env`, dependency, cổng5173/8000 hoặc khôi phục `frontend/`.

## Kiểm Chứng

Source cuối đã kiểm theo từng phạm vi dưới đây. [Bản sao receipt/ảnh có SHA-256](../research/reference-repo-reviews/evidence/2026-11-14/shared-turn/README.md)
giữ bằng chứng ngoài các thư mục output bị ignore. Không có lượt gọi model mới;
không coi provider doubles hoặc replay synthetic là benchmark chất lượng AI.

| Kiểm | Kết quả / receipt |
|---|---|
| Backend Chat/Agent/safety/Edit/research/core | **693/693**, PostgreSQL/Redis cách ly, `shared-turn-regression-20261114-v2.xml` |
| Core riêng |33/33, gồm alias model, scope/cancel và chặn output quá hạn dù provider nuốt cancellation; `shared-turn-core-20261114-v3.xml` |
| Contract luồng Chat |21/21, AST/source only; `shared-turn-flow-contract-20261114-v2.xml` |
| Sổ tay |66 đạt,1 skip có chủ ý cho migration DB riêng; `notebook-assistant-20261114-v1.xml` |
| Migration riêng |2/2, upgrade/downgrade trên database migration disposable, giữ marker bảng cũ; `notebook-assistant-migration-20261114.xml` |
| FE unit/typecheck/lint |151/151 unit; TypeScript app/Node và ESLint đạt |
| Parity / retirement |11 routes,16 Study types /31 checks, không tái tạo `frontend/` |
| Browser Sổ tay |36/36, API/SSE doubles; `notebook-assistant-2026-11-14T11-39-21.422Z/result.json` |
| Browser Chat / nhóm |12/12 và34/34, API/SSE doubles, bản cuối giữ source không đổi |
| Serving HTTP/DB Sổ tay |28/28, đăng nhập thực, replay fixture đã lưu/CAS/reset/ACL và cleanup đúng ID; `notebook-assistant-http-20261114-v1.json` |
| Serving FE |14/14 Nginx/SPA/cache/proxy/health; `deployment-2026-11-14T11-52-03.759Z.json` |
| PUML06 |PlantUML checkonly đạt, SVG/PNG render được; SVG1217 text nodes, PNG đã xem |
| Công cụ docs |14/14; toàn repo vẫn52 link lịch sử thiếu + PDF gốc thiếu,0 contract errors, không có link mới hỏng |

Sửa hai lỗi từ review: so sánh model dùng mapping display/upstream CloudCode
đã có thay vì từ chối alias hợp lệ; không chấp nhận model khác tier/provider.
Integration test kiểm cả generation và publication Critic của Agent có alias.
History Sổ tay giữ cùng advisory lock với send/reset, không trộn revisionN và
messagesN+1; test hai session độc lập kiểm reader/writer tranh chấp.

Ảnh desktop1440/mobile320 đã xem: pane có header52px, không tràn/chồng nút,
model/ngôn ngữ có popover và Study cards giữ16 lựa chọn. Đây là component probe,
không phải toàn bộ editor BlockNote hoặc OAuth thật. Fixture AI-edit cũ trong
browser tổng được giữ lịch sử, chưa được dùng để nghiệm thu API chat mới.

### Rollout Tại THINKPAD

- Kiểm trước rollout: jobs/runs đang mở0, active Chat streams0; cả sáu worker
  active/reserved/scheduled0. Không restart khi có công việc của người dùng.
- Upgrade serving từ `reviewed_agent_memory_v1` lên `notebook_assistant_v1`.
  Không downgrade/xóa dữ liệu cũ. Chỉ reload API và worker Agentic, các worker
  OCR/index/enrichment/study/memori không restart.
- FE build local không tải dependency/registry,128 files, source fingerprint
  `766e91e2bfae4b0ae3de14e0970191f113c6c3b018b4b41d6aaf5f13c6a68cde`.
  Image phục vụ5173: `sha256:605d68156d6a693588a5d43c0aa535063946565b909e94bffa2e64da9d646305`.
  Giữ rollback `thedocai-fe-rollback:20261114-shared-v1` và receipt package.
- Probe HTTP28 cleanup xong hai user/workspace synthetic, không để session
  test còn dùng được. Không thay Login, `.env`, cổng hoặc commit/push.
  Helper test đã dừng, không còn model/test của phiên chạy nền;13 dịch vụ
  TheDocAI healthy, giữ nguyên Vite và DeepTutor có sẵn.

### Lịch Sử Kiểm Tra

- Focused core/actor v2:55/55, PostgreSQL/Redis cách ly, provider doubles.
- Regression v1:679 đạt, một lỗi fixture Edit thiếu history anchor. Giữ receipt
  thất bại; fixture đã sửa tạo USER thực, không nới chốt runtime; v2 mới là kết quả cuối.
- Flow contract v1:19 đạt/2 fail vì assert còn gọi trực tiếp provider ở vị trí
  cũ. V2 kiểm cả executor mới và underlying provider, vẫn giữ các assert RAG/
  citation order; không xóa kiểm backbone để làm xanh.
- Browser Sổ tay có các lượt timeout fixture chọn Radix trước bản36/36; giữ
  receipt/debug cũ, không ghi đè thành PASS. Bản cuối kiểm pointer và keyboard.
- Lượt pytest ban đầu chưa tìm thấy package trong system Python của helper;
  dùng testdeps có sẵn `/tmp/agent-review-testdeps`, không cài vào serving.
- Lệnh PlantUML đầu truyền sai quote PowerShell; phải dùng `'-Djava.awt.headless=true'`.
- `python -m alembic` bị shadow bởi package source cùng tên; CLI `alembic -c`
  đúng đã upgrade DB cách ly/serving. Các lệnh preflight PowerShell quote lỗi
  không chạy SQL, sau đó dùng query builder để xác nhận idle.

## Giới Hạn Còn Giữ

- Chung executor không có nghĩa mọi bề mặt được cấp mọi tool. Notebook hiện
  text-only/proposal-only; không tự bật private memory, web, peer hoặc filesystem.
- Actor Image/Study/general Office export parity, full/web Research consent,
  group modes/tasks/context explorer và các gói UAG khác chưa được đóng bởi refactor này.
- `wait` của actor vẫn kết thúc lượt bằng câu hỏi; durable wait/reply/approval/
  resume/supersede còn mở. Notebook history bền vững không đồng nghĩa durable run.
- Draft thread chưa tự đổi thành saved-note thread khi lưu trang; không tự di
  chuyển history qua một page key mới. Chưa có nhiều conversation thread trên một trang.
- Các dịch vụ domain/worker và API sửa văn bản cũ chưa bị gom vào một lớp khổng
  lồ. Publication, queue side effects, ACL và grant vẫn thuộc domain adapter.
- Gate tài liệu lịch sử trước phiên có link/PDF thiếu; không dựng receipt hoặc
  thay hash cũ để coi toàn repository đã nghiệm thu.
