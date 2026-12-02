from __future__ import annotations

from app.gateways.llm.base import ProviderResult


class StubProvider:
    name = "stub"

    def __init__(self, model: str = "stub-1") -> None:
        self.model = model

    async def complete(self, prompt: str, *, purpose: str = "other") -> ProviderResult:
        if purpose == "extract_fact_sheet":
            return ProviderResult(text='{"fields": []}', output_tokens=4)
        if purpose == "demo_guess":
            text = (
                '{"product_name":"Briket arang","hs_code":"4402.90","confidence":0.72}'
            )
            return ProviderResult(text=text, output_tokens=len(text) // 4)
        text = f"[stub:{self.model}] {prompt[:200]}"
        return ProviderResult(text=text, output_tokens=max(1, len(text) // 4))
