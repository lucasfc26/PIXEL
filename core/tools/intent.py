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
    "calculador",
    "memória",
    "memoria",
    "sistema",
    "voz",
    "faber",
    "dii",
    "histórico",
    "historico",
    "memória do computador",
    "uso de memória",
)


def looks_like_tool_request(text: str) -> bool:
    lowered = text.lower()
    return any(hint in lowered for hint in HINTS)


def direct_intent(text: str) -> tuple[str, dict] | None:
    """Map clear spoken commands to a registered tool, without waiting for the LLM."""
    lowered = text.lower()
    wants_open = any(word in lowered for word in ("abre", "abrir", "abra", "abre pra", "abre para"))
    if "calculadora" in lowered or "calculador" in lowered or "calculator" in lowered:
        return "open_application", {"name": "calculadora"}
    if any(token in lowered for token in ("faber", "voz masculina", "voz do homem")):
        return "set_voice", {"name": "faber"}
    if any(token in lowered for token in ("dii", "voz feminina", "voz de mulher")):
        return "set_voice", {"name": "dii"}
    if wants_open and ("bloco de notas" in lowered or "notepad" in lowered):
        return "open_application", {"name": "bloco de notas"}
    if wants_open and "paint" in lowered:
        return "open_application", {"name": "paint"}
    if wants_open and ("explorador" in lowered or "explorer" in lowered):
        return "open_application", {"name": "explorador"}
    if any(
        token in lowered
        for token in (
            "ram",
            "cpu",
            "gpu",
            "vram",
            "disco",
            "temperatura",
            "memória ram",
            "memoria ram",
            "memória do sistema",
            "memoria do sistema",
            "quantidade de memória",
            "quantidade de memoria",
        )
    ) or (
        "sistema" in lowered
        and any(token in lowered for token in ("quantidade", "quanto", "uso", "usando", "gb", "memór", "memoria"))
    ) or (
        any(token in lowered for token in ("gb", "gigas"))
        and any(token in lowered for token in ("uso", "usando", "memór", "memoria", "ram"))
    ):
        return "get_system_status", {}
    if "volume" in lowered or "som" in lowered:
        if any(word in lowered for word in ("aumenta", "sobe", "mais alto", "mais alto")):
            return "change_volume", {"delta": 10}
        if any(word in lowered for word in ("diminui", "abaixa", "mais baixo")):
            return "change_volume", {"delta": -10}
        if "mudo" in lowered or "silencia" in lowered:
            return "mute_audio", {"muted": True}
        return "get_volume", {}
    return None


def confirmation_reply(text: str) -> str | None:
    lowered = text.strip().lower()
    if lowered in {"sim", "pode", "confirmo", "autorizado", "pode sim", "ok", "yes"}:
        return "yes"
    if lowered in {"não", "nao", "cancela", "cancelar", "não pode", "nao pode"}:
        return "no"
    return None
