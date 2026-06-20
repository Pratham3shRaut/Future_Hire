"""AI Gateway — the single entry point for every LLM call in the platform.

Responsibilities (per spec): prompt templating, model routing, fallback logic,
response caching, token + cost tracking, budget enforcement, rate limiting, and
response persistence. No feature ever imports a provider directly.

Usage::

    gw = AIGateway()
    result = await gw.complete_template(
        "resume_analysis", feature="resume", user_id=user.id,
        target_role="Backend Engineer", resume_text=text,
    )
    data = result.json()  # parsed dict when the template is json_output
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC

import structlog

from app.ai import prompts
from app.ai.base import ChatMessage, CompletionRequest, CompletionResult, LLMProvider
from app.ai.pricing import estimate_cost
from app.ai.providers.anthropic_provider import AnthropicProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.openai_provider import OpenAIProvider, OpenRouterProvider
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.exceptions import BusinessRuleError, ExternalServiceError
from app.core.redis import redis_client
from app.models.enums import AIRequestStatus
from app.models.system import AIRequestLog

logger = structlog.get_logger("ai.gateway")

_BUDGET_KEY = "ai:budget:spend:{month}"
_RATE_KEY = "ai:rate:{user_id}:{minute}"
_RATE_LIMIT_PER_MIN = 20


@dataclass(slots=True)
class GatewayResult:
    content: str
    model: str
    provider: str
    cached: bool
    total_tokens: int
    cost_usd: float

    def json(self) -> dict:
        """Parse the model output as JSON, tolerating ```json fences."""
        text = self.content.strip()
        if text.startswith("```"):
            text = text.split("```", 2)[1].removeprefix("json").strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ExternalServiceError("AI returned malformed JSON.") from exc


class AIGateway:
    def __init__(self) -> None:
        self._providers: list[LLMProvider] | None = None

    # ---- provider wiring ------------------------------------------------- #
    @property
    def providers(self) -> list[LLMProvider]:
        if self._providers is None:
            self._providers = []
            if settings.GEMINI_API_KEY:
                self._providers.append(GeminiProvider())
            if settings.ANTHROPIC_API_KEY:
                self._providers.append(AnthropicProvider())
            if settings.OPENAI_API_KEY:
                self._providers.append(OpenAIProvider())
            if settings.OPENROUTER_API_KEY:
                self._providers.append(OpenRouterProvider())
        return self._providers

    def _route(self, model: str) -> LLMProvider:
        for provider in self.providers:
            if provider.supports(model):
                return provider
        raise BusinessRuleError(f"No configured provider supports model '{model}'.")

    # ---- public API ------------------------------------------------------ #
    async def complete_template(
        self,
        template_name: str,
        *,
        feature: str,
        user_id: uuid.UUID | None = None,
        model: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 2048,
        **variables: object,
    ) -> GatewayResult:
        tmpl = prompts.get(template_name)
        messages = [
            ChatMessage("system", tmpl.system.format(**variables)),
            ChatMessage("user", tmpl.render_user(**variables)),
        ]
        return await self.complete(
            messages,
            feature=feature,
            user_id=user_id,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=tmpl.json_output,
        )

    async def complete(
        self,
        messages: list[ChatMessage],
        *,
        feature: str,
        user_id: uuid.UUID | None = None,
        model: str | None = None,
        temperature: float = 0.4,
        max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> GatewayResult:
        model = model or settings.AI_DEFAULT_MODEL
        await self._enforce_rate_limit(user_id)

        cache_key = self._cache_key(model, messages, json_mode)
        cached = await redis_client.get(cache_key)
        if cached is not None:
            await self._log(feature, model, AIRequestStatus.CACHED, user_id, cache_key)
            return GatewayResult(cached, model, "cache", True, 0, 0.0)

        request = CompletionRequest(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=json_mode,
        )

        await self._enforce_budget()

        try:
            result = await self._route(model).complete(request)
            status = AIRequestStatus.SUCCESS
        except ExternalServiceError:
            # Fallback to the configured cheaper/secondary model.
            fallback = settings.AI_FALLBACK_MODEL
            logger.warning("ai_fallback", primary=model, fallback=fallback, feature=feature)
            request.model = fallback
            result = await self._route(fallback).complete(request)
            status = AIRequestStatus.FALLBACK
            model = fallback

        cost = estimate_cost(
            result.model, result.usage.prompt_tokens, result.usage.completion_tokens
        )
        await redis_client.set(cache_key, result.content, ex=settings.AI_CACHE_TTL_SECONDS)
        await self._record_spend(cost)
        await self._log(feature, model, status, user_id, cache_key, result=result, cost=cost)
        return GatewayResult(
            content=result.content,
            model=result.model,
            provider=result.provider.value,
            cached=False,
            total_tokens=result.usage.total_tokens,
            cost_usd=cost,
        )

    # ---- internals ------------------------------------------------------- #
    @staticmethod
    def _cache_key(model: str, messages: list[ChatMessage], json_mode: bool) -> str:
        payload = json.dumps(
            {"m": model, "j": json_mode, "msgs": [(m.role, m.content) for m in messages]},
            sort_keys=True,
        )
        digest = hashlib.sha256(payload.encode()).hexdigest()[:32]
        return f"ai:cache:{digest}"

    async def _enforce_rate_limit(self, user_id: uuid.UUID | None) -> None:
        if user_id is None:
            return
        import time

        minute = int(time.time() // 60)
        key = _RATE_KEY.format(user_id=user_id, minute=minute)
        count = await redis_client.incr(key)
        if count == 1:
            await redis_client.expire(key, 60)
        if count > _RATE_LIMIT_PER_MIN:
            raise BusinessRuleError("AI request rate limit exceeded. Try again shortly.")

    async def _enforce_budget(self) -> None:
        from datetime import datetime

        month = datetime.now(UTC).strftime("%Y-%m")
        spend = await redis_client.get(_BUDGET_KEY.format(month=month))
        if spend and float(spend) >= settings.AI_MONTHLY_BUDGET_USD:
            raise BusinessRuleError("Monthly AI budget exhausted.")

    async def _record_spend(self, cost: float) -> None:
        from datetime import datetime

        month = datetime.now(UTC).strftime("%Y-%m")
        await redis_client.incrbyfloat(_BUDGET_KEY.format(month=month), cost)

    async def _log(
        self,
        feature: str,
        model: str,
        status: AIRequestStatus,
        user_id: uuid.UUID | None,
        cache_key: str,
        *,
        result: CompletionResult | None = None,
        cost: float = 0.0,
    ) -> None:
        from app.ai.providers.openai_provider import OpenAIProvider  # noqa: F401

        provider = result.provider if result else None
        try:
            async with AsyncSessionLocal() as session:
                session.add(
                    AIRequestLog(
                        user_id=user_id,
                        feature=feature,
                        provider=provider or self._guess_provider(model),
                        model=model,
                        status=status,
                        prompt_tokens=result.usage.prompt_tokens if result else 0,
                        completion_tokens=result.usage.completion_tokens if result else 0,
                        total_tokens=result.usage.total_tokens if result else 0,
                        cost_usd=cost,
                        latency_ms=result.latency_ms if result else 0,
                        cache_key=cache_key,
                    )
                )
                await session.commit()
        except Exception:  # logging must never break the caller
            logger.exception("ai_log_failed", feature=feature, model=model)

    @staticmethod
    def _guess_provider(model: str):
        from app.models.enums import AIProvider

        if model.startswith("gemini"):
            return AIProvider.GOOGLE
        if model.startswith("claude"):
            return AIProvider.ANTHROPIC
        if "/" in model:
            return AIProvider.OPENROUTER
        return AIProvider.OPENAI


# Module-level singleton for convenient import.
ai_gateway = AIGateway()
