# Ngữ Cảnh Và Bộ Nhớ Theo Phạm Vi

Ngày16/11/2026, Asia/Bangkok. Triển khai theo MEM26-P0..P5 trong plan chính và
bản góp ý user: shared engine, isolated stores, operational context không cần
duyệt từng mục, long-term semantic memory có kiểm soát. Không nhận hoàn tất
toàn bộ memory parity hoặc benchmark thông minh bằng số unit test.

## Source Đã Làm

- `conversation/context_service.py`: ContextScope/ContextBundle bất biến,
  kiểm workspace membership và room trước read; history theo đúng user/room
  và trước USER/Edit anchor. Xét tối đa2000 message, recent16 và tối đa8 old
  episodes liên quan; không tải toàn bộ history vào prompt. Source receipt
  chỉ có IDs/hash/revision/kind, không raw private memory.
- `conversation/context_ranking.py`: lexical accent-insensitive, semantic
  bổ trợ từ embedder sentence-transformers **đã nạp local**; không khởi tạo/
  tải model hoặc gọi remote embedding API từ recall. Chỉ shortlist64 item
  cho semantic, chờ tối đa1.5s rồi lexical fallback. Native compute ở thread
  không được hứa remote/preemptive cancellation. Relevance là điều kiện vào;
  recency/importance/trust chỉ hỗ trợ xếp hạng, không chứng minh đúng. Các
  importance/trust mặc định chưa phải mô hình học thích nghi.
- Budget riêng recent10000/summary6500/episode4500 bytes, gồm overhead từng
  item; memory4000 bytes. Đây là giới hạn context layers bảo thủ, không phải
  chứng nhận toàn prompt/tokenizer/model context window. Actor budget vẫn
  kiểm serialized messages trước provider. Không truncate một memory fact.
- Latest + tối đa2 old summary có liên quan: mỗi version kiểm fingerprint
  message gốc độc lập. Legacy/stale/foreign/future/Edit summary không được nạp.
- Chat conversational và standard RAG dùng ContextService chung với Agent,
  giữ personal Memori/graph adapter riêng. Không gọi lồng ChatPipeline hoặc
  cấp quyền tool từ surface. Exact document-tool path giữ bypass hiện có.
  Cache policy mới `policy:v21-scoped-context` tránh reuse answer policy cũ.
  Answer/context-bundle cache còn bind USER turn anchor: không reuse câu trả
  lời/memory của lượt trước chỉ vì query giống nhau sau khi context đã đổi.
  Đây là trade-off giảm cache hit xuyên lượt; chưa phải versioned semantic
  cache với memory revision digest. Distributed in-flight lock giữ key riêng.
- Actor auto-recall approved/unexpired memory nếu **đã có** read/search grant;
  direct chỉ Agent target, nhóm chỉ room target. Không thêm grant vào Agent
  cũ/template. Edit bỏ durable recall để không dùng fact từ nhánh tương lai.
- `agent.config.memory` không vào prompt nhóm; memory tools cũng từ chối
  Agent-private scope trong nhóm. Personal Memori vẫn direct-only/opt-in.
  Mỗi Agent có ContextBundle riêng theo task/model/session, không nhận private
  working history của thành viên khác.
- `agentic/group_context.py`: projection operational từ public ledger có
  author/exchange/reply/file correlation, room-bound goal/assignment và trạng
  thái requested/response_published/question_published/file_published. Không
  tự coi response là task hoàn tất hoặc quyết định đã được user xác nhận.
  Không thêm mutable JSON state ghi đè kết quả đồng thời; outbox/Message và
  group config đã commit vẫn là source of truth, rebuild được sau restart.
- Proposal mới có source USER message ID/hash nếu lượt có persisted request;
  sửa/xóa source làm proposal không duyệt được và automatic recall bỏ qua.
  Legacy proposal không có lineage vẫn được quản lý nhưng không auto-recall.
- Consumed history/summary hashes và memory revisions được kiểm lại trước
  Agent calls/publication; Chat kiểm context trước commit. Raw memory recall
  vẫn không replay vào private history lượt sau; memory không thành citation.
- PUT memory hiện có thêm `expected_revision`, content và retention tùy chọn.
  Sửa approved record là thao tác owner tường minh, audit metadata-only và
  supersedes_hash, không model similarity overwrite. Không gửi expiry thì
  giữ hạn cũ; CAS conflict giữ draft; exact retry trả receipt cùng revision.
  Delete/expiry/review dùng lifecycle hiện có, không migration mới.
- FE có nút sửa ghi nhớ và tùy chọn giữ retention hiện tại. Hồ sơ nhóm có
  mục thu gọn "Đã đưa vào ngữ cảnh" từ receipt của response đã lưu, không
  nhầm số item approved trong kho là số model thực sự đã được cung cấp.
  Không khôi phục icon thông tin nguồn dưới response hoặc ba mode cũ.

## Ranh Giới Sản Phẩm

`group_id` hiện bằng `room_id = conversation_id` đã cấu hình nhóm, không phải
namespace xuyên mọi phòng có cùng Agent. Agent memory riêng có thể dùng trong
nhiều cuộc chat direct của đúng Agent/owner/workspace; history/episodes thì
chỉ trong room hiện hành. Nhóm không được cộng ký ức riêng của các thành viên.

Operational history/summary/public work được tự cập nhật từ dữ liệu đã commit;
không phải chờ user duyệt từng mục. Semantic memory mới từ model vẫn qua
proposal/review. Đổi này **không** tự bật fact extraction cá nhân cho nhóm.

Chưa đóng toàn MEM26-P3/P4/P5: automatic semantic extraction policy mới cho
Agent/group; explicit multi-entry merge/conflict resolution UI; persistent
scoped embedding index, Agent/group graph recall; context-used inspector cho
mọi direct Agent và paired real-model 100–200-turn/latency benchmark. Context
ranking local shortlist không phải tìm kiếm semantic toàn bộ kho không giới
hạn. Không có grant mới hoặc namespace group xuyên phòng.

## Kiểm Chứng

Đã có targeted context12 đạt trước các ca bổ sung, actor/context regression58
đạt, memory/RAG slice37 đạt. Unit FE163, typecheck/lint/build đạt; component
browser team37 và memory30 đạt, gồm mobile320/CAS conflict/retention/delete.
Đây là PostgreSQL thật trong `agent_review_20261110_01`, Redis14, model và
embedding boundary doubles; không phải model-quality acceptance. Test đầu
thiếu pytest đã dùng testdeps có sẵn trong helper, không cài vào API/worker.
Một lệnh regression sai tên file không chạy test; receipts lỗi được giữ.
Các fixture private-in-group cũ đã đổi theo hợp đồng mới, không bỏ test revoke.

Regression rộng741 đạt trước chỉnh metadata/cache anchor cuối; slice83 đạt
trên backend source cuối, gồm17 ca scoped context. Không cộng hai bộ có test
trùng thành số ca độc lập. Các ca200 lượt dùng provider doubles, không chứng
nhận model thật nhớ chính xác hoặc độ trễ semantic dưới tải.

Backend và6 worker đã restart sau guard xác nhận0 active runs/jobs/tasks;
không restart DB/Redis/storage. FE hiện phục vụ5173 bằng package
`20261116-scoped-context-composer-v2`, thay package context-v1 và header-v2.
Source SHA-256 `c438def72d91010fb69b4698c8a8f7eb9da08b95d90ba017381b76105b887eb2`;
bundle SHA-256 `076f8d3f467bda2b2d15dca7bf6203926df2e026369eafce38deab16e49b6ca1`.
Không đổi port, auth, dependency hoặc `.env`.

Browser phục vụ thực61/61 và HTTP/Nginx smoke14/14 đạt trên package mới.
Browser dùng tài khoản owner đã xác nhận và hội thoại model thật đã lưu;
không tạo lượt AI mới hoặc kiểm Google consent. Archive được khôi phục,
session kiểm thử revoke. Một lần browser trước đã thất bại vì đọc citation
khi message còn loading; giữ receipt lỗi, bổ sung wait đúng dữ liệu rồi
rerun43 đạt, sau thay typography rerun61 đạt. Không xóa lịch sử lỗi.
Container helper kiểm thử đã dừng; API/FE,6 worker và DeepTutor giữ hoạt động.

Menu `+` Chat/Agent/nhóm: tiêu đề13px, mô tả11px, giữ vùng bấm; kiểm font và
fit ở1440/390/320, chụp9 ảnh. Typecheck/lint/build và FE163 unit lại đạt sau
đổi này. Menu chung **chưa đồng nghĩa đủ capability**: actor direct/group vẫn
chặn ảnh đính kèm/tạo ảnh; Study UI mở executor riêng. Trợ lý Sổ tay chưa có
RAG/rolling-summary/Memori/graph/ảnh như Chat; có history trang và16 Study
cards riêng. Xem [đối chiếu năng lực](../chat_modes_matrix.md).

PUML06/SVG/PNG đã đồng bộ; kiểm syntax Java/PlantUML offline đạt. Checklist644
giữ nguyên; MEM26-01..09 và UI26-01..04 để trống cho chiến dịch nghiệm thu lại.
Receipt/ảnh portable: [evidence16/11](../research/reference-repo-reviews/evidence/2026-11-16/scoped-context/README.md).
