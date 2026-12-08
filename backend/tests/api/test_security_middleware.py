import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


@pytest.fixture
def fresh_settings() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_security_headers_and_server_request_id(
    monkeypatch: pytest.MonkeyPatch, fresh_settings: None
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    client = TestClient(create_app())

    response = client.get("/api/v1/health", headers={"X-Request-ID": "client-spoofed-id"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "client-spoofed-id"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert "access-control-allow-origin" not in {k.lower() for k in response.headers}


def test_origin_check_in_production_rejects_missing_or_foreign_origin(
    monkeypatch: pytest.MonkeyPatch, fresh_settings: None
) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("ALLOWED_ORIGIN", "https://datalens.example")
    client = TestClient(create_app())

    missing = client.post("/api/v1/unknown")
    assert missing.status_code == 403
    assert missing.json()["error"]["code"] == "INVALID_ORIGIN"

    foreign = client.post("/api/v1/unknown", headers={"Origin": "https://evil.example"})
    assert foreign.status_code == 403
    assert foreign.json()["error"]["code"] == "INVALID_ORIGIN"


def test_oversized_json_body_returns_413_validation_failed(
    monkeypatch: pytest.MonkeyPatch, fresh_settings: None
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("JSON_BODY_MAX_KB", "1")
    client = TestClient(create_app())

    big_payload = '{"x":"' + ("a" * 2048) + '"}'
    response = client.post(
        "/api/v1/unknown",
        content=big_payload,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"


def test_rate_limit_returns_429_with_retry_after_and_health_is_exempt(
    monkeypatch: pytest.MonkeyPatch, fresh_settings: None
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    client = TestClient(create_app())

    assert client.get("/api/v1/missing-1").status_code == 404
    assert client.get("/api/v1/missing-2").status_code == 404

    limited = client.get("/api/v1/missing-3")
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert int(limited.headers["Retry-After"]) >= 1

    # Health endpoint remains exempt even after another bucket is exhausted.
    assert client.get("/api/v1/health").status_code == 200


def test_sentinel_strings_never_appear_in_logs_or_error_bodies(
    monkeypatch: pytest.MonkeyPatch,
    fresh_settings: None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    client = TestClient(create_app())
    sentinel = "SENTINEL_TOP_SECRET_ROW_VALUE"

    with caplog.at_level(logging.DEBUG, logger="datalens"):
        response = client.post(
            f"/api/v1/{sentinel}",
            content='{"bad": "' + sentinel + '"}',
            headers={"Content-Type": "application/json", "X-Request-ID": sentinel},
        )

    assert response.status_code == 404
    assert sentinel not in response.text
    for record in caplog.records:
        assert sentinel not in record.getMessage()
        assert sentinel not in str(getattr(record, "fields", ""))
