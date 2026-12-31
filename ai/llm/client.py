"""HTTP client for the local Ollama runtime."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from threading import Event
from typing import Any

import httpx

from ai.llm.errors import LlmError, ModelNotFoundError, OllamaUnavailableError
from infrastructure.configuration.loader import LlmSettings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str
    tool_calls: list[dict[str, Any]] | None = None
    name: str | None = None

    def as_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.tool_calls:
            payload["tool_calls"] = self.tool_calls
        if self.name:
            payload["name"] = self.name
        return payload


@dataclass
class ChatResult:
    text: str
    model: str
    total_duration_ns: int | None = None
    load_duration_ns: int | None = None
    prompt_eval_count: int | None = None
    eval_count: int | None = None
    eval_duration_ns: int | None = None
    first_token_seconds: float | None = None
    raw_final: dict[str, Any] = field(default_factory=dict)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)

    @property
    def tokens_per_second(self) -> float | None:
        if not self.eval_count or not self.eval_duration_ns:
            return None
        seconds = self.eval_duration_ns / 1_000_000_000
        if seconds <= 0:
            return None
        return self.eval_count / seconds


class OllamaClient:
    def __init__(
        self,
        settings: LlmSettings,
        *,
        transport: httpx.BaseTransport | None = None,
        async_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.settings = settings
        timeout = httpx.Timeout(
            connect=10.0,
            read=float(settings.timeout_seconds),
            write=30.0,
            pool=10.0,
        )
        self._client = httpx.Client(
            base_url=settings.base_url,
            timeout=timeout,
            transport=transport,
        )
        self._async_client = httpx.AsyncClient(
            base_url=settings.base_url,
            timeout=timeout,
            transport=async_transport,
        )

    def close(self) -> None:
        self._client.close()

    async def aclose(self) -> None:
        await self._async_client.aclose()
        self.close()

    def is_available(self) -> bool:
        try:
            response = self._client.get("/api/tags")
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    def list_models(self) -> list[str]:
        payload = self._get_json("/api/tags")
        models = payload.get("models") or []
        names: list[str] = []
        for item in models:
            name = item.get("name") or item.get("model")
            if name:
                names.append(str(name))
        return names

    def ensure_model(self, model: str | None = None) -> str:
        target = model or self.settings.model
        if not self.is_available():
            raise OllamaUnavailableError(
                "Ollama não está disponível em localhost. Inicie o runtime e tente de novo."
            )
        available = self.list_models()
        if not _model_installed(target, available):
            raise ModelNotFoundError(
                f"O modelo '{target}' não está instalado no Ollama. "
                "Baixe-o manualmente antes de conversar."
            )
        return target

    def warm_up(self) -> None:
        """Load the model ahead of the first question. It can take a minute from disk."""
        target = self.ensure_model()
        try:
            response = self._client.post("/api/chat", json=self._chat_payload([], target, stream=False))
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Falha ao carregar o modelo: {exc}") from exc
        self._raise_for_status(response, target)

    def chat(self, messages: list[ChatMessage], *, model: str | None = None) -> ChatResult:
        chunks: list[str] = []
        result = ChatResult(text="", model=model or self.settings.model)
        for event in self.stream_chat(messages, model=model):
            if event.content:
                chunks.append(event.content)
            if event.done:
                result = event.result or result
        result.text = "".join(chunks)
        return result

    def chat_once(
        self,
        messages: list[ChatMessage],
        *,
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
    ) -> ChatResult:
        target = self.ensure_model(model)
        payload = self._chat_payload(messages, target, stream=False)
        if tools:
            payload["tools"] = tools
            # Escolher ferramenta pede precisão, não criatividade.
            payload["options"]["temperature"] = min(self.settings.temperature, 0.2)
        try:
            response = self._client.post("/api/chat", json=payload)
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Falha ao conversar com o Ollama: {exc}") from exc
        self._raise_for_status(response, target)
        data = response.json()
        if not isinstance(data, dict):
            raise LlmError("Resposta inválida do Ollama.")
        message = data.get("message") or {}
        tool_calls = message.get("tool_calls") or []
        if not isinstance(tool_calls, list):
            tool_calls = []
        return ChatResult(
            text=str(message.get("content") or ""),
            model=str(data.get("model") or target),
            total_duration_ns=data.get("total_duration"),
            load_duration_ns=data.get("load_duration"),
            prompt_eval_count=data.get("prompt_eval_count"),
            eval_count=data.get("eval_count"),
            eval_duration_ns=data.get("eval_duration"),
            raw_final=data,
            tool_calls=tool_calls,
        )

    def stream_chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
        cancel_event: Event | None = None,
    ) -> Iterator[StreamEvent]:
        target = self.ensure_model(model)
        payload = self._chat_payload(messages, target, stream=True)
        try:
            started = _now()
            with self._client.stream("POST", "/api/chat", json=payload) as response:
                self._raise_for_status(response, target)
                first_token_at: float | None = None
                assembled: list[str] = []
                for line in response.iter_lines():
                    if cancel_event is not None and cancel_event.is_set():
                        break
                    event = _parse_stream_line(line, target)
                    if event is None:
                        continue
                    if event.content:
                        assembled.append(event.content)
                        if first_token_at is None:
                            first_token_at = _now()
                    if event.done and event.result is not None:
                        event.result.text = "".join(assembled)
                        if first_token_at is not None:
                            event.result.first_token_seconds = first_token_at - started
                    yield event
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Falha ao conversar com o Ollama: {exc}") from exc

    async def astream_chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str | None = None,
    ) -> AsyncIterator[StreamEvent]:
        target = self.ensure_model(model)
        payload = self._chat_payload(messages, target, stream=True)
        try:
            started = _now()
            async with self._async_client.stream("POST", "/api/chat", json=payload) as response:
                self._raise_for_status(response, target)
                first_token_at: float | None = None
                assembled: list[str] = []
                async for line in response.aiter_lines():
                    event = _parse_stream_line(line, target)
                    if event is None:
                        continue
                    if event.content:
                        assembled.append(event.content)
                        if first_token_at is None:
                            first_token_at = _now()
                    if event.done and event.result is not None:
                        event.result.text = "".join(assembled)
                        if first_token_at is not None:
                            event.result.first_token_seconds = first_token_at - started
                    yield event
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Falha ao conversar com o Ollama: {exc}") from exc

    def _chat_payload(
        self,
        messages: list[ChatMessage],
        model: str,
        *,
        stream: bool,
    ) -> dict[str, Any]:
        options: dict[str, Any] = {
            "temperature": self.settings.temperature,
            "num_ctx": self.settings.context_tokens,
        }
        if self.settings.gpu_layers is not None:
            options["num_gpu"] = self.settings.gpu_layers
        return {
            "model": model,
            "messages": [message.as_dict() for message in messages],
            "stream": stream,
            "think": False,
            "keep_alive": self.settings.keep_alive,
            "options": options,
        }

    def _get_json(self, path: str) -> dict[str, Any]:
        try:
            response = self._client.get(path)
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Ollama indisponível: {exc}") from exc
        self._raise_for_status(response, self.settings.model)
        data = response.json()
        if not isinstance(data, dict):
            raise LlmError("Resposta inválida do Ollama.")
        return data

    def _raise_for_status(self, response: httpx.Response, model: str) -> None:
        if response.status_code == 404:
            raise ModelNotFoundError(f"O modelo '{model}' não foi encontrado no Ollama.")
        if response.status_code >= 400:
            raise LlmError(f"Ollama retornou HTTP {response.status_code}: {response.text}")


@dataclass
class StreamEvent:
    content: str
    done: bool
    result: ChatResult | None = None


def _model_installed(target: str, available: list[str]) -> bool:
    for name in available:
        if name == target or name.startswith(f"{target}-") or name.startswith(f"{target}:"):
            return True
        if target.startswith(f"{name}-") or target == name.split(":")[0]:
            return True
    return False


def _parse_stream_line(line: str, model: str) -> StreamEvent | None:
    if not line:
        return None
    try:
        payload = json.loads(line)
    except json.JSONDecodeError as exc:
        raise LlmError(f"Chunk inválido do Ollama: {line}") from exc
    if payload.get("error"):
        raise LlmError(str(payload["error"]))
    message = payload.get("message") or {}
    content = str(message.get("content") or "")
    done = bool(payload.get("done"))
    result = None
    if done:
        result = ChatResult(
            text=content,
            model=str(payload.get("model") or model),
            total_duration_ns=payload.get("total_duration"),
            load_duration_ns=payload.get("load_duration"),
            prompt_eval_count=payload.get("prompt_eval_count"),
            eval_count=payload.get("eval_count"),
            eval_duration_ns=payload.get("eval_duration"),
            raw_final=payload,
        )
    return StreamEvent(content=content, done=done, result=result)


def _now() -> float:
    import time

    return time.perf_counter()
