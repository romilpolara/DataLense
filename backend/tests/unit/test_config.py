from pathlib import Path

import pytest

from app.core.config import ConfigError, load_settings, read_env_file


def test_defaults_match_api_document() -> None:
    settings = load_settings({})
    assert settings.app_env == "development"
    assert settings.is_production is False
    assert settings.allowed_origin is None
    assert settings.max_upload_mb == 25
    assert settings.max_rows == 500_000
    assert settings.max_columns == 300
    assert settings.max_charts == 12
    assert settings.json_body_max_kb == 256
    assert settings.retention_minutes == 60
    assert settings.deletion_warning_minutes == 10
    assert settings.job_timeout_seconds == 120
    assert settings.ingest_timeout_seconds == 30
    assert settings.job_memory_limit_mb == 1536
    assert settings.max_concurrent_jobs == 3
    assert settings.max_queued_jobs == 5
    assert settings.storage_dir is None
    assert settings.max_storage_mb == 2048
    assert settings.rate_limit_per_minute == 60
    assert settings.rate_limit_poll_per_minute == 120
    assert settings.rate_limit_upload_per_minute == 10
    assert settings.rate_limit_jobs_per_minute == 10
    assert settings.rate_limit_download_per_minute == 30
    assert settings.trusted_proxy_count == 1
    assert settings.log_level == "info"


def test_values_are_read_from_the_environment() -> None:
    settings = load_settings(
        {
            "APP_ENV": "production",
            "MAX_UPLOAD_MB": "10",
            "STORAGE_DIR": "/tmp/datalens",
            "LOG_LEVEL": "WARNING",
            "ALLOWED_ORIGIN": "https://example.com",
        }
    )
    assert settings.is_production is True
    assert settings.max_upload_mb == 10
    assert settings.storage_dir == Path("/tmp/datalens")
    assert settings.log_level == "warning"
    assert settings.allowed_origin == "https://example.com"


def test_blank_values_use_the_default() -> None:
    settings = load_settings({"MAX_ROWS": "", "STORAGE_DIR": "  ", "ALLOWED_ORIGIN": ""})
    assert settings.max_rows == 500_000
    assert settings.storage_dir is None
    assert settings.allowed_origin is None


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("MAX_UPLOAD_MB", "abc"),
        ("MAX_UPLOAD_MB", "0"),
        ("MAX_COLUMNS", "1"),
        ("TRUSTED_PROXY_COUNT", "-1"),
        ("APP_ENV", "staging"),
        ("LOG_LEVEL", "verbose"),
        ("ALLOWED_ORIGIN", "example.com"),
        ("ALLOWED_ORIGIN", "https://example.com/path"),
    ],
)
def test_invalid_values_stop_startup(name: str, value: str) -> None:
    with pytest.raises(ConfigError) as error:
        load_settings({name: value})
    assert name in str(error.value)


def test_error_messages_never_contain_the_value() -> None:
    with pytest.raises(ConfigError) as error:
        load_settings({"MAX_UPLOAD_MB": "not-a-number-12345"})
    assert "not-a-number-12345" not in str(error.value)


def test_all_problems_are_reported_together() -> None:
    with pytest.raises(ConfigError) as error:
        load_settings({"MAX_ROWS": "x", "MAX_CHARTS": "y"})
    message = str(error.value)
    assert "MAX_ROWS" in message
    assert "MAX_CHARTS" in message


def test_deletion_warning_must_be_shorter_than_retention() -> None:
    with pytest.raises(ConfigError) as error:
        load_settings({"RETENTION_MINUTES": "10", "DELETION_WARNING_MINUTES": "10"})
    assert "DELETION_WARNING_MINUTES" in str(error.value)


def test_read_env_file_parses_simple_files(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\n\nMAX_UPLOAD_MB=12\nLOG_LEVEL='debug'\nSTORAGE_DIR=\nnot a setting\n",
        encoding="utf-8",
    )
    assert read_env_file(env_file) == {
        "MAX_UPLOAD_MB": "12",
        "LOG_LEVEL": "debug",
        "STORAGE_DIR": "",
    }


def test_read_env_file_returns_empty_for_a_missing_file(tmp_path: Path) -> None:
    assert read_env_file(tmp_path / "missing.env") == {}
