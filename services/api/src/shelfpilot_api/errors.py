import logging
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)
ERRORS = {
    401: ("UNAUTHENTICATED", "Sign in to continue."),
    403: ("FORBIDDEN", "You do not have access to this operation."),
    404: ("NOT_FOUND", "The requested resource was not found."),
    409: ("CONFLICT", "The request conflicts with the current state."),
    422: ("VALIDATION_FAILED", "Check the request and try again."),
    429: ("RATE_LIMITED", "Too many requests. Try again shortly."),
    500: ("INTERNAL_ERROR", "The operation could not be completed."),
    503: ("SERVICE_UNAVAILABLE", "A required service is unavailable. Try again shortly."),
}


class ApiError(Exception):
    def __init__(self, status: int, **details: int | str | bool) -> None:
        self.status = status
        self.details = details


def request_id(request: Request) -> str:
    if not hasattr(request.state, "request_id"):
        request.state.request_id = str(uuid4())
    return str(request.state.request_id)


RequestId = Annotated[str, Depends(request_id)]


def install_errors(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(request: Request, error: ApiError) -> JSONResponse:
        code, message = ERRORS[error.status]
        correlation = request_id(request)
        if error.status >= 500:
            logger.warning("api_error code=%s request_id=%s", code, correlation)
        headers = {"WWW-Authenticate": "Bearer"} if error.status == 401 else None
        return JSONResponse(
            status_code=error.status,
            headers=headers,
            content={
                "error": {
                    "code": code,
                    "message": message,
                    "request_id": correlation,
                    "details": error.details,
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        return await api_error(request, ApiError(422))

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
        return await api_error(request, ApiError(503, retryable=True))
