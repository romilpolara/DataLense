"""Structured JSON logging with strict dataset-content scrubbing (ARCHITECTURE 12.4)."""

from __future__ import annotations

import json
import logging
import traceback
from datetime import UTC, datetime
from enum import StrEnum

# Allowed top-level keys on any structured log entry (Class D operational data only).
_ALLOWED_LOG_FIELDS: frozenset[str] = frozenset(
    {
        "timestamp",
        "level",
        "event",
        "request_id",
        "route",
        "method",
        "status_code",
        "error_code",
        "duration_ms",
        "session_ref",
        "module",
        "status",
        "extension",
        "size_bucket",
        "row_bucket",
        "services",
        "service_count",
        "include_code",
        "applied_fixes",
        "kind",
        "reason",
        "exception_type",
        "stack_frames",
    }
)


class UsageEvent(StrEnum):
    """Allowed usage-tracking event names (DATABASE.md Section 8.3)."""

    UPLOAD_SUCCEEDED = "upload_succeeded"
    UPLOAD_FAILED = "upload_failed"
    GENERATION_STARTED = "generation_started"
    MODULE_FINISHED = "module_finished"
    GENERATION_FINISHED = "generation_finished"
    DOWNLOAD = "download"
    SESSION_EXPIRED = "session_expired"
    SESSION_DELETED = "session_deleted"


_USAGE_EVENT_FIELDS: dict[UsageEvent, frozenset[str]] = {
    UsageEvent.UPLOAD_SUCCEEDED: frozenset(
        {"session_ref", "request_id", "extension", "size_bucket", "row_bucket"}
    ),
    UsageEvent.UPLOAD_FAILED: frozenset(
        {"session_ref", "request_id", "extension", "size_bucket", "row_bucket", "error_code"}
    ),
    UsageEvent.GENERATION_STARTED: frozenset(
        {"session_ref", "services", "service_count", "include_code", "applied_fixes"}
    ),
    UsageEvent.MODULE_FINISHED: frozenset(
        {"session_ref", "module", "status", "duration_ms", "error_code"}
    ),
    UsageEvent.GENERATION_FINISHED: frozenset({"session_ref", "status", "duration_ms"}),
    UsageEvent.DOWNLOAD: frozenset({"session_ref", "kind"}),
    UsageEvent.SESSION_EXPIRED: frozenset({"session_ref", "reason"}),
    UsageEvent.SESSION_DELETED: frozenset({"session_ref", "reason"}),
}


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON containing only allowlisted fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "level": record.levelname.lower(),
            "event": record.getMessage(),
        }
        extra_fields = getattr(record, "fields", None)
        if isinstance(extra_fields, dict):
            for key, value in extra_fields.items():
                if key in _ALLOWED_LOG_FIELDS and value is not None:
                    payload[key] = value
        return json.dumps(payload, separators=(",", ":"), default=str)


def configure_logging(level_name: str) -> logging.Logger:
    """Configure and return the application JSON logger."""
    logger = logging.getLogger("datalens")
    level = getattr(logging, level_name.upper(), logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    else:
        for existing_handler in logger.handlers:
            existing_handler.setFormatter(JsonFormatter())

    return logger


def get_logger() -> logging.Logger:
    """Return the application logger."""
    return logging.getLogger("datalens")


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    **fields: object,
) -> None:
    """Emit a structured log line filtered to allowed Class D fields."""
    safe_fields = {k: v for k, v in fields.items() if k in _ALLOWED_LOG_FIELDS and v is not None}
    logger.log(level, event, extra={"fields": safe_fields})


def log_usage_event(
    logger: logging.Logger,
    event: UsageEvent,
    **fields: object,
) -> None:
    """Emit a usage metric event enforcing per-event field allowlists (DATABASE 8.3)."""
    allowed = _USAGE_EVENT_FIELDS[event]
    filtered = {k: v for k, v in fields.items() if k in allowed and v is not None}
    log_event(logger, logging.INFO, event.value, **filtered)


def format_scrubbed_traceback(exc: BaseException) -> list[str]:
    """Return stack frames (file, line, function) without exception messages or locals."""
    extracted = traceback.extract_tb(exc.__traceback__)
    return [f"{frame.filename}:{frame.lineno}:{frame.name}" for frame in extracted]


def log_unexpected_exception(
    logger: logging.Logger,
    *,
    request_id: str,
    route: str,
    exc: BaseException,
) -> None:
    """Log an unhandled exception with its scrubbed stack trace and zero user data."""
    log_event(
        logger,
        logging.ERROR,
        "unexpected_error",
        request_id=request_id,
        route=route,
        error_code="INTERNAL_ERROR",
        exception_type=type(exc).__name__,
        stack_frames=format_scrubbed_traceback(exc),
    )


def size_bucket(size_bytes: int) -> str:
    """Map upload byte count to a coarse privacy-safe bucket (DATABASE 8.3)."""
    one_mb = 1024 * 1024
    if size_bytes < one_mb:
        return "under_1_mb"
    if size_bytes <= 5 * one_mb:
        return "1_to_5_mb"
    return "5_to_25_mb"


def row_bucket(row_count: int) -> str:
    """Map row count to a coarse privacy-safe bucket (DATABASE 8.3)."""
    if row_count < 1_000:
        return "under_1000"
    if row_count <= 10_000:
        return "1000_to_10000"
    if row_count <= 100_000:
        return "10000_to_100000"
    return "above_100000"
