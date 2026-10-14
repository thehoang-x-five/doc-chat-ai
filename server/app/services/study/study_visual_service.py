"""Persisted visual generation for five-minute lesson scenes."""

from __future__ import annotations

import base64
import asyncio
import hashlib
import io
import json
import os
import re
from datetime import datetime, timezone
from typing import Any

from PIL import Image, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import StudyArtifact
from app.services.study.study_practice_service import StudyPracticeService
from app.services.study.study_lesson_frames import render_scene_card
from app.services.study.study_lesson_shots import narration_parts


class StudyImageQuotaError(RuntimeError):
    pass


class StudyVisualService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_lesson_shot(
        self,
        artifact: StudyArtifact,
        scene_index: int,
        shot_index: int,
        shot_count: int,
        model: str | None = None,
        *,
        force: bool = False,
    ) -> dict[str, Any]:
        if artifact.artifact_type != "five_min_lesson":
            raise ValueError("Image shots are only available for five-minute lessons")
        meta = dict(artifact.meta_json or {})
        lesson = (meta.get("render_payload") or {}).get("lesson_video") or {}
        scenes = lesson.get("scenes") or lesson.get("slides") or []
        if not 0 <= scene_index < len(scenes):
            raise ValueError("Invalid lesson scene")
        counts = lesson.get("shot_counts") or []
        if len(counts) != len(scenes) or int(counts[scene_index]) != shot_count:
            raise ValueError("Lesson image shot plan is missing or outdated")
        if not 0 <= shot_index < shot_count:
            raise ValueError("Invalid lesson image shot")

        scene = scenes[scene_index]
        speech = narration_parts(scene, shot_count)[shot_index]
        requested_model = model or os.getenv("STUDY_LESSON_IMAGE_PROVIDER", "auto-image")
        if requested_model in ("auto", ""):
            requested_model = "auto-image"
        prompt = self.scene_image_prompt(
            artifact.title, scene, speech=speech, shot_index=shot_index, shot_count=shot_count,
        )
        fingerprint = hashlib.sha256(
            f"lesson-shot-v1:{requested_model}:{prompt}".encode("utf-8")
        ).hexdigest()
        shots = dict(meta.get("visual_shots") or {})
        scene_shots = list(shots.get(str(scene_index)) or [])
        while len(scene_shots) < shot_count:
            scene_shots.append(None)
        previous = scene_shots[shot_index]
        if not force and isinstance(previous, dict) and previous.get("prompt_hash") == fingerprint and previous.get("key"):
            return self._shot_response(artifact, scene_index, shot_index, previous)

        from app.services.generation.image_generation_service import get_image_generation_service
        from app.storage.object_store import ObjectStore

        generator = get_image_generation_service()
        for attempt in range(4):
            generated = await generator.generate(
                prompt=prompt,
                num_images=1,
                aspect_ratio="16:9",
                negative_prompt="text, typography, caption, watermark, logo, unrelated objects",
                preferred_provider=requested_model,
                provider_only=requested_model != "auto-image",
            )
            if generated.success or attempt == 3:
                break
            error = str(generated.error or "")
            if "invalid image payload" in error.lower():
                if attempt >= 1:
                    break
                await asyncio.sleep(2)
                continue
            if not any(marker in error.lower() for marker in ("429", "resource_exhausted", "rate_limit")):
                break
            if re.search(r"reset after\s+[1-9][0-9]*h", error, re.IGNORECASE):
                break
            match = re.search(r'"(?:quotaResetDelay|retryDelay)"\s*:\s*"([0-9.]+)s"', error)
            if match and float(match.group(1)) > 60:
                break
            wait_seconds = min(30.0, max(2.0, float(match.group(1)) + 1.0)) if match else min(30.0, 5.0 * (attempt + 1))
            await asyncio.sleep(wait_seconds)
        if not generated.success or not generated.images:
            error = str(generated.error or "")
            if any(marker in error.lower() for marker in ("402", "429", "quota", "resource_exhausted")):
                raise StudyImageQuotaError("Image provider quota or billing is unavailable; retry after it resets")
            raise RuntimeError(error or "Image provider did not return a lesson shot")
        encoded = generated.images[0].split(",", 1)[-1] if generated.images[0].startswith("data:") else generated.images[0]
        try:
            image_bytes = base64.b64decode(encoded, validate=True)
        except Exception as exc:
            raise RuntimeError("Image provider returned invalid image data") from exc
        if image_bytes.startswith(b"\xff\xd8\xff"):
            extension, content_type = "jpg", "image/jpeg"
        elif image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
            extension, content_type = "webp", "image/webp"
        elif image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            extension, content_type = "png", "image/png"
        else:
            raise RuntimeError("Image provider returned an unsupported image format")
        try:
            with Image.open(io.BytesIO(image_bytes)) as image:
                width, height = image.size
                image.verify()
        except (OSError, UnidentifiedImageError, ValueError) as exc:
            raise RuntimeError("Image provider returned a corrupt lesson image") from exc
        if width < 640 or height < 360 or abs(width / height - 16 / 9) > 0.08:
            raise RuntimeError("Image provider returned an image outside the 16:9 lesson format")

        image_hash = hashlib.sha256(image_bytes).hexdigest()
        for other_scene, assets in shots.items():
            for other_index, other in enumerate(assets or []):
                if (other_scene, other_index) != (str(scene_index), shot_index) and isinstance(other, dict) and other.get("image_hash") == image_hash:
                    raise RuntimeError("Image provider returned a duplicate lesson shot")
        key = f"study-artifacts/{artifact.created_by}/{artifact.id}/shot-{scene_index}-{shot_index}-{image_hash[:16]}.{extension}"
        ObjectStore().upload(key, image_bytes, content_type)
        asset = {
            "key": key,
            "content_type": content_type,
            "provider": generated.provider,
            "model": generated.model,
            "prompt_hash": fingerprint,
            "image_hash": image_hash,
            "narration": speech,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        scene_shots[shot_index] = asset
        shots[str(scene_index)] = scene_shots
        meta["visual_shots"] = shots
        if shot_index == 0:
            scene_assets = dict(meta.get("visual_assets") or {})
            scene_assets[str(scene_index)] = asset
            meta["visual_assets"] = scene_assets
        meta["visual_count"] = sum(
            isinstance(item, dict) and bool(item.get("key"))
            for assets in shots.values() for item in (assets or [])
        )
        meta["visual_status"] = "ready" if meta["visual_count"] == int(meta.get("visual_target") or 0) else "partial"
        previous_export = dict(meta.get("export_assets") or {}).pop("mp4", None)
        meta["export_assets"] = {name: asset for name, asset in (meta.get("export_assets") or {}).items() if name != "mp4"}
        meta["export_jobs"] = {name: job for name, job in (meta.get("export_jobs") or {}).items() if name != "mp4"}
        artifact.meta_json = meta
        await self.db.commit()
        await self.db.refresh(artifact)
        if isinstance(previous, dict) and previous.get("key") and previous["key"] != key:
            try:
                ObjectStore().delete(previous["key"])
            except Exception:
                pass
        if isinstance(previous_export, dict) and previous_export.get("key"):
            try:
                ObjectStore().delete(previous_export["key"])
            except Exception:
                pass
        return self._shot_response(artifact, scene_index, shot_index, asset)

    @staticmethod
    def _shot_response(artifact: StudyArtifact, scene_index: int, shot_index: int, asset: dict[str, Any]) -> dict[str, Any]:
        return {
            "scene_index": scene_index,
            "provider": str(asset.get("provider") or ""),
            "model": str(asset.get("model") or ""),
            "image_path": f"/api/v1/study/artifacts/{artifact.id}/visuals/{scene_index}/shots/{shot_index}",
        }

    async def generate_lesson_scene(
        self,
        artifact: StudyArtifact,
        scene_index: int,
        model: str | None = None,
        *,
        prefer_ai: bool = True,
        fallback_to_local: bool = False,
    ) -> dict[str, Any]:
        if artifact.artifact_type != "five_min_lesson":
            raise ValueError("Visual generation is only available for five-minute lessons")

        meta = dict(artifact.meta_json or {})
        render_payload = meta.get("render_payload") or {}
        if int(render_payload.get("version") or 0) < 8:
            render_payload = StudyPracticeService._build_render_payload(
                artifact.artifact_type,
                artifact.title,
                artifact.content_markdown,
            )
            meta["render_payload"] = render_payload
        lesson = render_payload.get("lesson_video") or {}
        scenes = lesson.get("scenes") or lesson.get("slides") or []
        if scene_index < 0 or scene_index >= len(scenes):
            raise ValueError("Invalid lesson scene")

        scene = scenes[scene_index]
        fingerprint = self.scene_hash(artifact.title, scene, "ai" if prefer_ai else "local")
        visual_assets = dict(meta.get("visual_assets") or {})
        previous_asset = visual_assets.get(str(scene_index))
        if isinstance(previous_asset, dict) and previous_asset.get("scene_hash") == fingerprint:
            return self._response(artifact, scene_index, previous_asset)

        from app.storage.object_store import ObjectStore
        ai_error: str | None = None
        generated = None
        if prefer_ai:
            from app.services.generation.image_generation_service import get_image_generation_service
            try:
                generated = await get_image_generation_service().generate(
                    prompt=self.scene_image_prompt(artifact.title, scene),
                    num_images=1,
                    aspect_ratio="16:9",
                    negative_prompt="text, typography, caption, watermark, logo, unrelated characters",
                    model=model,
                )
                if not generated.success or not generated.images:
                    raise RuntimeError(generated.error or "Image model did not return an illustration")
                encoded = generated.images[0]
                if encoded.startswith("data:"):
                    encoded = encoded.split(",", 1)[-1]
                image_bytes = base64.b64decode(encoded, validate=True)
                if image_bytes.startswith(b"\xff\xd8\xff"):
                    extension, content_type = "jpg", "image/jpeg"
                elif image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
                    extension, content_type = "webp", "image/webp"
                elif image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                    extension, content_type = "png", "image/png"
                else:
                    raise ValueError("Image model returned an unsupported image format")
            except Exception as exc:
                if not fallback_to_local:
                    raise
                ai_error = str(exc)
        if not prefer_ai or ai_error:
            image_bytes = render_scene_card(scene, artifact.title, scene_index)
            extension, content_type = "png", "image/png"
            fingerprint = self.scene_hash(artifact.title, scene, "local")

        key = f"study-artifacts/{artifact.created_by}/{artifact.id}/scene-{scene_index}.{extension}"
        ObjectStore().upload(key, image_bytes, content_type)
        visual_assets = dict(meta.get("visual_assets") or {})
        if isinstance(previous_asset, dict) and previous_asset.get("key") != key:
            try:
                ObjectStore().delete(previous_asset["key"])
            except Exception:
                pass
        visual_assets[str(scene_index)] = {
            "key": key,
            "content_type": content_type,
            "provider": generated.provider if generated and not ai_error else "local",
            "model": generated.model if generated and not ai_error else "scene-card-v1",
            "scene_hash": fingerprint,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        meta["visual_assets"] = visual_assets
        artifact.meta_json = meta
        await self.db.commit()
        await self.db.refresh(artifact)
        response = self._response(artifact, scene_index, visual_assets[str(scene_index)])
        if ai_error:
            response["ai_error"] = ai_error
        return response

    @staticmethod
    def scene_image_prompt(
        lesson_title: str,
        scene: dict[str, Any],
        *,
        speech: str | None = None,
        shot_index: int = 0,
        shot_count: int = 1,
    ) -> str:
        bullets = "; ".join(str(item) for item in (scene.get("bullets") or [])[:3])
        narration = speech or str(scene.get("narration") or "")[:600]
        return (
            "Create one accurate 16:9 educational illustration for this exact lesson scene. "
            "The NARRATION SEGMENT is the image's subject: depict its specific concepts, objects and relationships, "
            "not a generic picture of the whole lesson. Keep the same visual style across adjacent shots. "
            "If abstract, use a simple conceptual diagram. Avoid unrelated people or decorative metaphors. "
            "Do not draw words, letters, numbers, logos, UI, or captions. "
            f"Lesson: {lesson_title}. Scene: {scene.get('title') or ''}. Shot {shot_index + 1}/{shot_count}. "
            f"Key message: {scene.get('message') or ''}. Details: {bullets}. "
            f"NARRATION SEGMENT: {narration}. Visual direction: {scene.get('visual_cue') or ''}."
        )

    @staticmethod
    def scene_hash(lesson_title: str, scene: dict[str, Any], mode: str) -> str:
        return hashlib.sha256(json.dumps(
            {"lesson": lesson_title, "scene": scene, "mode": mode},
            ensure_ascii=False, sort_keys=True, default=str,
        ).encode("utf-8")).hexdigest()

    @staticmethod
    def _response(artifact: StudyArtifact, scene_index: int, asset: dict[str, Any]) -> dict[str, Any]:
        return {
            "scene_index": scene_index,
            "provider": asset.get("provider"),
            "model": asset.get("model"),
            "image_path": f"/api/v1/study/artifacts/{artifact.id}/visuals/{scene_index}",
        }
