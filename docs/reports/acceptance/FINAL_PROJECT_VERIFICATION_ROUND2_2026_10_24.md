# Kiểm chứng lượt sửa an toàn ngày 24/10/2026

**Phạm vi:** xử lý các lỗi mở của lượt 1; không nghiệm thu lại mù quáng các mục
đã đạt, không tuyên bố đã hoàn tất toàn bộ dự án.

## 1. Đã sửa và kiểm lại

- **Quyền danh mục:** đọc cần membership; mọi mutation cần owner/editor.
  Gán category phải cùng workspace với tài liệu; counts/summary cũng lọc scope.
  API thật đạt **47/47 subcheck**, gồm outsider/viewer, thu hồi membership và
  owner/editor CRUD/gán/bỏ gán. Fixture tài liệu chỉ là metadata thử, không tính
  là upload/chunk/embedding thành công. Chưa đóng toàn bộ mã `KB-02` hay `SEC-02`.
- **SMTP:** bổ sung timeout, STARTTLS/implicit TLS đúng cổng, UTF-8, Message-ID,
  đóng socket và log không chứa thông tin xác thực. Gửi ở thread, có lease theo
  hộp thư để không báo gửi sớm khi hai request chạy đồng thời.
- **OTP:** phát hiện thêm marker xác minh cũ không ràng buộc với mã khi reset.
  Đã thay bằng hash theo email/intent, kiểm và consume nguyên tử trong Redis,
  giữ expiry và giới hạn thử; chặn dùng lại/race. Counterexample chỉ dùng Redis
  thử: hàm cũ chấp nhận mã không khớp, hàm mới từ chối. Không reset tài khoản thật.
- **Dependency frontend:** bỏ Zod không sử dụng, cập nhật bản vá dev phù hợp
  và override `postcss-selector-parser` 7.1.6. Audit npm production và toàn bộ
  đều **0 advisory** ở thời điểm kiểm; TypeScript/ESLint/build đạt.
- **Kho học liệu mobile:** sửa sidebar chiếm hết chiều ngang, cho filter wrap.
  Smoke cũ mở được trang nhưng bỏ sót nội dung bị che; đã thêm kiểm geometry
  và xác nhận lại desktop/mobile. Đây không phải chứng nhận mọi state FE.
- **File môi trường:** thêm ignore và bỏ theo dõi Git đối với `server/.env`,
  `frontend/.env`; hai file cục bộ và cấu hình SMTP mới còn nguyên. Đây là staged
  deletion khỏi index, chưa commit; không xóa file hoặc viết lại Git history.
  Nếu secret từng lên remote thì cần xoay khóa; chưa đóng `SEC-11` chỉ từ thao tác này.

## 2. Email sau khi cập nhật cấu hình

Sau khi người dùng cập nhật `server/.env`, đã recreate riêng backend, không
rebuild image hoặc restart worker. Một request `email_verify` lúc khoảng
**18:45 ngày 24/10, giờ Việt Nam/Thái Lan** trả 200, `already_sent=false`;
SMTP accept có Message-ID, public response không chứa OTP.

`MAIL-02` đạt ở mức gửi/SMTP accept. Người nhận đã xác nhận **thư trong Spam,
hiển thị bình thường**; `MAIL-03` đạt trong phạm vi giao thư/hiển thị. Xem
[xác nhận nhận thư](EMAIL_DELIVERY_CONFIRMATION_2026_10_24.md). Không ghi thành
Inbox, không đoán latency hoặc SPF/DKIM/DMARC và không thu mã OTP trong chat.

## 3. Bằng chứng và giới hạn

| Kiểm tra | Kết quả | Phạm vi |
|---|---:|---|
| Test tập trung trên đúng image hiện tại | 106 passed | Container thử tự xóa, DB thử/Redis 13; SMTP double trong test contract |
| API quyền danh mục | 47 passed | Account/workspace mới, DB kiểm mutation bị chặn |
| Browser smoke | 16 lượt trang | 8 route trên desktop/mobile, ready/empty/manual artifact |
| Browser layout Kho học liệu | 2 lượt | Desktop/mobile có kiểm vùng nội dung không bị che |
| npm audit production và dev | 0 advisory | Không bảo đảm vĩnh viễn không có lỗ hổng |

Không lấy **1.483 test lượt 1** làm kết quả chạy mới. Recreate backend làm mất
pytest được cài tạm trong container cũ; đã chạy bộ test bị ảnh hưởng bằng một
container `--rm` từ cùng image, chỉ cài test tools trong container thử. Backend
thật không bị cài pytest hoặc thay package trong quá trình kiểm này.

**Vấn đề mới cần xử lý:** scan read-only 247 distribution Python báo **149
advisory records ở 17 package**; đây là đối chiếu version, chưa chứng minh mọi
advisory đều khai thác được. Torch/torchvision CPU local versions không được
dịch vụ scan nhận diện. Các nhóm có cảnh báo gồm FastAPI/Starlette phụ thuộc,
multipart, JOSE, Pillow, Docling và một số package khác. Có gói chưa có bản vá;
phải kiểm reachability hoặc thay/gỡ chức năng dùng gói, không bỏ qua scan để tích.
Chưa nâng package Python trong lượt này vì cần giải tương thích, rebuild image
chung và kiểm lại các flow chịu ảnh hưởng. Không sửa lớp requirements nặng một
cách mù quáng hoặc chạy `pip --upgrade` trực tiếp trong backend đang phục vụ.

## 4. Checklist hiện tại và bước tiếp

**18 PASS, 2 FAIL, 379 BLOCKED, 245 NOT_RUN / 644 mã.** Giữ 13 mục cũ sau đánh
giá ảnh hưởng; thêm `MAIL-01`, `MAIL-02`, `MAIL-03`, `MAIL-09`, `MAIL-10`. Hai ca cuối dùng
negative/race harness với router/Redis thật; không thay xác nhận email thật.

`SEC-12` và `GATE-E` vẫn FAIL do dependency Python. Các mã ACL/KB rộng hơn đã
hết witness lỗi danh mục nhưng chưa đủ toàn bộ phạm vi nên chuyển sang kiểm
chưa đầy đủ, không tự tích. Gate A còn mở; chưa chạy mới full upload → index →
Chat/Agent/Study/journey, benchmark chính thức, expert review hoặc production load.

Tiếp theo: xử lý dependency Python theo batch tương thích và
hoàn tất identity/ACL còn thiếu trước khi mở các flow phụ thuộc. Mỗi batch có
source/config/evidence riêng; chỉ kiểm lại các mục bị ảnh hưởng, không xóa lỗi cũ.

## 5. Tra cứu

- [Checklist hiện hành](FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md),
  [sổ đủ 644 mã](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/case_ledger.json),
  [summary](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/summary.json).
- [API retest](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/api_recreated/api.json),
  [JUnit đúng image](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/current_image_safety.xml),
  [counterexample OTP](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/otp_historical_counterexample.json).
- [SMTP receipt](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/smtp_accept_receipt.json),
  [audit Python](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/python_dependency_triage.json),
  [review giữ kết quả cũ](../../../server/evaluation/results/final_verification_round2/20261024_safety_fix/carry_forward_impact_review.json).
