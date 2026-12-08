from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from app.api.v1.router import router as api_v1_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "AI-Native Fulfillment & Carrier Margin Protection OS API. "
        "Deterministic Polars + Decimal tariff engine paired with structured AI orchestration."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router, prefix=settings.api_v1_prefix)


@app.get("/", include_in_schema=False)
def root_redirect() -> RedirectResponse:
    """Send a browser hitting the bare host to the interactive docs.

    Returning a JSON blob here made the deployed API look like a broken frontend: browsers
    pretty-print JSON, so there was no way to tell the service was healthy. The machine-readable
    service description stays available at /info, and liveness at /api/v1/health.
    """
    return RedirectResponse(url="/docs", status_code=307)


@app.get("/info", tags=["System"])
def root_info() -> dict:
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs_url": "/docs",
        "health_url": "/api/v1/health",
        "audit_summary_url": "/api/v1/audit/summary",
    }

