# Header Chat Theo Ngữ Cảnh

Snapshot16/11/2026, Asia/Bangkok, tiếp nối yêu cầu bỏ icon thông tin nguồn.
Không ghi đè manifest/receipt của snapshot `../natural-source/`.

- `package-v2.json`: build local và image, source/bundle/index SHA-256;
  label `20261116-context-header-v2`, serving `http://localhost:5173`.
- `serving-browser.json`:43 kiểm tra đạt trên hội thoại QA đã lưu, phiên test
  riêng theo đúng owner đã xác nhận. Không API doubles, model turn mới hoặc
  kiểm Google consent. Archive được khôi phục và phiên test được revoke.
- `team-component-browser.json`:36 kiểm tra đạt, component thật nhưng dữ liệu/
  API doubles; không nhận chất lượng hội thoại/model/DB thật.
- `group-component-browser.json`:35 kiểm tra đạt, API/SSE doubles; kiểm hồ sơ,
  shared config, membership, pin, chuyển panel, mobile và CAS.
- `deployment-smoke.json`:14 kiểm tra HTTP/Nginx đạt.
- `group-profile-1440.png`, `group-answer-320.png`: hình phục vụ thực tế.

Report: [header và bộ nhớ](../../../../../agent-build-2026-11-13/CHAT_HEADER_CONTEXT_2026_11_16.md).
Gỡ icon/popover dưới câu trả lời, giữ kiểm chứng/citation. Header Chat dùng
Memori cá nhân, Agent mở bộ nhớ riêng, nhóm quản lý bộ nhớ chung trong hồ sơ.
Không triển khai thêm semantic recall, không sửa backend hoặc nhận parity100%.
