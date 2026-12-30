"""Piper neural TTS for Brazilian Portuguese."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from piper_tts import PiperVoice, SynthesisConfig

from infrastructure.configuration.loader import TtsSettings

logger = logging.getLogger(__name__)


class PiperEngine:
    def __init__(self, settings: TtsSettings) -> None:
        model_path = Path(settings.model_path)
        if not model_path.exists():
            raise FileNotFoundError(f"Voz Piper não encontrada: {model_path}")
        self.settings = settings
        self._voice = PiperVoice.load(model_path)
        self._config = SynthesisConfig(
            volume=settings.volume,
            length_scale=settings.length_scale,
        )
        logger.info("Piper carregado: %s", model_path.name)

    def reload(self) -> None:
        model_path = Path(self.settings.model_path)
        if not model_path.exists():
            raise FileNotFoundError(f"Voz Piper não encontrada: {model_path}")
        self._voice = PiperVoice.load(model_path)
        self._config = SynthesisConfig(
            volume=self.settings.volume,
            length_scale=self.settings.length_scale,
        )
        logger.info("Piper recarregado: %s", model_path.name)

    @property
    def sample_rate(self) -> int:
        return self.settings.sample_rate

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        cleaned = text.strip()
        if not cleaned:
            return np.zeros(0, dtype=np.float32), self.settings.sample_rate
        chunks: list[np.ndarray] = []
        sample_rate = self.settings.sample_rate
        for chunk in self._voice.synthesize(cleaned, syn_config=self._config):
            sample_rate = int(chunk.sample_rate)
            chunks.append(np.asarray(chunk.audio_float_array, dtype=np.float32).reshape(-1))
        if not chunks:
            return np.zeros(0, dtype=np.float32), sample_rate
        return np.concatenate(chunks), sample_rate
