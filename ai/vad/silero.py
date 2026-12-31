"""Silero VAD v6 via ONNX, without PyTorch."""

from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
import onnxruntime as ort
from faster_whisper.utils import get_assets_path


class SileroVad:
    WINDOW_SAMPLES = 512
    CONTEXT_SAMPLES = 64

    def __init__(self, model_path: str | Path, threshold: float = 0.5) -> None:
        path = Path(model_path)
        if not path.exists():
            # O faster-whisper já traz este mesmo arquivo.
            path = Path(get_assets_path()) / "silero_vad_v6.onnx"
        if not path.exists():
            raise FileNotFoundError(f"Modelo Silero VAD não encontrado: {path}")
        options = ort.SessionOptions()
        options.inter_op_num_threads = 1
        options.intra_op_num_threads = 1
        self._session = ort.InferenceSession(
            str(path),
            providers=["CPUExecutionProvider"],
            sess_options=options,
        )
        self.threshold = threshold
        self.reset()

    def reset(self) -> None:
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros((1, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, self.CONTEXT_SAMPLES), dtype=np.float32)

    def probability(self, chunk: np.ndarray) -> float:
        samples = np.asarray(chunk, dtype=np.float32).reshape(-1)
        if samples.size != self.WINDOW_SAMPLES:
            raise ValueError(f"Silero VAD espera {self.WINDOW_SAMPLES} amostras, recebeu {samples.size}.")
        window = samples.reshape(1, -1)
        model_input = np.concatenate([self._context, window], axis=1)
        outputs = self._session.run(
            None,
            {"input": model_input, "h": self._h, "c": self._c},
        )
        probability = float(np.asarray(outputs[0]).reshape(-1)[0])
        self._h = np.asarray(outputs[1], dtype=np.float32)
        self._c = np.asarray(outputs[2], dtype=np.float32)
        self._context = window[:, -self.CONTEXT_SAMPLES :]
        return probability

    def is_speech(self, chunk: np.ndarray, threshold: float | None = None) -> bool:
        limit = self.threshold if threshold is None else threshold
        return self.probability(chunk) >= limit


class UtteranceCollector:
    def __init__(
        self,
        sample_rate: int = 16000,
        min_speech_ms: int = 250,
        end_silence_ms: int = 650,
        max_segment_seconds: int = 15,
        pre_roll_ms: int = 320,
    ) -> None:
        self.sample_rate = sample_rate
        self.min_speech_samples = int(sample_rate * min_speech_ms / 1000)
        self.end_silence_samples = int(sample_rate * end_silence_ms / 1000)
        self.max_samples = int(sample_rate * max_segment_seconds)
        self.pre_roll_samples = int(sample_rate * pre_roll_ms / 1000)
        self._pre_roll: deque[np.ndarray] = deque()
        self.reset()

    def reset(self) -> None:
        self._buffer: list[np.ndarray] = []
        self._speech_samples = 0
        self._silence_samples = 0
        self._in_speech = False
        self._pre_roll.clear()

    @property
    def in_speech(self) -> bool:
        return self._in_speech

    def push(self, chunk: np.ndarray, speech: bool) -> np.ndarray | None:
        samples = np.asarray(chunk, dtype=np.float32).reshape(-1)
        if speech:
            if not self._in_speech:
                # O VAD só reage depois da primeira consoante: sem este trecho, "fecha" vira "echa".
                self._buffer.extend(self._pre_roll)
                self._pre_roll.clear()
            self._in_speech = True
            self._silence_samples = 0
            self._speech_samples += samples.size
            self._buffer.append(samples)
        elif self._in_speech:
            self._silence_samples += samples.size
            self._buffer.append(samples)
        else:
            self._pre_roll.append(samples)
            while sum(part.size for part in self._pre_roll) > self.pre_roll_samples:
                self._pre_roll.popleft()
            return None

        total = sum(part.size for part in self._buffer)
        ended = self._in_speech and self._silence_samples >= self.end_silence_samples
        overflow = total >= self.max_samples
        if not ended and not overflow:
            return None
        audio = np.concatenate(self._buffer) if self._buffer else np.zeros(0, dtype=np.float32)
        valid = self._speech_samples >= self.min_speech_samples
        self.reset()
        return audio if valid else None
