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


def default_input_device() -> int | None:
    try:
        device = sd.default.device[0]
    except Exception:
        return None
    if device is None or int(device) < 0:
        return None
    return int(device)


def describe_input_device(device: int | None) -> str:
    try:
        info = sd.query_devices(device, "input")
        index = info.get("index", device)
        return f"{info.get('name', 'desconhecido')} (device={index})"
    except Exception:
        return "padrão do sistema"


def list_input_devices() -> list[tuple[int, str]]:
    devices: list[tuple[int, str]] = []
    for index, info in enumerate(sd.query_devices()):
        if int(info.get("max_input_channels") or 0) > 0:
            devices.append((index, str(info.get("name") or f"Entrada {index}")))
    return devices


def list_output_devices() -> list[tuple[int, str]]:
    devices: list[tuple[int, str]] = []
    for index, info in enumerate(sd.query_devices()):
        if int(info.get("max_output_channels") or 0) > 0:
            devices.append((index, str(info.get("name") or f"Saída {index}")))
    return devices


def choose_input_device(preferred: int | None = None) -> int | None:
    """Use the configured device, otherwise the Windows default microphone."""
    if preferred is not None:
        logger.info("Microfone configurado: %s", describe_input_device(preferred))
        return preferred
    device = default_input_device()
    logger.info("Microfone padrão do sistema: %s", describe_input_device(device))
    return device
