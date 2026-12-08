"""FastAPI application assembly, middleware, and central error handling."""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes_health import router as health_router
from app.api.schemas.error import ErrorBodySchema, ErrorDetailSchema, ErrorEnvelope
from app.core.config import Settings, get_settings
from app.core.errors import AppError, ErrorCode
from app.core.logging import configure_logging, get_logger, log_event, log_unexpected_exception
from app.core.security import (
    SlidingWindowRateLimiter,
    extract_client_ip,
    limit_for_bucket,
    resolve_rate_bucket,
    validate_content_type,
    validate_json_body_size,
    validate_origin,
)

API_PREFIX = "/api/v1"

_CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "font-src 'self'; "
    "img-src 'self' data:; "
    "frame-ancestors 'none'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def _resolve_request_id(request: Request) -> str:
    """Return the server-generated request ID, creating one if not yet assigned."""
    existing = getattr(request.state, "request_id", None)
    if isinstance(existing, str) and existing:
        return existing
    request_id = uuid4().hex
    request.state.request_id = request_id
    return request_id


def _apply_security_headers(response: Response, request_id: str) -> None:
    """Attach mandatory security and privacy headers to every response (API 2.3, ARCH 13.4)."""
    response.headers["X-Request-ID"] = request_id
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = _CSP_POLICY


def _route_template(request: Request) -> str:
    """Return the matched route template (never raw unvalidated paths or IDs)."""
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path if isinstance(path, str) else "unmatched"


def _envelope_response(
    *,
    request: Request,
    status_code: int,
    code: ErrorCode,
    message: str,
    retryable: bool,
    details: list[ErrorDetailSchema] | None = None,
    retry_after: int | None = None,
) -> JSONResponse:
    """Build a JSONResponse conforming to API.md Section 6.1."""
    request_id = _resolve_request_id(request)
    request.state.error_code = code.value
    body = ErrorBodySchema(
        code=code,
        message=message,
        retryable=retryable,
        details=details,
        request_id=request_id,
    )
    payload = ErrorEnvelope(error=body).model_dump(mode="json", exclude_none=True)
    response = JSONResponse(status_code=status_code, content=payload)
    _apply_security_headers(response, request_id)
    if retry_after is not None:
        response.headers["Retry-After"] = str(retry_after)
    return response


def _format_loc(loc: tuple[str | int, ...]) -> str:
    """Convert Pydantic's location tuple into a safe dotted field path."""
    parts = [part for part in loc if part not in ("body", "query", "path", "header")]
    if not parts:
        return "request"
    out = str(parts[0])
    for part in parts[1:]:
        out += f"[{part}]" if isinstance(part, int) else f".{part}"
    return out


def _register_exception_handlers(application: FastAPI) -> None:
    """Convert every application and framework error into the standard envelope."""

    @application.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        details = (
            [ErrorDetailSchema(field=d.field, issue=d.issue) for d in exc.details]
            if exc.details
            else None
        )
        return _envelope_response(
            request=request,
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            retryable=exc.retryable,
            details=details,
            retry_after=exc.retry_after,
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            ErrorDetailSchema(
                field=_format_loc(err["loc"]),
                issue=str(err.get("type", "invalid")),
            )
            for err in exc.errors()
        ]
        spec_error = AppError(ErrorCode.VALIDATION_FAILED)
        return _envelope_response(
            request=request,
            status_code=spec_error.status_code,
            code=spec_error.code,
            message=spec_error.message,
            retryable=spec_error.retryable,
            details=details,
        )

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        status_code = exc.status_code if exc.status_code in (404, 405) else 500
        code = ErrorCode.NOT_FOUND if status_code in (404, 405) else ErrorCode.INTERNAL_ERROR
        mapped = AppError(code, status_code=status_code)
        return _envelope_response(
            request=request,
            status_code=mapped.status_code,
            code=mapped.code,
            message=mapped.message,
            retryable=mapped.retryable,
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        request_id = _resolve_request_id(request)
        log_unexpected_exception(
            get_logger(),
            request_id=request_id,
            route=_route_template(request),
            exc=exc,
        )
        mapped = AppError(ErrorCode.INTERNAL_ERROR)
        return _envelope_response(
            request=request,
            status_code=mapped.status_code,
            code=mapped.code,
            message=mapped.message,
            retryable=mapped.retryable,
        )


def _register_middleware(
    application: FastAPI,
    settings: Settings,
    rate_limiter: SlidingWindowRateLimiter,
) -> None:
    """Attach request ID, security guards, rate limiting, headers, and logging."""
    logger = get_logger()

    @application.middleware("http")
    async def security_and_logging_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        # Always generate a fresh server-side request ID (ignore client-sent header).
        request_id = uuid4().hex
        request.state.request_id = request_id
        request.state.error_code = None
        started = time.monotonic()

        try:
            validate_origin(
                method=request.method,
                origin_header=request.headers.get("origin"),
                settings=settings,
            )

            bucket = resolve_rate_bucket(request.method, request.url.path)
            if bucket is not None:
                direct_host = request.client.host if request.client else None
                client_ip = extract_client_ip(
                    direct_host=direct_host,
                    forwarded_for=request.headers.get("x-forwarded-for"),
                    trusted_proxy_count=settings.trusted_proxy_count,
                )
                result = rate_limiter.check(
                    client_ip=client_ip,
                    bucket=bucket,
                    limit=limit_for_bucket(settings, bucket),
                )
                if not result.allowed:
                    raise AppError(
                        ErrorCode.RATE_LIMITED,
                        retry_after=result.retry_after_seconds,
                    )

            if request.url.path != "/api/v1/dataset":
                content_length = request.headers.get("content-length")
                if content_length is not None and content_length.isdigit():
                    validate_json_body_size(
                        path=request.url.path,
                        body_size=int(content_length),
                        max_kb=settings.json_body_max_kb,
                    )
                if request.method in ("POST", "PUT"):
                    body = await request.body()
                    validate_json_body_size(
                        path=request.url.path,
                        body_size=len(body),
                        max_kb=settings.json_body_max_kb,
                    )
                    validate_content_type(
                        method=request.method,
                        path=request.url.path,
                        content_type=request.headers.get("content-type"),
                        has_body=len(body) > 0,
                    )
            else:
                validate_content_type(
                    method=request.method,
                    path=request.url.path,
                    content_type=request.headers.get("content-type"),
                    has_body=True,
                )

            response = await call_next(request)
        except AppError as exc:
            details = (
                [ErrorDetailSchema(field=d.field, issue=d.issue) for d in exc.details]
                if exc.details
                else None
            )
            response = _envelope_response(
                request=request,
                status_code=exc.status_code,
                code=exc.code,
                message=exc.message,
                retryable=exc.retryable,
                details=details,
                retry_after=exc.retry_after,
            )

        _apply_security_headers(response, request_id)
        duration_ms = round((time.monotonic() - started) * 1000)
        log_event(
            logger,
            logging.INFO,
            "http_request",
            request_id=request_id,
            route=_route_template(request),
            method=request.method,
            status_code=response.status_code,
            error_code=getattr(request.state, "error_code", None),
            duration_ms=duration_ms,
        )
        return response


def create_app(*, rate_limiter: SlidingWindowRateLimiter | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level)

    # Interactive docs and the raw schema are disabled in production (API.md Section 11).
    docs_enabled = not settings.is_production
    application = FastAPI(
        title="DataLens",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    limiter = rate_limiter if rate_limiter is not None else SlidingWindowRateLimiter()
    _register_exception_handlers(application)
    _register_middleware(application, settings, limiter)
    application.include_router(health_router, prefix=API_PREFIX)
    return application


app = create_app()
