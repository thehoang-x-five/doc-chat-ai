# Kiểm ràng buộc source-only — 09/11/2026

Điều hướng: [policy review](POLICY_AND_DOC_REVIEW.md) · [kế hoạch chính](../IMPLEMENTATION_PLAN.md).

## Phạm vi thay đổi

| File | Thay đổi |
|---|---|
| `server/app/schemas/chat.py` | Field `source_constraint: "source_only" | null` cho Send/Edit/Stream; reject image và budget không đủ cho P3. |
| `server/app/api/v1/chat.py` | Truyền field qua cả ba call site pipeline. |
| `server/app/services/conversation/chat_pipeline.py` | Metadata/cache identity, không dùng response-cache thường cho source-only; sau safety đưa qua P3, giữ model yêu cầu; default Hybrid giữ nguyên. |
| `server/app/services/agentic/contracts.py` | ExecutionContext typed, scope tài liệu/P3 và policy version; checkpoint giữ constraint, từ chối version không hỗ trợ. |
| `server/app/services/agentic/tool_registry.py` | Tool idempotency identity có constraint. |
| `server/app/services/agentic/workflow_engine.py` | System prompt strict và hash thực; không dùng learner-only/learner decisions cho source-only; recovery không được thay constraint/version. |
| `server/app/services/agentic/finalizer.py` | Kiểm constraint/scope bất biến; chỉ output P3 có factual claim đã kiểm và citation tài liệu; khóa/kiểm membership, tài liệu active và canonical Chunk trước commit. |
| `server/tests/test_source_constraint.py` | 28 ca parameterized: schema, cache, full pipeline, errors, model/prompt, persistence/recovery, archive/publication và từng factual claim còn lại trong prose/table partial. |
| `docs/chat_modes_matrix.md`, `docs/API_REFERENCE.md` | Ghi hợp đồng mới và giới hạn chính xác. |

Không sửa model DB, migration, Agent CRUD, deploy hoặc `.env` trong phần source-only.
Những thay đổi Agent CRUD song song do luồng riêng sở hữu.

## Kết quả hiện có

| Kiểm | Kết quả / giới hạn |
|---|---|
| `python -m compileall -q` với các file Python sửa/thêm | PASS. Đây chỉ là syntax/compile, không phải runtime. |
| AST parse các file sửa/thêm | PASS. |
| AST call forwarding Stream/Send/Edit | 3/3 call site có `source_constraint=data.source_constraint`. |
| `git diff --check` | PASS ở thời điểm kiểm. |
| Host Python 3.14 chạy pytest | Không chạy được: `No module named pytest`, dừng trước collection. |
| Host Python 3.11 kiểm pytest | Không có module pytest; không cài package vào host hoặc serving container. |
| Docker từ sandbox subagent | Pipe `dockerDesktopLinuxEngine` bị Access denied; Docker/test-stack do luồng chính điều phối để tránh hai luồng thao tác cùng DB. |
| Runtime suite trong Docker | **28/28 PASS**, 29,33 giây trên DB/Redis riêng; [JUnit](evidence/backend-source-only-rerun.xml). |
| Serving HTTP thật | **70/70 PASS** trong smoke tổng, gồm empty-source SSE/persist/reload/cleanup; [receipt](evidence/live-http-smoke-20261109.json). Không phải live provider generation. |
| FE source-only Send/Edit/reload/scope | **10/10 PASS** với API/SSE fixtures tường minh; [phạm vi browser](BROWSER_VERIFICATION.md). |

Lệnh suite đề nghị trên **DB/Redis thử riêng**, chỉ một suite cùng lúc:

```text
python -m pytest tests/test_source_constraint.py tests/test_unified_chat.py tests/test_chat_modes_matrix.py tests/agentic/test_contracts_router_budget.py tests/agentic/test_tool_registry_boundaries.py tests/agentic/test_workflow_integration.py -q --disable-warnings
```

Test source-only dùng PostgreSQL/Redis và pipeline/persistence thực với retrieval/
provider doubles có nhãn, không tiêu quota model thật. Kết quả không thay live-provider,
semantic evaluation độc lập, mọi tiêu chí nghiệm thu hoặc chứng nhận 100% sản phẩm.

## Những việc vẫn ở plan

Natural-language source-only inference, adaptive knowledge navigation BUILD-50..53,
external grants/Deep Research BUILD-70..74 và source-only image/Study actions chưa
được thêm bởi lát cắt này. Những phần này không được đánh dấu hoàn thành.

