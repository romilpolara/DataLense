from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.schemas.error import StrictSchema
from app.core.errors import ErrorCode
from app.main import _register_exception_handlers


class _SamplePayload(StrictSchema):
    count: int


def _build_test_client() -> TestClient:
    test_app = FastAPI()
    _register_exception_handlers(test_app)

    @test_app.post("/test-validation")
    def validate_endpoint(payload: _SamplePayload) -> dict[str, int]:
        return {"count": payload.count}

    @test_app.get("/test-crash")
    def crash_endpoint() -> dict[str, str]:
        raise RuntimeError("SECRET_DATASET_CELL_VALUE_XYZ")

    return TestClient(test_app, raise_server_exceptions=False)


def test_unknown_path_returns_not_found_envelope() -> None:
    client = _build_test_client()
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["retryable"] is False
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]
    assert response.headers["Cache-Control"] == "no-store"


def test_wrong_method_returns_405_with_not_found_code() -> None:
    client = _build_test_client()
    response = client.get("/test-validation")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == ErrorCode.NOT_FOUND


def test_validation_failure_rejects_unknown_fields_without_echoing_input() -> None:
    client = _build_test_client()
    sentinel = "SENSITIVE_SENTINEL_12345"
    response = client.post("/test-validation", json={"count": sentinel, "extra_key": "abc"})
    assert response.status_code == 422
    assert sentinel not in response.text
    assert "abc" not in response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_FAILED"
    fields = {item["field"] for item in error["details"]}
    assert fields == {"count", "extra_key"}


def test_unexpected_exception_returns_internal_error_without_leaking_details() -> None:
    client = _build_test_client()
    response = client.get("/test-crash")
    assert response.status_code == 500
    assert "SECRET_DATASET_CELL_VALUE_XYZ" not in response.text
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
