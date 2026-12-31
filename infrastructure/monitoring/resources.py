"""Measure RAM, VRAM and GPU usage on the local machine."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceSnapshot:
    ram_total_mb: float | None
    ram_used_mb: float | None
    ram_available_mb: float | None
    gpu_name: str | None
    vram_total_mb: float | None
    vram_used_mb: float | None
    vram_free_mb: float | None
    gpu_util_percent: float | None
    gpu_temperature_c: float | None = None

    def render(self) -> str:
        ram = (
            f"RAM {self.ram_used_mb:.0f}/{self.ram_total_mb:.0f} MB"
            if self.ram_used_mb is not None and self.ram_total_mb is not None
            else "RAM indisponível"
        )
        vram = (
            f"VRAM {self.vram_used_mb:.0f}/{self.vram_total_mb:.0f} MB"
            if self.vram_used_mb is not None and self.vram_total_mb is not None
            else "VRAM indisponível"
        )
        gpu = self.gpu_name or "GPU indisponível"
        util = (
            f"{self.gpu_util_percent:.0f}%"
            if self.gpu_util_percent is not None
            else "n/d"
        )
        return f"{gpu} | {vram} | GPU {util} | {ram}"


def capture_resources() -> ResourceSnapshot:
    ram_total, ram_used, ram_available = _read_ram()
    gpu_name, vram_total, vram_used, vram_free, gpu_util, gpu_temperature = _read_gpu()
    return ResourceSnapshot(
        ram_total_mb=ram_total,
        ram_used_mb=ram_used,
        ram_available_mb=ram_available,
        gpu_name=gpu_name,
        vram_total_mb=vram_total,
        vram_used_mb=vram_used,
        vram_free_mb=vram_free,
        gpu_util_percent=gpu_util,
        gpu_temperature_c=gpu_temperature,
    )


def _read_ram() -> tuple[float | None, float | None, float | None]:
    try:
        import ctypes

        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None, None, None
        total = status.ullTotalPhys / (1024 * 1024)
        available = status.ullAvailPhys / (1024 * 1024)
        return total, total - available, available
    except (AttributeError, OSError, ValueError):
        return None, None, None


_NO_GPU = (None, None, None, None, None, None)


def _read_gpu() -> tuple[str | None, float | None, float | None, float | None, float | None, float | None]:
    if not shutil.which("nvidia-smi"):
        return _NO_GPU
    try:
        completed = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
            # Sem isto, o executável abre um terminal a cada consulta.
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return _NO_GPU
    if completed.returncode != 0 or not completed.stdout.strip():
        return _NO_GPU
    parts = [item.strip() for item in completed.stdout.splitlines()[0].split(",")]
    if len(parts) < 6:
        return _NO_GPU
    total, used, free, util, temperature = (_number(item) for item in parts[1:6])
    return parts[0], total, used, free, util, temperature


def _number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None
