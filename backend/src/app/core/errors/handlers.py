from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.errors.base import AppError
from app.core.logging.correlation import get_correlation_id


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "correlation_id": get_correlation_id(),
            }
        },
    )


def register_error_handlers(app) -> None:
    app.add_exception_handler(AppError, app_error_handler)
