# Public benchmark workflow

Install the evaluation-only packages before running scientific benchmarks:

```powershell
python -m pip install -r requirements-evaluation.txt
```

They are intentionally excluded from the product runtime image.

The approved public datasets are **MultiModalQA** and **RAGTruth**. Raw data and
generated predictions are machine-local and ignored by Git. Only manifests,
scripts and reviewed summaries are versioned.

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
