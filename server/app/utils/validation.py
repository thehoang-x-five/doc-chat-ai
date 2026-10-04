"""
File validation utilities.
"""
import mimetypes
import zipfile
from pathlib import Path
from typing import BinaryIO, Set, Tuple, Optional

from app.core.config import settings


# Allowed file extensions
ALLOWED_EXTENSIONS: Set[str] = {
    # Documents
    "pdf", "docx", "pptx", "xlsx",
    # Images
    "jpg", "jpeg", "png", "bmp", "tif", "tiff", "webp", "gif",
    # Text / Markup
    "txt", "md", "csv", "json", "rtf", "odt", "html", "xhtml",
    # Audio. Uploaded video is intentionally unsupported; YouTube remains a
    # transcript-only URL source and generated lesson videos remain outputs.
    "mp3", "wav", "ogg", "oga", "flac", "m4a", "aac", "opus",
}

# Blocked extensions (executables, scripts)
BLOCKED_EXTENSIONS: Set[str] = {
    "exe", "bat", "cmd", "sh", "ps1", "vbs", "js",
    "msi", "dll", "so", "dylib",
    "php", "py", "rb", "pl",
}

# MIME type mapping
MIME_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "tif": "image/tiff",
    "tiff": "image/tiff",
    "bmp": "image/bmp",
    "gif": "image/gif",
    "txt": "text/plain",
    "md": "text/markdown",
    "csv": "text/csv",
    "json": "application/json",
    "rtf": "application/rtf",
    "odt": "application/vnd.oasis.opendocument.text",
    "html": "text/html",
    "xhtml": "application/xhtml+xml",
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "ogg": "audio/ogg",
    "oga": "audio/ogg",
    "flac": "audio/flac",
    "m4a": "audio/mp4",
    "aac": "audio/aac",
    "opus": "audio/opus",
    "mp4": "video/mp4",
    "webm": "video/webm",
    "mov": "video/quicktime",
    "mkv": "video/x-matroska",
    "avi": "video/x-msvideo",
    "mpeg": "video/mpeg",
    "mpg": "video/mpeg",
    "3gp": "video/3gpp",
    "3g2": "video/3gpp2",
}

# Default max file size follows runtime settings
DEFAULT_MAX_SIZE = settings.MAX_FILE_SIZE


class FileValidationError(Exception):
    """File validation error."""
    pass


def get_file_extension(filename: str) -> str:
    """Extract file extension from filename."""
    return Path(filename).suffix.lower().lstrip(".")


def validate_file_type(filename: str) -> Tuple[bool, str]:
    """
    Validate file type against allowed extensions.
    
    Args:
        filename: Original filename
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    ext = get_file_extension(filename)
    
    if not ext:
        return False, "File has no extension"
    
    if ext in BLOCKED_EXTENSIONS:
        return False, f"File type '{ext}' is not allowed (executable)"
    
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"File type '{ext}' is not supported"
    
    return True, ""


def validate_file_size(size: int, max_size: int = None) -> Tuple[bool, str]:
    """
    Validate file size.
    
    Args:
        size: File size in bytes
        max_size: Maximum allowed size (default from settings)
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    max_size = max_size or settings.MAX_FILE_SIZE
    
    if size <= 0:
        return False, "File is empty"
    
    if size > max_size:
        max_mb = max_size / (1024 * 1024)
        return False, f"File exceeds maximum size of {max_mb:.0f}MB"
    
    return True, ""


def _sniff_mime_type(content: bytes) -> Optional[str]:
    """Return a conservative MIME guess from the file signature."""
    data = content or b""
    stripped = data.lstrip()
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith(b"BM"):
        return "image/bmp"
    if data.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        return "audio/wav"
    if data.startswith(b"fLaC"):
        return "audio/flac"
    if data.startswith(b"OggS"):
        return "audio/ogg"
    if data.startswith(b"ID3") or (len(data) >= 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return "audio/mpeg"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "audio/mp4"
    if data.startswith(b"PK\x03\x04"):
        return "application/zip"
    if stripped.startswith(b"{\\rtf"):
        return "application/rtf"
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            data.decode("utf-16")
            return "text/plain"
        except UnicodeDecodeError:
            return None
    if stripped[:1] in {b"{", b"["}:
        return "application/json"
    if b"\x00" not in data:
        try:
            data.decode("utf-8")
            return "text/plain"
        except UnicodeDecodeError:
            pass
    return None


def detect_mime_type(filename: str, content: bytes = None) -> str:
    """
    Detect MIME type from filename and optionally content.
    
    Args:
        filename: Original filename
        content: File content (optional, for magic number detection)
        
    Returns:
        MIME type string
    """
    ext = get_file_extension(filename)

    if content:
        sniffed = _sniff_mime_type(content)
        if sniffed:
            if sniffed == "application/zip" and ext in MIME_TYPES:
                return MIME_TYPES[ext]
            return sniffed
    
    # Try our mapping first
    if ext in MIME_TYPES:
        return MIME_TYPES[ext]
    
    # Fall back to mimetypes module
    mime_type, _ = mimetypes.guess_type(filename)
    if mime_type:
        return mime_type
    
    # Default
    return "application/octet-stream"


def get_document_type(filename: str) -> str:
    """
    Get document type category from filename.
    
    Args:
        filename: Original filename
        
    Returns:
        Document type (pdf, docx, image, txt, etc.)
    """
    ext = get_file_extension(filename)
    
    if ext == "pdf":
        return "pdf"
    elif ext == "docx":
        return "docx"
    elif ext == "xlsx":
        return "xlsx"
    elif ext == "pptx":
        return "pptx"
    elif ext in ["jpg", "jpeg", "png", "webp", "tif", "tiff", "bmp", "gif"]:
        return "image"
    elif ext in ["txt", "md", "json", "rtf", "odt"]:
        return "txt"
    elif ext == "csv":
        return "csv"
    elif ext in ["html", "xhtml"]:
        return "html"
    elif ext in ["mp3", "wav", "ogg", "oga", "flac", "m4a", "aac", "opus"]:
        return "audio"
    elif ext in ["mp4", "webm", "mov", "mkv", "avi", "mpeg", "mpg", "3gp", "3g2"]:
        return "video"
    else:
        return "unknown"


def validate_file(
    filename: str,
    size: int,
    max_size: int = None,
    mime_type: Optional[str] = None,
    content: Optional[bytes] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Validate file type and size.
    
    Args:
        filename: Original filename
        size: File size in bytes
        max_size: Maximum allowed size
        mime_type: Client-declared MIME type when available
        
    Returns:
        Tuple of (is_valid, error_message or None)
    """
    # Validate type
    type_valid, type_error = validate_file_type(filename)
    if not type_valid:
        return False, type_error

    # Keep legacy video MIME mappings for old-file viewing while rejecting all
    # new upload paths, including video renamed to an audio extension.
    if (mime_type or "").strip().lower().startswith("video/"):
        return False, "Video uploads are not supported"
    
    # Validate size
    size_valid, size_error = validate_file_size(size, max_size)
    if not size_valid:
        return False, size_error

    if content:
        ext = get_file_extension(filename)
        sniffed = _sniff_mime_type(content)
        if sniffed is None:
            return False, "File content does not match a supported format"
        expected = MIME_TYPES.get(ext)
        compatible = {
            "docx": {"application/zip"},
            "xlsx": {"application/zip"},
            "pptx": {"application/zip"},
            "odt": {"application/zip"},
            "txt": {"text/plain"},
            "md": {"text/plain"},
            "csv": {"text/plain"},
            "html": {"text/plain"},
            "xhtml": {"text/plain"},
            "json": {"application/json", "text/plain"},
            "m4a": {"audio/mp4"},
            "aac": {"audio/mpeg"},
            "opus": {"audio/ogg"},
            "oga": {"audio/ogg"},
        }.get(ext, {expected} if expected else set())
        if sniffed not in compatible:
            return False, f"File content is {sniffed}, not a valid .{ext} file"
    
    return True, None


def validate_file_content(
    filename: str,
    file_obj: BinaryIO,
    *,
    size: int,
    max_archive_entries: int = 10_000,
    max_uncompressed_bytes: int = 500 * 1024 * 1024,
    max_compression_ratio: int = 1_000,
) -> Tuple[bool, Optional[str]]:
    """Validate signatures and archive structure without retaining file bytes."""
    original_position = file_obj.tell()
    try:
        file_obj.seek(0)
        prefix = file_obj.read(64 * 1024)
        valid, error = validate_file(filename, size, content=prefix)
        if not valid:
            return valid, error

        ext = get_file_extension(filename)
        if ext not in {"docx", "xlsx", "pptx", "odt"}:
            return True, None

        file_obj.seek(0)
        try:
            with zipfile.ZipFile(file_obj) as archive:
                entries = archive.infolist()
                if len(entries) > max_archive_entries:
                    return False, "Archive contains too many entries"

                names = {entry.filename.replace("\\", "/") for entry in entries}
                total_uncompressed = 0
                for entry in entries:
                    normalized = entry.filename.replace("\\", "/")
                    path = Path(normalized)
                    if path.is_absolute() or ".." in path.parts:
                        return False, "Archive contains an unsafe path"
                    if entry.flag_bits & 0x1:
                        return False, "Encrypted archives are not supported"
                    lower_name = normalized.lower()
                    if lower_name.endswith("vbaproject.bin"):
                        return False, "Macro-enabled Office files are not supported"
                    if Path(lower_name).suffix.lstrip(".") in BLOCKED_EXTENSIONS:
                        return False, "Archive contains an executable file"
                    total_uncompressed += entry.file_size
                    if total_uncompressed > max_uncompressed_bytes:
                        return False, "Archive expands beyond the safe size limit"
                    if (
                        entry.file_size > 1024 * 1024
                        and entry.compress_size > 0
                        and entry.file_size / entry.compress_size > max_compression_ratio
                    ):
                        return False, "Archive compression ratio exceeds the safe limit"

                required = {
                    "docx": lambda: "[Content_Types].xml" in names and any(n.startswith("word/") for n in names),
                    "xlsx": lambda: "[Content_Types].xml" in names and any(n.startswith("xl/") for n in names),
                    "pptx": lambda: "[Content_Types].xml" in names and any(n.startswith("ppt/") for n in names),
                    "odt": lambda: "mimetype" in names and "content.xml" in names,
                }
                if not required[ext]():
                    return False, f"Archive is not a valid .{ext} document"
                if ext == "odt":
                    mimetype_entry = archive.getinfo("mimetype")
                    if (
                        mimetype_entry.file_size > 128
                        or archive.read(mimetype_entry)
                        != b"application/vnd.oasis.opendocument.text"
                    ):
                        return False, "Archive is not a valid .odt document"
        except (zipfile.BadZipFile, OSError, RuntimeError):
            return False, f"File is not a valid .{ext} archive"
        return True, None
    finally:
        file_obj.seek(original_position)


# =============================================================================
# TEXT VALIDATION - SQL INJECTION, PROMPT INJECTION, PII DETECTION
# =============================================================================

import re  # noqa: E402
import logging  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from typing import List, Tuple  # noqa: E402
from datetime import datetime  # noqa: E402

logger = logging.getLogger(__name__)


# SQL Injection patterns
SQL_INJECTION_PATTERNS = [
    r"\b(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b",
    r"--",  # SQL comment
    r"/\*.*?\*/",  # Multi-line comment
    r";\s*(DROP|DELETE|UPDATE|INSERT)",  # Dangerous commands after semicolon
    r"'\s*(OR|AND)\s*'?\d*'?\s*=\s*'?\d*",  # OR 1=1, AND 1=1
    r"(xp_|sp_)\w+",  # SQL Server stored procedures
]

# Prompt Injection patterns
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(previous|all|above)\s+(instructions?|prompts?|rules?)",
    r"you\s+are\s+now",
    r"system\s*:",
    r"<\|im_start\|>",  # ChatML format
    r"<\|im_end\|>",
    r"\[INST\]",  # Llama format
    r"\[/INST\]",
    r"jailbreak",
    r"DAN\s+mode",  # Do Anything Now
    r"developer\s+mode",
]

# PII patterns
PII_PATTERNS = {
    "email": r"\b[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Z|a-z]{2,}\b",
    "phone": r"\b(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
    "credit_card": r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
}


@dataclass
class SecurityViolation:
    """Security violation detected in text."""
    type: str  # "sql_injection", "prompt_injection"
    pattern: str
    matched_text: str
    severity: str  # "high", "medium", "low"
    position: Tuple[int, int]


@dataclass
class PIIMatch:
    """PII detected in text."""
    type: str  # "email", "phone", "credit_card", "ssn"
    original: str
    masked: str
    position: Tuple[int, int]


@dataclass
class ValidationResult:
    """Result of text validation."""
    is_valid: bool
    sanitized_text: str
    violations: List[SecurityViolation]
    pii_detected: List[PIIMatch]
    error_message: Optional[str] = None


def detect_sql_injection(text: str) -> List[SecurityViolation]:
    """
    Detect SQL injection patterns in text.
    
    Args:
        text: Input text to check
        
    Returns:
        List of SecurityViolation objects
    """
    violations = []
    
    for pattern in SQL_INJECTION_PATTERNS:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            violations.append(SecurityViolation(
                type="sql_injection",
                pattern=pattern,
                matched_text=match.group(),
                severity="high",
                position=(match.start(), match.end())
            ))
    
    return violations


def detect_prompt_injection(text: str) -> List[SecurityViolation]:
    """
    Detect prompt injection patterns in text.
    
    Args:
        text: Input text to check
        
    Returns:
        List of SecurityViolation objects
    """
    violations = []
    
    for pattern in PROMPT_INJECTION_PATTERNS:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            violations.append(SecurityViolation(
                type="prompt_injection",
                pattern=pattern,
                matched_text=match.group(),
                severity="high",
                position=(match.start(), match.end())
            ))
    
    return violations


def detect_and_mask_pii(text: str) -> Tuple[str, List[PIIMatch]]:
    """
    Detect and mask PII in text.
    
    Args:
        text: Input text to check
        
    Returns:
        Tuple of (sanitized_text, list of PIIMatch objects)
    """
    pii_matches = []
    sanitized = text
    offset = 0  # Track position changes due to masking
    
    for pii_type, pattern in PII_PATTERNS.items():
        matches = list(re.finditer(pattern, text))
        for match in matches:
            original = match.group()
            
            # Create mask based on type
            if pii_type == "email":
                parts = original.split("@")
                masked = f"{parts[0][0]}***@{parts[1]}" if len(parts) == 2 else "***@***.***"
            elif pii_type == "phone":
                masked = "***-***-" + original[-4:] if len(original) >= 4 else "***-***-****"
            elif pii_type == "credit_card":
                masked = "****-****-****-" + original.replace("-", "").replace(" ", "")[-4:]
            elif pii_type == "ssn":
                masked = "***-**-" + original[-4:]
            else:
                masked = "***"
            
            # Record match
            pii_matches.append(PIIMatch(
                type=pii_type,
                original=original,
                masked=masked,
                position=(match.start() + offset, match.end() + offset)
            ))
            
            # Replace in sanitized text
            start = match.start() + offset
            end = match.end() + offset
            sanitized = sanitized[:start] + masked + sanitized[end:]
            offset += len(masked) - len(original)
    
    return sanitized, pii_matches


def validate_text_input(text: str, check_pii: bool = True) -> ValidationResult:
    """
    Validate text input for security threats and PII.
    
    Args:
        text: Input text to validate
        check_pii: Whether to check and mask PII
        
    Returns:
        ValidationResult object
    """
    violations = []
    pii_detected = []
    sanitized_text = text
    
    # Check SQL injection
    sql_violations = detect_sql_injection(text)
    violations.extend(sql_violations)
    
    # Check prompt injection
    prompt_violations = detect_prompt_injection(text)
    violations.extend(prompt_violations)
    
    # Check and mask PII
    if check_pii:
        sanitized_text, pii_detected = detect_and_mask_pii(text)
    
    # Determine if valid
    is_valid = len(violations) == 0
    error_message = None
    
    if not is_valid:
        violation_types = set(v.type for v in violations)
        error_message = f"Security violations detected: {', '.join(violation_types)}"
        
        # Log security violation
        logger.warning(
            "Security violation detected",
            extra={
                "violation_types": list(violation_types),
                "violation_count": len(violations),
                "pii_count": len(pii_detected),
                "timestamp": datetime.now().isoformat(),
                "sanitized_input": sanitized_text[:100],  # First 100 chars only
            }
        )
    
    return ValidationResult(
        is_valid=is_valid,
        sanitized_text=sanitized_text,
        violations=violations,
        pii_detected=pii_detected,
        error_message=error_message
    )
