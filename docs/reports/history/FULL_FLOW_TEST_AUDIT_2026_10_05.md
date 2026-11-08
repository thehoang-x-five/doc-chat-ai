# Full-flow test audit - 05/10/2026

This is a runtime test record, not a 100% product certification. The workspace and test artifacts are retained so they can be inspected in the UI.

Update: the subsequent 55-criterion pass, including all 16 Study types and live ACL/approval probes, is recorded in `FULL_FLOW_55_TEST_MATRIX_2026_10_05.md`. This earlier report captures the initial 12-case chat run; its "not fully exercised" list reflects that earlier run only.

## Scope and evidence

- Workspace: `vân iu dấu` (`102c76de-21cb-4ecb-afd4-4d1d7ed3fdaf`), owned by the existing test user.
- Fresh E2E artifact: `server/evaluation/results/internet_course_e2e/20261005_van_iu_dau_full/summary.json` (`internet-course-e2e:v2`). This run uploaded ten files; it did not reuse the older workspace.
- Backend after the tool-route fix: `python -m pytest -q tests` in the backend container: **688 passed, 1 third-party FAISS/NumPy deprecation warning**, 148.80 seconds.
- Frontend: `npm run lint` and `npm run build` passed.
- DB/runtime: `alembic current` = `ingestion_product_guards_v1 (head)`; `alembic check` found no new upgrade operations; `/api/health` returned HTTP 200 and `ok: true`.

## Live flow results

| Flow | Result | Evidence and limit |
|---|---|---|
| Workspace and upload | PASS for this run | Created the named workspace and uploaded 10 new PDF/HTML/CSV/JSON/TXT/MD/PNG/JPG/XLSX/DOCX files. All 10 reached `READY_ENRICHED`, active ingestion jobs returned to zero, and each file had PostgreSQL chunks. |
| Unsupported format | PASS | A `.mp4` upload returned HTTP 415 with a readable unsupported-format message. |
| Chat greeting/mode routing | PASS for greeting only | `Xin chào` in RAG-only, Hybrid and LLM-only produced a direct saved answer and `DONE`. This does not validate all intents or mode transitions. |
| Fresh-upload chat E2E | **FAIL: 6/12 cases passed** | P3 comparison, metadata tool, native image evidence, LLM-only, RAG-only P3 and no-source refusal passed. Six Standard RAG cases failed the stricter quality gate. |
| Study jobs | PASS for three types | `summary`, `quiz` and `flashcards` returned 202, reached `DONE`, and persisted outputs. Quiz and flashcards each contained three items. Structural quality status was `pass`; semantic status was `warning`. The other 13 task types were not live-tested here. |
| P3 learner diagnostic | REGRESSION FOUND AND FIXED | A prompt asking for a *recommendation* was initially mistaken for a Quiz creation request because `bai lam` matched the loose `lam` creation verb. After scoping creation verbs to the following artifact marker and restarting backend, the same prompt produced `learning_decision`, `approval_required`, a source-bound answer and an explicit statement that no quiz observations were available. It did not create a Quiz on the second run. |
| Schema and service health | PASS locally | Current DB is at migration head, schema check is clean and backend health is OK. This does not test a production upgrade/rollback. |

### Chat case detail

| Case | Outcome | Failed checks | Latency |
|---|---|---|---:|
| `linked_01_iris_facts` | FAIL | quality validation, faithfulness | 20.3 s |
| `linked_02_context_followup` | FAIL | quality validation, faithfulness | 50.8 s |
| `linked_03_p3_comparison` | PASS | - | 97.1 s |
| `linked_04_summary_followup` | FAIL | quality validation, faithfulness, required term group 2 | 22.7 s |
| `independent_05_metadata_tool` | PASS | - | 2.9 s |
| `independent_06_csv_table` | FAIL | quality validation, faithfulness | 20.3 s |
| `independent_07_pdf_formula` | FAIL | quality validation, faithfulness | 18.6 s |
| `independent_08_docx_scaling` | FAIL | quality validation, faithfulness | 17.1 s |
| `independent_09_native_images` | PASS | - | 41.9 s |
| `independent_10_llm_only` | PASS | - | 15.8 s |
| `independent_12_rag_only_p3` | PASS | - | 77.8 s |
| `independent_11_rag_refusal` | PASS | - | 9.0 s |

Across these 12 sequential turns, observed p50 latency was 20.3 seconds and p95 was 97.1 seconds. This is a single-user sample, not a concurrency SLO measurement.

## Main finding: quality measurement is not trustworthy cross-lingually

All six failed Standard RAG cases report `faithfulness=0.2` and `quality.validation.status=fail`. The live Iris answer states 150 samples, four features and three classes with citations to the newly uploaded sources. A direct replay of `ResultValidator` on that answer and its cited chunks produced retrieval confidence `0.9`, groundedness `0.033`, and hallucination score `0.875`. `HallucinationChecker` and `ResultValidator` use word overlap on a Vietnamese answer and predominantly English sources. This strongly suggests false negatives, but **does not prove every answer is correct**. The follow-up checklist also missed one required term group independently of the quality score. Do not relax the E2E gate or relabel these failures as passes until claim-level bilingual review and a calibrated evaluator are available.

The Study outputs show the same warning pattern: structural scores were `0.899`, `0.9454`, `0.9226`, while semantic faithfulness was about `0.2` for all three. A `DONE` job therefore verifies persistence and schema, not factual correctness.

The initial learner-diagnostic misroute did create one test Quiz in this isolated workspace. It is retained as evidence. The matching fix and its regression cases are in `server/app/services/tools/study_tool_routes.py` and `server/tests/test_tool_product_contracts.py`; the targeted tool suite passed 64/64 after the fix.

## Not fully exercised by this run

- Live OAuth with the external identity provider; secret rotation; revoked-membership attacks; edit crash/recovery; agent lease races; Memori approval/graph invalidation. These have automated contracts in the passing backend suite but were not fault-injected against this live workspace.
- All 16 Study outputs, image generation quota recovery, actual audio/ASR, URL ingestion and malware scanner under production settings.
- Blind expert judgments, locked-dataset baseline comparisons, calibrated bilingual factuality, multi-user soak/load/fault testing, and production ClamAV/deployment rollback.

## Release interpretation

The workspace proves fresh ingestion and several chat/agent/tool/Study paths work end-to-end. It does **not** pass the full E2E quality gate. Investigate the bilingual quality evaluator and the checklist follow-up first, then rerun the same cases on retained documents and separately run a fresh-upload regression before claiming readiness.
