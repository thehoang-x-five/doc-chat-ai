# Minh Chứng Chất Lượng Chung20/11

[Báo cáo source và kết quả](../../../../../agent-build-2026-11-13/UNIFIED_QUALITY_2026_11_20.md)
phân biệt hồi quy kỹ thuật, component doubles, serving UI và model thật.
Không coi thư mục này là chứng nhận CAP26-03..08 hoặc trí tuệ ngang Chat.

- `unified-quality-...v3.xml`:785 hồi quy đạt; v1=198 trên lát cắt trước,
  v2=533 đạt/3 lỗi fixture quyền/schema, giữ nguyên.
- `unified-assistance-...v1.xml`:182 kiểm source policy/assistance/Chat/actor
  trên source helper v4, gồm repair/caller reserve/negative source grammar.
- `notebook-quality-...v10.xml`:79 đạt, DB/migration riêng, model doubles;
  có source-revocation/hash, safety, history/replay/reset và page-only.
- Giữ các v1/v4/v7 lỗi setup/fixture; không ghi đè receipt cũ để nhận100%.
- Live huhuhu v1=6/8, v2=8/8; mở rộng v3=7/12. Bốn câu Python v3 có nội dung
  hữu ích nhưng source intent/metadata sai; một Chat partial còn fallback chung.
  Các lượt tiếp theo phải đọc từng receipt riêng, không cộng ca đạt giữa lượt.
- Live v4=12/12; v6=13/15 gồm basic12/12, team1/3. V8 basic12/12; v7/v9/v10
  chia lượt vẫn chưa đạt, dù quan sát được handoff có public citation và
  structured carry đúng exchange. Giữ32.000 theo user, không tăng64.000.
- Rộng v4=806, continuation/context v5=61, review-provenance135, Sổ tayv13=79;
  đây là test kỹ thuật. Lượt budgetv2 lỗi đường dẫn test được giữ, không collect.
  Browser Sổ tay44 và serving v8=28, smoke15 có receipt riêng, không AI score.
- Browser Sổ tay dùng API/SSE doubles, serving Chat/Agent/nhóm đọc kết quả đã
  lưu bằng auth thật. Screenshots không chứng minh model quality/long memory.
- Idle guards chỉ đọc active runs/jobs và6 workers; không hủy job để triển khai.
  Migration additive và image rollback giữ dữ liệu cũ. Không xóa thêm room.

`source-fingerprint.json` ghi source cuối; không gán hash đó ngược cho source
trước ở v1/v2/v3. `manifest.json` kiểm hash các artifact hoàn tất, không chứa
token, .env hoặc tài khoản/provider credential. Các số nghiên cứu23/10 không
được đo lại trong chiến dịch vận hành này. Checklist644 giữ gate mới để trống.
