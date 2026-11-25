# Chuẩn Chất Lượng AI Chung

20/11/2026, Asia/Bangkok. Tiếp plan3.16/CAP26, không phải chứng nhận hoàn tất
mọi capability hoặc bằng chứng Agent thông minh hơn Chat.

## Đã Triển Khai

- `answer-quality:v1`: cùng chuẩn trả lời tự nhiên, giữ dữ kiện có nguồn,
  giúp tiếp bằng khái niệm/phương pháp/ví dụ phù hợp, không đoán dữ kiện riêng
  hoặc thời sự, không nhãn AI/câu dẫn mẫu. Dùng trong Chat, research, actor và
  Sổ tay; mỗi domain vẫn có safety/publication và scope riêng.
- `action_policy`: ToolRegistry dùng grant đúng actor, không mượn quyền
  nhóm. Sổ tay chỉ gọi read-only source adapter đã nối; không ghi trang,
  tự tìm web, gọi Agent hoặc đọc personal Memori. Không thêm authority/store.
- Sổ tay nhận tối đa20 `document_ids` tường minh. Rỗng vẫn page-only, không
  normalize thành mọi tài liệu. Kiểm membership/workspace/status trước đọc,
  dùng retriever v2 và EvidencePolicy/Critic như Chat/actor; source outage
  không thành kết luận tài liệu rỗng. Giới hạn budget riêng, giữ model đã chọn.
- Citation chỉ từ Chunk được phép, lưu cùng answer trong JSONB additive
  `notebook_evidence_v1`; kiểm lại ACL/Chunk/hash trước commit, history/replay.
  Reset xóa text và evidence receipt, giữ idempotency tombstone. Request hash
  page-only cũ giữ tương thích. Không tạo hidden Conversation hoặc memory.
- UI Sổ tay chọn nguồn theo phiên trang; saved/done xong tải history có
  citation thật. Giữ16 Study cards riêng, CAS/Stop/session/page fences và
  chèn trang chỉ khi user xác nhận. Public reply context của nhóm bỏ routing
  UUID; server vẫn giữ receipt `public_work_seen` để kiểm nguồn gốc ngữ cảnh.

## Kiểm Thử

Receipt ở `server/evaluation/results/` và `fe/test-results/`; kết quả live cuối
cập nhật riêng bên dưới. Không lấy provider doubles làm model parity.

- Hồi quy đầu198 đạt trước trần quyền cuối. Lượt rộng v2:533 đạt/3 lỗi;
  hai fixture cũ cho Coordinator không có grant vẫn retrieval, một ca thứ tự
  schema/grant. Sửa fixture cấp quyền rõ ràng và giữ schema validation trước
  grant rejection; không mở quyền ngầm. Targeted policy47 đạt.
- Hồi quy rộng v3:785 đạt; scope gồm toàn bộ Agent suite, Chat RAG/source,
  TurnRuntime và readiness. Provider doubles, PostgreSQL/Redis kiểm thử riêng.
  V4 rộng806 đạt sau handoff đầu; sau structured carry/hash cuối, suite
  continuation/context/lifecycle v5 đạt61. Không cộng hai suite thành867 vì
  phần lớn kiểm tra trùng, cũng không gọi đây là chất lượng model.
- Sổ tay v13:79 đạt trên policy cuối, gồm migration upgrade/downgrade trên DB riêng, nguồn lạ,
  archived/missing, thu hồi giữa lượt, Chunk thay nội dung, replay/reset/CAS,
  safety và isolation. Giữ receipt v1 lỗi chưa migrate và v4 lỗi package import;
  bootstrap Alembic từ đúng package, không sửa dependency sản phẩm.
  Mọi nhánh qua EvidencePolicy: general/page-only giữ model prose, không bị
  lexical overlap với trang chặn oan; marker nguồn không hợp lệ vẫn bị chặn.
  Source đã lưu không còn được phép thì history chỉ ẩn answer/cite liên quan,
  vẫn trả revision cho tiếp tục/reset; không replay vào prompt mới hay sửa DB
  lịch sử. Test kiểm cả câu mới sau projection không chứa dữ kiện bị thu hồi.
- Safety67 đạt sau sửa gate. Claim review typed/buộc đúng text thay riêng
  overlap proxy; toxicity/PII/safety vẫn chạy. Không nhận rằng keyword rails
  hoặc model review bảo đảm phát hiện mọi nội dung xấu/hallucination.
- Browser Sổ tay44 đạt ở1440/390/320, API/SSE doubles; chọn nguồn, citation
  sau reload, lỗi, CAS/reset, scope/Stop và insertion. Lượt đầu bấm trúng menu
  model đang đóng, giữ failure; đợi popover biến khỏi DOM rồi kiểm lại.
  Có ca nguồn đã mất vẫn mở trang/đặt câu hỏi/reset được, không nút Insert
  cho answer bị ẩn. Package cuối `20261120-notebook-quality-v2` đã lên5173.
- FE167 unit, TypeScript và ESLint đạt. Package
  `20261120-notebook-quality-v1` build thành công, có image rollback; cảnh báo
  chunk-size/legacy Docker builder giữ nguyên, không nâng dependency.

**Live v1:**8 lượt trên huhuhu, đủ nguồn và thiếu một phần; Chat/Agent/nhóm6/6,
Sổ tay0/2 do lexical guard cũ so với riêng trang sau claim review. Không nới
threshold hoặc tắt safety; thêm exact-text reviewed-publication contract để
không dùng word-overlap làm authority lần hai. V1 giữ nguyên6/8,0 active runs,
phiên QA revoke. Smoke deployment chạy lúc backend cold-start lỗi3 API checks;
phải đợi health và có receipt mới, không sửa receipt cũ.

**Live v2:** đủ8/8 ca trên4 surface, model thực dùng3.1; Sổ tay đã giữ dữ kiện
và citation khi nguồn thiếu một phần,0 active/session revoke. Receipt này trước
điều chỉnh page-only đi qua cùng policy; nhánh nguồn chọn giữ cùng gate.
Browser serving5173 đọc ba hội thoại có câu trả lời thật đạt28 kiểm tra; không
gửi thêm model, không doubles. Browser Sổ tay42 ở trên vẫn là component doubles.
Smoke sau healthy15/15. Chưa coi các kết quả này là full parity.

**Live v3:** mở rộng lên12 ca trên source page-only mới, đạt7/12. Một Chat
partial giữ150 nhưng helper v3 bị chặn vì viết source-wide absence nên còn
fallback chung; bốn câu Python trả lời được nhưng policy metadata vẫn gán
missing/partial vì không nhận đúng "không cần dùng/tra học liệu". Không đổi
rubric hoặc gọi đó là12/12. Đã sửa bounded source-waiver grammar, vẫn giữ
invoice/private-account source intent trong cùng câu. Assistance v4 chỉ được
sinh lại một proposal bị source-boundary gate chặn và phải review độc lập;
không nới absence/citation/privacy gate. Actor total budget giữ nguyên. Chat
review steps3→4, Notebook4→5 cho slot repair; token/output/time/cost không tăng.
Mỗi call kiểm lại caller input/step reserve; thiếu budget giữ fallback an toàn.

**Live v4 trước sửa actor packing cuối:**12/12 đạt, không cộng lượt: đủ nguồn, partial và
kiến thức chung không chọn tài liệu ×4 surface. Model thực dùng3.1, giữ source
Chunk được phép, không nhãn AI hoặc trích dẫn giả cho code/background;0 active
run, phiên QA đã revoke. Source/assistance regression cuối182 và Sổ tay79 đạt.
Đây là functional smoke trong tập phát triển, không held-out/equal-total-budget
benchmark, không chứng minh mọi câu/model/tài liệu đều đạt hoặc memory parity.
[Evidence portable](../research/reference-repo-reviews/evidence/2026-11-20/unified-quality/README.md)
giữ các lượt fail lẫn pass và ảnh/JUnit/hash.

**Team v5:**1/3 đạt, dù cả ba lượt lưu được đáp án. Một ca chặn peer thứ hai
do dự phòng input cho hai call dù task chỉ cần text; lead gọi đó là "bận".
Một peer còn lặp số trong parenthetical field/value. Source tiếp giảm chỉ dẫn
nguồn trùng lặp, cho empty-document/non-source peer dự phòng một call đầu;
mọi call sau vẫn giữ caller reserve. Capacity notice không cho diễn giải là
recipient bận. Echo chỉ gợi ý sinh một draft mới khi budget đủ, không xóa
data/citation/code bằng regex; draft mới vẫn qua source/safety gate.199 targeted
regression đạt, có biên reserve và reverify fresh draft. Không tăng actor
total budgets, không bảo đảm mọi paraphrase hoặc nhiệm vụ nhiều peer đều đạt.

**Live v6:**13/15 tổng, tách basic12/12 và team1/3 trên cùng source packing.
Ca hai thành viên Python thật đã tiếp nối đúng public work; ca đọc nguồn chạm
MAX_INPUT_TOKENS trước lead finish, ca partial vẫn lặp150. Audit run lỗi không
có echo rewrite; peer đã tốn22331 input qua3 generation/2 search, root total
25788 trước call tiếp vượt phần còn lại. Không đổi rubric hoặc gộp ca đạt giữa
lượt để nhận15/15;0 active runs, phiên QA revoke. Đây là giới hạn thực còn lại.
**Live v8:** chạy lại đủ12/12 ca cơ bản sau handoff đầu;0 active/session revoke.
Serving UI trên câu trả lời v8 đạt28 kiểm tra ở1440/390/320; không gửi AI/web.
Smoke bản nạp cuối15/15. Các số này không bao gồm nghiệm thu teamwork dài.

## Chia Lượt Theo Lựa Chọn User

User chọn **giữ32.000 input, chia qua nhiều lượt**, không tăng64.000. Source
`user-turn-continuation:v1` xử lý preflight MAX_INPUT_TOKENS của nhóm khi đã có
public peer hoàn tất: không gọi thêm model; bỏ draft ngắt giữa chừng, lưu một
notice vận hành cùng public work qua finalizer. `continuation` ghi phần việc
chưa xong và yêu cầu tin nhắn user mới, không ghi task thành công hay tự resume.
Notice là trạng thái do server tạo, không phải model giả nói đã tổng hợp.

Finalizer buộc đúng notice/outbox IDs, kiểm nguồn hiện hành/ACL/Stop; staged
Edit vẫn qua transaction branch. Không dùng nhánh này cho web/source-only,
chưa có peer hoàn tất, observed overspend, timeout, lỗi model/quyền hoặc các
budget khác. Lượt user sau nhận lại public context theo room và source marker
đã bỏ, phải lấy evidence hiện hành cho factual claims; không load failed private
history. Không có background retry, nâng budget, tự cấp tools hay durable wait.
18 targeted kiểm tra đầu đạt; hồi quy và live cuối được ghi theo receipt mới,
không lấy kết quả trước nhánh này làm chứng nhận source cuối.

**Structured carry:** latest saved handoff được chọn trong ContextService có
thể đưa tối đa3 đóng góp công khai/4200 ký tự vào `team_reply` lượt mới. Không
chép tool/private history hoặc chèn cùng nội dung hai lần. Tách khỏi history
text thông thường; hash recheck gồm metadata continuation, receipt vẫn bind
message theo owner/workspace/room/branch. Thu hồi/sửa context vẫn chặn.

**Live chia lượt chưa đạt:** v7 hai lượt0/2 theo rubric đã chốt: lượt đầu chưa
có peer hoàn tất, lượt sau có handoff thật + citation và26.358 input, nhưng
chưa giải quyết phần còn lại. V9 tiếp đúng phòng bị MAX_INPUT_TOKENS. Sau
structured carry, v10 đã có receipt thấy đúng public exchange, không vượt
32.000/hard-fail/nhắc lại150, nhưng vẫn không trả lời đúng trường tài khoản;
0/1, không đổi rubric để tính pass. Giữ mọi phòng/receipt;0 active và revoke
session sau từng lượt. Không nhận rằng prompt/carry đã giải quyết semantic
planning hoặc task completion. Gate chia lượt trong plan vẫn chưa tích.

Code còn gom lỗi kiểm chứng vào thông báo truy xuất không sẵn sàng. Sửa cuối
tách thông báo vận hành review budget/review outage khỏi retrieval outage thật,
giữ unreviewed draft bị chặn, metadata có `verification_budget_exhausted`.
Cachev26 không phát lại notice Chat cũ; không sửa lịch sử đã lưu. Đây là sửa
nguyên nhân hiển thị, không biến v7/v10 thành model pass hoặc tắt Critic.
Suite cuối provenance/source/Chat/actor135 đạt, kiểm riêng budget preflight,
review outage và retrieval outage, không lộ draft. Lượt unit v2 gọi sai một
tên file nên không collect test; giữ receipt lỗi, v3 đúng file đạt56 trước
structured carry cuối. Không tính lượt lỗi đường dẫn thành regression sản phẩm.
Chốt vận hành: backend + celery-agentic đã nạp source cuối, FE packagev2 ở
`http://localhost:5173`. Smoke cuối15/15; idle guard cuối0 runs/jobs và6 workers
không task. Container test riêng đã dừng; không còn lượt QA/model đang chạy,
không xóa thêm room hoặc thay tài liệu/Agent/skill/memory. PUML/SVG/PNG và
inventory đồng bộ; evidence pack có fingerprint/manifest, giữ cả fail và pass.

## Tiếp Lượt Hoàn Thiện20/11

Lượt này tiếp tục yêu cầu làm trọn plan, không đổi phạm vi các gate để ghi
hoàn thành. Đã thêm các lát cắt có thực thi và kiểm thử sau:

- **Giữ mục tiêu qua lượt:** `goal_message_id` trỏ USER yêu cầu gốc, chỉ
  nhận qua receipt/hash `kind=goal` cùng owner/workspace/room/branch. “Tiếp
  tục” không trở thành mục tiêu rỗng; không lấy goal hoặc kết quả từ failed
  private run. Tin nhắn mới vẫn tạo run/budget mới, không tự resume run cũ.
- **Budget actor:** draft và Critic cùng xem bounded visible excerpts
  (tối đa2200 ký tự/mảnh, chia tổng7200), giữ global indices và nguyên bản
  Evidence đã lưu. Không truy xuất/redraft thừa sau assistance đã review.
  Peer assistance phục vụ task riêng, source identity vẫn theo USER goal.
  Hướng dẫn chỉ là hint để bỏ eager search, không miễn publication gate;
  dữ kiện số tài khoản giả vẫn không được phát. Trần32.000 không tăng.
- **Context Sổ tay:** chung bounded selector, tối đa256 cặp sau reset của
  đúng trang; tối đa8 gần +4 cũ, budget10000/6000 byte và giữ nguyên cặp.
  UI history vẫn20 cặp. Gỡ marker cũ, source dependencies được flatten tối
  đa128 rồi kiểm lại trước/sau model, commit/history/replay; không trở thành
  evidence mới. Shared read locks cho hai trang đọc nguồn chéo không deadlock,
  vẫn giữ hash/ACL/revoke. Không page rolling summary hoặc Memori mới.
- **Lỗi provider:** Critic catch lỗi rồi trả refusal với provider/model null
  là verification outage, không đủ căn cứ báo model mismatch. Identity thật
  khác model chọn vẫn lỗi; unreviewed draft vẫn không publish.

### Kết Quả Riêng Của Lượt Này

Receipt `plan-completion-20261120-*` khác các suite trước ở trên; không cộng
test count hoặc thay kết quả cũ. Sổ tay v1=79 đạt; v2=81 đạt/1 lỗi fixture do
đọc ORM ID đã expire sau rollback, không phải source revoke được lọt qua.
Sửa fixture giữ ID trước rollback, v3=82/82:200 lượt, khác trang, reset, revoke
giữa generation và hai transaction đọc nguồn chéo. Core v1=73,v2=132 đạt.
Broad v1=812/812 trước eager-search hint cuối. Core v3 giữ81 đạt/1 fail vì
“Start by…” bị coi là fact; source sửa riêng eager-search admission, không đổi
claim classifier để miễn source. Core v4=83/83, có adversarial account number.
Broad v2 trên source cuối đạt815/815, một cảnh báo deprecation NumPy/FAISS,
không thay dependency để che warning. Đây là regression kỹ thuật, không phải
815 câu được model thật trả lời đúng hoặc nghiệm thu toàn plan.

**Model thật:** v11 team0/3 theo rubric chốt, dù có peer nguồn đã publish và
typed handoff thật. Một ca peer mất dữ kiện/citation, một ca actor/provider
lỗi, một ca lead chỉ handoff nên chưa task complete. V12 tiếp đúng room
`3177a311-928d-4a5c-8631-9aa18c0f5c30` đạt0/1: provider503/429 trong Critic
bị ánh xạ nhầm model mismatch. Sửa ánh xạ và thử v13 duy nhất sau restart:
0/1, lần này provider503 “No capacity” rồi429 quota ngay generation đầu,
`AGENT_ACTOR_EXECUTION_FAILED`. Không có assistant mới; không lấy đáp án cũ
để báo đã nhớ/hoàn thành. Mỗi lượt đều0 active và revoke phiên QA khi kết thúc.
Không đổi model/key/account/grant, không gửi thêm lượt khi quota đã hết.

**Chốt source cuối:** broad v2=815/815, core v4=83/83, Sổ tay v4=82/82.
Không cộng tổng các suite. Backend + celery-agentic đã nạp source cuối sau
idle guard v4=0; smoke sau nạp cuối15/15. Guard cuối=0 active runs/jobs,
6 workers không active/reserved/scheduled task. Helper test đã dừng, không
còn phiên QA/model đang chạy. Giữ ứng dụng5173, không xóa thêm room hoặc đổi
model/key/grant/tài liệu/Agent/skill/memory của user.

Smoke sau nạp v3 cũng15/15; không FE source/build mới trong lượt này, package
`20261120-notebook-quality-v2` tiếp tục ở5173. PUML được check/render lại,
checklist644 chỉ thêm tiêu chí để trống, không chạy lại chiến dịch hoặc sửa
kết quả nghiên cứu23/10. Evidence mới có fingerprint riêng, không sửa pack cũ.
[Pack lượt này](../research/reference-repo-reviews/evidence/2026-11-20/plan-completion/README.md)
giữ các XML fail/pass, live v11..v13, idle/deployment và manifest SHA256.

## Chưa Nghiệm Thu

CAP26-03..08 vẫn mở: control plane policy đầy đủ, page rolling summary,
memory lifecycle/index/graph, Vision/Study/image/export adapters và full Research.
Sổ tay đã có bounded old-episode recall, không tự có toàn memory của Chat. Common
prompt không chứng minh mọi câu đều tự nhiên, hết lặp hoặc đúng sự thật.
Nhóm còn cần kiểm semantic-delta/provider với model thật. Benchmark bốn bề mặt
phải khóa rubric/held-out, cùng model/nguồn/quyền và tổng budget, đo chất lượng,
coverage/citation/token/latency; smoke vận hành không thay nghiên cứu đó.

Không xóa thêm hội thoại huhuhu, thay Agent/skill/memory hoặc bật web vì nguồn
yếu. Kết quả nghiên cứu23/10 giữ nguyên, không gán cho runtime20/11.
