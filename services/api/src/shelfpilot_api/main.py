from fastapi import FastAPI, Response, status

from shelfpilot_api.auth import TokenVerifier
from shelfpilot_api.config import get_settings
from shelfpilot_api.database import build_engine
from shelfpilot_api.domain import router as domain_router
from shelfpilot_api.errors import install_errors
from shelfpilot_api.identity import router as identity_router
from shelfpilot_api.readiness import router as readiness_router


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
    application.include_router(readiness_router)
    application.include_router(identity_router)
    application.include_router(domain_router)

    @application.get("/healthz", operation_id="getLiveness", response_class=Response)
    def get_liveness() -> Response:
        return Response(status_code=status.HTTP_200_OK)

    return application


app = create_app()
