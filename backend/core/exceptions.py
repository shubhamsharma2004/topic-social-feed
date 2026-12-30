import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base for expected failures. `message` is safe to show to users."""

    status_code = 500
    code = "internal_error"
    retry_after_s: int | None = None

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidCursorError(AppError):
    status_code = 422
    code = "invalid_cursor"


class UpstreamUnavailableError(AppError):
    status_code = 502
    code = "upstream_unavailable"


class UpstreamTimeoutError(AppError):
    status_code = 504
    code = "upstream_timeout"


class UpstreamRateLimitedError(AppError):
    # 503 rather than 429: the shared upstream quota is exhausted, not this caller's.
    status_code = 503
    code = "upstream_rate_limited"
    retry_after_s = 30


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error: dict[str, object] = {"code": code, "message": message}
    if details:
        error["details"] = details
    return JSONResponse(
        {"error": error},
        status_code=status_code,
        headers={"Cache-Control": "no-store", **(headers or {})},
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        headers = {"Retry-After": str(exc.retry_after_s)} if exc.retry_after_s else None
        return _error_response(exc.status_code, exc.code, exc.message, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Submitted values are left out so user input is never echoed or logged.
        details = [
            {"field": str(err["loc"][-1]), "message": str(err["msg"])} for err in exc.errors()
        ]
        return _error_response(422, "validation_error", "Some inputs are not valid.", details)

    @app.exception_handler(HTTPException)
    async def handle_http(_: Request, exc: HTTPException) -> JSONResponse:
        return _error_response(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled %s on %s", type(exc).__name__, request.url.path, exc_info=exc)
        return _error_response(500, "internal_error", "Something went wrong on our side.")
