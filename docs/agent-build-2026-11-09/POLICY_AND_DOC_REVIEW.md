# Rà soát tài liệu và chính sách thiếu nguồn — 09/11/2026

Điều hướng: [kế hoạch chính](../IMPLEMENTATION_PLAN.md) · [mục lục tài liệu](../README.md).

## Kết luận về câu hỏi không tìm được tài liệu

**Plan đã quy định cách xử lý.** Đây không phải quyết định mới suy ra từ repo tham khảo.
Trong `IMPLEMENTATION_PLAN.md`, mục 1 (dòng 24–28 tại thời điểm bắt đầu lượt):
Chat vẫn là một luồng Học liệu + AI; yêu cầu chỉ dùng nguồn phải thành ràng buộc
typed do server thực thi. Khi chưa có grant nguồn ngoài chỉ tìm trong scope nội bộ;
thiếu nguồn không cấp quyền web hoặc đổi model. Bảng hợp đồng mục 3, dòng 94:
source-only cấm factual fallback ngoài kho; giải thích chung phải phân biệt kiến thức
model chưa xác minh; web cần grant riêng. BUILD-53 quy định truy xuất nội bộ có giới hạn;
BUILD-70..74 quy định Research, consent và nguồn ngoài ở lát cắt sau.

| Tình huống | Cách xử lý theo plan |
|---|---|
| Yêu cầu chỉ dùng tài liệu kho; truy xuất đủ căn cứ | Trả phần được kiểm chứng, citation nguồn thật và đúng whitelist. |
| Yêu cầu chỉ dùng tài liệu kho; nguồn chỉ hỗ trợ một phần | Trả phần có căn cứ cùng giới hạn rõ; không từ chối toàn bộ máy móc. |
| Yêu cầu chỉ dùng tài liệu kho; sau budget vẫn không đủ bằng chứng | Báo chưa đủ bằng chứng trong phạm vi đã truy xuất, đề nghị bổ sung nguồn hoặc thu hẹp câu hỏi. Không khẳng định cả tài liệu không có nội dung đó. |
| Chat thường cho phép giải thích chung | Giữ Unified Hybrid; tri thức model không được giả thành dữ kiện lấy từ kho hoặc gắn citation giả. |
| Có nhu cầu tìm web/Deep Research | Chỉ triển khai khi có nguồn/provider/grant/consent/budget tương ứng; kho không có kết quả không tự cấp các quyền này. |

`docs/chat_modes_matrix.md` trước bản sửa này vẫn ghi structured source-policy là
nâng cấp riêng. Source trước sửa có fallback nội bộ trong
`chat_pipeline.py` (original query + step-back, một deadline chung), nhưng hết lượt
chỉ ghi `retrieval_fallback=exhausted`; PromptBuilder vẫn truyền
`allow_general_knowledge=True`. P3 đã có từ chối khi thiếu evidence, kiểm claim,
partial answer và lỗi tool khác với thiếu nguồn. Khoảng trống là ràng buộc typed
được truyền và kiểm xuyên suốt các đường gửi/sửa/khôi phục/công bố.

## Lát cắt được triển khai trong lượt này

Theo xác nhận scope của luồng chính, API thêm `source_constraint: "source_only" | null`,
mặc định `null`. Không phân loại ý định chỉ dùng nguồn bằng regex câu hỏi, không
khôi phục các mode đã xóa. Schema Send/Edit/Stream truyền field tới pipeline,
metadata, cache identity và ExecutionContext được lưu trong checkpoint.

Yêu cầu có constraint được đưa qua P3 sau safety chung, kể cả caller đề nghị tuyến
fast/rag/P0/P1/P2; metadata ghi tuyến P3 thực dùng và metadata yêu cầu giữ lựa chọn
ban đầu. Model cụ thể vẫn giữ nguyên. Hợp đồng hẹp này chỉ dành cho trả lời từ tài
liệu kho: ảnh đính kèm/tạo ảnh bị từ chối ở schema; learner-only, learner evidence
và hành động cá nhân hóa không được dùng để lấp chỗ thiếu tài liệu. P3 dùng retrieval
đa kênh trong RunBudget hiện có và bounded Critic replan; chưa triển khai toàn bộ
knowledge navigation/adaptive search BUILD-50..53 hoặc Research BUILD-70..74.

Không có evidence trả thông báo VI/EN xác định sẵn, không gọi provider để tự bịa
câu trả lời và không có citation. Lỗi retrieval/provider vẫn là lỗi thực thi.
Kết quả có evidence vẫn qua Critic. Finalizer kiểm constraint không bị đổi,
document selection/workspace/user, quyền membership và tài liệu còn active,
document của Chunk trước khi xuất bản thành công. Cache trả lời thường không
được dùng lại cho source-only; source-only luôn qua truy xuất/kiểm quyền hiện tại.
Hash prompt provenance phản ánh đúng system prompt thực gửi cho model.

Kiểm thực chạy và giới hạn cuối lượt nằm trong receipt của thư mục bàn giao này;
không đánh dấu BUILD-53/73 hoàn tất chỉ nhờ lát cắt constraint, không tăng ledger 644.

## Thứ tự tài liệu và mâu thuẫn đã nhận diện

- AGENTS.md mới nhất + source hiện hành quyết định khi các ghi chú UI cũ mâu thuẫn.
- Active plan revision 2.0 là thứ tự xây; AgentDefinition/revision/grants/membership
  đi trước addressed task collaboration. `fe/` là FE đích; không đổi deployment
  `frontend/`, port FE hiện tại hoặc origins.
- README phần Learning ở đầu vẫn mô tả Books/Mastery/Reading cũ; AGENTS và các bổ sung
  mới nhất trong plan đã bỏ Books/Reading khỏi Learning và chuyển hoạt động trái/
  vùng làm việc phải. Không lấy đoạn README cũ để phục hồi UI đã bỏ.
- Campaign 644 và báo cáo có ngày giữ nguyên như lịch sử. 210 PASS/3 FAIL/7 BLOCKED/
  424 NOT_RUN là snapshot trước Unified Chat, không phải tỷ lệ hoàn thành Agent mới.
- Báo cáo tuần, handoff, midterm V5 và các snapshot trước unified giữ nguồn/kết quả
  đúng ngày. V6 và contract hiện hành thắng các mô tả mode cũ.
- UML/specification exports, số bảng/FK trong hình và binary chỉ chứng minh artifact
  được tạo từ snapshot tương ứng; chưa thay thế kiểm DB đã migrate hoặc runtime.
- Telemetry targets nằm riêng dưới `uml/targets`, chưa phải persistence hiện có.

## Xiajiao: source tham khảo đã đối chiếu

Repo local: `C:/Users/thuyv/OneDrive/Tài liệu/GitHub/xiajiao`.
Commit đọc: `b0b391ddda5e81d3229840cd0f122a7ac5ce159e`; LICENSE: MIT.
Không sửa repo tham khảo và không sao chép source upstream trong lát cắt constraint.

Đã đọc `LICENSE`, `package.json`, `server/services/tools/call-agent.js`; đối chiếu
sections Agent CRUD/workspace files trong `server/routes/agents.js`, tool execution
trong `server/services/tool-engine.js`, group routing trong `server/services/chat.js`
và agent/group/message persistence trong `server/services/storage.js`.
Các review Xiajiao/OpenAgents hiện có được dùng để kiểm hướng tích hợp, không
thay source checkout hiện tại.

Xiajiao dùng Agent ID cho delegation, guard self-call và depth bound, group member
routing và tác giả hiển thị rõ. `call_agent` vẫn gọi `sendToLLM` đệ quy, target lấy
từ `store.localAgents`, nhiều cấu hình ở JSON/RAM; tool executor gọi registry handler
không phải permission envelope TheDocAI. Chỉ lấy ý tưởng addressed delegation/UX;
không nhập stack auth/storage, không copy recursive provider calls hoặc coi tool
allow-list trình bày là kiểm quyền executor đã đủ.

DeepTutor/OpenAgents được luồng khác trong cùng lượt kiểm source độc lập; xem
manifest/bàn giao tổng. Plan vốn đã nhắc DeepTutor, không chỉ hai repo còn lại:
mục 2 liệt kê DeepTutor cho shell/controller/guided learning và mục 6A nêu Dito,
note thread/block anchors/tools. Agent/chat thực của DeepTutor cần review riêng,
không suy đã port từ việc UI có diện mạo tương tự.

## Phạm vi đọc và giới hạn

Tại đầu lượt `docs/` có 1.069 tệp: 98 Markdown, 482 PNG, 123 PUML, 123 SVG,
103 JSON, 97 PDF, 22 DOCX và các receipt/export khác. Không tuyên bố đã xem
bằng mắt từng trang PDF/Word hoặc từng vùng của mọi ảnh sinh ra.

Đã đọc toàn active IMPLEMENTATION_PLAN và AGENTS; rà catalog/status/indexes,
full-text index các báo cáo acceptance/history/midterm/submission/weekly cùng
spec/UML Markdown; xem các đoạn contract, policy, trạng thái và giới hạn liên quan.
Bảng bên dưới ghi `indexed + sections`: file đã được đọc đầy đủ bằng công cụ để
lấy cấu trúc/tìm kiếm, còn đánh giá thủ công tập trung vào những sections nêu trên.
Đây là manifest đọc, không phải audit độc lập từng khẳng định lịch sử.

<!-- READING_MANIFEST -->

| File | SHA-256 (12 ký tự) | Ký tự UTF-8 | Phạm vi |
|---|---|---:|---|
| docs/IMPLEMENTATION_PLAN.md | 10fdf42ad187 | 48253 | Full review |
| AGENTS.md | a31b4a28912d | 81777 | Full review |
| docs/README.md | 0cc110177320 | 9143 | Indexed + sections |
| docs/DOCUMENTATION_CATALOG.md | e5425a3c9051 | 73216 | Indexed + sections |
| docs/DOCUMENTATION_STATUS.md | 18edbd00232d | 20329 | Indexed + sections |
| docs/chat_modes_matrix.md | 298080086ba6 | 6804 | Full review |
| docs/reports/acceptance/EMAIL_DELIVERY_CONFIRMATION_2026_10_24.md | ae5eaa9e8e32 | 1111 | Indexed + sections |
| docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md | e0c121504bfc | 44601 | Indexed + sections |
| docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md | 8bd6195df47c | 129337 | Indexed + sections |
| docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND1_2026_10_24.md | 5da168accc01 | 5572 | Indexed + sections |
| docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md | 544079bd8aff | 6072 | Indexed + sections |
| docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND3_2026_10_24.md | e7db7540531d | 4485 | Indexed + sections |
| docs/reports/acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md | f68ff6b55183 | 52517 | Indexed + sections |
| docs/reports/acceptance/UNIFIED_CHAT_REMOVAL_2026_11_02.md | 2af616ea7ce8 | 8865 | Indexed + sections |
| docs/reports/acceptance/VERIFICATION_PLAN_BEFORE_UNIFIED_CHAT_2026_11_02.md | 7e4967b8c26c | 127385 | Indexed + sections |
| docs/reports/history/CHAT_E2E_RECHECK_2026_10_07.md | 182fb89ef72f | 2321 | Indexed + sections |
| docs/reports/history/CHAT_MODES_MATRIX_BEFORE_UNIFICATION_2026_11_02.md | 40d5fa4842d3 | 38876 | Indexed + sections |
| docs/reports/history/CLOUDFLARE_FIVE_MODEL_VALIDATION_2026_10_14.md | 417a1f669114 | 5255 | Indexed + sections |
| docs/reports/history/COMPLEX_PROMPT_RUNTIME_AUDIT_2026_09_27.md | 05e9e48aaf1a | 4708 | Indexed + sections |
| docs/reports/history/CURRENT_PRODUCT_STATUS_2026_10_04.md | 759a8732c86b | 5318 | Indexed + sections |
| docs/reports/history/DOCUMENTATION_INDEX_2026_10_26.md | 5d46c3383f2f | 14977 | Indexed + sections |
| docs/reports/history/E2E_COMPARISON_2026_10_06.md | c35e2ee401d7 | 4819 | Indexed + sections |
| docs/reports/history/FULL_FLOW_55_RECHECK_2026_10_10.md | df4638d7060b | 9841 | Indexed + sections |
| docs/reports/history/FULL_FLOW_55_RECHECK_2026_10_14.md | ba0dd22efec3 | 9640 | Indexed + sections |
| docs/reports/history/FULL_FLOW_55_RECHECK_2026_10_18.md | e19f25db4b4c | 5232 | Indexed + sections |
| docs/reports/history/FULL_FLOW_55_TEST_MATRIX_2026_10_05.md | 6463a24150ce | 18078 | Indexed + sections |
| docs/reports/history/FULL_FLOW_FIX_REPORT_2026_10_19.md | 8a363dc17ed1 | 17164 | Indexed + sections |
| docs/reports/history/FULL_FLOW_TEST_AUDIT_2026_10_05.md | c49c7901fabe | 6567 | Indexed + sections |
| docs/reports/history/LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md | 908ad413fd56 | 5619 | Indexed + sections |
| docs/reports/history/LEGACY_DIAGRAM_EXPORTS.md | 07c246e8a082 | 520 | Indexed + sections |
| docs/reports/history/LESSON_EXPLAINER_FRAMES_2026_10_21.md | b15f558e1bfa | 10002 | Indexed + sections |
| docs/reports/history/LESSON_VIDEO_FIX_2026_10_21.md | 4728a3e60b5d | 5774 | Indexed + sections |
| docs/reports/history/LESSON_VISUAL_DIRECTION_2026_10_21.md | 1cb17b4f2328 | 6613 | Indexed + sections |
| docs/reports/history/PRODUCT_ACCEPTANCE_RECHECK_2026_10_20.md | d0f453475c25 | 14512 | Indexed + sections |
| docs/reports/history/PRODUCT_CLOSEOUT_PLAN_2026_10_20.md | e636f9405eab | 7768 | Indexed + sections |
| docs/reports/history/REPORTS_INDEX_2026_10_26.md | 9b6120e6a974 | 7416 | Indexed + sections |
| docs/reports/midterm/BAO_CAO_GIUA_KY_THEDOCAI.md | 30ca33d7ea72 | 138301 | Indexed + sections |
| docs/reports/midterm/GHI_CHU_RA_SOAT.md | e4f849c7c160 | 25764 | Indexed + sections |
| docs/reports/midterm/MIDTERM_BEFORE_UNIFIED_CHAT_2026_11_02.md | fa0f7cbb437f | 135717 | Indexed + sections |
| docs/reports/midterm/README.md | 5b452df6b6ab | 12962 | Indexed + sections |
| docs/reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md | 2e0a3773f088 | 51750 | Indexed + sections |
| docs/reports/README.md | 5dafe5fe56d9 | 3371 | Indexed + sections |
| docs/reports/submission/AI_ASSISTED_REVIEW_2026_10_21.md | 1250cbf8a1a7 | 5481 | Indexed + sections |
| docs/reports/submission/FINAL_HANDOFF_2026_10_21.md | 73719375c18b | 24836 | Indexed + sections |
| docs/reports/submission/FINAL_PROJECT_REPORT_2026_10_21.md | f5146b2f300c | 7194 | Indexed + sections |
| docs/reports/submission/SUBMISSION_README_2026_10_23.md | a7e88fd2dfb4 | 3194 | Indexed + sections |
| docs/reports/submission/SUBMISSION_STATUS_2026_10_23.md | 7eb70cd28946 | 10321 | Indexed + sections |
| docs/reports/weekly/WEEK_04_RESEARCH_PROGRESS_REPORT.md | b34ba7d1bf3a | 10990 | Indexed + sections |
| docs/reports/weekly/WEEK_05_RESEARCH_PROGRESS_REPORT.md | 0ff37fb7fd33 | 2859 | Indexed + sections |
| docs/reports/weekly/WEEK_06_RESEARCH_PROGRESS_REPORT.md | 37fd48a4111a | 2838 | Indexed + sections |
| docs/reports/weekly/WEEK_07_RESEARCH_PROGRESS_REPORT.md | 09ed2d94548e | 6430 | Indexed + sections |
| docs/reports/weekly/WEEK_08_COMPARISON_DIAGRAM.md | e7a8c5fef6d9 | 1563 | Indexed + sections |
| docs/reports/weekly/WEEK_08_RESEARCH_PROGRESS_REPORT.md | 0fe1e5143937 | 10441 | Indexed + sections |
| docs/reports/weekly/WEEK_09_RESEARCH_PROGRESS_REPORT.md | 7882ff1fead6 | 3477 | Indexed + sections |
| docs/reports/weekly/WEEK_10_RESEARCH_PROGRESS_REPORT.md | 0652974b42bb | 3604 | Indexed + sections |
| docs/specifications/API_TABLES_FULL_VI.md | aa7943ed8d66 | 41148 | Indexed + sections |
| docs/specifications/diagrams/README.md | c2ff467fdecc | 1657 | Indexed + sections |
| docs/specifications/README.md | 1aa51a5d0711 | 5570 | Indexed + sections |
| docs/specifications/USE_CASE_SPECIFICATIONS_VI.md | 9bfb65043800 | 94219 | Indexed + sections |
| docs/uml/README.md | 5b8b5b5f6d02 | 9041 | Indexed + sections |
| docs/uml/report/coverage.md | 1b479f4334ea | 13678 | Indexed + sections |
| docs/uml/report/DIAGRAM_TYPES.md | e0bdf29f05cf | 3199 | Indexed + sections |
| docs/uml/report/README.md | 3df36c1646e3 | 6480 | Indexed + sections |
| docs/uml/report/schema_dictionary.md | e3d577cc1ed3 | 51613 | Indexed + sections |
| docs/uml/targets/README.md | 6289c7c20704 | 7622 | Indexed + sections |
| docs/uml/targets/target_schema_dictionary.md | d2b1cca63475 | 52403 | Indexed + sections |
| docs/research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md | 3834aa4f7eff | 60559 | Indexed + sections |
| docs/research/reference-repo-reviews/XIAJIAO_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_02.md | 09603a1b6ec1 | 11937 | Indexed + sections |
| docs/research/reference-repo-reviews/OPENAGENTS_THEDOCAI_ARCHITECTURE_REVIEW_2026_11_02.md | 6800501277de | 17140 | Indexed + sections |

## Manifest source Xiajiao

| File | SHA-256 | Phạm vi |
|---|---|---|
| LICENSE | 199783a52e214de6ad23fa15d48b2a66d65bc8cae112b2645180cae3d993a1eb | Full review |
| package.json | f055909ffc532c03817ad89013c263590dc6e191f089105a0e28b01d40be0308 | Full review |
| server/services/tools/call-agent.js | 25b36631277a42fbad808b3cd224d843f42bbec2013a20d7cbb81b6189fb9fcb | Full review |
| server/routes/agents.js | 6e19d42a7055b58f8b810c72a2d6d3a1cde0d992b29a714c650acd26d75ca31c | Indexed + integration sections |
| server/services/tool-engine.js | 11cef15668550d8d511094b4d0e8fb80c198eefa8da17302726edbdc6596676c | Indexed + integration sections |
| server/services/chat.js | 4b5e5cd0c51f24e2be6e40820cd9db833fe73d02c6baca1e8e62e98b650504b6 | Indexed + integration sections |
| server/services/storage.js | 5010145c71005fe3f6a1a35defac4f70541ee8113f9e01ab28d3c3e2e485be8b | Indexed + integration sections |
