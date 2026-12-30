"""Provisional text interface for FASE 1."""

from __future__ import annotations

import sys

from ai.llm.errors import LlmError
from core.assistant.service import AssistantService
from infrastructure.monitoring.resources import capture_resources


HELP_TEXT = """Comandos:
  /ajuda     mostra esta ajuda
  /status    mostra RAM, VRAM e modelo
  /limpar    apaga o contexto da sessão
  /memorias  lista o que o PIXEL lembra
  /esquecer  apaga as memórias persistentes
  /sair      encerra o PIXEL
"""


def run_text_chat(assistant: AssistantService) -> int:
    name = assistant.personality.name
    print(f"{name} — conversa local por texto. Digite /ajuda para ver os comandos.")
    print(capture_resources().render())

    while True:
        try:
            user_text = input(f"\nVocê: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nPIXEL encerrado.")
            return 0

        if not user_text:
            continue
        if user_text in {"/sair", "/exit", "/quit"}:
            print("PIXEL encerrado.")
            return 0
        if user_text in {"/ajuda", "/help"}:
            print(HELP_TEXT)
            continue
        if user_text in {"/limpar", "/clear"}:
            assistant.session.clear()
            print("Contexto da sessão limpo.")
            continue
        if user_text in {"/status"}:
            print(f"Modelo: {assistant.settings.llm.model}")
            print(capture_resources().render())
            continue
        if user_text in {"/memorias", "/memórias"}:
            if assistant.memory is None:
                print("A memória persistente não está ativa.")
                continue
            records = assistant.memory.list_memories()
            if not records:
                print("Ainda não há memórias persistentes.")
            for record in records:
                print(f"- [{record.id}] {record.content}")
            continue
        if user_text in {"/esquecer"}:
            if assistant.memory is None:
                print("A memória persistente não está ativa.")
                continue
            for record in assistant.memory.list_memories():
                assistant.memory.delete_memory(record.id)
            print("Memórias persistentes apagadas.")
            continue

        print(f"{name}: ", end="", flush=True)
        try:
            for event in assistant.stream_reply(user_text):
                if event.content:
                    print(event.content, end="", flush=True)
            print()
        except LlmError as exc:
            print(f"\nNão consegui responder: {exc}", file=sys.stderr)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
