"""Load and validate PIXEL YAML configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator


PROJECT_ROOT = Path(__file__).resolve().parents[2]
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
    model: str = "qwen2.5:7b-instruct-q4_K_M"
    fallback_model: str = "qwen3.5:4b"
    context_tokens: int = 4096
    temperature: float = 0.7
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
    language: str = "pt"


class TtsSettings(BaseModel):
    engine: str = "piper"
    voice: str = "pt_BR-faber-medium"
    sample_rate: int = 22050


class VadSettings(BaseModel):
    engine: str = "silero"
    end_silence_ms: int = 650
    min_speech_ms: int = 250


class DesktopSettings(BaseModel):
    always_on_top: bool = True
    start_minimized: bool = False
    opacity: float = 0.94


class PixelSettings(BaseModel):
    app: AppSettings = Field(default_factory=AppSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    llm: LlmSettings = Field(default_factory=LlmSettings)
    stt: SttSettings = Field(default_factory=SttSettings)
    tts: TtsSettings = Field(default_factory=TtsSettings)
    vad: VadSettings = Field(default_factory=VadSettings)
    desktop: DesktopSettings = Field(default_factory=DesktopSettings)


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
    return PixelSettings.model_validate(_read_yaml(settings_path))
