# Đối chiếu kiến trúc OpenKB và TheDocAI

Ngày đọc source và thử nghiệm: **01/11/2026**.

## 1. Kết luận kiến trúc

OpenKB đáng tham khảo ở **compiled knowledge**: biên soạn nguồn thành wiki có tóm tắt, khái niệm, thực thể và liên kết, sau đó dùng lại khi truy vấn hoặc sinh học liệu. Nó bổ sung một hướng khác với hai repo đã đọc:

| Repo | Giá trị tham khảo chính |
|---|---|
| DeepTutor | Capability, vòng Agent tương tác, hỏi làm rõ và tiến trình học |
| Multimodal-Video-RAG | Transcript/frame/slide và liên kết theo thời gian |
| OpenKB | Wiki dẫn xuất nhiều nguồn, điều hướng tài liệu dài, kiểm cấu trúc và vòng đời cập nhật |

**Không đề xuất thay Hybrid RAG hoặc P3 bằng OpenKB.** Nên thêm một lớp tri thức dẫn xuất có kiểm soát vào hạ tầng hiện có. Dùng wiki để tìm đường và tổ chức kiến thức; factual claim vẫn cần truy ngược về nguồn gốc được phép và còn hiệu lực.

## 2. Snapshot và phạm vi chạy

- Repo: `C:/Users/THINKPAD/Documents/GitHub/OpenKB`.
- Commit đọc: `ff54396`, 22/07/2026, `configurable entity types (global default + per-KB override)`.
- Version wheel build từ source: `0.5.0rc2.dev3+gff54396e5`.
- Đã đọc `AGENTS.md`, `docs/golden-principles.md`, README và các module ingest/compiler/query/chat/semantic lint/mutation/indexer/API/skill liên quan.
- Môi trường Python riêng: `C:/Users/THINKPAD/AppData/Local/Temp/openkb-review-20261101/.venv`.
- Data, home/global config và log thử tách riêng; không nhập key/provider account hoặc dữ liệu của TheDocAI.
- Không chạy compile/query có model thật và không xem UI/API liveness là kiểm chứng chất lượng AI.
- Dependency thử được cài từ `pyproject.toml` bằng pip, không phải môi trường khóa toàn bộ theo `uv.lock`; version thực và `pip check` cần đọc cùng kết quả thử.
- Không sửa source behavior của OpenKB hoặc TheDocAI. Node modules và bundle build là artifact local, không phải một bản vá runtime.

OpenKB đã khởi động tại **http://127.0.0.1:7566** với KB/config riêng trong thư mục thử. Đây là API local không cấu hình shared bearer token, chỉ bind loopback; không mở ra mạng. Kết quả và giới hạn kiểm chứng ở mục 12.

## 3. Mô hình dữ liệu tri thức

```text
KB/
  raw/                    bản gốc đầu vào
  .openkb/
    config.yaml           cấu hình KB
    hashes.json           đăng ký nguồn theo hash
    chats/                session JSON
    journal/              nhật ký mutation/recovery
  wiki/
    sources/              Markdown hoặc JSON theo trang
    sources/images/       ảnh đã trích
    summaries/            mỗi nguồn một trang tóm tắt
    concepts/             tổng hợp một khái niệm từ nhiều nguồn
    entities/             người, tổ chức, sản phẩm, tác phẩm...
    explorations/         câu trả lời/ghi chú được lưu
    reports/              báo cáo lint
    index.md              danh mục điều hướng
    log.md                lịch sử thao tác
  output/                 deck, skill và artifact được sinh
```

Các trang có YAML frontmatter. Summary có `full_text` trỏ về source; concept/entity có `sources`, loại và mô tả. Liên kết `[[wikilink]]` tạo graph giữa trang.

Graph này là **đồ thị trang/liên kết**, không đồng nghĩa một đồ thị claim–evidence có quan hệ ngữ nghĩa đã xác minh. OpenKB không cần Neo4j cho cơ chế graph hiển thị này.

## 4. Luồng nạp và biên soạn

```text
File hoặc URL
  -> thu nhận/nhận dạng định dạng
  -> hash registry, tên nguồn chống đụng nhau
  -> tài liệu ngắn: chuyển Markdown bằng MarkItDown
  -> PDF dài: PageIndex tạo cây mục/đoạn và tóm tắt
  -> nguồn theo trang + ảnh + summary có pointer
  -> LLM lập kế hoạch concept/entity:
       create / update / related
  -> tạo/viết lại trang, giới hạn concurrency
  -> whitelist link hợp lệ + backlinks + index
  -> registry/publication, cleanup
```

### Tài liệu ngắn

Compiler đưa nội dung đã chuyển đổi vào context, sinh summary ban đầu, lập kế hoạch cập nhật khái niệm/thực thể rồi tạo các trang. Concept/entity chạy song song theo semaphore. Summary được điều chỉnh với các link đã biết để giảm liên kết tới trang không tồn tại.

Prompt caching được gắn vào context chung ở provider hỗ trợ. Đây là tối ưu truyền/tính context, không chứng minh số tiền tiết kiệm trên mọi provider.

### Tài liệu dài

Theo mặc định mô tả trong README, PDF từ 20 trang đi vào PageIndex. Source gọi PageIndexClient với model/config và hỗ trợ local indexing hoặc cloud tùy cấu hình. Có retry tối đa ba lần cho bước thêm tài liệu; chi phí và thời gian có thể tăng theo số lượt indexing/LLM.

Khi index xong, source được lưu thành nội dung từng trang và tree/summary. Query tool đọc đúng khoảng trang được model chọn; không phải mỗi query đều đưa toàn bộ PDF vào LLM.

Số trang chỉ là một heuristic định tuyến. Đối với TheDocAI, nên xét thêm token/structure, kiểu tài liệu, chất lượng OCR và ngân sách; không chuyển mọi PDF dài sang PageIndex mà chưa đo.

### Nội dung nhiều nguồn

Compiler dùng trang đã có và nguồn mới để viết lại toàn bộ body. `sources` được quản lý bởi code; tên/link được lọc và chuẩn hóa. Điều này hỗ trợ tích lũy kiến thức nhưng cũng có nguy cơ tích lũy sai sót: một đoạn đã được AI tổng hợp không tự trở thành gold cho lượt tổng hợp kế tiếp.

## 5. Kiến trúc Agent

### Query Agent

Source `openkb/agent/query.py` tạo một Agent tên `wiki-query`, qua Agents SDK và LiteLLM. Tool chính:

- `read_file`: đọc trang trong wiki.
- `get_page_content`: đọc trang nguồn cụ thể từ JSON của long document.
- `get_image`: đưa bytes ảnh nguồn vào model ở dạng image tool output.

```text
Câu hỏi
  -> đọc index
  -> chọn summary / concept / entity
  -> khi cần: lần full_text hoặc khoảng trang nguồn
  -> khi cần: xem ảnh
  -> tổng hợp trả lời có trích dẫn theo prompt
```

Điểm hay là coarse-to-fine retrieval: từ bản đồ nội dung xuống chi tiết. Nhưng phần chọn và gọi tool vẫn phụ thuộc model, và Query Agent không có Critic riêng bắt buộc kiểm mọi factual claim trước khi phát hành.

Giới hạn query mặc định là 50 turn. Turn cap không tương đương ngân sách toàn cục theo input/output token, tiền, thời gian và tool như yêu cầu của P3.

### Chat Agent

Dùng lại Query Agent, thêm viết file trong các vùng được phép và discovery/đọc skill. Source hiện dùng function tools cho skill, không dùng một shell tổng quát chỉ vì docstring cũ nhắc ShellTool.

Session giữ model history và phần hiển thị. Raw image data URL được thay bằng placeholder/pointer khi lưu history; cần xem lại thì Agent gọi get_image lại. Có trace text/tool và REST SSE, nhưng không suy ra có cơ chế durable-resume tính toán khi worker chết.

### Semantic Lint Agent

Agent `wiki-linter` đọc danh mục và trang để tìm mâu thuẫn, thiếu nội dung, cũ, trùng lặp hoặc thiếu concept/entity. Kết quả là báo cáo Markdown có tham chiếu trang.

Đây là **kiểm sức khỏe wiki**, không phải ground-truth verifier và không đồng nhất Critic của P3. “Không phát hiện mâu thuẫn” không có nghĩa nguồn thực sự nhất quán hay nội dung đều đúng.

### Compiler và generators

Compiler là pipeline nhiều lời gọi LLM cho summary/plan/page, không phải bốn Agent chuyên biệt tự thương lượng như TheDocAI. Skill/deck có runner và tool scope riêng; có kiểm file đầu ra/schema. HTML critic có thể là lượt sau tùy chọn, không phải chốt factual release bắt buộc.

Không nên đếm mỗi chức năng có chữ “agent” thành một thành viên cộng tác trong mọi request.

## 6. Multimodal thực tế

OpenKB trích ảnh từ tài liệu, giữ ảnh và pointer, rồi cho Agent đọc ảnh thật khi cần. Đây là khác biệt với text-only summary.

Tuy nhiên:

- Không thấy visual-vector retrieval như CLIP/SigLIP trong Query Agent được đọc; model tìm ảnh qua trang/source reference.
- Có `get_image` không đảm bảo model luôn gọi đúng ảnh hoặc đọc ảnh đúng.
- Tables đi qua nội dung nguồn/chuyển đổi; không tương đương table-native ranker của TheDocAI.
- Không phải temporal/video retrieval hoặc native audio understanding.
- Hàm trích ảnh PDF lặp image block. Phép thử PDF có text và hình chữ nhật vector đã trả catalogue ảnh rỗng: không phải mọi hình vector đều thành image asset như có thể hiểu từ comment. Đây là một phản ví dụ có fixture, không phải kết luận về mọi PDF. Khi kế thừa cần có render toàn trang/vùng và kiểm corpus vector-only/scanned/mixed.

Tương ứng TheDocAI: dùng cây mục/concept để tìm vùng có khả năng liên quan, rồi đọc các canonical chunk/asset đúng locator. Không bỏ native visual/table retrieval hiện có.

## 7. Mutation và độ bền

OpenKB có nhiều cơ chế đáng học cho ứng dụng filesystem local:

- File lock và khóa read/write, atomic temp+replace.
- Staging và snapshot các đường dẫn bị chạm.
- Journal active/committed để biết rollback hay cleanup khi chạy lại.
- Giữ commit signal tách với cleanup, tránh lỗi cleanup làm rollback thao tác đã commit.
- Drain journal trước mutation tiếp theo; dirty rollback làm batch dừng, không chồng thao tác lên trạng thái bẩn.
- Tối ưu hardlink snapshot và chỉ đăng ký blob mới thay vì copy toàn KB.

Chính `locks.py` giới hạn phạm vi lock ở filesystem local hợp tác; không cam kết coordination nhiều host/network filesystem. Journal rollback không phải resume lượt LLM đang dở.

TheDocAI đã có PostgreSQL transaction/lease/outbox và object storage. Nên kế thừa **nguyên tắc staging–publish–cleanup và dependency lifecycle**, không thay transaction bằng file lock.

## 8. Rủi ro khi áp dụng trực tiếp

| Vấn đề | Ý nghĩa với TheDocAI |
|---|---|
| Trang wiki là nội dung AI dẫn xuất | Không được nâng lên factual evidence mà thiếu chunk/asset gốc |
| Frontmatter nguồn ở cấp trang | Chưa đủ xác định từng claim lấy từ nguồn nào, nguồn/version nào |
| Xóa nguồn khỏi trang nhiều nguồn không tự tái xác minh body; đã tái hiện trên fixture helper | Cần invalidation và rebuild, không chỉ gỡ tên nguồn/link |
| KB đã biên soạn từ A+B có thể được đọc nguyên trang | Khi request chỉ chọn A, không được lấy phần từ B qua wiki để vượt source whitelist |
| Graph wikilink không có quan hệ typed/entailment | Không dùng thay graph chứng cứ hoặc prerequisite học tập đã kiểm |
| Query prompt yêu cầu citation nhưng không mandatory Critic | Giữ chốt claim–evidence của P3 |
| Compile có nhiều model calls | Cần ngân sách, queue, cancellation và đo chi phí trước/sau, không hứa nhanh/rẻ mọi trường hợp |
| API local-first, auth tùy chọn bằng shared bearer token | Không thay owner/workspace/membership ACL hiện tại |
| Global/KB-local config và skill discovery | Phải tenant-scope credential/tool/skill, không tự nhập profile cá nhân ngoài phạm vi |
| Filesystem journal và session JSON | Không thay distributed lease/checkpoint/outbox của serving stack |
| Lint cấu trúc chỉ sửa link/hình dạng | Không coi là fact check hoặc human review |

Source có license Apache-2.0; nếu tái sử dụng code cần giữ attribution/license tương ứng và kiểm dependency/asset riêng.

## 9. TheDocAI nên kế thừa gì?

### Ưu tiên 1: Source-backed concept catalogue

Tái dùng LearningConcept và nguồn/canonical chunk hiện có, nhưng phân biệt rõ:

- LearningConcept là danh mục chủ đề cho đánh giá người học.
- Compiled knowledge là artifact dẫn xuất để điều hướng/tổng hợp tri thức.
- LearnerMastery/Memory cá nhân không được ghi vào trang wiki dùng chung theo workspace.

Mỗi artifact cần source IDs/version/hash, generator/prompt version, scope, trạng thái, thời điểm và dependency. Chỉ thêm schema riêng khi vòng đời/read contract cần; không tạo một kho Markdown song song không có owner.

### Ưu tiên 2: Hierarchical retrieval có điều kiện

Đưa section/tree/concept vào một nhánh retrieval tùy khả năng nguồn. Dùng để định vị nội dung dài, không ép mọi request qua một chuỗi LLM duyệt cây.

```text
Câu hỏi + policy + selected sources
  -> candidate retrieval hiện tại
  -> khi cần: đọc concept/section tree để định vị
  -> fetch nguồn gốc đúng trang/chunk/asset
  -> rerank + typed Evidence
  -> draft -> Critic -> publish
```

Đo độ bao phủ và latency so baseline trước khi bật mặc định; PageIndex không mặc nhiên tốt hơn vector/FTS/graph.

### Ưu tiên 3: Knowledge health job

Chạy nền để phát hiện nguồn đổi phiên bản, link/citation đứt, trang dẫn xuất stale, khái niệm trùng và các mâu thuẫn tiềm năng. Structural check chạy deterministic; semantic report có nhãn model/phiên bản, gắn với nguồn cụ thể.

Báo cáo là tín hiệu cần xem lại, không tự sửa dữ kiện hoặc thay nguyên nguồn. Xử lý khác biệt ngữ cảnh trước khi gắn nhãn contradiction.

### Ưu tiên 4: Incremental rebuild an toàn

Xây dependency index source-version -> artifact/claim. Khi nguồn xóa/đổi/quyền mất:

1. Loại artifact không còn hợp lệ khỏi retrieval theo scope hiện tại.
2. Queue rebuild từ các nguồn còn được phép.
3. Tạo version staging, kiểm provenance/coverage.
4. Publish atomically và cập nhật cache; giữ bản cũ để audit, không tiếp tục phát hành từ bản stale.

Nếu giữ nội dung dẫn xuất cũ cho lịch sử, không trình bày nó như tri thức hiện hành.

### Ưu tiên 5: Generator contracts và portable export

Có thể học cách dùng manifest/template/validation cho 16 Study types và xuất Markdown/HTML. Nhưng giữ Study Job/outbox/approval và quality gate hiện tại. Skill là phương pháp tạo output, không là bằng chứng học liệu; không cho skill tùy ý thêm tool/network/side effect.

## 10. Kiến trúc mục tiêu kết hợp

```text
Tài liệu/ảnh/bảng/audio và video được phép
  -> ingest/version/canonical chunks/native assets
  -> nhánh indexing đang có: vector + lexical + graph + native
  -> nhánh compile nền tùy chọn:
       summary / section tree / concept / entity
       + source dependencies + validation + version
  -> Evidence Agent:
       discovery -> search/navigation -> đọc nguồn gốc
  -> Coordinator -> Critic -> LearningDecision khi liên quan
  -> atomic finalizer + outbox
  -> Chat / Study / viewer / learner observations
```

Đây là **đề xuất**, không phải code đã được nâng cấp trong lượt khảo sát. Giữ bốn vai trò P3, Auto/manual provider policy, ba Chat modes và atomic Edit.

## 11. Phạm vi và kiểm chứng trước triển khai

| Gói | Độ lớn dự kiến | Điều kiện kiểm |
|---|---|---|
| Catalogue/tree navigation read-only | Vừa | Đúng source/version/scope, không trả artifact sai quyền, giữ fallback |
| Compiler và dependencies có lifecycle | Vừa đến lớn | Duplicate/retry/cancel, nguồn đổi/xóa, publish lỗi, stale cache, crash cleanup |
| Evidence Agent tích hợp compiler | Vừa | Dẫn xuất chỉ định vị; final citations gắn nguồn gốc; câu hỏi chi tiết không bị summary làm mất thông tin |
| Concept -> learner mapping | Vừa đến lớn | Merge/split concept/version có kiểm soát, không suy ra mastery từ số trang hoặc wiki text |
| Health jobs và UI | Vừa | Tách structural/semantic verdict, review, số liệu trạng thái đúng, không giả completeness |

Các test quan trọng: A+B tổng hợp nhưng request chỉ chọn A; B bị xóa/quyền thu hồi; bản nguồn đổi nghĩa; hai tài liệu dùng cùng thuật ngữ khác ngữ cảnh; chi tiết chỉ có trong bảng/ảnh; PDF dài; claim từ summary sai; retry rebuild đồng thời; query khi đang publish.

Đánh giá phải tính cả ingest/compile lẫn query: token/chi phí, thời gian cập nhật, retrieval coverage, factual support/false refusal và độ đúng locator. So với Hybrid RAG và P3 cùng model/corpus/budget; không lấy vài output đẹp chứng minh cải thiện học tập.

## 12. Kết quả chạy và kiểm thử

### Môi trường ban đầu

Host thiếu `agents`, `litellm`, `pageindex`, MarkItDown và các dependency liên quan. Lượt test đầu lỗi collection vì thiếu Agents SDK. Lượt subset tiếp theo có **104 passed, 3 failed**: hai lỗi thiếu dependency và một assertion mode POSIX `0640` không tương thích kết quả permission trên Windows.

Giữ các kết quả này là lỗi môi trường/test ban đầu, không đổi thành lỗi chức năng phục vụ của TheDocAI hoặc khẳng định bảo mật filesystem đã bị khai thác.

### Sau cài môi trường riêng

- `pip install "OpenKB[web,dev]"` trong venv riêng: thành công. `pip check`: **No broken requirements found**. Không dùng hoặc sửa môi trường Python của serving TheDocAI.
- `npm ci --no-audit --no-fund`, sau đó `npm run build`: thành công. Build gồm guard i18n, TypeScript và Vite. Có cảnh báo bundle lớn và dependency Recharts cũ; không phải lỗi build. Không chạy security audit npm trong lượt này.
- Bộ chọn lọc **18 module / 638 test** trong venv, trước khi bật UTF-8: **627 passed, 11 failed**, 82,47 giây. Tám lỗi có dạng đọc file UTF-8 bằng encoding mặc định Windows; ba lỗi còn lại là assertion permission POSIX và thiếu quyền tạo symlink. Kết quả kiểm lại UTF-8 được ghi riêng, không sửa source/test upstream để ép đạt.
- Chạy lại nguyên bộ với `PYTHONUTF8=1`: **635 passed, 3 failed, 4 warnings**, 92,29 giây. Tám lỗi encoding không còn. Ba lỗi còn nguyên: `test_atomic_write_text_preserves_existing_mode`, `test_global_config_patch_writes_api_key_to_global_env_0600` và `test_kbs_listing_survives_dangling_summary_symlink`. Hai ca đầu so bit quyền POSIX `0640`/`0600`, ca cuối gặp WinError 1314 khi dựng symlink. Không chứng minh được bảo vệ secret bằng Windows ACL qua những test này; không xem chmod trên Windows là tương đương chmod Linux.
- Bốn warning gồm PyPDF2/Starlette deprecation và hai coroutine compiler không được await trong lượt test. Chưa phân lập nguyên nhân coroutine warning ngoài test/mocks; không khẳng định toàn repo sạch warning hoặc đã đạt production. Chưa chạy lại trên Linux hay toàn bộ test suite.
- Không cộng các lượt test chồng lặp thành số lượng test độc lập. Lượt structural trên host trước đó có **142 passed** nhưng không thay kết quả của venv.

### Kiểm tra HTTP trên tiến trình thật

**11/11 kiểm tra khớp kỳ vọng**: HTML gốc, metadata/version, danh sách KB trước/sau tạo, init, status, list, lint kho rỗng, graph kho rỗng, KB không tồn tại và câu hỏi rỗng. Hai ca cuối kiểm đúng phản hồi lỗi: HTTP 400 và 422. Lint kho rỗng trả `skipped`, không gọi semantic LLM.

Lượt harness đầu đặt nhầm kỳ vọng KB không tồn tại là 404; source/API thực tế quy định 400. Lượt chạy lại dùng KB tên riêng và kỳ vọng theo contract, không sửa API. Init lặp cùng tên trả 400; harness dùng tên KB mới để có thể chạy lại mà không xóa dữ liệu.

Các kiểm tra này chứng minh server khởi động và một số contract API chạy được; **không phải browser E2E, không kiểm chất lượng model, không kiểm compile/ingest có LLM thật**. Không có key/provider nào được cấu hình cho app thử.

### Bốn phép thử ranh giới bằng fixture

1. Tạo concept tổng hợp A+B với một nhận định giả chỉ từ A; gọi helper gỡ A. Frontmatter chỉ còn B nhưng nhận định vẫn nằm trong body. Xác nhận hành vi helper; chưa phải khai thác lộ dữ liệu người dùng hay kiểm toàn endpoint remove.
2. Gỡ wikilink tới trang không tồn tại vẫn giữ câu chứa nhận định chưa kiểm chứng. Structural lint không thay fact check.
3. Khởi tạo Query Agent xác nhận đúng ba tool `read_file`, `get_page_content`, `get_image`; không chạy model.
4. Tạo PDF chứa text và hình vẽ vector thuần. `extract_pdf_images` trả `{}`; cần render fallback nếu muốn bao phủ trường hợp này.

### Artifact và khả năng chạy lại

Các artifact ở `C:/Users/THINKPAD/AppData/Local/Temp/openkb-review-20261101/`:

- `serve_review.py`: launcher loopback, home/KB riêng và bỏ biến credential liên quan trước import app.
- `probe_http.py`, `http-smoke.json`: harness và kết quả HTTP thật.
- `probe_boundaries.py`, `boundary-probes.json`: fixture, bốn quan sát và SHA-256 các file Python source được kiểm.
- `installed-tests.xml`: JUnit của lượt venv ban đầu.
- `installed-tests-utf8.xml`: JUnit của lượt chạy lại với `PYTHONUTF8=1`.
- `server.stdout.log`, `server.stderr.log`: log server local.

Lệnh test dùng Python trong venv, `-B -m pytest -q -p no:cacheprovider -p pytest_asyncio.plugin`, với `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, home riêng, credential provider bỏ khỏi environment, và `LITELLM_LOCAL_MODEL_COST_MAP=true`. Các module được chọn: agent_tools, mutation, locks, frontmatter, schema, state, chat_session, query, linter, compiler, indexer, images, api, api_documents, stream_disconnect, per_request_overrides, remove, config. JUnit lưu test ID, kết quả và traceback để đối chiếu.

Không commit hoặc chỉnh source behavior của OpenKB/TheDocAI. Source worktree OpenKB không có tracked diff sau cài/build/probe. KB thử và các dependency/bundle sinh local không phải tài liệu hay dữ liệu production của TheDocAI.

## 13. Bản đồ source

Đường dẫn tính từ root OpenKB:

- `openkb/converter.py`, `url_ingest.py`, `images.py`: thu nhận, chuyển đổi và ảnh.
- `openkb/indexer.py`: PageIndex, nguồn theo trang, cloud/local.
- `openkb/agent/compiler.py`: summary/plan/concept/entity và quản lý link.
- `openkb/schema.py`, `frontmatter.py`: hình dạng wiki và metadata.
- `openkb/agent/query.py`, `chat.py`, `chat_session.py`: tool loop, stream và session.
- `openkb/lint.py`, `agent/linter.py`: structural và semantic health.
- `openkb/locks.py`, `mutation.py`, `add_coordinator.py`: locking, staging, journal, rollback.
- `openkb/state.py`: nguồn/hash registry.
- `openkb/agent/skill_runner.py`, `skill/`, `deck/`: generators có tool scope/validation.
- `openkb/api.py`, `api_helpers.py`, `config.py`: REST, bearer token và cấu hình.
- `openkb/visualize.py`: graph từ wikilink, không phải Neo4j fact graph.

## Chốt hướng

Giá trị nên lấy là **biên soạn và dùng lại tri thức có nguồn**, không phải “bỏ vector DB” hay thêm nhiều Agent cho đủ số lượng. Kết hợp lớp catalogue/tree/wiki với canonical evidence và Critic hiện có sẽ phù hợp đề tài hơn thay toàn bộ retrieval của TheDocAI.
