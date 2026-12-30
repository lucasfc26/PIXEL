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
        result = assistant.reply("Me passa aí a quantidade de berrando o sistema")
        status = system_status()
        used_gb = str(round(float(status["ram_used_mb"]) / 1024, 1)).replace(".", "")
        total_gb = str(round(float(status["ram_total_mb"]) / 1024, 1)).replace(".", "")
        text = result.text.replace(".", "").replace(",", "")
        assert result.text.strip()
        assert used_gb[:2] in text or total_gb[:2] in text
        assert "6,5" not in result.text and "6.5" not in result.text
    finally:
        client.close()


@pytest.mark.skipif(not ollama_is_running(), reason="Ollama não está em execução")
def test_live_assistant_opens_calculator() -> None:
    import time

    from integrations.windows.system.monitor import list_processes

    settings = load_settings()
    client = OllamaClient(settings.llm)
    try:
        assistant = AssistantService(
            settings,
            load_personality(),
            client,
            tools=build_default_registry(),
        )
        result = assistant.reply("Abre a calculadora.")
        time.sleep(1.2)
        names = [str(item["name"]).lower() for item in list_processes(limit=50, query="calc")]
        assert result.text.strip()
        assert any("calc" in name for name in names)
        assert "placeholder" not in result.text.lower()
    finally:
        client.close()
        from integrations.windows.applications.manager import close_application

        try:
            close_application("calc")
        except Exception:
            pass
