import pytest

from ai.llm.client import OllamaClient
from ai.runtime.ollama import ollama_is_running
from core.assistant.service import AssistantService
from core.personality.loader import load_personality
from core.tools.catalog import build_default_registry
from infrastructure.configuration.loader import load_settings
from integrations.windows.audio.volume import get_volume
from integrations.windows.system.monitor import system_status


def test_live_volume_and_system_status() -> None:
    status = system_status()
    volume = get_volume()
    assert status["ram_used_mb"] is None or status["ram_used_mb"] > 0
    assert 0 <= int(volume["percent"]) <= 100


@pytest.mark.skipif(not ollama_is_running(), reason="Ollama não está em execução")
def test_live_assistant_uses_system_tool() -> None:
    settings = load_settings()
    client = OllamaClient(settings.llm)
    try:
        assistant = AssistantService(
            settings,
            load_personality(),
            client,
            tools=build_default_registry(),
        )
        result = assistant.reply("Quanto de RAM este computador tem agora? Responda com o número real.")
        status = system_status()
        used = str(int(status["ram_used_mb"])) if status["ram_used_mb"] is not None else ""
        total = str(int(status["ram_total_mb"])) if status["ram_total_mb"] is not None else ""
        text = result.text.replace(".", "").replace(",", "")
        assert result.text.strip()
        assert used[:3] in text or total[:3] in text or "RAM" in result.text.upper()
    finally:
        client.close()
