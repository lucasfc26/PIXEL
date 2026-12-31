"""Open, locate and close authorized Windows applications."""

from __future__ import annotations

import ctypes
import os
import re
import time
import unicodedata
import winreg
from ctypes import wintypes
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


WM_CLOSE = 0x0010
DWMWA_CLOAKED = 14
BROWSER_NAMES = {"navegador", "browser"}
PROTOCOL_APPS = {"whatsapp", "spotify", "discord", "steam"}
HELPER_WORDS = {"uninstall", "desinstalar", "update", "updater", "setup", "helper", "crash", "proxy"}

PROCESS_NAMES = {
    "bloco de notas": {"notepad.exe"},
    "notepad": {"notepad.exe"},
    "calculadora": {"calculatorapp.exe", "calc.exe", "win32calc.exe"},
    "calculator": {"calculatorapp.exe", "calc.exe", "win32calc.exe"},
    "calc": {"calculatorapp.exe", "calc.exe", "win32calc.exe"},
    "paint": {"mspaint.exe"},
    "configuracoes": {"systemsettings.exe"},
    "edge": {"msedge.exe"},
    "microsoft edge": {"msedge.exe"},
    "google chrome": {"chrome.exe"},
    "whatsapp": {"whatsapp.exe", "whatsapp.root.exe"},
    "steam": {"steam.exe", "steamwebhelper.exe"},
}

_CALCULATOR_TITLES = {"calculadora", "calculator"}
STORE_TITLES = {
    "calculadora": _CALCULATOR_TITLES,
    "calculator": _CALCULATOR_TITLES,
    "calc": _CALCULATOR_TITLES,
    "configuracoes": {"configuracoes", "settings"},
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
    needle = _plain(name)
    if not needle:
        return None
    if needle in BROWSER_NAMES:
        return default_browser()
    known = {_plain(key): value for key, value in KNOWN_APPS.items()}
    if needle in known:
        return known[needle]
    start_menu = [
        Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
    ]
    # O menu Iniciar tem os programas de verdade; as pastas de instalação trazem
    # também atualizadores e auxiliares, por isso ficam para o fim.
    found = _best_match(start_menu, needle)
    if found is None and _has_protocol(needle):
        # Aplicativos da Microsoft Store não têm atalho em disco, mas abrem por "nome:".
        return f"{needle}:"
    if found is None:
        found = _best_match(
            [
                Path(os.environ.get("ProgramFiles", r"C:\Program Files")),
                Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
                Path.home() / "AppData" / "Local" / "Programs",
            ],
            needle,
            max_depth=3,
        )
    return found


def _has_protocol(needle: str) -> bool:
    if needle not in PROTOCOL_APPS:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, needle) as key:
            winreg.QueryValueEx(key, "URL Protocol")
    except OSError:
        return False
    return True


def default_browser() -> str | None:
    """Return the executable of the browser chosen in Windows."""
    choice = r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, choice) as key:
            program_id = str(winreg.QueryValueEx(key, "ProgId")[0])
        command = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, program_id + r"\shell\open\command")
    except OSError:
        return None
    match = re.match(r'"([^"]+)"|(\S+)', command)
    if match is None:
        return None
    return match.group(1) or match.group(2)


def open_application(name: str) -> dict[str, str]:
    target = locate_executable(name)
    if target is None:
        raise FileNotFoundError(f"Não encontrei o aplicativo '{name}'.")
    os.startfile(target)  # noqa: S606
    return {"opened": name, "target": target}


def close_application(name: str, wait_seconds: float = 3.0) -> dict[str, object]:
    """Ask the app windows to close, like clicking the X. Unsaved work still prompts."""
    if not _plain(name):
        raise ValueError("Informe o aplicativo a encerrar.")
    windows = find_app_windows(name)
    if not windows:
        raise FileNotFoundError(f"Não encontrei nenhuma janela aberta de '{name}'.")
    user32 = ctypes.windll.user32
    for window in windows:
        user32.PostMessageW(wintypes.HWND(int(window["hwnd"])), WM_CLOSE, 0, 0)
    deadline = time.monotonic() + wait_seconds
    remaining = windows
    while remaining and time.monotonic() < deadline:
        time.sleep(0.1)
        remaining = [item for item in remaining if _is_open(int(item["hwnd"]))]
    if remaining:
        raise RuntimeError(f"Pedi para fechar '{name}', mas a janela continua aberta. Veja se ela quer salvar algo.")
    return {"name": name, "closed": [{"title": item["title"], "process": item["process"]} for item in windows]}


def find_app_windows(name: str) -> list[dict[str, object]]:
    needle = _plain(name)
    if needle in BROWSER_NAMES:
        browser = default_browser()
        processes = {Path(browser).name.lower()} if browser else set()
    else:
        processes = PROCESS_NAMES.get(needle, {f"{needle.removesuffix(' exe').replace(' ', '')}.exe"})
    return [item for item in _visible_windows() if _window_matches(item, needle, processes)]


def _window_matches(window: dict[str, object], needle: str, processes: set[str]) -> bool:
    process = str(window["process"]).lower()
    # Aplicativos da Microsoft Store dividem este processo; só o título os separa.
    if process == "applicationframehost.exe":
        return _plain(str(window["title"])) in {needle, *STORE_TITLES.get(needle, set())}
    return process in processes and process not in PROTECTED_PROCESSES


def _visible_windows() -> list[dict[str, object]]:
    user32 = ctypes.windll.user32
    names = {int(item["pid"]): str(item["name"]) for item in list_processes(limit=None)}
    found: list[dict[str, object]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def collect(hwnd: int, _extra: int) -> bool:
        if not _is_open(hwnd):
            return True
        length = user32.GetWindowTextLengthW(wintypes.HWND(hwnd))
        if length <= 0:
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(wintypes.HWND(hwnd), title, length + 1)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        found.append({"hwnd": int(hwnd), "title": title.value, "process": names.get(int(pid.value), "")})
        return True

    user32.EnumWindows(collect, 0)
    return found


def _is_open(hwnd: int) -> bool:
    user32 = ctypes.windll.user32
    handle = wintypes.HWND(hwnd)
    if not user32.IsWindow(handle) or not user32.IsWindowVisible(handle):
        return False
    # Janelas da Store suspensas continuam "visíveis", mas ocultas pelo Windows.
    cloaked = wintypes.DWORD()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(handle, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
    return cloaked.value == 0


def _best_match(roots: list[Path], needle: str, max_depth: int | None = None) -> str | None:
    best: tuple[int, int, str] | None = None
    for root in roots:
        if not root.is_dir():
            continue
        base_depth = len(root.parts)
        for folder, subfolders, files in os.walk(root):
            if max_depth is not None and len(Path(folder).parts) - base_depth >= max_depth:
                subfolders.clear()
            for filename in files:
                stem, suffix = os.path.splitext(filename)
                if suffix.lower() not in {".exe", ".lnk"}:
                    continue
                plain = _plain(stem)
                if f" {needle} " not in f" {plain} " or HELPER_WORDS & set(plain.split()):
                    continue
                candidate = (0 if plain == needle else 1, len(plain), os.path.join(folder, filename))
                if best is None or candidate < best:
                    best = candidate
    return best[2] if best else None


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    kept = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", kept))
