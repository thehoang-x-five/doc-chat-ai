"""Shared deterministic redaction before public Chat/Agent output is persisted."""
import re


PHONE_PATTERN = r"(?<![\d.])(?:\+?84|0)(?:[\s.\-]?\d){8,10}\b"
EMAIL_PATTERN = r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"
SECRET_PATTERNS = (
    r"sk-[A-Za-z0-9_\-]{20,}", r"gsk_[A-Za-z0-9_\-]{20,}", r"AIza[0-9A-Za-z_\-]{20,}",
    r"ghp_[A-Za-z0-9]{20,}", r"(?i)(api[_-]?key|secret|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{16,}",
)


def collect_output_safety_warnings(content):
    if not content:
        return []
    warnings = []
    for present, kind, severity, message in [
        (any(re.search(pattern, content) for pattern in SECRET_PATTERNS), "secret_leak", "error", "Potential secret/API key detected in response"),
        (re.search(EMAIL_PATTERN, content), "pii_leak", "warning", "Possible email address detected in response"),
        (re.search(PHONE_PATTERN, content), "pii_leak", "warning", "Possible phone number detected in response"),
    ]:
        if present:
            warnings.append({"type": kind, "severity": severity, "message": message, "source": "output_safety"})
    return warnings


def sanitize_output_content(content):
    value = content or ""
    warnings = collect_output_safety_warnings(value)
    if not warnings:
        return value, []
    for pattern in SECRET_PATTERNS:
        value = re.sub(pattern, "[REDACTED_SECRET]", value)
    value = re.sub(EMAIL_PATTERN, "[REDACTED_EMAIL]", value)
    value = re.sub(PHONE_PATTERN, "[REDACTED_PHONE]", value)
    return value, warnings
