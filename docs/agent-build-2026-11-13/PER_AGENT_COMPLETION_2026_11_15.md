# Hoàn tất riêng từng Agent

Ngày15/11/2026, Asia/Bangkok. Thay thế parent-save gate của
[response actions trước](RESPONSE_ACTIONS_2026_11_15.md). Không phải hoàn tất
toàn bộ Agent hoặc chính sách Research mới.

## Hành Vi

- Public response/question nào hoàn tất thì hiện footer và đầy đủ7 nút ngay,
  không chờ Agent tiếp theo hoặc trưởng nhóm trả lời xong.
- Agent còn nghĩ/chưa có public answer không có toolbar. Peer đã xong vẫn giữ
  toolbar khi root còn pending, hoặc root gặp lỗi/hủy sau khi đã phát peer work.
- Model, input/output/total tokens, usage source và latency lấy từ đúng actor
  delivery, không lấy tổng root budget gán cho trưởng nhóm. Estimated tokens có
  dấu xấp xỉ. Thiếu số liệu lịch sử thì để unknown, không dựng lại bằng tổng nhóm.
- Latency là wall time delivery, có thể bao gồm thời gian actor đó chờ peer/tool;
  không phải chỉ provider inference time. Chụp metrics của root ngay sau delivery,
  trước publication verification. Tổng usage/billing root vẫn giữ nguyên ở DB.
- Block phân công và Markdown hr vẫn không hiển thị. Không lộ private reasoning.

## Nguồn Thao Tác

Parent Message chưa tồn tại khi peer xong. Feedback/pin mới dùng
`source_run_id` + `source_exchange_id` từ public root outbox đã commit trước SSE.
Không tạo Message giả và không dùng temp Message ID hoặc private checkpoint.
API kiểm owner/membership/room/workspace, root workflow và đúng response/question.
Request phân công, file, child run, private data hoặc exchange khác bị từ chối.

Khi root đã publish, source được đối chiếu qua final Message; source branch đã
xóa không còn hợp lệ. Edit đang staged vẫn chờ atomic publication, không mở
feedback/pin cho bản nháp sẽ rollback. Cả FE và API đều có fence.

Pin mới append-only áp dụng cho lượt kế tiếp, không thay prompt/snapshot đang
dùng hoặc hủy Agent tiếp theo. Bỏ/sửa pin đã dùng, config/resources/members hoặc
nguồn thay đổi vẫn chặn execution. Whiteboard caps, quote nguyên văn, CAS và
source hash giữ nguyên. Pin kiểu Message cũ vẫn được chấp nhận. Không migration.

## Source

FE: `AgentReplies`, `AgentReplyMetadata`, `CompletedAnswerActions`,
`GroupAnswerPin`, `FeedbackButtons`, `answerActions`, `agentsApi`, `Chat.tsx`.
BE: `actor_execution`, `contracts.WorkflowResult`, `finalizer`, `group_whiteboard`,
`dispatch.ensure_dispatch_valid`, feedback API và DTO agents.
PUML06 + SVG/PNG đã cập nhật đúng phần đã triển khai, không vẽ web plan thành
runtime đang phục vụ.

## Kiểm Chứng

- Targeted v1:59 đạt; v2 có branch/Edit checks:50 đạt.
- FE unit:158 đạt; TypeScript app/node, lint và build đạt.
- Browser component/API doubles:34 đạt, có peer hoàn tất trong lúc lead còn nghĩ,
  thao tác feedback/pin bằng run ID, số liệu riêng, dark/light1440/390/320.
- Full Chat nhóm:34 đạt; Chat thường/Edit:12 đạt, bằng API/SSE doubles.
- Backend regression `tests/agentic`, product security và shared TurnRuntime:
  636/636 đạt, chạy tuần tự trên PostgreSQL kiểm thử riêng. Sau hai chỉnh sửa
  cuối (chụp actor metrics trước publication verification và chặn giả provenance
  feedback), chạy lại 21/21 kiểm thử đích trên source cuối và đều đạt.
- Serving HTTP/PostgreSQL:32/32 đạt, có pin/feedback khi root chưa có final
  Message, chặn người khác/request/private source và dọn đúng dữ liệu synthetic.
  Không gọi model; feedback synthetic trong collector process-local không phải DB.
- Deployment/static/cache/API proxy:14/14 đạt trên5173. Container helper test
  đã dừng; không còn tiến trình kiểm thử cần chờ.

## Rollout

Đã phục vụ tại **http://localhost:5173** ngày15/11. Source FE đối chiếu lại trước
rollout khớp package `20261115-per-agent-v2`:

| Thành phần | SHA-256 |
|---|---|
| FE source | `69b78377e1f064323130983453d5b47234b53813cc3c01962dfe4d38851efc3c` |
| FE bundle | `75911cc41f90d946ca3c5a6cd6410563280dae9fcabd37988fd71736ca31bc63` |
| Serving image | `208adade8e7c41ec723ee5cb9273683866aa03aae25f173a49359169c912dab8` |

Trước restart đã xác nhận active jobs/Agent runs/Chat streams và Celery active/
reserved/scheduled đều0;6 worker trả lời. Hai Redis processing locks có TTL-1
thuộc user/workspace không còn tồn tại được phân loại orphan và không xóa.
Chỉ restart backend + Agentic worker và recreate frontend từ image đã build;
không migrate DB, đổi port, Auth/Login, `.env`, dependency hoặc DeepTutor.
Rollback image `thedocai-fe-rollback:20261115-per-agent-v2` giữ bản FE trước.
Backend healthy rồi mới chạy serving HTTP; smoke deployment xác nhận đúng image.

Các receipt cuối:

- `per-agent-response-regression-20261115-v2.xml`:636 kiểm thử rộng.
- `per-agent-response-final-20261115-v1.xml`:21 kiểm thử source cuối.
- `per-agent-actions-http-20261115-v1.json`:32 checks trên API đang phục vụ.
- `deployment-2026-11-15T11-43-09.095Z.json`:14 checks FE/static/API proxy.
- `local-fe-package-20261115-per-agent-v2.json`:source/bundle/image fingerprints.

Receipt gốc dưới `server/evaluation/results/per-agent-*` và `fe/test-results`;
bản portable/hash trong
[per-agent-completion](../research/reference-repo-reviews/evidence/2026-11-15/per-agent-completion/README.md).
Các browser/pytest receipt UTC14/11 tương ứng ngày địa phương15/11; serving
receipt UTC15/11 là lượt chốt sau khi tiếp tục. Không có new live-model quality
evaluation; browser là doubles, không tự xác nhận hội thoại AI đã thông minh ngang nhau.

Lần full regression v1 có3 fail/1 error FK trong fixture workflow. Lúc đó hai
pytest dùng cùng DB test chạy chồng; fixture `workspace_id` chọn workspace đầu
tiên trong khi owner fixture tiến trình khác có thể dọn workspace đó. Không
đổi production logic để che lỗi; giữ receipt thất bại và chạy lại tuần tự.

## Đối Chiếu Và Plan Mới

Người dùng yêu cầu làm xong UI này rồi so lại parity và **trình plan trước** về
nguồn thấp/thiếu. Đã ghi ở [plan chính revision3.9](../IMPLEMENTATION_PLAN.md)
và [ma trận/thiết kế nguồn yếu](SOURCE_POLICY_RESEARCH_PLAN_2026_11_15.md).
Chưa bật web hoặc triển khai EvidencePolicy mới. Feedback collector vẫn
process-local; đây chưa phải durable ratings hoặc nghiệm thu toàn hệ Agent.
