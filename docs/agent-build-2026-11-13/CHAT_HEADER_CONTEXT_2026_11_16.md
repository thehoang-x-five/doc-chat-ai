# Header Chat Và Phạm Vi Bộ Nhớ

Ngày16/11/2026, Asia/Bangkok. Tiếp nối yêu cầu bỏ icon thông tin nguồn và
phân biệt header Chat thường, Agent riêng, nhóm Agent. Đây là chỉnh sửa FE,
không phải triển khai thêm semantic memory hoặc chứng nhận Agent ngang Chat.

## Đã Sửa

- Gỡ icon/popover thông tin nguồn dưới Chat, Agent và các thành viên nhóm,
  kể cả khi mở lại tin cũ. Xóa component và browser harness cũ chỉ dành cho
  popover; regression chuyển sang team-chat và serving workspace browser.
- Giữ metadata `source_policy`, kiểm chứng nguồn phía backend, citation riêng
  từng response và toolbar sau khi hoàn tất. Không thêm web hoặc thay source gate.
- Header Chat thường mở Memori cá nhân. Header Agent riêng mở đúng bộ nhớ
  đã duyệt của Agent trong hồ sơ Agent, không mở Memori của người dùng.
- Nhóm có biểu tượng/ngữ cảnh nhóm và nút hồ sơ nhóm; không còn nút Memori
  cá nhân hoặc cấu hình/lịch sử của một Agent ở header nhóm. Bộ nhớ chung,
  thành viên, kỹ năng, học liệu, file tạo và cấu hình tiếp tục ở hồ sơ nhóm.
- Không render pane Memori cá nhân khi đang xác định loại phòng hoặc trong
  chat Agent/nhóm. Đóng pane cá nhân được mang sang khi chuyển loại phòng.
  Link `memory=1` theo ngữ cảnh cũng mở đúng bộ nhớ, không dùng chung store.
- Ảnh/tìm kiếm vẫn là công cụ workspace; sổ tay là sổ tay cá nhân. Tooltip
  nói rõ phạm vi, không giả vờ đây là file hoặc notebook chung của nhóm.

## Gợi Nhớ: Hiện Có Và Hướng Nên Làm

Nên có gợi nhớ cho Agent và nhóm, nhưng dùng chung năng lực không có nghĩa
là dùng chung toàn bộ ký ức hoặc cấp quyền đọc dữ liệu của nhau.

Source hiện có: `agentic/chat_context.py` cấp lịch sử công khai theo nhánh và
rolling summary có lineage; `adapters/actor_memory.py` đọc/tìm ký ức đã duyệt,
chưa hết hạn trong phạm vi Agent hoặc nhóm nếu có quyền tool. Search này là
truy vấn literal, không phải toàn bộ semantic/graph recall của Chat thường.
Proposal cần trích nguyên văn yêu cầu user và chờ duyệt. Private recall không
được tự chuyển thành nội dung chia sẻ hoặc lịch sử tool của Agent khác.

`adapters/personal_memori.py` chỉ cho Agent chat riêng đọc Memori cá nhân khi
được cấp quyền tường minh, không cho nhóm hoặc Edit; không mặc định cấp quyền.
Do đó chưa thể nói Agent đã tự gợi nhớ đầy đủ như Chat thường.

Hướng đề xuất, chưa triển khai trong lượt UI này: context assembly tự gợi nhớ
theo truy vấn/mục tiêu, budget, độ liên quan, thời hạn và quyền đọc; Agent dùng
ký ức riêng, nhóm dùng quyết định/mục tiêu/kết quả công khai đã duyệt. Chỉ chia
sẻ Memori cá nhân khi user chủ động cho phép; không đưa private Agent memory
vào kho chung. UI nên phân biệt "Được gợi nhớ cho lượt này" với kho quản lý
toàn bộ ký ức, không hiển thị kho approved như thể tất cả đã được model dùng.

## Kiểm Thử

Unit163, TypeScript, lint và build đạt. Component browser team-chat36 đạt,
có metadata nguồn cũ nhưng không còn icon/web CTA; toolbar từng Agent vẫn đủ.
Group browser35 đạt với API/SSE doubles, không phải model hoặc dữ liệu thật.
Serving browser43 đạt trên hội thoại QA đã lưu: ba loại header/bộ nhớ, chuyển
phòng không giữ Memori cá nhân, citation Chat/peer mở reader, F5, archive/restore
và layout1440/390/320. Không tạo lượt model mới; phiên QA được revoke, archive
state được khôi phục. Deployment smoke14 đạt; Nginx healthy.

Đã cập nhật tại `http://localhost:5173`, package `20261116-context-header-v2`:

```text
source_sha256 6edb3bfdc986944460c23b0bc68315cbc39a0c5e624ef6d81081944a75114a98
bundle_sha256 835e5f6d452075a92c4d66af7a9052753092fbfd4bfeffe5d301de50062406ce
image sha256:38e79d43edecf8fbecb11220fa988fd9980291b50010e94fb85252027bf2f024
```

Chỉ recreate frontend, không đổi backend, auth, dependency, `.env`, cổng hoặc
dữ liệu bộ nhớ. Helper Vite5174 đã dừng. Package v1 được giữ là receipt trước
guard khôi phục Agent, không dùng làm serving hiện hành.

Receipt/ảnh portable: [evidence header](../research/reference-repo-reviews/evidence/2026-11-16/chat-header-context/README.md).
Local browser gốc: `fe/test-results/source-workspace-1794797982854/result.json`;
team `team-chat-2026-11-16T02-52-11.335Z`, group `workspace-2026-11-16T02-52-50.254Z`;
HTTP `deployment-2026-11-16T02-57-25.382Z.json`. Snapshot natural-source/v4 cũ
không bị ghi đè. Không chạy lại model acceptance hoặc campaign644;
ADD26-14 vẫn để trống cho lần nghiệm thu đầy đủ sau.
