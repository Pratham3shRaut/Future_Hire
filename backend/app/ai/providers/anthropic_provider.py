"""Anthropic (Claude) adapter."""

from __future__ import annotations

import time

from anthropic import AsyncAnthropic

from app.ai.base import CompletionRequest, CompletionResult, LLMProvider, Usage
from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.models.enums import AIProvider


class AnthropicProvider(LLMProvider):
    provider = AIProvider.ANTHROPIC

    def __init__(self) -> None:
        self._client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    def supports(self, model: str) -> bool:
        return model.startswith("claude")

    async def complete(self, request: CompletionRequest) -> CompletionResult:
        system = "\n\n".join(m.content for m in request.messages if m.role == "system")
        chat = [
            {"role": m.role, "content": m.content}
            for m in request.messages
            if m.role in ("user", "assistant")
        ]
        start = time.perf_counter()
        try:
            resp = await self._client.messages.create(
                model=request.model,
                system=system or None,
                messages=chat,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )
        except Exception as exc:
            raise ExternalServiceError(f"Anthropic call failed: {exc}") from exc

        latency = int((time.perf_counter() - start) * 1000)
        content = "".join(block.text for block in resp.content if block.type == "text")
        return CompletionResult(
            content=content,
            model=request.model,
            provider=self.provider,
            usage=Usage(
                prompt_tokens=resp.usage.input_tokens,
                completion_tokens=resp.usage.output_tokens,
            ),
            latency_ms=latency,
        )
