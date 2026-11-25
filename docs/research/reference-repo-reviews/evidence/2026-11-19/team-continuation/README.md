# Team Continuation:19/11/2026

Minh chứng kiểm thử phát triển trên workspace huhuhu của owner đã xác nhận;
không phải benchmark held-out hoặc chứng nhận Agent tốt hơn Chat.

## Phân Biệt Các Lượt

- `live-20261117-v4.json`/`v5.json`: source thử trong ASGI process riêng, không
  phải serving deployment. Kết quả0/3 rồi1/3, giữ nguyên cả fail.
- `live-20261119-v1.json`: API8000 đã nạp source,1/3 đạt; một lỗi provider trả
  rỗng, một `MAX_INPUT_TOKENS`. Có public context receipt, citation/model/usage
  và kiểm DB chunk. Không tăng budget/grants, sửa rubric hoặc xóa hội thoại.
- `live-20261119-v2.json`: serving source cuối sau budget guard, vẫn1/3; ca
  Python lỗi provider/actor, peer partial còn lặp150 trong ngoặc. Không tái hiện
  MAX_INPUT_TOKENS trong3 ca không phải bảo đảm budget mọi task. Prose còn
  recap cùng ý và exchange UUID, nên proxy pass không là semantic acceptance.
- `regression-156.xml`/`scope-93.xml`: DB riêng, provider boundary doubles;
  không phải đánh giá chất lượng model. `regression-fixture-failure.xml` là
  lỗi fixture chọn Agent theo thứ tự DB thay vì ID, không giấu fail.
- `regression-final-157.xml`: có ca Critic dùng gần hết budget thì không gọi
  optional rewrite; giữ safe result thay vì phát hành draft chưa kiểm.
- `browser-14.json` và ảnh: serving5173, một phòng nguồn đã lưu của live v1,
  viewport1440/390/320, reader/citation/peer metrics/F5. Không gửi model/web.
  Ảnh390 đã xem trực quan; vẫn có lặp factual recap, không nhận hết lỗi văn phong.

Các lượt model và browser đều thu hồi session kiểm thử; live v1 active run0.
Guard trước nạp có0 runs/jobs/tasks ở6 worker. Helper regression không phải
backend sản phẩm. Manifest ghi SHA-256 file; source fingerprint ghi đúng bản
source cuối, không được gán ngược cho các lượt trước khi sửa budget guard.

Kết quả bổ sung sau budget guard, trạng thái triển khai và giới hạn còn mở:
[báo cáo kỹ thuật](../../../../../agent-build-2026-11-13/TEAM_CONTINUATION_2026_11_17.md).
[Báo cáo tuần10](../../../../../reports/weekly/WEEK_10_RESEARCH_PROGRESS_REPORT.md)
tách các phép đo nghiên cứu23/10 với regression/live phát triển này.
