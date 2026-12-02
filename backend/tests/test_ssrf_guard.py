from __future__ import annotations

import socket

import pytest

from app.core.errors.base import AppError
from app.core.http.ssrf_guard import assert_url_allowed


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://localhost/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/",
        "http://[::1]/",
        "file:///etc/passwd",
        "http://example.com:22/",
        "http://user:pass@example.com/",
    ],
)
def test_ssrf_guard_blocks_dangerous_urls(url):
    with pytest.raises(AppError):
        assert_url_allowed(url)


def test_ssrf_guard_allows_public_host(monkeypatch):
    def fake_getaddrinfo(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    assert assert_url_allowed("https://example.com/page") == "https://example.com/page"
