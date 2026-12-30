"""Open, locate and close authorized Windows applications."""

from __future__ import annotations

import os
import winreg
from pathlib import Path

from integrations.windows.system.monitor import list_processes

PROTECTED_PROCESSES = {
    "csrss.exe",
    "wininit.exe",
    "winlogon.exe",
    "services.exe",
    "lsass.exe",
    "smss.exe",
    "svchost.exe",
    "fontdrvhost.exe",
    "dwm.exe",
    "explorer.exe",
    "system",
    "registry",
}

KNOWN_APPS = {
    "bloco de notas": "notepad.exe",
    "notepad": "notepad.exe",
    "calculadora": "calc.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "paint": "mspaint.exe",
    "explorador": "explorer.exe",
    "explorer": "explorer.exe",
    "configuracoes": "ms-settings:",
    "configurações": "ms-settings:",
}


def list_installed_apps(limit: int = 30, query: str = "") -> list[dict[str, str]]:
    apps: list[dict[str, str]] = []
    needle = query.lower().strip()
    roots = (
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    )
    seen: set[str] = set()
    for hive, path in roots:
        try:
            key = winreg.OpenKey(hive, path)
        except OSError:
            continue
        index = 0
        while True:
            try:
                subname = winreg.EnumKey(key, index)
            except OSError:
                break
            index += 1
            try:
                subkey = winreg.OpenKey(key, subname)
                name, _ = winreg.QueryValueEx(subkey, "DisplayName")
            except OSError:
                continue
            label = str(name).strip()
            lowered = label.lower()
            if not label or lowered in seen:
                continue
            if needle and needle not in lowered:
                continue
            seen.add(lowered)
            apps.append({"name": label})
        winreg.CloseKey(key)
    apps.sort(key=lambda item: item["name"].lower())
    return apps[: max(1, min(limit, 50))]


def locate_executable(name: str) -> str | None:
    needle = name.strip().lower()
    if not needle:
        return None
    if needle in KNOWN_APPS:
        return KNOWN_APPS[needle]
    search_roots = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")),
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
        Path.home() / "AppData" / "Local" / "Programs",
        Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs"),
    ]
    for root in search_roots:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() not in {".exe", ".lnk"}:
                continue
            if needle in path.stem.lower():
                return str(path)
    return None


def open_application(name: str) -> dict[str, str]:
    target = locate_executable(name) or KNOWN_APPS.get(name.strip().lower())
    if target is None:
        raise FileNotFoundError(f"Não encontrei o aplicativo '{name}'.")
    os.startfile(target)  # noqa: S606
    return {"opened": name, "target": target}


def close_application(name: str) -> dict[str, object]:
    needle = name.strip().lower()
    if not needle:
        raise ValueError("Informe o aplicativo a encerrar.")
    matches = [
        item
        for item in list_processes(limit=50, query=needle)
        if str(item["name"]).lower() not in PROTECTED_PROCESSES
    ]
    if not matches:
        raise FileNotFoundError(f"Não encontrei um processo autorizado para '{name}'.")
    closed: list[dict[str, object]] = []
    kernel32 = __import__("ctypes").windll.kernel32
    PROCESS_TERMINATE = 0x0001
    for item in matches[:5]:
        handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, int(item["pid"]))
        if not handle:
            continue
        try:
            if kernel32.TerminateProcess(handle, 1):
                closed.append(item)
        finally:
            kernel32.CloseHandle(handle)
    if not closed:
        raise PermissionError("Não consegui encerrar o aplicativo pedido.")
    return {"closed": closed}
