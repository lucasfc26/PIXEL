"""LLM runtime errors."""

from __future__ import annotations


class LlmError(Exception):
    """Base error for local LLM operations."""


class OllamaUnavailableError(LlmError):
    """Raised when the Ollama runtime cannot be reached on localhost."""


class ModelNotFoundError(LlmError):
    """Raised when the configured model is not available locally."""
