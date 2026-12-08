"""Application error codes and typed exceptions (API.md Section 6)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ErrorCode(StrEnum):
    """Machine-readable HTTP error codes from API.md Section 6.2."""

    UNSUPPORTED_FILE_TYPE = "UNSUPPORTED_FILE_TYPE"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    FILE_UNREADABLE = "FILE_UNREADABLE"
    FILE_EMPTY = "FILE_EMPTY"
    TOO_MANY_ROWS = "TOO_MANY_ROWS"
    TOO_MANY_COLUMNS = "TOO_MANY_COLUMNS"
    JSON_STRUCTURE_UNSUPPORTED = "JSON_STRUCTURE_UNSUPPORTED"
    SHEET_SELECTION_REQUIRED = "SHEET_SELECTION_REQUIRED"
    NO_DATASET = "NO_DATASET"
    NO_SERVICES_SELECTED = "NO_SERVICES_SELECTED"
    PROPOSALS_REQUIRED = "PROPOSALS_REQUIRED"
    JOB_ACTIVE = "JOB_ACTIVE"
    JOB_NOT_FOUND = "JOB_NOT_FOUND"
    NOT_FOUND = "NOT_FOUND"
    ARTIFACT_NOT_READY = "ARTIFACT_NOT_READY"
    JOB_TIMEOUT = "JOB_TIMEOUT"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    SESSION_REQUIRED = "SESSION_REQUIRED"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    INVALID_ORIGIN = "INVALID_ORIGIN"
    RATE_LIMITED = "RATE_LIMITED"
    SERVER_BUSY = "SERVER_BUSY"
    INTERNAL_ERROR = "INTERNAL_ERROR"


@dataclass(frozen=True)
class ErrorSpec:
    """Default HTTP status and retryability for an ErrorCode."""

    http_status: int
    retryable: bool
    default_message: str


ERROR_CATALOG: dict[ErrorCode, ErrorSpec] = {
    ErrorCode.UNSUPPORTED_FILE_TYPE: ErrorSpec(
        415, False, "This file type is not supported. Upload a CSV, XLSX, XLS, or JSON file."
    ),
    ErrorCode.FILE_TOO_LARGE: ErrorSpec(413, False, "This file exceeds the maximum upload size."),
    ErrorCode.FILE_UNREADABLE: ErrorSpec(
        422, False, "We could not read this file. Check that it is valid and not corrupted."
    ),
    ErrorCode.FILE_EMPTY: ErrorSpec(
        422, False, "The file must contain a header row, at least one data row, and two columns."
    ),
    ErrorCode.TOO_MANY_ROWS: ErrorSpec(
        422, False, "This dataset has more rows than the allowed limit."
    ),
    ErrorCode.TOO_MANY_COLUMNS: ErrorSpec(
        422, False, "This dataset has more columns than the allowed limit."
    ),
    ErrorCode.JSON_STRUCTURE_UNSUPPORTED: ErrorSpec(
        422, False, "JSON files must contain a flat list of records."
    ),
    ErrorCode.SHEET_SELECTION_REQUIRED: ErrorSpec(
        409, False, "Select an Excel sheet before continuing."
    ),
    ErrorCode.NO_DATASET: ErrorSpec(409, False, "Upload a dataset before running this action."),
    ErrorCode.NO_SERVICES_SELECTED: ErrorSpec(422, False, "Select at least one service to run."),
    ErrorCode.PROPOSALS_REQUIRED: ErrorSpec(
        409, True, "Review suggested cleaning fixes before starting a cleaning job."
    ),
    ErrorCode.JOB_ACTIVE: ErrorSpec(
        409, True, "A job is already running for this session. Wait for it to finish or cancel it."
    ),
    ErrorCode.JOB_NOT_FOUND: ErrorSpec(
        404, False, "We could not find that job in your current session."
    ),
    ErrorCode.NOT_FOUND: ErrorSpec(404, False, "The requested resource was not found."),
    ErrorCode.ARTIFACT_NOT_READY: ErrorSpec(
        409, True, "The requested download is not ready yet. Try again after the job finishes."
    ),
    ErrorCode.JOB_TIMEOUT: ErrorSpec(
        504, True, "Processing took too long and timed out. Please try again."
    ),
    ErrorCode.VALIDATION_FAILED: ErrorSpec(
        422, False, "Some request fields are invalid. Check your input and try again."
    ),
    ErrorCode.SESSION_REQUIRED: ErrorSpec(
        401, False, "No active session was found. Upload a dataset to start."
    ),
    ErrorCode.SESSION_EXPIRED: ErrorSpec(
        410,
        False,
        "Your session has expired and its temporary data was removed. Upload again to continue.",
    ),
    ErrorCode.INVALID_ORIGIN: ErrorSpec(403, False, "This request origin is not allowed."),
    ErrorCode.RATE_LIMITED: ErrorSpec(429, True, "Too many requests. Wait a moment and try again."),
    ErrorCode.SERVER_BUSY: ErrorSpec(
        503, True, "The server is busy right now. Wait a moment and try again."
    ),
    ErrorCode.INTERNAL_ERROR: ErrorSpec(
        500, True, "Something went wrong on our side. Try again, or note the request ID."
    ),
}


@dataclass(frozen=True)
class ValidationDetail:
    """Safe field-level validation issue (never echoes user input values)."""

    field: str
    issue: str


class AppError(Exception):
    """Base application error raised by services and modules."""

    def __init__(
        self,
        code: ErrorCode,
        *,
        message: str | None = None,
        status_code: int | None = None,
        details: tuple[ValidationDetail, ...] = (),
        retry_after: int | None = None,
    ) -> None:
        spec = ERROR_CATALOG[code]
        resolved_message = message if message is not None else spec.default_message
        super().__init__(resolved_message)
        self.code = code
        self.message = resolved_message
        self.status_code = status_code if status_code is not None else spec.http_status
        self.retryable = spec.retryable
        self.details = details
        self.retry_after = retry_after
