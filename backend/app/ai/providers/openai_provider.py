"""OpenAI adapter (also reused for OpenRouter via a custom base_url)."""

from __future__ import annotations

import time

from openai import AsyncOpenAI

from app.ai.base import CompletionRequest, CompletionResult, LLMProvider, Usage
from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.models.enums import AIProvider


class OpenAIProvider(LLMProvider):
    provider = AIProvider.OPENAI
    # Whether the API reliably honours response_format={"type":"json_object"}.
    supports_json_mode = True

    def __init__(self) -> None:
        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    def supports(self, model: str) -> bool:
        return model.startswith(("gpt-", "o1", "o3"))

    async def complete(self, request: CompletionRequest) -> CompletionResult:
        kwargs: dict = {
            "model": request.model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.json_mode and self.supports_json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        start = time.perf_counter()
        try:
            resp = await self._client.chat.completions.create(**kwargs)
        except Exception as exc:
            raise ExternalServiceError(f"{self.provider.value} call failed: {exc}") from exc

        latency = int((time.perf_counter() - start) * 1000)
        usage = resp.usage
        return CompletionResult(
            content=resp.choices[0].message.content or "",
            model=request.model,
            provider=self.provider,
            usage=Usage(
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
            ),
            latency_ms=latency,
        )


class OpenRouterProvider(OpenAIProvider):
    """OpenRouter exposes an OpenAI-compatible API — reuse the adapter.

    Free models (ids ending in ``:free``) often reject response_format, so we
    rely on the prompt's "JSON only" instruction plus the gateway's tolerant
    parser instead of forcing structured mode.
    """

    provider = AIProvider.OPENROUTER
    supports_json_mode = False

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            # Optional attribution headers OpenRouter uses for ranking.
            default_headers={
                "HTTP-Referer": "https://futurehire.ai",
                "X-Title": "FutureHire AI",
            },
        )

    def supports(self, model: str) -> bool:
        # OpenRouter models are namespaced, e.g. "meta-llama/llama-3.3-70b:free".
        return "/" in model
