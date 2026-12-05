from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

from app.core.errors import OVEError

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_SENSITIVE_KEYS = frozenset(
    {"token", "cloud_auth_token", "authorization", "password", "secret", "api_key"}
)


def safe_resolve_within(base_dir: Path, target_path: Path | str) -> Path:
    """Resolve target_path and verify it stays inside base_dir."""
    base_resolved = base_dir.resolve()
    candidate = Path(target_path)
    if not candidate.is_absolute():
        candidate = base_resolved / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(base_resolved)
    except ValueError as exc:
        raise OVEError(
            code="FORBIDDEN_PATH",
            message="Access outside the configured workspace storage directory is not allowed.",
            status_code=403,
        ) from exc
    return resolved


def sanitize_filename(filename: str | None, fallback: str = "upload.wav") -> str:
    """Strip directory components, null bytes, and unsafe characters from a filename."""
    if not filename:
        return fallback
    cleaned = filename.replace("\x00", "").replace("\\", "/").split("/")[-1].strip()
    if not cleaned or cleaned in {".", ".."}:
        return fallback
    cleaned = _SAFE_FILENAME_RE.sub("_", cleaned)
    return cleaned[:180] or fallback


def validate_upload_bytes(raw: bytes, max_bytes: int, filename: str) -> None:
    """Enforce non-empty upload and configured maximum upload size."""
    if not raw:
        raise OVEError(
            code="EMPTY_UPLOAD",
            message="Uploaded audio file is empty.",
            status_code=422,
            details={"filename": filename},
        )
    if len(raw) > max_bytes:
        max_mb = round(max_bytes / (1024 * 1024), 1)
        raise OVEError(
            code="PAYLOAD_TOO_LARGE",
            message=f"Uploaded file exceeds maximum allowed size of {max_mb} MB.",
            status_code=413,
            details={"filename": filename, "size_bytes": len(raw), "max_bytes": max_bytes},
        )


def validate_cloud_endpoint_url(url: str) -> str:
    """Validate an optional cloud inference endpoint URL."""
    cleaned = url.strip().rstrip("/")
    if not cleaned:
        return ""
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise OVEError(
            code="INVALID_CLOUD_ENDPOINT",
            message="Cloud endpoint must be a valid http(s) URL.",
            status_code=422,
        )
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "http" and host not in {"127.0.0.1", "localhost", "::1"}:
        raise OVEError(
            code="INSECURE_CLOUD_ENDPOINT",
            message="Remote cloud endpoints must use HTTPS (HTTP is only allowed for localhost).",
            status_code=422,
        )
    return cleaned


def redact_sensitive_dict(data: dict[str, object]) -> dict[str, object]:
    """Return a copy of data with sensitive credential keys masked."""
    redacted: dict[str, object] = {}
    for key, value in data.items():
        if key.lower() in _SENSITIVE_KEYS:
            redacted[key] = "***REDACTED***"
        elif isinstance(value, dict):
            redacted[key] = redact_sensitive_dict(value)
        else:
            redacted[key] = value
    return redacted
