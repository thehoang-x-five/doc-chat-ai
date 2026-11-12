# Bàn giao lát cắt Agent — 09/11/2026

Điều hướng: [kế hoạch chính](../IMPLEMENTATION_PLAN.md) · [mục lục docs](../README.md).

## Điểm bắt đầu và phạm vi

**Đọc trước khi tiếp nhận:** [bàn giao phiên hiện tại](../READ_FIRST_CURRENT_WORK.md)
giải thích mục tiêu nhiều Agent độc lập, thứ tự đọc, phần full-flow Chat/Memori
đang làm và các gate triển khai/E2E chưa chốt. Các số kiểm bên dưới là lịch sử
đúng từng phiên, không tự xác nhận working tree mới đã deploy.

**Tiếp nối12–13/11:** [review mục14](INTEGRATION_REVIEW_2026_11_10.md#agent-full-flow-2026-11-13)
ghi actor v3, public/branch-safe history, Memori cá nhân opt-in và output safety
dùng chung. Hồi quy mới633/633 không thay E2E model thật hoặc đóng toàn UAG.

**Mới nhất 12/11:** [review mục13](INTEGRATION_REVIEW_2026_11_10.md#13-bộ-nhớ-agent-và-nhóm-có-duyệt-1211)
và [plan chính revision3.4](../IMPLEMENTATION_PLAN.md). Đã nối memory Agent/nhóm
có duyệt, provenance/expiry/CAS/audit, notification và UI compact. Browser/API
thật34/34, HTTP42/42; các hạn chế model/continuation/consolidation ghi rõ ở review.
Regression backend cuối559/559; FE143 unit, memory browser28, panes42 đạt.
Đã archive/giải nén đối chiếu hai repo tham khảo, chưa xóa vì cả plan còn mở.
Các số kiểm và giới hạn bên dưới giữ nguyên ngày lịch sử, không thay receipt cũ.

**Trạng thái mới nhất 11/11:** xem [review mục 11](INTEGRATION_REVIEW_2026_11_10.md#11-wizard-nhóm-và-thanh-công-cụ-chat-1111)
và [plan chính revision 3.3](../IMPLEMENTATION_PLAN.md). Wizard Agent năm bước,
ảnh/màu nhóm, menu lifecycle/header và composer tray đã nối API hiện có;
ngôn ngữ/phong cách có schema/snapshot/runtime riêng. Backend 502/502, HTTP thật
65/65 và browser directory 63/63 (API doubles); phần chưa chuyển vẫn ghi rõ.
Xem thêm [review mục 10](INTEGRATION_REVIEW_2026_11_10.md#10-danh-tính-trả-lời-riêng-và-skills-1111)
cho runtime Agent độc
lập, avatar/revision, trả lời riêng, sidebar Agent/Nhóm, cấu hình/lịch sử và
target qua F5, skills Markdown đọc theo nhu cầu. Đã sửa guardrail chặn nhầm
`skill` do chuỗi con `kill`; hồi quy 489/489 và live v8/v13 có kiểm run/file/
skill thật. Chưa nhận toàn bộ DeepTutor Channels/Sync/background/group workflows
đã chuyển xong; phần bàn giao gốc và các receipt lỗi vẫn giữ nguyên bên dưới.

**Lịch sử 10/11:** Agent Manager đã chuyển từ Settings sang
`/agents` (Cá nhân/Nhóm/Skills), mở bằng Bot trên sidebar. Có nhóm đặt tên và
skill `SKILL.md` thật; xem [review mục 6–7](INTEGRATION_REVIEW_2026_11_10.md)
cho receipt hiện hành và bản sửa giữ phiên khi F5. Phần bàn giao gốc dưới đây
là lịch sử, không mô tả toàn bộ capability/UI đang phục vụ.

**Cập nhật tích hợp 10/11 trên máy THINKPAD:** [review mới](INTEGRATION_REVIEW_2026_11_10.md)
ghi việc ghép vào Settings mới, migration merge và sửa lại runtime nhóm có
điều phối sau phản hồi người dùng; không giữ hướng direct/source-only ban đầu.
Các số kiểm/feature flags ở phần bàn giao dưới đây là snapshot của thành viên
trước tích hợp; không ghi đè receipt đó hoặc phục hồi frontend/ theo mô tả cũ.

Source bắt đầu ở commit `743fa4628e33438ed18732fcde14347d9901092e`, working tree
sạch. Thực hiện trên `server/` và **`fe/`**, giữ `frontend/` cùng deployment mặc
định. Không sửa `.env`, xóa volume hoặc thay receipt/nghiên cứu lịch sử.

Chốt lát cắt ngày **10/11/2026**: 202 backend checks riêng biệt đạt theo kết quả
mới nhất, 119 FE unit đạt, typecheck/lint/parity/build đạt; Chrome fixture
22+6+10 checks và HTTP/DB thật 70 checks đạt. [Receipt](VERIFICATION.md) ghi
đầy đủ các lượt lỗi trước sửa, giới hạn và docs gate baseline chưa đạt.

Đây là lát cắt đầu của BUILD-00/01/10–13 và ràng buộc nguồn đã được plan quy
định, chưa phải toàn bộ mốc M1 hoặc hệ thống cộng tác. Agent Manager lưu cấu
hình thật; chưa cho custom Agent nhận lượt Chat. Catalog công bố
`direct_dispatch=false` và giao diện nói rõ giới hạn này. Không tạo picker,
mention hoặc chuỗi hội thoại giả để thể hiện capability chưa nối.

| Mã | Công việc trong lượt này | Phần còn lại |
|---|---|---|
| BUILD-00/01 | Chụp baseline; thống nhất DTO, phạm vi owner/workspace, revision và semantics xóa/invite | DTO task/message/continuation của các giai đoạn sau vẫn TARGET |
| BUILD-10 | AgentDefinition, immutable config revisions, membership; create/update/clone/disable/soft-delete | Run snapshot của custom Agent cần BUILD-14; không tuyên bố run đã dùng cấu hình này |
| BUILD-11 | Catalog capability/tool server-owned, mẫu cấu hình, validate model và grants | SkillDefinition/version/grant độc lập và runtime intersection đầy đủ chưa triển khai |
| BUILD-12 | API quản lý riêng theo owner + membership hiện tại; identity công khai của thành viên conversation, CAS/retry/history | Avatar upload và sharing Agent giữa nhiều owner để sau; chỉ dùng icon allowlist |
| BUILD-13 | Settings → Agents của `fe/`, tạo/sửa/nhân bản/tắt/xóa/lịch sử | Picker/mention trong Chat phụ thuộc direct dispatch BUILD-14 |
| Source policy | Typed `source_constraint="source_only"`, P3/Critic, scope/recovery/publication guard; tùy chọn trong Nguồn của Chat | Chưa hoàn tất BUILD-53 adaptive search hoặc BUILD-70..74 Research/web |

Các ô BUILD tổng trong plan được giữ trống khi mới hoàn thành một phần.
Không tăng ledger 644 từ số unit/integration/browser checks của lát cắt này.

## Đọc tiếp theo từng phần

- [Khảo sát DeepTutor](DEEPTUTOR_REVIEW.md): Partners thực sự có CRUD và nhóm,
  phân biệt với imported histories/static Agent metadata; commit, license,
  source paths và giới hạn port.
- [Chính sách thiếu nguồn và manifest đọc docs](POLICY_AND_DOC_REVIEW.md):
  plan đã quy định điều gì, serving gap và các tài liệu lịch sử đã đối chiếu.
- [Kiểm chứng ràng buộc nguồn](SOURCE_CONSTRAINT_VERIFICATION.md): file sửa,
  lệnh và phạm vi test; trạng thái cuối cùng xem receipt tổng của lượt này.
- [Backend Agent](BACKEND.md): schema, ACL, API, migration và kết quả DB.
- [FE](FRONTEND.md): file, scope, form và truyền constraint qua Send/Edit.
- [Browser](BROWSER_VERIFICATION.md): thao tác, ảnh desktop/mobile và fixture scope.
- [Kiểm thử và vận hành](VERIFICATION.md): kết quả thực chạy và giới hạn.

## Hợp đồng đã chốt cho người làm tiếp

Agent là **cấu hình riêng của authenticated user trong workspace**, không
phải tài khoản provider hoặc một service có auth riêng. Chỉ OWNER/EDITOR hiện
tại được tạo/sửa; không dùng global admin để vượt quyền kho. Người ngoài không
đọc được name/prompt/history. Thành viên kho có thể xem identity Agent đã được
thêm vào conversation; prompt/config vẫn riêng. Chỉ mời Agent đang bật do chính
caller sở hữu. Membership của Agent chưa cấp quyền thực thi hay nguồn mới.

Mỗi thay đổi tạo revision bất biến và dùng expected revision/version. Xóa là
soft-delete, giữ history; không biến delete thành xóa runs/citations. UUID tạo
mới là retry ID. API trả conflict khi cùng ID nhưng khác nội dung, hoặc khi
ghi bằng revision cũ. Nội dung cấu hình không được coi là secret storage; không
lưu API key trong prompt. Model dùng danh mục text/thinking hiện có theo user,
không tự thêm model ID hoặc lấy key chủ Agent cho lượt của người khác.

`source_only` là ràng buộc riêng của request, **không khôi phục các source mode
đã bỏ**. Default Chat vẫn Unified Hybrid. Nguồn được chọn là whitelist; thiếu
bằng chứng không mở web, đổi model hoặc cấp thêm nguồn. Luồng hẹp này ép P3
sau safety để dùng Critic và atomic finalizer. Không có evidence trả thông báo
giới hạn phạm vi truy xuất, không kết luận toàn kho chắc chắn không có nội dung
đó. Chưa tự đoán source-only từ câu chữ; người dùng chọn rõ trong Nguồn, hoặc
API truyền typed field. Ảnh đính kèm/tạo ảnh không thuộc hợp đồng hẹp này.

## Trình tự tiếp theo

Hoàn thiện BUILD-11/12 nếu cần Skill/Avatar/sharing, rồi BUILD-14:
Agent ID được kiểm membership/status; snapshot cấu hình, nguồn, model/grants
vào run; thực thi handler thật; lưu responding Agent cùng một final answer.
Sau khi có provider smoke và reload thật mới mở picker/@mention và auto
dispatch BUILD-15. Tiếp đó mới addressed tasks, waiting/Stop và shared memory.

Không dùng báo cáo này để tuyên bố đã hoàn thành nhiều Agent trao đổi, tự trị,
Deep Research, tất cả acceptance hoặc chất lượng nghiên cứu.
