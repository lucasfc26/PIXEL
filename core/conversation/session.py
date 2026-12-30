"""Session history for the current conversation."""

from __future__ import annotations

from ai.llm.client import ChatMessage


class ConversationSession:
    def __init__(self) -> None:
        self._messages: list[ChatMessage] = []

    @property
    def messages(self) -> list[ChatMessage]:
        return list(self._messages)

    def add_user(self, content: str) -> None:
        self._messages.append(ChatMessage(role="user", content=content.strip()))

    def add_assistant(self, content: str) -> None:
        self._messages.append(ChatMessage(role="assistant", content=content.strip()))

    def drop_last_if_role(self, role: str) -> None:
        if self._messages and self._messages[-1].role == role:
            self._messages.pop()

    def clear(self) -> None:
        self._messages.clear()
