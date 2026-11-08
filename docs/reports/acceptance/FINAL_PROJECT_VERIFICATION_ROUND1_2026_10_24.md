# Kiểm chứng toàn dự án: lượt 1

**Ngày:** 24/10/2026. **Kết luận:** chưa đạt nghiệm thu sản phẩm.

Theo [plan 1.1](FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md). Chỉ tích case
đáp ứng đủ tiêu chí đã chốt; subcheck hoặc test contract đạt không tự đóng case
LIVE/BROWSER/HUMAN. Lượt này không sửa product code hoặc hạ tiêu chí để pass.

## 1. Kết quả checklist

| Trạng thái | Số mã / 644 | Dấu tích |
|---|---:|---|
| PASS đủ tiêu chí của mã | 13 | Có |
| FAIL, gồm ca liên quan và gate | 8 | Không |
| BLOCKED do thiếu điều kiện/gate | 385 | Không |
| NOT_RUN hoặc mới kiểm được một phần | 238 | Không |

Tám mã FAIL không phải tám lỗi độc lập. Có ba nhóm vấn đề bên dưới.
Không cộng số unit test, request hay screenshot thành số mục sản phẩm đạt.

## 2. Vấn đề đã xác nhận

1. **S0: vượt quyền danh mục tài liệu.** Outsider đọc được danh mục của workspace
   khác; viewer và outsider sửa được tên, thay đổi thực sự được lưu DB. Ba ca
   tái hiện trả HTTP 200. Kiểm tại `server/app/api/v1/categories.py`, đặc biệt
   list/update. Đã khôi phục tên fixture bằng owner, không đụng danh mục cá nhân.
   Các mã lỗi: `ACL-05`, `ACL-07`, `KB-02`, `SEC-02`; `GATE-A` và `GATE-E` chưa đạt.
2. **Gửi OTP thật thất bại.** Một yêu cầu `email_verify` tới hộp thư được người dùng
   cho phép trả HTTP 503. Không đổi tài khoản/mật khẩu, không lưu OTP và không
   gửi lặp. `MAIL-02` FAIL; chưa xác định nguyên nhân SMTP từ phép kiểm này.
3. **Dependency audit chưa sạch.** `npm audit --omit=dev` báo một High ở Zod,
   advisory `GHSA-mrhx-c7xc-m3w5`. `SEC-12` FAIL. Chưa chứng minh khả năng khai thác
   từ xa; không tự nâng major hoặc đổi lockfile giữa lượt đo. Python dependency
   scan chưa được chạy trong lượt này.

## 3. Đã kiểm được gì

- **API thật:** 51 subcheck đạt, 3 subcheck ACL danh mục lỗi. Đã kiểm đăng ký,
  đăng nhập, logout, refresh đồng thời một lượt, owner/editor/viewer/outsider,
  thu hồi membership, chặn non-admin và một số upload âm tính. Không phải 54
  ca checklist hoàn chỉnh; ví dụ refresh race chưa đủ ba lượt theo plan.
- **Backend:** 1.483 passed, 1 skipped, 0 failed trên DB thử riêng. Ca bỏ qua là
  export podcast live cần bật opt-in. Fresh migration, schema check và
  downgrade một bước/upgrade đều đạt; dữ liệu fixture được giữ nguyên.
- **Frontend:** TypeScript, ESLint và production build đạt; 43/43 Node tests đạt.
  Browser thật mở 8 route trên desktop/mobile, tổng 16 lượt đạt trong phạm vi
  ready/empty. Có login/logout, manual artifact, mở/xóa có xác nhận/tải Markdown,
  theme và ngôn ngữ. Chưa phủ mọi state, breakpoint hoặc 16 tác vụ sinh bằng AI.
- **Môi trường:** 13 service healthy; Torch `2.13.0+cpu`, không có CUDA packages;
  backend/Celery dùng chung image. Readiness có `evaluation_service=false`
  ở dependency tùy chọn; health không chứng minh quota hoặc email hoạt động.
- **Replay quyết định học:** 16.857 dòng, 587 learners, 12 skills; split theo
  người học. Đã tính lại sáu predictor và kiểm train-only/prefix để tránh lộ
  tương lai. Đây là example subset đã xem trước, không phải test xác nhận mới.
  32/32 ràng buộc development đạt không chứng minh chất lượng sư phạm hoặc
  learning gain, không thay expert review.

Chỉ tích `ENV-01/06/08/09/11`, `SETUP-03`, `AUTH-11` và `LEARN-01` đến `LEARN-06`.

## 4. Phạm vi còn mở và lượt tiếp theo

Theo thứ tự đã chốt, gate A thất bại nên chưa chạy nghiệm thu mới các luồng
upload hợp lệ → xử lý/index → Chat/Agent/Study/Memory/journey phụ thuộc. Không
dùng kết quả lịch sử để tích thay. OAuth consent, scanner production, fault/load,
benchmark chính thức và người chấm độc lập cũng chưa hoàn tất.

Lượt tiếp theo cần sửa ACL toàn bộ family danh mục, xử lý gửi OTP và kiểm tương
thích bản vá Zod; thêm regression rồi mở run ID/source snapshot mới. Sau khi
gate đầu đạt mới tiếp tục các luồng phụ thuộc. Lượt 1 **không sửa product code,
không restart Docker, không thay tiêu chí/gold và không xóa lỗi để làm đẹp số**.

## 5. Bằng chứng và tài nguyên giữ lại

- [Sổ kết quả đủ 644 mã](../../../server/evaluation/results/final_verification_round1/20261024_round1/case_ledger.json)
  và [summary máy đọc](../../../server/evaluation/results/final_verification_round1/20261024_round1/summary.json).
- [API/ACL](../../../server/evaluation/results/final_verification_round1/20261024_round1/api/api.json),
  [gửi email](../../../server/evaluation/results/final_verification_round1/20261024_round1/api/mail_receipt.json),
  [JUnit](../../../server/evaluation/results/final_verification_round1/20261024_round1/contracts_cli_retry/backend.xml),
  [browser](../../../server/evaluation/results/full_flow_55/20261024_round1_browser/probe.json).
- [Audit replay độc lập](../../../server/evaluation/results/final_verification_round1/20261024_round1/learning_offline/independent_artifact_audit_v2.json).
  Lỗi gọi Alembic ban đầu và giả định prior sai của script kiểm độc lập đều giữ
  trong evidence; sửa cách gọi/kiểm rồi chạy lại riêng, không sửa benchmark.

Commit gốc `df456503`; hash app + evaluation runner trước/sau API không đổi.
Snapshot rộng hơn của host được chụp sau API/browser, không tuyên bố đã khóa
toàn cây từ đầu. Ổ C còn khoảng 5 GB nên không chạy batch media lớn.

Workspace acceptance giữ lại: `49aac1df-cd83-430d-967f-f04af0e881a5`;
isolation: `45ca45a5-977e-4332-9dfc-af21aaf82097`;
learner trống: `e4a8e9fd-df4e-4a3f-a556-97cbd51529ab`.
Chúng thuộc account thử, không tự cấp quyền vào account cá nhân. Browser đã dọn
workspace/fixture riêng của probe và logout. DB thử `thedocai_acceptance_20261024_r1`
được giữ; không xóa volume hoặc chạy migration trên DB sản phẩm.
