"""Non-blocking microphone capture with a bounded queue."""

from __future__ import annotations

import logging
import queue
from typing import Any

import numpy as np
import sounddevice as sd

from ai.audio.devices import device_default_samplerate, input_supports_rate
from ai.audio.resample import resample_audio

logger = logging.getLogger(__name__)


class MicrophoneCapture:
    def __init__(
        self,
        sample_rate: int = 16000,
        blocksize: int = 512,
        device: int | None = None,
        max_queue: int = 64,
    ) -> None:
        self.sample_rate = sample_rate
        self.blocksize = blocksize
        self.device = device
        self._queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=max_queue)
        self._stream: sd.InputStream | None = None
        self._native_rate = sample_rate

    def start(self) -> None:
        if self._stream is not None:
            return
        native_rate = self.sample_rate
        native_block = self.blocksize
        if not input_supports_rate(self.device, self.sample_rate):
            native_rate = device_default_samplerate(self.device, fallback=48000)
            native_block = max(1, int(round(self.blocksize * native_rate / self.sample_rate)))
        self._native_rate = native_rate
        self._stream = sd.InputStream(
            samplerate=native_rate,
            channels=1,
            dtype="float32",
            blocksize=native_block,
            device=self.device,
            callback=self._callback,
        )
        self._stream.start()
        logger.info(
            "Microfone iniciado: device=%s captura=%s Hz saída=%s Hz",
            self.device,
            native_rate,
            self.sample_rate,
        )

    def stop(self) -> None:
        if self._stream is None:
            return
        self._stream.stop()
        self._stream.close()
        self._stream = None
        self._drain()

    def read(self, timeout: float = 0.2) -> np.ndarray | None:
        try:
            return self._queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def _callback(self, indata: np.ndarray, frames: int, time_info: Any, status: Any) -> None:
        if status:
            logger.debug("Status do microfone: %s", status)
        chunk = np.asarray(indata[:, 0], dtype=np.float32).copy()
        if self._native_rate != self.sample_rate:
            chunk = resample_audio(chunk, self._native_rate, self.sample_rate)
            if chunk.size > self.blocksize:
                chunk = chunk[: self.blocksize]
            elif chunk.size < self.blocksize:
                chunk = np.pad(chunk, (0, self.blocksize - chunk.size))
        try:
            self._queue.put_nowait(chunk)
        except queue.Full:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(chunk)
            except queue.Full:
                logger.warning("Fila do microfone cheia; bloco descartado.")

    def _drain(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
