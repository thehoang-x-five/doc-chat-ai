# Đọc source DeepTutor cho lát cắt Agent đầu tiên

Ngày đọc: **09/11/2026**. Phạm vi: đọc source cục bộ và đối chiếu kế hoạch;
không chạy provider, không thay source hoặc khởi động dịch vụ DeepTutor.

- Repo: `C:/Users/thuyv/OneDrive/Tài liệu/GitHub/DeepTutor`.
- Commit: `60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db`.
- Đã đọc `AGENTS.md` của repo trước khi khảo sát. Working tree DeepTutor sạch
  tại lần kiểm trong lượt này.
- Bản đọc trước của dự án ngày 01/11 dùng commit
  `f7aed0744c36c5afef16a4261c31ebee1208cac2`; giữ nguyên hồ sơ đó, không gán
  kết quả kiểm thử cũ cho commit mới.

Tài liệu đối chiếu của TheDocAI:
[kế hoạch đang xây](../IMPLEMENTATION_PLAN.md),
[kiến trúc tích hợp](../research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md),
[báo cáo DeepTutor trước](../research/reference-repo-reviews/DEEPTUTOR_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_01.md),
[protocol learner](../research/LEARNING_DECISION_PROTOCOL.md) và
[API hiện hành](../API_REFERENCE.md).

## 1. DeepTutor thực sự có những loại Agent nào?

Tên “Agent” đang dùng cho nhiều đối tượng khác nhau. Phải phân biệt trước khi port.

| Bề mặt | Source DeepTutor | Điều đã triển khai trong source | Giới hạn đối với kế hoạch TheDocAI |
|---|---|---|---|
| Agent UI metadata | `deeptutor/api/routers/agent_config.py` | GET `/agents` trả dictionary tĩnh `solve/question/research/co_writer` với icon/màu/label | Không có tạo Agent, prompt/model riêng, revision hay quyền theo workspace ở endpoint này |
| Imported agents | `web/components/space/MyAgentsSection.tsx`, `web/lib/chat-import/agent-store.ts` | Đặt tên/phạm vi cho thư mục transcript Claude/Codex; browser IndexedDB giữ folder handle và scope; transcript ở backend | Không phải agent runtime được tạo từ system prompt; không lấy IndexedDB này làm AgentDefinition server |
| Connected agents | `web/components/agents/ConnectedAgents.tsx`, `deeptutor/api/routers/subagents.py`, `deeptutor/services/subagent/` | Kết nối backend Claude Code/Codex/... theo tên, loại backend, working directory; gửi trực tiếp hoặc consult với stream và session continuity | Là delegate local/remote đã có, không phải agent nghiệp vụ mới trong DB TheDocAI; đường CLI có quyền host rộng |
| Partners | `deeptutor/api/routers/partners.py`, `deeptutor/services/partners/manager.py`, `web/components/partners/PartnerConfigure.tsx` | CRUD companion có owner, workspace, identity, SOUL, model, ngôn ngữ và tool allowlist; dùng lại chat loop | Đây là nguồn tham khảo gần nhất cho UX tạo/cấu hình Agent, nhưng storage/lifecycle khác TheDocAI |
| Partner Groups | `deeptutor/services/partner_groups/{models,manager,store}.py`, `web/components/partners/group/` | Nhóm nhiều Partner, mention theo ID, public messages, proposal gọi peer cần duyệt, group sessions và discussion modes | Hữu ích cho BUILD-20/30 sau này; chưa thay thế typed DAG/finalizer/Critic của TheDocAI |
| Capabilities | `deeptutor/core/capability_protocol.py`, `deeptutor/runtime/registry/capability_registry.py`, `deeptutor/capabilities/` | TurnCapability với manifest, stages, request/config schema; registry tạo instance; chat loop hoặc pipeline chuyên biệt | Là contract thực thi chức năng; không đồng nhất một capability với một human-configurable AgentDefinition |

`web/components/agents/AgentsHub.tsx` ghép connected agents và imported histories.
Vì vậy ảnh màn hình “My Agents” không tự chứng minh upstream đã có đúng toàn bộ
AgentDefinition/config revision/conversation membership mà kế hoạch TheDocAI yêu cầu.
Tuy nhiên nhận xét rằng DeepTutor chỉ có bốn role tĩnh cũng không đúng: **Partners
là đối tượng do người dùng tạo và cấu hình thực sự trong source**.

## 2. Tạo và cấu hình Partner

`PartnerConfig` trong `deeptutor/services/partners/manager.py` có các trường chính:

- `name`, `description`, `owner_id`, `workspace_id`;
- `llm_selection`, `backup_llm_selection`, model legacy, language;
- emoji, color, avatar, `soul_origin`;
- `enabled_tools`, `builtin_tools`, `mcp_tools`.

`POST /partners` xác định owner từ user được xác thực, kiểm lựa chọn model,
workspace, avatar, channels và gọi `clamp_to_caller_reach`. Prompt/persona được
giải quyết phía server từ default/library/persona/custom rồi ghi SOUL. Shared
workspace và copy private assets được kiểm là hai lựa chọn loại trừ nhau.

`PATCH /partners/{id}` chỉ cho caller có quyền quản lý. Thay model/tool có hiệu
lực từ lượt sau; UI có phần identity, soul, model, tools và library. Identity,
soul và tools có thao tác lưu; model/workspace có thao tác thay đổi riêng. Không
nên mô tả toàn bộ editor upstream là một form chỉ ghi bằng một nút Save duy nhất.

Persistence hiện tại là `config.yaml` bằng temp-write rồi replace và `SOUL.md`.
Đây là ghi file nguyên tử cho từng file, **không phải** transaction DB chứa
AgentDefinition + immutable AgentConfigRevision + run snapshot. Không tìm thấy
contract revision bất biến của PartnerConfig trong các đường này. TheDocAI
phải tự giữ revision/CAS/history theo BUILD-10..14.

Quyền dùng/quản lý tách trong `deeptutor/multi_user/partner_access.py`:
owner/admin quản lý; người được gán chỉ dùng. Người dùng được gán nhận identity
card, không nhận wiring model/channel/tool configuration. Có thể học cách tách
projection, nhưng không port luật global admin thay cho workspace ACL hiện có.

## 3. Agent trong lượt Chat: consult khác handoff

Luồng chính vẫn là:

```text
CLI / WebSocket / SDK
  -> TurnApplicationService
  -> TurnEngine
  -> ChatOrchestrator
  -> capability / chat loop
  -> authorized tools
  -> durable turn events / result
```

Nguồn: `docs-for-dev/ARCHITECTURE.md`, `deeptutor/app/service.py`,
`deeptutor/runtime/orchestrator.py`, `deeptutor/agents/loop/agent_loop.py`.

**Consult:** `deeptutor/capabilities/subagent/capability.py` gắn
`consult_subagent` vào loop. Backend kind, cwd, model config, budget và state
được inject phía server; model không tự khai những giá trị đó. Chat tổng hợp
kết quả sau consult. Registry session được dùng lại qua các lượt và side panel.
Co-selected KB bình thường vẫn có retrieval riêng; connected agent không được
truy xuất nhầm bằng `rag`.

**Handoff/direct answer:** commit hiện tại có
`deeptutor/capabilities/handoff/capability.py`. `context.runtime.answer_by`
nhận `partner:<id>` hoặc `subagent:<connection>`. Orchestrator chuyển lượt sang
HandoffCapability; phản hồi của target trở thành câu trả lời chính, metadata
gắn identity người trả lời. Đường Partner kiểm `assert_partner_allowed` và
đường connected agent dùng metadata đã resolve theo quyền. UI chọn người trả
lời nằm trong `web/components/chat/home/AnswerModeMenu.tsx`; input builder ở
`web/features/chat/controllers/buildStartTurnInput.ts`.

Đây là tham khảo tốt cho BUILD-14: chọn **ID thực**, server resolve cấu hình,
gắn author vào event/result, giữ một terminal owner. TheDocAI vẫn phải đi qua
Send/Edit staging, citation/Critic policy, finalizer và outbox đang có; không
copy cách relay raw delegate output để bỏ các chốt này. Không đưa CLI host hoặc
shell execution vào lát cắt Agent nghiệp vụ đầu tiên.

## 4. Tool grants và Skills

`deeptutor/agents/_shared/tool_composition.py` có hàm thuần
`compose_enabled_tools` nhận lựa chọn người dùng, context flags, capability-owned
tools và whitelist để tạo tập tools cho từng lượt. Các điều kiện như có KB,
source, memory, notebook, skills hoặc execution capability được phân biệt.

Một số baseline/forced tools có quy tắc đặc biệt; đây không phải sandbox chung
đủ để TheDocAI áp dụng nguyên xi. Quyền tool của dự án phải là giao của
user/workspace/Agent/membership/grant và được kiểm lại khi thực thi. Không để
prompt tự cấp quyền.

Skill upstream là SKILL.md + references, được tải theo nhu cầu qua `read_skill`;
manifest chỉ tóm tắt, trừ skill `always`. Source chính:

- `deeptutor/services/skill/service.py`: CRUD, frontmatter, giới hạn read/import;
- `deeptutor/services/skill/runtime.py`: resolution workspace → account →
  admin-granted → builtin, đồng thời lọc resource selection;
- `deeptutor/multi_user/skill_access.py`: admin grants và read-only projection;
- `deeptutor/api/routers/skills.py`, `web/components/space/SkillsSection.tsx`.

Persona/voice preset không đồng nhất với skill. TheDocAI nên lưu version/hash
skill instruction và grant riêng; không cần import một filesystem skill runtime
thứ hai chỉ để hoàn thành catalog/grants của BUILD-11.

`deeptutor/services/subagent/config.py` và
`web/components/settings/SubagentSettingsEditor.tsx` là backend CLI settings
toàn deployment. Có defaults như `permission_mode=bypassPermissions`,
`approval=never`, `auto_approve=true`; PUT settings admin-gated. **Không port
các defaults hoặc luồng thực thi này vào Agent Manager của TheDocAI.**

## 5. Peer collaboration thật và giới hạn

`deeptutor/services/partner_groups/models.py` định nghĩa `GroupMessage`,
`PartnerGroupConfig` (có version) và `PartnerInvocation` với pending/approval
state. `deeptutor/capabilities/partner_group/tools.py` chỉ tạo proposal gọi đúng
một peer, không thực thi ngay. `partner_group/capability.py` giữ formal answer
đã lưu, loại request gọi peer khỏi public answer và giới hạn invocation protocol.

Ý tưởng phù hợp giai đoạn sau: public/internal projection, stable member IDs,
typed invocation, question version và approval. Không suy ra đây đã là workflow
engine tổng quát có task DAG, run-wide budget/fencing và lịch sử bất biến theo
config revision giống kế hoạch TheDocAI.

## 6. Kho không có tài liệu liên quan

**Kế hoạch đã nêu chính sách**, không còn phải quyết định lại từ đầu:

- `docs/IMPLEMENTATION_PLAN.md`, mục 3 “Source policy”: source-only cấm factual
  fallback ngoài kho; general explanation phân biệt phần chưa xác minh;
  web cần grant riêng.
- BUILD-53: adaptive internal search có giới hạn, fallback trong selected
  corpus khi catalog thiếu/stale, không tự mở rộng whitelist.
- BUILD-63: thiếu dữ liệu trả phần có nguồn và diagnostic/tạm thời, không phủ
  định toàn bộ máy móc.
- BUILD-71/73: external research có consent/grant; tách internal/external/
  model-background; source-only không được tự web fallback.
- Kiến trúc tích hợp mục 13 giữ Chat thống nhất, phân biệt kiến thức bổ sung
  với nội dung có nguồn; không phục hồi source mode selector đã bỏ.

Hành vi triển khai phải suy từ ràng buộc của yêu cầu:

| Yêu cầu | Khi truy xuất nội bộ đã hết budget mà không đủ bằng chứng |
|---|---|
| “Tìm/trích/xác nhận trong tài liệu/kho này” | Nói rõ chưa tìm được bằng chứng phù hợp trong phạm vi đã tìm; trả phần có căn cứ nếu có, nêu phần thiếu và bước tiếp; không trả kiến thức model như thể tìm thấy trong kho |
| Giải thích kiến thức chung | Có thể bổ sung model-background được gắn nhãn giới hạn/chưa xác minh; không bịa citation và không khẳng định đó là nội dung của tài liệu |
| Cần tìm ngoài kho | Chỉ mở external search khi adapter/provider và grant/consent hợp lệ; thiếu hạ tầng thì capability chưa khả dụng, không giả tìm web |

Đọc source DeepTutor cho thấy chat là tool loop linh hoạt, không phải policy
thay thế ràng buộc bằng chứng của TheDocAI. Vì vậy không copy prompt upstream
để tự cho phép web hoặc trả lời model khi truy xuất không có kết quả. Lượt khảo
sát này xác nhận **contract trong plan**, không xác nhận các BUILD-53/71/73 đã
được hoàn thành trong sản phẩm.

## 7. Tích hợp theo thứ tự hiện tại

1. BUILD-00..03: snapshot source, schema/event delta, flags và map yêu cầu.
2. BUILD-10..12: PostgreSQL AgentDefinition, config revisions, catalog/grants,
   conversation memberships và API với scope/revision conflict/audit.
3. BUILD-13: Settings Agent Manager trong **`fe/` React/Vite**; tham khảo
   PartnerConfigure về nội dung cấu hình, tiếp tục dùng primitives/i18n/model
   catalog hiện có. Không copy Next.js routes/auth/store/WebSocket.
4. BUILD-14/15: direct dispatch và auto tối thiểu theo Agent ID + config
   snapshot; giữ pipeline/finalizer/citation/Send/Edit của dự án.
5. Sau lát cắt đầu mới đi tiếp durable addressed tasks, clarification/replay,
   memory/knowledge, adaptive retrieval và external research theo plan.

Nguồn tham khảo upstream không có nghĩa TheDocAI phải di chuyển backend hoặc
thay deployment gốc. `frontend/` giữ rollout riêng, thay đổi business contract
cần parity review và `fe` parity check theo quy tắc repo.

## 8. License và bằng chứng

DeepTutor root `LICENSE` là Apache-2.0. Trong lượt này chỉ đọc source và viết
nhận xét, không trích/port source hoặc asset. Khi port code thực sự cần lưu
commit/phạm vi sửa và giữ license/copyright/NOTICE tương ứng, kiểm riêng các
dependency/asset; attribution UI đã có dưới `fe/third-party/DeepTutor` không tự
bao phủ mọi package được nhập thêm.

Không chạy kiểm thử upstream hoặc live provider trong lượt khảo sát này. Không
gán test pass lịch sử, browser doubles hoặc việc đọc được source thành bằng
chứng đã tích hợp Agent, chất lượng tìm kiếm hay hiệu quả học tập. Kiểm thử của
lát cắt TheDocAI phải được ghi riêng trong hồ sơ build cùng thư mục này.
