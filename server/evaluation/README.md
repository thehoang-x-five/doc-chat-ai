# Public benchmark workflow

The local image E2E probe now asks about visible content, not an assumed Great
Wall location for `08_china_example.jpg`. This is a harness correction after
direct fixture inspection, not a model improvement. New Chat rows save their
actual question; review export preserves the legacy image prompt for old rows.
Keep earlier failed runs and corrected-question retries separate.

Agentic configurations use `_agentic_budget()` from current Chat settings and
store the full budget in hashed configuration/provenance. This avoids silently
evaluating the product under lower bare `RunBudget()` defaults. Budget changes
require a new run; do not merge successful rows from different budgets. Matching
runtime settings is not equal-compute comparison: report actual tokens, latency
and costs separately across methods.

## Product acceptance (separate from research)

`python -m evaluation.product_acceptance_round --output-dir <new-directory>`
records preflight and bounded local auth/workspace/ACL/upload-negative probes.
It creates and retains only disposable workspaces/accounts, keeps passwords and
tokens in memory, and records failed subchecks without changing product code.
It does not run live AI generation, OTP delivery, OAuth consent, every endpoint,
or the complete verification plan. See the round-one report and the current
campaign in `docs/reports/acceptance/`. Older reports are separated into
`history/`, `weekly/` and `submission/`; binary receipts are preserved, not
regenerated. The full path map is `docs/documentation_manifest.json`.

Focused safety retest after a source change:

```bash
python -m evaluation.product_acceptance_round --only categories --output-dir /app/evaluation/results/<new-run>/api
```

This checks the category role/tenant family without repeating every previously
passing API check. A direct metadata-only document fixture exists solely for
assignment ACL checks and is removed afterward; it is not upload/index evidence.
Failures/interruption return a nonzero exit status. Keep earlier run evidence;
fixing a narrow subcheck does not automatically close its entire plan criterion.

From the repository root:

```powershell
node server/evaluation/product_account_browser_probe.mjs --label product-account-browser
node --experimental-strip-types --test frontend/src/lib/mathSecurity.test.ts
```

The account probe registers two disposable users, exercises workspace membership
and revocation, signs in through the actual browser form, reads eight routes on
desktop/mobile, switches theme/language and signs out. It also creates disposable
manual summary artifacts to test Markdown/math rendering, downloads, cancellation
of delete confirmation and confirmed deletion. These fixtures are not AI outputs.
Only its own workspace/artifacts are deleted; generated account credentials and
tokens are never written to evidence. External requests and browser mutations
outside auth, export and deletion of its own artifacts are blocked. Download checks
read the file completed by Chrome rather than a response body unavailable for downloads.
OAuth, OTP, generation,
loaded-data pagination, production malware scanning and soak/load remain separate.

Evidence is written beneath `evaluation/results/full_flow_55/<label>/`.
Preserve failed attempts instead of replacing their outcome with a retry.

### Three-batch acceptance campaign

`node server/evaluation/campaign_settings_browser.mjs <unique-label>` creates two
disposable local accounts/workspaces, seeds distinguishable account/join dates,
and exercises actual Settings date rendering, preferences, legacy links and
panel retry. Labelled CORS-correct response delays/outages test session replacement,
logout and bounded health failure. It blocks browser mutations, sends no email or
provider request, and preserves failed receipts. Dynamic imports must reuse the
actual timestamped Vite module URLs; a duplicate store is not the displayed app.

`node server/evaluation/campaign_route_browser.mjs <unique-label>` inventories the
static App routes, tests direct/refresh navigation and anonymous/admin gates using
explicitly disposable Settings fixtures. A temporary admin role is restored in
finally; verify cleanup in the receipt. HTTP 304 requires valid expected DOM,
not unconditional acceptance. This local Vite fallback test does not certify a
production reverse proxy or all loading/error states on each page.

`node server/evaluation/campaign_disabled_video_browser.mjs <unique-label>` uses
an existing owned Settings fixture. Nine forced multipart requests must return
415; the actual file picker excludes every disabled extension and injected file
selection must show one rejection without POST. Empty-file notices are checked
in VI/EN. Document/version/job counts and object listings must remain unchanged.
The dummy bytes are not a media decoding test. No AI or scanner deployment is
performed. Earlier receipts remain available after a narrow toast UI correction.
The probe also checks ten browser URL submission cases. Only the upload-url POST
is intercepted with a labelled CORS-correct 503: its URL, source_type and query
workspace_id are checked without forwarding to the backend or external hosts.
These checks are not transcript extraction, URL ingestion or SSRF certification.

`python scripts/test_ui_acceptance_followup.py` checks the evidence gates used by
the finalizer: failures, missing checks/routes/extensions, stale fingerprints,
failed admin cleanup and upload orphans cannot become accepted criteria.

`python scripts/test_midterm_acceptance_plan.py` checks all 49 numbered findings/
architecture areas map to work packages and valid existing acceptance IDs, while
the criterion count remains 644. Its two narrow diagram checks compare registry
definitions/versions and retired Chat legend statements; this offline guard is
not semantic verification of every diagram, Agent execution or product flow.

`campaign_to125_fixture_probe --output-dir <new-dir>` creates seven disposable
principals, shared/foreign/learner workspaces and live negative multipart checks.
The only direct privilege seed is its own temporary admin, restored in finally.
The explicit `retain_browser_sessions` option on AcceptanceProbe.save leaves only
its editor/viewer/outsider sessions for the browser handoff; no credentials are
written. The browser revokes these sessions after success. A failed handoff keeps
its receipt and must not be counted as a passing login test.
`--fixtures-only` writes a new frozen self-authored corpus/gold/inventory with
hash/size/license/modality/locator checks, never modifies an earlier packet.
The oversized fixture is bounded to at most 64 MiB; ZIP controls use harmless
markers and a small compressible buffer, not a real malware payload.

`node server/evaluation/campaign_to125_browser.mjs <new-label>` checks independent
editor/viewer/outsider contexts and actual invalid File selections without POST.
`--inventory-only` reads the live worker/OpenAPI inventory plus source declarations
for startup loops and conditional dependencies; no browser/session is needed.
Neither mode is a complete login, valid ingestion, provider, recovery or load test.
`python scripts/test_fixture_boundary_followup.py` validates the ten scoped gates.
Workspace setup polls readback for at most one second after a single successful
POST and retains visibility flags. It is not a commit-before-response guarantee;
commit-failure/recovery acceptance remains a separate requirement.

The campaign manifest schedules all 644 plan criteria in three groups; a
scheduled row is not an executed or passing criterion. Each missing prerequisite
blocks only its related checks. Keep raw failed attempts and per-case evidence.

- `campaign_surface_probe --output-dir <new>` inventories mounted OpenAPI
  operations and probes declared anonymous boundaries with empty mutation bodies.
  It stops on unexpected anonymous success. Four source-reviewed optional model
  reads may return an empty catalog; they must not expose account data.
- `campaign_admin_probe --output-dir <new>` provisions a newly registered admin
  fixture explicitly in DB, uses real API calls for roles/sessions and concurrent
  ownership transfers, then removes its temporary admin role. It never changes
  an existing user's role, tests the sole production admin or claims UI coverage.
- `campaign_ingestion_probe --user-id <authorized-caller> --workspace-name <new>
  --output-dir <new> --timeout 900` uploads ten self-authored fixtures, checkpoints
  actual jobs/capabilities and compares original-download hashes. It waits for
  terminal ingestion work, recording basic/enriched separately. Timeout and
  provider failures stay visible; fixtures are not research benchmark cases.
- `product_account_browser_probe.mjs --matrix ready --label <new>` checks eight
  routes, four viewports, VI/EN and light/dark (128 combinations), with actual
  login and owned labelled manual content. HTTP 304 is accepted only with valid
  DOM, scope, geometry and appearance checks. This is ready/empty-state coverage,
  not every control, admin page, loading/error state or semantic AI quality.

Do not install test dependencies in a serving container. Backend regression uses
a disposable container and isolated DB/Redis. Live commands should target the
named product container, not `compose exec backend` while one-off backend-service
containers exist. Source changes require an explicit affected-scope rebaseline.

`campaign_export_cache_policy_probe --user-id <authorized-user-uuid>
--artifact-id <owned-obsolete-lesson-uuid> [--artifact-id <another-owned-uuid>]
--output <new-json-path>` reads only explicitly owned lesson/cache objects. It
checks authenticated export status and download rejection for an old MP4 policy,
and verifies metadata/object preservation. It never POSTs an export, removes an
object, generates media or changes a job state. An existing old object is required;
this gate cannot certify a newly rendered MP4 or visual/scientific correctness.

`node server/evaluation/google_return_browser_probe.mjs <unique-label>` checks
both loopback origins with eight scenarios: successful exchange, absent verifier,
failed exchange and a failed return with an older session. The owned password
account uses real local API auth, but Google start/exchange are intercepted
explicitly. Forty-two UI subchecks do not prove real Google consent or identity
linking. Keep the real-login gate unchecked until a fresh authorized login works.
The probe never reads a personal browser profile or saves code/token values.

`internet_course_e2e` writes atomic `progress.json` checkpoints after uploads
and each Chat turn. These files deliberately say `completed=false`: a timeout
must not look like a passed summary. Reused workspaces also wait for ingestion
before asking questions. A retry against an already uploaded workspace remains
a resumed run, not a fresh-upload pass.
The harness refreshes authentication before creating each conversation as well
as before streaming; a long earlier turn must not turn an expired test JWT into
a false product regression. A 12/12 resumed Chat result still does not set
`fresh_upload_verified` or the overall fresh-upload pass flag.

`product_study_views_probe.mjs` opens completed Study outputs on desktop/mobile
without mutation. It checks modal bounds, nonempty content, table/diagram structure
and Escape. It injects an existing session only for setup and substitutes the model
catalog; it does not test credentialed login, playback, or factual correctness.
For podcast/video results it also checks paused forward/back range controls;
lessons check next/previous scene navigation. These interactions are local UI
state only, not proof of speech synthesis, pronunciation or real-time A/V sync.

`study_media_export_e2e.py` downloads actual MP3/MP4 and probes codec, duration,
decode, volume and changing video frames. Podcast prompts with an explicit minute
range also get a requested-duration check (0.1-second MP3 frame tolerance). An image
count/hash or successful decode never proves image scientific correctness. Scripts
copied manually for export checks must retain explicit copy provenance; do not
describe those copies as new successful Study generation.

The 2026-10-21 lesson repair uses image policy `lesson-image-text:v2` and
MP4 policy `lesson-mp4:v2`. Old cached MP4s are not ready under this policy.
Run the real FFmpeg regression in Docker (do not accept a host FFmpeg skip):

```powershell
docker compose exec -T backend pytest -q tests/test_study_lesson_video.py tests/test_study_visual_concurrency.py tests/test_study_audio_export.py tests/test_study_export_recovery.py
```

The fifteen-shot encoder fixture and boundary-duration fixture exercise real
FFmpeg, not live image generation/TTS. Live retry/export evidence is kept
separately under `results/20261021_lesson_video_repair/`; consult the dated
repair report before claiming that gate passed. An existing script checkpoint
reused for image repair is not a newly generated lesson script.

## Research evaluation setup

Install the evaluation-only packages before running scientific benchmarks:

```powershell
python -m pip install -r requirements-evaluation.txt
```

They are intentionally excluded from the product runtime image.

`complex_prompt_smoke.py` and `upload_chat_e2e.py` sign short-lived access JWTs
against an existing active refresh session for the selected user. Sign in to
the product before running either script. They stop with a clear error if the
user has no active session; they do not create or leave test sessions in the
product database.

The approved public datasets are **MultiModalQA** and **RAGTruth**. Raw data and
generated predictions are machine-local and ignored by Git. Only manifests,
scripts and reviewed summaries are versioned.

`B1` explicitly disables graph, dense, HyDE and native image/table channels;
`B2` explicitly disables graph, BM25, HyDE and native image/table channels.
This isolates sparse versus dense text retrieval. Text extracted from images
or tables can still be present in the shared text corpus. Earlier results
without these flags must not be relabeled as isolated B1/B2 runs.

The locked runner supports `B0-B3` and `P0-P3` with the same dataset snapshot,
requested model and retrieval `top_k`. `P2/P3` support makes the experiment
reproducible; it is not itself evidence that those variants outperform the
baselines. A reported comparison must use the held-out test split, preserve all
run provenance, contain no failed predictions and include repeated-seed or
paired significance analysis.

Runner provenance now reads workflow versions from runtime constants and records
an application/runner source fingerprint. Source changes or an explicit-model
mismatch make the manifest invalid. The corpus/index is explicitly **not**
certified frozen by this check. Historical manifests with hardcoded older
workflow versions must remain historical; do not rewrite them into new runs.

## Local layout

```text
evaluation/
├── datasets/raw/multimodalqa/   # upstream repository + extracted images
├── datasets/raw/ragtruth/       # upstream repository
├── manifests/                   # checksums and reviewed pilot summary
├── prepare_public_benchmarks.py
└── public_dataset_pilot.py
```

## Recreate the manifest

From `server/`:

```powershell
python -m evaluation.prepare_public_benchmarks
```

## Development pilots

The pilot now writes selection manifests **before** model inference. It records
source hashes, fusion settings and image hashes; completed runs also compare
application-source snapshots. This is not a freeze of provider weights or the
live database/index. RAGTruth predictions are appended after each response so
an interrupted run preserves completed observations. Oversized sources fail
explicitly instead of being silently truncated. Runtime errors and fixed-model
mismatches are not valid detection results. `revise` for citation/style alone is
not a hallucination label: the factual-only detector uses claim support statuses.

Run retrieval on a fixed, modality-balanced MultiModalQA development sample:

```powershell
python -m evaluation.public_dataset_pilot --skip-ragtruth --mmqa-per-group 20
```

Run the current Critic on a balanced RAGTruth QA sample drawn only from train:

```powershell
python -m evaluation.public_dataset_pilot --skip-mmqa --ragtruth-per-class 10
```

For a fixed-model development run, add `--model <explicit-model-id>` and
`--user-id <configured-user-uuid>`. Auto and dynamic free-router aliases are not
fixed models. The existing defaults remain development-only; they do not open test.

Analyze completed prediction files and prepare a second-person blind review:

```powershell
python -m evaluation.research_audit `
  --retrieval-predictions <run>/multimodalqa_retrieval_predictions.jsonl `
  --critic-predictions <critic-run>/ragtruth_critic_predictions.jsonl `
  --ragtruth-root evaluation/datasets/raw/ragtruth/dataset `
  --output-dir evaluation/results/review-new
```

The output directory must be new. Give the reviewer only `blind_review.csv`;
keep `review_key.jsonl` separate until labels are complete. Do not count an
unfilled form as human evaluation. `analysis.json` includes query-paired bootstrap
intervals, modality breakdowns, Critic errors and trivial accept/reject controls.
The intervals are exploratory, not corrected for shared sources/multiple testing.
Add `--chat-summary <internet_course_e2e/summary.json>` to prepare a separate
`chat_blind_review.csv` containing actual answers/cited excerpts and questions.
Its key only maps case IDs; it is not independent answer gold. See the
[human review guide](../../docs/research/BLIND_REVIEW_GUIDE_2026_10_21.md).

After receiving a completed RAGTruth form from the second person:

```powershell
python -m evaluation.research_audit --review-form <completed.csv> `
  --review-key <review_key.jsonl> --output-dir evaluation/results/human-review-new
```

Blank and uncertain labels remain explicit; they are never counted as negatives
or completed adjudication. This command cannot prove who filled the form or
replace a real independent reviewer.

Official MultiModalQA answer scoring is separate from retrieval evaluation:

```powershell
python -m evaluation.multimodalqa_scoring `
  --predictions <qid-to-answer-list.json> `
  --gold evaluation/datasets/raw/multimodalqa/dataset/MMQA_dev.jsonl.gz `
  --selection-manifest <run>/multimodalqa_selection.json `
  --scorer-root evaluation/datasets/raw/multimodalqa/baselines `
  --output evaluation/results/mmqa-answer-scores-new.json
```

Install evaluation requirements, including `word2number==1.1`, first. Predictions
must be explicit lists of answer strings, not prose or retrieval IDs. Missing,
extra or unlabelled gold cases are rejected. The adapter records scorer/input
hashes and uses the upstream numeric-aware optimal list alignment. Passing its
fixture tests is not a new QA-model result. RAGTruth span scoring remains separate
because the current Critic does not output official character-span predictions.

These commands do not use either official test split. The pilot is for adapter
validation and failure analysis only; it is not the final five-model comparison.

Run one locked configuration after the dataset JSONL has been reviewed:

```powershell
python -m evaluation.runner --dataset evaluation/datasets/locked.jsonl `
  --split dev --configuration P3
```

`locked.jsonl` is an example path, not a bundled official benchmark. Create and
review it first. For a final test run, both CLIs require `--allow-test` and
`--expected-dataset-sha256 <reviewed-64-character-hash>`. The execution runner
also rejects Auto on test; supply an explicit `--model`. A matching file hash
does not freeze the live corpus/index, dependency versions, provider model
revision or dirty source tree. Freeze and record those separately before a
reported experiment.

Use `--configuration all` only when provider quota can complete every
configuration. Never treat `--allow-run-errors` output as a reportable result.

## Internal model comparison

After reviewing and locking a single JSONL dataset with at least 30 cases,
compare explicit text models using one split, configuration, seed and `top_k`:

```powershell
python -m evaluation.model_comparison --dataset evaluation/datasets/locked.jsonl `
  --models gemini-pro-agent claude-sonnet-4-6 --configuration B3 --split dev
```

The CLI invokes the existing runner once per model and writes
`evaluation/results/model_comparison/<timestamp>/comparison.json` plus full
predictions, metrics and provenance. It marks a comparison reportable only if
every run covers the identical case set and dataset checksum, has no prediction
errors, meets the minimum sample count and actually used the requested model
on every case.
It reports exact match, token F1, citation metrics, refusal accuracy, latency
and recorded cost separately. A zero recorded cost is not proof of free usage
when the provider does not return billing data. It does not create a universal
0-100 quality score or publish anything to the model picker. The local smoke JSONL files are too
small for reportable model comparisons; no current model is benchmark-rated.

The `reportable` flag checks engineering completeness, not scientific validity.
Generic answer EM/token F1 is not the official list-answer MMQA scorer; locator
matching is not citation entailment. Critic-derived faithfulness is an internal
self-evaluation signal, not independent gold adjudication. The RAGTruth pilot
evaluates response-level detection on train, not the official span-level test
task. B0-B3/P0-P3 are engine configurations, not five reproduced published models.

## Viewing data and results

Study runtime checks can target a subset without presenting it as a full
sixteen-action run:

```powershell
python -m evaluation.study_all_types_e2e --workspace-id <uuid> `
  --document-id <uuid> --artifact-type five_min_lesson `
  --instruction "Create a source-grounded lesson from the selected lecture." `
  --run-label lesson-check --output evaluation/results/lesson-check.json
```

To use the actual static Vietnamese UI default for each selected task, from
the repository root export a new snapshot:

```powershell
node server/evaluation/export_study_prompts.mjs `
  --output server/evaluation/results/ui-prompts-new.json
```

Then add `--instructions-file evaluation/results/ui-prompts-new.json` to the
Python Study command from `server/`. This parses TSX with the TypeScript AST,
not regex or application execution; all sixteen defaults must be present.
It snapshots Vietnamese defaults, not the English i18n prompt overrides.
Resume rejects changed workspace, source list, instruction/model/language or
prompt checksum. A failed generic-instruction run and a successful UI-default
retry are separate observations, never one uninterrupted sixteen-task pass.

The result records selected types, document IDs and instruction. Do not run a
four-job batch alongside other active Study jobs if it exceeds the user's
capacity; HTTP 429 is not a generation-quality result. Resume using the same
output file and label to reuse idempotent jobs. Changing the source selection
or instruction requires a new label and output file. `verified` here means
DONE plus nonempty API reload, not independent factual evaluation or browser
acceptance; MP3/MP4 exports need separate live download and media checks.

New Study runs record SHA-256 fingerprints of application Python source and the
runner at start and at each observation. `source_unchanged=false` makes the run
unsuitable as a fixed-revision comparison, even when individual outputs succeed.
This is a source-file check, not a container/model/dataset reproducibility claim.

Inspect a persisted media artifact through the actual export API and Celery:

```powershell
python -m evaluation.study_media_export_e2e --artifact-id <uuid> `
  --output-dir evaluation/results/full_flow_55/media-check
```

The probe downloads MP3/MP4, checks streams, decoding and audible volume; MP4
also needs 15-20 distinct persisted image shots, 240-360 seconds and nonblank,
changing sampled frames. It stores the file, sample frames and `evidence.json`.
Failures remain failures; it does not certify visual semantics or browser use.
For an isolated live storyboard/image preview using the source lesson owner's
provider scope (consumes that owner's text/image quota):

```powershell
docker compose exec -T backend python -u -m evaluation.lesson_art_direction_probe `
  --source-artifact <five-minute-lesson-uuid> `
  --output-dir evaluation/results/lesson-art-direction-samples
```

This samples the first, middle and last scene, each as one transient shot. It
does not update the source artifact or replace its MP4. It saves composed PNGs,
storyboard, slide specs, provider/model, raw illustration hashes, scoped OCR results,
service/renderer source hashes and a contact sheet locally,
then deletes its temporary object-store uploads. Use a new output directory for
each attempt. Three accepted images are not a full 15-20-shot video, an export
test, a human preference score or scientific image verification.
OCR pass refers to the AI illustration before source-extractive typography is
composed. The resulting slide is allowed to contain its authored Unicode text.
The probe retains final planner responses as `planner-*.txt` for syntax/contract
debugging. These local ignored files can contain source-derived lesson content;
they are not credential logs, public assets or evidence of independent review.
Use `--plan-only` to validate the current storyboard and inspect its resolved
copy without consuming image quota. This reports `plan_checks_passed` separately
from `image_checks_passed`, creates no contact sheet, and is not an image smoke test.

For bounded real registration/session/foreign-ACL and logged-out login-browser
checks, see `evaluation/live_auth_browser_probe_20261019.md`; its reported scope
must not be extrapolated to all 55 criteria or credentialed UI navigation.

The read-only authenticated route probe is
`node server/evaluation/scoped_authenticated_ui_probe_20261019.mjs` from the
repository root. It requires the cached Puppeteer dependency and installed Chrome
declared in that script. Optional `--run-id <completed-artifact-run>` and
`--label <output-directory-name>` select a retained public-test artifact in
`huhuhu`. `--workspace-id f5234304-a9f0-4632-8813-eca5d6d81b1a` can instead target
`huhuhu-regression-20261019`; these two workspaces are explicitly allowlisted,
and the selected run must belong to the selected workspace.
It checks desktop/mobile layout, dialog focus/Escape and image decoding
after scrolling lazy thumbnails. Session injection, blocked external requests
and the empty model-catalog fixture are recorded; no mutations, speech playback
or end-to-end login are claimed. Interrupted attempts are retained alongside the
latest probe JSON rather than counted as successful runs.

The raw datasets are stored under `server/evaluation/datasets/raw/` and are
ignored by Git because MultiModalQA includes more than 2 GB of images. Dataset
checksums and aggregate statistics are available in
`server/evaluation/manifests/public_datasets.json`.

Pilot predictions are stored under
`server/evaluation/results/public_dataset_pilot/<run_timestamp>/`. The reviewed
cross-run summary is `server/evaluation/manifests/week07_public_dataset_pilot.json`.

There is currently no benchmark screen in the web application. The existing
`/analytics` route is workspace learning analytics, not scientific experiment
tracking. For now, inspect JSON/JSONL results in the editor and use
`docs/reports/submission/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` plus the Week 7 report for the
reviewed tables. A future research UI should expose only manifest summaries and
paginated prediction samples through an authenticated API; it should not serve
the raw image corpus directly.

## AI-Assisted Review Is Not Human Validation

The 23/10 held-out component check is reproducible with:

```powershell
python -m evaluation.ragtruth_locked_check --model gemini-3.1-flash-lite `
  --user-id <configured-user-uuid> --count 30 --seed 20261023 `
  --output-dir evaluation/results/<new-directory>
```

It validates raw dataset checksums, selects distinct official test QA sources
without labels, saves selection before inference, rejects truncated sources
and model substitution, and reports every error. It does not certify the whole
system or reproduce five published methods. Do not tune the Critic against its
test outputs. The protocol must be read before execution.

`research_audit --review-labels <labels.json> --review-form <blank.csv>
--reviewer-kind ai --output-dir <new-directory>` applies explicitly authored
source-only labels without a gold key. It requires exact ID coverage, a rationale
and a verbatim answer span for unsupported labels. It preserves the original
blank form and writes `ai_review.csv` plus hashed `ai_review_manifest.json`.
The label packet must declare `reviewer_kind=ai` and `independent_human_review=false`.

After locking labels, `--review-form <ai_review.csv> --review-key <key.jsonl>
--reviewer-kind ai --output-dir <another-new-directory>` writes `ai_review.json`
with `ai_vs_dataset_gold`, never `human_vs_dataset_gold`. An uncertain label is
not counted as a negative. Chat ID keys are mappings, not gold annotations.
Do not relabel disagreements to match dataset gold, merge AI labels with human
forms, or report the result as an independent/blind/expert assessment.

The 21/10 source-reviewed packet is documented in
`docs/reports/submission/AI_ASSISTED_REVIEW_2026_10_21.md`. It does not certify a final
benchmark, universal correctness, or an academic grade.

## Focused Product Acceptance

`python -m evaluation.product_acceptance_round --only identity|workspaces|categories
--output-dir evaluation/results/<new-directory>` calls the local running API
with newly registered disposable accounts and reads owned DB rows to verify
mutations/denials. It does not send OTP or call AI providers. Workspaces retained
by the API harness are recorded, not silently deleted or relabelled as ingestion.
Run inside the named serving backend (`docker exec thedocai-backend ...`);
Compose service lookup can select an active one-off test container instead.

`node server/evaluation/product_identity_browser_probe.mjs <unique-label>` runs
real browser forms/session boundaries, including delayed logout network failure,
double-submit and next-user workspace isolation. Its single synthetic 429 is
explicitly labelled browser-response evidence; real Redis/HTTP enforcement and
natural expiry are separate receipts. Never put passwords/tokens/OTP into output.
These focused checks do not close all 644 acceptance cases.

`campaign_personal_probe --output-dir <new-directory>` creates disposable members
and explicitly seeds labelled facts, quiz/deck and notification fixtures. It
checks real recall isolation, legacy preferences/attributes, bulk ownership,
assessment submission idempotency and recipient-only inbox changes. Seeded rows
are not AI-generated artifacts or real learner evidence. The local embedding
model is used; no provider generation is requested.

`node server/evaluation/campaign_notebook_browser.mjs <unique-label>` checks an
owned manual notebook's edit/save/cancel/reload, error recovery and modal
geometry/focus in 16 viewport/locale/theme combinations. Its single HTTP 503 is
an explicit browser double. Tokens stay in memory and are excluded from output.

`campaign_upload_boundary_probe --output-dir <new-directory>` creates fresh
disposable accounts and an owned workspace with a viewer membership. It
checks negative video/signature/archive/private-URL paths and no new DB jobs;
it does not certify scanner deployment, remote redirects or successful ingestion.

`campaign_rag_dialogue_probe --user-id <id> --message-id <owned-user-message>
--output-dir <new-directory>` reviews only pre-target history and the same
workspace/source selection, comparing original/contextual retrieval and rerank.
It performs no provider generation. `campaign_three_modes_probe --user-id <id>
--workspace-id <authorized-workspace> --output-dir <new-directory>` creates a new
test conversation and runs eight sequential real-provider cases, including the
reported short plan follow-up, unsupported facts, source-free AI/Hybrid and
empty selection. These are functional checks, not independent semantic review
or held-out research. Preserve every error and do not retune against test gold.

`campaign_three_modes_probe --suite selection --document-id <owned-ready-source>
--foreign-document-id <disposable-foreign-source> --user-id <id>
--workspace-id <authorized-workspace> --output-dir <new-directory>` pins a
Scikit-learn source's latest version and content digest, then checks eleven real
requests across source/mode switches, unsupported questions, mixed/foreign IDs
and social/system dialogue. It compares streamed citation identities with both lazy citation
and full-message reload endpoints. The foreign source's content is not read.
The source must contain the declared supervised/unsupervised fact; this is a
purpose-specific functional pilot, not a general dataset/quality benchmark.
The command exits nonzero on a failed or incomplete run; retain prior outputs.

`node server/evaluation/campaign_chat_sources_browser.mjs <unique-label>` reads
the completed `20261025_chat_selection_live_v3` owned pilot and its conversation.
It checks eleven saved bubbles, attribution absence/presence, actual citation
modal/quote and source-popover geometry across five viewports, VI/EN and themes.
Auth is injected from the already authorized live session in memory, not a
login test. The browser blocks writes and external requests; it must not edit
the conversation, trigger generation or export credentials. Scope is these
saved responses, not all Chat controls or all document locator types.
The expanded browser check also measures the answer/composer bounds and opens
each mobile auxiliary Sheet. A labelled GET-response control removes only inline
markers from a saved answer while retaining its real stored sources and words;
it must produce no citation footer despite lexical overlap. This response double
never changes the database or claims that a provider generated the control.
`--layout-only` restricts the run to a tablet geometry diagnostic; it cannot
be used as the complete twenty-view browser evidence. Source/harness digests
are recorded, and an interrupted run is not a completed acceptance receipt.

## Remaining Acceptance Batch

The continuation batch tests first and leaves observed product defects for later.
It does not silently patch runtime code or turn partial checks into acceptance.

- `python scripts/run_remaining_verification.py --label <new-label>` launches a
  disposable Compose container against `thedocai_acceptance_20261024_r1` and Redis
  database 14. Only one test suite may own that database at once. It records the
  pending ledger snapshot, logs, JUnit and application/test digests. Test packages
  are installed under `/tmp` in that disposable container, not serving services.
- `python scripts/review_remaining_verification.py --label <backend-label>
  --review-name <new-review>` links reviewed assertions to criteria. `--validate`
  checks selector existence without running tests. A mapping marked PARTIAL
  remains unticked; an available test name alone is never live coverage.
- In the named backend, `python -m evaluation.campaign_remaining_api_probe
  --output-dir evaluation/results/<new-dir>` creates disposable accounts and
  labelled 0/1/20/21/100/101 conversation fixtures. It checks pagination, owned
  mutations, foreign/bulk denials and notification recipient boundaries.
- `campaign_oauth_state_probe` uses the same output argument. It checks actual
  Redis consumption/expiry and local HTTP nonce exchange with an owned session.
  Its stored exchange payload is explicit fixture data, not Google consent.
- `campaign_agent_scope_probe` uses repository-seeded run/decision/approval rows
  to test live owner/member/outsider/anonymous/revoked-owner access and rejection.
  It never approves a provider-backed Study job or claims valid learning advice.
- `node server/evaluation/campaign_conversation_browser.mjs <new-label>` creates
  its own 101-row fixture and checks actual pagination/cache/bulk interactions.
  A labelled pin HTTP 503 must roll back display state; a failed assertion stays
  a recorded defect, not a reason to edit product code during this batch.
- `node server/evaluation/campaign_notification_browser.mjs <new-label>` reuses
  only the disposable account from `20261025_remaining_api_v2`, adds three labelled
  notices and checks read/deep-link/read-all/reload. It is not a delivery test.
- `campaign_environment_probe --output-dir evaluation/results/<new-dir>` reads
  resources, an explicit nonsecret settings allowlist, model/package inventories,
  FFmpeg/OCR binaries and actual worker queues. It embeds one synthetic sentence
  with the configured local sentence-transformers provider. Use process-only
  `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1` to prohibit model downloads; never edit
  `.env`. Queue readiness is not reconciler recovery, OCR accuracy or capacity.
- `campaign_operations_probe` uses the same output argument. It checks seeded
  usage rollups/date offsets, feedback target chains, admin monitoring and owned
  avatar bytes/profile changes. A disposable seeded admin role is restored to
  USER in finally. Undecodable signature-only images must not become a pass.
- `node server/evaluation/campaign_frontend_resilience.mjs <new-label>` checks
  Dashboard/Analytics/Knowledge Base read-failure states using labelled HTTP 503,
  then real refresh bursts with a correctly signed expired owned JWT. No actual
  session wait, provider generation or Google consent is claimed. Empty fallback
  metrics and retry races remain defects; valid reload is not error-state proof.
- `campaign_study_lifecycle_probe --output-dir evaluation/results/<new-dir>`
  creates 14 manual artifact kinds and labelled quiz/deck fixtures with disposable
  principals. Its object-manifest negative controls must use ONLY marker keys
  created for its own second account, never real-user keys. The observed S1 is
  retained, not fixed by the probe. Marker objects are cleaned in finally.
- `node server/evaluation/campaign_study_interactions.mjs <new-label>` uses only
  that lifecycle fixture. It renders 28 desktop/mobile views and exercises FAQ,
  case, exam, quiz and cards through real APIs. Manual fixture progress resets are
  explicitly recorded; no generation or independent grading is claimed. Add
  `--extra-progress-only` to skip completed views and check only plan/outline
  tick/save/reload/Tab/download. Only these two non-generating Markdown export
  POSTs are allowed; browser download bytes must match the original hash.
- `campaign_password_probe` uses the standard output argument and disposable
  accounts only. OTPs come from `send_email=False`, are never output, and are
  cleaned from their own Redis keys. Real HTTP changes/reset and session
  revocation do not prove mailbox delivery, Google consent or browser redirect.
- `node server/evaluation/campaign_admin_browser.mjs <new-label>` temporarily
  provisions only an already identified disposable admin, restores role/names
  in finally and restricts the Users search to two owned fixtures. Delayed GETs
  and one failing PATCH test stale responses and confirmation recovery. Use
  real browser double-click and wait for dialog animation, not same-tick DOM calls.
- `python scripts/run_remaining_verification.py --label <new-label>
  --suite official-scorer` runs only the formerly skipped MMQA adapter case in a
  disposable container with evaluation-only word2number. It must actually pass,
  not skip, before closing its scorer gap. No dataset inference is performed.

Keep failed harness outputs separate from corrected new-directory runs. Review
the exact failing assertion before classifying it as a product defect. Run the
finalizer only when required receipts exist; it preserves full and partial scope.

`python scripts/finalize_verification_campaign.py frontend --label <new-label>`
records all frontend Node tests, lint, TypeScript and build logs plus a before/after
source/config digest in a new campaign directory. Failed checks or changed source
make the command fail; passing it alone does not close browser acceptance gates.
`snapshot --label <new-label>` writes a separate sanitized image/mount/lock digest
snapshot; it does not overwrite earlier evidence or export container environment.

26/10 follow-up tools:
- `campaign_graph_identity_live --user-id <authorized-user> --output-dir <new-dir>`
  uploads two distinct PPTX byte streams with identical extracted text. Both must
  genuinely reach Enriched with scoped graph chunk IDs and canonical paths;
  deleting only the new first source must preserve the second download/graph.
- `campaign_tool_contract_probe --output-dir <new-dir>` runs labelled handlers
  through the actual registry: schemas, concurrent duplicate calls, scope,
  success-only cache and private exception suppression. It is not live tool ACL.
- `run_remaining_verification.py --suite agent --label <new-label>` runs the
  Agent tests in the isolated acceptance DB. One DB suite at a time, as above.
- OAuth state probe also checks creator-process exit, three independent Redis
  consumers and unchanged owned CloudCode grants. These are local controls,
  not a fake Google authorization/identity or an HTTP load-balancer test.
- `review_product_fix_batch.py review-bundle --label <new-label>` checks the
  exact reviewer ZIP/current-review forms and separates AI labels. A stale
  alternate Chat form is not the distributed packet. It never fills human ratings.
# Acceptance contract continuation (31/10)

`python scripts/run_remaining_verification.py --suite to145 --label <new-label>`
from the repository root runs the Agent/Tool/Chat contracts and
`tests/test_acceptance_decision_boundaries.py` in the disposable test container,
using the acceptance database and Redis14. Do not overlap another suite on that
database. Learner fixtures, provider failures and verifier verdicts are explicitly
synthetic. This is not cloud generation, browser coverage or a new benchmark.

`evaluation.campaign_to145_metadata_probe --output-dir <new-directory>` runs
six metadata tools on a fresh owned workspace with labelled DB-seeded documents;
five HTTP routes also check owner/outsider/anonymous access. Metadata-only version
keys intentionally have no object: they must never be used as ingestion or
original-download evidence. Credentials stay in memory and sessions are logged out.

`scripts/review_to145_contracts.py --label <completed-run>` checks exact assertion
selectors, source hashes and the separate live metadata receipt before writing a
new immutable criterion review. The finalizer publishes only those explicit
criteria; a missing/failed/skipped assertion cannot be replaced by test totals.
Ledger relocation uses the documentation manifest and verifies relocated bytes;
it does not rewrite historical confirmation content.

## Personal-scope continuation (01/11)

Run one isolated suite at a time:
`python scripts/run_remaining_verification.py --suite to170 --label <new-label>`.
This covers Agent/ACL/quiz contracts and three exact Memory postprocess cases,
not provider-backed conversations or a new research experiment.

`scripts/prepare_to170_batch.py` writes a new manifest with 25 scoped records,
238 mounted operations, 17 FE routes, safe config allowlist, budgets and stop
conditions. It is preparation, not evidence that every endpoint was tested.
Never describe a late manifest as preregistration of already inspected pilots.
Use `--help` on each entrypoint for its required labels; never reuse output dirs.

- `campaign_to170_probe` creates fresh principals/workspaces via API and explicit
  metadata-only source/learning fixtures, checks workspace/UUID/bulk/Memory and
  observation attribution. Optional retained sessions are only for the follow-up
  browser. They are not mailbox/OAuth credentials or real-user sessions.
- `campaign_to170_browser.mjs` checks two Memory types, create/filter/reload and
  actual pin requests. Study source_type is study_note; wait for mutations to
  finish before the next click. Injecting a valid fixture session is not login UI.
- `campaign_to170_supplement`, `campaign_to170_pending_review` and
  `campaign_to170_graph_probe` check explicit UUIDs/pending/canonical graph.
  Inspect recall facts rather than its echoed query; PostgreSQL graph links are
  not Neo4j extraction accuracy. Terminal AgentRun fixtures are not executions.
- `campaign_to170_contract_probe` runs actual planner/save gates with labelled
  persistence/queue doubles; it must not be counted as worker extraction.
- `campaign_to170_cleanup` revokes all retained disposable sessions without
  deleting historical jobs, attempts or failed receipts. Manual Memory API writes
  can queue ordinary enrichment; a no-generation budget is not measured zero cost.
- `scripts/verify_acceptance_backup.py` dumps ONLY the fixed acceptance DB into
  a private file and restores into its fixed new isolated DB; an existing target
  is rejected, not reset. This checks schema/selected counts on nearly empty test
  data, not serving-stack recovery. Do not share the dump or bundle it for submission.
- `scripts/review_to170_batch.py` requires exact passing receipts/selectors,
  current hashes, session cleanup and backup verification. Ten criteria concern
  preparation. Historical harness failure is retained with its explicit corrected
  pending check; no unrelated failure is waived. `scripts/test_to170_batch.py`
  exercises negative controls; finalizer publishes only the reviewed IDs.

## Model, preprocessing and context continuation (01/11)

`prepare_to200_batch.py` snapshots candidate conditions before the first contract
run; candidates are not accepted criteria or research preregistration. Later
OAuth/browser and index controls expand the functional checks, not a held-out
experiment. `capture_to200_source.py` records pre-fix per-file hashes without
publishing contents/secrets. Keep both original and corrected evidence directories.

- `run_remaining_verification.py --suite to200 --label <new-label>` runs focused
  model/preprocessing/Memory/tool contracts in the acceptance DB/Redis14. New
  `test_context_and_transcript_boundaries.py` first reproduces ten actual failing
  boundaries. Do not describe the older 427 passing tests as evidence these gaps
  were absent. The helper's 28k-character example is beyond public Chat's 10k cap;
  additional small-budget controls apply inside the helper contract.
- `campaign_to200_data_probe` requires offline cached sentence-transformers.
  It exercises real cleaner/chunker, records tokenizer/revision/dimension, golden
  coverage and one local embedding vector. It is not document upload or ASR QA.
- `campaign_to200_credentials` uses four spawned processes on a new temporary
  encrypted store, never product credentials. It removes its own temporary store.
- `campaign_to200_upload_probe` rejects safe negative inputs on both endpoints;
  its explicitly seeded legacy MP4 is generated by local FFmpeg and stored under
  its new workspace. Original download is real; there is no video ingestion.
- `campaign_to200_context_probe` runs actual ChatPipeline/DB with a deterministic
  LLM and no Celery delivery; it asserts one generation and no duplicate retrieval,
  Memory or reranking. Disabled-tool intent can return used_function_calling=true
  while executing no calls; do not misclassify that metadata as a policy breach.
- `campaign_to200_scanner_probe` changes settings only inside its short-lived
  process and uses an unreachable socket double. Mode controls are not production
  ClamAV, EICAR or malware detection accuracy tests.
- `campaign_to200_study_batch_probe` requires the isolated acceptance DB. Actual
  first execution persists a quiz Job; a labelled timeout on the second retains
  that Job and produces one partial-success response. Broker dispatch is doubled;
  the retained QUEUED fixture is not an executed Study artifact.
- `google_return_browser_probe.mjs <new-label>` checks both local origins with
  labelled Google start/exchange/denial/offline controls and real owned password
  sessions. It verifies callback cleanup, useful errors and session revocation;
  it does not certify new Google consent or upstream Google outages.
- `verification_source_impact.py` can retain only the two explicit helper edits
  and one added regression file after a new full isolated suite; other app/test
  or runner changes invalidate retention. Two historical skips remain explicit.
  A source edit does not rebuild/deploy immutable serving images. Old live receipt
  timestamps are never rewritten to look like fresh executions.
- `review_to200_batch.py` and `test_to200_batch.py` gate individual conditions,
  current hashes and negative controls. `RAG-13`, complete Study idempotency,
  general cost-unknown display and worker-lease completion remain broader than
  this batch and must not be auto-closed by its passing tests.
  The target of 200 is not an acceptance requirement: v1 proposed thirty scopes,
  but closeout rejected OAUTH-08's real-consent blocker. Retain v1 unchanged;
  v2 accepts twenty-nine and leaves OAUTH-08 BLOCKED with partial browser evidence.

### Continuation Toward 255

`prepare_to255_batch.py` freezes 74 functional candidate conditions at 199 PASS;
this is not a promise to close 56 or a scientific preregistration. The interrupted
first 1,029-test run has JUnit/log output but no final harness receipt; keep it
separate from the second completed 1,029-test receipt.

- `campaign_to255_study_contracts` enforces the isolated acceptance DB and no
  broker/generation. Seven real pre-fix mismatch controls fail; after correction
  22 checks pass. Added request identity tests cover legacy rows, two competing
  payloads, source readiness, all-ready snapshot stability and trace-only retry.
- `campaign_to255_approval_contracts` uses real DB transactions/independent ASGI
  sessions and explicit actor fixtures. Duplicate approval returns one Job and
  one dispatcher call. No background generation, browser approval or expiry
  scheduler is claimed.
- `campaign_to255_password_browser.mjs <label>` performs two actual form logins,
  changes the owned password with a service-issued undelivered OTP and verifies
  both old sessions are denied and return to login. Bind the proof helper to the
  existing container environment in memory; Compose exec may resolve a changed
  env_file. Never print that environment or OTP. Earlier helper failures are not
  product login failures or evidence of a mailed OTP.
- `campaign_to255_index_faults` requires isolated PostgreSQL, actual worker locks
  and real transactions. Storage/embedding/queue retry are labelled doubles;
  injected transaction-local writes test rollback without touching serving data.
- `verification_study_request_impact.py` allows only the pinned Study service
  change and its test file, after a fresh full suite. Historical hashes/receipts
  remain historical; old selectors must all pass again. Any unrelated drift or
  missing/skipped regression prevents retention.
- `map_legacy55_acceptance.py` emits a complete scope crosswalk, not a 55/55
  result. `review_to255_batch.py` publishes only complete scoped conditions;
  remaining original conditions stay unticked even when related tests pass.
