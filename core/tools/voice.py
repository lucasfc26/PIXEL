"""Switch between locally installed voices."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from infrastructure.configuration.loader import PixelSettings

_SUPERTONIC = "tts/supertonic-3"
_KOKORO = "tts/kokoro-82m-v1.0-onnx"

# O primeiro alias é o nome que o usuário fala; precisa ser fácil para o Whisper.
VOICE_CATALOG = {
    "supertonic-M2": {
        "aliases": ("paulista", "supertonic", "masculina", "masculino", "homem"),
        "path": _SUPERTONIC,
        "label": "Paulista",
    },
    "supertonic-M4": {"aliases": ("bruno",), "path": _SUPERTONIC, "label": "Bruno"},
    "supertonic-F2": {
        "aliases": ("julia", "júlia", "feminina", "feminino", "mulher"),
        "path": _SUPERTONIC,
        "label": "Júlia",
    },
    "supertonic-F4": {"aliases": ("marina",), "path": _SUPERTONIC, "label": "Marina"},
    "kokoro-pm_santa": {"aliases": ("santa",), "path": _KOKORO, "label": "Santa"},
    "pt_BR-faber-medium": {
        "aliases": ("faber",),
        "path": "piper/pt_BR-faber-medium.onnx",
        "label": "Faber",
    },
    "pt_BR-dii-high": {
        "aliases": ("dii",),
        "path": "piper/pt_BR-dii-high.onnx",
        "label": "Dii",
    },
}


class VoiceControl:
    def __init__(self, settings: PixelSettings) -> None:
        self.settings = settings
        self._reload: Callable[[], None] | None = None
        self._persist: Callable[[str], None] | None = None
        self._forget_device: Callable[[str], None] | None = None

    def bind(self, callback: Callable[[], None]) -> None:
        self._reload = callback

    def bind_persist(self, callback: Callable[[str], None]) -> None:
        self._persist = callback

    def bind_follow_windows(self, callback: Callable[[str], None]) -> None:
        self._forget_device = callback

    def follow_windows(self, key: str) -> None:
        """Forget a device fixed in the settings; the spoken choice wins."""
        setattr(self.settings.audio, key, None)
        if self._forget_device is not None:
            self._forget_device(key)

    def _path(self, meta: dict) -> Path:
        return Path(self.settings.app.models_dir) / meta["path"]

    def list_voices(self) -> list[dict[str, str]]:
        voices: list[dict[str, str]] = []
        for voice_id, meta in VOICE_CATALOG.items():
            if self._path(meta).exists():
                voices.append({"id": voice_id, "label": meta["label"]})
        return voices

    def resolve(self, name: str) -> str | None:
        needle = name.strip().lower()
        if needle in VOICE_CATALOG and self._path(VOICE_CATALOG[needle]).exists():
            return needle
        for voice_id, meta in VOICE_CATALOG.items():
            if needle in meta["aliases"] or needle in voice_id.lower() or needle in meta["label"].lower():
                if self._path(meta).exists():
                    return voice_id
        return None

    def set_voice(self, name: str) -> dict[str, str]:
        voice_id = self.resolve(name)
        if voice_id is None:
            raise FileNotFoundError(f"Não encontrei a voz instalada '{name}'.")
        meta = VOICE_CATALOG[voice_id]
        self.settings.tts.voice = voice_id
        self.settings.tts.model_path = str(self._path(meta))
        if self._reload is not None:
            self._reload()
        if self._persist is not None:
            self._persist(voice_id)
        return {"voice": voice_id, "label": meta["label"]}
