"""Render persisted study artifacts into downloadable files."""
from __future__ import annotations

import asyncio
import math
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from app.db.models import StudyArtifact
from app.services.study.study_lesson_frames import render_narration_frame
from app.services.study.study_lesson_shots import narration_parts
from app.storage.object_store import ObjectStore


@dataclass(frozen=True)
class StudyArtifactExport:
    data: bytes
    extension: str
    media_type: str


class StudyArtifactExportService:
    """Create real MP3/MP4 exports and deterministic text exports."""

    PODCAST_VOICES = {
        "vi": ("vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"),
        "en": ("en-US-AvaMultilingualNeural", "en-US-AndrewMultilingualNeural"),
    }
    LESSON_VOICES = {"vi": "vi-VN-HoaiMyNeural", "en": "en-US-AvaMultilingualNeural"}

    def __init__(self, store: ObjectStore | None = None) -> None:
        self.store = store or ObjectStore()

    async def render(self, artifact: StudyArtifact) -> StudyArtifactExport:
        if artifact.artifact_type == "audio_script":
            return await self._render_podcast(artifact)
        if artifact.artifact_type == "five_min_lesson":
            return await self._render_lesson_video(artifact)
        return StudyArtifactExport(
            data=(artifact.content_markdown or "").encode("utf-8"),
            extension="md",
            media_type="text/markdown; charset=utf-8",
        )

    @staticmethod
    def cache_key(artifact: StudyArtifact, extension: str) -> str:
        return f"study-artifacts/{artifact.created_by}/{artifact.id}/exports/artifact.{extension}"

    async def _render_podcast(self, artifact: StudyArtifact) -> StudyArtifactExport:
        meta = dict(artifact.meta_json or {})
        output_language = str(meta.get("output_language") or "vi")
        voices = self.PODCAST_VOICES.get(output_language, self.PODCAST_VOICES["vi"])
        render_payload = dict(meta.get("render_payload") or {})
        turns = list((render_payload.get("podcast") or {}).get("turns") or [])
        valid_turns = [turn for turn in turns if str(turn.get("text") or "").strip()]
        if not valid_turns:
            valid_turns = [{"speaker": 0, "text": artifact.content_markdown or artifact.title}]

        with tempfile.TemporaryDirectory(prefix="study-podcast-") as temp_dir:
            root = Path(temp_dir)
            audio_paths: list[Path] = []
            for index, turn in enumerate(valid_turns):
                speaker = 1 if int(turn.get("speaker") or 0) == 1 else 0
                output_path = root / f"turn-{index:04d}.mp3"
                await self._synthesize(
                    text=self._plain_speech_text(str(turn.get("text") or "")),
                    voice=voices[speaker],
                    output_path=output_path,
                )
                audio_paths.append(output_path)

            output_path = root / "podcast.mp3"
            await self._concat_audio(audio_paths, output_path)
            return StudyArtifactExport(output_path.read_bytes(), "mp3", "audio/mpeg")

    async def _render_lesson_video(self, artifact: StudyArtifact) -> StudyArtifactExport:
        meta = dict(artifact.meta_json or {})
        output_language = str(meta.get("output_language") or "vi")
        lesson_voice = self.LESSON_VOICES.get(output_language, self.LESSON_VOICES["vi"])
        render_payload = dict(meta.get("render_payload") or {})
        lesson = render_payload.get("lesson_video") or {}
        scenes = list(lesson.get("scenes") or lesson.get("slides") or [])
        from app.services.study.study_quality_service import StudyArtifactQualityService

        if output_language in self.LESSON_VOICES and any(
            not StudyArtifactQualityService.scene_text_matches_language(scene, output_language)
            for scene in scenes
        ):
            raise ValueError(
                "Lesson narration or visible scene text does not match the requested output language. "
                "Regenerate the lesson before exporting video."
            )
        visual_assets = dict(meta.get("visual_assets") or {})
        visual_shots = dict(meta.get("visual_shots") or {})
        shot_counts = list(lesson.get("shot_counts") or [])
        multi_shot = bool(shot_counts)
        if not scenes:
            raise ValueError("Bài giảng chưa có cảnh để xuất video.")
        if multi_shot and (
            len(shot_counts) != len(scenes)
            or any(
                len(visual_shots.get(str(index)) or []) != int(shot_counts[index])
                or any(not isinstance(asset, dict) or not asset.get("key") for asset in (visual_shots.get(str(index)) or []))
                for index in range(len(scenes))
            )
        ):
            raise ValueError("Bài giảng chưa tạo đủ ảnh AI cho từng đoạn lời dẫn.")
        if not multi_shot and any(not isinstance(visual_assets.get(str(index)), dict) for index in range(len(scenes))):
            raise ValueError("Bài giảng chưa dựng đủ hình minh họa để xuất video.")

        with tempfile.TemporaryDirectory(prefix="study-lesson-") as temp_dir:
            root = Path(temp_dir)
            segment_paths: list[Path] = []
            for index, scene in enumerate(scenes):
                narration = str(
                    scene.get("narration")
                    or scene.get("message")
                    or scene.get("title")
                    or artifact.title
                )
                speech_parts = (
                    narration_parts(scene, int(shot_counts[index]))
                    if multi_shot else self._narration_parts(self._plain_speech_text(narration))
                )
                for part_index, speech in enumerate(speech_parts):
                    asset = (
                        visual_shots[str(index)][part_index]
                        if multi_shot else visual_assets[str(index)]
                    )
                    if multi_shot and asset.get("narration") != speech:
                        raise ValueError("Lesson image narration does not match the current script")
                    image_bytes = await asyncio.to_thread(self.store.download, asset["key"])
                    stem = f"scene-{index:04d}-shot-{part_index:02d}"
                    image_path = root / f"{stem}.png"
                    image_path.write_bytes(render_narration_frame(
                        image_bytes, scene, artifact.title, index, speech,
                        detail=not multi_shot and part_index % 2 == 1,
                    ))
                    audio_path = root / f"{stem}.mp3"
                    await self._synthesize(text=speech, voice=lesson_voice, output_path=audio_path)
                    segment_path = root / f"{stem}.mp4"
                    await self._render_video_segment(image_path, audio_path, segment_path)
                    segment_paths.append(segment_path)

            output_path = root / "lesson.mp4"
            await self._concat_video(segment_paths, output_path)
            return StudyArtifactExport(output_path.read_bytes(), "mp4", "video/mp4")

    async def _synthesize(self, *, text: str, voice: str, output_path: Path) -> None:
        if not text:
            text = "Nội dung học tập."
        try:
            import edge_tts
        except ImportError as exc:
            raise RuntimeError("Máy chủ chưa cài engine TTS để xuất audio.") from exc
        communicate = edge_tts.Communicate(text=text[:12000], voice=voice, rate="+8%")
        await communicate.save(str(output_path))
        if not output_path.exists() or output_path.stat().st_size == 0:
            raise RuntimeError("Dịch vụ TTS không tạo được audio.")

    async def _concat_audio(self, paths: list[Path], output_path: Path) -> None:
        concat_path = output_path.with_suffix(".txt")
        concat_path.write_text("\n".join(f"file '{path.as_posix()}'" for path in paths), encoding="utf-8")
        await self._run_ffmpeg(
            "-f", "concat", "-safe", "0", "-i", str(concat_path),
            "-c:a", "libmp3lame", "-q:a", "3", str(output_path),
        )

    async def _render_video_segment(self, image_path: Path, audio_path: Path, output_path: Path) -> None:
        await self._run_ffmpeg(
            "-framerate", "12", "-loop", "1", "-i", str(image_path), "-i", str(audio_path),
            "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264", "-threads", "1", "-tune", "stillimage", "-preset", "veryfast", "-crf", "27",
            "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p", "-shortest", str(output_path),
        )

    async def _concat_video(self, paths: list[Path], output_path: Path) -> None:
        concat_path = output_path.with_suffix(".txt")
        concat_path.write_text("\n".join(f"file '{path.as_posix()}'" for path in paths), encoding="utf-8")
        await self._run_ffmpeg(
            "-f", "concat", "-safe", "0", "-i", str(concat_path),
            "-c", "copy", "-movflags", "+faststart", str(output_path),
        )

    @staticmethod
    async def _run_ffmpeg(*arguments: str) -> None:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *arguments,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            message = stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"Không thể dựng file media: {message[-600:]}")

    @staticmethod
    def _plain_speech_text(value: str) -> str:
        value = re.sub(r"```[\s\S]*?```", " ", value)
        value = re.sub(r"\[([^\]]+)]\([^)]*\)", r"\1", value)
        value = re.sub(r"[#*_`|~>]", " ", value)
        return re.sub(r"\s+", " ", value).strip()

    @staticmethod
    def _narration_parts(narration: str) -> list[str]:
        """Keep every spoken word in order while giving each shot its own caption."""
        words = narration.split()
        if len(words) < 12:
            return [narration] if narration else []
        count = min(4, max(2, math.ceil(len(words) / 42)))
        return [
            " ".join(words[start:end])
            for part in range(count)
            if (start := round(part * len(words) / count)) < (end := round((part + 1) * len(words) / count))
        ]

    @staticmethod
    def _image_extension(content_type: str) -> str:
        if "jpeg" in content_type or "jpg" in content_type:
            return "jpg"
        if "webp" in content_type:
            return "webp"
        return "png"
