"""Cancellable audio playback in small chunks."""

from __future__ import annotations

import logging
from threading import Event

import numpy as np
import sounddevice as sd

from ai.audio.resample import resample_audio

logger = logging.getLogger(__name__)


class AudioPlayer:
    def __init__(
        self,
        device: int | None = None,
        chunk_ms: int = 40,
        volume: float = 1.0,
    ) -> None:
        self.device = device
        self.chunk_ms = chunk_ms
        self.volume = volume
        self._cancelled = Event()

    def stop(self) -> None:
        self._cancelled.set()
        sd.stop()

    def play(
        self,
        audio: np.ndarray,
        sample_rate: int,
        cancel_event: Event | None = None,
    ) -> bool:
        samples = np.asarray(audio, dtype=np.float32).reshape(-1) * float(self.volume)
        if samples.size == 0:
            return True
        self._cancelled.clear()
        chunk_size = max(1, int(sample_rate * self.chunk_ms / 1000))
        try:
            with sd.OutputStream(
                samplerate=sample_rate,
                channels=1,
                dtype="float32",
                device=self.device,
            ) as stream:
                for start in range(0, samples.size, chunk_size):
                    if self._cancelled.is_set() or (cancel_event is not None and cancel_event.is_set()):
                        return False
                    stream.write(samples[start : start + chunk_size])
        except Exception:
            logger.exception("Falha na reprodução de áudio")
            raise
        return True

    @staticmethod
    def to_reference(audio: np.ndarray, sample_rate: int, target_rate: int = 16000) -> np.ndarray:
        return resample_audio(audio, sample_rate, target_rate)
