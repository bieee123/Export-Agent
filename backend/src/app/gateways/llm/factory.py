from __future__ import annotations

from app.config.settings import get_settings
from app.core.errors.base import AppError
from app.gateways.llm.base import LlmProvider
from app.gateways.llm.providers.openai_compatible import OpenAiCompatibleProvider
from app.gateways.llm.providers.stub import StubProvider


def build_provider() -> LlmProvider:
    settings = get_settings()
    if settings.llm_provider == "stub":
        return StubProvider(settings.llm_model)
    if settings.llm_provider in {"deepseek", "openai", "openai_compatible"}:
        if not settings.llm_api_key or not settings.llm_api_key.get_secret_value():
            raise AppError("GWY-001", "API key LLM belum diatur.", status_code=503)
        if settings.llm_cost_per_1k_usd <= 0:
            raise AppError("GWY-001", "Biaya LLM belum diatur.", status_code=503)
        if settings.environment != "dev" and not settings.llm_base_url.startswith("https://"):
            raise AppError("GWY-001", "Base URL LLM harus HTTPS.", status_code=503)
        return OpenAiCompatibleProvider(
            name=settings.llm_provider,
            model=settings.llm_model,
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key.get_secret_value(),
            timeout_seconds=settings.llm_timeout_seconds,
        )
    raise AppError("GWY-001", "Penyedia LLM belum didukung.")
