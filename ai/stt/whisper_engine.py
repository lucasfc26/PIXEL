"""Faster-Whisper speech recognition, on the GPU with a CPU fallback."""

from __future__ import annotations

import logging
import os
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

from ai.runtime.ollama import find_ollama_executable
from infrastructure.configuration.loader import SttSettings

logger = logging.getLogger(__name__)


class WhisperEngine:
    def __init__(self, settings: SttSettings) -> None:
        self.settings = settings
        Path(settings.download_root).mkdir(parents=True, exist_ok=True)
        self.on_gpu = settings.device == "cuda" and self._load_on_gpu()
        if not self.on_gpu:
            name = settings.fallback_model if settings.device == "cuda" else settings.model
            self._model = self._load(name, "cpu", "int8")

    def _load_on_gpu(self) -> bool:
        try:
            _expose_cuda_libraries()
            self._model = self._load(self.settings.model, "cuda", self.settings.compute_type)
            # A falta de VRAM ou de biblioteca só aparece no primeiro uso, que também é lento.
            segments, _info = self._model.transcribe(np.zeros(16000, dtype=np.float32), language=self.settings.language)
            list(segments)
        except (RuntimeError, OSError, ValueError):
            logger.exception("Whisper indisponível na placa de vídeo; usando a CPU")
            return False
        return True

    def _load(self, name: str, device: str, compute_type: str) -> WhisperModel:
        model = WhisperModel(
            name,
            device=device,
            compute_type=compute_type,
            cpu_threads=self.settings.cpu_threads,
            download_root=self.settings.download_root,
            local_files_only=self.settings.local_files_only,
        )
        logger.info("Whisper carregado: %s (%s/%s)", name, device, compute_type)
        return model

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        samples = np.asarray(audio, dtype=np.float32).reshape(-1)
        if samples.size == 0:
            return ""
        prompt = self.settings.initial_prompt.strip() or None
        # O turbo repete as hotwords em áudio com ruído; o small precisa delas.
        hotwords = None if self.on_gpu else self.settings.hotwords.strip() or None
        segments, _info = self._model.transcribe(
            samples,
            language=self.settings.language,
            vad_filter=False,
            beam_size=self.settings.beam_size,
            initial_prompt=prompt,
            hotwords=hotwords,
            condition_on_previous_text=False,
            no_speech_threshold=0.6,
        )
        kept: list[str] = []
        for segment in segments:
            if getattr(segment, "no_speech_prob", 0.0) >= 0.6:
                continue
            piece = segment.text.strip()
            if piece:
                kept.append(piece)
        text = " ".join(kept).strip()
        if text and _normalize(text) in {_normalize(prompt or ""), _normalize(hotwords or "")}:
            logger.info("Transcrição descartada por eco do vocabulário.")
            return ""
        if _is_hallucination(text):
            logger.info("Transcrição descartada por ser vício do Whisper: %s", text)
            return ""
        text = _correct_transcript(text)
        logger.info("Transcrição: %s", text)
        return text


def _expose_cuda_libraries() -> None:
    """Reuse the CUDA libraries Ollama already installed instead of shipping a copy."""
    ollama = find_ollama_executable()
    folder = ollama.parent / "lib" / "ollama" / "cuda_v12" if ollama else None
    if folder is None or not folder.is_dir():
        return
    os.add_dll_directory(str(folder))
    if str(folder) not in os.environ["PATH"]:
        os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"


def _normalize(text: str) -> str:
    return " ".join(text.lower().replace(".", " ").replace(",", " ").split())


# Frases de legenda de vídeo que o Whisper inventa quando só há ruído.
_HALLUCINATIONS = (
    "e até o próximo vídeo",
    "até o próximo vídeo",
    "obrigado por assistir",
    "inscreva-se no canal",
    "legendas pela comunidade amara org",
)


def _is_hallucination(text: str) -> bool:
    return _normalize(text) in _HALLUCINATIONS


def _correct_transcript(text: str) -> str:
    replacements = (
        ("quantidade de berrando", "quantidade de memória"),
        ("berrando o sistema", "memória do sistema"),
        ("pique-se", "PIXEL"),
        ("pique se", "PIXEL"),
        ("calculador", "calculadora"),
    )
    corrected = text
    lowered = corrected.lower()
    for source, target in replacements:
        if source == "calculador" and "calculadora" in lowered:
            continue
        if source in lowered:
            corrected = corrected.replace(source, target).replace(source.capitalize(), target)
            lowered = corrected.lower()
    return corrected
