"""Speak with whichever local voice is selected, and swap it at runtime."""

from __future__ import annotations

import logging
from typing import Protocol

import numpy as np

from ai.tts.neural_voices import KOKORO, SUPERTONIC, KokoroVoice, SupertonicVoice
from ai.tts.piper_engine import PiperEngine
from infrastructure.configuration.loader import TtsSettings

logger = logging.getLogger(__name__)


class Voice(Protocol):
    def synthesize(self, text: str) -> tuple[np.ndarray, int]: ...


class SpeechEngine:
    def __init__(self, settings: TtsSettings) -> None:
        self.settings = settings
        try:
            self._voice = _load(settings)
        except Exception:  # noqa: BLE001 - sem voz o PIXEL fica mudo; a reserva fala
            logger.exception("Voz %s indisponível; usando a reserva", settings.voice)
            self._voice = PiperEngine(settings, settings.fallback_model_path)

    def reload(self) -> None:
        """Load the selected voice; the current one keeps speaking if this fails."""
        self._voice = _load(self.settings, self._voice)

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        return self._voice.synthesize(text)


def _load(settings: TtsSettings, previous: Voice | None = None) -> Voice:
    if settings.voice.startswith(SUPERTONIC):
        return SupertonicVoice(settings, previous)
    if settings.voice.startswith(KOKORO):
        return KokoroVoice(settings)
    return PiperEngine(settings)
