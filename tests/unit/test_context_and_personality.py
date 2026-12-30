from ai.llm.client import ChatMessage
from core.context.window import ContextWindow, estimate_tokens
from core.personality.loader import load_personality


def test_personality_loads_system_prompt() -> None:
    profile = load_personality()
    assert profile.name == "PIXEL"
    assert "português brasileiro" in profile.system_prompt.lower()
    assert profile.language == "pt-BR"


def test_context_keeps_system_prompt_and_recent_turns() -> None:
    window = ContextWindow(max_tokens=80, reserved_response_tokens=16)
    history = [
        ChatMessage(role="user", content="mensagem antiga " * 20),
        ChatMessage(role="assistant", content="resposta antiga " * 20),
        ChatMessage(role="user", content="pergunta atual"),
    ]
    built = window.build("Você é o PIXEL.", history)
    assert built[0].role == "system"
    assert built[-1].content == "pergunta atual"
    assert estimate_tokens("abcd") >= 1
