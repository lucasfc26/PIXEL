"""Audio device discovery and input selection."""

from __future__ import annotations

import logging
from collections.abc import Callable
from threading import RLock

import numpy as np
import sounddevice as sd

logger = logging.getLogger(__name__)
AUDIO_LOCK = RLock()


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
    return _list_devices("max_input_channels", "Entrada")


def list_output_devices() -> list[tuple[int, str]]:
    return _list_devices("max_output_channels", "Saída")


def _list_devices(channels: str, label: str) -> list[tuple[int, str]]:
    """List real devices once each. PortAudio repeats them for every Windows API."""
    with AUDIO_LOCK:
        everything = list(enumerate(sd.query_devices()))
    host = everything[0][1].get("hostapi") if everything else None
    return [
        (index, str(info.get("name") or f"{label} {index}"))
        for index, info in everything
        if int(info.get(channels) or 0) > 0 and info.get("hostapi") == host and "Microsoft" not in str(info.get("name"))
    ]


def refresh_devices() -> None:
    """Make PortAudio see new devices and defaults. Every stream must be closed."""
    with AUDIO_LOCK:
        sd._terminate()
        sd._initialize()


def device_preference(stored: object) -> str | None:
    """Read a saved choice. Old versions saved the number, which Windows reshuffles."""
    text = str(stored or "").strip()
    return None if not text or text == "None" or text.isdigit() else text


def choose_input_device(preferred: int | str | None = None) -> int | None:
    """Use the configured device, otherwise the Windows default microphone."""
    device = _find(preferred, list_input_devices)
    if device is None:
        device = default_input_device()
    logger.info("Microfone em uso: %s", describe_input_device(device))
    return device


def choose_output_device(preferred: int | str | None = None) -> int | None:
    """Use the configured device, otherwise None, which is the Windows default."""
    return _find(preferred, list_output_devices)


def _find(preferred: int | str | None, listing: Callable[[], list[tuple[int, str]]]) -> int | None:
    if preferred is None or isinstance(preferred, int):
        return preferred
    for index, name in listing():
        if name == preferred:
            return index
    logger.warning("'%s' não está conectado; usando o padrão do Windows.", preferred)
    return None
