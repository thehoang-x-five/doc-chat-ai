# Minh Chứng Tool Agent21/11

[Báo cáo triển khai và đối chiếu](../../../../../agent-build-2026-11-13/AGENT_TOOLS_2026_11_21.md)
ghi rõ source, grant, kiểm thử kỹ thuật và phần chưa đo model thật.

- actor-workspace v1/v2/v4 giữ lỗi fixture/assertion của test, không ghi đè.
  V3=46 đạt; v5=89 đạt trên source numeric-pagination cuối.
- Broad v1=839, v2=842 đạt trước chuẩn hóa1.0 cuối; không gán source hash mới
  ngược cho receipt sớm. Sổ tay82 đạt, DB/migration riêng. Model doubles không
  chứng minh Agent chọn tool tốt hơn hoặc ngang Chat trong thực tế.
- Catalog-only kiểm app đang phục vụ và hash protected data của đúng huhuhu,
  đạt5/5, không tạo AI turn/room, sửa Agent/grant, xóa nguồn hoặc xuất credential.
  Phiên QA revoke, active0; smoke15/15 chỉ HTTP/API/health, không AI score.
- upstream-fingerprint ghi checkout DeepTutor/commit/license/files đã đọc;
  không vendor/install DeepTutor hoặc copy phạm vi quyền của upstream.
- source-fingerprint và manifest dùng SHA256 cho source cuối/artifact hoàn tất.
  Không có .env/credential, không sửa pack20/11, số nghiên cứu hoặc ledger644.

Năm tool mới là source list/exact canonical chunks và public room draft
list/read/search. Agent cũ không tự có grant mới. Không filesystem/exec/web,
không coi draft/metadata là citation hoặc tool count là chất lượng trí tuệ.
