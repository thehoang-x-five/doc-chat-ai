# Câu trả lời tự nhiên và nguồn thiếu

Ngày16/11/2026, Asia/Bangkok. Thực thi điều chỉnh được duyệt trong plan3.12.
Không phải chứng nhận hoàn tất toàn bộ Agent hoặc benchmark trí thông minh.

**Yêu cầu UI tiếp nối16/11:** icon/popover thông tin nguồn đã được gỡ khỏi
source FE theo yêu cầu mới. Mô tả và receipt popover bên dưới là snapshot trước
yêu cầu này; đọc [báo cáo header/bộ nhớ](CHAT_HEADER_CONTEXT_2026_11_16.md) cho
thay đổi và kiểm chứng mới. Source gate và citation không bị gỡ theo icon.

**Chốt source16/11:** FE đang chạy5173; backend cache v20, Critic v12,
assistance v2. Regression cuối465 đạt; FE163 unit/typecheck/lint/build đạt.
Lượt model đầy đủ gần nhất v10 đạt20/23; kiểm lại14 ca trọng điểm trên v20
v11 đạt13/14, không phải lượt full23 mới. Chat3/4, direct6/6, nhóm4/4 theo
rubric hiện hành. Một ca Chat partial còn bỏ tổng tiền khi catalog gộp với
nhận định thiếu nguồn. Không hạ tiêu chí hoặc nhận đã hoàn tất100%.

## Hành Vi

- Một Chat mặc định xử lý có nguồn, một phần nguồn và kiến thức chung; không
  hiện ba mode cũ trong Chat hoặc FloatingChatBubble.
- Bỏ nhãn/câu dẫn chèn cứng ở policy, PromptBuilder và actor instructions.
  Model tự diễn đạt; provenance vẫn ở metadata. Không suy nguồn từ văn phong.
- `answer_assistance.py`: khi gate không đủ nguồn, giữ nguyên claim đã xác
  minh và cho model viết thêm khái niệm/phương pháp/ví dụ giả định hữu ích.
  Không đưa rejected draft, raw memory hoặc private peer history vào bước này.
  Review độc lập có typed strict booleans kiểm usefulness/source boundary và
  private/live/citation safety; không nhận rewrite làm evidence mới.
- Tối đa2 call, model hiện hành, input/output/step/time/cost budget chung,
  reserve caller khi là peer, TurnRuntime scope/cancel trước/sau call. Không
  tự thêm quyền/tool. Source-only giữ riêng, không được lách bằng assistance.
- Model/review/budget lỗi thì giữ giới hạn an toàn; thông báo lỗi cuối cùng
  vẫn có fallback tĩnh. Không hứa mọi tình huống đều sinh được văn phong mới.
  Review model là heuristic, không chứng minh không bao giờ hallucinate.
- Web tạm khỏi luồng UI chính và Settings keys: không CTA, không tự đọc
  capabilities/search hoặc mời web khi nguồn yếu. API/grants/security module
  giữ nguyên tùy chọn, provider mặc định chưa cấu hình, không sửa `.env`.
- Bỏ trace kỹ thuật cũ khỏi composer, giữ Stop/error/retry và server lifecycle.
- Peer public responses có `cited_content` và citation payload riêng sau gate/
  quyền nguồn. `content` plain cũ giữ identity cho feedback/pin/context. Không
  gắn nguồn giả vào lời xác nhận tạo file. Lời nói + file cùng actor delivery
  gom một response/avatar; các delivery/Agent khác vẫn tách riêng.

## Kiểm Chứng

Workspace được tạo mới và giữ lại đúng tài khoản người dùng đã xác nhận
`52300065@student.tdtu.edu.vn`: `552f9b76-b120-47d1-8daf-ca8c87a7b0e3`, tên
`Kiểm thử Agent & nguồn yếu - 15/11/2026`. Dùng dữ liệu QA, fixture model
`gemini-3.1-flash-lite`; Agent QA đã được người dùng đổi Auto nên có model
thực tế khác, xem từng metadata bên dưới. Không đổi provider/Google session/.env/cổng.

| Receipt | Phạm vi | Kết quả |
|---|---|---|
| agent-workspace-acceptance-20261115-v1.json | 20 ca model thật baseline | 12 đạt, 8 không đạt |
| agent-workspace-acceptance-20261116-v2.json | 20 ca model thật sau sửa | 18 đạt, 2 không đạt |
| agent-workspace-acceptance-20261116-v3.json | 3 ca giải thích Python ngoài học liệu | 2 đạt, 1 bị rubric đánh dấu |
| agent-workspace-acceptance-20261116-v4.json | 23 ca model thật trước guard cuối | 22 đạt, 1 không đạt |
| agent-workspace-acceptance-20261116-v5.json | 9 ca sau guard absence quá chặt | 6 đạt, 3 không đạt; không dùng làm receipt đạt |
| agent-workspace-acceptance-20261116-v6.json | Agent QA đã được người dùng đổi revision/model sang Auto | 1 ca trước HTTP409; không phải lượt quality hoàn chỉnh |
| agent-workspace-acceptance-20261116-v7.json | 23 ca với revision hiện hành, trước sửa partial refusal/quote exemption | 21 đạt, 2 không đạt; giữ receipt gốc |
| agent-workspace-acceptance-20261116-v8.json | 23 ca sau guard literal/partial refusal | 19 đạt, 4 không đạt: ba partial quá chung, một conflict mất mảnh có citation |
| agent-workspace-acceptance-20261116-v9.json | 23 ca assistance v2/Critic v12 | 22 đạt, 1 nhóm lỗi AGENT_CITATION_INVALID; session đã revoke, active runs0 |
| agent-workspace-acceptance-20261116-v10.json | Full23 sau sửa delegation, trước gate ID v20 | 20 đạt, 3 không đạt: sai mã, citation lời dẫn, file có thật nhưng câu xác nhận sai schema |
| agent-workspace-acceptance-20261116-v11.json | 14 ca trọng điểm trên v20, không full23 | 13 đạt, 1 Chat partial chưa giữ tổng tiền; owner đúng, session revoke, active runs0 |
| natural-source-regression-20261116-v14.xml | Backend source policy/assistance/actor/context/citation/group-directory/RAG | 382 đạt, DB/provider fixtures theo test; xem lượt khóa source cuối bên dưới |
| natural-source-regression-20261116-v15.xml | Thêm lifecycle/Stop, whiteboard và direct dispatch sau sửa giao việc | 456 đạt |
| natural-source-regression-20261116-v16.xml | Cùng suite mở rộng +9 ca nhận diện mã tài liệu/không lách bằng task | 465 đạt trên source cache v20 |
| FE unit | Unit toàn bộ fe tại lượt16/11 | 163 đạt |
| Browser học liệu | UI thật, API doubles, lọc/nhãn/archive/restore/xóa/mobile | 49 đạt, source fingerprint trước/sau bằng nhau |
| Source details / team browser | Component thật, synthetic source/activity/API | 12 / 34 đạt |

Không cộng subcheck thành ca model hoặc coi các số trên là nghiệm thu toàn hệ.
Các receipt có transcript/metadata thật được giữ nguyên tại
[portable evidence](../research/reference-repo-reviews/evidence/2026-11-16/natural-source/README.md).
Hai lỗi v2 cần giữ làm regression: Chat đưa thêm số tiền của hóa đơn khác mã
dù đã phân biệt mã; Agent kết luận thiếu mã hóa đơn từ các đoạn trích quá
rộng và policy có thể báo supported. Đây là lỗi relevance/coverage, không phải
bằng chứng tiền của mã cần hỏi đã được xác minh. v3 Agent giải thích được
Python và không cite đoạn code, nhưng có citation ở phần mở đầu mô tả hóa
đơn; rubric đòi không citation toàn câu nên đánh dấu. Không sửa receipt hoặc
hạ tiêu chí sau khi thấy đáp án. Prompt đã siết đúng thực thể và bỏ phần
inventory nguồn không liên quan; không coi chỉnh prompt là bảo đảm tuyệt đối.

Lỗi baseline đã sửa: waiver intent, adapter [] của actor mở rộng sai,
quota công cụ/caller reserve và peer citation bị strip trước render. Chat API
cũ vẫn normalize [] thành toàn workspace theo contract hiện có; không nhận
adapter fix đã đổi ngầm mọi client hoặc quyền. Xem chat_modes_matrix.md.

Các lỗi fixture/import/prompt và build thiếu RAM được giữ, không biến receipt
thất bại thành đạt. Lượt v6 có 1 fixture dùng code list không bọc Markdown,
đã sửa thành inline/fenced code và kiểm lại v7, không nới gate citation.

## UI16/11

- Học liệu: menu Tag chỉ thêm nhãn/phân loại AI, nút ListFilter riêng có bốn
  lựa chọn; radio/checkbox thể hiện trạng thái. Bộ lọc không đổi grants nguồn.
- Archive Chat/nhóm cạnh chọn nhiều; bỏ khỏi Settings. Link Settings cũ redirect
  sang archive cùng workspace. URL giữ archive khi mở room và F5; restore không
  mất lịch sử/thành viên. Directory nhóm đang dùng lọc is_archived=false.
- Tên và ba chấm giữ semantic Link/button riêng nhưng dùng một nền row cho
  hover/focus/active/menu-open. Tên nhóm12px, tiêu đề bong bóng12px regular,
  user bubble dùng bg-muted/text-foreground như màu trung tính của Chat chính.
- Info nguồn13px chỉ mở typed provenance/gaps, không phải confidence %, cảnh
  báo buộc từ chối hoặc nút tìm web. Background không có footer nguồn thừa.
- Bỏ câu fallback cũ đòi người dùng cung cấp tài liệu. Bình thường assistance
  do model viết; provider/review/budget không cho phép thì vẫn có giới hạn an
  toàn ngắn, không hứa sinh prose mới khi model đang lỗi. Cache policy v18
  ngăn reuse câu trả lời cache policy cũ. Lịch sử Message cũ không bị viết lại.

## Sửa Sau Live Review

Lượt v4 Agent mở đầu rằng hóa đơn không chứa kiến thức lập trình; nguồn chỉ
là vài đoạn trích nên không đủ để kết luận toàn nguồn. Guard ban đầu chặn
cả câu ghép có tổng tiền đúng và nhận định thiếu số tài khoản. Lượt v5 giữ
lại regression này: Chat mất cả phần đủ dữ kiện, Agent missing vẫn có một
nhận định độc quyền về corpus, nhóm gặp `AGENT_CITATION_INVALID`. Không lấy
việc v4 đạt22/23 che đi regression v5.

Source tiếp nối16/11:

- `ClaimVerification.source_quote` tùy chọn, max500, Critic v11 yêu cầu quote
  về đúng chủ đề/trường thiếu, không lấy một phủ định khác trong nguồn làm
  chứng cứ. Lượt v17 từng miễn guard cho quote phủ định có thật; v7 cho thấy
  điều này chưa đủ: câu nguồn không có trường tài khoản không chứng minh nó
  không có kiến thức Python. **Đã bỏ miễn trừ theo quote hiện diện**; guard hữu
  hạn chỉ nhận literal negative assertion trong evidence đã cite. Paraphrase/
  dịch phủ định được xử lý bảo thủ, có thể chuyển sang scoped help qua review.
- `unaudited_absence` là guard VI/EN hữu hạn, không phải kiểm chứng logic tổng
  quát hoặc đầy đủ mọi ngôn ngữ/paraphrase. Semantics vẫn phụ thuộc reviewer;
  không nhận đã có toàn văn audit hay coverage benchmark. Unit negative cho
  quote có thật nhưng sai chủ đề giữ regression này.
- Assistance không được khôi phục corpus audit vừa bị chặn. Log chỉ state/
  boolean/run ID, không nội dung câu hỏi/candidate/tài liệu/memory/token auth.
- Actor có tối đa1 lần rewrite nếu citation ngoài visible set, chỉ trong step/
  token/time/cost budget hiện hành và reserve caller. Không tự bỏ citation rồi
  phát private fact, không thêm nguồn/quyền. Lặp sai vẫn fail closed.
- Aggregate refusal của mixed draft giữ riêng original factual claim đã có
  supported verdict/evidence chính xác; không xuất draft/revised_answer bị từ
  chối. Contract issue, contradiction, invalid citation, retrieval/review outage
  hoặc yêu cầu thời sự thiếu nguồn vẫn veto. Refusal toàn câu dù từng claim đều
  được mark supported không tự trở thành accepted. v7 Agent có 2/3 claim đúng
  nhưng mất tổng tiền vì veto toàn câu; regression mới khóa trường hợp này.
- Cache `policy:v18-verified-partial-claims` loại đáp án cache cũ. Không migration
  DB, không thay Message lịch sử, `.env`, Login hoặc cổng. Quote là dữ liệu
  review JSON có giới hạn, không phải một kho memory/nguồn mới.

Kết quả source cuối/rollout và receipt live kế tiếp được ghi ở phần chốt bên
dưới; ghi chú sửa source ở đây không tự nghiệm thu.

Lượt v6 dừng vì server từ chối Agent revision cũ đúng cơ chế. Evaluator resume
đọc lại Agent qua API hiện hành, xác nhận owner/workspace/status, chỉ cho phép
thay đổi model; không ghi đè prompt, skill, grants hoặc memory của người dùng.
Agent QA đã đổi Auto nên model thực tế v7 có cả `gemini-3.5-flash-lite` và
`gemini-3.1-flash-lite`; top-level fixture model không đại diện mọi delivery.
Đây không phải paired same-model benchmark. Session v7 đã revoke, active runs0.

Các ca thiếu hóa đơn có thể pass kiểm tra không đoán nhưng vẫn chỉ ra câu
fallback ngắn; đó **không** là bằng chứng đã đạt trọn vẹn usefulness/naturalness.
Không sửa rubric để tăng điểm, không sửa câu trả lời lịch sử thành đáp án mới.

Lượt v8 giữ được tổng tiền nhưng ba ca partial dùng câu giới hạn quá chung,
không nhắc rõ số tài khoản còn thiếu. Một ca conflict mất tổng tiền thứ hai vì
catalog tách dấu phẩy trước `và` bên trong phép tính ngoặc đơn: chỉ mảnh thuế
còn citation. Sửa tiếp có chủ đích, không đổi rubric:

- Assistance v2 chỉ diễn đạt trường/câu hỏi chưa xác nhận và cách kiểm tra;
  không kể nội dung/tình trạng corpus. Không ấn định câu dẫn. Payload bỏ numeric
  citation khỏi bản sao verified blocks để không seed marker vào phần uncited;
  bản đã xác minh xuất cho người dùng giữ nguyên text/citation. Không truyền
  rejected draft hoặc dữ kiện thiếu vào model helper.
- Critic v12 giữ câu có phép tính ngoặc đơn thành đơn vị claim thay vì tách
  comma clause thành mảnh không chủ ngữ/citation. Đây là bảo thủ về catalog,
  không tự thừa kế một nguồn sang mọi ý chưa được review. Không tuyên bố đã có
  semantic sentence parser hoàn chỉnh cho mọi Markdown/ngôn ngữ.
- Cache v19-specific-missing-help; review/grants/budget/outage veto giữ nguyên.
  Log rejection chỉ mã nguyên nhân, không question/candidate/credential.

v9 đã qua các ca partial Chat/direct, conflict, bổ trợ ngoài học liệu, memory
riêng và tạo file thật. Ca nhóm partial còn lỗi: leader giao nhiệm vụ có `[1]`
cho reviewer chưa đọc nguồn nào; citation của caller lọt vào task, reviewer
lặp marker và làm root thất bại. Sửa tiếp chỉ ở boundary giao việc:

- Bỏ prose citation trong task trước giao; giữ nguyên code literal như `[1]`
  trong inline/fenced code. Không chuyển quyền nguồn hoặc history riêng của
  caller sang recipient. Người nhận phải tự truy xuất đúng grants.
- Rewrite một lần thấy được draft bị từ chối của chính actor, không chỉ một
  câu báo sai thiếu ngữ cảnh; bản đó không vào public response.
- Peer lặp `AGENT_CITATION_INVALID` bị fail riêng, không xuất draft; leader nhận
  structured failure và có thể tiếp tục từ công việc hợp lệ. Root lặp sai vẫn
  fail closed. Đây không phải tự chữa citation bằng cách xóa marker khỏi fact.
- Model mismatch, scope/revocation, HTTP/Stop và budget failures vẫn dừng như
  trước. Test negative khóa các đường này. Không bỏ quyền chỉ để hoàn thành.
- BASE_PROMPT dùng chung còn sót yêu cầu label background đã bỏ; boundary dùng
  lời tự nhiên, không tên ba mode hoặc nhãn AI bắt buộc.

Fixture kiểm delegation lần đầu dùng câu invoice nhưng chưa stub assistance;
receipt group-recovery-v2 giữ1 fail/79 pass. Sửa fixture sang tác vụ kế hoạch
để đo riêng citation transfer, không nới source gate. Full regression tiếp theo
bao gồm lifecycle/whiteboard/direct-dispatch; xem receipt cuối thay vì cộng số.

v10 còn lộ relevance failure: model nói đúng tiền của HD-QA-001 nhưng người
dùng hỏi HD-QA-CHUA-CO. Gate không chỉ kiểm đúng fact; bản tiếp theo kiểm mã
nguồn tường minh sau nhãn invoice/contract/document ID hoặc hóa đơn/hợp đồng/
mã tài liệu. Mã phải xuất hiện đúng token trong title/excerpt của evidence đã
cite, không khớp prefix hoặc thay bằng mã khác. Original user goal ưu tiên mã
trong task để không lách bằng giao việc. Không tự thay câu hỏi, không broaden
document selection hoặc dùng memory làm bằng chứng. General help vẫn có thể
được review sau khi loại claim sai đối tượng. Cache v20 loại kết quả cache cũ.

Đây là guard VI/EN hữu hạn cho mã có dấu nối/gạch chéo, không semantic entity
resolution cho mọi tên, số thuần, đa ngôn ngữ hoặc toàn bộ quan hệ tài liệu.
Nếu mã chỉ có ở phần khác không thuộc title/excerpt đang cite, gate có thể
bảo thủ hơn cần thiết. Không nhận đây là chứng minh tuyệt đối về relevance.

## Rollout Và Receipt Cuối

FE đang ở `http://localhost:5173`, package `20261116-natural-source-v4`.
`serving-source-identity.json` đối chiếu source FE, local bundle, HTML thật và
image đang phục vụ, bốn kiểm tra đạt; không chỉ kiểm file build trên đĩa.
Source SHA-256 `b018c495780c6ad38b214943c3f4838038c3c7702682eb1fb739e8c94b9cdce9`;
bundle SHA-256 `a4a286678a29304958f663ce50256863ac64bdf08276290f2627147bae08f26a`.

FE final:163 unit/typecheck/lint đạt. Build package v4 đạt, còn cảnh báo chunk
trên500KB, không sửa dependency/.env/auth để giấu cảnh báo. Deployment14 kiểm
HTTP/cache/proxy/SPA đạt sau nạp backend. Readiness dùng `/healthz` của Nginx
và `/api/health` qua proxy; `/health` trên FE không phải endpoint hợp lệ.

Một lượt build đầu thiếu RAM làm Docker Desktop/WSL ngắt; receipt package v2
thất bại được giữ. Engine/dịch vụ/DeepTutor đã khôi phục, không reset volume,
không đổi cổng hay auth. Cảnh báo import passlib/bcrypt là tồn tại trước, không
được tính là lỗi testcase mới hoặc tuyên bố đã sửa trong phạm vi này.

Lúc tiếp nhận lại phiên, Docker Desktop đã tắt, không còn engine/process; đã
dùng lệnh start chính thức để phục hồi. Không suy nguyên nhân lần tắt này là
OOM nếu không có log chứng minh. Các container dự án và DeepTutor đã chạy lại;
helper regression được dừng sau kiểm thử. Không có reset hoặc xóa dữ liệu.

Browser serving v9 đạt28, có F5, một avatar cho file+lời nói, nguồn peer,
archive/restore nhóm/direct, menu lọc và bố cục. Ảnh320/390 ban đầu đang mở hồ
sơ nhóm, không đủ chứng minh vùng câu trả lời mobile. Script được mở rộng để
đóng panel và kiểm riêng chat ở1440/390/320. Một lượt mở rộng dừng do thiếu
wait selector sau navigation; giữ receipt/ảnh lỗi, thêm wait chứ không đánh dấu
đạt. Kết quả lượt mở rộng cuối được ghi ở dưới.

Lượt v11 chạy đúng14 ca: missing/supported/partial/supplement trên ba bề mặt,
cộng memory/file direct. Ba ca hỏi hóa đơn chưa có đều đạt, không tình nguyện
đưa tiền của mã khác. Nguồn đủ và bổ trợ Python đều đạt; memory/file direct
đạt. Chat partial có13 ca khác đạt nhưng chính nó còn lỗi completeness: một
catalog claim chứa cả tổng tiền và nhận định thiếu trường, guard loại cả
claim. Câu trả lời vẫn giúp kiểm tra tài khoản, không bịa, nhưng chưa giữ đủ
phần đúng. **Đây là lỗi sản phẩm còn mở**, không biện hộ bằng an toàn hay test
unit. Không suy guard ID mới gây lỗi này: metadata không có identity gap.

v10 citation rubric đánh dấu group vì lời dẫn nói tài liệu là dữ liệu QA có
citation; code Python không bị gán nguồn hóa đơn. Đây là nguồn thật nhưng
phần dẫn thừa và không đạt rubric zero-citation, không sửa điểm sau khi đọc.
Ca file v10 tạo/tải file thật được nhưng model lặp sai action schema nên không
có câu xác nhận hoàn tất. v11 tạo file+lời nói đạt lại; giữ v10 để thấy độ ổn
định chưa tuyệt đối. Không dùng server đoán lời agent để che lỗi provider.

Backend-source-identity-v20 kiểm445 file app/test/evaluator trong cả backend
và Agent worker khớp worktree; hai process đã restart sau idle guard0.
Deployment-final14 đạt. Browser31 kiểm với actual messages v11, không API/model
doubles hoặc lượt AI mới, có F5, file+lời nói cùng avatar, nguồn peer, archive/
restore và riêng vùng chat mobile. Phiên QA revoke, trạng thái archive gốc
được khôi phục. Không động phiên Google đang dùng và không kiểm consent mới.

Receipt/ảnh nằm trong portable evidence, có manifest hash. PUML06/SVG/PNG,
inventory, plan và handoff đã đồng bộ. Hash/source/UI tests không chứng nhận
chất lượng mọi câu trả lời hoặc mọi yêu cầu Agent. Tất cả lỗi cũ vẫn được giữ.

## Agent So Với Chat

| Nội dung | Chat thường | Agent riêng / nhóm |
|---|---|---|
| Lõi sinh câu trả lời | TurnRuntime + model/provider + source policy | Cùng lõi; mỗi delivery có identity/model/history/tool loop riêng |
| Nguồn yếu | Ưu tiên học liệu; general help qua policy/assistance | Cùng gate cho direct và mỗi peer, không đoán private/live facts |
| Cá nhân hóa | Personal Memori/semantic recall/graph, history/summary và cache | Reviewed memory riêng theo owner/workspace/Agent; nhóm có kho riêng, không tự đọc kho cá nhân |
| Personal Memori | Có orchestration của Chat | personal_memori_search opt-in, direct-only, không mặc định/nhóm/Edit; chưa bằng toàn stack Chat |
| Kỹ năng/công cụ | Router/tool integrations của Chat | SKILL.md có revision/hash; grants độc lập, skill không tự cấp quyền |
| Tệp | Study exports theo loại | Markdown thật có creator/run/download; không phải shell hoặc mọi loại file |
| Nhóm | Không có peer | Coordinator đã lưu; mỗi recipient chạy thật, public work ledger/history dùng chung, private history không bị share |
| Giới hạn | Luồng Chat hiện hữu | Chưa đủ adaptive RAG, semantic/graph Agent-memory, toàn bộ Study/ảnh/media hoặc durable human wait/resume |

Agent không tự thông minh hơn chỉ vì đặt tên/skill. Chuyên môn và công cụ có
thể phù hợp việc hơn, nhưng chất lượng còn phụ thuộc model, nguồn, budget và
policy. Nhóm thêm round/cost/latency, không phải bằng chứng độc lập nếu các
Agent cùng đọc một nguồn. Chưa được nói đã ngang toàn bộ Chat thường.

## Nghiệm Thu Lại

Đã thêm 17 tiêu chí ADD26-01..17 **để trống** vào
[checklist644](../reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md#bổ-sung-1611-chat-agent-và-nguồn-yếu),
link từ plan3.12. Không chạy chiến dịch644 hoặc tick thay từ unit/browser
trong phiên này; không sửa trạng thái hoặc 644 mã gốc.

## Phạm Vi Còn Mở

Ưu tiên BUILD-73/PARITY-03/S3: atomic source claims có binding citation rõ,
giữ phần verified khi cùng câu có limitation; nếu dùng model tách/rewrite thì
phải verify lại trên evidence hiện hành trong budget, không coi rewrite là
nguồn hoặc cắt/xóa citation để hợp thức hóa fact. Kiểm lại ca Chat partial v11
trên cùng model và corpus, thêm adversarial mixed sentence/table/parenthesis.
Tiếp theo là output-schema reliability sau tool success và bỏ dẫn nguồn thừa
cho câu hỏi thuần khái niệm. Không nới quyền hay gate để lấy điểm cao.

Không đóng PARITY-03..06, memory/graph/Study/image parity, durable wait/resume,
hoặc full deep research. Web không phải điều kiện bắt buộc của Chat học cá
nhân, nhưng không được hứa dữ kiện thời gian thực khi không có nguồn mới.
