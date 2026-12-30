"""Coordinate personality, context, memory and the local LLM."""

from __future__ import annotations

from collections.abc import Iterator
from threading import Event

from ai.llm.client import ChatMessage, ChatResult, OllamaClient, StreamEvent
from core.context.window import ContextWindow
from core.conversation.session import ConversationSession
from core.memory.service import MemoryService
from core.personality.loader import PersonalityProfile
from infrastructure.configuration.loader import PixelSettings


class AssistantService:
    def __init__(
        self,
        settings: PixelSettings,
        personality: PersonalityProfile,
        client: OllamaClient,
        session: ConversationSession | None = None,
        memory: MemoryService | None = None,
    ) -> None:
        self.settings = settings
        self.personality = personality
        self.client = client
        self.session = session or ConversationSession()
        self.memory = memory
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

    def stream_reply(
        self,
        user_text: str,
        cancel_event: Event | None = None,
    ) -> Iterator[StreamEvent]:
        text = user_text.strip()
        if not text:
            raise ValueError("A mensagem do usuário está vazia.")

        self.session.add_user(text)
        messages = self.context.build(self.personality.system_prompt, self.session.messages)
        memory_block = self.memory.context_for(text) if self.memory is not None else ""
        if memory_block:
            messages.insert(-1, ChatMessage(role="user", content=memory_block))
        assembled: list[str] = []
        final_result: ChatResult | None = None
        cancelled = False

        try:
            for event in self.client.stream_chat(messages, cancel_event=cancel_event):
                if cancel_event is not None and cancel_event.is_set():
                    cancelled = True
                    break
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
        if answer:
            self.session.add_assistant(answer)
        elif cancelled:
            self.session.add_assistant("[interrompido]")
            answer = "[interrompido]"
        if self.memory is not None and answer:
            self.memory.capture_turn(text, answer)
            explicit = _explicit_memory(text)
            if explicit:
                self.memory.remember_explicit(explicit)


def _explicit_memory(user_text: str) -> str | None:
    lowered = user_text.lower()
    markers = ("lembre que ", "lembra que ", "guarde que ", "não esqueça que ", "nao esqueca que ")
    for marker in markers:
        index = lowered.find(marker)
        if index >= 0:
            fact = user_text[index + len(marker) :].strip(" .")
            return fact or None
    return None
