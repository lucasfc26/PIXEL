# PIXEL

Assistente pessoal local para Windows 11. O PIXEL conversa em português, mantém memória entre sessões e executa tarefas autorizadas no computador, sem depender de nuvem.

**Personal Intelligent eXperience & Everyday Logic**

## Status

Fase atual: **FASE 1 — LLM local**.

Já é possível conversar por texto com o PIXEL, offline, usando o Ollama.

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
pip install -e ".[dev]"
```

## Conversa por texto

O Ollama precisa estar em execução e o modelo `qwen2.5:7b-instruct-q4_K_M` disponível em `E:\PIXEL-models`.

```powershell
python main.py
```

## Diagnóstico

```powershell
python main.py --diagnose
python scripts\measure_llm.py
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

## Modelos

Os pesos de LLM, STT, TTS e embeddings **não** entram neste repositório. Guarde-os fora do Git, de preferência em um disco com espaço livre, por exemplo `E:\PIXEL-models`.

## Licença

Uso pessoal. Definir licença pública depois da FASE 1, se necessário.
