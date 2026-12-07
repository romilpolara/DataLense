from fastapi import FastAPI
from app.api.routes_health import router as health_router
from app.core.config import get_settings

API_PREFIX = "/api/v1"

def create_app() -> FastAPI:
    settings = get_settings()
    # Interactive docs and the raw schema are disabled in production (API.md Section 11).
    docs_enabled = not settings.is_production
    application = FastAPI(
        title="DAtalens",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    application.include_router(health_router, prefix=API_PREFIX)
    return application

app = create_app()


