"""Register the FASE 5 Windows tools."""

from __future__ import annotations

from typing import Any

from core.memory.service import MemoryService
from core.tools.registry import ToolRegistry
from core.tools.types import PermissionLevel, ToolParameter, ToolResult, ToolSpec
from core.tools.voice import VoiceControl
from integrations.windows.applications.manager import (
    close_application,
    list_installed_apps,
    locate_executable,
    open_application,
)
from integrations.windows.audio.endpoints import INPUT, OUTPUT, set_default_endpoint
from integrations.windows.audio.volume import (
    change_volume,
    get_volume,
    list_audio_devices,
    set_mute,
    set_volume,
)
from integrations.windows.files.sandbox import (
    create_note,
    list_directory,
    organize_file,
    read_text_file,
    search_files,
)
from integrations.windows.browser import BROWSERS, SEARCH_SITES, open_web_search, open_website
from integrations.windows.productivity.store import add_reminder, add_task, list_reminders, list_tasks
from integrations.windows.system.monitor import list_processes, system_status


def build_default_registry(
    memory: MemoryService | None = None,
    voice: VoiceControl | None = None,
) -> ToolRegistry:
    registry = ToolRegistry()
    for spec in _specs(memory, voice):
        registry.register(spec)
    return registry


def _specs(memory: MemoryService | None, voice: VoiceControl | None = None) -> list[ToolSpec]:
    favorite_sites = voice.settings.web.favorite_sites if voice is not None else []
    return [
        ToolSpec(
            name="get_system_status",
            description="Consulta CPU, RAM, GPU, VRAM, disco e temperatura da GPU.",
            category="system",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=8,
            parameters=(),
            handler=lambda _args: _system_result(),
        ),
        ToolSpec(
            name="list_processes",
            description="Lista processos em execução, com filtro opcional pelo nome.",
            category="system",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=6,
            parameters=(
                ToolParameter("query", "string", "Filtro pelo nome do processo."),
                ToolParameter("limit", "integer", "Quantidade máxima de processos."),
            ),
            handler=lambda args: _ok(
                "list_processes",
                {"processes": list_processes(int(args.get("limit") or 15), str(args.get("query") or ""))},
                "Processos consultados.",
            ),
        ),
        ToolSpec(
            name="get_volume",
            description="Consulta o volume e o estado de mudo da saída padrão.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=5,
            parameters=(),
            handler=lambda _args: _volume_result("get_volume"),
        ),
        ToolSpec(
            name="set_volume",
            description="Define o volume da saída padrão entre 0 e 100.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=5,
            parameters=(ToolParameter("percent", "integer", "Volume de 0 a 100.", required=True),),
            handler=lambda args: _ok("set_volume", set_volume(int(args["percent"])), "Volume ajustado."),
        ),
        ToolSpec(
            name="change_volume",
            description="Aumenta ou diminui o volume. Use delta positivo ou negativo.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=5,
            parameters=(ToolParameter("delta", "integer", "Variação em pontos percentuais.", required=True),),
            handler=lambda args: _ok("change_volume", change_volume(int(args["delta"])), "Volume ajustado."),
        ),
        ToolSpec(
            name="mute_audio",
            description="Silencia ou reativa o áudio da saída padrão.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=5,
            parameters=(ToolParameter("muted", "boolean", "True para silenciar.", required=True),),
            handler=lambda args: _ok("mute_audio", set_mute(bool(args["muted"])), "Áudio atualizado."),
        ),
        ToolSpec(
            name="list_audio_devices",
            description="Lista microfones e saídas de áudio disponíveis.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=5,
            parameters=(),
            handler=lambda _args: _ok("list_audio_devices", list_audio_devices(), "Dispositivos listados."),
        ),
        ToolSpec(
            name="list_installed_apps",
            description="Consulta aplicativos instalados, com filtro opcional.",
            category="applications",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=10,
            parameters=(
                ToolParameter("query", "string", "Filtro pelo nome do aplicativo."),
                ToolParameter("limit", "integer", "Quantidade máxima."),
            ),
            handler=lambda args: _ok(
                "list_installed_apps",
                {"apps": list_installed_apps(int(args.get("limit") or 20), str(args.get("query") or ""))},
                "Aplicativos consultados.",
            ),
        ),
        ToolSpec(
            name="locate_application",
            description="Localiza o executável ou atalho de um aplicativo.",
            category="applications",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=8,
            parameters=(ToolParameter("name", "string", "Nome do aplicativo.", required=True),),
            handler=lambda args: _locate(str(args["name"])),
        ),
        ToolSpec(
            name="open_application",
            description="Abre um aplicativo autorizado pelo nome.",
            category="applications",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=8,
            parameters=(ToolParameter("name", "string", "Nome do aplicativo.", required=True),),
            handler=lambda args: _ok("open_application", open_application(str(args["name"])), "Aplicativo aberto."),
        ),
        ToolSpec(
            name="close_application",
            description="Fecha as janelas de um aplicativo. Exige confirmação.",
            category="applications",
            permission=PermissionLevel.CONFIRMATION,
            timeout_seconds=8,
            parameters=(ToolParameter("name", "string", "Nome do aplicativo.", required=True),),
            handler=lambda args: _ok("close_application", close_application(str(args["name"])), "Aplicativo encerrado."),
        ),
        ToolSpec(
            name="web_search",
            description="Abre uma pesquisa no navegador do usuário. Use só quando ele pedir para pesquisar.",
            category="applications",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=6,
            parameters=(
                ToolParameter("query", "string", "O que pesquisar.", required=True),
                ToolParameter("site", "string", "Onde pesquisar.", enum=tuple(SEARCH_SITES)),
                ToolParameter("browser", "string", "Navegador, se o usuário disser qual.", enum=BROWSERS),
            ),
            handler=lambda args: _ok(
                "web_search",
                open_web_search(str(args["query"]), str(args.get("site") or "google"), args.get("browser")),
                "Pesquisa aberta no navegador. O PIXEL não lê os resultados.",
            ),
        ),
        ToolSpec(
            name="open_website",
            description="Abre no navegador um site que o usuário disse pelo endereço, como exemplo.com.br.",
            category="applications",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=6,
            parameters=(
                ToolParameter("address", "string", "Endereço do site.", required=True),
                ToolParameter("browser", "string", "Navegador, se o usuário disser qual.", enum=BROWSERS),
            ),
            handler=lambda args: _ok(
                "open_website",
                open_website(str(args["address"]), args.get("browser"), favorite_sites),
                "Site aberto no navegador.",
            ),
        ),
        ToolSpec(
            name="set_audio_device",
            description="Troca o microfone ou o fone padrão do Windows, quando o usuário pedir.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=8,
            parameters=(
                ToolParameter("kind", "string", "O que trocar.", required=True, enum=("microfone", "fone", "ambos")),
                ToolParameter("name", "string", "Parte do nome do aparelho, como USB.", required=True),
            ),
            handler=lambda args: _set_audio_device(voice, str(args["kind"]), str(args["name"])),
        ),
        ToolSpec(
            name="list_directory",
            description="Lista uma pasta autorizada.",
            category="files",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=6,
            parameters=(
                ToolParameter("path", "string", "Pasta autorizada.", required=True),
                ToolParameter("limit", "integer", "Quantidade máxima de itens."),
            ),
            handler=lambda args: _ok(
                "list_directory",
                {"items": list_directory(str(args["path"]), int(args.get("limit") or 40))},
                "Pasta listada.",
            ),
        ),
        ToolSpec(
            name="search_files",
            description="Pesquisa arquivos nas pastas autorizadas.",
            category="files",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=12,
            parameters=(
                ToolParameter("query", "string", "Trecho do nome do arquivo.", required=True),
                ToolParameter("limit", "integer", "Quantidade máxima."),
            ),
            handler=lambda args: _ok(
                "search_files",
                {"files": search_files(str(args["query"]), int(args.get("limit") or 20))},
                "Busca concluída.",
            ),
        ),
        ToolSpec(
            name="read_text_file",
            description="Lê um arquivo de texto em pasta autorizada.",
            category="files",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=6,
            parameters=(ToolParameter("path", "string", "Caminho do arquivo.", required=True),),
            handler=lambda args: _ok("read_text_file", read_text_file(str(args["path"])), "Arquivo lido."),
        ),
        ToolSpec(
            name="create_note",
            description="Cria uma nota local em data/notes.",
            category="productivity",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=5,
            parameters=(
                ToolParameter("title", "string", "Título da nota.", required=True),
                ToolParameter("content", "string", "Conteúdo da nota.", required=True),
            ),
            handler=lambda args: _ok(
                "create_note",
                create_note(str(args["title"]), str(args["content"])),
                "Nota criada.",
            ),
        ),
        ToolSpec(
            name="organize_file",
            description="Move um arquivo entre pastas autorizadas. Exige confirmação.",
            category="files",
            permission=PermissionLevel.CONFIRMATION,
            timeout_seconds=8,
            parameters=(
                ToolParameter("source", "string", "Arquivo de origem.", required=True),
                ToolParameter("destination", "string", "Destino autorizado.", required=True),
            ),
            handler=lambda args: _ok(
                "organize_file",
                organize_file(str(args["source"]), str(args["destination"])),
                "Arquivo organizado.",
            ),
        ),
        ToolSpec(
            name="list_tasks",
            description="Consulta as tarefas locais.",
            category="productivity",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=4,
            parameters=(),
            handler=lambda _args: _ok("list_tasks", {"tasks": list_tasks()}, "Tarefas consultadas."),
        ),
        ToolSpec(
            name="add_task",
            description="Cria uma tarefa local.",
            category="productivity",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=4,
            parameters=(ToolParameter("title", "string", "Título da tarefa.", required=True),),
            handler=lambda args: _ok("add_task", add_task(str(args["title"])), "Tarefa criada."),
        ),
        ToolSpec(
            name="list_reminders",
            description="Consulta lembretes locais.",
            category="productivity",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=4,
            parameters=(),
            handler=lambda _args: _ok("list_reminders", {"reminders": list_reminders()}, "Lembretes consultados."),
        ),
        ToolSpec(
            name="add_reminder",
            description="Cria um lembrete local.",
            category="productivity",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=4,
            parameters=(
                ToolParameter("text", "string", "Texto do lembrete.", required=True),
                ToolParameter("when", "string", "Quando lembrar, em texto livre."),
            ),
            handler=lambda args: _ok(
                "add_reminder",
                add_reminder(str(args["text"]), str(args.get("when") or "")),
                "Lembrete criado.",
            ),
        ),
        ToolSpec(
            name="list_history",
            description="Consulta o histórico recente da conversa.",
            category="productivity",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=4,
            parameters=(),
            handler=lambda _args: _history(memory),
        ),
        ToolSpec(
            name="list_voices",
            description="Lista as vozes Piper instaladas neste computador.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=3,
            parameters=(),
            handler=lambda _args: _voices(voice),
        ),
        ToolSpec(
            name="set_voice",
            description="Troca a voz do PIXEL entre as vozes já instaladas, como Paulista, Bruno, Júlia, Marina ou Santa.",
            category="audio",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=8,
            parameters=(ToolParameter("name", "string", "Nome da voz: paulista, bruno, julia, marina, santa, faber, dii, masculina ou feminina.", required=True),),
            handler=lambda args: _set_voice(voice, str(args["name"])),
        ),
        ToolSpec(
            name="run_shell",
            description="Execução irrestrita de comandos. Sempre bloqueada.",
            category="terminal",
            permission=PermissionLevel.BLOCKED,
            timeout_seconds=1,
            parameters=(ToolParameter("command", "string", "Comando.", required=True),),
            handler=lambda _args: ToolResult(ok=False, tool="run_shell", error="Comandos irrestritos estão bloqueados."),
        ),
    ]


def _ok(tool: str, data: dict[str, Any], summary: str) -> ToolResult:
    return ToolResult(ok=True, tool=tool, data=data, summary=summary)


def _locate(name: str) -> ToolResult:
    target = locate_executable(name)
    if not target:
        return ToolResult(ok=False, tool="locate_application", error=f"Não encontrei '{name}'.")
    return ToolResult(ok=True, tool="locate_application", data={"target": target}, summary=f"Encontrei {target}.")


def _voices(voice: VoiceControl | None) -> ToolResult:
    if voice is None:
        return ToolResult(ok=False, tool="list_voices", error="Controle de voz indisponível.")
    items = voice.list_voices()
    return ToolResult(ok=True, tool="list_voices", data={"voices": items}, summary="Vozes instaladas consultadas.")


def _set_voice(voice: VoiceControl | None, name: str) -> ToolResult:
    if voice is None:
        return ToolResult(ok=False, tool="set_voice", error="Controle de voz indisponível.")
    try:
        data = voice.set_voice(name)
    except FileNotFoundError as exc:
        return ToolResult(ok=False, tool="set_voice", error=str(exc))
    return ToolResult(ok=True, tool="set_voice", data=data, summary=f"Voz alterada para {data['label']}.")


def _set_audio_device(voice: VoiceControl | None, kind: str, name: str) -> ToolResult:
    flows = {"microfone": [(INPUT, "input_device")], "fone": [(OUTPUT, "output_device")]}
    flows["ambos"] = flows["microfone"] + flows["fone"]
    changed: list[str] = []
    for flow, setting in flows[kind]:
        changed.append(set_default_endpoint(flow, name)["device"])
        if voice is not None:
            voice.follow_windows(setting)
    return _ok("set_audio_device", {"kind": kind, "devices": changed}, "Dispositivo padrão trocado.")


def _history(memory: MemoryService | None) -> ToolResult:
    if memory is None:
        return ToolResult(ok=True, tool="list_history", data={"history": []}, summary="Ainda não há histórico.")
    history = [{"role": role, "content": content} for role, content in memory.recent_history()]
    return ToolResult(ok=True, tool="list_history", data={"history": history}, summary="Histórico consultado.")


def _system_result() -> ToolResult:
    data = system_status()
    return _ok("get_system_status", data, _system_summary(data))


def _volume_result(tool: str) -> ToolResult:
    data = get_volume()
    return _ok(tool, data, _volume_summary(data))


def _system_summary(data: dict[str, Any]) -> str:
    ram_used = data.get("ram_used_mb")
    ram_total = data.get("ram_total_mb")
    cpu = data.get("cpu_percent")
    gpu = data.get("gpu_name") or "GPU indisponível"
    used_gb = round(float(ram_used) / 1024, 1) if ram_used is not None else None
    total_gb = round(float(ram_total) / 1024, 1) if ram_total is not None else None
    return f"CPU {cpu}% | RAM {used_gb}/{total_gb} GB ({ram_used}/{ram_total} MB) | {gpu}"


def _volume_summary(data: dict[str, Any]) -> str:
    muted = "mudo" if data.get("muted") else "ativo"
    return f"Volume {data.get('percent')}% ({muted})."
