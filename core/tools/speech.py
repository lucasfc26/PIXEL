"""Turn real tool results into short spoken answers, without asking the LLM.

The answer comes from the result, so PIXEL cannot claim an action that failed,
and simple commands do not wait for a generation.
"""

from __future__ import annotations

import re

from core.tools.intent import normalize
from core.tools.types import ToolResult

FEMININE_APPS = {"calculadora"}
PLURAL_FEMININE_APPS = {"configurações"}


# "Vou abrir", "já fechei": só vale quando uma ferramenta confirmou.
_ACTION_CLAIM = re.compile(
    r"\b(?:abri|fechei|pesquisei|acessei|troquei|(?:vou|ja vou) (?:te )?(?:abrir|fechar|pesquisar|acessar|trocar|mudar"
    r"|tentar (?:abrir|fechar|acessar|de novo)|dar uma (?:checada|olhada))|abrindo|fechando|pesquisando|acessando"
    r"|(?:fechad|abert)[oa] a (?:calculadora|janela|pagina)|deixei (?:ela|ele|isso) (?:abert|fechad)[oa]"
    r"|aqui esta o navegador)\b"
)
UNABLE = "Eita, agora eu não fiz nada. Me pede direto que eu tento: abre, fecha ou pesquisa, e o nome."


def claims_action(sentence: str) -> bool:
    return _ACTION_CLAIM.search(normalize(sentence)) is not None


def spoken_result(result: ToolResult, question: str = "") -> str:
    """Return the sentence to speak, or an empty string when the LLM should phrase it."""
    if result.needs_confirmation:
        return _confirmation(result)
    handler = _HANDLERS.get(result.tool)
    if handler is None:
        return ""
    if not result.ok:
        return f"Não rolou, Mestre. {result.error or 'A ferramenta falhou.'}"
    return handler(result.data, question)


def app_label(name: str) -> str:
    lowered = name.strip().lower()
    if lowered in PLURAL_FEMININE_APPS:
        return f"as {lowered}"
    if lowered in FEMININE_APPS:
        return f"a {lowered}"
    return f"o {name.strip()}"


def _confirmation(result: ToolResult) -> str:
    arguments = result.data.get("arguments") or {}
    if result.tool == "close_application":
        return f"Fecho {app_label(str(arguments.get('name', 'aplicativo')))}, Mestre?"
    if result.tool == "organize_file":
        return f"Movo {arguments.get('source')} para {arguments.get('destination')}, Mestre?"
    return result.summary


def _opened(data: dict, _question: str) -> str:
    return f"Pronto, abri {app_label(str(data.get('opened', 'aplicativo')))}."


def _closed(data: dict, _question: str) -> str:
    return f"Fechei {app_label(str(data.get('name', 'aplicativo')))}."


def _searched(data: dict, _question: str) -> str:
    place = "no YouTube" if data.get("site") == "youtube" else "no navegador"
    return f"Abri a pesquisa por {data.get('query')} {place}."


def _website(data: dict, _question: str) -> str:
    return f"Abri o {data.get('address')}."


def _device(data: dict, _question: str) -> str:
    return f"Pronto, agora é {' e '.join(data.get('devices') or [])}."


def _reminded(data: dict, _question: str) -> str:
    # Ainda não existe alarme: prometer um aviso seria mentira.
    return f"Anotei: {data.get('text')}. Só que eu ainda não aviso na hora, então me pergunta dos lembretes depois."


def _voice(data: dict, _question: str) -> str:
    return f"Pronto, agora é a voz {data.get('label')}. Gostou?"


def _volume(data: dict, _question: str) -> str:
    if data.get("muted"):
        return "O som está no mudo."
    return f"Volume em {data.get('percent')}%."


def _system(data: dict, question: str) -> str:
    asked = set(normalize(question).split())
    parts: list[str] = []
    if asked & {"gpu", "vram", "placa", "temperatura"}:
        if data.get("vram_used_mb") is not None and data.get("vram_total_mb") is not None:
            parts.append(f"a placa usa {_gb(data['vram_used_mb'])} de {_gb(data['vram_total_mb'])} GB de VRAM")
        if data.get("gpu_temperature_c") is not None:
            parts.append(f"ela está a {float(data['gpu_temperature_c']):.0f} graus")
    if asked & {"cpu", "processador"} and data.get("cpu_percent") is not None:
        parts.append(f"a CPU está em {data['cpu_percent']}%")
    if "disco" in asked and data.get("disk_free_gb") is not None:
        parts.append(f"tem {data['disk_free_gb']} GB livres no disco")
    if (not parts or asked & {"ram", "memoria"}) and data.get("ram_used_mb") is not None:
        parts.insert(0, f"são {_gb(data['ram_used_mb'])} de {_gb(data['ram_total_mb'])} GB de RAM em uso")
    if not parts:
        return "Não consegui ler o estado do computador agora."
    sentence = ", ".join(parts[:-1]) + " e " + parts[-1] if len(parts) > 1 else parts[0]
    return sentence[0].upper() + sentence[1:] + "."


def _gb(megabytes: object) -> float:
    return round(float(str(megabytes)) / 1024, 1)


_HANDLERS = {
    "open_application": _opened,
    "close_application": _closed,
    "web_search": _searched,
    "open_website": _website,
    "set_audio_device": _device,
    "add_reminder": _reminded,
    "set_voice": _voice,
    "get_volume": _volume,
    "set_volume": _volume,
    "change_volume": _volume,
    "mute_audio": _volume,
    "get_system_status": _system,
}
