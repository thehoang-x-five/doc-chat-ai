const FLOW_THEORY = {
  '01': 'Kiến trúc chia hệ thống theo bounded flow để mỗi miền sở hữu API, logic và trạng thái của mình. Các miền chỉ phối hợp qua contract thay vì gọi chéo dữ liệu tùy ý.',
  '02': 'Identity xác lập ai đang thao tác, workspace nào được truy cập và quyền nào được phép. Mọi dữ liệu nghiệp vụ phải được kiểm tra theo principal và membership trước khi đọc hoặc ghi.',
  '03': 'Quản lý model tách credential, catalog và runtime routing. Request chỉ dùng credential của đúng người dùng; Auto router chọn model theo capability, quota và health rồi fallback có kiểm soát.',
  '04': 'Ingestion biến nguồn không đồng nhất thành bằng chứng có cấu trúc và provenance. Chỉ phiên bản đã index thành công mới được retrieval nhìn thấy; graph được công bố qua staging để tránh đọc trạng thái dở dang.',
  '05': 'Retrieval kết hợp semantic, lexical và relational evidence. Kết quả phải qua scope, fusion, rerank và canonical citation trước khi được đưa vào prompt để giảm bỏ sót nhưng vẫn ngăn nguồn giả.',
  '06': 'ChatPipeline là state machine theo request: xác thực, safety, route, lấy context, sinh, kiểm chứng và commit. Ba mode dùng chung giao thức SSE nhưng khác nguồn tri thức được phép sử dụng.',
  '07': 'Agentic runtime dùng typed DAG có ngân sách thay vì chuỗi prompt tự do. Coordinator lập kế hoạch, Evidence thu bằng chứng, Learning Decision xếp hạng hành động và Critic quyết định accept/revise/retrieve/refuse.',
  '08': 'Memory tách continuity ngắn hạn, rolling summary, fact dài hạn đã duyệt và graph cá nhân. Tách lớp giúp kiểm soát consent, độ mới, phạm vi factual và chiến lược recall.',
  '09': 'Study runtime coi mỗi tác vụ là durable job. Input được snapshot, worker sinh output theo schema, validator kiểm tra hình dạng rồi ArtifactViewer chọn renderer đúng loại dữ liệu.',
  '10': 'Operations biến event runtime thành quan sát, cảnh báo và recovery. Analytics, feedback, notification và health phải có ownership, persistence và degraded-state rõ ràng.',
};

const LANE_THEORY = {
  source: 'Lớp tiếp nhận nguồn chuẩn hóa cách người dùng chọn file, URL hoặc nội dung thủ công trước khi backend tạo phiên bản tài liệu.',
  extract: 'Lớp extraction chuyển byte/media thành các phần tử nội dung có kiểu và vị trí nguồn; nó chưa làm mất provenance để các bước sau còn truy ngược được.',
  clean: 'Lớp tiền xử lý loại nhiễu và chuẩn hóa biểu diễn nhưng phải giữ nguyên ý nghĩa, cấu trúc và locator của nguồn.',
  chunk: 'Lớp chunking tạo đơn vị retrieval đủ nhỏ để tìm chính xác nhưng đủ lớn để giữ ngữ cảnh; embedding phải có quan hệ một-một với chunk.',
  index: 'Lớp index công bố lexical và dense index trong một transaction để retrieval không nhìn thấy nửa bộ dữ liệu.',
  graph: 'Lớp graph trích entity/relation vào namespace staging; dữ liệu mới chưa được đọc cho tới khi publication fence chuyển về stable.',
  publish: 'Publication là thao tác thay thế phiên bản có kiểm chứng: publish bản mới trước, xác nhận đọc được rồi mới retire bản cũ.',
  analysis: 'Phân tích query xác định loại nhu cầu và lập kế hoạch retrieval bất biến; bước này không tự tạo bằng chứng.',
  channel_detail: 'Các kênh retrieval tối ưu cho tín hiệu khác nhau: vector cho ngữ nghĩa, PostgreSQL FTS cho từ khóa hiếm, native index cho ảnh/bảng và graph cho quan hệ nhiều bước.',
  fusion_detail: 'Fusion hợp nhất thứ hạng thay vì so trực tiếp score khác thang đo, sau đó mới kích hoạt fallback nếu bằng chứng vẫn yếu.',
  evidence_contract: 'Evidence contract giữ nội dung, định danh chunk và provenance trong cùng một kiểu dữ liệu để rerank, prompt và citation không lệch nhau.',
  generation: 'Generation chỉ nhận evidence đã xếp thứ tự và contract citation; model không được phát minh marker ngoài tập nguồn có sẵn.',
  request: 'Request boundary xác lập conversation, mode, scope và khóa chống xử lý trùng trước mọi tác vụ tốn tài nguyên.',
  safety: 'Safety chạy trước model/retrieval để input bị chặn hoặc làm sạch không rò sang downstream hay background job.',
  routing: 'Routing chọn đường xử lý nhỏ nhất đáp ứng yêu cầu: direct, LLM-only, RAG hoặc Agentic; route không được làm yếu policy người dùng đã chọn.',
  context: 'Context orchestration hợp nhất history, summary và memory trong token budget trước khi retrieval evidence được đóng gói.',
  retrieval: 'Retrieval phải giữ deadline chung và ACL ở cả trước lẫn sau tìm kiếm; retry không được vô hạn hoặc reset toàn bộ thời gian.',
  final: 'Finalization lưu đúng nội dung đã phát cho client cùng citations, metadata và background commands để reload không đổi nghĩa câu trả lời.',
  edit: 'Edit sinh nhánh thay thế trên staging; hội thoại cũ chỉ bị thay khi branch CAS và transaction cuối cùng cùng thành công.',
  agent_runtime: 'Agent runtime lưu run/step/evidence có version để UI quan sát được hành động mà không lưu chain-of-thought.',
  agent_verify: 'Verification phân rã draft thành claim có kiểu, kiểm citation và chỉ cho phép vòng sửa hữu hạn theo global budget.',
  agent_recovery: 'Recovery dùng checkpoint, lease và stable idempotency key để worker tiếp quản run chết mà không gọi tool hoặc finalizer hai lần.',
  password_flow: 'Password/OTP flow chống brute force bằng rate limit, TTL, số lần thử và hash một chiều; lỗi trả về không tiết lộ account có tồn tại.',
  google_flow: 'OAuth dùng state chống CSRF để ràng buộc request bắt đầu với callback; state phải dùng một lần và có TTL.',
  token_flow: 'Access token sống ngắn phục vụ API; refresh token sống dài hơn nhưng được hash, rotate và revoke để giảm thiệt hại khi rò rỉ.',
  workspace_flow: 'Workspace authorization là RBAC theo membership. Global login không đồng nghĩa có quyền trên mọi workspace.',
  admin_flow: 'Admin mutation phải giữ invariant hệ thống, đặc biệt không được xóa quản trị viên hoặc owner cuối cùng.',
  keys: 'API key được mã hóa bằng khóa credential riêng, chỉ giải mã trong request scope và không bao giờ trả plaintext về UI.',
  cloud: 'Cloud account chứa OAuth token và quota; state OAuth cần Redis dùng chung, còn file account cần khóa liên tiến trình và atomic replace.',
  runtime: 'Runtime routing lọc candidate theo capability, credential, quota và cooldown trước khi thử provider theo thứ tự mạnh đến yếu.',
  monitor: 'Provider monitoring phân loại lỗi để quyết định retry, rotate, cooldown hay yêu cầu người dùng sửa credential.',
  short: 'Short-term memory dùng các turn gần nhất để giải đại từ và giữ mạch; nó không phải nguồn factual độc lập.',
  rolling: 'Rolling summary nén hội thoại dài theo version; bản mới nhất giữ continuity, bản cũ được chọn lại bằng semantic similarity khi liên quan.',
  long: 'Long-term memory chỉ recall fact đã được duyệt, có embedding và scope user/workspace; pending candidate tuyệt đối không được đưa vào prompt.',
  merge: 'Context bundle cache ba nhánh recall; rolling summary được đọc riêng rồi prepend sau bước trim history để tránh cache sai lifecycle.',
  review: 'Consent boundary biến fact do AI đề xuất thành pending record; chỉ thao tác approve của người dùng mới promote nó thành long-term memory.',
  enrich: 'Enrichment tạo vector và triple sau khi fact đã commit. Graph edge phải liên kết ngược về fact làm evidence để có thể thu hồi chính xác.',
  consistency: 'Cache invalidation chạy sau commit và theo user scope; shared workspace không được làm lẫn memory giữa các thành viên.',
  selection: 'Study configuration xác định source, action, mode, prompt, count và model trước khi tạo immutable input snapshot.',
  dispatch: 'Durable dispatch ghi Job trước khi gửi broker. Reconciler có thể phát lại Job pending nếu broker lỗi mà không tạo tác vụ mới.',
  catalog_notes: 'Nhóm tác vụ văn bản khác nhau ở mục tiêu nhận thức: nén, tổ chức, trích khái niệm hoặc luyện recall; prompt và validator phải phản ánh đúng mục tiêu.',
  catalog_visual: 'Nhóm trực quan chuyển quan hệ nội dung thành cấu trúc typed để renderer vẽ map, flow, bảng hoặc hoạt động tương tác thay vì hiển thị Markdown thô.',
  catalog_media: 'Nhóm kế hoạch/media cần output có cấu trúc thời gian hoặc cảnh; audio/video phải sinh media thật và metadata điều khiển seek/speed.',
  render_interactive: 'Interactive renderer lưu state lựa chọn, submit và review tách khỏi nội dung gốc để người học có thể làm lại mà không sửa artifact.',
  feedback_flow: 'Feedback phải ràng buộc message, conversation và owner; storage in-memory chỉ phù hợp demo vì mất dữ liệu khi restart và không dùng chung giữa replica.',
  health_flow: 'Detailed health kiểm dependency thật thay vì chỉ trả process alive; trạng thái degraded cho phép phân biệt lỗi thành phần với lỗi toàn hệ thống.',
  reconcile_flow: 'Reconciler tìm trạng thái treo và tiếp tục theo policy idempotent; shutdown phải dừng loop và đóng client để không để lease giả.',
};

const CONCEPT_RULES = [
  [/select tool|tool_select|implicit multimodal/i, 'Evidence router chọn capability theo mục tiêu nhưng không coi việc thiếu từ “ảnh” hoặc “bảng” là bằng chứng rằng câu hỏi chỉ cần text. Route mặc định khám phá vector, PostgreSQL FTS, visual và table; relational mới bổ sung graph.'],
  [/\brrf\b|fusion/i, 'RRF (Reciprocal Rank Fusion) cộng điểm theo thứ hạng, thường là Σ1/(k+rank). Nó hợp nhất các kênh có thang score khác nhau mà không cần chuẩn hóa score gốc.'],
  [/bm25|lexical/i, 'BM25 chấm điểm từ khóa theo tần suất trong tài liệu, độ hiếm toàn kho và chuẩn hóa độ dài. Nó bổ sung cho embedding ở mã lỗi, tên riêng và thuật ngữ hiếm.'],
  [/embed|vector|semantic/i, 'Embedding ánh xạ văn bản thành vector ngữ nghĩa cố định chiều; truy vấn và chunk gần nghĩa có cosine similarity cao dù không trùng chính xác từ. Model và số chiều phải đồng nhất lúc index và query.'],
  [/cross.encoder|rerank/i, 'Cross-encoder đọc đồng thời query và từng candidate để chấm độ liên quan chính xác hơn bi-encoder. Vì chi phí cao, nó chỉ chạy trên tập candidate nhỏ sau retrieval.'],
  [/chunk/i, 'Chunking chia tài liệu theo ranh giới cấu trúc và token budget. Chunk quá ngắn mất ngữ cảnh, quá dài làm loãng vector; overlap có kiểm soát giúp ý ở ranh giới không bị mất.'],
  [/neo4j|graph query|graph context|graph strategy|graph edge|entity\/relation|entity.relation/i, 'Knowledge graph biểu diễn tri thức bằng node thực thể và edge quan hệ. Nó hữu ích cho câu hỏi nhiều bước nhưng mọi quan hệ phải giữ evidence về chunk/fact để tránh graph trở thành nguồn không kiểm chứng.'],
  [/publication|fence|publishing|staging graph|graph stage|active graph|retire old|verify graph/i, 'Staging và publication fence tạo cơ chế copy-then-switch: xây graph mới cách ly, chặn reader trong cửa sổ publish, kiểm tra bản mới rồi mới đổi active và retire bản cũ.'],
  [/pgvector|dense index/i, 'pgvector lưu vector ngay cạnh metadata quan hệ trong PostgreSQL và dùng toán tử khoảng cách để ANN/cosine search. Query vẫn phải kèm workspace/document filter.'],
  [/canonical|real chunk|citation|source contract|dense numbering|paragraph map/i, 'Canonical citation chỉ chấp nhận Chunk UUID tồn tại và thuộc scope. Thứ tự nguồn trong prompt, SSE và bảng Citation phải giống nhau để marker [N] luôn trỏ đúng bằng chứng.'],
  [/provenance|locator|page\/bbox\/time|typed locators/i, 'Provenance lưu vị trí nguồn như trang, bounding box, sheet/cell hoặc timestamp. Đây là chuỗi truy nguyên để người dùng mở đúng đoạn gốc và để evaluator kiểm citation accuracy.'],
  [/ocr|paddleocr/i, 'OCR gồm phát hiện vùng chữ và nhận dạng ký tự từ pixel. Kết quả cần giữ bounding box, confidence và thứ tự đọc; OCR không nên được coi là đúng tuyệt đối.'],
  [/asr|whisper|transcript/i, 'ASR chuyển waveform thành segment văn bản có timestamp. Chia audio hợp lý, giữ overlap và ngôn ngữ giúp tránh mất từ ở biên; timestamp là provenance cho citation media.'],
  [/docling|parser router|web\/youtube|load source/i, 'Parser router chọn extractor theo MIME/source thay vì ép mọi nguồn qua một parser. Output chung phải là content item có kiểu và locator để downstream không phụ thuộc định dạng gốc.'],
  [/clean|normalize text|structure|heading\/table\/list|canonical files/i, 'Tiền xử lý loại header/footer lặp, ký tự rác và sai Unicode, sau đó phục hồi heading, list và table. Nguyên tắc là chuẩn hóa biểu diễn nhưng không tự thêm nội dung.'],
  [/quality gate|quality decision|task validator|validate output|cardinality gate|chunk gate/i, 'Quality gate kiểm invariant định lượng và hình dạng trước khi publish, ví dụ nội dung không rỗng, số vector bằng số chunk hoặc output đủ số câu. Fail gate phải dừng công bố thay vì cố dùng dữ liệu thiếu.'],
  [/documentversion|version provenance|new version|input snapshot|snapshot/i, 'Version/snapshot đóng băng input của một lần chạy. Nhờ vậy retry dùng lại đúng dữ liệu cũ, kết quả có thể tái lập và edit mới không âm thầm thay đổi job đang chạy.'],
  [/minio|object storage|raw object|original files/i, 'Object storage giữ file gốc bất biến và media lớn ngoài database. Database chỉ lưu object key, checksum và metadata để transaction nghiệp vụ không chứa blob lớn.'],
  [/idempot|dedup|content hash|duplicate safe/i, 'Idempotency biến nhiều lần giao cùng một yêu cầu thành một kết quả logic. Stable key/hash được kiểm tra trước side effect và unique constraint bảo vệ thêm khi có race.'],
  [/advisory lock|row lock|file lock|account lock|worker lock|conversation lock|writer lock|version lock/i, 'Lock xác lập một chủ sở hữu vùng ghi trong khoảng ngắn. Row/advisory/interprocess lock giải quyết race ở phạm vi khác nhau; lock phải có thứ tự và thời hạn để tránh deadlock.'],
  [/compare.and.swap|run lease cas|exhaustion cas|branch cas|step claim|\bcas\b/i, 'CAS chỉ cập nhật khi trạng thái/version hiện tại vẫn bằng giá trị đã quan sát. Nếu một worker khác đã đổi trước, thao tác thất bại thay vì ghi đè kết quả mới.'],
  [/lease|heartbeat/i, 'Lease là quyền sở hữu có thời hạn. Worker gia hạn heartbeat khi còn sống; reconciler chỉ tiếp quản sau khi lease hết hạn, nhờ đó tránh hai worker cùng chạy một step.'],
  [/outbox|commit then delay|dispatch pending|dispatch state/i, 'Transactional Outbox ghi business state và event trong cùng transaction. Dispatcher chỉ gửi event đã commit; retry dùng event ID ổn định để tránh trạng thái DB thành công nhưng queue bị mất.'],
  [/queue|celery|worker|dispatch|broker|background job|memori task/i, 'Queue tách thời gian phản hồi API khỏi công việc dài. Delivery có thể xảy ra nhiều lần nên worker phải idempotent, có retry hữu hạn và terminal status rõ ràng.'],
  [/oauth|google code|consume state/i, 'OAuth Authorization Code cho phép nhận token mà không thu mật khẩu nhà cung cấp. State chống CSRF và phải được lưu server-side, có TTL, bind với user/redirect và consume đúng một lần.'],
  [/jwt|access token/i, 'JWT access token mang identity và expiry, được xác minh chữ ký ở mỗi request. Token sống ngắn giảm cửa sổ rủi ro nhưng authorization workspace vẫn phải query membership hiện tại.'],
  [/refresh/i, 'Refresh token dùng để cấp access token mới; server chỉ lưu hash, rotate mỗi lần dùng và revoke token cũ để phát hiện replay. Cookie HttpOnly/SameSite giảm nguy cơ đọc token từ JavaScript.'],
  [/password hash/i, 'Mật khẩu phải qua hàm hash chậm có salt như Argon2/bcrypt; không mã hóa thuận nghịch. Khi policy thay đổi, hash được rehash sau lần đăng nhập hợp lệ.'],
  [/otp|rate limit|cooldown/i, 'Rate limit và OTP state giới hạn tần suất, số lần thử và thời gian sống. Khóa thường kết hợp IP với account để chống brute force phân tán nhưng vẫn tránh khóa nhầm toàn hệ thống.'],
  [/membership|workspace acl|permission map|role gate|scope check|owner.scope|ownership gate/i, 'Authorization dùng quan hệ WorkspaceUser và role owner/editor/viewer. Kiểm tra phải diễn ra ở query boundary, không chỉ ẩn nút trên frontend.'],
  [/last owner|admin invariant|final admin/i, 'Invariant “còn ít nhất một owner/admin hoạt động” được kiểm trong cùng transaction với mutation để hệ thống không rơi vào trạng thái không ai quản trị được.'],
  [/encrypt|credential/i, 'Credential được mã hóa xác thực bằng khóa chuyên dụng có version. JWT secret không được dùng thay khóa credential vì rotation JWT sẽ làm mất khả năng giải mã dữ liệu đã lưu.'],
  [/atomic replace|atomic write|atomic account|atomic commit|atomic finalizer|atomic replace/i, 'Atomicity gom các thay đổi phụ thuộc vào một transaction hoặc thao tác rename nguyên tử. Hoặc tất cả trạng thái cùng xuất hiện, hoặc rollback để reader không thấy kết quả nửa vời.'],
  [/quota|cooldown|health filter|classify error|rotate next|fallback candidate|auto rotation|auto router/i, 'Model routing phân biệt quota, authentication và transient error. Chỉ quota/transient mới rotate candidate; auth error yêu cầu sửa credential, còn cooldown tránh gọi lặp provider đang lỗi.'],
  [/capability|text\/vision\/image|model catalog|static models|resolved catalog/i, 'Capability matrix ngăn gửi yêu cầu vision/image/tool tới model chỉ hỗ trợ text. Catalog khả dụng là giao của định nghĩa tĩnh và credential/account đang dùng được.'],
  [/request scope|scope reset|user credentials/i, 'Request-scoped credential context cô lập key/account giữa người dùng và worker. Khối finally phải reset context để request sau không kế thừa credential trước.'],
  [/dedup cache|cache hit|cache bundle|memory bundle|search cache/i, 'Cache key phải chứa tenant, policy/version và tham số ảnh hưởng kết quả. Cache miss mới chạy xử lý đắt; invalidation hoặc TTL ngăn trả dữ liệu cũ sau mutation.'],
  [/guardrail|input rail|jailbreak|prompt injection/i, 'Guardrails phát hiện jailbreak, prompt injection và nội dung bị cấm trước khi input chạm model/tool. Với lỗi checker, fail-closed phù hợp cho dữ liệu nhạy cảm hơn fail-open.'],
  [/pii|redact/i, 'PII redaction nhận diện dữ liệu định danh và thay bằng placeholder trước retrieval/model/background processing. Mapping phục hồi chỉ được giữ trong scope cần thiết và không ghi log plaintext.'],
  [/intent|queryanalyzer|query analyze/i, 'Intent analysis phân loại mục tiêu để chọn flow, không phải để trả lời. Cache classifier chỉ an toàn khi key có version và các cờ mode/media liên quan.'],
  [/complexityrouter|complexity router|mode router|variant policy/i, 'Complexity router dùng policy xác định để chọn fast, RAG hay Agentic. Không dùng agent cho câu đơn giản giúp giảm latency/cost; yêu cầu bắt buộc RAG không được hạ xuống LLM-only.'],
  [/mode policy|document policy|image policy/i, 'Mode policy là ranh giới nguồn tri thức: LLM-only không dùng docs/memori graph, RAG-only chỉ dùng tài liệu làm factual source, Hybrid cho phép kết hợp có ghi provenance.'],
  [/rolling summary|latest summary|older versions|semantic select|prepend rolling/i, 'Rolling summary nén các turn cũ thành bản có version. Bản latest giữ mạch chung; một số bản cũ liên quan được chọn bằng embedding để tránh nhồi toàn bộ lịch sử.'],
  [/short.term|recent messages|memorymanager/i, 'Short-term memory lấy các turn gần nhất để giải tham chiếu và phong cách hội thoại. Nó bị giới hạn cửa sổ và không được nâng thành fact dài hạn nếu chưa qua extraction/consent.'],
  [/approved facts|long.term fact|fact boosts|recall scoring|batch touch/i, 'Long-term recall xếp hạng fact đã duyệt bằng semantic/lexical score rồi cộng tín hiệu importance, pin và recency. Chỉ fact thực sự recall mới cập nhật last_accessed_at.'],
  [/pending fact|user review|approve|reject|explicit consent/i, 'Pending fact là vùng cách ly cho tri thức do AI trích xuất. Approve mới tạo fact recallable; reject xóa candidate, nhờ đó người dùng kiểm soát memory cá nhân.'],
  [/context budget|candidate budget|global budget|replan budget/i, 'Budget là giới hạn cứng cho token, candidate, step, tool hoặc thời gian. Mọi retry dùng phần ngân sách còn lại thay vì tạo ngân sách mới, ngăn vòng lặp và chi phí mất kiểm soát.'],
  [/coral|follow.up|retrieval query/i, 'Contextual query chỉ dùng turn trước để giải đại từ như “nó/ý trên”, không lấy câu trả lời cũ làm bằng chứng. Query sau rewrite vẫn phải retrieval lại nguồn canonical.'],
  [/step.back|fallback|weak evidence|retry original|shared deadline/i, 'Fallback ladder chỉ mở rộng khi evidence rỗng/yếu: thử query gốc, một lần step-back rewrite rồi từ chối. Tất cả dùng chung deadline để latency có cận trên.'],
  [/evidencebundle|typed evidence|agent evidence|evidence merge|evidence store/i, 'Typed Evidence gói nội dung cùng source type, chunk/page/timestamp, score và scope. Dedup dựa định danh nguồn; balance tránh một tài liệu chiếm toàn bộ top-k.'],
  [/prompt|context pack|rag prompt/i, 'Prompt packing sắp evidence theo thứ tự đã chốt, kèm contract citation và chỉ dẫn mode. Token budget dành phần cho câu trả lời để context không chiếm hết cửa sổ model.'],
  [/stream|sse|token stream|final sse/i, 'SSE gửi progress/token/metadata theo thứ tự trên một kết nối. Event terminal phải duy nhất; client chỉ đồng bộ DB sau SAVED/DONE để tránh optimistic bubble trùng.'],
  [/faith|ground|fact check|post quality|critic/i, 'Quality verification tách claim khỏi văn phong: faithfulness so với evidence, grounding kiểm support và fact checker tập trung số liệu. Score thấp dẫn tới revise/refuse thay vì chỉ gắn nhãn.'],
  [/coordinator|bounded plan|typed validated dag|dag levels|planvalidator|registry/i, 'Coordinator tạo DAG gồm capability đã đăng ký, dependency và budget. Validator loại cycle, capability lạ và dependency thiếu trước khi scheduler chạy các level sẵn sàng.'],
  [/learning decision|decision agent|rank actions|diagnose gaps|learner profile/i, 'Learning Decision đọc tín hiệu mastery/quiz/goal có scope, chẩn đoán khoảng trống rồi dùng ranker xác định primary action và alternatives. Recommendation phải trỏ về evidence learner cụ thể.'],
  [/draft|numbered evidence|draft claims/i, 'Draft tạo câu trả lời từ evidence được đánh số nhưng chưa được publish. Tách draft khỏi final cho phép Critic sửa claim/citation mà không phát nội dung chưa kiểm chứng cho client.'],
  [/typed claim|typed verify|typed parser|strict\/scan\/repair/i, 'Typed verification parse output model theo schema. Strict parse là đường chính; scan/repair chỉ cứu lỗi định dạng, sau đó vẫn phải validate enum, claim và citation trước khi dùng.'],
  [/accept or refuse|final gate|citation gate|agent gate/i, 'Final gate là điểm fail-closed: chỉ accept khi claim và citation đạt contract; nếu thiếu evidence thì controlled refusal, không publish recommendation/approval từ run lỗi.'],
  [/checkpoint|stale reconciler|resume queue|recovery worker|stable replay|exact finalizer/i, 'Recovery lưu checkpoint ở ranh giới durable, phát hiện run stale, claim lease rồi resume hoặc replay bằng UUID/idempotency key ổn định. Finalizer chính xác một lần ngăn nhân đôi message/evidence/event.'],
  [/edit staging|stage answer|history cutoff|branch cas|publish branch|rollback staged|restore branch/i, 'Edit không sửa trực tiếp nhánh đang hiển thị. Pipeline đọc history trước target, flush kết quả staging, so branch snapshot rồi mới atomically thay target và xóa future branch; lỗi giữ nguyên nhánh cũ.'],
  [/study job|create run|job control|job meta/i, 'Study Job là bản ghi durable của một yêu cầu tạo artifact, giữ action, source snapshot, prompt, model và trạng thái. UI theo dõi Job thay vì phụ thuộc request HTTP dài.'],
  [/task template|typed prompt|parse output|typed\/markdown/i, 'Task template biến action/options thành prompt có schema đầu ra. Parser ưu tiên structured output, chỉ dùng Markdown fallback có kiểm soát rồi validator chuẩn hóa cho renderer.'],
  [/quiz|mcq/i, 'Quiz mô hình hóa câu hỏi, lựa chọn, đáp án và giải thích thành cấu trúc riêng. Đáp án không lộ trước submit; state trả lời được lưu tách artifact để hỗ trợ làm lại.'],
  [/flashcard|review deck/i, 'Flashcard dùng active recall và spaced review: mặt trước là cue, mặt sau là đáp án/giải thích; rating của người học là tín hiệu lập lịch ôn, không sửa nội dung thẻ.'],
  [/exam|parts i\/ii|essay/i, 'Đề thi tách phần trắc nghiệm và tự luận, giữ điểm/rubric cho từng câu. Review sau nộp phải dùng cùng question ID để đáp án không lệch thứ tự.'],
  [/mind map|knowledge flow|dependency map|diagram/i, 'Diagram artifact phải là node/edge hoặc hierarchy typed. Renderer tính layout từ cấu trúc này; nếu chỉ parse ký tự Markdown thì rất dễ tạo cạnh rỗng và sơ đồ sai.'],
  [/podcast|two speakers|audio player|tts/i, 'Podcast tách transcript theo speaker turn rồi tổng hợp hai voice nhất quán. Media cuối cần duration/timestamp để seek và thay đổi playbackRate mà không tái sinh nội dung.'],
  [/video|scenes|video player/i, 'Video artifact gồm scene, visual asset, narration và timing. Render hoàn tất ở worker trước khi Job done; player chỉ phát media đã dựng và hỗ trợ seek/speed.'],
  [/download|mp3|mp4|delete artifact/i, 'Export chọn serializer theo loại artifact: text/JSON cho nội dung, MP3 cho audio và MP4 cho video. Delete cần confirmation, ownership check và dọn cả metadata lẫn object media.'],
  [/knowledge base|kb_ui/i, 'Knowledge Base là giao diện quản lý vòng đời nguồn: thêm, theo dõi xử lý, xem bản trích xuất, reindex, archive và delete. Nó không tự parse file mà điều khiển Document API và hiển thị Job state.'],
  [/document api|document_api/i, 'Document API là command boundary cho nguồn học liệu. Nó kiểm quyền ghi, validate loại nguồn, tạo Document/DocumentVersion/Job rồi commit trước khi dispatch; parser không được chạy trong request HTTP.'],
  [/ingestion control|ingestion_control/i, 'Ingestion control quản lý version, Job, idempotency và lock. Nó quyết định một input đã được xử lý hay phải chạy lại, đồng thời ngăn hai worker publish cùng phiên bản.'],
  [/transformations|study_ui/i, 'Transformations là workbench cấu hình và quan sát Study Job. UI chụp lựa chọn nguồn, action, mode và prompt; kết quả được mở bằng renderer typed chứ không xử lý AI trực tiếp trong component.'],
  [/study artifacts|study_store/i, 'Study Artifact là kết quả bền vững tách khỏi Job thực thi. Job trả lời “đã chạy thế nào”, Artifact giữ “nội dung gì” và object media nào để tải lại, export hoặc xóa.'],
  [/memory management|memory_ui/i, 'Memory Management cho phép người dùng xem, duyệt và chỉnh tri thức cá nhân. UI phải phân biệt memory fact, pending candidate, study note và graph relation để tránh thao tác sai lifecycle.'],
  [/memori api|memory_api/i, 'Memori API là boundary cho fact, pending review, graph và analytics. Mọi endpoint phải resolve entity của authenticated user và workspace trước khi truy cập dữ liệu.'],
  [/context bundle|memory_control/i, 'Context bundle hợp nhất ba nhánh recall cacheable là short-term, approved facts và graph. Rolling summary có lifecycle khác nên được tải riêng trước khi build prompt.'],
  [/four memory layers|memory_layers/i, 'Bốn lớp memory giải quyết bốn thời gian và mức tin cậy khác nhau: recent turns, rolling conversation summary, fact dài hạn đã duyệt và quan hệ graph có evidence.'],
  [/personal memory|memory_store/i, 'Personal memory lưu fact, summary và graph theo user/workspace. Đây không phải knowledge base dùng chung; scope cá nhân phải được giữ cả trong DB query lẫn cache key.'],
  [/policy boundary|policy_ops/i, 'Policy boundary tập trung ACL, ownership, rate limit và invariants. Mục tiêu là để mọi entrypoint áp dụng cùng policy thay vì mỗi route tự kiểm tra không nhất quán.'],
  [/operational state|ops_store/i, 'Operational state lưu user, audit, usage, event và trạng thái recovery. Dữ liệu này phục vụ điều hành và truy vết, không được trộn với nội dung học liệu người dùng.'],
  [/verify id|account state|resolve profile|current principal|auth callback/i, 'Identity resolution xác minh bằng chứng đăng nhập, kiểm account còn hoạt động rồi ánh xạ về một User nội bộ. Chỉ sau bước này hệ thống mới phát session/token cho principal.'],
  [/scoped data|audit state|auth audit/i, 'Scoped/audit data ghi lại tài nguyên nào bị tác động và principal nào thực hiện. Audit phải bền vững, không chứa secret và không thay thế authorization trước thao tác.'],
  [/google login|google_start|validate state|state_consume/i, 'Google login tạo authorization request và state, callback kiểm state rồi đổi code lấy profile. State process-local là gap vì restart hoặc replica khác sẽ không nhận ra callback.'],
  [/\brotate\b|\brevoke\b|logout\/reset/i, 'Rotation cấp credential mới và vô hiệu credential cũ; revocation chặn sử dụng tiếp khi logout, reset hoặc phát hiện replay. Cả hai phải ghi trạng thái server-side, không chỉ xóa ở trình duyệt.'],
  [/workspace list|member mutation|workspace commit|workspace admin|admin commit|user admin|require_admin|avatar service/i, 'Mutation quản trị phải kiểm role hiện tại, validate toàn bộ đối tượng rồi commit một lần. Các side effect như revoke token hoặc xóa object chỉ chạy theo transaction/outbox phù hợp.'],
  [/load allsettled|partial state|provider stats/i, 'Promise.allSettled cho phép AI Config tải model, key, account và quota độc lập. Một section lỗi được ghi failedSections nhưng không xóa dữ liệu section khác đã tải thành công.'],
  [/key form|multiple keys|validate key/i, 'Batch key form chuẩn hóa provider/name, kiểm shape và loại bỏ bản trùng trước khi mã hóa. Validation cục bộ chỉ bắt lỗi định dạng; kiểm tra live provider cần timeout và không lưu key nếu thất bại.'],
  [/masked key|legacy decrypt|delete key/i, 'UI chỉ nhận fingerprint/masked suffix để nhận biết key; plaintext không được đọc lại. Legacy decrypt chỉ dùng trong migration, còn delete cần xác nhận và xóa đúng owner/provider entry.'],
  [/default star|enable\/disable|delete account|candidate order|provider call|availability/i, 'Trạng thái default/enabled/available tham gia trực tiếp vào candidate routing. Default là ưu tiên, không phải bỏ qua quota/health; disabled hoặc credential lỗi phải bị lọc trước provider call.'],
  [/thêm học liệu|chọn loại nguồn|validate source/i, 'Source intake xác định file, URL hay text và áp policy tương ứng về MIME, kích thước, scheme/domain và quyền workspace. Input không hợp lệ bị từ chối trước khi tạo công việc nền tốn tài nguyên.'],
  [/graph lock|graph rollback|retry graph/i, 'Graph publish cần exclusive lock theo workspace/version. Khi enrichment lỗi, rollback bỏ staging/fence lỗi nhưng giữ active graph cũ; retry tạo attempt mới có idempotency thay vì sửa dở dữ liệu active.'],
  [/\bviewer\b|archive|\bdelete\b lifecycle|reindex/i, 'Document lifecycle tách read, reprocess, archive và hard delete. Archive chỉ ẩn khỏi retrieval; reindex tạo version mới; delete phải dọn DB, object và graph theo thứ tự có thể retry.'],
  [/câu hỏi|chat query|user input/i, 'Input query gồm nội dung và scope như workspace, document selection, mode và media flags. Các trường này là một phần semantic của request và phải đi vào lock/cache key.'],
  [/smart.?router|rag plan|execution_plan/i, 'SmartRouter ánh xạ QueryAnalysis sang tối đa một số pattern tương thích và tạo execution plan bất biến. Router chỉ quyết định chiến lược evidence, không retrieval hoặc sinh answer.'],
  [/lightrag graph|graph_query/i, 'LightRAG graph query chạy trong namespace workspace và trả relation context. Kết quả graph phải map về PostgreSQL Chunk UUID trước khi trở thành citation canonical.'],
  [/acl prefilter|post.filter|persistable/i, 'ACL prefilter giảm candidate ngay tại query; post-filter kiểm lại sau fusion để phòng kênh graph/cache đưa vào document ngoài selection. Hai lớp là defense in depth.'],
  [/pattern process|pattern_plan|rag setup/i, 'Pattern processing áp dụng quy tắc chọn/nén/hint trên cùng EvidenceBundle. Trong evidence-first mode nó không được tự retrieval, gọi LLM hoặc tạo final answer, tránh nhiều vòng khó đo lường.'],
  [/rag.only gate|standard rag|llm.only|direct social/i, 'Mode-specific branch thực thi contract nguồn: social có thể trả deterministic, LLM-only chỉ dùng continuity, còn RAG yêu cầu evidence tài liệu đủ ngưỡng trước generation.'],
  [/timeline|ordered hits/i, 'Timeline lấy các chunk lân cận quanh anchor theo thứ tự tài liệu để người dùng đọc trước/sau kết quả tìm kiếm. Anchor và neighbor vẫn phải qua ownership/document scope.'],
  [/conversation create|conversation create or reuse|conversation request|conversation\b/i, 'Conversation là aggregate giữ thứ tự message và scope workspace. Request mới tạo conversation một lần; request tiếp theo phải xác minh conversation thuộc workspace hiện tại.'],
  [/acl \+ limits|access limits|edit access/i, 'Access boundary kiểm workspace membership, ownership/role và distributed rate limits trước khi giữ stream slot hoặc gọi model. Edit còn yêu cầu target là USER message hợp lệ.'],
  [/chatpipeline|pipeline trace/i, 'ChatPipeline điều phối state machine của một turn và phát SSE progress. Nó không nên tự triển khai OCR/retrieval/model provider mà gọi service qua contract và quản lý transaction/finalization.'],
  [/in.flight lock/i, 'In-flight lock dùng Redis SET NX EX trên khóa hash của conversation, mode, query, docs và media. Duplicate request bị chặn trước khi tạo thêm USER message; finally luôn giải phóng khóa.'],
  [/safe request|safe_route/i, 'Safe request là input sau guardrail và PII normalization. Chỉ representation này được phép đi vào intent, retrieval, model và background job để dữ liệu bị chặn không rò xuống sau.'],
  [/ai provider|vision\/image ai|provider runtime/i, 'Provider manager áp request-scoped credential, chọn candidate, áp deadline và ghi model/provider thực tế. Streaming cần first-token và idle timeout riêng để phát hiện kết nối treo.'],
  [/assistant message|save media|message row/i, 'Assistant message là bản ghi canonical để reload. Nội dung, model, trace, media metadata và citation identity phải khớp chính xác với response cuối cùng client đã nhận.'],
  [/\bdone\b|completed\/refused|terminal event|terminal run/i, 'Terminal state đóng lifecycle đúng một lần. completed/refused là kết thúc có kiểm soát; failed/cancelled không được đi qua success finalizer hoặc phát SAVED giả.'],
  [/image input|image evidence|image generate/i, 'Image input được coi là user-provided visual context. Vision model đọc ảnh; image generation model chỉ tạo ảnh khi mode cho phép. Ảnh/evidence cần hash và scope trong cache/run.'],
  [/explicit command|functioncalling|tool response|execute tool/i, 'Function calling dùng deterministic pre-check và typed tool schema để chọn internal tool. Executor kiểm scope lại, trả structured result; presenter mới chuyển nó thành câu tự nhiên hoặc tiếp tục RAG.'],
  [/agentrun|agent events|workflowresult|deferred payload/i, 'AgentRun là aggregate durable của một lần Agentic execution. Step, tool call, evidence và event có version/provenance; WorkflowResult được trì hoãn cho finalizer thay vì tự ghi response rời rạc.'],
  [/variant gate|retrieve\/revise|re.verify|bounded replan/i, 'Variant và replan policy giới hạn khả năng tự sửa. P0 chỉ citation gate; P1/P2/P3 thêm Critic theo mức, còn retrieve/revise phải tiêu global budget và re-verify toàn bộ final claims.'],
  [/approval proposal|approval policy|\bapproval\b/i, 'Human approval lưu đề xuất chờ người dùng xác nhận. Chỉ sau khi Critic/final gate thành công, thao tác approve mới được phép tạo Study Job có idempotency key trong cùng transaction; reject chỉ đóng đề xuất và không tạo side effect.'],
  [/success finalizer|finalizer/i, 'Success finalizer là writer duy nhất cho assistant message, citations, decision, run terminal và outbox. Nó bỏ qua WorkflowResult failed/cancelled và dùng operation key để exactly-once.'],
  [/complex request|goal \+ scope/i, 'Complex goal được chuẩn hóa thành objective, scope nguồn và constraints trước planning. Nếu mục tiêu mơ hồ, Coordinator phải giới hạn hoặc yêu cầu thêm dữ kiện thay vì tự mở rộng phạm vi.'],
  [/persist steps|plan_persist/i, 'Persisted plan lưu task_type, dependency, capability version và budget trước execution. Đây là checkpoint để UI/audit/recovery biết node nào đã hoàn tất và node nào còn sẵn sàng.'],
  [/selective parallel|parallel_agents/i, 'Scheduler chỉ chạy song song các step cùng dependency level và không xung đột write scope. Learner branch có thể optional, nhưng Draft phải chờ evidence bắt buộc hoặc timeout policy.'],
  [/evidence scope|decision evidence/i, 'Evidence scope giới hạn loại nguồn được phép cho từng claim/decision. DecisionEvidence map observation/quiz về AgentEvidence UUID để recommendation có thể truy nguyên như citation tài liệu.'],
  [/hybrid retrieval|retrieve_tool/i, 'Evidence Agent gọi lại HybridRetriever hiện có qua typed tool, không tự cài retrieval thứ hai. Kết quả được chuẩn hóa thành AgentEvidence rồi mới merge/balance.'],
  [/personalized\?|decision_trigger/i, 'Learning Decision chỉ chạy khi query thực sự yêu cầu cá nhân hóa và variant cho phép. Nếu không có learner evidence, policy chuyển sang diagnostic action thay vì giả định mastery.'],
  [/decision rows|recommendation/i, 'Decision/recommendation rows lưu primary action, alternatives, confidence, duration và evidence IDs. Chúng chỉ được publish khi final answer qua gate.'],
  [/stale scan|agent reconcile/i, 'Stale scan tìm run/step quá heartbeat và không còn lease hợp lệ. Nó chỉ enqueue recovery cho non-edit P3; Edit phải fail closed để không thay nhánh hội thoại ngoài request gốc.'],
  [/merge recalls|parallel executor|durable signal|author scope/i, 'Memory orchestration chạy các nguồn recall trên session riêng, thu partial result trong timeout rồi hủy và drain task còn lại. Post-chat extraction chỉ chạy khi turn có tín hiệu tri thức bền vững và đúng tác giả.'],
  [/rolling memory|entity scope|graph rows|evidence links|fact\/graph keys|bundle keys|shared chats/i, 'Memory data luôn được khóa theo user, workspace và memory_type. Graph row phải có FactGraphLink; invalidation tìm cả conversation dùng chung nhưng xóa đúng cache bundle của tác giả.'],
  [/extract facts|triple extract|temporal rules/i, 'Fact extraction chỉ giữ thông tin ổn định; triple extraction chuẩn hóa subject-predicate-object và temporal rules làm hết hiệu lực quan hệ cũ khi có bằng chứng mới mâu thuẫn.'],
  [/memory page|type filter|facts api|graph api|stats api|manual fact|study notebook|edit note|pin\/importance|bulk delete/i, 'Memory UI/API tách thao tác theo memory_type. CRUD kiểm entity ownership; pin/importance thay ranking signal, bulk delete validate toàn bộ IDs trước một transaction và notebook editor chỉ sửa study fact.'],
  [/invalidate after commit|\binvalidate\b/i, 'Invalidation chỉ phát sau transaction mutation commit. Nó xóa list/stats/graph/recall keys và user-scoped conversation bundles để request sau không thấy dữ liệu cũ.'],
  [/\bevidence\b selected sources|artifact durable result|học ngay|run status/i, 'Study result giữ evidence/source snapshot và artifact typed. Học ngay đọc trạng thái Job, chọn renderer theo artifact_type và không suy đoán loại UI từ Markdown.'],
  [/source selector|select toggle|action \+ mode|\bmodel\b auto\/explicit/i, 'Study selection state quyết định chính xác nguồn và mode con được snapshot. Select-all chỉ chọn tài liệu READY; model Auto được resolve ở worker để còn xoay quota khi job thực thi.'],
  [/\breconciler\b retry pending|ready sources|manual content|hybrid search/i, 'Study context builder xác minh lại tài liệu READY và workspace scope ở worker, kết hợp retrieval với manual content rồi trim theo token budget. Reconciler chỉ phát lại Job còn dispatch-pending.'],
  [/tóm tắt|khái niệm|hỏi đáp|case|tổng quan|chú thích|kế hoạch|đề cương/i, 'Tác vụ này có learning objective và output schema riêng; prompt phải nêu mức chi tiết, nguồn, cấu trúc và tiêu chí tự kiểm tra để không trùng với tác vụ lân cận.'],
  [/rich text|tables|answer review|save notebook/i, 'Renderer chuyển artifact typed thành giao diện đọc/tương tác. Rich text sanitize Markdown, table dựng cell có border, answer review chỉ lộ solution theo state, save notebook tạo study-memory có provenance.'],
  [/runtime events|overview scoped|documents active|conversations page|memory stats|partial merge|date filter/i, 'Analytics input được tải theo section và time range. Partial merge giữ section thành công, đánh dấu failedSections và tính KPI chỉ từ snapshot bất biến để tránh chart thay đổi giữa render.'],
  [/document metrics|chat metrics|storage usage/i, 'Metric service dùng aggregate query có workspace scope và định nghĩa rõ mẫu số. Storage được tính từ metadata/object size thực, không ước lượng từ số document.'],
  [/pattern dashboard|system dashboard|compare patterns|export json\/html/i, 'Monitoring dashboard tổng hợp latency, quality và error theo pattern/time range. Compare phải dùng cùng cửa sổ; export kèm filter/definition để số liệu tái lập được.'],
  [/agent reconcile|shutdown/i, 'Operational loop có lifecycle riêng: startup tạo task, reconciler chạy có lease/interval, shutdown hủy và await task rồi đóng DB/Redis/provider clients.'],
  [/audio upload|faster.whisper/i, 'Voice utility validate MIME/kích thước, decode audio rồi gọi model ASR cache sẵn. Endpoint production cần auth/rate limit và không lưu audio tạm lâu hơn cần thiết.'],
  [/admin apis/i, 'Admin API là privileged boundary cho thao tác toàn hệ thống. Route phải dùng require_admin, ghi audit và vẫn áp invariant riêng của tài nguyên thay vì coi global role là quyền tuyệt đối.'],
  [/last_owner|owner invariant|commit scope/i, 'Workspace mutation khóa/đọc membership hiện tại, kiểm không loại owner cuối rồi commit thay đổi role/member trong một transaction. Invariant phải được kiểm trong DB transaction để không bị race.'],
  [/acl scope/i, 'Retrieval scope được tạo từ workspace membership và document IDs đã chọn. Mọi kênh vector, lexical, graph và cache đều phải dùng cùng scope để không trộn evidence khác tenant.'],
  [/delete db\/object\/graph|delete_artifact/i, 'Delete là workflow dọn dữ liệu nhiều kho. Hệ thống xác minh ownership, đánh dấu/trừ tham chiếu trong DB rồi xóa object/graph theo thao tác idempotent để retry không làm hỏng tài nguyên khác.'],
  [/analytics|aggregation|derive kpi|usage api|patternmonitor/i, 'Analytics tổng hợp event bất biến theo workspace và time range. KPI phải nêu mẫu số, cửa sổ thời gian và nguồn dữ liệu để tránh số đẹp nhưng không thể tái kiểm tra.'],
  [/feedback/i, 'Feedback phải gắn với message/trace thật và người có quyền xem conversation. Persistence bền vững mới cho phép aggregate nhiều replica và dùng làm dữ liệu evaluation.'],
  [/notification|inbox|read state/i, 'Notification dùng row theo recipient để unread/read là trạng thái riêng từng người. Broadcast tạo recipient records hoặc fan-out durable thay vì một biến toàn cục.'],
  [/health|postgresql|redis\/broker|minio|celery|providers/i, 'Health check kiểm dependency bằng thao tác nhẹ có timeout. Readiness chỉ true khi dependency bắt buộc dùng được; dependency phụ lỗi có thể trả degraded cùng nguyên nhân.',],
  [/dashboard auth|admin only/i, 'Dashboard vận hành tổng hợp số liệu toàn hệ thống nên phải dùng admin gate, không chỉ kiểm tra đã đăng nhập. Backend xác minh role trước khi chạy truy vấn tổng hợp để người dùng thường không suy ra usage hoặc trạng thái của tenant khác.'],
  [/known.*gap|acl gap|auth gap|ownership gap|public utility|process.local gap|in.memory store|response only/i, 'Node này biểu diễn khoảng trống runtime đã xác nhận, không phải kiến trúc đích. Báo cáo cần nêu tác động, khả năng khai thác/mất dữ liệu và phương án hardening trước production.'],
];

const GUARANTEE_RULES = [
  [/acl|membership|scope|owner|permission|role/, 'Phải kiểm tra user, workspace và ownership ở backend/query, kể cả khi UI đã ẩn thao tác.'],
  [/atomic|transaction|commit|outbox/, 'Các thay đổi liên quan phải commit/rollback cùng nhau; event chỉ được phát sau commit.'],
  [/lock|lease|\bcas\b|idempot|dedup|hash/, 'Cần chống race và delivery trùng bằng lock/CAS cùng stable idempotency key hoặc unique constraint.'],
  [/timeout|deadline|budget|bounded|cooldown|quota/, 'Cần giới hạn thời gian/tài nguyên và không reset ngân sách khi retry.'],
  [/citation|evidence|provenance|locator|source/, 'Kết quả phải truy nguyên được về evidence canonical và giữ nguyên định danh qua mọi tầng.'],
  [/credential|api key|encrypt|token|oauth|jwt|password|pii/, 'Không log plaintext; secret/token phải có TTL, encryption/hash và được cô lập đúng principal.'],
  [/cache/, 'Cache key phải có tenant/version; mutation phải invalidate sau commit hoặc chờ TTL có chủ đích.'],
  [/graph/, 'Graph chỉ được đọc khi publication stable và quan hệ phải có evidence link.'],
  [/worker|queue|job|dispatch|recovery|checkpoint/, 'Worker phải idempotent, retry hữu hạn và luôn ghi terminal status hoặc checkpoint phục hồi.'],
];

const FALLBACK_BY_TYPE = {
  frontend: node => `Node này thu thập hoặc hiển thị “${node.label}”. UI chỉ quản lý interaction state; quyết định quyền và tính hợp lệ vẫn thuộc backend.`,
  backend: node => `Node này thực thi nghiệp vụ “${node.label}” ở backend và biến input đã kiểm tra thành output cho bước kế tiếp.`,
  database: node => `Node này lưu hoặc đọc “${node.label}” như trạng thái có thể dùng lại sau request; schema và transaction quyết định tính nhất quán.`,
  cloud: node => `Node này gọi dịch vụ/model cho “${node.label}”; request cần timeout, quota accounting và fallback theo loại lỗi.`,
  security: node => `Node này là gate cho “${node.label}”; điều kiện không đạt phải dừng hoặc chuyển sang nhánh lỗi rõ ràng.`,
  messagebus: node => `Node này chuyển “${node.label}” sang xử lý bất đồng bộ; delivery có thể lặp nên consumer phải idempotent.`,
  external: node => `Node này nằm ngoài trust boundary; dữ liệu vào/ra phải được validate theo contract.`,
};

function compactRelations(relations, nodesById, direction) {
  const values = relations.map(relation => {
    const neighborId = direction === 'in' ? relation.from : relation.to;
    const neighbor = nodesById.get(neighborId);
    return relation.label ? `${neighbor?.label || neighborId} (${relation.label})` : (neighbor?.label || neighborId);
  });
  if (!values.length) return direction === 'in' ? 'Điểm bắt đầu của nhánh.' : 'Điểm cuối hoặc nơi lưu/công bố kết quả.';
  return values.length <= 4 ? values.join('; ') : `${values.slice(0, 4).join('; ')}; và ${values.length - 4} kết nối khác.`;
}

function findConcept(text) {
  let best = null;
  for (const [pattern, description] of CONCEPT_RULES) {
    const match = text.match(pattern);
    if (!match) continue;
    const score = match[0].length;
    if (!best || score > best.score) best = { description, score, match: match[0] };
  }
  return best;
}

function safeguards(text) {
  const results = GUARANTEE_RULES.filter(([pattern]) => pattern.test(text)).map(([, description]) => description);
  return results.length ? results.slice(0, 3).join(' ') : 'Bước phải có input/output contract rõ ràng, log được lỗi và không được âm thầm nuốt trạng thái thất bại.';
}

function conceptPurpose(node, concept) {
  if (!concept) return (FALLBACK_BY_TYPE[node.type] || FALLBACK_BY_TYPE.backend)(node);
  const firstSentence = concept.description.match(/^.*?[.!?](?:\s|$)/)?.[0]?.trim() || concept.description;
  const contract = node.sublabel ? ` Trong flow này, contract ngắn là “${node.sublabel}”.` : '';
  return `“${node.label}”: ${firstSentence}${contract}`;
}

export function buildVietnameseTheoryNotes(diagram, type, sourceName) {
  const flowId = String(sourceName).slice(0, 2);
  const nodes = type === 'workflow' ? diagram.nodes : diagram.components;
  const relations = type === 'workflow' ? diagram.edges : diagram.connections;
  const lanes = new Map((diagram.lanes || []).map(lane => [lane.id, lane.label]));
  const nodesById = new Map(nodes.map(node => [node.id, node]));
  const views = diagram.meta?.views || [];
  const notes = {};

  for (const node of nodes) {
    const incoming = relations.filter(relation => relation.to === node.id);
    const outgoing = relations.filter(relation => relation.from === node.id);
    const viewLabels = views.filter(view => view.focus.includes(node.id)).map(view => view.label);
    const area = type === 'workflow' ? (lanes.get(node.lane) || 'Flow chính') : (viewLabels.join(', ') || 'Kiến trúc tổng thể');
    const searchable = `${node.id} ${node.label} ${node.sublabel || ''} ${node.lane || ''}`.toLowerCase();
    const concept = findConcept(searchable);
    const mechanism = concept?.description || LANE_THEORY[node.lane] || FLOW_THEORY[flowId];
    const purpose = conceptPurpose(node, concept);
    const why = LANE_THEORY[node.lane] || FLOW_THEORY[flowId];

    notes[node.id] = {
      title: node.label,
      area,
      purpose,
      mechanism,
      why,
      guarantee: safeguards(searchable),
      inputs: compactRelations(incoming, nodesById, 'in'),
      outputs: compactRelations(outgoing, nodesById, 'out'),
      views: viewLabels.join(', ') || 'Toàn flow',
      theoryLevel: concept ? 'node' : (LANE_THEORY[node.lane] ? 'lane' : 'flow'),
      theoryMatch: concept?.match || '',
    };
  }
  return notes;
}
