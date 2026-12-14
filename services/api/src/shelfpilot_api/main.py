from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware

from shelfpilot_api.auth import TokenVerifier
from shelfpilot_api.config import get_settings
from shelfpilot_api.database import build_engine
from shelfpilot_api.domain import router as domain_router
from shelfpilot_api.errors import install_errors
from shelfpilot_api.evidence import router as evidence_router
from shelfpilot_api.identity import router as identity_router
from shelfpilot_api.readiness import router as readiness_router
from shelfpilot_api.scans import router as scan_router


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title="ShelfPilot API",
        version="1.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    application.state.settings = settings
    application.state.engine = build_engine(settings) if settings.database_url else None
    application.state.verifier = (
        TokenVerifier(str(settings.supabase_url).rstrip("/") + "/auth/v1")
        if settings.supabase_url
        else None
    )
    install_errors(application)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "If-Match",
            "Idempotency-Key",
        ],
    )
    application.include_router(readiness_router)
    application.include_router(identity_router)
    application.include_router(domain_router)
    application.include_router(scan_router)
    application.include_router(evidence_router)

    @application.get("/healthz", operation_id="getLiveness", response_class=Response)
    def get_liveness() -> Response:
        return Response(status_code=status.HTTP_200_OK)

    return application


app = create_app()
