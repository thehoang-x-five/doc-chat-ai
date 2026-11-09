# Trạng thái tài liệu và source

**Bổ sung 10/11/2026:** [lát cắt Agent bắt đầu 09/11](agent-build-2026-11-09/README.md)
thêm Agent definitions/config revisions/membership trong PostgreSQL, Settings
Agent Manager ở `fe/` và typed `source_constraint="source_only"` qua P3.
Chưa có custom Agent direct/auto dispatch, @mention hay Deep Research. API/ERD
có phần bổ sung riêng; bản generated/snapshot lịch sử bên dưới vẫn giữ ngày.
[Receipt](agent-build-2026-11-09/VERIFICATION.md) tách kiểm hẹp đã đạt với lỗi
PDF/hash lịch sử có sẵn của docs gate, không gọi toàn bộ tài liệu đã xác minh.

**Ngày rà soát: 26/10/2026.** Đây là audit tài liệu/cấu trúc, không phải một lượt
nghiệm thu runtime mới. Không gọi AI, sửa dữ liệu người dùng hoặc đổi `.env`.

Bổ sung 30/10: đối chiếu thêm policy ảnh v3, reference fidelity v1 và MP4 v3
với literal source; bảng contract dưới đây là hiện hành. Các số nghiệm thu và
audit ngày 26/10 bên dưới vẫn là snapshot cũ, không phải kết quả mới.

Đối chiếu literal 02/11 khi tổng hợp các repo tham khảo: cache policy hiện là
`policy:v12-unified-chat` trong working tree. Chỉ cập nhật giá trị contract này;
không suy ra đã kiểm chứng toàn bộ thay đổi Chat hoặc triển khai kiến trúc TARGET.

Thay đổi Chat 02/11: bỏ hai mode riêng khỏi API/UI/runtime, chỉ còn kết hợp;
field request cũ trả 422. Metadata/citation lịch sử giữ nguyên, checkpoint policy
cũ không được resume thành policy mới. [Ma trận Chat](chat_modes_matrix.md) là
contract hiện hành. Bổ sung rà soát tài liệu cùng ngày: bản thảo giữa kỳ và bốn
hình riêng còn mô tả mode cũ đã được sửa; bản Word/PDF mới là V6, giữ V5 cùng
manifest cũ để đối chiếu. Kịch bản demo và kế hoạch kiểm chứng 1.3 dùng Chat
thống nhất; tiêu chí đổi nội dung không kế thừa dấu PASS của contract cũ.
Xem [mục lục giữa kỳ](reports/midterm/README.md) và
[báo cáo thay đổi](reports/acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md).
Web consent/Research Agent, corrective mới và toàn bộ workspace TARGET không
được coi đã triển khai bởi việc hợp nhất Chat; `fe/` có phạm vi riêng.

## Kết luận

Trước rà soát, **chưa đồng bộ hoàn toàn**: mục lục chỉ tới audit cũ như trạng
thái mới nhất; Auto còn budget storyboard v8; kiến trúc/sơ đồ P3 còn version cũ;
Flow OCR đảo chiều Tesseract/PaddleOCR; hướng dẫn cài host thiếu requirements-extra;
thư mục diagram mô tả ảnh không tồn tại dù bộ PNG đã có ở uml. Kiểm render còn
phát hiện PNG bị cắt bởi giới hạn 4096 px; đã thống nhất preview tối đa 3800 px
để giữ trọn flow, PUML vẫn là nguồn đọc/render chi tiết.

Các mô tả contract này được sửa theo source. Lịch sử test, quota, model probe,
nghiên cứu, Word/ZIP giữ nguyên ngày/phạm vi; **không cập nhật chúng thành PASS
hoặc gọi tất cả tài liệu là đã xác minh mọi dòng**. Báo cáo có thể mô tả đúng
snapshot cũ mà không còn mô tả runtime hiện tại.

## Contract literal đối chiếu source

`python scripts/maintain_documentation.py --check` đọc AST, không import app,
và đối chiếu bảng này. Đây là gate phát hiện version drift, không chứng minh
hành vi tương ứng đã qua đủ test.

| Key | Giá trị source | Nguồn |
|---|---|---|
| `P0_P1_WORKFLOW_VERSION` | `evidence-critic-p1:v6` | [contracts.py](../server/app/services/agentic/contracts.py) |
| `WORKFLOW_VERSION` | `autonomous-learning-p2:v6` | [contracts.py](../server/app/services/agentic/contracts.py) |
| `P3_WORKFLOW_VERSION` | `supervisor-dag-p3:v14` | [contracts.py](../server/app/services/agentic/contracts.py) |
| `DRAFT_PROMPT_VERSION` | `agentic-draft:v8` | [prompts.py](../server/app/services/agentic/prompts.py) |
| `CRITIC_PROMPT_VERSION` | `claim-decision-critic:v8` | [prompts.py](../server/app/services/agentic/prompts.py) |
| `Critic.version` | `critic-verification:v9` | [critic_agent.py](../server/app/services/agents/critic_agent.py) |
| `Ranker.version` | `learning-decision-ranker:v11` | [decision_engine.py](../server/app/services/learner/decision_engine.py) |
| `Diagnostic.version` | `learning-gap-diagnostic:v9` | [decision_engine.py](../server/app/services/learner/decision_engine.py) |
| `Chat.cache_policy` | `policy:v12-unified-chat` | [chat_pipeline.py](../server/app/services/conversation/chat_pipeline.py) |
| `Study.prompt` | `study-artifact-v13` | [study_practice_service.py](../server/app/services/study/study_practice_service.py) |
| `Study.source_review` | `original-source-review:v8` | [study_transformation_service.py](../server/app/services/study/study_transformation_service.py) |
| `Storyboard.version` | `lesson-visual-plan:v14` | [study_visual_service.py](../server/app/services/study/study_visual_service.py) |
| `Storyboard.batch_size` | `5` | [study_visual_service.py](../server/app/services/study/study_visual_service.py) |
| `Lesson.image_policy` | `lesson-image-text:v3` | [study_visual_service.py](../server/app/services/study/study_visual_service.py) |
| `Lesson.reference_fidelity` | `lesson-reference-fidelity:v1` | [study_visual_service.py](../server/app/services/study/study_visual_service.py) |
| `Lesson.mp4_policy` | `lesson-mp4:v3` | [study_artifact_export_service.py](../server/app/services/study/study_artifact_export_service.py) |

## Ma trận tài liệu hiện hành

Phạm vi là đối chiếu các contract/chỗ thay đổi liệt kê dưới đây và tham chiếu
source; không phải kiểm chứng độc lập từng câu của toàn repo hay mọi field OpenAPI.

| Tài liệu | Source đối chiếu | Kết quả/phạm vi |
|---|---|---|
| [README](README.md) | Cấu trúc docs, campaign/follow-up | Rút gọn thành entry point; toàn bộ mục lục cũ có bản lưu |
| [API](API_REFERENCE.md) | study API/schema/practice/transformation/visual | Sửa contract hiện tại v13; giữ ordered answers/422/idempotency và object namespace đã có |
| [Đặc tả API/Use Case](specifications/README.md) | Cây router được mount, OpenAPI snapshot, dependency/schema và flow nghiệp vụ | Word gồm 238 thao tác/203 URL, 54 UC và 13 hình theo miền; tách rõ OAuth legacy/RAG placeholder; không phải lượt test business API |
| [Auto](AUTO_MODEL_ROUTER_ARCHITECTURE.md) | provider manager/CloudCode, Study planner | Storyboard v14/5 shot/5000 token, chặn công thức viết bằng lời, ví dụ layout hợp lệ, correction nhận bản sai không tin cậy, label_ids và text envelope; giữ model probe cũ có ngày |
| [Agent architecture](FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md) | contracts/decision_engine/tool_registry/practice | Sửa version hiện hành, ranker confidence và server quiz grading; tách các kết quả cũ |
| [Agent audit](AGENTIC_RUNTIME_AUDIT.md) | contracts/prompts/decision_engine/Chat | Thêm contract hiện hành trước lịch sử; không viết lại test hoặc failure cũ |
| [Chat matrix](chat_modes_matrix.md) | Chat cache/learner/practice | Luồng Chat thống nhất 02/11, cache v12, schema loại cờ cũ; learner v11 và giao dịch giữ nguyên |
| [Preprocessing](DOCUMENT_PREPROCESSING_PIPELINE.md) | OCR engine/enrichment/graph source identity | Bổ sung custom-chunk source-scoped identity; giữ native image/table và media limitation |
| [Architecture](SYSTEM_ARCHITECTURE_DIAGRAM.md) | contracts/Study/learner và compose | Bổ sung contract mới; cấu trúc runtime vẫn request + bounded recovery, không full distributed initial scheduler |
| [ERD](ERD_DIAGRAM.md) | ORM/models và migration revisions | Sinh metadata 57 bảng/105 FK; sửa quan hệ DocumentVersion/Chunk/Job/Citation, thêm graph/learner và các FK còn thiếu; không chứng nhận DB đích đã migrate |
| [Memori](MEMORI-FRONTEND-GUIDE.md) | Chat/Memori UI/tasks | Chat thống nhất dùng approved Memori theo user/workspace; không dùng workspace owner làm personal scope |
| [Installation](INSTALLATION.md) | compose, Dockerfile/security patch, dependency files | Host cài cả extra; copy env có guard; thêm docs gate, không cài test vào serving container |
| [Manual plan](MANUAL_CHAT_TEST_PLAN.md) | quiz schemas/ranker/Study planner | Bổ sung âm tính answers/confidence/comparison/batch; đây là kế hoạch, không tự tích đạt |
| [Research protocol](RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md) | lexical retriever/evaluation roles | Phân biệt FTS production với B1 BM25; không sửa hypothesis/metric/gold theo kết quả |
| [Inventory](CODEBASE_INVENTORY.md) | AST backend/frontend, evaluation và maintenance paths | Sinh lại theo cây source; không phải đánh giá chất lượng hay runtime readiness |
| [UML 01-10](uml/README.md) | Các miền source tương ứng trong bảng UML | Sửa Flow 04 OCR, 06 cache, 07 workflow/Critic, 09 prompt; kiểm syntax cả mười, PNG render lại từ PUML |
| [Research guides](research/README.md) | Protocol/evaluation và loại artifact | Phân loại active protocol, review snapshot, tài liệu tham khảo; PDF/CV không tự sửa |

Chi tiết OCR đang chạy: `PaddleOCREngine._predict_ocr()` thử Tesseract Best
theo ngôn ngữ trước, rồi PP-OCRv5 mobile. Scanned PDF mặc định Tesseract;
`SCANNED_PDF_OCR_MODE=structure` mới dùng PPStructureV3. Tên wrapper PaddleOCR
không có nghĩa mọi ảnh thực tế đều được nhận dạng bằng Paddle.

Learner v11 cần profile và concept liên quan đều confidence >= 0,4 cùng hai
quan sát có nguồn; thiếu thì diagnostic. Quiz mới chấm ordered answers ở server;
các attempt tổng điểm client trước bản vá không tự thành dữ liệu đã chấm lại.

## Kết quả sản phẩm không được suy từ audit này

- [Campaign](reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md):
  100 PASS, 2 FAIL, 7 BLOCKED, 535 chưa nghiệm thu đủ trên 644 mã; 287 mã có phần
  evidence nhưng vẫn chưa PASS. Đây là ledger đã lưu, không chạy lại trong audit docs.
- [Study follow-up](reports/acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md):
  1723 test backend đạt/2 skip tại snapshot v6; lượt generation gốc 11/16 DONE.
  Retry flashcard/podcast đã DONE, comparison/plan còn ERROR tại receipt v2,
  video chưa có ảnh trong lượt đó. Không lấy bản vá tiếp theo thay receipt mới.
- Dependency scan ghi 72 advisory records/5 package; human/expert, learning gain,
  official end-to-end comparison và soak/fault vẫn chưa đủ evidence để chốt.
- Bản Word/ZIP ngày 23/10 và tuần 4-9 là snapshot. Không tự xuất lại hoặc biến
  số liệu/ảnh video cũ thành kết quả của storyboard v9.

## Bố trí và bảo toàn

Giữ nguyên tên 14 tài liệu kỹ thuật gốc ở root để không phá vị trí sở hữu miền.
Chuyển 60/104 tệp ban đầu vào nhóm acceptance/weekly/history/submission/reference;
không xóa nội dung. Hai mục lục dài được giữ trong history trước khi thay bằng
index ngắn. `docs/reports/history/LEGACY_DIAGRAM_EXPORTS.md` cũ được lưu thành `LEGACY_DIAGRAM_EXPORTS.md`;
PNG canonical nằm ở uml. Bộ report dưới đây là phép chiếu có nhãn và vector
đầy đủ, không phải một bộ runtime contract thay thế.

## Hình báo cáo và ERD

[Bộ hình](uml/report/README.md) gồm 71 sơ đồ SVG/PDF: mười flow canonical
đầy đủ (bỏ riêng scale trong bản tạm), 28 hình báo cáo tiếng Việt và 33 sơ đồ ERD
theo miền/plate/toàn bộ. Có 50 hình A4 PNG 300 dpi, PDF và Word đã chèn hình;
thêm một PNG toàn bộ ERD giữ mọi bảng/cột/FK, không phải hình A4.
Report projection chỉ tóm tắt; plate ERD giữ PK/FK và một phần cột nghiệp vụ.
Toàn bộ cột/quan hệ nằm trong ERD đầy đủ, schema JSON và dictionary sinh từ ORM.
Không biến JSON IDs hay storage ngoài SQL thành FK/bảng SQL.

Sơ đồ Chat native khoảng 12.955 x 29.935 đơn vị SVG không thể in rõ toàn bộ trên
một trang A4. Bản đầy đủ dùng zoom/phụ lục điện tử; hình report dùng để chèn vào
phần chính. Export có lựa chọn chia ô 1:1, giữ cả đường nối và ô trống, nhưng
không bật mặc định vì có thể sinh hàng nghìn trang.

Gate riêng kiểm source hash/ORM snapshot, text ASCII và nhãn Unicode tiếng Việt
của hình report / ERD khi đổi SVG sang PDF,
chữ report tối thiểu 8 pt tại A4, ảnh không trắng và không thiếu độ phân giải,
không cắt text trong PDF, số hình PDF/Word khớp manifest. Đây là kiểm tài liệu,
không phải test live DB, ứng dụng hay kết quả nghiên cứu.

Lượt xuất đầu 26/10 đạt 10 test riêng của exporter và 13 maintenance test; Ruff hai
script exporter đạt. `--check` xác nhận 49 sơ đồ/28 hình, 57 bảng/105 FK, chữ nhỏ
nhất 8,43 pt và không có lỗi. Kiểm ảnh thực tế gồm P3, plate knowledge, Study
và Auto. Snapshot này có 606 liên kết nội bộ không thiếu đích; literal
và preservation gate không có lỗi. Không chạy lại FE/BE hoặc gọi AI trong lượt này.

Bản mở rộng tiếng Việt tách các miền dài thành nhiều hình, thêm
[ma trận phạm vi / source](uml/report/coverage.md). Kiểm coverage chỉ đảm bảo
mỗi hình có tham chiếu hợp lệ và đủ 10 miền, không chứng minh tự động đã thể
hiện mọi câu lệnh / nhánh lỗi. Tiêu đề, hoạt động, điều kiện và chú giải được
Việt hóa; tên kỹ thuật giữ nguyên. Mười flow gốc không bị thay bằng bản rút gọn.
Rà [loại sơ đồ](uml/report/DIAGRAM_TYPES.md) bổ sung ca sử dụng, triển khai,
trình tự Chat/upload, trạng thái và lớp lõi Agent. Cũng sửa hai note stale trong
flow 04 / 09: Tesseract-first qua OCR wrapper, exception fallback model Study
và quyền object namespace đã vá; không viết lại receipt lỗi cũ.

Lượt mở rộng đạt **18 test exporter + 13 maintenance test**, Ruff hai script
đạt. Gate pack: 71 sơ đồ vector, 50 hình A4, 28 hình tiếng Việt, 57 bảng/105 FK,
chữ nhỏ nhất 8,02 pt; không lỗi nguồn stale, font/extraction, ảnh trắng hoặc cắt
text PDF. PNG ERD toàn bộ 8.427 x 7.121 px giữ cả trang vector, không ép vào A4.
Preview canonical 04/09 được render lại sau sửa note. Kiểm Markdown có 817 đích
nội bộ, không thiếu; preservation và literal gate không lỗi.

Chrome đọc trực tiếp file HTML ở 1440x1000 và 390x844: hình mẫu tải đúng, nhảy
mục ổn định sau khi khai báo kích thước ảnh, không tràn ngang / lỗi JavaScript.
257 liên kết HTML có đích. Có kiểm ảnh ERD toàn bộ, sequence Chat, trạng thái
tài liệu và deployment; lỗi placeholder ở hai legend được phát hiện rồi bỏ,
test chặn placeholder / legend trùng được bổ sung. Đây không phải pixel-review
từng vùng của cả 71 sơ đồ hoặc test sản phẩm mới. Word tiếng Việt là file riêng
vì file Word cũ đang được Office giữ khóa; không đóng ứng dụng của người dùng.

## ERD mục tiêu telemetry

Theo yêu cầu thiết kế để triển khai sau, [ERD mục tiêu](uml/targets/README.md)
nằm riêng với nhãn TARGET / CHƯA TRIỂN KHAI. Bản này giữ toàn bộ ORM hiện có,
đề xuất thêm catalog pattern, trace thực thi và bảng bước pattern; nối bốn bảng
telemetry hiện chưa có caller DB. Có 60 bảng / 127 FK trong thiết kế, khác
57 / 105 hiện hành; FK mới nét chấm và bảng thay đổi nền vàng. Không sửa ORM,
không tạo migration hoặc ghi DB. Đây là RAG-pattern telemetry, không phải Auto
chọn model. Backfill trace cũ, tenant/ACL, idempotency, retention và rollout được
ghi thành điều kiện cần thực hiện, không được coi chỉ thêm FK là hoàn thành.

Generator mục tiêu kiểm kiểu FK, target unique key, nullable / SET NULL và giữ
nguyên bản sao metadata gốc. Mười test thiết kế đạt; render bốn hình với mọi
nhãn Unicode trích xuất được, gồm một ERD toàn bộ và ba hình nhóm. Nhãn FK ghép
được xuống dòng và kiểm geometry để tránh chữ ra ngoài canvas. Các gate
này không chứng nhận migration hay tích hợp persistence đã chạy thành công.

[Manifest](documentation_manifest.json) giữ đường dẫn gốc/mới, SHA-256 trước/sau
rebase và hash hai mục lục lưu. Chỉ đổi đường dẫn tham chiếu trong snapshot;
binary giữ byte-identical. Một DOCX đang mở và lock file Office được để nguyên
vị trí; không di chuyển lock file của ứng dụng đang dùng tài liệu.
Checklist/campaign acceptance là tài liệu sống, có thể cập nhật với receipt mới;
history/weekly/submission/reference không được sửa kết quả tùy ý.

[Catalog](DOCUMENTATION_CATALOG.md) liệt kê **mọi tệp**, không chỉ Markdown.
Các script tạo workbook/ledger và evaluation README đã đổi sang vị trí mới.
Liên kết ngoài hoặc đường dẫn cũ bên trong ZIP/PDF/DOCX không được sửa vì làm đổi
artifact đã nộp; dùng manifest để tra cứu đường dẫn cũ khi đọc chúng.

## Cách kiểm lại

```powershell
python scripts/test_documentation_maintenance.py
python scripts/generate_codebase_inventory.py
python scripts/maintain_documentation.py --catalog --check
```

Kiểm file đích của hyperlink/image/reference Markdown qua parser, không tải
website ngoài hoặc xác nhận mọi fragment anchor. Evidence ở results không có
trên máy khác được báo riêng, không coi đó là product PASS. Preservation gate
kiểm tồn tại mọi tệp gốc và hash hồ sơ lịch sử; literal gate đối chiếu 13 contract.
PNG syntax/render kiểm bằng PlantUML riêng. Các gate này không thay unit,
integration, live-provider, browser, security hoặc nghiên cứu.

## Kết quả lượt audit tài liệu 26/10

| Gate thực sự chạy | Kết quả |
|---|---|
| Maintenance unit tests | 13/13 đạt, gồm rebase link/ảnh/reference/table, Unicode-space URL, path boundary, hash và AST |
| Markdown links | 411 đích nội bộ đã kiểm, 0 thiếu; không có evidence link bị thiếu trên máy này |
| Contract drift | 13/13 literal khớp source và bảng trên |
| Bảo toàn | 104 mục gốc còn được theo dõi (gồm một Office lock tạm), 60 tệp chuyển; 0 lỗi preservation |
| Snapshot nội dung | Hai mục lục cũ còn nguyên nội dung ngoài rebase đường dẫn; binary không đổi byte |
| UML | `-checkonly` đạt cả 10 PUML; render lại 10 PNG bằng PlantUML 1.2024.3, jar của extension jebbs.plantuml-2.18.1; cả 10 decode được và nằm trong 3800 px, kiểm hình Chat có đủ phần cuối/legend |
| Inventory | Đã sinh lại từ source hiện có |
| Workbook | Validate workbook ở vị trí mới đạt; không regenerate file đã lưu |
| Công cụ sử dụng đường dẫn mới | Campaign CLI `--help`, Python compile, Ruff hai script mới và scoped `git diff --check` đạt |

Không chạy backend regression/live Chat/Study/export, dependency rescan hoặc
benchmark mới trong lượt này. Các số sản phẩm phía trên chỉ dẫn lại receipt
đã có, không phải kết quả tự sinh từ việc sửa tài liệu.

## Follow-up dọn source FE/BE

Sau audit tài liệu, lượt dọn source 26/10 đã đối chiếu dependency graph FE,
import BE, lazy registry, script và test; bỏ năm file FE/ba utility BE không còn
caller và dọn unused imports. UI primitives/legacy/task nạp động được giữ, không
gọi mọi module không có absolute import là rác. Danh sách ở
[Installation](INSTALLATION.md); inventory đã sinh lại theo cây mới.

Lượt `20261026_source_cleanup_v1` đạt **1735 backend test, 2 skip**, 505,50 giây,
source trước/sau trùng; FE TypeScript/lint/build và 43 test đạt. Hai skip là
dependency evaluation `word2number` và live podcast opt-in. Kết quả này mới hơn
snapshot 1723 trong Study follow-up, không viết lại receipt cũ hoặc ledger 644 mã.
Không chạy lại provider thật, browser acceptance hay xuất image phát hành mới.

## Follow-up đặc tả API và Use Case

Bộ [đặc tả mới](specifications/README.md) ngày 26/10 đối chiếu 238 thao tác
trên 203 URL được mount với OpenAPI; Word giữ chi tiết request/response và
202 schema. Có 54 Use Case, 16 biến thể Study và 13 sơ đồ tiếng Việt. Gate đặc
tả đạt 16/16; maintenance unit tests đạt 13/13. Không gọi business API hoặc AI.

**Gate tài liệu toàn repo ở lượt follow-up này chưa đạt:** tệp
`docs/research/52300082_52300065_52300038.pdf` hiện thiếu, làm phát sinh một
link thiếu và một lỗi preservation. Kết quả 0 lỗi ở lượt audit trước là snapshot,
không thay cho trạng thái này. Không xóa dòng manifest hay tạo tệp giả để vượt gate.
OAuth legacy `/api/v1/oauth/*` và RAG compatibility `/api/rag/*` vẫn được kiểm kê
với giới hạn triển khai/bảo vệ trong bộ đặc tả, không được suy là đã hoàn thiện.

## Báo cáo giữa kỳ hai thành viên

[Báo cáo giữa kỳ](reports/midterm/README.md) dùng định dạng DOCX mẫu chính,
đối chiếu receipt nghiên cứu đến 26/10 và hồi quy kỹ thuật ngày 27/10,
biên tập V5 ngày 27/10: bảy chương; UC ở Chương 3, thiết kế 57 bảng/
655 thuộc tính/105 FK và ERD mười miền ở Chương 4, API ở Chương 5. Lời hướng dẫn
biên tập và tái sinh không nằm trong báo cáo. V3 bổ sung năm phương pháp đối chiếu,
định nghĩa chỉ số, cấu hình đo, thiết kế ablation, quyền dữ liệu, chín ảnh giao diện
và một ca quyết định có receipt; kết quả mô phỏng và kế hoạch được phân biệt rõ.
V4 mở rộng nạp nguồn/Docling/OCR/ASR, Neo4j, vector/FTS/native, RRF/top-k/rerank,
chín pattern evidence-first, Memori recall/duyệt/graph/cache và bốn sơ đồ chi tiết.
Phân biệt metadata/hint với chức năng thực thi, điểm ưu tiên với xác suất đúng.
V5 sửa phạm vi truy hồi của Evidence Agent, hình Standard RAG, ngoại lệ fallback
của Study và phiên bản storyboard v11 theo source. Phần đầu người dùng chỉnh
được giữ từ V4; V2/V3/V4 và manifest V4 được giữ nguyên. Ảnh và đầu vào được
ghi nhận lại khi tái sinh, không thay checksum để coi bản Word cũ đã cập nhật.
Bộ API/UC độc lập vẫn có manifest drift từ source sau 26/10; kết quả kiểm V5
được ghi riêng trong README và ghi chú rà soát của thư mục midterm: 28/28 kiểm
báo cáo, 18/18 kiểm sơ đồ đạt; 302 trang, 199 bảng và 69 hình nội dung. Các
PUML canonical có sai lệch được review vẫn cần lượt chỉnh riêng, không suy
từ kết quả kiểm Word/PDF rằng toàn bộ sơ đồ và runtime đều đã được sửa.
Mục lục và bản PDF được cập nhật qua
Word riêng; giữ nguyên hai file mẫu và tài liệu lịch sử. Ghi chú rà soát tách
riêng nhưng kết quả chưa đạt không đổi thành PASS trong báo cáo. Đây là lượt
biên soạn và kiểm artifact, không thêm E2E, benchmark hoặc nghiệm thu sản phẩm.
