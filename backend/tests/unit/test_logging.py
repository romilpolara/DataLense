import io
import json
import logging

from app.core.logging import (
    JsonFormatter,
    UsageEvent,
    log_event,
    log_unexpected_exception,
    log_usage_event,
    row_bucket,
    size_bucket,
)


def _capture_logger() -> tuple[logging.Logger, io.StringIO]:
    stream = io.StringIO()
    logger = logging.getLogger("test_datalens_logging")
    logger.handlers.clear()
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    return logger, stream


def test_disallowed_fields_are_dropped_from_logs() -> None:
    logger, stream = _capture_logger()
    log_event(
        logger,
        logging.INFO,
        "http_request",
        request_id="req1",
        file_name="salaries.csv",
        column_name="ssn",
        cell_value="123-45-6789",
    )
    record = json.loads(stream.getvalue().strip())
    assert record["request_id"] == "req1"
    assert "salaries.csv" not in stream.getvalue()
    assert "ssn" not in stream.getvalue()
    assert "123-45-6789" not in stream.getvalue()


def test_unexpected_exception_scrubs_message_but_keeps_stack_frames() -> None:
    logger, stream = _capture_logger()
    try:
        raise ValueError("SENTINEL_CELL_VALUE_999 in column SECRET_COL")
    except ValueError as exc:
        log_unexpected_exception(logger, request_id="req2", route="/api/v1/test", exc=exc)

    raw = stream.getvalue()
    record = json.loads(raw.strip())
    assert "SENTINEL_CELL_VALUE_999" not in raw
    assert "SECRET_COL" not in raw
    assert record["exception_type"] == "ValueError"
    assert len(record["stack_frames"]) >= 1


def test_usage_event_filters_to_documented_fields() -> None:
    logger, stream = _capture_logger()
    log_usage_event(
        logger,
        UsageEvent.DOWNLOAD,
        session_ref="sref1",
        kind="report_pdf",
        extra_secret="should_not_appear",
    )
    record = json.loads(stream.getvalue().strip())
    assert record["event"] == "download"
    assert record["session_ref"] == "sref1"
    assert record["kind"] == "report_pdf"
    assert "extra_secret" not in record


def test_buckets_match_database_spec() -> None:
    assert size_bucket(500) == "under_1_mb"
    assert size_bucket(2 * 1024 * 1024) == "1_to_5_mb"
    assert size_bucket(10 * 1024 * 1024) == "5_to_25_mb"
    assert row_bucket(10) == "under_1000"
    assert row_bucket(5000) == "1000_to_10000"
    assert row_bucket(50000) == "10000_to_100000"
    assert row_bucket(200000) == "above_100000"
