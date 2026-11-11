# Đối chiếu source tham khảo sau pull 10/11/2026

Điều hướng: [plan chính](../../IMPLEMENTATION_PLAN.md) ·
[thiết kế tích hợp](INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md) ·
[bàn giao Agent](../../agent-build-2026-11-09/README.md).

## 1. Phạm vi và phiên bản

Đọc Git reflog, commit range và diff source cục bộ tại
`C:/Users/THINKPAD/Documents/GitHub/`. Không fetch/pull thêm, sửa repo tham khảo,
restart container hoặc coi release note là kết quả kiểm thử TheDocAI.
Số commit gồm merge commit; số file gồm code, test, tài liệu và assets.

| Repo | Baseline trong thiết kế 01–02/11 | HEAD sau pull | Commit mới | File thay đổi |
|---|---|---|---:|---:|
| DeepTutor | `f7aed0744c36c5afef16a4261c31ebee1208cac2` | `60fb3bdfddb30b7740c7ce3bd9b28d908f2af6db` | 294 | 362 |
| OpenAgents | `f947ebba5202b3cb58c69c56d2d3a42075c7697b` | `e1b90295a2bb7ff00c6ccb07d3b620626a33cf47` | 247 | 589 |
| xiajiao | `b0b391ddda5e81d3229840cd0f122a7ac5ce159e` | Không đổi | 0 | 0 |
| OpenKB | `ff54396e575ee6feb0113b631a34caa082b441cc` | Không đổi | 0 | 0 |
| Multimodal-Video-RAG | `80458103f508edf135d9c4c01783e80cb58d52d5` | Không đổi | 0 | 0 |

Reflog ghi DeepTutor được pull lúc **01:15:13**, OpenAgents lúc **01:14:44**
ngày 10/11, UTC+07. Ba repo còn lại chỉ có reflog clone; kết luận không đổi
dựa trên HEAD khớp baseline, không suy rằng chưa từng chạy lệnh pull.
Các sửa cục bộ có sẵn được giữ nguyên: OpenAgents `workspace/frontend/next.config.mjs`,
xiajiao `community-topics.json`, Multimodal-Video-RAG `QUICKSTART.md` và
`app/gradio_app.py`. So sánh trên là **committed source**, không gộp các sửa này.

Lát cắt Agent của thành viên khác đã dùng DeepTutor **cùng HEAD 60fb3bdfd**;
không phải toàn bộ khảo sát đó đã lỗi thời. Với OpenAgents, baseline bàn giao
`214f0681ac59b607734acee0a893ed68a44feaab` đến HEAD mới là **97 commit,
158 file**, khác mốc 247 commit của thiết kế 02/11.

## 2. Thay đổi cần dùng

### DeepTutor v1.7.2

- **Chat/Stop/reconnect:** `web/features/chat/transport/TurnRuntimeClient.ts`
  thêm cancel có acknowledgement, giữ ownership đến khi hủy được xác nhận,
  xử lý socket constructor lỗi và terminal frame đang chờ Stop.
  Áp dụng vào BUILD-31/33; TheDocAI đang dùng SSE nên không copy nguyên WebSocket client.
- **Agent:** `deeptutor/services/partners/manager.py` sửa migration ID Partner
  không ASCII và đụng tên. Diff của `deeptutor/capabilities/handoff/` và
  `deeptutor/services/partner_groups/` **rỗng** trong range này: không có căn cứ
  gọi đây là một engine group collaboration mới. TheDocAI giữ UUID riêng với tên hiển thị.
- **Chấm bài/hành trình:** `deeptutor/learning/semantic_assessment.py`,
  `capabilities/mastery/tools.py` và `services/session/turns/executor.py`
  xử lý câu trả lời bổ sung, card đã cũ và kiểm nguyên văn trích dẫn với retry
  hữu hạn. Áp dụng BUILD-61/63/64, không biến câu trả lời sau gợi ý thành điểm độc lập.
- **Ngữ cảnh và Sổ tay:** `services/session/context_builder.py` không nhận
  stream summary lỗi làm bản tóm tắt thành công; `services/notebook/service.py`
  và `tools/list_notebook.py` hỗ trợ đọc record không ghi sửa ngầm.
  Áp dụng BUILD-40/41 và NOTE-03/04/07.
- **Provider/RAG:** discovery và bulk import model, NVIDIA NIM tách query/passage
  embedding, BM25 giữ dotted identifiers; có bounded reasoning recovery.
  Chỉ port phần cần thiết sau kiểm tương thích provider manager, index version
  và ngân sách của TheDocAI; không tự tăng quota/token hoặc đổi embedding trên index cũ.

### OpenAgents

- **Connector/thiết bị:** `packages/agent-connector/src/join.js`, `host-agent.js`
  và adapter mới mở rộng kết nối CLI đang chạy. Không nhập connector host,
  marketplace hay quyền chạy shell vào sản phẩm học cá nhân mặc định.
- **Hàng đợi:** `workspace/frontend/components/chat/use-queued-messages.ts`
  và regression tương ứng là nguồn tham khảo cho lượt gửi đang bận;
  `packages/agent-connector/src/daemon.js` có sửa replay message cũ và cách ly
  credential Agent. Dùng semantics, không thay auth/provider của TheDocAI.
- **Routing:** `workspace/backend/app/services/completion_routing.py` chỉ đổi
  **4 dòng thêm/2 dòng bỏ** trong range 247 commit, chủ yếu dùng `_anthropic_text`
  thay `content[0].text`. Không được đồng nhất tổng diff lớn với thay toàn engine.
- **Judge và quyền:** `services/workflow.py` không nhận verdict rỗng là hợp lệ;
  `services/permission_cache.py` mới có generation/invalidation và bypass khi
  transaction còn sửa quyền. Nếu port cache phải chứng minh revoke hiệu lực;
  không thay recheck quyền trước tool/publication bằng TTL.
- **Thread/UI:** fork thread có đường ranh lịch sử sao chép; task boards và
  onboarding thay đổi. Giữ branch CAS và bố cục `fe/`, không copy Next.js shell.

Source mới không làm thay đổi quyết định kiến trúc: PostgreSQL/ACL/provider
và một atomic finalizer thuộc TheDocAI. Không đưa private instructions,
reasoning transcript hoặc credential vào thread nhóm khi port UI trace.

## 3. Source mới khác runtime đang mở

Docker inspect xác nhận `deeptutor-review-20261101` chạy image
**`ghcr.io/hkuds/deeptutor:1.7.1`**, chỉ mount data volume, không mount repo.
Pull Git tới v1.7.2 **không cập nhật giao diện/container đó**. Chưa rebuild,
upgrade dependencies, đổi port hoặc restart các ứng dụng tham khảo trong lượt này.

## 4. Tích hợp TheDocAI và giới hạn

Commit thành viên **`320f7bf788027fb150500236e5c9d9f75e6539ab`** đã fast-forward
vào nhánh hiện tại; giữ toàn bộ thay đổi FE/cài đặt đang có. Xử lý hai conflict
bằng cách đặt Agent Manager vào Settings rail mới và đăng ký cả Agent API lẫn
Preferences API. `frontend/` vẫn không tồn tại; không phục hồi UI cũ.

Hai migration độc lập cùng xuất phát từ `learning_planner_v1` được nối bằng
`agents_preferences_merge_v1`, không sửa parent hoặc xóa migration lịch sử.
Kiểm upgrade/downgrade chỉ trên DB riêng `agent_review_20261110_01`;
không downgrade DB phục vụ. Sau kiểm DB riêng và backup, DB phục vụ đã upgrade
tới merge head; API và worker Agentic được nạp lại khi không có request/job
đang chạy. Mount `/frontend` cũ được thay bằng `/fe/src`, thư mục rỗng do Docker
tạo lại đã được gỡ sau khi xác nhận không có file.

Lát cắt direct Coordinator/source-only ban đầu đã được **sửa lại sau phản hồi
người dùng**: không phải kiến trúc đích. Bản mới có cấu hình nhóm, bốn role,
coordinator chọn peer theo UUID, câu hỏi/phản biện có correlation, thread lưu
thật và một finalizer. Không ép source-only; private/shared resources tách scope.
Catalog công bố direct/collaboration ở phạm vi runtime giới hạn đã nối, không
đồng nghĩa toàn bộ BUILD-20..45 đã đóng. Background continuation, tự trích xuất
memory, workflow artifact/schedule và E2E ngữ nghĩa còn phải hoàn thành.
Xem [review tích hợp và receipt mới](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md).

Các điều kiện cần xây được cập nhật ngay trong **plan chính**, không tạo checklist
tiến độ thứ hai và không tăng tick 644 bằng số commit/test upstream.
Receipt Git và hash source: [snapshot máy đọc](evidence/2026-11-10-reference-refresh.json).
Đây là khảo sát diff có chọn lọc, không phải audit hết 951 file hoặc chứng nhận 100%.

## 5. Hợp Nhất Có Chọn Lọc 11/11

Plan hiện hành là [revision3.3, UAG-00..08](../../IMPLEMENTATION_PLAN.md), không
phải checklist mới đứng ngoài plan. DeepTutor giữ vai trò trục UX/runtime;
OpenAgents bổ sung thread-local assignment/delivery/approval, xiajiao bổ sung
actor/memory/scheduling patterns. Không nhập ba backend hoặc mặc định cấp quyền
web/shell/MCP từ skill. Task board học cá nhân vẫn tách công việc của Agent.

[Manifest ngày 11/11](evidence/2026-11-11/agent-provenance-20261111-v1.json)
giữ 22 source hashes, HEAD, ba giấy phép gốc và mapping adapted/proposed sang
TheDocAI. Ghim public answer và per-member group assignment đã nối FE/API/actor;
memory tools, audit consolidation, Dito block proposals, learning journey,
Research và extension/continuation là backlog có gate riêng, không gọi là đã port.

Không kế thừa default-allow tool/approval, arbitrary JS từ skill, ghi đè memory
mù theo similarity, RAM timers thành cam kết durable hoặc silent retry side
effect. Source hash không chứng minh hành vi đúng; receipt chạy riêng được ghi
ở [review mục12](../../agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#12-hợp-nhất-ngữ-cảnh-nhóm-và-provenance-1111).
Hai repo sẽ chỉ xóa sau bảo toàn commit/sửa local và chốt kế thừa; manifest
chưa là backup có thể phục hồi. DeepTutor vẫn được giữ nguyên.
