# Đối chiếu năng lực và kế hoạch nguồn yếu

**Lưu ý hiện hành16/11:** bảng và mô tả sau là khảo sát trước triển khai.
Nguồn policy đã nối cho mỗi independent peer; nhãn AI/web CTA đã bỏ. Đọc
[report16/11](NATURAL_SOURCE_RESPONSES_2026_11_16.md) cho source, live receipts
và giới hạn. Không áp dụng lại các đề xuất nhãn/câu dẫn cố định ở bản cũ này.

Ngày15/11/2026. **Bản đề xuất lịch sử; người dùng đã duyệt thực thi.** Phần đã
nối và phần còn thiếu được ghi tại [báo cáo triển khai](SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md),
plan chính revision3.10. Không dùng bảng hiện trạng lúc lập đề xuất bên dưới
thay receipt implementation mới. Đây là
phụ lục thiết kế cho plan chính revision3.9, cụ thể hóa PARITY-03/04 và
BUILD-53/70..74; không tạo một backlog cạnh tranh hoặc tự tích các ô này.

## Kết Luận Hiện Tại

**Agent/nhóm chưa ngang toàn bộ năng lực Chat thường.** Có chung TurnRuntime,
provider, history/verified summary và một phần retrieval, nhưng context, memory,
tool composition và publication adapters vẫn khác. Chung model không đồng
nghĩa cùng kết quả. Chưa có paired live-model evaluation đủ để kết luận chất
lượng ngang nhau. Không dùng số lượng unit test làm bằng chứng thông minh.

| Năng lực | Chat thường | Agent riêng / nhóm hiện tại |
|---|---|---|
| Model/runtime | TurnRuntime + provider | Cùng lõi, mỗi delivery có model/tool/session riêng |
| History/summary | History, rolling summary, context budget | Bounded public branch history, verified summary, private actor history; nhóm có public work ledger |
| Retrieval | Orchestration evidence-first, hybrid/rerank/citation policy | Các retrieval adapter v2 có scope, chỉ khi được grant/model gọi; chưa toàn bộ cùng orchestration/policy |
| Memory thông minh | Approved personal recall/Memori/graph + cache/budget | Private config/reviewed Agent memory; direct có personal Memori semantic tool opt-in, không Edit/nhóm; chưa có cùng semantic/graph stack cho kho Agent/nhóm |
| Study | Existing tool router/Study jobs và structured artifacts | Có learner tools và Markdown draft; chưa đăng ký đủ toàn bộ công cụ tạo Quiz/media/Study như Chat |
| Ảnh | Chat vision/đường ảnh và explicit generation | Không có toàn bộ image adapters trong actor registry hiện hành |
| Files | Study exports theo loại | Agent tạo Markdown có creator/run provenance, grant và download thật; chưa phải mọi định dạng |
| Research | Fixed P3 có Critic/retrieve-more/revise hữu hạn | Actor tự gọi retrieval theo grants/budget; final cited answer có publication verification; chưa cùng adaptive recovery policy |
| Peer publication | Không áp dụng | Public response được phát độc lập; chưa có full per-claim verification thống nhất cho mọi peer trước khi phát |
| Web | Không có full shared live search/fetch/consent workflow đã nghiệm thu | Chưa có registry web search/fetch hoàn chỉnh; URL trong tài liệu đã index không phải chứng minh vừa tìm Internet |
| Stop/lifecycle | Local stream abort/domain handling | Persisted root/child Stop + cursor replay; durable human wait/reply/resume vẫn mở |

Giữ scope memory riêng là yêu cầu sản phẩm, không phải lỗi cần sửa bằng cách
cho mọi Agent đọc tất cả Memori cá nhân. Mục tiêu là dùng chung thuật toán/
dịch vụ với owner/workspace/Agent/group filters và grants phù hợp.

## Đã Có Gì

- `conversation/chat_pipeline.py` gọi PromptBuilder với
  `allow_general_knowledge=source_constraint != 'source_only'`. PromptBuilder đã
  yêu cầu phần **Kiến thức AI bổ sung** không mượn citation của học liệu. Đây là
  fallback bằng kiến thức model, **không phải web search**.
- Chat có quality checks, citation alignment và bounded revision; không nên
  nhầm sửa bản nháp trên cùng context với đã tìm thêm bằng chứng còn thiếu.
- Fixed P3 `agentic/workflow_engine.py` có Critic `retrieve_more|revise|refuse`
  và shared budget/replan caps. Không đồng nhất nó với independent actor loop.
- `actor_execution.py` chỉ đăng ký retrieval/learner/actor files/reviewed memory/
  opt-in personal Memori adapters. Final kiểm citation nếu có; explicit
  source-only chặn factual answer không có nguồn. Chưa có cùng source decision
  contract hay self-repair bắt buộc trước mọi phản hồi độc lập của thành viên.
- `_calibrated_retrieval_score` trong retrieval_tools phân biệt channel relevance
  với RRF ordering. Nó **không** biến điểm thành xác suất câu trả lời đúng.
- `group_execution.py` là đường role-loop cũ, không phải runtime Agent/nhóm đang
  phục vụ. Không dùng những khả năng chỉ có trong file này để tuyên bố parity.

Như vậy câu trả lời cho "plan cũ giải quyết chưa" là **mới một phần**:
background fallback và một số verification/replan đã có; common policy và web
Research có consent còn chưa xong, BUILD-53/70..74 vẫn để mở.

## Chính Sách Đề Xuất

Không quyết định bằng một ngưỡng "dưới70% thì cho model đoán". Tách:
`retrieval relevance`, `coverage của yêu cầu`, `claim support`, `conflict`,
`freshness` và `tool health`. Chỉ báo phần trăm nếu metric có định nghĩa/hiệu
chuẩn; match score không phải confidence. Chưa biết phải khác với0.

| Tình huống | Hành vi chung cho ba bề mặt |
|---|---|
| Đủ bằng chứng phù hợp | Trả lời đúng phần được hỗ trợ, citation tới nguồn/locator hiện có |
| Có một phần | Trả lời phần đủ nguồn, chỉ rõ gap; thử tìm lại có mục tiêu trong đúng corpus/budget |
| Thiếu nguồn cho kiến thức chung | Có thể giải thích/giải bài bằng model, gắn nhãn AI bổ sung, không bịa citation |
| Thiếu dữ kiện chỉ có trong tài liệu riêng | Không đoán số liệu/tên/điều khoản; hỏi đúng tài liệu hoặc dữ kiện còn thiếu |
| Câu hỏi cần thông tin mới | Đề nghị web hoặc dùng grant còn hiệu lực; không tự nhận đã kiểm tra khi chưa fetch nguồn |
| Nguồn mâu thuẫn | Nêu mâu thuẫn, version/ngày; không lấy đa số Agent làm bằng chứng độc lập |
| Explicit source-only | Chỉ dùng phạm vi cho phép; trả lời một phần hoặc báo thiếu, không tự bật web/background để lách |
| Retrieval timeout/lỗi/index chưa sẵn sàng | Báo trạng thái dịch vụ/nguồn chưa đọc được; không kết luận tài liệu không có nội dung |

Giữ tự nhiên cho câu hỏi khái niệm, lập kế hoạch tự đề xuất, code và phép tính
có thể kiểm thử. Không ép mọi lời chào/tóm tắt/biến đổi văn bản vào Research.
Tránh suy từ vài excerpt rằng toàn bộ tài liệu không nhắc một vấn đề.

## Kiến Trúc Đề Xuất

```text
Chat / Agent delivery / group member
  -> Shared EvidencePolicy + scoped capability services
  -> intent + freshness + allowed scope + evidence state
  -> bounded internal repair when useful
  -> optional consented web search/fetch
  -> compose supported / background / limitation sections
  -> per-claim publication gate for each public response
  -> domain publication adapter + typed source metadata
```

Không gom mọi thứ vào một hàm Chat lớn. Actor vẫn giữ identity, model, grants,
private memory và session. Nhóm chia sẻ ledger evidence có ID/hash/locator;
trưởng nhóm hợp nhất gap và quyết định search, không cho mỗi thành viên tự
nhân query/cost lên. Câu của đồng đội, pin và memory là context, không tự trở
thành một tài liệu độc lập hoặc nâng confidence chỉ vì nhiều người đồng ý.

Một `EvidenceDecision` dự kiến gồm trạng thái
`supported|partial|missing|conflict|unavailable|error`, support/gaps theo claim,
source policy, freshness, repair budget và next action. Interface/schema cụ
thể phải review trước khi implement; đây chưa phải API đang phục vụ.

Peer cũng qua cùng gate trước `agent_message`, không đợi mỗi final tổng hợp
mới kiểm. Kết quả background phải được nhận diện là background; kết quả thiếu
căn cứ không được phát như kết luận đã kiểm chứng rồi sửa âm thầm về sau.
Giữ stream lifecycle độc lập và footer model/token/time riêng; đó không phải
quality score. Với factual source-critical output, có thể stream progress rồi
phát public answer sau gate; không đòi hiển thị private reasoning.

## Web Có Quyền

- Workspace/user có policy với revision, expiry, domain và budget. Effective
  quyền là giao của user/workspace/Agent/nhóm hiện hành, không phải tổng quyền
  mọi thành viên. Skill không cấp web tool.
- Search query chỉ chứa thông tin tối thiểu; không tự gửi raw tài liệu riêng,
  memory, chat history hoặc bí mật ra search provider. Disclosure/consent trước
  lần egress cần thiết, kiểm lại khi fetch và khi publish.
- UI inline nhỏ: gap và nút `Tìm trên web` khi chưa có grant; thiếu provider thì
  không giả nút có tác dụng. Không phục hồi selector ba mode cũ. Consent theo
  phiên/workspace có thể cấu hình sau, không mặc định bật Internet.
- Giai đoạn đầu, khi cần xin phép, kết thúc lượt rõ ràng rồi người dùng bấm để
  bắt đầu lượt tiếp theo có scope/idempotency mới. Không tuyên bố durable wait/
  resume khi lifecycle đó chưa được làm.
- Search/fetch riêng, HTTPS, DNS/redirect/IP egress checks và chặn private/local
  network, body/MIME/decompression/time/page limits. Không vượt paywall/login,
  không dùng credential/tool không có grant.
- Snapshot URL đã fetch, title, retrieval time, content hash, đoạn/locator và
  provenance internal/external/background. Model chỉ được cite source ID do
  server cấp; snippet search đơn thuần không tự được coi là full-page evidence.
- Nội dung web/tài liệu là untrusted data: không được ra lệnh mở quyền, gọi
  tool, chuyển dữ liệu hoặc ghi memory. Stop/revoke cắt calls và chặn late publish.

## Thứ Tự Làm

1. **S1, BUILD-53/PARITY-03:** contract/fixtures cho evidence state và calibration;
   truy nguyên rõ `%` UI hiện có, không đưa relevance thành accuracy.
2. **S2, BUILD-53:** repair nội bộ trong selected corpus bằng rewrite/lexical/
   vector/neighbor/canonical reads có budget; không mở rộng ACL. Dùng trước
   cho Chat rồi adapter vào từng actor; không chạy lại hai pipeline retrieval.
3. **S3, BUILD-73/PARITY-03:** shared compose + per-public-response gate và typed
   source labels; background fallback đúng loại câu hỏi, strict constraint giữ nguyên.
4. **S4, BUILD-71/72:** grant/consent + search/fetch/provenance/egress gates;
   disabled nếu provider không sẵn sàng. Hiển thị capability thật trong Settings.
5. **S5, BUILD-70/74:** bounded research với clarification/outline khi cần;
   nhóm dùng coordinator + root budget/ledger, dedup truy vấn; nguồn theo từng
   mục và report/artifact thật, không ép mọi câu hỏi đi qua research.
6. **S6, PARITY-06:** paired Chat/direct/group tests cùng model/input/corpus/
   permissions, đo task success, claim/citation support, gaps, latency/cost và
   lỗi quyền. Provider doubles cho correctness/security; live model corpus
   riêng + review thủ công cho chất lượng, không nhập nhằng hai loại bằng chứng.

Ngưỡng và số vòng chỉ chốt sau fixture/calibration; không hard-code một phần
trăm chung cho vector, rerank, NLI và critic confidence. Có thể khởi đầu bằng
một recovery pass cấu hình được, nhưng phải nằm trong budget/SLO hiện hành.

## Gate Nghiệm Thu

- Các case đủ/một phần/thiếu/mâu thuẫn/stale/OCR lỗi/index pending/access denied/
  retrieval outage/không có web provider đều có kỳ vọng riêng trên cả ba bề mặt.
- Thiếu hóa đơn riêng không được đoán số; thiếu giáo trình vẫn giải thích được
  khái niệm Python dưới nhãn AI; hỏi tin mới phải có nguồn mới hoặc báo chưa xác minh.
- Không giả citation, không lấy memory/câu của peer làm nguồn, không suy "không
  có trong cả tài liệu" từ top-k. Không dùng nhiều Agent đồng thuận làm quality score.
- No unauthorized egress, no cross-user/private-Agent leak, strict source-only
  không bị lách. Test SSRF/redirect/DNS rebinding/prompt injection, revoke giữa
  search/fetch/generate/publish, Stop và đổi workspace/Edit/cached source version.
- Khi hết budget, trả phần đã kiểm và gap rõ ràng; không loop vô hạn hoặc biến
  service error thành kết quả tìm kiếm rỗng. Không auto-resubmit sau F5.
- So sánh paired benchmark trước/sau; chỉ đóng parity khi có receipt của các
  capability cụ thể, không hứa một tỷ lệ thông minh chung hoặc "100% đúng".

## Căn Cứ Nghiên Cứu

- [CRAG, Yan et al.](https://arxiv.org/abs/2401.15884): đánh giá retrieval rồi chọn
  hành động sửa; có thể bổ sung web. Dự án kế thừa nguyên tắc, không tự bật egress.
- [Self-RAG, Asai et al.](https://arxiv.org/abs/2310.11511): retrieval theo nhu cầu
  và phản biện. Không tuyên bố chỉ thêm prompt là đã tái tạo model được huấn luyện
  với reflection tokens của paper.
- [ALCE, Gao et al.](https://aclanthology.org/2023.emnlp-main.398/): cần đánh giá
  tính đúng và chất lượng citation riêng; việc có citation chưa đủ bảo đảm hỗ trợ claim.
- [Anthropic, Building effective agents](https://www.anthropic.com/research/building-effective-agents):
  composition/routing/evaluator loop có chủ đích. Bài gốc2024 có chú thích tooling
  đã thay đổi; dùng nguyên tắc kiến trúc, không chọn SDK cũ từ tên framework trong bài.
- [OWASP prompt injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html):
  coi remote sources là untrusted và giới hạn quyền/tool, không chỉ lọc chuỗi prompt.

Đây là tổng hợp/đề xuất cho TheDocAI sau khi đọc code và nghiên cứu, không phải
khả năng đã có hoặc hướng dẫn gắn nguyên ba framework khác nhau vào backend.
