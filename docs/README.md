# TheDocAI Documentation

Mục lục hiện hành, sắp xếp lại ngày **26/10/2026**. Đọc mô tả source và kết quả
kiểm chứng riêng: có code hoặc test đạt không đồng nghĩa đã nghiệm thu sản phẩm.

## Bắt đầu ở đây

**Tiếp24/11, plan3.37:** [task/attempt SQL và lease nhóm](IMPLEMENTATION_PLAN.md#task-và-attempt-nhóm2411).
Theo dõi kết quả kiểm/nạp trong plan; persistent task không đồng nghĩa durable actor resume.

**Tạo file22/11, plan3.23:** [Renderer native, quyền và kiểm thử](agent-build-2026-11-13/DOCUMENT_FILES_2026_11_22.md).
Chat/Agent/nhóm/Sổ tay cùng7 định dạng; không tự cấp quyền hoặc chứng nhận AI parity.

**Mô tả đề tài sau nâng cấp16/11:** [Bản mô tả chi tiết mới](MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.md)
cập nhật từ bản ELIT cũ, bao quát FE mới, một Chat mặc định, Agent riêng/nhóm,
Sổ tay, core capability/context, đóng góp và thiết kế thực nghiệm. V6 giữ làm
tài liệu nền trước đợt nâng cấp theo mốc nhóm xác nhận; không ghi đè báo cáo
hoặc gán kết quả cũ cho runtime mới. Bản mô tả không thay plan tiến độ.
[Đọc bản Word mới](reports/proposal/MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.docx).

**Tiếp nhận dự án hoặc phiên làm việc:** đọc
[Đọc trước khi tiếp nhận TheDocAI](READ_FIRST_CURRENT_WORK.md).
Tài liệu chỉ dẫn thứ tự đọc, ý định người dùng, việc đã làm/đang dở, receipt,
trạng thái triển khai và bước tiếp tục; plan chính bên dưới vẫn là nguồn kế hoạch duy nhất.

**Mới nhất21/11:** [Vòng đời memory, cộng tác và Sổ tay summary/Vision](agent-build-2026-11-13/AGENT_NOTEBOOK_COMPLETION_2026_11_21.md).

**UI Agent22/11:** [Panel và gợi nhớ theo hội thoại](agent-build-2026-11-13/AGENT_PANEL_RECALL_2026_11_22.md): drawer đẩy cả header, cấu hình liền trang, gợi nhớ owner-only; không đổi quyền hoặc nhận preview là đã dùng.

**UI Agent tiếp21/11:** [Một panel hồ sơ và Stop](agent-build-2026-11-13/AGENT_PROFILE_UI_2026_11_21.md):
launcher tiếp tục chat, cấu hình/memory/history cùng panel phải và menu chọn
nhiều gọn; nguồn/kiểm thử/serving được ghi riêng trong báo cáo.

**Nâng năng lực21/11:** [Study, memory có duyệt, Vision/tạo ảnh Agent](agent-build-2026-11-13/AGENT_ACTIONS_2026_11_21.md)
ghi riêng source/test/serving, quota và những phần chưa ngang Chat; không nhận
full parity hoặc nghiệm thu644 từ số lượng tool/hồi quy.

**Học cá nhân, cập nhật theo chỉnh sửa mới nhất 04/11:** `fe/` mở Học tập với
danh sách hoạt động bên trái và vùng làm bài bên phải, giữ đủ 16 loại Study.
Hồ sơ là panel About-you; Calendar/Work dùng planner cá nhân đã lưu. Sách/Đọc
không còn là đích của Learning; Sources vẫn giữ tài liệu gốc. Mục tiêu cá nhân,
hoạt động quan sát và điểm thực hành được phân biệt, không dựng mastery path.
Backend hành trình/phiên học/đánh giá nối tiếp được bổ sung vào plan chính dưới
**LEARN-BE-01..11**, chưa triển khai. Xem mục 40–43 trong
[nhật ký FE](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md)
và [hợp đồng API bổ sung](API_REFERENCE.md). Tự xác nhận đã học không phải điểm
năng lực; không tuyên bố học máy hoặc cải thiện học tập đã được thực nghiệm.

### Bảng điều hướng kế hoạch

**Tiếp nối13/11 trên máy thuyv:** [plan3.6](IMPLEMENTATION_PLAN.md) và
[báo cáo tiếp nhận/Stop/reconnect](agent-build-2026-11-13/README.md) ghi hai
commit đã pull, root/child Stop fence, F5 và trace cursor. Durable continuation
và toàn bộ UAG chưa hoàn tất; xem receipt/deployment thực tế trong báo cáo.
Kết quả mới nhất và các sửa audit ở
[bàn giao14/11](agent-build-2026-11-13/VERIFICATION_2026_11_14.md).

**Full-flow12–13/11:** [plan3.5](IMPLEMENTATION_PLAN.md),
[review mục14](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#agent-full-flow-2026-11-13)
và [bàn giao hiện hành](READ_FIRST_CURRENT_WORK.md) ghi actor v3, history đúng
nhánh và cầu nối Memori cá nhân có quyền. Backend633/633 là hồi quy test riêng,
không tự chứng minh deployment/model quality; đọc trạng thái triển khai cuối ở bàn giao.

**Bổ sung 12/11:** [plan revision3.4](IMPLEMENTATION_PLAN.md) nối reviewed
memory riêng của Agent và shared group qua `memory_repository.py`, ba actor
memory tools và `AgentMemoryPanel.tsx`. Chủ sở hữu duyệt proposal, quản lý expiry/
delete/audit; skill không tự cấp quyền. Gói consolidation/resume/Dito/Research
chưa hoàn tất; không dùng lát cắt này để gọi toàn hệ100% hoặc xóa reference sớm.
Receipt mới tại [review mục13](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#13-bộ-nhớ-agent-và-nhóm-có-duyệt-1211).
Hai repo đã có archive/verified restore bên ngoài GitHub; giữ local edits/ignored
data, chưa retirement. ERD generator bao phủ schema mới, API snapshot/Word/PDF
lịch sử vẫn cần tái xuất; không đánh dấu docs gate tổng PASS.

**Cập nhật 11/11:** [plan chính revision 3.3](IMPLEMENTATION_PLAN.md) hợp nhất
DeepTutor/OpenAgents/xiajiao thành UAG-00..08, giữ ranh giới actor và memory.
Đã nối phân công theo thành viên và ghim câu trả lời có provenance vào nhóm;
[review mục 12](agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md#12-hợp-nhất-ngữ-cảnh-nhóm-và-provenance-1111)
ghi receipt, module `group_whiteboard.py`, `GroupAnswerPin.tsx` và giới hạn.
`capture_agent_reference_provenance.mjs` lưu 22 hash nguồn, commit, ba giấy phép
và mapping đã làm/đề xuất; không phải backup hoặc proof đã port mọi capability.
Hai repo tham khảo chưa xóa; phải hoàn tất kế thừa và bảo toàn thay đổi local trước.

Ghim mục này khi làm dự án: plan xây mới, thiết kế và checklist cũ được đặt
cạnh nhau qua các liên kết dưới đây. Mỗi tài liệu chỉ có **một bản nguồn**;
không copy checklist sang thư mục mới làm hai bản tiến độ khác nhau.

| Mở khi cần | Tài liệu nguồn | Trạng thái / cách dùng |
|---|---|---|
| **Làm gì tiếp theo** | [Plan triển khai chính](IMPLEMENTATION_PLAN.md) | BUILD/VERIFY và bổ sung 11 việc LEARN-BE; xây trên `fe/` trước, nghiệm thu tổng sau |
| **Lát cắt Agent 09/11** | [Bàn giao implementation](agent-build-2026-11-09/README.md) | Agent Manager/configuration và typed source constraint; phạm vi, source tham khảo, kiểm thử và phần còn thiếu |
| **Repo tham khảo sau pull 10/11** | [Đối chiếu source mới](research/reference-repo-reviews/REFERENCE_REFRESH_2026_11_10.md) | DeepTutor/OpenAgents đổi lớn; cập nhật điều kiện trong plan, tách source mới khỏi container đang chạy |
| **Kiến trúc sẽ xây** | [Thiết kế tích hợp năm repo](research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md) | TARGET; giải thích runtime, knowledge, memory và Agent, không phải code đã có |
| **Checklist 644 mục cũ** | [Plan kiểm chứng 24/10](reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md) | Tạm dừng campaign; giữ ID/lịch sử, đối chiếu lại điều kiện sau nâng cấp |
| **Lỗi và phần thiếu cần giữ** | [Tổng hợp phát hiện giữa kỳ](reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md) | E/P/R/D/A; không bỏ quên khi xây mới hoặc lấy lỗi lịch sử làm lỗi hiện tại |
| **UI mới đã làm đến đâu** | [FE workspace changelog](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md) | Source/receipt của `fe/`; tách UI đã port khỏi capability BE còn TARGET |
| **Contract Chat đang dùng** | [Ma trận Chat](chat_modes_matrix.md) và [đợt gỡ mode](reports/acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md) | Một Chat thống nhất; không phục hồi hai mode cũ từ tài liệu tham khảo |
| **Kết quả kiểm lịch sử** | [Campaign nghiệm thu](reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md) | Đọc đúng snapshot; không dùng tổng lịch sử làm tiến độ kiến trúc mới |

Trình tự thường dùng: **Plan triển khai → Thiết kế → Source → Checklist nghiệm thu**.
Các hồ sơ ngày cũ giữ nguyên vị trí để không hỏng liên kết, manifest và công cụ
kiểm chứng. Tài liệu kế hoạch mới phải xuất hiện ở bảng này và dẫn ngược về đây.

**Ưu tiên xây mới, 02/11:** [Plan triển khai revision 2.0](IMPLEMENTATION_PLAN.md)
là thứ tự làm việc cho Agent cấu hình từ DB và Chat cộng tác trên `fe/`.
Xây từng lát cắt Agent → Chat → cộng tác → memory/knowledge → đa phương thức →
learning/research trước; E2E tổng và đối sánh sau tích hợp. Tạm dừng chiến dịch
644 mã cũ, không coi 210 PASS lịch sử là mức hoàn thành hệ thống mục tiêu.

**Chat thống nhất, 02/11:** chỉ giữ luồng Học liệu + AI; đã bỏ hai chế độ nguồn
riêng ở giao diện/API/runtime. Xem [ma trận hiện hành](chat_modes_matrix.md) và
[báo cáo thay đổi](reports/acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md).
Báo cáo giữa kỳ đang dùng bản V6 tại [mục lục báo cáo](reports/midterm/README.md);
V5 và các receipt có ngày là snapshot trước thay đổi, không tự cập nhật theo source.

**FE hiện hành:** [cách chạy `fe/`](../fe/README.md) và
[phạm vi/ma trận kiểm chứng](research/reference-repo-reviews/FE_WORKSPACE_IMPLEMENTATION_2026_11_02.md).
Từ 09/11, Compose mặc định phục vụ bản tĩnh `fe/` tại 5173; dev tại 5174.
Thư mục `frontend/` đã xóa; cấu hình còn lại đã chuyển vào `fe/` theo yêu cầu. Xem
[báo cáo gỡ mã cũ](reports/acceptance/LEGACY_FRONTEND_REMOVAL_2026_11_09.md).
[Gate gỡ FE cũ](reports/acceptance/FE_STATE_CACHE_RETIREMENT_REVIEW_2026_11_09.md)
ghi rõ phần đã kiểm và phần chưa đạt; không chứng nhận các năng lực TARGET.

**Học liệu 03/11:** `fe/` thay trang Kho bằng cây nhãn/file trong sidebar Chat;
giữ xóa hàng loạt, tóm tắt danh mục cũ và mở nhiều tab file trong Reader.
Xem [changelog mục 23 và receipt](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md#23-học-liệu-theo-nhãn-và-mở-nhiều-file-0311).

1. [Trạng thái và ma trận đối chiếu tài liệu](DOCUMENTATION_STATUS.md): contract
   hiện tại, những sai lệch đã sửa, phạm vi audit và các gate còn mở.
2. [Cài đặt và vận hành](INSTALLATION.md): Docker, dependency, cấu hình và safety.
3. [Kiến trúc hệ thống](SYSTEM_ARCHITECTURE_DIAGRAM.md) và [10 flow UML](uml/README.md).
4. [Báo cáo nghiệm thu và lịch sử](reports/README.md): luôn đọc đúng ngày/phạm vi.
5. [Báo cáo giữa kỳ Dự án CNTT](reports/midterm/README.md): Word/PDF hai thành viên,
   theo mẫu trình bày, trọng tâm đa tác tử/đa phương thức/quyết định cá nhân.

## Tài liệu kỹ thuật chuẩn

| Miền | Tài liệu sở hữu |
|---|---|
| API, ACL và request/response | [API Reference](API_REFERENCE.md); [bảng API Word đầy đủ](specifications/API_TABLES_FULL_VI.docx) và [bộ đặc tả](specifications/README.md) |
| Use Case và đặc tả nghiệp vụ | [54 UC Word](specifications/USE_CASE_SPECIFICATIONS_VI.docx), [Markdown](specifications/USE_CASE_SPECIFICATIONS_VI.md) và [13 sơ đồ tiếng Việt](specifications/diagrams/README.md) |
| Schema PostgreSQL/migration | [ERD](ERD_DIAGRAM.md) |
| Upload/OCR/ASR/native image/table | [Preprocessing](DOCUMENT_PREPROCESSING_PIPELINE.md) |
| Provider/model/key/account/Auto | [Auto Model Router](AUTO_MODEL_ROUTER_ARCHITECTURE.md) |
| Chat thống nhất/Send/Edit/SSE/citations | [Ma trận Chat](chat_modes_matrix.md) |
| Bốn Agent/P0-P3/learner/approval | [Kiến trúc Agent](FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md) |
| Lịch sử hardening/recovery Agent | [Agentic Audit](AGENTIC_RUNTIME_AUDIT.md); các mục có ngày là snapshot |
| Memory/notebook/graph | [Memori Guide](MEMORI-FRONTEND-GUIDE.md) |
| Kịch bản kiểm hồi quy | [Manual Chat Test Plan](MANUAL_CHAT_TEST_PLAN.md) |
| File/class/function hiện có | [Codebase Inventory](CODEBASE_INVENTORY.md), sinh từ source |
| Bài toán, dataset, baseline và metric | [Protocol nghiên cứu](RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md) |
| Công cụ và lệnh evaluation | [Evaluation README](../server/evaluation/README.md) |

Study generation/practice/export dùng [API Reference](API_REFERENCE.md#study-artifacts)
và [Flow 09](uml/09_study_tasks_full_flow.puml), không thêm một kiến trúc Study trùng lặp.
PNG xem nhanh nằm cùng PUML trong `uml/`; PUML mới là nguồn chỉnh sửa.

**Hình chèn báo cáo:** [thư viện xem trước](uml/report/index.html),
[Word tiếng Việt](uml/report/report_figures_vi.docx), [PDF A4](uml/report/report_figures.pdf).
Bản vector giữ đủ 10 flow; hình chính báo cáo được chia miền và ERD plate để
không phải thu nhỏ chữ. [Hướng dẫn](uml/report/README.md) phân biệt bản tóm tắt
với flow/ERD đầy đủ và cách sinh lại.
Hiện có 28 hình tiếng Việt theo miền / góc nhìn, ERD một ảnh toàn bộ và
[bảng rà soát loại sơ đồ](uml/report/DIAGRAM_TYPES.md).
[ERD mục tiêu telemetry](uml/targets/README.md) chỉ là đề xuất để nối bốn bảng
chưa dùng; không được dùng thay ERD runtime.

## Hồ sơ và tham khảo

- [Nghiệm thu hiện hành](reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md),
  [chiến dịch](reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md),
  [Study follow-up 26/10](reports/acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md).
- [Tiến độ tuần, báo cáo lịch sử, Word/ZIP/workbook](reports/README.md).
- [Protocol quyết định, hướng dẫn đánh giá và tài liệu tham khảo](research/README.md).
- [Kế hoạch FE workspace học tập thống nhất](research/reference-repo-reviews/FRONTEND_UNIFIED_WORKSPACE_PLAN_2026_11_02.md):
  khảo sát source và lộ trình toàn dự án, **TARGET chưa triển khai**, không thay contract runtime.
- [Danh mục mọi tệp](DOCUMENTATION_CATALOG.md), gồm cả binary và snapshot.
- [Ánh xạ đường dẫn/SHA-256 trước và sau bố trí](documentation_manifest.json).

## Quy tắc duy trì

- Source, migration và contract thực thi quyết định khi tài liệu khác nhau.
- Cập nhật tài liệu sở hữu miền và flow tương ứng khi sửa behavior; không chỉ đổi ngày.
- Báo cáo có ngày giữ nguyên kết quả thất bại/thành công và giới hạn. Retry ghi receipt mới.
- Không cộng test/subcheck thành mã nghiệm thu; không lấy script DONE thay MP3/MP4.
- Mẫu Word, ZIP, ảnh và số liệu cũ là snapshot, không tự tái sinh thành kết quả mới.
- Chạy `python scripts/generate_codebase_inventory.py`, rồi
  `python scripts/maintain_documentation.py --catalog --check` sau khi cập nhật.
  Lệnh cuối kiểm file/link nội bộ và bảo toàn hồ sơ, không thay test runtime hay benchmark.
- Không commit credential, prompt nhạy cảm hoặc artifact dữ liệu cá nhân khi gom tài liệu.

Nội dung hai mục lục trước khi rút gọn được giữ trong
[history](reports/history/DOCUMENTATION_INDEX_2026_10_26.md), không bị xóa.

## Cập nhật FE

[Báo cáo tổng hợp Workspace, Sổ tay DeepTutor và Studio trong Chat](research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md)
ghi các thay đổi UI trong `fe/`, URL tương thích và phạm vi kiểm thử. Không
coi các receipt lịch sử của `frontend/` là nghiệm thu lại UI hiện hành.
