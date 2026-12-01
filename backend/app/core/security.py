from __future__ import annotations

import html
import re
import secrets
from pathlib import Path

from fastapi import Header, HTTPException, status

from app.core.config import get_settings

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
ALLOWED_UPLOAD_EXTENSIONS = {".csv"}


def sanitize_text(value: str | None, max_length: int = 2000) -> str:
    """Strip control characters, collapse unsafe sequences, and trim length."""
    if not value:
        return ""
    cleaned = _CONTROL_CHARS_RE.sub("", value).strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return html.escape(cleaned, quote=False)


def sanitize_filename(filename: str) -> str:
    """Normalize an uploaded filename to a safe single-segment basename."""
    base = Path(filename or "upload.csv").name
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned or "upload.csv"


def validate_upload_metadata(filename: str, byte_size: int) -> str:
    """Validate upload extension and size limits before processing."""
    settings = get_settings()
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Only .csv telemetry files are accepted.",
        )
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if byte_size <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if byte_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Uploaded file exceeds {settings.max_upload_mb} MB safety limit.",
        )
    return safe_name


def verify_optional_api_token(
    x_labsense_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> None:
    """
    Enforce token authentication when a server token is configured or in strict production mode.
    In local development/demo mode with no token configured, trusted localhost access is allowed.
    """
    settings = get_settings()
    expected = settings.labsense_api_token.strip()
    if not expected:
        if settings.labsense_env == "production" and settings.require_auth_in_production:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Server authentication token is not configured for production deployment.",
            )
        return

    provided = x_labsense_token
    if not provided and authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()

    if not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing LabSense API token.",
        )
