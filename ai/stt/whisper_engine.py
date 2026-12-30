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
        segments, _info = self._model.transcribe(
            samples,
            language=self.settings.language,
            vad_filter=False,
            beam_size=self.settings.beam_size,
            initial_prompt=self.settings.initial_prompt,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        logger.info("Transcrição: %s", text)
        return text
