"""Local LLM client for Ollama."""

from ai.llm.client import ChatMessage, ChatResult, OllamaClient
from ai.llm.errors import LlmError, ModelNotFoundError, OllamaUnavailableError

__all__ = [
    "ChatMessage",
    "ChatResult",
    "LlmError",
    "ModelNotFoundError",
    "OllamaClient",
    "OllamaUnavailableError",
]
