# CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI

## 1.1. Bối cảnh và vấn đề

Học liệu phục vụ một mục tiêu học tập thường phân tán trong văn bản, bảng tính, ảnh, tài liệu scan và nội dung nghe nhìn. Người học cần không chỉ tìm một đoạn có từ khóa, mà còn đối chiếu nhiều nguồn, nhận ra thông tin chưa đủ, và lựa chọn bước học tiếp theo phù hợp. Một câu trả lời trôi chảy không bảo đảm phản ánh đúng phiên bản tài liệu, đúng quyền truy cập hoặc đúng năng lực người học.

Đề tài xây dựng TheDocAI với tên hiện hành: **Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân**. Vấn đề được tiếp cận như một hệ thống phần mềm có vòng đời dữ liệu và thực thi, thay vì chỉ một giao diện gọi mô hình ngôn ngữ. Phân tích nguồn, phối hợp tác tử, kiểm chứng và quyết định được đặt trong các ranh giới có thể quan sát và kiểm thử.

## 1.2. Mục tiêu

Mục tiêu thứ nhất là tiếp nhận và tổ chức học liệu đa định dạng, tạo biểu diễn truy hồi có định danh và vị trí nguồn. Mục tiêu thứ hai là cung cấp Chat có căn cứ, Agent riêng có vòng lặp công cụ, và nhóm Agent có phân công công việc thật. Mục tiêu thứ ba là sử dụng quan sát học tập hợp lệ để đưa ra khuyến nghị có cấu trúc, có giải thích và thừa nhận mức độ không chắc chắn. Mục tiêu xuyên suốt là bảo vệ quyền, giới hạn tài nguyên và ngăn công bố kết quả không còn hợp lệ.

## 1.3. Phạm vi bàn giao

Sản phẩm gồm ứng dụng web, API và worker nền; quản lý workspace, học liệu và truy hồi; Chat; cấu hình/chạy Agent riêng và nhóm; Sổ tay với trợ lý theo trang; chức năng luyện tập và hồ sơ học tập; các hợp đồng công bố, nguồn, ngân sách và phê duyệt đã được nối vào từng nhánh. Bộ sơ đồ, mã kiểm thử và hướng dẫn triển khai được bàn giao cùng mã nguồn.

Không đưa tìm kiếm web, Nghiên cứu nội bộ, UI Đề xuất sửa Sổ tay, form thiết lập Hành trình học hoặc extensions đã loại khỏi phạm vi trở lại sản phẩm. Một số bảng/API tương thích còn trong mã nguồn để bảo toàn dữ liệu lịch sử; sự tồn tại đó không được trình bày là chức năng UI hiện hành. Không huấn luyện foundation model mới và không tuyên bố đạt chuẩn production/SLA hoặc đã chứng minh tăng điểm học tập bằng thử nghiệm đối chứng.

## 1.4. Đóng góp chính

Đóng góp của dự án nằm ở thiết kế bốn bề mặt tương tác với ranh giới rõ nhưng tái sử dụng năng lực; chuẩn hóa evidence và định vị nguồn; điều phối actor và task/attempt có trạng thái; phân biệt context với bằng chứng; cá nhân hóa dựa trên quan sát có nguồn; cùng các cơ chế kiểm quyền, budget, cancellation, approval và publication fence. Chất lượng mô hình nền là phụ thuộc bên ngoài, không được nhận là thành quả tự huấn luyện của nhóm.

## 1.5. Phương pháp thực hiện

Nhóm phân tích luồng nghiệp vụ, thiết kế schema/hợp đồng, hiện thực theo module, và dùng nhiều lớp kiểm thử: unit, integration trong DB QA tách biệt, browser với doubles, serving probe và một tập live provider. Báo cáo tổng hợp snapshot mã nguồn và receipt đến 26/11/2026. Kết quả ở những mốc khác nhau được ghi riêng, không gộp thành một thí nghiệm đồng nhất hoặc một tỷ lệ chính xác AI tổng quát.

# CHƯƠNG 2. CƠ SỞ KỸ THUẬT VÀ LỰA CHỌN THIẾT KẾ

## 2.1. RAG và bằng chứng

Retrieval-Augmented Generation bổ sung nguồn truy hồi vào đầu vào sinh câu trả lời. Trong TheDocAI, truy hồi chưa kết thúc trách nhiệm kiểm chứng: dữ kiện được biểu diễn thành Evidence có ID, hash, locator và scope; các claim của draft được kiểm trước công bố. Citation cần vừa định vị đúng vừa hỗ trợ đúng nội dung. Điểm tương đồng truy hồi không phải xác suất câu trả lời đúng.

Lexical hỗ trợ mã, tên, trường dữ liệu chính xác; vector hỗ trợ truy vấn gần nghĩa; hybrid kết hợp ứng viên, lọc quyền và có thể xếp hạng lại. Bảng và ảnh được giữ đặc trưng định vị thay vì coi mọi dữ liệu là một chuỗi chữ không cấu trúc. Khi hai nguồn xung đột, hệ thống cần phân biệt phiên bản thay thế có khai báo với xung đột chưa giải quyết.

## 2.2. Vòng lặp Agent và subagent

Vòng lặp Agent gồm nhận nhiệm vụ, chọn action, gọi công cụ được cấp, quan sát kết quả và tiếp tục hoặc kết thúc trong giới hạn. Model đề xuất hành động; runtime chịu trách nhiệm xác thực và thực thi. Một prompt yêu cầu đóng vai chuyên gia không đủ chứng minh có tác tử tự chủ.

Subagent là quan hệ caller giao nhiệm vụ cho child và nhận kết quả. Agent riêng của TheDocAI là actor có identity, cấu hình, context và history riêng; nó không bị đồng nhất với một child tạm thời. Khi tham gia nhóm, actor xử lý phần việc được giao trong ngữ cảnh và quyền tương ứng.

## 2.3. Agent team và workflow

Workflow hữu hạn tổ chức các vai trò theo kế hoạch/DAG đã kiểm. Agent team có lead, member độc lập, task list chia sẻ, dependency, claim và trao đổi có địa chỉ. Hai mô hình có thể dùng chung provider, tool và reviewer nhưng khác giao thức điều phối. Trong team, lead không giả lời thành viên và không phải điều khiển từng tool; thành viên tự hoàn thành task nhưng lead vẫn chịu trách nhiệm tổng hợp kết quả và xử lý phần chưa đạt.

## 2.4. Cá nhân hóa có căn cứ

Self-report, memory và kế hoạch do AI viết không tự trở thành mastery. Hồ sơ cần quan sát hợp lệ của đúng người học, phân biệt bài độc lập với có hỗ trợ, kiểm score và thời gian. Quyết định có cấu trúc thể hiện rationale, uncertainty và bước tiếp theo; thiếu dữ liệu thì ưu tiên chẩn đoán thay vì tạo tiến độ giả.

## 2.5. Nhất quán và khả năng truy vết

Transaction bảo vệ việc lưu các đối tượng phụ thuộc nhau. CAS chống ghi đè từ phiên bản cũ. Lease xác định quyền thực thi tạm thời; fence chặn worker cũ công bố muộn. Outbox lưu sự kiện cùng transaction để tách commit dữ liệu với phát sự kiện. Các kỹ thuật bổ sung cho nhau, không tạo cam kết mạng exactly once hay khôi phục tự động mọi nhánh.

## 2.6. Công trình liên quan và ranh giới vận dụng

Lewis và cộng sự kết hợp bộ sinh tham số với bộ nhớ truy hồi phi tham số trong RAG [P1]. TheDocAI vận dụng truy hồi trước khi sinh, không nhận đã tái huấn luyện hoặc tái lập benchmark của bài báo.

ReAct của Yao và cộng sự kết hợp lập luận với hành động để tương tác với nguồn bên ngoài [P2]. Dự án tham khảo mô hình hành động–quan sát, dùng action schema, tool registry và budget riêng, không công bố private reasoning.

AutoGen mô tả tác tử tùy biến và trao đổi để hoàn thành nhiệm vụ [P3]. Công trình giúp đối chiếu khái niệm cộng tác; runtime TheDocAI là hiện thực riêng, không dùng framework AutoGen.

# CHƯƠNG 3. PHÂN TÍCH YÊU CẦU VÀ NGHIỆP VỤ

## 3.1. Tác nhân sử dụng

Người dùng đăng nhập quản lý tài liệu và hội thoại trong workspace được phép, cấu hình Agent, tạo nhóm, hỏi theo nguồn, luyện tập và ghi chép. Thành viên workspace chịu ràng buộc membership và quyền tài nguyên. Quản trị có quyền xem chẩn đoán vận hành theo API được bảo vệ; quyền quản trị không được suy từ ID tài nguyên hoặc nội dung prompt.

Các AI actor là tác nhân thực thi trong hệ thống chứ không phải tài khoản người dùng mới. Chúng nhận quyền từ ngữ cảnh đã xác thực, không tự tạo quyền truy cập và không thay đổi người sở hữu nguồn.

## 3.2. Yêu cầu chức năng

:::table Nhóm yêu cầu chức năng trong phạm vi chốt
| Nhóm | Yêu cầu | Kết quả quan sát |
|---|---|---|
| Học liệu | Upload, xử lý, tìm kiếm, mở nguồn | Trạng thái Job và locator nguồn |
| Chat | Hỏi đáp theo ngữ cảnh/nguồn, Stop, đọc lại | Saved message, citation, terminal |
| Agent | Cấu hình, grant, actor loop | Run, step, usage, tool/evidence |
| Team | Lead phân công, member xử lý, tổng hợp | Task, attempt, dependency, kết quả |
| Sổ tay | Trang/luồng riêng, selection, chèn tường minh | Revision, turn pair, page lineage |
| Luyện tập | Nội dung luyện tập và quan sát hợp lệ | Attempt, rubric/source, trạng thái hỗ trợ |
| Quyết định | Khuyến nghị theo tín hiệu người học | Rationale, uncertainty, typed action |
| Tệp tạo | Xuất/xem theo đúng nơi phát sinh | Saved source và lineage kiểm lại |

## 3.3. Yêu cầu phi chức năng

Quyền truy cập được kiểm ở server trước khi đọc và trước công bố tại các đường nhạy cảm. Tác vụ AI bị giới hạn theo model, token, step và thời gian. UI phân biệt chưa chạy, đang chạy, lỗi, chờ và hoàn tất. Nhật ký/telemetry không đưa toàn bộ nội dung riêng vào log mặc định. Source bundle không kèm .env hoặc token; môi trường triển khai cần cấu hình bí mật riêng.

Không dùng một nhãn “hoàn tất” cho cả tình huống đã trả một phần có kiểm chứng và đã đạt mục tiêu người dùng. Cần xem outcome, terminal, publication và gap của kết quả. Khi nguồn thiếu hoặc provider lỗi, giữ lỗi thật và đưa hướng xử lý thích hợp.

## 3.4. Ca sử dụng trọng tâm

Ca hỏi chính sách: người dùng chọn nguồn, hỏi hạn mượn và mở citation. Ca thiếu dữ kiện: hỏi mức phạt chưa được quy định, kỳ vọng hệ thống không tự điền. Ca team: giao hai phần độc lập đọc yêu cầu và rà dữ liệu, quan sát task board rồi tổng hợp. Ca Sổ tay: hỏi về selection, nhận answer và chèn theo lệnh tường minh. Ca quyết định học: chưa có quan sát đủ mạnh thì đề xuất bước chẩn đoán, không tự tạo mastery.

## 3.5. Phạm vi giao diện cuối

Giao diện ưu tiên thao tác trực tiếp, ít nút trùng. Cấu hình nhóm mở trong không gian nhóm; tài liệu và tệp được đặt đúng phạm vi Agent/nhóm/trang. Trợ lý Sổ tay giữ chèn, sao chép và xuất thay cho quy trình proposal nhiều bước đã bỏ. Hành trình học thể hiện thông tin theo dõi thay vì đưa thêm form thiết lập trở lại. Báo cáo không dùng ảnh UI legacy làm đại diện cho bản frontend hiện hành.

# CHƯƠNG 4. KIẾN TRÚC VÀ THIẾT KẾ DỮ LIỆU

## 4.1. Kiến trúc triển khai

Frontend React/TypeScript chạy trong trình duyệt; bản đóng gói được Nginx phục vụ. FastAPI nhận HTTP/SSE, SQLAlchemy/Alembic quản lý PostgreSQL và schema. PostgreSQL/pgvector lưu nghiệp vụ và biểu diễn vector theo đường được cấu hình. Redis phục vụ các vai trò cache/concurrency hoặc broker/result tương ứng. Celery chạy ingest, media, summary và tác vụ nền. Object storage lưu bytes học liệu và artifact. Các adapter provider tách model khỏi luật nghiệp vụ.

Compose là đường dựng môi trường đầy đủ. Script backend cục bộ không thay việc khởi tạo DB/worker/frontend. Thay source không đồng nghĩa image đang chạy đã đổi; migration không tự restart worker; frontend build cần kiểm riêng với Vite dùng test. Bản bàn giao ghi rõ các lớp đã kiểm thay vì chỉ nói đã deploy.

![Kiến trúc hệ thống tổng thể, bản in rút gọn](assets/diagram_01_system.png)

## 4.2. Bốn bề mặt tương tác

Chat mặc định điều phối capability tiêu chuẩn hoặc bounded workflow. Agent riêng dùng independent actor runtime. Team dùng lead/member và shared SQL task store. Notebook dùng request adapter theo page/thread, không tạo Conversation Chat và không có delegation loop tự do. Bốn bề mặt dùng chung năng lực ở nơi được nối nhưng không dùng chung toàn bộ memory, context hoặc grants.

Các hình sau là bản in rút gọn đối chiếu với PUML canonical trong `docs/uml/surfaces/`. Bản đầy đủ và SVG được giữ trong gói source để tra từng thành phần, tránh thu hình quá nhỏ trên A4.

![Kiến trúc Chat mặc định, bản in rút gọn](assets/diagram_02_chat.png)

![Kiến trúc Agent riêng, bản in rút gọn](assets/diagram_03_personal.png)

![Kiến trúc nhóm Agent, bản in rút gọn](assets/diagram_04_team.png)

![Kiến trúc Trợ lý Sổ tay, bản in rút gọn](assets/diagram_05_notebook.png)

## 4.3. Workflow phân tích và quyết định

Workflow sử dụng typed plan, PlanValidator và DagScheduler với các biến thể P0-P3. Coordinator, Evidence, Critic và Learning Decision là các vai trò nghiệp vụ; không phải bốn AgentDefinition tùy biến của user. Từng biến thể có đường đi và giới hạn riêng. Nhánh đơn giản không bị buộc chạy mọi bước; nhánh có quyết định phải có hợp đồng đầu ra và tín hiệu phù hợp.

![Luồng Agent workflow, bản in rút gọn](assets/diagram_06_workflow.png)

## 4.4. Mô hình dữ liệu logic

User, session, workspace và membership xác định chủ thể/quyền. Document nối DocumentVersion, chunk và biểu diễn đa phương thức. Conversation nối Message và citation. AgentRun nối step, evidence, decision và sự kiện. Cấu hình Agent/Group có revision và quan hệ member. Team task/attempt có owner/assignee, trạng thái và lease. Learner goal/observation/mastery/decision giữ provenance học tập. Notebook thread/turn tách theo trang, với revision/hash và receipt.

## 4.5. Ngữ cảnh và memory

ContextService chọn bundle giới hạn từ lịch sử hợp lệ, không đưa mọi message vào model. Bundle có receipt theo nguồn và boundary hiện tại; publication kiểm lại để chống edit/xóa/rút quyền trong lúc xử lý. Memory cá nhân, Agent private memory và group public context có namespace khác nhau. Memory và skill giúp định hướng nhưng không tự thành evidence hoặc mastery.

## 4.6. Công cụ và quyền

Model chỉ được đề xuất action theo schema. Tool registry kiểm capability, grant, scope, risk và input/output. ID do model đưa không được tự mở rộng workspace. Công cụ có tác dụng phụ cần hợp đồng approval ở nhánh đã hỗ trợ; công cụ rủi ro chưa có hợp đồng bị chặn. Skill không tự cấp quyền.

## 4.7. Task store và song song

Task SQL là đơn vị phân công; attempt là lần thực hiện. Claim độc quyền và ràng buộc active attempt chống hai worker cùng công bố một task. Dependency quyết định task nào được chạy. Số worker không cố định hai mà phụ thuộc thành viên, task sẵn sàng và budget chung. Root input hiện hành 32.000 token không được nhân lên theo số member. Lead/review cần dung lượng riêng để tổng hợp và kiểm kết quả.

## 4.8. Publication và sự kiện

Draft chưa phải answer đã lưu. Reviewer kiểm claim/citation; finalizer hoặc adapter sở hữu transaction kiểm lại scope, branch, source và context rồi commit các bản ghi bắt buộc. Outbox hỗ trợ phát sự kiện sau commit, nhưng consumer vẫn cần dedup/sequence. Một progress event cũ không phải trạng thái active hiện tại.

## 4.9. Hủy, chờ và recovery

Stop đặt cancellation/fence và đóng đường xử lý khi có thể; không cam kết dừng compute ở provider bên ngoài. Root cancellation phải dọn child và claim. Reload chỉ đọc snapshot/events, không tự gửi lại lệnh có side effect. P3 checkpoint, actor wait và Notebook cancel có khả năng khác nhau; không tuyên bố durable execution toàn cục hoặc exactly-once recovery.

## 4.10. Quan sát vận hành

Run/step/event/usage giúp giải thích quá trình thực thi. Trace/metric và diagnostic API được bảo vệ không thay benchmark chất lượng. Telemetry best-effort có giới hạn queue và retention; sự kiện dropped/stale/unclosed không được coi là thành công. Log mặc định không cần chứa prompt hoặc dữ liệu riêng để chứng minh đã gọi tool.

## 4.11. Từ điển dữ liệu trọng tâm từ mã nguồn hiện hành

Cấu trúc dưới đây được trích từ khai báo ORM bằng bộ phân tích cú pháp Python, không kết nối hoặc sửa cơ sở dữ liệu. Chỉ các bảng trọng tâm được trình bày chi tiết; danh mục đầy đủ đi kèm gói báo cáo. Nullable được đọc từ khai báo hoặc annotation Mapped. Quan hệ logic trong JSON không được diễn giải thành khóa ngoại SQL. Đây là kiểm tra mã nguồn, không thay thế việc kiểm migration trên môi trường triển khai.

### 4.11.1. Định danh và workspace

**users**. Lớp `User`; nguồn `server/app/db/models.py`.

:::table Thuộc tính users
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| email | String(255) | Không | UNIQUE |
| password_hash | String(255) | Không | Không khai báo khóa riêng |
| full_name | String(255) | Không | Không khai báo khóa riêng |
| google_id | String(255) | Có | UNIQUE |
| avatar_url | String(500) | Không | Không khai báo khóa riêng |
| role_global | String(50) | Không | Không khai báo khóa riêng |
| is_active | Boolean | Không | Không khai báo khóa riêng |
| email_verified_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| created_by | UUID | Không | FK: users.id |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| last_login_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

**workspaces**. Lớp `Workspace`; nguồn `server/app/db/models.py`.

:::table Thuộc tính workspaces
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| name | String(255) | Không | Không khai báo khóa riêng |
| owner_id | UUID | Không | FK: users.id |
| plan | String(50) | Không | Không khai báo khóa riêng |
| answer_policy | String(20) | Không | Không khai báo khóa riêng |
| evidence_threshold | Float | Không | Không khai báo khóa riêng |
| allow_function_calling | Boolean | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

**workspace_users**. Lớp `WorkspaceUser`; nguồn `server/app/db/models.py`.

:::table Thuộc tính workspace_users
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| workspace_id | UUID | Không | PK; FK: workspaces.id |
| user_id | UUID | Không | PK; FK: users.id |
| role | String(20) | Không | Không khai báo khóa riêng |
| joined_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

### 4.11.2. Học liệu và biểu diễn đa phương thức

**documents**. Lớp `Document`; nguồn `server/app/db/models.py`.

:::table Thuộc tính documents
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK: workspaces.id |
| category_id | UUID | Không | FK: document_categories.id |
| title | String(500) | Không | Không khai báo khóa riêng |
| doc_type | String(50) | Không | Không khai báo khóa riêng |
| source | String(50) | Không | Không khai báo khóa riêng |
| status | String(20) | Không | Không khai báo khóa riêng |
| content_checksum_sha256 | String(64) | Không | Không khai báo khóa riêng |
| processing_progress | Integer | Không | Không khai báo khóa riêng |
| processing_step | String(500) | Không | Không khai báo khóa riêng |
| content_summary | Text | Không | Không khai báo khóa riêng |
| main_headings | ARRAY(String) | Không | Không khai báo khóa riêng |
| created_by | UUID | Không | FK: users.id |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_documents_workspace_status', 'workspace_id', 'status'); Index('idx_documents_category', 'category_id'); Index('uq_documents_active_workspace_checksum', 'workspace_id', 'content_checksum_sha256', unique=True, postgresql_where=sa_text("content_checksum_sha256 IS NOT NULL AND status NOT IN ('DELETED', 'ARCHIVED', 'FAILED').

**document_versions**. Lớp `DocumentVersion`; nguồn `server/app/db/models.py`.

:::table Thuộc tính document_versions
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| document_id | UUID | Không | FK: documents.id |
| version | Integer | Không | Không khai báo khóa riêng |
| original_file_key | String(500) | Không | Không khai báo khóa riêng |
| mime_type | String(100) | Không | Không khai báo khóa riêng |
| size_bytes | BigInteger | Không | Không khai báo khóa riêng |
| checksum_sha256 | String(64) | Không | Không khai báo khóa riêng |
| parser | String(50) | Không | Không khai báo khóa riêng |
| parse_method | String(20) | Không | Không khai báo khóa riêng |
| language_detected | String(10) | Không | Không khai báo khóa riêng |
| page_count | Integer | Không | Không khai báo khóa riêng |
| extracted_text_key | String(500) | Không | Không khai báo khóa riêng |
| extracted_md_key | String(500) | Không | Không khai báo khóa riêng |
| structured_json_key | String(500) | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('document_id', 'version', name='uq_document_version').

**chunks**. Lớp `Chunk`; nguồn `server/app/db/models.py`.

:::table Thuộc tính chunks
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| document_version_id | UUID | Không | FK: document_versions.id |
| chunk_index | Integer | Không | Không khai báo khóa riêng |
| content | Text | Không | Không khai báo khóa riêng |
| token_count | Integer | Không | Không khai báo khóa riêng |
| page_start | Integer | Không | Không khai báo khóa riêng |
| page_end | Integer | Không | Không khai báo khóa riêng |
| bbox_json | JSONB | Không | Không khai báo khóa riêng |
| section_title | String(500) | Không | Không khai báo khóa riêng |
| section_path | JSONB | Không | Không khai báo khóa riêng |
| timestamp_start | Float | Không | Không khai báo khóa riêng |
| timestamp_end | Float | Không | Không khai báo khóa riêng |
| parser | String(100) | Không | Không khai báo khóa riêng |
| source_metadata | JSONB | Không | Không khai báo khóa riêng |
| hash | String(64) | Không | Không khai báo khóa riêng |
| chunk_type | String(50) | Không | Không khai báo khóa riêng |
| entities | ARRAY(String) | Không | Không khai báo khóa riêng |
| topics | ARRAY(String) | Không | Không khai báo khóa riêng |
| summary | String(500) | Không | Không khai báo khóa riêng |
| importance_score | Float | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('document_version_id', 'chunk_index', name='uq_chunk_index'); Index('idx_chunks_doc_version', 'document_version_id'); Index('idx_chunks_fts_simple', sa_text("to_tsvector('simple'::regconfig, COALESCE(content, ''::text).

**multimodal_assets**. Lớp `MultimodalAsset`; nguồn `server/app/db/models.py`.

:::table Thuộc tính multimodal_assets
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| document_version_id | UUID | Không | FK: document_versions.id |
| parent_chunk_id | UUID | Không | FK: chunks.id |
| asset_key | String(160) | Không | Không khai báo khóa riêng |
| modality | String(20) | Không | Không khai báo khóa riêng |
| object_key | String(500) | Không | Không khai báo khóa riêng |
| mime_type | String(100) | Không | Không khai báo khóa riêng |
| search_text | Text | Không | Không khai báo khóa riêng |
| locator_json | JSONB | Không | Không khai báo khóa riêng |
| source_metadata | JSONB | Không | Không khai báo khóa riêng |
| content_hash | String(64) | Không | Không khai báo khóa riêng |
| status | String(20) | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('document_version_id', 'asset_key', name='uq_multimodal_asset_version_key'); Index('idx_multimodal_assets_version_modality', 'document_version_id', 'modality'); Index('idx_multimodal_assets_parent_chunk', 'parent_chunk_id').

### 4.11.3. Hội thoại và thực thi

**conversations**. Lớp `Conversation`; nguồn `server/app/db/models.py`.

:::table Thuộc tính conversations
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK: workspaces.id |
| title | String(500) | Không | Không khai báo khóa riêng |
| created_by | UUID | Không | FK: users.id |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| deleted_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| is_pinned | Boolean | Không | Không khai báo khóa riêng |
| is_archived | Boolean | Không | Không khai báo khóa riêng |
| note | Text | Có | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_conversations_workspace', 'workspace_id'); UniqueConstraint('id', 'workspace_id', name='uq_conversations_id_workspace').

**messages**. Lớp `Message`; nguồn `server/app/db/models.py`.

:::table Thuộc tính messages
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| conversation_id | UUID | Không | FK: conversations.id |
| role | String(20) | Không | Không khai báo khóa riêng |
| content | Text | Không | Không khai báo khóa riêng |
| provider | String(50) | Không | Không khai báo khóa riêng |
| model | String(100) | Không | Không khai báo khóa riêng |
| prompt_tokens | Integer | Không | Không khai báo khóa riêng |
| completion_tokens | Integer | Không | Không khai báo khóa riêng |
| latency_ms | Integer | Không | Không khai báo khóa riêng |
| policy_mode | String(20) | Không | Không khai báo khóa riêng |
| best_retrieval_score | Float | Không | Không khai báo khóa riêng |
| fallback_used | Boolean | Không | Không khai báo khóa riêng |
| attached_image | Text | Có | Không khai báo khóa riêng |
| message_metadata | 'metadata' | Không | Không khai báo khóa riêng |
| created_by | UUID | Không | FK: users.id |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_messages_conversation', 'conversation_id'); Index('idx_messages_created_by', 'created_by').

**agent_runs**. Lớp `AgentRun`; nguồn `server/app/db/models.py`.

:::table Thuộc tính agent_runs
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK: workspaces.id |
| user_id | UUID | Không | FK: users.id |
| conversation_id | UUID | Không | FK: conversations.id |
| request_message_id | UUID | Không | FK: messages.id |
| response_message_id | UUID | Không | FK: messages.id |
| goal | Text | Không | Không khai báo khóa riêng |
| route | String(30) | Không | Không khai báo khóa riêng |
| variant | String(20) | Không | Không khai báo khóa riêng |
| status | String(30) | Không | Không khai báo khóa riêng |
| workflow_version | String(100) | Không | Không khai báo khóa riêng |
| state_version | Integer | Không | Không khai báo khóa riêng |
| event_sequence | Integer | Không | Không khai báo khóa riêng |
| state_json | JSONB | Không | Không khai báo khóa riêng |
| plan_json | JSONB | Không | Không khai báo khóa riêng |
| budget_json | JSONB | Không | Không khai báo khóa riêng |
| provenance_json | JSONB | Không | Không khai báo khóa riêng |
| trace_id | String(100) | Không | Không khai báo khóa riêng |
| error_code | String(100) | Không | Không khai báo khóa riêng |
| recovery_lease_owner | String(160) | Không | Không khai báo khóa riêng |
| recovery_lease_token | UUID | Không | Không khai báo khóa riêng |
| recovery_lease_expires_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| recovery_heartbeat_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| completed_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_agent_runs_workspace_created', 'workspace_id', 'created_at'); Index('idx_agent_runs_user_status', 'user_id', 'status'); Index('idx_agent_runs_conversation', 'conversation_id'); Index('idx_agent_runs_response_message', 'response_message_id', unique=True); Index('idx_agent_runs_recovery_lease', 'status', 'recovery_lease_expires_at').

**agent_steps**. Lớp `AgentStep`; nguồn `server/app/db/models.py`.

:::table Thuộc tính agent_steps
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK: agent_runs.id |
| step_key | String(160) | Không | Không khai báo khóa riêng |
| sequence | Integer | Không | Không khai báo khóa riêng |
| agent | String(100) | Không | Không khai báo khóa riêng |
| objective | Text | Không | Không khai báo khóa riêng |
| status | String(30) | Không | Không khai báo khóa riêng |
| attempt | Integer | Không | Không khai báo khóa riêng |
| input_summary | Text | Không | Không khai báo khóa riêng |
| output_summary | Text | Không | Không khai báo khóa riêng |
| confidence | Float | Không | Không khai báo khóa riêng |
| provider_used | String(50) | Không | Không khai báo khóa riêng |
| model_used | String(160) | Không | Không khai báo khóa riêng |
| input_tokens | Integer | Không | Không khai báo khóa riêng |
| output_tokens | Integer | Không | Không khai báo khóa riêng |
| cost_usd | Numeric(12, 6) | Không | Không khai báo khóa riêng |
| retry_count | Integer | Không | Không khai báo khóa riêng |
| lease_owner | String(160) | Không | Không khai báo khóa riêng |
| lease_token | UUID | Không | Không khai báo khóa riêng |
| lease_expires_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| heartbeat_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| error_code | String(100) | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| started_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| completed_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('run_id', 'step_key', 'attempt', name='uq_agent_step_attempt'); Index('idx_agent_steps_run_sequence', 'run_id', 'sequence'); Index('idx_agent_steps_lease', 'status', 'lease_expires_at').

**agent_evidence**. Lớp `AgentEvidence`; nguồn `server/app/db/models.py`.

:::table Thuộc tính agent_evidence
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK: agent_runs.id |
| source_type | String(30) | Không | Không khai báo khóa riêng |
| modality | String(20) | Không | Không khai báo khóa riêng |
| document_id | UUID | Không | FK: documents.id |
| chunk_id | UUID | Không | FK: chunks.id |
| artifact_id | UUID | Không | Không khai báo khóa riêng |
| title | String(500) | Không | Không khai báo khóa riêng |
| excerpt | Text | Không | Không khai báo khóa riêng |
| locator_json | JSONB | Không | Không khai báo khóa riêng |
| retrieval_score | Float | Không | Không khai báo khóa riêng |
| rerank_score | Float | Không | Không khai báo khóa riêng |
| provenance_json | JSONB | Không | Không khai báo khóa riêng |
| content_hash | String(64) | Không | Không khai báo khóa riêng |
| access_scope | String(160) | Không | Không khai báo khóa riêng |
| tool_name | String(120) | Không | Không khai báo khóa riêng |
| tool_version | String(50) | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_agent_evidence_run', 'run_id'); Index('idx_agent_evidence_document_chunk', 'document_id', 'chunk_id'); Index('idx_agent_evidence_content_hash', 'run_id', 'content_hash').

**agent_decisions**. Lớp `AgentDecision`; nguồn `server/app/db/models.py`.

:::table Thuộc tính agent_decisions
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| run_id | UUID | Không | FK: agent_runs.id |
| step_id | UUID | Không | FK: agent_steps.id |
| decision_type | String(50) | Không | Không khai báo khóa riêng |
| options_json | JSONB | Không | Không khai báo khóa riêng |
| selected_option | String(50) | Không | Không khai báo khóa riêng |
| rationale_summary | Text | Không | Không khai báo khóa riêng |
| confidence | Float | Không | Không khai báo khóa riêng |
| evidence_ids | ARRAY(UUID) | Không | Không khai báo khóa riêng |
| approval_required | Boolean | Không | Không khai báo khóa riêng |
| status | String(30) | Không | Không khai báo khóa riêng |
| idempotency_key | String(64) | Không | UNIQUE |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_agent_decisions_run', 'run_id', 'created_at').

### 4.11.4. Cấu hình tác tử và cộng tác

**agent_definitions**. Lớp `AgentDefinition`; nguồn `server/app/db/models.py`.

:::table Thuộc tính agent_definitions
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| workspace_id | UUID | Không | FK: workspaces.id |
| owner_id | UUID | Không | FK: users.id |
| name | String(100) | Không | Không khai báo khóa riêng |
| description | String(1000) | Không | Không khai báo khóa riêng |
| icon | String(30) | Không | Không khai báo khóa riêng |
| appearance_json | JSONB | Không | Không khai báo khóa riêng |
| status | String(20) | Không | Không khai báo khóa riêng |
| current_revision | Integer | Không | Không khai báo khóa riêng |
| config_json | JSONB | Không | Không khai báo khóa riêng |
| cloned_from_id | UUID | Không | Không khai báo khóa riêng |
| cloned_from_revision | Integer | Không | Không khai báo khóa riêng |
| deleted_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('id', 'workspace_id', name='uq_agent_definitions_id_workspace'); CheckConstraint("status IN ('enabled','disabled'); CheckConstraint('current_revision >= 1', name='ck_agent_definition_revision'); Index('idx_agent_definitions_owner_scope', 'owner_id', 'workspace_id', 'deleted_at', 'updated_at').

**conversation_agent_groups**. Lớp `ConversationAgentGroup`; nguồn `server/app/db/models.py`.

:::table Thuộc tính conversation_agent_groups
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| conversation_id | UUID | Không | PK |
| workspace_id | UUID | Không | Không khai báo khóa riêng |
| owner_id | UUID | Không | FK: users.id |
| revision | Integer | Không | Không khai báo khóa riêng |
| config_json | JSONB | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: CheckConstraint('revision >= 1', name='ck_agent_group_revision'); Index('idx_agent_groups_owner', 'workspace_id', 'owner_id').

**conversation_agent_memberships**. Lớp `ConversationAgentMembership`; nguồn `server/app/db/models.py`.

:::table Thuộc tính conversation_agent_memberships
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| conversation_id | UUID | Không | Không khai báo khóa riêng |
| agent_id | UUID | Không | Không khai báo khóa riêng |
| workspace_id | UUID | Không | Không khai báo khóa riêng |
| status | String(20) | Không | Không khai báo khóa riêng |
| version | Integer | Không | Không khai báo khóa riêng |
| added_by | UUID | Không | FK: users.id |
| added_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('conversation_id', 'agent_id', name='uq_conversation_agent_membership'); CheckConstraint("status IN ('active','removed'); CheckConstraint('version >= 1', name='ck_conversation_agent_version'); Index('idx_conversation_agents_scope', 'workspace_id', 'conversation_id', 'status').

**agent_team_tasks**. Lớp `AgentTeamTask`; nguồn `server/app/db/team_task_models.py`.

:::table Thuộc tính agent_team_tasks
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | PGUUID | Không | PK |
| root_run_id | PGUUID | Không | FK: agent_runs.id |
| task_key | String(40) | Có | Không khai báo khóa riêng |
| requester_id | PGUUID | Không | Không khai báo khóa riêng |
| requested_assignee_id | PGUUID | Có | Không khai báo khóa riêng |
| assignee_id | PGUUID | Có | Không khai báo khóa riêng |
| title | String(160) | Không | Không khai báo khóa riêng |
| goal | Text | Không | Không khai báo khóa riêng |
| expected_output | String(1000) | Không | Không khai báo khóa riêng |
| depends_on | ARRAY(PGUUID) | Không | Không khai báo khóa riêng |
| status | String(20) | Không | Không khai báo khóa riêng |
| phase | String(24) | Không | Không khai báo khóa riêng |
| reason | String(64) | Có | Không khai báo khóa riêng |
| result_exchange_id | PGUUID | Có | Không khai báo khóa riêng |
| result_event_id | PGUUID | Có | Không khai báo khóa riêng |
| revision | Integer | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| completed_at | DateTime(timezone=True) | Có | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('root_run_id', 'task_key', name='uq_agent_team_task_key'); Index('idx_agent_team_tasks_root', 'root_run_id', 'created_at', 'id'); CheckConstraint("status IN ('queued','running','completed','waiting_human','deferred','blocked','failed','cancelled','interrupted'); CheckConstraint('revision >= 1 AND cardinality(depends_on); CheckConstraint("status != 'completed' OR (result_exchange_id IS NOT NULL AND result_event_id IS NOT NULL).

**agent_team_task_attempts**. Lớp `AgentTeamTaskAttempt`; nguồn `server/app/db/team_task_models.py`.

:::table Thuộc tính agent_team_task_attempts
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | PGUUID | Không | PK |
| task_id | PGUUID | Không | FK: agent_team_tasks.id |
| actor_run_id | PGUUID | Không | FK: agent_runs.id |
| attempt | Integer | Không | Không khai báo khóa riêng |
| lease_token | PGUUID | Không | UNIQUE |
| lease_expires_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| heartbeat_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| status | String(20) | Không | Không khai báo khóa riêng |
| started_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| completed_at | DateTime(timezone=True) | Có | Không khai báo khóa riêng |
| error_code | String(64) | Có | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('task_id', 'attempt', name='uq_agent_team_attempt'); UniqueConstraint('actor_run_id', name='uq_agent_team_attempt_actor'); Index('uq_agent_team_active_attempt', 'task_id', unique=True, postgresql_where=text("status = 'active'"); Index('idx_agent_team_attempt_lease', 'status', 'lease_expires_at'); CheckConstraint('attempt >= 1', name='ck_team_attempt_number'); CheckConstraint("status IN ('active','completed','waiting_human','deferred','failed','cancelled','interrupted').

### 4.11.5. Hồ sơ và quan sát học tập

**learning_goals**. Lớp `LearningGoal`; nguồn `server/app/db/models.py`.

:::table Thuộc tính learning_goals
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK: users.id |
| workspace_id | UUID | Không | FK: workspaces.id |
| title | String(500) | Không | Không khai báo khóa riêng |
| target_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| available_minutes_per_day | Integer | Không | Không khai báo khóa riêng |
| status | String(30) | Không | Không khai báo khóa riêng |
| constraints_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_learning_goals_scope_status', 'user_id', 'workspace_id', 'status').

**learning_observations**. Lớp `LearningObservation`; nguồn `server/app/db/models.py`.

:::table Thuộc tính learning_observations
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK: users.id |
| workspace_id | UUID | Không | FK: workspaces.id |
| concept_id | UUID | Không | FK: learning_concepts.id |
| source_type | String(50) | Không | Không khai báo khóa riêng |
| source_id | UUID | Không | Không khai báo khóa riêng |
| idempotency_key | String(180) | Không | Không khai báo khóa riêng |
| score | Float | Không | Không khai báo khóa riêng |
| weight | Float | Không | Không khai báo khóa riêng |
| evidence_json | JSONB | Không | Không khai báo khóa riêng |
| metadata_json | JSONB | Không | Không khai báo khóa riêng |
| observed_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('idx_learning_observations_scope_time', 'user_id', 'workspace_id', 'observed_at'); Index('idx_learning_observations_scope_source', 'user_id', 'workspace_id', 'source_id', postgresql_where=sa_text('source_id IS NOT NULL'); Index('idx_learning_observations_concept', 'concept_id', 'observed_at'); Index('uq_learning_observations_idempotency', 'idempotency_key', unique=True, postgresql_where=sa_text('idempotency_key IS NOT NULL').

**learner_mastery**. Lớp `LearnerMastery`; nguồn `server/app/db/models.py`.

:::table Thuộc tính learner_mastery
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | UUID | Không | PK |
| user_id | UUID | Không | FK: users.id |
| workspace_id | UUID | Không | FK: workspaces.id |
| concept_id | UUID | Không | FK: learning_concepts.id |
| mastery | Float | Không | Không khai báo khóa riêng |
| confidence | Float | Không | Không khai báo khóa riêng |
| attempts_count | Integer | Không | Không khai báo khóa riêng |
| correct_count | Integer | Không | Không khai báo khóa riêng |
| last_observed_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| next_review_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| algorithm_version | String(100) | Không | Không khai báo khóa riêng |
| source_summary_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('user_id', 'workspace_id', 'concept_id', name='uq_learner_mastery_scope_concept'); Index('idx_learner_mastery_scope', 'user_id', 'workspace_id', 'mastery').

### 4.11.6. Sổ tay, neo và hội thoại theo trang

**notebook_assistant_threads**. Lớp `NotebookAssistantThread`; nguồn `server/app/db/notebook_assistant_models.py`.

:::table Thuộc tính notebook_assistant_threads
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | PGUUID | Không | PK |
| owner_id | PGUUID | Không | FK: users.id |
| workspace_id | PGUUID | Không | FK: workspaces.id |
| page_key | String(42) | Không | Không khai báo khóa riêng |
| is_default | Boolean | Không | Không khai báo khóa riêng |
| title | String(120) | Không | Không khai báo khóa riêng |
| revision | BigInteger | Không | Không khai báo khóa riêng |
| reset_revision | BigInteger | Không | Không khai báo khóa riêng |
| page_hash | String(64) | Có | Không khai báo khóa riêng |
| summary_json | JSONB | Không | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |
| updated_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: Index('uq_notebook_assistant_default', 'owner_id', 'workspace_id', 'page_key', unique=True, postgresql_where=text('is_default'); Index('idx_notebook_assistant_page', 'owner_id', 'workspace_id', 'page_key', 'created_at', 'id'); CheckConstraint('revision >= 0 AND reset_revision >= 0 AND reset_revision <= revision', name='ck_notebook_assistant_revision').

**notebook_assistant_turns**. Lớp `NotebookAssistantTurn`; nguồn `server/app/db/notebook_assistant_models.py`.

:::table Thuộc tính notebook_assistant_turns
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | PGUUID | Không | PK |
| user_message_id | PGUUID | Không | Không khai báo khóa riêng |
| thread_id | PGUUID | Không | FK: notebook_assistant_threads.id |
| revision | BigInteger | Không | Không khai báo khóa riêng |
| idempotency_hash | String(64) | Không | Không khai báo khóa riêng |
| request_hash | String(64) | Không | Không khai báo khóa riêng |
| question | Text | Có | Không khai báo khóa riêng |
| answer | Text | Có | Không khai báo khóa riêng |
| page_hash | String(64) | Không | Không khai báo khóa riêng |
| model | String(200) | Không | Không khai báo khóa riêng |
| provider | String(200) | Không | Không khai báo khóa riêng |
| evidence_json | JSONB | Không | Không khai báo khóa riêng |
| attached_image | Text | Có | Không khai báo khóa riêng |
| attachment_hash | String(64) | Có | Không khai báo khóa riêng |
| created_at | DateTime(timezone=True) | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('thread_id', 'idempotency_hash', name='uq_notebook_assistant_idempotency'); UniqueConstraint('thread_id', 'revision', name='uq_notebook_assistant_turn_revision'); CheckConstraint('revision > 0', name='ck_notebook_assistant_turn_revision'); CheckConstraint('(question IS NULL AND answer IS NULL).

**notebook_page_states**. Lớp `NotebookPageState`; nguồn `server/app/db/notebook_assistant_models.py`.

:::table Thuộc tính notebook_page_states
| Thuộc tính | Kiểu khai báo | NULL | Khóa / tham chiếu |
|---|---|---|---|
| id | PGUUID | Không | PK |
| owner_id | PGUUID | Không | FK: users.id |
| workspace_id | PGUUID | Không | FK: workspaces.id |
| page_key | String(42) | Không | Không khai báo khóa riêng |
| revision | Integer | Không | Không khai báo khóa riêng |
| page_hash | String(64) | Không | Không khai báo khóa riêng |
| anchors_json | JSONB | Không | Không khai báo khóa riêng |
| promotion_json | JSONB | Không | Không khai báo khóa riêng |

Ràng buộc khai báo: UniqueConstraint('owner_id', 'workspace_id', 'page_key', name='uq_notebook_page_state').

Danh mục trích xuất có 78 bảng ORM trong các module đã khảo sát; 24 bảng trọng tâm có từ điển chi tiết ở trên. Con số này là số khai báo đọc được, không phải tuyên bố về số bảng đang có trong database người dùng.



# CHƯƠNG 5. HIỆN THỰC CÁC LUỒNG TRỌNG TÂM

## 5.1. Ingestion đa phương thức

Sau upload, worker chọn parser phù hợp: text/PDF/DOCX, bảng tính, OCR ảnh/scan hoặc ASR cho nghe nhìn theo cấu hình. Metadata về phiên bản, locator, hash và trạng thái được giữ cho truy hồi. Upload xong chưa đủ READY; lỗi parser/provider được giữ thành trạng thái lỗi. Bảng cần sheet/ô/header; ảnh cần vùng/trang và observation; audio cần time range. Những biểu diễn này được nối về nguồn canonical thay vì tạo câu trả lời không thể truy vết.

## 5.2. Chat

UI gửi request với user session, workspace, room, model, nguồn và attachment. Admission kiểm quyền, input và giới hạn. Pipeline chọn standard hoặc workflow, lấy context phù hợp, truy hồi evidence và sinh draft. Policy/reviewer kiểm trước lưu. Metadata/token/saved/done theo từng nhánh giúp frontend hòa giải với dữ liệu đã commit. Edit và Stop dùng branch/callback fences, không để kết quả cũ ghi vào room mới.

## 5.3. Agent riêng

Runtime nạp snapshot cấu hình/revision và lịch sử hợp scope. Model chọn action; tool được kiểm trước dispatch, output trở lại history; finish đi qua review/publication. Budget tính cả generation, tool/model liên quan và reviewer. Provider usage được ghi kể cả khi vượt estimate và kết thúc lỗi. Kết quả actor có danh tính và step thực, không phải ChatPipeline đổi system prompt rồi nhận là đã có vòng lặp.

## 5.4. Nhóm Agent

Lead nhận mục tiêu và tạo task cụ thể cho member. Scheduler kiểm dependency/capacity, claim attempt rồi member tự chạy actor loop. Result exchange có author/task/run; lead chỉ tổng hợp công việc thực sự nhận được. Tab Nhiệm vụ trình bày yêu cầu, phân công, dependency/attempt, sự kiện và kết quả. Câu trả lời có @ chỉ người tham gia nhưng không biến một mention thành bằng chứng đã delegate thành công.

Sửa lỗi lease bổ sung khả năng xin mở rộng input của worker từ phần root còn tự do, trong khi giữ phần dành lead và worker khác. Nhờ đó reviewer không bị từ chối chỉ vì estimate ban đầu nhỏ khi root vẫn còn dung lượng; ngược lại không cho chi vượt root để che lỗi budget. Các test có cả admission thành công và từ chối khi thiếu capacity.

## 5.5. Trợ lý Sổ tay

Adapter theo owner/workspace/page/thread kiểm revision, idempotency và page state. Context gồm trang/selection/history đúng luồng; nguồn được chọn và ảnh upload đi qua evidence/vision riêng. Sau review, lưu cặp hỏi/đáp nguyên tử cùng receipt/hash. Chèn vào trang là thao tác người dùng riêng, kiểm lại nội dung đã đổi. Neo hỗ trợ định vị đoạn, không tự sửa tài liệu. API proposal legacy không được nối trở lại UI đã bỏ.

## 5.6. Quyết định học tập

Profile service lọc quan sát không hợp lệ, không biến score sai kiểu hoặc timestamp tương lai thành mastery. Assisted attempt được phân biệt. Learning Decision dùng mục tiêu, tín hiệu, confidence và giới hạn thời gian để đề nghị bước tiếp theo. Khi thiếu dữ liệu, khuyến nghị chẩn đoán ngắn thay vì khẳng định trình độ. Journey thể hiện tiến trình; đổi review counter không đồng nghĩa học liệu mới, mục tiêu cùng nghĩa không tạo lịch sử trùng tùy tiện.

## 5.7. Tệp và lineage

Tệp native từ answer đã lưu được tạo bởi service xuất an toàn theo loại hỗ trợ. Lineage nối Chat message, Agent room hoặc Notebook page/thread/turn. List/preview/download kiểm quyền và source còn hợp lệ. Không thực thi script do model viết để tạo file; không xuất thông báo lỗi như một artifact học thuật hoàn chỉnh.

## 5.8. Bảo vệ dữ liệu

Session revoke/expiry, membership, resource ACL, source hash/version và publication recheck tạo nhiều lớp bảo vệ. Prompt injection trong học liệu vẫn là dữ liệu không tin cậy. Approval gắn scope/payload/source/TTL; thay payload làm duyệt cũ hết hiệu lực. Các cơ chế giảm rủi ro nhưng không là chứng nhận bảo mật tuyệt đối.

## 5.9. Giao diện sản phẩm hiện hành

![Kho học liệu demo đa định dạng](assets/01_sources.png)

Ảnh từ FE triển khai local; tài liệu thiết kế tổng hợp, không phải dữ liệu thư viện thật.

![Chat và câu trả lời theo nguồn đã lưu](assets/02_chat.png)

Hiển thị kết quả đã lưu trong workspace demo; đây không phải ảnh mô phỏng UI.

![Hội thoại Agent DataDesigner](assets/03_agent.png)

Agent có danh tính và room riêng; trạng thái hiển thị phản ánh dữ liệu tại thời điểm chụp.

![Nhóm Agent và hồ sơ nhiệm vụ](assets/04_team.png)

Tab nhiệm vụ của hai lượt đã chạy; lead giao việc và thành viên trả kết quả trong hội thoại thật.

![Sổ tay và trợ lý theo trang Library Mini](assets/05_notebook.png)

Trang tổng hợp và answer theo nguồn đã lưu; mở lịch sử không gửi một yêu cầu model mới.

![Không gian học tập và tài liệu tự luyện](assets/06_learning.png)

Kế hoạch/bài tự luyện thủ công là tài liệu chuẩn bị, không phải quan sát đã hoàn thành.

![Quyết định học tập khi hồ sơ chưa có quan sát](assets/07_decision.png)

Workflow đề nghị diagnostic_quiz năm phút với profile_confidence bằng không, không tự tạo điểm hoặc mastery.



## 5.10. Đặc tả danh mục API trọng tâm

Danh mục sau được trích trực tiếp từ decorator router trong mã nguồn, cộng tiền tố `/api/v1` của ứng dụng. Tên hàm và mô tả là định danh triển khai, không phải xác nhận đã gọi thành công mọi endpoint. API tương thích đã bỏ khỏi UI được ghi riêng về phạm vi ở Chương 3. Không suy GET metadata là quyền đọc mọi nội dung.

### 5.10.1. Nhóm auth

:::table API auth
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| GET | /api/v1/auth/google/login | Start Google login flow. Also requests Cloud Code scopes for account linking. |
| GET | /api/v1/auth/google/callback | Handle Google login callback, issue app JWT, and link Cloud Code account if possible. |
| POST | /api/v1/auth/google/exchange | Consume a short-lived OAuth code; application tokens never appear in URLs. |
| POST | /api/v1/auth/register | Register a new user account. |
| POST | /api/v1/auth/login | Authenticate user and issue tokens. |
| POST | /api/v1/auth/refresh | Refresh access token using refresh token. |
| POST | /api/v1/auth/logout | Logout user and invalidate refresh token. |
| POST | /api/v1/auth/otp/request | Request OTP for email verification. |
| POST | /api/v1/auth/otp/verify | Verify OTP code. |
| POST | /api/v1/auth/forgot-password | Reset password using OTP verification. |
| POST | /api/v1/auth/change-password | Change password for authenticated user. |
| GET | /api/v1/auth/me | Get current authenticated user information. |
| GET | /api/v1/auth/recent-activity | Return recent persisted events visible to the authenticated user. |

### 5.10.2. Nhóm workspaces

:::table API workspaces
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| POST | /api/v1/workspaces | Create a new workspace. Creator becomes OWNER. |
| GET | /api/v1/workspaces | List all workspaces where current user is a member. |
| GET | /api/v1/workspaces/{workspace_id} | Get workspace details. User must be a member. |
| GET | /api/v1/workspaces/{workspace_id}/overview | Return aggregate counts that connect a workspace to its learning areas. |
| PUT | /api/v1/workspaces/{workspace_id} | Update workspace settings. Only OWNER can update. |
| DELETE | /api/v1/workspaces/{workspace_id} | Delete workspace. Only OWNER can delete. |
| POST | /api/v1/workspaces/{workspace_id}/leave | Leave a workspace. Owners must transfer ownership or delete it instead. |
| POST | /api/v1/workspaces/{workspace_id}/members | Add a member to workspace. Only OWNER can add members. |
| DELETE | /api/v1/workspaces/{workspace_id}/members/{user_id} | Remove a member from workspace. Only OWNER can remove members. |
| PUT | /api/v1/workspaces/{workspace_id}/members/{user_id} | Update member's role. Only OWNER can update roles. |
| GET | /api/v1/workspaces/{workspace_id}/members | List all members of a workspace. |
| POST | /api/v1/workspaces/{workspace_id}/documents/presigned-upload | Get a presigned URL to upload a document directly from the browser to MinIO. |
| POST | /api/v1/workspaces/{workspace_id}/documents/upload | Upload a document to a workspace. |
| GET | /api/v1/workspaces/{workspace_id}/documents | List documents in workspace with filters. |

### 5.10.3. Nhóm documents

:::table API documents
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| POST | /api/v1/documents/upload | Upload a document file. |
| POST | /api/v1/documents/upload-url | Upload document from URL. |
| GET | /api/v1/documents | List documents in workspace with filters. |
| GET | /api/v1/documents/{document_id} | Get document details with versions. |
| PATCH | /api/v1/documents/{document_id}/title | Update the display title; workspace membership and write access required. |
| POST | /api/v1/documents/{document_id}/presigned-confirm | Confirm a presigned upload and enqueue the processing job. |
| DELETE | /api/v1/documents/{document_id} | Delete document permanently (hard delete: DB + VectorDB). |
| POST | /api/v1/documents/{document_id}/archive | Archive document — hide from list and chat but keep data. |
| POST | /api/v1/documents/{document_id}/restore | Restore archived document back to READY status. |
| POST | /api/v1/documents/{document_id}/reindex | Re-index document (creates new version). |
| POST | /api/v1/documents/{document_id}/retry-enrichment | Retry only Graph RAG enrichment for a searchable READY_BASIC document. |
| GET | /api/v1/documents/{document_id}/versions | Get all versions of a document. |
| GET | /api/v1/documents/{document_id}/chunks | Get chunks for document. |
| GET | /api/v1/documents/{document_id}/text | Get the full extracted text content of a document. |
| GET | /api/v1/documents/{document_id}/download | Download the original uploaded file for viewing/rendering. |

### 5.10.4. Nhóm chat

:::table API chat
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| GET | /api/v1/chat/capabilities | Read-only wiring catalog; does not disclose private config or grant tools. |
| POST | /api/v1/chat/workspaces/{workspace_id}/conversations | Create a new conversation in a workspace. |
| GET | /api/v1/chat/workspaces/{workspace_id}/conversations | List conversations in a workspace. |
| GET | /api/v1/chat/conversations/{conversation_id} | Get a conversation by ID. |
| PUT | /api/v1/chat/conversations/{conversation_id} | Update a conversation. |
| POST | /api/v1/chat/conversations/bulk-delete | Delete up to 100 conversations after validating every requested item. |
| DELETE | /api/v1/chat/conversations/{conversation_id} | Delete a conversation (soft delete by default). |
| PUT | /api/v1/chat/conversations/{conversation_id}/pin | Toggle the pin status of a conversation. |
| PUT | /api/v1/chat/conversations/{conversation_id}/archive | Toggle the archive status of a conversation. |
| PUT | /api/v1/chat/conversations/{conversation_id}/note | Update the note of a conversation. |
| GET | /api/v1/chat/conversations/{conversation_id}/messages | Get messages in a conversation. Set include_citations=false for faster loading. |
| GET | /api/v1/chat/messages/{message_id}/citations | Get citations for a specific message (lazy loading). |
| PUT | /api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit | Rollback from a user message and stream a fresh response. |
| POST | /api/v1/chat/conversations/{conversation_id}/messages | Send a message and get RAG response. |
| POST | /api/v1/chat/stream | Streaming RAG query with SSE |
| GET | /api/v1/chat/workspace/{workspace_id}/images | Get all images in a workspace |
| GET | /api/v1/chat/conversations/{conversation_id}/stats | Get statistics for a conversation. |
| GET | /api/v1/chat/workspaces/{workspace_id}/search-messages | Search messages across all conversations in a workspace. |

### 5.10.5. Nhóm agents

:::table API agents
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/recall | recall_memory |
| GET | /api/v1/agents/memory/{scope_kind}/{scope_id} | list_memory |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id} | create_memory |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/review | review_memory |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/merge | merge_memories |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/restore | restore_memory |
| POST | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/undo-merge | undo_memory_merge |
| GET | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/history | memory_history |
| PUT | /api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id} | update_memory |
| GET | /api/v1/agents/groups | list_groups |
| POST | /api/v1/agents/groups | create_group |
| GET | /api/v1/agents/skills | list_skills |
| POST | /api/v1/agents/skills | create_skill |
| GET | /api/v1/agents/skills/{skill_id} | get_skill |
| PUT | /api/v1/agents/skills/{skill_id} | update_skill |
| DELETE | /api/v1/agents/skills/{skill_id} | delete_skill |
| GET | /api/v1/agents/conversations/{conversation_id}/group | get_group |
| PUT | /api/v1/agents/conversations/{conversation_id}/group | save_group |
| GET | /api/v1/agents/conversations/{conversation_id}/files | agent_files |
| POST | /api/v1/agents/conversations/{conversation_id}/whiteboard | pin_group_answer |
| DELETE | /api/v1/agents/conversations/{conversation_id}/whiteboard/{entry_id} | unpin_group_answer |
| GET | /api/v1/agents/catalog | agent_catalog |
| GET | /api/v1/agents | list_agents |
| POST | /api/v1/agents | create_agent |
| GET | /api/v1/agents/conversations/{conversation_id}/members | conversation_agents |
| POST | /api/v1/agents/conversations/{conversation_id}/members | add_conversation_agent |
| PUT | /api/v1/agents/conversations/{conversation_id}/members/{agent_id} | update_conversation_agent |
| GET | /api/v1/agents/{agent_id}/revisions | agent_revisions |
| POST | /api/v1/agents/{agent_id}/conversations | start_agent_chat |
| GET | /api/v1/agents/{agent_id}/conversations | agent_chat_history |
| GET | /api/v1/agents/{agent_id} | get_agent |
| PUT | /api/v1/agents/{agent_id} | update_agent |
| POST | /api/v1/agents/{agent_id}/clone | clone_agent |
| DELETE | /api/v1/agents/{agent_id} | delete_agent |

### 5.10.6. Nhóm agent_runs

:::table API agent_runs
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| GET | /api/v1/agent-runs | list_conversation_runs |
| POST | /api/v1/agent-runs/{run_id}/stop | stop_agent_run |
| GET | /api/v1/agent-runs/{run_id}/contract | get_run_contract |
| GET | /api/v1/agent-runs/{run_id}/tasks | get_team_tasks |
| GET | /api/v1/agent-runs/{run_id}/wait/{wait_id} | get_actor_wait |
| POST | /api/v1/agent-runs/{run_id}/wait/{wait_id}/reply | reply_to_actor |
| POST | /api/v1/agent-runs/{run_id}/wait/{wait_id}/decision | decide_actor_action |
| GET | /api/v1/agent-runs/{run_id} | get_agent_run |
| GET | /api/v1/agent-runs/{run_id}/steps | get_agent_run_steps |
| GET | /api/v1/agent-runs/{run_id}/events | get_agent_run_events |
| GET | /api/v1/agent-runs/{run_id}/decisions | get_agent_run_decisions |
| GET | /api/v1/agent-runs/{run_id}/recommendations | get_agent_run_recommendations |
| GET | /api/v1/agent-runs/{run_id}/approvals | get_agent_run_approvals |
| POST | /api/v1/agent-runs/{run_id}/approvals/{approval_id} | resolve_agent_approval |

### 5.10.7. Nhóm notebook_assistant

:::table API notebook_assistant
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| POST | /api/v1/study/notebook-assistant/{page_key}/promote | promote |
| GET | /api/v1/study/notebook-assistant/{page_key}/anchors | anchors |
| PUT | /api/v1/study/notebook-assistant/{page_key}/anchors | save_anchor |
| GET | /api/v1/study/notebook-assistant/{page_key}/threads | threads |
| POST | /api/v1/study/notebook-assistant/{page_key}/threads | create_thread |
| GET | /api/v1/study/notebook-assistant/{page_key}/proposals | proposals |
| POST | /api/v1/study/notebook-assistant/{page_key}/proposals | suggest |
| POST | /api/v1/study/notebook-assistant/{page_key}/proposals/{proposal_id}/resolve | resolve |
| GET | /api/v1/study/notebook-assistant/{page_key} | history |
| DELETE | /api/v1/study/notebook-assistant/{page_key} | reset |
| POST | /api/v1/study/notebook-assistant/{page_key}/stream | send |

### 5.10.8. Nhóm study

:::table API study
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| POST | /api/v1/study/runs | Create an idempotent, durable transformation and enqueue it for processing. |
| GET | /api/v1/study/runs | list_transformation_runs |
| GET | /api/v1/study/runs/{run_id} | get_transformation_run |
| POST | /api/v1/study/runs/{run_id}/cancel | cancel_transformation_run |
| POST | /api/v1/study/runs/{run_id}/retry | retry_transformation_run |
| DELETE | /api/v1/study/runs/{run_id} | delete_transformation_run |
| GET | /api/v1/study/quizzes | list_quizzes |
| POST | /api/v1/study/quizzes | create_quiz |
| POST | /api/v1/study/ai-edit | ai_edit_study_text |
| GET | /api/v1/study/learner-profile | Return the same personal evidence profile used by the learning agent. |
| GET | /api/v1/study/artifacts | list_artifacts |
| GET | /api/v1/study/artifact-summaries | Return lightweight artifact metadata for overview and activity screens. |
| POST | /api/v1/study/artifacts/generate | generate_artifact |
| POST | /api/v1/study/artifacts | create_artifact |
| GET | /api/v1/study/artifacts/{artifact_id} | Return one persisted artifact for Chat and Transformations viewers. |
| POST | /api/v1/study/results/bulk-delete | Delete heterogeneous persisted study results in one authorized transaction. |
| DELETE | /api/v1/study/artifacts/{artifact_id} | delete_artifact |
| GET | /api/v1/study/files | generated_files |
| POST | /api/v1/study/files | create_document_file |
| GET | /api/v1/study/artifacts/{artifact_id}/download | Download an artifact in its native learning format (MP3, MP4, or Markdown). |
| POST | /api/v1/study/artifacts/{artifact_id}/export | Idempotently queue a durable MP3/MP4 render for an artifact. |
| GET | /api/v1/study/artifacts/{artifact_id}/export/status | get_artifact_export_status |
| POST | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index} | Generate and persist one 16:9 anime illustration for a lesson scene. |
| GET | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index} | get_artifact_visual |
| POST | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index} | generate_artifact_shot |
| GET | /api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index} | get_artifact_shot |
| PATCH | /api/v1/study/artifacts/{artifact_id}/progress | update_artifact_progress |
| POST | /api/v1/study/outputs/notebook | save_output_to_notebook |
| GET | /api/v1/study/quizzes/{quiz_id} | get_quiz |
| PATCH | /api/v1/study/quizzes/{quiz_id}/attempt | record_quiz_attempt |
| DELETE | /api/v1/study/quizzes/{quiz_id} | delete_quiz |
| GET | /api/v1/study/flashcards | list_flashcards |
| POST | /api/v1/study/flashcards | create_flashcards |
| GET | /api/v1/study/flashcards/{deck_id} | get_flashcards |
| PATCH | /api/v1/study/flashcards/{deck_id}/cards/{card_id} | update_flashcard_status |
| PATCH | /api/v1/study/flashcards/{deck_id}/reset | reset_flashcards |
| DELETE | /api/v1/study/flashcards/{deck_id} | delete_flashcards |

### 5.10.9. Nhóm learning_planner

:::table API learning_planner
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| GET | /api/v1/learning/planner/goals/{item_id} | get_goal |
| POST | /api/v1/learning/planner/goals | create_goal |
| PUT | /api/v1/learning/planner/goals/{item_id} | update_goal |
| GET | /api/v1/learning/planner/tasks | tasks |
| POST | /api/v1/learning/planner/tasks | create_task |
| PUT | /api/v1/learning/planner/tasks/{item_id} | update_task |
| DELETE | /api/v1/learning/planner/tasks/{item_id} | delete_task |
| POST | /api/v1/learning/planner/events | create_event |
| PUT | /api/v1/learning/planner/events/{item_id} | update_event |
| DELETE | /api/v1/learning/planner/events/{item_id} | delete_event |
| GET | /api/v1/learning/planner/calendar | calendar |
| GET | /api/v1/learning/planner/export | export_calendar |
| POST | /api/v1/learning/planner/reminders | Deliver explicitly configured reminders while the app is open; no push claim. |

### 5.10.10. Nhóm learning_journey

:::table API learning_journey
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| GET | /api/v1/learning/journeys/{key} | read |
| POST | /api/v1/learning/journeys/{key}/outline | outline |
| POST | /api/v1/learning/journeys/{key}/actions | action |
| POST | /api/v1/learning/journeys/{key}/attempts | attempt |

### 5.10.11. Nhóm execution_diagnostics

:::table API execution_diagnostics
| HTTP | Đường dẫn | Handler / mô tả |
|---|---|---|
| GET | /api/v1/ai-execution/summary | summary |
| GET | /api/v1/ai-execution/spans | spans |
| GET | /api/v1/ai-execution/traces/{trace_id} | trace |
| POST | /api/v1/ai-execution/alerts/{alert_key}/ack | acknowledge |



# CHƯƠNG 6. KIỂM THỬ VÀ THỰC NGHIỆM

## 6.1. Thiết kế kiểm chứng

Kế hoạch kiểm chứng chuẩn nằm tại `docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md`, giữ lịch sử và ID ca gốc. Pytest dùng DB QA riêng và Redis DB 14; không chạy fixture phá hủy trên DB nghiệp vụ. Browser doubles kiểm điều khiển/hiển thị, serving probe kiểm source/schema/process/image, live provider kiểm một tập luồng thật. Các lớp này bổ sung chứ không thay nhau.

:::table Hồi quy ngày 26/11 đọc trực tiếp từ JUnit, không cộng tổng
| Nhóm | Đạt / tổng | Phạm vi | Receipt |
|---|---|---|---|
| Định tuyến quyết định cá nhân tiếng Việt | 47/47 | Fixture / DB QA | submission-explicit-learning-route-20261126-v1.xml |
| Sửa citation ảnh và guidance tiếng Việt | 137/137 | Fixture / DB QA | submission-final-repair-regression-20261126-v1.xml |
| Literal hội thoại và kiểm nguồn | 85/85 | Fixture / DB QA | submission-literal-final-20261126-v1.xml |
| Hồi quy Chat, actor, context, Sổ tay cuối | 425/429 | Fixture / DB QA; đọc cột skip | submission-final-surface-20261126-v1.xml |
| Vision, task store, scheduler | 71/71 | Fixture / DB QA | submission-team-vision-fix-20261126-v1.xml |
| Chat, actor, context, evidence | 436/436 | Fixture / DB QA | submission-core-regression-20261126-v1.xml |
| Learner và quyết định | 150/150 | Fixture / DB QA | submission-learning-regression-20261126-v1.xml |
| Ingestion đa phương thức | 100/100 | Fixture / doubles | submission-multimodal-ingestion-20261126-v1.xml |
| Budget nhóm | 92/92 | Fixture / DB QA | submission-group-budget-regression-20261126-v2.xml |
| Evidence sau compact | 257/257 | Fixture / DB QA | submission-evidence-post-budget-20261126-v1.xml |
| Lease reviewer | 83/83 | Fixture / DB QA | submission-critic-lease-regression-20261126-v1.xml |



## 6.2. Kết quả kỹ thuật đã có bằng chứng

Các suite trong bảng được đọc trực tiếp từ JUnit, không cộng tổng vì có thể giao nhau. Frontend chạy lại 229 unit đạt, typecheck/lint/build thành công; build còn cảnh báo kích thước chunk. Browser có ca Chat Stop và group/files/tasks. Serving probe đạt 53/53, smoke đạt 15/15; đây không phải đo chất lượng AI. Hồi quy surface cuối có 425 đạt và 4 skip; bốn ca migration cần DB riêng không được tính PASS.

## 6.3. Thực nghiệm live theo mặt tương tác

:::table Kết quả live đã lưu trước lượt bổ sung cuối
| Bộ | Kết quả | Diễn giải |
|---|---|---|
| Bốn surface v1 | 6/8 | Hai group lỗi budget trước compact |
| Bốn surface v2 | 4/8 | Hai lỗi giữ mã hội thoại; hai group quota |
| Quyết định học v2 | 2/2 | AUTO route, typed output, không ghi mastery giả |
| Vision v1 | 1/2 | Agent đạt, group đọc QA42 thành OA42 |
| Team sau lease v2 | 2/3 | Hai luồng có task/result thật; ca cuối ProviderException |
| Library Mini chủ huhuhu v3 | 6/7 | Chat, follow-up, Agent ảnh, hai lượt team và Sổ tay đạt; quyết định trong context Chat cũ chỉ công bố partial |
| Quyết định room riêng v4 | 1/1 | AUTO → multi_agent, typed diagnostic_quiz 5 phút; profile_confidence 0.0, không seed mastery |

Hai lượt Library Mini không được gộp thành một lần 7/7. Room quyết định riêng tránh kế thừa yêu cầu nhắc mã từ ca Chat, vẫn giữ cùng model và guard/budget. Bộ demo có tám nguồn READY_ENRICHED; ba tệp native xuất từ answer đã lưu tải thật HTTP200, kiểm chữ ký DOCX/PDF.

Không tự retry tới khi đẹp hoặc đổi expected thành đáp án model. Lỗi provider được ghi là ca live không đạt dù có thể không là lỗi logic. Sai ký tự ảnh là lỗi chất lượng thực, không bị phủ nhận bởi 100 ca ingestion fixture đạt. Bộ dữ liệu nhỏ và khác điều kiện nên không tính một tỷ lệ AI accuracy duy nhất.

## 6.4. Các lỗi đã sửa

Root Stop dọn child terminal; task claim legacy chỉ cho người được giao hợp lệ; learner loại quan sát sai; Journey giữ identity nội dung/mục tiêu; actor prompt được compact nhưng giữ kiểm quyền/review; worker xin thêm lease trong capacity root; chi phí provider không bị xóa khi overspend. Các sửa lỗi được kiểm bằng hồi quy liên quan, không mở rộng phạm vi chức năng cuối kỳ.

Lượt cuối bổ sung ranh giới literal hội thoại và claim nguồn (85/85); yêu cầu draft sửa citation ảnh sau khi Critic đã hỗ trợ claim nhưng marker chưa đúng, sau đó kiểm lại (137/137 cùng guidance); định tuyến yêu cầu quyết định học tập tiếng Việt tường minh, không nhầm câu giải thích kiến trúc thành yêu cầu cá nhân hóa (47/47). Không bỏ reviewer hoặc tự gắn marker rồi coi đó là đã được duyệt.

## 6.5. Giới hạn thực nghiệm

Chưa có đánh giá đối chứng dài hạn về kết quả học, benchmark nhiều model trên tập held-out đủ lớn, đo tải đồng thời/SLA hay audit bảo mật độc lập. Chưa thể cam kết OCR/ASR/Vision chính xác ở mọi nguồn. Recovery khác nhau giữa nhánh; telemetry còn giới hạn coverage. Tuyên bố của dự án giới hạn ở hiện thực và các receipt đã quan sát.

# CHƯƠNG 7. TRIỂN KHAI, BÀN GIAO VÀ DEMO

## 7.1. Chuẩn bị môi trường

Dùng Docker Desktop/Compose, cấu hình biến môi trường theo `.env.example`, model/provider hợp lệ và dung lượng RAM/đĩa đủ cho các service. Không chia sẻ .env hoặc khóa cá nhân trong gói source. FE host mặc định 5173, API 8000; Vite test có thể dùng port khác. Mỗi môi trường cần kiểm trạng thái service, migration và worker sau dựng.

## 7.2. An toàn khi dọn và đóng gói

Trước dọn đã sao lưu source dirty, DOCX gốc và PostgreSQL ra thư mục riêng ngoài repository. Không dùng reset/checkout để xóa thay đổi người dùng; không xóa volume. Các bản báo cáo cũ không dùng được chuyển archive có manifest thay vì mất lịch sử. Receipt mới được giữ để tái kiểm. Data QA phải được xác định theo ID/owner/receipt trước khi dọn; không xóa workspace cá nhân chỉ vì có một vài tài liệu test.

Gói nộp mã nguồn loại .git, .env, venv, node_modules, cache, log, runtime storage và dump riêng. Đây là source bundle tái dựng, không phải full runtime backup. Tài liệu triển khai, lockfile, migration, test và sourcepack demo được giữ.

## 7.3. Demo Library Mini

Chủ đề được chọn là nhóm thiết kế ứng dụng quản lý thư viện mini với Lead, Requirements, DataDesigner và QA. Học liệu tổng hợp có chính sách hiện hành, đặc tả DOCX, ma trận quyền CSV, từ điển XLSX, review PDF, bản cũ TXT và hai ảnh ERD/UI. Gold/receipt không được upload làm retrieval source.

Ca demo gồm hỏi chính sách có citation; phát hiện trường chưa có; đọc ảnh và quan hệ dữ liệu; phân công hai phần việc theo team; hỏi theo đoạn Sổ tay; đề nghị bước học khi thiếu attempt. Không seed điểm giả, không gọi tài liệu thiết kế minh họa là ứng dụng thư viện đã xây dựng. Workspace thuộc tài khoản người dùng xác nhận; quá trình chuẩn bị không tạo hay thay mật khẩu.

## 7.4. Kịch bản trình bày

Mở bằng vấn đề học liệu phân tán, giải thích kiến trúc và bốn bề mặt, trình diễn một trace Chat, một trace Agent/Team và một trace Notebook/decision. Kết thúc bằng kết quả test và giới hạn. Hướng dẫn học riêng có hơn 60 câu hỏi bảo vệ, trace, thuật ngữ và bản đồ mã nguồn để người mới chuẩn bị.

# CHƯƠNG 8. KẾT LUẬN

## 8.1. Kết quả đạt được

Dự án hiện thực một hệ thống web kết nối quản lý học liệu đa phương thức, trả lời có nguồn, actor tự chọn công cụ, phối hợp task và hỗ trợ quyết định học tập theo tín hiệu hợp lệ. Điểm trọng tâm là không trộn workflow, Agent riêng, team và trợ lý trang thành một prompt chung; mỗi bề mặt giữ ranh giới context/quyền/publication đồng thời tái sử dụng năng lực đã kiểm.

Các cơ chế task/attempt, claim, budget, source lineage, review và transaction giúp quá trình thực thi có thể giải thích và kiểm thử. Bộ hồi quy xác nhận nhiều invariant kỹ thuật; live cho thấy cả luồng đạt và lỗi model/provider còn tồn tại. Báo cáo ghi nhận hai mặt, không thay kết quả thực bằng cam kết tuyệt đối.

## 8.2. Hạn chế

Hệ thống phụ thuộc chất lượng/quota của model và độ đầy đủ nguồn. Một số nhánh chưa có durable recovery thống nhất, telemetry chưa bao phủ mọi đường legacy. Chưa có bằng chứng nhân quả về hiệu quả học tập, chưa đánh giá tải và bảo mật độc lập ở quy mô production. Các điểm này là giới hạn nghiên cứu, không được đánh dấu đã hoàn tất bằng một checklist kỹ thuật.

## 8.3. Hướng tiếp nối ngoài phạm vi nộp

Sau kỳ báo cáo có thể xây bộ eval held-out đa phương thức và rubric quyết định, nghiên cứu hiệu quả học tập có đối chứng, đo tải/chi phí, chuẩn hóa thêm recovery và retention/audit. Đây là hướng tương lai, không là chức năng được hứa đã có trong bản nộp. Phạm vi hiện tại được đóng băng để ưu tiên tái dựng, minh chứng và bàn giao ổn định.

## Tài liệu đối chiếu

### Công trình nền tảng

[P1] P. Lewis và cộng sự, “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks”, NeurIPS 2020, arXiv:2005.11401, https://arxiv.org/abs/2005.11401. Đối chiếu ngày 26/11/2026.

[P2] S. Yao và cộng sự, “ReAct: Synergizing Reasoning and Acting in Language Models”, ICLR 2023, arXiv:2210.03629, https://arxiv.org/abs/2210.03629. Đối chiếu ngày 26/11/2026.

[P3] Q. Wu và cộng sự, “AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation”, 2023, arXiv:2308.08155, https://arxiv.org/abs/2308.08155. Đối chiếu ngày 26/11/2026.

### Tài liệu nội bộ

1. Mã nguồn TheDocAI snapshot 26/11/2026: router, schema, service, migration, test trong repository.
2. `docs/uml/07_agent_full_flow.puml` và bốn sơ đồ `docs/uml/surfaces/`: kiến trúc canonical.
3. `docs/API_REFERENCE.md`: tài liệu API, đối chiếu decorator/schema hiện hành.
4. `docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md`: kế hoạch và lịch sử kiểm chứng.
5. `server/evaluation/results/submission-*-20261126-*.xml/json`: receipt kỹ thuật/live có phạm vi và thời điểm.
6. `docs/final/HUONG_DAN_HOC_VA_BAO_VE_THEDOCAI.md`: tài liệu học, trace và câu hỏi bảo vệ.

Danh mục trên là nguồn nội bộ dùng xác định điều đã hiện thực và đo trong dự án, không thay khảo sát học thuật độc lập. Không đưa trích dẫn bài báo hoặc số liệu so sánh bên ngoài chưa kiểm chứng vào kết luận thực nghiệm.
