"""Generate isolated storyboard samples from an existing lesson without replacing its images."""

from __future__ import annotations

import argparse
import asyncio
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

from PIL import Image, ImageDraw

from app.db.models import StudyArtifact, User
from app.db.session import AsyncSessionLocal, async_engine
from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager
from app.services.study.study_ai_scope import study_user_ai_scope
from app.services.study.study_practice_service import StudyPracticeService
from app.services.study.study_visual_service import StudyVisualService
from unittest.mock import patch
from app.storage.object_store import ObjectStore


class SampleSession:
    """A transient artifact exercises visual persistence logic without altering product rows."""

    async def refresh(self, artifact, **kwargs):
        pass

    async def commit(self):
        pass

    async def rollback(self):
        pass


async def run(source_id: UUID, output: Path, *, plan_only: bool = False) -> bool:
    output.mkdir(parents=True, exist_ok=True)
    result = {"source_artifact": str(source_id), "scope": "Isolated live image samples, not a full video or expert evaluation",
              "image_checks_passed": False, "plan_checks_passed": False, "plan_only": plan_only, "samples": []}
    if plan_only:
        result["scope"] = "Live storyboard only; no image generation or video export"
    artifact = None
    store = ObjectStore()
    try:
        async with AsyncSessionLocal() as db:
            source = await db.get(StudyArtifact, source_id)
            if source is None or source.artifact_type != "five_min_lesson":
                raise ValueError("Select an existing five-minute lesson")
            user = await db.get(User, source.created_by)
            if user is None or not user.is_active:
                raise ValueError("Lesson owner is unavailable")
            original = deepcopy(source.meta_json or {})
            all_scenes = ((original.get("render_payload") or {}).get("lesson_video") or {}).get("scenes") or []
            if len(all_scenes) < 3:
                raise ValueError("Select a lesson with at least three scenes")
            selected = [0, len(all_scenes) // 2, len(all_scenes) - 1]
            scenes = [deepcopy(all_scenes[index]) for index in selected]
            artifact = SimpleNamespace(
                id=uuid4(), created_by=source.created_by, artifact_type="five_min_lesson",
                title=source.title, content_markdown=source.content_markdown,
                meta_json={"output_language": original.get("output_language", "vi"),
                           "model_requested": original.get("model_requested"), "visual_target": 3,
                           "render_payload": {"version": 8, "lesson_video": {"scenes": scenes, "shot_counts": [1, 1, 1]}}},
            )
            await db.rollback()
            await db.refresh(user)
            async with study_user_ai_scope(db, user):
                service = StudyVisualService(SampleSession())
                original_call = StudyPracticeService._call_llm
                result["planner_responses"] = []

                async def recorded_call(instance, prompt, **kwargs):
                    response, provider, model = await original_call(instance, prompt, **kwargs)
                    path = output / f"planner-{len(result['planner_responses'])}.txt"
                    path.write_text(response, encoding="utf-8")
                    result["planner_responses"].append({"path": str(path), "provider": provider,
                        "model": model, "characters": len(response),
                        "sha256": hashlib.sha256(response.encode()).hexdigest()})
                    return response, provider, model

                with patch.object(StudyPracticeService, "_call_llm", recorded_call):
                    await service.prepare_lesson_visuals(artifact)
                result["plan"] = artifact.meta_json["visual_plan"]
                result["plan_checks_passed"] = True
                for index in range(0 if plan_only else 3):
                    await service.generate_lesson_shot(artifact, index, 0, 1)
                    asset = artifact.meta_json["visual_shots"][str(index)][0]
                    data = await asyncio.to_thread(store.download, asset["key"])
                    image_path = output / f"sample-{index}.png"
                    image_path.write_bytes(data)
                    result["samples"].append({
                        "original_scene": selected[index], "scene": scenes[index].get("title"),
                        "path": str(image_path), "sha256": hashlib.sha256(data).hexdigest(),
                        "provider": asset["provider"], "model": asset["model"],
                        "quality": asset["image_quality"], "storyboard": asset["storyboard"],
                        "slide_render": asset.get("slide_render"),
                        "illustration_hash": asset.get("illustration_hash"),
                    })
                    print(f"accepted sample {index + 1}/3", flush=True)
            result["image_checks_passed"] = len(result["samples"]) == 3 and all(
                item["quality"].get("passed") is True for item in result["samples"]
            )
            if not plan_only:
                canvas = Image.new("RGB", (960, 204), "white")
                draw = ImageDraw.Draw(canvas)
                for index, sample in enumerate(result["samples"]):
                    with Image.open(io.BytesIO(Path(sample["path"]).read_bytes())) as image:
                        image = image.convert("RGB")
                        image.thumbnail((320, 180))
                        canvas.paste(image, (index * 320, 0))
                    draw.text((index * 320 + 8, 184), f"sample {index + 1}", fill="black")
                canvas.save(output / "contact-sheet.jpg")
    except Exception as exc:
        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)[:500] if isinstance(exc, (ValueError, RuntimeError)) else "Live image probe failed; inspect operator logs"
    finally:
        result["cleanup_errors"] = []
        for assets in ((artifact.meta_json.get("visual_shots") or {}).values() if artifact else []):
            for asset in assets:
                if isinstance(asset, dict) and asset.get("key"):
                    try:
                        await asyncio.to_thread(store.delete, asset["key"])
                    except Exception as exc:
                        result["cleanup_errors"].append(type(exc).__name__)
        source_path = Path(__file__).resolve().parents[1] / "app/services/study/study_visual_service.py"
        result["source_sha256"] = hashlib.sha256(source_path.read_bytes()).hexdigest()
        result["renderer_sha256"] = hashlib.sha256(source_path.with_name("study_lesson_slide.py").read_bytes()).hexdigest()
        (output / "evidence.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        await get_cloudcode_manager().close()
        await async_engine.dispose()
    print(json.dumps({"image_checks_passed": result["image_checks_passed"],
                      "plan_checks_passed": result["plan_checks_passed"], "output": str(output),
                      "error": result.get("error")}, ensure_ascii=False), flush=True)
    return (result["plan_checks_passed"] if plan_only else result["image_checks_passed"]) and not result["cleanup_errors"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-artifact", type=UUID, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--plan-only", action="store_true", help="Verify planning without consuming image quota")
    args = parser.parse_args()
    raise SystemExit(0 if asyncio.run(run(args.source_artifact, args.output_dir, plan_only=args.plan_only)) else 1)
