# Agent Tiếp Nối Công Việc Nhóm

17/11/2026, Asia/Bangkok. Yêu cầu: Agent sau phải làm việc cùng Agent trước,
không trả lời như những cuộc chat rời hoặc nhắc150 mẫu hai lần trong cùng câu trả lời.

## Nguyên Nhân

Actor đã nhận public transcript, không phải hoàn toàn không thấy nhau. Tuy nhiên,
public work nằm trước private/action history, peer result còn bị copy thêm vào
history, lead được yêu cầu tổng hợp toàn bộ; assistance sau evidence gate chỉ
biết câu hỏi gốc và verified blocks, không biết phần việc/đáp án của đồng đội.
Review cũ chỉ chấm usefulness chung, vẫn nhận đoạn có ích nhưng lặp dữ kiện.

## Thay Đổi

- `team_reply_context`: public response/question của thành viên hiện hành,
  tối đa4200 ký tự; giữ author/exchange/reply identity và bỏ citation markers
  khỏi bản sao context. Không lấy private tools, memory hoặc người ngoài nhóm.
- Actor đặt view hiện hành sau history trước mỗi lần chọn action; một work
  product không bị copy đồng thời vào inbox/action result/tail. Original goal
  vẫn giữ để kiểm source intent, nhưng thành viên chỉ làm task được giao.
- Lead chốt điểm chưa giải quyết hoặc bước tiếp theo. Phản biện thêm phép kiểm,
  sửa hoặc hệ quả; không bịa bất đồng để trông khác người trước. Vẫn cho summary
  ngắn hữu ích hoặc deliverable độc lập khi user yêu cầu, không ép câu dẫn mẫu.
- `context_usage.public_work_seen` lưu IDs thật của public work đã vào model call,
  không lưu private text. Đây là dấu vết input, không chứng minh model đã hiểu.
- Assistance v3 nhận cùng context công khai/task, giữ nguyên verified blocks.
  Review phải trả hai cờ `repeats_verified_content`/`repeats_team_content` ngoài
  ba cờ safety/useful/boundary. Thiếu cờ hoặc phát hiện lặp thì không nhận
  candidate; không tự xóa/cắt câu nguồn đã kiểm chứng. Vẫn tối đa2 call và budget cũ.
- Cache Chat chuyển `policy:v23-team-aware-assistance`; không sửa đáp án lịch sử,
  grants, Agent config, tài liệu, bộ nhớ hoặc bật web.
- Runner thêm ba ca nhóm thật tại huhuhu và không mang memory hóa đơn giả của
  generic QA fixture vào các phòng huhuhu mới. Phòng cũ giữ nguyên, không xóa thêm.

## Kiểm Chứng

Regression chính v2:154/154 đạt trên DB kiểm thử riêng. Có ca hai peer khác
nhau nhận đúng phản hồi công khai, không copy private config và receipt ID đúng;
review lặp bị veto ngay cả khi useful=true; JSON contract cũ không được nhận.
V1 giữ lỗi fixture dùng ngân sách16k cho ba actor; v2 dùng budget32k/16 steps
giống runtime live, không tăng ngân sách sản phẩm. Đây không là model-quality proof.

Regression scope bổ sung17/11:93/93 đạt. Model thật qua tiến trình ASGI riêng
(không phải API đang phục vụ) v4 đạt0/3; v5 đạt1/3. Ca hai peer tự soạn Python
đã liên kết được: người đọc viết `for`, người phản biện thử danh sách rỗng,
lead giao bài tiếp. Hai ca có nguồn còn mất dữ kiện/citation hoặc không gọi peer.
V4 còn lỗi action schema; đã nhắc contract ở cuối current-context prompt.
Không sửa receipt fail hoặc dùng ca Python đạt để nói mọi task nhóm đã tốt.

Idle guard17/11 không đạt do enrichment job đang chạy; đã không restart/dừng
job để vượt guard. Lượt19/11 guard đạt0 run/job/task ở6 worker; mới nạp
backend + celery-agentic, không DB/Redis/FE hay đổi cổng/auth/provider.

## Tiếp Tục19/11

Phát hiện Critic có thể hỗ trợ ý đúng bằng bộ evidence khác với marker trong
draft. Source thêm tối đa một lần feedback sửa citation trong actor loop;
model phải sinh draft mới và Critic phải kiểm lại. Không tự nhận Critic rewrite
hoặc đổi marker rồi phát hành không qua gate. Chỉ evidence đã visible, giữ
requested source identity và budget/dự phòng của caller; không truy hồi thêm
để lấy pass. Dùng chung quota sửa citation ngoài visible set đã có.

Regression19/11 v2:156/156 đạt, gồm hai ca repair/reverification và chặn hidden
evidence/refusal. V1 giữ lỗi test fixture chọn Agent bằng thứ tự DB thay vì ID;
đã sửa selection trong fixture, không bỏ assertion hoặc đổi gate sản phẩm.
Regression scope19/11 đạt93/93 trên source sau repair, trước guard bổ sung dưới đây.

Serving HTTP8000 sau nạp19/11 v1:1/3 đạt. Ca đọc nguồn giữ150 mẫu/citation,
lead nêu cách xác minh tài khoản; còn lặp tóm tắt dữ kiện và peer limitation
chung. Ca Python lỗi `ProviderException`/empty response; ca nguồn yếu lỗi
`MAX_INPUT_TOKENS`. Không đổi provider, nâng budget hoặc ghép các lần chạy
thành3/3. Cả3 request đã kết thúc, session revoke và active run0.

Browser5173 đọc ca nguồn đã lưu:14/14 đạt, citation mở reader, peer có lời
nói/metrics, viewport1440/390/320 và F5. Không request model/web. Session thu
hồi; đã đọc ảnh390 trực quan, không dùng UI pass để nói đã hết lặp.

Sau live v1, bổ sung chặn admission sửa citation sau khi Critic đã dùng budget:
ước lượng lại draft+feedback và phần dự phòng caller trước optional rewrite,
không dùng quyết định admission cũ. Giữ safe reviewed result nếu không đủ.
Đây không bảo đảm mọi multi-step run vừa32k, không tự giải quyết lỗi provider.
Regression trên guard cuối v3:157/157 đạt, gồm ca Critic tiêu gần hết input
reserve thì không gọi rewrite tiếp hoặc lộ draft chưa kiểm. Helper đã dừng;
bản cuối được nạp sau guard0. Lượt model serving tiếp theo giữ receipt mới,
không thay v1 hoặc lấy test doubles làm bằng chứng chất lượng model.

Serving cuối19/11 v2 vẫn1/3 theo rubric đã khóa. Ca đọc nguồn giữ150/citation;
ca Python lỗi provider/actor, ca partial vẫn lặp `150` trong ngoặc của chính
peer. Lỗi input budget không tái hiện trong3 ca này, chưa chứng minh đã hết.
Đọc prose còn thấy lead recap cùng ý và in exchange UUID trong câu trả lời;
không tính numeric/overlap proxy pass thành semantic collaboration pass.
Không chạy thêm vòng để chọn3/3, không hợp lượt17/11 và19/11 thành một lượt đạt.
Cả3 request kết thúc, session thu hồi,0 active Agent run; các room QA được giữ.

**Việc tiếp theo:** kiểm semantic delta sau bằng chứng với budget được pack
đúng, thay vì chỉ dựa prompt/5-word overlap; không in routing IDs trong prose.
Đo riêng provider empty response và completeness/caller reserve, giữ requested
model. Phải khóa protocol/tập/rubric mới trước benchmark, không tối ưu trên
những ca phát triển đã đọc rồi nhận hiệu quả khoa học.

[Minh chứng portable19/11](../research/reference-repo-reviews/evidence/2026-11-19/team-continuation/README.md)
giữ XML/JSON/ảnh và source fingerprint. Tuần10 cập nhật tới19/11, không gán
các phép đo23/10 cho kiến trúc Agent mới hoặc nhận hoàn thành các gate parity.

## Nghiệm Thu

ADD26-21..23 được thêm dưới checklist644 và để trống cho lần chạy đầy đủ.
Heuristic reviewer/overlap không bảo đảm triệt tiêu mọi paraphrase. Không nhận
Agent ngang Chat100%, không đóng CAP26-05 hoặc benchmark memory100–200 lượt.
