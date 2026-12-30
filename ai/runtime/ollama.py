"""Locate and probe the local Ollama runtime."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import httpx


def find_ollama_executable() -> Path | None:
    discovered = shutil.which("ollama")
    if discovered:
        return Path(discovered)

    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "Ollama" / "ollama.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def ollama_is_running(base_url: str = "http://127.0.0.1:11434") -> bool:
    try:
        response = httpx.get(f"{base_url}/api/tags", timeout=3.0)
        return response.status_code == 200
    except httpx.HTTPError:
        return False
