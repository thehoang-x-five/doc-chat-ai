<a id="chuong-22"></a>
## 22. Các Luồng Nền: Quyền, Model, Học Liệu, Bằng Chứng Và Memory

### 22.1. Trước khi đọc mũi tên: thành phần nào thực sự làm việc gì?

Chương này giải nghĩa những luồng nền mà Chat, Agent, Team và Sổ tay cùng sử dụng. Nếu chỉ học bốn màn hình mà không hiểu phần này, rất dễ trả lời sai rằng “model tự đọc toàn bộ dữ liệu rồi quyết định”. Thực tế, server chọn phạm vi, chuẩn bị dữ liệu, cấp công cụ, kiểm đầu ra và lưu transaction; model chỉ tham gia những bước được gọi rõ ràng.

Hãy tưởng tượng một thư viện có sáu nơi làm việc. React là quầy giao dịch: người dùng nhập câu hỏi, chọn học liệu và xem kết quả. FastAPI là cửa kiểm soát: xác minh người dùng, quyền và hợp đồng request. Service là bàn điều phối nghiệp vụ. PostgreSQL giữ bản ghi chuẩn, quan hệ và trạng thái; pgvector giúp tìm vector trong cùng hệ quản trị. MinIO giữ bytes PDF/ảnh/tệp xuất; lưu metadata trong PostgreSQL không thay việc lưu bytes. Redis cache giúp đọc nhanh thông tin có thể dựng lại; Redis broker mang công việc nền cho Celery. Neo4j/LightRAG hỗ trợ quan hệ học liệu, không thay PostgreSQL làm nguồn định danh citation.

Ví dụ một file đã có `Document.id` nhưng worker chưa index: thư viện biết có file, song retriever chưa có các đoạn hợp lệ để trả lời. Ngược lại, một chunk cũ còn trong cache không được phép xuất hiện nếu tài liệu bị xóa hoặc người dùng mất quyền. Vì vậy quyền và trạng thái phải kiểm lại tại các ranh giới, không chỉ ở lần mở trang đầu tiên.

`01_system_architecture_full.puml` là **component diagram**. Mũi tên “uses” nói thành phần có thể gọi nhau; không nói mọi request luôn đi qua tất cả chúng. Chẳng hạn câu chào không bắt buộc OCR, tìm graph, gọi Critic và tạo Job. Chữ “parallel” trong memory không đồng nghĩa ba Agent đang nói chuyện với nhau. Worker recovery có concurrency riêng cũng không phải số thành viên được chạy song song trong team.

| Nơi lưu | Ví dụ | Không được nhầm với |
|---|---|---|
| PostgreSQL | Message, Citation, AgentRun, task, approval, quiz | Cache có thể xóa tùy ý |
| Object storage | File gốc, ảnh trích, file xuất | Một URL công khai không cần ACL |
| Redis cache | Bundle memory, kết quả truy hồi có scope | Bản ghi nghiệp vụ bền vững |
| Broker/Job | Công việc OCR, index, Study, recovery | Model hoặc Agent tự có quyền chạy nền vô hạn |
| Graph học liệu | Thực thể/quan hệ rút từ tài liệu | Personal memory graph hoặc graph phụ thuộc task |

Ba graph cuối thường bị lẫn. **Graph học liệu** nối kiến thức trong nguồn; **personal memory graph** nối các fact của người dùng có evidence link; **task DAG** nối quan hệ công việc phải xong trước/sau. Chúng có chủ thể, mục đích và điều kiện hợp lệ khác nhau.

### 22.2. Từ đăng nhập đến quyền thực hiện một yêu cầu

Đọc `02_identity_workspace_admin_full_flow.puml` theo bốn vùng: xác thực, phiên trình duyệt, workspace, admin. Đăng nhập xác nhận “bạn là ai”; authorization xác nhận “với tài nguyên này bạn được làm gì”. Hai bước không thay thế nhau.

Luồng password/OTP bắt đầu bằng chuẩn hóa email, validation và bộ đếm Redis theo hành động/IP. Hạn mức là cấu hình hợp đồng tại thời điểm source, không phải thời gian chờ do AI. Khi Redis không bảo đảm rate-limit/OTP, hệ thống trả lỗi thay vì bỏ qua hàng rào. SMTP nhận thư không chứng minh thư đã vào inbox. Gửi OTP và tiêu thụ chứng cứ OTP có lease/TTL/kiểm tra một lần để hai request đồng thời không cùng dùng được một mã.

Sau khi xác thực, access JWT chứa `sid` liên kết tới refresh-token row còn hoạt động. Mỗi request được bảo vệ không chỉ kiểm chữ ký JWT mà còn kiểm phiên. Vì vậy logout/reset password có thể làm JWT chưa hết hạn bị từ chối. Refresh khóa row để hai lần đổi token đồng thời không phát sinh hai nhánh hợp lệ. Trình duyệt dùng một refresh đang chạy chung, tránh mỗi API lỗi 401 lại tự xoay token.

Google login dùng state ngẫu nhiên lưu Redis và browser nonce. Callback tiêu thụ state một lần, kiểm danh tính Google đã xác minh, tạo code trao đổi ngắn hạn; frontend bỏ code khỏi URL rồi đổi với nonce. Đây là chống replay và ràng buộc đúng trình duyệt/origin, không phải một bước model suy luận. Email hiển thị giống nhau không tự cấp quyền với tài khoản AI của người khác; subject Google và grant server mới là ràng buộc quyền.

Khi vào workspace, server tra `WorkspaceUser`. Với lệnh thay đổi thành viên/cài đặt, row lock và kiểm vai trò ngăn hai thao tác đồng thời vi phạm invariant, ví dụ mất chủ sở hữu cuối cùng. Admin có thêm ràng buộc không được xóa/hạ quyền admin hoạt động cuối cùng. Một người có quyền xem workspace không đương nhiên được duyệt run của người khác hay dùng private history của Agent khác.

Ví dụ bảo vệ: người A sao chép UUID chunk của workspace B rồi gọi `/search/details`. Nếu API chỉ kiểm “UUID tồn tại” thì rò rỉ. Hợp đồng đúng phải nối Chunk → DocumentVersion → Document → membership trước khi trả nội dung. Cùng nguyên tắc ấy áp dụng trước cache lookup: cache hit không phải lý do bỏ ACL.

Tự kiểm: một JWT đúng chữ ký nhưng `sid` đã revoke có được hỏi Chat không? Không. Một viewer có được sửa thành viên chỉ vì biết `workspace_id` không? Không. Recent activity có phải audit log bất biến đầy đủ không? Không; các bản ghi đã xóa và lịch sử không được lưu không thể tự tái dựng.

Nguồn đọc: `server/app/api/v1/auth.py`, `workspaces.py`, `admin.py`; `server/app/services/auth/auth_service.py`; dependency kiểm session/membership của từng route.

### 22.3. Khi người dùng chọn Auto hoặc một model cụ thể

Trong dự án có ít nhất ba khái niệm dễ gọi chung là “Auto”. **Model Auto** chọn provider/model đủ điều kiện. **Execution mode AUTO** để router chọn nhánh xử lý Chat. **Scheduler** chọn thành viên có thể nhận task. Chọn Auto model không có nghĩa tự tạo team; task chạy song song không có nghĩa mỗi lần tự đổi model.

`03_ai_model_management_full_flow.puml` mô tả catalog, API keys, CloudCode OAuth, quyền tài khoản và fallback. Trước tiên API đọc những model được provider/tài khoản thực sự báo cáo. Một lần list model thành công chứng minh kết nối/listing, chưa chứng minh quota generation còn dùng được. Trạng thái chưa gọi thật phải được phân biệt với trạng thái đã gọi thành công. Catalog không phải bảng benchmark chất lượng: không thể nói model có độ chính xác 95% từ thứ tự router.

Khi người dùng chọn model thủ công, model đó bị ràng buộc theo hợp đồng; không được âm thầm thay bằng một model khác rồi vẫn ghi tên cũ. Auto chỉ xét những model có khả năng phù hợp, thuộc tài khoản caller được dùng, không bị quota/cooldown loại và còn trong ngân sách. Khả năng text, vision và image generation khác nhau. Một text model tốt không tự đọc pixel; một image generation model không tự trở thành model trả lời văn bản.

Ràng buộc model cần đọc đúng surface: Chat/actor dùng model binding và kiểm mismatch; Study có ngoại lệ được ghi trong `_call_llm()` khi quota/model retired rồi thử Auto một lần, giữ requested model khác actual model trong metadata. Không lấy câu “manual strict” của đường Chat để phủ nhận ngoại lệ Study ở chương 21.

Ví dụ người dùng gửi ảnh sơ đồ và hỏi mối quan hệ. Runtime phải có đường dùng vision hợp lệ; không lấy tên file làm nội dung ảnh. Nếu Auto chọn text-only cho một bước bắt buộc vision, cần đổi theo capability/contract trước khi gọi hoặc trả lỗi có kiểm soát. Nhánh thủ công không được lén vượt ràng buộc bằng fallback không tương thích.

Fallback chỉ được thử trong cửa sổ cho phép. Trước khi phát token, lỗi provider có thể cho phép đổi route theo policy. Sau khi đã phát một phần câu trả lời, tự phát lại từ provider khác dễ tạo hai câu nối nhau hoặc nhân tác dụng phụ; không được replay mù. HTTP 200 của SSE cũng chưa đảm bảo thành công: upstream có thể gửi error trong body stream.

Phân biệt lỗi khi báo cáo: 401 thường liên quan xác thực; 403 liên quan quyền/entitlement hoặc điều kiện truy cập; 429 liên quan giới hạn/quota; 5xx là lỗi dịch vụ. Không coi tất cả là hết quota, cũng không đánh dấu mọi model của một provider đều hỏng vì một model lỗi. Cache probe và credential snapshot được khóa/phân vùng theo user và credential fingerprint. `storage/api_keys.lock` là file phối hợp ghi đồng thời, không phải tệp thừa để xóa trong lúc hệ thống chạy.

Tên model và quota trong một sơ đồ là snapshot của bản triển khai, không phải lời hứa catalog không đổi. Khi bảo vệ, giải thích cơ chế và model thực tế đang dùng trong demo, không học thuộc các tên lịch sử làm bằng chứng chất lượng.

### 22.4. Học liệu đi từ bytes thành tài nguyên có thể truy hồi như thế nào?

Luồng `04_knowledge_ingestion_full_flow.puml` có các tầng: tiếp nhận → lưu bản gốc/version/Job → parse/OCR/ASR → kiểm chất lượng → tạo chunk/index → enrichment → công bố. “Upload xong” mới chỉ vượt qua một phần đầu.

Ở cửa nhận, server kiểm session, quyền workspace, tên/MIME/magic bytes, kích thước và dữ liệu không rỗng. ZIP/Office cần đề phòng archive bomb, path traversal, macro/executable. URL nhập liệu phải chặn địa chỉ nội bộ và kiểm lại redirect/DNS để tránh SSRF. Video upload không nằm trong phạm vi hợp lệ; đường YouTube ở đây là transcript được hỗ trợ, không phải hiểu toàn bộ khung hình video.

Bytes gốc được ghi object storage. `Document` nhận diện học liệu; `DocumentVersion` nhận diện phiên bản nội dung/checksum. Job QUEUED phải được ghi bền vững cùng dữ liệu trước khi phụ thuộc vào broker. Nếu dispatch tạm lỗi, hàng pending có thể được dispatcher thử lại; không mất dấu công việc chỉ vì một lệnh đẩy queue thất bại. Dữ liệu trùng theo hợp đồng có thể trả conflict thay vì tạo thêm hai tài liệu giống hệt.

Worker phải kiểm “version này còn là version cần xử lý không?”. Nếu người dùng reindex hoặc xóa tài liệu trong khi Job cũ đang chạy, worker cũ không được ghi READY lên tài liệu mới/xóa. Đây là **version fence**, không phải kiểm chất lượng nội dung. Mỗi bước đều phải phân biệt lỗi tạm có thể retry với trạng thái không còn hợp lệ.

### 22.5. Parser nào đọc định dạng nào, và đa phương thức nằm ở đâu?

| Đầu vào | Đường xử lý | Kết quả chuẩn hóa và giới hạn |
|---|---|---|
| TXT/Markdown/CSV/HTML hợp lệ | Parser văn bản trực tiếp | Không bắt buộc LLM/OCR; giữ cấu trúc hữu ích |
| PDF/Office có text/layout | Docling và bước layout liên quan | Text/Markdown, trang, section, bảng, vùng hình |
| Ảnh hoặc PDF scan | OCR theo cấu hình; Tesseract-first và fallback phù hợp | Text nhận dạng + page/bbox; không bảo đảm OCR hoàn hảo |
| Audio | Chuẩn hóa ffmpeg, ASR được phép hoặc fallback local | Transcript có segment/timestamp, không phải native waveform reasoning |
| Hình/bảng native trong nguồn | Native asset index riêng | Pixel/typed table + parent chunk + locator |

Cleaner xử lý Unicode NFC, control characters, zero-width, nối từ bị ngắt dòng và lặp header/footer theo điều kiện. “Làm sạch” không có nghĩa được sửa nội dung nghiệp vụ tùy ý. Timestamps transcript phải hợp lệ và không giảm; không được bịa mốc để qua validation. Cổng chất lượng không chỉ nhìn số ký tự mà còn coverage/page/block. Một trang scan OCR trắng không nên được công bố như nguồn đã hiểu đầy đủ.

Ví dụ ảnh ERD Library Mini. OCR có thể đọc chữ `Book`, `Copy`, `Loan`; native visual index còn giữ ảnh gốc để tìm bằng biểu diễn CLIP. Table index giữ dữ liệu có kiểu/ô khi có bảng. Khi trả lời “Loan nối tới Copy hay Book?”, cần nguồn đủ để chứng minh quan hệ; chỉ có nhãn OCR rời rạc chưa luôn đủ. Agent có quyền/khả năng vision có thể hydrate pixel đã chọn để quan sát, trong khi standard RAG không mặc nhiên gửi toàn bộ ảnh vào model.

Phân biệt hai ảnh: ảnh **upload trực tiếp trong lượt hỏi** là context/evidence ảnh theo đúng lượt; ảnh **nằm trong học liệu đã ingest** là asset có provenance của version. Không replay raw ảnh cũ sang lượt không được cấp quyền. Không lưu base64 ảnh vào mọi trace/checkpoint chỉ để “nhớ lâu”.

### 22.6. Chunk, embedding, index, graph và trạng thái công bố

Sau parse, text có cấu trúc được chia thành chunk theo token/section. Bảng cần chia theo hàng, lặp header khi cần để phần cắt vẫn hiểu được ý nghĩa. Số token phải kiểm bằng tokenizer thật của đường embedding, không thay bằng `len(text)` hay số từ tiếng Việt. Embedding model có kích thước vector riêng; vector text và CLIP không phải cùng không gian chỉ vì cùng được lưu trong PostgreSQL.

Nguồn hiện hành dùng text embedding 768 chiều theo model cấu hình; visual embedding dùng cấu trúc/kho asset riêng. Padding hoặc chuẩn hóa cho storage không làm hai vector khác model trở thành so sánh được. Hệ thống cần kiểm số embedding trả về khớp số chunk. Index idempotent giữ định danh canonical và tránh retry tạo bản sao.

Native asset phải trỏ về **parent Chunk thật**. Ví dụ asset ảnh có `artifact_id`, `document_version_id`, page/bbox/object key và `parent_chunk_id`. Artifact giúp phân biệt hai hình trong cùng chunk; chunk giúp citation liên kết tới học liệu. Graph retrieval cũng cần `GraphChunkMapping` về chunk PostgreSQL, không dùng UUID tổng hợp từ graph làm khóa ngoại citation giả.

Enrichment có thể chạy riêng với index: xây quan hệ/thực thể, staging theo job/workspace/doc, công bố khi phiên bản còn hợp lệ. Hai tài liệu có đoạn chữ giống nhau vẫn là hai xuất xứ khác nhau; không được dedup mất source identity. Có khóa/kiểm publication để graph cũ không đè nguồn mới. Trong chế độ strict, quá trình có thể chờ graph trước trạng thái enriched; non-strict có thể công bố text basic rồi ghi tình trạng graph degraded/lỗi riêng.

| Trạng thái/hoạt động | Cách nói chính xác khi demo |
|---|---|
| QUEUED/PROCESSING/INDEXING | Đang có công việc; chưa chứng minh tài liệu truy hồi đầy đủ |
| READY_BASIC | Có đường text/index hợp lệ; enrichment chưa đồng nghĩa xong |
| READY_ENRICHED | Đã hoàn tất phần enriched theo cấu hình/contract |
| Capability degraded | Một kênh visual/table/graph không đầy đủ; không được giả là đủ mọi modality |
| Retry enrichment | Thử lại phần enrichment; không nhất thiết OCR/rechunk lại |
| Reindex | Xử lý version/index mới theo hợp đồng; phải giữ provenance nguồn đã công bố |
| Archive/restore/delete | Là lệnh vòng đời và quyền, không phải ba cách gọi tên một thao tác |

Nguồn tra: API Documents, queue tasks OCR/index/enrichment, service ingest dispatcher và `server/app/services/search/multimodal_retriever_service.py`. Khi kiểm một lỗi, tìm theo `document_id`, `version_id`, `job_id`, không chỉ tên file vốn có thể trùng.

### 22.7. Retrieval không phải là đưa cả kho vào prompt

Luồng `05_retrieval_rag_full_flow.puml` tách **lập kế hoạch truy hồi**, **truy hồi**, **xử lý evidence**, **sinh** và **kiểm/công bố**. QueryAnalyzer/SmartRouter ở tầng plan không tự gọi một nhóm Agent không giới hạn. Normal path dùng kết quả retrieval chung, sau đó pattern xử lý evidence đó thay vì mỗi pattern tự gọi model và tự tìm một lần nữa.

Có ba API tìm kiếm progressive cần phân biệt với hybrid Chat. `/search/index` trả chỉ mục gọn bằng vector cho UI. `/search/timeline` lấy các đoạn trước/sau cùng nguồn. `/search/details` nhận số lượng chunk giới hạn để lấy nội dung đầy đủ. Cả ba phải kiểm quyền tương ứng. Một điểm similarity trong danh sách tìm kiếm không phải confidence của câu trả lời cuối.

Trong hybrid retrieval, cùng câu hỏi có thể đi qua graph, semantic vector, PostgreSQL FTS và các kênh visual/table nếu intent/capability phù hợp. Graph có deadline riêng nằm trong deadline chung. Kết quả graph được ánh xạ về canonical chunk. Kết quả native ưu tiên dedup theo artifact, sau đó text/graph theo chunk; hợp nhất provenance không được làm mất vị trí nguồn.

### 22.8. RRF và reranker: vì sao không cộng thẳng các điểm tìm kiếm?

Điểm cosine, FTS và graph không cùng thang đo. Vì vậy `HybridRetriever` dùng Reciprocal Rank Fusion theo thứ hạng:

```text
RRF(d) = sum_i weight_i / (60 + rank_i(d))
```

`rank` bắt đầu từ thứ hạng của kết quả trong từng kênh; trọng số lấy từ cấu hình, không phải tỷ lệ chính xác đã đo. Ví dụ **minh họa** cho ba kênh đều weight=1: chunk A hạng 1 semantic và 3 lexical có `1/61 + 1/63 ≈ 0,03227`; chunk B chỉ hạng 1 lexical có `1/61 ≈ 0,01639`. A được nhiều kênh ủng hộ nên xếp cao hơn theo công thức này. Không kết luận A đúng 3,2% hoặc 100%.

Sau hợp nhất có thể rerank tập ứng viên bằng cross-encoder: xét trực tiếp cặp query–chunk để xếp lại mức liên quan. Sơ đồ mô tả top-20 → top-5 ở đường final-answer điển hình; đây không có nghĩa mọi endpoint/tool luôn dùng cùng top-k. Score ở gate, score đã chuẩn hóa và giá trị RRF thô cần đọc đúng nơi sử dụng, không lấy ngưỡng 0,30 so với ví dụ RRF thô ở trên.

Nếu evidence yếu/rỗng, đường fallback chỉ mở rộng trong số lần/thời gian được phép. STEP_BACK có thể gọi model để viết lại câu hỏi khái quát; lần retrieval sau dùng phần thời gian còn lại. Không lặp đến khi “tìm được gì đó” rồi tuyên bố chắc chắn. Nếu nguồn không đủ, trả lời có giới hạn hoặc từ chối phần không biết là hành vi đúng.

Nguồn công thức: `server/app/services/search/hybrid_retriever_service.py`, `HybridRetriever.RRF_K`, `_reciprocal_rank_fusion`. Không nhầm lớp compatibility `BM25Index` với việc toàn bộ serving phải scan Python: kênh lexical hiện hành có đường PostgreSQL FTS/GIN và fallback riêng.

### 22.9. RAG pattern, evidence, claim và citation là bốn việc khác nhau

Pattern là cách xử lý một EvidenceBundle. Adaptive ghi chiến lược; Corrective nhận diện evidence yếu; Self-RAG chuyển nhu cầu tự kiểm sang QA; CoRAG chọn trong budget; Semantic Highlight nén câu liên quan; Speculative gợi ý tối ưu latency; Code RAG ưu tiên đoạn code; CoRAL xử lý tham chiếu hội thoại rõ; REVEAL giữ metadata đa phương thức. Tên gọi trong component overview có thể là lịch sử/nhóm module, không chứng minh mọi request chạy mười pattern.

Hợp đồng evidence-first cấm pattern tự truy hồi, tự sinh câu trả lời người dùng hoặc gọi LLM ẩn. Nếu không có ranh giới này, một câu hỏi có thể vô tình truy hồi nhiều lần, mất nguồn và vượt budget. Query rewrite fallback/QA là đường được điều phối riêng, không phải ngoại lệ cho mỗi pattern muốn làm gì cũng được.

**Evidence** chứa nội dung kiểm được và nguồn; **claim** là mệnh đề của answer; **citation** nối claim/answer tới evidence; **locator** chỉ chỗ mở trong nguồn. Ví dụ “mỗi lượt mượn tối đa ba bản” là claim; đoạn đặc tả hiện hành ghi `3` là evidence; `[1]` là marker; page/section hoặc sheet/cell là locator. Chữ `3` từ memory của user không thay evidence đặc tả.

Critic kiểm hỗ trợ của claim theo evidence được cung cấp, không chứng minh sự thật toàn vũ trụ. “Không thấy trong các đoạn truy hồi” là giới hạn phạm vi; “cả tài liệu không hề đề cập” là claim mạnh hơn cần bằng chứng tương ứng. Một con số hoặc tên cột ngắn cũng có thể là claim factual, không được miễn kiểm chỉ vì dưới ba từ.

Các marker phải nằm trong tập nguồn runtime thực sự nhìn thấy. Số `[1]` chỉ là display index theo lượt, không phải Document ID và không ổn định giữa hai lượt. Finalizer chọn nguồn đã dùng, làm lại thứ tự dense và giữ liên kết chunk thật. Mở citation phải trả về đúng original/excerpt/locator, không chỉ một filename chung chung. `Độ liên quan 100%` không có nghĩa hệ thống bảo đảm answer đúng 100%.

### 22.10. Từ kết quả model đến dữ liệu được công bố: transaction, outbox và approval

Giả sử model đã soạn xong câu trả lời nhưng server chưa commit. Ở thời điểm đó chưa được coi là một answer đã lưu bền vững. Finalizer cần kiểm trạng thái, nguồn, phiên/quyền, citation và ràng buộc answer; sau đó lưu message, citation, run, decision/recommendation/approval liên quan và outbox theo hợp đồng transaction. Lỗi ở giữa không được để lại “nửa answer” có card quyết định nhưng không có nguồn.

Outbox là bảng sự kiện ghi cùng transaction nghiệp vụ. Dispatcher đọc những event chưa phát, theo thứ tự/lease/khóa cần thiết rồi đưa ra stream; khi thất bại có retry hữu hạn và trạng thái lỗi. Nếu chỉ commit DB rồi gọi Redis ngoài transaction mà không lưu dấu, process chết giữa hai bước sẽ làm UI mất sự kiện không biết tìm ở đâu. Outbox giảm khoảng hở đó; không có nghĩa mạng sẽ chuyển mọi event tức thời hoặc không bao giờ trùng. Consumer vẫn cần nhận diện ID/sequence và tải lại dữ liệu đã lưu.

Tách ba loại “duyệt”. **Duyệt memory** cho pending fact trở thành fact có thể recall. **Duyệt quyết định học** cho hành động học đã được kiểm đi vào luồng thực thi. **Duyệt tool có tác dụng phụ** xác nhận đúng action đã ràng buộc, không cấp quyền vĩnh viễn cho model. Không phục hồi UI Đề xuất sửa Sổ tay đã bỏ chỉ vì backend còn endpoint tương thích.

Approval phải gắn với owner/scope/action, nguồn/model/config hoặc hash liên quan, thời hạn và trạng thái. Đồng ý một lần không cho phép sửa arguments rồi chạy hành động khác. Hai lần resolve giống nhau có thể trả cùng receipt hợp lệ; hai quyết định trái nhau không được cùng thành công. Lệnh approve Study hợp lệ tạo Job idempotent rồi dispatch sau commit, không đánh dấu artefact DONE ngay khi người dùng nhấn nút.

P3 recovery và actor-wait là những đường có hợp đồng riêng. Cần kiểm lease, checkpoint, root/session/source fence trước khi tiếp tục. F5 thông thường chỉ đọc lại; không có nghĩa tự động chạy model từ đầu. Edit/regenerate cần transaction nhánh: thất bại thì giữ nhánh đã lưu trước, không phá lịch sử để đổi lấy answer chưa qua gate. Chi tiết theo chương 19–21 và PUML notes tương ứng.

### 22.11. Tại sao có memory mà Agent vẫn cần đọc nguồn?

`08_memory_full_flow.puml` mô tả bốn lớp continuity: hội thoại gần, rolling summary có version, approved Memori facts và graph cá nhân có fact evidence. Chúng giúp biết user đang nói tiếp chuyện gì, thích cách học nào hoặc đã lưu điều gì. Không phải cả bốn đều là nguồn học liệu đủ điều kiện citation.

Cache memory là bundle ba trường: recent memory, approved facts, graph context. Rolling summary được tải riêng sau khi trim. Cache cố ý có trường rỗng cũng là kết quả hợp lệ; không coi `[]` là lý do lén tải một scope rộng hơn. Ba nhánh recall có DB session riêng; bên trong một nhánh dùng chung AsyncSession không được tùy ý chạy hai query concurrent trên cùng kết nối.

Sau một lượt thành công có tín hiệu thông tin bền vững, worker có thể trích candidate fact. Ví dụ “tôi ưu tiên học thực hành 20 phút mỗi ngày” có thể là candidate; câu “chào bạn” không cần tạo fact. Worker kiểm trigger, conversation, author, scope, khóa extraction window và hash chống retry trùng. **Pending fact chưa recall, chưa tạo graph relation**; phải qua owner approve hoặc đường manual hợp lệ.

Khi approve, tạo fact và xóa pending trong cùng transaction, rồi enqueue enrichment sau commit. Enrichment tạo embedding, triple, temporal metadata, chuẩn hóa predicate và evidence links. Nếu hai fact cùng chứng minh một quan hệ, xóa một fact chỉ gỡ link của fact đó; quan hệ chỉ bị xóa khi không còn chứng cứ giữ nó. Vì vậy graph không phải một tranh vẽ tùy ý do LLM sinh rồi tin mãi.

Study note là fact có `memory_type=study`, không lẫn với personal memory chỉ vì cùng bảng nền. Khi sửa note, embedding cũ phải bị vô hiệu hóa và re-enrich để retrieval không trả ý cũ. Pin là trọng số recall, không phải xác nhận nội dung đúng. Tạo/sửa/xóa/approve/enrich cần invalidation các cache liên quan, kể cả cuộc hội thoại do người khác tạo nhưng caller đã tham gia viết; chỉ xét `conversation.created_by` sẽ bỏ sót.

### 22.12. Analytics, feedback và thông báo đang đo điều gì?

`10_operations_analytics_full_flow.puml` tách thống kê học tập, usage/cost, monitoring process, feedback, metadata tools và notification. Một chart học tập không tự đo độ chính xác model. Một đồng hồ latency không đo năng lực kiến thức của user. Feedback like/dislike là cảm nhận và cần theo trace; không đủ làm ground truth cho benchmark.

Nếu một API tổng hợp lỗi, UI phải biểu diễn “không tải được”, không đổi thành 0 rồi kết luận “bạn chưa học gì”. Usage/cost theo workspace vẫn cần membership. Monitoring cấp process có thể lộ trạng thái provider nên cần admin; quyền xem workspace không tự cho quyền quan sát toàn server. Mặc định FeedbackCollector còn có storage in-memory: dữ liệu phản hồi có thể mất khi restart; không được mô tả như một kho telemetry bền vững hoàn chỉnh.

Metadata tool như đếm tài liệu/dung lượng/danh sách gần đây có thể là query SQL xác định, không cần LLM đoán. Khi hỏi “tôi có bao nhiêu PDF?”, nếu tool trả count chuẩn thì không nên suy từ năm chunk search rằng tổng cộng chỉ có năm tài liệu. Tool output phải có scope, trạng thái rỗng/lỗi riêng và tên tác vụ dễ hiểu.

Notification gắn với Job/người nhận, kiểm membership hiện hành, dùng ID xác định và transaction để tránh retry tạo nhiều bản. Provider error thô không được chép vào thông báo công khai. Nhắc ôn tập là lựa chọn browser, kiểm theo múi giờ/ngày cục bộ và cần browser mở; không phải cron server gửi email/push lúc 18:00. Khi bảo vệ phải nói đúng phạm vi này.

### 22.13. Health, evaluation và giới hạn của bằng chứng kiểm thử

API sống không có nghĩa DB, broker, MinIO và provider đều dùng được. Readiness kiểm các phụ thuộc bắt buộc; thành phần evaluation offline tùy chọn có thể degraded mà không chặn Chat/upload theo policy. Startup tạo các client/reconciler, shutdown phải hủy/drain vòng nền và đóng tài nguyên. Agent outbox, stale-run reconciler và pending Study dispatch là các vòng nhiệm vụ cụ thể, không phải Agent tự đặt mục tiêu vô hạn.

Voice utility nhận media hợp lệ, chạy ASR và trả transcript tạm thời; không mặc nhiên tạo Document hoặc LearningObservation. Standalone image generation cũng không mặc nhiên lưu vào Chat/library. Phải phân biệt endpoint utility với đường Chat/Notebook có lưu lineage.

Evaluation cần so sánh điều kiện giống nhau: dữ liệu, câu hỏi, source scope, model, budget, cấu hình, thời điểm và metric. Test schema/ACL dùng fake provider xác nhận invariant; test integration xác nhận kết nối; test live xác nhận ca cụ thể với model thật. Không cộng cả ba thành một tỷ lệ “AI chính xác” duy nhất. Sự có mặt của Critic không tự chứng minh tăng kết quả học tập; muốn khẳng định phải có thực nghiệm và chỉ số phù hợp.

Điểm chốt khi trả lời hội đồng: hệ thống tự chủ **trong giới hạn cấp quyền và ngân sách**, đa phương thức **theo từng kênh thực sự hỗ trợ**, cá nhân hóa **dựa quan sát có provenance và confidence**, còn chất lượng **theo bằng chứng kiểm thử được ghi nhận**, không theo độ dài sơ đồ.
