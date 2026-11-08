"""Capture scoped storyboard text responses for an owned failed lesson checkpoint."""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from uuid import UUID

from app.api.v1.study import _user_ai_scope
from app.db.models import StudyArtifact, User
from app.db.session import AsyncSessionLocal, async_engine
from app.services.study.study_practice_service import StudyPracticeService
from app.services.study.study_visual_service import StudyVisualService
from evaluation.study_all_types_e2e import source_fingerprint


async def run(args):
    out = Path(args.output)
    if out.exists():
        raise ValueError("Use a new evidence path")
    receipt = {"scope": "Owned checkpoint storyboard diagnosis, real provider, no DONE override",
               "dry_run": args.dry_run, "artifact_id": args.artifact_id,
               "source_before": source_fingerprint(), "calls": []}
    original = StudyPracticeService._call_llm
    original_image_check = StudyVisualService._check_image_text
    receipt["image_checks"] = []

    async def capture_image(image_bytes):
        quality = await original_image_check(image_bytes)
        index = len(receipt["image_checks"])
        image_path = out.with_name(out.stem + f"_raw_{index}.png")
        image_path.write_bytes(image_bytes)
        receipt["image_checks"].append({"path": str(image_path), "quality": quality})
        return quality

    async def capture(self, prompt, **kwargs):
        response, provider, model = await original(self, prompt, **kwargs)
        receipt["calls"].append({"request": json.loads(prompt), "response": response,
                                 "provider": provider, "model": model})
        return response, provider, model

    StudyPracticeService._call_llm = capture
    StudyVisualService._check_image_text = staticmethod(capture_image)
    try:
        async with AsyncSessionLocal() as db:
            user = await db.get(User, UUID(args.user_id))
            artifact = await db.get(StudyArtifact, UUID(args.artifact_id))
            if not user or not artifact or artifact.created_by != user.id:
                raise ValueError("Owned checkpoint required")
            if args.dry_run:
                receipt["metadata_before"] = hashlib.sha256(json.dumps(
                    artifact.meta_json, sort_keys=True, ensure_ascii=False,
                ).encode()).hexdigest()
            async with _user_ai_scope(db, user):
                service = StudyVisualService(db)
                if args.dry_run:
                    artifact = SimpleNamespace(
                        id=artifact.id, artifact_type=artifact.artifact_type,
                        created_by=artifact.created_by, title=artifact.title,
                        content_markdown=artifact.content_markdown,
                        meta_json=deepcopy(artifact.meta_json),
                    )

                    class DraftOnlySession:
                        async def refresh(self, *unused, **kwargs):
                            pass

                        async def commit(self):
                            pass

                        async def rollback(self):
                            pass

                    service = StudyVisualService(DraftOnlySession())
                if args.compare_reference_image:
                    reference = Path(args.compare_reference_image).read_bytes()
                    edited = Path(args.compare_edited_image).read_bytes()
                    receipt["reference_fidelity"] = service._reference_edit_fidelity(reference, edited)
                    receipt["reference_image_sha256"] = hashlib.sha256(reference).hexdigest()
                    receipt["edited_image_sha256"] = hashlib.sha256(edited).hexdigest()
                    receipt["scope"] = "Read-only owned checkpoint reference/edit appearance check, no provider call or artifact/Job write; not semantic or video acceptance"
                elif args.clean_text_from:
                    from app.services.generation.image_generation_service import get_image_generation_service

                    edited = await get_image_generation_service().generate(
                        prompt="Remove every word, letter, digit, mathematical symbol and pseudo-writing from the supplied illustration. Preserve the illustration's objects, geometry, colors and white background. Restore clean unlabeled surfaces where the writing was. Do not add a caption, label or any new object.",
                        reference_image_data=base64.b64encode(Path(args.clean_text_from).read_bytes()).decode(),
                        preferred_provider="auto-image", aspect_ratio="16:9", num_images=1,
                    )
                    if not edited.success:
                        raise RuntimeError("Native edit provider rejected the operation")
                    data = base64.b64decode(edited.images[0].split(',')[-1], validate=True)
                    receipt['edit_provider'] = edited.provider
                    receipt['edit_model'] = edited.model
                    receipt['edit_quality'] = await capture_image(data)
                elif args.shot_index is not None:
                    counts = artifact.meta_json['render_payload']['lesson_video']['shot_counts']
                    await service.generate_lesson_shot(artifact, args.scene_index, args.shot_index, counts[args.scene_index])
                    receipt["shot_ready"] = True
                else:
                    await service.prepare_lesson_visuals(artifact)
                    receipt["plan_ready"] = True
    except Exception as exc:
        receipt["error_type"] = type(exc).__name__
        receipt["error"] = str(exc)[:800] if isinstance(exc, ValueError) else "Provider operation failed"
    finally:
        StudyPracticeService._call_llm = original
        StudyVisualService._check_image_text = staticmethod(original_image_check)
        if args.dry_run and receipt.get("metadata_before"):
            async with AsyncSessionLocal() as verify_db:
                persisted = await verify_db.get(StudyArtifact, UUID(args.artifact_id))
                receipt["metadata_after"] = hashlib.sha256(json.dumps(
                    persisted.meta_json, sort_keys=True, ensure_ascii=False,
                ).encode()).hexdigest() if persisted else None
            receipt["persisted_metadata_unchanged"] = receipt["metadata_before"] == receipt["metadata_after"]
        receipt["source_after"] = source_fingerprint()
        receipt["source_unchanged"] = receipt["source_before"] == receipt["source_after"]
        await async_engine.dispose()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"plan_ready": receipt.get("plan_ready", False), "shot_ready": receipt.get("shot_ready", False), "calls": len(receipt["calls"]), "error": receipt.get("error")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--artifact-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--scene-index", type=int, default=0)
    parser.add_argument("--shot-index", type=int)
    parser.add_argument("--clean-text-from")
    parser.add_argument("--compare-reference-image")
    parser.add_argument("--compare-edited-image")
    parser.add_argument("--dry-run", action="store_true", help="Plan on a detached copy without persisting a visual plan")
    args = parser.parse_args()
    if args.dry_run and (args.shot_index is not None or args.clean_text_from):
        parser.error("--dry-run only supports storyboard planning, not image generation")
    if bool(args.compare_reference_image) != bool(args.compare_edited_image):
        parser.error("Both reference and edited image paths are required")
    if args.compare_reference_image and (args.shot_index is not None or args.clean_text_from):
        parser.error("Reference comparison cannot be combined with image generation")
    asyncio.run(run(args))
