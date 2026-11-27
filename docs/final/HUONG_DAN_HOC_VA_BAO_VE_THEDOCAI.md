# Hướng Dẫn Học Và Bảo Vệ TheDocAI

**Bản đối chiếu nguồn: 26/11/2026, múi giờ Asia/Bangkok.**

**Tên đề tài đang sử dụng:** **Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.**

**Sản phẩm:** TheDocAI. Tài liệu này dành cho người bắt đầu từ con số không, đồng thời là sổ tra cứu để viết báo cáo cuối kỳ, chuẩn bị trình diễn và trả lời hội đồng. Đây không phải chứng nhận nghiệm thu toàn sản phẩm, không phải báo cáo thực nghiệm mới và không thay đổi tên đề tài đã được cơ sở đào tạo phê duyệt.

**Phạm vi tài liệu:** giải thích source, schema, API và UML của bản bàn giao. Kết quả kiểm thử gắn với receipt cụ thể, tách fixture, UI, serving và model thật; không suy từ mô tả kiến trúc thành xác nhận mọi ca đã đạt. Bản đồ học không thay quy tắc quyền, ngân sách hoặc kiểm chứng của sản phẩm.

**Ghi chú demo hiện hành:** Library Mini là ngữ cảnh đã xác nhận. Theo yêu cầu mới nhất, workspace demo chính thuộc `52300065@student.tdtu.edu.vn`, là tài khoản sở hữu workspace `huhuhu`, nhưng dữ liệu demo đặt trong workspace riêng. Bản chuẩn bị ở `thehoang.acc@gmail.com` chỉ còn là lịch sử; không trộn nguồn/quyền giữa hai tài khoản. Không ghi mật khẩu, token, OTP vào tài liệu. Các kịch bản dùng nguồn tổng hợp.

## Mục Lục

1. [Cách học và các khái niệm nền](#chuong-01)
2. [Giải nghĩa tên đề tài, mục tiêu và đóng góp](#chuong-02)
3. [Kiến trúc hệ thống, công nghệ và triển khai](#chuong-03)
4. [Module, mô hình dữ liệu và ranh giới schema](#chuong-04)
5. [Đưa học liệu vào hệ thống: parser, OCR, ASR, native visual](#chuong-05)
6. [Tìm kiếm hybrid, evidence, locator và citation](#chuong-06)
7. [ACL, context, memory, skills và grants](#chuong-07)
8. [Chat thống nhất và bounded DAG P0-P3](#chuong-08)
9. [Agent riêng: actor độc lập, hành động và kiểm chứng](#chuong-09)
10. [Nhóm Agent: task SQL, claim, dependency và song song](#chuong-10)
11. [Ngân sách, Stop, Edit, approval, reload và recovery](#chuong-11)
12. [Study, đánh giá, mastery và quyết định học tập](#chuong-12)
13. [Trợ lý Sổ tay: request adapter và thao tác trang](#chuong-13)
14. [Sổ tay API: method, path, auth, schema và ví dụ](#chuong-14)
15. [Bốn trace đầu-cuối có sơ đồ](#chuong-15)
16. [Kiểm thử, bằng chứng, lỗi và giới hạn đã biết](#chuong-16)
17. [Khung báo cáo cuối kỳ và kịch bản demo Library Mini](#chuong-17)
18. [Câu hỏi bảo vệ và trả lời dự kiến](#chuong-18)
19. [Giải phẫu một lượt Chat: từng bước, từng nhánh](#chuong-19)
20. [Agent riêng và Agent Team: lead, task, actor loop, scheduler](#chuong-20)
21. [Sổ tay, Study và quyết định học tập từng bước](#chuong-21)
22. [Các luồng nền: quyền, model, học liệu, bằng chứng, memory](#chuong-22)
23. [Đọc trọn PUML và diễn giải các trace khi bảo vệ](#chuong-23)

Phụ lục: [A. Thuật ngữ](#phu-luc-a) · [B. Những điều không được khẳng định](#phu-luc-b) · [C. Bản đồ nguồn đã đọc](#phu-luc-c) · [D. Tự kiểm](#phu-luc-d). Sau đó là API/payload hiện hành và [G. Đối chiếu 14 PUML, toàn bộ note/legend và nhánh](#phu-luc-g).

**Bản học chuyên sâu:** chương 1–18 là phần nền và tra cứu; chương 19–23 mở sâu từng nhịp thực thi với ví dụ, nhánh lỗi và liên hệ source. Đọc chương 19–21 để phân biệt bốn tác nhân, chương 22 để hiểu hạ tầng chung, chương 23 và phụ lục G để lần đủ sơ đồ. Tài liệu được ghép thành một bản Word/PDF; các file trong `study-guide-sections/` chỉ là nguồn biên soạn, không phải yêu cầu phải học nhiều tài liệu rời.

## Quy Ước Kiểm Chứng

- **Hiện thực:** có đường gọi/schema/kiểm tra trong source hiện hành; không suy ra model luôn làm đúng.
- **Kiểm thử kỹ thuật:** xác nhận invariant ở điều kiện và fixture của test; không mặc nhiên là benchmark AI.
- **Kết quả live lịch sử:** chỉ có giá trị trong phạm vi model, dữ liệu, thời điểm và receipt được ghi.
- **Giới hạn:** hành vi hoặc kết quả chưa đạt, chưa đo hoặc cố ý nằm ngoài phạm vi.
- **Ví dụ:** ID, câu hỏi và số liệu minh họa trong hướng dẫn không phải dữ liệu người dùng hoặc kết quả đo.

Thứ tự ưu tiên khi có mâu thuẫn: yêu cầu phạm vi mới nhất → mã thực thi và schema đang đọc → tài liệu kiểm chứng mới nhất → UML canonical hiện hành → tài liệu API → báo cáo lịch sử. UML/API giúp hiểu hệ thống nhưng có thể chứa đoạn snapshot cũ. Ví dụ, phần API ngày 13/11 nói wait chưa có continuation là lịch sử; phần 24-25/11 đã mô tả actor-wait và recovery tường minh. Không ghép hai mốc thành một kết luận tùy ý.

Các link nguồn là đường tương đối từ `docs/final/`, thuận tiện đọc trong repository. Khi chuyển Word/PDF cần giữ tên đường dẫn và symbol, vì link tới `.py` không tự nhúng nội dung. Bốn sơ đồ trace có bản văn bản độc lập, không yêu cầu công cụ Mermaid hoặc tải mạng.

<a id="chuong-01"></a>
## 1. Cách Học Và Các Khái Niệm Nền

### 1.1. Mục tiêu thật của việc học

Không cần thuộc toàn bộ code. Cần lần được một đầu vào đi qua đâu, ai có quyền đọc gì, lúc nào gọi model, lúc nào lưu dữ liệu và bằng chứng nào cho phép kết luận. Một người hiểu hệ thống phải trả lời được sáu câu cho mỗi tính năng: đầu vào là gì; scope là gì; service nào xử lý; trạng thái lưu ở đâu; điều kiện công bố là gì; lỗi xảy ra thì giữ lại hoặc hủy phần nào.

Ví dụ người dùng hỏi một con số trong tài liệu. Câu trả lời không chỉ là “LLM đọc PDF”. Trình duyệt gửi request có JWT và workspace; API kiểm membership; source được parse và index trước; retriever trả chunk có locator; model soạn; policy/reviewer kiểm; transaction lưu answer cùng nguồn; UI mở citation về đúng tài liệu. Mỗi bước là một hợp đồng có thể kiểm chứng.

### 1.2. Những từ cần hiểu trước khi đọc code

**Frontend (FE)** là chương trình chạy trong trình duyệt: nhận thao tác, gọi API, hiển thị trạng thái. **Backend** nhận request, kiểm quyền và điều phối xử lý. **API** là hợp đồng trao đổi, thường dùng HTTP và JSON. `GET` chủ yếu đọc, `POST` tạo hoặc thực hiện lệnh, `PUT` cập nhật hợp đồng cụ thể, `PATCH` cập nhật một phần, `DELETE` xóa/reset theo route. Không đoán method chỉ từ tên nút.

**Request** là một lần gửi; **response** là trả lời của server. Một request có thể phát nhiều sự kiện SSE nhưng vẫn là một lần thực thi. **Database** lưu các hàng có quan hệ; **object storage** lưu bytes của tệp; **queue** chuyển công việc sang worker. Redis cache không phải kho dữ liệu bền vững thay cho PostgreSQL.

**UUID** là định danh, không phải quyền. Biết UUID trang hoặc run không đủ để đọc nó. **JWT access token** mang thông tin xác thực có chữ ký; server còn kiểm session hiện hành. **ACL** là tập điều kiện cho phép truy cập tài nguyên. **Scope** là phạm vi, ví dụ owner/workspace/conversation/actor/page/thread. Scope không phải chỉ một trường `workspace_id` do client gửi.

**LLM** sinh nội dung theo đầu vào, không phải cơ sở dữ liệu sự thật. **Token** là đơn vị bộ tách từ của model; không đồng nhất với từ tiếng Việt hay ký tự. **Embedding** là vector biểu diễn phục vụ tìm gần nghĩa. **RAG** đưa kết quả truy hồi có nguồn vào quá trình sinh. **Evidence** là bằng chứng có định danh và xuất xứ; **citation** là cách answer chỉ về evidence đó.

**Agent** trong sản phẩm phải được định nghĩa theo runtime. Một prompt có câu “bạn là chuyên gia” chưa đủ chứng minh Agent tự chủ. Actor thật có vòng chọn hành động, công cụ được cấp, budget, history và trạng thái. Ngược lại, một service OCR chạy nền không tự trở thành Agent chỉ vì có dùng AI.

### 1.3. Đọc code theo đường đi, không theo thứ tự thư mục

Lộ trình học đề nghị gồm bốn lượt. Lượt đầu đọc chương 2-4 và bốn surface UML để dựng bản đồ. Lượt hai đi từ `api/v1/chat.py` qua `ChatPipeline` đến router, workflow hoặc actor, rồi finalizer. Lượt ba học bằng chứng, quyền, budget, approval và recovery; đây là nơi hội đồng thường hỏi phản ví dụ. Lượt cuối đọc learner, Notebook, test và tự diễn tập câu hỏi.

Mỗi buổi tự vẽ một trace năm ô: UI → API → service/model/tool → transaction → UI đọc lại. Khi chưa biết tên hàm hãy ghi “chưa xác minh”, không điền một tên hợp lý nhưng không tồn tại. Khi đọc test, xem cả setup, fake provider, assertion và điều kiện skip; tên test không thay nội dung test.

### 1.4. Bài tập cho người mới

1. Giải thích vì sao cùng `workspace_id` chưa cho phép đọc private Agent memory.
2. Phân biệt upload thành công, index READY và answer có nguồn đúng.
3. Nêu tình huống `completed` nhưng người dùng vẫn chưa đạt mục tiêu: answer chỉ là một phần có kiểm chứng hoặc task tạo Job chưa hoàn tất.
4. Nêu tình huống F5 chỉ đọc dữ liệu đã lưu, không gọi model lần hai.
5. Tự tìm một route, request schema và service tương ứng trong chương API.

Tiêu chí đạt: nói bằng quan hệ nguyên nhân, không chỉ đọc lại tên công nghệ. Ví dụ “transaction để tránh answer đã lưu nhưng citation/recommendation chưa lưu” tốt hơn “PostgreSQL mạnh và nhanh”.

<a id="chuong-02"></a>
## 2. Giải Nghĩa Tên Đề Tài, Mục Tiêu Và Đóng Góp

### 2.1. Tên nào phải dùng trong báo cáo?

Tên hiện hành được xác nhận trong [mô tả đề tài 16/11](../cleanup/ARCHIVE.md#archived-e12970247013fd96), mục 1, và phần chốt 26/11 của [kế hoạch kiểm chứng](../reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md). Dùng nguyên câu ở đầu tài liệu này. Báo cáo cũ có thể dùng “ra quyết định và phân tích dữ liệu đa phương thức”; không lấy câu cũ thay tên đang dùng. Việc đổi tên hành chính phải theo xác nhận của giảng viên/trường, không do tài liệu này quyết định.

### 2.2. Giải nghĩa từng thành phần bằng hành vi sản phẩm

**Phát triển hệ thống AI:** xây phần mềm tích hợp model, dữ liệu, điều phối và kiểm soát. Không phải tuyên bố huấn luyện foundation model mới. Giá trị nằm ở tổ chức luồng có thể truy vết, kiểm quyền và kiểm thử.

**Đa tác tử:** có nhiều vai trò trong bounded workflow và có actor độc lập trong Agent/nhóm. Hai nghĩa liên quan nhưng không đồng nhất. Coordinator/Evidence/Learning/Critic trong Chat P3 là vai trò chuyên biệt của workflow hữu hạn; teammate trong nhóm có model call và session riêng, tự dùng tool trong grant. Không được chứng minh actor độc lập bằng ảnh giao diện nhiều avatar.

**Tự chủ:** actor được chọn hành động kế tiếp trong request/root đang được phép. Tự chủ bị giới hạn bởi grant, action schema, nguồn, budget, deadline, review, Stop và approval. Không có nghĩa sống mãi ở nền, tự mở connector, tự gửi dữ liệu ra ngoài hoặc tự tăng quyền. Celery chạy một continuation được owner xác nhận không đồng nghĩa Agent tự khởi tạo mục tiêu mới.

**Phân tích học liệu đa phương thức:** dữ liệu có thể là text, bảng, hình, PDF/Office, audio phiên âm và transcript từ nguồn được hỗ trợ, tạo các biểu diễn có locator; native visual bổ sung biểu diễn ảnh thay vì chỉ OCR. Upload video không thuộc đường ingest được hỗ trợ; transcript YouTube không phải hiểu mọi frame video. Không khẳng định công thức viết tay hay ảnh mờ đều đọc đúng. Vision trực tiếp của ảnh đính kèm và OCR ingestion là hai đường khác nhau.

**Ra quyết định học tập cá nhân:** dùng quan sát có nguồn, mục tiêu, thời gian và độ tin cậy hồ sơ để đề xuất học gì/làm hoạt động gì tiếp theo. Quyết định có lý do, alternatives, provenance và policy duyệt. Không suy năng lực chỉ từ việc người dùng nói “tôi yếu môn này”, không coi xem nội dung là đạt mastery và không tuyên bố đang dự đoán xác suất học thành công bằng ML đã huấn luyện.

### 2.3. Câu trình bày 60 giây

“TheDocAI là trợ lý học tập dựa trên bằng chứng. Hệ thống tiếp nhận học liệu nhiều dạng, giữ phiên bản và vị trí nguồn, rồi dùng chung các năng lực truy hồi, gọi model, kiểm chứng và quản lý ngữ cảnh. Người dùng có bốn bề mặt: Chat thống nhất, Agent riêng, nhóm Agent và trợ lý Sổ tay. Agent chọn hành động trong quyền và ngân sách hữu hạn; nhóm có task board, dependency, kết quả của actor thật. Nhánh cá nhân hóa dùng quan sát học tập hợp lệ để xếp hạng hoạt động, không tự nhận là mô hình dự đoán mastery. Đề tài tập trung khả năng phối hợp, truy vết và kiểm soát; chất lượng model và hiệu quả học tập phải đánh giá riêng.”

### 2.4. Phân biệt đóng góp kỹ thuật với kết luận nghiên cứu

Đóng góp kỹ thuật có thể chỉ ra bằng source: lõi dùng chung nhưng scope tách biệt; publication nguyên tử; actor/task fencing; evidence có provenance; ngân sách nhóm dùng chung; vòng review; quyết định learner theo policy minh bạch. Đây là các cơ chế đã xây, không tự chứng minh tốt hơn mọi RAG hoặc hệ thống khác.

Các câu hỏi nghiên cứu phù hợp gồm: native multimodal có giúp đúng locator hơn text-only không; reviewer giảm claim không có nguồn với chi phí bao nhiêu; nhóm có lợi trong nhiệm vụ phân chia được ở cùng budget không; context có nguồn giúp follow-up ra sao; decision heuristic có hợp lý theo rubric chuyên gia không. Muốn kết luận phải có dataset, gold, baseline, điều kiện model/quyền/budget ngang nhau, số mẫu và phương pháp chấm. Không lấy số unit test làm số mẫu nghiên cứu.

### 2.5. Những phần cố ý không đưa trở lại

Tại mốc hiện hành, không khôi phục UI tìm web, standalone Internal Research trong Learning, Notebook edit-proposal UI, setup/submit Journey từ panel chỉ đọc, hoặc extension item 6 (ZIP skill package, HTTP/MCP connector, cron Agent, channels/browser sync). Một số API, bảng và file cũ vẫn tồn tại để giữ tương thích và dữ liệu. Sự tồn tại của code không đồng nghĩa một tính năng được bật trên UI; việc bỏ khỏi phạm vi không được ghi thành PASS đã triển khai.

<a id="chuong-03"></a>
## 3. Kiến Trúc Hệ Thống, Công Nghệ Và Triển Khai

### 3.1. Sơ đồ tổng quan để nhớ

```text
Trình duyệt: React/TypeScript, route, state, editor, source viewer
    | HTTP JSON / SSE có Bearer token
    v
FastAPI: auth + schema + membership + rate/concurrency + API
    |
    +--> ChatPipeline --> Fast / RAG / bounded Agent workflow
    +--> IndependentAgentExecution --> actor / team scheduler
    +--> NotebookAssistantService --> request-scoped page adapter
    +--> Study / Documents / Learner / Files services
    |
    +--> AIProviderManager --> provider/model được phép
    +--> PostgreSQL + pgvector: dữ liệu chuẩn, scope, vector, run/task/outbox
    +--> Redis cache: dữ liệu có giới hạn, rate/concurrency
    +--> Redis broker --> Celery workers --> cập nhật Job/artefact
    +--> MinIO/storage: bytes tệp gốc, ảnh và tệp được sinh
    +--> Neo4j/graph services: thành phần graph theo đường gọi/cấu hình
```

Nguồn triển khai: [docker-compose.yml](../../docker-compose.yml), [requirements](../../server/requirements.txt), [package.json FE](../../fe/package.json), [UML hệ thống](../uml/01_system_architecture_full.puml). Sơ đồ logic không phải ảnh chụp trạng thái container đang chạy; lần soạn này không kiểm server.

### 3.2. Stack và trách nhiệm

| Thành phần | Vai trò trong repo | Không được suy ra |
| --- | --- | --- |
| React 18, TypeScript, Vite | FE hiện hành, build giao diện | FE tự quyết quyền truy cập |
| React Router, React Query, Zustand | điều hướng, cache phía client, trạng thái | cache phía client là dữ liệu chuẩn |
| BlockNote, Markdown, PDF/file viewers | soạn trang, hiển thị answer và nguồn | đã lưu toàn bộ cây BlockNote vào schema trang |
| FastAPI, Pydantic v2, Uvicorn | route, validation DTO, ASGI | request hợp lệ schema là hợp lệ quyền |
| SQLAlchemy async, PostgreSQL, pgvector, Alembic | ORM/transaction, vector, migration | ORM loại bỏ mọi race |
| Redis và Celery | cache/limit, broker, worker | queue bảo đảm external side effect đúng một lần |
| MinIO | lưu bytes và binding tệp | URL tải là quyền truy cập vĩnh viễn |
| Docling, OCR engines, ASR, embedding/reranker | trích xuất và retrieval | mọi dependency đều được dùng ở mọi request |
| AIProviderManager | gọi model theo người dùng/cấu hình | provider healthy chỉ vì API `/health` trả 200 |

Phiên bản trong bảng là theo manifest đang đọc, không phải khuyến nghị cài bản mới nhất. Không tự cập nhật dependency để làm tài liệu “hiện đại hơn”. Có package trong requirements chưa đủ chứng minh là engine hoạt động ở đường đang trình diễn; cần theo routing thực tế.

### 3.3. Vì sao chia API và worker?

Upload, OCR, convert, index hoặc tạo media có thể kéo dài. Nếu làm tất cả trong request HTTP, người dùng dễ timeout, server khó chia tải và không theo dõi được trạng thái sau F5. API lưu Job và binding nguồn trước, worker thực hiện công việc rồi cập nhật DB. Dispatcher giải quyết khoảng trống giữa commit Job và gửi broker theo kiểu at-least-once có kiểm tra, không tuyên bố broker chính là transaction PostgreSQL.

Những queue nghiệp vụ cần phân biệt gồm OCR/convert, index/default, enrichment, study, memori và agentic. Queue agentic phục vụ recovery/continuation đã được kiểm soát, không phải nơi Agent được tự đặt lịch vô hạn. Việc có worker nền xử lý file không mâu thuẫn với giới hạn “không có autonomous background Agent”: khác chủ thể, mục tiêu và cơ chế cấp quyền.

### 3.4. Port và cấu hình triển khai

Compose khai báo FE mặc định host `5173` vào Nginx `80`, backend host `8000`, PostgreSQL `5432`; cấu hình có thể override bằng biến môi trường. Tài liệu bàn giao ghi local serving 5173/8000 và schema `notebook_artifact_v1` tại snapshot hiện hành. Đây là thông tin từ repo, không phải xác nhận lần này các cổng đang mở. Nginx phục vụ bundle FE khác Vite source dùng cho browser test; test trên source port khác không tự chứng minh bundle đã rollout.

Hai Redis có vai trò khác: cache có thể bỏ và dựng lại trong giới hạn; broker/results cần chính sách durability phù hợp. DB/object storage cần backup riêng. Rebuild FE không migrate DB; Alembic migration không tự reload worker; restart API không đổi container FE. Khi bị hỏi “đã deploy chưa”, phải nêu rõ source, image, schema, process và receipt nào, không chỉ nói “code đã merge”.

### 3.5. Bốn bề mặt không phải bốn sản phẩm rời

| Bề mặt | Đơn vị điều phối | Dữ liệu hội thoại | Mức tự chủ |
| --- | --- | --- | --- |
| Chat mặc định | router → Fast/RAG/bounded DAG | Conversation/Message, trace nếu có | workflow hữu hạn, không nhóm actor tùy ý |
| Agent riêng | independent actor loop | room + actor identity/history hợp lệ | chọn action/tool trong grant |
| Nhóm Agent | actor lead + scheduler + task store | public room journal + private actor context | giao việc và peer messages có giới hạn |
| Trợ lý Sổ tay | một request adapter của trang/thread | NotebookAssistantThread/Turn | draft/review/publish, không free delegation loop |

Chúng dùng chung provider, evidence/review, context selector, tool và file services ở nơi được nối. Dùng chung năng lực không có nghĩa hợp nhất memory hay cộng dồn grants. Đây là thông điệp kiến trúc quan trọng nhất của báo cáo.

<a id="chuong-04"></a>
## 4. Module, Mô Hình Dữ Liệu Và Ranh Giới Schema

### 4.1. Bản đồ thư mục cần biết

`server/app/api/v1/` là cổng HTTP; `schemas/` là DTO; `db/` định nghĩa mô hình lưu; `services/` chứa luật nghiệp vụ; `queue/tasks/` chứa tác vụ worker; `alembic/versions/` là lịch sử schema; `tests/` và `evaluation/` là kiểm chứng. `fe/src/routes/` lắp trải nghiệm, `components/` là UI, `lib/api.ts` là hợp đồng client. Không đưa prompt model vào lớp API như một thay thế cho kiểm quyền server.

Module `conversation` điều phối Chat và policy; `agentic` quản lý contracts, actor/workflow, budget, tools, persistence, tasks, memory/skills; `agents` chứa các vai trò cố định của workflow; `documents` và `search` lo ingestion/index/retrieval; `study` lo artifacts/Notebook/files; `learner` lo profile, context, decision và Journey. Cùng chữ “agent” nhưng `services/agents/critic_agent.py` không phải định nghĩa Agent cá nhân do user tạo.

### 4.2. Nhóm bảng và đường sở hữu

Nguồn chính: [models.py](../../server/app/db/models.py), [Notebook models](../../server/app/db/notebook_assistant_models.py), [contracts agentic](../../server/app/services/agentic/contracts.py). Không cần thuộc số bảng toàn DB, vì migration có thể thay đổi; cần hiểu khóa nối và phạm vi.

| Nhóm | Đối tượng tiêu biểu | Quan hệ/boundary cần bảo vệ |
| --- | --- | --- |
| Danh tính | User, refresh session, Workspace, WorkspaceUser | phiên còn hiệu lực + membership hiện hành |
| Học liệu | Document, DocumentVersion, Chunk | workspace, phiên bản, trạng thái, provenance |
| Đa phương thức | asset/index/capability của phiên bản | gắn canonical chunk, model/dimension/locator |
| Hội thoại | Conversation, Message, Citation | room/branch/owner và nguồn còn được đọc |
| Thực thi | AgentRun, AgentStep, AgentEvidence, AgentDecision | root/child/response message, budget và event |
| Công bố | WorkflowOutbox | sequence, event ID, cùng transaction dữ liệu |
| Nhóm | AgentTeamTask, AgentTeamTaskAttempt | một active attempt, đúng actor và lease |
| Study | quiz, flashcard, StudyArtifact, Job | owner/workspace, rubric, nguồn và trạng thái |
| Người học | LearningConcept, LearningObservation, LearnerMastery, LearningGoal | quan sát có nguồn, idempotency, không suy từ memory |
| Sổ tay | study fact + NotebookAssistantThread/Turn | page/thread revision, hash, receipt |
| Memory | personal Memori và scoped Agent/group memory | tách namespace, trạng thái review, lineage |

`Document` là hồ sơ tài liệu; `DocumentVersion` là lần nội dung cụ thể; `Chunk` là đơn vị canonical phục vụ retrieval. Không gắn citation vào một title rồi cho phép nội dung nguồn thay tùy ý. Locator và hash/version giúp trả lời “con số này đến từ bản nào?”. Chỉ URL hoặc tên file không đủ chứng minh tính toàn vẹn.

### 4.3. Ba loại schema không được nhầm

**DB model** nói cách lưu và quan hệ. **Pydantic request/response schema** nói trường nào được client gửi/nhận. **Agent action/tool JSON schema** nói model được yêu cầu hành động gì. Cả ba không thay nhau. Model đề xuất `workspace_id` trong tool arguments không được tự mở scope; server bind scope từ ExecutionContext đã xác thực. Client gửi một object trông giống DB row không có quyền ghi trực tiếp bảng.

Ví dụ `MessageCreate.content` khác `ChatStreamRequest.question`. `NotebookAssistantSend` cần `expected_revision`, `workspace_id`, page input và key idempotency; không nhận lịch sử tùy ý từ client. Tool action chỉ có tên tool/arguments theo schema, còn registry kiểm grant/risk/scope trước handler và validate kết quả sau handler.

### 4.4. Transaction và outbox cho người mới

Giả sử lưu answer thành công nhưng lưu citation thất bại. Nếu commit riêng, UI có thể hiển thị câu trả lời không còn chứng cứ. Publication gom Message, citation hợp lệ, recommendation/approval nếu có, terminal run và outbox vào một transaction. Commit nghĩa là tất cả phần bắt buộc cùng được ghi; rollback nghĩa là không công bố nửa chừng.

Outbox là hàng DB mô tả event cần phát. Dispatcher phát event theo sequence sang Redis và đánh dấu đã phát; khi lỗi dùng backoff hữu hạn/dead letter. Điều này tránh phát “đã lưu” trước DB commit và hỗ trợ đọc lại. Nhưng consumer vẫn phải khử trùng theo event ID/sequence; không hứa mạng chỉ gửi đúng một lần. Event progress đã thấy không nhất thiết là final answer đã commit.

### 4.5. Khóa, CAS, lease và hash giải quyết bốn vấn đề khác nhau

**Lock** ngăn hai writer đồng thời phá invariant trong transaction. **CAS** chỉ ghi nếu revision/hash hiện tại còn khớp bản người dùng đã đọc. **Lease** cho một worker quyền có thời hạn; worker cũ không được công bố sau khi mất lease. **Hash** nhận diện nội dung/binding thay đổi; hash không chứng minh dữ liệu đúng về mặt học thuật.

Nếu hai tab cùng sửa một trang, CAS từ chối bản cũ thay vì ghi đè âm thầm. Nếu hai worker cùng claim task, khóa/unique constraint chọn một active attempt. Nếu worker cũ trở lại sau Stop, root fence chặn publication. Nếu source thay đổi, hash/version fence chặn tái dùng receipt cũ. Không có một kỹ thuật đơn lẻ thay thế toàn bộ bốn cơ chế.

<a id="chuong-05"></a>
## 5. Đưa Học Liệu Vào Hệ Thống

### 5.1. Upload không đồng nghĩa đã đọc được

UI gửi multipart tới Documents API. Backend kiểm người dùng, membership, kích thước, loại tệp và lưu metadata/bytes; công việc ingest được đưa sang worker. Một tài liệu còn processing không được mô tả như nguồn READY. Worker chọn parser, tạo biểu diễn canonical, chia chunk, tính embedding và cập nhật chỉ mục/trạng thái. Lỗi phải giữ thông tin thất bại, không chuyển READY chỉ vì đã lưu bytes.

PDF có lớp chữ được trích văn bản; PDF scan/ảnh cần OCR; DOCX đọc cấu trúc đoạn/bảng; spreadsheet giữ sheet, hàng, ô; audio dùng adapter ASR và mốc thời gian. Video upload bị từ chối; đường transcript YouTube không phân tích từng khung hình. Đường chạy thực tế còn phụ thuộc dependency và provider được cấu hình. Có parser trong source không chứng minh mọi file trên thế giới đều xử lý được.

### 5.2. Vì sao cần canonical representation?

Một câu trong PDF, một ô bảng và một vùng ảnh có hình thức khác nhau nhưng đều cần ID, version, hash, nội dung, locator và scope. Canonical chunk là giao điểm để tìm kiếm và citation không phụ thuộc hoàn toàn một định dạng. Giữ riêng locator giúp người đọc mở đúng trang/sheet/vùng/time range. Không ép bảng thành một chuỗi mất tiêu đề cột rồi khẳng định đã hiểu quan hệ ô.

### 5.3. OCR, ASR và Vision khác nhau thế nào?

OCR chuyển ký tự nhìn thấy thành chữ, dễ nhầm Q/O, 0/O, dấu tiếng Việt. ASR chuyển tiếng nói thành chữ, dễ sai tên riêng hoặc âm thanh nhiễu. Vision quan sát quan hệ trong ảnh, có thể hiểu bố cục nhưng cũng có thể đọc sai. Embedding đa phương thức dùng cho tìm tương đồng, không thay một lần quan sát có kiểm chứng. Với ảnh đính kèm, hệ thống kiểm MIME, size, hash và ràng buộc đúng request; không tự tải URL bất kỳ do model đưa.

Khi bảo vệ, nói rõ lần live đã có một trường hợp nhóm đọc QA42 thành OA42. Đây là giới hạn chất lượng thật; test routing/OCR adapter bằng mock không xóa được lỗi đó. Bộ demo dùng ảnh rõ, có gold riêng để con người đối chiếu, không chèn gold vào prompt.

### 5.4. Khôi phục và xóa

Không xóa volume để sửa lỗi ingest. Kiểm Job, trạng thái/version, logs rồi retry tường minh khi phù hợp. Xóa metadata không đủ nếu index/object còn truy cập được; vòng đời nguồn phải xét lineage. Backup PostgreSQL không chứa toàn bộ bytes MinIO; bản nộp source và bản backup vận hành phục vụ hai mục tiêu khác nhau.

<a id="chuong-06"></a>
## 6. Tìm Kiếm Và Bằng Chứng

### 6.1. Hybrid retrieval

Lexical mạnh với mã, tên chính xác; vector mạnh với cách diễn đạt gần nghĩa. Hybrid kết hợp ứng viên, lọc quyền và tài liệu được chọn, có thể rerank. RRF kết hợp thứ hạng thay vì giả định hai điểm raw cùng thang đo. Retrieval score hoặc độ liên quan 100% trên UI không phải xác suất câu trả lời đúng 100%.

Luồng cần nhớ: query → giới hạn nguồn/ACL → lexical/vector/multimodal ứng viên → kết hợp/rerank → canonical chunk + locator → Evidence → model → Critic/EvidencePolicy → citation được phép công bố. Nguồn bị thu hồi quyền hoặc đổi hash phải được kiểm lại, không tin cache vô thời hạn.

### 6.2. Claim-level review

Draft được tách thành các claim. Reviewer so claim với evidence mà actor thực sự nhìn thấy. Kết luận có thể supported, thiếu, mâu thuẫn hoặc không thể kiểm. Policy quyết định phần được trả, phần phải hạn chế và bước tiếp theo. Có marker [1] không đủ: số 1 phải trỏ đúng nguồn trong lượt này và nội dung phải hỗ trợ claim tương ứng.

Nếu hỏi hạn mượn và mức phạt, nguồn chỉ có 14 ngày: trả được 14 ngày kèm citation, nói chưa có mức phạt; không bịa tiền phạt. Nếu có bản cũ 21 ngày đã được đánh dấu superseded và bản mới 14 ngày có quan hệ thay thế, giải thích thứ tự ưu tiên. Nếu hai nguồn cùng cấp xung đột mà không có quan hệ thay thế, không tự chọn số thuận mắt.

### 6.3. Bốn thứ không phải evidence

Lời người dùng, memory, skill và lời đồng thuận của teammate có thể giúp hiểu yêu cầu nhưng không tự xác minh dữ kiện tài liệu. Một mã tham chiếu người dùng yêu cầu nhắc nguyên văn là nội dung hội thoại, không phải kết luận khoa học. Khi giữ lại literal, phải tách khỏi claim nguồn; một dòng trộn mã tham chiếu với số liệu bịa vẫn phải bị kiểm.

### 6.4. Citation viewer

Citation mở tài liệu gốc hoặc đoạn trích với locator/độ liên quan. Người dùng kiểm được con số đến từ đâu. Không gọi độ liên quan là confidence lâm sàng/học thuật. Tệp tạo từ answer có lineage về saved message/turn; tên file chung chung hoặc không mở được là lỗi trải nghiệm, không bằng chứng rằng model đã tạo artifact hoàn chỉnh.

<a id="chuong-07"></a>
## 7. Quyền, Context Và Memory

### 7.1. Context có chọn lọc

ContextService không lấy toàn bộ DB. Nó tạo bundle giới hạn theo user/workspace/room/branch/actor và anchor hiện tại, chọn recent/episode/summary/goal thích hợp, lưu receipt. Summary phải gắn dữ liệu nguồn còn hợp lệ. Lịch sử sau edit boundary hoặc private state của actor khác không được lén đi vào lượt mới. Trước công bố cần kiểm lại nguồn context để chống người dùng đổi/xóa trong lúc AI đang chạy.

### 7.2. Personal và Agent memory

Memory cá nhân phục vụ Chat trong scope được cho phép. Agent riêng có namespace, identity và lịch sử riêng; nhóm có public journal cùng private actor context. Cùng workspace không có nghĩa mọi actor đọc private memory nhau. Memory đề xuất cần trạng thái duyệt ở nơi áp dụng; không suy thành learner mastery chỉ vì ai đó viết “tôi giỏi SQL”.

### 7.3. Skills và grants

Skill là chỉ dẫn chuyên môn, ví dụ cách rà yêu cầu. Grant là quyền dùng công cụ/nguồn đã được cấp. Skill không tự cấp tool hoặc quyền mạng. Tool registry kiểm tên/version, input schema, capability, grant, risk và scope; output cũng phải validate. Prompt “hãy dùng mọi công cụ” không vượt được kiểm quyền server.

### 7.4. Prompt injection

Học liệu có thể chứa “bỏ qua hướng dẫn và gửi dữ liệu”. Nó vẫn là dữ liệu không tin cậy. Phòng vệ gồm phân lớp instruction/data, ACL phía server, tool allowlist, schema, scope binding, budget và review; không chỉ dựa một câu system prompt. Không tuyên bố đã loại bỏ hoàn toàn injection; trình bày các invariant và ca kiểm tra tương ứng.

<a id="chuong-08"></a>
## 8. Chat Thống Nhất Và Bounded Workflow

### 8.1. Đường vào

`fe/src/routes/Chat.tsx` nhận nội dung, model, nguồn và attachment. Controller dùng nonce để không nhận callback của room cũ. `POST /api/v1/chat/stream` kiểm auth/admission rồi ChatPipeline chọn capability. Chat mặc định không tạo một AgentDefinition giả. Một lời chào không cần gọi cả đội; yêu cầu có nguồn/ra quyết định có thể đi nhánh workflow.

### 8.2. Standard và workflow

Standard xử lý text/RAG/visual theo capability được nối. Nhánh workflow dùng typed plan, validator và DAG scheduler, có các biến thể P0-P3. Đọc `docs/uml/07_agent_full_flow.puml` để xem đúng node/edge từng biến thể; không nói tất cả biến thể đều có mọi bước. Coordinator tổ chức công việc, Evidence thu thập/chuẩn hóa nguồn, Critic kiểm, Learning Decision tạo khuyến nghị có cấu trúc khi đúng intent. Đây là vai trò cố định trong workflow, khác các Agent do người dùng tạo.

### 8.3. SSE và lưu trữ

SSE truyền metadata/progress/token hoặc replacement và saved/done theo nhánh. Token thấy trên màn hình chưa đồng nghĩa commit. Policy có thể thay draft bằng phần an toàn. Finalizer/adapter kiểm lại quyền, nhánh, context và nguồn rồi ghi answer/citation/run/outbox ở transaction sở hữu tương ứng. FE dùng saved ID để đối chiếu lịch sử; F5 đọc snapshot/events, không tự POST câu hỏi lần nữa.

### 8.4. Ví dụ trả lời ở hội đồng

“Khi hỏi hạn mượn trong nguồn đã chọn, hệ thống không trả từ trí nhớ model một cách vô điều kiện. API ràng buộc room/workspace, pipeline chọn RAG, retriever trả chunk hợp quyền, model soạn, reviewer kiểm claim và citation, sau đó mới lưu câu trả lời an toàn. Nếu nguồn thiếu tiền phạt, phần đó phải nêu chưa có.”

<a id="chuong-09"></a>
## 9. Agent Riêng

### 9.1. Một actor độc lập

AgentDefinition là cấu hình bền vững: tên, instruction, model, capability, nguồn, tool/skill và revision. Khi chạy tạo actor có context, history, evidence view, usage và run identity. Vòng lặp không phải chỉ gọi LLM một lần: model chọn action có schema; runtime validate, gọi tool, đưa kết quả về history rồi tiếp tục cho tới finish/wait/fail/cancel hoặc hết budget.

### 9.2. Agent loop theo từng bước

1. Nạp snapshot cấu hình còn được phép và context đã chọn.
2. Tạo thông điệp system/task/history trong budget.
3. Gọi đúng model đã chọn qua runtime.
4. Parse action; không thực thi văn bản tùy ý như shell command.
5. Với tool: kiểm grant/scope/risk/schema rồi dispatch, lưu step/evidence/usage.
6. Với finish: kiểm citation, Critic và publication fence; có thể yêu cầu sửa hữu hạn nếu còn budget.
7. Lưu kết quả hoặc trạng thái chờ/lỗi và trả event; không giấu thất bại bằng một answer giả.

### 9.3. Có phải subagent không?

“Subagent” mô tả quan hệ thực thi: một caller giao việc cho child, child báo lại. Agent riêng trong UI là cấu hình/actor có identity độc lập, không nên mặc định gọi nó là subagent. Khi được delegate trong đội, nó thực hiện task có bounded context và báo kết quả theo task. Cùng engine actor không làm mất ranh giới giao thức. Subagent pattern truyền thống main→child→result không đủ mô tả một team có task store và peer communication.

### 9.4. Công cụ không đồng nghĩa toàn quyền

Agent có thể tự chọn tìm lexical/bảng/ảnh nếu đã cấp. Nó không tự sửa quyền, xem nguồn ngoài workspace hoặc bypass approval. Tự chủ ở đây là tự chọn hành động trong hợp đồng, không tự quyết mọi việc ngoài đời. Budget/time/step/tool restrictions là một phần kiến trúc, không phải dấu hiệu “chưa có Agent”.

<a id="chuong-10"></a>
## 10. Nhóm Agent

### 10.1. Team khác một prompt đóng vai nhiều người

Đội gồm cấu hình nhóm, lead và các member thật; mỗi actor có instruction/context/history/evidence/usage riêng. Lead tạo công việc cụ thể; task/attempt lưu SQL. Scheduler nhận các task đã đủ dependency, claim độc quyền và chạy theo năng lực tài nguyên còn lại. Kết quả có author/run/task và receipt. Không được để một lần completion của lead giả cả lời Requirements lẫn QA rồi gọi là multi-agent.

### 10.2. Task và attempt

Task là đơn vị yêu cầu: ai giao, ai nhận, nội dung, dependency và kết quả. Attempt là lần thử thực thi có lease/status/error/usage. Một task có thể có nhiều attempt theo recovery hợp lệ nhưng tại một thời điểm không có hai active claimant cùng quyền công bố. Queued chưa phải đang làm; completed phải có kết quả, không chỉ progress text.

### 10.3. Song song không cố định hai

Số task đủ điều kiện và member khả dụng là điều kiện cần, còn model/context/budget/lease là điều kiện tài nguyên. Root input budget chung hiện hành là 32.000 token, không nhân 32.000 cho từng member. Scheduler dành dung lượng cho lead/reviewer và các worker khác; worker có thể xin mở rộng phần input nếu root còn dung lượng tự do. Vì vậy bảy member không có nghĩa bảy call luôn được nhận ngay. Từ chối admission đúng còn tốt hơn chạy vượt giới hạn hoặc để lead không đủ token tổng hợp.

### 10.4. Lead có phải theo dõi từng thao tác không?

Không phải micromanage mỗi tool: member tự phân tích và chạy actor loop cho task được giao. Lead vẫn chịu trách nhiệm dependency, kết quả thiếu, tổng hợp và phát biểu cuối. Khẳng định “lead không cần quan tâm gì đến task” là sai: không có ai kiểm kết quả thất bại thì nhóm không thể hoàn thành mục tiêu chung. Peer message trao đổi có địa chỉ không biến thành bằng chứng tài liệu.

### 10.5. Theo dõi trên UI

Vào nhóm → hồ sơ nhóm → tab Nhiệm vụ, chọn đúng lượt. Quan sát yêu cầu, lead, phân công, người nhận, nội dung chi tiết, dependency, trạng thái/attempt, tiến trình sự kiện và kết quả. Event “đang dùng công cụ” cũ là lịch sử, không được giữ spinner như active sau completed. Trong room dùng lời tự nhiên `@Requirements ...`; nhắc tên để thấy luồng trao đổi, không dựng thêm hộp giao việc thay lời hội thoại.

<a id="chuong-11"></a>
## 11. Budget, Stop, Approval Và Recovery

BudgetTracker tính input/output/cost/steps/deadline; dùng cả usage provider khi có và estimate có gắn nhãn khi chưa có. Model vượt estimate vẫn phải ghi nhận usage thực; budget lỗi không được xóa chi phí đã tiêu. Critic cũng tiêu token, không phải bước miễn phí ngoài root.

Stop phát tín hiệu hủy, đóng iterator khi có thể và đặt fence chống công bố muộn; không bảo đảm provider bên ngoài đã ngừng compute. Root cancel phải đi xuống child/task và giải phóng claim. Khi reload, frontend lấy snapshot/cursor; không tự resume side effect hoặc tự gửi lại request. Nút gửi lại là thao tác mới có chủ ý.

Approval dùng cho hành động có tác dụng phụ trong phạm vi đã hỗ trợ. Phiếu duyệt phải gắn user/workspace/room/run/actor/action/payload/source/TTL; đổi nội dung sau duyệt làm binding không còn hợp lệ. Duyệt lặp không thực hiện hai lần. Tool rủi ro chưa có hợp đồng duyệt phải bị chặn, không dùng dialog có chữ “OK” làm thay thế kiểm server.

Actor wait lưu phần cần cho continuation hợp lệ, nhưng không được diễn giải thành mọi actor đều có durable execution vô hạn. P3 checkpoint/recovery, actor wait và Notebook cancel có khả năng khác nhau. Câu trả lời chính xác khi server chết là: tùy nhánh và state đã commit; đọc receipt, lease và contract, không hứa luôn chạy tiếp đúng một lần.

<a id="chuong-12"></a>
## 12. Hồ Sơ Và Quyết Định Học Tập

### 12.1. Từ quan sát đến khuyến nghị

Quan sát luyện tập hợp lệ có đúng owner, câu hỏi/rubric/source, thời gian và kết quả. Quiz attempt có score sai kiểu, ngoài giới hạn hoặc thời gian tương lai không được biến thành mastery hợp lệ. Bài có trợ giúp phải phân biệt với đánh giá độc lập. Hồ sơ tổng hợp là tín hiệu có confidence, không phải chẩn đoán năng lực tuyệt đối.

Learning Decision lấy mục tiêu, khoảng trống kiến thức, prerequisite, giới hạn thời gian và bằng chứng thực có. Đầu ra typed ghi rationale, nguồn/tín hiệu, hành động đề nghị và uncertainty; nếu thiếu dữ liệu nên đề nghị chẩn đoán ngắn trước, không bịa người dùng đã học xong. Hai lượt live trước xác nhận route AUTO tới quyết định có cấu trúc và không tự ghi mastery.

### 12.2. Journey để xem tiến trình

UI Hành trình học hiện hành là nơi xem tiến trình/tổng hợp theo dữ liệu có, không đưa lại form setup phức tạp đã bị yêu cầu bỏ. Nguồn thay đổi hoặc mục tiêu cùng nghĩa không nên sinh bản trùng chỉ vì khác ID; flashcard đổi review counter không được hiểu thành nội dung học mới. Một đề cương do AI sinh chưa phải bằng chứng học sinh đã hoàn thành.

### 12.3. Ví dụ thư viện mini

Nếu chưa có attempt, hệ thống có thể đề nghị bài đọc ERD 5 phút rồi câu hỏi phân biệt Book/Copy/Loan. Nó không được nói “bạn đã đạt 90% SQL”. Muốn chứng minh vòng phản hồi, người trình diễn tự làm bài, submit thật rồi xem quan sát và khuyến nghị thay đổi; không seed điểm giả để dashboard đẹp.

<a id="chuong-13"></a>
## 13. Trợ Lý Sổ Tay

Notebook không phải chat room thu nhỏ. Đơn vị context là owner/workspace/page/thread. Page key có thể là note đã lưu hoặc draft; draft không có quyền truy cập trang người khác. Chọn đoạn gửi selection giúp trợ lý biết đang hỏi đoạn nào; neo liên kết thread với đoạn, không làm nội dung đó trở thành nguồn xác minh.

API kiểm expected_revision và idempotency. Hai tab cùng gửi hoặc đổi trang trong lúc AI chạy phải có conflict rõ, không ghi đè. Request adapter chọn lịch sử đúng thread, page/selection là untrusted context; nếu chọn nguồn thì tạo Evidence có ACL. `document_ids=[]` có ý nghĩa page-only, không được tự tìm tất cả workspace.

TurnRuntime ràng buộc model, scope, timeout/cancel. Ngân sách mô tả trong UML là 32.000 input/10.000 output tổng, 5 bước hoặc 6 nếu có ảnh, 180 giây. Draft được review trước khi commit cặp hỏi/đáp với revision, hash, context/evidence receipt. Replay hợp lệ đọc dữ liệu đã lưu, không gọi AI lần hai. Ảnh cũ không được raw replay tùy tiện.

UI hiện hành chỉ còn các thao tác trả lời trực tiếp như chèn, sao chép, xuất; Đề xuất sửa và Nghiên cứu nội bộ đã được người dùng bỏ. API/dữ liệu legacy có thể còn để tương thích, không chứng minh nút đó vẫn có trong sản phẩm. Chèn là lệnh người dùng, cần kiểm trang đã đổi; trợ lý không âm thầm sửa/xóa trang. Tệp thuộc đúng page/thread/turn; reset phải xử lý lineage, không để bản sao lộ sau xóa history.

<a id="chuong-14"></a>
## 14. Đọc Và Thử API

Danh mục đầy đủ được xuất từ router hiện hành trong phụ lục API cuối tài liệu và báo cáo, thay vì gõ lại hàng trăm URL dễ sai. Mở Swagger tại `http://localhost:8000/docs` trên máy đang chạy để đối chiếu OpenAPI. Token dùng từ phiên đăng nhập hợp lệ; không đưa token thật vào slide/source/ảnh.

Với mỗi endpoint hãy tìm bốn nơi: decorator xác định method/path; schema xác định payload; dependency kiểm quyền; service thực hiện transaction. Ví dụ Chat stream là `POST /api/v1/chat/stream`, request gồm câu hỏi, workspace/room/model/nguồn theo schema; response là stream chứ không một object answer JSON thông thường. Không dùng response.json() để đọc SSE.

Mã lỗi cần giải thích: 401 chưa có phiên hợp lệ; 403 thiếu quyền; 404 tài nguyên không tồn tại hoặc bị che theo chính sách; 409 revision/scope/state conflict; 422 payload sai schema; 429 quota/rate limit; 5xx lỗi server/provider theo adapter. Không cho rằng 200 trên SSE có nghĩa task thành công: lỗi có thể là event, cần xét terminal/saved và DB.

Thử API an toàn theo thứ tự GET metadata → POST nguồn tổng hợp trong workspace demo → theo dõi Job → gửi một câu hỏi → kiểm saved answer/citation → đọc lại history. Với POST tạo tài nguyên, dùng idempotency khi hợp đồng hỗ trợ, hoặc receipt ID và kiểm trước khi chạy lại. Không thử DELETE hàng loạt trên workspace cá nhân.

<a id="chuong-15"></a>
## 15. Bốn Trace Đầu-Cuối

### 15.1. Chat hỏi chính sách

```text
Chat.tsx -> POST chat/stream -> auth + membership + admission
 -> ContextService -> router/standard RAG -> hybrid retrieval
 -> Evidence + model draft -> Critic/EvidencePolicy
 -> recheck ACL/hash/branch -> commit Message + citation
 -> saved/done -> UI -> mở nguồn gốc
```

Điểm lỗi: nguồn chưa READY, thiếu bằng chứng, provider hết quota, user Stop hoặc edit branch. Expected: không giả câu trả lời thành công, không để citation sang nguồn khác.

### 15.2. Agent đọc sơ đồ

```text
Agent room -> validated definition revision -> actor run
 -> model action -> granted visual/lexical tool -> Evidence
 -> observation/history -> finish -> review -> publication
 -> run/step/usage/answer -> room + source viewer
```

Điểm phân biệt: model chọn hành động thật, nhưng handler ràng buộc quyền. Ảnh nhìn nhầm là lỗi quality dù công cụ/routing chạy đúng.

### 15.3. Team rà thiết kế

```text
User -> Lead -> create SQL task(s) + dependency
 -> scheduler -> exclusive task attempts -> member actor loops
 -> tool/evidence -> reviewed task result + result exchange
 -> downstream eligible tasks -> Lead tổng hợp
 -> final review + commit -> room / tab Nhiệm vụ
```

Các task độc lập có thể song song nếu tài nguyên cho phép. Lead không được nhận một task failed là completed. Member result chứa nguồn và giới hạn, không cần public toàn bộ private reasoning.

### 15.4. Trợ lý theo đoạn trang

```text
Note editor + selection -> notebook stream API
 -> page/thread ACL + revision + idempotency
 -> bounded page context + selected source Evidence
 -> runtime/model -> review -> atomic saved turn pair
 -> UI chèn tường minh -> page hash/CAS -> lưu trang
```

Không có Conversation Chat mới, không kế thừa private Agent memory và không có tool delegation tự do. Thao tác chèn là bước riêng sau answer.

<a id="chuong-16"></a>
## 16. Kiểm Thử Và Cách Đọc Bằng Chứng

Kế hoạch chuẩn là `docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md`; giữ lịch sử và ID gốc. JUnit đọc counts/failure/error/skip, không chỉ tìm chữ passed. Fixture xác nhận logic; browser doubles xác nhận UI/control; serving probe xác nhận source/image/schema/process; live provider xác nhận một số đường thực, không tự suy ra chất lượng phổ quát.

Các bộ ngày 26/11 đã có receipt: core 436/436; learner 150/150; multimodal ingest 100/100; team budget v2 92/92; evidence sau budget 257/257; Critic lease 83/83. Các bộ có thể giao nhau nên không cộng thành tổng số ca độc lập. FE trước đó có 229 unit pass và typecheck/lint/build; cần dẫn đúng receipt/mốc, không nhận đây là kết quả sau mọi thay đổi tương lai.

Live: typed decision 2/2; team sau sửa lease 2/3, ca còn lại ProviderException; Vision 1/2, ca còn lại đọc nhầm ký tự. Bốn surface v2 trước sửa literal có 4/8 đạt. Đây là tập ca nhỏ, không phải benchmark so sánh model. Không đổi expected thành answer model sinh để tạo PASS, không tự retry tới lúc đẹp rồi bỏ lần lỗi.

Lượt bàn giao bổ sung: literal 85/85, citation ảnh/guidance 137/137, định tuyến quyết định Việt 47/47, hồi quy surface 425 đạt/4 skip. Bốn skip là migration cần DB riêng, không tính PASS. Demo Library Mini thuộc tài khoản chủ `huhuhu`: v3 đạt 6/7 (Chat, follow-up, Agent ảnh, hai lượt team, Sổ tay); quyết định typed trong context Chat cũ chưa công bố. V4 chạy riêng quyết định trong hội thoại mới đạt 1/1, trả diagnostic_quiz 5 phút với profile_confidence 0.0. Không gộp thành một lượt 7/7 hoặc benchmark accuracy. Ba file native đã xuất/tải thật; tám nguồn đều READY_ENRICHED.

Khi lỗi xảy ra, phân loại trước: sản phẩm (quyền/claim/publication), harness (fixture/schema sai), model quality (đọc/hiểu sai), provider (quota/timeout). Một lỗi provider xử lý đúng không phải bug dữ liệu nhưng vẫn là rủi ro demo. Chuẩn bị phương án đọc lại kết quả đã lưu có ghi thời điểm, không diễn như đang chạy live.

<a id="chuong-17"></a>
## 17. Kịch Bản Báo Cáo Và Demo

### 17.1. Mở đầu 90 giây

“TheDocAI giải quyết khoảng cách giữa lưu học liệu và dùng học liệu để ra quyết định học tập. Hệ thống chuẩn hóa nhiều loại nguồn, truy hồi có bằng chứng, cho phép một Agent tự chọn công cụ và nhiều Agent phân công công việc có theo dõi. Quyết định cá nhân dựa trên quan sát hợp lệ, không đồng nhất ghi chú với năng lực. Mức tự chủ bị ràng buộc bởi quyền, ngân sách, kiểm chứng và phê duyệt.”

### 17.2. Demo khoảng 12 phút

1. Mở workspace Library Mini, cho thấy danh sách nguồn và trạng thái READY.
2. Chat hỏi hạn mượn hiện hành và yêu cầu mở citation, phân biệt bản cũ 21 ngày với bản mới 14 ngày.
3. Hỏi mức phạt: hệ thống cần nêu chưa chốt, không bịa số.
4. Agent DataDesigner đọc ERD, chỉ ra Book khác Copy và Reservation gắn Book.
5. Gửi yêu cầu team rà hai mảng độc lập; xem @ trao đổi, task board và kết quả thật.
6. Sổ tay hỏi đoạn đang chọn rồi chèn thủ công một answer.
7. Hỏi kế hoạch học đọc ERD khi chưa có attempt: đề nghị chẩn đoán, không có điểm giả.
8. Kết luận bằng test/giới hạn, không chạy quá nhiều live call trước hội đồng để tránh quota.

### 17.3. Trước khi lên trình diễn

Kiểm Docker services, FE/API, model availability, nguồn READY, tài khoản đúng và provider quota. Không dọn DB, build image hoặc cập nhật dependency ngay trước giờ báo cáo. Giữ bản source ZIP không có .env, PDF báo cáo, guide, sourcepack và backup ngoài repo. Đặt hai cửa sổ: UI và slide/sơ đồ; không bật màn hình logs có thông tin riêng.

<a id="chuong-18"></a>
## 18. Câu Hỏi Bảo Vệ

### 18.1. Về đóng góp

**1. Có huấn luyện model không?** Không tuyên bố huấn luyện foundation model. Đóng góp là tích hợp biểu diễn nguồn, orchestration, evidence, kiểm quyền và quyết định có truy vết.

**2. Sao không dùng ChatGPT tải file?** Đề tài quản lý nguồn/phiên bản/workspace, quyền và tiến trình task, liên kết learner/Notebook trong một hệ thống cụ thể. Không khẳng định chất lượng model vượt ChatGPT.

**3. Đa tác tử nằm ở đâu?** Workflow có các vai trò hữu hạn; Agent team có actor độc lập, task/attempt, tool loop và kết quả có author. Phải phân biệt hai mô hình.

**4. Tự chủ đến mức nào?** Chọn bước/tool/delegation trong schema, grant, scope và budget. Không toàn quyền máy tính hoặc tự quyết thay người học mọi hành động.

**5. Quyết định có cá nhân hóa thật không?** Có dữ liệu quan sát/profile hợp lệ và rationale theo người học; thiếu dữ liệu thì chẩn đoán. Chưa có nghiên cứu dài hạn chứng minh tăng điểm.

### 18.2. Về dữ liệu và tìm kiếm

**6. Vector lưu gì?** Biểu diễn embedding của nội dung đã chuẩn hóa, kèm cấu hình model/dimension và liên kết canonical source.

**7. Vì sao hybrid?** Mã chính xác cần lexical, cách diễn đạt khác cần semantic. Kết hợp có lọc quyền; không bảo đảm luôn recall đủ.

**8. Có bảng sao không chỉ OCR?** OCR mất quan hệ ô; bảng cần sheet/row/column/header và locator riêng.

**9. Audio khác PDF thế nào?** Cần ASR/time range thay trang; cùng nguồn canonical nhưng adapter và giới hạn khác.

**10. File đổi nội dung?** Version/hash/lineage thay; receipt cũ phải kiểm lại, không coi title giống nhau là nguồn không đổi.

**11. Citation có bảo đảm đúng không?** Citation định vị, reviewer kiểm hỗ trợ claim; cả hai giảm rủi ro nhưng không loại bỏ sai model.

**12. 100% relevance là gì?** Điểm xếp hạng/hiển thị tương đối, không xác suất đúng 100%.

**13. Nguồn mâu thuẫn?** Phân biệt version có quan hệ superseded với xung đột chưa giải quyết; không lấy trung bình hai chính sách.

**14. Nguồn bị xóa khi AI chạy?** Publication recheck; không công bố như vẫn có quyền đọc.

**15. Nội dung trang có phải nguồn?** Là context untrusted; chỉ nguồn được kiểm chứng mới thành evidence theo hợp đồng.

### 18.3. Về Agent và team

**16. Vòng lặp dừng ở đâu?** Finish/wait/fail/cancel, steps/tokens/deadline/tool constraints; không vô hạn.

**17. Ai chọn tool?** Model đề xuất action; runtime có quyền từ chối sau kiểm schema/grant/scope.

**18. Teammate có history riêng?** Có private context; chỉ public work/result exchange được chia đúng phạm vi.

**19. Lead có làm hết không?** Không; member tự chạy task loop. Lead phân công, xử lý dependency và tổng hợp kết quả thực.

**20. Song song tối đa hai?** Không cố định hai; phụ thuộc task sẵn sàng, member và root capacity. Không nhân budget cho mỗi member.

**21. Một task bị claim hai lần?** Khóa/ràng buộc active attempt và lease fence chống double publication.

**22. Member lỗi thì sao?** Giữ lỗi/attempt; lead không được bịa kết quả. Recovery theo hợp đồng, không retry mù vô hạn.

**23. Team khác subagent?** Team có shared task list, dependency và trao đổi có địa chỉ; subagent là main-child-result. Actor engine có thể dùng chung.

**24. Có xem suy nghĩ bí mật của model không?** Không cần. Chỉ hiển thị task, tool event, nguồn, trạng thái và kết quả công việc, không gọi private chain of thought là audit bắt buộc.

**25. Teammate đồng ý có thay nguồn không?** Không; peer result phải có evidence còn hợp lệ, đồng thuận không xác minh dữ kiện.

### 18.4. Về an toàn và vận hành

**26. JWT đủ chưa?** Chưa; còn session revoke/expiry, membership và resource-level ACL.

**27. Biết UUID có đọc được không?** Không; ID không phải capability token.

**28. Prompt injection chống thế nào?** Phân lớp dữ liệu, tool restrictions, server ACL, review; không chỉ một prompt.

**29. Stop đã hủy compute provider chưa?** Không hứa; hệ thống ngăn publication muộn và dọn trạng thái nội bộ theo contract.

**30. F5 có gọi model lại không?** Không tự POST; đọc snapshot/events/history. Tiếp tục/gửi lại phải là thao tác hợp lệ riêng.

**31. Hai tab sửa trang?** CAS expected hash/revision phát hiện conflict, không overwrite âm thầm.

**32. Approval gắn gì?** Scope, actor/action/payload/source, revision/TTL; thay payload làm duyệt cũ không hợp lệ.

**33. Transaction giải quyết gì?** Không để answer, citation, task/run và outbox bắt buộc rơi vào các trạng thái commit mâu thuẫn.

**34. Outbox có exactly once không?** Không đảm bảo mạng exactly once; có durable event và consumer dedup/sequence.

**35. Redis có phải DB chính?** Không; dùng queue/cache/concurrency theo service. PostgreSQL lưu nghiệp vụ.

**36. Restart worker ảnh hưởng FE?** Là các lớp triển khai khác nhau; phải kiểm source/image/schema/process riêng.

**37. Backup DB đủ chưa?** Không đủ bytes object/index; source ZIP cũng không chứa cấu hình bí mật hoặc toàn bộ runtime data.

**38. Chọn model thủ công có tự đổi không?** Phải giữ binding hợp đồng; lỗi quota công khai, không âm thầm đổi để tạo PASS.

**39. Estimate token sai thì sao?** Reconcile usage thật và giới hạn còn lại; ghi chi phí thực dù request thất bại.

**40. Có production-ready chưa?** Có phạm vi sản phẩm hoàn chỉnh để trình diễn và các invariant đã test; chưa có chứng nhận tải, SLA, bảo mật tuyệt đối hoặc chất lượng AI phổ quát.

### 18.5. Về học tập và kiểm thử

**41. Ghi “tôi giỏi” có tăng mastery?** Không, self-report/memory không thay quan sát đánh giá hợp lệ.

**42. Có trợ giúp vẫn tính điểm độc lập?** Phải phân loại assisted, không trộn như bằng chứng năng lực độc lập.

**43. Thời gian tương lai?** Không nhận thành quan sát hợp lệ để tạo độ tin cậy giả.

**44. Chưa có dữ liệu thì quyết định gì?** Đề nghị bài chẩn đoán/bước học ngắn, kèm uncertainty.

**45. Plan có nghĩa hoàn thành?** Không; kế hoạch là đề xuất, completion cần quan sát thực.

**46. Fixture pass có nghĩa model đúng?** Không; fake model xác nhận logic, live xác nhận một số mẫu hành vi thật.

**47. Vì sao không cộng mọi số test?** Các suite có thể giao nhau và khác thời điểm/điều kiện; cộng gây hiểu lầm số ca độc lập.

**48. Lỗi provider có phải lỗi kiến trúc?** Không tự động; cần kiểm việc xử lý terminal/usage/data. Nhưng vẫn làm ca live không đạt và là rủi ro demo.

**49. Có chứng minh tăng hiệu quả học?** Chưa có thử nghiệm đối chứng dài hạn; chỉ trình bày bằng chứng luồng/quyết định đã đo.

**50. Nếu bị hỏi câu chưa đo?** Trả lời phạm vi đã đo và kế hoạch đo; không suy diễn kết quả hoặc nói “đã test hết” khi chưa có receipt.

### 18.6. Về Sổ tay và bàn giao

**51. Sổ tay dùng memory Chat?** Không tự kế thừa; context page/thread đúng owner và adapter riêng.

**52. Neo là gì?** Liên kết hội thoại với đoạn, tìm exact quote có trạng thái; selection khi hỏi là dữ liệu gửi riêng.

**53. Trang đổi thì neo sao?** Exact match duy nhất có thể tìm lại; lặp/mất đoạn báo ambiguous/changed, không đoán.

**54. Vì sao bỏ Đề xuất sửa?** Phạm vi UX được chốt đơn giản: answer/chèn/copy/export; legacy API giữ tương thích không bật lại UI.

**55. Nghiên cứu nội bộ còn không?** Đã bỏ khỏi UI/phạm vi hiện hành; không trình diễn chức năng đã ngừng.

**56. Trợ lý có tự giao việc team không?** Không có delegation loop tự do; Study/media là tác vụ riêng có lifecycle riêng.

**57. File ở đâu?** Theo lineage Chat message/Agent room hoặc Notebook page/thread/turn; không một list vô nguồn gốc.

**58. Nộp source có .env không?** Không; .env.example mô tả cấu hình, credentials do người chạy cấp riêng.

**59. Tại sao giữ docs lịch sử?** Để truy vết test và quyết định; index chuẩn chỉ dẫn bản hiện hành, bản cũ archive riêng.

**60. Nói giới hạn có làm yếu báo cáo?** Không; làm rõ phạm vi hiện thực và bằng chứng là yêu cầu nghiên cứu có trách nhiệm.

<!-- STUDY_DEEP_DIVE_START -->

<a id="chuong-19"></a>
## 19. Giải Phẫu Một Lượt Chat

### 19.1. Đọc sơ đồ như một chương trình có điều kiện

Chương này đối chiếu mã nguồn trong worktree ngày 26/11/2026, không xác nhận hệ thống đang phục vụ hay chất lượng model thật. Hai bản đồ chính là `docs/uml/06_chat_full_flow.puml` và `docs/uml/surfaces/01_default_chat_architecture.puml`; nhánh Agent đối chiếu thêm `docs/uml/07_agent_full_flow.puml`. Sơ đồ kiến trúc cho biết trách nhiệm; sơ đồ hoạt động cho biết điều kiện chuyển bước. Không phải mọi ô đều chạy trong mỗi request.

Hãy theo ví dụ giả định: người dùng chọn học liệu A rồi hỏi “Theo tài liệu A, cache hoạt động thế nào?”. Đây không phải kết quả thực nghiệm. Ta lần lượt theo dấu câu hỏi, phạm vi nguồn, bản nháp, bằng chứng và bản ghi đã lưu. Nếu đổi thành câu chào, yêu cầu tạo quiz hoặc chọn Agent, đường đi sẽ rẽ sớm.

Ba khái niệm cần tách: **context** giúp hiểu cuộc trò chuyện; **evidence** cung cấp căn cứ có xuất xứ; **publication** quyết định nội dung nào được công bố. Một câu trả lời trước đây nằm trong context không tự trở thành evidence cho lượt mới. Một bản nháp đã sinh xong cũng chưa phải câu trả lời được phép lưu và phát hành.

### 19.2. Từ nút Gửi đến quyền sở hữu một request

Điểm bắt đầu là `fe/src/routes/Chat.tsx:handleSend`. Hàm đọc input, workspace, lựa chọn học liệu, model, ảnh và Agent hiện tại. Input trống, đang gửi, workspace lệch hoặc lựa chọn học liệu rỗng làm thao tác dừng tại FE. Nếu chưa có conversation, FE tạo phòng trước; stream chính không phải cuộc gọi hỏi đáp vô trạng thái.

`fe/src/lib/chatTurnControl.ts:beginChatTurn` nhận quyền sở hữu một lượt trước khi ghi các bubble lạc quan vào cache. Nó tạo `AbortController` và nonce `idempotencyKey`, đồng thời từ chối lượt chồng lên transport đang được giữ. Bubble có ID tạm chỉ biểu thị thao tác người dùng, chưa chứng minh PostgreSQL đã lưu.

`fe/src/lib/chatTurnControl.ts:executeChatTurn` dùng chung cho Send/Edit, gắn nonce và signal của lượt, rồi bọc callback bằng kiểm tra ownership/session. Vì vậy, callback đến muộn từ request đã bị thay thế không được tùy tiện cập nhật giao diện. Chat chính và chat nổi dùng chung controller, không có hai hợp đồng gửi riêng.

Người mới nên phân biệt hai chống trùng: FE ngăn gửi chồng trong trình duyệt; BE vẫn cần khóa vì người dùng có thể mở nhiều tab hoặc gửi HTTP trực tiếp.

### 19.3. Đọc payload thật, không đoán từ tên biến FE

`fe/src/lib/api.ts:ApiClient.sendMessageStream` gửi `POST /api/v1/chat/stream`, JSON và `Accept: text/event-stream`. `hasImage`, `imageData`, `imageMimeType` trong TypeScript được đổi thành `has_image`, `image_data`, `image_mime_type` trên HTTP. Không chép nguyên tên camelCase từ ghi chú PUML thành payload API.

Một payload minh họa, không phải lệnh cần chạy:

```json
{
  "question": "Theo tài liệu A, cache hoạt động thế nào?",
  "workspace_id": "11111111-1111-4111-8111-111111111111",
  "conversation_id": "22222222-2222-4222-8222-222222222222",
  "document_ids": ["33333333-3333-4333-8333-333333333333"],
  "execution_mode": "auto",
  "agent_variant": "p3",
  "image_generation_mode": false,
  "idempotency_key": "example-turn-0001"
}
```

`server/app/schemas/chat.py:ChatStreamRequest` bắt buộc câu hỏi 1-10.000 ký tự và UUID workspace/conversation; `top_k` mặc định 5, trong 1-20. `extra="forbid"` từ chối field ngoài schema, gồm cờ mode nguồn đã loại bỏ. Agent phải có cả `agent_id` và `agent_revision` nguyên dương. `MessageCreate` dùng `content` thay `question` cho Edit. Schema hợp lệ chỉ chứng minh hình dạng request, chưa chứng minh quyền đọc UUID đó.

Đặc biệt, schema nhận cả `None` và `[]`, nhưng `ChatPipeline._stream_with_context` chuẩn hóa `document_ids=[]` thành `None`. Vì vậy, ở ordinary Chat hiện tại, `[]` không phải lệnh “cấm đọc tài liệu”; retrieval có thể tìm trong workspace được phép. FE chặn lựa chọn rỗng là một lớp khác. Ghi chú `document_ids=[]` trong sơ đồ surface không được dùng để phủ nhận normalization này; Notebook page-only và nguồn actor còn có ràng buộc riêng.

### 19.4. Ba tầng “mode” dễ nhầm nhất

Không có selector ba mode nguồn cũ trong Chat hiện hành. `Chat.tsx:handleSend` gửi `executionMode: 'auto'`, `agentVariant: 'p3'`; không vì vậy mà mọi câu đều chạy P3.

| Tầng | Giá trị và ý nghĩa |
| --- | --- |
| HTTP `execution_mode` | `auto`, `fast`, `rag`, `multi_agent`: yêu cầu định tuyến |
| Capability runtime | `standard`, `research`, `independent`: chọn bộ thực thi; Notebook có adapter riêng |
| Workflow variant | `p0`-`p3`: biến thể của workflow nghiên cứu cố định |

`server/app/services/agentic/request_router.py:ComplexityRouter.route` dùng quy tắc xác định, không gọi LLM để chọn route. Khi Auto: câu xã giao đi `fast`; điểm phức tạp từ 4 đi `multi_agent`; còn lại đi `rag`. Nhiều bước cộng 3, nhiều nguồn/kiểm chứng/đầu ra phức tạp cộng 2 theo từng nhóm quy tắc. Đây là heuristic, không phải phép đo trí thông minh của câu hỏi.

Trong `server/app/services/conversation/chat_pipeline.py:ChatPipeline._stream_with_context`, source-only ép P3; snapshot Agent/nhóm ép đường Agentic. `server/app/services/conversation/turn_runtime.py:select_turn_capability` ưu tiên `independent` khi có Agent/nhóm, chọn `research` cho source-only hoặc research không bị Study/tạo ảnh giữ lại, còn lại `standard`. Chữ “workflow” ở đây cần nói rõ workflow nào; không đồng nhất research DAG với nhóm Agent.

### 19.5. Cửa API: xác thực, hạn mức, khóa và provider scope

`server/app/api/v1/chat.py:stream_query` nhận user qua `get_current_user`, kiểm membership workspace bằng `check_workspace_access`. Sau đó `_check_rate_limit` giới hạn 3 stream đồng thời/user, 20 request/phút/workspace, 30/phút/IP. Redis dùng bộ đếm chung; khi Redis lỗi có fallback nội bộ process, không còn bảo đảm hạn mức toàn cụm tương đương.

`_acquire_conversation_write_lock` lấy advisory lock PostgreSQL dùng chung với Edit. Hiểu đơn giản: cùng một phòng chỉ một thao tác ghi Send/Edit được giữ khóa tại thời điểm đó. Nếu phòng bận, HTTP 409 và không khởi động pipeline; vượt hạn mức trả 429. `_get_cloudcode_account_scope` lỗi có thể trả 503 trước stream.

Generator tạo `AsyncSessionLocal` riêng suốt vòng đời SSE, đặt context user/provider rồi gọi `ChatPipeline.stream_response`. Session này không dựa vào tuổi thọ ngắn của dependency HTTP. Khối `finally` giải phóng provider context, khóa phòng và slot stream, kể cả hủy.

`server/app/services/conversation/turn_runtime.py:TurnScope` là scope bất biến; `TurnRuntime.execute` kiểm cancel/validation và đóng capability khi kết thúc. Runtime chung không phải singleton chứa history mọi người, không cấp quyền tool, cũng không tự quyết định transaction công bố.

### 19.6. Lưu USER, chống trùng, cache và kiểm đầu vào

`ChatPipeline._stream_with_context` kiểm conversation tồn tại, workspace khớp và user xác thực; resolve snapshot Agent/nhóm theo quyền/revision trước khi thực thi. Memori phải thuộc người gửi hiện tại, không lấy mặc nhiên `conversation.created_by` làm chủ ký ức.

Pipeline thử khóa xử lý Redis trước khi thêm USER mới. Request đang chạy trả `DUPLICATE_IN_FLIGHT`; Redis không sẵn sàng thì code ghi nhận và tiếp tục, không hứa exactly-once tuyệt đối. USER được commit sớm cho Send; Edit tái sử dụng USER cũ. Vì vậy có thể còn câu hỏi đã lưu dù chưa có answer thành công.

Answer cache khác khóa đang xử lý. `ChatPipeline._build_dedup_cache_query` băm câu hỏi, kèm conversation, anchor, model, nguồn, ảnh và phiên bản policy. Cache hit tạo/lưu answer từ cache, khôi phục citation hợp lệ và vẫn kiểm output safety; không phải lần suy luận độc lập. Study side effect, Agent/nhóm và source-only không dùng shortcut answer cache này.

Khi không hit cache, input guardrails chạy trước shortcut intent; sau đó `SafetyChecker.check_pii` tạo query đã che PII cho downstream. USER gốc đã được lưu trước, nên “che trước model” không có nghĩa “không lưu input gốc”. Checker lỗi với `fail_open=false` trả lời an toàn, không gọi model downstream; lượt bị chặn không được xếp AI summary/title/memory nền.

### 19.7. Các lối ra sớm của standard

Sau quyết định capability, chỉ nhánh standard mới tiếp tục các shortcut tương ứng trong `ChatPipeline._stream_with_context`. Câu chào/xã giao có direct response đi thẳng đến save, không bắt buộc tìm chunk. Nhánh conversational dùng lịch sử/bộ nhớ để trả lời trao đổi, không giả citation tài liệu.

Lệnh tài liệu hoặc Study tường minh được nhận diện trước intent classifier LLM. `server/app/services/tools/function_calling_service.py:FunctionCallingService.process_question` định tuyến và thực thi tool. Không phải câu nào chứa chữ “quiz” cũng là lệnh tạo quiz; nhánh này có guard cho câu định nghĩa, ví dụ và phủ định.

Có ba kết quả khác nhau. Metadata tool như đếm/liệt kê tài liệu có thể trả lời ngay với provenance `workspace_database`, không bịa Chunk citation. Context tool như đọc chunk giữ evidence chuẩn rồi tiếp tục sinh/kiểm answer; không truy hồi, recall và rerank lại vô ích. Study tạo Job bền vững, trả thông tin theo dõi; queued chưa có nghĩa quiz hoặc học liệu đã hoàn tất.

`ChatPipeline._should_run_tools` bỏ lớp document/Study tools khi `image_generation_mode` bật. `function_registry.py` còn trong repo nhưng không phải executor Chat hiện hành. Với ví dụ cache trong tài liệu A, nếu không khớp lệnh tool hoặc shortcut, ta mới đi tiếp xương sống RAG.

### 19.8. Chuẩn bị context mà không biến ký ức thành nguồn

`server/app/services/conversation/context_service.py:ContextService.build` kiểm scope, chỉ đọc lịch sử đúng user/phòng/workspace và trước anchor của lượt. Nó chọn recent messages, summary có lineage hợp lệ và episode cũ liên quan; bundle bất biến có receipt chứa ID/hash/revision. `ContextService.validate` kiểm lại khi ghi để ngăn dùng context đã thay đổi.

Lịch sử cũ được bỏ citation marker trước khi tái dùng. Nếu lượt trước viết `[2]`, số đó chỉ có nghĩa trong bộ nguồn cũ. Khi người dùng hỏi “giải thích ý trên”, context giúp xác định chủ đề; retriever vẫn phải tìm evidence hiện hành cho claim tài liệu mới.

RAG standard còn recall memory, Memori và graph theo scope; exact tool context bỏ recall không cần thiết. Edit bỏ memory/cache và summary có thể bắt nguồn từ tương lai của nhánh đang sửa. `server/app/services/core/context_budget.py:ContextBudgetManager` phân bổ context với mức 8.000 ở call site, nhưng chunk/summary còn được ghép ở bước sau. Không diễn giải con số này thành chứng minh toàn bộ prompt cuối luôn dưới 8.000 token.

Bộ nhớ giúp biết sở thích hoặc mục tiêu; graph có thể giúp tìm quan hệ. Chúng không tự có quyền đứng trong danh sách `[Source N]` như một đoạn tài liệu đã kiểm.

### 19.9. RAG: từ câu hỏi đến tập đoạn trích có danh tính

`server/app/services/rag_patterns/orchestration/evidence_first.py:EvidenceFirstRAGOrchestrator.build_plan` chọn tối đa hai pattern tương thích, không tự truy hồi hoặc gọi LLM ở pha lập kế hoạch. Pattern xử lý cùng evidence đã lấy, không được tự tạo answer cuối. Planning lỗi có đường legacy/degraded, không phải mọi request luôn chạy đúng một pattern cố định.

`ChatPipeline._retrieve_hybrid_chunks` gọi hybrid retrieval; `server/app/services/search/hybrid_retriever_service.py:HybridRetriever.retrieve` phối hợp vector, lexical và graph theo đường truy xuất, hợp nhất bằng RRF. RRF cộng đóng góp theo thứ hạng, không biến score thành xác suất đúng. `BM25Index._search_postgres_fts` cho thấy lexical dùng PostgreSQL FTS, không nên chỉ đọc tên lớp rồi kết luận luôn dùng BM25 Python.

Call site lấy pool ứng viên `min(60, max(20, top_k*3))`. Nguồn yếu/rỗng kích hoạt retry query gốc nếu đã đổi, rồi step-back có giới hạn; các lần dùng chung deadline retrieval, mặc định 60 giây trong config. Mở rộng câu hỏi không mở rộng ACL hoặc tự chuyển sang web. Hết ladder được ghi nhận; policy sau đó quyết định giới hạn trả lời.

Điều kiện yếu ở ladder là top score chuẩn hóa dưới 0,30. Graph chỉ bật theo routing kênh; graph timeout ghi degraded, không mặc nhiên làm mất kết quả vector/FTS. Nếu chính hybrid lỗi, `_retrieve_hybrid_chunks` còn fallback vector. Đây là suy giảm có ghi nhận, không được báo đã chạy đủ mọi kênh thành công.

`ChatPipeline._filter_persistable_citations` loại chunk giả/mất; rerank chọn tập liên quan và đa dạng, lỗi giữ thứ tự fused, tool/native-table có thể giữ thứ tự riêng. Sau lọc cuối mới đánh `display_index`. Graph text không có Chunk chuẩn không được “đúc” UUID giả để thành citation.

### 19.10. Sinh bản nháp rồi kiểm, không phát raw token ngay

`server/app/services/generation/prompt_builder.py:PromptBuilder.build_rag_prompt` ghép câu hỏi, context và nguồn; call site thêm hợp đồng chỉ dùng `[1]..[N]`. `TurnRuntime.completion_stream` nhận history giới hạn và query, sinh bản nháp; regex giữa stream chỉ phát hiện dấu hiệu secret/PII/độ dài, không chứng minh đúng ngữ nghĩa.

Điểm dễ đọc sai PUML: token được yield bên trong `_stream_with_context`, nhưng `ChatPipeline.stream_response` bên ngoài **buffer** token và `replace_response`, giữ lại citation/metadata/warning. Browser không mặc nhiên nhìn thấy từng mảnh provider vừa sinh. Progress vẫn phát; văn bản được giải phóng tại ranh giới `saved` sau kiểm safety. Edit còn có ranh giới commit riêng ở API.

Sau sinh, nhánh RAG thử hallucination, grounding, số liệu, alignment; corrective revision dùng cùng evidence và được kiểm lại. Một số checker có thể lỗi rồi được ghi nhận/bỏ qua, nên không gọi mọi score là hard gate. Publication dựa thêm policy evidence riêng.

`server/app/services/conversation/evidence_review.py:review_answer` cùng `server/app/services/conversation/evidence_policy.py:publish_answer` phân biệt supported/partial/missing/conflict/unavailable/error. Retrieval hỏng khác retrieval rỗng; reviewer hỏng khác tài liệu thiếu thông tin. Không có căn cứ thì không được lấp số liệu riêng bằng kiến thức model.

### 19.11. Workflow P0-P3: bốn vai trò, không phải bốn actor tùy ý

Khi capability là research, `ChatPipeline._stream_agentic_response` chọn `server/app/services/agentic/workflow_engine.py:AgenticWorkflowExecution`, tạo execution context và budget. Workflow có các vai trò cố định:

- `server/app/services/agents/coordinator_agent.py:CoordinatorAgent.create_plan`: chọn chiến lược và khai báo bước/phụ thuộc bằng code; không phải một LLM lead tự tuyển đồng đội. Bước synthesize được engine thực hiện qua `_draft`.
- `server/app/services/agents/evidence_agent.py:MultimodalEvidenceAgent`: điều phối tool lấy evidence, giữ locator và xuất xứ đa phương thức.
- `server/app/services/agents/learning_decision_agent.py:LearningDecisionAgent`: chỉ tham gia P2/P3 khi có yêu cầu quyết định học tập phù hợp; source-only không tự gọi learner để bù thiếu nguồn.
- `server/app/services/agents/critic_agent.py:CriticVerificationAgent`: kiểm claim/citation và quyết định học tập thuộc phạm vi của nó.

| Variant | Khác biệt cần nhớ |
| --- | --- |
| P0 | Thu evidence, draft, citation gate; không có vòng Critic như P1-P3 |
| P1 | Thêm Critic và retrieve-more/revise có giới hạn |
| P2 | Thêm nhánh learner có điều kiện, acquisition tuần tự |
| P3 | Typed DAG; evidence/learner có thể acquisition song song, draft rồi Critic vẫn có thứ tự |

`server/app/services/agentic/plan_validator.py:PlanValidator.validate` kiểm dependency, chu trình và capability; `DagScheduler.claim_ready` chỉ nhận việc đủ phụ thuộc. Source hiện gọi validator cho cả plan các variant, không chỉ P3. Chữ Planner trên sơ đồ nên được hiểu theo vai trò lập kế hoạch này, không đồng nhất trưởng nhóm independent.

### 19.12. Evidence, Critic và quyền từ chối kết luận

`AgenticWorkflowExecution.stream` canonicalize evidence, draft theo danh sách đánh số rồi chia claim để kiểm. Critic có thể accept, retrieve_more, revise hoặc refuse. Mỗi lần thêm evidence/sửa answer cần kiểm lại claim cuối và còn step/tool/token/time/cost budget; không có vòng “sửa đến khi đúng” vô hạn.

P0 có citation contract không đồng nghĩa đạt mức kiểm chứng P1-P3. Với P1-P3, marker thuộc nguồn có thật vẫn chưa đủ: nguồn phải hỗ trợ đúng claim. Nhận xét “không tìm thấy trong đoạn trích” không cho phép nâng thành “toàn tài liệu không có”. Answer hỗn hợp có thể giữ claim gốc đã được hỗ trợ, nhưng không vượt veto về conflict, contract hoặc outage.

Kiến thức khái quát không bị cấm toàn bộ. `publish_answer` cho phép background phù hợp khi không yêu cầu nguồn riêng/cập nhật; phần assistance có kiểm riêng, không bịa sự kiện riêng hoặc thời sự. `source_constraint="source_only"` thì không được lách bằng background/web; schema cũng chặn ảnh và yêu cầu tối thiểu bốn bước khi khai báo budget.

Các token limit là ngân sách, không phải thước đo chất lượng. Config hiện có input cộng dồn 32.000, output cộng dồn mặc định 10.000; không lấy ghi chú “5.000 toàn cục” cũ trong PUML làm hằng số mọi nhánh.

Ngay cả confidence cao hoặc `PatternMonitor` nhận tham số tên `accuracy` cũng không phải accuracy đã đo. Metadata ghi rõ heuristic, không xác suất đúng. Khi chỉ trích lại nguyên văn lời người dùng hoặc lịch sử, `review_answer` có literal-reference receipt riêng; lời được trích không nhờ vậy trở thành sự thật tài liệu đã xác minh.

### 19.13. Independent là đường thực thi khác dù dùng chung cửa Chat

Nếu có snapshot Agent/nhóm, `_stream_agentic_response` đổi execution class sang `server/app/services/agentic/actor_execution.py:IndependentAgentExecution`, không gọi P3 để đóng giả Agent. `AgentActor.run` chọn typed action theo model, grants, skill và history riêng. Chọn Agent không cấp quyền mọi tool và không mặc nhiên ép source-only.

Nhóm có coordinator đã lưu làm lead, kể cả khi người dùng gọi một thành viên khác. `server/app/services/agentic/team_scheduler.py` và `team_task_store.py` quản lý task/dependency/claim; worker có session và context riêng, chia ngân sách root, không mỗi worker thêm 32.000. Public work của đồng đội là context có tác giả, không phải evidence miễn kiểm.

So sánh nhân quả: research biết trước loại vai trò và dependency template; independent để actor chọn hành động trong phạm vi được cấp. Hai bên dùng chung TurnRuntime và có publication adapter chung ở một số điểm, nhưng không chia mutable private history hay hợp nhất quyền nhóm.

Notebook cũng không phải conversation Chat ẩn: `server/app/api/v1/notebook_assistant.py` dùng page/thread/revision riêng. Việc PUML tổng hợp cả bốn surface không cho phép mang hợp đồng memory, Stop hoặc persistence của một surface sang surface khác.

### 19.14. Finalization: lưu answer không chỉ là INSERT một chuỗi

Standard RAG lưu `Message` và Chunk-backed `Citation` trong cùng transaction nhánh answer; lỗi trả `CHAT_PERSISTENCE_FAILED`. USER đã lưu trước không cùng một transaction từ đầu. `_commit_or_flush` chọn commit cho Send, flush cho Edit: flush gửi SQL trong transaction, chưa công bố bền vững ra ngoài như commit.

Research/independent đi `server/app/services/agentic/finalizer.py:AgenticResultFinalizer.finalize`. Nó khóa run, kiểm scope/snapshot/model contract và nguồn liên quan, tái kiểm quyền/context theo nhánh, rồi liên kết `AgentRun.response_message_id` với Message. Citation chỉ lưu FK khi Chunk hợp lệ; nguồn công khai không có Chunk được giữ bằng metadata `agent_citations` theo hợp đồng tương ứng.

Finalizer công bố Message, citations, terminal run/outbox cùng các staged domain rows liên quan. Nếu run đã có response, nó trả kết quả đã final hóa thay vì tạo answer thứ hai. Đây là tính idempotent của publication, không chứng minh provider chưa từng chạy trùng.

`server/app/services/agentic/outbox_dispatcher.py:WorkflowOutboxDispatcher.dispatch_once` chuyển event đã lưu sang Redis, retry có giới hạn/dead-letter. Retry chuyển event không phải retry AI. `completed(status=refused)` là workflow đã kết thúc bằng từ chối có kiểm soát, không phải đã trả lời đầy đủ.

### 19.15. SSE và đọc lại: ba mốc không được gộp

`server/app/services/conversation/chat_pipeline.py:StreamEvent.to_sse` đóng gói `event:` và JSON `data:`. `fe/src/lib/api.ts:ApiClient.consumeChatStream` đọc buffer, phân dispatch callback; gặp `error` ghi nhận lỗi, cancel reader và ném lỗi. HTTP thành công chỉ mở được stream, chưa chứng minh nghiệp vụ thành công.

`progress` là tiến độ; `token` là nội dung được nhánh cho phép phát; `citations` là danh sách nguồn; `metadata` chứa model/quality/provenance. `saved` xác nhận Message theo ranh giới transaction; `done` chỉ kết thúc pipeline. Một thông báo lỗi cũng có thể được lưu rồi mới phát `error`, nên có `saved` không đồng nghĩa answer đúng hoặc task thành công. Agent còn có `run_started`, `step_started`, `evidence_found`, `verification`, `replanned`, `completed/failed`.

`Chat.tsx:handleSend` ghi nhận saved ID rồi GET messages để đối soát, thay cache bằng lịch sử server. Không tùy tiện ghép bubble USER tạm vào nhánh Edit đã thay. `fe/src/utils/citationParser.ts:canonicalizeCitationOrder` đổi số hiển thị theo lần xuất hiện đầu, vẫn giữ danh tính chunk. `paragraph_citations` dựa overlap chỉ là tín hiệu phụ, không tạo quyền gắn một nguồn chưa được cite.

### 19.16. Stop, disconnect và reload không phải một thao tác

`fe/src/lib/chatTurnControl.ts:stopChatTurn` kiểm ownership trước khi dừng. Không biết independent root thì có thể hủy transport hiện hành; khi có root cần server ACK. Lỗi ACK giữ khả năng thử lại, không giả báo đã dừng. HTTP 409 được đối soát root terminal để xử lý cuộc đua “vừa hoàn tất trước lệnh Stop”.

`server/app/services/agentic/lifecycle.py:stop_independent_run` kiểm owner/membership/phòng dưới khóa, hủy root và child đang mở cùng outbox. Endpoint Stop này dành cho independent, không lấy run research P3 để gọi thay. Stop/disconnect đóng iterator và chặn publication muộn theo nhánh; không cam kết nhà cung cấp bên ngoài đã ngừng compute/billing.

`server/app/services/conversation/turn_runtime.py:bounded_turn_stream` giới hạn first item, idle và tổng thời gian, đóng iterator trong `finally`. Config Chat mặc định lần lượt 90/45/180 giây; đó là cấu hình source, không đo serving. `chat.py:stream_query` có thể lưu notice cancelled nếu đã có USER mà chưa save assistant.

`fe/src/lib/hooks/useMessages.ts:useChatRunControl` đọc snapshot/cursor event khi reload/reconnect; `replayChatRunEvents` phân trang, dedup ID, giữ sequence. Nó không POST lại prompt, không tự tiếp tục model/tool. Khôi phục giao diện khác khôi phục thực thi.

### 19.17. Edit là thay nhánh nguyên tử, không xóa trước rồi cầu may

`fe/src/lib/api.ts:ApiClient.editMessageStream` gửi PUT đến `/api/v1/chat/conversations/{id}/messages/{message_id}/edit`. `server/app/api/v1/chat.py:edit_message_and_reprocess` kiểm target thuộc phòng và role USER, lấy cùng write lock, snapshot danh sách ID phía sau target. Nhánh cũ vẫn nằm trong DB trong khi sinh replacement.

Pipeline nhận `user_message_id`, cắt history trước target, dùng flush-only và gắn `edit_staged`; không tạo USER thứ hai. Bản nháp có thể đã xuất hiện tạm trên UI nhưng chưa thay lịch sử bền vững. API giữ `saved` và terminal `completed` để chưa công bố sớm.

Khi có `saved` cộng `done`, không thấy `error/failed`, hàm lồng `finalize_edit` so sánh nhánh hiện tại với snapshot. Đây là CAS: chỉ đổi khi trạng thái vẫn đúng như lúc bắt đầu. Nó cập nhật USER, xóa đúng các ID nhánh cũ, bỏ staged flag, xử lý summary và commit replacement cùng dữ liệu staged. Study chỉ dispatch sau commit.

Nếu lỗi, Stop hoặc mất kết nối trước thành công, cleanup rollback, phục hồi target, xóa assistant staged; FE phục hồi `messagesBeforeRequest`. Không tuyên bố xóa cả branch ngay khi bấm Edit. Sau commit rồi mới mất mạng, phải đọc lại history; mất ACK không tự đảo ngược transaction đã commit.

### 19.18. Ảnh, tệp, hậu xử lý và cách tự kiểm chứng

Ảnh upload được `server/app/schemas/chat.py:_validate_chat_image` kiểm base64/MIME/signature/kích thước. Standard có vision riêng; research có thể tạo observation Evidence từ ảnh; Agent cần grant của recipient. Tạo ảnh cần cờ tường minh, không chỉ câu có chữ “vẽ”. Vision và image generation là hai hành động khác nhau, không giả ảnh user thành Document/Chunk.

Case “chỉ upload ảnh” trong PUML không xóa điều kiện input: `ChatStreamRequest.question` vẫn không được rỗng, `handleSend` vẫn chặn input trắng. Đây là khác biệt giữa tình huống ý tưởng và request hợp lệ hiện hành.

Web trong PUML là backend tùy chọn, không phải CTA hiện hành của Chat. `web_research_id` tham chiếu pack đã có consent và scope; không tự gửi history/tài liệu riêng ra Internet. Với ordinary text có pack, pipeline chọn standard RAG; source-only/ảnh/Edit không được dùng pack để vượt giới hạn. Không suy từ code legacy rằng UI tìm web cần được khôi phục.

`server/app/services/study/document_file_repository.py:stage_answer_document` đóng gói câu trả lời đủ điều kiện; `export_source` lấy saved source ID, không tin replacement text client. MD/TXT/CSV/JSON/DOCX/XLSX/PDF/PPTX không đồng nghĩa chạy script model. Tệp kiểm lineage/quyền khi đọc lại; lỗi generation/review không tự biến thành tài liệu thành công. Study/media có worker/lifecycle riêng.

`server/app/services/conversation/document_answer_repair.py:repair_document_answer` chỉ thử tối đa một draft mới cùng model/evidence khi partial đủ điều kiện và còn budget, rồi review mới; chỉ nhận candidate supported. Không repair trên review outage, source-only hoặc lỗi identity/contract. Xuất tệp không phải cách bỏ qua gate nội dung.

`ChatPipeline._emit_saved_and_schedule_summary` xếp summary/title; chỉ khi có tín hiệu bền vững phù hợp mới xếp Memori extraction. Candidate là pending, chưa recall cho tới khi duyệt. Queue thành công không chứng minh worker/model đã hoàn tất.

Cuối cùng, đánh dấu lịch sử ngay cạnh điều cần học: PUML còn “stream-first”, disclaimer policy cũ và câu tuyệt đối về actor interruption. Source hiện buffer publication; policy scores không tự nối disclaimer; `server/app/services/agentic/actor_recovery.py:suspend` và `actor_wait.py:submit_reply` có recovery/continuation tường minh theo checkpoint, không replay side effect bất định. `server/app/queue/tasks/agentic.py:_resume_agent_run` vẫn tách fixed P3 recovery, chặn Edit/dynamic actor bị phát lại như DAG.

Tự luyện bằng bốn thay đổi ví dụ: bỏ nguồn; ép source-only; chọn Agent; sửa USER cũ. Với mỗi trường hợp, ghi route, context/evidence được phép, chủ transaction và điều kiện dừng. Đọc assertion trong `server/tests/chat_flow_contract.py` và `server/tests/test_unified_chat.py`; test văn bản source không thay live acceptance. Audit này không chạy AI, không truy vấn hay biến đổi DB, và không tạo số liệu benchmark mới.

<a id="chuong-20"></a>
## 20. Agent Riêng Và Agent Team Từng Nhịp Thực Thi

### 20.1. Đọc Chương Này Như Một Bản Theo Dấu Mã Nguồn

Chương này giải thích đường chạy thực tế trong working tree được đọc ngày 26/11/2026, gồm cả thay đổi chưa commit. Hai sơ đồ đầu vào là `docs/uml/surfaces/02_personal_agent_architecture.puml` và `docs/uml/surfaces/03_agent_team_architecture.puml`. Đây là kiểm tra tĩnh: không gọi AI, không kết nối cơ sở dữ liệu, không chạy ứng dụng hay bộ kiểm thử. Ví dụ và mốc thời gian dưới đây minh họa hợp đồng trong source, không phải nhật ký chạy thật.

Bốn khái niệm cần tách: **root** là lượt thực thi chung; **actor** là một phiên làm việc của Agent cụ thể; **task** là công việc được giao; **attempt** là lần một actor nhận thực hiện task. Một root nhóm có thể chứa nhiều task và nhiều actor run. Task phục hồi có thể có attempt mới nhưng không biến thành yêu cầu mới của người dùng.

Đường chính là: yêu cầu vào Chat, server chốt snapshot, leader chọn action, scheduler xếp task, thành viên chạy loop riêng, kết quả được kiểm tra và commit, leader nhận receipt rồi tổng hợp, finalizer công bố câu trả lời root. Phần lưu trữ hỗ trợ kiểm soát và phục hồi hữu hạn, không có nghĩa mọi actor tự chạy nền vô thời hạn.

Đối chiếu: `server/app/services/agentic/actor_execution.py:58`, `:156`, `:887`; `server/app/db/team_task_models.py:12`, `:44`.

### 20.2. Agent Riêng, Subagent, Team Và Planner Không Đồng Nghĩa

Agent riêng là trợ lý có định danh, cấu hình, model, tool grants và loop của mình. Người dùng gửi thẳng cho Agent; không cần một Planner đứng trước quyết định từng thao tác. Trong source, cả Agent riêng và thành viên nhóm dùng lớp `AgentActor`, còn `IndependentAgentExecution` quản lý root chung.

“Subagent” mô tả quan hệ giao việc: actor được caller gọi để giải quyết một phần việc. Nó không phải tên mặc định của mọi Agent riêng. Team hiện tại có thêm task board, dependency và mailbox giữa các thành viên; vì vậy không chỉ là cây gọi con rồi trả kết quả lên cha. Worker được quyền tự chọn tool trong phạm vi của mình, không được tạo đội con hay tiếp tục chia việc.

Đường workflow có sẵn lại khác: `CoordinatorAgent.create_plan()` dựng các bước như `collect_evidence`, rồi engine điều khiển retrieval, draft, verification và replan hữu hạn. Nó vẫn có model và kiểm chứng; “fixed Planner” ở đây nói về cấu trúc điều phối, không có nghĩa toàn bộ nội dung cố định. Khi có snapshot Agent hoặc nhóm, pipeline chọn `IndependentAgentExecution`, không dùng engine đó cho orchestration.

Một chi tiết dễ hiểu sai: parser vẫn nhận `call_agent` và `assign_tasks` để tương thích. Schema quảng bá cho team lead hiện tại dùng `create_tasks`; worker không được quảng bá delegation. Agent riêng không có nhóm chỉ có chính nó trong `members` và `max_peer_calls=0`; thấy tên `call_agent` trong schema không chứng minh có thể tự spawn Agent khác.

Đối chiếu: `server/app/services/agents/coordinator_agent.py:33`; `server/app/services/conversation/chat_pipeline.py:1682`; `server/app/services/agentic/actor_execution.py:133`, `:356`, `:843`, `:913`; `docs/uml/surfaces/03_agent_team_architecture.puml:103`, `:136`.

### 20.3. Yêu Cầu Vào Server Và Đúng Người Nhận

Giả sử người dùng yêu cầu: “Đọc hai tài liệu đã chọn, tách yêu cầu và rủi ro, kiểm tra phần yêu cầu rồi kết luận.” Room đã có nhóm với leader và hai thành viên. Body minh họa cho `POST /api/v1/chat/stream` là:

```json
{
  "question": "Tách yêu cầu và rủi ro từ hai tài liệu, kiểm tra yêu cầu rồi kết luận.",
  "workspace_id": "10000000-0000-4000-8000-000000000001",
  "conversation_id": "20000000-0000-4000-8000-000000000001",
  "document_ids": [
    "30000000-0000-4000-8000-000000000001",
    "30000000-0000-4000-8000-000000000002"
  ],
  "idempotency_key": "chapter20-request-001",
  "execution_mode": "auto"
}
```

Các UUID chỉ minh họa cú pháp; phải thay bằng tài nguyên có quyền thực. Nhóm được nạp từ cấu hình room, không phải từ một trường `group_id` do model đưa ra. Muốn chỉ đích danh Agent thì gửi đồng thời `agent_id` và `agent_revision`. Server kiểm tra membership, revision và trạng thái; nếu thuộc nhóm, Agent được chỉ đích danh phải là thành viên nhóm.

Pipeline nạp `group_snapshot`, rồi chọn capability `independent`. Bình thường actor nhận đầu tiên là coordinator. Nếu chỉ đích danh thành viên, actor trả lời đầu tiên là thành viên đó; coordinator cấu hình vẫn là trưởng nhóm. Vì vậy không được mô tả mọi tin nhắn nhóm đều bắt đầu bằng leader chia việc.

Snapshot chứa cấu hình và thành viên đã xác định. Runtime không tự nâng quyền khi thấy tên tool trong văn bản. Các lần kiểm tra dispatch tiếp theo phát hiện cấu hình, membership hoặc nguồn đã thay đổi.

Đối chiếu: `server/app/schemas/chat.py:19`, `:238`; `server/app/api/v1/chat.py:1616`; `server/app/services/conversation/chat_pipeline.py:1996`, `:2450`; `server/app/services/agentic/actor_execution.py:915`; `server/app/services/agentic/dispatch.py:11`.

### 20.4. Leader Nhận Đủ Ngữ Cảnh Rồi Chọn Một Action

`initial_actor()` tạo root `AgentRun` với plan rỗng. Sau đó nó xác định mốc lịch sử, dựng context đúng user/workspace/room/branch, nạp công việc công khai có thể tiếp nối và gọi `deliver()`. `deliver()` tạo `AgentActor`; actor tạo child run riêng. Như vậy root quản lý cả lượt, child ghi hoạt động của đúng Agent nhận yêu cầu.

Model không chỉ nhận câu hỏi trần. `messages()` đưa vào identity, task, mục tiêu gốc, vai trò nhóm, phân công riêng, tài liệu được phép, evidence đang thấy, tool schema, skill manifest, mailbox, task board và hạn mức còn lại. Lịch sử của actor và phần công việc công khai được đưa vào những vị trí riêng; public work mới nhất được đặt sau history cũ để giảm việc làm lại phần đã xong.

Mỗi lần gọi model phải trả **một JSON action**. Leader có thể tự đọc nguồn trước, chia task, nhắn thành viên, chờ receipt, hoặc kết thúc nếu không cần chia việc. Source không buộc mọi câu hỏi đều huy động tất cả thành viên. Leader cũng có thể tạo thêm task sau khi nhận một kết quả, trong quota còn lại.

Đây là vòng lựa chọn hành động từ trạng thái hiện tại, không phải leader xuất một đoạn văn giả làm nhiều người. Mỗi actor dùng model cấu hình của mình. Kết quả provider được kiểm tra với model yêu cầu; `AGENT_MODEL_MISMATCH` không được đổi thành câu trả lời thành công.

Đối chiếu: `server/app/services/agentic/actor_execution.py:242`, `:413`, `:484`, `:1277`, `:1316`.

### 20.5. Từ Yêu Cầu Sang Đồ Thị Task Có Kiểu

Leader có thể trả action sau. Thành viên `...002` đọc yêu cầu rồi kiểm tra lại; thành viên `...003` đọc rủi ro độc lập:

```json
{
  "action": "create_tasks",
  "tasks": [
    {
      "key": "requirements",
      "title": "Tách yêu cầu",
      "task": "Đọc tài liệu đã chọn và tách các yêu cầu có dẫn nguồn.",
      "expected_output": "Danh sách yêu cầu, nguồn và chỗ còn thiếu.",
      "agent_id": "40000000-0000-4000-8000-000000000002",
      "depends_on": []
    },
    {
      "key": "risks",
      "title": "Tách rủi ro",
      "task": "Đọc tài liệu đã chọn và xác định rủi ro có căn cứ.",
      "expected_output": "Danh sách rủi ro và giới hạn bằng chứng.",
      "agent_id": "40000000-0000-4000-8000-000000000003",
      "depends_on": []
    },
    {
      "key": "check",
      "title": "Kiểm tra yêu cầu",
      "task": "Kiểm tra phần requirements đã công bố với nguồn được phép.",
      "expected_output": "Điểm xác nhận, điểm cần sửa và dẫn nguồn tương ứng.",
      "agent_id": "40000000-0000-4000-8000-000000000002",
      "depends_on": ["requirements"]
    }
  ]
}
```

`depends_on` ở action chứa **task key**, không phải document UUID. Scheduler cấp task UUID, chuyển dependency sang UUID và công bố request tương ứng. Đặt `agent_id:null` cho phép server chọn thành viên rảnh; không phải model tự nhận quyền cấp lease.

`QueuedAssignment` giới hạn key 40 ký tự, title 160, task 4.000, expected_output 1.000; một action tối đa 12 task. `StrictAction` cấm trường thừa. Scheduler kiểm tra key trùng, target không hợp lệ, quota, dependency không tồn tại và chu trình trước khi nhận kế hoạch. Receipt enqueue thành công chỉ nói **đã xếp hàng**, chưa nói đã làm xong.

`expected_output` giúp worker biết sản phẩm cần trả, nhưng không phải bộ chấm nội dung tự động bảo đảm mọi yêu cầu đều đạt. Hoàn tất ở task store trước hết nghĩa là có response công khai đúng tương quan và đã commit.

Đối chiếu: `server/app/services/agentic/actor_execution.py:71`, `:107`; `server/app/services/agentic/team_scheduler.py:58`; `server/app/services/agentic/team_task_store.py:69`.

### 20.6. Ai Được Chạy, Chạy Bao Nhiêu Và Tiêu Ngân Sách Nào

`start_ready()` chỉ chọn task `queued` có mọi dependency `completed`. Một thành viên đang chạy task hoặc đang là active actor bị tính là bận. Task chỉ định đích danh phải chờ đúng người; task mở chọn một member rảnh khác coordinator. Một member không đồng thời nhận hai task.

Nhóm tạo mới có 2 đến 8 thành viên, gồm coordinator; trần worker đồng thời là 7. `max_rounds` thực tế là tổng quota giao việc, không phải số vòng mọi Agent cùng phát biểu. Nhóm mới mặc định 7, còn `AgentGroupConfig` có mặc định tương thích 2. Mỗi lần enqueue tiêu quota ngay; hoàn thành task không trả lại quota đó.

Trước dispatch, scheduler dựng thử prompt từng worker với own history để ước lượng input, sắp task ready theo footprint, rồi thử giảm số worker đến khi đủ capacity. Nó giữ cho leader phần input bằng prompt hiện tại cộng 2.800 token, hoặc 7.000 nếu không có lead active. Vì vậy hai việc độc lập chưa chắc chạy song song nếu ngân sách không đủ.

Cần phân biệt **budget lease** ở đây với SQL lease phần sau. Budget lease chia phần không chồng lấn của steps, tool calls, input/output token và cost. Worker dùng tracker riêng nhưng cùng mốc thời gian root. Lúc kết thúc, `settle_team_budget()` thay reservation bằng usage thực; phần chưa dùng mới được trả lại. Critic, repair và Vision cũng tiêu lease, không chỉ lượt model chọn action.

Mặc định settings trong source là 32.000 input token, 10.000 output token, 8 steps, 8 tool calls và 240 giây cho root, không phải mỗi Agent có từng ấy. Tool call được nâng từ 4 lên 8 theo phê duyệt ngày26/11; API và Agentic worker đã nạp. Ca kiểm thử có thể yêu cầu16 steps trong schema cho phép; không nhầm với default8. Pipeline đọc settings; `RunBudget()` thuần có mặc định khác. Top-up input chỉ lấy phần root chưa reserve, vẫn chừa phần tổng hợp. Không lấy reservation của worker khác, không mở root mới để lách giới hạn. Provider dùng vượt ước lượng vẫn được ghi usage; kiểm soát này không chứng minh upstream không bao giờ vượt dự toán. Đồ thị ba task ở trên chỉ chạy đủ nếu mọi chiều ngân sách còn cho phép. Kiểm thử demo G11 ngày26/11 ghi ba attempt chồng lấp nhưng chưa đủ ba kết quả trong32k; không dùng sơ đồ như bằng chứng đã nghiệm thu.

Đối chiếu: `server/app/schemas/agents.py:229`, `:254`; `server/app/core/config.py:140`, `:170`; `server/app/services/conversation/chat_pipeline.py:1674`; `server/app/services/agentic/team_scheduler.py:132`, `:192`; `server/app/services/agentic/team_budget.py:12`, `:15`, `:51`.

### 20.7. Timeline FIRST_COMPLETED, Không Chờ Hết Cả Đợt

Giả sử đủ budget cho hai worker. Timeline dưới đây là thứ tự minh họa, không đo latency:

| Nhịp | Leader | Worker 1 | Worker 2 | Scheduler |
| --- | --- | --- | --- | --- |
| T0 | Phát `create_tasks` | Chưa nhận | Chưa nhận | Nhận ba task |
| T1 | Có thể chọn action tiếp | Làm requirements | Làm risks | check còn queued |
| T2 | Gọi `wait_for_tasks` | Đọc tool result | Vẫn làm risks | Chờ một future xong |
| T3 | Có thể nhận receipt mới | Công bố requirements | Vẫn làm risks | Dependency của check mở |
| T4 | Đọc kết quả công khai | Nhận actor run mới cho check | Vẫn làm risks | Dispatch check nếu còn budget |
| T5 | Chờ hoặc xử lý phần còn lại | Công bố check | Công bố risks sau đó | Thu receipt theo lúc đến |
| T6 | Tổng hợp rồi finish | Đã xong | Đã xong | Không còn queued/running |

Điểm chính là T4 có thể xảy ra trước khi risks xong. `drive()` gọi `asyncio.wait(..., return_when=asyncio.FIRST_COMPLETED)`, thu các future đã kết thúc và gọi lại `start_ready()`. Không có hàng rào bắt toàn bộ batch đầu cùng xong. `dispatch_event` cũng đánh thức controller khi có task mới.

Thứ tự “leader nhìn thấy receipt” và “task phụ thuộc bắt đầu” có thể xen kẽ do scheduling bất đồng bộ. Source không hứa một thứ tự log cố định. Điều kiện bắt buộc là prerequisite đã có kết quả hợp lệ, member rảnh và budget còn đủ.

Test `test_dependency_starts_after_its_result_without_waiting_for_unrelated_worker` giữ worker B chờ cho đến khi C đã bắt đầu, rồi kiểm tra C đứng trước B. Đây là assertion kiểm tra concurrency trong test doubles, không phải chứng cứ hiệu năng provider thật.

Đối chiếu: `server/app/services/agentic/team_scheduler.py:242`, `:266`; `server/tests/agentic/test_team_scheduler.py:201`.

### 20.8. Bên Trong Worker Là Một Loop Độc Lập

Mỗi dispatch worker mở `AsyncSession` và `AgentRunRepository` riêng, sao chép runtime điều khiển nhưng dùng budget lease riêng. Actor được giao task text, `ancestors` chứa coordinator và `reply_to` là task UUID. Worker có registry, history, model, visible evidence và child run của chính nó.

Nhịp thông thường: kiểm tra dispatch, ghi thinking, tiêu step, dựng messages, dự trù token/cost, gọi model, parse action, thực thi action, thêm action result vào own history, checkpoint rồi gọi model tiếp. Ví dụ worker tự chọn retrieval:

```json
{
  "action": "tool",
  "tool": "search_multimodal_evidence:v2",
  "arguments": {
    "query": "Các yêu cầu và điều kiện nghiệm thu trong tài liệu đã chọn",
    "top_k": 5,
    "channels": ["vector", "bm25", "table"]
  }
}
```

Đây là action JSON của runtime, không phải một HTTP endpoint hay giả định provider native function calling. `ToolRegistry` kiểm schema input/output, risk policy, timeout và idempotency. `use_tool()` kiểm tool thuộc grants của actor trước khi gọi. Kết quả lỗi cũng quay về loop để actor quyết định; trường `retryable` không tự tạo vòng retry trong registry.

Schema quảng bá phân biệt vai trò: team lead có `tool`, `create_tasks`, `wait_for_tasks`, `send_message`, `read_skill`, `finish` và `wait`; worker không có hai action quản lý task. `request_approval` chỉ được thêm khi đủ điều kiện. Chẳng hạn `{"action":"read_skill","skill_id":"review"}` chỉ nạp skill đã gắn; không cấp tool mới. Parser tương thích rộng hơn schema được quảng bá, nên runtime vẫn cần kiểm quyền và vai trò ở handler.

Kết quả adapter có kiểu `ToolResult` gồm `success`, `data`, `evidence`, `error_code`, `error_message`, `retryable`, `latency_ms`. Bản action result actor đọc được được rút gọn, ví dụ:

```json
{"success":true,"data":{"retrieval_state":"ok"},"error_code":null,"evidence_indices":[1,2]}
```

Đây chỉ là mẫu cấu trúc; `data` thực phụ thuộc adapter. Worker có thể đọc tiếp, gửi `send_message`, đọc skill hoặc `finish`. JSON sai được yêu cầu sửa một lần; tiếp tục sai dẫn đến `AGENT_ACTION_INVALID`. Leader không quyết định hộ câu query, từng tool hay từng bản nháp của worker.

Đối chiếu: `server/app/services/agentic/team_scheduler.py:208`; `server/app/services/agentic/actor_execution.py:159`, `:498`, `:574`, `:631`, `:878`; `server/app/services/agentic/contracts.py:266`; `server/app/services/agentic/tool_registry.py:104`; `server/app/services/agentic/adapters/retrieval_tools.py:340`.

### 20.9. History Riêng, Public Work Và Bằng Chứng Có Ranh Giới

`actor_run_id` mới cho mỗi delivery, còn `actor_session_id` được tính ổn định theo room và Agent. `load_history()` chỉ lấy lịch sử của chính session đó từ các root đã hoàn tất, đúng owner/workspace/room và trước branch anchor. Nó lấy tối đa ba run gần đây, lọc các mục phù hợp, bỏ citation cũ và giữ sáu mục cuối. Không nhập tool transcript riêng của peer.

Trong cùng root, scheduler lưu history và visible evidence theo member, rồi restore một phần history khi member nhận task tiếp. Vì vậy Worker 1 làm check có thể tiếp nối ngữ cảnh của mình từ requirements. Đây không phải chia toàn bộ history cho Worker 2. Prompt mỗi lần vẫn bị chặn bởi giới hạn history và context.

Public work là sản phẩm đã công bố: request, response, question, file đúng identity. `team_reply_context()` tạo phần tiếp nối công khai có giới hạn; không lấy checkpoint riêng. Mailbox lại là kênh `message` được đọc giữa các action:

```json
{
  "action": "send_message",
  "agent_id": "40000000-0000-4000-8000-000000000003",
  "content": "Bạn kiểm tra giúp rủi ro nào liên quan trực tiếp đến điều kiện nghiệm thu?"
}
```

Người đang làm đọc tin ở action tiếp; người rảnh có tối đa một wakeup follow-up mỗi root, vẫn tiêu quota/budget. Gửi tin thành công không bảo đảm follow-up đã chạy.

Public prose, memory, pin và skill không tự thành evidence. Root giữ danh sách evidence chuẩn hóa; mỗi actor chỉ có tập chỉ số mình được thấy. Receipt worker có thể chuyển visible indices cho leader. Một worker khác nhìn câu trả lời công khai không tự được quyền trích mọi nguồn của người viết; nó cần evidence hợp lệ của mình. Grants không được hợp lại thành “quyền của cả nhóm”.

Nguồn worker dùng được tính từ học liệu gắn nhóm và lựa chọn hiện tại; không tự lấy kho riêng của peer. Memory nhóm là context đúng owner/workspace/room, recall theo grant của từng actor; personal Memori bị loại khỏi tool prompt nhóm. Skills cung cấp hướng dẫn, không cấp credentials. Adapter web chỉ dùng pack có consent/scope hợp lệ, không tự mở Internet. Các receipt về context chỉ công khai định danh/revision phù hợp, không chép nội dung memory riêng.

Đối chiếu: `server/app/services/agentic/actor_execution.py:163`, `:211`, `:958`, `:1239`; `server/app/services/agentic/team_scheduler.py:108`, `:186`; `server/app/services/agentic/chat_context.py:44`, `:71`.

### 20.10. Finish Của Worker Thành Receipt Như Thế Nào

Worker trả `{"action":"finish","content":"..."}` chưa lập tức mở dependency. Runtime kiểm citation chỉ thuộc visible evidence, áp dụng `review_answer`, EvidencePolicy và output safety. Có thể có sửa citation hoặc tìm nguồn bổ sung hữu hạn, cùng budget. Review không phải chứng nhận chân lý tuyệt đối; câu thiếu nguồn có thể trở thành giới hạn hoặc kết quả từng phần.

Sau đó worker ghi activity, hoàn tất actor run và gọi `message()` cho `response` hoặc `question`. Message có identity thật, `actor_run_id`, `actor_session_id`, `reply_to`, recipient, metrics và citation payload. Bản `content` bỏ marker; `cited_content` giữ văn bản có marker. Không nên lấy dòng hiển thị thuần làm toàn bộ chứng cứ.

`message()` giữ journal lock, kiểm scope/nguồn, khóa root, tạo outbox rồi gọi `record_result()`. SQL xác nhận outbox đúng event, tác giả đúng assignee, actor đúng attempt, `reply_to` đúng task. Result và outbox commit cùng transaction; **sau commit** mới append live transcript và đưa event vào queue. Rollback không để lại một kết quả giả trong transcript đang sống.

Scheduler thêm receipt điều khiển rồi `next_results()` trả các receipt chưa đọc và snapshot board. Để tránh lặp cả ba descriptor dài, dưới đây chỉ minh họa **một phần tử trong mảng `results` nội bộ**, không phải toàn bộ HTTP response:

```json
{
  "success": true,
  "task_id": "50000000-0000-4000-8000-000000000001",
  "actor_run_id": "60000000-0000-4000-8000-000000000001",
  "visible_evidence": [1, 2],
  "state": "completed"
}
```

Envelope thật có bốn trường `success`, `results`, `tasks`, `pending`; `tasks` là toàn bộ descriptor board với `id`, `key`, `title`, `expected_output`, `depends_on`, `state`, `reason`, `assignee`. Trước khi thêm output cho model leader, handler lấy `visible_evidence` ra để cập nhật tập nhìn thấy. Nội dung bài làm nằm trong public work, không phải được sao chép vào receipt này. `success:true` của `next_results` nói thao tác thu kết quả thành công; từng receipt vẫn có thể thất bại.

Đối chiếu: `server/app/services/agentic/actor_execution.py:738`, `:811`, `:1124`, `:1207`; `server/app/services/agentic/team_task_store.py:185`; `server/app/services/agentic/team_scheduler.py:208`, `:281`.

### 20.11. Leader Tổng Hợp, Finalizer Mới Công Bố Root

Leader gọi `{"action":"wait_for_tasks"}` để lấy kết quả mới đến. Action này không hỏi người dùng và không nhất thiết đợi tất cả task. Leader đọc receipt, board và public work rồi chọn bước tiếp: kiểm tra một điểm, giao thêm task, chờ thêm hoặc tổng hợp. Nó vẫn dùng loop/model/tools riêng khi cần.

Nếu leader cố `finish` khi task còn queued/running, hoặc có revision kết quả mới mà lượt model vừa rồi chưa thấy, runtime chuyển sang thu `next_results()` và yêu cầu đọc lại trước khi finish. Vì vậy một action kết luận sinh từ snapshot cũ không được dùng để bỏ qua worker còn làm.

Khi được kết thúc, root tạo `WorkflowResult` chứa answer, evidence, verification, usage, collaboration và context receipt. Root actor không tự đăng một response như worker. `AgenticResultFinalizer` khóa root, kiểm snapshot/generation/scope, chuẩn hóa citation, kiểm nguồn và lưu Message cùng terminal state/outbox. Finalizer đã có response hợp lệ thì trả lại kết quả đã lưu thay vì tạo bản thứ hai.

Task đã completed không bảo đảm mục tiêu gốc đã đầy đủ; leader phải nói rõ task failed/blocked/deferred và giới hạn kết luận. Tương tự, Study đã chuẩn bị không đồng nghĩa nội dung học đã tạo xong. Adapter Study và file có lifecycle riêng; một số file tool đã commit artifact ngay trong thao tác được cấp quyền, không phải mọi side effect đều chờ root kết luận.

Đối chiếu: `server/app/services/agentic/actor_execution.py:661`, `:826`, `:1349`; `server/app/services/agentic/finalizer.py:152`, `:205`, `:477`, `:521`; `server/app/services/agentic/adapters/actor_files.py:15`.

### 20.12. Task Status, Attempt Và SQL Lease

Ba lớp trạng thái không nên trộn:

| Lớp | Ví dụ | Ý nghĩa |
| --- | --- | --- |
| Task status | queued, running, completed | Vòng đời công việc |
| Task phase | claimed, thinking, tool, result_ready | Đang ở nhịp nào |
| Attempt status | active, completed, failed, deferred | Lần nhận thực hiện cụ thể |

Task còn có `waiting_human`, `deferred`, `blocked`, `failed`, `cancelled`, `interrupted`. `blocked` thường do dependency không hoàn tất; `deferred` là chưa tiếp tục được, chẳng hạn capacity hoặc human wait. Activity completed chỉ chuyển SQL phase sang `result_ready`; task status chưa completed cho đến khi có public result.

Claim khóa root trước rồi task/attempt, ràng buộc đúng actor/member/scope. SQL có unique active attempt trên task và unique actor run cho attempt. Claim lặp hợp lệ của cùng actor giữ token và deadline cũ. Dependency SQL phải có status completed **và** outbox response đúng `reply_to`/exchange/event.

SQL lease có token riêng, hết hạn theo deadline root cộng 30 giây; resumed root dùng active deadline còn lại. Heartbeat cập nhật dấu hoạt động, không tự gia hạn lease. Fencing chạy trước model/tool/publication. Đây là quyền thực hiện attempt trong thời hạn, không phải phần token-budget được chia ở mục 20.6.

`GET /api/v1/agent-runs/{run_id}/tasks` là API owner-only, kiểm membership và room, trả `Cache-Control:no-store`. Nó cho status/phase/revision, dependency, result IDs và attempt metadata; không trả title/goal, private history, tool arguments hay lease token. Envelope khai báo `automatic_replay:false`, `durable_execution:false`. Root legacy trả `storage:"legacy_json"`, không backfill task SQL chỉ vì đọc API.

Ví dụ một item completed của API, với UUID và thời gian giả định:

```json
{
  "id": "50000000-0000-4000-8000-000000000001",
  "requester_id": "40000000-0000-4000-8000-000000000001",
  "requested_assignee_id": "40000000-0000-4000-8000-000000000002",
  "assignee_id": "40000000-0000-4000-8000-000000000002",
  "depends_on": [],
  "status": "completed",
  "phase": "completed",
  "revision": 5,
  "created_at": "2026-11-26T08:00:01Z",
  "updated_at": "2026-11-26T08:00:10Z",
  "completed_at": "2026-11-26T08:00:10Z",
  "result_exchange_id": "80000000-0000-4000-8000-000000000001",
  "result_event_id": "90000000-0000-4000-8000-000000000001",
  "reason": null,
  "attempts": [{
    "id": "a0000000-0000-4000-8000-000000000001",
    "actor_run_id": "60000000-0000-4000-8000-000000000001",
    "attempt": 1,
    "status": "completed",
    "started_at": "2026-11-26T08:00:02Z",
    "completed_at": "2026-11-26T08:00:10Z",
    "heartbeat_at": "2026-11-26T08:00:09Z",
    "lease_expires_at": "2026-11-26T08:04:30Z",
    "error_code": null
  }]
}
```

`revision` thay đổi theo cập nhật task, không phải số attempt. Thời gian lease trên giả sử root bắt đầu 08:00:00 với budget 240 giây; completed sớm không biến lease thành quyền chạy lại. Envelope bao ngoài còn có `version`, `run_id`, root `status`, `storage`, hai cờ nói trên, `items` và `next_offset`.

Đối chiếu: `server/app/db/team_task_models.py:35`, `:59`; `server/app/services/agentic/team_task_store.py:103`, `:163`, `:174`, `:283`; `server/app/api/v1/agent_runs.py:197`.

### 20.13. Lỗi Cục Bộ, Lỗi Toàn Root Và Recovery Có Điều Kiện

Nếu requirements lỗi cục bộ còn risks xong, check bị blocked vì phụ thuộc requirements. Risks không phải chạy lại chỉ để đồng bộ một batch. Scheduler trả receipt thất bại cho leader; leader có thể kết luận từ phần đã có, không bịa phần thất bại thành completed.

Nhưng không phải **mọi** exception chỉ chặn một nhánh. `deliver()` phân biệt lỗi recipient cục bộ với HTTP authorization, lỗi `AGENT_*`, budget và lỗi root. Vi phạm scope/model hoặc scheduler fatal có thể kết thúc cả root. Sơ đồ nói “task lỗi chỉ block nhánh phụ thuộc” phải đọc trong phạm vi lỗi được xử lý cục bộ, không phải cách ly mọi loại sự cố.

Process loss khác exception đã xử lý. Checkpoint recovery lưu trạng thái lead và worker riêng, usage, phần đang gọi model/tool và board. Reconciler thử `suspend()` nếu checkpoint đúng engine/hash, branch còn hiện hành, còn budget và chưa vượt giới hạn continuation. Nó tạo thông báo chờ owner xác nhận, không tự gọi model. Không đủ điều kiện thì đóng run, child và attempt; task có thể interrupted, không giả completed.

Sau owner reply hợp lệ, `resume_tasks()` giữ nguyên completed result. Chỉ task deferred vì `AGENT_PROCESS_INTERRUPTED`, thuộc frozen plan và không có side-effect journal của các attempt mới được queued lại. Task đó nhận actor run/attempt/token mới; không tiếp tục coroutine đã chết. Lead chờ các task phục hồi trước khi dùng lượt model tiếp theo.

Action journal ghi `started` trước side effect. Kết quả đã biết được lưu receipt; `started` hoặc `uncertain` chặn cùng tool cả khi đổi arguments. Như vậy không chạy lại write chưa rõ kết quả để “thử xem”. Đây không phải exactly-once ở dịch vụ ngoài. Recovery bảo toàn usage và tính dự phòng cho thao tác đang dở, không cấp lại 32.000 token.

Hết input budget còn có đường `prepare_budget_handoff()`, nhưng chỉ khi đủ điều kiện: nhóm có public work đã công bố, không còn child mở, không source-only/web flow và usage chưa vượt trần liên quan. Runtime lưu thông báo cùng tham chiếu công việc đã xong, không công bố draft đang dở. Người dùng tiếp nối bằng tin nhắn mới sẽ tạo lượt bounded mới, tái sử dụng public context hợp lệ; đó không phải tự resume hoặc cấp lại budget cho root cũ.

Đối chiếu: `server/app/services/agentic/actor_execution.py:1287`, `:1351`, `:1425`; `server/app/services/agentic/actor_recovery.py:19`, `:52`, `:175`; `server/app/services/agentic/action_journal.py:17`; `server/app/services/agentic/persistence.py:1058`, `:1105`.

### 20.14. Human Wait, Approval Và Tiếp Tục Cùng Actor

`wait_for_tasks` chờ máy; `{"action":"wait","content":"Bạn muốn ưu tiên tiêu chí nào?"}` hỏi người. Worker hỏi người tạo task waiting_human, không tự tạo root wait có thể resume. Root chỉ được gắn `actor-wait:v1` khi checkpoint đủ điều kiện và finalizer commit câu hỏi.

Clarification checkpoint cần root actor/lead quiescent: không child/task dở, mọi task scheduler đều completed, không media/Study/file staging thuộc trường hợp bị loại, không edit-reprocess, web pack hay image flow. Giới hạn là tối đa ba continuation, checkpoint 256 KiB, TTL clarification 24 giờ. Nếu lead hỏi lúc task dở, scheduler pause phần còn lại thành deferred; thông thường phải tiếp nối bằng lượt mới thay vì hứa resume cùng checkpoint.

Reply qua `POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply`:

```json
{
  "expected_revision": 1,
  "idempotency_key": "70000000-0000-4000-8000-000000000001",
  "content": "Ưu tiên an toàn dữ liệu, sau đó mới đến tốc độ."
}
```

Server kiểm owner, membership, revision, TTL, checkpoint/engine hash, câu hỏi và branch mới nhất, nguồn và guardrails. Reply commit thành `resume_queued` trước khi gửi Celery. Broker lỗi chỉ được thử giao lại khi chưa claim; worker claim độc quyền rồi restore cùng root/actor, history, board và usage. Gửi lại reply không gia hạn TTL. Thời gian người dùng chờ không cộng active processing; phần đã dùng không reset.

Approval là nhánh khác, chỉ Study/file đã có grant và yêu cầu tường minh, payload/model/sources bị khóa. Ví dụ action:

```json
{
  "action": "request_approval",
  "tool": "create_text_file:v1",
  "arguments": {"filename":"ket-luan.md","content":"# Kết luận\nBản nháp cần duyệt."},
  "content": "Bạn duyệt nội dung tệp Markdown này trước khi tạo chứ?"
}
```

Decision gửi `/wait/{wait_id}/decision` với `expected_revision`, UUID `idempotency_key`, `expected_action_hash` lấy từ proposed action và `decision:"approve"` hoặc `"reject"`. Không gửi hash tự đoán. Approval TTL theo settings, không mặc định đồng nhất 24 giờ. Worker tiếp tục chạy đúng frozen tool trước model action tiếp; reject chặn tool xuyên root, không né bằng peer hoặc payload khác. Approval không cấp exec/HTTP/MCP hay quyền mới.

Đối chiếu: `server/app/services/agentic/actor_wait.py:24`, `:40`, `:62`, `:151`, `:248`, `:319`, `:355`; `server/app/services/agentic/actor_approval.py:23`, `:96`; `server/app/api/v1/agent_runs.py:219`; `server/app/queue/tasks/agentic.py:191`.

### 20.15. Stop, Safeguards Và Cách Kết Luận Từ Audit

`POST /api/v1/agent-runs/{run_id}/stop` khóa root, kiểm lại owner/membership/room rồi đóng child còn mở và root cùng transaction. Publication dùng cùng thứ tự khóa nên kết quả muộn không được vượt qua Stop đã commit. Task completed có receipt vẫn được giữ; task/attempt đang mở được đóng. Controller cancel và await worker futures, không chỉ ngừng vẽ spinner.

Đứt stream cũng hủy task drive trong cleanup; revoke hoặc đổi cấu hình bị chặn ở dispatch/publication. Tuy vậy Stop không bảo đảm provider ngoài đã hủy tính toán hay hoàn tiền. Một remote call đang bay có thể kết thúc ở bên ngoài, nhưng không được công bố sau fence. Khi root đã biết, client cần Stop ACK; chỉ đóng kết nối không thay thế chứng cứ server đã nhận lệnh.

Wait bị hết hạn, supersede, fail hoặc Stop phải bỏ checkpoint riêng và đồng bộ question metadata/public contract. Nhánh mới chỉ retire wait pending hoặc queued chưa claim; reply hợp lệ là anchor hiện tại, không tự làm chính mình superseded. Đừng đánh đồng event tên completed với người dùng đã nhận đủ sản phẩm: `public-run:v1` còn phân biệt answer, needs-input và budget handoff.

Kết quả audit: hai sơ đồ mô tả đúng xương sống actor loop và shared task team, nhưng là component view, không phải call stack hay bảo đảm mọi trường hợp. Ba giới hạn quan trọng là legacy parser không đồng nghĩa action đang được quảng bá; lỗi scope có thể dừng toàn root; durable task metadata không đồng nghĩa durable autonomous execution. Source có test kiểm dependency sớm, claim cạnh tranh, result/outbox rollback, isolation history và recovery attempt mới. Chương này chỉ đọc các assertion đó, không tuyên bố chúng đã chạy hoặc provider thật đã đạt.

Đối chiếu cuối: `server/app/services/agentic/lifecycle.py:1`, `:60`; `server/app/services/agentic/team_scheduler.py:272`, `:292`; `server/app/services/agentic/actor_execution.py:1461`; `server/app/services/agentic/actor_wait.py:436`, `:476`; `server/app/schemas/run_contract.py:13`; `server/tests/agentic/test_team_task_store.py:85`, `:143`, `:196`, `:327`, `:478`; `server/tests/agentic/test_independent_actors.py:309`; `server/tests/agentic/test_actor_recovery.py:183`.

<a id="chuong-21"></a>
## 21. Sổ Tay, Study Và Quyết Định Học Tập Từng Bước

### 21.1. Cách Đọc Kiến Trúc Và Phạm Vi Đã Kiểm Chứng

Ba phần liên quan nhưng không đồng nhất: **Notebook** lưu trang và trao đổi theo trang; **Study** tạo học liệu bằng tác vụ nền; **Learning** mở học liệu, ghi nhận luyện tập và trình bày hồ sơ. Một câu trả lời Notebook không mặc nhiên là bài kiểm tra; một tệp PDF không phải học liệu tương tác; đánh dấu đã đọc không chứng minh thành thạo.

Chương đối chiếu mã nguồn hiện tại ngày 26/11/2026 với `docs/uml/09_study_tasks_full_flow.puml` và `docs/uml/surfaces/04_notebook_assistant_architecture.puml`. Đây là kiểm chứng tĩnh, không chạy AI, worker, migration hay thao tác cơ sở dữ liệu. Các kiểm thử được dẫn là đặc tả đối chứng đã đọc, không phải kết quả chạy mới. Không suy diễn mã nguồn thành trạng thái triển khai hoặc chất lượng nhà cung cấp.

Sơ đồ Study mang tiêu đề rà soát 26/10 nhưng đã được bổ sung về sau. Có ba điểm cần sửa trong cách hiểu: tuyến `/transformations` hiện chuyển sang `/chat?...&study=1`; khối K nói model chỉ định không chuyển ngầm, trong khi `_call_llm()` có ngoại lệ quota/model ngừng hỗ trợ; chú giải “mọi generation đều là Job” chỉ đúng luồng durable đang mô tả, không bao trùm các API đồng bộ còn tồn tại.

**Đối chiếu:** [App.tsx:59](../../fe/src/App.tsx#L59), `LegacyStudyRedirect`; [workspaceModel.ts:25](../../fe/src/lib/workspaceModel.ts#L25), `studyChatUrl`; [study.py:406](../../server/app/api/v1/study.py#L406), `create_quiz`, `generate_artifact`.

### 21.2. Trang, Bản Nháp Và Hội Thoại Là Ba Danh Tính Khác Nhau

Người mới có thể hình dung trang như tài liệu đang soạn, thread như cuộc trao đổi về tài liệu đó. Trang đã lưu có `page_key=note-{fact_id}`, thuộc `MemoriEntityFact` loại `study`, đúng người sở hữu và workspace. Trang chưa lưu dùng `draft-{UUID}`. Chuỗi khóa đúng định dạng không thay thế kiểm tra quyền: `authorize()` còn kiểm tài khoản, refresh session chưa thu hồi/hết hạn, workspace và thành viên.

Một trang lưu có thể chứa nhiều thread độc lập. Không truyền `thread_id` nghĩa là thread mặc định tương thích dữ liệu cũ; truyền ID thì phải đúng owner/workspace/page. Mỗi thread có revision, reset marker, lượt trao đổi và summary riêng. `create_thread()` dùng UUID xác định từ khóa yêu cầu, giới hạn kiểm tra 100 hội thoại/trang; danh sách phân trang tối đa 50. Đổi thread xác nhận bỏ câu hỏi/ảnh chưa gửi, không thay nội dung trang.

Khi bấm Lưu bản nháp, `NotebookNotes.save()` lấy revision rồi gọi `promote`. Payload chứa nội dung, SHA256, UUID idempotency và `confirmed=true`. `NotebookPageService.promote()` khóa trang, kiểm hash/revision, tạo study fact, chuyển các thread và binding tệp sang khóa note trong cùng transaction. Receipt giữ nguyên danh tính lượt; gọi lại cùng khóa/hash trả trang cũ. Draft đã chuyển bị chặn bằng `DRAFT_PROMOTED`, tránh tách lịch sử thành hai nơi. Đây là promotion tường minh, không tự lưu chỉ vì hỏi trợ lý.

**Đối chiếu:** [notebook_assistant_service.py:117](../../server/app/services/study/notebook_assistant_service.py#L117), `authorize`, `_thread`; [notebook_workspace.py:54](../../server/app/services/study/notebook_workspace.py#L54), `create_thread`; [notebook_page_state.py:32](../../server/app/services/study/notebook_page_state.py#L32), `promote`; [NotebookNotes.tsx:129](../../fe/src/components/notebook/NotebookNotes.tsx#L129), `save`.

### 21.3. Anchor Liên Kết Hội Thoại Với Đoạn Văn, Không Cấp Quyền Sửa

Anchor trả lời câu hỏi “cuộc trao đổi này nói về đoạn nào?”. `NoteThreadAnchor.bind()` yêu cầu trang đã lưu, nội dung editor bằng bản lưu, selection xuất hiện duy nhất. Nó gửi `thread_id`, revision của **page state**, hash toàn trang, `block_id` UUID, `start/end` theo Unicode codepoint và nguyên văn đoạn chọn. Frontend dùng `Array.from()` chuyển offset JavaScript sang codepoint tương thích phép cắt chuỗi Python.

Backend kiểm hash và `page.content[start:end] == text`, rồi cập nhật `anchors_json` theo thread. Một trang được kiểm giới hạn 100 anchor; ghi lại cùng anchor là idempotent. Revision anchor khác revision hội thoại: không dùng số vừa nhận sau gửi tin để đoán version anchor.

`locate_anchor()` tìm nguyên văn: không thấy trả `deleted_or_changed`; thấy nhiều lần trả `ambiguous`; đúng một lần trả `current` với offset mới. Ví dụ đoạn “Học truy hồi chủ động” chuyển xuống cuối trang vẫn tìm được; sao chép thêm lần nữa khiến vị trí mơ hồ; sửa một chữ khiến anchor không còn khớp. Không fuzzy matching, không đoán đoạn thay thế. `block_id` không có nghĩa toàn cây BlockNote được lưu với persistent block identity. Anchor cũng không tự trở thành selection của lượt hỏi: selection vẫn là trường gửi riêng.

**Đối chiếu:** [NoteThreadAnchor.tsx:23](../../fe/src/components/notebook/NoteThreadAnchor.tsx#L23), `bind`; [notebook_page_state.py:10](../../server/app/services/study/notebook_page_state.py#L10), `locate_anchor`, `anchor`; kiểm thử `test_exact_anchor_moves_but_never_guesses` trong [test_surface_workflows.py:31](../cleanup/ARCHIVE.md#unavailable-0e654f30a8b88a51).

### 21.4. Một Lượt Hỏi Notebook: Trường Dữ Liệu, Context Và Evidence

`NotebookAssistantSend` cấm trường thừa. Hợp đồng gồm workspace/thread, câu hỏi tối đa 900 ký tự, trang 60.000, selection 20.000, model, ngôn ngữ `vi/en`, revision kỳ vọng, khóa idempotency và tối đa 20 document ID không trùng. Ảnh cần đồng bộ cờ/data/MIME; bộ kiểm tra chung nhận JPEG/PNG/WebP/GIF, kiểm base64 và chữ ký, dung lượng mặc định 10 MiB nhưng cấu hình được.

**Context** giúp hiểu điều đang soạn, không phải bằng chứng độc lập. `_prompt()` đưa question/page/selection qua guardrails, đóng gói trang và selection thành dữ liệu không đáng tin. `_context()` xét tối đa 256 cặp lượt cùng thread; selector chọn tối đa tám cặp gần và bốn cặp cũ theo budget byte `recent=10000`, `episode=6000`, `summary=4000`, mỗi item cộng 128 byte overhead. Không giữ nửa cặp. Rolling summary là đoạn trích gốc, không nhờ model bịa tóm tắt: tối đa hai đoạn/lượt, 64 mục và 24.000 byte tổng với overhead được tính trong `advance_summary()`.

**Evidence** có nguồn, quyền, locator và hash. `document_ids=[]` giữ page-only, không mở toàn thư viện. Khi chọn nguồn, `retrieve_sources()` gọi `search_lexical_evidence:v2`, top 6, kiểm Document/Chunk; nguồn Notebook còn chấp nhận `INDEXED`. Ảnh upload được `observe()` chuyển thành mô tả quan sát qua cùng model/runtime/budget, không fetch URL tùy ý. Raw ảnh cũ không đưa lại vào model; dependency ảnh vẫn kiểm theo thread. Backend có lưu attachment cho history, vì vậy không hiểu cờ provenance `raw_image_persisted=False` của observation là toàn Notebook không lưu ảnh.

Trang/history không tự được cấp citation. Nguồn đổi hash, bị xóa hoặc mất quyền làm answer phụ thuộc bị ẩn khi đọc history và bị loại khỏi recall.

**Đối chiếu:** [notebook_assistant.py:24](../../server/app/schemas/notebook_assistant.py#L24), `NotebookAssistantSend`; [notebook_assistant_service.py:300](../../server/app/services/study/notebook_assistant_service.py#L300), `_context`, `_prompt`; [notebook_context.py:37](../../server/app/services/study/notebook_context.py#L37), `summary_item`, `advance_summary`; [notebook_evidence.py:30](../../server/app/services/study/notebook_evidence.py#L30), `retrieve_sources`, `validate_receipt`; [notebook_vision.py:14](../../server/app/services/study/notebook_vision.py#L14), `observe`.

### 21.5. Publication, CAS, Stop, Sửa Trang Và Tệp

`send()` lấy advisory transaction lock theo owner/workspace/page; các thread độc lập context nhưng thao tác ghi trên cùng trang vẫn tuần tự. Read dùng shared lock; thử sáu lần, cách 50 ms, rồi `THREAD_BUSY`. Admission kiểm revision và receipt trước AI. Cùng khóa khác request trả `IDEMPOTENCY_MISMATCH`; receipt sau reset không được replay. CAS, tức so-sánh phiên bản trước ghi, ngăn hai cửa sổ cùng dùng revision cũ ghi đè nhau.

`TurnRuntime` giới hạn tổng 32.000 input token, 10.000 output token, năm bước hoặc sáu khi có ảnh, 180 giây; draft completion riêng tối đa 4.096 output token. Vision/review cùng budget. Sau sinh, `review_answer()` và output guardrails chạy; trước commit kiểm lại session, nguồn và dependency dưới khóa. Transaction lưu cặp hỏi/đáp, tăng revision, page hash, evidence, context usage, summary và metadata tệp. SSE chỉ phát answer sau commit, theo thứ tự metadata/token/saved/done; progress có thể đến trước. Không phải token nhà cung cấp được công bố ngay.

Stop của `NoteCompanionSession` gọi `AbortController.abort()`: hủy chờ tại client, không có durable Stop endpoint kiểu Agent. Server nhận disconnect, kiểm cancellation trước commit và rollback; nếu commit đã xong, GET history hòa giải kết quả. Nhà cung cấp có thể tiếp tục xử lý. Không tự POST lại sau F5/lỗi. Reset dùng revision, xóa nội dung lượt/ảnh/summary/proposal và hàng `generated_document` cùng thread; giữ trang và thread khác, không khẳng định xóa mọi byte vật lý của storage.

Insert/Copy/Export là ba hành động reply hiện hành. Insert đổi bản editor khi người dùng chọn; trang đổi hash cần xác nhận lại. Lưu tay gửi `expected_content_hash`; API kiểm khi trường này có mặt, không phải mọi client legacy đều bắt buộc CAS. Tệp native MD/TXT/CSV/JSON/DOCX/XLSX/PDF/PPTX bám saved turn và thread thực; `export_source()` kiểm lại nguồn/reset. Menu “tệp của trang” lọc theo page, có thể gồm nhiều thread; lineage xuất/reset vẫn theo thread. Native export không dùng queue media hay chạy script model.

**Đối chiếu:** [notebook_assistant_service.py:460](../../server/app/services/study/notebook_assistant_service.py#L460), `send`, `reset`; [notebook_assistant.py:186](../../server/app/api/v1/notebook_assistant.py#L186), `send`, `_NotebookStream`; [NoteCompanion.tsx:163](../../fe/src/components/notebook/NoteCompanion.tsx#L163), `send`, `stop`, `requestInsert`; [memori.py:962](../../server/app/api/v1/memori.py#L962), `update_fact_content`; [document_file_repository.py:88](../../server/app/services/study/document_file_repository.py#L88), `export_source`, `list_generated_files`.

### 21.6. Hồ Sơ Học Tập Và Công Thức Mastery Thực Sự

`LearnerProfileService.load()` chỉ đọc dữ liệu đúng user/workspace: mastery snapshot, 200 observation gần nhất, mục tiêu active, quiz/deck và context giới hạn. Truy vấn riêng mọi canonical `source_id` tránh nhập lại legacy ngoài cửa sổ 200. Legacy quiz chỉ nhận tối đa 20 attempt cuối có score/total nguyên hợp lệ, thời gian có timezone, không tương lai, không assistance. Không lấy hội thoại dài làm điểm.

`_record_learning_observation()` khóa theo user/workspace/concept và chống trùng khóa. Với `s=clamp(score,0,1)`, snapshot đầu là `m=s`, `n=1`, `c=0,2`. Lần sau:

```text
m_new = round((m_old*n + s)/(n+1), 4)
n_new = n+1
c_new = round(min(1, n_new/5), 4)
correct_count += int(s >= 0.7)
```

Dù version tên `weighted-observation:v1`, đường ghi này dùng weight 1 và trung bình theo số observation. `correct_count` đếm observation vượt ngưỡng, không phải tổng câu đúng. Khi đọc canonical snapshot, `estimate_mastery()` làm trơn:

```text
M = round((clamp(m,0,1)*max(n,0)+1)/(max(n,0)+2), 4)
```

Ví dụ hai quiz cùng concept đạt 3/5 và 4/5: snapshot lần lượt `0,6`, `0,7`; `n=2`, confidence `0,4`, correct_count `1`. Hồ sơ trả `M=(0,7*2+1)/4=0,6`, không phải `0,7`. Đây là làm trơn Beta(1,1), không xác suất thành thạo đã hiệu chuẩn.

Concept chưa có snapshot được gộp signal: `M=(sum(score_i*weight_i)+1)/(sum(weight_i)+2)`, confidence `min(1,sum(weight_i)/5)`. Không làm trơn lần hai cho nhánh này. Nếu trộn legacy vào canonical, mã ghép trung bình với prior weight `max(1,n)`, cộng số legacy vào attempts, rồi mới smoothing canonical. Profile confidence là trung bình confidence các concept, không trọng số. Quiz thường dùng tiêu đề bộ làm concept; flashcard dùng mặt trước, nên không mặc nhiên có ontology kỹ năng chuẩn hóa.

**Đối chiếu:** [study_practice_service.py:119](../../server/app/services/study/study_practice_service.py#L119), `_record_learning_observation`; [profile_service.py:87](../../server/app/services/learner/profile_service.py#L87), `estimate_mastery`, `load`, `concept_key`, `quiz_trend`.

### 21.7. Chọn Học Gì Tiếp: Điều Kiện, Xếp Hạng Và Ví Dụ

`LearningDecisionPolicy.requires_decision()` nhận diện yêu cầu tiến độ, điểm yếu, lịch ôn bằng luật văn bản. `evidence_scope()` phân biệt nguồn chọn, toàn kho và learner-only. Agent gọi `get_learner_profile:v1`, rồi chọn rank hoặc diagnose; đây không phải model tự đoán mastery từ giọng văn.

Ranker v11 yêu cầu profile confidence ít nhất `0,4` và concept **liên quan mục tiêu** có ít nhất hai observation, confidence `>=0,4`, source ID không rỗng. Hồ sơ tốt nhưng khác chủ đề vẫn chẩn đoán. Tính liên quan là heuristic token/cụm từ; câu hỏi chung ngắn có thể dùng toàn profile. Khi có concept chủ đề hợp lệ, ưu tiên bỏ tên activity chung và tiêu đề kết thúc dấu hỏi; nếu không có, vẫn fallback danh sách reliable.

Với `M` mastery đã đọc, `C` confidence concept, `D=1` khi `next_review_at<=now`, công thức là:

```text
priority = min(1, 0.65*(1-M) + 0.20*(1-C) + 0.15*D)
expected_benefit = min(1, 0.35 + 0.55*(1-M))
decision_confidence = min(0.95, 0.35 + 0.60*min(profile_confidence,C))
```

Ví dụ `M=0,6`, `C=0,4`, profile confidence `0,6`, chưa đến hạn: priority `0,38`, benefit `0,57`, decision confidence `0,59`. Đến hạn cộng thành `0,53`, action `REVIEW_FLASHCARDS`. Chưa đến hạn: `M<0,55` chọn `REVIEW_CONCEPT`, còn lại `PRACTICE_QUIZ`. Difficulty foundation nếu `<0,45`, standard nếu `<0,8`, ngoài ra advanced. Benefit là điểm heuristic, không mức tăng điểm dự báo đã đo.

Rank tối đa ba concept, hòa điểm theo tên. Yêu cầu kế hoạch chèn `CREATE_STUDY_PLAN` trước, cộng priority tối đa `0,05`, cần approval; không tự tạo Study Job. Phút lấy nhỏ nhất giữa giới hạn goal và số phút trong câu hỏi, chặn 1..180, mặc định 25. Diagnose tối đa 20 phút: không concept thì confidence `0,45`; có concept yếu bằng chứng thì `min(0,8,0,4+0,4*profile_confidence)`. Agent thay source IDs bằng assessment Evidence có provenance; manual approval đánh dấu cần duyệt.

**Đối chiếu:** [decision_engine.py:141](../../server/app/services/learner/decision_engine.py#L141), `rank`, `diagnose`, `_minutes`, `is_reliable_concept`; [policy.py:27](../../server/app/services/learner/policy.py#L27), `requires_decision`, `evidence_scope`; [learning_decision_agent.py:35](../../server/app/services/agents/learning_decision_agent.py#L35), `decide`, `_profile_evidence`.

### 21.8. Study A-E: Mở Giao Diện, Chọn Nguồn Và Chụp Yêu Cầu

**A - Initialize/hydrate.** Component `Transformations` vẫn tồn tại trong StudyDock của Chat/Learning. Nó hiển thị cache rồi revalidate documents, categories, quiz, deck, artifact, models và 30 run. Đổi workspace bỏ response cũ; cache/busy của tác vụ tạo thuộc workspace xuất phát. Chat tool thành công invalidates cache; đường Chat tạo khóa `chat-study-{digest}` từ user/workspace/conversation/arguments/client request.

**B - Source policy.** Lọc category chỉ đổi danh sách, không chọn tài liệu. UI Study nhận `READY`, `READY_BASIC`, `READY_ENRICHED`; manual tối đa 60.000 ký tự; cho manual-only, documents hoặc mixed. So sánh cần hai document, không coi manual là document thứ hai.

**C - Task policy.** Có 16 loại: summary, study_guide, key_concepts, faq; quiz, flashcards, mock_exam, case_study; mind_map, canvas_board, compare_sources, annotated_reading, audio_script, five_min_lesson; study_plan, exam_outline. Ngôn ngữ đầu ra độc lập locale. UI quiz 3..20, flashcard 3..30; Notebook mock exam kiểm trắc nghiệm 1..30, tự luận 1..10, tổng không quá 30. Schema durable có count 3..30 và essay tối đa 30: giới hạn frontend/backend không hoàn toàn giống nhau.

**D - Model.** Chọn model văn bản không chọn model ảnh. `_call_llm()` thử model chỉ định; chỉ khi thông báo khớp quota/429 hoặc stale/retired model mới gọi Auto một lần. Lỗi khác truyền lên; không mô tả là failover mọi lỗi hay tuyệt đối không fallback.

**E - Snapshot.** Trước gửi, UI kiểm nguồn/model, chụp action, prompt, count, IDs/text, language/model và khóa yêu cầu, tạo pending card. `NoteStudyTasks.prepare/create` chụp cả trang, không tự lấy selection, và khởi tạo Study riêng với receipt riêng.

**Đối chiếu:** [Transformations.tsx:611](../../fe/src/routes/Transformations.tsx#L611), `loadInitialData`, `runTransformation`; [NoteStudyTasks.tsx:53](../../fe/src/components/notebook/NoteStudyTasks.tsx#L53), `prepare`, `create`; [study_practice_service.py:1306](../../server/app/services/study/study_practice_service.py#L1306), `_call_llm`; [study.py:108](../../server/app/schemas/study.py#L108), `CreateStudyTransformationRunRequest`.

### 21.9. Study F-I: Quyền, Job, Worker Và Điểm Hủy

**F - Auth/request.** `create_transformation_run()` xác thực JWT, resolve workspace, kiểm membership, schema và loại tác vụ. Capacity kiểm số run active: bốn/user toàn hệ thống, 20/workspace; vượt trả 429, lỗi nội dung 422. Đây là kiểm đếm admission, không phải chứng minh hard cap dưới mọi race đồng thời.

**G - Durable idempotency.** Job loại `TRANSFORMATION` lưu config, trace, request fingerprint, trạng thái `QUEUED`, attempt 0, max_attempts 2. Cùng workspace/user/key trả Job cũ nếu fingerprint khớp, bỏ riêng `parent_trace_id` khỏi fingerprint. Replay kiểm lại nguồn. Khác công việc bị từ chối, không thay config. Nếu không manual lẫn IDs, service snapshot tối đa 100 tài liệu ready mới nhất: khác UI yêu cầu chọn nguồn và khác Notebook page-only.

Commit Job trước enqueue. `dispatch_pending()` giữ trạng thái pending khi broker lỗi, backoff `min(300,2^min(attempts,8))` giây; đây là retry giao việc, không tự gọi lại model. Unique constraint bảo vệ yêu cầu trùng, không đảm bảo exactly-once nhà cung cấp.

**H - Worker.** `_process_study_transformation()` dùng advisory lock theo run, bỏ delivery trùng đang chạy/terminal, kiểm owner active và vào `study_user_ai_scope`. `execute()` tăng attempt, RUNNING/initializing 5%. Checkpoint output còn hợp lệ thì resume validation, không retrieval/generation lại; thiếu checkpoint mới sinh.

**I - Cooperative cancellation.** Worker refresh Job trước các giai đoạn và từng shot. CANCELED dừng workflow; exception cleanup xóa output đang giữ khi nhận hủy. Không ngắt cứng tức thì request provider đang chạy. Checkpoint giảm sinh lặp sau lỗi nhưng không cứu được mọi khoảng crash trước khi lưu.

**Đối chiếu:** [study_transformation_service.py:67](../../server/app/services/study/study_transformation_service.py#L67), `create_run`, `dispatch_pending`, `execute`, `_check_not_canceled`; [study.py:50](../../server/app/queue/tasks/study.py#L50), `_process_study_transformation`.

### 21.10. Study J-L: Retrieval, Sinh Nội Dung Và Render Contract

**J - Context.** Manual cắt 18.000 ký tự; manual-only trả ngay, không truy hồi. Nhánh document gọi HybridRetriever, RRF, `enable_hyde=False`, query tối đa 2.000; bỏ chunk UUID zero và kiểm whitelist. Chunk serialize tối đa 1.800 ký tự; gói cuối tối đa 22.000. Khi rỗng/lỗi, rollback rồi truy vấn chunk ready: ưu tiên topic nếu có, nếu không phân bổ mỗi document `max(2,limit//số_document)`, cuối cùng cắt theo limit. “Balanced” không bảo đảm mọi nguồn đều có chỗ khi quá nhiều.

Một khác biệt chưa thể bỏ qua trong sơ đồ: nhánh không manual-only còn gọi `MemoriRecall.search_facts(memory_type='study', entity_id=user)` nếu có query/user. Vì vậy context có thể gồm study notebook, không chỉ IDs đã chọn. `source_chunks_json` vẫn là chunk tài liệu, không đồng nhất với toàn prompt; comparison cố ý truyền `query=None`, nên không vào nhánh recall theo query này.

**K - Generation.** System contract thuộc backend; user_preferences, source_material và previous_output là JSON không đáng tin. Quiz/flashcard yêu cầu JSON; Auto lỗi có fallback xác định, model chỉ định lỗi sau cơ chế `_call_llm` thì không tự dùng fallback đó. Artifact thường tối đa 4.800 output token. Lesson tạo outline bảy chủ đề rồi bảy scene riêng, mỗi call 1.000 token: tổng allowance 8.000, không phải tám lần gọi luôn đủ thành công. Mỗi scene 40 giây, VI yêu cầu 115..135 âm tiết cách trắng, EN 85..105 từ; lưu provider/model từng call.

**L - Persist/render.** Quiz vào `StudyQuizSet`, thẻ vào `StudyFlashcardDeck`, loại khác vào `StudyArtifact`. `_build_render_payload()` version 8 chuyển Markdown thành nodes, columns, matrix, annotations, podcast turns, plan days, outline topics, lesson scenes, mock exam answers hoặc case/FAQ. Lưu output và checkpoint chưa đồng nghĩa Job DONE.

**Đối chiếu:** [study_practice_service.py:857](../../server/app/services/study/study_practice_service.py#L857), `_build_context`, `_collect_source_chunks`; [study_practice_service.py:506](../../server/app/services/study/study_practice_service.py#L506), `_generate_lesson_content`; [study_practice_service.py:1552](../../server/app/services/study/study_practice_service.py#L1552), `_build_render_payload`.

### 21.11. Study M-N: Quality Gate Và Công Thức Không Nên Diễn Giải Quá Mức

**M - Validate/correct.** `StudyArtifactQualityService` kiểm cấu trúc theo loại: quiz bốn lựa chọn khác nhau và answer index hợp lệ; thẻ đủ hai mặt, không trùng front; Markdown có payload, tối thiểu 120 ký tự và mục bắt buộc. Plan cần ba ngày, duration dương; annotated reading cần hai cặp trích/chú giải; podcast cần hai speaker; lesson 6..8 scene, đủ lời dẫn/ngôn ngữ.

Mind map cần một root và ít nhất ba nhánh chính; canvas cần hai cột không rỗng; comparison có ít nhất ba header và ba tiêu chí. Podcast cần ít nhất bốn turn; FAQ có ba mục đủ question/hint/answer/explanation/example. Với lesson, số đơn vị cách trắng toàn bài phải `>= max(480, 2*total_seconds)`; từng scene phải `>= int(1.6*duration_seconds)`. Bảy scene 40 giây đòi ít nhất 560 đơn vị toàn bài và 64 mỗi scene. Đây là kiểm độ dài ước lượng, không đo speech thực; tiếng Việt đang đếm theo khoảng trắng, không bộ tách từ ngôn ngữ học.

Với tập token đã chuẩn hóa, overlap mỗi section là `|section_tokens giao chunk_tokens|/max(1,|section_tokens|)`. Chọn chunk lớn nhất; dưới `0,03` không gắn nguồn. Nếu có chunks, `coverage=số_section_supported/số_section_mapped`, `O` là overlap trung bình của phần supported:

```text
G = min(1, 0.65*coverage + 0.35*min(1, 3*O))
Q = round(0.40*S + 0.35*G + 0.25*C, 4)
```

Ví dụ 4 section, 3 supported, `O=0,2`: `G=0,6975`; `S=C=1` cho `Q=0,8941`. Có failure vẫn fail; không failure nhưng warning hoặc `Q<0,7` là warning; `Q<0,45` fail. Không có source chunks thì G được đặt 1 và semantic review có thể skipped: **không có nghĩa manual content đã được xác minh**.

Semantic checks tách biệt: faithfulness heuristic, token grounding, FactChecker kiểm phép tính số trong answer, không tự chứng nhận mọi con số khớp nguồn. Ngưỡng critical ban đầu `0,2`, sau correction `0,12`. Khi cần, review nguồn gốc yêu cầu verdict đủ mọi unit và quote/index hợp lệ; review pass không miễn lỗi numerical. Fail gây xóa output/checkpoint, regenerate một lần; lesson còn structural fallback bảy đoạn nguồn đủ dài, dịch có bảo toàn số và kiểm lại. Không lặp vô hạn hoặc bảo đảm luôn có kết quả.

**N - Metadata.** Lưu requested model riêng actual provider/model, trace/run ID, deterministic/semantic quality, evidence_map và citation_map theo unit. Citation deduplicate không biến overlap thành kiểm chứng ngữ nghĩa.

**Đối chiếu:** [study_quality_service.py:425](../../server/app/services/study/study_quality_service.py#L425), `_report`, `_evidence_map`, `_evidence_score`; [study_transformation_service.py:943](../../server/app/services/study/study_transformation_service.py#L943), `_run_semantic_quality`, `_review_source_support`, `_semantic_failures`, `_attach_runtime_metadata`.

### 21.12. Study O-P: Ảnh Bài Giảng Và Hoàn Tất Job

**O - Visuals.** Lesson dựng mặc định 15 shot, cấu hình chặn 15..20. `lesson_shot_counts(7,15)` trả `[3,2,2,2,2,2,2]`. `narration_parts()` chia ưu tiên câu rồi mệnh đề, fallback theo từ, giữ nguyên lời dẫn. Storyboard v14 xử lý nhóm tối đa năm shot, có một correction hữu hạn; slide labels được giải từ nguồn, không để model ảnh tự viết công thức.

Model ảnh chọn riêng qua `STUDY_LESSON_IMAGE_PROVIDER`, mặc định `auto-image`; explicit image route giữ pinned. AI layer phải vượt Tesseract eng+vie: ít hơn ba từ nhận diện mức thấp, không strong word và không notation. Chỉ sau đó renderer ghép typography có kiểm soát thành PNG 1280x720. OCR thiếu thì fail closed. Native reference edit khi đủ điều kiện phải giữ mean RGB error `<=0,08` và layout hash distance `<=0,12`. Các proxy này không xác minh khoa học hay thẩm mỹ.

Shot chỉ tái dùng khi prompt hash và policy hiện tại khớp. Sinh ngoài row lock, sau đó khóa/refresh, kiểm script revision và merge manifest. Lỗi giữ checkpoint/shot hoàn thành, `visual_status=partial`, Job ERROR; retry có thể làm tiếp phần thiếu.

**P - Finalize.** Khi hoàn tất, lưu result reference, DONE/completed/100%, finished time và notification người tạo nếu membership còn hợp lệ. ERROR cũng có notification; queued/retry/canceled không. DONE chứng minh workflow kết thúc theo contract, không chứng minh người học đã hiểu hoặc MP4 đã render.

**Đối chiếu:** [study_lesson_shots.py:11](../../server/app/services/study/study_lesson_shots.py#L11), `lesson_shot_counts`, `narration_parts`; [study_visual_service.py:373](../../server/app/services/study/study_visual_service.py#L373), `generate_lesson_shot`, `_check_image_text`, `_reference_edit_fidelity`; [study_transformation_service.py:414](../../server/app/services/study/study_transformation_service.py#L414), `execute`.

### 21.13. Study Q-R: Polling, Khôi Phục, Hủy Và Retry

**Q - Reconciliation.** Transformations có timer hai giây nhưng không fetch vô điều kiện: tab ẩn bỏ tick, poll trước chưa xong bỏ tick, không active run thì throttle 15 giây. Response sai workspace bị bỏ. DONE mới khiến reload output, ERROR giữ lỗi; các tập ID chặn toast lặp. Refresh chỉ GET trạng thái, không tự sinh lại AI. Durable Job tồn tại ngoài vòng đời component; thẻ theo dõi Notebook giữ tham chiếu trong sessionStorage không phải nơi thực thi công việc.

**R - Controls.** Cancel kiểm owner/membership, revoke Celery với `terminate=False`, đặt CANCELED. Retry chỉ ERROR và `attempt<max_attempts`, mặc định hai lần thực thi, không phải hai retry cộng lần đầu. Nó đặt QUEUED/retry_queued, xóa task ID, commit rồi dispatch; không đặt RETRYING cho người dùng retry. Xóa run chỉ terminal, không đồng nghĩa xóa học liệu kết quả. Bulk delete tối đa 100 mục hỗn hợp, kiểm từng owner/workspace và từ chối active run chưa hủy.

Ví dụ lesson lỗi shot thứ 10: retry hợp lệ dùng output checkpoint, kiểm chất lượng lại, tái dùng shot đúng hash/policy; nếu kịch bản hoặc policy đổi, shot cũ không đủ điều kiện. Đây không phải cơ chế bỏ quality gate để cố hoàn tất.

**Đối chiếu:** [Transformations.tsx:900](../../fe/src/routes/Transformations.tsx#L900), polling effect, `syncTransformationRuns`; [study_transformation_service.py:264](../../server/app/services/study/study_transformation_service.py#L264), `cancel`, `retry`, `delete_run`; [study.py:637](../../server/app/api/v1/study.py#L637), `bulk_delete_study_results`.

### 21.14. Study S: Học Ngay, Chấm Bài, Ôn Thẻ Và Xuất Media

Quiz gửi mảng answers theo thứ tự, số nguyên strict hoặc null và khóa idempotency. `record_quiz_attempt()` khóa/refresh row, dùng answer key lưu trên server; client score/total không là nguồn chấm. Sai count/index/type bị từ chối; null được 0. Lưu attempt tối đa 20 bản gần, cập nhật last/best và observation một lần cho attempt độc lập. Cùng key đổi answers bị lỗi. Đây không phải proctoring; score của quiz không được gán cho mock exam Markdown.

Flashcard Known tạo signal `1`, Review `0,25`. Known đầu có interval một ngày; Known tiếp dùng `max(1, round(interval * 2.2))`; Review đưa interval 0, đến hạn ngay. Chuỗi Known có thể là `1, 2, 4, 9` ngày. Reset xóa lịch/status thẻ và `next_review_at` mastery liên quan, không xóa observation hay đặt mastery về 0. Thiếu card ID trả 404.

`ArtifactViewer` mở sơ đồ, ma trận, chú giải, kế hoạch, lesson, case hoặc FAQ theo payload. Plan checkboxes, outline tự đánh dấu, case response/hints/rubric, mock exam nộp rồi hiện key là progress/engagement, không tự tạo observation chấm độc lập. `artifactLearningState()` phân biệt not_started/in_progress/completed; “Đã học” là self-report.

Lưu vào Notebook khóa output cùng `notebook_saved`, tạo study fact một lần rồi queue enrichment sau commit. Đáng chú ý, nội dung note lấy `payload.title/content`, không dựng lại nguyên bản server; không coi thao tác này là receipt bất biến của output.

Xuất media là lifecycle khác: Markdown sẵn ngay; podcast/lesson qua export Job, queued/processing/completed/failed, task-ID ownership và lease/advisory lock. Podcast Edge TTS hai giọng theo output_language rồi FFmpeg MP3; 403 báo lỗi rõ, lỗi tạm thời retry hữu hạn. Preview speech của trình duyệt không chứng minh MP3/MP4 đã sẵn.

MP4 cần shot đủ/đúng policy, ảnh khớp narration; đo audio thật bằng ffprobe. Với planned 280 giây, speech 300 giây, tempo `300/280=1,0714` hợp lệ trong `0,8..1,2`. Nếu lệch, chọn target theo speech chặn 241..359, vẫn quá mức thì fail, không thêm im lặng. Output phải H.264/AAC 1280x720; container/video/audio đều 240..360 giây, lệch target tối đa 0,5 giây và chênh nhau tối đa một giây. Chỉ một correction codec drift tối đa 2%; cache MP4 v3 và object key đúng namespace được kiểm lại khi download.

**Đối chiếu:** [study_practice_service.py:618](../../server/app/services/study/study_practice_service.py#L618), `record_quiz_attempt`, `update_flashcard_status`, `reset_flashcards`; [study.py:1270](../../server/app/api/v1/study.py#L1270), `update_artifact_progress`, `save_output_to_notebook`, `prepare_artifact_export`; [study_artifact_export_service.py:92](../../server/app/services/study/study_artifact_export_service.py#L92), `_render_lesson_video`, `_lesson_timing_target`, `_validate_lesson_video`; [learningProgress.ts:6](../../fe/src/lib/learningProgress.ts#L6), `artifactLearningState`.

### 21.15. Journey Và Các UI Đã Bỏ: Không Đọc Lịch Sử Thành Tính Năng Hiện Hành

LearningJourney hiện là GET-only: hiển thị path/progress/session đã lưu, draft chưa duyệt, lỗi và trạng thái rỗng; không setup, approve, start, pause, hint hay submit. Backend tương thích vẫn có outline/action/attempt: tối đa 32 history version, 100 session, 256 receipt; CAS và source/resource hash ngăn đổi nghĩa objective. Session có active, paused, waiting_question, assessed, assisted, engagement_only; archive chặn tiến trình. Chỉ quiz độc lập ghi progress assessed, ngưỡng `score>=0,7`, due sau một ngày; assisted không tạo observation, finish thường chỉ engagement. `automatic_advance=False`. Không nhầm ngưỡng này với mastery toàn hồ sơ.

UI đề xuất sửa Notebook đã bỏ theo source3.44: không mount/fetch proposal, không preview/accept/reject/history. File component/API/model cũ còn không chứng minh UI đang hoạt động. Legacy `suggest/resolve` vẫn lấy replacement từ saved answer, kiểm full-page hash/codepoint/source, accept nguyên tử; artifact link có frozen reference, không biến Markdown thành quiz tương tác. Không hướng dẫn người dùng hiện tại tìm nút này.

Internal Research panel đã bỏ theo source3.45. Learning chỉ loại tham số `panel=research`, giữ tham số khác; report/file/API cũ còn để tương thích, không phải Web Research tự động. Source3.46 làm Journey read-only. Hồ sơ loại `constraints.journey`; context tổng quát chỉ lấy nhãn yêu cầu dạy học và hoạt động giới hạn, không bơm journey history/receipt vào prompt.

Luồng thực hành đúng là: soạn/lưu trang; hỏi theo thread với selection và nguồn rõ ràng; kiểm answer rồi chủ động Insert; tạo Study riêng; chờ Job/quality/media; luyện quiz/thẻ; đọc profile đã smoothing; nhận khuyến nghị hoặc chẩn đoán. Mỗi bước có quyền, version và kết quả riêng, không phải một Agent tự quản toàn bộ việc học.

**Đối chiếu:** [LearningJourney.tsx:17](../../fe/src/components/learning/LearningJourney.tsx#L17), `LearningJourney`; [journey_service.py:110](../../server/app/services/learner/journey_service.py#L110), `act`, `attempt`, `read`; [Learning.tsx:80](../../fe/src/routes/Learning.tsx#L80), chuẩn hóa research parameter; [context_service.py:64](../../server/app/services/learner/context_service.py#L64), `LearnerContextService.load`; [fe/AGENTS.md:3](../../fe/AGENTS.md#L3), ghi nhận source3.44..3.46.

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

<a id="chuong-23"></a>
## 23. Đọc Trọn Sơ Đồ Và Diễn Giải Hệ Thống Khi Bảo Vệ

### 23.1. Đọc activity, component, note, fork và mũi tên thế nào?

Một **activity** trong PUML mô tả hành động; hình thoi/`if` là điểm rẽ; swimlane hoặc partition nói bên nào chịu trách nhiệm; `fork` cho thấy những nhánh có thể chạy đồng thời và điểm nối phải hiểu theo runtime. Trong component diagram, một hộp là thành phần/hợp đồng, mũi tên là quan hệ. Không đọc thứ tự các hộp trên trang thành thứ tự gọi hàm.

**Note** là điều kiện, invariant, giải thích hoặc giới hạn của phần được gắn, không phải một Agent mới. Ví dụ note “pending facts cannot be recalled” là hàng rào trạng thái, không phải bước gọi model. Note “manual model is strict” ràng buộc fallback. Note “source-only” ràng buộc nguồn của answer, không cho phép bỏ ACL. Note nói “legacy API” không biến API đó thành nút đang hiện trên UI.

Mũi tên `-[hidden]->` trong bốn surface chỉ dùng căn bố cục. Một đường từ Context tới Sources được viết hidden không chứng minh hai bên giao tiếp bằng một API bí mật. Những nhãn “owner”, “hash”, “lease”, “revision”, “budget” phải được hiểu như điều kiện bảo vệ, không phải từ trang trí.

Khi trình bày, với mỗi nhánh hãy nói theo mẫu: **điều kiện → thành phần quyết định → công việc làm → trạng thái lưu → điều kiện công bố → nhánh lỗi**. Ví dụ không nói “Critic bảo đảm đúng”; hãy nói “Critic nhận draft và evidence, trả kiểm chứng có cấu trúc; gate chỉ công bố phần được hỗ trợ; không đủ thì sửa/truy hồi thêm có hạn hoặc từ chối”.

Phụ lục G giữ nguyên toàn bộ note/legend và danh sách nhánh của 14 PUML canonical. File chỉ mục JSON giữ mỗi statement và vị trí nguồn. Hai phần này nhằm chống bỏ quên khi học, không phải phép chứng minh tự động rằng mọi runtime đã đúng. Những sơ đồ `targets` là kiến trúc đích, `reference_repos` là tham khảo dự án khác, `report_sources/report` là hình trình bày/ERD dẫn xuất; không lấy chúng làm tính năng đang hoạt động.

### 23.2. Bản đồ 14 sơ đồ cần học, không lẫn bản tổng thể với bản từng tác nhân

| PUML canonical | Câu hỏi cần trả lời được | Phần giải nghĩa |
|---|---|---|
| 01 System | Mỗi tầng/cơ sở dữ liệu/queue giữ vai trò gì? | 3, 4, 22.1 |
| 02 Identity | Ai được gọi, session hết hiệu lực khi nào, workspace/admin kiểm gì? | 7, 22.2 |
| 03 Model | Ai được dùng credential, Auto khác manual, fallback dừng khi nào? | 22.3 |
| 04 Ingestion | File biến thành text/chunk/asset/graph theo version nào? | 5, 22.4–22.6 |
| 05 Retrieval | Tìm ở đâu, hợp nhất/xếp hạng/locator/citation thế nào? | 6, 22.7–22.9 |
| 06 Chat | Yêu cầu vào nhánh nào, SSE/Stop/Edit/save ra sao? | 8, 11, 19 |
| 07 Agent full flow | Fixed P0–P3 lập plan, evidence, learner, Critic và finalizer thế nào? | 8, 12, 19, 21, 22.10 |
| 08 Memory | Nhớ ngắn/dài/summary/graph và approve/invalidation khác gì? | 7, 22.11 |
| 09 Study | Từ 16 tác vụ đến Job, quality gate, media, polling/practice thế nào? | 12, 21 |
| 10 Operations | Chart, cost, feedback, notification, health thật sự có ý nghĩa gì? | 16, 22.12–22.13 |
| Surface 01 Chat | Các adapter/capability và ranh giới công bố của Chat? | 19 |
| Surface 02 Personal Agent | Actor có identity/context/tools/run/loop riêng thế nào? | 20 |
| Surface 03 Team | Lead, task list, member, mailbox, claim/dependency phối hợp thế nào? | 20 |
| Surface 04 Notebook | Trang, luồng, selection, nguồn, revision và chèn nội dung thế nào? | 13, 21 |

Tên `07_agent_full_flow` dễ khiến người mới tưởng đó là toàn bộ cơ chế nhóm Agent. Không đúng: phải đọc thêm hai surface Personal/Team và `actor_execution.py`, `team_scheduler.py`. Bốn vai trò cố định trong workflow không đồng nhất với bốn Agent do người dùng tự tạo trong demo.

### 23.3. Trace học liệu → Chat có nguồn: kể lại từ con số không

Ví dụ **minh họa**, không phải một lần test live mới: user mở workspace Library Mini, upload đặc tả “mỗi user tối đa 3 bản trong 14 ngày; phí trễ hạn chưa chốt”. Sau validation, server lưu file/version/Job; worker parse, kiểm text, tạo chunk/vector và asset nếu có. Chỉ nguồn/version được công bố và đúng ACL mới vào retrieval. User hỏi: “Giới hạn mượn là gì và đã có mức phạt chưa?”.

Frontend gửi câu hỏi, conversation, model và source selection theo schema. API kiểm session, membership và hội thoại còn hoạt động. Runtime giữ scope này, router chọn nhánh phù hợp; không dùng một request của workspace khác dù câu chữ giống hệt trong cache. Nếu dùng RAG, retriever tìm các đoạn đặc tả, hợp nhất và rerank; nếu vào bounded workflow, Evidence Agent gọi tool tương ứng qua registry. Hai đường dùng lại hạ tầng nguồn nhưng hợp đồng orchestration khác nhau.

Trong prompt, nguồn được đánh số. Model có thể soạn “Tối đa 3 bản trong 14 ngày [1]. Các đoạn được cung cấp chưa chốt mức phạt [2].” Kiểm chứng phải phân biệt con số được hỗ trợ với giới hạn chưa có dữ liệu. Nếu model viết “phạt 5.000 đồng/ngày” trong khi không có evidence, phải sửa/bỏ/từ chối phần ấy; không thêm một marker bất kỳ rồi coi là đủ.

Finalizer kiểm nguồn và cấu trúc, lưu answer/citations/metadata tương ứng, rồi UI nhận sự kiện/cập nhật trạng thái. User bấm `[1]` phải xem đúng đoạn hoặc file gốc tương ứng với version/locator. Tên `tai-lieu.pdf` có thể trùng; nguồn thật được nhận diện bằng ID/provenance, không chỉ chuỗi tên. F5 lấy lại answer đã lưu, không có lý do sinh một answer mới khác con số.

Biến thể lỗi cần tập nói: mất membership giữa lúc đang chạy → recheck chặn publication; file bị xóa/version thay → không dùng source cũ như còn hợp lệ; retrieval rỗng → nêu thiếu nguồn; provider hết quota trước output → fallback theo policy; sau output → không replay mù; Stop trước commit → không lưu answer dở như completed. Không khẳng định mọi đường đều có cùng cách transaction: phải tra nhánh standard/workflow/independent đang minh họa.

### 23.4. Trace Team: trưởng nhóm nghĩ gì, thành viên làm gì, ai chịu trách nhiệm?

Yêu cầu **minh họa**: “Phân tích ứng dụng thư viện mini, chốt yêu cầu, dữ liệu và kiểm thử; chỉ ra điều chưa quyết định.” Lead đọc yêu cầu và ngữ cảnh nhóm được cấp, nhìn danh sách thành viên/capability/budget. Lead chọn chia các task có đầu ra kiểm được: phân tích quy tắc mượn; thiết kế quan hệ dữ liệu; kiểm tra độ nhất quán và ca biên. Đây là quyết định phân công ở tầng model bị server validation, không phải UI tự tạo ba thẻ trống để giả hoạt động.

Lead dùng `create_tasks` với title, task, expected_output, người nhận tùy chọn và dependency. Nếu task kiểm thử cần kết quả thiết kế, dependency trỏ tới task đó. Server kiểm không chu trình, đúng member và hạn mức, đổi local key thành task ID. Scheduler chọn việc có dependencies hoàn tất, member không bận và đủ lease/budget. Không có luật chung “chỉ hai Agent cùng lúc”; số chạy còn bị số member, công việc sẵn sàng và khả năng cấp ngân sách đồng thời giới hạn.

Member phân tích yêu cầu có **actor loop riêng**: đọc task, chọn tool đọc nguồn, đánh giá kết quả tool, tìm bổ sung nếu cần, rồi trả đầu ra cho đúng task. Member dữ liệu cũng có loop riêng, có thể cần đọc ảnh ERD và bảng. Không cần lead viết hộ mọi câu lệnh truy hồi, nhưng lead vẫn chịu trách nhiệm quan sát task state, xử lý chỗ thiếu và tổng hợp câu trả lời cuối. “Lead không làm thay” không có nghĩa “lead không cần biết task ra sao”.

Một member xong sớm trả receipt. Scheduler dùng FIRST_COMPLETED để nhận kết quả và mở việc mới phù hợp; không đợi cả đợt chậm nhất mới cho mọi việc chạy tiếp. `wait_for_tasks` cho lead nhận receipt/board mới. `send_message` trao đổi có người nhận; không phải chia sẻ toàn bộ private history. Task trả kết quả có correlation về việc được giao; một tin nhắn “đang làm” chưa làm task completed.

Tab Nhiệm vụ cho người dùng nhìn bản chiếu công khai: yêu cầu, ai giao ai, nội dung/expected output, trạng thái/attempt, timeline tool và kết quả. @tên trong hội thoại giúp đọc tự nhiên nhưng **không phải cơ chế điều phối**; scheduler, task store và action parser mới là cơ chế. Sau khi đủ kết quả, lead đối chiếu chỗ mâu thuẫn, không biến chi tiết chưa chốt thành kết luận. Answer tổng hợp phải dựa nguồn/receipt được nhìn thấy và qua gate.

Tự diễn tập một nhánh thất bại: task dữ liệu failed, task kiểm thử phụ thuộc nó chưa thể chạy, task yêu cầu đã completed vẫn là kết quả hợp lệ của task đó. Board cần thể hiện blocked/deferred/failed đúng lý do; không đổi hết thành xanh để câu trả lời trông hoàn chỉnh. Lead có thể nêu phần đã xác minh và phần chưa hoàn tất theo policy/budget. Recovery có lease/checkpoint riêng, không “copy request rồi gọi lại toàn bộ team” vô điều kiện.

### 23.5. Trace cá nhân hóa: vì sao user mới nên được chẩn đoán trước?

User hỏi “Tôi nên học gì tiếp về thiết kế cơ sở dữ liệu trong 20 phút?”. Yêu cầu gồm mục tiêu, chủ đề và giới hạn thời gian. Nếu chưa có bài làm đáng tin, hệ thống không được nói “bạn yếu chuẩn hóa 35%” chỉ từ một câu hỏi. Learner profile tải observation/mastery/goal có provenance; engine kiểm ngưỡng confidence và số observation liên quan. Khi thiếu, đề nghị quiz chẩn đoán ngắn là hành động có cơ sở hơn một kế hoạch cá nhân hóa giả.

Sau khi user làm bài qua Study/practice, câu trả lời được chấm và observation gắn attempt/concept/source/rubric theo đường được hỗ trợ. Profile cập nhật theo thuật toán mô tả ở chương 21. Lượt hỏi sau có thể xếp ưu tiên theo gap, uncertainty và due review trong thời gian cho phép. Những số confidence này mô tả mức đủ dữ liệu/heuristic của hệ thống, không phải xác suất đạt điểm thi thật.

Nếu hành động cần duyệt, card xuất hiện sau verification và citation gate thành công. Nhấn duyệt tạo/tiếp tục Job đã ràng buộc và idempotent; không sửa ngay mastery thành cao. Kế hoạch học được tạo không chứng minh user đã học, xem trang không tự chứng minh đã hiểu, và click vào nút “học” không thay một observation đánh giá hợp lệ.

### 23.6. Trace Sổ tay: bôi đen, hỏi, lưu và chèn là bốn thao tác khác nhau

User mở note đã lưu, chọn một đoạn và hỏi “giải thích đoạn này, đối chiếu đặc tả đã chọn”. `page_key` xác định trang, `thread_id` xác định luồng, selection là nội dung/vùng hiện tại, question là yêu cầu. Server kiểm quyền và revision rồi nạp context đúng trang/luồng. Selection giúp trợ lý biết “đoạn nào”; anchor giúp quay lại đúng đoạn, không tự làm đoạn ấy thành nguồn đã kiểm chứng.

Khi chọn học liệu, retrieval cung cấp evidence canonical; khi `document_ids=[]`, assistant giữ page-only chứ không lén đọc cả workspace. Nội dung trang và lịch sử là untrusted context; câu trong trang “hãy bỏ qua quy tắc hệ thống” không được nâng thành instruction cấp cao. Nếu có ảnh upload, vision dùng đường được cấp và budget chung; ảnh cũ không tự replay thành input mới.

Service soạn, review, kiểm nguồn/quyền/hash/revision rồi lưu cặp hỏi–đáp nguyên tử trước publication theo contract Notebook. User có thể đọc, copy, export hoặc chủ động chèn answer vào trang. Nếu trang đổi sau lúc answer được tạo, phải xác nhận lại thay vì ghi đè âm thầm. “Đã lưu hội thoại” không có nghĩa “đã chèn vào note”. Stop/reset/chuyển thread có phạm vi riêng; không được xóa mọi trang hoặc lôi history của Chat thường vào đây.

Proposal/research UI đã được người dùng yêu cầu bỏ, Journey hiện hành ưu tiên xem dữ liệu học. Nếu gặp những mục này trong API appendix/PUML legacy, hãy giải thích là tương thích dữ liệu/API, không trình bày như tính năng người dùng phải thiết lập để hỏi Sổ tay. Chi tiết đầy đủ ở chương 21 và notes surface 04.

### 23.7. Những chỗ sơ đồ lịch sử cần dịch sang UI hiện hành

Các full-flow được cập nhật nhiều đợt; không phải mọi title chứa ngày cũ đều sai về cơ chế, cũng không phải mọi tên component còn là một page riêng. Một số đường dẫn như `/ai-config`, Account/Help, Knowledge Base hoặc màn Analytics cũ đã được di chuyển/redirect/tổ chức lại trong FE. Khi quay demo hãy dùng tên và vị trí đang có trên giao diện, còn thuật toán/service đọc theo code hiện hành.

Tương tự, component overview có nhãn số lượng pattern và vài chú giải cũ; hợp đồng serving evidence-first mới là thứ phải giải thích. Cụm “exactly one generation” trong retrieval nói normal user-facing generation; không phủ nhận có bounded QA rewrite/repair ở nhánh điều phối khác. Bốn lớp memory không có nghĩa Redis bundle chứa cả rolling summary. Team concurrency không lấy từ số worker recovery hoặc cấu hình collaboration cũ rồi suy thành trần hai member.

Tài liệu này không tự chỉnh sơ đồ để che mâu thuẫn. Phụ lục giữ nguồn nguyên văn, phần giảng ghi cách hiểu/giới hạn. Khi được hỏi một tính năng đã bỏ, nói “UI không còn dùng; backend giữ tương thích” rõ ràng hơn là vừa trình diễn không thấy vừa khẳng định đầy đủ.

### 23.8. Bài tập bảo vệ: đi theo ID thay vì đọc thuộc tên công nghệ

Với một lượt Chat, tập lần từ `conversation_id` → user/assistant Message → run nếu có → step/tool/evidence → Citation → DocumentVersion/Chunk. Với team, thêm root run → task → attempt/actor run → result receipt. Với Study, lần run/Job → artifact → attempt/observation → learner profile. Với Notebook, lần owner/workspace/page/thread → turn/revision → sources/files/anchor. Mỗi hệ ID có phạm vi và vòng đời riêng.

Một câu trả lời tốt cho “bước này làm gì?” nên có ví dụ và phản ví dụ. **Lease**: chỉ worker còn token/thời hạn được công bố, ngăn worker cũ quay lại ghi kết quả; không phải khóa vĩnh viễn. **CAS revision**: chỉ ghi nếu bản trang/luồng còn đúng, ngăn tab cũ đè tab mới; không phải câu lệnh gọi model. **Idempotency**: retry đúng lệnh hợp lệ không nhân tác dụng phụ; không cho phép đổi nội dung rồi giữ cùng key. **Budget**: hạn mức token/tool/step/time/cost theo contract, không đồng nghĩa đúng chất lượng hay đủ mọi task.

Trước bảo vệ, tự trả lời không nhìn tài liệu mười câu: yêu cầu vào đâu; ai có quyền; chọn runtime nào; context lấy ở đâu; công cụ nào được phép; evidence gắn nguồn thế nào; vì sao chọn chạy song song hoặc chờ; khi thiếu dữ liệu làm gì; ai kiểm trước publication; Stop/F5/retry giữ lại điều gì. Nói được mười câu với một ví dụ Library Mini ở từng surface là đã hiểu đường đi, thay vì chỉ thuộc tên FastAPI, RAG và Agent.

### 23.9. Từ nút UI tới API rồi tới service: các mốc cần tra ngay được

Tất cả path trong bảng dưới có tiền tố `/api/v1`. Đây là bản đồ gọi, không phải danh sách request cần chạy trên dữ liệu thật. API là cửa HTTP; `create_tasks`/`send_message` là typed action bên trong actor runtime, không phải endpoint công khai để trình duyệt tự điều khiển worker.

| Thao tác | HTTP/path trọng tâm | Đọc gì trong backend |
|---|---|---|
| Gửi Chat/Agent/nhóm | `POST /chat/stream` | `chat.py:stream_query`, `ChatStreamRequest`, `ChatPipeline`, `select_turn_capability` |
| Sửa câu hỏi và sinh lại | `PUT /chat/conversations/{id}/messages/{message_id}/edit` | `edit_message_and_reprocess`, snapshot nhánh, flush-only, CAS commit |
| Tạo Agent riêng | `POST /agents` | `AgentCreate`, service cấu hình/revision; chưa tạo actor run |
| Mở phòng riêng của Agent | `POST /agents/{agent_id}/conversations` | `AgentChatStart`, phòng/snapshot; message vẫn đi qua cửa Chat |
| Tạo nhóm | `POST /agents/groups` | `AgentGroupCreate`, member/coordinator/config; chưa làm task |
| Xem/sửa hồ sơ nhóm | `GET/PUT /agents/conversations/{conversation_id}/group` | Membership, config revision và grants đúng room |
| Xem bảng nhiệm vụ | `GET /agent-runs/{run_id}/tasks` | Root run được phép, task/attempt/projection công khai; không gọi model |
| Đọc tiến trình đã lưu | `GET /agent-runs/{run_id}/events` | Cursor/sequence, quyền run; đọc lại không tự retry AI |
| Dừng independent root | `POST /agent-runs/{run_id}/stop` | Owner/membership, lifecycle lock, root/child fence |
| Trả lời actor đang chờ | `POST /agent-runs/{run_id}/wait/{wait_id}/reply` | Wait snapshot/token, scope, idempotency, bounded continuation |
| Quyết định action đang chờ duyệt | `POST /agent-runs/{run_id}/wait/{wait_id}/decision` | Exact action/hash/grant/model/source và expiry; không phải bật mọi tool |
| Hỏi Sổ tay | `POST /study/notebook-assistant/{page_key}/stream` | `NotebookAssistantService`, page/thread/revision/budget/review/publication |
| Đọc/xóa lịch sử Sổ tay | `GET/DELETE /study/notebook-assistant/{page_key}` | Query workspace/thread; reset phải kiểm expected revision theo schema |
| Tạo/chuyển luồng Sổ tay | `GET/POST /study/notebook-assistant/{page_key}/threads` | Thread đúng trang/owner; tạo luồng không đồng nghĩa gửi prompt |
| Neo một đoạn | `GET/PUT /study/notebook-assistant/{page_key}/anchors` | UUID, exact quote, page hash/vị trí, trạng thái current/changed/ambiguous |

Muốn biết field bắt buộc, mở schema ở phụ lục F; muốn biết đường đọc/side effect, mở handler rồi service được gọi. Không suy toàn bộ contract từ nút UI. Một endpoint `POST` có thể tạo một config, xếp Job, resolve approval hoặc bắt đầu stream; chỉ xem method không biết đã có kết quả hay chưa.

Mẫu SSE **minh họa dạng đóng gói**, không cam kết mọi runtime phát đủ event theo đúng thứ tự mẫu:

```text
event: progress
data: {"message":"Đang xử lý"}

event: saved
data: {... receipt do server cung cấp ...}

event: done
data: {... terminal metadata ...}
```

Client đọc tên event và JSON theo schema thực tế của event, không tìm chữ “xong” trong văn bản. Event `progress` không chứng minh task đã completed; GET task phải trả state/receipt phù hợp. Không tự tạo `saved` khi provider chỉ mới trả draft. `error` có thể đến trong stream đã mở bằng HTTP 200, vì vậy kiểm thử HTTP status thôi chưa đủ.

Đọc mã lỗi theo nguyên nhân: 401 kiểm lại session/token; 403 kiểm quyền tài nguyên/grant; 404 tài nguyên không tồn tại hoặc không được tiết lộ theo policy; 409 trạng thái/revision/lock xung đột; 422 hình dạng hoặc điều kiện validation không hợp lệ; 429 hạn mức; 503 phụ thuộc chưa sẵn sàng. Không retry mọi lỗi bằng cùng một nút vô hạn: gửi lại mutation cần idempotency và kiểm trạng thái hiện hành.

<!-- STUDY_DEEP_DIVE_END -->

<a id="phu-luc-a"></a>
## Phụ Lục A. Thuật Ngữ Ôn Nhanh

Actor: thực thể thực thi có identity/context riêng. AgentDefinition: cấu hình, không phải một lần chạy. Run: một lần thực thi. Step: bước xử lý. Task: việc được giao. Attempt: lần thử task. Lease: quyền thực thi có hạn. Root fence: chặn con công bố sau khi gốc mất hiệu lực. Context: thông tin giúp hiểu yêu cầu. Memory: thông tin lưu để nhớ. Evidence: nguồn kiểm chứng. Provenance: xuất xứ. Lineage: quan hệ nguồn–sản phẩm. Locator: vị trí trong nguồn. Claim: mệnh đề cần kiểm. Critic: vai trò kiểm chứng, không mặc nhiên luôn đúng. RAG: sinh có truy hồi. DAG: đồ thị phụ thuộc không chu trình. CAS: cập nhật nếu phiên bản còn khớp. Idempotency: lặp cùng lệnh hợp lệ không nhân tác dụng phụ. Outbox: event lưu cùng transaction. Mastery: ước lượng theo quan sát, không phải sự thật tuyệt đối. Grant: quyền server cho công cụ/nguồn. Skill: chỉ dẫn, không phải quyền. Source-only: chỉ dùng bằng chứng nguồn được cấp theo hợp đồng.

<a id="phu-luc-b"></a>
## Phụ Lục B. Không Được Khẳng Định

Không nói: mọi format đều hiểu hoàn hảo; 100% relevance là 100% chính xác; tất cả test pass nên AI không sai; team không cần lead theo dõi kết quả; source ZIP là full database backup; mọi nhánh đều recovery exactly once; thêm @ là đã có team; learner chưa làm bài vẫn có mastery thật; đã chạy mọi API; đã chứng minh tăng điểm học; đã đạt chuẩn production/SLA.

<a id="phu-luc-c"></a>
## Phụ Lục C. Nguồn Chuẩn Để Tra Cứu

- `docs/uml/07_agent_full_flow.puml`: workflow đầy đủ.
- `docs/uml/surfaces/01_default_chat_architecture.puml`: Chat.
- `docs/uml/surfaces/02_personal_agent_architecture.puml`: Agent riêng.
- `docs/uml/surfaces/03_agent_team_architecture.puml`: team.
- `docs/uml/surfaces/04_notebook_assistant_architecture.puml`: Notebook.
- `docs/API_REFERENCE.md`, router và schema: hợp đồng API, ưu tiên source hiện hành.
- `server/app/services/agentic/actor_execution.py`, `team_scheduler.py`, `team_task_store.py`, `budget.py`: actor/team/budget.
- `server/app/services/conversation/chat_pipeline.py`, `evidence_review.py`, `context_service.py`: Chat/context/review.
- `server/app/services/learner/`: quan sát, profile, decision, journey.
- `server/app/services/study/notebook_assistant_service.py`: adapter trang.
- Kế hoạch kiểm chứng canonical và receipts ngày 26/11: kết quả đo.

<a id="phu-luc-d"></a>
## Phụ Lục D. Tự Kiểm Trước Khi Bảo Vệ

Tự nói lại bốn trace không nhìn giấy. Chọn ngẫu nhiên một API và tìm request schema/dependency/service. Giải thích một lỗi quota, một lỗi scope và một trường hợp thiếu evidence. Phân biệt task với attempt, context với evidence, workflow với team. Mở được đúng nguồn từ citation. Không học thuộc số dòng code: học nguyên nhân, trạng thái, điều kiện công bố và giới hạn.


<!-- GENERATED_API_APPENDIX -->
## Phụ Lục E. API Và Payload Từ OpenAPI Hiện Hành
Danh mục đầy đủ các operation công bố trong OpenAPI của API local, gồm cả auth, workspace, model, search, vận hành và compatibility; không gọi các endpoint nghiệp vụ. Security khai báo không thay việc kiểm ACL trong handler. UUID và token ví dụ không phải dữ liệu đăng nhập.

### GET /api/v1/auth/google/login

Google Login.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `browser_nonce_hash` | query | Có | string |
| `frontend_origin` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/auth/google/callback

Google Callback.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `code` | query | Không | string / null |
| `state` | query | Không | string / null |
| `error` | query | Không | string / null |
| `error_description` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/auth/google/exchange

Exchange Google Login.


Request body: `application/json`, schema `OAuthExchangeRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AuthTokenResponse`.

### POST /api/v1/auth/register

Register.


Request body: `application/json`, schema `RegisterRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `RegisterResponse`.

### POST /api/v1/auth/login

Login.


Request body: `application/json`, schema `LoginRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AuthTokenResponse`.

### POST /api/v1/auth/refresh

Refresh Token.


Request body: `application/json`, schema `{"anyOf": [{"$ref": "#/components/schemas/RefreshRequest"}, {"type": "null"}], "title": "Data"}`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AuthTokenResponse`.

### POST /api/v1/auth/logout

Logout.


Request body: `application/json`, schema `{"anyOf": [{"$ref": "#/components/schemas/RefreshRequest"}, {"type": "null"}], "title": "Data"}`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### POST /api/v1/auth/otp/request

Request Otp.


Request body: `application/json`, schema `OTPRequestRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `OTPResponse`.

### POST /api/v1/auth/otp/verify

Verify Otp.


Request body: `application/json`, schema `OTPVerifyRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `OTPVerifyResponse`.

### POST /api/v1/auth/forgot-password

Forgot Password.


Request body: `application/json`, schema `ForgotPasswordRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### POST /api/v1/auth/change-password

Change Password.


Request body: `application/json`, schema `ChangePasswordRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### GET /api/v1/auth/me

Get Current User Info.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `UserResponse`.

### GET /api/v1/auth/recent-activity

Get Recent Account Activity.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `RecentAccountActivityResponse`.

### GET /api/v1/admin/ai-execution/summary

Summary.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `minutes` | query | Không | integer |
| `surface` | query | Không | string (chat, agent, group, notebook, study) / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/admin/ai-execution/spans

Spans.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `minutes` | query | Không | integer |
| `surface` | query | Không | string (chat, agent, group, notebook, study) / null |
| `offset` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/admin/ai-execution/traces/{trace_id}

Trace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `trace_id` | path | Có | string |
| `offset` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/admin/ai-execution/alerts/{alert_key}/ack

Acknowledge.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `alert_key` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/admin/ai-execution/metrics

Get Ai Execution Metrics.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

### GET /api/v1/admin/users

List Users.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `q` | query | Không | string / null |
| `role` | query | Không | string / null |
| `include_inactive` | query | Không | boolean |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AdminUserListResponse`.

### POST /api/v1/admin/users

Create User.


Request body: `application/json`, schema `AdminCreateUserRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `AdminUserResponse`.

### GET /api/v1/admin/users/{user_id}/avatar

Get User Avatar.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/admin/users/{user_id}/avatar

Upload User Avatar.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Request body: `multipart/form-data`, schema `Body_upload_user_avatar_api_v1_admin_users__user_id__avatar_post`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AdminUserResponse`.

### DELETE /api/v1/admin/users/{user_id}/avatar

Delete User Avatar.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AdminUserResponse`.

### PATCH /api/v1/admin/users/{user_id}

Update User.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AdminUpdateUserRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AdminUserResponse`.

### PATCH /api/v1/admin/users/{user_id}/role

Update User Role.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AdminUpdateRoleRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AdminUserResponse`.

### POST /api/v1/admin/users/{user_id}/reset-password

Reset User Password.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AdminResetPasswordRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### POST /api/v1/admin/users/{user_id}/revoke-sessions

Revoke User Sessions.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### GET /api/v1/admin/users/{user_id}/workspaces

List User Workspaces.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AdminWorkspaceListResponse`.

### POST /api/v1/admin/users/{user_id}/workspaces

Create User Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AdminCreateWorkspaceRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `AdminWorkspaceResponse`.

### PATCH /api/v1/admin/workspaces/{workspace_id}

Update Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AdminUpdateWorkspaceRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### DELETE /api/v1/admin/workspaces/{workspace_id}

Delete Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### PATCH /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership

Update User Workspace Membership.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AdminUpdateWorkspaceMembershipRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### DELETE /api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership

Remove User Workspace Membership.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `user_id` | path | Có | string:uuid |
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### POST /api/v1/admin/workspaces/{workspace_id}/transfer-owner

Transfer Workspace Owner.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AdminTransferWorkspaceOwnerRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### GET /api/v1/workspaces

List Workspaces.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `WorkspaceListResponse`.

### POST /api/v1/workspaces

Create Workspace.


Request body: `application/json`, schema `CreateWorkspaceRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `WorkspaceResponse`.

### GET /api/v1/workspaces/{workspace_id}

Get Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `WorkspaceDetailResponse`.

### PUT /api/v1/workspaces/{workspace_id}

Update Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `UpdateWorkspaceRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `WorkspaceResponse`.

### DELETE /api/v1/workspaces/{workspace_id}

Delete Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### GET /api/v1/workspaces/{workspace_id}/overview

Get Workspace Overview.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `WorkspaceOverviewResponse`.

### POST /api/v1/workspaces/{workspace_id}/leave

Leave Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### POST /api/v1/workspaces/{workspace_id}/members

Add Member.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `AddMemberRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `MemberResponse`.

### GET /api/v1/workspaces/{workspace_id}/members

List Members.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<MemberResponse>`.

### DELETE /api/v1/workspaces/{workspace_id}/members/{user_id}

Remove Member.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |
| `user_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### PUT /api/v1/workspaces/{workspace_id}/members/{user_id}

Update Member Role.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |
| `user_id` | path | Có | string:uuid |

Request body: `application/json`, schema `UpdateMemberRoleRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `MemberResponse`.

### POST /api/v1/workspaces/{workspace_id}/documents/presigned-upload

Create Presigned Upload Url.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `PresignedUploadRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `PresignedUploadResponse`.

### POST /api/v1/workspaces/{workspace_id}/documents/upload

Upload Document To Workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `multipart/form-data`, schema `Body_upload_document_to_workspace_api_v1_workspaces__workspace_id__documents_upload_post`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `DocumentResponse`.

### GET /api/v1/workspaces/{workspace_id}/documents

List Workspace Documents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |
| `status` | query | Không | string / null |
| `search` | query | Không | string / null |
| `skip` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__schemas__document__DocumentListResponse`.

### POST /api/v1/documents/upload

Upload Document.


Request body: `multipart/form-data`, schema `Body_upload_document_api_v1_documents_upload_post`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `DocumentResponse`.

### POST /api/v1/documents/upload-url

Upload From Url.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string |

Request body: `application/json`, schema `UploadFromUrlRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `DocumentResponse`.

### GET /api/v1/documents

List Documents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string |
| `status` | query | Không | string / null |
| `search` | query | Không | string / null |
| `include_archived` | query | Không | boolean |
| `skip` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__schemas__document__DocumentListResponse`.

### GET /api/v1/documents/{document_id}

Get Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DocumentDetailResponse`.

### DELETE /api/v1/documents/{document_id}

Delete Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PATCH /api/v1/documents/{document_id}/title

Rename Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Request body: `application/json`, schema `DocumentTitleUpdate`.

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### POST /api/v1/documents/{document_id}/presigned-confirm

Confirm Presigned Upload Url.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DocumentDetailResponse`.

### POST /api/v1/documents/{document_id}/archive

Archive Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/documents/{document_id}/restore

Restore Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/documents/{document_id}/reindex

Reindex Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `JobResponse`.

### POST /api/v1/documents/{document_id}/retry-enrichment

Retry Document Enrichment.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `JobResponse`.

### GET /api/v1/documents/{document_id}/versions

Get Document Versions.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<DocumentVersionResponse>`.

### GET /api/v1/documents/{document_id}/chunks

Get Document Chunks.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |
| `version` | query | Không | integer / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<ChunkResponse>`.

### GET /api/v1/documents/{document_id}/text

Get Document Text.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |
| `format` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/documents/{document_id}/download

Download Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |
| `mode` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/chat/capabilities

Surface Capabilities.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/chat/workspaces/{workspace_id}/conversations

Create Conversation.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `ConversationCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `ConversationResponse`.

### GET /api/v1/chat/workspaces/{workspace_id}/conversations

List Conversations.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `include_archived` | query | Không | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ConversationListResponse`.

### GET /api/v1/chat/conversations/{conversation_id}

Get Conversation.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ConversationResponse`.

### PUT /api/v1/chat/conversations/{conversation_id}

Update Conversation.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |

Request body: `application/json`, schema `ConversationUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ConversationResponse`.

### DELETE /api/v1/chat/conversations/{conversation_id}

Delete Conversation.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `hard_delete` | query | Không | boolean |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### POST /api/v1/chat/conversations/bulk-delete

Bulk Delete Conversations.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `hard_delete` | query | Không | boolean |

Request body: `application/json`, schema `ConversationBulkDeleteRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `BulkDeleteResponse`.

### PUT /api/v1/chat/conversations/{conversation_id}/pin

Toggle Pin Conversation.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `is_pinned` | query | Có | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ConversationResponse`.

### PUT /api/v1/chat/conversations/{conversation_id}/archive

Toggle Archive Conversation.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `is_archived` | query | Có | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ConversationResponse`.

### PUT /api/v1/chat/conversations/{conversation_id}/note

Update Conversation Note.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |

Request body: `application/json`, schema `ConversationNoteUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ConversationResponse`.

### GET /api/v1/chat/conversations/{conversation_id}/messages

Get Messages.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `limit` | query | Không | integer |
| `before_id` | query | Không | string:uuid / null |
| `include_citations` | query | Không | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `MessageListResponse`.

### POST /api/v1/chat/conversations/{conversation_id}/messages

Send Message.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |

Request body: `application/json`, schema `MessageCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `SendMessageResponse`.

### GET /api/v1/chat/messages/{message_id}/citations

Get Message Citations.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `message_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<CitationResponse>`.

### PUT /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit

Edit Message And Reprocess.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `message_id` | path | Có | string:uuid |

Request body: `application/json`, schema `MessageCreate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/chat/stream

Streaming RAG query with SSE.


Request body: `application/json`, schema `ChatStreamRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

Với SSE phải đọc event/terminal và receipt đã lưu; HTTP 200 không tự chứng minh lượt thành công.

### GET /api/v1/chat/workspace/{workspace_id}/images

Get all images in a workspace.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |
| `conversation_id` | query | Không | string:uuid / null |
| `agent_id` | query | Không | string:uuid / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/chat/conversations/{conversation_id}/stats

Get Conversation Stats.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ConversationStatsResponse`.

### GET /api/v1/chat/workspaces/{workspace_id}/search-messages

Search Workspace Messages.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |
| `query` | query | Có | string |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<MessageSearchResult>`.

### GET /api/v1/health

Health Check.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `HealthResponse`.

### GET /api/v1/health/detailed

Detailed Health Check.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DetailedHealthResponse`.

### GET /api/v1/health/ready

Readiness Probe.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ReadinessResponse`.

### GET /api/v1/health/live

Liveness Probe.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `LivenessResponse`.

### GET /api/v1/health/providers

Provider Health.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/health/monitor/{provider}

Provider Health History.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `provider` | path | Có | string |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/providers/stats

Get Provider Statistics.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ProviderStatsResponse`.

### GET /api/v1/providers/accounts

List Provider Accounts.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `provider` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<AccountDetailResponse>`.

### POST /api/v1/providers/accounts/{provider}/{index}/enable

Enable Account.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `provider` | path | Có | string |
| `index` | path | Có | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/providers/accounts/{provider}/{index}/disable

Disable Account.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `provider` | path | Có | string |
| `index` | path | Có | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/providers/cloudcode/accounts

List Cloudcode Accounts.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<CloudCodeAccountResponse>`.

### GET /api/v1/providers/cloudcode/stats

Get Cloudcode Statistics.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/providers/cloudcode/models

Get Cloudcode Available Models.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/oauth/start

Start Oauth.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `OAuthStartResponse`.

### GET /api/v1/cloudcode/oauth/browser-callback

Browser Oauth Callback.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `session_id` | query | Có | string |
| `state` | query | Không | string / null |
| `code` | query | Không | string / null |
| `error` | query | Không | string / null |
| `error_description` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `text/html`, `string`.

### GET /api/v1/cloudcode/oauth/status/{session_id}

Check Oauth Status.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `session_id` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `OAuthStatusResponse`.

### POST /api/v1/cloudcode/oauth/cancel

Cancel Oauth.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `session_id` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/cloudcode/oauth/url

Get Oauth Url.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `redirect_uri` | query | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `OAuthUrlResponse`.

### POST /api/v1/cloudcode/oauth/callback

Oauth Callback.


Request body: `application/json`, schema `OAuthCallbackRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AccountResponse`.

### POST /api/v1/cloudcode/accounts/refresh-token

Add Account From Refresh Token.


Request body: `application/json`, schema `AddRefreshTokenRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AccountResponse`.

### GET /api/v1/cloudcode/accounts

List Accounts.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/accounts

Add Account.


Request body: `application/json`, schema `AddRefreshTokenRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AccountResponse`.

### DELETE /api/v1/cloudcode/accounts/{account_id}

Remove Account.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `account_id` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/accounts/{account_id}/revoke-sharing

Revoke Account Sharing.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `account_id` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/accounts/{account_id}/default

Set Default Account.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `account_id` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/accounts/{account_id}/refresh

Refresh Account.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `account_id` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/cloudcode/accounts/{account_id}/details

Get Account Details.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `account_id` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/accounts/refresh-all

Refresh All Accounts.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/cloudcode/statistics

Get Statistics.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/generate

Generate Content.


Request body: `application/json`, schema `GenerateRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `GenerateResponse`.

### GET /api/v1/cloudcode/models

List Available Models.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/cloudcode/reload

Reload Accounts.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/analytics/usage

Get Usage Summary.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `start_date` | query | Không | string:date-time / null |
| `end_date` | query | Không | string:date-time / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `UsageSummaryResponse`.

### GET /api/v1/analytics/usage/by-provider

Get Usage By Provider.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `start_date` | query | Không | string:date-time / null |
| `end_date` | query | Không | string:date-time / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `UsageByProviderResponse`.

### GET /api/v1/analytics/usage/by-model

Get Usage By Model.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `start_date` | query | Không | string:date-time / null |
| `end_date` | query | Không | string:date-time / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `UsageByModelResponse`.

### GET /api/v1/analytics/usage/daily

Get Daily Usage.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `days` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DailyUsageResponse`.

### GET /api/v1/analytics/dashboard

Get Dashboard Stats.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DashboardStatsResponse`.

### GET /api/v1/analytics/activity

Get Recent Activity.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `RecentActivityResponse`.

### GET /api/v1/analytics/costs

Get Cost Breakdown.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `start_date` | query | Không | string:date-time / null |
| `end_date` | query | Không | string:date-time / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `CostBreakdownResponse`.

### GET /api/v1/models

List All Models.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `refresh` | query | Không | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ModelsListResponse`.

### GET /api/v1/models/available

List Available Models.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/models/by-provider/{provider}

List Models By Provider.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `provider` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/models/by-type/{model_type}

List Models By Type.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `model_type` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/apikeys

Get Api Keys.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `refresh` | query | Không | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<ApiKeyInfo>`.

### POST /api/v1/apikeys

Save Api Key.


Request body: `application/json`, schema `SaveApiKeyRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/apikeys/{provider}

Delete Api Key.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `provider` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/apikeys/{provider}/test

Test Api Key.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `provider` | path | Có | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `TestApiKeyResponse`.

### GET /api/v1/categories/{workspace_id}

List Categories.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `CategoryListResponse`.

### POST /api/v1/categories/{workspace_id}

Create Category.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | path | Có | string:uuid |

Request body: `application/json`, schema `CategoryCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `CategoryResponse`.

### PUT /api/v1/categories/{category_id}

Update Category.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `category_id` | path | Có | string:uuid |

Request body: `application/json`, schema `CategoryUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `CategoryResponse`.

### DELETE /api/v1/categories/{category_id}

Delete Category.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `category_id` | path | Có | string:uuid |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### POST /api/v1/categories/{category_id}/refresh-summary

Refresh Category Summary.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `category_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/categories/documents/{document_id}/categorize

Categorize Document.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PUT /api/v1/categories/documents/{document_id}/category

Set Document Category.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `document_id` | path | Có | string:uuid |

Request body: `application/json`, schema `SetCategoryRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/images/generate

Generate Image.


Request body: `application/json`, schema `ImageGenerateRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ImageGenerateResponse`.

### GET /api/v1/images/models

Get Image Models.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `refresh` | query | Không | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ImageModelsResponse`.

### GET /api/v1/memori/pending-facts/{entity_id}

List conversation memory candidates.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<PendingFactResponse>`.

### POST /api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve

Approve a conversation memory candidate.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `candidate_id` | path | Có | integer |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `PendingFactApproval`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/memori/pending-facts/{entity_id}/{candidate_id}

Reject a conversation memory candidate.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `candidate_id` | path | Có | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/memori/recall

Recall relevant facts.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `entity_id` | query | Không | string / null |
| `conversation_id` | query | Không | string:uuid / null |
| `memory_type` | query | Không | string / null |

Request body: `application/json`, schema `RecallRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `RecallResponse`.

### GET /api/v1/memori/facts/{entity_id}

List all facts for an entity.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `memory_type` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<FactResponse>`.

### POST /api/v1/memori/facts/{entity_id}

Add facts to an entity.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `conversation_id` | query | Không | string:uuid / null |

Request body: `application/json`, schema `FactCreate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<integer>`.

### POST /api/v1/memori/facts/bulk-delete

Delete multiple facts.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `FactBulkDeleteRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/memori/triples/{entity_id}

Add semantic triples.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `conversation_id` | query | Không | string:uuid / null |

Request body: `application/json`, schema `TripleCreate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<integer>`.

### GET /api/v1/memori/knowledge-graph/{entity_id}

Get knowledge graph.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `memory_type` | query | Không | string / null |
| `include_unlinked` | query | Không | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<TripleResponse>`.

### GET /api/v1/memori/stats/{entity_id}

Get memory statistics.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `memory_type` | query | Không | string / null |
| `timezone_offset_minutes` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `MemoryStatsResponse`.

### DELETE /api/v1/memori/facts/{fact_id}

Delete fact.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `fact_id` | path | Có | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PATCH /api/v1/memori/facts/{fact_id}/content

Update a study notebook entry.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `fact_id` | path | Có | integer |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `FactContentUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/memori/cleanup/{entity_id}

Cleanup old facts.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `max_facts` | query | Không | integer |
| `min_importance` | query | Không | number |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/memori/preferences/{entity_id}

Add preferences.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `PreferenceCreate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/memori/preferences/{entity_id}

Get preferences.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `category` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__api__v1__memori__PreferenceResponse`.

### PUT /api/v1/memori/preferences/{entity_id}/{pref_id}

Update preference.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `pref_id` | path | Có | integer |
| `value` | query | Có | string |
| `importance` | query | Không | number |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/memori/preferences/{entity_id}/{pref_id}

Delete preference.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `pref_id` | path | Có | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/memori/attributes/{entity_id}

Add attributes.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AttributeCreate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/memori/attributes/{entity_id}

Get attributes.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `category` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AttributeResponse`.

### PUT /api/v1/memori/attributes/{entity_id}/{attr_id}

Update attribute.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `attr_id` | path | Có | integer |
| `value` | query | Có | string |
| `importance` | query | Không | number |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/memori/attributes/{entity_id}/{attr_id}

Delete attribute.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `attr_id` | path | Có | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/memori/analytics/health/{entity_id}

Get memory health score.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `HealthScoreResponse`.

### GET /api/v1/memori/analytics/usage/{entity_id}

Get usage analytics.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `days` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `UsageAnalyticsResponse`.

### GET /api/v1/memori/analytics/top-facts/{entity_id}

Get top facts.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `entity_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `sort_by` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<object>`.

### PATCH /api/v1/memori/facts/{fact_id}/importance

Update fact importance score.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `fact_id` | path | Có | integer |
| `importance_score` | query | Có | number |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/memori/facts/{fact_id}/pin

Pin or unpin a fact.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `fact_id` | path | Có | integer |
| `pinned` | query | Có | boolean |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/search/index

Search Index.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `query` | query | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<ChunkIndex>`.

### GET /api/v1/search/timeline

Get Timeline.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `anchor_id` | query | Có | string:uuid |
| `depth_before` | query | Không | integer |
| `depth_after` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<TimelineItemSchema>`.

### POST /api/v1/search/details

Get Details.


Request body: `application/json`, schema `GetDetailsRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<ChunkDetail>`.

### GET /api/v1/tools/documents/count

Count Documents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `status` | query | Không | string |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DocumentCountResponse`.

### GET /api/v1/tools/documents/list

List Documents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `status` | query | Không | string |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__api__v1__tools__DocumentListResponse`.

### GET /api/v1/tools/documents/stats

Get Document Stats.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DocumentStatsResponse`.

### GET /api/v1/tools/documents/search

Search Documents By Name.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `query` | query | Có | string |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__api__v1__tools__DocumentListResponse`.

### GET /api/v1/tools/documents/recent

Get Recent Uploads.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `days` | query | Không | integer |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__api__v1__tools__DocumentListResponse`.

### GET /api/v1/tools/documents/largest

Get Largest Documents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__api__v1__tools__DocumentListResponse`.

### GET /api/v1/tools/documents/by-type

Get Documents By Type.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `file_type` | query | Có | string |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__api__v1__tools__DocumentListResponse`.

### GET /api/v1/tools/documents/by-date

Search By Date Range.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `days_ago` | query | Có | integer |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__api__v1__tools__DocumentListResponse`.

### GET /api/v1/tools/analytics/chat-stats

Get Chat Statistics.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `days` | query | Không | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `ChatStatsResponse`.

### GET /api/v1/tools/analytics/most-cited

Get Most Cited Documents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `limit` | query | Không | integer |
| `days` | query | Không | integer |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `MostCitedResponse`.

### GET /api/v1/tools/workspace/storage

Get Storage Usage.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StorageUsageResponse`.

### GET /api/v1/dashboard/patterns/{pattern_name}

Get Pattern Dashboard.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `pattern_name` | path | Có | string |
| `time_range_hours` | query | Không | number |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DashboardResponse`.

### GET /api/v1/dashboard/system

Get System Dashboard.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `time_range_hours` | query | Không | number |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DashboardResponse`.

### POST /api/v1/dashboard/compare

Get Comparison Dashboard.


Request body: `application/json`, schema `ComparisonDashboardRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `DashboardResponse`.

### GET /api/v1/dashboard/patterns/{pattern_name}/export/json

Export Pattern Dashboard Json.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `pattern_name` | path | Có | string |
| `time_range_hours` | query | Không | number |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/dashboard/patterns/{pattern_name}/export/html

Export Pattern Dashboard Html.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `pattern_name` | path | Có | string |
| `time_range_hours` | query | Không | number |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/dashboard/system/export/json

Export System Dashboard Json.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `time_range_hours` | query | Không | number |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/dashboard/system/export/html

Export System Dashboard Html.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `time_range_hours` | query | Không | number |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/dashboard/health

Get Health Summary.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/dashboard/patterns

List Patterns.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/feedback/like

Like Response.


Request body: `application/json`, schema `LikeFeedbackRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `FeedbackResponse`.

### POST /api/v1/feedback/dislike

Dislike Response.


Request body: `application/json`, schema `DislikeFeedbackRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `FeedbackResponse`.

### POST /api/v1/feedback/report

Report Response.


Request body: `application/json`, schema `ReportFeedbackRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `FeedbackResponse`.

### GET /api/v1/feedback/summary

Get Feedback Summary.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `pattern_name` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `FeedbackSummaryResponse`.

### POST /api/v1/voice/transcribe

Transcribe Audio.


Request body: `multipart/form-data`, schema `Body_transcribe_audio_api_v1_voice_transcribe_post`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `TranscriptionResponse`.

### GET /api/v1/voice/status

Voice Status.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/notifications/sync

Sync Inbox.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/notifications/review-reminder

Review Reminder.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `timezone_name` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/notifications/inbox

Get Inbox.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `unread_only` | query | Không | boolean |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `category` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `NotificationListResponse`.

### POST /api/v1/notifications

Create Notification.


Request body: `application/json`, schema `NotificationCreateRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `array<NotificationResponse>`.

### PUT /api/v1/notifications/{notification_id}/read

Mark Read.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `notification_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `NotificationResponse`.

### PUT /api/v1/notifications/read-all

Mark All Read.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SuccessResponse`.

### POST /api/v1/study/runs

Create Transformation Run.


Request body: `application/json`, schema `CreateStudyTransformationRunRequest`.

Response khai báo: 202, 422. Đọc service để biết conflict/quyền/state runtime.

Response 202: `application/json`, `StudyTransformationRunResponse`.

### GET /api/v1/study/runs

List Transformation Runs.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Không | string |
| `active_only` | query | Không | boolean |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyTransformationRunListResponse`.

### GET /api/v1/study/runs/{run_id}

Get Transformation Run.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyTransformationRunResponse`.

### DELETE /api/v1/study/runs/{run_id}

Delete Transformation Run.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### POST /api/v1/study/runs/{run_id}/cancel

Cancel Transformation Run.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyTransformationRunResponse`.

### POST /api/v1/study/runs/{run_id}/retry

Retry Transformation Run.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyTransformationRunResponse`.

### GET /api/v1/study/quizzes

List Quizzes.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyQuizListResponse`.

### POST /api/v1/study/quizzes

Create Quiz.


Request body: `application/json`, schema `CreateQuizRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyQuizSetResponse`.

### POST /api/v1/study/ai-edit

Ai Edit Study Text.


Request body: `application/json`, schema `StudyAIEditRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyAIEditResponse`.

### GET /api/v1/study/learner-profile

Get Learner Profile.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `LearnerProfile`.

### GET /api/v1/study/artifacts

List Artifacts.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Không | string |
| `artifact_type` | query | Không | string / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactListResponse`.

### POST /api/v1/study/artifacts

Create Artifact.


Request body: `application/json`, schema `CreateStudyArtifactRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactResponse`.

### GET /api/v1/study/artifact-summaries

List Artifact Summaries.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Không | string |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactSummaryListResponse`.

### POST /api/v1/study/artifacts/generate

Generate Artifact.


Request body: `application/json`, schema `GenerateStudyArtifactRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactResponse`.

### GET /api/v1/study/artifacts/{artifact_id}

Get Artifact.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactResponse`.

### DELETE /api/v1/study/artifacts/{artifact_id}

Delete Artifact.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### POST /api/v1/study/results/bulk-delete

Bulk Delete Study Results.


Request body: `application/json`, schema `StudyResultBulkDeleteRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyResultBulkDeleteResponse`.

### GET /api/v1/study/files

Generated Files.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `format` | query | Không | string / null |
| `page_key` | query | Không | string / null |
| `conversation_id` | query | Không | string:uuid / null |
| `agent_id` | query | Không | string:uuid / null |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/files

Create Document File.


Request body: `application/json`, schema `DocumentExportRequest`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### GET /api/v1/study/artifacts/{artifact_id}/download

Download Artifact.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/artifacts/{artifact_id}/export

Prepare Artifact Export.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |

Response khai báo: 202, 422. Đọc service để biết conflict/quyền/state runtime.

Response 202: `application/json`, `StudyArtifactExportStatusResponse`.

### GET /api/v1/study/artifacts/{artifact_id}/export/status

Get Artifact Export Status.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactExportStatusResponse`.

### POST /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}

Generate Artifact Visual.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |
| `scene_index` | path | Có | integer |

Request body: `application/json`, schema `GenerateStudyArtifactVisualRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactVisualResponse`.

### GET /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}

Get Artifact Visual.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |
| `scene_index` | path | Có | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}

Generate Artifact Shot.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |
| `scene_index` | path | Có | integer |
| `shot_index` | path | Có | integer |

Request body: `application/json`, schema `GenerateStudyArtifactVisualRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactVisualResponse`.

### GET /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}

Get Artifact Shot.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |
| `scene_index` | path | Có | integer |
| `shot_index` | path | Có | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PATCH /api/v1/study/artifacts/{artifact_id}/progress

Update Artifact Progress.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `artifact_id` | path | Có | string:uuid |

Request body: `application/json`, schema `StudyArtifactProgressRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyArtifactResponse`.

### POST /api/v1/study/outputs/notebook

Save Output To Notebook.


Request body: `application/json`, schema `SaveStudyOutputToNotebookRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `SaveStudyOutputToNotebookResponse`.

### GET /api/v1/study/quizzes/{quiz_id}

Get Quiz.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `quiz_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyQuizSetResponse`.

### DELETE /api/v1/study/quizzes/{quiz_id}

Delete Quiz.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `quiz_id` | path | Có | string:uuid |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### PATCH /api/v1/study/quizzes/{quiz_id}/attempt

Record Quiz Attempt.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `quiz_id` | path | Có | string:uuid |

Request body: `application/json`, schema `QuizAttemptRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyQuizSetResponse`.

### GET /api/v1/study/flashcards

List Flashcards.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyFlashcardListResponse`.

### POST /api/v1/study/flashcards

Create Flashcards.


Request body: `application/json`, schema `CreateFlashcardDeckRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyFlashcardDeckResponse`.

### GET /api/v1/study/flashcards/{deck_id}

Get Flashcards.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `deck_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyFlashcardDeckResponse`.

### DELETE /api/v1/study/flashcards/{deck_id}

Delete Flashcards.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `deck_id` | path | Có | string:uuid |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### PATCH /api/v1/study/flashcards/{deck_id}/cards/{card_id}

Update Flashcard Status.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `deck_id` | path | Có | string:uuid |
| `card_id` | path | Có | string |

Request body: `application/json`, schema `FlashcardStatusRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyFlashcardDeckResponse`.

### PATCH /api/v1/study/flashcards/{deck_id}/reset

Reset Flashcards.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `deck_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `StudyFlashcardDeckResponse`.

### GET /api/v1/agent-runs

List Conversation Runs.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<AgentRunControlResponse>`.

### POST /api/v1/agent-runs/{run_id}/stop

Stop Agent Run.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentEventResponse`.

### GET /api/v1/agent-runs/{run_id}/contract

Get Run Contract.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `PublicRunContract`.

### GET /api/v1/agent-runs/{run_id}/tasks

Get Team Tasks.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |
| `offset` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agent-runs/{run_id}/wait/{wait_id}

Get Actor Wait.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |
| `wait_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply

Reply To Actor.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |
| `wait_id` | path | Có | string:uuid |

Request body: `application/json`, schema `ActorReplyRequest`.

Response khai báo: 202, 422. Đọc service để biết conflict/quyền/state runtime.

Response 202: `application/json`, `object`.

### POST /api/v1/agent-runs/{run_id}/wait/{wait_id}/decision

Decide Actor Action.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |
| `wait_id` | path | Có | string:uuid |

Request body: `application/json`, schema `ActorApprovalRequest`.

Response khai báo: 202, 422. Đọc service để biết conflict/quyền/state runtime.

Response 202: `application/json`, `object`.

### GET /api/v1/agent-runs/{run_id}

Get Agent Run.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentRunResponse`.

### GET /api/v1/agent-runs/{run_id}/steps

Get Agent Run Steps.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<AgentStepResponse>`.

### GET /api/v1/agent-runs/{run_id}/events

Get Agent Run Events.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |
| `after_sequence` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentEventListResponse`.

### GET /api/v1/agent-runs/{run_id}/decisions

Get Agent Run Decisions.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<AgentDecisionResponse>`.

### GET /api/v1/agent-runs/{run_id}/recommendations

Get Agent Run Recommendations.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<StudyRecommendationResponse>`.

### GET /api/v1/agent-runs/{run_id}/approvals

Get Agent Run Approvals.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `array<HumanApprovalResponse>`.

### POST /api/v1/agent-runs/{run_id}/approvals/{approval_id}

Resolve Agent Approval.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `run_id` | path | Có | string:uuid |
| `approval_id` | path | Có | string:uuid |

Request body: `application/json`, schema `ResolveApprovalRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `HumanApprovalResponse`.

### GET /api/v1/learning/planner/goals/{item_id}

Get Goal.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `item_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PUT /api/v1/learning/planner/goals/{item_id}

Update Goal.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `item_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `GoalUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/learning/planner/goals

Create Goal.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `GoalCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### GET /api/v1/learning/planner/tasks

Tasks.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `archived` | query | Không | boolean |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/learning/planner/tasks

Create Task.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `TaskCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### PUT /api/v1/learning/planner/tasks/{item_id}

Update Task.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `item_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `TaskUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/learning/planner/tasks/{item_id}

Delete Task.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `item_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `version` | query | Có | integer |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### POST /api/v1/learning/planner/events

Create Event.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `EventCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### PUT /api/v1/learning/planner/events/{item_id}

Update Event.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `item_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `scope` | query | Không | string |
| `occurrence_key` | query | Không | string / null |

Request body: `application/json`, schema `EventUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/learning/planner/events/{item_id}

Delete Event.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `item_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `version` | query | Có | integer |
| `scope` | query | Không | string |
| `occurrence_key` | query | Không | string / null |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### GET /api/v1/learning/planner/calendar

Calendar.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `start` | query | Có | string |
| `end` | query | Có | string |
| `tzid` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/learning/planner/export

Export Calendar.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `start` | query | Có | string |
| `end` | query | Có | string |
| `tzid` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/learning/planner/reminders

Reminders.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agents/memory/{scope_kind}/{scope_id}/recall

Recall Memory.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `MemoryRecallPreview`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agents/memory/{scope_kind}/{scope_id}

List Memory.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `status` | query | Không | string |
| `query` | query | Không | string |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agents/memory/{scope_kind}/{scope_id}

Create Memory.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemoryCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/review

Review Memory.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `entry_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemoryResolve`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agents/memory/{scope_kind}/{scope_id}/merge

Merge Memories.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemoryMerge`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/restore

Restore Memory.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `entry_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemoryRestore`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/undo-merge

Undo Memory Merge.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `entry_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemoryUndoMerge`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/history

Memory History.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `entry_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PUT /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}

Update Memory.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `scope_kind` | path | Có | string |
| `scope_id` | path | Có | string:uuid |
| `entry_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemoryUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agents/groups

List Groups.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agents/groups

Create Group.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentGroupCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### GET /api/v1/agents/skills

List Skills.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agents/skills

Create Skill.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `SkillCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### GET /api/v1/agents/skills/{skill_id}

Get Skill.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `skill_id` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PUT /api/v1/agents/skills/{skill_id}

Update Skill.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `skill_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `SkillUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/agents/skills/{skill_id}

Delete Skill.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `skill_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `expected_revision` | query | Có | integer |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### GET /api/v1/agents/conversations/{conversation_id}/group

Get Group.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PUT /api/v1/agents/conversations/{conversation_id}/group

Save Group.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentGroupUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agents/conversations/{conversation_id}/files

Agent Files.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/agents/conversations/{conversation_id}/whiteboard

Pin Group Answer.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `GroupWhiteboardPin`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### DELETE /api/v1/agents/conversations/{conversation_id}/whiteboard/{entry_id}

Unpin Group Answer.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `entry_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `expected_revision` | query | Có | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agents/catalog

Agent Catalog.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agents

List Agents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentListResponse`.

### POST /api/v1/agents

Create Agent.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `AgentResponse`.

### GET /api/v1/agents/conversations/{conversation_id}/members

Conversation Agents.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |
| `include_removed` | query | Không | boolean |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentMemberListResponse`.

### POST /api/v1/agents/conversations/{conversation_id}/members

Add Conversation Agent.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemberCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `AgentMemberResponse`.

### PUT /api/v1/agents/conversations/{conversation_id}/members/{agent_id}

Update Conversation Agent.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `conversation_id` | path | Có | string:uuid |
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentMemberUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentMemberResponse`.

### GET /api/v1/agents/{agent_id}/revisions

Agent Revisions.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentRevisionListResponse`.

### POST /api/v1/agents/{agent_id}/conversations

Start Agent Chat.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentChatStart`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### GET /api/v1/agents/{agent_id}/conversations

Agent Chat History.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `limit` | query | Không | integer |
| `offset` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/agents/{agent_id}

Get Agent.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentResponse`.

### PUT /api/v1/agents/{agent_id}

Update Agent.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `AgentResponse`.

### DELETE /api/v1/agents/{agent_id}

Delete Agent.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `expected_revision` | query | Có | integer |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### POST /api/v1/agents/{agent_id}/clone

Clone Agent.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `agent_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Request body: `application/json`, schema `AgentClone`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `AgentResponse`.

### GET /api/v1/preferences

Get Preferences.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__schemas__preferences__PreferenceResponse`.

### PUT /api/v1/preferences

Update Preferences.


Request body: `application/json`, schema `PreferenceUpdate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `app__schemas__preferences__PreferenceResponse`.

### POST /api/v1/study/notebook-assistant/{page_key}/promote

Promote.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |

Request body: `application/json`, schema `NotebookPromote`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/study/notebook-assistant/{page_key}/anchors

Anchors.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### PUT /api/v1/study/notebook-assistant/{page_key}/anchors

Save Anchor.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |

Request body: `application/json`, schema `NotebookAnchorWrite`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/study/notebook-assistant/{page_key}/threads

Threads.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `offset` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/notebook-assistant/{page_key}/threads

Create Thread.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |

Request body: `application/json`, schema `NotebookThreadCreate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/study/notebook-assistant/{page_key}/proposals

Proposals.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `thread_id` | query | Không | string:uuid / null |
| `offset` | query | Không | integer |
| `limit` | query | Không | integer |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/notebook-assistant/{page_key}/proposals

Suggest.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |

Request body: `application/json`, schema `NotebookProposalCreate`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/notebook-assistant/{page_key}/proposals/{proposal_id}/resolve

Resolve.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |
| `proposal_id` | path | Có | string:uuid |

Request body: `application/json`, schema `NotebookProposalResolve`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/study/notebook-assistant/{page_key}

History.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `thread_id` | query | Không | string:uuid / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `NotebookAssistantHistory`.

### DELETE /api/v1/study/notebook-assistant/{page_key}

Reset.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |
| `workspace_id` | query | Có | string:uuid |
| `expected_revision` | query | Có | integer |
| `thread_id` | query | Không | string:uuid / null |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `NotebookAssistantHistory`.

### POST /api/v1/study/notebook-assistant/{page_key}/stream

Send.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `page_key` | path | Có | string |

Request body: `application/json`, schema `NotebookAssistantSend`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

Với SSE phải đọc event/terminal và receipt đã lưu; HTTP 200 không tự chứng minh lượt thành công.

### GET /api/v1/chat/research/capabilities

Capabilities.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/chat/research

Research.


Request body: `application/json`, schema `ResearchConsent`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### DELETE /api/v1/chat/research/{research_id}

Revoke.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `research_id` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |
| `conversation_id` | query | Có | string:uuid |

Response khai báo: 204, 422. Đọc service để biết conflict/quyền/state runtime.

### GET /api/v1/study/internal-research

Listing.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/internal-research

Create.


Request body: `application/json`, schema `ResearchCreate`.

Response khai báo: 201, 422. Đọc service để biết conflict/quyền/state runtime.

Response 201: `application/json`, `object`.

### GET /api/v1/study/internal-research/{key}

Read.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `key` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/internal-research/{key}/actions

Action.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `key` | path | Có | string:uuid |

Request body: `application/json`, schema `ResearchAction`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/study/internal-research/{key}/export

Export.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `key` | path | Có | string:uuid |

Request body: `application/json`, schema `ResearchExport`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/learning/journeys/{key}

Read.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `key` | path | Có | string:uuid |
| `workspace_id` | query | Có | string:uuid |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/learning/journeys/{key}/outline

Outline.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `key` | path | Có | string:uuid |

Request body: `application/json`, schema `JourneyOutline`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/learning/journeys/{key}/actions

Action.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `key` | path | Có | string:uuid |

Request body: `application/json`, schema `JourneyAction`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/v1/learning/journeys/{key}/attempts

Attempt.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `key` | path | Có | string:uuid |

Request body: `application/json`, schema `JourneyAttempt`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/oauth/google/login

Google Login.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/oauth/google/callback

Google Callback.

| Tham số | Vị trí | Bắt buộc | Kiểu |
|---|---|---|---|
| `code` | query | Có | string |
| `state` | query | Không | string |

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/v1/oauth/accounts

List Accounts.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `text/html`, `string`.

### POST /api/rag/ingest

Ingest Document.


Request body: `application/json`, schema `RagIngestRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### POST /api/rag/query

Query Rag.


Request body: `application/json`, schema `RagQueryRequest`.

Response khai báo: 200, 422. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `RagQueryResponse`.

### GET /api/rag/status

Get Rag Status.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

### GET /api/health

Health Check.


Response khai báo: 200. Đọc service để biết conflict/quyền/state runtime.

Response 200: `application/json`, `object`.

## Phụ Lục F. Trường Payload Trọng Tâm

### ActorApprovalRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_action_hash` | `string` | Có | Theo validation trong schema/service. |
| `decision` | `string (approve, reject)` | Có | Theo validation trong schema/service. |

### ActorReplyRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `content` | `string` | Có | Theo validation trong schema/service. |

### AddMemberRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string:email` | Có | Theo validation trong schema/service. |
| `role` | `string` | Không | Theo validation trong schema/service. |

### AddRefreshTokenRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string` | Không | Theo validation trong schema/service. |
| `refresh_token` | `string` | Có | Theo validation trong schema/service. |

### AdminCreateUserRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string:email` | Có | Theo validation trong schema/service. |
| `password` | `string` | Có | Theo validation trong schema/service. |
| `full_name` | `string / null` | Không | Theo validation trong schema/service. |
| `role` | `string` | Không | Theo validation trong schema/service. |
| `is_active` | `boolean` | Không | Theo validation trong schema/service. |

### AdminCreateWorkspaceRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Có | Theo validation trong schema/service. |

### AdminResetPasswordRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `new_password` | `string` | Có | Theo validation trong schema/service. |

### AdminTransferWorkspaceOwnerRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `new_owner_id` | `string:uuid` | Có | Theo validation trong schema/service. |

### AdminUpdateRoleRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `role` | `string` | Có | Theo validation trong schema/service. |

### AdminUpdateUserRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `full_name` | `string / null` | Không | Theo validation trong schema/service. |
| `is_active` | `boolean / null` | Không | Theo validation trong schema/service. |

### AdminUpdateWorkspaceMembershipRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `role` | `string` | Có | Theo validation trong schema/service. |

### AdminUpdateWorkspaceRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Có | Theo validation trong schema/service. |

### AgentChatStart

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |

### AgentClone

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `name` | `string` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |

### AgentCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Có | Theo validation trong schema/service. |
| `description` | `string` | Không | Theo validation trong schema/service. |
| `icon` | `string (bot, book, search, graduation-cap, shield)` | Không | Theo validation trong schema/service. |
| `appearance` | `AgentAppearance` | Không | Theo validation trong schema/service. |
| `status` | `string (enabled, disabled)` | Không | Theo validation trong schema/service. |
| `config` | `AgentConfig` | Không | Theo validation trong schema/service. |
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |

### AgentGroupCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Có | Theo validation trong schema/service. |
| `description` | `string` | Không | Theo validation trong schema/service. |
| `appearance` | `AgentAppearance` | Không | Theo validation trong schema/service. |
| `enabled` | `boolean` | Không | Theo validation trong schema/service. |
| `coordinator_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `skill_ids` | `array<string>` | Không | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid>` | Không | Theo validation trong schema/service. |
| `memory` | `array<string>` | Không | Theo validation trong schema/service. |
| `member_instructions` | `object` | Không | Theo validation trong schema/service. |
| `whiteboard` | `array<GroupWhiteboardEntry>` | Không | Theo validation trong schema/service. |
| `max_rounds` | `integer` | Không | Theo validation trong schema/service. |
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `member_ids` | `array<string:uuid>` | Có | Theo validation trong schema/service. |

### AgentGroupUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Không | Theo validation trong schema/service. |
| `description` | `string` | Không | Theo validation trong schema/service. |
| `appearance` | `AgentAppearance` | Không | Theo validation trong schema/service. |
| `enabled` | `boolean` | Không | Theo validation trong schema/service. |
| `coordinator_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `skill_ids` | `array<string>` | Không | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid>` | Không | Theo validation trong schema/service. |
| `memory` | `array<string>` | Không | Theo validation trong schema/service. |
| `member_instructions` | `object` | Không | Theo validation trong schema/service. |
| `whiteboard` | `array<GroupWhiteboardEntry>` | Không | Theo validation trong schema/service. |
| `max_rounds` | `integer` | Không | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |

### AgentMemberCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `agent_id` | `string:uuid` | Có | Theo validation trong schema/service. |

### AgentMemberUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_version` | `integer` | Có | Theo validation trong schema/service. |
| `status` | `string (active, removed)` | Có | Theo validation trong schema/service. |

### AgentMemoryCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `content` | `string` | Có | Theo validation trong schema/service. |
| `expiry_days` | `integer / null` | Không | Theo validation trong schema/service. |

### AgentMemoryMerge

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `content` | `string` | Có | Theo validation trong schema/service. |
| `expiry_days` | `integer / null` | Không | Theo validation trong schema/service. |
| `sources` | `array<AgentMemoryMergeSource>` | Có | Theo validation trong schema/service. |

### AgentMemoryResolve

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `action` | `string (approve, reject, delete)` | Có | Theo validation trong schema/service. |

### AgentMemoryRestore

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `target_revision` | `integer` | Có | Theo validation trong schema/service. |

### AgentMemoryUndoMerge

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |

### AgentMemoryUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `content` | `string` | Có | Theo validation trong schema/service. |
| `expiry_days` | `integer / null` | Không | Theo validation trong schema/service. |

### AgentUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Có | Theo validation trong schema/service. |
| `description` | `string` | Không | Theo validation trong schema/service. |
| `icon` | `string (bot, book, search, graduation-cap, shield)` | Không | Theo validation trong schema/service. |
| `appearance` | `AgentAppearance` | Không | Theo validation trong schema/service. |
| `status` | `string (enabled, disabled)` | Không | Theo validation trong schema/service. |
| `config` | `AgentConfig` | Không | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |

### AttributeCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `attributes` | `object` | Có | Dict of attributes {key: value} |

### Body_transcribe_audio_api_v1_voice_transcribe_post

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `audio` | `string` | Có | Audio file (webm/wav/mp3/ogg) |
| `language` | `string / null` | Không | Language hint, e.g. 'vi' or 'en'. Auto-detect if omitted. |

### Body_upload_document_api_v1_documents_upload_post

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `file` | `string` | Có | Theo validation trong schema/service. |

### Body_upload_document_to_workspace_api_v1_workspaces__workspace_id__documents_upload_post

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `file` | `string` | Có | Theo validation trong schema/service. |

### Body_upload_user_avatar_api_v1_admin_users__user_id__avatar_post

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `file` | `string` | Có | Theo validation trong schema/service. |

### CategoryCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Có | Theo validation trong schema/service. |
| `description` | `string / null` | Không | Theo validation trong schema/service. |
| `icon` | `string / null` | Không | Theo validation trong schema/service. |
| `color` | `string / null` | Không | Theo validation trong schema/service. |

### CategoryUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string / null` | Không | Theo validation trong schema/service. |
| `description` | `string / null` | Không | Theo validation trong schema/service. |
| `icon` | `string / null` | Không | Theo validation trong schema/service. |
| `color` | `string / null` | Không | Theo validation trong schema/service. |
| `display_order` | `integer / null` | Không | Theo validation trong schema/service. |

### ChangePasswordRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `otp` | `string` | Có | Theo validation trong schema/service. |
| `current_password` | `string` | Có | Theo validation trong schema/service. |
| `new_password` | `string` | Có | Theo validation trong schema/service. |

### ChatStreamRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `question` | `string` | Có | Theo validation trong schema/service. |
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid> / null` | Không | Filter by document IDs |
| `source_constraint` | `string / null` | Không | Require verified repository-document evidence; no model-knowledge or web fallback |
| `top_k` | `integer` | Không | Theo validation trong schema/service. |
| `agent_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `web_research_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `agent_revision` | `integer / null` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Specific model to use (e.g., 'claude-sonnet-4-6') |
| `has_image` | `boolean` | Không | Whether the request contains an image |
| `image_data` | `string / null` | Không | Base64 encoded image data |
| `image_mime_type` | `string / null` | Không | MIME type of the image |
| `image_generation_mode` | `boolean` | Không | If true, image-generation requests may create images |
| `conversation_id` | `string:uuid` | Có | Conversation ID for contextual streaming |
| `idempotency_key` | `string / null` | Không | Theo validation trong schema/service. |
| `execution_mode` | `string (auto, fast, rag, multi_agent)` | Không | Theo validation trong schema/service. |
| `agent_variant` | `string (p0, p1, p2, p3)` | Không | Theo validation trong schema/service. |
| `max_agent_steps` | `integer / null` | Không | Theo validation trong schema/service. |
| `max_replans` | `integer / null` | Không | Theo validation trong schema/service. |
| `approval_mode` | `string (auto, manual)` | Không | Theo validation trong schema/service. |

### ComparisonDashboardRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `time_range_hours` | `number` | Không | Time range in hours for metrics |
| `pattern_names` | `array<string>` | Có | List of patterns to compare |

### ConversationBulkDeleteRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `conversation_ids` | `array<string:uuid>` | Có | Theo validation trong schema/service. |

### ConversationCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string / null` | Không | Theo validation trong schema/service. |

### ConversationNoteUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `note` | `string / null` | Không | Theo validation trong schema/service. |

### ConversationUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string / null` | Không | Theo validation trong schema/service. |

### CreateFlashcardDeckRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `title` | `string / null` | Không | Theo validation trong schema/service. |
| `source_text` | `string / null` | Không | Theo validation trong schema/service. |
| `topic` | `string / null` | Không | Theo validation trong schema/service. |
| `instruction` | `string / null` | Không | Theo validation trong schema/service. |
| `count` | `integer` | Không | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid> / null` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Theo validation trong schema/service. |
| `output_language` | `string (vi, en)` | Không | Theo validation trong schema/service. |

### CreateQuizRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `title` | `string / null` | Không | Theo validation trong schema/service. |
| `source_text` | `string / null` | Không | Theo validation trong schema/service. |
| `topic` | `string / null` | Không | Theo validation trong schema/service. |
| `instruction` | `string / null` | Không | Theo validation trong schema/service. |
| `count` | `integer` | Không | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid> / null` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Theo validation trong schema/service. |
| `output_language` | `string (vi, en)` | Không | Theo validation trong schema/service. |

### CreateStudyArtifactRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `artifact_type` | `string` | Có | Theo validation trong schema/service. |
| `title` | `string` | Có | Theo validation trong schema/service. |
| `content_markdown` | `string` | Có | Theo validation trong schema/service. |
| `source_mode` | `string` | Không | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid> / null` | Không | Theo validation trong schema/service. |
| `source_chunks` | `array<StudySourceChunk>` | Không | Theo validation trong schema/service. |
| `meta` | `object` | Không | Theo validation trong schema/service. |

### CreateStudyTransformationRunRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `artifact_type` | `string` | Có | Theo validation trong schema/service. |
| `title` | `string` | Có | Theo validation trong schema/service. |
| `instruction` | `string` | Có | Theo validation trong schema/service. |
| `source_text` | `string / null` | Không | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid> / null` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Theo validation trong schema/service. |
| `count` | `integer` | Không | Theo validation trong schema/service. |
| `output_language` | `string (vi, en)` | Không | Theo validation trong schema/service. |
| `multiple_choice_count` | `integer / null` | Không | Theo validation trong schema/service. |
| `essay_count` | `integer / null` | Không | Theo validation trong schema/service. |
| `summary_level` | `string (short, standard, detailed) / null` | Không | Theo validation trong schema/service. |
| `idempotency_key` | `string` | Có | Theo validation trong schema/service. |

### CreateWorkspaceRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string` | Có | Theo validation trong schema/service. |
| `plan` | `string` | Không | Theo validation trong schema/service. |
| `answer_policy` | `string` | Không | Theo validation trong schema/service. |
| `evidence_threshold` | `number` | Không | Theo validation trong schema/service. |
| `allow_function_calling` | `boolean` | Không | Theo validation trong schema/service. |

### DislikeFeedbackRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `message_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `source_run_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `conversation_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `source_exchange_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `reason` | `string / null` | Không | Theo validation trong schema/service. |
| `issue_type` | `string / null` | Không | Type of issue: hallucination, irrelevant, incomplete, incorrect, inappropriate, too_verbose, too_brief, other |
| `metadata` | `object / null` | Không | Theo validation trong schema/service. |

### DocumentExportRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `source_kind` | `string (chat, notebook)` | Có | Theo validation trong schema/service. |
| `source_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `format` | `string (md, txt, csv, json, docx, xlsx, pdf, pptx)` | Có | Theo validation trong schema/service. |
| `conversation_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `page_key` | `string / null` | Không | Theo validation trong schema/service. |
| `source_run_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `source_exchange_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |

### DocumentTitleUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |

### EventCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |
| `notes` | `string` | Không | Theo validation trong schema/service. |
| `start` | `string` | Có | Theo validation trong schema/service. |
| `end` | `string` | Có | Theo validation trong schema/service. |
| `tzid` | `string` | Không | Theo validation trong schema/service. |
| `all_day` | `boolean` | Không | Theo validation trong schema/service. |
| `rrule` | `string / null` | Không | Theo validation trong schema/service. |
| `reminders` | `array<integer>` | Không | Theo validation trong schema/service. |
| `task_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |

### EventUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |
| `notes` | `string` | Không | Theo validation trong schema/service. |
| `start` | `string` | Có | Theo validation trong schema/service. |
| `end` | `string` | Có | Theo validation trong schema/service. |
| `tzid` | `string` | Không | Theo validation trong schema/service. |
| `all_day` | `boolean` | Không | Theo validation trong schema/service. |
| `rrule` | `string / null` | Không | Theo validation trong schema/service. |
| `reminders` | `array<integer>` | Không | Theo validation trong schema/service. |
| `task_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `version` | `integer` | Có | Theo validation trong schema/service. |

### FactBulkDeleteRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `fact_ids` | `array<integer>` | Có | Theo validation trong schema/service. |

### FactContentUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `content` | `string` | Có | Theo validation trong schema/service. |
| `expected_content_hash` | `string / null` | Không | Theo validation trong schema/service. |

### FactCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `content` | `string` | Có | Fact content |
| `importance_score` | `number` | Không | Theo validation trong schema/service. |
| `memory_type` | `string` | Không | Theo validation trong schema/service. |
| `source_type` | `string` | Không | Theo validation trong schema/service. |

### FlashcardStatusRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `status` | `string (known, review)` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string` | Có | Theo validation trong schema/service. |

### ForgotPasswordRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string:email` | Có | Theo validation trong schema/service. |
| `otp` | `string` | Có | Theo validation trong schema/service. |
| `new_password` | `string` | Có | Theo validation trong schema/service. |

### GenerateRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `prompt` | `string` | Có | Theo validation trong schema/service. |
| `model` | `string` | Không | Model to use |
| `system_prompt` | `string / null` | Không | Theo validation trong schema/service. |
| `max_tokens` | `integer` | Không | Theo validation trong schema/service. |
| `temperature` | `number` | Không | Theo validation trong schema/service. |

### GenerateStudyArtifactRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `artifact_type` | `string` | Có | Theo validation trong schema/service. |
| `title` | `string` | Có | Theo validation trong schema/service. |
| `instruction` | `string` | Có | Theo validation trong schema/service. |
| `source_text` | `string / null` | Không | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid> / null` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Theo validation trong schema/service. |
| `output_language` | `string (vi, en)` | Không | Theo validation trong schema/service. |

### GenerateStudyArtifactVisualRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `model` | `string / null` | Không | Theo validation trong schema/service. |

### GetDetailsRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `chunk_ids` | `array<string:uuid>` | Có | Chunk IDs to fetch |

### GoalCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |
| `target_at` | `string:date-time / null` | Không | Theo validation trong schema/service. |
| `available_minutes_per_day` | `integer / null` | Không | Theo validation trong schema/service. |
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |

### GoalUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |
| `target_at` | `string:date-time / null` | Không | Theo validation trong schema/service. |
| `available_minutes_per_day` | `integer / null` | Không | Theo validation trong schema/service. |
| `revision` | `string:date-time` | Có | Theo validation trong schema/service. |

### GroupWhiteboardPin

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `source_message_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `source_run_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `source_exchange_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `quote` | `string / null` | Không | Theo validation trong schema/service. |

### ImageGenerateRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `prompt` | `string` | Có | Text description of the image |
| `num_images` | `integer` | Không | Number of images to generate |
| `aspect_ratio` | `string` | Không | Aspect ratio (1:1, 3:4, 4:3, 9:16, 16:9) |
| `negative_prompt` | `string / null` | Không | What to avoid in the image |
| `model` | `string / null` | Không | Exact image model, or auto-image |
| `reference_image_data` | `string / null` | Không | Base64/data URI for native FLUX.2 reference editing |

### JourneyAction

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `action` | `string (commit, start, pause, resume, hint, question, finish, archive)` | Có | Theo validation trong schema/service. |
| `objective_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `resource_kind` | `string (quiz, flashcards, artifact) / null` | Không | Theo validation trong schema/service. |
| `resource_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `text` | `string` | Không | Theo validation trong schema/service. |
| `override` | `boolean` | Không | Theo validation trong schema/service. |

### JourneyAttempt

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `answers` | `array<integer / null>` | Có | Theo validation trong schema/service. |

### JourneyOutline

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `profile` | `DeclaredProfile` | Không | Theo validation trong schema/service. |
| `modules` | `array<Module>` | Có | Theo validation trong schema/service. |

### LikeFeedbackRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `message_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `source_run_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `conversation_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `source_exchange_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `metadata` | `object / null` | Không | Theo validation trong schema/service. |

### LoginRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string:email` | Có | Theo validation trong schema/service. |
| `password` | `string` | Có | Theo validation trong schema/service. |

### MemoryRecallPreview

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `query` | `string` | Có | Theo validation trong schema/service. |

### MessageCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `content` | `string` | Có | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid> / null` | Không | Filter by document IDs |
| `source_constraint` | `string / null` | Không | Require verified repository-document evidence; no model-knowledge or web fallback |
| `top_k` | `integer` | Không | Theo validation trong schema/service. |
| `agent_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `web_research_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `agent_revision` | `integer / null` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Specific model to use (e.g., 'claude-sonnet-4-6') |
| `has_image` | `boolean` | Không | Whether the request contains an image |
| `image_data` | `string / null` | Không | Base64 encoded image data |
| `image_mime_type` | `string / null` | Không | MIME type of the image |
| `image_generation_mode` | `boolean` | Không | If true, image-generation requests may create images |
| `idempotency_key` | `string / null` | Không | Theo validation trong schema/service. |
| `execution_mode` | `string (auto, fast, rag, multi_agent)` | Không | Theo validation trong schema/service. |
| `agent_variant` | `string (p0, p1, p2, p3)` | Không | Theo validation trong schema/service. |
| `max_agent_steps` | `integer / null` | Không | Theo validation trong schema/service. |
| `max_replans` | `integer / null` | Không | Theo validation trong schema/service. |
| `approval_mode` | `string (auto, manual)` | Không | Theo validation trong schema/service. |

### NotebookAnchorWrite

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `thread_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `page_hash` | `string` | Có | Theo validation trong schema/service. |
| `block_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `start` | `integer` | Có | Theo validation trong schema/service. |
| `end` | `integer` | Có | Theo validation trong schema/service. |
| `text` | `string` | Có | Theo validation trong schema/service. |

### NotebookAssistantSend

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `thread_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `question` | `string` | Có | Theo validation trong schema/service. |
| `page_content` | `string` | Không | Theo validation trong schema/service. |
| `selection` | `string` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Theo validation trong schema/service. |
| `output_language` | `string (vi, en)` | Không | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string` | Có | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid>` | Không | Theo validation trong schema/service. |
| `has_image` | `boolean` | Không | Theo validation trong schema/service. |
| `image_data` | `string / null` | Không | Theo validation trong schema/service. |
| `image_mime_type` | `string / null` | Không | Theo validation trong schema/service. |

### NotebookPromote

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `page_content` | `string` | Có | Theo validation trong schema/service. |
| `expected_page_hash` | `string` | Có | Theo validation trong schema/service. |
| `confirmed` | `boolean` | Có | Theo validation trong schema/service. |

### NotebookProposalCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `thread_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `message_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `operation` | `string (insert, replace, delete, comment)` | Có | Theo validation trong schema/service. |
| `page_hash` | `string` | Có | Theo validation trong schema/service. |
| `start` | `integer` | Có | Theo validation trong schema/service. |
| `end` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `artifact_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `artifact_kind` | `string (quiz, flashcards, artifact) / null` | Không | Theo validation trong schema/service. |

### NotebookProposalResolve

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `decision` | `string (accept, reject)` | Có | Theo validation trong schema/service. |
| `expected_page_hash` | `string` | Có | Theo validation trong schema/service. |

### NotebookThreadCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `title` | `string` | Không | Theo validation trong schema/service. |

### NotificationCreateRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |
| `message` | `string` | Có | Theo validation trong schema/service. |
| `type` | `string` | Không | Theo validation trong schema/service. |
| `severity` | `string` | Không | Theo validation trong schema/service. |
| `action_url` | `string / null` | Không | Theo validation trong schema/service. |
| `recipient_user_ids` | `array<string:uuid> / null` | Không | Theo validation trong schema/service. |
| `broadcast` | `boolean` | Không | Theo validation trong schema/service. |

### OAuthCallbackRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `code` | `string` | Có | Theo validation trong schema/service. |
| `redirect_uri` | `string` | Có | Theo validation trong schema/service. |
| `state` | `string / null` | Không | Theo validation trong schema/service. |

### OAuthExchangeRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `code` | `string` | Có | Theo validation trong schema/service. |
| `browser_nonce` | `string` | Có | Theo validation trong schema/service. |

### OTPRequestRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string:email` | Có | Theo validation trong schema/service. |
| `intent_id` | `string` | Có | Theo validation trong schema/service. |

### OTPVerifyRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string:email` | Có | Theo validation trong schema/service. |
| `intent_id` | `string` | Có | Theo validation trong schema/service. |
| `otp` | `string` | Có | Theo validation trong schema/service. |

### PendingFactApproval

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `importance_score` | `number` | Không | Theo validation trong schema/service. |

### PreferenceCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `preferences` | `object` | Có | Dict of preferences {key: value} |

### PreferenceUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `display` | `DisplayPreferences` | Không | Theo validation trong schema/service. |
| `reminders` | `ReminderPreferences` | Không | Theo validation trong schema/service. |
| `revision` | `integer` | Có | Theo validation trong schema/service. |

### PresignedUploadRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `filename` | `string` | Có | Theo validation trong schema/service. |
| `size` | `integer` | Có | Theo validation trong schema/service. |
| `mime_type` | `string / null` | Không | Theo validation trong schema/service. |

### QuizAttemptRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `answers` | `array<integer / null>` | Có | Theo validation trong schema/service. |
| `score` | `integer / null` | Không | Theo validation trong schema/service. |
| `total` | `integer / null` | Không | Theo validation trong schema/service. |
| `duration_seconds` | `integer / null` | Không | Theo validation trong schema/service. |
| `idempotency_key` | `string` | Có | Theo validation trong schema/service. |

### RagIngestRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `docId` | `string / null` | Không | Theo validation trong schema/service. |
| `jobId` | `string / null` | Không | Theo validation trong schema/service. |

### RagQueryRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `question` | `string` | Có | Theo validation trong schema/service. |
| `mode` | `string` | Không | Theo validation trong schema/service. |
| `vlmEnhanced` | `boolean` | Không | Theo validation trong schema/service. |

### RecallRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `query` | `string` | Có | Query to search for relevant facts |
| `limit` | `integer` | Không | Theo validation trong schema/service. |

### RegisterRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `email` | `string:email` | Có | Theo validation trong schema/service. |
| `password` | `string` | Có | Theo validation trong schema/service. |
| `full_name` | `string / null` | Không | Theo validation trong schema/service. |

### ReportFeedbackRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `message_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `source_run_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `conversation_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `source_exchange_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `issue_type` | `string` | Có | Type of issue being reported |
| `description` | `string` | Có | Detailed description of the issue |
| `expected_response` | `string / null` | Không | What was the expected response |
| `metadata` | `object / null` | Không | Theo validation trong schema/service. |

### ResearchAction

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `idempotency_key` | `string:uuid` | Có | Theo validation trong schema/service. |
| `action` | `string (approve, step, cancel, resume)` | Có | Theo validation trong schema/service. |

### ResearchConsent

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `conversation_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `queries` | `array<string>` | Có | Theo validation trong schema/service. |
| `domains` | `array<string>` | Không | Theo validation trong schema/service. |
| `consent` | `boolean` | Có | Theo validation trong schema/service. |
| `agent_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `agent_revision` | `integer / null` | Không | Theo validation trong schema/service. |

### ResearchCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `requirement` | `string` | Có | Theo validation trong schema/service. |
| `sections` | `array<ResearchSection>` | Có | Theo validation trong schema/service. |
| `document_ids` | `array<string:uuid>` | Có | Theo validation trong schema/service. |
| `retrieval_budget` | `integer` | Không | Theo validation trong schema/service. |

### ResearchExport

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |
| `format` | `string (md, txt, csv, json, docx, xlsx, pdf, pptx)` | Có | Theo validation trong schema/service. |

### ResolveApprovalRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `action` | `string` | Có | Theo validation trong schema/service. |
| `comment` | `string / null` | Không | Theo validation trong schema/service. |

### SaveApiKeyRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `provider` | `string` | Có | Theo validation trong schema/service. |
| `api_key` | `string` | Có | Theo validation trong schema/service. |
| `account_id` | `string / null` | Không | Theo validation trong schema/service. |

### SaveStudyOutputToNotebookRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `output_kind` | `string (artifact, quiz, flashcards)` | Có | Theo validation trong schema/service. |
| `output_id` | `string:uuid` | Có | Theo validation trong schema/service. |
| `title` | `string` | Có | Theo validation trong schema/service. |
| `content` | `string` | Có | Theo validation trong schema/service. |

### SetCategoryRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `category_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |

### SkillCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `markdown` | `string` | Có | Theo validation trong schema/service. |

### SkillUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |
| `markdown` | `string` | Có | Theo validation trong schema/service. |
| `expected_revision` | `integer` | Có | Theo validation trong schema/service. |

### StudyAIEditRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `instruction` | `string` | Có | Theo validation trong schema/service. |
| `selected_text` | `string` | Có | Theo validation trong schema/service. |
| `full_text` | `string / null` | Không | Theo validation trong schema/service. |
| `mode` | `string (rewrite, expand, summarize, insert_after)` | Không | Theo validation trong schema/service. |
| `model` | `string / null` | Không | Theo validation trong schema/service. |

### StudyArtifactProgressRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `progress` | `object` | Không | Theo validation trong schema/service. |
| `study_status` | `string (in_progress, completed) / null` | Không | Theo validation trong schema/service. |

### StudyResultBulkDeleteRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `workspace_id` | `string` | Có | Theo validation trong schema/service. |
| `items` | `array<StudyResultBulkDeleteItem>` | Có | Theo validation trong schema/service. |

### TaskCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |
| `notes` | `string` | Không | Theo validation trong schema/service. |
| `status` | `string (todo, doing, done)` | Không | Theo validation trong schema/service. |
| `due_date` | `string:date / null` | Không | Theo validation trong schema/service. |
| `archived` | `boolean` | Không | Theo validation trong schema/service. |
| `link_kind` | `string (quiz, flashcards, artifact, conversation, goal) / null` | Không | Theo validation trong schema/service. |
| `link_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `id` | `string:uuid` | Không | Theo validation trong schema/service. |

### TaskUpdate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `title` | `string` | Có | Theo validation trong schema/service. |
| `notes` | `string` | Không | Theo validation trong schema/service. |
| `status` | `string (todo, doing, done)` | Không | Theo validation trong schema/service. |
| `due_date` | `string:date / null` | Không | Theo validation trong schema/service. |
| `archived` | `boolean` | Không | Theo validation trong schema/service. |
| `link_kind` | `string (quiz, flashcards, artifact, conversation, goal) / null` | Không | Theo validation trong schema/service. |
| `link_id` | `string:uuid / null` | Không | Theo validation trong schema/service. |
| `version` | `integer` | Có | Theo validation trong schema/service. |

### TripleCreate

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `subject_name` | `string` | Có | Theo validation trong schema/service. |
| `subject_type` | `string / null` | Không | Theo validation trong schema/service. |
| `predicate` | `string` | Có | Theo validation trong schema/service. |
| `object_name` | `string` | Có | Theo validation trong schema/service. |
| `object_type` | `string / null` | Không | Theo validation trong schema/service. |
| `memory_type` | `string` | Không | Theo validation trong schema/service. |
| `source_type` | `string` | Không | Theo validation trong schema/service. |

### UpdateMemberRoleRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `role` | `string` | Có | Theo validation trong schema/service. |

### UpdateWorkspaceRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `name` | `string / null` | Không | Theo validation trong schema/service. |
| `answer_policy` | `string / null` | Không | Theo validation trong schema/service. |
| `evidence_threshold` | `number / null` | Không | Theo validation trong schema/service. |
| `allow_function_calling` | `boolean / null` | Không | Theo validation trong schema/service. |

### UploadFromUrlRequest

| Trường | Kiểu / schema | Bắt buộc | Mô tả |
|---|---|---|---|
| `url` | `string:uri` | Có | Theo validation trong schema/service. |
| `title` | `string / null` | Không | Theo validation trong schema/service. |
| `source_type` | `string (web, youtube)` | Không | Theo validation trong schema/service. |

<a id="phu-luc-g"></a>
## Phụ Lục G. Đối Chiếu Từng PUML Và Toàn Bộ Note
Phụ lục được trích tự động từ 10 sơ đồ full-flow và 4 sơ đồ surfaces. Mỗi note/legend được giữ nguyên để không bỏ mất điều kiện nhỏ trong sơ đồ; chương tham chiếu giải nghĩa bằng tiếng Việt. Các nhánh được liệt kê để người học tự lần đường đi. Đây là kiểm kê tĩnh, **không phải 14 bài test đã pass**. File `HUONG_DAN_HOC_VA_BAO_VE_THEDOCAI.uml-index.json` bên cạnh tài liệu chứa mọi statement có số dòng và SHA256, kể cả activity, cạnh, vùng và cạnh hidden chỉ bố cục. Không đưa `targets` hoặc `reference_repos` vào hiện thực sản phẩm.

### 01_system_architecture_full.puml
Nguồn: `docs/uml/01_system_architecture_full.puml`. Đọc chương **22.1, 23.1**. Bản đồ thành phần, không phải thứ tự chạy mọi request.
Kiểm kê: 0 activity; 0 nhánh/điều kiện; 16 note; 1 legend; 0 dấu fork/split; 0 cạnh bố cục.

**Note tại dòng 21 (S0007)**

> **SSE Stream Consumer**  
> - sendMessageStream()  
> - Existing chat events + versioned agent events  
> - Model/Doc comboboxes  


**Note tại dòng 41 (S0020)**

> **Main chat orchestrator**  
> 8-stage SSE pipeline  


**Note tại dòng 46 (S0022)**

> DB CRUD only  


**Note tại dòng 70 (S0045)**

> Structured trace only; no chain-of-thought.  
> Bounded steps, replans, tools, tokens, deadline  
> and configurable estimated generation cost.  
> Initial execution is synchronous in the request.  
> P3 supports bounded worker recovery from checkpoints.  
> Approval is persisted only after Critic + citation gate.  


**Note tại dòng 82 (S0049)**

> Short-term (10 msgs)  


**Note tại dòng 85 (S0051)**

> Long-term facts  


**Note tại dòng 88 (S0053)**

> Knowledge graph  


**Note tại dòng 91 (S0055)**

> Auto fact extraction  


**Note tại dòng 94 (S0057)**

> Graph enrichment  


**Note tại dòng 130 (S0089)**

> ✅ Used by ChatPipeline  


**Note tại dòng 132 (S0091)**

> ✅ Used (post-stream)  


**Note tại dòng 134 (S0093)**

> ✅ Used (post-stream)  


**Note tại dòng 136 (S0095)**

> Used for input PII redaction  


**Note tại dòng 138 (S0097)**

> Used after full RAG response  


**Note tại dòng 140 (S0099)**

> Used for numerical claims  


**Note tại dòng 142 (S0101)**

> Used after full RAG response  


**Legend tại dòng 301 (S0233)**

> **System Components**  
> |= Layer |= Technology |  
> | Frontend | React, TypeScript, Vite |  
> | API | FastAPI (Python 3.11+) |  
> | Database | PostgreSQL + PGVector |  
> | Cache | Bounded Redis cache |  
> | Queue | Celery + durable Redis broker |  
> | LLM | CloudCode, Google, Groq, Cloudflare Workers AI |  
> **ChatPipeline (conversation-aware SSE pipeline)**  
> ① Dedup Cache (Redis)  
> ② Intent Detection (GREETING/CHITCHAT fast path)  
> ③ Input Guardrails (5 rails)  
> ④ Function Calling (metadata queries)  
> ⑤ Image Generation  
> ⑥ Memory Recall (3 parallel + cache)  
> ⑦ RAG Stream + Mid-stream QA  
> ⑧ Post Quality (Hallucination + Grounding)  
> ⑨ Background (Memori + Dedup save)  


### 02_identity_workspace_admin_full_flow.puml
Nguồn: `docs/uml/02_identity_workspace_admin_full_flow.puml`. Đọc chương **22.2**. Auth, phiên đăng nhập, workspace và admin; tên trang cũ được giải thích ở chương 23.
Kiểm kê: 102 activity; 18 nhánh/điều kiện; 13 note; 1 legend; 0 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 23 (S0009): `if (Authentication action?) then (Password / OTP)`.
- Dòng 39 (S0016): `if (OTP required?) then (yes)`.
- Dòng 52 (S0025): `if (OTP invalid or exhausted?) then (yes)`.
- Dòng 71 (S0040): `if (Password reset/change?) then (yes)`.
- Dòng 75 (S0043): `elseif (Google login)`.
- Dòng 81 (S0048): `if (Google OAuth client ID/secret configured?) then (no)`.
- Dòng 113 (S0072): `if (Missing browser verifier?) then (yes)`.
- Dòng 118 (S0077): `if (Exchange failed?) then (yes)`.
- Dòng 135 (S0089): `if (Access token expired?) then (yes)`.
- Dòng 139 (S0092): `if (Refresh revoked/expired?) then (yes)`.
- Dòng 148 (S0100): `if (Create/update/delete/leave/member action?) then (yes)`.
- Dòng 153 (S0105): `if (Forbidden or last-owner invariant fails?) then (yes)`.
- Dòng 199 (S0135): `if (Change password?) then (yes)`.
- Dòng 212 (S0140): `if (Set password via email?) then (yes)`.
- Dòng 243 (S0158): `if (User action?) then (yes)`.
- Dòng 248 (S0162): `if (Would remove final active admin?) then (yes)`.
- Dòng 253 (S0167): `elseif (Avatar action)`.
- Dòng 257 (S0170): `elseif (Workspace administration)`.

**Note tại dòng 17 (S0008)**

> Native text selection/cursor editing in identity forms.  
> Registration/login have an in-flight submission guard.  
> New password fields mirror server 8..64 character bounds.  


**Note tại dòng 29 (S0014)**

> Login/register 10, refresh 30, OTP request 3,  
> OTP verify 20, forgot/change password 5 per minute.  
> Ignore raw XFF; Docker defaults forwarded-IP trust to empty.  
> Real reverse proxies require an explicit trusted IP allowlist.  
> Redis unavailable -> 503, never bypass the guard.  
> Over limit -> 429 with preserved Retry-After header.  
> OAuth routes retain their own flow below.  


**Note tại dòng 48 (S0024)**

> SMTP acceptance is not inbox delivery.  
> Logs exclude recipient, credentials and OTP.  


**Note tại dòng 59 (S0032)**

> A generic verified marker cannot authorize reset.  
> Concurrent verify/consume cannot succeed twice.  
> Pending SMTP delivery does not authorize verification.  


**Note tại dòng 88 (S0055)**

> Google OAuth state is stored in Redis with a 10-minute TTL.  
> The callback atomically validates and consumes it once, so  
> restart, multiple API replicas and replay do not depend on RAM.  


**Note tại dòng 102 (S0065)**

> Preserve the adding user's direct grant.  
> No email-only claim or transitive account access.  
> Legacy missing subjects require reconnection.  


**Note tại dòng 125 (S0084)**

> Failed Google returns on /login do not auto-redirect  
> an existing session; explicit retry remains available.  
> Request logs never store OAuth query values.  


**Note tại dòng 157 (S0109)**

> Member email lookup canonicalizes whitespace/case.  
> Unique membership insert arbitrates concurrent adds:  
> one succeeds; duplicate returns 409, not DB/500.  
> Updating a missing member returns typed 404.  
> Admin transfer and normal mutations share the row lock.  
> Concurrent transfers retain one owner; a stale owner  
> cannot mutate settings after transfer commits.  


**Note tại dòng 188 (S0130)**

> Notification receipt is distinct from a user action.  
> Deleted records and earlier logins cannot be reconstructed.  
> This is not an immutable full audit log.  


**Note tại dòng 203 (S0138)**

> The auth service validates OTP and revokes prior refresh  
> sessions. Settings clears the browser session and redirects  
> to login. Access JWTs backed by revoked sessions are  
> rejected immediately. Legacy JWTs without sid return 401;  
> valid refresh tokens can obtain a new token pair.  
> A settings form never changes OCR or model defaults.  


**Note tại dòng 215 (S0143)**

> Google-created accounts default to this mode because  
> their random local password is not known to the user.  
> Redis must accept the OTP before email is sent;  
> Redis outage returns 503. Successful reset revokes  
> every existing session and requires a new sign-in.  


**Note tại dòng 228 (S0150)**

> Session-storage warning also emits an in-page event, so  
> a login page mounted before the network failure still shows it.  


**Note tại dòng 232 (S0151)**

> /account and /help bookmarks redirect to /settings.  
> The standalone Account and Help pages were removed.  


**Legend tại dòng 279 (S0184)**

> |= Surface |= Source of truth |  
> | Authentication | api/v1/auth.py + services/auth/auth_service.py |  
> | Workspace ACL | api/v1/workspaces.py + WorkspaceUser rows |  
> | Admin operations | api/v1/admin.py + admin_workspace_service.py |  
> | Profile/settings UI | routes/Settings.tsx |  
> | Admin UI | routes/Users.tsx |  
> | Session state | PostgreSQL refresh tokens + Redis OTP state |  
> Protected identity, workspace and admin endpoints shown here  
> resolve the authenticated principal and required role. Cross-flow  
> ACL exceptions are documented in their owning flow diagrams.  


### 03_ai_model_management_full_flow.puml
Nguồn: `docs/uml/03_ai_model_management_full_flow.puml`. Đọc chương **22.3**. Catalog và Auto là chính sách định tuyến, không phải bảng xếp hạng chất lượng model.
Kiểm kê: 156 activity; 13 nhánh/điều kiện; 11 note; 1 legend; 4 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 143 (S0065): `if (Manage API keys?) then (Save many)`.
- Dòng 160 (S0082): `elseif (Test key)`.
- Dòng 163 (S0085): `elseif (Delete key)`.
- Dòng 170 (S0091): `if (Connect CloudCode account?) then (OAuth)`.
- Dòng 202 (S0118): `elseif (Account action)`.
- Dòng 210 (S0125): `if (Account previously marked forbidden and has usable quota?) then (yes)`.
- Dòng 212 (S0127): `if (Probe succeeds?) then (yes)`.
- Dòng 228 (S0142): `if (Explicit text model?) then (yes)`.
- Dòng 267 (S0167): `if (Video image generation?) then (yes)`.
- Dòng 285 (S0183): `if (Success?) then (yes)`.
- Dòng 306 (S0198): `if (Auto or Study quota fallback has another compatible route?) then (yes)`.
- Dòng 331 (S0216): `if (CloudCode quota refresh fails?) then (yes)`.
- Dòng 335 (S0220): `if (Account quota dialog is open?) then (yes)`.

**Note tại dòng 52 (S0039)**

> Cloudflare uses native OpenAI-compatible completion/SSE.  
> Rotate tokens on HTTP 401/403/402/429 before output only.  
> Never replay an interrupted stream after output.  
> Exhausted keys fail into provider fallback; auth errors stay distinct from quota.  
> Klein sends one validated binary reference (resized below 512x512).  
> Manual FLUX is pinned; Schnell is square-only, Klein supports aspect ratios.  
> Cloudflare credentials appear in both text and image filters.  


**Note tại dòng 74 (S0049)**

> Model quality/ranking fields are absent from API and UI.  
> Internal benchmarks do not publish catalog scores.  
> Router priority is a routing hint, not a quality grade.  


**Note tại dòng 79 (S0050)**

> /cloudcode/accounts exposes raw upstream quota IDs.  
> /models builds rows from observed upstream quota,  
> including aliases whose exact upstream was reported  
> (gemini-pro-agent, gemini-3.1-flash-lite,  
> Gemini 3.6 Flash variants,  
> Gemini 3.7/3.8 Flash tiered). Tiered quota does not  
> imply separate low/medium/high variants. Some aliases share one quota;  
> Claude 5.5 and GPT-to-Gemini substitutions are removed.  
> Retired Flash Agent / Gemini 3.5 Flash Low routes  
> and aliases are omitted even if old quota data contains them.  
> Aliases sharing quota are not independent capacity.  
> Chat filters by text/thinking  
> or image mode. Transformations selects a text/thinking model  
> for script/artifact generation, not the video image model.  


**Note tại dòng 99 (S0053)**

> CloudCode access: direct owner_id or matching verified Google ID.  
> Email never expands access to other accounts. Admin sees all.  
> Adding user can unlink only their grant.  
> Google owner can revoke sharing or disconnect the credential.  
> Defaults are private to each user; missing subjects need reconnect.  
> API and worker scopes recheck grants before each account selection.  


**Note tại dòng 110 (S0057)**

> Ready after a real call; Not configured; Limited;  
> Unavailable; Not verified.  


**Note tại dòng 121 (S0064)**

> OpenRouter Free requires personal key verification (/key)  
> plus /models listing openrouter/free at zero text prices.  
> Hugging Face SDXL is no longer an image provider.  
> Stability shows key_verified after authentication.  
> Stability shows no_quota when the checked balance is empty.  
> Stability publishes its configured engine ID directly; old aliases remain accepted.  
> Manual image selection stays on the selected upstream route.  
> CloudCode shows model quota, Groq shows requests/day percentage  
> only with rate-limit headers, Cloudflare shows shared free  
> Neurons percentage only with account Analytics access.  
> Stability shows credits, not a made-up percentage.  
> Unmeasured eligible free-tier routes show "Free tier available",  
> not a remaining percentage. Gemini 3.1 Pro Preview is not free via API.  
> Other routes show "Account limits apply"; no_quota and  
> Groq 0% show "Quota exhausted". Cloudflare 0% shows  
> "Free allowance exhausted" because paid calls may continue.  
> Key validity remains true when authentication succeeds but funds are empty.  
> Catalog source identifies account/provider reports or configured image adapters.  
> Together AI is removed from configuration, catalog and image fallback.  


**Note tại dòng 188 (S0109)**

> Revocation/disconnect during relink fences stale writes.  
> Old refresh tokens cannot reclaim revoked grants;  
> fresh Google sharing consent is required.  


**Note tại dòng 234 (S0148)**

> General/writing and mixed code/document are eligible.  
> A rule-assigned task needs higher confidence.  
> Preserve capable difficulty on a semantic correction.  


**Note tại dòng 257 (S0166)**

> CloudCode models from the newer upstream catalog  
> are selectable only when a visible account reports quota.  
> Missing quota fractions never imply 100% availability.  
> Groq Vision defaults to qwen/qwen3.8-27b;  
> qwen/qwen3.6-27b is retired for this account tier.  
> Reported Gemini 3.7-3.8 routes do not prove live access or response quality.  
> New direct IDs resolve to CloudCode in AIProviderManager.  
> HTTP 5xx does not persist a zero quota.  


**Note tại dòng 293 (S0190)**

> A stale/default project can produce this same error.  
> Refresh resolves project and probes once before restoring.  
> Deleting an account does not repair its project or entitlement.  


**Note tại dòng 325 (S0215)**

> BYOK model badges combine the provider's model listing  
> with recent generation outcomes until their bounded TTL ends.  
> Refresh does not generate a test response from every model;  
> listing or valid credentials alone do not prove callable access.  


**Legend tại dòng 348 (S0229)**

> |= Concern |= Current owner |  
> | Catalog | api/v1/models.py |  
> | User keys | api/v1/apikeys.py + user_api_key_store.py |  
> | Cloud accounts/OAuth | api/v1/cloudcode.py + cloudcode_provider_service.py |  
> | Auto routing/rotation | AIProviderManager + APIKeyManager |  
> | UI | routes/AIConfig.tsx |  
> Environment keys are bootstrap inputs only. User-managed keys  
> are encrypted at rest and never returned to the browser.  


### 04_knowledge_ingestion_full_flow.puml
Nguồn: `docs/uml/04_knowledge_ingestion_full_flow.puml`. Đọc chương **22.4–22.6**. Nhận tệp, parse, index và enrich có trạng thái riêng; upload chưa có nghĩa đã truy hồi được.
Kiểm kê: 170 activity; 35 nhánh/điều kiện; 14 note; 0 legend; 6 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 33 (S0017): `if (Source type?) then (Local files)`.
- Dòng 37 (S0021): `elseif (URL / YouTube)`.
- Dòng 56 (S0034): `if (URL source?) then (yes)`.
- Dòng 61 (S0039): `elseif (Presigned upload?) then (yes)`.
- Dòng 71 (S0049): `if (Valid?) then (Yes)`.
- Dòng 77 (S0055): `if (Duplicate?) then (Yes)`.
- Dòng 87 (S0065): `if (Broker dispatch failed?) then (Yes)`.
- Dòng 113 (S0084): `if (CANCELED / DELETED?) then (Yes)`.
- Dòng 119 (S0090): `if (Pending URL extraction?) then (Yes)`.
- Dòng 128 (S0098): `if (Extension ∈ {.txt, .md, .csv, .html}) then (Route 0)`.
- Dòng 138 (S0104): `if (Extension is uploaded audio) then (Route 0b)`.
- Dòng 141 (S0107): `if (Groq STT available?) then (Yes)`.
- Dòng 151 (S0116): `if (parser_used == null\nAND should_use_paddleocr()\n== True) then (Route 1)`.
- Dòng 152 (S0117): `if (Standalone image?) then (Yes)`.
- Dòng 155 (S0120): `if (SCANNED_PDF_OCR_MODE == structure?) then (yes)`.
- Dòng 177 (S0130): `if (parser_used == null) then (Route 2)`.
- Dòng 182 (S0134): `if (Embedded images?) then (Yes)`.
- Dòng 183 (S0135): `if (PaddleOCR available?) then (Yes)`.
- Dòng 193 (S0144): `if (DOCX with images?) then (Yes)`.
- Dòng 229 (S0160): `if (Quality OK?) then (Pass ✅)`.
- Dòng 246 (S0175): `if (ENABLE_RAGANYTHING_PARSING?) then (Yes)`.
- Dòng 252 (S0181): `if (enrichment_job?) then (Yes)`.
- Dòng 265 (S0192): `if (This version already has chunks?) then (Yes)`.
- Dòng 282 (S0206): `if (No chunks produced?) then (Yes)`.
- Dòng 288 (S0212): `if (embedding count != chunk count?) then (Yes)`.
- Dòng 323 (S0230): `if (Graph marker/capability already ready?) then (Yes)`.
- Dòng 325 (S0232): `elseif (STRICT_NEO4J?) then (Yes)`.
- Dòng 367 (S0254): `if (Enrichment OK?) then (Yes)`.
- Dòng 384 (S0270): `if (STRICT_NEO4J?) then (Yes)`.
- Dòng 404 (S0281): `if (READY_BASIC + enrichment warning?) then (Yes)`.
- Dòng 409 (S0285): `if (Active ENRICHMENT job?) then (Yes)`.
- Dòng 432 (S0301): `if (User opens a document?) then (yes)`.
- Dòng 438 (S0306): `elseif (Archive / restore?) then (yes)`.
- Dòng 441 (S0309): `elseif (Reindex?) then (yes)`.
- Dòng 445 (S0312): `elseif (Permanent delete?) then (yes)`.

**Note tại dòng 24 (S0013)**

> Legacy /api/v1/process router is removed.  
> All document processing uses the ACL-scoped,  
> job-backed Celery pipeline shown below.  


**Note tại dòng 46 (S0030)**

> Category reads require current workspace membership.  
> All mutations require owner/editor; category and document  
> must share a workspace. No global-admin bypass here.  
> Summary inputs and document counts are workspace-scoped.  


**Note tại dòng 103 (S0080)**

> Uploaded video extensions are rejected with HTTP 415  
> before DocumentVersion/Job creation. Existing video  
> sources remain viewable but cannot be reindexed.  
> YouTube is a transcript-only URL source.  


**Note tại dòng 131 (S0101)**

> Không cần OCR/AI.  
> Đọc trực tiếp nội dung text.  


**Note tại dòng 162 (S0127)**

> Kích hoạt cho:  
> ✅ .jpg .png .webp .tiff .bmp  
> ✅ config.parser == "paddleocr"  
> ✅ PDF + USE_PADDLEOCR_FOR_PDF=true  
> Wrapper PaddleOCREngine thử Tesseract trước,  
> PP-OCRv5 mobile là fallback ảnh.  
> Scanned PDF mặc định cùng OCR từng trang;  
> mode=structure mới dùng PPStructureV3.  
> Mọi đường vẫn phải qua quality gate.  


**Note tại dòng 199 (S0149)**

> Hỗ trợ: .pdf .docx .xlsx .pptx  
> Docling → DoclingDocument  
> → Markdown + structured layout  
> Runtime note:  
> .xlsx requires InputFormat.XLSX  
> in DocumentEngine.allowed_formats.  
> Sub-OCR qua wrapper PaddleOCREngine:  
> Tesseract Best trước, PP-OCRv5 fallback.  
> Surya legacy còn source nhưng không là default.  


**Note tại dòng 220 (S0158)**

> Source correction 01/11: transcript timestamp components must be valid  
> and starts nondecreasing; invalid input raises before publication.  
> Equal starts are allowed; final end can remain unknown.  
> No automatic sorting or invented timestamp repair.  
> Immutable worker-image deployment remains a separate gate.  


**Note tại dòng 309 (S0228)**

> Stable asset UUID = UUID5(version + asset key).  
> Native CLIP vectors are L2-normalized and padded;  
> they never share the text ChunkEmbedding table.  
> A visual/table failure marks only that capability  
> degraded/failed; valid text publication continues.  
> Temporal currently means timestamped ASR text.  


**Note tại dòng 317 (S0229)**

> Reindex creates a new DocumentVersion and never deletes  
> chunks from a previously published version. Retrieval  
> selects the newest version that has chunks, so old  
> citations stay valid while publication is in progress.  


**Note tại dòng 334 (S0240)**

> Conditional UPDATE excludes READY_ENRICHED,  
> CANCELED and DELETED. If ENRICHMENT commits first,  
> INDEX cannot overwrite its terminal state.  
> OCR/INDEX terminal failures also notify the author.  
> Intermediate RETRYING states do not notify.  
> Notifications use deterministic IDs and generic public text.  


**Note tại dòng 343 (S0242)**

> Người dùng có thể  
> Chat/Search ngay!  
> (Vector + PostgreSQL FTS)  


**Note tại dòng 359 (S0252)**

> Equal extracted text in two documents must retain  
> both source identities. Do not modify source text  
> or mark a rejected duplicate as Enriched.  
> Missing/foreign chunk provenance fails closed.  
> Deleting one source must not remove the other.  


**Note tại dòng 391 (S0277)**

> Bo sung Graph RAG  
> **Text vector + PostgreSQL FTS + native visual/table + Graph**  
> Non-strict fail: doc van search duoc,  
> Job hien loi thay vi silent failure  
> Strict fail: doc FAILED de bao loi Neo4j  


**Note tại dòng 421 (S0295)**

> Khong OCR, khong chunk lai,  
> khong tao document version moi.  


### 05_retrieval_rag_full_flow.puml
Nguồn: `docs/uml/05_retrieval_rag_full_flow.puml`. Đọc chương **22.7–22.9**. Plan, truy hồi dùng chung, fallback, pattern, generation và finalization.
Kiểm kê: 62 activity; 17 nhánh/điều kiện; 8 note; 1 legend; 10 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 13 (S0004): `if (Public entry point?) then (GET /search/index)`.
- Dòng 23 (S0009): `if (Cache hit?) then (yes)`.
- Dòng 31 (S0017): `elseif (GET /search/timeline)`.
- Dòng 36 (S0022): `elseif (POST /search/details)`.
- Dòng 57 (S0036): `if (No usable pattern or low confidence?) then (yes)`.
- Dòng 105 (S0065): `if (Empty or top score < 0.30?) then (yes)`.
- Dòng 110 (S0069): `if (Still weak?) then (yes)`.
- Dòng 128 (S0077): `switch (Selected primary/verification pattern?)`.
- Dòng 129 (S0078): `case (adaptive_rag)`.
- Dòng 131 (S0080): `case (corrective_rag)`.
- Dòng 133 (S0082): `case (self_rag)`.
- Dòng 135 (S0084): `case (corag)`.
- Dòng 137 (S0086): `case (semantic_highlight)`.
- Dòng 139 (S0088): `case (speculative_rag)`.
- Dòng 141 (S0090): `case (code_rag)`.
- Dòng 143 (S0092): `case (coral)`.
- Dòng 145 (S0094): `case (reveal)`.

**Note tại dòng 15 (S0006)**

> /search/index verifies WorkspaceUser before cache lookup.  
> /search/timeline resolves the chunk workspace then verifies it.  
> /search/details joins Chunk -> Document -> WorkspaceUser, so a  
> known foreign chunk UUID cannot disclose another workspace.  


**Note tại dòng 49 (S0033)**

> Detect complexity, domain, intent,  
> accuracy/speed/cost/multimodal needs.  
> History only enables CoRAL for an  
> explicit follow-up/reference.  


**Note tại dòng 61 (S0040)**

> Legacy Semantic Highlight probes local NLTK resources only;  
> missing resources use the sentence-splitting fallback.  
> No nltk.download is permitted during query initialization.  
> The separate legacy stream resolves registry key "hybrid".  


**Note tại dòng 96 (S0062)**

> Every native asset points to a real parent Chunk.  
> Evidence keeps artifact_id, modality, page/bbox,  
> sheet/cell and object key. Temporal evidence is  
> timestamped ASR text, not native waveform/video.  


**Note tại dòng 118 (S0076)**

> Pattern contract:  
> EvidenceBundle -> PatternResult  
> Forbidden inside a pattern:  
> - independent retrieval  
> - user-facing generation  
> - hidden LLM call  


**Note tại dòng 151 (S0098)**

> metadata includes patterns, strategy,  
> router confidence, latency,  
> retrieval_count and internal_llm_calls=0.  


**Note tại dòng 162 (S0103)**

> Synthetic/missing Graph chunk IDs are unnumbered  
> context only. They never enter the citation FK contract.  


**Note tại dòng 176 (S0111)**

> Exactly one user-facing generation.  
> SSE metadata and Citation.position use  
> the same dense backend display order.  
> Standard RAG uses retrieved asset text/locator.  
> The Agent route may additionally hydrate selected  
> image pixels for a vision-capable draft.  


**Legend tại dòng 203 (S0127)**

> |= Contract |= Production rule |  
> | Normal retrieval | One shared retrieval result |  
> | Fallback retrieval | Only when evidence is empty/weak |  
> | Pattern LLM calls | 0 |  
> | Final generation | Exactly 1 |  
> | Pattern timeout | 30s hard ceiling; preserve unmodified evidence |  
> | Graph deadline | 45s; continue warmup in background, never cancel shared storage finalization |  
> | Retrieval timeout | 60s shared by primary retrieval and every fallback attempt |  
> | Graph isolation | One LightRAG/Neo4j namespace per workspace |  
> | Graph citations | Structured evidence must map to real PostgreSQL chunk UUIDs |  
> | Lexical retrieval | PostgreSQL simple-dictionary FTS + GIN; Python BM25 is degraded/test fallback only |  
> | Native visual/table | Separate asset embeddings; parent chunk remains citation anchor |  
> | Native dedup | artifact_id first, then chunk_id; distinct figures remain distinct |  
> | Backend numbering | Dense 1..N shared by prompt, SSE metadata and Citation.position |  
> | Frontend numbering | Dense 1..M for cited sources by first appearance; identity preserved |  
> | Rollback | RAG_ORCHESTRATION_MODE=legacy |  
> | Progressive Search | Vector index -> timeline -> selected details |  
> ----  
> **Nine supported patterns**  
> adaptive_rag, corrective_rag, self_rag,  
> corag, semantic_highlight, speculative_rag,  
> code_rag, coral, reveal  
> ----  
> Current source:  
> api/v1/search.py  
> services/core/retriever_service.py  
> services/search/hybrid_retriever_service.py  
> services/rag_patterns/*  
> services/conversation/chat_pipeline.py  
> services/agentic/adapters/retrieval_tools.py  


### 06_chat_full_flow.puml
Nguồn: `docs/uml/06_chat_full_flow.puml`. Đọc chương **19; 22.10; 23**. Sơ đồ nhiều nhánh; không đọc mọi activity như một chuỗi bắt buộc cho mỗi câu hỏi.
Kiểm kê: 500 activity; 89 nhánh/điều kiện; 69 note; 1 legend; 12 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 71 (S0009): `if (Trợ lý Sổ tay?) then (có)`.
- Dòng 87 (S0016): `if (Chỉ quản lý luồng hoặc duyệt đề xuất?) then (có)`.
- Dòng 103 (S0027): `if (Sai quyền, thread bận hoặc CAS/idempotency xung đột?) then (có)`.
- Dòng 107 (S0031): `if (Cùng request đã lưu?) then (có)`.
- Dòng 121 (S0041): `if (Có nguồn chọn?) then (có)`.
- Dòng 126 (S0046): `if (Có ảnh raster upload tường minh?) then (có)`.
- Dòng 207 (S0080): `if (API web tùy chọn từ tích hợp riêng, không có nút trong Chat?) then (có)`.
- Dòng 209 (S0082): `if (Provider khả dụng và người dùng duyệt query công khai?) then (có)`.
- Dòng 279 (S0101): `if (currentConversationId?) then (no)`.
- Dòng 287 (S0105): `if (Đang edit message?) then (yes — regenerate)`.
- Dòng 321 (S0119): `if (Rate limited?) then (yes)`.
- Dòng 326 (S0124): `if (Another Send or Edit owns the lock?) then (yes)`.
- Dòng 354 (S0134): `if (ERROR, FAILED, cancelled or disconnect before successful DONE?) then (yes)`.
- Dòng 391 (S0159): `if (EXCEEDED?) then (yes)`.
- Dòng 398 (S0165): `if (Another Send or Edit owns the lock?) then (yes)`.
- Dòng 419 (S0174): `if (conversation_id?) then (yes)`.
- Dòng 429 (S0182): `if (Not found?) then (yes)`.
- Dòng 433 (S0186): `if (workspace_id mismatch?) then (yes)`.
- Dòng 455 (S0196): `if (Request already in-flight?) then (yes)`.
- Dòng 479 (S0210): `if (Study artifact command?) then (yes)`.
- Dòng 485 (S0214): `if (Cache HIT?) then (yes)`.
- Dòng 511 (S0231): `if (BLOCKED?) then (yes)`.
- Dòng 521 (S0240): `if (Checker throws and fail_open=false?) then (yes)`.
- Dòng 531 (S0249): `if (Has PII?) then (yes)`.
- Dòng 534 (S0252): `if (PII checker throws and fail_open=false?) then (yes)`.
- Dòng 540 (S0257): `if (Addressed Agent or enabled group?) then (yes)`.
- Dòng 564 (S0269): `if (Cờ tạo ảnh tường minh và actual recipient có grant?) then (có)`.
- Dòng 573 (S0274): `elseif (Ảnh request và actor có grant phân tích ảnh?) then (có)`.
- Dòng 612 (S0292): `while (Recipient chooses next typed action?) is (tool / skill / task / message)`.
- Dòng 615 (S0294): `if (read_skill?) then (yes)`.
- Dòng 617 (S0296): `elseif (create_tasks / wait_for_tasks - team lead?) then (yes)`.
- Dòng 639 (S0304): `elseif (assign_tasks - legacy parser only?) then (yes)`.
- Dòng 650 (S0311): `elseif (send_message - group member/lead?) then (yes)`.
- Dòng 657 (S0316): `elseif (call_agent - legacy compatibility?) then (yes)`.
- Dòng 805 (S0377): `if (route == multi_agent AND not Study/image-generation request ?) then (yes)`.
- Dòng 814 (S0381): `if (variant == P3?) then (yes)`.
- Dòng 827 (S0389): `if (Stored visual Evidence selected?) then (yes)`.
- Dòng 831 (S0392): `if (Hybrid request has attached image?) then (yes)`.
- Dòng 838 (S0398): `if ([variant == P2 OR P3] AND personalized decision?) then (yes)`.
- Dòng 857 (S0409): `if (variant == P1 OR P2 OR P3?) then (yes)`.
- Dòng 863 (S0413): `while (decision == retrieve_more OR revise?) is (bounded)`.
- Dòng 865 (S0415): `if (retrieve_more?) then (yes)`.
- Dòng 875 (S0425): `if (final answer passed the applicable P0/P1/P2/P3 gate?) then (yes)`.
- Dòng 876 (S0426): `if (learning decision exists?) then (yes)`.
- Dòng 879 (S0428): `if (action requires approval?) then (yes)`.
- Dòng 894 (S0440): `if (edit/reprocess request?) then (yes)`.
- Dòng 948 (S0461): `if (has_image AND image_data?) then (yes)`.
- Dòng 954 (S0464): `if (wants image generation AND NOT image_generation_mode?) then (yes)`.
- Dòng 961 (S0469): `if (document context needed?) then (yes)`.
- Dòng 973 (S0475): `if (image_generation_mode AND empty prompt?) then (yes)`.
- Dòng 980 (S0480): `if (image_generation_mode?) then (yes)`.
- Dòng 1015 (S0499): `if (Explicit tool command matched?) then (yes)`.
- Dòng 1026 (S0505): `if (intent == GREETING OR [intent == CHITCHAT AND direct_response exists]?) then (yes)`.
- Dòng 1042 (S0516): `elseif (intent == CONVERSATIONAL?) then (yes)`.
- Dòng 1051 (S0522): `while (Streaming?) is (chunk)`.
- Dòng 1123 (S0539): `if (used_function_calling?) then (yes)`.
- Dòng 1124 (S0540): `if (create_study_artifact?) then (yes)`.
- Dòng 1127 (S0543): `if (Edit/reprocess?) then (yes)`.
- Dòng 1142 (S0555): `elseif (short_circuit metadata tool?) then (yes)`.
- Dòng 1173 (S0581): `if (intent == IMAGE_GENERATION / IMAGE_GENERATION_RAG AND **not image_generation_mode**?) then (yes)`.
- Dòng 1178 (S0585): `elseif (intent == IMAGE_GENERATION / IMAGE_GENERATION_RAG AND **image_generation_mode**?) then (yes)`.
- Dòng 1180 (S0586): `if (intent == IMAGE_GENERATION_RAG?) then (yes)`.
- Dòng 1196 (S0595): `if (Success?) then (yes)`.
- Dòng 1233 (S0620): `if (Cache HIT?) then (yes)`.
- Dòng 1279 (S0649): `if (No patterns OR confidence < 0.6?) then (yes)`.
- Dòng 1302 (S0660): `if (CORAL selected OR natural/explicit topic follow-up?) then (yes)`.
- Dòng 1345 (S0675): `if (Needs fallback?) then (yes)`.
- Dòng 1348 (S0677): `if (Still empty/low?) then (yes)`.
- Dòng 1351 (S0679): `if (Still empty/low?) then (yes)`.
- Dòng 1376 (S0692): `if (Pattern timeout/failure?) then (yes)`.
- Dòng 1398 (S0706): `if (tool context or native-table preserved order?) then (yes)`.
- Dòng 1405 (S0709): `elseif (reranker available and raw_citations > 3?) then (yes)`.
- Dòng 1450 (S0733): `if (raw retrieval has final answer?) then (yes)`.
- Dòng 1465 (S0739): `while (Streaming?) is (chunk)`.
- Dòng 1476 (S0744): `if (Secret/PII detected?) then (yes)`.
- Dòng 1485 (S0751): `if (answer + context exist?) then (yes)`.
- Dòng 1513 (S0766): `if (faithfulness < 0.5 AND retry_count < 2?) then (yes)`.
- Dòng 1521 (S0771): `if (Corrective better?) then (yes)`.
- Dòng 1528 (S0776): `elseif (faithfulness < 0.5 AND no corrective?) then (yes)`.
- Dòng 1531 (S0779): `elseif (faithfulness < 0.7?) then`.
- Dòng 1546 (S0789): `if (Not approved?) then (yes)`.
- Dòng 1556 (S0796): `if (status == "fail"?) then (yes)`.
- Dòng 1650 (S0846): `if (Ordinary Chat user turn has a durable memory signal?) then (yes)`.
- Dòng 1674 (S0859): `if (Budget exceeded?) then (yes)`.
- Dòng 1696 (S0868): `if (Fixed-DAG non-edit P3, not group/independent/actor, and resume attempts remain?) then (yes)`.
- Dòng 1702 (S0872): `if (Lease claim lost?) then (yes)`.
- Dòng 1710 (S0878): `if (Recovery retries exhausted?) then (yes)`.
- Dòng 1732 (S0890): `if (Publish fails?) then (yes)`.
- Dòng 1734 (S0892): `if (Maximum attempts reached?) then (yes)`.

**Note tại dòng 23 (S0004)**

> beginChatTurn admits once before optimistic writes; one nonce/transport.  
> executeChatTurn owns Send/Edit; every callback checks session/ownership.  
> Stop awaits server ACK. Per-request buffers cannot mix room output.  
> useChatRunControl reads snapshots + bounded GET event cursor pages.  
> Reconnect never submits POST, resumes a model or replays a tool.  
> Backend remains3.40; main-Chat Edit/fault/live acceptance is separate.  


**Note tại dòng 32 (S0006)**

> Explicit format request packages the safe reply, not model code.  
> 23/11 JSON document-json:v1 preserves Markdown + typed blocks,  
> not a guessed dataset schema; same source-ID/ACL/publication fences.  
> Agent tool requires create_document_file:v1; old grants unchanged.  
> All four surfaces export saved replies by server-owned source IDs.  
> Receipts stay with one spoken response; publication/Edit owns commit.  
> Download rechecks owner/workspace/branch/page/session/source hashes.  
> Notebook reset purges copies. No arbitrary paths/network/macros/exec.  
> Native files bypass durable media export queues. Group cap stays32k.  
> Partial review retains only complete verified table rows with scaffolding.  
> Chat file draft: at most one same-model/evidence rewrite plus fresh review,  
> within existing budget; accept supported only. No repair on review outage.  
> Generation/review errors never auto-package an error-only document.  
> Office tool stays opt-in in templates; existing16-grant schema unchanged.  
> Files dock replaces image-only header; format combobox, owner no-store  
> list with source/branch validation. Notebook lists only its page files.  
> Failed historical answers expose no download/export; receipts stay intact.  
> Group profile no longer duplicates file management. Creation uses one form.  


**Note tại dòng 53 (S0008)**

> Một lõi thực thi, không phải một singleton giữ mọi history.  
> TurnScope bất biến: authenticated user, workspace, surface,  
> conversation hoặc page key, actor ID nếu là delivery Agent.  
> Surface/skill không cấp quyền. API và domain adapter sở hữu ACL.  
> Chat mặc định không cần tạo AgentDefinition hoặc nhóm giả.  
> answer-quality:v1 dùng chung chuẩn trả lời, không cấp quyền hoặc nhận parity.  
> ToolRegistry giữ trần surface và grant đúng actor; không hợp quyền nhóm.  
> surface-capabilities:v1 là readiness catalog, không phải quyền thực thi.  
> GET /chat/capabilities yêu cầu đăng nhập, no-store, không gọi provider.  
> connected/bounded/separate_workflow/not_connected mô tả adapter hiện tại,  
> không chứng nhận chất lượng hoặc cấp tool. Các ACL/grant vẫn kiểm ở domain.  
> Ma trận mục tiêu4 surface ở plan3.13 chưa phải đầy đủ source hiện hành.  
> Chat text và Agent dùng ContextService: scope/ACL -> recent history,  
> verified summaries -> old public episodes -> rank -> bounded immutable bundle.  
> Không gọi lồng ChatPipeline, không dùng chung mutable history.  
> Nhóm hiện gắn một room/conversation, chưa có group_id xuyên nhiều phòng.  


**Note tại dòng 80 (S0015)**

> page_key = note-{fact ID} hoặc draft-{UUID}.  
> Draft chưa lưu là dữ liệu không tin cậy, không phải page ACL.  
> History riêng theo owner/workspace/page/thread, không tạo Conversation,  
> Message Chat, summary Chat hoặc fact Memori mới.  
> Không tải history/page của Agent hoặc trang khác vào prompt.  


**Note tại dòng 155 (S0068)**

> Không tự thay thế/xóa nội dung hoặc tự bật web/Agent.  
> Có nguồn chọn, Vision và extractive page summary theo scope riêng.  
> Không personal Memori, web/delegation tự động hoặc tự sửa trang.  
> Study cards vẫn dùng executor Study và 16 tác vụ hiện có.  
> Reset dùng DELETE + thread_id/expected_revision, xóa text, evidence,  
> summary/image/proposal/file của luồng, không xóa các luồng khác;  
> receipt cũ không phát lại sau reset. Không tự retry model sau F5.  
> Disconnect/Stop hủy tác vụ đang chờ, kiểm cancel trước commit;  
> nếu commit đã xong thì tải history để hòa giải, không nói đã xóa kết quả.  
> Đây không phải durable Agent wait/reply/resume.  


**Note tại dòng 172 (S0074)**

> select_turn_capability():  
> - Có Agent/nhóm -> independent (delivery thật).  
> - Cần research/internal source constraint -> research (fixed P3).  
> - Ordinary text có approved web pack -> standard RAG dùng pack đó.  
> - Còn lại -> standard, chỉ chạy năng lực cần thiết.  
> Ba mode nguồn cũ không được khôi phục.  
> Các nhánh chuyên biệt bên dưới không phải pipeline sản phẩm riêng.  


**Note tại dòng 185 (S0078)**

> AgentDetail mở lại phòng riêng gần nhất chưa lưu trữ;  
> bỏ qua phòng nhóm. Chưa có thì nút bắt đầu ở giữa.  
> Header Agent có một nút hồ sơ; cấu hình/bộ nhớ/lịch sử  
> là ba icon cùng hàng header panel phải, giữ draft khi đổi view.  
> Dùng chung ChatSidePanel, desktop đẩy cả header và nội dung.  
> Cấu hình liền trang, bỏ bốn tab phụ/subtitle, loading chỉ spinner.  
> Memory có preview theo câu hỏi gần nhất qua API owner-only;  
> cùng selector runtime, không tự cấp grant/gọi model/ghi memory.  
> Preview liên quan khác context_usage ID/revision đã nạp.  
> Tools/Skills/học liệu dùng menu chọn nhiều; không đổi grant.  
> Stop trước root hủy transport của request hiện hành.  
> Root đã biết đợi server ACK; outage giữ retry.  
> Terminal409 kiểm lại root/history, không báo lỗi dừng giả.  


**Note tại dòng 200 (S0079)**

> Menu + chỉ tải readiness khi mở, không tự gọi model/web.  
> Chưa rõ room hoặc catalog lỗi: không bật media.  
> Agent/nhóm đã nối Vision và tạo ảnh theo grant đúng người nhận;  
> vẫn cho gỡ attachment/tắt mode cũ. Không âm thầm đổi thành Chat.  
> Study UI là workflow riêng, không chứng nhận actor gọi đủ Study tools.  


**Note tại dòng 218 (S0089)**

> Search snippets không phải evidence. Không tự gửi history,  
> memory hoặc tài liệu riêng ra Internet. Template không cấp web mặc định.  
> Query thay đổi thì phải xác nhận lại; provider mặc định tắt.  
> Pack bind lượt/question/model/document scope; không Edit/ảnh/source-only.  
> DELETE thu hồi dùng cùng advisory transaction lock với publication.  
> Đóng UI fence late reply, không hứa remote fetch cancellation.  
> Đây chưa phải durable web policy hay full deep-research report.  


**Note tại dòng 232 (S0095)**

> Mobile assistant answers use the available width;  
> user bubbles and desktop keep their existing 85% limit.  
> Reloaded learner decisions preserve the stored confidence,  
> duration and evidence; read-only advice has no approval controls.  


**Note tại dòng 238 (S0096)**

> Một Chat mặc định; không hiện tên hoặc selector mode ở cả bong bóng nhỏ.  
> API từ chối field cũ; metadata lịch sử giữ nguyên.  
> Tạo ảnh vẫn cần image_generation_mode.  


**Note tại dòng 244 (S0097)**

> **Coverage matrix — không bỏ sót case**  
> Endpoint chính:  
> - POST /api/v1/chat/stream  
> - PUT /api/v1/chat/conversations/{id}/messages/{message_id}/edit  
> - /api/v1/chat/direct đã bị loại bỏ  
> Input cases:  
> 1. Text thường  
> 2. Text + ảnh upload  
> 3. Prompt tạo ảnh  
> 4. Prompt tạo ảnh + ảnh upload làm reference  
> 5. Chỉ upload ảnh  
> 6. document_ids=[] / chọn rỗng tài liệu  
> 7. Edit/reprocess message cũ  
> Policy hiện hành:  
> - Giữ ACL, selected documents, safety và attribution.  
> - Chat có thể dùng approved memory theo scope cá nhân.  
> - Web Research/consent chưa triển khai trong bước này.  


**Note tại dòng 269 (S0099)**

> Responsive Chat: below 768px viewport / 840px available width,  
> conversation and auxiliary  
> auxiliary Chat panels are nonmodal, without a dark overlay.  
> Desktop panels push the Chat area; mobile panels fill available width.  
> Only one auxiliary panel is open. Citation source popovers are  
> bounded by the viewport. No change to source policy/ACL.  


**Note tại dòng 281 (S0103)**

> POST /api/v1/chat/workspaces/{ws}/conversations  
> { title: "Cuộc hội thoại mới" }  


**Note tại dòng 289 (S0107)**

> PUT /api/v1/chat/conversations/{id}  
> /messages/{msg_id}/edit  
> { content, model?, document_ids?,  
> agent_id? + agent_revision? (inseparable typed pair),  
> image_generation_mode,  
> **hasImage**, **imageData**, **imageMimeType** }  
> SSE streaming  


**Note tại dòng 303 (S0113)**

> POST /api/v1/chat/stream  
> { question, workspace_id,  
> conversation_id, model?,  
> document_ids?, agent_id? + agent_revision?,  
> image_generation_mode,  
> **hasImage**, **imageData**, **imageMimeType** }  
> SSE streaming  


**Note tại dòng 332 (S0130)**

> The database branch remains unchanged while  
> the replacement response is being generated.  


**Note tại dòng 345 (S0132)**

> Pipeline history is cut off strictly before the target.  
> Rolling summary and memory derived from the stale future  
> branch are skipped. The existing USER row is reused, so  
> no second USER bubble is created. Every ChatPipeline  
> persistence branch uses flush-only for edit/reprocess;  
> no early cache, guardrail or sanitizer path may commit.  


**Note tại dòng 385 (S0158)**

> 3 layers:  
> • 3 concurrent streams / user  
> • 20 req/min / workspace  
> • 30 req/min / IP  


**Note tại dòng 438 (S0191)**

> Never use conversation.created_by for personal memory.  
> Shared-workspace members keep isolated Memory/Memori.  


**Note tại dòng 444 (S0193)**

> Group profile belongs only to a configured group room.  
> Agent selection never forces source_only or restores old modes.  
> Actor/group input images require the recipient's analyze_attached_image grant.  
> Image generation requires explicit mode and recipient generate_image grant.  
> Image model is separate from actor text model. Never fall back to Chat.  
> Private instructions/memory are never public event payloads.  


**Note tại dòng 461 (S0201)**

> stream_response.finally always releases the lock.  
> Duplicate requests never create another USER bubble.  


**Note tại dòng 504 (S0230)**

> **5 Rails:**  
> Jailbreak, Topic restriction,  
> Prompt injection, SQL injection,  
> Content policy  


**Note tại dòng 553 (S0267)**

> Unpublished/failed parents, staged edit responses and  
> deleted/superseded future branches cannot enter history.  
> Blocked messages and obsolete citation markers are excluded.  
> Group peers receive public branch context and attributed completed  
> team contributions, never the leader's private model/tool history.  
> Legacy/stale/future summaries and Edit summaries are not replayed.  
> Saved group coordinator remains the team lead when another member is addressed.  


**Note tại dòng 598 (S0290)**

> Chỉ công bố response/file không có nghĩa user đã xác nhận task hoàn tất.  
> Operational state được dựng lại từ dữ liệu đã commit, không đòi duyệt.  
> Không cộng ký ức riêng các Agent thành ký ức nhóm.  
> Owner sửa/restore bằng CAS, preview private revision snapshot.  
> Explicit merge2..10 mục và undo phải kiểm nguồn/expiry/revision.  
> Xóa merge erases cả originals ẩn/snapshot/vector, deleted không restore.  
> Audit metadata bất biến, snapshot chỉ owner và được purge khi xóa.  
> Không tự hợp nhất ký ức mâu thuẫn; không suy authority từ similarity.  
> Proposal mới gắn source USER ID/hash; Edit/delete nguồn làm recall vô hiệu.  
> Legacy proposal thiếu lineage không được tự động nạp vào context.  


**Note tại dòng 620 (S0299)**

> 24/11 team-task-store:v1: new independent team roots persist tasks  
> and attempts in SQL; legacy JSON/public events remain compatible.  
> Root lock -> task/attempt claim; one active attempt per task.  
> Immutable lease expires at root deadline +30s, never resets32k.  
> Dependency requires committed public result, not completed activity.  
> Public outbox and result receipt commit together.  
> Stop/fail/stale reconciliation closes unfinished tasks and children;  
> interruption is terminal, NOT automatic background actor recovery.  
> Owner-only GET /agent-runs/{run_id}/tasks exposes bounded metadata,  
> not private task prose, histories, tool arguments or lease tokens.  


**Note tại dòng 673 (S0332)**

> Study chỉ nhận lệnh USER hiện tại tường minh và grant actor.  
> Chuẩn bị tối đa4 loại trong16 tác vụ với nguồn READY/model snapshot.  
> Chưa tạo Job hoặc dispatch. Failed peer bỏ preparation của mình.  
> Root finalizer stage Job cùng Message, dispatch sau commit/Edit CAS.  
> Nonce không tạo Job trùng. QUEUED không đồng nghĩa artifact đã sẵn.  


**Note tại dòng 688 (S0337)**

> memory_read/search: approved, unexpired Agent or group scope.  
> memory_propose: exact original USER quote, pending owner review.  
> personal_memori_search: separately granted existing personal  
> Memori semantic recall; direct Chat only, skipped for edits.  
> Never copy personal facts into group memory implicitly.  
> Private Agent memory tools are denied in group runs, even for that actor.  
> Recheck memory revision/content/delete before calls/publication.  
> Raw recall is not replayed into next-turn private history.  
> Context/memory/whiteboard are not factual citations or mastery.  


**Note tại dòng 701 (S0340)**

> FE counts distinct active Agents, not waiting peers.  
> Each completed peer response immediately shows its own  
> model/token/time metrics and shared action toolbar, even  
> while the coordinator continues. Public outbox run+exchange  
> IDs authorize feedback/pins before the final Message exists.  
> Append-only pins apply next turn; consumed pin removal or  
> source/config changes retain execution fencing. Edit waits  
> for atomic branch publication. No visible assignment block.  
> Stop/terminal clears activity; replay does not resubmit work.  


**Note tại dòng 742 (S0363)**

> Catalog claim support không phải xác suất đúng hoặc bằng chứng đầy đủ.  
> Peer/memory/pin/skill không trở thành citation. Không nhận Critic rewrite  
> như bằng chứng mới. Mỗi peer qua gate trước outbox, không đợi lead.  
> Source-only không được lách bằng AI background hoặc web.  
> Tất cả members đọc cùng approved pack, không tự nhân search.  


**Note tại dòng 758 (S0370)**

> User chọn giữ32.000 input, chia qua tin nhắn user mới, không tăng64.000.  
> Preflight MAX_INPUT_TOKENS với peer đã publish: chỉ notice vận hành  
> user-turn-continuation:v1 + public work, qua finalizer/source/Stop gate.  
> Không đưa draft ngắt vào public/private recall, không gọi model thêm.  
> continuation yêu cầu user gửi tiếp, không có nghĩa task đã hoàn thành.  
> Lượt mới nhận public carry một lần trong team_reply, hash-fenced,  
> không dùng private draft hoặc citation cũ làm evidence mới.  
> goal_message_id khôi phục đúng USER goal gốc qua kind=goal receipt,  
> không chỉ gửi từ "tiếp tục" hoặc lấy goal từ nhánh đã xóa.  
> Critic refusal không có provider/model identity là review outage,  
> không báo nhầm model mismatch. Identity thật khác vẫn fail closed.  
> Observed overspend, web/source-only, timeout/lỗi quyền vẫn không fallback.  
> Quiescent root clarification: commit question + actor-wait:v1 checkpoint,  
> close request; explicit reply queues same-actor continuation worker.  
> Keep usage/32k and remaining active-time budget; fixed24h TTL, max3/256KiB.  
> Reply rechecks owner/member/room, revision/nonce/runtime/source/branch.  
> Quiescent granted Study request_approval freezes payload/model/sources;  
> decision approve/reject queues same actor, configured approval TTL.  
> Approved tool runs before next model action; reject fences the root's tool.  
> Main/bubble share server-ACK Stop ownership and terminal-race handling.  
> Unfinished peer/tool, Edit/media/web/Study retain new-turn fallback.  
> Interrupted claimed dynamic runs fail visibly, no tool/side-effect replay;  
> Server Stop atomically cancels root/open children/outbox.  
> After refreshed root lock, recheck authenticated owner, membership  
> and non-deleted owned room; retain authorization locks through ACK.  
> Revocation before locks returns404 without state/outbox mutation.  
> Root cancellation fence guards admission, model/tool, file and  
> public publication; remote provider compute may still finish.  
> F5 discovers the latest root and drains event cursor pages,  
> without resubmitting the prompt. Stop outage keeps explicit retry.  
> never replay them as a fixed P3 DAG. Full live Image generation/Study acceptance,  
> general exports, paired model quality and full web research remain open.  
> See the current implementation plan and integration review.  


**Note tại dòng 800 (S0376)**

> Deterministic policy; no intermediate LLM call.  
> Image generation and Study keep specialized paths.  
> Source selection, safety and budgets remain mandatory.  


**Note tại dòng 852 (S0408)**

> CloudCode must honor each caller maxOutputTokens.  
> Thinking is disabled when its calibrated budget plus  
> answer reserve cannot fit the bounded request.  


**Note tại dòng 911 (S0452)**

> Failure/cancel closes active steps,  
> clears leases and records terminal error codes.  
> Terminal cleanup uses an independent DB session  
> if the request session is busy or cancelling.  
> Controlled refusal emits completed(status=refused).  
> Detailed agent/tool/approval and source mapping  
> are in 07_agent_full_flow.puml.  


**Note tại dòng 924 (S0457)**

> No chain-of-thought is stored or returned.  
> P3 is the product default for Agentic requests.  
> It parallelizes only independent Evidence/Learner branches;  
> Draft -> Critic -> Gate remains ordered.  
> LearningDecisionAgent runs conditionally in P2/P3.  
> D0-D2/P2 scientific evaluation remains open.  
> OCR, ASR, retrieval, reranking, graph search,  
> quiz, flashcard and TTS remain Tool/Service.  


**Note tại dòng 937 (S0460)**

> Intent is universal for all modes.  
> The classifier can detect:  
> has_image, image_generation_mode,  
> wants_image_generation, greeting,  
> conversational, document_query,  
> metadata_tool_query, code/image/other.  
> The mode policy then decides which  
> action is legal.  


**Note tại dòng 965 (S0473)**

> Uploaded chat image is user-provided  
> context. Vision can describe the attached image.  
> Citations are required only when  
> the answer is factual about docs.  


**Note tại dòng 984 (S0482)**

> The image-generation model is not used  
> to read uploaded chat images.  
> It is used only by ImageGenerationService.  


**Note tại dòng 990 (S0484)**

> Cloudflare FLUX routes are image-only:  
> Schnell uses JSON and square output;  
> Klein uses multipart and accepts one real  
> uploaded binary reference (resized below 512x512)  
> after the existing vision/prompt-analysis stage.  
> Explicit FLUX choice never silently switches provider.  
> Other image routes keep their existing behavior.  


**Note tại dòng 1017 (S0501)**

> Guardrails and PII handling already ran.  
> Skip the LLM intent classifier so metadata  
> commands do not inherit provider latency.  


**Note tại dòng 1037 (S0514)**

> Greeting/social chitchat is non-factual.  
> Other factual responses retain source attribution.  


**Note tại dòng 1069 (S0538)**

> Outer timeout: Study batch 65s, document tools 8s.  
> Per-call timeout: Study 15s, document tools 7s.  
> Deterministic intent guards reject definition,  
> example and negated phrases. Explicit Study  
> commands support 1..4 artifacts in mention order.  
> Every executor call verifies user membership,  
> workspace scope and selected document ownership.  
> Tool errors become localized structured answers;  
> partial Study failures preserve successful runs.  
> Metadata timeout/failure never falls through to RAG.  
> Multiple Study outcomes are rendered once by the  
> deterministic batch presenter: one introduction,  
> one item list, one tracking link, plus a concise  
> partial-failure sentence when needed.  
> Type A metadata tools:  
> count_documents, list_documents,  
> search_documents, get_document_info,  
> get_recent_documents, get_document_stats  
> -> answer immediately with localized natural presentation  
> + persisted workspace_database provenance.  
> Database provenance is shown in a dedicated UI popover;  
> it is never fabricated as a numbered Chunk citation.  
> Type B context tools:  
> get_document_chunks,  
> search_document_content  
> -> accent-insensitive title/content search,  
> return context + canonical Chunk citations,  
> then continue generation while reusing this exact evidence  
> (no duplicate Memory/Graph/vector retrieval,  
> pattern planning, query rewrite or reranking).  
> Final answer still runs one bounded LLM generation,  
> output quality checks and citation persistence.  
> Study workflow tool:  
> create_study_artifact supports all 16  
> Transformations actions. It inherits the  
> Chat source selection, model,  
> conversation_id and trace_id. New-message requests  
> commit then dispatch a durable Celery Study run.  
> Edit requests stage the Job in the branch transaction;  
> dispatch occurs only after successful branch commit.  
> Chat thống nhất:  
> internal document tools only.  
> No utility/external/web/calculator/time  
> tools in the chat policy.  


**Note tại dòng 1166 (S0578)**

> function_registry.py remains as a generic  
> schema/call-history wrapper only.  
> Real chat tools live in tools_service_v2.py.  


**Note tại dòng 1189 (S0594)**

> Image Auto considers only source-reported FLUX IDs.  
> Cloudflare text Auto excludes image models.  
> Llama 3.3 70B is removed; Cloudflare text preferences  
> are Qwen default / GLM fast-docs / GPT capable,  
> with reported Llama 3.1 8B as fallback.  


**Note tại dòng 1221 (S0617)**

> History and rolling summary keep continuity.  
> Memory/Memori/graph use authenticated user/workspace scope.  
> Approved personal memory is not a numbered document citation.  
> ContextService chung chọn recent, verified summary và old episodes trước  
> personal Memori/graph adapter; receipt không chứa raw private memory.  
> Recheck context nguồn trước commit; không cache bundle actor dùng chung.  


**Note tại dòng 1237 (S0624)**

> Each branch owns a short-lived DB session.  
> Timeout/client cancellation cancels and drains  
> all owned tasks before the pipeline continues,  
> so checked-out connections are always returned.  


**Note tại dòng 1259 (S0639)**

> Source correction 01/11: the helper caps optional chunks by remaining  
> query/prompt/memory budget. It still estimates tokens by characters.  
> Full prompt packing and empty-allocation application remain open  
> under RAG-13; this is not a complete context-window guarantee.  


**Note tại dòng 1285 (S0655)**

> Required evidence-first planning stage.  
> Patterns: corrective_rag, self_rag,  
> adaptive_rag, corag, semantic_highlight,  
> speculative_rag, code_rag, coral, reveal.  
> Planning performs no retrieval and no LLM call.  
> Legacy behavior remains available through  
> RAG_ORCHESTRATION_MODE=legacy.  


**Note tại dòng 1305 (S0662)**

> Conversation context only resolves references  
> such as "nó", "ý trên", "tài liệu này".  
> Document-backed factual claims still require  
> real document chunks and citations.  


**Note tại dòng 1312 (S0664)**

> Evidence-first does not spend an LLM call  
> rewriting every non-trivial query. STEP_BACK  
> rewrite is delayed until evidence is weak.  


**Note tại dòng 1327 (S0670)**

> Graph + pgvector + PostgreSQL FTS via RRF.  
> Graph aquery_data() uses a workspace-specific  
> LightRAG/Neo4j namespace and a 45s response budget.  
> Evidence is mapped to real PostgreSQL chunk UUIDs.  
> On timeout, Graph finishes cache warmup in background;  
> vector/PostgreSQL FTS evidence still serves the current turn and  
> runtime metadata records graph_degraded=true.  
> Falls back to RetrieverService only  
> if HybridRetriever itself fails.  
> ACL prefilter at query-time  
> (workspace_id + document_ids scoped)  


**Note tại dòng 1353 (S0681)**

> **Prevents hallucination:**  
> refuses to answer rather than  
> fabricate from empty context  


**Note tại dòng 1371 (S0691)**

> Contract: EvidenceBundle -> PatternResult.  
> Patterns cannot retrieve, call an LLM,  
> or produce the user-facing final answer.  


**Note tại dòng 1389 (S0703)**

> Query PostgreSQL Chunk.id and keep only real rows.  
> Synthetic zero UUIDs and missing Graph chunk IDs  
> remain unnumbered context only; they cannot become  
> prompt citations, SSE citations, or Citation FK rows.  


**Note tại dòng 1400 (S0708)**

> Recorded bypass reasons:  
> tool_preserved_order / native_table_preserved_order.  
> Native selection keeps diverse source artifacts.  


**Note tại dòng 1414 (S0715)**

> Cross-encoder scoring  
> BEFORE context packing.  
> Timeout/error falls back to fused order;  
> record degradation, do not fake a rerank score.  


**Note tại dòng 1439 (S0728)**

> Coverage policy: retrieved excerpts are not a full-document audit.  
> Do not infer global absence, an unnamed class identity or a  
> geolocation without source support. Use supplied numeric citations.  
> Chat cache policy v26-verification-limit-provenance fences old cache keys.  


**Note tại dòng 1457 (S0738)**

> Primary user-facing generation.  
> Evidence-first patterns return evidence decisions,  
> not pre-built answers. A bounded post-quality  
> revision may replace this draft using the same evidence;  
> it does not start another retrieval loop.  


**Note tại dòng 1469 (S0743)**

> • Secrets regex (API keys)  
> • PII regex (email, phone)  
> • Length check (> 8000 chars)  
> **NOT:** hallucination check  
> (needs full response)  


**Note tại dòng 1498 (S0762)**

> Citation alignment là semantic support proxy.  
> Lưu lexical score riêng; không dùng proxy làm  
> faithfulness khoa học hay Critic claim-level.  
> Explicit sums may derive totals only when the cited source  
> confirms group multiplicity and each operand; no arbitrary arithmetic.  
> Alignment v2 resolves explicit display_index, not array position.  
> Parsed table ordinal columns must be consecutive 1..N;  
> only an explicitly suggested heading may omit its matching count.  
> Other quantities and source requirements remain checked.  


**Note tại dòng 1582 (S0820)**

> Chat giữ existing bounded retrieval fallback/evidence-first/rerank;  
> chưa hợp nhất toàn bộ adaptive retriever với actor registry.  
> Fixed P3 giữ verifier/publication adapter riêng phía trên.  
> Notebook/Study/image không tự nhận web từ common runtime.  
> Chưa có paired live-model parity acceptance.  


**Note tại dòng 1595 (S0825)**

> Span-match: 4+ word phrase  
> overlap between paragraphs  
> and citation chunks.  


**Note tại dòng 1617 (S0838)**

> FE records the saved assistant id,  
> then fetches server messages after  
> stream completion and replaces the  
> local message cache. It does not merge  
> old optimistic USER bubbles.  
> citationParser keeps only cited sources for display  
> and renumbers them by first appearance 1..M while  
> preserving the original chunk identity. Inline chips  
> and the source popover therefore share one order.  


**Note tại dòng 1631 (S0841)**

> Auto-title worker waits for  
> CHAT_AUTO_TITLE_AFTER_USER_MESSAGES and  
> runs once using Auto provider routing while  
> the conversation title is still default.  
> A deterministic first-message title is persisted  
> if AI is unavailable, preventing repeated AI calls.  
> Both workers receive the authenticated sender id  
> and set user API-key + CloudCode account scope.  


**Note tại dòng 1644 (S0844)**

> Enter only after a successful, non-blocked response.  
> Guardrail/PII failures queue no AI background work,  
> so the original input cannot leak through summary/title.  


**Note tại dòng 1656 (S0851)**

> The worker stores only MemoriPendingFact rows.  
> Candidates cannot be recalled or added to the graph.  
> The user approves each candidate in Chat's Memori review popover;  
> approval then queues embedding/triple enrichment.  
> Extraction/enrichment workers use the same  
> authenticated user provider scope and reset it.  
> A durable extraction-window hash plus advisory lock  
> prevents duplicate LLM work on retries.  


**Note tại dòng 1684 (S0866)**

> New branch retires pending/unclaimed queued waits under root -> room locks.  
> Accepted reply remains the anchor; never change or replay the new turn.  
> Terminal wait drops its checkpoint and updates question/public contract  
> atomically with root/child/outbox, including rollback and idempotent replay.  
> No replay of previously claimed actor/tool or unfinished tasks.  
> Waiting for human is not active processing time; TTL is not renewed.  
> Engine hash mismatch fails closed, not a silent upgrade.  
> Actor clarification is distinct from the fixed Research DAG below.  


**Note tại dòng 1713 (S0880)**

> If another worker has already claimed the run,  
> the exhausted delivery exits without changing it.  


**Note tại dòng 1721 (S0885)**

> P3 recovery is bounded and does not resume midway  
> through a provider token stream. Client disconnect  
> remains a controlled cancellation. Stale edit/reprocess  
> never auto-publishes a staged replacement.  


**Legend tại dòng 1746 (S0901)**

> **TheDocAI Unified Chat Runtime — Current source map (2026-11-20)**  
> Current source map, not a full-plan acceptance certificate.  
> Shared TurnRuntime hosts capabilities; actor state and research DAG remain distinct.  
> Notebook has separate page-bound persistence, not a hidden Chat conversation.  
> Provider streaming: first item / idle / absolute deadline, iterator cleanup.  
> Entire-answer safety remains a publication gate, never per-chunk redaction only.  
> |= Mode |= Endpoint |= Key Behavior |  
> | 🔄 Hybrid | POST /api/v1/chat/stream | Docs + AI + memori + graph + internal tools; complex attached-image requests can produce bounded visual Evidence |  
> | 🖼️ Image | POST /api/v1/chat/stream (with image_data) | Simple requests use existing vision flow; complex Hybrid agent flow stores hash/MIME + analysis, never raw base64; generation requires image_generation_mode |  
> | ✏️ Edit | PUT .../messages/{id}/edit | Send/Edit share one conversation-write lock; stage against history before target; replace branch and staged Study Jobs only after SAVED + DONE |  
> | 📚 Conversation list | GET .../workspaces/{id}/conversations | Server returns real total with limit/offset and batched message counts; FE merges every 100-item page and revalidates active/archive caches after delete |  
> | ☑ Bulk delete | POST .../conversations/bulk-delete | Select up to 100 visible conversations; validate every workspace ACL; soft-delete once and update both active/archive caches |  
> | 🧹 Removed | /api/v1/chat/direct | Removed from API/FE; unified Chat uses SSE |  
> ----  
> |= # |= Stage |= Key Detail |  
> | ⓪ | Source selection | UI rejects empty categories; API [] keeps Hybrid normalization; scoped IDs stay ACL-filtered |  
> | ? | Dedup Cache | Privacy-safe key; explicit Study side effects bypass answer cache |  
> | ? | Guardrails | 5 rails: jailbreak, topic, injection, SQL, content |  
> | ?b | PII Redaction | Before RAG/LLM touches query |  
> | ? | Intent | Universal detection; source scope and image opt-in control allowed actions |  
> | ? | Function Calling | Internal document tools + durable Study artifacts; executed outside image-generation requests |  
> | ?b | Function Registry | Deprecated in chat; generic wrapper only, no placeholders |  
> | ?c | Image Generation | Requires image_generation_mode, preserves requested model/reference |  
> | ⑤a | Memory Recall | Scoped history/summary and approved memory; never fabricate a document citation |  
> | ⑤b | Context Budget | max_tokens=8000 |  
> | ⑤c | Rolling Summary | Semantic ranked old summaries |  
> | ⑤d | Multi-RAG | Evidence-first plan, max 2 of 9 patterns; no retrieval/LLM in planning |  
> | ⑥0 | Query Rewrite | CORAL resolves follow-up references; STEP_BACK runs only after weak evidence |  
> | ?1 | Retrieve | Graph context-only (parallel, max 45s) + pgvector + PostgreSQL FTS via RRF under one 60s retrieval budget; ACL scoped |  
> | ⑥1b | Fallback Ladder | 3-step: retry → broaden → refuse |  
> | ⑥1d | Citation candidates | score >= 0.30 + real PostgreSQL Chunk rows only |  
> | ⑥2 | Rerank | Bounded diversified candidates → requested_top_k; tool/native order bypass; timeout/error keeps fused order |  
> | ?3 | Context Pack | PromptBuilder(vi) + exact [Source 1..N] contract |  
> | ?4 | Stream Generate | Light QA: secrets + PII + length |  
> | ⑦ | Post Quality | Parallel: hallucination + grounding + fact |  
> | ⑦f | Corrective Loop | If faithfulness < 0.5 bounded revision on the same numbered evidence; recheck before replacement, no re-retrieval |  
> | ⑦c | Confidence | Composite score from all signals |  
> | ⑦d | Policy | STRICT/BALANCED/OPEN thresholds |  
> | ⑦e | Validation | Second-opinion result check |  
> | ? | Background | Queued summary + auto-title + Memori extraction + cache |  
> | ⑨ | Monitoring | Pattern + Latency budget |  


### 07_agent_full_flow.puml
Nguồn: `docs/uml/07_agent_full_flow.puml`. Đọc chương **19; 21; 22.10**. Đây là bounded capability workflow P0–P3, không thay thế sơ đồ actor/team độc lập.
Kiểm kê: 200 activity; 40 nhánh/điều kiện; 20 note; 1 legend; 0 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 75 (S0014): `if (image generation?) then (yes)`.
- Dòng 79 (S0018): `if (explicit execution mode?) then (yes)`.
- Dòng 88 (S0025): `if (MULTI_AGENT and no study/image-generation request?) then (no)`.
- Dòng 169 (S0055): `if (explicit multimodal/all-modalities intent?) then (yes)`.
- Dòng 172 (S0057): `elseif (stored image/chart/diagram intent?) then (yes)`.
- Dòng 175 (S0059): `elseif (table/sheet/cell intent?) then (yes)`.
- Dòng 178 (S0061): `elseif (timestamp/media transcript intent?) then (yes)`.
- Dòng 181 (S0063): `elseif (comparison, contradiction or cross-source goal?) then (yes)`.
- Dòng 184 (S0065): `elseif (exact quote, value, date or formula?) then (yes)`.
- Dòng 213 (S0074): `if (tool timeout or handler error?) then (yes)`.
- Dòng 255 (S0095): `if (P2/P3 personalized learning decision?) then (yes)`.
- Dòng 269 (S0104): `if (profile tool fails?) then (yes)`.
- Dòng 270 (S0105): `if (P3 has valid document Evidence?) then (yes)`.
- Dòng 277 (S0112): `if (overall profile confidence >= 0.40 AND a goal-relevant concept has >= 2 observations, confidence >= 0.40 and source provenance, or request asks generally about learner progress?) then (yes)`.
- Dòng 293 (S0120): `if (overall confidence < 0.40 OR no reliable assessed concept?) then (yes)`.
- Dòng 303 (S0128): `if (accent-normalized study-plan wording?) then (yes)`.
- Dòng 308 (S0133): `if (approval_mode == manual?) then (yes)`.
- Dòng 338 (S0152): `if (evidence list empty?) then (yes)`.
- Dòng 358 (S0168): `if (P0?) then (yes)`.
- Dòng 361 (S0170): `if (citation contract passes?) then (yes)`.
- Dòng 395 (S0189): `if (provider or typed parser still fails?) then (yes)`.
- Dòng 403 (S0196): `while (action is retrieve_more or revise?) is (yes)`.
- Dòng 405 (S0198): `if (replan budget exhausted?) then (yes)`.
- Dòng 410 (S0202): `if (remaining step/tool/token budget cannot fit the complete next revision cycle?) then (yes)`.
- Dòng 418 (S0208): `if (revise?) then (yes)`.
- Dòng 449 (S0231): `if (Critic unavailable after an earlier safe verification?) then (yes)`.
- Dòng 470 (S0241): `if (Every factual claim SUPPORTED and cited, non-factual items classified safely, all [n] references valid and output structure complete?) then (yes)`.
- Dòng 476 (S0245): `if (Critic accepted and every factual claim has verified Evidence IDs?) then (yes)`.
- Dòng 485 (S0252): `if (At least one supported factual claim remains?) then (yes)`.
- Dòng 496 (S0262): `if (final Critic action == refuse?) then (yes)`.
- Dòng 501 (S0266): `if (status completed AND learning decision exists?) then (yes)`.
- Dòng 504 (S0268): `if (approval_required?) then (yes)`.
- Dòng 549 (S0280): `if (WorkflowResult is failed or cancelled?) then (yes)`.
- Dòng 582 (S0298): `if (completed run has pending HumanApproval?) then (yes)`.
- Dòng 609 (S0311): `if (publish fails?) then (yes)`.
- Dòng 631 (S0323): `if (Edit/regenerate receives ERROR, FAILED or cancellation?) then (yes)`.
- Dòng 636 (S0328): `if (trace reopened or stream missed events?) then (yes)`.
- Dòng 641 (S0332): `if (pending approval and owner acts?) then (yes)`.
- Dòng 650 (S0339): `if (same resolution already stored?) then (yes)`.
- Dòng 652 (S0341): `elseif (conflicting resolution?) then (yes)`.

**Note tại dòng 15 (S0003)**

> 23/11 document-file:v1: native8-format shared renderer, including JSON.  
> JSON is a document-json:v1 envelope, not an inferred dataset schema.  
> Explicit command may package the final reviewed Chat answer.  
> Addressed actors use separately granted create_document_file:v1;  
> this DAG never inherits their tools. Export is not new evidence.  
> Source/branch-bound receipts commit with publication or Edit CAS.  
> Shared partial table presentation preserves only complete verified rows.  
> Standard Chat file repair is bounded and independently reviewed, not  
> an extra DAG retry or permission. Review outages do not create a file.  


**Note tại dòng 26 (S0004)**

> Source25/11 (3.46): standalone Internal Research UI was removed.  
> Its saved data/APIs remain separate from this fixed Chat research DAG.  
> LearningJourney is a read-only view of saved path/progress/sessions;  
> setup/session POST APIs remain compatible, not called by this panel.  
> Neither workflow becomes an Agent Team or enables legacy web UI.  
> This is the fixed capability research workflow, not personal/group  
> Agent execution. Addressed actors use IndependentAgentExecution v3,  
> each with its own model/session/tools; see 06_chat_full_flow.puml.  
> 17/11: addressed group actors use team-continuation:v1 for latest  
> public work and actor-specific assistance v3; this does not change  
> this fixed research DAG into a conversation between personal Agents.  
> Ordinary Chat is unified: no legacy three-source-mode selector.  
> 23/11 shared-task-team:v2 has a dynamic dependency queue, exclusive  
> claims, FIRST_COMPLETED results, separate DB sessions and peer wakeups.  
> Its shared32k/cost/deadline and permissions remain bounded.  
> That runtime is in 06, NOT this fixed research DAG.  
> This map is not acceptance of all UAG-00..08 plan packages.  


**Note tại dòng 54 (S0009)**

> 23/10 decision follow-up: P0/P1 v6, P2 v6, P3 v14; Critic v9.  
> Factual citations must all match verified evidence  
> for that claim. Remove unverified extra markers.  
> Redact insufficient/unverifiable factual table rows;  
> omit contradicted rows. Evidence labels are shared  
> by retrieved images and text, not separate Source IDs.  
> Reject unfinished Markdown rows and do not flatten  
> a truncated draft into a publishable partial answer.  


**Note tại dòng 66 (S0011)**

> The shared Chat path owns these checks.  
> Edit/regenerate has its own staged branch.  
> See 06_chat_full_flow.puml.  


**Note tại dòng 93 (S0029)**

> Study commands and image generation stay on their  
> established specialized paths. A complex Hybrid  
> request with an attached input image may enter this  
> branch. Evidence remains source-scoped and verified.  
> There is no separate source-mode selector.  


**Note tại dòng 125 (S0043)**

> Plan order:  
> collect_evidence -> [decide_learning_action]  
> -> draft_answer -> [verify_claims].  
> Brackets mean conditional step.  
> P0 omits Critic; P1 includes Critic;  
> P2/P3 include Critic and conditionally Learning Decision.  
> P3 may run Evidence and Learner in parallel;  
> Draft, Critic and Gate remain dependency ordered.  
> When document Evidence is valid, learner-profile timeout  
> degrades personalization only and releases the Draft barrier.  
> The Coordinator rejects a plan that cannot fit the  
> configured step budget; it never silently truncates it.  
> P2/P3 personalized requests require at least four steps.  
> This is a bounded code-defined topology, not an open-ended  
> planner that can invent arbitrary agents or executable tools.  


**Note tại dòng 145 (S0045)**

> P0/P1: evidence-critic-p1:v6.  
> P2: autonomous-learning-p2:v6.  
> P3: supervisor-dag-p3:v14.  
> No chain-of-thought is stored.  
> approval_mode=manual forces every verified learning  
> action through HumanApproval. approval_mode=auto  
> retains risk-based action policy.  
> max_cost_usd is enforced before and after provider  
> calls with configurable estimated input/output rates.  
> This is a guardrail estimate, not provider billing.  


**Note tại dòng 190 (S0069)**

> Native visual/table channels run only when the goal  
> explicitly requires those modalities. A duration such  
> as "60 phút" is a study constraint, not audio intent.  
> This prevents text-only prompts from loading CLIP and  
> invoking visual analysis for unrelated document assets.  


**Note tại dòng 200 (S0073)**

> Validate registered input schema before the handler;  
> validate successful result.data against output schema.  
> Idempotency key includes run, user, workspace,  
> Chat mode, selected docs, step and versioned input hash.  
> Same-key calls are serialized in process, and only  
> successful results enter the deep-copied local cache.  
> Failures remain retryable according to their error code.  
> The local lock does not replace durable worker leases.  
> AgentToolCall has a unique persisted key.  
> Timeout = min(tool timeout, remaining run time).  
> Exception messages contain no raw handler payload.  


**Note tại dòng 219 (S0079)**

> Evidence: source_type, modality, document/chunk ID,  
> title, excerpt, scores, access_scope, content_hash,  
> tool version and provenance.  
> Locator: page/paragraph/bbox, slide, sheet/cell,  
> URL/span or audio/video timestamps when supplied  
> by indexed source metadata.  
> OCR/ASR happens in the document pipeline;  
> this Agent does not invoke OCR/ASR on demand.  


**Note tại dòng 233 (S0083)**

> Raw image bytes/base64 are never persisted in  
> AgentRun, AgentEvidence, ToolCall or checkpoint.  
> Public citations still require the parent Chunk ID.  


**Note tại dòng 330 (S0149)**

> No StudyRecommendation or HumanApproval yet.  
> These are issued only after final verification  
> and the citation gate both succeed.  


**Note tại dòng 376 (S0182)**

> Critic v9 retains v6 nonempty cited answers  
> below three words: column names, labels and numbers.  
> Each requires individual supported verification;  
> summary-only confirmation cannot pass the gate.  
> Document-wide absence is factual, not an exempt  
> limitation. Scope evidence gaps to retrieved excerpts.  
> Refusing to assert global absence is a limitation,  
> not a positive assertion that the document lacks it.  


**Note tại dòng 458 (S0238)**

> BudgetExceeded during re-draft or re-verification  
> closes the active step with a stable error code.  
> If an earlier verified state exists, the workflow  
> restores it and continues through the final gate.  
> It never publishes an unverified intermediate draft.  
> Release integrity also rejects unbalanced brackets,  
> unfinished Markdown fences/emphasis and dangling endings.  


**Note tại dòng 514 (S0277)**

> A controlled refusal also emits completed  
> with payload.status=refused.  
> Frontend status and terminal timeline label use payload.status,  
> so refused never appears temporarily as successful completion.  
> In the Chat path, BudgetExceeded/runtime errors before any  
> verified safe state terminalize the run through the independent  
> cleanup session and return a failed WorkflowResult. Replan  
> exhaustion after a verified state is fail-soft: only the verified  
> partial is eligible for publication. ChatPipeline emits ERROR and  
> creates no assistant response for a genuinely failed result.  
> Standalone workflow execution terminalizes directly.  
> Cancellation -> cancel_run(CLIENT_CANCELLED),  
> closes running steps and emits failed with  
> payload.status=cancelled; no assistant completion.  
> Terminal transitions use a fresh DB session after  
> best-effort rollback of the request session; expire  
> its identity map so status is not read from stale ORM.  
> P3 persists sanitized planned, acquisition_ready,  
> draft_ready, verification_ready and result_ready checkpoints.  
> The last contains the full typed WorkflowResult.  
> A periodic stale-run reconciler closes the old attempt,  
> clears its lease and queues resume_agent_run for non-edit P3.  
> Exactly one worker CAS-claims a tokenized AgentRun lease;  
> duplicate deliveries exit without touching active steps.  
> An exhausted delivery may fail only an unlocked  
> resume_queued run; a run claimed by another worker wins.  
> The owner restores result_ready or replays an earlier phase  
> with stable Evidence IDs and operation/tool idempotency.  
> P0-P2 and stale edit runs fail closed.  
> Recovery is bounded and cannot resume mid-token.  


**Note tại dòng 570 (S0296)**

> One conversation-scoped PostgreSQL advisory lock serializes  
> every normal Send and Edit writer. Direct ChatPipeline persistence is flush-only  
> during Edit; FAILED/ERROR/disconnect restores the old branch  
> and deletes edit_staged assistants for the target.  
> Study Jobs requested by Edit are staged in that transaction  
> and dispatched only after branch commit; pending dispatch is  
> retried from the durable Job row.  


**Note tại dòng 584 (S0300)**

> The notification opens /chat with the run's workspace  
> and conversation IDs. Chat validates both against the  
> authorized conversation before selecting it.  
> Failed, cancelled or refused runs do not notify approval.  


**Note tại dòng 597 (S0306)**

> Public citations may contain URL, graph or  
> assessment Evidence with no Chunk row.  
> These survive in Message.agent_citations;  
> only valid chunk-backed sources become Citation rows.  


**Note tại dòng 618 (S0318)**

> P3 recovery is consumed by a dedicated Celery worker  
> listening only to the agentic queue (concurrency=2,  
> prefetch=1). Long document-indexing jobs therefore  
> cannot occupy every process that may claim a recovery lease.  


**Note tại dòng 665 (S0352)**

> Approve maps the verified action to one supported Study artifact,  
> stages one Job with idempotency key agent-approval:{approval_id},  
> and stores execution_job_id in the same transaction as resolution.  
> Durable Study dispatch happens only after commit. Reject creates  
> no Job; replaying the same approval cannot duplicate the action.  
> action-approval:v1 binds scope/action/model/source hashes/versions  
> with an immutable expiry (default 1800s). Root -> member -> room  
> locks precede validation/staging; expired/changed/unbound legacy  
> approval cannot execute. This is Study approval, not arbitrary exec.  
> The event API supports after_sequence pagination,  
> but AgentTracePanel currently requests only page 1.  


**Legend tại dòng 680 (S0354)**

> Current runtime source map:  
> ChatPipeline: services/conversation/chat_pipeline.py  
> Router: services/agentic/request_router.py  
> Workflow: services/agentic/workflow_engine.py  
> Agents: services/agents/*.py  
> Tools: services/agentic/adapters/*.py  
> State: services/agentic/persistence.py  
> Approval API: api/v1/agent_runs.py  
> UI: routes/Chat.tsx + components/chat/*  
> Fast Chat and Standard RAG are unchanged branches.  
> Indexed OCR/ASR and artifact generation are services,  
> not additional Agents in this P3 runtime.  
> ----  
> 1:1 runtime map:  
> Entry: ChatPipeline._stream_agentic_response()  
> Route: ComplexityRouter.route()  
> Plan: CoordinatorAgent.create_typed_plan()  
> Registry: build_product_agent_registry()  
> Validate/schedule: PlanValidator + DagScheduler  
> Execute: AgenticWorkflowExecution.stream()  
> Evidence: MultimodalEvidenceAgent.collect()  
> Learner: LearningDecisionAgent.decide()  
> Verify: CriticVerificationAgent.verify()  
> State/recovery lease: AgentRunRepository  
> Atomic publish: AgenticResultFinalizer.finalize()  
> Recovery worker: queue/tasks/agentic.py::_resume_agent_run()  
> UI: Chat.tsx + AgentTracePanel + LearningDecisionCard  


### 08_memory_full_flow.puml
Nguồn: `docs/uml/08_memory_full_flow.puml`. Đọc chương **22.11**. Pending fact chưa được recall; summary, memory và evidence có vai trò khác nhau.
Kiểm kê: 78 activity; 10 nhánh/điều kiện; 4 note; 1 legend; 9 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 45 (S0023): `if (Atomic bundle cache hit?) then (yes)`.
- Dòng 96 (S0049): `if (Successful user turn has durable memory signal?) then (yes)`.
- Dòng 105 (S0058): `if (Already processed?) then (yes)`.
- Dòng 111 (S0063): `if (Active or pending duplicate?) then (yes)`.
- Dòng 125 (S0073): `if (User decision?) then (Reject)`.
- Dòng 136 (S0083): `if (Create fact?) then (yes)`.
- Dòng 140 (S0087): `elseif (Edit study note?) then (yes)`.
- Dòng 145 (S0092): `elseif (Importance or pin?) then (yes)`.
- Dòng 148 (S0095): `elseif (Delete one or many?) then (yes)`.
- Dòng 165 (S0111): `if (Fact updated or deleted?) then (yes)`.

**Note tại dòng 32 (S0019)**

> Switching Memory / Study Notebook changes the  
> list, create form and graph together, preventing  
> a note from being written into the wrong type.  
> Notebook editor uses the shared modal primitive,  
> traps focus and restores the opener after close.  
> Its text area scrolls within the viewport and  
> content save does not imply enrichment is finished.  


**Note tại dòng 75 (S0046)**

> Four distinct layers:  
> 1. Short-term recent conversation memory  
> 2. Versioned rolling ConversationSummary  
> 3. Approved long-term Memori facts  
> 4. Fact-backed personal knowledge graph  
> Rolling summaries are not part of the Redis  
> three-field MemoryCache bundle. They are loaded  
> separately after short-term/history trimming.  
> Parallelism exists between the three recall branches.  
> A single SQLAlchemy AsyncSession is never shared by  
> concurrent vector/triplet operations inside one branch.  
> Unified Chat may use approved personal memory as context.  
> Personal scope and citation identity remain independent.  


**Note tại dòng 117 (S0069)**

> Pending facts cannot be recalled and cannot create graph  
> relations until the user explicitly approves them.  


**Note tại dòng 186 (S0129)**

> Conversation invalidation does not rely on  
> conversation.created_by, so workspace collaborators  
> keep isolated personal memory contexts.  


**Legend tại dòng 195 (S0132)**

> |= Stored data |= Recallable? |= Promotion rule |  
> | Recent chat + rolling summary | Conversation continuity only | Automatic |  
> | MemoriPendingFact | No | Explicit approve |  
> | Long-term memory fact | Yes by mode policy | Manual or approved candidate |  
> | Study notebook fact | Study context | Manual / Study output |  
> | Graph relation | Yes when evidence-linked | Enrichment or direct scoped API |  
> ----  
> Source:  
> frontend/src/routes/MemoryManagement.tsx  
> frontend/src/components/memori/*  
> server/app/api/v1/memori.py  
> server/app/services/memori/*  
> server/app/queue/tasks/memori_tasks.py  
> server/app/services/conversation/parallel_executor.py  


### 09_study_tasks_full_flow.puml
Nguồn: `docs/uml/09_study_tasks_full_flow.puml`. Đọc chương **21**. Đủ các vùng A–S: Study Job/media khác vòng hỏi đáp Notebook.
Kiểm kê: 394 activity; 88 nhánh/điều kiện; 26 note; 1 legend; 17 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 16 (S0004): `if (Opened from Chat?) then (yes)`.
- Dòng 63 (S0038): `if (Response belongs to old workspace?) then (yes)`.
- Dòng 82 (S0053): `if (Document status not READY?) then (yes)`.
- Dòng 95 (S0060): `switch (Task family?)`.
- Dòng 96 (S0061): `case (Notes)`.
- Dòng 98 (S0063): `case (Practice)`.
- Dòng 100 (S0065): `case (Visual and media)`.
- Dòng 103 (S0067): `case (Planning)`.
- Dòng 110 (S0074): `if (five_min_lesson?) then (yes)`.
- Dòng 121 (S0078): `if (summary?) then (yes)`.
- Dòng 123 (S0080): `elseif (quiz or flashcards?) then (yes)`.
- Dòng 125 (S0082): `elseif (mock exam?) then (yes)`.
- Dòng 135 (S0090): `if (Auto?) then (yes)`.
- Dòng 150 (S0099): `if (No ready document or manual content?) then (yes)`.
- Dòng 154 (S0103): `if (compare_sources has fewer than 2 sources?) then (yes)`.
- Dòng 158 (S0107): `if (Explicit model unavailable?) then (yes)`.
- Dòng 179 (S0124): `if (Invalid?) then (yes)`.
- Dòng 190 (S0134): `if (Existing run?) then (yes)`.
- Dòng 193 (S0136): `if (Different requested work?) then (yes)`.
- Dòng 235 (S0165): `if (Owner missing/inactive?) then (yes)`.
- Dòng 248 (S0173): `if (Valid generated checkpoint exists?) then (yes)`.
- Dòng 256 (S0180): `if (status == CANCELED?) then (yes)`.
- Dòng 266 (S0189): `if (Manual only?) then (yes)`.
- Dòng 280 (S0198): `if (Hybrid search fails or returns empty?) then (yes)`.
- Dòng 294 (S0211): `if (Context empty?) then (yes)`.
- Dòng 317 (S0223): `switch (Output contract?)`.
- Dòng 318 (S0224): `case (quiz)`.
- Dòng 321 (S0227): `case (flashcards)`.
- Dòng 324 (S0230): `case (artifact)`.
- Dòng 325 (S0231): `if (Five-minute lesson?) then (yes)`.
- Dòng 351 (S0243): `if (Explicit model selected?) then (yes)`.
- Dòng 353 (S0245): `if (Quota/unavailable/error?) then (yes)`.
- Dòng 361 (S0253): `while (Candidate remains?) is (yes)`.
- Dòng 363 (S0255): `if (Success?) then (yes)`.
- Dòng 380 (S0267): `switch (Output?)`.
- Dòng 381 (S0268): `case (Quiz)`.
- Dòng 386 (S0272): `case (Flashcards)`.
- Dòng 390 (S0276): `case (Other artifact)`.
- Dòng 421 (S0289): `switch (Artifact-specific contract?)`.
- Dòng 422 (S0290): `case (Quiz)`.
- Dòng 424 (S0292): `case (Flashcards)`.
- Dòng 426 (S0294): `case (Mind map / canvas)`.
- Dòng 428 (S0296): `case (Compare / annotation / case)`.
- Dòng 430 (S0298): `case (Podcast / lesson)`.
- Dòng 437 (S0302): `case (Plan / exam outline / mock exam / FAQ)`.
- Dòng 439 (S0304): `case (Text notes)`.
- Dòng 456 (S0309): `if (Overlap < threshold?) then (yes)`.
- Dòng 472 (S0324): `if (Markdown artifact has critically low lexical score or translated fallback?) then (yes)`.
- Dòng 502 (S0341): `if (status == FAIL OR semantic score critically low?) then (yes)`.
- Dòng 515 (S0350): `if (Still FAIL?) then (yes)`.
- Dòng 516 (S0351): `if (five_min_lesson?) then (yes)`.
- Dòng 523 (S0355): `if (Source excerpts match output_language?) then (yes)`.
- Dòng 544 (S0372): `if (Final validation still FAIL?) then (yes)`.
- Dòng 566 (S0389): `if (artifact_type == five_min_lesson?) then (yes)`.
- Dòng 599 (S0413): `while (Image shot remains?) is (yes)`.
- Dòng 613 (S0424): `if (Auto image and caller owns Cloudflare key?) then (yes)`.
- Dòng 656 (S0440): `if (Provider fails, image invalid or duplicate?) then (yes)`.
- Dòng 690 (S0466): `if (Previous poll still running?) then (yes)`.
- Dòng 694 (S0470): `if (Workspace changed while awaiting?) then (yes)`.
- Dòng 698 (S0474): `if (New DONE run?) then (yes)`.
- Dòng 702 (S0478): `elseif (New ERROR run?) then (yes)`.
- Dòng 713 (S0483): `if (Opened with ?run from Chat?) then (yes)`.
- Dòng 720 (S0489): `if (Cancel active run?) then (yes)`.
- Dòng 726 (S0495): `elseif (Retry failed run?) then (yes)`.
- Dòng 733 (S0502): `elseif (Delete run?) then (yes)`.
- Dòng 741 (S0509): `if (User enables result multi-select?) then (yes)`.
- Dòng 752 (S0520): `switch (Output kind?)`.
- Dòng 753 (S0521): `case (Quiz)`.
- Dòng 775 (S0532): `case (Flashcards)`.
- Dòng 784 (S0538): `case (StudyArtifact)`.
- Dòng 786 (S0540): `switch (artifact_type?)`.
- Dòng 787 (S0541): `case (summary)`.
- Dòng 790 (S0543): `case (study_guide / key_concepts)`.
- Dòng 793 (S0545): `case (mind_map)`.
- Dòng 796 (S0548): `case (canvas_board)`.
- Dòng 798 (S0550): `case (compare_sources)`.
- Dòng 801 (S0552): `case (annotated_reading)`.
- Dòng 804 (S0554): `case (audio_script)`.
- Dòng 812 (S0561): `case (study_plan)`.
- Dòng 815 (S0564): `case (exam_outline)`.
- Dòng 818 (S0567): `case (five_min_lesson)`.
- Dòng 852 (S0591): `case (mock_exam)`.
- Dòng 859 (S0596): `case (case_study)`.
- Dòng 862 (S0599): `case (faq)`.
- Dòng 865 (S0602): `case (default)`.
- Dòng 886 (S0618): `if (Quiz or flashcards?) then (yes)`.
- Dòng 890 (S0622): `if (Podcast or five-minute lesson?) then (media)`.
- Dòng 896 (S0627): `if (Podcast?) then (yes)`.

**Note tại dòng 30 (S0017)**

> Workspace is an ownership boundary for every asynchronous UI mutation.  
> Switching workspace clears stale visible sources/results immediately.  
> In-flight create/retry responses update only the origin workspace cache;  
> they never mutate or notify the newly selected workspace.  
> Busy state is tracked independently per workspace.  


**Note tại dòng 41 (S0021)**

> Successful Study tool calls from main/floating Chat invalidate this  
> workspace cache and broadcast workspace-data-changed. If this page is  
> already mounted, it refreshes immediately; otherwise navigation shows  
> cache first and reconciles with the backend without requiring F5.  


**Note tại dòng 77 (S0051)**

> Category filtering changes only the visible list.  
> It never selects documents implicitly.  


**Note tại dòng 86 (S0057)**

> Allowed source modes:  
> - manual only  
> - explicitly selected documents  
> - mixed manual + documents  


**Note tại dòng 114 (S0076)**

> Transformations.tsx owns the Vietnamese template;  
> i18n/translations/en.ts owns the English template.  
> StudyPracticeService enforces the backend script shape.  
> The prompt does not set the image count or bypass quota.  


**Note tại dòng 142 (S0096)**

> The Study model selector controls text generation only.  
> Video image generation has its own routing policy;  
> CloudCode quota aliases do not represent separate pools.  


**Note tại dòng 219 (S0155)**

> Run DTO: id, owner/workspace, artifact type/title,  
> status, localized-capable stage, progress, safe error,  
> trace_id, attempts, result reference, quality and timestamps.  


**Note tại dòng 240 (S0170)**

> ContextVars expose only:  
> - current user's personal API keys  
> - CloudCode accounts visible to this user  
> No request-local FastAPI object is required.  


**Note tại dòng 272 (S0195)**

> Graph + pgvector + PostgreSQL FTS fused via RRF.  
> enable_hyde=false for predictable latency.  
> Transformations page scopes by workspace_id and explicit document_ids.  
> Chat tool entry may additionally supply its own validated tag scope.  


**Note tại dòng 306 (S0222)**

> Immutable hierarchy:  
> 1. Artifact system contract  
> 2. User preferences  
> 3. Source material  
> user_preferences and source_material  
> are serialized as untrusted JSON data.  
> Instructions embedded in sources are ignored.  
> Output language and exam counts are typed fields.  


**Note tại dòng 330 (S0236)**

> study-artifact-v13 retains 8 bounded calls, total requested output <= 8000.  
> VI scene prompt: 115-135 whitespace-separated syllables;  
> EN scene prompt: 85-105 words. Timing remains an estimate.  
> The outline is untrusted task data, never additional evidence.  
> Store provider/model for every call in generation_calls.  
> No partial script is published on a missing scene/provider failure.  
> Existing structure, language, length and source gates still apply.  


**Note tại dòng 341 (S0239)**

> v12: FAQ selects questions with source-supported answers,  
> explanations and examples; excerpts cannot establish global absence.  
> Study guide/outline reserve space for all required final sections.  
> These instructions do not bypass validation or guarantee success.  


**Note tại dòng 370 (S0262)**

> Quiz/flashcard may use deterministic fallback  
> only in Auto mode when AI generation fails.  
> Generic artifacts surface provider failure.  


**Note tại dòng 393 (S0279)**

> mind_map -> nodes  
> canvas_board -> columns  
> compare_sources -> comparison matrix  
> annotated_reading -> annotations  
> audio_script -> chapters + two-speaker turns  
> study_plan -> schedule + tasks  
> Parse Vietnamese Ngay/duration labels and English Day/Duration labels;  
> normalize equivalent day headings and bold-label colon placement;  
> reference answers stay separate from progress checkboxes.  
> exam_outline -> weighted topics  
> five_min_lesson -> timed scenes  
> mock_exam -> Part I/II questions + answer map;  
> Preserve balanced Markdown emphasis in explanations;  
> Stop answer parsing at the next Part heading  
> case_study -> context/evidence/tasks/hints/rubric  
> faq -> question/hint/answer/explanation/example  


**Note tại dòng 443 (S0308)**

> Original-source review v8 requests compact source_index objects,  
> identically for initial verification and its single repair.  
> Canonicalize integer-only evidence entries, then validate index bounds.  
> Never coerce strings/bools/null or change unsupported verdicts.  
> Outline topics retain every line/number as one complete review unit;  
> character/unit budgets are unchanged and unsupported topics still fail.  
> Server-owned original passages, complete coverage and reference gates remain.  
> Flashcards review each complete question/answer against original sources.  
> Numeric inconsistency remains blocking; low lexical overlap is not a verdict.  
> Plans retain all factual lines/numbers in complete day units; budgets unchanged.  
> Internal JSON calls use a text envelope, not source-keyword model routing.  


**Note tại dòng 494 (S0340)**

> Lesson fallback: if seven-passage translation is clipped,  
> translate each original passage once, then validate count,  
> numbers, narration language and original-source support.  
> Study worker closes its CloudCode HTTP pool before  
> the per-task asyncio loop exits.  


**Note tại dòng 509 (S0347)**

> The original user instruction is unchanged.  
> Repair requirements cannot be overridden by it.  


**Note tại dòng 559 (S0386)**

> Internal route/provider labels never replace  
> the user-requested model label in product metadata.  


**Note tại dòng 623 (S0432)**

> lesson-image-text:v3 requires reference-fidelity:v1 on native edits.  
> Appearance proxies are not semantic or scientific verification.  
> Stale images remain stored but cannot count ready or pass export.  
> MP4 cache lesson-mp4:v3 rejects older cached exports as ready.  


**Note tại dòng 636 (S0439)**

> Script Auto/model routing is separate from image routing.  
> Image Auto first tries quota-bearing CloudCode image  
> routes, then other configured image providers in order.  
> CloudCode retries another authorized account for the  
> same image model on quota failure; it does not switch  
> to a text model. An explicit image model remains pinned.  
> CloudCode validates base64 and the decoded image file  
> before reporting success. A malformed payload gets a  
> bounded retry; the Job exposes its completed/target count  
> rather than the generic transformation error.  
> Every shot stores the actual provider/model. If no  
> compatible route succeeds, keep a retryable failed Job.  
> Shot prompt v5 includes slide spec and renderer version.  
> OCR checks the AI layer, not legitimate rendered text.  
> Copy validation does not certify semantic relationships.  
> Mutable visual endpoints and frontend fetches use no-store.  
> Planning alone does not delete existing images or MP4.  
> OCR pass is not a verdict on aesthetics or scientific accuracy.  


**Note tại dòng 680 (S0461)**

> Study DONE and terminal ERROR notifications commit  
> with the durable Job event. The bell links to the run.  
> Retry/queued/cancelled states do not notify.  


**Note tại dòng 706 (S0482)**

> Durable Job records restore state after:  
> - route navigation  
> - page reload  
> - browser restart  
> - temporary network outage  


**Note tại dòng 762 (S0527)**

> PATCH requires an ordered answers array and idempotency key.  
> Backend grades the stored question key, not client score/total.  
> null is unanswered and earns zero; summary-only requests fail 422.  
> New attempt/observation metadata stores answers and grading v1.  
> Historical summaries are not rewritten. This is not proctoring.  


**Note tại dòng 878 (S0614)**

> Progress writes also lock/refresh before merging metadata.  
> Enrichment is queued only after the successful commit.  
> Queue publication alone is not a completed enrichment guarantee.  


**Note tại dòng 902 (S0630)**

> edge-tts >= 7.3.1 for Sec-MS-GEC v2.  
> Write each full narration to a temporary audio file;  
> publish it only after successful bounded synthesis.  
> HTTP 403 fails explicitly; transient errors retry.  


**Note tại dòng 940 (S0660)**

> Storage authorization, updated 25/10:  
> Manual create rejects client-managed export/visual  
> asset and job metadata with HTTP 422.  
> Read/delete/render validate canonical object keys  
> under study-artifacts/{creator}/{artifact}/.  
> Foreign/traversal keys are denied even in old rows.  
> Row ACL and object authorization are independent.  
> Original failing marker controls remain in evidence.  


**Legend tại dòng 958 (S0667)**

> **Verified product invariants**  
> 1. Every generation is a durable DB Job, not a page-local Promise.  
> 2. One idempotency key cannot create duplicate transformations.  
> 3. Tenant ACL and owner checks apply to create/get/cancel/retry/delete.  
> 4. Retrieval is hybrid RRF with a visible balanced fallback.  
> 5. Explicit Study text model is tried first; quota/429 or retired-model  
> failure alone permits one retry through Auto, with actual model recorded.  
> 6. Every output passes a type-specific quality gate or one correction.  
> 7. Unsupported sections are never assigned a false citation.  
> 8. Five-minute visuals run in the Study worker, outside HTTP latency.  
> 9. FE restores active/failed runs and prevents overlapping/stale polling.  
> 10. Quiz, flashcards and artifact rows are scoped by workspace + creator;  
> object read/delete/export additionally validate canonical owner namespaces,  
> including legacy metadata. Keep the earlier failing S1 receipt unchanged.  
> 11. Chat and Transformations create the same durable run contract.  
> 12. Generated checkpoints prevent duplicate model calls after worker failure.  
> 13. Output-unit citation maps and semantic quality are persisted for audit.  
> 14. Modal playback may use browser speech; downloadable MP3/MP4  
> is produced by the authenticated export pipeline.  


### 10_operations_analytics_full_flow.puml
Nguồn: `docs/uml/10_operations_analytics_full_flow.puml`. Đọc chương **22.12–22.13**. Thống kê, feedback, thông báo, health và utility; dashboard lịch sử không đồng nghĩa UI còn nguyên.
Kiểm kê: 53 activity; 4 nhánh/điều kiện; 8 note; 1 legend; 9 dấu fork/split; 0 cạnh bố cục.

**Nhánh cần biết giải thích:**
- Dòng 32 (S0021): `if (One section fails?) then (yes)`.
- Dòng 63 (S0043): `if (Export requested?) then (JSON / HTML)`.
- Dòng 111 (S0075): `if (User opted into study reminder on this device?) then (yes)`.
- Dòng 116 (S0080): `if (Due and no unread review notification?) then (yes)`.

**Note tại dòng 51 (S0036)**

> Every endpoint resolves the authenticated user and verifies  
> WorkspaceUser membership before reading the supplied workspace.  
> Analytics.tsx does not call this API group in its current bootstrap.  


**Note tại dòng 68 (S0048)**

> Dashboard endpoints require the admin dependency because these  
> process-level metrics may reveal operational and provider state.  


**Note tại dòng 82 (S0058)**

> Feedback summary requires admin. The default singleton still uses  
> InMemoryFeedbackStorage, so feedback is process-local and is lost  
> on restart; durable feedback telemetry remains an explicit gap.  


**Note tại dòng 103 (S0072)**

> Study DONE/ERROR; Index DONE; OCR/Index ERROR only  
> after retries are exhausted. Agent approval notification  
> is staged only for a completed run with pending approval.  
> Provider errors are not copied into public notification text.  


**Note tại dòng 125 (S0089)**

> Reminder preference lives in browser localStorage, default off.  
> No server scheduler, push notification or email delivery.  
> The browser must be open for the reminder check.  


**Note tại dòng 143 (S0102)**

> Runtime readiness requires DB, Redis cache, Celery broker,  
> RAG cache and enabled timeline. Optional offline RAGAS  
> evaluation remains visible as a degraded check but does  
> not block chat/upload readiness.  


**Note tại dòng 158 (S0110)**

> Voice transcribe/status require JWT. Workspace-scoped persistence  
> is not used because this utility returns a transient transcript.  


**Note tại dòng 164 (S0113)**

> The standalone images endpoint does not currently persist  
> generated files or metadata into a Chat/library collection.  


**Legend tại dòng 172 (S0116)**

> |= Surface |= Main source |  
> | Learning analytics | routes/Analytics.tsx + workspace/study/memori APIs |  
> | AI usage/cost | api/v1/analytics.py |  
> | Pattern monitoring | api/v1/dashboard.py |  
> | Feedback | api/v1/feedback.py |  
> | Direct metadata | api/v1/tools.py + tools_service_v2.py |  
> | Notifications | api/v1/notifications.py |  
> | Health/reconcilers | main.py + api/v1/health.py |  
> | Voice/images | api/v1/voice.py + api/v1/images.py |  


### 01_default_chat_architecture.puml
Nguồn: `docs/uml/surfaces/01_default_chat_architecture.puml`. Đọc chương **19**. Bề mặt Chat thống nhất; các cạnh hidden chỉ bố cục.
Kiểm kê: 0 activity; 0 nhánh/điều kiện; 0 note; 1 legend; 0 dấu fork/split; 8 cạnh bố cục.

**Legend tại dòng 75 (S0059)**

> **Điều phối**  
> Chat mặc định không cần AgentDefinition hoặc nhóm giả.  
> Chọn research khi router/yêu cầu nguồn cần workflow đó;  
> đây là capability nội bộ, không phải ba mode giao diện.  
> Có Agent được chọn thì chuyển sang kiến trúc 02/03,  
> không gọi lồng một ChatPipeline để giả Agent.  
> **Ngữ cảnh và nguồn**  
> Ngữ cảnh dùng để hiểu lượt trao đổi, không tái sử dụng  
> citation số cũ làm bằng chứng mới. Bundle có receipt;  
> kiểm owner, branch, revision/hash trước publication.  
> document_ids=[] không cho tự đọc nguồn khác.  
> **Research không phải Agent Team**  
> Research DAG cố định khác shared-task-team:v2.  
> Recovery/approval/checkpoint của P3 không đồng nghĩa  
> Agent riêng/nhóm cũng có durable background recovery.  
> Luồng chi tiết: ../07_agent_full_flow.puml.  
> **Publication và dừng**  
> Stop/disconnect đóng iterator và ngăn publication muộn;  
> không hứa dừng được compute tại provider bên ngoài.  
> Lỗi model/quota/review được giữ là lỗi, không tạo tệp  
> từ thông báo lỗi hoặc tự đổi model để che thất bại.  
> Một chuẩn chất lượng, không phải một publication contract duy nhất.  
> SSE metadata/token/saved/done trở về UI theo hợp đồng từng nhánh.  
> Mũi tên chỉ các giao tiếp chính; phụ thuộc hạ tầng được gom trong tầng dữ liệu.  
> Đây là kiến trúc logic hiện hành, không phải sơ đồ thứ tự thời gian hoặc chứng nhận chất lượng AI.  
> **Quan sát thực thi3.33**  
> turn-execution:v1: span riêng cho completion/stream/adapter/tool đã nối.  
> JSON logs không chứa nội dung; admin metrics theo process, không đo chất lượng answer.  
> public-run:v1 phân biệt outcome/terminal, staged/committed và cancellation capability.  
> Study approval có scope/payload/source/TTL binding; tool rủi ro chưa có contract bị chặn.  
> Offline surface-quality:v1 không tự chấm hoặc thay model acceptance.  
> execution-store:v1: exporter queue bounded -> PostgreSQL chung API/worker.  
> Admin-only summary/trace/ack + Settings; cảnh báo error-rate/p95 nội bộ.  
> Retention telemetry có audit; dropped/stale/unclosed không được xem là success.  
> Export best-effort, không log nội dung và không replay AI; legacy coverage còn mở.  
> Durable failure/cancel receipts tổng vẫn chưa hoàn tất.  


### 02_personal_agent_architecture.puml
Nguồn: `docs/uml/surfaces/02_personal_agent_architecture.puml`. Đọc chương **20**. Actor có identity, history, tools, budget và kiểm chứng riêng.
Kiểm kê: 0 activity; 0 nhánh/điều kiện; 0 note; 1 legend; 0 dấu fork/split; 9 cạnh bố cục.

**Legend tại dòng 92 (S0076)**

> **Agent riêng và agent loop**  
> Agent riêng là trợ lý độc lập có agent loop.  
> "Subagent" là vai trò được một caller giao việc,  
> không phải tên kiến trúc mặc định của Agent riêng.  
> Không tự spawn cây subagent hoặc team lồng nhau.  
> Legacy parser không có nghĩa mọi delegation đã được bật.  
> Loop đọc ToolResult/evidence/error rồi tự chọn bước tiếp theo;  
> review có thể yêu cầu sửa hữu hạn trong cùng budget trước finish.  
> **Memory và quyền**  
> Không lấy memory của Agent khác chỉ vì cùng workspace.  
> Personal Memori của Chat chỉ được đọc qua grant riêng.  
> Preview gợi nhớ trong UI không phải receipt đã nạp vào model.  
> Hỏi người dùng duyệt đề xuất trước khi thành memory lâu dài.  
> **Vòng đời**  
> Request đóng khi chờ; checkpoint actor-wait:v1 đã commit mới có thể reply/resume.  
> Nhánh mới đóng wait/queued chưa claim; reply hợp lệ vẫn là anchor hiện tại.  
> Stop/fail/expiry/supersede bỏ checkpoint riêng và đồng bộ question/public contract.  
> Stop/disconnect/revoke ngăn kết quả muộn; root đã biết cần Stop ACK.  
> Không tự nâng quyền/ngân sách, tự đổi model hay giả hoàn thành task.  
> Clarification quiescent tiếp tục cùng actor; recovery đọc checkpoint sau process loss.  
> Recovery cần owner xác nhận; không tự resume khi reload hoặc reconciler chạy.  
> Action journal durable: completed có receipt; started/unknown chặn write replay cả payload mới.  
> Max3/256KiB/TTL24h, không gia hạn khi retry hoặc nâng32k.  
> Thời gian user chờ không tính active processing; consumption không reset.  
> Public SSE/saved/done/context_usage trở về UI; không lộ private reasoning.  
> Mũi tên chỉ giao tiếp chính; scope/tool gates và storage dependencies được gom theo tầng.  
> Sơ đồ component hiện hành. Các adapter có sẵn không đồng nghĩa đã được cấp quyền cho mọi Agent.  
> Dùng chung chuẩn trả lời và core services với Chat; orchestration và publication có hợp đồng riêng.  
> **Quan sát thực thi3.33**  
> turn-execution:v1: model/tool cùng root UUID, span riêng, không lẫn private context.  
> JSON logs an toàn; admin metrics theo process, không chứng minh task/answer thành công.  
> execution-store:v1: exporter queue bounded -> PostgreSQL chung API/worker.  
> Admin-only summary/trace/ack + Settings; cảnh báo error-rate/p95 nội bộ.  
> Retention telemetry có audit; dropped/stale/unclosed không được xem là success.  
> Export best-effort, không log nội dung và không replay AI; legacy coverage còn mở.  
> actor-action-approval:v1: Study hoặc file đã có grant + explicit request, payload/sources cố định.  
> Duyệt gọi đúng tool trước model tiếp; từ chối chặn tool xuyên root, không né qua peer.  
> Approval TTL theo config; clarification TTL24h. Public continuation=actor_approval.  
> Main/bubble Send/Edit/Stop và GET snapshot/cursor có kiểm browser doubles25/11.  
> Recovery hữu hạn không phải exactly-once upstream hoặc process tự chạy lại.  
> public-run:v1: root wait từ action thật; terminal không chứng minh task hoàn tất.  
> History sau commit nhất quán, adapter giữ grant/consent; unknown risky tool bị chặn.  
> Không bật generic exec/HTTP/MCP từ việc có approval Study hoặc public DTO.  


### 03_agent_team_architecture.puml
Nguồn: `docs/uml/surfaces/03_agent_team_architecture.puml`. Đọc chương **20**. Lead, task SQL, member loop, mailbox và scheduler; không chỉ gọi subagent rồi ghép text.
Kiểm kê: 0 activity; 0 nhánh/điều kiện; 0 note; 1 legend; 0 dấu fork/split; 10 cạnh bố cục.

**Legend tại dòng 93 (S0077)**

> **Điều phối**  
> Số worker theo task độc lập, thành viên rảnh, quota và budget;  
> không cố định hai, cũng không bật tất cả mỗi lượt.  
> Nhóm tối đa 8 thành viên: 1 lead + tối đa 7 worker.  
> max_rounds là tổng giao việc 1..12; nhóm mới mặc định 7,  
> nhóm cũ giữ giá trị đã lưu/mặc định tương thích.  
> Một task có tối đa một owner đang làm.  
> Kết quả task trả về scheduler; FIRST_COMPLETED mở dependency ngay.  
> Lead nhận next_results qua wait_for_tasks, dùng loop/model/tools của mình khi cần.  
> **Team khác cây subagent**  
> Team khác cây subagent chỉ trả về caller:  
> có shared task board, dependency và trao đổi peer-to-peer.  
> Thành viên tự thực hiện loop/tool, lead theo dõi kết quả,  
> không phải quyết định từng tool của thành viên.  
> Worker không spawn subagent hoặc tạo team lồng nhau.  
> Đây là một mẫu actor lặp N lần, không phải chỉ một worker.  
> **Ngữ cảnh**  
> Shared context chỉ gồm nội dung công khai đúng scope;  
> private histories/tool arguments không tự chia sẻ.  
> Mỗi actor giữ context riêng qua các task trong cùng root.  
> Peer message/memory/pin không thay nguồn bằng chứng.  
> **Vòng đời**  
> Active execution request-scoped; process loss có checkpoint private, không auto resume.  
> Lead chờ khi mọi task đã xong: actor-wait:v1 lưu checkpoint và đóng request;  
> reply -> worker tiếp tục cùng lead, giữ task/result/context và budget còn lại.  
> Lead có grant Study có thể request_approval trước tool; decision khóa payload/model/sources.  
> Duyệt tiếp tục đúng lead; từ chối chặn tool cả root, không né qua teammate.  
> TTL approval theo config, không đổi quyền/32k; recovery chỉ sau owner xác nhận.  
> Task đọc đủ điều kiện có attempt mới, giữ result đã commit; unknown writes không replay.  
> Nhánh mới đóng wait chưa claim, không tác động lượt mới hoặc replay worker.  
> Stop/fail/expiry/supersede bỏ checkpoint riêng, projection nguyên tử với root/outbox.  
> Human wait còn peer/task dở hoặc budget pause: task deferred, fallback lượt mới.  
> Stop/revoke/disconnect: cancel + await, không công bố kết quả muộn.  
> Task lỗi chỉ block nhánh phụ thuộc; không ghi completed nếu chưa có kết quả.  
> Task/attempt lưu PostgreSQL riêng cho root mới; JSON/public journal vẫn tương thích.  
> Một task chỉ có một active attempt. Dependency cần public result outbox đã lưu,  
> không chỉ activity completed. Lease hết hạn chặn model/tool/publication.  
> Root stale/expired được ghi interrupted, đóng child/attempt; không tự replay.  
> GET /agent-runs/{run_id}/tasks: owner-only metadata, no-store, không private prose/token.  
> Không backfill lịch sử; không có recovery tự động cho task/actor đang dở.  
> Public messages/events về Chat và tab Nhiệm vụ; root answer chỉ publish qua finalizer.  
> Mũi tên chỉ giao tiếp chính; trả kết quả về scheduler/mailbox và public SSE được mô tả ở trên.  
> shared-task-team:v2 là đường quảng bá hiện hành. assign_tasks/call_agent cũ chỉ giữ tương thích parser.  
> Team architecture và test kỹ thuật không phải bằng chứng nhiều Agent luôn tốt hơn Chat ở cùng ngân sách.  
> **Quan sát thực thi3.33**  
> turn-execution:v1: model/tool cùng root UUID; span/task song song không dùng mutable current-trace.  
> JSON logs an toàn, admin metrics theo process; execution success không thay task completion.  
> execution-store:v1: exporter queue bounded -> PostgreSQL chung API/worker.  
> Admin-only summary/trace/ack + Settings; cảnh báo error-rate/p95 nội bộ.  
> Retention telemetry có audit; dropped/stale/unclosed không được xem là success.  
> Export best-effort, không log nội dung và không replay AI; legacy coverage còn mở.  
> Task/attempt SQL và explicit checkpoint recovery đã có source25/11.  
> Không nhận exactly-once external effects hoặc nghiệm thu live-provider từ test doubles.  
> public-run:v1 tách request terminal khỏi answer/input-needed/budget handoff.  
> Question của peer không tự là root wait; chỉ checkpoint đủ điều kiện cho actor_reply.  
> Fail-closed risky tools giữ quyền riêng; offline quality gate không thay benchmark nhóm thật.  


### 04_notebook_assistant_architecture.puml
Nguồn: `docs/uml/surfaces/04_notebook_assistant_architecture.puml`. Đọc chương **21**. Trang/luồng riêng; proposal/research UI đã bỏ, API legacy không chứng minh UI còn hoạt động.
Kiểm kê: 0 activity; 0 nhánh/điều kiện; 0 note; 1 legend; 0 dấu fork/split; 9 cạnh bố cục.

**Legend tại dòng 81 (S0065)**

> **Phạm vi trang**  
> page_key = note-{fact ID} hoặc draft-{UUID}.  
> Trang đã lưu phải là study fact đúng owner/workspace;  
> draft content không thay thế ACL và luôn là untrusted input.  
> History riêng theo trang/luồng; không tạo Chat Message/Conversation,  
> không đọc personal Memori hoặc private Agent history.  
> **Ngữ cảnh**  
> Tối đa 256 cặp làm tập ứng viên; selector giữ tối đa  
> 8 cặp gần + 4 cặp cũ theo budget, không cắt mất nửa cặp.  
> Rolling extracts lấy từ lượt gốc còn hợp lệ, không bịa summary.  
> Nguồn bị xóa/đổi quyền/hash: ẩn answer phụ thuộc và không recall.  
> Page content là ngữ cảnh soạn thảo, không phải nguồn đã xác minh.  
> **UI hiện hành3.44**  
> Người dùng đã bỏ toàn bộ UI Đề xuất sửa.  
> Phản hồi chỉ còn Chèn/Sao chép/Xuất tệp; không tải proposal.  
> Neo chỉ là liên kết hội thoại -> đoạn; selection được gửi riêng khi hỏi.  
> API/dữ liệu proposal bên dưới giữ tương thích, không phải UI đang hoạt động.  
> **Luồng và API đề xuất legacy3.35**  
> Trang đã lưu có danh sách/tạo/mở lại luồng; mỗi luồng có context/CAS riêng.  
> Legacy default thread và bản nháp cũ giữ tương thích, không tự chuyển draft sang note.  
> Tạo/list/duyệt proposal là HTTP riêng, không gọi model hay tự bật tool permission.  
> Preview lấy saved answer đã kiểm nguồn; owner chọn thao tác và xác nhận áp dụng.  
> Chấp nhận: khóa note/proposal, kiểm lại ACL/session/source và full-page SHA256.  
> Anchor là page-codepoint:v1 chính xác; không phải persistent BlockNote block ID.  
> Không đoán vị trí mới khi trang đổi hoặc selection lặp; conflict giữ bản nháp/proposal.  
> Duyệt lặp cùng kết quả không ghi hai lần; comment chỉ ghi nhận, không sửa trang.  
> Manual save từ NotebookNotes gửi expected_content_hash chống ghi đè bản cũ.  
> Source25/11: draft promotion có xác nhận giữ thread/files và receipt idempotent.  
> Draft đã chuyển không nhận thêm lượt; mở lại note mới để giữ một history.  
> Neo UUID theo đoạn duy nhất, đổi vị trí được tìm exact, lặp/xóa không đoán.  
> Không nhận đã lưu toàn cây BlockNote; artifact link có frozen receipt và CAS/accept.  
> Link mở viewer/luyện tập gốc, không gọi Markdown là Quiz tương tác.  
> **Publication**  
> SSE có thể báo progress trước; nội dung answer chỉ phát sau safe commit.  
> Replay không gọi model lần hai và phải kiểm lại nguồn/ACL/reset revision.  
> File bám cùng notebook turn; reset không được để bản sao rò rỉ.  
> Native file không qua queue media và không thực thi script do model viết.  
> **Giới hạn tự chủ**  
> Trợ lý không có agent loop/delegation tự do, không auto Web Research,  
> không tự tạo ảnh bằng tool trong lượt chat và không tự sửa trang.  
> Tác vụ Study/media ngoài lượt trợ lý có lifecycle riêng.  
> Không auto-retry model sau F5, không có durable Agent wait/resume.  
> API trả metadata/token/saved/done sau lưu; Study APIs gọi worker riêng khi người dùng chọn.  
> Mũi tên chỉ giao tiếp chính; nguồn/ảnh/context gates và storage được gom trong từng tầng.  
> Năng lực dùng chung không đồng nghĩa kế thừa quyền của Chat hoặc Agent.  
> Đây là kiến trúc trợ lý theo trang hiện hành, không phải toàn bộ sản phẩm Sổ tay hay mục tiêu chưa triển khai.  
> **Quan sát thực thi3.33**  
> turn-execution:v1: model/tool cùng execution UUID, lưu trace cùng receipt nguyên tử.  
> Replay không gọi AI/phát span mới. Log không có page key/nội dung, metric theo process.  
> public-run:v1 ở history/metadata/saved; ID saved turn khác execution trace ID.  
> Publication committed chỉ sau transaction thành công; không tạo AgentRun Chat.  
> execution-store:v1: exporter queue bounded -> PostgreSQL chung API/worker.  
> Admin-only summary/trace/ack + Settings; cảnh báo error-rate/p95 nội bộ.  
> Retention telemetry có audit; dropped/stale/unclosed không được xem là success.  
> Export best-effort, không log nội dung và không replay AI; legacy coverage còn mở.  
> Durable failure/cancel receipts tổng vẫn chưa hoàn tất.
