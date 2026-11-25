# PlantUML Runtime Flows

## Kiến Trúc Riêng

24/11 plan3.37: Flow06 và hình nhóm có thêm task/attempt SQL, lease fencing,
public outbox/result nguyên tử và xử lý gián đoạn. Không biến Flow07 thành
nhóm hoặc nhận đã có durable actor wait/resume. JSON Tasks UI cũ vẫn tương thích.

Bổ sung 23/11: [bốn sơ đồ kiến trúc component](surfaces/README.md) độc lập cho
[Chat mặc định](surfaces/01_default_chat_architecture.puml),
[Agent riêng](surfaces/02_personal_agent_architecture.puml),
[nhóm Agent](surfaces/03_agent_team_architecture.puml) và
[Trợ lý Sổ tay](surfaces/04_notebook_assistant_architecture.puml), kèm SVG/PNG.
Mỗi hình gồm UI/API, orchestration, context/quyền, capabilities, publication,
lifecycle và storage. Đây là phép tách từ mã nguồn hiện hành, không thay
Flow06/07 hoặc biến Research DAG thành Agent Team. Xem source map và giới hạn
nghiệm thu trong README của bộ mới; không ngầm cập nhật các hình báo cáo cũ.

23/11 Flow06 ghi shared-task-team:v2: queue/DAG/claim, kết quả từng việc,
follow-up có giới hạn và pause/Stop chung trong32k. Flow07 vẫn là research DAG,
không đổi thành nhóm Agent. Cả hai PUML đã kiểm cú pháp và render lại SVG/PNG
cục bộ; nghiệm thu kỹ thuật/model được tách tại plan3.31.

## Một Flow Chat Chung

15/11 Flow06 bổ sung shared EvidencePolicy ở Chat RAG text và từng independent
peer, bounded internal repair/root dedup, consented web pack và publication
revocation gates. Fixed P3 vẫn có verifier contract riêng; Notebook/ảnh/Study
không tự nhận quyền web. [Source/test/rollout và giới hạn](../agent-build-2026-11-13/SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md).

[06_chat_full_flow.puml](06_chat_full_flow.puml) nay gom Chat thường, direct Agent,
nhóm Agent và Trợ lý Sổ tay trong một bản đồ: shared `TurnRuntime`, capability
selection, scoped history/tools và publication riêng. Các nhánh chi tiết Chat cũ
được giữ, không thay bằng sơ đồ mục tiêu. [Tổng hợp14/11](../agent-build-2026-11-13/SHARED_TURN_RUNTIME_2026_11_14.md)
ghi kiểm chứng/rollout và những phần chưa triển khai. Flow07 là chi tiết research
DAG, không phải một sản phẩm Chat/nhóm thứ hai.

## Flow Ba Repo Tham Khảo

Bổ sung14/11/2026: [ba full flow Chat/Agent/nhóm](reference_repos/README.md)
của DeepTutor, xiajiao và OpenAgents Workspace, mỗi repo một file PUML chi tiết,
kèm SVG/PNG, source map và SHA-256 của42 file tham chiếu. Đây là source review
các repo ngoài tại commit được pin, **không phải** chức năng đã nhập vào TheDocAI
hoặc ba flow thay thế Flow06/07. CALL labels dẫn tới tiểu luồng trong cùng file.

## Bộ hình cho báo cáo

[Mở thư viện PNG/SVG](report/index.html), [PDF A4](report/report_figures.pdf),
[Word tiếng Việt](report/report_figures_vi.docx) và [hướng dẫn đầy đủ](report/README.md).
Flow gốc vẫn là 10 file dưới đây. Các hình `report_sources/` chỉ là phép chiếu
để trình bày, không thay flow chuẩn hoặc tuyên bố đã kiểm mọi nhánh.
ERD 57 bảng/105 FK được sinh từ ORM, có full SVG và plate nhỏ đọc trên A4.

Bộ trình bày hiện có **28 hình tiếng Việt** cho cả 10 miền, tách thêm Edit,
Critic, recovery / approval, index / Graph và luyện tập / media. Xem
[đối chiếu hình với source](report/coverage.md) trước khi gọi một hình là đầy đủ.
Tên code/bảng/cột giữ nguyên; mười flow tham chiếu dưới đây vẫn giữ ngôn ngữ gốc.
Thêm [ảnh ERD toàn bộ](report/posters/erd_all_tables.png) và
[rà soát loại sơ đồ](report/DIAGRAM_TYPES.md), gồm use case, deployment, sequence,
state và class lõi Agent ngoài các flow / component / ERD đã có.
[ERD mục tiêu telemetry](targets/README.md) nằm riêng trong targets, có nhãn
chưa triển khai; không thay schema / số bảng hiện hành.

Contract hiện hành 02/11: P0/P1 v6, P2 v6/P3 v14, Critic v9,
cache v12-unified-chat; Study prompt v13, source review v8, storyboard v14 theo
batch tối đa năm shot/5000 token. Chat chỉ còn một luồng kết hợp, không còn hai
chế độ nguồn riêng. Các ghi chú có ngày phía dưới là lịch sử, không phải policy
đang phục vụ. PNG ở cùng thư mục với PUML;
`docs/diagram/` cũ chỉ là chỉ dẫn export đã được lưu vào history, không phải một
bộ ảnh/sơ đồ phải duy trì thêm. Xem [ma trận tài liệu](../DOCUMENTATION_STATUS.md).

Cập nhật 28/10: storyboard v11 dùng label_ids từ các cụm nguồn do server chuẩn bị,
không cho model viết lại nhãn. LightRAG/token estimate dùng tokenizer offline
kiểm SHA-256 để không tải HTTP đồng bộ trên event loop.

Cập nhật 26/10: Flow 04 dùng identity nguồn riêng với custom chunks và provenance
graph; Flow 07 thêm ToolRegistry schema/cache scope/khóa local và ranker v11 đồng
bộ confidence tổng với Critic; Flow 09 chỉ hiện kết quả quiz khi lưu thành công,
retry giữ idempotency key và làm lại tạo key mới. Lượt v5 chuyển API quiz sang
chấm theo answers bằng khóa DB, lưu answer vector/version và chặn summary-only.
Hai nơi làm quiz đều gửi answers, dùng điểm server và khóa điều khiển lúc lưu.
Đây là chấm tự luyện, không phải thi có giám sát; không đổi attempt lịch sử.

Cập nhật 25/10: Flow 02 bổ sung refresh theo thế hệ token và giải mã avatar;
Flow 09 bổ sung quyền namespace object Study ở cả metadata cũ;
Flow 10 không hiển thị KPI/đánh giá giả từ dữ liệu tải lỗi. Ba file PUML đã
kiểm cú pháp và render lại PNG bằng PlantUML cục bộ. Kết quả nghiệm thu xem
[chiến dịch hiện hành](../reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md),
không suy rằng toàn bộ flow đạt chỉ vì sơ đồ render được.

Đây là bộ sơ đồ source-of-truth ở mức flow. Mỗi miền chỉ có một file chi tiết.
Bộ report là phép chiếu có ghi rõ giới hạn và dẫn ngược về flow, không phải một
runtime specification hoặc target diagram thứ hai.

Đối chiếu source gần nhất: 19/10/2026 cho Flow 02/03 (CloudCode grant trực tiếp và Google ID đã xác minh, gỡ liên kết/thu hồi chia sẻ, chặn relink stale và mặc định riêng từng user; giữ các contract probe key/catalog, fallback và SSE). Các flow khác giữ mốc đối chiếu riêng khi contract không đổi. Kết quả test và gate còn mở nằm tại [báo cáo trạng thái](../reports/history/CURRENT_PRODUCT_STATUS_2026_10_04.md) và [báo cáo sửa ngày 19/10](../reports/history/FULL_FLOW_FIX_REPORT_2026_10_19.md).

## Thứ tự đọc

Ngày 24/10 cập nhật Flow 02 (lease gửi SMTP, proof OTP có hash và consume nguyên
tử) và Flow 04 (category membership/write scope). Xem
[lượt sửa an toàn](../reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md);
các sơ đồ không phải chứng nhận toàn bộ gate sản phẩm đã đạt.

Lượt identity/workspace tiếp theo cập nhật Flow 02: Redis rate-limit theo
action/IP, allowlist proxy mặc định rỗng, claim JWT sai kiểu, submit guard,
cảnh báo logout qua event và conflict/404 khi quản lý membership. PNG Flow 02
đã render lại. Xem [lượt 3](../reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND3_2026_10_24.md)
để phân biệt kiểm API/browser/DB với những gate chưa đạt.

Ngày 20/10 cập nhật Flow 06 (RAG-only follow-up chỉ nhận lịch sử JSON giới hạn để
giải tham chiếu), Flow 09 (review podcast theo phân đoạn, chốt OCR ảnh và pacing
audio đo thực), Flow 10 (memory stats dùng user.id thật). Bằng chứng và giới hạn ở
[kiểm tra nghiệm thu 20/10](../reports/history/PRODUCT_ACCEPTANCE_RECHECK_2026_10_20.md).

Ngày 21/10 cập nhật Flow 09: batch visual plan theo revision, image policy v2,
giới hạn segment theo audio đo được, chốt duration/sync sau concat và version cache MP4.
Kết quả kiểm nằm ở [sửa video 21/10](../reports/history/LESSON_VIDEO_FIX_2026_10_21.md).
Flow 09 còn ghi storyboard v2 (description/composition/purpose), art direction v1,
ngân sách theo số shot và cache phong cách; xem [ảnh minh họa mới](../reports/history/LESSON_VISUAL_DIRECTION_2026_10_21.md)
để phân biệt ba ảnh live với kiểm MP4 đầy đủ.
Sau khi chốt mẫu explainer, Flow 09 chuyển sang storyboard v8 và renderer chữ
Unicode sau OCR; ảnh 3D trong báo cáo trước là snapshot lịch sử, không phải style
hiện tại. Xem [khung hình explainer](../reports/history/LESSON_EXPLAINER_FRAMES_2026_10_21.md).
Ngày 23/10 bổ sung headline/takeaway IDs và ánh xạ label quote ngắn về nguồn, cùng no-store khi
tải ảnh sau regeneration. Các kết quả test/live được tách theo revision.

| # | File | Nội dung sở hữu | Source chính |
|---|---|---|---|
| 01 | `01_system_architecture_full.puml` | Thành phần, storage, queue và ranh giới runtime | `frontend/src`, `server/app`, compose |
| 02 | `02_identity_workspace_admin_full_flow.puml` | Auth, token, account, workspace, member và admin | auth/workspace/admin API + UI |
| 03 | `03_ai_model_management_full_flow.puml` | Model catalog, API key, CloudCode, quota và Auto rotation | AIConfig + provider services |
| 04 | `04_knowledge_ingestion_full_flow.puml` | File/URL/text, OCR/ASR, normalize, chunk, index, graph publication và document lifecycle | documents API/services + document workers |
| 05 | `05_retrieval_rag_full_flow.puml` | Progressive Search, vector/PostgreSQL FTS/graph/native visual/table, RRF, fallback, rerank và citation | search/retrieval/RAG services |
| 06 | `06_chat_full_flow.puml` | Chat kết hợp thống nhất, image, tool, Edit, SSE, quality, persistence và background work | chat API + ChatPipeline |
| 07 | `07_agent_full_flow.puml` | P0-P3, four-Agent DAG, tools, verification, finalizer, recovery và 1:1 source map | agentic + agents + agent_runs |
| 08 | `08_memory_full_flow.puml` | Recall, pending approval, notebook, graph evidence, stats và invalidation | memori API/services/tasks/UI |
| 09 | `09_study_tasks_full_flow.puml` | Durable Study run, 16 tác vụ, Học ngay, progress và export | Transformations + study services/workers |
| 10 | `10_operations_analytics_full_flow.puml` | Analytics, feedback, notification, health và utility operations | analytics/feedback/notification/health APIs |

## Ranh giới Agent

| Thành phần | Quyền quyết định | Không sở hữu |
|---|---|---|
| CoordinatorAgent | Typed topology, draft và bounded re-plan | DB/tool trực tiếp |
| MultimodalEvidenceAgent | Chọn semantic/lexical/relational tool; neutral query vẫn khám phá text/image/table rồi hợp nhất Evidence | OCR/ASR trực tiếp, final answer |
| LearningDecisionAgent | Đọc learner profile qua tool và xếp hạng hành động | Tự tạo artifact hoặc ghi kế hoạch |
| CriticVerificationAgent | Verify claim/citation/decision và accept/revise/retrieve/refuse | Publish response |

OCR, ASR, retrieval, reranking, graph, TTS và artifact generation là Tool/Service,
không phải Agent. P3 là bounded typed DAG qua registry, validator và scheduler.

## Quy ước chính xác

- `Current` chỉ mô tả code đang tồn tại; target nghiên cứu nằm trong protocol/report.
- Không lưu hoặc hiển thị chain-of-thought; chỉ lưu action summary, evidence,
  verification, timing, error và provenance.
- Chat sở hữu auth, mode policy, Edit transaction và SSE; Agent chỉ sở hữu nhánh
  reasoning phức tạp rồi trả kết quả cho finalizer.
- Search và Analytics kiểm tra membership ở backend trước cache/query.
- P3 recovery chỉ resume non-edit run; Edit fail closed.
- Human approval stage một Study Job idempotent cho action được hỗ trợ; reject không có side effect.

## Kiểm tra

PNG là preview toàn flow với `scale max 3800*3800`, tránh giới hạn mặc định
4096 px cắt mất phần bên phải/cuối sơ đồ dài. Với Chat/Study nhiều bước, chữ
preview sẽ nhỏ; mở PUML hoặc render SVG để đọc chi tiết, không xóa bớt bước để
làm ảnh ngắn. Lệnh render dùng jar PlantUML 1.2024.3 của extension
`jebbs.plantuml-2.18.1`; version extension không phải version PlantUML.

1. Đối chiếu endpoint/class/method với source.
2. Mọi đường thành công phải có persistence/finalization rõ ràng.
3. Mọi đường lỗi phải có cleanup, rollback hoặc recovery policy.
4. Render toàn bộ `*.puml` bằng PlantUML trước khi commit.
