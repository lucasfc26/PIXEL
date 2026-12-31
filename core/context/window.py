"""Keep conversation history inside the configured context budget."""

from __future__ import annotations

from ai.llm.client import ChatMessage


def estimate_tokens(text: str) -> int:
    """Conservative token estimate for Portuguese/English mixed text."""
    stripped = text.strip()
    if not stripped:
        return 0
    return max(1, (len(stripped) + 2) // 3)


class ContextWindow:
    def __init__(self, max_tokens: int, reserved_response_tokens: int = 512) -> None:
        if max_tokens <= reserved_response_tokens:
            raise ValueError("O contexto precisa ser maior que a reserva de resposta.")
        self.max_tokens = max_tokens
        self.reserved_response_tokens = reserved_response_tokens

    @property
    def budget(self) -> int:
        return self.max_tokens - self.reserved_response_tokens

    def build(
        self,
        system_prompt: str,
        history: list[ChatMessage],
        *,
        reserved_tokens: int = 0,
    ) -> list[ChatMessage]:
        budget = self.budget - reserved_tokens
        system = ChatMessage(role="system", content=system_prompt)
        selected: list[ChatMessage] = []
        used = estimate_tokens(system_prompt)

        for message in reversed(history):
            cost = estimate_tokens(message.content) + 4
            if selected and used + cost > budget:
                break
            if not selected and used + cost > budget:
                trimmed = _trim_to_budget(message.content, max(32, budget - used - 4))
                selected.append(ChatMessage(role=message.role, content=trimmed))
                break
            selected.append(message)
            used += cost

        selected.reverse()
        return [system, *selected]


def _trim_to_budget(text: str, token_budget: int) -> str:
    char_budget = max(32, token_budget * 3)
    if len(text) <= char_budget:
        return text
    return text[-char_budget:]
