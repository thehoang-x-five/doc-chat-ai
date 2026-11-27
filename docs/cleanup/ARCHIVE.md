# Kho Lưu Tài Liệu

Tài liệu cũ đã được sao lưu ngoài cây source trước khi dọn. Bộ docs hiện
hành bắt đầu từ [README](../README.md); không dùng snapshot giữa kỳ hoặc
thiết kế mục tiêu để mô tả ứng dụng đang chạy.

## Vị Trí

Bản sao đầy đủ trước khi tái cấu trúc:

```text
C:\Users\THINKPAD\Documents\TheDocAI_Submission_Backup_2026_11_26\docs_restructure_20261126_154943\docs-before
```

[Danh sách tệp lưu trữ và SHA-256](archived_docs.json) ghi đường dẫn ban đầu,
đường dẫn tương đối trong backup và số byte. Ghép thư mục cha của
`docs-before` với trường `backup_relative_path` để tìm một tệp cụ thể.

Trước khi dọn đã kiểm tra bản sao 3.263 tệp và hash từng tệp thuộc danh sách
2.626 tệp lưu trữ. Ba tệp protocol/nhãn đánh giá hữu ích trong
[research](../research/README.md) đã được giữ lại ở bộ hiện hành.
Ma trận Excel [THEDOCAI_PAPER_REVIEW_MATRIX.xlsx](../research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx)
đã được khôi phục nguyên bản vào `docs/research/`; bản gốc trong backup vẫn giữ
để đối chiếu checksum. Danh sách lưu trữ ghi thao tác ban đầu, không có nghĩa
mọi tệp trong đó vẫn vắng mặt ở bộ hiện hành.
Các thư mục nhật ký triển khai, giữa kỳ, đề cương, weekly, báo cáo lịch sử,
thiết kế mục tiêu, sơ đồ cũ và đặc tả cũ không còn là tài liệu active.

## Liên Kết Lịch Sử

Liên kết mang fragment `archived-...` dẫn tới tệp cũ có trong danh sách.
Đường dẫn gốc được lưu tại `cleanup/link_relocations.json`; fragment là
mã tra cứu, không phải tuyên bố tệp cũ vẫn nằm trong repo.

Liên kết mang fragment `unavailable-...` là tham chiếu đã thiếu ngay trong
bộ docs trước khi dọn, không phải kết quả test mới hay tệp vừa bị xóa.
Danh sách ghi rõ điều đó; không tạo dữ liệu thay thế giả để làm đẹp audit.

Word/PDF cuối kỳ và hướng dẫn chuyên sâu được giữ nguyên bytes. Bản Markdown
có thể đổi đường dẫn điều hướng, nhưng không đổi verdict hoặc số liệu gốc.
Snapshot hình/dữ liệu nhúng báo cáo giữ nguyên theo manifest báo cáo.

## Các Lần Dọn Trước

[Biên bản dọn source](CLEANUP_2026_11_26.md) và
[danh sách CSV](CLEANUP_FILES_2026_11_26.csv) ghi thao tác ở các lượt trước.
Chúng không thay thế danh sách lưu trữ docs ở trên.

<!-- archive-link-index -->

## Chỉ Mục Tham Chiếu

Các mục sau giữ đường dẫn gốc; trạng thái thiếu có từ trước không được tính là tệp đã sao lưu.

<a id="archived-0e6f7d2fe7b791ed"></a>

- Đã lưu ngoài repo: `docs/reports/history/LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md`.

<a id="archived-0efe62daa253ec28"></a>

- Đã lưu ngoài repo: `docs/agent-build-2026-11-13/WORKSPACE_TEST_CONTINUATION_2026_11_16.md`.

<a id="archived-0fed7a8c99188b15"></a>

- Đã lưu ngoài repo: `docs/agent-build-2026-11-13/NATURAL_SOURCE_RESPONSES_2026_11_16.md`.

<a id="archived-112ace9557fa6bbd"></a>

- Đã lưu ngoài repo: `docs/reports/midterm/README.md`.

<a id="archived-12eac5d2b0e0b98b"></a>

- Đã lưu ngoài repo: `docs/reports/midterm/TONG_HOP_PHAT_HIEN_VA_DE_XUAT_2026_10_28.md`.

<a id="archived-259de8eed74f8c8a"></a>

- Đã lưu ngoài repo: `docs/agent-build-2026-11-13/AGENT_PROFILE_UI_2026_11_21.md`.

<a id="archived-3122cb895fdd69ed"></a>

- Đã lưu ngoài repo: `docs/agent-build-2026-11-13/SHARED_TURN_RUNTIME_2026_11_14.md`.

<a id="archived-377ce8226efd1bc9"></a>

- Đã lưu ngoài repo: `docs/chat_modes_matrix.md`.

<a id="archived-535a8b38dc316da3"></a>

- Đã lưu ngoài repo: `docs/agent-build-2026-11-13/HUHUHU_WORKSPACE_TEST_2026_11_16.md`.

<a id="archived-61eeef5c0011ce91"></a>

- Đã lưu ngoài repo: `docs/research/reference-repo-reviews/FE_WORKSPACE_IMPLEMENTATION_2026_11_02.md`.

<a id="archived-6b238dddc8f8779e"></a>

- Đã lưu ngoài repo: `docs/reports/history/CLOUDFLARE_FIVE_MODEL_VALIDATION_2026_10_14.md`.

<a id="archived-6cb2cb417301a6ac"></a>

- Đã lưu ngoài repo: `docs/research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md`.

<a id="archived-6e3399d70e390085"></a>

- Đã lưu ngoài repo: `docs/agent-build-2026-11-13/DOCUMENT_FILES_2026_11_22.md`.

<a id="archived-6ebdb5a5337654f3"></a>

- Đã lưu ngoài repo: `docs/research/reference-repo-reviews/INTEGRATED_UPGRADE_ARCHITECTURE_2026_11_02.md`.

<a id="archived-6fd7311a84f5e153"></a>

- Đã lưu ngoài repo: `docs/agent-build-2026-11-13/AGENT_NOTEBOOK_COMPLETION_2026_11_21.md`.

<a id="archived-a1086fa9a4c4f5ac"></a>

- Đã lưu ngoài repo: `docs/READ_FIRST_CURRENT_WORK.md`.

<a id="archived-ce0c56bd49075291"></a>

- Đã lưu ngoài repo: `docs/reports/submission/SUBMISSION_STATUS_2026_10_23.md`.

<a id="archived-e12970247013fd96"></a>

- Đã lưu ngoài repo: `docs/MO_TA_CHI_TIET_DE_TAI_THEDOCAI_2026_11_16.md`.

<a id="unavailable-0e654f30a8b88a51"></a>

- Đã thiếu trước đợt dọn docs: `server/tests/notebook_assistant/test_surface_workflows.py`.

<a id="unavailable-1e939f703510e023"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round1/20261024_round1/summary.json`.

<a id="unavailable-1fc4a077c3d6b3a9"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/current_image_safety.xml`.

<a id="unavailable-26ff952732545cfd"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round1/20261024_round1/learning_offline/independent_artifact_audit_v2.json`.

<a id="unavailable-2a0006d660d2d9a4"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/otp_historical_counterexample.json`.

<a id="unavailable-3279230cd15bbcdc"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round3/20261024_patch_image_regression/python_dependency_triage.json`.

<a id="unavailable-36acf5c55904f4e0"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_campaign/20261101_to255_review_v1/review.json`.

<a id="unavailable-37a0eb39800dbf76"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round1/20261024_round1/api/mail_receipt.json`.

<a id="unavailable-3957f2162d79fc3d"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round3/20261024_security_identity/deployment_receipt.json`.

<a id="unavailable-3e46ff741289a57b"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_campaign/20261101_to200_review_v2/review.json`.

<a id="unavailable-4a11098624a66d7b"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/api_recreated/api.json`.

<a id="unavailable-6d002de178c7ffd6"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_campaign/20261025_three_batches/case_ledger.json`.

<a id="unavailable-6f1b488627ccf54d"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round3/20261024_workspace_regression/receipt.json`.

<a id="unavailable-7351296a5cdf536d"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/full_flow_55/20261024_round1_browser/probe.json`.

<a id="unavailable-76f677832c1d0702"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round3/20261024_closeout/case_ledger.json`.

<a id="unavailable-908821fe1874bd4b"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round1/20261024_round1/case_ledger.json`.

<a id="unavailable-9b474949fb0ea078"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/summary.json`.

<a id="unavailable-a3f72dcd9c53dd2a"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_campaign/20261101_to170_review_v3/review.json`.

<a id="unavailable-ac3be161f4318c5b"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/case_ledger.json`.

<a id="unavailable-b23970cbf45f05ad"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/carry_forward_impact_review.json`.

<a id="unavailable-b280d27f7019d7e4"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/python_dependency_triage.json`.

<a id="unavailable-be72a3725d9e8f08"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_campaign/20261025_three_batches/case_ledger.csv`.

<a id="unavailable-c5a4420bd46dc5f0"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round3/20261024_identity_browser_v8/probe.json`.

<a id="unavailable-cdfa06f82236768f"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round1/20261024_round1/contracts_cli_retry/backend.xml`.

<a id="unavailable-cec5781fe2f8f8a4"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round3/20261024_workspace_after/api.json`.

<a id="unavailable-e30fecb86a283338"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round2/20261024_safety_fix/smtp_accept_receipt.json`.

<a id="unavailable-efa651896f8b9ae3"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_round1/20261024_round1/api/api.json`.

<a id="unavailable-f099daf567dfb846"></a>

- Đã thiếu trước đợt dọn docs: `server/evaluation/results/final_verification_campaign/20261025_product_fix_batch/review.json`.
