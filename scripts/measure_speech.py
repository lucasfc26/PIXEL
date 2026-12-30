"""Measure local TTS, STT, VAD and echo behavior."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from ai.audio.devices import choose_input_device, measure_input_rms
from ai.audio.echo import EchoGuard
from ai.audio.resample import resample_audio
from ai.stt.whisper_engine import WhisperEngine
from ai.tts.piper_engine import PiperEngine
from ai.vad.silero import SileroVad
from infrastructure.configuration.loader import PROJECT_ROOT, load_settings
from infrastructure.monitoring.resources import capture_resources


def main() -> int:
    settings = load_settings()
    before = capture_resources()

    tts_started = time.perf_counter()
    tts = PiperEngine(settings.tts)
    audio, sample_rate = tts.synthesize("Olá, eu sou o PIXEL. Estou falando em português.")
    tts_seconds = time.perf_counter() - tts_started

    wav_path = PROJECT_ROOT / "data" / "logs" / "fase2_tts.wav"
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    _write_wav(wav_path, audio, sample_rate)

    stt_started = time.perf_counter()
    stt = WhisperEngine(settings.stt)
    load_seconds = time.perf_counter() - stt_started
    audio_16k = resample_audio(audio, sample_rate, 16000)
    transcribe_started = time.perf_counter()
    transcript = stt.transcribe(audio_16k, 16000)
    stt_seconds = time.perf_counter() - transcribe_started

    vad = SileroVad(settings.vad.model_path, threshold=settings.vad.threshold)
    vad_probs = []
    for start in range(0, max(0, audio_16k.size - 512), 512):
        vad_probs.append(vad.probability(audio_16k[start : start + 512]))
    speech_ratio = (
        sum(prob >= settings.vad.threshold for prob in vad_probs) / len(vad_probs) if vad_probs else 0.0
    )

    echo = EchoGuard(
        sample_rate=16000,
        correlation_threshold=settings.audio.echo_correlation_threshold,
    )
    echo.push_playback(audio_16k)
    loud_index = 0
    loud_peak = 0.0
    for start in range(0, max(0, audio_16k.size - 512), 512):
        peak = float(np.max(np.abs(audio_16k[start : start + 512])))
        if peak > loud_peak:
            loud_peak = peak
            loud_index = start
    delayed = np.concatenate([np.zeros(800, dtype=np.float32), audio_16k[loud_index : loud_index + 512]])
    echo_detected = echo.is_echo(audio_16k[loud_index : loud_index + 512]) if audio_16k.size >= 512 else False
    delayed_echo_detected = echo.is_echo(delayed[-512:]) if delayed.size >= 512 else False
    noise = np.random.default_rng(1).normal(0, 0.05, 512).astype(np.float32)
    noise_as_echo = echo.is_echo(noise)

    mic_device = choose_input_device(settings.audio.input_device)
    try:
        mic_rms = measure_input_rms(mic_device, seconds=0.4)
    except Exception as exc:  # noqa: BLE001
        mic_rms = f"falha: {exc}"

    after = capture_resources()
    report = {
        "tts_seconds": round(tts_seconds, 3),
        "tts_audio_seconds": round(audio.size / sample_rate, 3) if sample_rate else None,
        "tts_sample_rate": sample_rate,
        "whisper_load_seconds": round(load_seconds, 3),
        "stt_seconds": round(stt_seconds, 3),
        "transcript": transcript,
        "vad_speech_ratio": round(speech_ratio, 3),
        "echo_detected_on_playback": echo_detected,
        "echo_detected_on_delayed_playback": delayed_echo_detected,
        "echo_detected_on_noise": noise_as_echo,
        "microphone_device": mic_device,
        "microphone_rms": mic_rms,
        "resources_before": before.__dict__,
        "resources_after": after.__dict__,
        "wav_path": str(wav_path),
    }
    output_path = PROJECT_ROOT / "data" / "logs" / "fase2_benchmark.json"
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("PIXEL — medição da FASE 2")
    print(f"TTS: {tts_seconds:.2f}s para {report['tts_audio_seconds']}s de áudio")
    print(f"Whisper load: {load_seconds:.2f}s")
    print(f"STT: {stt_seconds:.2f}s")
    print(f"Transcrição: {transcript}")
    print(f"VAD speech ratio: {speech_ratio:.2f}")
    print(
        f"Eco no playback: {echo_detected} | eco atrasado: {delayed_echo_detected} | eco no ruído: {noise_as_echo}"
    )
    print(f"Microfone device={mic_device} RMS: {mic_rms}")
    print(f"Antes:  {before.render()}")
    print(f"Depois: {after.render()}")
    print(f"WAV: {wav_path}")
    print(f"Relatório: {output_path}")
    return 0


def _write_wav(path: Path, audio: np.ndarray, sample_rate: int) -> None:
    import wave

    pcm = np.clip(audio, -1.0, 1.0)
    pcm = (pcm * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm.tobytes())


if __name__ == "__main__":
    raise SystemExit(main())
