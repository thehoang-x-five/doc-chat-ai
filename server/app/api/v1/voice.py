"""
Voice API — Speech-to-Text transcription using faster-whisper
Receives audio from frontend MediaRecorder and returns transcribed text.
"""
import logging
import tempfile
import os
import time
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from pydantic import BaseModel

from app.api.deps import get_current_user
from app.db.models import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["voice"])

# ── Singleton model holder ──────────────────────────────────────────────────
_whisper_model = None
_model_lock = None


def _get_model():
    """Lazy-load the faster-whisper model (singleton)."""
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="faster-whisper is not installed. Add it to requirements-extra.txt and rebuild.",
        )

    model_size = os.getenv("WHISPER_MODEL_SIZE", "small")
    device = os.getenv("WHISPER_DEVICE", "cpu")
    compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

    logger.info(f"Loading Whisper model: size={model_size}, device={device}, compute_type={compute_type}")
    start = time.time()
    _whisper_model = WhisperModel(model_size, device=device, compute_type=compute_type)
    logger.info(f"Whisper model loaded in {time.time() - start:.1f}s")
    return _whisper_model


# ── Response schema ─────────────────────────────────────────────────────────
class TranscriptionResponse(BaseModel):
    text: str
    language: str
    confidence: float
    duration_ms: int


# ── Endpoints ───────────────────────────────────────────────────────────────
@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file (webm/wav/mp3/ogg)"),
    language: Optional[str] = Form(None, description="Language hint, e.g. 'vi' or 'en'. Auto-detect if omitted."),
    _current_user: User = Depends(get_current_user),
):
    """
    Transcribe uploaded audio to text using faster-whisper.

    Accepts audio captured by the browser's MediaRecorder (typically WebM/Opus).
    Returns transcribed text, detected language, and confidence score.
    """
    # Validate file
    if not audio.filename:
        raise HTTPException(status_code=400, detail="No audio file provided")

    allowed_types = {
        "audio/webm", "audio/wav", "audio/wave", "audio/x-wav",
        "audio/mpeg", "audio/mp3", "audio/ogg", "audio/flac",
        "audio/mp4", "audio/x-m4a", "video/webm",
    }
    content_type = audio.content_type or ""
    if content_type and content_type not in allowed_types:
        logger.warning(f"Unexpected content type: {content_type}, proceeding anyway")

    # Save to temp file (faster-whisper needs a file path)
    suffix = Path(audio.filename).suffix or ".webm"
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await audio.read()
            if len(content) < 100:
                raise HTTPException(status_code=400, detail="Audio file is too small")
            if len(content) > 25 * 1024 * 1024:  # 25MB limit
                raise HTTPException(status_code=413, detail="Audio file too large (max 25MB)")

            tmp.write(content)
            tmp_path = tmp.name

        logger.info(f"Transcribing audio: {len(content)} bytes, type={content_type}, lang_hint={language}")

        # Transcribe
        model = _get_model()
        start = time.time()

        beam_size = int(os.getenv("WHISPER_BEAM_SIZE", "2"))
        vad_filter = os.getenv("WHISPER_VAD_FILTER", "true").lower() == "true"
        
        segments, info = model.transcribe(
            tmp_path,
            language=language if language else None,
            beam_size=beam_size,
            vad_filter=vad_filter,
            vad_parameters=dict(
                min_silence_duration_ms=500,
                speech_pad_ms=200,
            ),
        )

        # Collect all segments
        full_text_parts = []
        for segment in segments:
            full_text_parts.append(segment.text.strip())

        full_text = " ".join(full_text_parts).strip()
        duration_ms = int((time.time() - start) * 1000)

        detected_lang = info.language or "unknown"
        confidence = round(info.language_probability or 0.0, 3)

        logger.info(
            f"Transcription complete: lang={detected_lang}, confidence={confidence}, "
            f"text_len={len(full_text)}, duration={duration_ms}ms"
        )

        return TranscriptionResponse(
            text=full_text,
            language=detected_lang,
            confidence=confidence,
            duration_ms=duration_ms,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Transcription failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")
    finally:
        # Cleanup temp file
        try:
            if 'tmp_path' in locals():
                os.unlink(tmp_path)
        except OSError:
            pass


@router.get("/status")
async def voice_status(_current_user: User = Depends(get_current_user)):
    """Check if voice transcription service is available."""
    try:
        from faster_whisper import WhisperModel  # noqa: F401
        model_loaded = _whisper_model is not None
        return {
            "available": True,
            "model_loaded": model_loaded,
            "model_size": os.getenv("WHISPER_MODEL_SIZE", "base"),
            "device": os.getenv("WHISPER_DEVICE", "cpu"),
        }
    except ImportError:
        return {
            "available": False,
            "model_loaded": False,
            "error": "faster-whisper not installed",
        }
