from __future__ import annotations

from types import SimpleNamespace
from urllib.parse import parse_qs

import httpx
import pytest

from app.core.errors.base import AppError
from app.gateways.captcha.verify import verify_captcha


def _mock_client(monkeypatch, handler):
    real_client = httpx.AsyncClient

    def factory(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(
        "app.gateways.captcha.verify.httpx.AsyncClient", factory
    )


def _settings():
    return SimpleNamespace(
        environment="prod", captcha_provider="turnstile", turnstile_secret="secret"
    )


@pytest.mark.asyncio
async def test_turnstile_accepts_success(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["form"] = parse_qs(request.content.decode())
        return httpx.Response(200, json={"success": True})

    _mock_client(monkeypatch, handler)
    monkeypatch.setattr("app.gateways.captcha.verify.get_settings", _settings)
    await verify_captcha("token", "203.0.113.10")
    assert seen["form"]["secret"] == ["secret"]
    assert seen["form"]["response"] == ["token"]
    assert seen["form"]["remoteip"] == ["203.0.113.10"]


@pytest.mark.asyncio
async def test_turnstile_unavailable_returns_503(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    _mock_client(monkeypatch, handler)
    monkeypatch.setattr("app.gateways.captcha.verify.get_settings", _settings)
    with pytest.raises(AppError) as exc:
        await verify_captcha("token", None)
    assert exc.value.code == "DEM-001"
    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_turnstile_rejects_failed_verification(monkeypatch):
    _mock_client(
        monkeypatch,
        lambda request: httpx.Response(200, json={"success": False}),
    )
    monkeypatch.setattr("app.gateways.captcha.verify.get_settings", _settings)
    with pytest.raises(AppError) as exc:
        await verify_captcha("token", None)
    assert exc.value.code == "DEM-002"
