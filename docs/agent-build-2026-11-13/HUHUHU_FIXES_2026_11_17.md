# Sửa Và Kiểm Lại Học Liệu huhuhu

17/11/2026, Asia/Bangkok. Tiếp yêu cầu test rồi fix, không xóa thêm room,
nguồn, Agent hoặc memory. Workspace vẫn `322ee8a9-ddc2-445d-9f71-af0b9f91829b`,
owner52300065. Không nhầm workspace regression hay QA hóa đơn.

## Baseline Đã Kết Thúc

Lượt [16/11](HUHUHU_WORKSPACE_TEST_2026_11_16.md) chạy đủ24 lượt:10 đạt theo
rubric gốc (Chat4/6, direct4/9, nhóm2/9),0 active run và session đã thu hồi.
Không sửa raw receipt để đổi điểm. Kết quả browser26/26 không chứng nhận
model đúng; direct CSV cite đúng file nhưng trả hàng từ chunk6, không hàng0.

## Source Đã Sửa

- `agentic/adapters/retrieval_tools.py`: bounded source-order anchors cho
  CSV first-row và JSON count/schema. Chỉ document hiện hành trong workspace,
  selection và latest version; scope toàn workspace chỉ bổ trợ file đã truy hồi.
  Không quét corpus khác hoặc mở rộng quyền. CSV first-row loại ranked chunks
  khác của cùng file khỏi kết quả tool; giữ chunk0 làm nguồn có thể đối chiếu.
  Prefix JSON tối đa3 chunk, tổng kết quả vẫn theo requested top_k.
- `agentic/actor_execution.py`: tổng excerpt prompt có giới hạn theo số nguồn,
  giữ indices/locator/anchor provenance và full Evidence trong runtime; không
  đưa toàn nội dung8 nguồn dài vào mỗi model step. Không nhân đôi câu hỏi y
  hệt ở direct review. Hướng dẫn rõ first row của chunk không là first row file.
- `evidence_policy.py`: thêm từ khóa học liệu vào source-wide absence guard,
  không coi "học liệu chỉ chứa..." là tri thức ngoài nguồn được tự do khẳng định.
- `answer_assistance.py`: independent review yêu cầu không lặp semantic verified
  facts, không bịa menu/billing workflow và gọi tên trường chưa xác nhận.
  Không bỏ reviewer, fabricated-citation gate hoặc source-only boundaries.
- Cache ordinary Chat chuyển `policy:v22-structured-source-anchors`, tránh dùng
  đáp án cache trước chính sách mới; không sửa câu trả lời lịch sử.

Đây chưa phải generic ordinal engine cho mọi CSV/XLSX/sheet/thứ N/cuối file,
không phải lời hứa budget32000 đủ mọi nhóm. Không tăng ngân sách/grants hay
ép mọi câu đơn giản chạy tất cả Agent. Không thêm câu dẫn cứng cho model.

## Kiểm Chứng

- Regression đầu243 đạt (source anchors, policy, assistance, actors, Critic).
- Regression tiếp77 đạt (Chat/memory/context);11 targeted đạt trước ca Chat
  bổ sung. Source cuối87/87 đạt ở receipt v5, gồm12 ca anchors/prompt và hồi
  quy actors, Chat stream, source constraints. Không cộng các bộ trùng nhau.
  V4 có38 đạt/1 fail do test double register chưa nhận source_question; đã
  cập nhật chữ ký double, giữ assertions và receipt fail trước rerun v5.
- Test mới kiểm latest source/chunk0, JSON prefix giới hạn, empty selection,
  cross-workspace/inactive docs, không quét unretrieved files, bounded actor
  excerpt giữ indices/full evidence và source-wide absence với "học liệu".
- Guard trước nạp source:0 runs/jobs và0 active/reserved/scheduled tasks ở6 worker.
- Chỉ restart backend + celery-agentic; không DB/Redis/FE hoặc đổi `.env`.
- Runner huhuhu thêm `--source-cases` để kiểm targeted, resume tuyệt đối
  không xóa lại room; giữ nguyên rubric và fixture/config của Agent QA.
- Live17/11 v2 chạy đủ6 ca:metadata Chat/direct/group3/3 đạt;CSV3/3 chưa đạt.
  Không đổi điểm raw hoặc dùng metadata đúng để chứng nhận CSV đã sửa.

V2 cho thấy model rewrite query làm mất "hàng đầu". Đã giữ source_question
gốc phía server trong actor retrieval registry, không để Markdown/skill hay
model grant thêm quyền; cùng selected scope vẫn áp dụng. Chat thường dùng
chung source-prefix helper với câu hỏi gốc trước rewrite, loại ranked chunks
khác của CSV khi hỏi first row. Kiểm tiếp bằng receipt mới, không dùng cache
hoặc sửa fixture/rubric sau khi xem đáp án.

## Kết Quả Model Trên Source Cuối

Receipt `huhuhu-workspace-live-20261117-v3.json`:9/9 đạt, đều báo model thực
`gemini-3.1-flash-lite`,0 active run, session thu hồi. Cùng9 ca ở baseline
16/11 đạt4/9. Đây là targeted regression có gold đã biết, không benchmark
khoa học hoặc chứng nhận parity cả sản phẩm.

| Ca | Chat | Direct | Nhóm |
|---|---|---|---|
| Iris150 mẫu/4 đặc trưng | Đạt | Đạt | Đạt |
| CSV row0:5.1/3.5/1.4/0.2/Iris-setosa | Đạt | Đạt | Đạt |
| Partial:giữ150 mẫu/nêu tài khoản chưa xác nhận | Đạt | Đạt | Đạt |

Citation đã lưu được kiểm DB: Chunk thật, đúng selected documents và workspace.
Không thay đáp án cũ, Agent config/skill/grant hoặc nâng budget giữa các lượt.
Các room kết quả vẫn nằm trong huhuhu với tiền tố TEST16 của runner.

Vẫn có lỗi chất lượng nằm ngoài rubric này: phần bổ trợ partial lặp lại số
mẫu đã nêu; group CSV trả đủ5 trường nhưng thêm limitation chung thừa. Siết
prompt/review chưa loại bỏ ổn định hai hiện tượng này; không ghi đã sửa xong
naturalness hoặc mọi refusal. MAX_INPUT_TOKENS không tái hiện trong ca group
partial v3, nhưng chưa chứng minh budget đủ cho task dài hoặc hai peer.

Browser metadata28/28 đạt sau sửa harness dùng parser Markdown lấy plain text
(raw backticks không bằng rendered DOM). Receipt timeout0 checks giữ nguyên.
Browser chỉ mở các câu trả lời thật vừa lưu; không gọi model hoặc auto web.
Kiểm viewport1440/390/320, citation mỗi surface, header memory scope, F5 và
old soft-deleted rooms không trở lại. Browser CSV riêng28/28 đạt, kiểm đủ tên
cột/giá trị gold vì source chip không giữ raw brackets. Giữ receipt16 checks
rồi timeout trước lần này. Hai phiên thành công đều revoke, ảnh direct320 và
group1440 đã đọc trực quan. Peer group CSV còn fallback dù final đúng số,
không tính numerical final pass thành peer-quality pass.

[Evidence portable, ảnh, source fingerprint và manifest](../research/reference-repo-reviews/evidence/2026-11-17/huhuhu-fixes/README.md).
Helper regression đã dừng; mọi dịch vụ sản phẩm/DeepTutor healthy. Idle cuối
0 run/job/task ở6 worker. Không commit/push, không rebuild FE hoặc đổi auth.

## Còn Mở

Chưa đóng lỗi verification/root reserve, đầy đủ tổng hợp JSON+DOCX, delegation
hai peer, naturalness thiếu nguồn hoặc same-model parity. Source-order anchors
giúp recall đúng vị trí nhưng vẫn cần xem đáp án live và claim-level acceptance.
CAP26-05/PARITY và ô checklist644 không được tích từ các unit tests này.
Chưa chạy lại toàn24 ca trên source cuối. Generic ordinal XLSX/sheet/last/Nth
row, knowledge-only và missing-private cases ngoài9 ca vẫn cần kiểm riêng.
