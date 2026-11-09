# Backend Agent — 09/11/2026

Điều hướng: [bàn giao](README.md) · [plan](../IMPLEMENTATION_PLAN.md) ·
[API](../API_REFERENCE.md) · [ERD](../ERD_DIAGRAM.md).

## Phạm vi đã xây

Lát cắt BUILD-10/11/12 thêm quản lý cấu hình Agent thật trong PostgreSQL.
Đây chưa phải direct dispatch BUILD-14, tự chọn Agent BUILD-15 hoặc hội thoại
Agent-to-Agent. Catalog trả `direct_dispatch=false`; membership chỉ là identity
trong conversation, chưa cấp quyền chạy model/tool hoặc đọc tài liệu/memory.

- `agent_definitions`: owner/workspace, tên/mô tả/icon, enabled/disabled,
  revision hiện tại, cấu hình, nguồn clone và soft-delete.
- `agent_config_revisions`: full snapshot display + execution mỗi revision,
  actor và thời điểm. Database trigger chặn sửa/xóa revision riêng lẻ; cascade
  xóa workspace/tài khoản vẫn thực hiện được. Không lưu credential/CoT.
- `conversation_agent_memberships`: conversation/Agent/workspace, active/removed,
  version, người thêm và thời điểm. Composite FK ngăn ghép chéo workspace ngay
  tại DB; conversation có unique `(id,workspace_id)` hỗ trợ FK này.

Migration: `dynamic_agent_definitions_v1`, kế tiếp `learning_planner_v1`.
Không backfill dữ liệu người dùng, không xóa bảng/volume cũ khi upgrade.
Downgrade xóa ba bảng Agent mới nên chỉ thử trên DB dùng riêng, không dùng như
thao tác rollback production tự động.

## Quyền và vòng đời

Mọi API yêu cầu authenticated user + membership workspace hiện tại. Đọc/sửa
config/history chỉ của owner Agent; workspace admin/global admin không tự có
quyền đọc prompt riêng. Tạo/sửa/clone/xóa/invite/remove cần role OWNER/EDITOR
hiện tại. VIEWER còn quyền kho có thể đọc Agent riêng đã tồn tại.

Conversation giữ contract shared workspace hiện có. Thành viên kho chỉ thấy
tên/mô tả/icon/status của Agent đã được thêm, không thấy prompt/config/owner/key.
Caller chỉ thêm hoặc sửa membership Agent của chính mình; chưa có sharing grant
cho Agent của người khác. Disable giữ identity, chặn invite/reactivate. Delete
đổi disabled, giữ revision lịch sử và remove các membership trong transaction.

POST dùng UUID retry ID và advisory transaction lock; cùng ID/cùng payload trả
record đã tạo, khác payload hoặc foreign ID trả 409. PUT khóa row + expected
revision/version; writer cũ trả 409. Clone retry đọc origin/revision/tên ban đầu
bất biến nên source sửa/xóa sau khi clone đã commit không làm tạo bản thứ hai.
DELETE replay cùng expected revision trả 204. Không dùng tên Agent làm quyền.

Config chỉ nhận capability và tool IDs từ registry server-owned; không nhận URL,
executable code, API key hoặc field lạ. Instructions tối đa 12.000 ký tự;
temperature 0..2 hữu hạn, output 128..8.000 token, tool grants không trùng và
phải thuộc capability. Icon là allowlist, chưa nhận avatar URL/upload.

Model catalog dùng chính `list_all_models(user=current_user,db,refresh=False)`
của `/models`; chỉ text/thinking, giữ trạng thái available thực của caller.
Chọn manual mới cần model khả dụng của caller; giữ manual model đã lưu khi
chỉ hết quota để sửa tên/khác cấu hình mà không tự đổi provider. Auto là null.
POST replay đã commit không gọi lại provider discovery để quota hết sau đó
không làm mất tính retry. Đây là validation cấu hình, chưa là live generation.

## API và source

Tất cả URL dưới `/api/v1/agents` nhận `workspace_id` trong query:

| Method | URL | Hợp đồng |
|---|---|---|
| GET | `/catalog` | schema_version, features, icons, capabilities/tools, models, templates |
| GET/POST | `` | list `items,total` / tạo với UUID retry |
| GET/PUT/DELETE | `/{id}` | owner read / full write + expected_revision / query expected_revision |
| GET | `/{id}/revisions` | owner history, kể cả soft-deleted Agent |
| POST | `/{id}/clone` | id mới, name, expected_revision của source |
| GET/POST | `/conversations/{id}/members` | identity list / thêm own enabled Agent |
| PUT | `/conversations/{id}/members/{agent_id}` | status + expected_version |

List/history/member list có limit 1..100, offset >=0, tổng DB thật. Member list
mặc định active; `include_removed=true` để đọc lịch sử identity đã remove.
DELETE trả 204. Conflict 409; payload/capability/model/tool không hợp lệ 422;
thiếu quyền kho 403, Agent riêng không đọc được 404.

File chính: `server/app/db/models.py`, `schemas/agents.py`,
`services/agentic/definitions.py`, `api/v1/agents.py`, route registration,
`alembic/versions/add_dynamic_agent_definitions.py` và
`tests/agentic/test_agent_definitions.py`.

## Tham khảo OpenAgents

Repo local `C:/Users/thuyv/OneDrive/Tài liệu/GitHub/openagents`, commit
`214f0681ac59b607734acee0a893ed68a44feaab`, Apache-2.0 tại `LICENSE`.
Đã đọc `workspace/AGENTS.md`, `workspace/backend/app/models.py` (Agent,
AgentGrant, AgentSkillInstallation), `services/completion_routing.py` và các
entrypoint liên quan. Không sửa repo tham khảo, không sao chép auth/credential,
public connector, deploy hoặc provider fallback của repo đó.

Ý tưởng được đối chiếu: identity khác quyền đọc thread; grant có scope và revoke;
handoff cần correlation bền vững, khóa conversation, recheck request ownership
và quyền sau model call; lỗi router phải wait thay vì tạo việc mới. Lượt này
chỉ triển khai foundation private CRUD/membership, chưa port completion routing.
DeepTutor/xiajiao được ghi riêng trong hồ sơ bàn giao; khảo sát source không
thay thế chứng minh runtime đa Agent của TheDocAI.

## Kiểm chứng

DB dùng riêng `agent_build_20261109`; container `thedocai-agent-build-test`
chạy cùng backend image với source mount; Redis DB 14. Cài requirements-test
chỉ trong container dùng xong bỏ, không cài pytest vào serving containers.
Helper chạy `sleep`, nên healthcheck API của helper báo unhealthy là bình thường,
không phải API phục vụ bị lỗi. Không sửa `.env` hoặc restart worker để chạy test.

Đã đạt trên DB trống: upgrade toàn migration chain tới head → downgrade riêng
Agent về `learning_planner_v1` → upgrade head → `alembic check` không có drift.
Suite Agent đầu đạt **21 passed / 30,45 giây**. Sau đó thêm hai regression về
model discovery theo caller và giữ model/retry khi hết quota; suite cuối đạt
**23 passed / 79,31 giây** sau khi Docker Desktop được khởi động lại. Log và
JUnit đã ghi bền vững. Kết quả/lệnh source/default regression ở
[receipt chung](VERIFICATION.md).

Lệnh focused: `docker exec thedocai-agent-build-test pytest -q
tests/agentic/test_agent_definitions.py`. Receipt bền vững nằm trong
`server/evaluation/results/agent-build-20261109/agents.log` và `agents.xml`.
Các test dùng PostgreSQL/transaction thật; chỉ provider discovery bị double.
Không gọi chúng là live provider, full acceptance, benchmark hoặc bằng chứng
custom Agent đã nhận được Chat turn.

## Việc tiếp theo

Hoàn thiện skill/version/sharing nếu mở scope, rồi BUILD-14 snapshot Agent
revision + nguồn/model/grants vào run, actual handler và một final answer.
Phải revalidate membership/status/quyền nguồn trước execution/publication và
dùng credential của execution user. Chưa mở mention/picker khi dispatch chưa có.
