"""Measure local LLM latency, throughput, RAM and VRAM."""

from __future__ import annotations

import json
import time
from pathlib import Path

from ai.llm.client import ChatMessage, OllamaClient
from core.personality.loader import load_personality
from infrastructure.configuration.loader import PROJECT_ROOT, load_settings
from infrastructure.monitoring.resources import capture_resources


PROMPT = "Responda em uma frase: o que é o PIXEL?"


def main() -> int:
    settings = load_settings()
    personality = load_personality()
    client = OllamaClient(settings.llm)
    try:
        before = capture_resources()
        started = time.perf_counter()
        result = client.chat(
            [
                ChatMessage(role="system", content=personality.system_prompt),
                ChatMessage(role="user", content=PROMPT),
            ]
        )
        elapsed = time.perf_counter() - started
        after = capture_resources()
    finally:
        client.close()

    report = {
        "model": result.model,
        "prompt": PROMPT,
        "response": result.text,
        "elapsed_seconds": round(elapsed, 3),
        "first_token_seconds": result.first_token_seconds,
        "eval_count": result.eval_count,
        "tokens_per_second": None
        if result.tokens_per_second is None
        else round(result.tokens_per_second, 2),
        "resources_before": before.__dict__,
        "resources_after": after.__dict__,
    }
    output_dir = PROJECT_ROOT / "data" / "logs"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "fase1_benchmark.json"
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("PIXEL — medição da FASE 1")
    print(f"Modelo: {result.model}")
    print(f"Tempo total: {elapsed:.2f}s")
    if result.first_token_seconds is not None:
        print(f"Primeiro token: {result.first_token_seconds:.3f}s")
    if result.tokens_per_second is not None:
        print(f"Velocidade: {result.tokens_per_second:.2f} tokens/s")
    print(f"Antes:  {before.render()}")
    print(f"Depois: {after.render()}")
    print(f"Resposta: {result.text}")
    print(f"Relatório: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
