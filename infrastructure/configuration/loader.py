"""Load and validate PIXEL YAML configuration."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator


def detect_project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


PROJECT_ROOT = detect_project_root()
DEFAULT_SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.yaml"


class AppSettings(BaseModel):
    name: str = "PIXEL"
    language: str = "pt-BR"
    offline_only: bool = True
    data_dir: str = "data"
    models_dir: str = "E:/PIXEL-models"


class LoggingSettings(BaseModel):
    level: str = "INFO"
    json_output: bool = Field(default=False, alias="json")

    model_config = {"populate_by_name": True}


class LlmSettings(BaseModel):
    runtime: str = "ollama"
    base_url: str = "http://127.0.0.1:11434"
    model: str = "qwen3.5:9b"
    fallback_model: str = "qwen2.5:7b-instruct-q4_K_M"
    context_tokens: int = 4096
    temperature: float = 0.7
    keep_alive: str = "30m"
    gpu_layers: int | None = None
    stream: bool = True
    timeout_seconds: int = 180
    max_loaded_models: int = 1

    @field_validator("base_url")
    @classmethod
    def localhost_only(cls, value: str) -> str:
        allowed = ("http://127.0.0.1", "http://localhost")
        if not value.startswith(allowed):
            raise ValueError("O runtime do LLM deve escutar apenas em localhost.")
        return value


class SttSettings(BaseModel):
    engine: str = "faster-whisper"
    model: str = "small"
    device: str = "cpu"
    compute_type: str = "int8"
    fallback_model: str = "small"
    language: str = "pt"
    download_root: str = "whisper"
    local_files_only: bool = True
    beam_size: int = 5
    initial_prompt: str = ""
    hotwords: str = ""
    cpu_threads: int = 0


class TtsSettings(BaseModel):
    voice: str = "supertonic-M2"
    model_path: str = "tts/supertonic-3"
    fallback_model_path: str = "piper/pt_BR-faber-medium.onnx"
    steps: int = Field(default=8, ge=5, le=12)
    cpu_threads: int = 8
    sample_rate: int = 22050
    volume: float = 1.0
    length_scale: float = 1.0


class VadSettings(BaseModel):
    engine: str = "silero"
    model_path: str = "vad/silero_vad_v6.onnx"
    threshold: float = 0.5
    barge_in_threshold: float = 0.82
    barge_in_chunks: int = 6
    barge_in_enabled: bool = True
    end_silence_ms: int = 900
    min_speech_ms: int = 250
    max_segment_seconds: int = 15


class AudioSettings(BaseModel):
    sample_rate: int = 16000
    input_device: int | str | None = None
    output_device: int | str | None = None
    echo_correlation_threshold: float = 0.45
    playback_chunk_ms: int = 40


class MemorySettings(BaseModel):
    db_path: str = "data/pixel.db"
    max_retrieved: int = 6
    extract_facts: bool = True


class DesktopSettings(BaseModel):
    always_on_top: bool = True
    start_minimized: bool = False
    opacity: float = 0.94
    overlay_size: int = 168
    hotkey: str = "Ctrl+Shift+Space"
    animations: bool = True


class WebSettings(BaseModel):
    favorite_sites: list[str] = Field(default_factory=list)


class PixelSettings(BaseModel):
    web: WebSettings = Field(default_factory=WebSettings)
    app: AppSettings = Field(default_factory=AppSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    llm: LlmSettings = Field(default_factory=LlmSettings)
    stt: SttSettings = Field(default_factory=SttSettings)
    tts: TtsSettings = Field(default_factory=TtsSettings)
    vad: VadSettings = Field(default_factory=VadSettings)
    audio: AudioSettings = Field(default_factory=AudioSettings)
    desktop: DesktopSettings = Field(default_factory=DesktopSettings)
    memory: MemorySettings = Field(default_factory=MemorySettings)


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Configuração inválida em {path}: o documento precisa ser um mapa.")
    return data


def load_settings(path: str | Path | None = None) -> PixelSettings:
    settings_path = Path(path) if path else DEFAULT_SETTINGS_PATH
    data = _read_yaml(settings_path)
    # Ajustes pessoais ficam em local.yaml, fora do Git e do pacote publicado.
    local = settings_path.with_name("local.yaml")
    if local.exists():
        data = _merge(data, _read_yaml(local))
    settings = PixelSettings.model_validate(data)
    _resolve_model_paths(settings)
    return settings


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        current = merged.get(key)
        merged[key] = _merge(current, value) if isinstance(current, dict) and isinstance(value, dict) else value
    return merged


def find_models_dir(configured: str) -> Path:
    """PIXEL_MODELS_DIR, then the configured folder, then "models" beside the program."""
    override = os.environ.get("PIXEL_MODELS_DIR")
    if override:
        return Path(override)
    return Path(configured) if Path(configured).is_dir() else PROJECT_ROOT / "models"


def _resolve_model_paths(settings: PixelSettings) -> None:
    root = find_models_dir(settings.app.models_dir)
    settings.app.models_dir = str(root)
    settings.stt.download_root = str(root / settings.stt.download_root)
    settings.tts.model_path = str(root / settings.tts.model_path)
    settings.tts.fallback_model_path = str(root / settings.tts.fallback_model_path)
    settings.vad.model_path = str(root / settings.vad.model_path)
