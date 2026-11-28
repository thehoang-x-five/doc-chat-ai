# Protocol bổ sung: quyết định học tập cá nhân

**Ngày:** 23/10/2026. **Phạm vi:** ước lượng trạng thái học và lựa chọn hành động
có ràng buộc; không đánh đồng với hiệu quả sư phạm hoặc learning gain.

**Trạng thái:** đây là protocol lịch sử của cohort tháng 10. Cohort EX06 hiện
hành được mô tả tại [kết quả SAKT](README.md#6-d03-trạng-thái-người-học):
seed 20261127, 352/117/118 người học, 10.074/3.449/3.334 tương tác.
Không trộn split hoặc số đo của hai cohort. Các đường dẫn runner bên dưới
thuộc bộ thực nghiệm đã lưu ngoài source, không phải lệnh chạy được trong bản
nộp hiện tại. Chat/Agent dùng LLM có sẵn; chỉ baseline SAKT và logistic được
fit trên phần train của dữ liệu tương tác, không phải train LLM bằng học liệu.

## 1. Runtime

Quiz/flashcard tạo `LearningObservation`; `LearnerProfileService` đọc theo đúng
user/workspace, tránh đếm nguồn legacy hai lần. Profile dùng Beta(1,1):
`(tổng điểm + 1) / (số quan sát + 2)`, kể cả snapshot canonical. DB vẫn giữ
trung bình thô; đọc nhiều lần không làm trơn lặp hoặc sửa DB.
Lượt 26/10 bổ sung `server-quiz-grading:v1`: API quiz yêu cầu từng đáp án, tự
chấm theo khóa DB và lưu vector đáp án vào attempt/observation. Không dùng tổng
điểm client để ghi quan sát mới. Attempt lịch sử vẫn giữ nguyên; flashcard là
tự báo cáo. Việc người học có thể xem answer key nghĩa là đây không phải bài thi
có giám sát hoặc nhãn đánh giá kiến thức độc lập.

`LearningDecisionAgent` gọi profile rồi chọn ranking/diagnostic qua ToolRegistry.
Ranker hiện hành v11/diagnostic v9 lọc chủ đề, yêu cầu ít nhất hai quan sát có nguồn,
confidence concept và toàn hồ sơ đều >= 0,4; thiếu thì chẩn đoán thay vì tự gán điểm yếu.
Ngưỡng tổng được đồng bộ với Critic sau lỗi live ngày 26/10; không tăng confidence
hoặc nới gate kiểm chứng để cho qua. Quyết định
xét mastery, độ phủ và hạn ôn; giới hạn thời gian là mức nhỏ nhất từ request và
mục tiêu. Kế hoạch dài hạn vẫn cần đồng ý. P2 v6/P3 v14 ghi version trong trace.
Các điểm heuristic không phải xác suất đã calibration hay expected learning gain.

## 2. Dữ liệu lịch sử thật

- Nguồn: [CAHLR/pyBKT-examples, revision cố định](https://github.com/CAHLR/pyBKT-examples/tree/fc592907f41dfa0e71742ed1d24f1f6df08e1ad1/data), file `ct.csv`.
- README upstream quy nguồn Cognitive Tutor về DataShop/KDD Cup. Đây là **example
  subset**, không phải toàn bộ bộ dữ liệu hoặc official benchmark split.
- 16.857 tương tác, 587 người học ẩn danh, 12 kỹ năng; cột người học, `Row`,
  `KC(Default)`, `Correct First Attempt`. Không loại mẫu trong snapshot hiện tại.
- Split hash theo người học, seed 20261023: 352 train/117 dev/118 test;
  10.127/3.530/3.200 tương tác. Không trùng người học giữa các phần.
- Trong mỗi phần, dự đoán **trước** khi cập nhật đáp án hiện tại vào history.
  Prior kỹ năng và logistic chỉ fit train. C=1, seed cố định, không tìm tham số
  trên test. Dùng mọi câu kể cả cold start; không âm thầm chỉ lấy câu dễ.
- Lưu revision, Git blob, SHA-256, split, tham số và prediction. File gốc ở
  `server/evaluation/datasets/raw/cognitive_tutor_example/ct.csv`; không import
  thành hồ sơ user thật, không đưa raw CSV vào gói nộp trước khi rõ quyền tái phân phối.

Sáu baseline: prior chung, prior kỹ năng, đáp án gần nhất, trung bình tích lũy
cũ, Beta và logistic từ lịch sử. Metric: accuracy/AUC, Brier và log loss.
Brier/log loss thấp hơn là tốt hơn; bootstrap theo **người học**, không coi
hàng nghìn câu cùng người là các quan sát độc lập.

**Giới hạn:** đúng/sai lần sau không phải nhãn cho hành động học tốt nhất. Đây
là đánh giá phần learner state, không phải đánh giá toàn Agent hoặc causal policy.
Lượt đầu đã được đọc trước khi đưa Beta nhất quán vào runtime; lượt tiếp theo
ghi rõ là implementation/reproducibility check, không giả thành test chưa thấy.

## 3. Tình huống quyết định và baseline LLM

32 ca development, tám họ × bốn chủ đề: cold start, một quan sát, chủ đề không
liên quan, chủ đề rõ ràng, phiên ngắn, kế hoạch cần đồng ý, hạn ôn và thiếu nguồn.
Đặc tả ghi action/topic/time/approval mong đợi **trước inference**. Nhãn là
AI-authored specification, không phải chuyên gia hay dữ liệu người học thật.

Đối sánh weakest-only, due-first, Agent/tool thật và LLM-only cố định
`gemini-3.1-flash-lite`. LLM nhận cùng profile, goal và quy tắc về độ phủ,
thời gian, phê duyệt; không nhận expected output. Temperature 0, tối đa 300
output token, deadline 35 giây/call, không retry, không đổi model khi lỗi.
Không coi baseline đơn giản là toàn bộ phương pháp khuyến nghị hiện có.

Chấm tỷ lệ tuân thủ ràng buộc, lỗi provider và latency. 32 ca chỉ có tám template;
phân tích bootstrap theo họ và ghi là thăm dò, không khẳng định ý nghĩa thống kê
từ ba sai khác. Chưa có ground truth hành động tối ưu do chuyên gia hoặc đánh
giá trước/sau với người học; không tự sinh các nhãn đó rồi ghi là người chấm.

## 4. Tái lập

Trong backend Docker, dùng output directory mới, không ghi đè prediction:

```powershell
docker compose exec -T backend python -u -m evaluation.learning_decision_benchmark --model gemini-3.1-flash-lite --output-dir evaluation/results/your_new_learning_run
```

Không có `--model` thì chỉ chạy replay và ba cách deterministic, không phát sinh
call LLM. Cần key/quota trong cấu hình AI cho model cố định; không gửi key vào chat.
Runner sử dụng thư viện scikit-learn có sẵn, không thay dependency runtime.

Kết quả chính: `20261023_learning_decision_fixed_comparison/`; phân tích hậu
kiểm `analysis_posthoc.json`. Release recheck dùng đúng 32 input cũ, không gọi
lại LLM: `20261023_learning_decision_release_recheck/`. Kết quả v9 và runtime
v10 được phân biệt, không thay điểm phiên bản cũ. Báo cáo số liệu:
[bổ sung quyết định và citation](../cleanup/ARCHIVE.md#archived-0e6f7d2fe7b791ed).

Kiểm lại v11: `final_verification_campaign/20261026_learning_replay_v11/` chạy
cùng CSV và 32 input đã xem, không gọi LLM mới. Tỷ lệ tuân thủ 32 ca của Agent là
32/32; weakest-only và due-first đều 4/32. Đây là kiểm triển khai theo đặc tả,
không chứng minh lợi ích sư phạm. Brier test của estimator trung bình cũ là
0,2763, kém prior kỹ năng 0,2209; Beta là 0,2328 và logistic lịch sử 0,2152.
Không dùng kết quả này để tuyên bố toàn Agent tốt hơn baseline. Kết quả LLM v10
lịch sử vẫn giữ nguyên; không gán chúng thành lượt so sánh model mới cho v11.
