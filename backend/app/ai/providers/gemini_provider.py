"""Google Gemini adapter.

Gemini exposes an OpenAI-compatible Chat Completions endpoint, so we reuse the
OpenAI adapter with a custom ``base_url``. A free API key (no billing) is
available from Google AI Studio: https://aistudio.google.com/apikey

We deliberately do **not** forward OpenAI's ``response_format=json_object`` —
Gemini's compatibility layer rejects it for some models. Our prompts already
instruct "JSON only" and the gateway's ``GatewayResult.json()`` strips code
fences, so structured output still works.
"""

from __future__ import annotations

from app.ai.base import CompletionRequest, CompletionResult
from app.ai.providers.openai_provider import OpenAIProvider
from app.core.config import settings
from app.models.enums import AIProvider

_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


class GeminiProvider(OpenAIProvider):
    provider = AIProvider.GOOGLE

    def __init__(self) -> None:
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(
            api_key=settings.GEMINI_API_KEY,
            base_url=_GEMINI_BASE_URL,
        )

    def supports(self, model: str) -> bool:
        return model.startswith("gemini")

    async def complete(self, request: CompletionRequest) -> CompletionResult:
        # Gemini's OpenAI-compat layer is picky about response_format; disable it.
        request.json_mode = False
        return await super().complete(request)
