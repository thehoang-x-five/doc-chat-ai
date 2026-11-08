"""Inspect real translation of an owned lesson copy without publishing a run or artifact."""
from __future__ import annotations

import argparse
import asyncio
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

from app.api.v1.study import _user_ai_scope
from app.db.models import StudyArtifact, User
from app.db.session import AsyncSessionLocal, async_engine
from app.services.study.study_practice_service import StudyPracticeService
from app.services.study.study_transformation_service import StudyTransformationService
from evaluation.runner import _source_fingerprint


class DraftOnlySession:
    async def commit(self):
        pass

    async def refresh(self, artifact):
        pass


async def run(args):
    output = Path(args.output)
    if output.exists():
        raise ValueError("Use a new evidence path")
    before = _source_fingerprint()
    receipt = {"scope": "Real-provider source translation on an owned copied lesson. No DB output/status writes, no images, no full original-source review or video acceptance.",
               "source_before": before, "calls": [], "passed": False}
    original = StudyPracticeService._call_llm

    async def capture(self, prompt, **kwargs):
        response, provider, model = await original(self, prompt, **kwargs)
        receipt["calls"].append({"request": json.loads(prompt), "response": response, "provider": provider, "model": model})
        return response, provider, model

    StudyPracticeService._call_llm = capture
    try:
        async with AsyncSessionLocal() as db:
            user = await db.get(User, UUID(args.user_id))
            artifact = await db.get(StudyArtifact, UUID(args.artifact_id))
            if not user or not artifact or artifact.created_by != user.id or artifact.artifact_type != "five_min_lesson":
                raise ValueError("Owned lesson required")
            draft = SimpleNamespace(title=artifact.title, source_chunks_json=deepcopy(artifact.source_chunks_json),
                meta_json={"output_language": (artifact.meta_json or {}).get("output_language", "vi")})
            async with _user_ai_scope(db, user):
                await StudyTransformationService(DraftOnlySession())._repair_five_min_lesson(
                    draft, model=args.model, user_id=args.user_id)
            receipt["translation_repairs"] = draft.meta_json.get("source_translation_repairs", [])
            receipt["narration_source_filter"] = draft.meta_json.get("narration_source_filter")
            receipt["passages"] = draft.meta_json.get("source_translation_passages", [])
            receipt["passed"] = len(draft.meta_json["render_payload"]["lesson_video"]["scenes"]) == 7
    except Exception as exc:
        receipt["error_type"] = type(exc).__name__
        if isinstance(exc, ValueError):
            receipt["error"] = str(exc)[:500]
    finally:
        StudyPracticeService._call_llm = original
        await async_engine.dispose()
        receipt["source_after"] = _source_fingerprint()
        receipt["passed"] &= before == receipt["source_after"]
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": receipt["passed"], "calls": len(receipt["calls"]), "error_type": receipt.get("error_type")}))
    return receipt["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--artifact-id", required=True)
    parser.add_argument("--model")
    parser.add_argument("--output", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args())) else 1)
