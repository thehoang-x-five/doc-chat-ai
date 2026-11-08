# Kiem thu lai ma tran 55 tieu chi - 10/10/2026

Workspace moi `huhuhu`: `322ee8a9-ddc2-445d-9f71-af0b9f91829b`. Day la kiem thu Docker local tren source/worktree hien tai, khong phai chung nhan production. Ma tran goc va dinh nghia tung tieu chi: `FULL_FLOW_55_TEST_MATRIX_2026_10_05.md`.

## Chung cu moi

- Fresh upload 10/10, `READY_ENRICHED` 10/10, 417 chunks, 13 multimodal assets/embeddings, 30 OCR/Index/Enrichment jobs `DONE`, 0 active job. `server/evaluation/results/internet_course_e2e/20261010_huhuhu_full55/summary.json`.
- Chat E2E **2/12**: metadata tool va no-source refusal pass; 10 ca khac fail. RAG/Agent gap `ProviderException: No available AI providers`; CloudCode tra HTTP 429/quota trong log. Khong co citation o 10 ca fail. P95 49.7 giay tren 12 turn tuan tu **khong co y nghia SLO** vi phan lon la loi.
- Study: **0/16** artifact `DONE`/reload; ca 16 job `ERROR`, worker log cung bao `No available AI providers`. `server/evaluation/results/full_flow_55/20261010_huhuhu_study_16.json`.
- API/ACL probe: **15/15** HTTP status dung, gom owner, unauthenticated va foreign-account access. Probe doc AgentRun that nhung AgentRun nay `failed`, khong chung minh Agent output. `server/evaluation/results/full_flow_55/20261010_huhuhu_api_probe.json`.
- Backend `pytest -q tests`: **783 passed, 1 failed**. Test approval owner/revoked-member tra 422 sau khi them lai membership; chay rieng test do pass (flaky chua giai thich). Frontend ESLint va production build pass; HTTP `:5173` va `/api/health` 200. Alembic o `ingestion_product_guards_v1 (head)`, `alembic check` khong phat hien schema drift. OCR worker bao `unhealthy` trong luc van hoan tat 10/10 ingestion; can sua/kiem tra healthcheck.

Ky hieu: **LIVE** = nhanh duoc neu co bang chung live dat; **MOT PHAN** = chi mot phan tieu chi dat; **FAIL** = gate hien tai khong dat; **AUTO** = chi duoc phu boi suite tu dong, khong live E2E lan nay; **CHUA** = chua du bang chung. `AUTO` va `MOT PHAN` khong duoc cong thanh pass product.

| # | Tieu chi ngan gon | 10/10 | Can cu/gioi han |
|---:|---|---|---|
| 1 | Auth/session | AUTO | Suite pass phan lon; khong di qua form/browser. |
| 2 | OAuth callback | AUTO | Khong IdP/restart live. |
| 3 | Workspace CRUD/role | MOT PHAN | Tao workspace moi; khong live du role/mutation. |
| 4 | Workspace ACL/IDOR | LIVE | 15/15 probe, gom foreign account. |
| 5 | API key encryption/rotation | AUTO | Khong rotation production. |
| 6 | Model Auto/quota/fallback | FAIL | CloudCode 429, sau do khong con provider kha dung. |
| 7 | Credential scope/process | AUTO | Khong fault-inject multi-process. |
| 8 | Upload validation | MOT PHAN | 10 dinh dang live; invalid/malware chi contract. |
| 9 | Video/malware policy | AUTO | Khong malware scanner production live. |
| 10 | Concurrent duplicate upload | AUTO | Khong ban request dong thoi live. |
| 11 | Extract da dinh dang | MOT PHAN | PDF/HTML/CSV/JSON/TXT/MD/PNG/JPG/XLSX/DOCX; chua audio/URL. |
| 12 | Clean/structure/chunk | MOT PHAN | 417 chunks; chua gold-set extraction. |
| 13 | Embedding/index/graph | MOT PHAN | 10 Enriched, 13 multimodal embeddings; chua gold recall. |
| 14 | Ingestion reconcile/failure | AUTO | Khong kill worker live. |
| 15 | Reindex/version race | AUTO | Khong reindex dong thoi live. |
| 16 | Retrieval da nguon | FAIL | 10/12 Chat fail do provider; khong danh gia duoc answer. |
| 17 | Selected-doc scope | MOT PHAN | Runner truyen selected IDs, ACL pass; generation fail. |
| 18 | RRF/dedup/rerank/top-k | AUTO | Khong locked recall@k benchmark. |
| 19 | No-source/fallback | MOT PHAN | No-source refusal pass; provider fallback fail. |
| 20 | Citation/claim/reload | FAIL | Cac cau can nguon khong co citation vi generation fail. |
| 21 | Intent/tool/negation | MOT PHAN | Metadata tool pass; cac nhanh con lai chua live du. |
| 22 | Follow-up/mode context | FAIL | Follow-up Chat fail. |
| 23 | RAG-only factual boundary | MOT PHAN | No-source refusal pass, answer co nguon fail. |
| 24 | Hybrid Standard RAG | FAIL | Khong co successful answer trong fresh run. |
| 25 | LLM-only isolation | FAIL | Case LLM-only khong dat gate. |
| 26 | Input image/image generation | CHUA | Native-image case fail; khong test generation. |
| 27 | Document/Study tool route | MOT PHAN | Metadata pass; 16 Study job duoc tao nhung deu ERROR. |
| 28 | Multi-tool partial failure | AUTO | Khong live batch chu dich. |
| 29 | Guardrail/PII/injection | AUTO | Khong red-team live. |
| 30 | SSE timeout/cancel/duplicate | AUTO | Khong disconnect live. |
| 31 | Edit CAS/rollback | AUTO | Khong kill/retry live. |
| 32 | Save/reload/cache/delete | MOT PHAN | Chat error duoc luu; khong kiem du mutation/cache. |
| 33 | Complexity router P3 | MOT PHAN | Co AgentRun, nhung 3 run `failed`. |
| 34 | P0-P3 variant | CHUA | Khong so sanh live du 4 variant; P3 fail. |
| 35 | Typed DAG scheduler | AUTO | Contract only. |
| 36 | Evidence/provenance/conflict | CHUA | Khong co P3 answer thanh cong. |
| 37 | Learner profile timeout/empty | CHUA | Khong co LearningDecision live moi. |
| 38 | Critic citation gate | CHUA | Khong co final answer de adjudicate. |
| 39 | Budget/provider usage | AUTO | Khong doi soat bill/provider. |
| 40 | Recovery lease/idempotency | AUTO | Khong kill worker live. |
| 41 | Approval/revoke | FAIL | Full suite approval 422 mot lan, target rerun pass; khong co approval live moi. |
| 42 | Short/long/graph memory | AUTO | Khong do full recall trong workspace moi. |
| 43 | Pending fact approve/reject | AUTO | Khong co candidate live de mutate. |
| 44 | Memory scope/invalidation | MOT PHAN | Foreign ACL pass; invalidation khong live. |
| 45 | 16 Study types | FAIL | 0/16 DONE/reload, provider unavailable. |
| 46 | Study source/model/no-content | FAIL | Selected-source jobs ERROR; cac bien the khac chua live. |
| 47 | Study queue/poll/retry/cancel | MOT PHAN | Create/poll den ERROR hoat dong; retry/cancel chua live. |
| 48 | Quiz/Flashcard observation | CHUA | Khong tao duoc Quiz/Flashcard moi de submit. |
| 49 | Audio/video/export | FAIL | Audio script va five-minute lesson ERROR; khong co MP4 live. |
| 50 | UI responsive/paging | CHUA | Build/lint va HTTP 200, khong browser interaction/screenshot. |
| 51 | Analytics/feedback/notification | MOT PHAN | Analytics owner/foreign pass; hai nhanh con lai chua live. |
| 52 | Migration/restart/degraded | MOT PHAN | Local schema/health pass; OCR worker unhealthy; khong production rollback. |
| 53 | IDOR/SSRF/token/rate limit | MOT PHAN | IDOR live pass; phan con lai contract only. |
| 54 | Locked benchmark/expert/baseline | CHUA | Khong chay khoa benchmark/blind expert lan nay. |
| 55 | Soak/load/provider fault/SLO | FAIL | Quota 429 va provider unavailable; khong co soak da user. |

## Ket luan

**Chua dat product release gate.** Khong the ket luan 55/55: mot so flow moi chi co contract test, con core Chat/Study dang khong kha dung voi provider hien tai. Uu tien: (1) khac phuc quota/credential va co provider fallback that, rerun fresh Chat 12/12 + Study 16/16; (2) tim nguyen nhan test approval 422 va OCR healthcheck; (3) sau do kiem thu browser, audio/URL, malware production, fault/load va benchmark/expert. Khong dung ket qua pass lich su thay cho run moi.

## Chat rerun 13/10/2026

Rerun day du 12 Chat cases tren **cung workspace `huhuhu`**: **2/12 pass**, van chi la metadata tool va no-source refusal. 10 ca con lai khong co citation; Standard RAG bao `ProviderException`, backend log ghi CloudCode HTTP 429 va `Cloud Code is temporarily rate limited`. Artifact: `server/evaluation/results/internet_course_e2e/20261013_huhuhu_chat_rerun/summary.json`. Run nay `fresh_upload_verified=false` va `uploaded=[]` vi tai su dung 10 tai lieu da Enriched; khong phai bang chung upload moi. Ket qua 12/12 cua 07/10 la run khac, truoc khi provider bi 429; khong duoc xem la ket qua hien tai. Study 16 loai khong rerun ngay 13/10 vi cung provider van bi 429; ket qua 0/16 o tren van la chung cu live gan nhat cho Study.

## Provider audit sau rerun 13/10

- Audit runtime: 11 CloudCode identities trong scope cua user test; 6 `forbidden`, 5 account-level available, 4 co quota text route hop le. Khong co Gemini/Groq/DeepSeek/OpenAI user key cho fallback ngoai CloudCode. Quota metadata khong xac nhan quyen goi thuc te.
- Mot probe thuc gioi han 16 output tokens voi `gemini-3.1-flash-lite` da thanh cong; dieu nay chung minh CloudCode khong bi khoa toan bo tai thoi diem probe, khong chung minh 12 Chat cases da dat.
- Sau audit, logic Auto khong dung sau hai generic 429 neu van con account/model hop le trong ngan sach attempts; CloudCode quota error khong lam provider-wide cooldown. Regression tests bao phu completion va streaming. Can rerun Chat/Study sau khi restart backend/worker de xac nhan E2E moi; giu 2/12 va 0/16 o tren la ket qua lich su chua dat gate.
- Sau restart, probe Auto streaming thuc gioi han 16 output tokens va 45 giay da timeout: mot account bi upstream tra `403 SUBSCRIPTION_REQUIRED`, model tiep theo bao `MODEL_UNAVAILABLE`, tuyen tiep theo tra HTTP `429 RESOURCE_EXHAUSTED`. Router co xoay tuyen nhung khong co terminal answer trong deadline. Khong tinh probe nay la Chat pass; can sua account entitlement/route va do lai do tre truoc khi xac nhan product.
- Pool sau probe: 11 account trong scope, 7 `forbidden`, 4 account-level available va 3 co quota text route hop le theo metadata. Day khong phai ba account da duoc xac minh goi thanh cong.
- Verification sau sua: 122/122 provider, model catalog va Chat mode tests; 93/93 Chat streaming, security va Agent workflow tests. Tat ca container backend/worker/frontend va ha tang Docker healthy sau restart. Day la regression test, khong thay the 12-case live E2E va 16 Study case dang fail. Ruff CLI khong co trong backend image; Python compileall cho cac file Python da sua thanh cong.
