"""Detect likely echo by correlating microphone audio with recent playback."""

from __future__ import annotations

import numpy as np


class EchoGuard:
    def __init__(
        self,
        sample_rate: int = 16000,
        history_seconds: float = 1.5,
        correlation_threshold: float = 0.45,
    ) -> None:
        self.sample_rate = sample_rate
        self.max_samples = int(sample_rate * history_seconds)
        self.correlation_threshold = correlation_threshold
        self._reference = np.zeros(0, dtype=np.float32)

    def reset(self) -> None:
        self._reference = np.zeros(0, dtype=np.float32)

    def push_playback(self, samples: np.ndarray) -> None:
        chunk = np.asarray(samples, dtype=np.float32).reshape(-1)
        if chunk.size == 0:
            return
        merged = np.concatenate([self._reference, chunk])
        self._reference = merged[-self.max_samples :]

    def is_echo(self, microphone: np.ndarray) -> bool:
        mic = np.asarray(microphone, dtype=np.float32).reshape(-1)
        if mic.size == 0 or self._reference.size < mic.size:
            return False
        if float(np.max(np.abs(self._reference))) < 0.02:
            return False
        score = _max_normalized_correlation(mic, self._reference)
        return score >= self.correlation_threshold


def _max_normalized_correlation(needle: np.ndarray, haystack: np.ndarray) -> float:
    if needle.size == 0 or haystack.size < needle.size:
        return 0.0
    needle_norm = needle - float(np.mean(needle))
    needle_energy = float(np.linalg.norm(needle_norm))
    if needle_energy < 1e-8:
        return 0.0
    best = 0.0
    step = max(1, needle.size // 8)
    for start in range(0, haystack.size - needle.size + 1, step):
        segment = haystack[start : start + needle.size]
        segment_norm = segment - float(np.mean(segment))
        denom = needle_energy * float(np.linalg.norm(segment_norm))
        if denom < 1e-12:
            continue
        score = float(np.dot(needle_norm, segment_norm) / denom)
        if score > best:
            best = score
    return best
