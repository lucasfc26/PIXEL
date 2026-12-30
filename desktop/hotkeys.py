"""Global Windows hotkey support for the overlay."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal

user32 = ctypes.windll.user32
WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

VK_MAP = {
    "SPACE": 0x20,
    "ESC": 0x1B,
    "ESCAPE": 0x1B,
    "F8": 0x77,
    "F9": 0x78,
}


def parse_hotkey(spec: str) -> tuple[int, int]:
    parts = [part.strip().upper() for part in spec.replace("-", "+").split("+") if part.strip()]
    modifiers = 0
    key = "SPACE"
    for part in parts:
        if part in {"CTRL", "CONTROL"}:
            modifiers |= MOD_CONTROL
        elif part == "SHIFT":
            modifiers |= MOD_SHIFT
        elif part == "ALT":
            modifiers |= MOD_ALT
        elif part in {"WIN", "META"}:
            modifiers |= MOD_WIN
        else:
            key = part
    vk = VK_MAP.get(key)
    if vk is None and len(key) == 1:
        vk = ord(key)
    if vk is None:
        raise ValueError(f"Atalho não suportado: {spec}")
    return modifiers, vk


class GlobalHotkey(QObject, QAbstractNativeEventFilter):
    activated = Signal()

    def __init__(self, spec: str, hotkey_id: int = 1) -> None:
        QObject.__init__(self)
        QAbstractNativeEventFilter.__init__(self)
        self.spec = spec
        self.hotkey_id = hotkey_id
        self._registered = False

    def register(self, hwnd: int) -> bool:
        modifiers, vk = parse_hotkey(self.spec)
        ok = bool(user32.RegisterHotKey(wintypes.HWND(hwnd), self.hotkey_id, modifiers, vk))
        self._registered = ok
        return ok

    def unregister(self, hwnd: int) -> None:
        if self._registered:
            user32.UnregisterHotKey(wintypes.HWND(hwnd), self.hotkey_id)
            self._registered = False

    def nativeEventFilter(self, event_type, message):  # noqa: ANN001
        if event_type not in {b"windows_generic_MSG", "windows_generic_MSG"}:
            return False, 0
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == WM_HOTKEY and int(msg.wParam) == self.hotkey_id:
            self.activated.emit()
            return True, 0
        return False, 0
