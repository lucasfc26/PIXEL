from pathlib import Path

import pytest

from ai.llm.client import OllamaClient
from core.assistant.service import AssistantService
from core.memory.service import MemoryService
from core.personality.loader import load_personality
from infrastructure.configuration.loader import MemorySettings, load_settings


def _ollama_ready() -> bool:
    settings = load_settings()
    client = OllamaClient(settings.llm)
    try:
        return client.is_available()
    finally:
        client.close()


@pytest.mark.skipif(not _ollama_ready(), reason="Ollama local indisponível")
def test_memory_survives_a_new_session(tmp_path: Path) -> None:
    settings = load_settings()
    memory_settings = MemorySettings(db_path=str(tmp_path / "pixel.db"), extract_facts=True)
    client = OllamaClient(settings.llm)
    try:
        memory = MemoryService(memory_settings, client)
        personality = load_personality()
        assistant = AssistantService(settings, personality, client, memory=memory)
        assistant.reply("Lembre que o projeto principal do usuário se chama PIXEL.")
        stored = memory.list_memories()
        assert stored, "A memória explícita deveria ter sido gravada."

        later = MemoryService(memory_settings, client)
        context = later.context_for("qual é o nome do meu projeto principal?")
        assert "PIXEL" in context
        reply = AssistantService(settings, personality, client, memory=later).reply(
            "Qual é o nome do meu projeto principal?"
        )
        assert "pixel" in reply.text.lower()
    finally:
        client.close()
