"""Shared validation errors and strict scalar normalizers."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

from arabic_short_drama.core.project_domain import SUPPORTED_RESOLUTIONS

ASSET_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class StoryVideoError(RuntimeError):
    """Raised when an Arabic short-drama authority or artifact is invalid."""


def require_utf8_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise StoryVideoError(f"{field} must be non-empty UTF-8 text.")
    normalized = value.strip()
    try:
        normalized.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise StoryVideoError(f"{field} must be valid UTF-8 text.") from exc
    return normalized


def require_http_uri(
    value: Any,
    field: str,
    *,
    error_type: type[Exception] = StoryVideoError,
    persistent: bool = False,
) -> str:
    """Require an absolute HTTP(S) URI, optionally without ephemeral parts."""

    if not isinstance(value, str) or not value.strip():
        raise error_type(f"{field} must be an absolute HTTP(S) URI.")
    uri = value.strip()
    parsed = urlsplit(uri)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise error_type(f"{field} must be an absolute HTTP(S) URI.")
    if persistent and (parsed.query or parsed.fragment):
        raise error_type(
            f"{field} must be a persistent unsigned URL without query or fragment."
        )
    return uri


def normalize_video_resolution(value: Any) -> str:
    normalized = str(value or "").strip().lower()
    if normalized not in SUPPORTED_RESOLUTIONS:
        raise StoryVideoError(
            f"Resolution must be one of {sorted(SUPPORTED_RESOLUTIONS)}."
        )
    return normalized
