# Nâng năng lực hành động Agent - 21/11/2026

## Đã triển khai

Tiếp sau [Vision](AGENT_VISION_2026_11_21.md) và [tool đọc nguồn/tệp](AGENT_TOOLS_2026_11_21.md).
Dùng runtime, Study executor, ImageGenerationService và memory repository hiện
có; không gọi lồng Chat, vendor DeepTutor hoặc tạo kho quyền song song.

| Phần | Hành vi và ranh giới |
|---|---|
| Study native | `create_study_artifact:v1`,16 loại, tối đa4 loại/lượt; lệnh USER hiện tại tường minh và grant ghi của actor. Nguồn READY được snapshot/hash, model actor được bind. Chuẩn bị chưa tạo Job; finalizer stage Job cùng Message, enqueue sau commit/Edit CAS. Nonce chống trùng; failed peer bỏ preparation. Server chỉ xác nhận chuẩn bị, không nói đã sinh artifact |
| Đề xuất nhớ | USER yêu cầu nhớ rõ ràng, actor có `memory_propose:v1`: exact quote không PII/unsafe thành pending, owner duyệt mới recall. Direct theo Agent, nhóm theo room; không private member/personal Memori/graph ngầm. Cùng giao dịch đáp án; source sửa/xóa bị chặn, stale duplicate không tái dùng. Capacity đầy chỉ bỏ đề xuất, ACL/revoke vẫn chặn |
| Tạo ảnh | Explicit image mode + `generate_image:v1` của đúng người nhận; một raster, generator tách text model. Chỉ current USER prompt và optional reference, không memory/history/học liệu riêng. Reference vẫn cần Vision grant. Durable receipt owner/workspace/room/nonce bind prompt/model/actor/reference/source scope; completed replay, started/uncertain không tự retry. Không nhận URL hoặc mở web |
| FE | Bỏ send block media actor cũ, kiểm readiness và grant đúng recipient/coordinator, không hợp quyền peer. Generator picker không sửa text model Agent. Edit text giữ raster đã lưu, có thể gỡ rõ ràng; attachment mới dùng Edit thật, không đổi thành Send. Typography menu giữ13px/11px |

AssistantAgent catalog có22 tool IDs; không có nghĩa mọi Agent được bật22 tool.
Grant limit vẫn16, template không mặc định bật tạo ảnh/memory/web, cấu hình cũ
không đổi. Budget nhóm giữ32.000 input/lượt USER, không64.000 hoặc tự resume.
Study là workflow bền vững riêng với usage riêng, không giấu usage vào32k actor.
Image API chưa báo billing; `billing_reported=false` không phải miễn phí hoặc
đã thực thi đầy đủ monetary cap. Provider Auto có fallback theo service cũ,
không nhận một operation tương đương đúng một HTTP attempt hoặc zero charge.

## Kiểm thử

Provider và broker doubles dùng DB/transaction thật, không thay live acceptance.
Receipt gốc tại `server/evaluation/results/`, lỗi cũ giữ nguyên:

| Receipt | Kết quả |
|---|---|
| `actor-study-20261121-v1.xml` | 13 đạt/1 lỗi fixture DocumentVersion kwargs |
| `actor-study-20261121-v2.xml` | 73 đạt/1 lỗi peer reserve: thêm Study prompt cho actor không grant làm tăng reserve. Sửa chỉ chèn hướng dẫn khi có grant |
| `actor-study-20261121-v3.xml` | 50 đạt trước các fix action cuối |
| `agent-memory-proposals-20261121-v1.xml` | 19 đạt trước fix stale duplicate/capacity cuối |
| `agent-actions-20261121-v1.xml` | 32 đạt trước binding generator model/failed-peer cleanup/HTTP pipeline tests |
| `agent-actions-20261121-v2.xml` | 39 đạt: actual image artifacts/Jobs/publication, same-nonce replay, grant/Stop/source/pixel/model tamper, group không hợp quyền, failed-peer preparation và rollback |
| `agent-actions-broad-20261121-v1.xml` | 908/908 đạt trên source backend cuối, gồm Agent/RAG/source/runtime; cảnh báo NumPy/FAISS hiện có. Chưa thu thập file HTTP bổ sung lúc bắt đầu suite |
| `agent-actions-final-20261121-v1.xml` | 44/44 đạt, gồm HTTP Send/Edit với kết nối DB độc lập xác nhận Message/Job/branch đã commit trước dispatch, stale-memory duplicate và optional capacity |
| `agent-actions-notebook-20261121-v1.xml` | 82 đạt, DB Sổ tay riêng; không bật media/Memori cho Sổ tay |

Frontend cuối169/169 unit (`fe/test-results/agent-actions-20261121-v1.tap`),
typecheck/lint và package build đạt. Build có cảnh báo chunk lớn hiện có.
Package v1 trước chặn stale query error; v2 là source FE cuối, hash source/
bundle/image và rollback tại `local-fe-package-20261121-agent-actions-v2.json`.
Không lấy các số này thay chiến dịch644 hoặc đo trí tuệ.

## Triển Khai Và Browser

Idle guards before-deploy v1/v2 đều0 active run/job,6 workers rảnh. Nạp backend
và worker agentic, recreate frontend bằng bundle `20261121-agent-actions-v2`;
không thay port, auth, env hoặc cấu hình Agent đã lưu. FE image ID xác nhận
`946e0e8c74b9ffddbac16f1d973e38e25e4acac256063652706b240bd309dc07`.
Ứng dụng tại `http://localhost:5173`. Smoke sau nạp đạt15/15, receipt
`fe/test-results/deployment-2026-11-21T11-13-42.262Z.json`.

Browser đọc hai đáp án Vision đã lưu trong `huhuhu`:
- Hai lượt đầu0 checks/timeout vì assertion chờ `[1]` nhưng UI chip hiển thị
  `1`; thư mục `huhuhu-workspace-1795260465058` và `1795261550852` giữ nguyên.
  Lượt thứ hai chụp render xác nhận đáp án/ảnh có thật; không sửa UI/đáp án để lấy pass.
- Sửa checker chỉ chuẩn hóa marker có citation metadata; thêm kiểm mã/màu/
  ảnh/chip. Lượt cuối `huhuhu-workspace-1795261674793` đạt24/24: desktop1440,
  mobile390/320, F5, header scope, quyền menu và citation reader. Đã xem ảnh chụp.
- Generation vẫn disabled trên các QA Vision chỉ được grant đọc ảnh: đây là
  trạng thái quyền đúng, không tắt adapter để nhận nghiệm thu.
-0 model POST/web request, không xóa room/nguồn, phiên QA thu hồi sau mỗi lượt.
  Nhóm hiển thị giới hạn kiểm chứng đã lưu: UI pass không biến live nhóm thành pass.

Guard `context-idle-20261121-agent-actions-after-browser-v1.json` xác nhận0
run/job,6 workers active/reserved/scheduled đều0. Helper test
`thedocai-agent-review-20261110` đã dừng; frontend/backend vẫn chạy. Không chạy
lại checklist644. Minh chứng được đóng vào thư mục mới `agent-actions`, không
ghi đè pack `agent-tools` hoặc receipt lỗi.

## Model Thật Và Giới Hạn

Vision serving v2 trong `huhuhu`: Agent riêng đạt, nhóm chưa đạt tại Critic.
Đọc step đã lưu xác nhận `QuotaExceededException`, không đổi account/model
hoặc gọi lại để lấy pass. Tổng1/2 vẫn giữ nguyên. Hai QA Agent/phòng mới, hash
tài liệu/phiên bản/Agent cũ/skills/memory không đổi, session revoke và0 active.
Không dùng lỗi quota để nhận đã nghiệm thu khả năng trả lời nhóm.

Tạo ảnh/Study native/pending memory có kiểm thử kỹ thuật mới, **chưa có live
acceptance đầy đủ** trên cả Agent/nhóm hoặc16 artifact đầu ra. Không tự phát
thêm paid image call, đổi key/model/grant của QA cũ hoặc retry provider quota.

## So Với Chat

- Đã bù adapter đọc ảnh, native Study, tạo ảnh tường minh và gợi ý nhớ có duyệt;
  Agent vẫn bổ sung instructions/skills/tools/điều phối theo quyền riêng.
- Nhóm có delivery thật và public work cho thành viên, nhưng chất lượng đóng
  góp mới/giảm lặp và hoàn tất nhiệm vụ dài trong32k/lượt còn cần benchmark.
- Agent memory đã có history/verified summary/episode/approved scoped recall;
  merge/undo/index/graph và lifecycle đầy đủ chưa được nghiệm thu như Chat.
- Sổ tay có page-scoped history/old-episode và selected-source RAG/claim review;
  chưa page rolling summary, media, autonomous Study/tool/delegation parity.
- Export hiện còn giới hạn, full Deep Research/control plane/cost và paired
  same-model/equal-total-budget held-out evaluation vẫn mở.

Plan3.19 và CAP26-T25..28 ghi tiêu chí bổ sung. CAP26-03..08/MEM26-P3..P5 vẫn
chưa đóng. Không diễn giải số tool hoặc technical pass thành mọi surface đã
mạnh ngang Chat, production-ready hoặc hiệu quả học tập đã được chứng minh.
