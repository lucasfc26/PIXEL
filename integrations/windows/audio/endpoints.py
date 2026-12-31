"""Read and change the Windows default speaker and microphone."""

from __future__ import annotations

import ctypes
import re
import unicodedata
from ctypes import HRESULT, POINTER, byref, c_int, c_uint, c_ulong, c_ushort, c_void_p, c_wchar_p
from dataclasses import dataclass
from difflib import SequenceMatcher

from integrations.windows.audio.volume import (
    CLSCTX_ALL,
    CLSID_MMDEVICE_ENUMERATOR,
    GUID,
    IID_IMMDEVICE_ENUMERATOR,
    _ensure_com,
    _guid,
    _release,
    _vtable,
    ole32,
)

OUTPUT, INPUT = 0, 1
DEVICE_STATE_ACTIVE = 1
ROLES = (0, 1, 2)  # console, multimídia e comunicação

# Interface não documentada, a mesma que os trocadores de áudio usam. O Windows
# não oferece outra forma de mudar o dispositivo padrão.
CLSID_POLICY_CONFIG = _guid("870AF99C-171D-4F9E-AF0D-E63DF40C2BC9")
IID_POLICY_CONFIG = _guid("F8679F50-850A-41CF-9C72-430F290290C8")

SPOKEN_NAMES = {"webcam": "smartcam", "camera": "smartcam", "caixinha": "speaker"}
GENERIC_WORDS = {"microfone", "fone", "fones", "ouvido", "de", "do", "da", "o", "a", "dispositivo", "audio", "saida"}


class PROPERTYKEY(ctypes.Structure):
    _fields_ = [("fmtid", GUID), ("pid", c_ulong)]


class PROPVARIANT(ctypes.Structure):
    _fields_ = [("vt", c_ushort), ("reserved", c_ushort * 3), ("text", c_void_p), ("extra", c_void_p)]


FRIENDLY_NAME = PROPERTYKEY(_guid("A45C254E-DF1C-4EFD-8020-67D146A850E0"), 14)
ole32.CoTaskMemFree.argtypes = [c_void_p]
ole32.CoTaskMemFree.restype = None
ole32.PropVariantClear.argtypes = [POINTER(PROPVARIANT)]


@dataclass(frozen=True)
class Endpoint:
    id: str
    name: str


def default_endpoint_id(flow: int) -> str | None:
    """Identify the current default device. Cheap enough to poll."""
    enumerator = _enumerator()
    device = c_void_p()
    try:
        _vtable(enumerator, 4, HRESULT, c_int, c_int, POINTER(c_void_p))(enumerator, flow, 0, byref(device))
        return _device_id(device)
    except OSError:
        return None  # nenhum dispositivo conectado
    finally:
        _release(device)
        _release(enumerator)


def list_endpoints(flow: int) -> list[Endpoint]:
    enumerator = _enumerator()
    collection = c_void_p()
    found: list[Endpoint] = []
    try:
        _vtable(enumerator, 3, HRESULT, c_int, c_uint, POINTER(c_void_p))(
            enumerator, flow, DEVICE_STATE_ACTIVE, byref(collection)
        )
        count = c_uint()
        _vtable(collection, 3, HRESULT, POINTER(c_uint))(collection, byref(count))
        for index in range(count.value):
            device = c_void_p()
            _vtable(collection, 4, HRESULT, c_uint, POINTER(c_void_p))(collection, index, byref(device))
            try:
                found.append(Endpoint(_device_id(device), _device_name(device)))
            finally:
                _release(device)
    finally:
        _release(collection)
        _release(enumerator)
    return found


def set_default_endpoint(flow: int, spoken: str) -> dict[str, str]:
    """Make the device that best matches the spoken name the Windows default."""
    endpoint = match_endpoint(list_endpoints(flow), spoken, default_endpoint_id(flow))
    _ensure_com()
    policy = c_void_p()
    ole32.CoCreateInstance(byref(CLSID_POLICY_CONFIG), None, CLSCTX_ALL, byref(IID_POLICY_CONFIG), byref(policy))
    try:
        setter = _vtable(policy, 13, HRESULT, c_wchar_p, c_int)
        for role in ROLES:
            setter(policy, endpoint.id, role)
    finally:
        _release(policy)
    if default_endpoint_id(flow) != endpoint.id:
        raise OSError(f"O Windows não aceitou trocar para {endpoint.name}.")
    return {"device": endpoint.name}


def match_endpoint(endpoints: list[Endpoint], spoken: str, current: str | None = None) -> Endpoint:
    if not endpoints:
        raise FileNotFoundError("Não há nenhum dispositivo conectado.")
    wanted = [SPOKEN_NAMES.get(word, word) for word in _words(spoken) if word not in GENERIC_WORDS]
    if wanted in (["outro"], ["outra"]):
        best = [item for item in endpoints if item.id != current]
    else:
        scores = [(_score(wanted, _words(item.name)), item) for item in endpoints]
        top = max(score for score, _ in scores)
        if top < 0.5:
            raise FileNotFoundError(f"Não achei '{spoken}'. Tem: {_names(endpoints)}.")
        best = [item for score, item in scores if score > top - 0.01]
    if len(best) != 1:
        raise LookupError(f"Tem mais de um: {_names(best)}. Qual deles?")
    return best[0]


def _score(wanted: list[str], name: list[str]) -> float:
    if not wanted:
        return 0.0
    # A voz troca letras de marcas, então vale a palavra mais parecida.
    ratios = [max((SequenceMatcher(None, word, part).ratio() for part in name), default=0.0) for word in wanted]
    return sum(ratio for ratio in ratios if ratio >= 0.7) / len(wanted)


def _names(endpoints: list[Endpoint]) -> str:
    return ", ".join(item.name for item in endpoints)


def _words(text: str) -> list[str]:
    plain = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", plain)


def _enumerator() -> c_void_p:
    _ensure_com()
    enumerator = c_void_p()
    ole32.CoCreateInstance(
        byref(CLSID_MMDEVICE_ENUMERATOR), None, CLSCTX_ALL, byref(IID_IMMDEVICE_ENUMERATOR), byref(enumerator)
    )
    return enumerator


def _device_id(device: c_void_p) -> str:
    raw = c_void_p()
    _vtable(device, 5, HRESULT, POINTER(c_void_p))(device, byref(raw))
    try:
        return ctypes.wstring_at(raw.value)
    finally:
        ole32.CoTaskMemFree(raw)


def _device_name(device: c_void_p) -> str:
    store = c_void_p()
    _vtable(device, 4, HRESULT, c_uint, POINTER(c_void_p))(device, 0, byref(store))
    value = PROPVARIANT()
    try:
        _vtable(store, 5, HRESULT, POINTER(PROPERTYKEY), POINTER(PROPVARIANT))(store, byref(FRIENDLY_NAME), byref(value))
        return ctypes.wstring_at(value.text) if value.text else "dispositivo sem nome"
    finally:
        ole32.PropVariantClear(byref(value))
        _release(store)
