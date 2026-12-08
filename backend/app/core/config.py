"""Application configuration, read from environment variables.

Source of truth for names, defaults and meaning: API.md Section 11.
The application refuses to start when any value is invalid. Error messages name the
variable and the rule, never the value.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

_APP_ENVS = ("development", "production")
_LOG_LEVELS = ("debug", "info", "warning", "error")
_REPO_ROOT = Path(__file__).resolve().parents[3]


class ConfigError(Exception):
    """Raised when one or more configuration values are invalid."""

@dataclass(frozen=True)
class Settings:
    """Validated application settings."""

    app_env: str
    allowed_origin: str | None
    max_upload_mb: int
    max_rows: int
    max_columns: int
    max_charts: int
    json_body_max_kb: int
    retention_minutes: int
    deletion_warning_minutes: int
    job_timeout_seconds: int
    ingest_timeout_seconds: int
    job_memory_limit_mb: int
    max_concurrent_jobs: int
    max_queued_jobs: int
    storage_dir: Path | None
    max_storage_mb: int
    rate_limit_per_minute: int
    rate_limit_poll_per_minute: int
    rate_limit_upload_per_minute: int
    rate_limit_jobs_per_minute: int
    rate_limit_download_per_minute: int
    trusted_proxy_count: int
    log_level: str

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

class _Reader:
    """Reads and validates variables, collecting every problem before failing."""

    def __init__(self, env: Mapping[str, str]) -> None:
        self._env = env
        self.errors: list[str] =[]

    def _raw(self, name: str) -> str | None:
        value = self._env.get(name, "").strip()
        return value or None

    def integer(self, name: str, default: int, *, minimum: int) -> int:
        raw = self._raw(name)
        if raw is None:
            return default
        try:
            value = int(raw)
        except ValueError:
            self.errors.append(f"{name} must be a whole number")
            return default

        if value < minimum:
            self.errors.append(f"{name} must be at least {minimum}")
            return default
        return value
    
    def choice(self, name:str, default: str, *, allowed: tuple[str, ...]) -> str:
        raw = self._raw(name)
        if raw is None:
            return default
        value = raw.lower()
        if value not in allowed:
            self.errors.append(f"{name} must be one of: {', '.join(allowed)}")
            return default
        return value

    def origin(self, name: str) -> str | None:
        raw = self._raw(name)
        if raw is None:
            return None
        parsed = urlparse(raw)
        valid = (
            parsed.scheme in ("http", "https")
            and bool(parsed.netloc)
            and parsed.path == ""
            and not parsed.query
            and not parsed.fragment
        )
        if not valid:
            self.errors.append(f"{name} must look like https://example.com (no path)")
            return None
        return raw

    def directory(self, name: str) -> Path | None:
        raw = self._raw(name)
        return Path(raw) if raw else None

def load_settings(env: Mapping[str, str]) -> Settings:
        """Build validated settings from a mapping of environment variables."""
        reader = _Reader(env)
        settings = Settings(
            app_env=reader.choice("APP_ENV", "development", allowed=_APP_ENVS),
            allowed_origin=reader.origin("ALLOWED_ORIGIN"),
            max_upload_mb=reader.integer("MAX_UPLOAD_MB", 25, minimum=1),
            max_rows=reader.integer("MAX_ROWS", 500_000, minimum=1),
            max_columns=reader.integer("MAX_COLUMNS", 300, minimum=2),
            max_charts=reader.integer("MAX_CHARTS", 12, minimum=1),
            json_body_max_kb=reader.integer("JSON_BODY_MAX_KB", 256, minimum=1),
            retention_minutes=reader.integer("RETENTION_MINUTES", 60, minimum=1),
            deletion_warning_minutes=reader.integer("DELETION_WARNING_MINUTES", 10, minimum=1),
            job_timeout_seconds=reader.integer("JOB_TIMEOUT_SECONDS", 120, minimum=1),
            ingest_timeout_seconds=reader.integer("INGEST_TIMEOUT_SECONDS", 30, minimum=1),
            job_memory_limit_mb=reader.integer("JOB_MEMORY_LIMIT_MB", 1536, minimum=64),
            max_concurrent_jobs=reader.integer("MAX_CONCURRENT_JOBS", 3, minimum=1),
            max_queued_jobs=reader.integer("MAX_QUEUED_JOBS", 5, minimum=0),
            storage_dir=reader.directory("STORAGE_DIR"),
            max_storage_mb=reader.integer("MAX_STORAGE_MB", 2048, minimum=1),
            rate_limit_per_minute=reader.integer("RATE_LIMIT_PER_MINUTE", 60, minimum=1),
            rate_limit_poll_per_minute=reader.integer("RATE_LIMIT_POLL_PER_MINUTE", 120, minimum=1),
            rate_limit_upload_per_minute=reader.integer("RATE_LIMIT_UPLOAD_PER_MINUTE", 10, minimum=1),
            rate_limit_jobs_per_minute=reader.integer("RATE_LIMIT_JOBS_PER_MINUTE", 10, minimum=1),
            rate_limit_download_per_minute=reader.integer(
                "RATE_LIMIT_DOWNLOAD_PER_MINUTE", 30, minimum=1
            ),
            trusted_proxy_count=reader.integer("TRUSTED_PROXY_COUNT", 1, minimum=0),
            log_level=reader.choice("LOG_LEVEL", "info", allowed=_LOG_LEVELS),
        )
        if settings.deletion_warning_minutes >= settings.retention_minutes:
            reader.errors.append("DELETION_WARNING_MINUTES must be less than RETENTION_MINUTES")
        if reader.errors:
            raise ConfigError("Invalid configuration: " + "; ".join(reader.errors))
        return settings
    
def read_env_file(path: Path) -> dict[str, str]:
    """Parse a simple KEY=VALUE file (comments and blank lines ignored)."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values   
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        values[key.strip()] = value
    return values

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the settings for the running process.

    A local `.env` file at the repository root is read if present; variables that are
    already set in the real environment always win. Production deployments set
    variables directly and have no `.env` file.
    """
    merged = {**read_env_file(_REPO_ROOT / ".env"), **os.environ}
    return load_settings(merged)
