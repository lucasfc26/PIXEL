# PIXEL

Assistente pessoal local para Windows 11. O PIXEL conversa em português, mantém memória entre sessões e executa tarefas autorizadas no computador, sem depender de nuvem.

**Personal Intelligent eXperience & Everyday Logic**

## Status

Fase atual: **FASE 2 — Speech engine**.

Já é possível conversar por voz ou por texto, offline.

## Requisitos

- Windows 11 64-bit
- Python 3.12
- GPU NVIDIA com drivers atualizados (alvo: RTX 5060, 8 GB VRAM)
- 16 GB de RAM
- Microfone
- [Ollama](https://ollama.com) para o LLM local (instalação na FASE 1, com autorização)

## Instalação do ambiente de desenvolvimento

```powershell
cd D:\Workspace\PIXEL
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev,speech]"
```

## Conversa por voz

O Ollama precisa estar em execução. Os modelos de voz ficam em `E:\PIXEL-models`.

```powershell
python main.py
```

Fone de ouvido reduz eco nos primeiros testes. Para interromper o PIXEL, basta falar enquanto ele responde.

## Conversa por texto

```powershell
python main.py --chat
```

## Diagnóstico

```powershell
python main.py --diagnose
python scripts\measure_llm.py
python scripts\measure_speech.py
```

## Testes

```powershell
pytest
```

## Documentação

- [Especificação mestre](docs/MASTER_SPEC.md)
- [Arquitetura](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Desenvolvimento](docs/DEVELOPMENT.md)
- [Modelos](docs/MODELS.md)
- [Segurança](docs/SECURITY.md)
- [Diagnóstico da FASE 0](docs/FASE0_DIAGNOSTICO.md)
- [Resultados da FASE 1](docs/FASE1_RESULTADOS.md)
- [Resultados da FASE 2](docs/FASE2_RESULTADOS.md)

## Modelos

Os pesos de LLM, STT, TTS e embeddings **não** entram neste repositório. Guarde-os fora do Git, de preferência em um disco com espaço livre, por exemplo `E:\PIXEL-models`.

## Licença

Uso pessoal. Definir licença pública depois da FASE 1, se necessário.
