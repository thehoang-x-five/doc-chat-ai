# Evidence Nhóm Và Response15/11

Đây là bản copy portable từ các output local, đối chiếu SHA-256 trong
`manifest.json`. Không thay receipt lịch sử hoặc chứng nhận toàn UAG.
File test có ngày UTC14/11 vì phiên làm việc sau nửa đêm15/11 Asia/Bangkok.

- `backend-regression.xml`:705 kiểm backend, DB cách ly/provider doubles.
- `fe-unit.tap`:155 unit tests, không model hoặc API thật.
- `team-browser.json`:19 component/layout/activity/replay checks, synthetic data.
- `chat-browser.json`, `group-browser.json`, `lifecycle-browser.json`,
  `notebook-browser.json`: các regression browser có API/SSE doubles.
- `activity-http.json`:31 kiểm serving HTTP/DB/cursor/ACL/Stop bằng synthetic
  outbox, không sinh nội dung model; `lifecycle-http.json`:25 kiểm lifecycle.
- `deployment.json`, `package.json`: FE serving/caching/proxy/health và image/source
  fingerprints. Không chứng minh Google consent, live model quality hoặc SLO.
- `dark-*`/`light-*`: desktop1440/mobile390/320, response/code/actions/activity.
  Nội dung hoàn toàn synthetic, không phải câu trả lời model thật.

Các receipt lỗi ban đầu vẫn ở output local và được mô tả trong
[báo cáo phiên](../../../../../agent-build-2026-11-13/TEAM_CONTEXT_2026_11_15.md).
Chỉ copy receipt đạt đúng phạm vi; manifest lưu source hash của module được kiểm.
