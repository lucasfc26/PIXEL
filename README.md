# PIXEL

Assistente pessoal local para Windows 11. O PIXEL conversa em português, mantém memória entre sessões e executa tarefas autorizadas no computador, sem depender de nuvem.

**Personal Intelligent eXperience & Everyday Logic**

## Status

Fase atual: **FASE 6 — Experiência final**.

O PIXEL fica residente no Windows, conversa por voz ou texto, guarda memória, executa tarefas autorizadas e pode iniciar com o sistema, offline.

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
pip install -e ".[dev,speech,desktop,memory]"
```

## Overlay

O Ollama precisa estar em execução. Os modelos de voz ficam em `E:\PIXEL-models`.

```powershell
python main.py
```

O overlay usa o microfone padrão do Windows. O botão `Mic` silencia ou religa a conversa. Clique na esfera ou use `Ctrl+Shift+Space` para abrir o painel. A bandeja do sistema permite reabrir, configurar ou encerrar o PIXEL. A voz padrão é Faber; Dii continua disponível nas configurações.

## Conversa por voz no terminal

```powershell
python main.py --voice
```

Fone de ouvido reduz eco. Para interromper o PIXEL, fale enquanto ele responde.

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
- [Resultados da FASE 3](docs/FASE3_RESULTADOS.md)
- [Resultados da FASE 4](docs/FASE4_RESULTADOS.md)

## Modelos

Os pesos de LLM, STT, TTS e embeddings **não** entram neste repositório. Guarde-os fora do Git, de preferência em um disco com espaço livre, por exemplo `E:\PIXEL-models`.

## Licença

Uso pessoal. Definir licença pública depois da FASE 1, se necessário.
