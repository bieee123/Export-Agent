from __future__ import annotations

import secrets

from fastapi import Request

from app.core.errors.base import AppError


async def require_csrf(request: Request) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    if request.headers.get("authorization", "").startswith("Bearer "):
        # The Next.js bridge sets a short-lived bearer token only after a
        # Better Auth session and same-origin proxy check.
        return
    header = request.headers.get("x-csrf-token")
    cookie = request.cookies.get("csrf_token")
    if not header or not cookie or not secrets.compare_digest(header, cookie):
        raise AppError("COR-002", "CSRF token tidak valid.", status_code=403)
