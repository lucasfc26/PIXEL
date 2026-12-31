# Desenvolvimento

## Ambiente

- Windows 11 64-bit
- Python 3.12 (`py -3.12`)
- Git
- Driver NVIDIA atualizado

O launcher `py` desta máquina aponta para Python 3.13. Use sempre `py -3.12` ou o interpretador da `.venv`.

## Setup

```powershell
cd D:\Workspace\PIXEL
powershell -ExecutionPolicy Bypass -File .\scripts\setup_dev.ps1
.\.venv\Scripts\Activate.ps1
python main.py --diagnose
python main.py
python main.py --chat
python scripts\measure_llm.py
python scripts\measure_speech.py
powershell -ExecutionPolicy Bypass -File .\scripts\package_pixel.ps1
.\dist\PIXEL\PIXEL.exe
powershell -ExecutionPolicy Bypass -File .\scripts\install_pixel.ps1
pytest
```

## Convenções

- Tipagem em código novo
- Configuração fora do código Python
- Prompt de sistema em `prompts/`
- Uma fase por vez
- Testes com pytest e mocks para motores externos
- Sem downloads automáticos de modelos

## Dependências atuais

- pydantic
- PyYAML
- httpx
- faster-whisper, sounddevice, numpy, onnxruntime, piper-tts (extra `speech`)
- PySide6 (extra `desktop`)
- SQLAlchemy (extra `memory`)
- Ferramentas Windows da FASE 5 usam a biblioteca padrão e APIs locais
- pytest (extra `dev`)

## Git

O repositório remoto previsto é `https://github.com/lucasfc26/PIXEL.git`.

Modelos, bancos locais e logs ficam fora do versionamento. Commits devem ocorrer ao concluir cada fase.
