"""Extract durable facts from a conversation turn."""

from __future__ import annotations

import json
import logging
import re

from ai.llm.client import ChatMessage, OllamaClient

logger = logging.getLogger(__name__)

EXTRACT_PROMPT = """Extraia apenas fatos duradouros e úteis da conversa.
Ignore cumprimentos, testes de microfone e pedidos passageiros.
Responda somente com JSON neste formato:
{"facts": ["fato 1", "fato 2"]}
Se não houver fato útil, responda {"facts": []}.
"""


def extract_facts(client: OllamaClient, user_text: str, assistant_text: str) -> list[str]:
    messages = [
        ChatMessage(role="system", content=EXTRACT_PROMPT),
        ChatMessage(
            role="user",
            content=f"Usuário: {user_text}\nPIXEL: {assistant_text}",
        ),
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
    return [fact for fact in cleaned if _keep_fact(fact)]


def _keep_fact(fact: str) -> bool:
    lowered = fact.lower()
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
        "autorizado a consultar",
        "trocar a voz conforme",
    )
    return not any(token in lowered for token in blocked)
