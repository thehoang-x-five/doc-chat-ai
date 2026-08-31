"""URL source extraction for KnowledgeBase Add Source.

The service mirrors the practical Open Notebook approach:
- prefer content-core when it is installed;
- fall back to YouTube transcripts for video links;
- fall back to readable HTML/text extraction for web links;
- fail clearly for media sources without transcript/STT support.
"""
from __future__ import annotations

import html
import ipaddress
import logging
import os
import re
import asyncio
import shutil
import socket
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
from urllib.parse import parse_qs, urlparse

import httpx

logger = logging.getLogger(__name__)


class SourceExtractionError(Exception):
    """Raised when a remote source cannot be converted into indexable text."""


@dataclass
class SourceExtractionResult:
    title: str
    content: str
    engine: str
    content_type: Optional[str] = None
    warnings: List[str] = field(default_factory=list)


class SourceExtractionService:
    YOUTUBE_LANGUAGES = ["vi", "en", "en-US", "en-GB"]
    MIN_CONTENT_CHARS = 80
    MAX_MEDIA_BYTES = 50 * 1024 * 1024
    _whisper_model = None

    async def extract_url(
        self,
        url: str,
        source_type: str = "web",
        title: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> SourceExtractionResult:
        normalized_type = (source_type or "web").lower().strip()
        if normalized_type not in {"web", "youtube"}:
            normalized_type = "web"

        self._validate_public_http_url(url)
        if self._is_direct_media_url(url):
            raise SourceExtractionError(
                "Không hỗ trợ dán link trực tiếp tới file audio/video. "
                "Hãy tải audio/video lên bằng khu vực upload file."
            )

        errors: List[str] = []
        content_core_result = await self._try_content_core(url, title=title)
        if content_core_result:
            return content_core_result
        errors.append("content-core is not available or returned no usable text")

        if self._is_youtube_url(url):
            transcript = self._try_youtube_transcript(url, title=title)
            if transcript:
                return transcript
            errors.append("YouTube transcript is not available")

            youtube_media_transcript = await self._try_transcribe_remote_media(
                url,
                title=title,
                source_type="video",
                previous_errors=errors,
                user_id=user_id,
            )
            if youtube_media_transcript:
                return youtube_media_transcript

            raise SourceExtractionError(
                "Không thể trích xuất transcript từ YouTube này. "
                "Nếu video không có phụ đề, hãy tải file video lên để xử lý qua upload."
            )

        if normalized_type == "web":
            return await self._extract_web_basic(url, title=title, previous_errors=errors)

        raise SourceExtractionError(
            "Không thể trích xuất nội dung từ nguồn Video/Audio này. "
            "Vui lòng sử dụng liên kết YouTube có phụ đề hoặc tải lên tệp trực tiếp."
        )

    def build_markdown(
        self,
        result: SourceExtractionResult,
        url: str,
        source_type: str,
    ) -> str:
        labels = {
            "web": "Web source",
            "youtube": "YouTube source",
        }
        warning_lines = ""
        if result.warnings:
            warning_lines = "\n".join(f"- {warning}" for warning in result.warnings)
            warning_lines = f"\n\n## Extraction warnings\n{warning_lines}\n"

        return (
            f"# {result.title}\n\n"
            f"- Type: {labels.get(source_type, 'Web source')}\n"
            f"- URL: {url}\n"
            f"- Extraction engine: {result.engine}\n"
            f"- Content type: {result.content_type or 'unknown'}\n"
            f"{warning_lines}\n"
            "## Extracted content\n\n"
            f"{result.content.strip()}\n"
        )

    async def _try_content_core(
        self,
        url: str,
        title: Optional[str] = None,
    ) -> Optional[SourceExtractionResult]:
        try:
            from content_core import ContentCoreConfig, extract_content  # type: ignore
        except Exception:
            return None

        try:
            config = ContentCoreConfig(
                url_engine="auto",
                youtube_languages=self.YOUTUBE_LANGUAGES,
            )
            processed = await extract_content(url=url, config=config)
            content = self._clean_text(getattr(processed, "content", "") or "")
            extracted_title = self._clean_text(getattr(processed, "title", "") or "")

            if extracted_title.lower() == "error" and content.lower().startswith("failed to extract content"):
                logger.warning("content-core failed for URL source: %s", content[:300])
                return None

            if len(content) < self.MIN_CONTENT_CHARS:
                return None

            return SourceExtractionResult(
                title=title or extracted_title or self._fallback_title(url),
                content=content,
                engine="content-core",
                content_type=getattr(processed, "content_type", None),
            )
        except Exception as exc:
            logger.warning("content-core extraction failed for %s: %s", url, exc)
            return None

    async def _extract_web_basic(
        self,
        url: str,
        title: Optional[str],
        previous_errors: List[str],
    ) -> SourceExtractionResult:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; TheDocAI/1.0; "
                "+https://localhost/source-ingestion)"
            )
        }
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
        except Exception as exc:
            raise SourceExtractionError(f"Không thể tải dữ liệu từ trang web: {exc}") from exc

        content_type = (response.headers.get("content-type") or "").split(";")[0].lower()
        body = response.text or ""

        if content_type.startswith("text/") and "html" not in content_type:
            text = self._clean_text(body)
            if len(text) >= self.MIN_CONTENT_CHARS:
                return SourceExtractionResult(
                    title=title or self._fallback_title(url),
                    content=text,
                    engine="plain-text",
                    content_type=content_type,
                    warnings=previous_errors,
                )

        if "html" not in content_type and "<html" not in body[:500].lower():
            raise SourceExtractionError(
                f"Nguồn này trả về định dạng '{content_type or 'không xác định'}'. "
                "Vui lòng sử dụng nút 'Tải lên tệp' nếu đây là tài liệu PDF/Office hoặc tệp Media trực tiếp."
            )

        extracted_title, content = self._extract_html_text(body, title=title, url=url)
        if len(content) < self.MIN_CONTENT_CHARS:
            raise SourceExtractionError(
                "Không tìm thấy nội dung bài viết đủ để đánh chỉ mục từ URL này."
            )

        return SourceExtractionResult(
            title=extracted_title,
            content=content,
            engine="html-basic",
            content_type=content_type or "text/html",
            warnings=previous_errors,
        )

    def _extract_html_text(self, raw_html: str, title: Optional[str], url: str) -> tuple[str, str]:
        try:
            from bs4 import BeautifulSoup  # type: ignore
        except Exception:
            text = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw_html)
            text = re.sub(r"(?s)<[^>]+>", " ", text)
            return title or self._fallback_title(url), self._clean_text(html.unescape(text))

        soup = BeautifulSoup(raw_html, "html.parser")
        for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg"]):
            tag.decompose()

        extracted_title = title or ""
        if not extracted_title:
            if soup.title and soup.title.string:
                extracted_title = soup.title.string.strip()
            if not extracted_title:
                h1 = soup.find("h1")
                extracted_title = h1.get_text(" ", strip=True) if h1 else ""

        root = soup.find("article") or soup.find("main") or soup.body or soup
        parts: List[str] = []
        for element in root.find_all(["h1", "h2", "h3", "p", "li", "blockquote", "td", "th"], recursive=True):
            text = self._clean_text(element.get_text(" ", strip=True))
            if len(text) < 3:
                continue
            if parts and parts[-1] == text:
                continue
            if element.name in {"h1", "h2", "h3"}:
                level = {"h1": "#", "h2": "##", "h3": "###"}[element.name]
                parts.append(f"{level} {text}")
            else:
                parts.append(text)

        return extracted_title or self._fallback_title(url), "\n\n".join(parts)

    def _try_youtube_transcript(
        self,
        url: str,
        title: Optional[str],
    ) -> Optional[SourceExtractionResult]:
        video_id = self._youtube_video_id(url)
        if not video_id:
            return None

        try:
            from youtube_transcript_api import YouTubeTranscriptApi  # type: ignore
        except Exception:
            return None

        try:
            transcript = YouTubeTranscriptApi.get_transcript(
                video_id,
                languages=self.YOUTUBE_LANGUAGES,
            )
        except AttributeError:
            try:
                transcript = YouTubeTranscriptApi().fetch(
                    video_id,
                    languages=self.YOUTUBE_LANGUAGES,
                )
            except Exception as exc:
                logger.warning("YouTube transcript fetch failed for %s: %s", video_id, exc)
                return None
        except Exception as exc:
            logger.warning("YouTube transcript fetch failed for %s: %s", video_id, exc)
            return None

        lines: List[str] = []
        for item in transcript:
            text = item.get("text") if isinstance(item, dict) else getattr(item, "text", "")
            start = item.get("start") if isinstance(item, dict) else getattr(item, "start", None)
            text = self._clean_text(text or "")
            if text:
                prefix = f"[{self._format_time(start)}] " if isinstance(start, (int, float)) else ""
                lines.append(f"{prefix}{text}")

        content = "\n".join(lines)
        if len(content) < self.MIN_CONTENT_CHARS:
            return None

        return SourceExtractionResult(
            title=title or f"YouTube video {video_id}",
            content=content,
            engine="youtube-transcript",
            content_type="text/transcript",
        )

    async def _try_transcribe_remote_media(
        self,
        url: str,
        title: Optional[str],
        source_type: str,
        previous_errors: List[str],
        user_id: Optional[str] = None,
    ) -> Optional[SourceExtractionResult]:
        ytdlp_path = await asyncio.to_thread(
            self._download_audio_with_ytdlp,
            url,
            source_type,
            previous_errors,
        )
        if ytdlp_path:
            try:
                groq_result = await self._try_groq_transcribe_file(ytdlp_path, user_id=user_id)
                if groq_result:
                    transcript, language, confidence = groq_result
                    engine = "yt-dlp+groq-whisper"
                else:
                    transcript, language, confidence = await asyncio.to_thread(
                        self._transcribe_file,
                        ytdlp_path,
                    )
                    engine = "yt-dlp+faster-whisper"
                transcript = transcript.strip()
                if len(transcript) < self.MIN_CONTENT_CHARS:
                    previous_errors.append("Whisper returned no usable transcript from yt-dlp audio")
                    return None

                warnings = list(previous_errors)
                warnings.append(f"Whisper detected language={language}, confidence={confidence}")
                return SourceExtractionResult(
                    title=title or self._fallback_title(url),
                    content=transcript,
                    engine=engine,
                    content_type=f"{source_type}/audio-extracted",
                    warnings=warnings,
                )
            finally:
                try:
                    os.unlink(ytdlp_path)
                except OSError:
                    pass

        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; TheDocAI/1.0; +https://localhost/source-ingestion)"
        }
        tmp_path: Optional[str] = None
        try:
            async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
                async with client.stream("GET", url, headers=headers) as response:
                    response.raise_for_status()
                    content_type = (response.headers.get("content-type") or "").split(";")[0].lower()
                    if content_type and not (
                        content_type.startswith("audio/")
                        or content_type.startswith("video/")
                        or content_type == "application/octet-stream"
                    ):
                        previous_errors.append(f"remote media returned {content_type}")
                        return None

                    suffix = Path(urlparse(url).path).suffix or (".mp3" if source_type == "audio" else ".mp4")
                    total = 0
                    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                        tmp_path = tmp.name
                        async for chunk in response.aiter_bytes(chunk_size=1024 * 512):
                            if not chunk:
                                continue
                            total += len(chunk)
                            if total > self.MAX_MEDIA_BYTES:
                                raise SourceExtractionError(
                                    "Tệp truyền thông quá lớn để chuyển thành văn bản trực tiếp (Tối đa 50MB)."
                                )
                            tmp.write(chunk)

            groq_result = await self._try_groq_transcribe_file(tmp_path, user_id=user_id)
            if groq_result:
                transcript, language, confidence = groq_result
                engine = "groq-whisper"
            else:
                transcript, language, confidence = await asyncio.to_thread(
                    self._transcribe_file,
                    tmp_path,
                )
                engine = "faster-whisper"
            transcript = transcript.strip()
            if len(transcript) < self.MIN_CONTENT_CHARS:
                previous_errors.append("Whisper returned no usable transcript")
                return None

            warnings = list(previous_errors)
            warnings.append(f"Whisper detected language={language}, confidence={confidence}")
            return SourceExtractionResult(
                title=title or self._fallback_title(url),
                content=transcript,
                engine=engine,
                content_type=content_type or f"{source_type}/remote",
                warnings=warnings,
            )
        except SourceExtractionError:
            raise
        except Exception as exc:
            logger.warning("Remote media transcription failed for %s: %s", url, exc)
            previous_errors.append(f"remote media transcription failed: {exc}")
            return None
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    def _download_audio_with_ytdlp(
        self,
        url: str,
        source_type: str,
        previous_errors: List[str],
    ) -> Optional[str]:
        """Use yt-dlp to extract only the audio stream from video/audio URLs."""
        if not shutil.which("yt-dlp"):
            previous_errors.append("yt-dlp is not installed")
            return None

        tmp_dir = tempfile.mkdtemp(prefix="thedocai-ytdlp-")
        output_template = str(Path(tmp_dir) / "source.%(ext)s")
        command = [
            "yt-dlp",
            "--no-playlist",
            "--max-filesize",
            f"{self.MAX_MEDIA_BYTES}",
            "-f",
            "ba/bestaudio/best",
            "-o",
            output_template,
            url,
        ]
        try:
            result = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=180,
            )
            if result.returncode != 0:
                stderr = (result.stderr or result.stdout or "").strip()
                previous_errors.append(f"yt-dlp failed: {stderr[:300]}")
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return None

            candidates = sorted(Path(tmp_dir).glob("source.*"))
            if not candidates:
                previous_errors.append("yt-dlp produced no audio file")
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return None

            audio_path = candidates[0]
            if audio_path.stat().st_size > self.MAX_MEDIA_BYTES:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                raise SourceExtractionError(
                    "Tệp âm thanh quá lớn để chuyển thành văn bản trực tiếp (Tối đa 50MB audio)."
                )

            final_path = tempfile.NamedTemporaryFile(delete=False, suffix=audio_path.suffix).name
            shutil.move(str(audio_path), final_path)
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return final_path
        except SourceExtractionError:
            raise
        except Exception as exc:
            previous_errors.append(f"yt-dlp error: {exc}")
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return None

    def _get_whisper_model(self):
        if self.__class__._whisper_model is not None:
            return self.__class__._whisper_model
        try:
            from faster_whisper import WhisperModel  # type: ignore
        except ImportError as exc:
            raise SourceExtractionError(
                "Mô hình faster-whisper chưa được cài đặt, không thể chuyển đổi âm thanh/video."
            ) from exc

        model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
        device = os.getenv("WHISPER_DEVICE", "cpu")
        compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
        logger.info(
            "Loading Whisper model for source ingestion: size=%s, device=%s, compute_type=%s",
            model_size,
            device,
            compute_type,
        )
        start = time.time()
        self.__class__._whisper_model = WhisperModel(model_size, device=device, compute_type=compute_type)
        logger.info("Source ingestion Whisper model loaded in %.1fs", time.time() - start)
        return self.__class__._whisper_model

    async def _try_groq_transcribe_file(
        self,
        file_path: str,
        user_id: Optional[str] = None,
    ) -> Optional[tuple[str, str, float]]:
        """Use Groq Whisper when configured; fall back silently to local Whisper on errors."""
        if os.getenv("GROQ_STT_ENABLED", "true").lower() not in {"1", "true", "yes", "on"}:
            return None

        from app.services.auth.user_api_key_store import get_user_api_key

        raw_keys = get_user_api_key(str(user_id), "groq") if user_id else ""
        api_keys = [key.strip() for key in raw_keys.split(",") if key.strip()]
        if not api_keys:
            return None

        model = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo")
        base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
        endpoint = f"{base_url}/audio/transcriptions"
        filename = Path(file_path).name

        for key_index, api_key in enumerate(api_keys, start=1):
            try:
                with open(file_path, "rb") as file_handle:
                    files = {"file": (filename, file_handle, "application/octet-stream")}
                    data = {
                        "model": model,
                        "response_format": "verbose_json",
                        "timestamp_granularities[]": "segment",
                    }
                    async with httpx.AsyncClient(timeout=120.0) as client:
                        response = await client.post(
                            endpoint,
                            headers={"Authorization": f"Bearer {api_key}"},
                            data=data,
                            files=files,
                        )
                if response.status_code >= 400:
                    logger.warning(
                        "Groq STT failed with key %s/%s: %s",
                        key_index,
                        len(api_keys),
                        response.text[:300],
                    )
                    continue
                payload = response.json()
                text = self._format_groq_transcript(payload)
                if len(text) < self.MIN_CONTENT_CHARS:
                    continue
                return text, payload.get("language") or "unknown", 1.0
            except Exception as exc:
                logger.warning("Groq STT attempt failed with key %s/%s: %s", key_index, len(api_keys), exc)
                continue
        return None

    def _format_groq_transcript(self, payload: dict) -> str:
        segments = payload.get("segments") or []
        lines: List[str] = []
        for segment in segments:
            if not isinstance(segment, dict):
                continue
            text = self._clean_text(str(segment.get("text") or ""))
            if text and not self._is_probably_asr_hallucination(text):
                lines.append(f"[{self._format_time(segment.get('start'))}] {text}")
        if lines:
            return self._clean_asr_transcript("\n\n".join(lines))
        return self._clean_asr_transcript(self._clean_text(str(payload.get("text") or "")))

    def _transcribe_file(self, file_path: str) -> tuple[str, str, float]:
        model = self._get_whisper_model()
        beam_size = int(os.getenv("WHISPER_BEAM_SIZE", "1"))
        vad_filter = os.getenv("WHISPER_VAD_FILTER", "true").lower() == "true"
        segments, info = model.transcribe(
            file_path,
            language=None,
            beam_size=beam_size,
            vad_filter=vad_filter,
            vad_parameters=dict(
                min_silence_duration_ms=500,
                speech_pad_ms=200,
            ),
        )
        lines: List[str] = []
        for segment in segments:
            segment_text = self._clean_text(segment.text or "")
            if not segment_text:
                continue
            no_speech_prob = float(getattr(segment, "no_speech_prob", 0.0) or 0.0)
            avg_logprob = float(getattr(segment, "avg_logprob", 0.0) or 0.0)
            if no_speech_prob >= 0.85 and avg_logprob <= -0.5:
                logger.warning(
                    "Dropping low-confidence source ASR segment: no_speech=%s avg_logprob=%s text=%s",
                    round(no_speech_prob, 3),
                    round(avg_logprob, 3),
                    segment_text[:120],
                )
                continue
            if self._is_probably_asr_hallucination(segment_text):
                logger.warning("Dropping likely source ASR hallucination segment: %s", segment_text[:160])
                continue
            lines.append(f"**[{self._format_time(segment.start)}]** {segment_text}")
        text = self._clean_asr_transcript("\n\n".join(lines))
        return text, info.language or "unknown", round(info.language_probability or 0.0, 3)

    def _normalize_asr_text(self, value: str) -> str:
        import unicodedata

        text = re.sub(r"\[[0-9:]+\]|\*\*", " ", value or "")
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        text = re.sub(r"[^a-zA-Z0-9]+", " ", text.lower())
        return re.sub(r"\s+", " ", text).strip()

    def _is_probably_asr_hallucination(self, value: str) -> bool:
        normalized = self._normalize_asr_text(value)
        if not normalized:
            return True

        words = normalized.split()
        known_fillers = (
            "hay subscribe",
            "dang ky kenh",
            "khong bo lo nhung video hap dan",
            "ghien mi go",
            "thanks for watching",
            "thank you for watching",
            "like and subscribe",
            "please subscribe",
        )
        if len(words) <= 32 and "subscribe" in normalized and (
            "video" in normalized or "channel" in normalized or "kenh" in normalized
        ):
            return True
        if len(words) <= 24 and any(phrase in normalized for phrase in known_fillers):
            return True
        return False

    def _clean_asr_transcript(self, value: str) -> str:
        lines = [line.strip() for line in (value or "").splitlines() if line.strip()]
        cleaned: List[str] = []
        for line in lines:
            if self._is_probably_asr_hallucination(line):
                logger.warning("Dropping likely source ASR hallucination segment: %s", line[:160])
                continue
            cleaned.append(line)
        text = "\n\n".join(cleaned).strip()
        if text and self._is_probably_asr_hallucination(text):
            logger.warning("Dropping likely source ASR hallucination transcript: %s", text[:200])
            return ""
        return text

    def _format_time(self, seconds: Optional[float]) -> str:
        total = max(0, int(seconds or 0))
        minutes, sec = divmod(total, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours:02d}:{minutes:02d}:{sec:02d}"
        return f"{minutes:02d}:{sec:02d}"

    def _validate_public_http_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise SourceExtractionError("Địa chỉ liên kết (URL) phải là HTTP hoặc HTTPS hợp lệ.")

        host = parsed.hostname.lower()
        if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
            raise SourceExtractionError("Không cho phép thêm nguồn từ địa chỉ mạng nội bộ (Localhost).")

        try:
            infos = socket.getaddrinfo(host, None)
        except socket.gaierror as exc:
            raise SourceExtractionError(f"Không thể phân giải tên miền: {host}") from exc

        for info in infos:
            ip_text = info[4][0]
            try:
                ip_addr = ipaddress.ip_address(ip_text)
            except ValueError:
                continue
            if (
                ip_addr.is_private
                or ip_addr.is_loopback
                or ip_addr.is_link_local
                or ip_addr.is_multicast
                or ip_addr.is_reserved
            ):
                raise SourceExtractionError("Không cho phép thêm nguồn trỏ tới dải IP mạng nội bộ (Private IP).")

    def _is_youtube_url(self, url: str) -> bool:
        host = (urlparse(url).hostname or "").lower()
        return host.endswith("youtube.com") or host.endswith("youtu.be")

    def _is_direct_media_url(self, url: str) -> bool:
        media_exts = {
            ".mp3", ".wav", ".ogg", ".oga", ".flac", ".m4a", ".aac", ".opus",
            ".mp4", ".webm", ".mov", ".mkv", ".avi", ".mpeg", ".mpg", ".3gp", ".3g2",
        }
        return Path(urlparse(url).path).suffix.lower() in media_exts

    def _youtube_video_id(self, url: str) -> Optional[str]:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if host.endswith("youtu.be"):
            return parsed.path.strip("/") or None
        if not host.endswith("youtube.com"):
            return None
        query_id = parse_qs(parsed.query).get("v", [None])[0]
        if query_id:
            return query_id
        match = re.search(r"/(?:shorts|live|embed)/([^/?#]+)", parsed.path)
        return match.group(1) if match else None

    def _fallback_title(self, url: str) -> str:
        parsed = urlparse(url)
        path = parsed.path.strip("/").split("/")[-1]
        return path or parsed.netloc or "Imported source"

    def _clean_text(self, value: str) -> str:
        value = html.unescape(value or "")
        value = value.replace("\xa0", " ")
        value = re.sub(r"[ \t]+", " ", value)
        value = re.sub(r"\n{3,}", "\n\n", value)
        return value.strip()
