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
`docs/reports/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` plus the Week 7 report for the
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
`docs/reports/AI_ASSISTED_REVIEW_2026_10_21.md`. It does not certify a final
benchmark, universal correctness, or an academic grade.
