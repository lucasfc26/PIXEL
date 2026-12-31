"""Windows master volume through Core Audio, without extra packages."""

from __future__ import annotations

import ctypes
from ctypes import HRESULT, POINTER, byref, c_float, c_int, c_uint, c_void_p
from threading import local


ole32 = ctypes.WinDLL("ole32")
ole32.CoInitialize.argtypes = [c_void_p]
ole32.CoInitialize.restype = HRESULT
ole32.CoCreateInstance.argtypes = [c_void_p, c_void_p, c_uint, c_void_p, POINTER(c_void_p)]
ole32.CoCreateInstance.restype = HRESULT

CLSCTX_ALL = 23
E_RENDER = 0
E_CONSOLE = 0


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def _guid(value: str) -> GUID:
    import uuid

    parsed = uuid.UUID(value)
    data = parsed.bytes_le
    guid = GUID()
    ctypes.memmove(byref(guid), data, 16)
    return guid


CLSID_MMDEVICE_ENUMERATOR = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
IID_IMMDEVICE_ENUMERATOR = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
IID_IAUDIO_ENDPOINT_VOLUME = _guid("5CDF2C82-841E-4546-9722-0CF74078229A")

# O COM é iniciado por thread, e cada ferramenta roda na sua.
_COM = local()


def _ensure_com() -> None:
    if getattr(_COM, "ready", False):
        return
    try:
        ole32.CoInitialize(None)
    except OSError:
        pass  # a thread já iniciou o COM em outro modo, que também serve
    _COM.ready = True


def _vtable(obj: c_void_p, index: int, restype, *argtypes):
    vtbl = ctypes.cast(obj, POINTER(c_void_p))[0]
    func = ctypes.cast(vtbl, POINTER(c_void_p))[index]
    prototype = ctypes.WINFUNCTYPE(restype, c_void_p, *argtypes)
    return prototype(func)


def _release(obj: c_void_p | None) -> None:
    if obj:
        _vtable(obj, 2, c_uint)(obj)


def _endpoint_volume() -> c_void_p:
    _ensure_com()
    enumerator = c_void_p()
    hr = ole32.CoCreateInstance(
        byref(CLSID_MMDEVICE_ENUMERATOR),
        None,
        CLSCTX_ALL,
        byref(IID_IMMDEVICE_ENUMERATOR),
        byref(enumerator),
    )
    if hr != 0 or not enumerator:
        raise OSError("Não foi possível acessar os dispositivos de áudio.")
    device = c_void_p()
    volume = c_void_p()
    try:
        get_default = _vtable(enumerator, 4, HRESULT, c_int, c_int, POINTER(c_void_p))
        hr = get_default(enumerator, E_RENDER, E_CONSOLE, byref(device))
        if hr != 0 or not device:
            raise OSError("Não foi possível obter o dispositivo de saída padrão.")
        activate = _vtable(
            device,
            3,
            HRESULT,
            POINTER(GUID),
            c_uint,
            c_void_p,
            POINTER(c_void_p),
        )
        hr = activate(device, byref(IID_IAUDIO_ENDPOINT_VOLUME), CLSCTX_ALL, None, byref(volume))
        if hr != 0 or not volume:
            raise OSError("Não foi possível controlar o volume.")
        return volume
    finally:
        _release(device)
        _release(enumerator)


def get_volume() -> dict[str, object]:
    volume = _endpoint_volume()
    try:
        level = c_float()
        muted = c_int()
        get_level = _vtable(volume, 9, HRESULT, POINTER(c_float))
        get_mute = _vtable(volume, 15, HRESULT, POINTER(c_int))
        if get_level(volume, byref(level)) != 0 or get_mute(volume, byref(muted)) != 0:
            raise OSError("Falha ao consultar o volume.")
        percent = int(round(float(level.value) * 100))
        return {"percent": percent, "muted": bool(muted.value)}
    finally:
        _release(volume)


def set_volume(percent: int) -> dict[str, object]:
    clamped = max(0, min(100, int(percent)))
    volume = _endpoint_volume()
    try:
        set_level = _vtable(volume, 7, HRESULT, c_float, c_void_p)
        if set_level(volume, c_float(clamped / 100.0), None) != 0:
            raise OSError("Falha ao ajustar o volume.")
    finally:
        _release(volume)
    return get_volume()


def change_volume(delta: int) -> dict[str, object]:
    current = get_volume()
    return set_volume(int(current["percent"]) + int(delta))


def set_mute(muted: bool) -> dict[str, object]:
    volume = _endpoint_volume()
    try:
        setter = _vtable(volume, 14, HRESULT, c_int, c_void_p)
        if setter(volume, 1 if muted else 0, None) != 0:
            raise OSError("Falha ao silenciar o áudio.")
    finally:
        _release(volume)
    return get_volume()


def list_audio_devices() -> dict[str, object]:
    from ai.audio.devices import list_input_devices, list_output_devices

    return {
        "inputs": [{"id": index, "name": name} for index, name in list_input_devices()],
        "outputs": [{"id": index, "name": name} for index, name in list_output_devices()],
    }
