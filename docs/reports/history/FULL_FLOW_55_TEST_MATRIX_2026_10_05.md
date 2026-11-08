# Ma tran kiem thu 55 tieu chi - 05/10/2026

> Historical snapshot. Follow-up fixes and scoped live evidence for 19/10 are in [FULL_FLOW_FIX_REPORT_2026_10_19.md](FULL_FLOW_FIX_REPORT_2026_10_19.md). Neither report establishes a complete 55/55 pass; do not replace the dated results below with totals from separate retries.

> New product acceptance evidence: [20/10 recheck](PRODUCT_ACCEPTANCE_RECHECK_2026_10_20.md). The historical results below remain unchanged.

> Latest scoped evidence: [23/10 submission status](../submission/SUBMISSION_STATUS_2026_10_23.md). Backend regression, browser checks, live Chat cases and dataset measurements are reported separately; none silently changes this historical matrix to 55/55.

Day la ket qua tren Docker local va workspace test `vân iu dấu` (`102c76de-21cb-4ecb-afd4-4d1d7ed3fdaf`), khong phai chung nhan product 100%. Du lieu test duoc giu lai de xem trong UI. `LIVE` nghia la nhanh duoc neu da chay qua API that; `AUTO` chi co contract/unit/integration test; `FAIL` la live gap; `CHUA` la chua co phep do du tin cay. Cac muc ghi `LIVE mot phan` khong dai dien cho moi bien the cua tieu chi.

## Chung cu chinh

- Upload 10 file moi, 10/10 `READY_ENRICHED`: `server/evaluation/results/internet_course_e2e/20261005_van_iu_dau_full/summary.json`.
- Chat E2E: **6/12 pass**; 6 Standard RAG case khong qua quality gate (faithfulness khoang 0.2), mot follow-up thieu cum y bat buoc. p50 20.3 s, p95 97.1 s, chi mot nguoi dung tuan tu.
- 16 loai Study: sau khi sua va chay lai, **16/16 DONE + reload**: `server/evaluation/results/full_flow_55/20261005_study_16.json`. Day la gate ve schema/persistence, **16/16 van co semantic `warning`**, khong phai chung nhan noi dung dung. Ket qua video **2/7**, `visual_status=partial` thuoc run cu (mot hinh moi canh), khong phai ket qua kiem thu thiet ke 15-20 anh hien tai.
- Probe doc API va ACL: **15/15**: `server/evaluation/results/full_flow_55/20261005_api_probe.json`.
- Quiz attempt, Flashcard review, approval va gui trung: **6/6**. Approval tao dung mot Quiz Job, job sau do `DONE`; workspace co 2 LearningObservation: `server/evaluation/results/full_flow_55/20261005_learning_probe.json`.
- Da xoa 29 Job `Full55` loi cu va 1 Job `Quiz on tap` cua smoke test sau khi sua; manifest: `server/evaluation/results/full_flow_55/20261005_deleted_failed_jobs.json`, `server/evaluation/results/full_flow_55/20261005_deleted_chat_misroute_job.json`. Kiem tra lai DB: **20 Study Job DONE, 0 ERROR** trong workspace test.
- Backend: lan dau **688 pass, 1 fail** o approval (HTTP 422); test rieng pass, sau cac sua Study chay lai full suite **697/697 pass**. Day la mot lan fail/flaky chua duoc giai thich, khong duoc tinh nhu 100% on dinh. Frontend ESLint va production build dat.

## 55 tieu chi

| # | Flow / phep thu | Ket qua | Gioi han / chung cu |
|---:|---|---|---|
| 1 | Dang ky, dang nhap, refresh, logout | CHUA | Token test duoc phat noi bo; chua di qua form/chu ky session day du. |
| 2 | OAuth callback, state, code mot lan, restart | AUTO | Callback one-time code co contract; chua test IdP ngoai va restart giua callback. |
| 3 | Workspace CRUD, thanh vien, role | LIVE mot phan | Tao workspace moi; unit test transfer/leave; chua live du cac role. |
| 4 | Thu hoi quyen thanh vien/IDOR | LIVE | Tai khoan khong thuoc workspace bi chan o document, search, memory, analytics, Agent va Study (15 API probe). |
| 5 | API key encryption va rotation | AUTO | Contract encryption/retired key; chua xoay khoa production that. |
| 6 | Model catalog, Auto, retired model, 429 | LIVE mot phan | Catalog 200; runtime da thay retired model fallback va 429; chua kiem SLO/qua tat ca model. |
| 7 | User credential scope va da process | AUTO | Scope contracts; chua fault-inject giua worker/process. |
| 8 | Upload type/size/magic/archive bomb | LIVE mot phan | 10 loai file live; spoof PDF/archive bomb o contract test; chua antivirus live. |
| 9 | Video policy va malware production | LIVE mot phan | `.mp4` nhan 415; malware fail-closed chi qua unit test, chua dung file mau/quy trinh prod. |
| 10 | Upload duplicate dong thoi, cleanup | AUTO | Conflict va cleanup co test; chua ban hai request live dong thoi. |
| 11 | Extract PDF/Office/table/image/audio/URL/text | LIVE mot phan | PDF/HTML/CSV/JSON/TXT/MD/PNG/JPG/XLSX/DOCX thanh cong; audio/URL chua live. |
| 12 | Clean, normalize, structure, chunk | LIVE mot phan | Moi file deu co chunk; preprocessing co test; chua gold-set doi chieu do mat noi dung. |
| 13 | Embedding, index, visual/table/graph | LIVE mot phan | 10 document `READY_ENRICHED`; chua danh gia do day du graph va embedding theo gold labels. |
| 14 | Ingestion dispatch/reconcile/failure | AUTO | Co test durable queue va reconcile; khong kill worker live. |
| 15 | Reindex/version race/status fence | AUTO | Co contract lock/version; khong chay reindex song song live. |
| 16 | Retrieval lexical/semantic/table/image/audio/multi-source | FAIL mot phan | Mot so case native image/P3 pass; 6 Standard RAG fail gate; audio chua test. |
| 17 | Selected documents va workspace scope | LIVE mot phan | Chat theo source selection va ACL probe; chua ma tran tat ca to hop document. |
| 18 | RRF, dedup, rerank, top_k | AUTO | Co test ranking/calibration; chua benchmark recall@k khoa co dinh. |
| 19 | No-source, fallback, graph timeout | LIVE mot phan | No-source refusal pass; fallback/graph timeout chi contract. |
| 20 | Citation claim, index, reload | LIVE mot phan | 4 assistant persisted co 7-12 citation; P3 citation pass; factual grounding Standard RAG chua dat. |
| 21 | Greeting/chitchat/tool/negation routing | LIVE mot phan | Greeting ca 3 mode va metadata tool pass; negative Study misroute duoc fix va them regression. |
| 22 | Follow-up va doi mode ngu canh | FAIL mot phan | Follow-up trong E2E fail quality gate; mot checklist follow-up thieu y. |
| 23 | RAG-only factual boundary | LIVE mot phan | P3 RAG-only va no-source refusal pass; chua adversarial full corpus. |
| 24 | Hybrid Standard RAG | FAIL | 6/6 Standard RAG case trong sample khong qua quality gate, chua the release gate. |
| 25 | LLM-only khong RAG/tool/citation | LIVE mot phan | Mot live prompt pass; mode isolation co contract tests. |
| 26 | Input image va image generation | LIVE mot phan | Native image evidence pass; generate-image quota/attached-reference chua duoc xac nhan live. |
| 27 | Document/Study tool routing | LIVE mot phan | Metadata tool va 16 Study route da goi; 5 ket qua Study khong dat. |
| 28 | Multi-tool ordering/partial failure | AUTO | Contract tests preserve success + partial failure; chua live batch loi co chu dich. |
| 29 | Guardrail, PII, prompt injection | AUTO | Contract tests; chua red-team live voi tai lieu doc hai. |
| 30 | SSE timeout, duplicate, cancellation | AUTO | Test cancellation/deadline; chua disconnect live giua token. |
| 31 | Edit CAS, lock, crash/rollback | AUTO | Atomic edit va competing edit co integration tests; chua kill process live. |
| 32 | Save/reload/cache/conversation delete | LIVE mot phan | Conversation reload co 8 messages/citation; delete/cache race chi test. |
| 33 | Complexity router vao P3 | LIVE | P3 comparison va learner diagnostic tao AgentRun/trace. |
| 34 | P0/P1/P2/P3 variant | LIVE mot phan | P3 live, P0-P2 integration tests; chua benchmark so sanh chat output live. |
| 35 | Typed DAG validation/scheduler | AUTO | PlanValidator/DagScheduler contracts; chua fault-inject live tung step. |
| 36 | Evidence conflict, locator, provenance | LIVE mot phan | P3 comparison/native image pass; chua gold set mau thuan/locator day du. |
| 37 | Learner profile thieu/timeout | LIVE mot phan | Diagnostic khi khong co observation pass; timeout chi contract. |
| 38 | Critic partial/table citation gate | LIVE mot phan | P3 source-bound answer pass; table/revision gate co tests; chua expert adjudication. |
| 39 | Budget/token/provider usage | AUTO | Usage/budget tests; chua doi soat provider bill thuc te. |
| 40 | Recovery lease/finalizer idempotency | AUTO | Checkpoint/replay/atomic finalizer tests; chua kill worker live. |
| 41 | Approval/reject/revoked member | LIVE mot phan | Approve/replay idempotent, tao dung mot Quiz Job `DONE`; reject va revoke chi contract. |
| 42 | Short/rolling/long/graph memory | AUTO | Cac memory test pass; workspace nay chua co pending fact de do full recall/graph live. |
| 43 | Pending fact approve/reject | AUTO | API owner/foreign access live; mutation fact chua live vi khong co candidate. |
| 44 | Memory scope/invalidation | LIVE mot phan | ACL live; invalidation shared conversation co contract. |
| 45 | Du 16 loai Study | LIVE mot phan | 16/16 DONE + reload sau sua; tat ca con semantic warning, chua duoc chuyen thanh factual-quality pass. |
| 46 | Study source/model/no-content | LIVE mot phan | Selected sources va Auto live; no-content/fallback selected model chi contract. |
| 47 | Study queue/poll/retry/cancel | LIVE mot phan | Poll DONE/ERROR va approval-dispatched job DONE; retry/cancel chi contract. |
| 48 | Quiz/Flashcard -> observation/mastery | LIVE mot phan | Submit Quiz, review Flashcard, duplicate keys pass; 2 observations; mastery qua thoi gian chua do. |
| 49 | Audio, five-minute, visual/export | FAIL mot phan | Audio script DONE; run video cu dat 2/7 visual. Ban moi 15-20 anh chua hoan thanh live do image quota 429; MP4/export chua duoc xac nhan live. |
| 50 | UI paging/100 item/responsive | CHUA | FE lint/build dat, API pagination co test; khong co browser screenshot/interaction test. |
| 51 | Analytics/feedback/notifications ACL | LIVE mot phan | Analytics owner/foreign live; feedback va notifications chua live. |
| 52 | Migration/restart/degraded dependencies | LIVE mot phan | Local alembic head/check/health, backend restart; khong co production upgrade/rollback/fault test. |
| 53 | IDOR/SSRF/token URL/rate-limit | LIVE mot phan | IDOR 15 API checks, SSRF/rate-limit/token co contract; chua pentest. |
| 54 | Locked benchmark + expert + baseline | CHUA | Khong co blind expert evaluation va ket qua khoa du lieu chung minh P3 tot hon. |
| 55 | Soak/load/provider fault/SLO | FAIL mot phan | 429 quan sat truc tiep, p95 97.1 s trong 12 turn; khong co multi-user soak/load du do dai. |

## Loi moi va uu tien

1. **P0: Quality gate chat chua dat.** 6/12 E2E fail, tat ca la Standard RAG. Bilingual lexical overlap co dau hieu false negative, nhung khong du co so de coi cau tra loi dung. Can claim-level song ngu + gold set, sau do rerun dung 12 prompt nay.
2. **Da sua loi cau truc 5 loai Study.** Ham normalize khong chuyen `đ` thanh `d`, nen cac marker co that (`Đap an`, `Đong thuan`, `Chu de`) bi bao thieu. Da them shape contract, chuan hoa nhan tuong duong, va mo parser dap an tu luan co nhan/diem sau so cau. `annotated_reading` qua sau shape prompt; ca nam loai da duoc chay lai thanh cong. Job loi tu truoc van la ban ghi lich su; code moi luu final validation failures trong event thay vi chi co loi chung. **Con lai: 16/16 semantic warning can danh gia song ngu/co chuyen gia.**
3. **P1: Auto model bi nhiem tu source text.** Da sua `CloudCodeProviderManager._detect_request_type`: Study JSON task data khong con bi coi la image prompt. Regression trong `server/tests/test_cloudcode_generation_config.py`. Sau restart, `audio_script`, `study_plan`, `canvas_board`, `case_study`, `five_min_lesson` chay lai DONE; truoc do nhieu job dung nham image model va gap 429.
4. **P1: Video lesson media chua hoan tat.** Run cu da bao `DONE` du visual chi `partial` (2/7); ban moi da sua de thieu bat ky anh nao thi Job `ERROR` kem checkpoint. Provider image van bi 429 trong live smoke moi, nen chua co video 15-20 anh hoan chinh.
5. **P2: Test approval flaky.** Full suite lan dau 422, target rerun va full rerun pass. Can ghi detail response vao assertion va tim dieu kien phu thuoc runtime/fixture neu tai dien.

`LIVE mot phan`, `AUTO` va `CHUA` la gioi han thuc, khong duoc cong thanh "55/55 pass". Viec 16 Study job DONE khong thay doi 6/12 chat E2E fail; 2/7 visual la ket qua run cu, con ban moi van chua qua gate 15-20 anh live.

## Update: five-minute video (same day)

The 2/7 visual result above is the historical run, not the new implementation result. New durable Study runs now plan 15-20 distinct AI image shots, split each scene's narration into exactly the same number of segments, generate one full image prompted by each segment, and persist per-shot image/prompt hashes. Retry reuses completed shots; a missing, duplicate, or failed image leaves the Job in ERROR with a checkpoint rather than reporting a complete video. Preview and MP4 export both select the same shot/segment pairing. Regenerating a shot invalidates the cached MP4. A single configured provider is used without automatic fallback to another provider.

Verification: 14 targeted backend tests passed, including 20-shot export pairing and missing/duplicate rejection; a single live request to the configured Pollinations provider returned one image; full backend suite passed 711 tests; frontend lint/build passed. A new 15-20-image live Study run and completed MP4 export have **not** yet been verified, so criterion 49 remains open. The 6/12 Standard RAG quality failures, Study semantic warnings, browser/UI checks, benchmark/expert review, and soak/fault tests also remain open; passing unit tests does not change their status.

Provider follow-up: the legacy unauthenticated Pollinations endpoint returned HTTP 402 on the second shot. [Its official API requires a server-side key](https://gen.pollinations.ai/docs); the adapter was changed to the authenticated endpoint and the model catalog no longer marks it available without `POLLINATIONS_API_KEY`. The configured CloudCode Flash image model returned one image, then HTTP 429 with a reset time of nearly five hours on the second shot. The video default is now that exact model (no automatic premium-model fallback), with short-quota bounded retry and immediate failure for hours-long quota. Neither provider completed the 15-shot live smoke. This is an external quota blocker, not a successful live video test.

Cost and preview follow-up: new lessons default to 15 AI shots, configurable up to 20 through `STUDY_LESSON_IMAGE_SHOTS`; retries reuse stored images instead of paying for completed shots again. Preview seeking now selects the corresponding image and narration segment. The provider image is validated as a readable 16:9 raster before it is stored, and MP4 export rejects stale narration/image pairings. The 15-shot live smoke deleted its temporary image objects after quota failure. No claim is made that the provider-generated visual content is semantically correct without human review.

Final code verification after these edits: backend **718/718 passed** (one unrelated FAISS deprecation warning), frontend lint and production build passed, frontend returned HTTP 200, and backend `/api/health` returned `ok: true`. These checks validate implementation contracts, not the still-open live quota and answer-quality gates.

Prompt/documentation sync (05/10/2026): The Transformations default five-minute lesson prompt and English translation now request full-duration narration with ordered visual beats suitable for 15-20 narration-matched images; the backend StudyPracticeService format guidance mirrors this. The prompt shapes the script only: `STUDY_LESSON_IMAGE_SHOTS` controls the actual shot count (default 15, clamped to 15-20). Video image generation uses `STUDY_LESSON_IMAGE_PROVIDER` (default `gemini-3.1-flash-image`) with `provider_only=True`, so it does not rotate across image models/providers on 429. The generic image-generation service has a separate fallback list; CloudCode can select an eligible account for the requested image model but its `generate_image` call does not substitute another model. The current image-model catalog includes non-CloudCode providers subject to their own keys/quotas; it must not be read as proof of video fallback. Focused study tests after the prompt change: **42 passed, 1 skipped** (local ffmpeg unavailable); frontend build and targeted ESLint passed. No new 15-shot live completion or quality adjudication was performed in this prompt/documentation sync.

Model-routing update (05/10/2026; supersedes the video routing policy in the preceding paragraph): `STUDY_LESSON_IMAGE_PROVIDER` now defaults to `auto-image`. Video Auto tries only CloudCode image routes with visible, quota-bearing accounts and image providers with configured credentials; CloudCode first rotates across authorized accounts for the same image model when a quota/route failure is recorded. An explicitly configured video image model remains strict (`provider_only=True`). The actual provider/model is recorded for each shot. CloudCode text Auto excludes the image route, and the `/models` catalog now also exposes three supported direct quota IDs that the account-detail view already reported; these may share capacity with friendly aliases. In Study, a specifically selected *text* model retries once through Auto only on quota/429 or retired-model errors; Chat explicit selection remains strict. This is a code/test update, **not** evidence that a 15-shot live video has completed or that a second image provider is currently funded/available. Focused regression: 51 passed, 1 skipped (local ffmpeg unavailable); the 55-item live matrix has not been rerun.
Verification follow-up (06/10/2026): the focused model-routing, video and Study regression suite passed **52 tests** with **1 skipped** (`ffmpeg` is unavailable on the host), including a token-refresh quota regression. The frontend production build passed. `compileall` passed for all edited Python modules. A host-wide `pytest -x -q` stopped at fixture setup because the host `TEST_DATABASE_URL` points to a nonexistent PostgreSQL database `ragdb`; this is an environment failure, not a 55/55 result. The earlier 718-test claim belongs to the earlier revision and was not rerun against this change. No live 15-image success or extra-provider quota has been demonstrated.
