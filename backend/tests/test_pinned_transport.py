from __future__ import annotations

import pytest

from app.core.http.pinned_transport import PinnedBackend


@pytest.mark.asyncio
async def test_pinned_backend_connects_to_validated_ip(monkeypatch):
    calls = {}

    class FakeBackend:
        async def connect_tcp(self, host, port, **kwargs):
            calls["host"] = host
            calls["port"] = port
            return object()

    monkeypatch.setattr(
        "app.core.http.pinned_transport.resolve_public_ip",
        lambda host, port: "93.184.216.34",
    )
    backend = PinnedBackend()
    backend._backend = FakeBackend()
    await backend.connect_tcp("example.com", 443)
    assert calls == {"host": "93.184.216.34", "port": 443}
