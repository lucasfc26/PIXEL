"""Load PIXEL personality settings and the system prompt."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from infrastructure.configuration.loader import PROJECT_ROOT

DEFAULT_PERSONALITY_PATH = PROJECT_ROOT / "config" / "personality.yaml"


@dataclass(frozen=True)
class PersonalityProfile:
    name: str
    language: str
    tone: str
    formality: str
    humor: str
    verbosity: str
    system_prompt: str


def load_personality(path: str | Path | None = None) -> PersonalityProfile:
    personality_path = Path(path) if path else DEFAULT_PERSONALITY_PATH
    with personality_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    prompt_file = data.get("system_prompt_file", "prompts/system_ptbr.md")
    prompt_path = Path(prompt_file)
    if not prompt_path.is_absolute():
        prompt_path = PROJECT_ROOT / prompt_path
    system_prompt = prompt_path.read_text(encoding="utf-8").strip()
    if not system_prompt:
        raise ValueError(f"Prompt de sistema vazio: {prompt_path}")

    return PersonalityProfile(
        name=str(data.get("name", "PIXEL")),
        language=str(data.get("language", "pt-BR")),
        tone=str(data.get("tone", "natural")),
        formality=str(data.get("formality", "medium")),
        humor=str(data.get("humor", "light")),
        verbosity=str(data.get("verbosity", "adaptive")),
        system_prompt=system_prompt,
    )
