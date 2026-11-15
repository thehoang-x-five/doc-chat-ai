# Response đồng nhất cho Chat và Agent

**Đã được cập nhật tiếp:** [Hoàn tất riêng từng Agent](PER_AGENT_COMPLETION_2026_11_15.md)
thay gate chờ parent save bằng public run+exchange cho từng peer; snapshot bên
dưới giữ lại như lịch sử, không phục hồi hành vi chờ cả nhóm.

Ngày15/11/2026, Asia/Bangkok. Phạm vi: phản hồi UI mới nhất của người dùng,
không phải hoàn tất toàn bộ Agent/PARITY trong plan3.8.

## Đã Sửa

- `MessageContent` không render Markdown `hr`; không sửa nội dung lưu trong DB,
  không xóa `---` nằm trong code block.
- `AgentReplies` bỏ khối "Theo phân công của...". Public collaboration ledger,
  nhiệm vụ và ngữ cảnh điều phối backend vẫn giữ nguyên.
- `CompletedAnswerActions` dùng chung cho final và từng peer response/question:
  copy, đọc, Sổ tay, like, dislike, report, ghim nhóm. Tệp vẫn dùng nút tải riêng.
- `answerActionsReady` chặn toàn bộ toolbar khi pending, local streaming,
  error/cancelled, nội dung trống hoặc ID streaming chưa được lưu. Toolbar peer
  cũng chờ parent final được lưu; không hiện sớm lúc trưởng nhóm đang nghĩ.
- Feedback chuyển từ bare fetch localhost sang `apiClient` có auth/refresh và
  chỉ đánh dấu thành công sau khi API xác nhận; lỗi có toast và cho thử lại.

## Đúng Nguồn

Peer không phải một Message độc lập trong DB. Pin/feedback gửi parent Message ID
và `source_exchange_id`. Server kiểm tra đúng room/quyền, chỉ nhận public
`response|question`, tự lấy tác giả/text/hash, không nhận provenance do client
tự khai. Không thể đánh giá request phân công, file hoặc nội dung private.

Whiteboard entry có exchange ID tùy chọn. Pin root cũ vẫn giữ ID/hash cũ;
pin root và peer không đè nhau. Kiểm quote nguyên văn, CAS, caps và revalidation
nguồn tại admission/publication vẫn áp dụng, kể cả khi nội dung peer bị sửa.
Không tạo Message giả, không đổi migration hoặc provider/tool grants.

## Kiểm Chứng

| Phạm vi | Kết quả | Receipt gốc |
|---|---|---|
| API peer feedback + whiteboard PostgreSQL riêng | 39 đạt | `server/evaluation/results/response-actions-20261115-v1.xml` |
| Toàn bộ Agent + product security | 592 đạt | `server/evaluation/results/response-actions-regression-20261115-v1.xml` |
| FE unit | 156 đạt | `server/evaluation/results/response-actions-fe-unit-20261115-v1.tap` |
| TypeScript app/node, lint, production build | Đạt | Các lệnh npm hiện có; build trong receipt package |
| Component browser desktop/mobile | 30 đạt | `fe/test-results/team-chat-2026-11-14T19-48-07.767Z/result.json` |
| Trang Chat nhóm | 34 đạt | `fe/test-results/workspace-2026-11-14T19-45-38.414Z/result.json` |
| Chat thường | 12 đạt | `fe/test-results/workspace-2026-11-14T19-48-26.587Z/result.json` |
| Serving HTTP thật, dữ liệu giả lập riêng | 26 đạt | `server/evaluation/results/response-actions-http-20261115-v1.json` |
| Deployment HTTP/cache/proxy/health | 14 đạt | `fe/test-results/deployment-2026-11-14T19-53-05.063Z.json` |

Browser dùng component/source thật với API/SSE doubles, không chứng minh chất
lượng đối thoại của model. HTTP probe dùng login/session, DB và API phục vụ
thật với dữ liệu synthetic, dọn đúng user/workspace IDs; không gọi AI mới.
Ảnh light/dark1440/390/320 và trạng thái thinking không toolbar đã chụp; đã xem
ảnh desktop/mobile. Tên receipt dùng UTC14/11, tương ứng ngày địa phương15/11.

Minh chứng portable và SHA-256 nguồn/artifact:
[response-actions](../research/reference-repo-reviews/evidence/2026-11-15/response-actions/README.md).

## Rollout

FE mới phục vụ `http://localhost:5173`, không đổi cổng hoặc Login/Auth. API và
worker Agentic đã nạp schema mới; worker khác và DeepTutor không restart.
Helper test riêng đã dừng. Không có migration mới.

- Package: `server/evaluation/results/local-fe-package-20261115-response-v1.json`.
- Source SHA-256: `8062af5c6cf0e917725188d7fe710dca669466303beab4839696e665a7364d72`.
- Bundle SHA-256: `4909f2b89f393de5b011c50154c50b84aa89a0bda663c333c60526baf82d33a4`.
- Image: `sha256:510b761d65628b062c40bdf3370d3091c90dbc4bfd3192b02f23dec171e6a961`.
- Rollback: `thedocai-fe-rollback:20261115-response-v1` giữ image trước.

Lưu ý vận hành: raw idle guard thấy0 job/run và0 active/reserved/scheduled ở6
worker nhưng2 Redis processing keys. Thứ tự thao tác rollout chưa đúng: reload
đã được gửi trước khi phân loại2 khóa này, không được ghi nhận raw guard đạt.
Kiểm tra sau đó cho thấy cả2 đều TTL=-1, user và workspace không còn tồn tại;
không xóa chúng hoặc suy ra có2 Chat thật đang chạy. Lần sau bắt buộc phân loại
khóa mồ côi trước khi reload. Serving health/API cuối đã đạt; lần smoke sớm khi
API còn boot thất bại2 kiểm proxy, receipt được giữ và lần sau đạt14/14.

Hai lần browser đầu thất bại ở auth assertion do harness nạp hai singleton API
client qua URL Vite khác query timestamp. Harness cuối dùng đúng URL import
của component, xác nhận Authorization với token synthetic; không sửa Auth app
để làm test đạt. Receipt thất bại vẫn nằm trong test-results.

## Giới Hạn

Feedback collector hiện vẫn process-local như source cũ, không có lịch sử đánh
giá bền vững sau restart hoặc đồng bộ nhiều replica. HTTP smoke tạo3 feedback
synthetic process-local; user/workspace/Message/pin/session DB đã dọn sạch.
Không đổi kiến trúc điều phối, memory isolation, durable wait hoặc các hạng mục
PARITY còn mở. Không commit/push, không thay dependency hoặc xóa repo tham khảo.
