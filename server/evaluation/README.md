# Public benchmark workflow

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

The locked runner supports `B0-B3` and `P0-P3` with the same dataset snapshot,
requested model and retrieval `top_k`. `P2/P3` support makes the experiment
reproducible; it is not itself evidence that those variants outperform the
baselines. A reported comparison must use the held-out test split, preserve all
run provenance, contain no failed predictions and include repeated-seed or
paired significance analysis.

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

Run retrieval on a fixed, modality-balanced MultiModalQA development sample:

```powershell
python -m evaluation.public_dataset_pilot --skip-ragtruth --mmqa-per-group 20
```

Run the current Critic on a balanced RAGTruth QA sample drawn only from train:

```powershell
python -m evaluation.public_dataset_pilot --skip-mmqa --ragtruth-per-class 10
```

These commands do not use either official test split. The pilot is for adapter
validation and failure analysis only; it is not the final five-model comparison.

Run one locked configuration after the dataset JSONL has been reviewed:

```powershell
python -m evaluation.runner --dataset evaluation/datasets/locked.jsonl `
  --split dev --configuration P3
```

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

## Viewing data and results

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
