"""Shared faster-whisper settings for uploaded files and remote media sources."""

from __future__ import annotations

import os
from typing import Any


def _env_int(name: str, default: int, minimum: int = 0) -> int:
    try:
        return max(minimum, int(os.getenv(name, str(default))))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def faster_whisper_options() -> dict[str, Any]:
    """Return one balanced ASR policy for every media-ingestion path.

    The lower VAD threshold and wider speech padding preserve quiet words and
    short utterances. In automatic mode, multilingual detection is repeated
    during decoding so mixed Vietnamese/English material is not forced into the
    language detected at the beginning of the recording.
    """

    language_hint = os.getenv("WHISPER_LANGUAGE", "auto").strip().lower()
    auto_language = language_hint in {"", "auto"}
    vad_filter = os.getenv("WHISPER_VAD_FILTER", "true").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    options: dict[str, Any] = {
        "language": None if auto_language else language_hint,
        "beam_size": _env_int("WHISPER_BEAM_SIZE", 1, minimum=1),
        "vad_filter": vad_filter,
        "no_speech_threshold": _env_float("WHISPER_NO_SPEECH_THRESHOLD", 0.8),
        "log_prob_threshold": _env_float("WHISPER_LOG_PROB_THRESHOLD", -1.2),
        "condition_on_previous_text": True,
    }
    if vad_filter:
        options["vad_parameters"] = {
            "threshold": _env_float("WHISPER_VAD_THRESHOLD", 0.35),
            "min_speech_duration_ms": _env_int(
                "WHISPER_VAD_MIN_SPEECH_MS", 100, minimum=0
            ),
            "min_silence_duration_ms": _env_int(
                "WHISPER_VAD_MIN_SILENCE_MS", 1000, minimum=0
            ),
            "speech_pad_ms": _env_int("WHISPER_VAD_SPEECH_PAD_MS", 400, minimum=0),
        }
    if auto_language:
        options["multilingual"] = True
        options["language_detection_segments"] = _env_int(
            "WHISPER_LANGUAGE_DETECTION_SEGMENTS", 3, minimum=1
        )
    return options


def transcription_metrics(info: Any, segment_count: int, text: str) -> dict[str, Any]:
    """Build lightweight diagnostics without persisting raw audio."""

    duration = round(float(getattr(info, "duration", 0.0) or 0.0), 3)
    speech_duration = round(
        float(getattr(info, "duration_after_vad", duration) or 0.0), 3
    )
    coverage = round(speech_duration / duration, 3) if duration > 0 else None
    return {
        "duration_seconds": duration,
        "speech_duration_seconds": speech_duration,
        "speech_coverage": coverage,
        "segment_count": segment_count,
        "transcript_characters": len(text),
    }
