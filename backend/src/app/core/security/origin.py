from __future__ import annotations

from fastapi import Request

from app.config.settings import get_settings
from app.core.errors.base import AppError


async def require_trusted_origin(request: Request) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    allowed = get_settings().allowed_origin
    value = request.headers.get("origin") or request.headers.get("referer")
    if not value or (value != allowed and not value.startswith(f"{allowed}/")):
        raise AppError("COR-004", "Origin tidak diizinkan.", status_code=403)
