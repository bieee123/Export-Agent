from __future__ import annotations

import secrets

import httpx

from app.config.settings import get_settings
from app.core.errors.base import AppError

TURNSTILE_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


async def _turnstile_success(secret: str, token: str | None, remote_ip: str | None) -> bool:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                TURNSTILE_URL,
                data={
                    "secret": secret,
                    "response": token or "",
                    "remoteip": remote_ip or "",
                },
            )
    except httpx.HTTPError as exc:
        raise AppError(
            "DEM-001", "Verifikasi CAPTCHA tidak tersedia.", status_code=503
        ) from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise AppError(
            "DEM-001", "Verifikasi CAPTCHA tidak tersedia.", status_code=503
        ) from exc
    return (
        response.status_code == 200
        and isinstance(payload, dict)
        and bool(payload.get("success"))
    )


async def verify_captcha(token: str | None, remote_ip: str | None) -> None:
    settings = get_settings()
    if settings.captcha_provider == "dev":
        if settings.environment == "prod":
            raise AppError("DEM-001", "CAPTCHA produksi belum dikonfigurasi.", status_code=503)
        if not secrets.compare_digest(token or "", "dev"):
            raise AppError("DEM-002", "CAPTCHA tidak valid.", status_code=400)
        return
    if not settings.turnstile_secret:
        raise AppError("DEM-001", "Turnstile secret belum diatur.", status_code=503)
    if not await _turnstile_success(settings.turnstile_secret, token, remote_ip):
        raise AppError("DEM-002", "CAPTCHA tidak valid.", status_code=400)
