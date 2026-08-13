"""Render persisted study artifacts into downloadable files."""
from __future__ import annotations

import asyncio
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.db.models import StudyArtifact
from app.storage.object_store import ObjectStore


@dataclass(frozen=True)
class StudyArtifactExport:
    data: bytes
    extension: str
    media_type: str


class StudyArtifactExportService:
    """Create real MP3/MP4 exports and deterministic text exports."""

    PODCAST_VOICES = ("en-US-AvaMultilingualNeural", "en-US-AndrewMultilingualNeural")
    LESSON_VOICE = "en-US-AvaMultilingualNeural"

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
        render_payload = dict((artifact.meta_json or {}).get("render_payload") or {})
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
                    voice=self.PODCAST_VOICES[speaker],
                    output_path=output_path,
                )
                audio_paths.append(output_path)

            output_path = root / "podcast.mp3"
            await self._concat_audio(audio_paths, output_path)
            return StudyArtifactExport(output_path.read_bytes(), "mp3", "audio/mpeg")

    async def _render_lesson_video(self, artifact: StudyArtifact) -> StudyArtifactExport:
        meta = dict(artifact.meta_json or {})
        render_payload = dict(meta.get("render_payload") or {})
        lesson = render_payload.get("lesson_video") or {}
        scenes = list(lesson.get("scenes") or lesson.get("slides") or [])
        visual_assets = dict(meta.get("visual_assets") or {})
        if not scenes:
            raise ValueError("Bài giảng chưa có cảnh để xuất video.")
        if any(not isinstance(visual_assets.get(str(index)), dict) for index in range(len(scenes))):
            raise ValueError("Bài giảng chưa dựng đủ hình minh họa để xuất video.")

        with tempfile.TemporaryDirectory(prefix="study-lesson-") as temp_dir:
            root = Path(temp_dir)
            segment_paths: list[Path] = []
            for index, scene in enumerate(scenes):
                asset = visual_assets[str(index)]
                image_bytes = await asyncio.to_thread(self.store.download, asset["key"])
                extension = self._image_extension(str(asset.get("content_type") or ""))
                image_path = root / f"scene-{index:04d}.{extension}"
                image_path.write_bytes(image_bytes)

                narration = str(
                    scene.get("narration")
                    or scene.get("message")
                    or scene.get("title")
                    or artifact.title
                )
                audio_path = root / f"scene-{index:04d}.mp3"
                await self._synthesize(
                    text=self._plain_speech_text(narration),
                    voice=self.LESSON_VOICE,
                    output_path=audio_path,
                )
                segment_path = root / f"segment-{index:04d}.mp4"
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
            "-loop", "1", "-i", str(image_path), "-i", str(audio_path),
            "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264", "-tune", "stillimage", "-preset", "veryfast",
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
    def _image_extension(content_type: str) -> str:
        if "jpeg" in content_type or "jpg" in content_type:
            return "jpg"
        if "webp" in content_type:
            return "webp"
        return "png"
