from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest
from pydantic import SecretStr

from app.core.errors.base import AppError
from app.gateways.llm.factory import build_provider
from app.gateways.llm.providers.openai_compatible import OpenAiCompatibleProvider


def _mock_client(monkeypatch, handler):
    real_client = httpx.AsyncClient

    def factory(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(
        "app.gateways.llm.providers.openai_compatible.httpx.AsyncClient", factory
    )


@pytest.mark.asyncio
async def test_openai_compatible_provider_posts_chat_completion(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"hs_code":"4402.90"}'}}],
                "usage": {"prompt_tokens": 120, "completion_tokens": 12},
            },
        )

    _mock_client(monkeypatch, handler)
    provider = OpenAiCompatibleProvider(
        name="deepseek",
        model="deepseek-chat",
        base_url="https://api.deepseek.com/",
        api_key="test-key",
        timeout_seconds=10,
    )
    result = await provider.complete("Return JSON", purpose="demo_guess")
    assert result.text == '{"hs_code":"4402.90"}'
    assert result.input_tokens == 120
    assert result.output_tokens == 12
    assert seen["url"] == "https://api.deepseek.com/chat/completions"
    assert seen["auth"] == "Bearer test-key"
    assert seen["payload"]["model"] == "deepseek-chat"
    assert seen["payload"]["messages"][0]["content"] == "Return JSON"


@pytest.mark.asyncio
async def test_openai_compatible_provider_rejects_http_error(monkeypatch):
    _mock_client(monkeypatch, lambda request: httpx.Response(429, json={}))
    provider = OpenAiCompatibleProvider(
        name="deepseek",
        model="deepseek-chat",
        base_url="https://api.deepseek.com",
        api_key="test-key",
        timeout_seconds=10,
    )
    with pytest.raises(AppError) as exc:
        await provider.complete("prompt")
    assert exc.value.code == "GWY-002"
    assert "429" in exc.value.message


def test_provider_selection_requires_api_key(monkeypatch):
    settings = SimpleNamespace(
        environment="prod",
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        llm_base_url="https://api.deepseek.com",
        llm_api_key=None,
        llm_timeout_seconds=10,
        llm_cost_per_1k_usd=0.01,
    )
    monkeypatch.setattr("app.gateways.llm.factory.get_settings", lambda: settings)
    with pytest.raises(AppError) as exc:
        build_provider()
    assert exc.value.code == "GWY-001"

    settings.llm_api_key = SecretStr("test-key")
    settings.llm_cost_per_1k_usd = 0
    with pytest.raises(AppError) as exc:
        build_provider()
    assert "Biaya" in exc.value.message

    settings.llm_cost_per_1k_usd = 0.01
    settings.llm_base_url = "http://api.deepseek.com"
    with pytest.raises(AppError) as exc:
        build_provider()
    assert "HTTPS" in exc.value.message

    settings.llm_base_url = "https://api.deepseek.com"
    provider = build_provider()
    assert provider.name == "deepseek"
    assert provider.model == "deepseek-chat"
