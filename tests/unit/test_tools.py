from pathlib import Path

from core.tools.catalog import build_default_registry
from core.tools.intent import confirmation_reply, direct_intent, looks_like_tool_request
from core.tools.registry import ToolRegistry
from core.tools.types import PermissionLevel, ToolParameter, ToolResult, ToolSpec
from integrations.windows.files.sandbox import resolve_authorized
from integrations.windows.system.monitor import list_processes, system_status


def test_registry_validates_and_blocks_shell() -> None:
    registry = build_default_registry()
    blocked = registry.execute("run_shell", {"command": "dir"})
    assert blocked.ok is False
    missing = registry.execute("set_volume", {})
    assert missing.ok is False
    unknown = registry.execute("set_volume", {"percent": 10, "extra": 1})
    assert unknown.ok is False


def test_confirmation_required_before_closing_app() -> None:
    registry = build_default_registry()
    result = registry.execute("close_application", {"name": "notepad"})
    assert result.needs_confirmation is True
    assert result.ok is False


def test_system_status_returns_real_numbers() -> None:
    data = system_status()
    assert data["ram_total_mb"] is None or data["ram_total_mb"] > 0
    assert data["disk_total_gb"] > 0
    processes = list_processes(limit=5)
    assert processes
    assert "pid" in processes[0]


def test_file_sandbox_rejects_outside_paths(tmp_path: Path) -> None:
    try:
        resolve_authorized(str(tmp_path / "secret.txt"))
        raised = False
    except PermissionError:
        raised = True
    assert raised


def test_tool_intent_and_confirmation_words() -> None:
    assert looks_like_tool_request("Quanto de RAM está em uso?")
    assert not looks_like_tool_request("Oi, tudo bem?")
    assert confirmation_reply("sim") == "yes"
    assert confirmation_reply("não") == "no"
    assert direct_intent("Abre para mim a calculadora.") == ("open_application", {"name": "calculadora"})
    assert direct_intent("É calculadora aí, cara.") == ("open_application", {"name": "calculadora"})
    assert direct_intent("para mim é calculador") == ("open_application", {"name": "calculadora"})
    assert direct_intent("que o de memória RAM está consumindo.") == ("get_system_status", {})
    assert direct_intent("Me passa aí a quantidade de berrando o sistema") == ("get_system_status", {})
    assert direct_intent("Eu quero que você use a voz do Faber de novo.") == ("set_voice", {"name": "faber"})
    from ai.stt.whisper_engine import _correct_transcript

    assert "memória" in _correct_transcript("Me passa aí a quantidade de berrando o sistema")


def test_custom_tool_timeout_and_types() -> None:
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="echo",
            description="eco",
            category="test",
            permission=PermissionLevel.AUTOMATIC,
            timeout_seconds=2,
            parameters=(ToolParameter("text", "string", "texto", required=True),),
            handler=lambda args: ToolResult(ok=True, tool="echo", data=args, summary=args["text"]),
        )
    )
    ok = registry.execute("echo", {"text": "PIXEL"})
    assert ok.ok is True
    bad = registry.execute("echo", {"text": 1})
    assert bad.ok is False
