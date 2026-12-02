from __future__ import annotations

from typing import Any

import httpx

from app.core.errors.base import AppError
from app.gateways.llm.base import ProviderResult


def _content(payload: dict[str, Any]) -> str:
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AppError("GWY-002", "Respons LLM tidak valid.", status_code=502) from exc
    if not isinstance(content, str) or not content.strip():
        raise AppError("GWY-002", "Respons LLM kosong.", status_code=502)
    return content


class OpenAiCompatibleProvider:
    def __init__(
        self,
        *,
        name: str,
        model: str,
        base_url: str,
        api_key: str,
        timeout_seconds: int,
    ) -> None:
        self.name = name
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

    async def complete(self, prompt: str, *, purpose: str = "other") -> ProviderResult:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "max_tokens": 700,
            "response_format": {"type": "json_object"},
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
        except httpx.HTTPError as exc:
            raise AppError(
                "GWY-002", "Penyedia LLM tidak dapat dihubungi.", status_code=502
            ) from exc
        if response.status_code != 200:
            raise AppError(
                "GWY-002",
                f"Penyedia LLM mengembalikan status {response.status_code}.",
                status_code=502,
            )
        try:
            body = response.json()
        except ValueError as exc:
            raise AppError("GWY-002", "Respons LLM bukan JSON.", status_code=502) from exc
        usage = body.get("usage") if isinstance(body, dict) else None
        usage = usage if isinstance(usage, dict) else {}
        text = _content(body)
        return ProviderResult(
            text=text,
            output_tokens=int(usage.get("completion_tokens") or max(1, len(text) // 4)),
            input_tokens=usage.get("prompt_tokens"),
        )
