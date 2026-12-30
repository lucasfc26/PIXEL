from collections.abc import Iterator

from ai.llm.client import ChatMessage, ChatResult, StreamEvent
from core.assistant.service import AssistantService
from core.personality.loader import PersonalityProfile
from infrastructure.configuration.loader import load_settings


class FakeClient:
    def stream_chat(self, messages: list[ChatMessage], cancel_event=None) -> Iterator[StreamEvent]:
        assert messages[0].role == "system"
        assert messages[-1].role == "user"
        yield StreamEvent(content="Oi, ", done=False)
        result = ChatResult(text="Oi, eu sou o PIXEL.", model="fake")
        yield StreamEvent(content="eu sou o PIXEL.", done=True, result=result)


def test_assistant_streams_and_keeps_session() -> None:
    settings = load_settings()
    personality = PersonalityProfile(
        name="PIXEL",
        language="pt-BR",
        tone="natural",
        formality="medium",
        humor="light",
        verbosity="adaptive",
        system_prompt="Você é o PIXEL.",
    )
    assistant = AssistantService(settings, personality, FakeClient())  # type: ignore[arg-type]
    events = list(assistant.stream_reply("Quem é você?"))
    assert "".join(event.content for event in events) == "Oi, eu sou o PIXEL."
    assert assistant.session.messages[-1].role == "assistant"
