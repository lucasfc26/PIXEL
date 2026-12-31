"""PIXEL application entry point."""

from __future__ import annotations

import argparse
import sys

from ai.llm.client import OllamaClient
from ai.llm.errors import LlmError
from core.assistant.service import AssistantService
from core.memory.service import MemoryService
from core.personality.loader import load_personality
from core.tools.catalog import build_default_registry
from core.tools.voice import VoiceControl
from desktop.cli import run_text_chat
from desktop.voice_cli import run_voice_chat
from infrastructure.configuration.loader import load_settings
from infrastructure.logging.setup import configure_logging
from infrastructure.monitoring.environment import collect_environment_report

CONSOLE_FLAGS = {"--diagnose", "--chat", "--voice"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pixel",
        description="PIXEL — assistente pessoal local.",
    )
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help="Analisa o ambiente local e imprime o relatório de diagnóstico.",
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Abre a interface provisória de texto.",
    )
    parser.add_argument(
        "--voice",
        action="store_true",
        help="Abre a conversa por voz no terminal.",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Caminho opcional para settings.yaml.",
    )
    return parser


def _attach_console_if_needed(argv: list[str] | None) -> None:
    if not getattr(sys, "frozen", False):
        return
    flags = set(argv or sys.argv[1:])
    if not CONSOLE_FLAGS.intersection(flags):
        return
    try:
        import ctypes

        ctypes.windll.kernel32.AttachConsole(-1)
        sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
        sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")
    except OSError:
        return


def _report_failure(message: str) -> None:
    """The windowed executable has no console, so a printed error would vanish."""
    if getattr(sys, "frozen", False) and not CONSOLE_FLAGS.intersection(sys.argv[1:]):
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "PIXEL", 0x10)
        return
    print(message, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    _attach_console_if_needed(argv)
    args = build_parser().parse_args(argv)
    settings = load_settings(args.config)
    configure_logging(settings.logging.level)

    if args.diagnose:
        report = collect_environment_report()
        print(report.render())
        return 0 if report.ready_for_phase_1 else 2

    personality = load_personality()
    client = OllamaClient(settings.llm)
    try:
        client.ensure_model()
        memory = MemoryService(settings.memory, client)
        voice = VoiceControl(settings)
        tools = build_default_registry(memory, voice)
        assistant = AssistantService(settings, personality, client, memory=memory, tools=tools)
        assistant.voice_control = voice
        if args.chat and not args.voice:
            return run_text_chat(assistant)
        if args.voice:
            return run_voice_chat(settings, assistant)
        from desktop.app import run_desktop

        return run_desktop(settings, assistant)
    except LlmError as exc:
        _report_failure(
            f"PIXEL não pôde iniciar a conversa: {exc}\n\n"
            "Confira se o Ollama está aberto e se os modelos foram baixados."
        )
        return 2
    except FileNotFoundError as exc:
        _report_failure(f"PIXEL não encontrou um modelo local: {exc}")
        return 2
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
