# Kiểm Thử Tiếp Trong Workspace QA

16/11/2026, Asia/Bangkok. Lượt kiểm tiếp theo yêu cầu người dùng, không phải
chiến dịch nghiệm thu lại toàn bộ 644 mã hoặc benchmark khoa học mới.

## Phạm Vi

- Tài khoản đã xác nhận: `52300065@student.tdtu.edu.vn`.
- Workspace giữ nguyên: `552f9b76-b120-47d1-8daf-ca8c87a7b0e3`,
  `Kiểm thử Agent & nguồn yếu - 15/11/2026`.
- Dùng nguồn hóa đơn tổng hợp, Agent/skill/memory đã tạo; kiểm revision và
  quyền hiện hành, không ghi đè cấu hình user, cấp grant hay tự bật web.
- Tạo hội thoại QA mới trong workspace này để lưu đáp án; giữ receipt cũ.
- FE phục vụ `http://localhost:5173`, backend8000; không đổi auth, cổng,
  dependency, `.env`, dữ liệu nguồn hoặc restart dịch vụ đang phục vụ.

## Kết Quả Kỹ Thuật

| Nhóm kiểm | Kết quả | Giới hạn |
|---|---|---|
| Backend regression | 344/344 đạt | PostgreSQL test `agent_review_20261110_01`, Redis14, provider doubles |
| FE unit | 166/166 đạt | Không thay live-model quality acceptance |
| TypeScript / ESLint | Đạt | Không build/deploy lại vì không đổi mã sản phẩm |
| Browser phục vụ | 76/76 đạt sau sửa phép chờ | Hội thoại model thật đã lưu từ v11; không tạo AI turn trong browser |
| HTTP/Nginx smoke | 15/15 đạt | Không kiểm Google consent, SLO hoặc nghiên cứu |
| Model thật, nguồn yếu v12 | 19/23 đạt theo rubric gốc | Giữ4 raw fail, không phải paired same-model benchmark |
| Model thật, ngữ cảnh/cộng tác v1 | 5/6 lượt đạt; gate cả hai peer không đạt | Một lượt nhóm lỗi, một yêu cầu chỉ có1/2 peer |
| Model thật, group context v2 | 3/3 đạt | Response mới theo ID; không xóa lỗi v1 |

Backend bao phủ capability readiness, runtime, dispatch, nhóm, Notebook,
context scope/lineage, source constraint, reviewed memory, EvidencePolicy,
assistance, public history và independent actors. Helper dừng sau regression;
không dùng DB/Redis sản phẩm để chạy unit/integration fixtures.

## Browser Và Runner

Lần browser đầu có69 kiểm tra đạt rồi fail ở kiểm tra mở lại menu sau lỗi
discovery GET. UI không có page error. Phép chờ cũ dùng phủ định optional
chaining, có thể thành true khi input chưa tồn tại giữa hai lượt click.
Đã sửa harness đợi menu đóng hẳn, nhận discovery HTTP200, input hiện hữu và
enabled, rồi vẫn kiểm đúng hai request và không resubmit model. Không sửa
UI, response API, tiêu chí đạt hoặc receipt lỗi cũ. Lượt sau76/76 đạt.

Browser kiểm1440/390/320: menu13px/11px, media readiness, tắt mode ảnh cũ,
header/memory theo room, citation mỗi peer mở đúng nguồn, một delivery cho
file+lời nói, F5, bong bóng, archive/restore, filter nguồn và không auto web.
Archive được khôi phục, hai phiên browser đều thu hồi. Ảnh câu trả lời320
và menu nhóm desktop đã được đọc trực quan, không chỉ kiểm DOM.

Runner mới `server/evaluation/agent_workspace_followup_acceptance.py` kế thừa
setup xác nhận owner/revision và cơ chế stream của runner hiện có. Sáu lượt:
direct seed/recall; nhóm không nhận private memory/phòng khác; group seed/recall;
yêu cầu rõ hai peer đọc và kiểm nguồn. Không ghi long-term memory hoặc thay
instructions/grants; mỗi request dùng session có hiệu lực và thu hồi khi xong.

## Phân Loại Kết Quả Model

Không thay điểm tự động bằng nhận xét sau khi đọc đáp án. Giữ riêng:

1. **Chất lượng sản phẩm:** Agent partial giữ tổng tiền đúng nhưng chỉ nói
   "chưa xác nhận được chi tiết", không gọi tên số tài khoản đang thiếu.
   Chat/group partial có lặp lại tổng tiền trong phần trợ giúp.
2. **Điều phối:** câu đủ nguồn/partial nhóm trả lời nhưng không có public peer;
   rubric gốc yêu cầu peer nên fail. Một câu đơn giản không nhất thiết cần
   delegation theo target sản phẩm; kiểm thêm yêu cầu cộng tác rõ ràng riêng.
3. **Bộ chấm:** Agent conflict giữ cả3.250.000 và4.150.000, mô tả hai bản
   "lệch" và cần chủ sở hữu xác nhận; regex gốc chỉ nhận một số từ khác.
   Giữ raw fail, ghi nhận độ bao phủ từ vựng của checker chưa đủ.

Một lần Chat partial v12 đạt không đóng lỗi completeness đã lộ ởv11.
Cần kiểm lặp/paired và sửa ở claim binding/assistance thay vì nới nguồn gate.

## Evidence

Receipt model và JUnit gốc nằm trong `server/evaluation/results/`;
browser trong `fe/test-results/`. Bản portable và manifest sẽ liên kết khi
hai runner model hoàn tất. Không công bố token đăng nhập hoặc API key.

V12 chạy đủ23 lượt,14 đáp án báo model3.1 và9 đáp án báo3.5; Auto routing
thực tế không thành paired same-model acceptance dù request ghi3.1.
Memory riêng và tải file thật đạt. Kết thúc v12 không còn active run, session
đã thu hồi; các runner follow-up cũng thu hồi session. Số active2 trong
receipt follow-up là v12 còn chạy song song lúc đó, không phải abandoned run.
Lỗi group recall v1 có run failed/response_message_id=null; harness ban đầu
đọc assistant cũ nhưng cả ca vẫn fail vì SSE error. Đã sửa chỉ chọn message
mới không có trong snapshot trước request. V2 group recall đạt bằng3 message
ID riêng. Không xác định được nguyên nhân nội bộ từ public error code, không
gán lỗi này cho memory retrieval chỉ vì nó xuất hiện ở ca recall.

**Chuyển phạm vi theo user:** sau lượt trên, user yêu cầu chuyển sang
workspace thật `huhuhu` và xác nhận xóa mọi hội thoại/phòng nhóm cũ tại đó.
Không tiếp tục tạo QA mới ở workspace tổng hợp này. Xem
[kiểm thử huhuhu](HUHUHU_WORKSPACE_TEST_2026_11_16.md) cho phạm vi mới.

## Việc Còn Mở

CAP26-03..08, MEM26-P3..P5 và các gate parity vẫn mở. Không tích ô của chiến
dịch644 từ một lượt targeted; đặc biệt chưa có Notebook RAG/Vision parity,
same-model benchmark bốn surface, memory model thật100–200 lượt hoặc đánh
giá hiệu quả học tập. Báo cáo này không chứng nhận Agent ngang mọi mặt Chat.
