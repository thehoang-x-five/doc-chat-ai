# Tổng hợp phát hiện từ ERD đến báo cáo và hướng xử lý

Ngày tổng hợp: 28/10/2026. Phạm vi: ERD hiện hành/mục tiêu, các lượt rà báo cáo
V2–V5, đối chiếu mười PUML và những receipt sản phẩm liên quan. Đây là sổ rà
soát kỹ thuật, không phải kết quả nghiên cứu hoặc xác nhận nghiệm thu mới.
Không chạy thêm AI, tải, migration hay thử khai thác bảo mật trong lượt này.

**Cập nhật mở rộng: 31/10/2026.** Giữ toàn bộ phạm vi đề tài theo yêu cầu:
AI đa tác tử tự chủ, phân tích học liệu đa phương thức và hỗ trợ ra quyết định
học tập cá nhân. Không bỏ tính năng hoặc đổi tên để né các phần chưa đạt.
Các mục 1–6 là sổ phát hiện theo mốc 28/10, được giữ để truy nguyên. Trạng thái
mới hơn ở mục 7 thay thế kết luận hiện hành tương ứng; mục 8–12 là định danh
đề tài, kiến trúc mục tiêu và kế hoạch triển khai, **không phải chức năng vừa được cài đặt**.

Tra cứu nhanh: [trạng thái mới](#7-cập-nhật-trạng-thái-ngày-31102026),
[tên và mô tả ELIT](#8-tên-đề-tài-và-mô-tả-dùng-cập-nhật-elit),
[kiến trúc nâng cấp](#9-kiến-trúc-mục-tiêu-giữ-đầy-đủ-phạm-vi),
[kế hoạch thực hiện](#11-các-gói-triển-khai-và-thứ-tự-thực-hiện).

## 1. Cách đọc trạng thái

- **Còn thiếu:** source hoặc tích hợp chưa có; không đồng nghĩa đang gây crash.
- **Còn lỗi live:** receipt thực tế ghi thất bại, chưa có lượt tương đương đạt.
- **Đã sửa, cần E2E:** mã đã sửa và có hồi quy, nhưng chưa đủ bằng chứng live toàn flow.
- **Đã sửa tài liệu:** nội dung/định dạng đã chỉnh ở bản ghi rõ; không phải sửa sản phẩm.
- **Chưa kiểm chứng:** chưa có phép đo hoặc đánh giá đủ phạm vi; không khẳng định lỗi.
- **Lịch sử đã sửa:** không đưa lại thành lỗi hiện hành nếu chưa tái hiện mới.

Ưu tiên: P0 bảo mật/toàn vẹn; P1 chức năng và dữ liệu vận hành; P2 chất lượng
nghiên cứu, hiệu năng và tài liệu. Đây là mức ưu tiên công việc, không phải biến thể Agent P0/P1/P2.

## 2. Các phần chưa hoàn thiện phát hiện qua ERD

Nguồn: [ERD hiện hành](../../ERD_DIAGRAM.md), [thiết kế mục tiêu](../../uml/targets/README.md),
[ORM](../../../server/app/db/models.py), [Feedback API](../../../server/app/api/v1/feedback.py),
[FeedbackCollector](../../../server/app/services/quality/feedback_collector.py).

| Mã | Phát hiện và trạng thái | Hướng xử lý đề xuất | Điều kiện chốt |
|---|---|---|---|
| E01 | `pattern_feedback` có schema nhưng FeedbackCollector mặc định lưu RAM; dữ liệu mất khi restart và không chia sẻ giữa worker. Còn thiếu tích hợp persistence. | Viết repository PostgreSQL và nối vào API; giữ tác giả, workspace, message, trace; khóa chống lặp và kiểm payload khi dùng lại key. | Restart/multi-worker vẫn đọc đúng feedback; tenant ACL và retry đạt. |
| E02 | `pattern_metrics` có schema nhưng monitor còn dữ liệu trong RAM. Chưa có nguồn aggregate bền vững từ các lượt chạy đã kết thúc. | Ghi trace/step chuẩn rồi aggregate theo workspace/pattern/query/time-window; không cộng lại khi retry. | Kiểm cửa sổ thời gian, replay, số liệu giữa worker và đối chiếu với trace. |
| E03 | `routing_adjustments` chưa có caller DB thực thi quy trình điều chỉnh. Có bảng không có nghĩa router đang tự học. | Chỉ tạo đề xuất từ metric đủ mẫu; cần người duyệt, version cấu hình, shadow/canary và rollback. | Không thay router từ dữ liệu thiếu provenance; ACL, audit và rollback đạt. |
| E04 | `meta_pattern_usage` chưa được nối đọc/ghi runtime. Chưa có lịch sử bền vững từng tổ hợp pattern và bước con. | Lưu usage và các step có sequence/operation identity ổn định, cùng execution/workspace. | Cancel/retry/Edit không tạo bước trùng hoặc gắn usage của run khác. |
| E05 | Bốn bảng trên chưa có FK nghiệp vụ; đứng riêng là biểu diễn đúng ORM, không phải quên vẽ đường. | Triển khai delta có chủ đích; không thêm đường nối giả vào ERD hiện hành. | ORM, migration và DB thật cùng khớp; ERD lấy lại từ metadata sau triển khai. |
| E06 | Feedback API dùng message UUID làm `trace_id`, conversation UUID làm trường query và `pattern_used=unknown`. Không đủ để học pattern đáng tin. | Server resolve message → execution → pattern thực đã chạy; giữ legacy riêng nếu không xác minh được. | Không cast message ID thành AgentRun ID; không tin pattern/workspace client tự khai. |
| E07 | Thiếu lớp liên kết telemetry chuẩn cho request, pattern và bước thực thi trong thiết kế này. | Có thể thêm `rag_pattern_catalog`, `rag_execution_traces`, `rag_pattern_execution_steps` như bản TARGET; không bắt buộc triển khai toàn bộ ngay. | Theo delta đề xuất là 60 bảng/127 FK; hiện hành vẫn 57/105, chưa được tuyên bố đã triển khai. |
| E08 | FK đơn tới một ID chưa đủ chứng minh cùng workspace, tác giả và nguồn hợp lệ. | FK ghép tenant/execution, unique theo scope; API kiểm membership và quan hệ message/conversation/run. | Test chéo workspace, xóa/ẩn danh, retention và idempotency conflict. |
| E09 | JSON/ARRAY chứa ID không tự tạo FK SQL; ERD mục tiêu không phải migration. | Giữ quan hệ JSON ở mức hợp đồng; chỉ chuẩn hóa thành bảng nếu cần truy vấn/ràng buộc thật. Migration theo expand/backfill/validate, shadow-write rồi chuyển đọc. | Không làm mất dữ liệu; kiểm backfill/orphan, downgrade/rollback và constraint trên DB cô lập. |

**Đề xuất triển khai thực tế:** làm E01/E02/E06 trước; E03 chỉ bật sau khi có
dữ liệu đáng tin. Chưa cần xây cơ chế tự học hoặc thêm đủ ba bảng chỉ để ERD
trông nối liền. Đây là telemetry/router **RAG pattern**, không phải Auto chọn model CloudCode/BYOK.

## 3. Lỗi sản phẩm và giới hạn kỹ thuật có bằng chứng

Nguồn: [Study follow-up](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md),
[campaign](../acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md),
[ledger chi tiết](../../../server/evaluation/results/final_verification_campaign/20261025_three_batches/case_ledger.json),
[ghi chú báo cáo](GHI_CHU_RA_SOAT.md).

| Mã | Phát hiện và trạng thái đến lượt đọc 28/10 | Đề xuất và điều kiện chốt |
|---|---|---|
| P01 | Video mới/retry vẫn ERROR. Lỗi từng nằm ở storyboard, nhãn nguồn, OCR ảnh, dịch sai số và lời dẫn không được nguồn hỗ trợ. Không phải tất cả là hết quota. | Chia trace theo dịch → source review → storyboard → ảnh → OCR → composition → TTS → MP4; sửa đúng tầng. Chốt bằng một generation công khai đủ ảnh, export/tải/decode MP4, A/V, thời lượng và review nội dung. |
| P02 | Storyboard từng thiếu ID/coverage; mô tả có thể yêu cầu vẽ chữ/công thức trái raw-art policy. Đã sửa đến v11, có hồi quy; chưa đủ live video đạt. | Giữ nhãn nguồn server-owned, correction có giới hạn và kiểm từng trường/shot. Không hạ OCR gate hoặc lấy planner diagnostic thay video hoàn chỉnh. |
| P03 | Dịch nguồn từng đổi số; fallback đưa OCR trục số và câu đệm vào lời dẫn. Đã sửa marker số và lọc narrative-prose; hồi quy/diagnostic có, E2E còn thiếu. | Sửa đúng đoạn sai, bảo toàn số/đơn vị và nguồn; lọc lời dẫn không xóa chunk gốc. Nếu nguồn không đủ thì trả lý do, không thêm câu để đủ phút/từ. |
| P04 | `TASK-OUTLINE-01`: đề cương sinh cũ chỉ ba chủ đề dù prompt yêu cầu 5–10. Bộ kiểm số lượng đã sửa; ledger vẫn FAIL vì chưa có generation thay thế được xác minh. | Kiểm số mục và nội dung nguồn trước publish; tạo lại qua durable workflow rồi review số lượng, coverage và xuất xứ. Tiến độ tick/reload đạt không chứng minh nội dung đạt. |
| P05 | Dependency scan trong receipt còn 72 advisory records ở năm package. `SEC-12` và `GATE-E` vẫn FAIL. Đây không đồng nghĩa 72 lỗi đều khai thác được. | Triage advisory theo version, khả năng tiếp cận và mức ảnh hưởng; nâng trong image tương thích, hồi quy OCR/embedding/TTS/DB và scan đúng immutable release. Không gọi image audit clean trước đó. |
| P06 | Một số OAuth legacy `/api/v1/oauth/*` và RAG compatibility `/api/rag/*` vẫn được mount/kiểm kê với giới hạn triển khai/bảo vệ. Chưa phải bằng chứng mới về lỗ hổng cụ thể. | Lập ma trận route/caller/auth; bỏ route không dùng hoặc đưa về cùng auth/scope/service chính; test hợp đồng trước khi retire. `/process` cũ đã bị xóa, không tính lại là lỗi còn mở. |
| P07 | Memori có ngoại lệ ADMIN còn membership được truy cập entity/fact khác; mô tả owner-only tuyệt đối không đúng policy hiện tại. | Chốt policy quyền riêng tư với nhóm: giữ ngoại lệ thì giới hạn, audit và kiểm riêng; bỏ thì sửa API/tests/docs đồng bộ. Không suy shared workspace cho phép mọi thành viên đọc memory. |
| P08 | Recovery có lease/checkpoint cho non-edit P3 nhưng lần chạy đầu còn trong request; không phải mid-token resume. | Fault-injection tại từng checkpoint/commit, worker chết và duplicate delivery; kiểm không trùng tool, charge hoặc finalization. Chỉ chuyển toàn workflow ra worker khi có nhu cầu độ bền/tải rõ ràng. |
| P09 | Auto tại mốc rà dùng task-fit cấu hình và số đo vận hành; chưa có chứng minh chất lượng tối ưu toàn cục/xuyên provider. | Thu TTFT/end-to-end/error/cost thật có provenance, tách unknown khỏi 0; đánh giá router trên câu hỏi cố định và feedback có kiểm chứng. Không biến heuristic thành điểm benchmark chất lượng. |
| P10 | Chưa xác nhận P95, concurrency, soak, backup/restore và fault/capacity đầy đủ. Unit pass/health pass không thay các phép đo này. | Định nghĩa workload và SLO; đo cold/warm, concurrent 1/2/4, failure injection và restore thật trong môi trường cô lập; giữ raw receipt và source/image hashes. |

Các sửa Study ngày 28/10 có hồi quy tập trung rộng **453/453 PASS** theo
receipt đã lưu; con số đó không thay generation/export thật hoặc 453 tiêu chí nghiệm thu.

### Những lỗi lịch sử không được gọi lại là đang tồn tại

Theo [audit Agent runtime](../../AGENTIC_RUNTIME_AUDIT.md) và Study follow-up:

- Run-level recovery lease/CAS, duplicate delivery và ownership token đã có bản sửa.
- Agent terminal publication, FAILED/ERROR khi Edit, staging và atomic finalization đã có bản sửa.
- Send/Edit dùng chung conversation lock; Study run của Edit có dispatch bền vững sau commit.
- Graph publication có staging/fence và ánh xạ canonical; cache memory có scope người dùng.
- Legacy `/process` bị xóa; index fail-closed khi embedding cardinality không khớp.
- Bypass object namespace của Study đã sửa ở tạo/đọc/xóa, gồm metadata legacy.
- Notebook artifact/quiz/deck lưu note/marker và progress đã được sửa race bằng lock/refresh.
- LaTeX ở bullet đề cương đã được sửa bằng Markdown/KaTeX, có kiểm browser.

Các mục này vẫn nên nằm trong regression/fault test. Không thể gọi chúng là
lỗi hiện hành chỉ từ phát hiện cũ; cũng không dùng một lượt test để bảo đảm vĩnh viễn.
Schema drift cũ trong phần lịch sử audit đã có checkpoint sau ghi no-drift;
chưa chạy `alembic check` DB triển khai trong lượt tổng hợp này.

## 4. Chất lượng nghiên cứu và khả năng chưa được kiểm chứng

Nguồn: báo cáo [bản thảo V5](BAO_CAO_GIUA_KY_THEDOCAI.md), mục 1.4, 4.3 và 6–7.

| Mã | Phát hiện | Đề xuất |
|---|---|---|
| R01 | Fusion native cố định Recall@5 65,17%, thấp hơn text fusion 68,89% trên 140 câu dev candidate-scoped. | Chọn kênh/trọng số theo query và độ sẵn sàng modality trên train/dev; khóa cấu hình trước test mới; so cùng corpus/budget và phân nhóm modality. |
| R02 | Critic 30 response có precision 35,71%, FP 9/24 mẫu âm, F1 50%. | Phân taxonomy claim/absence/citation/context mismatch; chấm độc lập và đo false refusal; sửa prompt/calibration trên dev, không tune cùng test rồi báo cải thiện mới. |
| R03 | Evidence Agent nhánh semantic mặc định chỉ vector/lexical; không tự bật ảnh/bảng cho mọi câu trung tính. | Nếu cần tăng recall, thử discovery native có giới hạn khi kho có asset, hợp nhất/giới hạn score và tách rerank phù hợp modality. Ablation trước khi bật mặc định; không luôn gọi mọi kênh làm tăng nhiễu. |
| R04 | MultiModalQA mới đo retrieval candidate-scoped, chưa full-corpus QA gồm graph/cross-encoder. | Chốt corpus/index snapshot, scorer chính thức và E2E từ query tới answer/locator; báo cả retrieval lẫn factual/citation support. |
| R05 | So tám cấu hình chỉ ba câu, citation F1 dựa locator và token F1 không đo entailment. | Mở tập câu độc lập, cùng model/budget; đo chất lượng claim, citation entailment, refusal, token, latency và CI theo đơn vị nguồn phù hợp. |
| R06 | 32 tình huống learner là AI-authored development constraints; chưa phải gold action chuyên gia hoặc learning gain. | Hai lớp đánh giá riêng: expert relevance/safety/usefulness và nghiên cứu người học có consent/pre-post/comparator khi đủ điều kiện. |
| R07 | Ước lượng Beta tốt hơn mean cũ nhưng chưa vượt skill prior/logistic trong phép đo hiện có. | Đánh giá calibration theo domain/skill/time; không thay rule production chỉ dựa một tập khác miền. |
| R08 | Chưa tái lập đầy đủ năm phương pháp gốc và ablation; cấu hình nội bộ không đồng nghĩa reproduction paper. | Khóa protocol, code/checkpoint/license/split; tách adaptation, reproduction và model/budget confound. |
| R09 | Audio qua ASR/transcript; waveform/video liên tục chưa có embedding, video upload mới bị chặn. | Giữ đúng phạm vi đề tài đã hiện thực. Chỉ thêm native audio/video nếu câu hỏi nghiên cứu thực sự cần, kèm dataset/compute/evaluation riêng. |
| R10 | Đánh giá human/expert, consent và real OAuth cancel/error còn BLOCKED riêng. | Người có quyền tham gia thật hoặc thống nhất thu hẹp claim với giảng viên; không dùng AI/double để đóng gate người thật. |

## 5. Phát hiện về sơ đồ và báo cáo

| Mã | Phát hiện | Trạng thái và đề xuất |
|---|---|---|
| D01 | Sơ đồ 01 trộn thứ tự Intent/Guardrails cũ, FunctionRegistry không dùng, thiếu MinIO/Neo4j và nhóm pattern không đúng đường mặc định. | Các chuỗi sai này vẫn thấy khi đọc 28/10; chỉnh theo default ChatPipeline, tách legacy, không chỉ sửa hình cho đẹp. |
| D02 | Sơ đồ 05 vẽ chung Chat/Agent/Study, vector/FTS song song, top-20→5 cố định và exactly one generation. | Cần tách caller, DB-session concurrency, pool theo request và primary generation với corrective revision. |
| D03 | Legend 06 còn top-20→5 và corrective re-retrieve dù source dùng revision cùng evidence. | Sửa legend từ cùng hợp đồng với phần thân; test literal không thay semantic review. |
| D04 | Sơ đồ 07 bootstrap còn bốn retrieval tool/v1, phía dưới dùng các biến thể v2. | Đọc danh sách registry thực, sửa số/version và thứ tự input gate/router. |
| D05 | Sơ đồ 08 dễ diễn giải ownership tuyệt đối dù API có ngoại lệ ADMIN. | Vẽ rõ membership, owner và ngoại lệ quản trị; thống nhất policy trước khi sửa hành vi. |
| D06 | Sơ đồ 09 từng mâu thuẫn fallback model thủ công; đã có cập nhật media ngày 28/10 nhưng không chứng minh toàn sơ đồ đã đúng. | Rà lại partition chọn model với `_call_llm`; explicit image, manual Chat và Study text có policy khác nhau. |
| D07 | Hình canonical quá lớn/dài, ép A4 khiến chữ nhỏ; ERD full không thể đọc đủ mọi cột trên một trang. | Giữ full SVG/poster để tra cứu; báo cáo dùng overview + flow từng miền + dictionary đủ cột/FK. Không mất nội dung, không vẽ thêm FK giả. |
| D08 | Báo cáo cũ có lời hướng dẫn, phụ lục thay nội dung chính, giải thích ERD/memory/RAG còn mỏng và ít ảnh UI. | Đã chỉnh ở V2–V4: đưa UC/API/schema vào chương, thêm cơ chế, metric, UI có scope. Còn cần nhóm kiểm theo rubric giảng viên. |
| D09 | Báo cáo từng nói quá neutral native discovery, dùng storyboard v9 và chưa nêu ngoại lệ Study fallback. | Đã sửa ở V5 ngày 27/10; hình retrieval riêng phản ánh đúng source thời điểm đó. |
| D10 | Input/ảnh đổi sau khi xuất làm checksum drift; V5 28/28 chỉ là snapshot bàn giao 27/10. | Lượt đọc 28/10 có chín input V5 thay đổi, storyboard source đã v11 trong khi V5 còn v10. Cần xuất bản kế tiếp từ snapshot ổn định, giữ V5/historical manifest, không chỉnh hash để che drift. |
| D11 | Bộ Word API/UC độc lập còn manifest drift ở lượt rà trước; gate docs thiếu PDF mẫu lịch sử. | Tái sinh API/UC theo source khi đóng băng. Khôi phục PDF gốc nếu có hoặc lập quyết định lưu trữ có giải trình; không tạo PDF giả để khớp hash. Chưa chạy lại hai gate này trong lượt tổng hợp. |
| D12 | Định dạng đã qua kiểm nhưng thiếu một số screenshot chuyên biệt; tên/phân công/ngày ký cần nhóm xác nhận. | Chụp thật viewer PDF/bảng, admin/OTP/approval nếu cần minh họa; không dựng kết quả. Xác nhận ngày ký 21/11 trong phần đầu, danh tính và rubric trước nộp. |

### Drift trạng thái nghiệm thu vừa thấy khi tổng hợp

Ledger đọc trong lượt này ghi **106 PASS, 4 FAIL, 7 BLOCKED, 527 NOT_RUN** trên
644 mã. Bốn FAIL là `TASK-VIDEO-01`, `TASK-OUTLINE-01`, `SEC-12`, `GATE-E`.
Đầu campaign Markdown vẫn ghi **106 PASS, 3 FAIL, 7 BLOCKED, 528 NOT_RUN**:
chưa phản ánh FAIL mới của đề cương. Dùng ledger chi tiết cho kết luận tạm
thời và sinh lại summary từ cùng snapshot, không tích PASS để làm khớp số.
NOT_RUN ở đây còn bao gồm nhiều mã có evidence partial, không đồng nghĩa mọi
mã đó chưa từng được kiểm. Không sửa ledger/campaign trong lượt chỉ tổng hợp.

Chín input V5 đang khác manifest: AGENTS.md, AUTO_MODEL_ROUTER_ARCHITECTURE.md,
campaign, verification plan, Study follow-up, report_14_media.png,
report_14_media.puml, study_transformation_service.py, study_visual_service.py.
Đây là drift sau xuất do source/tài liệu tiếp tục thay đổi, không phải bằng
chứng file V5 tự hỏng; không còn dùng 28/28 ngày 27/10 như kết quả kiểm hiện hành.

## 6. Thứ tự thực hiện đề xuất

1. **P0:** xử lý dependency theo risk/compatibility và rà route legacy thực sự
   được mount; giữ nguyên các gate quyền, atomicity, nguồn và OCR.
2. **P1:** chốt hai flow đang FAIL là video và đề cương bằng generation/export
   thật, không chỉ diagnostic hoặc unit. Đồng bộ ledger/campaign từ một nguồn.
3. **P1:** triển khai feedback/trace PostgreSQL tối thiểu, rồi metric durable;
   kiểm restart, multi-worker, Edit/cancel/retry/tenant trước khi bật đọc DB.
4. **P2:** sửa mười PUML hiện hành và đóng băng source; xuất lại báo cáo/API/UC,
   kiểm link/hash/Word/PDF. Tách lịch sử, current và target xuyên suốt.
5. **P2 nghiên cứu:** mở thí nghiệm retrieval/Critic/learner theo protocol đã
   khóa, thêm ablation và reviewer độc lập; không điều chỉnh trên test đã báo.
6. **P2 vận hành:** đo P95, fault/soak, backup/restore trên workload xác định.
   Chỉ sau dữ liệu đủ sạch mới cân nhắc adjustment tự động hoặc worker-first DAG.

Không cần viết lại toàn hệ thống. Phạm vi có thể chia thành các thay đổi độc
lập; mỗi thay đổi cần receipt trước/sau và điều kiện chốt riêng. Việc hoàn
thiện ERD, tài liệu, phần mềm và chứng minh nghiên cứu là bốn đầu việc khác nhau.

## 7. Cập nhật trạng thái ngày 31/10/2026

Đối chiếu lại source và các receipt được dẫn trong campaign/Study follow-up.
Không chạy inference, sửa job, đổi ledger, triển khai image hoặc migration trong
lượt cập nhật kế hoạch này. Những số kiểm thử bên dưới là kết quả đã lưu, không
phải kiểm thử vừa chạy để chứng nhận kế hoạch.

| Hạng mục | Kết luận cập nhật | Còn phải làm |
|---|---|---|
| Ledger/campaign | Sau nhóm Study/approval/index ngày 01/11: 210 PASS, 3 FAIL, 7 BLOCKED, 424 NOT_RUN trên 644 mã; có 207 mã NOT_RUN có evidence một phần. Lệch summary ghi ngày 28/10 đã được xử lý. | Duy trì một nguồn sinh summary; không gọi mọi NOT_RUN là chưa từng kiểm. |
| P04 / `TASK-OUTLINE-01` | Đã có retry sinh thật DONE, API đọc lại và browser desktop/mobile 18/18; mục nội dung đề cương đã PASS. `TASK-OUTLINE-03` cũng đã PASS sau kiểm trình bày. | Giữ các output FAIL cũ; duy trì regression số lượng/nguồn/công thức/tiến độ. Không tiếp tục coi lỗi ba chủ đề là chưa sửa. |
| P01 / `TASK-VIDEO-01` | Vẫn FAIL. Public retry v15 còn ERROR, 1/15 ảnh đạt policy v3, đủ 2/2 attempt; chưa có MP4 mới. | Chẩn đoán đúng shot/provider/gate, tạo lượt mới hợp lệ sau sửa; không reset attempt hoặc sửa job cũ thành DONE. |
| P02 / storyboard | Source đã là `lesson-visual-plan:v14`; chặn cả yêu cầu vẽ công thức bằng lời, correction có dữ liệu lỗi theo shot. | E2E planner → ảnh → export; chưa dùng sửa planner để kết luận đã giải quyết model ảnh. |
| P03 / lời dẫn và dịch | Đã thêm correction chung cho số/ngôn ngữ/độ dài, narrative-prose:v2, complete-sentences:v1 và sentence-boundaries:v1. | Kiểm lại nguồn và nội dung toàn bài qua flow thật; heuristic câu/ngoại hình không chứng minh ngữ nghĩa. |
| Ảnh native edit | Policy `lesson-image-text:v3` có `lesson-reference-fidelity:v1`; kiểm chênh lệch RGB và hash bố cục để chặn sửa ảnh làm mất nội dung lớn. | Review ngữ nghĩa hình và công thức; các proxy bảo thủ không thay expert review. |
| MP4 cache | `lesson-mp4:v3`; cache v2 không được báo ready, download 409 nhưng giữ object/receipt. `MEDIA-11` đã PASS riêng. | Xuất MP4 mới từ toàn bộ asset đạt policy; không lấy cache invalidation đạt để tích video generation. |
| Backend | Snapshot v21 có 1.809 PASS, 2 skip trước sửa planner v14; sau sửa hẹp có 257 test media contract đạt, ba ca encode chậm bị deselect. | Không gọi 1.809 là full suite sau mọi sửa mới; chạy lại suite cần thiết trên snapshot phát hành kế tiếp. |
| P05 / bảo mật và vận hành | `SEC-12`, `GATE-E` vẫn FAIL theo ledger; receipt dependency còn advisory. Health và image hash không thay scan/soak/SLO. | Triage tương thích, scan image phát hành, fault/load/restore thực tế. |
| E01–E07 / telemetry | Đường FeedbackCollector mặc định vẫn InMemoryFeedbackStorage; API feedback chưa resolve execution/pattern chuẩn. Bản ERD 60/127 vẫn là TARGET. | Triển khai DB/trace/aggregate/ACL/migration, không chỉ nối hình ERD. |
| R03 / khám phá modality | `_select_tool()` mặc định vẫn semantic vector/lexical; có route visual/table/multimodal theo ý định. | Bổ sung discovery theo capability/scope và đo retrieval; không suy tính năng từ chuỗi mô tả trong AGENTS.md. |
| D01–D06 / sơ đồ | Các điểm sai tổng quan/RAG/registry/legend đã nêu vẫn thấy ở một số canonical PUML; sơ đồ media đã có cập nhật mới. | Rà semantic theo source từng caller; render đạt không đồng nghĩa toàn bộ nội dung đã đúng. |
| D10 / báo cáo | V5 là snapshot xuất ngày 27/10. Source media và receipt đã tiến tới ngày 31/10; không sửa checksum cũ để gọi V5 là đồng bộ hiện tại. | Xuất bản tiếp theo sau một mốc ổn định, giữ V5 và kết quả nghiên cứu theo đúng phiên bản. |

Ba FAIL hiện hành là `TASK-VIDEO-01`, `SEC-12`, `GATE-E`. Bảy BLOCKED và các
khoảng trống nghiên cứu giữ nguyên phạm vi; không thể đóng bằng sơ đồ, test
double hoặc tự tạo nhãn người chấm. Chi tiết tham chiếu:
[campaign](../acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md),
[Study follow-up](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md),
[ledger](../../../server/evaluation/results/final_verification_campaign/20261025_three_batches/case_ledger.json),
[Evidence Agent](../../../server/app/services/agents/evidence_agent.py),
[FeedbackCollector](../../../server/app/services/quality/feedback_collector.py).

## 8. Tên đề tài và mô tả dùng cập nhật ELIT

### 8.1. Tên đề tài

**TheDocAI: Hệ thống AI đa tác tử tự chủ có kiểm soát cho phân tích học liệu đa
phương thức và hỗ trợ ra quyết định học tập cá nhân dựa trên bằng chứng**

Tên này xác định hệ thống cụ thể và nguyên tắc bằng chứng, giữ đầy đủ ba trụ
cột của hướng đã đăng ký. “Có kiểm soát” xác định quyền, ngân sách và phê duyệt;
không đồng nghĩa bỏ tự chủ. “Hỗ trợ ra quyết định” không tuyên bố hệ thống có
quyền thay người học hoặc đã chứng minh tối ưu mọi hành động.

### 8.2. Mô tả tóm tắt

Đề tài phát triển TheDocAI, một hệ thống trợ lý học tập theo kiến trúc RAG đa
tác tử, hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá
nhân dựa trên bằng chứng. Hệ thống tổ chức học liệu theo không gian học tập,
chuẩn hóa văn bản, hình ảnh và bảng dữ liệu, đồng thời giữ thông tin xuất xứ và
vị trí nguồn để phục vụ truy hồi, đối chiếu và giải thích kết quả. Nguồn âm
thanh được khai thác qua phiên âm có mốc thời gian. Mở rộng xử lý video và bằng
chứng âm thanh/video native thuộc lộ trình nâng cấp, được kiểm chứng theo từng
mức hỗ trợ; không đánh đồng việc nhận tệp với hiểu nội dung đa phương thức.

Kiến trúc gồm bốn vai trò: điều phối, thu thập bằng chứng đa phương thức,
kiểm chứng và quyết định học tập. Các tác tử phối hợp theo mục tiêu, lựa chọn
công cụ, quan sát kết quả và điều chỉnh bước xử lý trong giới hạn quyền truy
cập, thời gian và tài nguyên. Khi thiếu căn cứ, quy trình có thể truy hồi bổ
sung, sửa nội dung, trả lời từng phần hoặc nêu rõ giới hạn. Kế hoạch, lời gọi
công cụ, bằng chứng, quyết định và kết quả kiểm chứng được lưu để truy vết.

Nhánh cá nhân hóa sử dụng kết quả luyện tập, trạng thái kiến thức, mục tiêu
và ràng buộc thời gian để đề xuất nội dung ôn tập, hoạt động luyện tập hoặc kế
hoạch học; cung cấp lý do, mức tin cậy và phương án thay thế. Những hành động
cần xác nhận được thực hiện theo cơ chế phê duyệt của người dùng. Các chức
năng tạo học liệu, luyện tập và ghi nhận tiến độ cung cấp vòng phản hồi cho
hồ sơ người học. Thực nghiệm đánh giá riêng chất lượng bằng chứng, kiểm chứng,
hoàn thành tác vụ, quyết định và chi phí điều phối; kết quả hiện có, mục tiêu
nâng cấp và hiệu quả học tập cần kiểm chứng được phân biệt rõ.

### 8.3. Đóng góp chính

1. Thiết kế và hiện thực kiến trúc AI đa tác tử tự chủ có kiểm soát, phối hợp
   lập kế hoạch, hành động, quan sát, kiểm chứng và điều chỉnh theo bằng chứng;
   kết hợp ngân sách, phê duyệt, trạng thái bền vững và truy vết thực thi.
2. Tích hợp hợp đồng bằng chứng đa phương thức có xuất xứ/định vị, kết hợp
   truy hồi và kiểm chứng để hỗ trợ phân tích nhiều nguồn, trích dẫn và giải
   thích giới hạn của kết quả.
3. Xây dựng cơ chế hỗ trợ quyết định học cá nhân từ quan sát có nguồn, trạng
   thái kiến thức và ràng buộc người học; kết nối đề xuất với hoạt động học
   và phản hồi, không thay đánh giá năng lực bằng lịch sử hội thoại đơn thuần.
4. Xây dựng quy trình thực nghiệm có đối chứng và khảo sát thành phần để đo
   tác động của phối hợp đa tác tử, bằng chứng đa phương thức và policy quyết
   định tới chất lượng, mức hoàn thành và chi phí xử lý.

Các đóng góp là thiết kế/hiện thực/phương pháp đánh giá của đề tài, không phải
tuyên bố đã phát minh mô hình nền hoặc đã chứng minh vượt mọi baseline. Phần
đánh giá người học cần dữ liệu và người tham gia thật. Tên trong mục này là
bản dùng cập nhật thông tin theo yêu cầu của nhóm; không có nghĩa giảng viên
đã phê duyệt hoặc mọi tiêu chí kiến trúc mục tiêu bên dưới đã triển khai.

## 9. Kiến trúc mục tiêu giữ đầy đủ phạm vi

**TARGET / KẾ HOẠCH NÂNG CẤP.** Tái sử dụng runtime P0–P3, ToolRegistry,
PlanValidator, DagScheduler, evidence/provenance, finalizer, learner, Study và
Memori hiện có. Không viết lại toàn hệ thống, không đổi framework chỉ để gắn
nhãn multi-agent, không biến mọi Tool thành Agent hoặc ép mọi request chạy đủ
bốn vai trò. Phân kỳ triển khai không phải loại bỏ yêu cầu.

```text
Người học + mục tiêu + tài liệu + lịch sử học được phép
  -> Xác thực / scope / guardrails / PII / yêu cầu đầu ra
  -> Goal Contract + ngân sách + yêu cầu phê duyệt
  -> Coordinator: chọn kế hoạch typed theo capability
       -> Evidence: text / lexical / graph / ảnh / bảng / temporal
       -> Learning Decision: profile / goal / prerequisite / action ranking
       -> Tools: phân tích nguồn, tính toán, tạo học liệu khi được phép
       -> Draft: tổng hợp nội dung từ bằng chứng và quyết định
       -> Critic: claim / citation / conflict / decision policy / completeness
            -> accept | revise | retrieve_more | replan | partial | refuse
  -> Atomic publication + outbox + approval/dispatch
  -> Chat / Study / Memory / trace / báo cáo trạng thái
  -> Quan sát học thực tế + feedback + telemetry
  -> Đánh giá/calibration có version, không tự sửa policy từ feedback thô
```

`replan/partial` ở sơ đồ là các hành động/trạng thái điều phối mục tiêu, không
phải tuyên bố vừa thay enum VerificationResult trong source. Chuyển bước phải
qua typed contract tương thích; mọi claim cuối sau sửa vẫn cần kiểm chứng.

### 9.1. Hợp đồng mục tiêu và năng lực tự chủ — A01

- Tách yêu cầu thành mục tiêu, đầu ra, ràng buộc nguồn, modality, thời gian,
  learner scope, điều kiện chấp nhận và các điểm thiếu dữ liệu. Không dùng
  nguyên một prompt dài để ngầm quyết định mọi giới hạn.
- Coordinator tạo/chọn DAG trên task và capability được đăng ký, với kết quả
  quan sát làm đầu vào cho bước sau; bổ sung route/plan khi thiếu đầu ra chứ
  không chỉ đổi tên các bước cố định. Planner có thể dùng luật hoặc LLM có
  schema; LLM không được sinh mã tùy ý hoặc vượt quyền tool.
- Mỗi vai trò giữ mục tiêu con, observation, tập hành động, điều kiện dừng và
  version policy. Có thể bỏ qua vai trò không cần cho request; đó là điều phối
  có điều kiện, không phải bỏ kiến trúc bốn tác tử.
- Kiểm được các ca đủ nguồn, thiếu nguồn, mâu thuẫn, learner lỗi riêng, tool
  timeout và yêu cầu không khả thi; phát hiện/replan có giới hạn theo outcome.

### 9.2. Evidence và điều phối modality — A02

- Bổ sung capability discovery trong đúng workspace/document-version: nguồn
  nào có text/ảnh/bảng/temporal, trạng thái ready/degraded và provenance hợp lệ.
- Câu trung tính được phép probe native có giới hạn khi nguồn có asset, không
  chờ duy nhất từ khóa và không luôn tìm mọi kênh. Giữ lexical/source-locator
  rõ ràng, có thời gian/top-k/quota riêng cho discovery.
- Hợp nhất theo identity, score nguồn và modality; không dùng một text
  cross-encoder để quyết định loại hết ảnh chỉ vì không có OCR. Bảo toàn pixel,
  cấu trúc bảng, đơn vị, thời gian và quan hệ khi đóng gói ngữ cảnh.
- Huấn luyện/hiệu chỉnh router và trọng số trên train/dev, so với fusion cố
  định rồi khóa test. Kết quả phải phân nhóm modality và đo nhiễu/latency.

### 9.3. Claim, mâu thuẫn và phần trả lời hợp lệ — A03

- Liên kết từng claim với evidence IDs và locator, phân biệt unsupported,
  insufficient, conflict, recommendation và câu nêu giới hạn. Kiểm ngữ cảnh,
  đơn vị, điều kiện thí nghiệm và thời điểm trước khi gọi hai nguồn mâu thuẫn.
- Phân loại lỗi để chọn retrieve_more, revise hoặc hỏi làm rõ; không gọi lại
  toàn chuỗi nếu chỉ một phần không đạt. Tái dùng verdict chỉ khi hash claim,
  evidence, model/prompt/policy và scope không đổi.
- Giữ phần hợp lệ và giải thích đúng yêu cầu chưa đáp ứng; không trở về câu
  từ chối mẫu cho mọi trường hợp. Refusal không phải lỗi provider; UI không
  hiển thị completed như thành công nội dung rồi sửa lại sau reload.
- Hiệu chỉnh Critic bằng nhãn độc lập; kiểm cả phát hiện lỗi và từ chối nhầm.
  Không hạ gate để làm tỷ lệ hoàn tất tăng hoặc giả định judge luôn đúng.

### 9.4. Learner và quyết định theo ràng buộc — A04

- Giữ quiz server-graded, flashcard self-report, memory/preference và goal
  thành các nguồn khác nhau. Quan sát có source ID, concept, thời gian,
  confidence và cơ chế cập nhật/xóa không tính trùng.
- Bổ sung đánh giá độ phủ concept/prerequisite và calibration; so Beta hiện
  có với phương án phù hợp trên cùng split trước khi thay estimator production.
- Quyết định biểu diễn được action, mục tiêu, duration, dependencies, priority,
  căn cứ, alternatives và điều kiện hoàn thành. So với baseline cùng ràng buộc,
  không chỉ so ranker có luật với baseline không có cùng thông tin.
- Khi đủ quan sát mới cá nhân hóa; nếu thiếu thì đề xuất chẩn đoán cụ thể.
  Thu feedback về thực hiện và kết quả học, không coi việc bấm lưu/hoàn tất là
  bằng chứng tự động tăng mastery hoặc hiệu quả sư phạm.
- Kế hoạch dài hạn và hành động cần đồng ý tiếp tục qua approval versioned;
  learner evaluation và nghiên cứu learning gain là hai giai đoạn khác nhau.

### 9.5. Workflow bền vững và side effect — A05

- Trước hết kiểm fault/cancel/replay trên lease/checkpoint hiện có. Nếu chuyển
  sang worker-first, thêm submit/ack, event cursor/reconnect và cancel contract;
  không chỉ đặt nguyên generator HTTP vào Celery rồi gọi là durable workflow.
- Lưu checkpoint đầu vào/đầu ra bước và ownership token, CAS/fencing cho worker;
  timeout/expiry không cho worker cũ ghi đè kết quả. Persist terminal run,
  message/citation/decision và outbox cùng ranh giới commit phù hợp.
- Tool read-only có cache đúng scope; side effect có operation identity,
  idempotency và trạng thái dispatch. Khi provider không hỗ trợ idempotency,
  đánh dấu kết quả gọi chưa rõ và reconcile; không hứa exactly-once quota/charge.
- Send/Edit dùng chung lock/version; side effect của Edit chỉ dispatch sau
  branch commit. Resume non-edit không được khôi phục nhánh Edit đã hủy.

### 9.6. Telemetry, ERD và vòng phản hồi — A06

- Triển khai E01–E09 theo thứ tự catalog/trace/step → feedback → aggregate →
  adjustment. Có thể gộp đợt nhỏ nhưng không bỏ tích hợp runtime của bốn bảng.
- Tách RAG-pattern selection, execution complexity và Auto-model routing;
  dùng chung correlation/usage nhưng khác policy, mục tiêu và bảng đánh giá.
- Metric có sample count, cửa sổ, version, source, error/cancel và cost basis.
  Chi phí unknown không tự bằng 0; không chấm chất lượng model theo quota.
- Adjustment bắt đầu shadow có người duyệt, canary/rollback. Không tự học từ
  like/dislike thiếu provenance hoặc dùng feedback đang đánh giá để sửa gold.
- Dùng migration expand/backfill/validate, FK tenant và retention/delete;
  không thêm quan hệ giả cho JSON hoặc gọi sơ đồ TARGET là DB đang chạy.

### 9.7. Tool/Service, nạp nguồn và media — A07

- Giữ đủ đường nhận nguồn và nhóm tác vụ Study hiện có; test upload → parse →
  canonical → chunk → embedding → capability → query → locator theo nhóm file,
  gồm tệp rỗng, mã hóa, hỏng, trùng, quá lớn và lỗi worker/provider.
- OCR/ASR/embedding/rerank/TTS vẫn là Tool/Service. Không tự động thêm một
  Agent chỉ vì có một parser hoặc một lời gọi model khác.
- Với bảng, tách truy hồi bằng chứng và tính toán. Nếu mở sandbox tính toán,
  phải có allowlisted operation, read-only source, giới hạn CPU/RAM/time/output,
  không network/host filesystem và provenance phép tính; DuckDB/Pandas là lựa
  chọn cần thiết kế/test, không phải sandbox đã tồn tại trong source hiện tại.
- Khôi phục video upload chỉ sau thiết kế admission/codec/ffmpeg/timeouts,
  transcript theo đoạn, keyframe và locator. Waveform/continuous-video encoder
  là gói nghiên cứu nâng cao khi cần; không xóa khỏi roadmap, không ghi đã có.
- Media sinh ra cần gate số liệu/nguồn, lời dẫn trọn câu, shot khớp nội dung,
  ảnh không bịa khoa học, edit không mất thông tin và typography có kiểm soát.
  Thêm tầng kiểm ngữ nghĩa/human review; OCR/RGB/hash không tự chứng minh đúng.
- Chốt video bằng file mới tải/decode được, A/V/duration/current policy và
  review nội dung; không tái dùng MP4 lịch sử, reset attempt hoặc giảm gate.

### 9.8. Model routing, UI và vận hành — A08

- Giữ manual model nghiêm ngặt theo workflow và ngoại lệ Study được công bố;
  Auto lọc capability/access/quota/context trước khi xếp hạng, không fallback
  sau token nội dung đầu. Đo timeout/retry theo hard deadline tổng.
- Dùng latency/TTFT/error/actual usage theo model-account; score Fit là prior
  cấu hình cho tới khi có đánh giá đủ tin. So cả CloudCode/BYOK theo policy
  minh bạch, không đổi source vì chỉ nhìn một tỷ lệ quota.
- UI revalidate sau thay key/account, phân biệt chưa xác minh và verified;
  trace/run/SSE/reload cùng trạng thái, chỉ một response cho nhánh được commit.
- Kiểm ownership, privacy ADMIN Memori, provider data egress và redaction;
  triage dependencies/route legacy rồi regression trên immutable image.
- Đo tải/capacity, retry storm, DB-pool/thread saturation, timeout provider,
  restart, backup/restore và retention; health không thay SLO dài hạn.

## 10. Tập trung nghiên cứu nhưng không cắt phạm vi sản phẩm

Giữ ba trụ cột và toàn bộ chức năng, nhưng phân biệt **đóng góp cần chứng minh**
với **hạ tầng để triển khai/đo**. Auto-model routing, OCR và quản trị vẫn được
hoàn thiện; không phải mọi thành phần đều phải trở thành một đóng góp khoa
học ngang hàng. Không giảm scope bằng đổi tên; giảm nhiễu trong lập luận bằng
mối liên hệ rõ giữa câu hỏi, cơ chế và bằng chứng.

### 10.1. Ba tuyến kiểm chứng liên kết

| Tuyến | Câu hỏi chính | Đối chứng/khảo sát | Đầu ra cần lưu |
|---|---|---|---|
| T-A: tự chủ đa tác tử | Điều phối theo kết quả bằng chứng giúp hoàn thành yêu cầu nhiều bước hơn pipeline/Agent đơn cùng công cụ và ngân sách không? | Hybrid RAG, single-agent cùng tool, cùng pipeline thêm Critic, P0–P3; bỏ replan/router/parallelism từng thành phần. | Task completion theo từng yêu cầu, claim support, false refusal, số vòng/tool, token/cost/latency, lỗi và trace. |
| T-M: đa phương thức | Discovery/chọn kênh và bảo toàn locator giúp tìm đúng nguồn và suy luận qua text/image/table/temporal ở điều kiện nào? | Text-only, native channels, fusion cố định, lựa chọn thích ứng; bỏ graph/native/rerank/locator trên cùng corpus. | Retrieval và QA, citation entailment/locator, theo modality, coverage và noise; provenance/snapshot. |
| T-L: quyết định cá nhân | Dữ liệu learner có nguồn và policy ràng buộc tạo đề xuất phù hợp, giải thích được và an toàn thế nào? | Estimator/profile tương đương; baseline cùng dữ liệu/ràng buộc; bỏ learner evidence/prerequisite/approval ở môi trường đánh giá. | Vi phạm policy, rank/relevance/usefulness với expert labels, calibration, alternatives và outcome. Learning gain cần study riêng. |

### 10.2. Bộ tác vụ tích hợp xuyên suốt

Không chỉ đo ba module rời rạc. Cần một bộ tình huống nối **nguồn → câu hỏi →
bằng chứng → verification → learner decision → approval → Study → observation**.
Mỗi tình huống có các yêu cầu chấp nhận riêng; không coi toàn bộ đạt vì có answer.

- Đủ bằng chứng một nguồn; nhiều nguồn; conflict thật và khác biệt ngữ cảnh.
- Câu trung tính có đáp án nằm ở ảnh/bảng, câu cần nhiều modality và locator.
- Thiếu nguồn một phần: giữ phần đúng, nêu giới hạn từng yêu cầu.
- Learner đầy đủ, cold-start, sai chủ đề, quan sát cũ/xóa hoặc thiếu consent.
- Kế hoạch có dependencies/duration, approval chấp thuận/từ chối và tạo Study.
- Tool/provider lỗi, quota, cancel/Edit, reconnect và process/worker chết.
- Tất cả trường hợp trên có negative control chéo user/workspace/tài liệu.

Khóa selection, split theo source/profile và config trước inference. Cỡ mẫu
chọn theo ngân sách, độ biến thiên, mục tiêu thống kê và xác nhận với giảng
viên; không tự đặt một con số rồi gọi là đủ sức chứng minh. Test đã dùng để
điều chỉnh phải giữ lịch sử và dùng tập mới cho kết luận sau sửa.

### 10.3. Điều kiện lập luận nghiên cứu

1. Mỗi cơ chế mới phải có giả thuyết, baseline đủ mạnh và ablation hợp lý.
2. Cùng model/corpus/tools hoặc công bố rõ sai khác; báo cả matched-budget
   và chi phí thực khi phương pháp dùng thêm lượt gọi.
3. Gold của claim/decision không được lấy duy nhất từ chính Critic/ranker
   đang đánh giá; nhãn AI, expert và người học được tách riêng.
4. Báo lỗi provider, output thiếu, từ chối nhầm và tác dụng phụ; không chỉ
   báo số trên output thành công hoặc giảm chất lượng để tăng completion.
5. Recall, locator F1, task completion, calibration và learning gain là các
   thước đo khác nhau. Không dùng một chỉ số thay toàn bộ đóng góp đề tài.
6. Soak/security/transaction tests chứng minh kỹ thuật; thí nghiệm/human review
   chứng minh chất lượng trong phạm vi đo. Không gộp chúng thành số PASS lớn.

## 11. Các gói triển khai và thứ tự thực hiện

Các gói dưới đây là **chưa thực hiện trong lượt cập nhật này**. Bắt đầu từ
source/receipt mới nhất, không dùng bảng lịch sử mục 3 làm danh sách lỗi hiện
hành. Mỗi gói là một đợt thay đổi có rollback, test và cập nhật tài liệu riêng.

| Gói | Phạm vi và mã liên quan | Cách làm / phụ thuộc | Điều kiện chuyển sang gói sau |
|---|---|---|---|
| W00: baseline | Ledger, source/image hash, contract/version, inventory, docs drift. | Chốt snapshot; phân loại lỗi live/đã sửa/target; xác nhận scope/privacy, không reset job hoặc sửa evidence. | Summary khớp ledger; ma trận source → test → docs và danh sách FAIL/BLOCKED rõ. |
| W01: an toàn và lỗi mở | P01/P05/P06/P10; security, route legacy và video. | Triage advisory/compatibility, inventory route, sửa cause-based media theo checkpoint; không đổi các gate đã harden. | Scan/exception có giải trình; negative ACL/race còn đạt; video có generation/export thật hoặc giữ FAIL chính xác. |
| W02: telemetry nền | E01–E09, A06. | Thiết kế migration/FK tenant/retention; repository và server-resolved provenance; shadow-write, dedup rồi chuyển đọc DB. | Feedback/trace không mất khi restart, multi-worker nhất quán, rollback/Edit/cancel không tạo side effect mồ côi. |
| W03: evidence đa phương thức | R01/R03/R04, A02/A07. | Capability discovery, source-aware retrieval, modality fusion/rerank và locator; tái dùng parser/index hiện có. | Ca text/image/table/temporal và câu trung tính qua retrieval+answer có nguồn; đánh giá dev trước bật default. |
| W04: tự chủ và độ bền | A01/A05, P08. | Goal contract, plan theo capability/observation, bounded replan và checkpoint; thiết kế worker-first nếu cần rồi rollout tương thích SSE. | Outcome thực làm thay đổi hành động hợp lệ; kill/replay/duplicate delivery/cancel/Edit không mất dữ liệu hoặc phát hành kép. |
| W05: Critic và partial answer | R02/R05, A03. | Claim-evidence contract, conflict/context, correction đúng phần, cache verdict có điều kiện; calibration trên dev. | Đo support và false refusal trên tập mới; câu trả lời từng phần đúng cấu trúc; không mất nguồn hoặc tăng unsupported claim để tăng completion. |
| W06: learner và kế hoạch | R06/R07, A04. | Chuẩn hóa observation/concept/prerequisite, profile calibration, action ranking/alternatives/approval và vòng phản hồi Study. | Cùng dữ liệu/ràng buộc khi so baseline; expert review riêng; missing evidence dẫn diagnostic chứ không đoán điểm yếu. |
| W07: tool và media đầy đủ | A07; nhóm file, 16 Study types, sandbox, audio/video. | Fixture theo định dạng và negative cases; media publish/version; rollout từng capability sau ACL/resource gate. | Upload→retrieval→locator và create→practice→save→export của từng loại có receipt; không coi nhận tệp hay script DONE là pipeline đạt. |
| W08: Auto/UI/vận hành | A08, P07/P09/P10. | Đồng bộ trạng thái provider/account/UI; telemetry latency/cost; SLO, fault/soak và restore. | Manual/Auto/fallback đúng, UI reload nhất quán, đo workload và privacy rõ; không chấm chất lượng giả. |
| W09: đánh giá tích hợp | T-A/T-M/T-L, R04–R10. | Khóa protocol/model/corpus/split; module + end-to-end + ablation + human/expert khi được phép. | Artifact tái lập, raw failure đầy đủ, kết luận đúng phạm vi; chưa có consent/nhãn thì vẫn BLOCKED. |
| W10: phát hành và báo cáo | D01–D12. | Sửa semantic mười canonical PUML và ERD từ ORM, cập nhật API/UC/mode matrix, render, xuất bản báo cáo mới từ snapshot. | Source/DB/docs/Word/PDF/ledger khớp; có báo cáo test, known limits và kế hoạch rollback. |

Thực thi theo dependency, không buộc đợi xong toàn bộ video mới làm telemetry
hoặc bảo mật. Có thể làm song song các nhánh không chung DB kiểm thử/snapshot.
Không chạy các suite cùng ghi trên acceptance DB/Redis, không triển khai khi
worker đang có job và không thử paid provider hàng loạt không kiểm soát chi phí.
Chưa cam kết số ngày hoặc 100% chất lượng chỉ từ kế hoạch; ước lượng sau khi
chốt phạm vi gói, phụ thuộc, tài nguyên và quyền kiểm thực tế.

## 12. Điều kiện hoàn thành và bước làm tiếp ngay

### 12.1. Hồ sơ bắt buộc cho mỗi gói

- Mục tiêu, mã finding/requirement, source/image/config version trước và sau.
- Regression tái hiện trước sửa, test sau sửa đúng tầng và negative cases;
  ghi skip/deselected/provider double riêng, không cộng thành mã nghiệm thu.
- Receipt API/DB/browser/provider thực cho yêu cầu có E2E; thực nghiệm khoa
  học có dataset/split/gold/metric và reviewer provenance riêng.
- Kiểm migration/data preservation nếu đổi DB; fault/race nếu đổi shared state;
  không hứa exactly-once external charge khi chưa có cơ chế upstream tương ứng.
- Docs hiện hành, schema/diagram, API/SSE và UI copy đúng behavior; giữ target,
  lịch sử và kết quả âm. Không chỉnh checksum để che drift.
- Điều kiện bật/rollback, known limitations, retention/delete và vận hành.

### 12.2. Bước kỹ thuật tiếp theo sau bản kế hoạch

1. Chốt W00 từ ledger/source hiện tại; xác nhận tên/mô tả mục 8 cho ELIT và
   chỉ cập nhật hàng loạt bìa/protocol khi tên được nhóm/giảng viên xác nhận.
2. Bắt đầu W01 theo hai nhánh độc lập: dependency/legacy và lỗi raw-art video;
   giữ nguyên attempt/receipt cũ, không chạy lại hàng loạt khi chưa có giả thuyết.
3. Thiết kế W02 có schema/repository/test migration cụ thể trước khi thêm bảng;
   đồng thời chuẩn bị fixture W03 và tập dev cho W05, không đụng test đã công bố.
4. Mỗi gói xong cập nhật chính bảng trạng thái mục 7 và ledger theo mã; không
   đổi toàn bộ tài liệu thành “chuẩn product” chỉ vì unit hoặc render đã pass.

Lượt cập nhật kế hoạch 31/10 ở mục 8–12 chỉ chỉnh sổ phát hiện, định danh và thiết kế.
Không có module runtime mới, migration, deploy, video mới, benchmark mới hoặc
thay đổi PASS/FAIL do việc viết tài liệu. Toàn bộ mục tiêu multi-agent và đa
phương thức được giữ; phần còn thiếu được chuyển thành công việc có tiêu chí
kiểm chứng, không bị bỏ khỏi đề tài.

### 12.3. Kiểm tra bản cập nhật tài liệu

- Bộ kiểm công cụ tài liệu: 14/14 đạt.
- Kiểm riêng hai tài liệu tổng hợp/README: 30 liên kết file/ảnh nội bộ và bốn
  liên kết tới mục trong cùng trang, không phát hiện đích thiếu.
- Kết quả chỉ thuộc tài liệu và công cụ kiểm; không phải full-docs audit,
  kiểm lại source toàn hệ thống, test nghiệp vụ hoặc xác nhận kiến trúc TARGET
  đã triển khai. Cảnh báo PDF mẫu lịch sử và drift của bản xuất V5 vẫn giữ riêng.

## 13. Đưa phát hiện vào nghiệm thu và bắt đầu sửa ngày 31/10

- [Plan nghiệm thu](../acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md)
  đã có ma trận 49 mã E/P/R/D/A, liên kết các mã kiểm hiện có và 11 đầu việc
  W00–W10. Ô công việc không cộng vào 644 mã hoặc tự chuyển thành nghiệm thu đạt.
- W07: tách helper phân loại URL từ Knowledge Base để kiểm thật. Lượt trước sửa
  `20261031_midterm_url_before_v1` tái hiện năm ca sai: ba hostname giả và hai
  protocol không phải HTTP(S). Đã sửa ranh giới exact/subdomain và protocol;
  không thay backend URL/ACL/redirect policy hoặc bật lại video input.
- W10: sửa D03 ở thân/legend Chat: candidate pool bounded, requested_top_k,
  bypass tool/native, fallback và corrective revision cùng evidence, không
  re-retrieval. Sửa D04 bootstrap thành bảy retrieval tool v2, ba learner tool v1.
  Không coi hai sửa hẹp là mười sơ đồ đã được rà semantic đầy đủ.
- Đối chiếu `_select_tool`, `collect` và `register_retrieval_tools` xác nhận
  semantic/lexical/temporal hiện ép kênh vector/FTS. Đã sửa lời mô tả sai về
  neutral discovery trong AGENTS, audit, mode matrix, kiến trúc và preprocessing.
  Đây là sửa tài liệu current-state; W03 vẫn phải hiện thực và đo trên dev/test.
- E01–E09 vẫn là gói telemetry cần triển khai: không có migration/repository DB
  mới trong các sửa FE/tài liệu trên. Các yêu cầu expert/human và benchmark mới
  cũng không được đóng bằng regression hoặc sửa sơ đồ.
- Xác minh sau sửa: **66/66 test frontend**, lint/typecheck/build; **50/50 kiểm
  browser** (URL có POST-error double, không phải transcript E2E); **6/6 kiểm plan/
  contract sơ đồ** và **10/10 kiểm gate bằng chứng**. Lệnh/receipt chi tiết ở
  [follow-up nghiệm thu](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md).
  Số mã nghiệm thu tại lượt đó giữ **115/644**, không lấy các số test này thay số mã đã đạt.

## 14. Tiếp nối nghiệm thu fixture/upload/citation ngày 31/10

- Chốt thêm sáu mục chuẩn bị principal/fixture, hai mục upload âm tính,
  parser citation và inventory worker/dependency; tổng **125/644**. Không gọi
  các mục setup là journey học hoặc thí nghiệm đa tác tử mới.
- Sửa parser nhận nhầm file cùng basename khác extension; source identity giữ
  cả extension, nhãn thiếu extension mơ hồ bị từ chối. **75/75 test frontend**,
  lint/typecheck/build và **172/172 kiểm browser Chat lưu sẵn** đạt.
- API/DB **46/46**, browser role/file-error **12/12**, fixture review **4/4** và
  inventory **4/4** đạt. Gói gold chỉ là corpus chức năng tự viết, không thay
  nhãn chuyên gia hoặc gold benchmark công khai. Các E/R/A chưa triển khai vẫn mở.
- Receipt, lỗi harness được giữ và giới hạn transaction/recovery được ghi tại
  [nhóm 115→125 trong follow-up](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md).

## 15. Tiếp nối hợp đồng quyết định/routing/citation/tool ngày 31/10

- Thêm 20 mã có đối chiếu assertion riêng, tổng **145/644**; 437 test chạy đạt
  trong container thử riêng, 27 kiểm metadata trên DB/API thật và 13 kiểm gate đạt.
- Bổ sung ca hồ sơ 0/1/2/50 lần quan sát, bằng chứng thiếu, thời gian 2/5/20 phút,
  timezone, action trước/sau thêm bài làm, approval auto/manual và nguồn chứa chỉ
  dẫn giả. Một phản ví dụ kiểm rõ: citation đúng locator và verdict supported
  tự cung cấp vẫn có thể đi với câu trả lời sai; không thay chấm ngữ nghĩa độc lập.
- Sửa liên kết ledger tới thư xác nhận đã dời theo manifest và nhãn evidence-kind
  thiếu của OAUTH-05; không đổi kết quả hoặc nội dung bằng chứng gốc.
- Không sửa runtime/API/DB schema, không thêm telemetry E01–E09, không triển khai
  neutral discovery W03 hoặc chạy benchmark/người học thật. Các phần đó vẫn mở.

## 16. Tiếp nối quyền/Memory/Agent và chuẩn bị kiểm thử ngày 01/11

- Thêm 25 mã có bằng chứng riêng, tổng **170/644**; mười mã là chuẩn bị/inventory,
  không phải mười journey học hoàn tất. Có **55/55 kiểm API/DB**, **11/11 browser
  Memory** và **320/320 hồi quy** trong môi trường thử riêng.
- Kiểm default workspace, UUID khác quyền, bulk hỗn hợp không ghi một phần;
  ghi chú đúng loại, pin/importance, pending trước/sau duyệt và xóa liên kết
  graph không ảnh hưởng người khác. Quiz/card lưu quan sát đúng người làm.
- Planner/scheduling/tool có kiểm hợp đồng với mẫu tự tạo và double có nhãn;
  không suy ra agent đã chạy đầy đủ hoặc tư vấn học có hiệu quả ngoài thực tế.
- Dump database nghiệm thu đã phục hồi vào DB thử mới và đối chiếu version/count.
  Dump giữ riêng, không nộp/chia sẻ; chưa phải khôi phục hệ thống phục vụ đầy đủ.
- Không thay runtime, không triển khai W02/W03, không chạy benchmark/human review
  hoặc MP4 mới. Ba FAIL, bảy BLOCKED giữ nguyên. Receipt và lỗi harness được giữ
  tại [nhóm 145→170](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md#nhóm-từ-145-lên-170-ngày-0111).

## 17. Tiếp nối model/preprocessing/tool ngày 01/11

- Thêm 29 mã, tổng **199/644**, chưa đạt mục tiêu 200. Google hủy consent/lỗi
  thật vẫn BLOCKED; mô phỏng browser không thay điều kiện thực tế.
- Sửa ngân sách chunk của helper context và từ chối transcript timestamp sai
  hoặc đảo thứ tự. Full backend **1.882 PASS, 2 skip**, giữ 10 lỗi test biên trước
  sửa. Chưa build/deploy hai sửa source trong lượt này.
- Kiểm chức năng tokenizer/chunk/embedding local, upload âm/legacy video,
  context tool, file credential đồng thời, scanner mode và browser return có
  receipt riêng. Study partial batch giữ Job thật trong DB thử khi tác vụ thứ
  hai lỗi mô phỏng, không gọi fixture QUEUED là kết quả sinh học liệu.
- `RESEARCH-01/02` chỉ đóng định nghĩa bài toán/protocol/cách phát biểu; không
  thay benchmark, novelty review hoặc nhãn chuyên gia. W02/W03 và các claim
  hiệu quả chưa được triển khai/chứng minh thêm bởi lượt kiểm chức năng này.
- Chi tiết assertion và giới hạn tại [nhóm 170→199](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md#nhóm-từ-170-lên-199-ngày-0111).

## 18. Tiếp nối Study/approval/index ngày 01/11

- Chốt thêm 11 mã, tổng **210/644**, chưa đạt mục tiêu 255. Sửa lỗi Study dùng
  cùng khóa nhưng thay yêu cầu vẫn nhận Job cũ; giữ bảy ca lỗi trước sửa và kiểm
  lại 22/22 sau sửa. Retry đúng giữ nguồn ban đầu, yêu cầu khác trả lỗi.
- Full backend **1.893 PASS, 2 skip**; kiểm công cụ **99/99** đạt. Probe DB thật
  kiểm duyệt đồng thời chỉ tạo một Job và lỗi index rollback chunk; browser hai
  phiên đăng nhập bị hủy sau đổi mật khẩu. Model/broker và OTP không gửi thư
  được ghi nhãn riêng, không thay kiểm generation hoặc giao thư thực tế.
- Có bảng ánh xạ đủ 55 mục lịch sử sang plan hiện tại, không chuyển kết quả cũ
  thành PASS. 27 mã nhóm mới còn partial; W02/W03, benchmark/người chấm và ba
  FAIL/bảy BLOCKED không được đóng bằng các test này. Chưa build/deploy source.
- Chi tiết tại [nhóm 199→210](../acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md#nhóm-từ-199-lên-210-ngày-0111).
