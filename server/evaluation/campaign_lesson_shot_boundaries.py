"""Read-only shot boundary review on an owned failed lesson, without provider calls."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import UUID

from app.db.models import StudyArtifact
from app.db.session import AsyncSessionLocal, async_engine
from app.services.study.study_lesson_shots import NARRATION_PARTS_VERSION, narration_parts
from evaluation.study_all_types_e2e import source_fingerprint


def metadata_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


async def run(args):
    output = Path(args.output)
    if output.exists():
        raise ValueError("Use a new evidence path")
    result = {"scope": "Read-only owned persisted lesson segmentation, no provider call, image generation, artifact or Job write. Not video acceptance.",
              "version": NARRATION_PARTS_VERSION, "source_before": source_fingerprint(),
              "artifact_id": args.artifact_id, "scenes": [], "checks": []}
    try:
        async with AsyncSessionLocal() as db:
            artifact = await db.get(StudyArtifact, UUID(args.artifact_id))
            if not artifact or str(artifact.created_by) != args.user_id or artifact.artifact_type != "five_min_lesson":
                raise ValueError("Owned lesson required")
            before = metadata_hash(artifact.meta_json)
            lesson = artifact.meta_json["render_payload"]["lesson_video"]
            counts = lesson["shot_counts"]
            for index, (scene, count) in enumerate(zip(lesson["scenes"], counts)):
                original = " ".join(scene["narration"].split())
                parts = narration_parts(scene, count)
                old = (artifact.meta_json.get("visual_shots") or {}).get(str(index)) or []
                result["scenes"].append({"index": index, "parts": parts,
                                         "previous_saved_narration": [item.get("narration") for item in old if item]})
                result["checks"].append({"name": f"scene_{index}_exact_ordered_words_and_count",
                                         "passed": len(parts) == count and all(parts) and " ".join(parts) == original})
            await db.refresh(artifact)
            result["metadata_unchanged"] = before == metadata_hash(artifact.meta_json)
            result["checks"].append({"name": "all_saved_scenes_covered", "passed": len(counts) == len(lesson["scenes"]) == len(result["scenes"])})
    finally:
        await async_engine.dispose()
    result["source_after"] = source_fingerprint()
    result["passed"] = result["metadata_unchanged"] and result["source_before"] == result["source_after"] and all(item["passed"] for item in result["checks"])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "checks": len(result["checks"]), "metadata_unchanged": result["metadata_unchanged"]}))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-id", required=True)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--output", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
