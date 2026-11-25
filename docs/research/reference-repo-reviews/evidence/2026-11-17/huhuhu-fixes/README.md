# huhuhu - Fixes17/11

Workspace `322ee8a9-ddc2-445d-9f71-af0b9f91829b`; owner đã xác nhận52300065.
Không xóa lại phòng hoặc sửa corpus/Agent config trong lượt này.

- `baseline-live-24.json`:16/11,10/24 đạt, giữ14 raw fail.
- `live-v2-6.json`:17/11 đầu,3/6 đạt; metadata3/3,CSV0/3.
- `live-v3-9.json`:source cuối,9/9 metadata/CSV/partial trên Chat/direct/group;
  actual model3.1 cả9 lượt,0 active run và session revoked.
- `regression-243.xml`, `regression-77.xml`, `anchors-11.xml`:các lát cắt
  trước source cuối; có overlap, không cộng thành số test độc lập.
- `regression-v4-failure.xml`:38 đạt/1 fail do test double chưa nhận tham số mới.
- `source-final-87.xml`:87 đạt sau cập nhật chữ ký double, không nới assertions.
- `idle-*.json`:guard trước/sau nạp source và sau live,0 runs/jobs/tasks ở6 worker.
- `browser-raw-markdown-timeout.json`:0 checks rồi timeout do raw backticks.
- `browser-metadata-28.json`:28 đạt sau dùng plain text từ parser Markdown.
- `browser-csv-chip-timeout.json`:16 đạt rồi timeout do citation chip khác raw text.
- `browser-csv-28.json`:28 đạt, kiểm đủ column/value gold thay vì raw citation
  typography; không có model POST, web request hoặc API response doubles.
- PNG:ảnh actual serving5173; direct CSV320 và group CSV1440 đã được đọc
  trực quan. Group final đúng số nhưng peer còn fallback và final có limitation
  thừa; không bỏ các lỗi qualitative chỉ vì rubric numerical/citation đạt.
- `source-fingerprint.json`, `manifest.json`:hash source cuối và artifacts.

9/9 là targeted acceptance, chưa full24 rerun hoặc independent intelligence
benchmark. Không chứng nhận generic XLSX ordinal, all memory, full delegation,
mọi source policy hoặc hiệu quả học tập.

[Báo cáo và phạm vi còn mở](../../../../../agent-build-2026-11-13/HUHUHU_FIXES_2026_11_17.md).
