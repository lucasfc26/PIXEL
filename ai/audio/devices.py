"""Audio device discovery and input selection."""

from __future__ import annotations

import logging

import numpy as np
import sounddevice as sd

logger = logging.getLogger(__name__)


def device_default_samplerate(device: int | None, fallback: int = 16000) -> int:
    try:
        info = sd.query_devices(device, "input" if device is not None else None)
        rate = int(info.get("default_samplerate") or fallback)
        return rate if rate > 0 else fallback
    except Exception:
        return fallback


def input_supports_rate(device: int | None, sample_rate: int) -> bool:
    try:
        sd.check_input_settings(device=device, samplerate=sample_rate, channels=1, dtype="float32")
        return True
    except Exception:
        return False


def measure_input_rms(device: int | None, seconds: float = 0.25) -> float:
    rate = 16000 if input_supports_rate(device, 16000) else device_default_samplerate(device)
    frames = max(1, int(seconds * rate))
    recording = sd.rec(frames, samplerate=rate, channels=1, dtype="float32", device=device)
    sd.wait()
    samples = np.asarray(recording, dtype=np.float32).reshape(-1)
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(samples))))


def choose_input_device(preferred: int | None = None, min_rms: float = 0.0004) -> int | None:
    if preferred is not None:
        return preferred

    candidates: list[int | None] = [None]
    for index, info in enumerate(sd.query_devices()):
        if int(info.get("max_input_channels") or 0) > 0:
            candidates.append(index)

    best_device: int | None = None
    best_rms = -1.0
    for device in candidates:
        try:
            rms = measure_input_rms(device)
        except Exception as exc:
            logger.debug("Dispositivo %s indisponível: %s", device, exc)
            continue
        logger.info("Microfone candidato %s RMS=%.6f", device, rms)
        if rms > best_rms:
            best_rms = rms
            best_device = device
        if device is None and rms >= min_rms:
            return None
    if best_rms < min_rms:
        logger.warning("Nenhum microfone com sinal claro; usando o padrão do sistema.")
        return None
    return best_device
