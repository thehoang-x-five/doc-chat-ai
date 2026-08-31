"""Persisted visual generation for five-minute lesson scenes."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import StudyArtifact
from app.services.study.study_practice_service import StudyPracticeService


class StudyVisualService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_lesson_scene(
        self,
        artifact: StudyArtifact,
        scene_index: int,
        model: str | None = None,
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
        title = str(scene.get("title") or artifact.title).strip()
        message = str(scene.get("message") or "").strip()
        visual_cue = str(scene.get("visual_cue") or "").strip()
        image_prompt = (
            "Create a polished 16:9 anime educational illustration for a personal learning video. "
            "Use clean cinematic cel shading, expressive adult characters, a coherent blue-cyan visual identity, "
            "clear subject hierarchy, and accurate educational objects. Fill the complete frame. "
            "Do not draw words, letters, numbers, logos, watermarks, UI, captions, or speech bubbles. "
            "Keep the same friendly young adult instructor across the lesson: dark hair, navy jacket, "
            "professional and approachable. "
            f"Lesson topic: {artifact.title}. Scene: {title}. Key message: {message}. "
            f"Visual direction: {visual_cue or 'Show the concept with a concrete visual metaphor.'}"
        )

        from app.services.generation.image_generation_service import get_image_generation_service
        from app.storage.object_store import ObjectStore

        generated = await get_image_generation_service().generate(
            prompt=image_prompt,
            num_images=1,
            aspect_ratio="16:9",
            negative_prompt="text, typography, caption, watermark, logo, distorted face, extra fingers, low quality",
            model=model,
        )
        if not generated.success or not generated.images:
            raise RuntimeError(generated.error or "Image model did not return an illustration")

        encoded = generated.images[0]
        if encoded.startswith("data:"):
            encoded = encoded.split(",", 1)[-1]
        try:
            image_bytes = base64.b64decode(encoded, validate=True)
        except Exception as exc:
            raise RuntimeError("Image model returned invalid image data") from exc

        if image_bytes.startswith(b"\xff\xd8\xff"):
            extension, content_type = "jpg", "image/jpeg"
        elif image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
            extension, content_type = "webp", "image/webp"
        else:
            extension, content_type = "png", "image/png"

        key = f"study-artifacts/{artifact.created_by}/{artifact.id}/scene-{scene_index}.{extension}"
        ObjectStore().upload(key, image_bytes, content_type)
        visual_assets = dict(meta.get("visual_assets") or {})
        previous_asset = visual_assets.get(str(scene_index))
        if isinstance(previous_asset, dict) and previous_asset.get("key") != key:
            try:
                ObjectStore().delete(previous_asset["key"])
            except Exception:
                pass
        visual_assets[str(scene_index)] = {
            "key": key,
            "content_type": content_type,
            "provider": generated.provider,
            "model": generated.model,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        meta["visual_assets"] = visual_assets
        artifact.meta_json = meta
        await self.db.commit()
        await self.db.refresh(artifact)
        return {
            "scene_index": scene_index,
            "provider": generated.provider,
            "model": generated.model,
            "image_path": f"/api/v1/study/artifacts/{artifact.id}/visuals/{scene_index}",
        }
