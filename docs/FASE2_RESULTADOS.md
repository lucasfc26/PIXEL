# Resultados da FASE 2

Data: 2026-12-30

## Modelos locais

- Faster-Whisper `small` em `E:\PIXEL-models\whisper`
- Piper `pt_BR-faber-medium` em `E:\PIXEL-models\piper`
- Silero VAD v6 ONNX em `E:\PIXEL-models\vad`

Whisper e VAD rodaram em CPU. A VRAM permaneceu perto de 1.0 GB, sem o LLM carregado nesta medição de voz.

## Medições reais

Frase TTS: `Olá, eu sou o PIXEL. Estou falando em português.`

- TTS: 0.77 s para gerar 3.53 s de áudio a 22050 Hz
- Carga do Whisper: 1.59 s
- STT: 2.57 s
- Transcrição: `Olá, eu sou o Pixel. Estou falando em Português.`
- VAD: 63% das janelas da fala sintetizada acima do limiar
- Eco: playback detectado = verdadeiro; playback atrasado = verdadeiro; ruído = falso
- Microfone escolhido automaticamente: device 2, RMS 0.0030
- RAM do sistema: 10466 MB → 10887 MB de 16271 MB
- VRAM: 1075 MB → 1037 MB de 8151 MB

Na FASE 2 o seletor automático preferia o microfone com mais sinal no ambiente, o que podia escolher a webcam. A partir da FASE 3 o PIXEL usa o microfone padrão do Windows, salvo quando `audio.input_device` estiver definido.

## O que foi validado automaticamente

- Captura de microfone
- VAD Silero em ONNX
- TTS Piper
- STT Faster-Whisper
- Segmentação de fala
- Detecção de eco por correlação com o áudio reproduzido
- Cancelamento de geração do LLM

A conversa falada completa, com barge-in enquanto o PIXEL fala, depende de teste ao vivo com o usuário:

```powershell
python main.py
```

Use fone de ouvido nos primeiros testes.