"""Supertonic and Kokoro voices, running on the CPU from local files only."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

from ai.tts.pronounce import pronounceable
from infrastructure.configuration.loader import TtsSettings

logger = logging.getLogger(__name__)

SUPERTONIC = "supertonic-"
KOKORO = "kokoro-"
_BASE_SPEED = 1.1
_PEAK = 0.8
_SILENCE_LEVEL = 0.01
_LEAD_SECONDS = 0.02
_TAIL_SECONDS = 0.12


class SupertonicVoice:
    def __init__(self, settings: TtsSettings, previous: object = None) -> None:
        from supertonic import TTS

        folder = Path(settings.model_path)
        style = settings.voice.removeprefix(SUPERTONIC)
        if not (folder / "voice_styles" / f"{style}.json").exists():
            raise FileNotFoundError(f"Voz Supertonic não encontrada: {folder} ({style})")
        self.settings = settings
        if isinstance(previous, SupertonicVoice):
            self._tts = previous._tts
        else:
            # auto_download=False: o PIXEL nunca busca modelos na internet.
            self._tts = TTS(model_dir=folder, auto_download=False, intra_op_num_threads=settings.cpu_threads or None)
        self._style = self._tts.get_voice_style(style)
        logger.info("Voz Supertonic carregada: %s", style)

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        rate = int(self._tts.sample_rate)
        if not _has_words(text):
            return np.zeros(0, dtype=np.float32), rate
        audio, _duration = self._tts.synthesize(
            pronounceable(text),
            voice_style=self._style,
            lang="pt",
            total_steps=self.settings.steps,
            speed=_speed(self.settings),
        )
        return _tidy(audio, rate), rate


class KokoroVoice:
    def __init__(self, settings: TtsSettings) -> None:
        from kokoro_onnx import Kokoro

        folder = Path(settings.model_path)
        self._name = settings.voice.removeprefix(KOKORO)
        model = folder / "onnx" / "model_fp16.onnx"
        style = folder / "voices" / f"{self._name}.bin"
        if not model.exists() or not style.exists():
            raise FileNotFoundError(f"Voz Kokoro não encontrada: {folder} ({self._name})")
        self.settings = settings
        # O pacote lê as vozes em .npz; o modelo as distribui em .bin.
        packed = style.with_suffix(".npz")
        if not packed.exists():
            np.savez(packed, **{self._name: np.fromfile(style, np.float32).reshape(-1, 1, 256)})
        self._kokoro = Kokoro(str(model), str(packed))
        logger.info("Voz Kokoro carregada: %s", self._name)

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        if not _has_words(text):
            return np.zeros(0, dtype=np.float32), 24000
        audio, rate = self._kokoro.create(
            pronounceable(text), voice=self._name, speed=_speed(self.settings), lang="pt-br"
        )
        return _tidy(audio, rate), rate


def _has_words(text: str) -> bool:
    return any(char.isalnum() for char in text)


def _speed(settings: TtsSettings) -> float:
    return min(2.0, max(0.7, _BASE_SPEED / settings.length_scale))


def _tidy(audio: np.ndarray, rate: int) -> np.ndarray:
    """Trim the silence around a sentence and level its volume."""
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
    loud = np.flatnonzero(np.abs(audio) > _SILENCE_LEVEL)
    if loud.size == 0:
        return np.zeros(0, dtype=np.float32)
    start = max(0, int(loud[0]) - int(_LEAD_SECONDS * rate))
    audio = audio[start : int(loud[-1]) + int(_TAIL_SECONDS * rate)]
    return audio * (_PEAK / float(np.abs(audio).max()))
