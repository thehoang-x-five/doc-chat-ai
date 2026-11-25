# Hoàn thiện memory Agent và Sổ tay - 21/11/2026

Tiếp sau [actor actions](AGENT_ACTIONS_2026_11_21.md), plan3.20. Báo cáo này
phân biệt chức năng đã nối, kiểm thử kỹ thuật, bản phục vụ và model acceptance.
Không đổi model/grants cũ, trần32.000 input/lượt nhóm hoặc xóa thêm phòng.

## Chức Năng Đã Nối

| Phần | Hành vi thực tế |
|---|---|
| Memory lifecycle | Owner xem lịch sử/preview, restore revision approved bằng CAS; giữ absolute expiry và kiểm source lineage. Merge2..10 mục cùng scope với content được duyệt, originals bị supersede không recall/list; undo kiểm lại source revisions/expiry/capacity. Xóa merge purge cả originals ẩn, snapshots và vector; deleted không restore, metadata audit immutable |
| Persistent recall | pgvector768 bind entry/revision/hash/model và owner/workspace/Agent hoặc room. Chỉ dùng local encoder đã warm, tối đa64 missing rows/2s; lexical khi chưa sẵn sàng, không tải model/gửi memory ra API. Entity co-occurrence graph mở rộng context liên quan có giới hạn, không factual triples/citation hoặc personal Neo4j graph |
| Gợi ý nhớ | Durable USER preference/goal/team agreement hoặc yêu cầu nhớ rõ ràng, exact quote, grant và nguồn hợp lệ; chỉ pending, owner duyệt mới recall. Không tự copy private Agent/personal Memori vào nhóm |
| Cộng tác | group-context:v2 liên kết public request/result bằng reply_to. Actor nhận completed public work của peer; near-verbatim copy có tối đa1 rewrite nếu còn budget/caller reserve, sau đó vẫn qua EvidencePolicy/Critic. Không xóa câu mù, ép novelty hoặc coi response là task đã được user xác nhận |
| Sổ tay dài lượt | page-summary:v1 extractive original paragraphs, tối đa64 mục/24KB; selector có tối đa3 summary/4KB ngoài recent/episodes, revalidate original turn/hash/reset/source. Malformed/forged summary bị bỏ. Không personal Memori hoặc cross-page recall |
| Sổ tay Vision | Upload PNG/JPEG/WebP/GIF tối đa10MiB tường minh; Vision cùng model/runtime trong32k input, observation và Critic trước commit. Citation origin=image không fake Document/Chunk. History giữ ảnh/hash, reset purge pixels/hash/evidence/summary; không replay raw ảnh lượt sau. Ảnh lưu bị sửa không hiển thị như ảnh đã kiểm |
| UI | Memory checkbox/merge, preview/restore/undo có xác nhận và CAS. Sổ tay chọn/preview/gỡ ảnh, giữ draft khi lỗi/Stop và fence callback theo trang/session. Không source-info icon, mode nguồn cũ hoặc web tự động |

Các action Study16 loại, tạo ảnh opt-in, nguồn/tệp/skills/delegation của actor
đã nối ở các báo cáo trước, không bị vô hiệu hóa để nhận parity. Sổ tay vẫn
là page assistant với Study workflow riêng, không tự sửa trang/chạy nhóm/web.

## Kiểm Thử Và Lỗi Giữ Lại

| Receipt | Kết quả/phạm vi |
|---|---|
| `scoped-memory-20261121-v1/v2.xml` | Lỗi fixture legacy explicit search và autoflush purge; giữ nguyên, sửa source/flush đúng rồi chạy lại |
| `scoped-memory-20261121-v3.xml` | 46 đạt |
| `scoped-context-final-20261121-v1.xml` | 49 đạt trước bổ sung normalization/undo capacity cuối |
| `agent-notebook-completion-broad-20261121-v1.xml` | 922/922 Agent/Chat/source/runtime trên source cuối; provider doubles, PostgreSQL/Redis thật cách ly |
| `scoped-memory-nested-20261121-v1.xml` | 10/10 vòng đời memory, thêm purge originals/snapshots ở merge lồng nhiều lớp; không thay source backend sau broad |
| `notebook-context-v2-20261121-v1.xml` | 46 đạt/3 lỗi schema helper chưa sync; chỉ sửa DB test riêng, không nới migration |
| `notebook-context-v2-20261121-v2/v3.xml` | 89 rồi90 đạt trước chốt malformed-summary/image-display cuối |
| `notebook-context-v2-20261121-v4.xml` | 91 đạt/1 lỗi import Alembic/1 skip vì lệnh thiếu migration env; chưa thay đổi DB phục vụ |
| `notebook-context-v2-20261121-v5.xml` | 93/93, gồm420 lượt, Vision/save/replay/reset, malformed/forged summary và migration roundtrip trên DB riêng |
| `fe/test-results/scoped-context-20261121-v1.tap` | 170/170 unit; typecheck/lint/build đạt, cảnh báo chunk lớn hiện có |
| `workspace-2026-11-21T12-43-27.597Z`, `12-45-21.680Z`, `12-50-49.103Z` | Browser fail chờ/click trong animation AlertDialog; checker chưa đợi pointer lock được gỡ. Giữ screenshots/fail, không đổi UI để lấy pass |
| `workspace-2026-11-21T12-52-52.407Z` | 34/34 memory UI, API doubles: restore/merge/undo/CAS/scope/denial/draft và1440/390/320 |
| `notebook-assistant-2026-11-21T12-41-16.274Z` | 50/50 Notebook browser với doubles, upload/preview/send/history/Study cards/reset và responsive |

Đã xem screenshots memory320, Notebook1440/390/320. Doubles không chứng minh
model đọc ảnh đúng, nhớ đúng về ngữ nghĩa hoặc mọi nhóm không bao giờ lặp.

## Triển Khai Và API Thật

- Idle guards trước deploy/restart:0 active Agent/Study,6 workers rảnh.
- Migration serving `scoped_context_v2` additive. Lần import sai PYTHONPATH
  dừng trước truy cập DB; lầnv2 thành công, hash10 học liệu/phiên bản,7 Agent
  cũ,skills và memory không đổi. Receipt `scoped-context-serving-migration-20261121-v2.json`.
- Backend và worker agentic đã nạp; FE5173 dùng bundle
  `20261121-scoped-context-v1`, source/bundle/image hash và rollback trong
  `local-fe-package-20261121-scoped-context-v1.json`.
- Smoke đầu12/15 do backend còn khởi động; giữ `deployment-2026-11-21T13-02-45.084Z.json`.
  Sau healthy đạt15/15, `deployment-2026-11-21T13-03-32.701Z.json`.
- Serving APIv1 dừng vì checker đòi409 khi restore deleted thực tế trả404
  đúng privacy contract. Không sửa API; v2 đạt17/17 direct/group lifecycle,
  Notebook admission/reset và bảo toàn dữ liệu. Mỗi lần tạo2 QA Agent/1 room
  riêng, tổng4 QA Agent/2 room mới; memory thử đã purge, không xóa phòng cũ.
- Serving browser `huhuhu-workspace-1795266375052` đạt11/11: memory đúng QA
  scope, merge disabled khi chưa chọn, upload/preview/gỡ ảnh Sổ tay thật trên
 1440/390/320. Không API doubles/model POST/web, phiên QA đã thu hồi.
- Ứng dụng: `http://localhost:5173`. Pack minh chứng mới ở
  `docs/research/reference-repo-reviews/evidence/2026-11-21/agent-notebook-completion/`;
  không ghi đè pack actions/tools trước đó.
- Guard cuối0 active run/job,6 workers active/reserved/scheduled đều0. Helper
  test và Vite5174 tạm đã dừng, backend/FE5173 vẫn chạy. UML check/render,
  inventory, final lint và `git diff --check` đạt (Git cảnh báo LF/CRLF hiện có).

## Phần Chưa Được Chứng Nhận

Đã bù các chức năng memory lifecycle/index và Sổ tay summary/Vision nêu trên.
Không còn mô tả chúng là chưa có, nhưng không biến wiring thành bằng chứng
ngang chất lượng Chat. Chưa chạy paired held-out/equal-total-budget benchmark,
live420 lượt, đầy đủ16 Study outputs/tạo ảnh, billing ảnh, Office/PDF exports
tổng quát, full Deep Research và durable human wait/resume. Near-verbatim
repair không phải semantic repetition detector cho mọi cách diễn đạt.

Live Vision trước đó1/2 (nhóm Critic quota) giữ nguyên; lượt này không tự thử
lại provider/đổi account/model. Browser/API thật ở đây không gọi model.
Checklist644 chưa chạy lại; thêm CAP26-T29..36 để trống. MEM26-P3/P4 hoàn tất
chức năng/hồi quy/API; P5 model acceptance vẫn mở. Các metric nghiên cứu23/10
và gate CAP26-03..08 tổng không bị sửa thành pass từ unit tests.
