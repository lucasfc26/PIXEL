"""Coordinate personality, context and the local LLM."""

from __future__ import annotations

from collections.abc import Iterator

from ai.llm.client import ChatResult, OllamaClient, StreamEvent
from core.context.window import ContextWindow
from core.conversation.session import ConversationSession
from core.personality.loader import PersonalityProfile
from infrastructure.configuration.loader import PixelSettings


class AssistantService:
    def __init__(
        self,
        settings: PixelSettings,
        personality: PersonalityProfile,
        client: OllamaClient,
        session: ConversationSession | None = None,
    ) -> None:
        self.settings = settings
        self.personality = personality
        self.client = client
        self.session = session or ConversationSession()
        self.context = ContextWindow(settings.llm.context_tokens)

    def reply(self, user_text: str) -> ChatResult:
        chunks: list[str] = []
        result = ChatResult(text="", model=self.settings.llm.model)
        for event in self.stream_reply(user_text):
            if event.content:
                chunks.append(event.content)
            if event.done and event.result is not None:
                result = event.result
        result.text = "".join(chunks) if not result.text else result.text
        return result

    def stream_reply(self, user_text: str) -> Iterator[StreamEvent]:
        text = user_text.strip()
        if not text:
            raise ValueError("A mensagem do usuário está vazia.")

        self.session.add_user(text)
        messages = self.context.build(self.personality.system_prompt, self.session.messages)
        assembled: list[str] = []
        final_result: ChatResult | None = None

        try:
            for event in self.client.stream_chat(messages):
                if event.content:
                    assembled.append(event.content)
                if event.done:
                    final_result = event.result
                yield event
        except Exception:
            # Keep the failed user turn from polluting the next prompt.
            self.session.drop_last_if_role("user")
            raise

        answer = "".join(assembled).strip()
        if final_result is not None and final_result.text:
            answer = final_result.text.strip()
        self.session.add_assistant(answer)
