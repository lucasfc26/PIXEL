"""Switch between locally installed Piper voices."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from infrastructure.configuration.loader import PixelSettings

VOICE_CATALOG = {
    "pt_BR-faber-medium": {
        "aliases": ("faber", "masculina", "masculino", "homem"),
        "path": "E:/PIXEL-models/piper/pt_BR-faber-medium.onnx",
        "label": "Faber masculina",
    },
    "pt_BR-dii-high": {
        "aliases": ("dii", "feminina", "feminino", "mulher"),
        "path": "E:/PIXEL-models/piper/pt_BR-dii-high.onnx",
        "label": "Dii feminina",
    },
}


class VoiceControl:
    def __init__(self, settings: PixelSettings) -> None:
        self.settings = settings
        self._reload: Callable[[], None] | None = None
        self._persist: Callable[[str], None] | None = None

    def bind(self, callback: Callable[[], None]) -> None:
        self._reload = callback

    def bind_persist(self, callback: Callable[[str], None]) -> None:
        self._persist = callback

    def list_voices(self) -> list[dict[str, str]]:
        voices: list[dict[str, str]] = []
        for voice_id, meta in VOICE_CATALOG.items():
            if Path(meta["path"]).exists():
                voices.append({"id": voice_id, "label": meta["label"]})
        return voices

    def resolve(self, name: str) -> str | None:
        needle = name.strip().lower()
        if needle in VOICE_CATALOG and Path(VOICE_CATALOG[needle]["path"]).exists():
            return needle
        for voice_id, meta in VOICE_CATALOG.items():
            if needle in meta["aliases"] or needle in voice_id.lower() or needle in meta["label"].lower():
                if Path(meta["path"]).exists():
                    return voice_id
        return None

    def set_voice(self, name: str) -> dict[str, str]:
        voice_id = self.resolve(name)
        if voice_id is None:
            raise FileNotFoundError(f"Não encontrei a voz instalada '{name}'.")
        meta = VOICE_CATALOG[voice_id]
        self.settings.tts.voice = voice_id
        self.settings.tts.model_path = meta["path"]
        if self._reload is not None:
            self._reload()
        if self._persist is not None:
            self._persist(voice_id)
        return {"voice": voice_id, "label": meta["label"]}
