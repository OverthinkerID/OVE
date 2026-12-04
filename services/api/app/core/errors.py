from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("ove.errors")


class OVEError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(OVEError):
    def __init__(self, resource: str, identifier: str) -> None:
        super().__init__(
            code="NOT_FOUND",
            message=f"{resource} '{identifier}' was not found.",
            status_code=404,
            details={"resource": resource, "id": identifier},
        )


class ConflictError(OVEError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(code="CONFLICT", message=message, status_code=409, details=details)


class NotImplementedPhaseError(OVEError):
    def __init__(self, feature: str, target_phase: str) -> None:
        super().__init__(
            code="NOT_IMPLEMENTED_YET",
            message=(
                f"{feature} is scheduled for {target_phase} and is not yet active in this build."
            ),
            status_code=501,
            details={"feature": feature, "target_phase": target_phase},
        )


def _error_payload(
    request: Request, code: str, message: str, details: dict[str, Any]
) -> dict[str, Any]:
    request_id = getattr(request.state, "request_id", None)
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": request_id,
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(OVEError)
    async def ove_error_handler(request: Request, exc: OVEError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(request, exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                request,
                "VALIDATION_ERROR",
                "Request validation failed.",
                {"errors": exc.errors()},
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(request, f"HTTP_{exc.status_code}", str(exc.detail), {}),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                request,
                "INTERNAL_SERVER_ERROR",
                "An unexpected internal error occurred.",
                {},
            ),
        )
