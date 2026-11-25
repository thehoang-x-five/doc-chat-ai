# Vision Agent và đối chiếu hiện tại - 21/11/2026

## Phạm vi đã nối

Agent riêng và nhóm đọc ảnh request bằng `analyze_attached_image:v1`, đúng
model/grant của người nhận, dùng TurnRuntime và ngân sách chung hiện hành.
Người nhận không có grant bị chặn trước lưu USER/gọi provider. Peer không có
grant không nhận pixels; không chuyển sang Chat hoặc hợp quyền thành viên.

Observation có giới hạn là Evidence ảnh, qua Critic trước xuất bản; không phải
Document/Chunk hay nguồn web. `attachment_hash` bind vào run, finalizer kiểm
hash/observation đã lưu. Raw ảnh không vào Agent checkpoint/tool input/outbox;
Message USER vẫn lưu attachment như Chat hiện hành. Gọi lại tool cùng actor
dùng observation có sẵn, không gọi provider lần nữa.

Kiểm Edit phát hiện thêm thiếu metadata staging và ảnh USER không đổi theo
request mới. Đã sửa finalizer gắn staging; API chỉ thay nội dung/ảnh và nhánh
sau thành công. Lỗi provider giữ nguyên cả ảnh, prompt và đáp án cũ.

## Kiểm thử và triển khai

Receipt tại `server/evaluation/results/`:

| Receipt | Kết quả và giới hạn |
|---|---|
| `actor-vision-20261121-v1.xml` | 48 đạt,2 lỗi fixture Stop/peer review |
| `actor-vision-20261121-v2.xml`, `v3.xml` | Mỗi lượt16 đạt,1 lỗi fixture peer thiếu các completion review |
| `actor-vision-20261121-v4.xml` | Không chạy test vì sai đường dẫn suite; giữ receipt |
| `actor-vision-20261121-v5.xml` | 61 đạt trước các fix Edit cuối |
| `actor-vision-broad-20261121-v1.xml` | 864 đạt trước guard/staging/Edit cuối |
| `actor-vision-final-20261121-v1.xml` | 73 đạt,1 lỗi staging được phát hiện và sửa |
| `actor-vision-final-20261121-v2.xml` | 76 đạt, gồm Edit HTTP success/failure và giữ nhánh/ảnh |
| `actor-vision-broad-20261121-v2.xml` | 869 đạt trên source Vision cuối;1 cảnh báo NumPy/FAISS hiện có |
| `actor-vision-notebook-20261121-v1.xml` | 82 đạt; không bật ảnh/Memori cho Sổ tay |

Typecheck FE và3 unit readiness đạt. Backend/worker agentic đã restart sau
idle guard v2 xác nhận0 run/job và6 workers rảnh. FE5173 giữ bundle hiện có;
menu đọc readiness từ server, tạo ảnh vẫn chưa bật trong bản Vision. Smoke
`fe/test-results/deployment-2026-11-21T09-57-45.734Z.json` đạt15/15.

Live `actor-vision-live-20261121-v1.json` lỗi kết nối lúc backend vừa restart,
0 model request/room mới, session đã revoke, active0. Không tính là lỗi chất
lượng model hoặc tự sửa receipt.

Live serving v2 dùng model đã chọn `gemini-3.1-flash-lite`, tạo2 Agent QA và
2 phòng mới trong `huhuhu`, không sửa/xóa Agent/phòng cũ:

- Agent riêng đạt: đọc `QA 42`, màu xanh lá, citation origin=image, đúng model.
- Nhóm chưa đạt: review unavailable, chỉ phát giới hạn an toàn, không phát
  draft chưa kiểm. Đối chiếu Critic step lưu trong DB xác nhận exception class
  `QuotaExceededException`; không đổi model/account hoặc tự retry để lấy pass.
- Tổng1/2 ca đạt. Protected hashes của tài liệu/phiên bản/Agent cũ/skill/memory
  không đổi; session revoke,0 active runs. Không tự retry provider/đổi model.

Đây là functional acceptance, không phải held-out benchmark trí tuệ.
Lượt [hành động actor](AGENT_ACTIONS_2026_11_21.md) tiếp sau nối Study/tạo ảnh/
pending memory và sửa FE send block cũ; các số Vision trên không tự chứng nhận
source/deployment mới. Giữ nguyên mọi receipt lỗi và pack tool cũ.

## So với Chat

| Khoảng thiếu | Trạng thái sau bản Vision |
|---|---|
| Hiểu ảnh đính kèm | Adapter Agent/nhóm đã nối; live nhóm chưa qua review |
| Tạo ảnh | Chưa nối trong bản này; không nhận ngang từ khả năng đọc ảnh |
| Study trong actor | Đang nâng tiếp, menu Study riêng chưa thay adapter |
| Memory dài hạn | Có history/verified summary/episode/approved recall; lifecycle/index/graph đầy đủ chưa nghiệm thu |
| Sổ tay | Có selected-source RAG và page-scoped history/episode; chưa page summary/media parity |
| Nhóm làm việc | Có delivery thật và public work; còn giảm lặp, giữ nguồn và full task completion trong32k/lượt |

Chung model không đồng nghĩa Agent kém hơn, cũng không tự chứng minh ngang
Chat. CAP26-03..08, MEM26-P3..P5 và checklist644 vẫn mở. Pack tool21/11 cũ
được giữ nguyên; các receipt Vision phải đóng gói riêng khi hoàn tất lượt.
