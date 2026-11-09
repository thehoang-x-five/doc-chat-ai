# Kiểm thử và vận hành — lát cắt Agent 09/11/2026

Điều hướng: [bàn giao](README.md) · [plan chính](../IMPLEMENTATION_PLAN.md).

Chốt kiểm hẹp ngày **10/11/2026** cho lượt bắt đầu 09/11. Không thay các receipt
lịch sử hoặc ledger 644. Các kiểm đã chọn đạt; đây chưa phải toàn bộ sản phẩm,
live-provider generation hoặc nghiệm thu nghiên cứu.

## Môi trường

- Docker Desktop được khởi động theo yêu cầu; stack hiện có được giữ nguyên.
- Backend/DB kiểm thử dùng container riêng `thedocai-agent-build-test`, database
  `agent_build_20261109` và Redis DB 14; không cài pytest vào serving backend.
- FE đích `fe/`, Vite cổng **5174**. `frontend/` mặc định vẫn ở cổng 5173.
- Không copy `.env`, không reset PostgreSQL/MinIO/Neo4j volume.
- Đã sao lưu serving DB vào `server/storage/agent-build-20261109-pre-migration.dump`
  (không commit/đưa dữ liệu DB vào hồ sơ docs). DB phục vụ ban đầu ở
  `ingestion_product_guards_v1`; upgrade bổ sung qua `learning_planner_v1` tới
  `dynamic_agent_definitions_v1` đạt. Không downgrade DB phục vụ.
- Trước migration: broker unacked=0, jobs/runs hoạt động=0, kết nối API=0.
  Tiến trình API hiện tại khởi động sau thay đổi finalizer; OpenAPI thật và smoke
  HTTP xác nhận API mới đã được nạp. Không restart riêng worker để chạy test.
- [Trạng thái cuối 10/11](evidence/runtime-final-20261110.json): FE 5174 và
  API health đều HTTP 200, 13 container phục vụ healthy, DB đúng revision mới.
  Helper kiểm thử đã dừng sau khi lưu receipt; giữ DB thử để có thể đối chiếu.

## Kết quả thực chạy

| Kiểm | Trạng thái | Ghi chú |
|---|---|---|
| Python syntax/AST và API forwarding source constraint | PASS | Kiểm hẹp, không thay test runtime |
| `git diff --check` | PASS | Source và docs đã kiểm |
| Fresh Alembic upgrade trên DB thử | PASS | Qua `dynamic_agent_definitions_v1` |
| Downgrade/upgrade migration + Alembic check | PASS | Chỉ DB thử; không có schema drift |
| Backend Agent | **23/23 PASS**, 79,31 giây | PostgreSQL thật; model discovery double |
| Backend source-only | **28/28 PASS**, 29,33 giây | Pipeline/persistence thật; retrieval/provider doubles |
| Hồi quy Chat/Agent còn lại | **130/130 PASS** | Sáu file ngoài static contract, từ lượt regression-rerun |
| Static Chat contracts cuối | **21/21 PASS**, 12,74 giây | Đã sửa assertion cũ để kiểm cả default/source-only |
| FE unit | **119/119 PASS** | `npm test` |
| FE typecheck | PASS | Cả `tsconfig.app.json` và `tsconfig.node.json` |
| FE lint | PASS | `npm run lint` |
| FE parity | PASS | 11 route, 16 Study types; chỉ structural business parity |
| FE production build | PASS | Vite, 3.154 modules, 16,93 giây; có cảnh báo vendor chunk >500 KB |
| Browser Agent Manager/model/source-only | **22/22 + 6/6 + 10/10 PASS** | Chrome pointer/keyboard, fixture API/SSE; [phạm vi](BROWSER_VERIFICATION.md) |
| Serving HTTP + DB thực | **70/70 PASS** | Hai tài khoản synthetic, login thật, CRUD/ACL/history/membership và empty-source SSE |
| Docs contract literals | PASS | Không có contract drift trong docs gate |
| Docs toàn kho links/preservation | **Chưa đạt do baseline có sẵn** | Chi tiết ở dưới; không sửa receipt lịch sử để làm xanh |

Backend có **202 case riêng biệt đạt theo kết quả mới nhất**, không cộng lại
các case đã chạy nhiều lần. [Summary máy đọc](evidence/backend-test-summary-20261110.json)
ghi 23 Agent + 28 source-only + 130 hồi quy + 21 static. Đây là số test case
được chọn của lượt này, không phải 202 acceptance criteria mới.

## Receipt và lệnh chạy

- Agent: [JUnit](evidence/backend-agents.xml), [log](evidence/backend-agents.log).
- Source-only: [JUnit](evidence/backend-source-only-rerun.xml), [log](evidence/backend-source-only-rerun.log).
- Hồi quy sáu file và static trước sửa: [JUnit](evidence/backend-regression-rerun.xml),
  [log](evidence/backend-regression-rerun.log). Lượt này có 149 pass/2 fail;
  hai fail là literal assertion cũ trong static file, được chạy lại bên dưới.
- Static cuối: [JUnit](evidence/backend-static-contract-final.xml), [log](evidence/backend-static-contract-final.log).
- HTTP thật: [70-check receipt](evidence/live-http-smoke-20261109.json).
  Chỉ kiểm no-evidence/refusal, không gọi đây là provider generation đạt.
- Browser: [receipt và ảnh](BROWSER_VERIFICATION.md).

```text
docker exec thedocai-agent-build-test python -m pytest -q tests/agentic/test_agent_definitions.py
docker exec thedocai-agent-build-test python -m pytest -q tests/test_source_constraint.py
docker exec thedocai-agent-build-test python -m pytest -q tests/test_unified_chat.py tests/test_chat_modes_matrix.py tests/agentic/test_workflow_integration.py tests/agentic/test_tool_registry_boundaries.py tests/agentic/test_persistence.py tests/agentic/test_agent_runs_api.py tests/chat_flow_contract.py
docker exec thedocai-agent-build-test python -m pytest -q tests/chat_flow_contract.py
docker exec thedocai-backend python evaluation/agent_build_live_smoke.py --output /app/evaluation/results/agent_build/live_smoke_<new-id>.json
```

Smoke không ghi đè output có sẵn. Nó dùng service-issued session, không in/lưu
password/JWT và dọn chính xác hai tài khoản/hai workspace đã tạo; cleanup đạt.

## Gate tài liệu còn lệch từ baseline

[Audit 2.197 local links](evidence/documentation-audit-20261110.json) phát hiện
PDF `docs/research/52300082_52300065_52300038.pdf` đã thiếu trước lượt này và
64 tham chiếu evidence lịch sử chỉ có ở môi trường gốc. Không tạo file giả.
37 lỗi preservation đều ở file **không thay đổi so với Git HEAD** trong lượt
này; 32/37 khớp hash manifest khi chuẩn hóa CRLF thành LF và Git blob cũng
khớp. Những mục còn lại là baseline lệch/missing đã có. Không đổi manifest,
Markdown lịch sử hoặc nội dung receipt để che sự khác biệt này.
[Lượt cuối 2.231 links](evidence/documentation-audit-final-20261110.json) giữ
cùng các lỗi baseline, không có link hỏng trong thư mục bàn giao mới và không
có lỗi literal contract. [Source manifest](evidence/source-manifest-20261110.json)
ghi hash file implementation/tài liệu thay đổi cho người nhận việc.

## Lỗi hạ tầng đã giữ lại

Lượt `npm ci` đầu bị sandbox chỉ cho dùng cache (`ENOTCACHED`), lượt sau tải
dependency thành công. Lượt Node test trong sandbox gặp `spawn EPERM`, không
phải 11 lỗi assertion. Có lượt npm/TypeScript/Vite không khởi động do thiếu
commit memory của Windows; Vite ghi lỗi Rust allocator. Chạy lại tuần tự với
`RAYON_NUM_THREADS=1` và bộ nhớ Node giới hạn. Không đổi system pagefile hoặc
dừng worker đang phục vụ để làm kết quả kiểm thử đạt.

Runtime logs và ảnh browser nằm trong `fe/test-results/` (git-ignored). Receipt
nhỏ đã được lưu trong thư mục docs này. Không gán các lần hạ tầng lỗi
thành PASS; chỉ kết quả chạy lại đúng phạm vi được tính.

Lượt backend đầu bị ngắt có [107 pass/2 fail](evidence/backend-source-regression.log):
một fixture provider gán document ID không tồn tại nên vướng FK trước khi đến
provider; một assertion tìm literal `True` cũ. Lượt còn lại có thêm hai literal
assertion tương tự trong static file. Đã sửa fixture bằng Document synthetic
thật và sửa assertion AST để kiểm **default=True, source_only=False**; không
nới guard sản phẩm. Giữ nguyên cả hai receipt lỗi cùng kết quả chạy lại.

FE parity trước sửa vướng CRLF trong helper bỏ `panelId`; chuẩn hóa line endings
trước so sánh, giữ negative checks cho handler khác nhau. Không sửa renderer
hoặc business view để ép parity đạt.
