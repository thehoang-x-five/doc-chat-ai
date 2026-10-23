"""Live provider smoke for 15 distinct lesson images; temporary objects are deleted."""

from __future__ import annotations

import argparse
import asyncio
import json
from types import SimpleNamespace
from uuid import uuid4

from PIL import Image
from io import BytesIO

from app.services.study.study_artifact_export_service import StudyArtifactExportService
from app.services.study.study_lesson_shots import lesson_shot_counts, narration_parts
from app.services.study.study_visual_service import StudyVisualService
from app.storage.object_store import ObjectStore


SCENES = [
    ("Iris flower", "The iris flower has visible petals and sepals. Petals are the inner colored flower parts. Sepals form the outer floral structure."),
    ("Measurements", "Sepal length is measured in centimeters. Sepal width is a separate measurement. Petal length and width complete the four features."),
    ("Dataset", "The dataset has one hundred and fifty samples. The samples belong to three iris species. Each species contributes fifty labeled examples."),
    ("Preprocessing", "A scaler learns statistics from training samples. The same fitted scaler transforms validation samples. Fitting on test samples would leak information."),
    ("Classification", "A classifier learns boundaries between the species. It predicts a species from the four measurements. The test set estimates performance on unseen flowers."),
]


class SmokeSession:
    async def commit(self) -> None:
        pass

    async def refresh(self, artifact: SimpleNamespace) -> None:
        pass


async def main(render: bool) -> None:
    scenes = [
        {"title": title, "message": speech, "narration": speech, "bullets": [], "visual_cue": title}
        for title, speech in SCENES
    ]
    counts = lesson_shot_counts(len(scenes))
    artifact = SimpleNamespace(
        id=uuid4(), created_by=uuid4(), title="Iris classification lesson",
        artifact_type="five_min_lesson",
        meta_json={"output_language": "en", "render_payload": {"version": 8, "lesson_video": {
            "scenes": scenes, "shot_counts": counts, "total_shots": sum(counts),
        }}, "visual_target": sum(counts)},
    )
    store = ObjectStore()
    service = StudyVisualService(SmokeSession())
    result: dict = {"target": sum(counts), "generated": 0, "distinct": 0, "speech_mapped": False, "rendered_mp4": False}
    try:
        for scene_index, count in enumerate(counts):
            for shot_index in range(count):
                await service.generate_lesson_shot(artifact, scene_index, shot_index, count)
                result["generated"] += 1
                print(f"shot {result['generated']}/{result['target']}", flush=True)
        shots = artifact.meta_json["visual_shots"]
        assets = [asset for items in shots.values() for asset in items]
        result["distinct"] = len({asset["image_hash"] for asset in assets})
        result["speech_mapped"] = all(
            [asset["narration"] for asset in shots[str(index)]] == narration_parts(scene, counts[index])
            for index, scene in enumerate(scenes)
        )
        result["dimensions"] = []
        for asset in assets:
            image = Image.open(BytesIO(store.download(asset["key"])))
            result["dimensions"].append(list(image.size))
        if render:
            video = await StudyArtifactExportService(store=store).render(artifact)
            result["rendered_mp4"] = video.data[4:8] == b"ftyp"
            result["video_bytes"] = len(video.data)
        result["passed"] = (
            result["generated"] == result["target"] == result["distinct"]
            and result["speech_mapped"]
            and all(width / height > 1.7 and width / height < 1.85 for width, height in result["dimensions"])
            and (not render or result["rendered_mp4"])
        )
    finally:
        for items in (artifact.meta_json.get("visual_shots") or {}).values():
            for asset in items:
                if asset and asset.get("key"):
                    store.delete(asset["key"])
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true", help="Also run TTS and FFmpeg MP4 export")
    args = parser.parse_args()
    asyncio.run(main(args.render))
