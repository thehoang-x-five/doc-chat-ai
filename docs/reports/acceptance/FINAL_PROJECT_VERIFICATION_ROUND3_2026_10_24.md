# Kiểm chứng identity, workspace và dependency: lượt 3

**Phạm vi:** lượt bắt đầu ngày 24/10, tiếp tục chốt ngày 25/10/2026 (UTC+7).
Đây là phần tiếp theo của checklist 644 mã, không phải chứng nhận hoàn tất dự án.

## 1. Đã sửa

- Chuẩn hóa email trong schema/service; chặn đăng ký trùng khác chữ hoa/khoảng
  trắng. JWT có claim sai kiểu bị từ chối, không phát sinh 500. Login không tìm
  thấy email vẫn kiểm hash giả để giảm khác biệt thời gian rõ rệt.
- Giới hạn login/register/refresh/OTP/reset bằng Redis nguyên tử; lỗi Redis trả
  503. Giữ header `Retry-After` qua bộ xử lý lỗi. Docker không mặc định tin XFF,
  kể cả từ loopback; audit phiên dùng IP do ASGI xác định.
- Bỏ ép con trỏ về cuối ở form tài khoản, cho chọn/sửa chữ bình thường. Login và
  đăng ký có chặn submit lặp. Sửa race khiến trang login bỏ sót cảnh báo logout
  thất bại nếu chuyển trang trước khi request kết thúc.
- Thêm thành viên nhận email chuẩn hóa; thêm đồng thời trả một 201/một 409.
  Đổi role của user chưa tham gia trả 404 thay vì 500. Kiểm DB sau request bị
  từ chối để xác nhận không mutation.
- Vá bảy thư viện Python qua `requirements-extra.txt`, không sửa requirements
  nền đóng băng. Backend và sáu worker đang dùng chung image vá; giữ tag image
  cũ để rollback, không xóa volume hoặc thay package trong container đang phục vụ.

## 2. Kết quả có bằng chứng

| Kiểm tra | Kết quả | Giới hạn |
|---|---:|---|
| Hồi quy toàn backend trên image cũ | 1.549 passed, 2 skipped | Snapshot trước vá dependency và sửa membership cuối; không gọi là full suite của bản cuối |
| Image vá: nhóm ảnh hưởng | 275 passed, `pip check` đạt | DB/Redis thử; chưa bao gồm sửa membership sau đó |
| Hồi quy membership/identity cuối | 147 passed | Image vá, source không đổi trong lượt chạy |
| Identity API trên image đã triển khai | 27/27 | Refresh race ba lượt, token sai, inactive và schema; không OAuth/mail thật |
| Workspace API sau sửa | 51/51 | Trước sửa 48 đạt/3 lỗi; bốn account thử, DB kiểm mutation |
| Browser identity cuối | 19/19 | Form thật, reload, role, logout lỗi có delay, Back/deep link/đổi user |
| Frontend | TypeScript, ESLint, build đạt | Không thay nghiệm thu mọi state của mọi trang |
| Python advisory scan image vá | 109 records / 11 package | Trước vá 149/17; là đối chiếu version, không phải số lỗi đã khai thác |

Browser có **một phản hồi 429 giả lập được gắn nhãn riêng** để kiểm hiển thị lỗi;
giới hạn HTTP/Redis thật, chống XFF giả và tự hồi phục sau hết cửa sổ có receipt
khác. Không dùng phản hồi giả thay bằng chứng server enforcement.

Lượt thử nâng rộng FastAPI/Starlette/Docling/Pillow **không được triển khai**:
`pip check` phát hiện Surya yêu cầu Pillow <11; test kiểm route còn phụ thuộc
cấu trúc router cũ. Đã sửa test để kiểm OpenAPI thực, không bỏ phép kiểm route.
Build đầy đủ bị dừng khi mất cache OS; dùng helper `Dockerfile.security-patch`
trên digest CPU đã lưu. Cài mới vẫn phải dùng Dockerfile chính.

## 3. Checklist và phần tiếp theo

**31 PASS, 2 FAIL, 379 BLOCKED, 232 NOT_RUN / 644 mã.** Thêm 13 mã:
`AUTH-01..06`, `AUTH-08`, `AUTH-09`, `AUTH-12`, `AUTH-18`, `AUTH-19`,
`ACL-03`, `ADMIN-01`. Không cộng các test/subcheck thành số mã đạt.

`SEC-12`/`GATE-E` chưa đạt vì dependency còn advisory; CPU Torch/torchvision vẫn
không được dịch vụ audit nhận diện. `ACL-04` chỉ kiểm một phần vì chưa nghiệm
thu concurrency chuyển ownership ở admin. Gate A vẫn mở; OAuth thật, reset qua
hộp thư thật, thu hồi khi SSE/job đang chạy, upload/Chat/Study mới và benchmark
độc lập chưa được phép ghi thành đạt từ lượt này. Các kết quả nghiên cứu cũ
được giữ đúng snapshot, không gọi là thực nghiệm mới sau vá dependency.

## 4. Tra cứu

- [Checklist](FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md),
  [sổ 644 mã và summary](../../../server/evaluation/results/final_verification_round3/20261024_closeout/case_ledger.json).
- [API workspace sau sửa](../../../server/evaluation/results/final_verification_round3/20261024_workspace_after/api.json),
  [hồi quy cuối](../../../server/evaluation/results/final_verification_round3/20261024_workspace_regression/receipt.json),
  [browser cuối](../../../server/evaluation/results/final_verification_round3/20261024_identity_browser_v8/probe.json).
- [Scan Python](../../../server/evaluation/results/final_verification_round3/20261024_patch_image_regression/python_dependency_triage.json),
  [image đã triển khai](../../../server/evaluation/results/final_verification_round3/20261024_security_identity/deployment_receipt.json).
