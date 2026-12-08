"""Liveness check used by the hosting platform (API.md Section 4.1)."""

from fastapi import APIRouter

from app.api.schemas.health import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")
