"""AI provider abstraction (Ports & Adapters).

`LLMProvider` is the port; concrete adapters live in `app/ai/providers/`. The
gateway depends only on this interface, so swapping/adding providers never
touches feature code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from app.models.enums import AIProvider


@dataclass(slots=True)
class ChatMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass(slots=True)
class CompletionRequest:
    model: str
    messages: list[ChatMessage]
    temperature: float = 0.4
    max_tokens: int = 2048
    json_mode: bool = False


@dataclass(slots=True)
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(slots=True)
class CompletionResult:
    content: str
    model: str
    provider: AIProvider
    usage: Usage = field(default_factory=Usage)
    latency_ms: int = 0
    raw: dict | None = None


@runtime_checkable
class LLMProvider(Protocol):
    provider: AIProvider

    def supports(self, model: str) -> bool:
        """Whether this adapter can serve the given model id."""
        ...

    async def complete(self, request: CompletionRequest) -> CompletionResult: ...
