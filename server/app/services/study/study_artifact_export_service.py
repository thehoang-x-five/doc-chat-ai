"""Render persisted study artifacts into downloadable files."""
from __future__ import annotations

import asyncio
import math
import json
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from app.db.models import StudyArtifact
from app.services.study.study_asset_policy import owns_artifact_asset
from app.services.study.study_lesson_frames import render_narration_frame
from app.services.study.study_lesson_shots import narration_parts
from app.storage.object_store import ObjectStore

LESSON_VIDEO_EXPORT_VERSION = "lesson-mp4:v3"


@dataclass(frozen=True)
class StudyArtifactExport:
    data: bytes
    extension: str
    media_type: str
    policy_version: str | None = None


class StudyArtifactExportService:
    """Create real MP3/MP4 exports and deterministic text exports."""

    TTS_MAX_ATTEMPTS = 3
    TTS_ATTEMPT_TIMEOUT_SECONDS = 180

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
            requested = self._podcast_duration_range(str(meta.get("prompt") or ""))
            if requested:
                actual = await self._audio_seconds(output_path)
                lower, upper = requested
                if not lower <= actual <= upper:
                    await self._pace_audio([output_path], lower if actual < lower else upper)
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
        if multi_shot:
            from app.services.study.study_visual_service import StudyVisualService

            if any(
                not StudyVisualService.image_quality_is_current(asset)
                for assets in visual_shots.values() for asset in assets
            ):
                raise ValueError("Lesson images must pass the current text-free image check; regenerate the shots")
        authored_durations = [scene.get("duration_seconds", 40) for scene in scenes]
        if any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0 for value in authored_durations):
            raise ValueError("Invalid lesson scene duration")
        authored_seconds = float(sum(authored_durations))
        if not 240 <= authored_seconds <= 360:
            raise ValueError("Lesson timing must total between 240 and 360 seconds")
        # Keep codec/frame quantization away from the inclusive acceptance boundaries.
        target_seconds = min(359.0, max(241.0, authored_seconds))

        with tempfile.TemporaryDirectory(prefix="study-lesson-") as temp_dir:
            root = Path(temp_dir)
            segment_paths: list[Path] = []
            pending_segments: list[tuple[Path, Path, Path]] = []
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
                    if not owns_artifact_asset(artifact, asset.get("key")):
                        raise ValueError("Lesson image is outside the artifact storage scope")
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
                    pending_segments.append((image_path, audio_path, segment_path))
            audio_paths = [paths[1] for paths in pending_segments]
            measured_seconds = sum([await self._audio_seconds(path) for path in audio_paths])
            target_seconds = self._lesson_timing_target(target_seconds, measured_seconds)
            await self._pace_audio(audio_paths, target_seconds)
            for image_path, audio_path, segment_path in pending_segments:
                await self._render_video_segment(image_path, audio_path, segment_path)
                segment_paths.append(segment_path)

            output_path = root / "lesson.mp4"
            await self._concat_video(segment_paths, output_path)
            await self._validate_lesson_video(output_path, target_seconds)
            return StudyArtifactExport(output_path.read_bytes(), "mp4", "video/mp4", LESSON_VIDEO_EXPORT_VERSION)

    @staticmethod
    def _lesson_timing_target(planned_seconds: float, measured_seconds: float) -> float:
        if not math.isfinite(measured_seconds) or measured_seconds <= 0:
            raise ValueError("Invalid synthesized lesson narration duration")
        target = min(359.0, max(241.0, planned_seconds))
        if not 0.8 <= measured_seconds / target <= 1.2:
            # Authored timing is an estimate; preserve natural speech within the 4-6 minute contract.
            target = min(359.0, max(241.0, measured_seconds))
        if not 0.8 <= measured_seconds / target <= 1.2:
            raise ValueError(
                f"Measured lesson narration ({measured_seconds:.1f}s) cannot fit 240-360 seconds "
                "without excessive stretching; regenerate the script"
            )
        return target

    async def _validate_lesson_video(self, path: Path, target_seconds: float) -> None:
        """Measure the encoded output; correct small codec drift, never pad or hide missing speech."""
        for attempt in range(2):
            process = await asyncio.create_subprocess_exec(
                "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, _ = await asyncio.wait_for(process.communicate(), timeout=30)
            except BaseException:
                if process.returncode is None:
                    process.kill()
                await process.wait()
                raise
            if process.returncode:
                raise ValueError("Cannot validate the rendered lesson video")
            payload = json.loads(stdout)
            streams = payload.get("streams") or []
            video = next((item for item in streams if item.get("codec_type") == "video"), {})
            audio = next((item for item in streams if item.get("codec_type") == "audio"), {})
            if (video.get("codec_name") != "h264" or audio.get("codec_name") != "aac"
                    or video.get("width") != 1280 or video.get("height") != 720):
                raise ValueError("Lesson video must contain H.264 picture and AAC narration at 1280x720")
            measured = [float((payload.get("format") or {}).get("duration") or 0),
                        float(video.get("duration") or 0), float(audio.get("duration") or 0)]
            if any(not math.isfinite(value) or value <= 0 for value in measured):
                raise ValueError("Lesson video has invalid picture or narration duration")
            if max(measured) - min(measured) > 1.0:
                raise ValueError("Lesson picture and narration are out of sync")
            if all(240 <= value <= 360 and abs(value - target_seconds) <= 0.5 for value in measured):
                return
            ratio = target_seconds / measured[0]
            if attempt or not 0.98 <= ratio <= 1.02:
                raise ValueError("Rendered lesson duration is outside its timing contract; regenerate the narration")
            corrected = path.with_name(path.stem + "-timed.mp4")
            await self._run_ffmpeg(
                "-i", str(path), "-vf", f"setpts={ratio:.10f}*(PTS-STARTPTS)",
                "-af", f"atempo={1 / ratio:.10f}", "-r", "12",
                "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-crf", "27",
                "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(corrected),
            )
            corrected.replace(path)

    @staticmethod
    def _podcast_duration_range(prompt: str) -> tuple[float, float] | None:
        match = re.search(r"\b(\d{1,2})\s*(?:[-–]\s*(\d{1,2})\s*)?(?:phút|minutes?|mins?)\b", prompt, re.IGNORECASE)
        if not match:
            return None
        lower, upper = int(match[1]), int(match[2] or match[1])
        return (lower * 60.0, upper * 60.0) if 1 <= lower <= upper <= 30 else None

    @staticmethod
    async def _audio_seconds(path: Path) -> float:
        process = await asyncio.create_subprocess_exec(
            "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, _ = await asyncio.wait_for(process.communicate(), timeout=30)
        except BaseException:
            if process.returncode is None:
                process.kill()
            await process.wait()
            raise
        if process.returncode:
            raise ValueError("Cannot measure synthesized narration duration")
        duration = float(json.loads(stdout)["format"]["duration"])
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Invalid synthesized narration duration")
        return duration

    async def _pace_audio(self, paths: list[Path], target_seconds: float) -> None:
        """Fit measured speech to the authored timing, without silence or extreme stretching."""
        if not paths or not math.isfinite(target_seconds) or target_seconds <= 0:
            raise ValueError("Invalid narration timing target")
        actual = sum([await self._audio_seconds(path) for path in paths])
        tempo = actual / target_seconds
        if not 0.8 <= tempo <= 1.2:
            raise ValueError("Narration is too short or long for the requested duration; regenerate the script")
        if abs(tempo - 1) < 0.005:
            return
        for path in paths:
            paced = path.with_name(path.stem + "-paced.mp3")
            await self._run_ffmpeg("-i", str(path), "-af", f"atempo={tempo:.8f}",
                                   "-c:a", "libmp3lame", "-q:a", "3", str(paced))
            paced.replace(path)

    async def _synthesize(self, *, text: str, voice: str, output_path: Path) -> None:
        if not text:
            text = "Nội dung học tập."
        try:
            import edge_tts
            from aiohttp import ClientConnectionError, ClientResponseError
            from edge_tts.exceptions import NoAudioReceived, WebSocketError
        except ImportError as exc:
            raise RuntimeError("Máy chủ chưa cài engine TTS để xuất audio.") from exc

        partial_path = output_path.with_suffix(output_path.suffix + ".part")
        try:
            for attempt in range(self.TTS_MAX_ATTEMPTS):
                partial_path.unlink(missing_ok=True)
                try:
                    # Communicate is single-use and already chunks long UTF-8 text.
                    communicate = edge_tts.Communicate(text=text, voice=voice, rate="+8%")
                    await asyncio.wait_for(
                        communicate.save(str(partial_path)),
                        timeout=self.TTS_ATTEMPT_TIMEOUT_SECONDS,
                    )
                    if not partial_path.exists() or partial_path.stat().st_size == 0:
                        raise NoAudioReceived("TTS returned no audio")
                    partial_path.replace(output_path)
                    return
                except ClientResponseError as exc:
                    if exc.status == 403:
                        raise RuntimeError(
                            "Edge TTS rejected the handshake (HTTP 403). Install "
                            "edge-tts>=7.3.1,<8.0.0 from requirements-extra.txt in "
                            "the export worker; older clients lack Sec-MS-GEC v2. "
                            "If already updated, check provider availability."
                        ) from exc
                    if exc.status != 429 and not 500 <= exc.status < 600:
                        raise
                    if attempt + 1 == self.TTS_MAX_ATTEMPTS:
                        raise
                except (ClientConnectionError, asyncio.TimeoutError, NoAudioReceived, WebSocketError):
                    if attempt + 1 == self.TTS_MAX_ATTEMPTS:
                        raise
                await asyncio.sleep(2 ** attempt)
        finally:
            partial_path.unlink(missing_ok=True)

    async def _concat_audio(self, paths: list[Path], output_path: Path) -> None:
        concat_path = output_path.with_suffix(".txt")
        concat_path.write_text("\n".join(f"file '{path.as_posix()}'" for path in paths), encoding="utf-8")
        await self._run_ffmpeg(
            "-f", "concat", "-safe", "0", "-i", str(concat_path),
            "-c:a", "libmp3lame", "-q:a", "3", str(output_path),
        )

    async def _render_video_segment(self, image_path: Path, audio_path: Path, output_path: Path) -> None:
        seconds = await self._audio_seconds(audio_path)
        await self._run_ffmpeg(
            "-framerate", "12", "-loop", "1", "-i", str(image_path), "-i", str(audio_path),
            "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264", "-threads", "1", "-tune", "stillimage", "-preset", "veryfast", "-crf", "27",
            "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p",
            "-t", f"{seconds:.8f}", "-shortest", str(output_path),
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
        try:
            _, stderr = await asyncio.wait_for(process.communicate(), timeout=600)
        except BaseException:
            if process.returncode is None:
                process.kill()
            await process.wait()
            raise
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
