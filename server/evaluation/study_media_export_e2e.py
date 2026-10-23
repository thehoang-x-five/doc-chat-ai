"""Export a real persisted artifact through the API and inspect downloaded media."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import UUID

import httpx
from PIL import Image, ImageStat

from evaluation.upload_chat_e2e import DEFAULT_USER_ID, _auth, _refresh_auth


async def run(args: argparse.Namespace) -> dict:
    user_id = UUID(args.user_id)
    artifact_id = str(UUID(args.artifact_id))
    output = Path(args.output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    result: dict = {"tested_at": datetime.now(timezone.utc).isoformat(), "artifact_id": artifact_id,
                    "checks": {}, "passed": False, "scope": "API/Celery/export/download/decode; not browser or expert visual review"}
    checks = result["checks"]
    headers = {"Authorization": f"Bearer {await _auth(user_id)}"}
    path = f"/api/v1/study/artifacts/{artifact_id}"
    try:
        async with httpx.AsyncClient(base_url=args.base_url.rstrip("/"), timeout=120, trust_env=False) as client:
            response = await client.get(path, headers=headers)
            response.raise_for_status()
            artifact = response.json()
            kind = artifact["artifact_type"]
            if kind not in {"audio_script", "five_min_lesson"}:
                raise ValueError("Select an audio_script or five_min_lesson artifact")
            meta = artifact.get("meta") or {}
            requested_audio_range = None
            if kind == "audio_script":
                from app.services.study.study_artifact_export_service import StudyArtifactExportService

                requested_audio_range = StudyArtifactExportService._podcast_duration_range(str(meta.get("prompt") or ""))
                result["requested_duration_range_seconds"] = requested_audio_range
            result["artifact_type"] = kind
            if kind == "five_min_lesson":
                shots = [item for items in (meta.get("visual_shots") or {}).values() for item in items if isinstance(item, dict)]
                result["visual_count"] = len(shots)
                checks["complete_distinct_images"] = (
                    len(shots) == int(meta.get("visual_target") or 0)
                    and 15 <= len(shots) <= 20
                    and len({item.get("image_hash") for item in shots if item.get("image_hash")}) == len(shots)
                )
            response = await client.post(path + "/export", headers=headers)
            result["export_http_status"] = response.status_code
            response.raise_for_status()
            checks["export_accepted"] = response.status_code == 202
            state = response.json()
            deadline = time.monotonic() + args.timeout_seconds
            while not state.get("download_ready"):
                if state.get("status") == "failed":
                    raise RuntimeError("Export worker failed: " + str(state.get("error") or "unknown"))
                if time.monotonic() >= deadline:
                    raise TimeoutError("Export polling deadline exceeded; job may still be running")
                print(f"EXPORT {state.get('status')} {state.get('progress')}", flush=True)
                await asyncio.sleep(8)
                await _refresh_auth(headers, user_id)
                response = await client.get(path + "/export/status", headers=headers)
                response.raise_for_status()
                state = response.json()
            result["export_state"] = state
            response = await client.get(path + "/download", headers=headers)
            response.raise_for_status()
            checks["download_200"] = response.status_code == 200
            extension = "mp4" if kind == "five_min_lesson" else "mp3"
            media_path = output / f"{artifact_id}.{extension}"
            media_path.write_bytes(response.content)
            result.update(bytes=len(response.content), sha256=hashlib.sha256(response.content).hexdigest(),
                          content_type=response.headers.get("content-type"), media_path=str(media_path))
        probe = await asyncio.to_thread(subprocess.run, [
            "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(media_path),
        ], capture_output=True, text=True, check=True, timeout=30)
        media = json.loads(probe.stdout)
        result["ffprobe"] = media
        checks["audio_stream"] = any(item.get("codec_type") == "audio" for item in media["streams"])
        duration = float(media["format"]["duration"])
        checks["duration"] = 240 <= duration <= 360 if extension == "mp4" else duration > 0
        if requested_audio_range:
            # MP3 frame quantization can differ by a fraction of a second.
            lower, upper = requested_audio_range
            checks["requested_duration"] = lower - 0.1 <= duration <= upper + 0.1
        decoded = await asyncio.to_thread(subprocess.run, [
            "ffmpeg", "-hide_banner", "-v", "info", "-i", str(media_path),
            "-af", "volumedetect", "-f", "null", "-",
        ], capture_output=True, text=True, check=True, timeout=180)
        checks["decode"] = decoded.returncode == 0
        volume = re.search(r"mean_volume: (-?[\d.]+) dB", decoded.stderr)
        result["mean_volume_db"] = float(volume.group(1)) if volume else None
        checks["audible"] = bool(volume and -70 < float(volume.group(1)) < 0)
        if extension == "mp4":
            checks["video_stream"] = any(item.get("codec_type") == "video" and item.get("width") == 1280
                                          and item.get("height") == 720 for item in media["streams"])
            frames = []
            for index, fraction in enumerate((0.05, 0.4, 0.8)):
                frame = await asyncio.to_thread(subprocess.run, [
                    "ffmpeg", "-v", "error", "-ss", str(duration * fraction), "-i", str(media_path),
                    "-frames:v", "1", "-f", "image2pipe", "-vcodec", "mjpeg", "-",
                ], capture_output=True, check=True, timeout=30)
                frame_path = output / f"frame-{index}.jpg"
                frame_path.write_bytes(frame.stdout)
                with Image.open(BytesIO(frame.stdout)) as image:
                    variance = sum(ImageStat.Stat(image.convert("RGB")).var)
                frames.append({"path": str(frame_path), "variance": variance, "sha256": hashlib.sha256(frame.stdout).hexdigest()})
            result["frames"] = frames
            checks["nonblank_changing_frames"] = all(item["variance"] > 5 for item in frames) and len({item["sha256"] for item in frames}) == 3
        result["passed"] = all(checks.values())
    except Exception as exc:
        # Never write request headers, JWTs, refresh tokens or raw HTTP bodies.
        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)[:500] if isinstance(exc, (ValueError, RuntimeError, TimeoutError)) else "Media probe failed; inspect operator logs"
    finally:
        (output / "evidence.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"MEDIA passed={result['passed']} checks={checks} output={output}", flush=True)
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-id", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--base-url", default="http://backend:8000")
    parser.add_argument("--user-id", default=str(DEFAULT_USER_ID))
    parser.add_argument("--timeout-seconds", type=float, default=1800)
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
