"""Request security guards: origin check, client IP, rate limiter, body checks."""

from __future__ import annotations

import math
import time
from collections import defaultdict, deque
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from app.core.config import Settings
from app.core.errors import AppError, ErrorCode, ValidationDetail

_STATE_CHANGING_METHODS: frozenset[str] = frozenset({"POST", "PUT", "DELETE"})
_BODY_METHODS: frozenset[str] = frozenset({"POST", "PUT"})


class RateBucket(StrEnum):
    """Rate-limit buckets defined in API.md Section 8.1."""

    POLL = "poll"
    UPLOAD = "upload"
    JOB_CREATE = "job_create"
    DOWNLOAD = "download"
    DEFAULT = "default"


@dataclass(frozen=True)
class RateLimitResult:
    """Outcome of checking a rate-limit bucket."""

    allowed: bool
    retry_after_seconds: int


class SlidingWindowRateLimiter:
    """In-memory per-IP sliding-window rate limiter (API.md Section 8.1).

    IP addresses exist only in memory for the 60-second window and are never logged or persisted.
    """

    def __init__(
        self,
        *,
        window_seconds: int = 60,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._window_seconds = window_seconds
        self._clock = clock if clock is not None else time.monotonic
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def check(self, *, client_ip: str, bucket: RateBucket, limit: int) -> RateLimitResult:
        """Record a hit if below `limit`; otherwise return retry delay."""
        now = self._clock()
        cutoff = now - self._window_seconds
        key = (bucket.value, client_ip)
        timestamps = self._hits[key]

        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

        if len(timestamps) >= limit:
            oldest = timestamps[0]
            retry_after = max(1, math.ceil((oldest + self._window_seconds) - now))
            return RateLimitResult(allowed=False, retry_after_seconds=retry_after)

        timestamps.append(now)
        return RateLimitResult(allowed=True, retry_after_seconds=0)


def resolve_rate_bucket(method: str, path: str) -> RateBucket | None:
    """Map an HTTP method + path to its rate-limit bucket, or None if exempt."""
    if method == "GET" and path == "/api/v1/health":
        return None
    if method == "GET" and path == "/api/v1/session":
        return RateBucket.POLL
    if method == "GET" and path.startswith("/api/v1/jobs/"):
        if "/artifacts" in path:
            return RateBucket.DOWNLOAD
        if "/results/" not in path:
            return RateBucket.POLL
    if method == "POST" and path in ("/api/v1/dataset", "/api/v1/dataset/sample"):
        return RateBucket.UPLOAD
    if method == "POST" and path in ("/api/v1/jobs", "/api/v1/cleaning/proposals"):
        return RateBucket.JOB_CREATE
    return RateBucket.DEFAULT


def limit_for_bucket(settings: Settings, bucket: RateBucket) -> int:
    """Return the configured per-minute limit for a bucket."""
    mapping = {
        RateBucket.POLL: settings.rate_limit_poll_per_minute,
        RateBucket.UPLOAD: settings.rate_limit_upload_per_minute,
        RateBucket.JOB_CREATE: settings.rate_limit_jobs_per_minute,
        RateBucket.DOWNLOAD: settings.rate_limit_download_per_minute,
        RateBucket.DEFAULT: settings.rate_limit_per_minute,
    }
    return mapping[bucket]


def extract_client_ip(
    *,
    direct_host: str | None,
    forwarded_for: str | None,
    trusted_proxy_count: int,
) -> str:
    """Resolve client IP safely using `TRUSTED_PROXY_COUNT` (API.md Section 8.1).

    When `trusted_proxy_count > 0`, reads the Nth entry from the right of X-Forwarded-For so
    spoofed left-hand entries injected by clients are ignored.
    """
    fallback = direct_host or "unknown"
    if trusted_proxy_count <= 0 or not forwarded_for:
        return fallback

    parts = [part.strip() for part in forwarded_for.split(",") if part.strip()]
    if not parts:
        return fallback

    index = max(0, len(parts) - trusted_proxy_count)
    return parts[index]


def validate_origin(
    *,
    method: str,
    origin_header: str | None,
    settings: Settings,
) -> None:
    """Enforce same-origin on state-changing requests (API.md Section 3.3)."""
    if method not in _STATE_CHANGING_METHODS:
        return

    if origin_header is None:
        # In production the Origin header is strictly required; in development it is optional.
        if settings.is_production:
            raise AppError(ErrorCode.INVALID_ORIGIN)
        return

    if settings.allowed_origin is None or origin_header != settings.allowed_origin:
        raise AppError(ErrorCode.INVALID_ORIGIN)


def validate_content_type(
    *,
    method: str,
    path: str,
    content_type: str | None,
    has_body: bool,
) -> None:
    """Enforce allowed Content-Type on POST/PUT endpoints (API.md Sections 2.3 & 5)."""
    if method not in _BODY_METHODS:
        return

    mime = content_type.split(";", 1)[0].strip().lower() if content_type else ""

    if path == "/api/v1/dataset":
        if mime != "multipart/form-data":
            raise AppError(ErrorCode.UNSUPPORTED_FILE_TYPE)
        return

    if not has_body:
        return

    if mime != "application/json":
        raise AppError(
            ErrorCode.VALIDATION_FAILED,
            details=(ValidationDetail(field="content_type", issue="invalid_content_type"),),
        )


def validate_json_body_size(*, path: str, body_size: int, max_kb: int) -> None:
    """Reject JSON request bodies exceeding `JSON_BODY_MAX_KB` with 413 (API.md Section 5)."""
    if path == "/api/v1/dataset":
        return
    max_bytes = max_kb * 1024
    if body_size > max_bytes:
        raise AppError(
            ErrorCode.VALIDATION_FAILED,
            status_code=413,
            message="Request body is too large.",
            details=(ValidationDetail(field="body", issue="too_large"),),
        )
