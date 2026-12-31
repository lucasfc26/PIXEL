"""Extract durable facts from a conversation turn."""

from __future__ import annotations

import json
import logging
import re

from ai.llm.client import ChatMessage, OllamaClient

logger = logging.getLogger(__name__)

EXTRACT_PROMPT = """Extraia só fatos duradouros sobre o usuário, ditos por ele: nome, gostos, trabalho, projetos, família, rotina.
Ignore cumprimentos, piadas, xingamentos, testes, pedidos e o estado do computador.
A fala vem de reconhecimento de voz: se estiver confusa, não extraia nada.
Escreva cada fato em uma frase curta, começando com "O usuário".
Responda somente com JSON neste formato:
{"facts": ["O usuário ..."]}
Se não houver fato útil, responda {"facts": []}.
"""

# Sem uma destas palavras a fala não é sobre a vida do usuário, e nem vale chamar o LLM.
_PERSONAL = re.compile(
    r"\b(meu|minha|meus|minhas|gosto|adoro|odeio|prefiro|moro|trabalho|estudo|nasci|sou|tenho|me chamo|namoro)\b",
    re.IGNORECASE,
)
_READING = re.compile(r"\d+([.,]\d+)?\s*(%|°|gb\b|mb\b|graus)", re.IGNORECASE)


def may_contain_fact(user_text: str) -> bool:
    return len(user_text.split()) >= 4 and _PERSONAL.search(user_text) is not None


def extract_facts(client: OllamaClient, user_text: str) -> list[str]:
    messages = [
        ChatMessage(role="system", content=EXTRACT_PROMPT),
        ChatMessage(role="user", content=f"Fala do usuário: {user_text}"),
    ]
    try:
        result = client.chat(messages)
    except Exception:
        logger.exception("Falha ao extrair fatos da conversa")
        return []
    return parse_facts(result.text)


def parse_facts(raw: str) -> list[str]:
    payload = raw.strip()
    match = re.search(r"\{.*\}", payload, re.DOTALL)
    if match:
        payload = match.group(0)
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        return []
    facts = data.get("facts") if isinstance(data, dict) else None
    if not isinstance(facts, list):
        return []
    cleaned: list[str] = []
    for item in facts:
        text = " ".join(str(item).split()).strip()
        if len(text) >= 4:
            cleaned.append(text)
    return [fact for fact in cleaned if is_durable_fact(fact)]


def is_durable_fact(fact: str) -> bool:
    """Reject machine readings and notes about PIXEL itself."""
    lowered = fact.lower()
    if _READING.search(lowered):
        return False
    blocked = (
        ".exe",
        "processo",
        "consumo de ram",
        "memória ram",
        "memoria ram",
        "dentro do normal",
        "gb de ram",
        "total de memória",
        "total de memoria",
        "gb de ram total",
        "gb em uso",
        "gb estão",
        "gb estao",
        "memória em uso",
        "memoria em uso",
        "memória livre",
        "memoria livre",
        "voz do faber",
        "voz do dii",
        "voz alterada",
        "voz foi alterada",
        "assistente se chama",
        "assistente chamado",
        "assistente pode",
        "assistente pessoal",
        "pixel entende",
        "pixel foi",
        "modelo está rodando",
        "autorizado a consultar",
        "trocar a voz conforme",
    )
    return not any(token in lowered for token in blocked)
