"""Local Windows system queries without a free shell."""

from __future__ import annotations

import ctypes
import shutil
import time
from ctypes import wintypes
from pathlib import Path

from infrastructure.monitoring.resources import capture_resources


TH32CS_SNAPPROCESS = 0x00000002
MAX_PATH = 260


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * MAX_PATH),
    ]


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


def system_status() -> dict[str, object]:
    snapshot = capture_resources()
    disk = shutil.disk_usage(Path.home().anchor or "C:\\")
    temperature = gpu_temperature_c()
    return {
        "cpu_percent": cpu_percent(),
        "cpu_count": ctypes.windll.kernel32.GetActiveProcessorCount(0xFFFF),
        "ram_total_mb": snapshot.ram_total_mb,
        "ram_used_mb": snapshot.ram_used_mb,
        "ram_available_mb": snapshot.ram_available_mb,
        "gpu_name": snapshot.gpu_name,
        "gpu_util_percent": snapshot.gpu_util_percent,
        "vram_total_mb": snapshot.vram_total_mb,
        "vram_used_mb": snapshot.vram_used_mb,
        "disk_total_gb": round(disk.total / (1024**3), 1),
        "disk_used_gb": round(disk.used / (1024**3), 1),
        "disk_free_gb": round(disk.free / (1024**3), 1),
        "gpu_temperature_c": temperature,
    }


def cpu_percent(interval: float = 0.15) -> float | None:
    idle1, kernel1, user1 = _system_times()
    if idle1 is None:
        return None
    time.sleep(interval)
    idle2, kernel2, user2 = _system_times()
    if idle2 is None or kernel2 is None or user2 is None or kernel1 is None or user1 is None:
        return None
    idle = idle2 - idle1
    total = (kernel2 - kernel1) + (user2 - user1)
    if total <= 0:
        return 0.0
    busy = max(0.0, min(100.0, (1.0 - idle / total) * 100.0))
    return round(busy, 1)


def list_processes(limit: int | None = 20, query: str = "") -> list[dict[str, object]]:
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snapshot or snapshot == ctypes.c_void_p(-1).value:
        return []
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
    processes: list[dict[str, object]] = []
    needle = query.lower().strip()
    try:
        more = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            name = entry.szExeFile
            if not needle or needle in name.lower():
                processes.append({"pid": int(entry.th32ProcessID), "name": name})
            more = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    processes.sort(key=lambda item: str(item["name"]).lower())
    if limit is None:
        return processes
    return processes[: max(1, min(limit, 50))]


def gpu_temperature_c() -> float | None:
    if not shutil.which("nvidia-smi"):
        return None
    import subprocess

    try:
        completed = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0 or not completed.stdout.strip():
        return None
    try:
        return float(completed.stdout.strip().splitlines()[0])
    except ValueError:
        return None


def _system_times() -> tuple[int | None, int | None, int | None]:
    idle = FILETIME()
    kernel = FILETIME()
    user = FILETIME()
    ok = ctypes.windll.kernel32.GetSystemTimes(
        ctypes.byref(idle),
        ctypes.byref(kernel),
        ctypes.byref(user),
    )
    if not ok:
        return None, None, None
    return _filetime_int(idle), _filetime_int(kernel), _filetime_int(user)


def _filetime_int(value: FILETIME) -> int:
    return (int(value.dwHighDateTime) << 32) + int(value.dwLowDateTime)
