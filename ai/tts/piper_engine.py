"""Piper neural TTS for Brazilian Portuguese."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from piper_tts import PiperVoice, SynthesisConfig

from infrastructure.configuration.loader import TtsSettings

logger = logging.getLogger(__name__)


class PiperEngine:
    def __init__(self, settings: TtsSettings, model_path: str | None = None) -> None:
        path = Path(model_path or settings.model_path)
        if not path.exists():
            raise FileNotFoundError(f"Voz Piper não encontrada: {path}")
        self.settings = settings
        self._voice = PiperVoice.load(path)
        logger.info("Piper carregado: %s", path.name)

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        cleaned = text.strip()
        sample_rate = self.settings.sample_rate
        config = SynthesisConfig(volume=self.settings.volume, length_scale=self.settings.length_scale)
        chunks: list[np.ndarray] = []
        for chunk in self._voice.synthesize(cleaned, syn_config=config) if cleaned else ():
            sample_rate = int(chunk.sample_rate)
            chunks.append(np.asarray(chunk.audio_float_array, dtype=np.float32).reshape(-1))
        if not chunks:
            return np.zeros(0, dtype=np.float32), sample_rate
        return np.concatenate(chunks), sample_rate
