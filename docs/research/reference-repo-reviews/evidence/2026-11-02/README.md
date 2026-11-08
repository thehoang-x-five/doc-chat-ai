# Minh chứng khảo sát ngày 02/11/2026

Các test dùng dữ liệu tổng hợp hoặc mock, không phải lượt chạy provider/CLI
thật và không tăng số criterion nghiệm thu TheDocAI.

## FE workspace

Các đợt UI có receipt/ảnh riêng và hash source trước/sau. Xem
[báo cáo tích lũy](../../FE_WORKSPACE_CHANGELOG_2026_11_02.md) để phân biệt
shell, Studio, menu block và port cụm UI DeepTutor. Thư mục
[`fe-deeptutor-ui`](fe-deeptutor-ui/result.json) giữ snapshot 124 browser checks
với API/SSE doubles và 19 ảnh. Không có tài khoản, prompt riêng tư, file media
người dùng hoặc credential thật trong các fixture này. Đây không phải lượt
kiểm nghiệm DeepTutor backend hay generation/provider TheDocAI thật.
Lượt cuối [`fe-deeptutor-ui-responsive`](fe-deeptutor-ui-responsive/result.json)
giữ 125/125 checks sau khi bổ sung tự giãn tiêu đề dài khi resize/font load;
receipt 124 ca vẫn giữ nguyên như snapshot trước bổ sung này.

| Receipt | Phạm vi | Kết quả |
|---|---|---|
| [Xiajiao TAP](xiajiao-tests.tap) | Ba file test upstream, bản sao riêng | 53 passed |
| [Xiajiao boundaries](xiajiao-boundaries.json) | Synthetic executor/condition/ingest helpers | Sáu quan sát, gồm phản ví dụ lỗi |
| [OpenAgents connector TAP](openagents-connector-tests.tap) | Tám file test Node | 220 passed, 1 Unix-only skipped |
| [OpenAgents ONM JUnit](openagents-sdk-tests.xml) | Addressing, events, pipeline | 65 passed |
| [OpenAgents backend JUnit](openagents-backend-tests.xml) | Chín module, SQLite fixture | 219 passed |
| [OpenAgents boundaries](openagents-boundaries.json) | Legacy SDK gateway method và AgentTool | Ba quan sát helper |
| [Source audit](source-audit.json) | Hash và kiểm cú pháp có ghi rõ scope | Không lỗi cú pháp trong phần được kiểm |

Harness được giữ cùng thư mục: [Xiajiao](probe_xiajiao.cjs),
[OpenAgents](probe_openagents.py), [test launcher](run_openagents_checks.py),
[source audit](audit_sources.py). Source audit không chứng minh logic đúng;
method AST probe không tương đương gọi đầy đủ network/API.

## Chạy lại

Repo tham khảo được ghim bằng đường dẫn local trong harness. Không dùng
production config hoặc key; không chạy daemon installer hay Docker Compose.

Xiajiao cần bản sao `server/`, `public/`, `package.json`, `package-lock.json`
trong `%TEMP%/reference-repos-review-20261102/xiajiao/` và dependency được cài
theo lock. Harness có thể sửa state tổng hợp của bản sao, không trỏ nó vào repo gốc.
Node upstream test dùng Node 22.14.0; các lệnh Node và version repo nằm trong báo cáo.

`run_openagents_checks.py sdk` chạy ba test ONM bằng Python được dùng gọi script;
`run_openagents_checks.py backend` chạy chín test backend. Backend cần dependency
tương thích; lượt ghi nhận dùng venv kế thừa host, FastAPI 0.121.0 và Starlette
0.49.3. Fixture dùng DB SQLite riêng và key provider bị bỏ khỏi environment.
Không dùng kết quả đó để xác nhận migration/locking PostgreSQL hoặc full environment.

Các harness probe/test launcher mặc định ghi artifact vào thư mục Temp nêu trên;
có thể đặt `REFERENCE_REVIEW_WORK_DIR` cho một thư mục làm việc riêng khác.
`audit_sources.py` ghi cạnh script được thực thi. Không ghi đè receipt đã lưu
khi chạy lại: dùng bản sao script và thư mục kết quả mới, so commit/hash trước.

Đợt khảo sát không khởi động hai app đầy đủ và không cung cấp URL mới. Xiajiao
entrypoint gốc có hành vi giết process giữ port, vì vậy không chạy trực tiếp
trên máy phục vụ hệ thống khác. Môi trường Python thử vẫn có dependency host
không đạt `pip check`; đọc giới hạn cụ thể trong báo cáo OpenAgents.

## Kiểm tra hồ sơ

Đã so SHA-256 của 11 file receipt/harness khi sao chép vào thư mục này.
Source audit ghi 62 file JavaScript server Xiajiao (bản sao khớp source gốc)
và 297 file được chọn của OpenAgents; JavaScript connector chỉ hash, không
được tính vào kiểm cú pháp Python/JavaScript server.

`python -B scripts/test_documentation_maintenance.py`: **14 test đạt**. Lượt
gọi trước qua `unittest scripts.test_documentation_maintenance` thiếu script
directory trong import path; đây là lỗi cách gọi harness, không phải sản phẩm.
Catalogue được cập nhật. Audit toàn docs kiểm 1.371 liên kết, không thiếu local
evidence/contract trong scope kiểm; vẫn báo PDF cũ
`docs/research/52300082_52300065_52300038.pdf` không tồn tại (cũng đã báo trước
đợt khảo sát này). Không sửa/xóa tham chiếu hay giả tạo PDF để ép gate đạt.
