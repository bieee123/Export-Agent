from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderResult:
    text: str
    output_tokens: int
    input_tokens: int | None = None


class LlmProvider(Protocol):
    name: str
    model: str

    async def complete(self, prompt: str, *, purpose: str = "other") -> ProviderResult: ...
