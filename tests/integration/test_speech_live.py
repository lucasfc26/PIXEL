from pathlib import Path

import numpy as np
import pytest

from ai.audio.resample import resample_audio
from ai.stt.whisper_engine import WhisperEngine
from ai.tts.piper_engine import PiperEngine
from ai.vad.silero import SileroVad
from infrastructure.configuration.loader import load_settings


def _models_ready() -> bool:
    settings = load_settings()
    return Path(settings.tts.model_path).exists() and Path(settings.vad.model_path).exists()


@pytest.mark.skipif(not _models_ready(), reason="Modelos de voz ainda não estão instalados")
def test_piper_whisper_roundtrip() -> None:
    settings = load_settings()
    tts = PiperEngine(settings.tts)
    audio, sample_rate = tts.synthesize("Olá, eu sou o PIXEL.")
    assert audio.size > 0
    stt = WhisperEngine(settings.stt)
    text = stt.transcribe(resample_audio(audio, sample_rate, 16000), 16000).lower()
    assert "pixel" in text or "olá" in text or "ola" in text


@pytest.mark.skipif(not _models_ready(), reason="Modelos de voz ainda não estão instalados")
def test_silero_scores_tts_audio_as_speech() -> None:
    settings = load_settings()
    tts = PiperEngine(settings.tts)
    audio, sample_rate = tts.synthesize("Bom dia, tudo bem com você?")
    audio_16k = resample_audio(audio, sample_rate, 16000)
    vad = SileroVad(settings.vad.model_path)
    probs = [
        vad.probability(audio_16k[start : start + 512])
        for start in range(0, audio_16k.size - 512, 512)
    ]
    assert probs
    assert max(probs) >= settings.vad.threshold
    silence = np.zeros(512, dtype=np.float32)
    assert vad.probability(silence) < settings.vad.threshold
