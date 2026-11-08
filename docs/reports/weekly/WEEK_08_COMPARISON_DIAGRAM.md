# Sơ đồ đối sánh - tuần 8

```mermaid
flowchart LR
  A["MultiModalQA dev<br/>70 câu, cùng tập ứng viên"] --> B["BM25"]
  A --> C["Vector văn bản"]
  A --> D["Kết hợp văn bản"]
  A --> E["Kết hợp văn bản + ảnh + bảng"]
  B --> F["Recall@5, Hit@5<br/>ĐÃ TÍNH LẠI TỪ PREDICTION"]
  C --> F
  D --> F
  E --> F

  G["RAGTruth train<br/>20 mẫu QA cân bằng"] --> H["Critic prompt v4"]
  H --> I["Precision, Recall, F1<br/>ĐÃ TÍNH LẠI TỪ PREDICTION"]

  J["10 tài liệu mới<br/>upload → OCR/index/enrich"] --> K["10/10 READY_ENRICHED"]
  K --> L["12 lượt Chat API thật<br/>6 đạt, 6 không đạt"]

  N["3 câu dev cục bộ<br/>văn bản, bảng, ảnh"] --> O["B0, B1, B2, B3<br/>P0, P1, P3"]
  O --> P["Đã chạy E2E<br/>token-F1, citation-F1, latency"]

  Q["MultiModalQA / RAGTruth<br/>split khóa, cùng model/top-k/ngân sách"] -.-> R["Baseline paper + Agent<br/>nhiều mẫu và seed"]
  R -.-> S["Claim-level/citation, task completion,<br/>độ tin cậy và chi phí thực<br/>CHƯA CÓ KẾT LUẬN CHÍNH THỨC"]
```

Đường liền là phép đo đã có; đường đứt là phép đối sánh nghiên cứu chưa hoàn tất. Hai nhánh trên cùng phản ánh hệ thống nhưng dùng **dữ liệu khác nhau**, không gộp điểm số. MultiModalQA đo truy xuất/hỏi đáp đa phương thức; RAGTruth đo phát hiện nội dung không được nguồn hỗ trợ. Kết quả 70/20 mẫu là prediction dev từ 27/09 tính lại ngày 05/10. [Lượt E2E cục bộ ngày 06/10](../history/E2E_COMPARISON_2026_10_06.md) chạy model thật trên ba câu riêng, chưa phải benchmark hai dataset này. Pilot mã hóa ảnh trên CPU ngày 05/10 đã dừng vì chưa tạo prediction, không tính là kết quả.
