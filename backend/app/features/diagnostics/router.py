"""AI diagnostics — confirm the configured LLM provider/key works end-to-end.

`GET /ai/status` is a no-network readout of what's wired (safe to call freely).
`POST /ai/ping` makes one real, minimal completion so you can verify your key
(e.g. Gemini) actually works. Both require authentication so they don't leak
config or burn tokens for anonymous callers.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.ai.base import ChatMessage
from app.ai.gateway import ai_gateway
from app.core.config import settings
from app.core.dependencies import CurrentUser
from app.core.responses import APIResponse
from app.features.dashboard.schemas import CamelModel

router = APIRouter(prefix="/ai", tags=["AI Diagnostics"])


class AIStatus(CamelModel):
    configured_providers: list[str]
    ai_enabled: bool
    default_model: str
    fallback_model: str
    note: str


class AIPingResult(CamelModel):
    ok: bool
    provider: str | None = None
    model: str | None = None
    reply: str | None = None
    total_tokens: int | None = None
    cost_usd: float | None = None
    cached: bool | None = None
    detail: str | None = None


@router.get("/status", response_model=APIResponse[AIStatus])
async def ai_status(_: CurrentUser):
    providers = [p.provider.value for p in ai_gateway.providers]
    enabled = bool(providers)
    return APIResponse(
        data=AIStatus(
            configured_providers=providers,
            ai_enabled=enabled,
            default_model=settings.AI_DEFAULT_MODEL,
            fallback_model=settings.AI_FALLBACK_MODEL,
            note=(
                "AI is live — engines call the model."
                if enabled
                else "No AI key configured — engines use deterministic heuristics."
            ),
        )
    )


@router.post("/ping", response_model=APIResponse[AIPingResult])
async def ai_ping(user: CurrentUser):
    """Send one tiny real completion to verify the configured key works."""
    if not ai_gateway.providers:
        return APIResponse(
            data=AIPingResult(
                ok=False,
                detail="No AI provider configured. Set GEMINI_API_KEY in .env.",
            )
        )
    try:
        result = await ai_gateway.complete(
            [ChatMessage("user", "Reply with exactly one word: pong")],
            feature="diagnostics_ping",
            user_id=user.id,
            max_tokens=16,
            temperature=0.0,
        )
    except Exception as exc:
        return APIResponse(data=AIPingResult(ok=False, detail=f"AI call failed: {exc}"))
    return APIResponse(
        data=AIPingResult(
            ok=True,
            provider=result.provider,
            model=result.model,
            reply=result.content.strip()[:200],
            total_tokens=result.total_tokens,
            cost_usd=result.cost_usd,
            cached=result.cached,
        )
    )
