from __future__ import annotations

import socket

import httpx
import pytest

from app.core.errors.base import AppError
from app.core.http.safe_fetch import fetch_page


def _fake_public_dns(*args, **kwargs):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nDisallow: /private\n")
    if request.url.path == "/private":
        return httpx.Response(200, text="<html>secret</html>")
    if request.url.path == "/redirect":
        return httpx.Response(302, headers={"location": "http://127.0.0.1/"})
    return httpx.Response(
        200,
        text="<html><script>bad()</script><body>MOQ 1000 kg</body></html>",
        headers={"content-type": "text/html"},
    )


@pytest.mark.asyncio
async def test_fetch_page_strips_html_and_respects_robots(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", _fake_public_dns)
    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        page = await fetch_page("https://example.com/page", client=client)
        assert "MOQ 1000 kg" in page.text
        assert "bad()" not in page.text
        assert page.robots_allowed is True

        blocked = await fetch_page("https://example.com/private", client=client)
        assert blocked.robots_allowed is False
        assert blocked.text == ""


@pytest.mark.asyncio
async def test_fetch_page_blocks_redirect_to_private(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", _fake_public_dns)
    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(AppError):
            await fetch_page("https://example.com/redirect", client=client)
