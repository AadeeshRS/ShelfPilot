from fastapi import FastAPI, Response, status

from shelfpilot_api.config import get_settings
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
    application.include_router(readiness_router)

    @application.get("/healthz", operation_id="getLiveness", response_class=Response)
    def get_liveness() -> Response:
        return Response(status_code=status.HTTP_200_OK)

    return application


app = create_app()
