"""Faster-Whisper speech recognition on CPU."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

from infrastructure.configuration.loader import SttSettings

logger = logging.getLogger(__name__)


class WhisperEngine:
    def __init__(self, settings: SttSettings) -> None:
        self.settings = settings
        download_root = Path(settings.download_root)
        download_root.mkdir(parents=True, exist_ok=True)
        self._model = WhisperModel(
            settings.model,
            device=settings.device,
            compute_type=settings.compute_type,
            download_root=str(download_root),
            local_files_only=settings.local_files_only,
        )
        logger.info("Whisper carregado: %s (%s/%s)", settings.model, settings.device, settings.compute_type)

    def transcribe(self, audio: np.ndarray, sample_rate: int = 16000) -> str:
        samples = np.asarray(audio, dtype=np.float32).reshape(-1)
        if samples.size == 0:
            return ""
        prompt = self.settings.initial_prompt.strip() or None
        segments, _info = self._model.transcribe(
            samples,
            language=self.settings.language,
            vad_filter=False,
            beam_size=self.settings.beam_size,
            initial_prompt=prompt,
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
        if prompt and _normalize(text) == _normalize(prompt):
            logger.info("Transcrição descartada por eco do prompt inicial.")
            return ""
        text = _correct_transcript(text)
        logger.info("Transcrição: %s", text)
        return text


def _normalize(text: str) -> str:
    return " ".join(text.lower().replace(".", " ").replace(",", " ").split())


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
