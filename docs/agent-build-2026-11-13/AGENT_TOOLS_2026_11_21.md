# Nâng Tool Agent Theo Đối Chiếu DeepTutor

21/11/2026, Asia/Bangkok. Tiếp plan3.17, không phải chứng nhận mọi Agent đã
ngang Chat hoặc DeepTutor. Các số nghiên cứu23/10 và live20/11 giữ nguyên.

## Đã Xem Gì Ở DeepTutor

Đọc checkout local sạch commit `60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db`:
`deeptutor/agents/_shared/tool_composition.py`, `deeptutor/tools/workspace.py`,
`deeptutor/tools/builtin/__init__.py` và LICENSE Apache-2.0. Đối chiếu thêm
[tài liệu kiến trúc chính thức](https://github.com/HKUDS/DeepTutor/blob/main/AGENTS.md)
ngày21/11. URL commit qua browser cache miss; không gọi đó là đã fetch commit
mới từ remote. Source hashes được giữ trong evidence của lượt này.

DeepTutor phân biệt tool một tác vụ với capability nhiều bước. Có8 toggle
trong checkout đã đọc: brainstorm, web_search, paper_search, zotero_search,
reason, geogebra_analysis, imagegen, videogen; ngoài ra có context-gated tools
cho RAG, nguồn, memory, notebook, skills, workspace và exec. Có tool trong
registry không có nghĩa mọi Agent luôn được chạy, provider đã cấu hình hay
mọi module đã sẵn sàng.

Điểm chuyển sang TheDocAI là **Agent tự khám phá và kiểm tra tài nguyên được
phép**, thay vì chỉ search gần đúng hoặc tạo tệp rồi không đọc lại được. Không
copy nguyên runtime, đường dẫn filesystem, admin/synthetic scope, implicit
always-on grants, exec hoặc thiết lập provider của DeepTutor. Không vendor
source, thêm dependency hay đổi license TheDocAI; adapter viết theo DB/ACL gốc.

## Đã Nối Vào Runtime

| Ý tưởng tham khảo | Tool TheDocAI | Công việc thực hiện được |
|---|---|---|
| kb_files | list_source_documents:v1 | Tìm tên nguồn, lấy document/version UUID đúng selection |
| read_source | read_source_chunks:v1 | Đọc canonical chunks theo thứ tự gốc/phiên bản, lấy citation thật qua Critic |
| workspace_list | list_agent_files:v1 | Thấy public draft đã tạo trong đúng phòng |
| workspace_read | read_agent_file:v1 | Đọc lại draft bằng artifact UUID, có phân trang |
| workspace_search | search_agent_files:v1 | Tìm tên/nội dung draft để rà soát và tiếp nối |

Ví dụ workflow đã có adapter: tạo practice.md, liệt kê lấy artifact ID, đọc
lại, đề xuất phép kiểm tra; hoặc trưởng nhóm giao thành viên xem draft công
khai rồi nhận đóng góp, không copy private tool history. Nguồn học liệu được
đọc bằng chunk UUID thật vẫn qua EvidencePolicy/Critic. Nội dung draft, tên
tệp, metadata hoặc một Agent nói đã kiểm không tự thành factual evidence.

AssistantAgent catalog tăng14→19 tool IDs có thể cấp; template mới có14 tool
sau khi vẫn loại5 grant memory/personal/web mặc định. Agent đã lưu giữ nguyên
config/revision/quyền, không bật5 tool mới ngầm. Hồ sơ Agent dùng picker catalog
hiện có; capability khác không được union quyền. Max16 grant/profile, budget
32.000 input nhóm và max_tool_calls/steps/time/cost giữ nguyên.

## Giới Hạn Và Fences

- Không filesystem/path/URL hoặc shell/code execution. Source list tối đa20
  item, exact read tối đa3 chunks/call; file read tối đa8000 ký tự, search
  snippet400 ký tự/item; tất cả deadline8s và budget chung.
  Source excerpts trong actor vẫn theo packing2200 ký tự/mảnh/tổng7200 hiện
  có, không phải đã đọc hết toàn file hoặc kiểm toán toàn corpus.
- Source list/read giữ None khác[]; nhóm không có nguồn chọn không tự mở toàn
  corpus. Đọc latest version, có expected_version_id thì không thay âm thầm.
  Metadata dùng điều hướng; exact read không giả relevance score là accuracy.
- File đúng owner/workspace/room và public file outbox. Chỉ current root hoặc
  past completed root có Message còn trên branch; không failed/unpublished/
  staged/future Edit. Không đọc tệp riêng của phòng khác hoặc user khác.
- Hash-only workspace_reads theo root kiểm trước/sau calls và tại publication,
  kể cả peer dependency hoặc nội dung không cite. Đổi source/chunk/version/
  file/branch thì chặn, không chỉ kiểm các citation cuối. Giữ root Stop/grant/
  membership/config locks. Raw workspace action result không replay private
  history lượt sau; kết quả JSON mới giữ cấu trúc, budget vẫn kiểm trước model.
- Đây là read tools cho Agent, không mở thêm quyền Sổ tay hoặc thay luồng
  Chat thành pipeline khác. Không có UI/FE bundle mới hoặc DB migration.

## Kiểm Thử

Receipt ở `server/evaluation/results/actor-workspace-20261121-*` và
`actor-tools-broad-20261121-*`. Dữ liệu PostgreSQL/Redis cách ly; boundary model
doubles, không phải bằng chứng model thật tự chọn tool hiệu quả.

V1=13 đạt/3 lỗi fixture thiếu aggregate_id/schema_version outbox, dừng sớm.
V2=19 đạt/1 lỗi fixture chọn member theo index thay vì identity/grant. Sửa
fixture không nới quyền; V3=46/46 với ToolRegistry/action policy. Giữ cả fail.
Ca bổ sung kiểm real actor create→list→read, nguồn exact→Critic→Citation,
root finalizer chặn file đổi, nhóm đọc public file nhưng không lấy raw private
tool result; chi tiết hồi quy source cuối/deployment cập nhật khi hoàn tất.

Broad v1=839/839; thêm foreign-owner/race và tìm đúng filename thì broad
v2=842/842, một warning deprecation NumPy/FAISS giữ nguyên. Lượt focused v4
giữ22 đạt/3 lỗi test do assertion biến caught đặt nhầm scope, không lỗi khóa
thực thi. Sau sửa test và chuẩn hóa số nguyên JSON Schema như1.0 (1.5 vẫn
bị từ chối), focused v5=89/89 trên source cuối, gồm independent actors,
ToolRegistry/action policy và29 ca workspace. Broad v2 trước chuẩn hóa numeric
cuối; không gán ngược hash source cuối cho receipt sớm. Không cộng các suite
thành số task model thật hoặc đổi fail cũ thành pass.

## Chốt Triển Khai

Sổ tay82/82 đạt trên source cuối. Backend + celery-agentic đã nạp sau idle
guard0 runs/jobs và6 workers không task; FE bundle giữ nguyên ở5173, không
migration/dependency mới. Smoke sau healthy15/15. Helper test đã dừng.

Probe `--catalog-only --resume` qua HTTP đang phục vụ trên đúng account/workspace
huhuhu đạt5/5:5 tool trong Assistant catalog, template14 quyền trong trần16,
không mặc định thêm memory/web, protected hashes documents/versions/Agents/
skills/memory giữ nguyên. Không tạo room hoặc AI turn; live_requests=0,
phiên QA revoke và active runs=0. Đây không phải live-model tool-selection
benchmark hoặc Google OAuth acceptance. Guard cuối vẫn0 và6 workers rảnh.

[Minh chứng portable](../research/reference-repo-reviews/evidence/2026-11-21/agent-tools/README.md)
giữ XML fail/pass, catalog/smoke/idle, upstream/source fingerprint và manifest.
Source hash cuối không áp ngược cho broad trước numeric normalization.

Chưa đo model live hoặc paired benchmark sau thêm tool. Thêm tool không tự
giải quyết lỗi lặp ngữ nghĩa, quota provider, full memory/index/graph, Study/
Vision/Office export hoặc durable wait. CAP26-03..08 vẫn mở, checklist644
chỉ bổ sung tiêu chí để trống. Web/sandbox/media cần adapter, consent và policy
riêng; không bật để tăng số lượng tool hoặc lách thiếu nguồn.
