"""
Centralised exception hierarchy and FastAPI exception-handler registration.

Every error returned to the client conforms to the unified format:
    {"success": false, "message": "...", "errorCode": "...", "timestamp": "...", "path": "..."}
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging.config import get_logger

logger = get_logger(__name__)


# ── Custom exception hierarchy ───────────────────────────────────────────────

class AppException(Exception):
    """Base exception that maps to a structured JSON error response."""

    def __init__(
        self,
        status_code: int = 500,
        message: str = "An unexpected error occurred",
        error_code: str = "INTERNAL_ERROR",
    ) -> None:
        self.status_code = status_code
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class NotFoundException(AppException):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(status_code=404, message=message, error_code="NOT_FOUND")


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(status_code=401, message=message, error_code="UNAUTHORIZED")


class ForbiddenException(AppException):
    def __init__(self, message: str = "Access denied") -> None:
        super().__init__(status_code=403, message=message, error_code="FORBIDDEN")


class BadRequestException(AppException):
    def __init__(self, message: str = "Invalid request") -> None:
        super().__init__(status_code=400, message=message, error_code="BAD_REQUEST")


class ConflictException(AppException):
    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(status_code=409, message=message, error_code="CONFLICT")


class ServiceUnavailableException(AppException):
    def __init__(self, message: str = "Service temporarily unavailable") -> None:
        super().__init__(status_code=503, message=message, error_code="SERVICE_UNAVAILABLE")


class CatalystException(AppException):
    def __init__(self, message: str = "Catalyst service error") -> None:
        super().__init__(status_code=502, message=message, error_code="CATALYST_ERROR")


# ── Helper ───────────────────────────────────────────────────────────────────

def _error_response(
    status_code: int,
    message: str,
    error_code: str,
    path: str,
    request: Request | None = None,
) -> JSONResponse:
    headers = {}
    if request:
        origin = request.headers.get("origin")
        if origin:
            from app.config import get_settings
            allowed = get_settings().allowed_origins_list
            if origin in allowed or "*" in allowed:
                headers["Access-Control-Allow-Origin"] = origin
                headers["Access-Control-Allow-Credentials"] = "true"
                headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, PATCH, OPTIONS"
                headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With, Accept, Origin, *"

    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "message": message,
            "errorCode": error_code,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": path,
        },
        headers=headers,
    )


# ── Registration ─────────────────────────────────────────────────────────────

def register_exception_handlers(app: FastAPI) -> None:
    """Attach exception handlers to the FastAPI application."""

    @app.exception_handler(AppException)
    async def _app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        logger.warning(
            "AppException [%s] %s – %s",
            exc.error_code,
            exc.message,
            request.url.path,
        )
        return _error_response(exc.status_code, exc.message, exc.error_code, request.url.path, request)

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = exc.errors()
        first_msg = errors[0].get("msg", "Validation error") if errors else "Validation error"
        field = " -> ".join(str(loc) for loc in errors[0].get("loc", [])) if errors else "unknown"
        message = f"Validation error on field '{field}': {first_msg}"
        logger.warning("Validation error at %s: %s", request.url.path, message)
        return _error_response(422, message, "VALIDATION_ERROR", request.url.path, request)

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        logger.warning("HTTP %d at %s: %s", exc.status_code, request.url.path, exc.detail)
        return _error_response(exc.status_code, str(exc.detail), "HTTP_ERROR", request.url.path, request)

    @app.exception_handler(Exception)
    async def _generic_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception at %s", request.url.path)
        return _error_response(500, f"An unexpected error occurred: {type(exc).__name__}: {str(exc)}", "INTERNAL_ERROR", request.url.path, request)
