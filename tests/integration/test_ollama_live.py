import pytest

from ai.llm.client import ChatMessage, OllamaClient
from ai.runtime.ollama import ollama_is_running
from infrastructure.configuration.loader import load_settings


@pytest.mark.skipif(not ollama_is_running(), reason="Ollama não está em execução")
def test_live_ollama_lists_configured_model() -> None:
    settings = load_settings()
    client = OllamaClient(settings.llm)
    try:
        models = client.list_models()
        if not any(settings.llm.model in name or name in settings.llm.model for name in models):
            pytest.skip("Modelo principal ainda não está instalado")
        result = client.chat(
            [
                ChatMessage(role="system", content="Responda em português, em uma frase curta."),
                ChatMessage(role="user", content="Diga apenas: pronto."),
            ]
        )
        assert result.text.strip()
    finally:
        client.close()
