"""Profile the two approved public datasets and write a reproducible manifest."""

from __future__ import annotations

import gzip
import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parent
RAW_ROOT = ROOT / "datasets" / "raw"
MANIFEST_PATH = ROOT / "manifests" / "public_datasets.json"


def _jsonl(path: Path) -> Iterable[dict]:
    handle = (
        gzip.open(path, "rt", encoding="utf-8")
        if path.suffix == ".gz"
        else path.open("rt", encoding="utf-8")
    )
    with handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _git_revision(path: Path) -> str:
    return subprocess.check_output(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        text=True,
    ).strip()


def _file(path: Path) -> dict:
    return {
        "path": path.relative_to(RAW_ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": _sha256(path),
    }


def multimodalqa_manifest() -> dict:
    root = RAW_ROOT / "multimodalqa"
    dataset = root / "dataset"
    split_files = {
        "train": dataset / "MMQA_train.jsonl.gz",
        "dev": dataset / "MMQA_dev.jsonl.gz",
        "test": dataset / "MMQA_test.jsonl.gz",
    }
    split_counts = {}
    modality_counts = {}
    for split, path in split_files.items():
        rows = list(_jsonl(path))
        split_counts[split] = len(rows)
        modality_counts[split] = dict(
            sorted(
                Counter(
                    "+".join(sorted(row.get("metadata", {}).get("modalities", [])))
                    or "unknown"
                    for row in rows
                ).items()
            )
        )

    context_files = {
        "texts": dataset / "MMQA_texts.jsonl.gz",
        "tables": dataset / "MMQA_tables.jsonl.gz",
        "images_metadata": dataset / "MMQA_images.jsonl.gz",
    }
    image_zip = root / "final_dataset_images.zip"
    image_root = root / "images"
    extracted_images = sum(1 for path in image_root.rglob("*") if path.is_file())
    return {
        "name": "MultiModalQA",
        "repository": "https://github.com/allenai/multimodalqa",
        "revision": _git_revision(root),
        "questions": sum(split_counts.values()),
        "split_counts": split_counts,
        "modality_counts": modality_counts,
        "context_counts": {
            name: sum(1 for _ in _jsonl(path)) for name, path in context_files.items()
        },
        "extracted_image_files": extracted_images,
        "license_note": (
            "The repository has no root LICENSE file. Verify dataset/image redistribution "
            "terms with the authors before publishing copies."
        ),
        "files": [
            *(_file(path) for path in split_files.values()),
            *(_file(path) for path in context_files.values()),
            _file(image_zip),
        ],
    }


def ragtruth_manifest() -> dict:
    root = RAW_ROOT / "ragtruth"
    response_path = root / "dataset" / "response.jsonl"
    source_path = root / "dataset" / "source_info.jsonl"
    responses = list(_jsonl(response_path))
    sources = list(_jsonl(source_path))
    hallucinated = sum(
        bool([label for label in row.get("labels", []) if not label.get("implicit_true")])
        for row in responses
    )
    return {
        "name": "RAGTruth",
        "repository": "https://github.com/ParticleMedia/RAGTruth",
        "revision": _git_revision(root),
        "response_count": len(responses),
        "source_count": len(sources),
        "split_counts": dict(sorted(Counter(row["split"] for row in responses).items())),
        "task_counts": dict(
            sorted(Counter(row["task_type"] for row in sources).items())
        ),
        "hallucinated_response_count": hallucinated,
        "hallucination_span_count": sum(
            len([label for label in row.get("labels", []) if not label.get("implicit_true")])
            for row in responses
        ),
        "license_note": (
            "Repository LICENSE is MIT. Keep the upstream attribution and verify source-corpus "
            "terms before redistributing dataset content."
        ),
        "files": [_file(response_path), _file(source_path), _file(root / "LICENSE")],
    }


def main() -> None:
    manifest = {
        "schema_version": "public-datasets:v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "datasets": [multimodalqa_manifest(), ragtruth_manifest()],
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(MANIFEST_PATH)


if __name__ == "__main__":
    main()
