# Bổ sung quyết định học tập và sửa attribution

**Đề tài:** Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu
đa phương thức và ra quyết định học tập cá nhân. **Ngày:** 23/10/2026.

## 1. Đã sửa trong sản phẩm

- Chat không tự gắn citation bằng từ trùng, không lấy nguồn đầu tiên hoặc mọi
  nguồn truy hồi khi câu trả lời không dẫn nguồn. Code/Markdown links không bị
  hiểu là nguồn; số nguồn bị khuyết không trỏ nhầm sang phần tử kế bên.
- Standard RAG lọc nguồn trước SSE và khi lưu DB, giữ ID/số gốc khi reload.
  Coverage guard thay kết luận phủ định toàn nguồn chưa kiểm đủ bằng giới hạn,
  giữ phần có nguồn và số cột của bảng. Không tự tăng điểm chất lượng để đạt test.
- Decision Engine tôn trọng phiên học 2-5 phút và mục tiêu có giới hạn chặt hơn;
  chủ đề yêu cầu không bị lẫn với môn có điểm thấp nhưng không liên quan.
- Hồ sơ canonical/legacy cùng dùng Beta(1,1), giảm độ cực đoan sau ít quan sát;
  đọc hồ sơ không sửa dữ liệu hoặc làm trơn nhiều lần. UI ghi điểm `/100`, không
  trình bày heuristic thành xác suất thành công.
- Runtime: ranker v10/diagnostic v9, P2 v6/P3 v14, cache v10. Critic v9 không
  chỉnh theo các output test RAGTruth đã mở. Không chạy lại toàn bộ E2E theo yêu cầu.

## 2. Thực nghiệm lịch sử học tập

Bổ sung Cognitive Tutor example từ repo pyBKT, revision khóa: **16.857 tương tác,
587 người học, 12 kỹ năng**. Split không trùng người học: 352 train/117 dev/118
test; test có 3.200 tương tác. Dự đoán trước khi đưa đáp án hiện tại vào history;
prior/logistic chỉ fit train. Đây là split của nhóm trên example subset, không
phải official test của toàn bộ Cognitive Tutor.

| Cách ước lượng | AUC | Brier ↓ | Log loss ↓ |
|---|---:|---:|---:|
| Prior chung từ train | 0,5000 | 0,2343 | 0,6614 |
| Prior theo kỹ năng | 0,6250 | 0,2209 | 0,6318 |
| Đáp án gần nhất | 0,5921 | 0,3611 | 4,5229 |
| Trung bình tích lũy cũ | 0,6065 | 0,2763 | 2,0136 |
| Beta(1,1) | 0,6247 | 0,2328 | 0,6565 |
| Logistic từ lịch sử | 0,6638 | 0,2152 | 0,6178 |

Beta giảm Brier so với trung bình cũ. Bootstrap equal-weight theo 118 người học:
chênh lệch **-0,0472**, CI95% **[-0,0522; -0,0423]**. Nhưng Beta vẫn kém prior
kỹ năng; logistic tốt nhất trong các cách đã thử. Không triển khai trọng số
logistic học từ bài toán Cognitive Tutor vào môn học khác khi chưa xác minh
khả năng chuyển miền. Đây là predictive quality, không phải mastery gold hoặc
hiệu quả của đề xuất. Việc đưa Beta vào runtime sau khi đọc lượt pilot không
được coi là chứng minh độc lập rằng phiên bản sản phẩm mới đã thắng trên test mới.

## 3. Đối sánh hành động

32 tình huống đặc tả development, tám họ × bốn chủ đề; Agent chạy thật qua
ToolRegistry, không dùng mock để tạo quyết định. Profile đầu vào là fixture,
không phải DB người học. LLM cố định Lite nhận cùng profile/goal và policy,
không nhận expected output; không đổi model/retry để lấy kết quả đẹp.

| Phương pháp | Đạt mọi ràng buộc | Lỗi provider | Median phần ra quyết định |
|---|---:|---:|---:|
| Weakest-only | 4/32 | 0 | < 1 ms |
| Due-first | 4/32 | 0 | < 1 ms |
| LLM-only cố định | 29/32 | 0 | 2.235 ms |
| Agent + tool/ranker | 32/32 | 0 | < 1 ms |

Latency Agent là phần profile-fixture/ranker nội bộ, **không phải** toàn bộ
Chat, DB, Critic, network hoặc thời gian làm bài. Ba sai khác của LLM là chọn
luyện quiz thay vì flashcard đã đến hạn trong đặc tả. Chưa thể từ đó kết luận
luyện quiz kém về sư phạm. Bootstrap theo tám họ: chênh lệch tuân thủ 9,375 điểm
phần trăm, CI95% **[0; 28,125]**, chưa chứng minh ưu thế chắc chắn. Các nhãn do
AI soạn từ ràng buộc, không phải chấm mù/expert labels. Hai luật đơn giản là
baseline chẩn đoán, không đại diện cho mọi recommender hiện có.

Đối sánh này thuộc ranker v9. Sau sửa phân biệt "Based on my quiz..." và chủ đề
cụ thể, ranker v10 có release check riêng trên đúng input, không chạy lại LLM.
Lượt release này đạt **32/32**, checksum app trước/sau giữ nguyên;
`20261023_learning_decision_release_recheck/` lưu output và manifest riêng.
Không ghép các lượt thành một benchmark mới chưa từng thấy.

![Trạng thái học và tuân thủ ràng buộc là hai phép đo khác nhau](../submission/submission_figures_decision_20261023/learning_state_and_decision_constraints.png)

## 4. Bằng chứng và phạm vi kết luận

- Kiểm kỹ thuật phần sửa: 104 test backend liên quan đạt, lượt chốt bổ sung
  55/55 đạt; 7/7 test parser citation, TypeScript, ESLint và production build
  đạt. Hai flow Chat/Agent qua PlantUML checkonly. Các lượt giao nhau không
  cộng vào tổng và không thay cho lượt full backend hoặc browser cũ.

- `server/evaluation/results/20261023_learning_decision_fixed_comparison/`:
  protocol trước inference, split, tham số train, prediction từng câu/ca,
  summary và checksum; source/dataset/runner không đổi trong lượt.
- `analysis_posthoc.json`: phân tích lại prediction đã có, không suy diễn thành
  một lần đo độc lập. CSV gốc không đưa vào ZIP nộp trước khi rõ quyền phân phối.
- `20261024_source_coverage_replay.json`: áp dụng guard vào đúng câu CSV đã
  lưu; giữ phép đếm 50 mỗi lớp, thay một đoạn kết luận quá rộng, chạy lặp không
  thay tiếp. Đây là replay offline, không phải lần gọi provider/API mới.
- [Protocol quyết định](../../research/LEARNING_DECISION_PROTOCOL.md) ghi lệnh tái lập.

Đã bổ sung dữ liệu và thực nghiệm cho phần quyết định thay vì chỉ có UI hoặc
rule chưa được đo. Vẫn chưa có nhãn hành động tối ưu của chuyên gia hay thử
nghiệm learning gain; không thể thay bằng dữ liệu tự sinh và tự xác nhận. Các
kết quả MultiModalQA/RAGTruth và yêu cầu tái lập năm paper giữ phạm vi riêng,
không dùng sáu predictor hoặc bốn policy ở đây để tuyên bố đã tái lập năm paper.
