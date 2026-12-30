"""Detect when a user utterance likely needs a Windows tool."""

from __future__ import annotations

HINTS = (
    "ram",
    "cpu",
    "gpu",
    "vram",
    "disco",
    "processo",
    "volume",
    "áudio",
    "audio",
    "som",
    "abre",
    "abrir",
    "fecha",
    "fechar",
    "arquivo",
    "pasta",
    "nota",
    "lembrete",
    "tarefa",
    "temperatura",
    "silencia",
    "aplicativo",
    "programa",
    "bloco de notas",
    "calculadora",
    "histórico",
    "historico",
    "memória do computador",
    "uso de memória",
)


def looks_like_tool_request(text: str) -> bool:
    lowered = text.lower()
    return any(hint in lowered for hint in HINTS)


def confirmation_reply(text: str) -> str | None:
    lowered = text.strip().lower()
    if lowered in {"sim", "pode", "confirmo", "autorizado", "pode sim", "ok", "yes"}:
        return "yes"
    if lowered in {"não", "nao", "cancela", "cancelar", "não pode", "nao pode"}:
        return "no"
    return None
