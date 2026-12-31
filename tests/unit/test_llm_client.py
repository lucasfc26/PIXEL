import json

import httpx
import pytest

from ai.llm.client import ChatMessage, OllamaClient
from ai.llm.errors import ModelNotFoundError, OllamaUnavailableError
from infrastructure.configuration.loader import LlmSettings


MODEL = "qwen2.5:7b-instruct-q4_K_M"


def _settings() -> LlmSettings:
    return LlmSettings(model=MODEL, timeout_seconds=5)


def _stream_body() -> str:
    lines = [
        {"message": {"role": "assistant", "content": "Olá"}, "done": False},
        {
            "message": {"role": "assistant", "content": ", eu sou o PIXEL."},
            "done": True,
            "model": MODEL,
            "eval_count": 6,
            "eval_duration": 1_000_000_000,
        },
    ]
    return "\n".join(json.dumps(line, ensure_ascii=False) for line in lines) + "\n"


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/api/tags":
        return httpx.Response(200, json={"models": [{"name": MODEL}]})
    if request.url.path == "/api/chat":
        payload = json.loads(request.content.decode("utf-8"))
        assert payload["stream"] is True
        assert payload["think"] is False
        assert payload["options"]["num_ctx"] == 4096
        return httpx.Response(200, text=_stream_body())
    return httpx.Response(404, json={"error": "not found"})


def test_stream_chat_yields_tokens() -> None:
    client = OllamaClient(_settings(), transport=httpx.MockTransport(_handler))
    try:
        events = list(
            client.stream_chat([ChatMessage(role="user", content="Oi")])
        )
    finally:
        client.close()

    text = "".join(event.content for event in events)
    assert text == "Olá, eu sou o PIXEL."
    assert events[-1].done is True
    assert events[-1].result is not None
    assert events[-1].result.tokens_per_second == 6


def test_missing_model_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"models": [{"name": "outro:modelo"}]})

    client = OllamaClient(_settings(), transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(ModelNotFoundError):
            client.ensure_model()
    finally:
        client.close()


def test_unavailable_runtime_raises() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    client = OllamaClient(_settings(), transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(OllamaUnavailableError):
            client.ensure_model()
    finally:
        client.close()
