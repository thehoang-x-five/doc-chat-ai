# ERD mục tiêu cho telemetry RAG

**TARGET / ĐỀ XUẤT - CHƯA TRIỂN KHAI.** Không phải ERD đang chạy. Không có
migration, thay model ORM, ghi DB hay đổi router trong lượt vẽ này.

## Xem hình

- [Một ảnh toàn hệ thống theo thiết kế mục tiêu](rag_telemetry_target_full.png).
- [SVG toàn bộ để phóng to](rag_telemetry_target_full.svg),
  [PDF vector](rag_telemetry_target_full.pdf), [source PUML](rag_telemetry_target_full.puml).
- Chi tiết [trace / feedback](01_execution_feedback.png),
  [metrics / routing](02_metrics_routing.png),
  [meta-pattern / bước thực thi](03_meta_pattern.png).
- [Đặc tả thay đổi có cấu trúc](rag_telemetry_target.json) và
  [manifest kiểm render](target_manifest.json).
- [Toàn bộ schema mục tiêu JSON](target_schema.json) và
  [từ điển các cột / unique / FK mục tiêu](target_schema_dictionary.md).
- [ERD hiện hành 57 bảng / 105 FK](../report/svg/erd_all_tables.svg) giữ riêng,
  không thêm đường nối chưa tồn tại để làm hình hiện tại có vẻ hoàn chỉnh.

Nét liền là FK đã có trong ORM; nét chấm là FK đề xuất. Nền vàng là bảng mới
hoặc bảng phải thay đổi. Hình toàn bộ giữ mọi bảng/cột hiện hành, chỉ cộng phần
đề xuất. Hình chi tiết lược cột không phải khóa và FK đi ngoài nhóm; tra hình
toàn bộ và JSON khi triển khai. Đây là ảnh lớn để zoom, không cam kết chữ đọc
rõ nếu ép toàn bộ vào A4.

## Hiện tại và mục tiêu

| Nội dung | Source hiện tại | Thiết kế mục tiêu |
|---|---|---|
| Số bảng / FK | 57 / 105 | 60 / 127 nếu triển khai đúng đặc tả này |
| `pattern_feedback` | Có schema, API đang dùng storage RAM | Feedback bền vững, liên kết trace / pattern / tác giả / workspace |
| `pattern_metrics` | Có schema, monitor hiện giữ RAM | Aggregate theo workspace / pattern / loại query / cửa sổ thời gian |
| `routing_adjustments` | Có schema, chưa có caller đọc/ghi | Đề xuất điều chỉnh gắn metric nguồn, workspace và người duyệt |
| `meta_pattern_usage` | Có schema, chưa có caller đọc/ghi | Lượt chạy tổ hợp gắn trace / workspace / catalog và các bước |

Phần này dành cho **định tuyến RAG pattern**, không phải công thức Auto chọn
model CloudCode / BYOK. Không dùng việc thêm bốn FK để tuyên bố router đã tự học.

## Ba bảng mới

### `rag_pattern_catalog`

`pattern_key` là PK chuỗi ổn định, tương thích kiểu của `pattern_name`,
`pattern_used`, `meta_pattern_id` hiện có. `kind` phân biệt `single`, `composite`
và giá trị tương thích `unknown`; version runtime vẫn cần được ghi trong trace.
Không đổi key khi đổi nhãn hiển thị. Bốn bảng hiện có tham chiếu về catalog này.

FK chỉ chứng minh key tồn tại. Nó không tự bảo đảm `meta_pattern_id` trỏ đúng
`kind=composite`; repository/service hoặc constraint trigger phải kiểm thêm.
Danh mục `unknown` không được biến feedback thiếu provenance thành dữ liệu huấn luyện tốt.

### `rag_execution_traces`

PK UUID mới, `trace_key` unique do server cấp; FK tới user / workspace, tùy chọn
conversation, USER message, ASSISTANT message và AgentRun. Nullable cần thiết
vì trước khi sinh xong chưa có assistant ID; request không dùng Agent không có
run ID. Trace được hoàn tất sau khi biết outcome thật; không gắn thành công trước commit.

`cost_value` có thể NULL; `cost_basis` phải ghi `measured`, `estimated` hoặc
`unknown`. Không giả chi phí bằng 0 chỉ vì provider không báo. Lưu token / latency
thực khi có, ghi rõ estimate. Không đưa raw secret / PII / prompt không cần thiết vào telemetry.

Trace giữ user gửi request; feedback giữ `created_by` của người đánh giá, hai
người có thể khác nhau trong workspace chung. Không tự đổi chúng thành một owner.

### `rag_pattern_execution_steps`

PK `(execution_id, sequence)` ghi cả pattern đơn lẻ và bước con của tổ hợp;
`pattern_key` là FK catalog, `meta_usage_id` nullable cho trường hợp không có tổ hợp.
FK ghép tới trace và usage bắt bước phải cùng execution / workspace. Replay dùng
sequence / operation identity ổn định, không append bước mới mỗi retry.

`patterns_executed` ARRAY và `node_metrics_json` cũ có thể được giữ tương thích,
nhưng chỉ là projection/cache từ các bước chuẩn, không phải nguồn thứ hai tự cập nhật.

## Ràng buộc cần triển khai

- Feedback/usage/step tham chiếu `(execution_id, workspace_id)` tới trace unique
  `(id, workspace_id)`: không thể gắn chéo workspace chỉ bằng ID hợp lệ.
- Adjustment tham chiếu `(source_metric_id, workspace_id, pattern_name)` tới
  metric unique tương ứng; cột metric ID được phép NULL nếu chưa có cơ sở đo.
  Dùng `NO ACTION`, không `SET NULL` toàn bộ khóa ghép làm mất workspace bắt buộc.
- Step có meta usage tham chiếu `(meta_usage_id, execution_id, workspace_id)`:
  usage của run khác không được gắn vào bước. Khi `meta_usage_id=NULL`, FK ghép
  dùng PostgreSQL `MATCH SIMPLE`; trace FK vẫn bắt buộc hợp lệ.
- Unique metric đổi từ toàn cục sang `(workspace_id, pattern_name, query_type,
  time_window_start)`. Idempotency feedback unique theo workspace / người đánh giá / key.
- Membership hiện tại, role admin, message thực thuộc conversation / workspace,
  và AgentRun thực cùng user / workspace vẫn phải kiểm trong API/service.
  FK tới ID một mình không thay ACL hoặc kiểm quan hệ giữa các đối tượng tùy chọn.
- Pattern được đánh giá phải thực sự thuộc các bước của trace; server lấy từ
  provenance đã lưu, không tin `pattern_used`, query hoặc workspace do client tự
  khai. Chỉ catalog FK không chứng minh pattern đó đã chạy. Text feedback/trace
  phải được tối thiểu hóa / che PII theo policy trước khi lưu.
- Khi promote adjustment cần người duyệt có quyền, audit và rollout có giới hạn;
  schema không tự thay config hoặc tự chứng minh lợi ích. Không sửa gold / benchmark
  theo feedback cùng lượt kiểm. Chặn duplicate idempotency key khác payload.
- Index FK/tenant/time theo query, retention, xóa workspace và chính sách xóa user
  phải được migration/service kiểm thực tế. `RESTRICT` user bảo toàn audit, cần
  quy trình ẩn danh / xóa có chủ đích thay vì cascade nhầm dữ liệu cộng tác.

## Lộ trình triển khai an toàn

1. Tạo catalog / trace / step và cột mới ở dạng nullable trong giai đoạn chuyển đổi;
   schema mục tiêu trong hình là trạng thái **sau backfill**, không phải migration đầu tiên.
2. Seed catalog từ registry thực; kiểm dữ liệu cũ. Feedback API hiện dùng message UUID
   làm `trace_id` và `pattern_used=unknown`; không cast / join thẳng sang AgentRun.
   Xác định trace bằng message/provenance đã kiểm hoặc lưu legacy riêng; không bịa workspace.
3. Nối repository PostgreSQL vào FeedbackCollector / monitor và ghi trace/steps ở
   pipeline, có rollback/Edit/cancel handling. Dùng transaction/outbox khi ghi tách request;
   event phải idempotent. Aggregate dedup từ trace đã hoàn tất, không cộng lại mỗi retry.
4. Chạy shadow-write, kiểm cùng scope và kết quả RAM/DB; sau đó chuyển đọc DB.
   Không loại bỏ fallback trước khi có đủ bằng chứng lỗi / tải / restart.
5. Khi dữ liệu sạch mới bật NOT NULL, FK, unique/index; định nghĩa backfill và
   cách xử lý orphan trước khi validate constraint. Ưu tiên SQL không khóa bảng lâu.
6. Thêm test restart/multi-worker, tenant isolation, Edit rollback, cancel, retry,
   idempotency conflict, metrics window, delete/retention, approval/rollout và tải.
   Thêm migration và cập nhật ERD hiện hành **sau khi source thực sự thay đổi**.

## Sinh lại bản mục tiêu

```powershell
python -B scripts/test_target_erd.py
python -B scripts/render_target_erd.py
```

Generator nạp metadata ORM offline, áp delta JSON lên **bản sao**, kiểm FK / kiểu /
unique key / nullable và render riêng thư mục targets. Không gọi app config, DB,
provider hoặc sửa manifest ERD hiện tại. Nếu ba bảng đề xuất đã có trong source,
generator sẽ yêu cầu rà lại thiết kế thay vì âm thầm cộng trùng.
