"""Response schemas for the standard API error envelope (API.md Section 6.1)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.core.errors import ErrorCode


class StrictSchema(BaseModel):
    """Base schema for request/response models that forbid unknown fields."""

    model_config = ConfigDict(extra="forbid")


class ErrorDetailSchema(StrictSchema):
    """Single field-level validation issue without echoing user data."""

    field: str
    issue: str


class ErrorBodySchema(StrictSchema):
    """Inner error payload inside the standard envelope."""

    code: ErrorCode
    message: str
    retryable: bool
    details: list[ErrorDetailSchema] | None = None
    request_id: str


class ErrorEnvelope(StrictSchema):
    """Top-level failure response wrapper returned on all HTTP errors."""

    error: ErrorBodySchema
