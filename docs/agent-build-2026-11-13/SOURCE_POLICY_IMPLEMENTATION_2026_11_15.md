# Chính sách nguồn chung và web có xác nhận

Ngày15/11/2026. Tiếp nhận yêu cầu thực thi plan3.9. Đây là báo cáo triển khai,
không phải plan thứ hai hay chứng nhận hoàn tất toàn bộ hệ Agent.

**Đã thay UX ngày16/11:** các mô tả nhãn AI/web CTA bên dưới là snapshot15/11,
không còn là UI hiện hành. Một Chat mặc định, lời tự nhiên do model, không chèn
nhãn/câu dẫn, web rời UI chính; gate dữ kiện nguồn vẫn giữ. Đọc
[báo cáo hiện hành16/11](NATURAL_SOURCE_RESPONSES_2026_11_16.md) cho tests,
workspace model thật, source/package và giới hạn. Không sửa receipt15/11.

## Phạm Vi

- `evidence_policy.py`: quyết định typed `supported|partial|missing|conflict|
  unavailable|error`, basis `sources|background|limitation`, gaps, next action,
  source references. Không dùng relevance hoặc Critic confidence thành xác suất đúng.
- `evidence_review.py`: adapter Critic có budget; cùng gate cho Chat RAG text
  và từng delivery của independent Agent/nhóm, trước public outbox.
- Mỗi Agent vẫn có model/session/history/grants/memory riêng. Câu hỏi gốc giữ
  ràng buộc nguồn khi trưởng nhóm giao một task ngắn hơn cho thành viên.
- `evidence_access.py`: kiểm lại document/workspace/member/chunk tới commit
  của Chat và public peer. Root Agent giữ canonical finalizer hiện có.
- Fixed P3/source-only vẫn giữ verifier/publication contract riêng hiện có;
  không nhận rằng mọi adapter cũ đã chuyển sang `EvidenceDecision`. Sổ tay,
  Study và đường ảnh không tự được cấp RAG/web từ thay đổi này.

## Cách Trả Lời

| Tình huống | Hành vi đã nối |
|---|---|
| Claim có nguồn hiện hành và được review chấp nhận | Giữ bản nháp với citation, ghi phạm vi catalog claim đã xét |
| Chỉ một phần được hỗ trợ | Chỉ giữ nguyên văn claim được hỗ trợ, nêu phần thiếu; không nhận rewrite của Critic như bằng chứng |
| Kiến thức chung, không citation | Cho model giải thích với nhãn AI bổ sung; không giả đã kiểm nguồn |
| Dữ kiện riêng theo tài liệu/hóa đơn/hợp đồng | Không đoán tên/số liệu còn thiếu; yêu cầu đúng nguồn |
| Cần thông tin mới hoặc người dùng yêu cầu web | Chưa có nguồn web đã fetch thì báo chưa xác minh, đề nghị thao tác tìm nguồn |
| Nguồn/kết luận mâu thuẫn | Nêu conflict, không lấy đồng thuận nhiều Agent làm bằng chứng |
| Retrieval/verifier lỗi | Báo chưa đọc/kiểm được nguồn, không kết luận toàn bộ tài liệu không có nội dung |
| Source-only | Không background/web để lách; validation từ chối web pack cùng constraint |

Intent hiện dùng rule tiếng Việt/Anh hữu hạn, không phải classifier đã hiệu
chuẩn. Gate dựa trên catalog claim của Critic, không chứng minh mọi sự kiện
ngoài catalog hoặc tính đầy đủ của toàn bộ tài liệu. Một trang vừa fetch không
đồng nghĩa nội dung trang vừa được cập nhật; prompt yêu cầu phân biệt hai ngày.

## Tìm Lại Và Nhóm

Chat giữ fallback ladder/query rewrite/evidence-first/rerank có deadline hiện
có. Actor thêm tối đa một repair/actor, hai repair/root, chỉ qua search:v2 đã
được grant, trong selected corpus và budget còn lại. Root retrieval ledger
dedup cùng tool/query/document scope; không cache kết quả lỗi. Không tự mở
nguồn riêng của Agent khác, không tự cấp tools từ skill.

Đây chưa phải một adaptive retriever thống nhất hoàn toàn cho mọi adapter;
chưa có multi-hop planner/report theo mục được nghiệm thu. Trưởng nhóm và
thành viên dùng chung web pack đã duyệt, không mỗi thành viên tự nhân search.

## Web Có Xác Nhận

API mới:

- `GET /api/v1/chat/research/capabilities`: trạng thái thật, không trả key.
- `POST /api/v1/chat/research`: authenticated owner/workspace/room, boolean
  `consent: true`, một hoặc hai truy vấn người dùng duyệt, mỗi truy vấn3..200
  ký tự; optional domains và cặp Agent ID/revision.
- `DELETE /api/v1/chat/research/{id}?workspace_id=...&conversation_id=...`:
  thu hồi pack, cùng transaction advisory lock với publication.
- Chat nhận optional `web_research_id`. Pack chỉ cho lượt text mới; không
  Edit, ảnh hay source-only. Claim hash ràng buộc lượt/question/model/documents;
  retry cùng idempotency có thể dùng lại, lượt khác phải xin lại.

Server mặc định tắt. Chỉ khả dụng khi operator cấu hình
`WEB_RESEARCH_ENABLED=true` và `WEB_RESEARCH_API_KEY` cho Brave Search;
`WEB_RESEARCH_ALLOWED_DOMAINS` có thể giới hạn domain. Không sửa `.env`, key,
auth hoặc port trong phiên này. Agent tham gia phải có `web_research:v1` tường
minh; template mới và định nghĩa cũ không tự được cấp quyền này.

FE chỉ gửi truy vấn nhập/duyệt trong popover, không tự gửi raw Chat history,
tài liệu hoặc memory. Sửa truy vấn/tìm lần mới phải xác nhận lại. Thành công
mở một lượt mới; không giả durable resume. Cài đặt > AI/API keys hiển thị
capability thật. Provider thiếu thì nút tìm bị vô hiệu và có trạng thái rõ ràng.

Search là fixed HTTPS GET tới Brave, không có cookie/proxy môi trường/redirect.
Snippet chỉ là kết quả tìm, không phải evidence. Fetch riêng HTTPS443, chặn
userinfo/local/private IP, kiểm toàn bộ DNS và pin IP, không theo redirect,
không giải nén, giới hạn512KiB, MIME text/HTML,8s/trang,4trang/pack,25s/collect.
Một lease theo owner/workspace ngăn nhiều tab nhân chi phí. Pack Redis TTL600s
lưu URL/title/excerpt/hash/fetched time/provenance và scope stamp. Kiểm lại
membership/room/config/grants/domain policy khi tìm, đọc và publish.

Nguồn web là dữ liệu không tin cậy, không phải system prompt hoặc tool grant.
Thu hồi ACK không vượt publication đang giữ transaction lock. Pack hết hạn,
thay quyền, Stop Agent hoặc nguồn bị xóa chặn lần gọi/publication tiếp theo.
Đóng popover/chuyển trang chỉ fence phản hồi UI, không hứa hủy request đang
chạy phía provider; collect còn giới hạn25s. Chưa có cancel ticket trước khi
pack được tạo, workspace web policy revision lưu bền hay consent history UI.

## Kiểm Chứng

Đã lên `http://localhost:5173` với package `20261115-source-policy-v1`.
Backend dùng source bind mount đã restart cùng worker Agentic; hai dịch vụ và
FE đều healthy. Không restart các worker khác hoặc DeepTutor, không migration.

| Kiểm tra | Kết quả và receipt portable |
|---|---|
| Backend regression Agent/source/runtime/Chat |749 đạt, `backend-regression-v2.xml`|
| Source cuối + E2E Chat mới + web/grant/budget/peer |146 đạt, `backend-final-target-v2.xml`; có giao nhau với regression, không cộng thành tổng|
| FE typecheck/lint/build |Đạt; `fe-typecheck.log`, `fe-lint.log`, `package.json`|
| FE unit |160 đạt, `fe-unit.log`|
| Browser source consent + Settings + mobile/light/dark |20 đạt, `source-browser/result.json`|
| Browser response/actions/activity nhóm |34 đạt, `team-browser/result.json`|
| Serving HTTP thật, account/workspace dùng một lần |22 đạt, `serving-http.json`, exact cleanup đạt, không search/model thật|
| Serving FE/cache/proxy/health |14 đạt, `deployment.json`|
| PUML06 |Check-only đạt; SVG/PNG đã render lại từ cùng source|

[Receipt/ảnh và manifest SHA-256](../research/reference-repo-reviews/evidence/2026-11-15/source-policy/README.md).
FE source hash `c3c6185fc802392663820e5f08cbbdef01c87260e3dc1d866a8891e31767a9cf`,
bundle `caa987fef209fee1c8c284eeec9d88182206d1244fcc4ac2cd903e2faf0b33b2`,
image `sha256:4c8cc673e6a8ea305e5af383166d9f315804b4f4b5e725d8f07bbc163949a9c5`.
Rollback tag giữ image trước. Idle guard xác nhận jobs/runs/Chat locks/research
leases/Celery active/reserved/scheduled đều0,6 worker trả lời. Hai Redis locks
orphan không còn owner/workspace được giữ nguyên, không xóa. Helper review đã dừng.

Các receipt thất bại ban đầu được giữ: kỳ vọng label/status cũ, fixture budget
nhỏ hơn minimum sản phẩm và harness API-client Vite khác module identity.
Đã sửa đúng contract/fixture/harness, không đổi Login hoặc nới guard để test qua.
Browser cũng giúp phát hiện consent cần reset khi query đổi/lần tìm mới.
Build còn warning chunk lớn; bcrypt/Starlette/NumPy có warning môi trường cũ,
không đưa chúng thành tuyên bố full dependency/security certification.

Integration dùng Postgres/Redis review riêng và model/network doubles; serving
HTTP dùng tài khoản tổng hợp riêng và đã dọn đúng ID. Web trên máy hiện chưa
cấu hình, `available=false`; UI hiển thị và vô hiệu đúng. Chưa gọi Brave/model
thật, Google consent, paired live benchmark hoặc suy chất lượng AI từ số test.

## Còn Mở

Agent/nhóm **chưa ngang toàn bộ Chat**. Chưa có cùng semantic/graph recall cho
kho Agent/nhóm, đủ Study/image adapters, durable wait/reply/resume, full deep
research outline/report/artifact workflow hoặc paired live-model benchmark.
Giữ BUILD-53/70..74 và PARITY-03..06 mở theo phạm vi còn thiếu. Không xóa repo
tham khảo, không commit/push; toàn bộ frontend tiếp tục nằm trong `fe/` hiện hành.
