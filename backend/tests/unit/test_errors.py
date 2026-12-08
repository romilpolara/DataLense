from app.core.errors import ERROR_CATALOG, AppError, ErrorCode


def test_every_error_code_has_a_catalog_entry() -> None:
    assert set(ERROR_CATALOG.keys()) == set(ErrorCode)


def test_app_error_uses_catalog_defaults() -> None:
    err = AppError(ErrorCode.SESSION_EXPIRED)
    assert err.status_code == 410
    assert err.retryable is False
    assert err.message != ""


def test_app_error_allows_status_override_for_method_not_allowed() -> None:
    err = AppError(ErrorCode.NOT_FOUND, status_code=405)
    assert err.code is ErrorCode.NOT_FOUND
    assert err.status_code == 405
