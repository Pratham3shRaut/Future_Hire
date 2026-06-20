"""Per-model token pricing (USD per 1M tokens) for cost monitoring.

Approximate list prices — update as providers change. Unknown models fall back
to a conservative default so budget tracking never silently under-counts.
"""

from __future__ import annotations

# (input_per_million, output_per_million)
PRICING: dict[str, tuple[float, float]] = {
    # Anthropic
    "claude-opus-4-8": (15.0, 75.0),
    "claude-sonnet-4-6": (3.0, 15.0),
    "claude-haiku-4-5-20251001": (0.80, 4.0),
    # OpenAI
    "gpt-4o": (2.5, 10.0),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1": (2.0, 8.0),
    # OpenRouter (representative)
    "meta-llama/llama-3.1-70b-instruct": (0.50, 0.75),
    # Google Gemini (free tier = $0; paid prices listed for budget tracking)
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-1.5-flash": (0.075, 0.30),
    "gemini-1.5-pro": (1.25, 5.0),
}

_DEFAULT = (5.0, 15.0)


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    in_price, out_price = PRICING.get(model, _DEFAULT)
    return round(
        (prompt_tokens / 1_000_000) * in_price + (completion_tokens / 1_000_000) * out_price,
        6,
    )
