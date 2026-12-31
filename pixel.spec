# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Windows PIXEL executable. Models stay outside."""

from PyInstaller.utils.hooks import collect_all, collect_submodules

datas: list[tuple[str, str]] = []
binaries: list[tuple[str, str]] = []
hiddenimports = collect_submodules("desktop") + collect_submodules("core") + collect_submodules("ai")
hiddenimports += collect_submodules("integrations") + collect_submodules("infrastructure")

for package in (
    "PySide6",
    "faster_whisper",
    "ctranslate2",
    "onnxruntime",
    "piper",
    "piper_tts",
    "supertonic",
    "kokoro_onnx",
    "espeakng_loader",
    "phonemizer",
    "soundfile",
    "sounddevice",
    "sqlalchemy",
    "av",
    "tokenizers",
    "huggingface_hub",
):
    try:
        package_datas, package_binaries, package_hidden = collect_all(package)
    except Exception:
        continue
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hidden

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PIXEL",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="PIXEL",
)
