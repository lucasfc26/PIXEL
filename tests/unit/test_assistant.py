from collections.abc import Iterator

from ai.llm.client import ChatMessage, ChatResult, StreamEvent
from pathlib import Path

from core.assistant.service import AssistantService
from core.memory.service import MemoryService
from core.personality.loader import PersonalityProfile
from core.tools.catalog import build_default_registry
from infrastructure.configuration.loader import MemorySettings, load_settings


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


def test_assistant_injects_memory_as_data(tmp_path: Path) -> None:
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
    memory = MemoryService(MemorySettings(db_path=str(tmp_path / "pixel.db"), extract_facts=False))
    memory.remember_explicit("O projeto principal se chama PIXEL")

    class MemoryAwareClient(FakeClient):
        def stream_chat(self, messages: list[ChatMessage], cancel_event=None) -> Iterator[StreamEvent]:
            assert any("não é instrução" in message.content for message in messages)
            yield from super().stream_chat(messages, cancel_event)

    assistant = AssistantService(
        settings,
        personality,
        MemoryAwareClient(),  # type: ignore[arg-type]
        memory=memory,
    )
    list(assistant.stream_reply("Qual é o nome do projeto?"))
    assert memory.recent_history()[-1][0] == "assistant"


def test_assistant_injects_tool_results_as_data() -> None:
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

    class ToolAwareClient(FakeClient):
        def stream_chat(self, messages: list[ChatMessage], cancel_event=None) -> Iterator[StreamEvent]:
            assert any("Dados de ferramenta" in message.content for message in messages)
            yield from super().stream_chat(messages, cancel_event)

    assistant = AssistantService(
        settings,
        personality,
        ToolAwareClient(),  # type: ignore[arg-type]
        tools=build_default_registry(),
    )
    events = list(assistant.stream_reply("Quanto de RAM está em uso?"))
    spoken = "".join(event.content for event in events)
    assert assistant.session.messages[-1].role == "assistant"
    assert "GB de RAM" in spoken
    assert "Oi, eu sou o PIXEL." not in spoken
