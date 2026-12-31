# PIXEL

Assistente pessoal local para Windows 11. O PIXEL conversa em português, mantém memória entre sessões e executa tarefas autorizadas no computador, sem depender de nuvem.

**Personal Intelligent eXperience & Everyday Logic**

## Status

Fase atual: **FASE 6 — Experiência final**.

O PIXEL fica residente no Windows, conversa por voz ou texto, guarda memória, executa tarefas autorizadas e pode iniciar com o sistema, offline.

## Baixar e usar

1. Instale o [Ollama](https://ollama.com) e deixe-o aberto.
2. Baixe o `.zip` em [Releases](https://github.com/lucasfc26/PIXEL/releases) e extraia em uma pasta sua, com cerca de 15 GB livres.
3. Abra o PowerShell nessa pasta e baixe os modelos (cerca de 10 GB, uma única vez):

```powershell
powershell -ExecutionPolicy Bypass -File .\baixar_modelos.ps1
```

4. Abra o `PIXEL.exe`. A primeira carga leva de um a dois minutos. O Windows pode avisar que o programa não é assinado.

O PIXEL foi testado apenas em uma RTX 5060 de 8 GB com 16 GB de RAM. Sem placa NVIDIA, a escuta passa para a CPU e a conversa fica bem mais lenta.

Ajustes seus, como sites favoritos, vão em `config/local.yaml`, com a mesma estrutura de `config/settings.yaml`.

## Requisitos

- Windows 11 64-bit
- Python 3.12
- GPU NVIDIA com drivers atualizados (alvo: RTX 5060, 8 GB VRAM)
- 16 GB de RAM
- Microfone
- [Ollama](https://ollama.com) para o LLM local (instalação na FASE 1, com autorização)

## Instalação do ambiente de desenvolvimento

```powershell
git clone https://github.com/lucasfc26/PIXEL.git
cd PIXEL
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev,speech,desktop,memory]"
```

## Overlay

O Ollama precisa estar em execução. Os modelos de voz ficam na pasta `models`, em `app.models_dir` ou onde `PIXEL_MODELS_DIR` apontar; `scripts\download_models.ps1` baixa todos.

```powershell
python main.py
```

Depois da build:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\package_pixel.ps1
.\dist\PIXEL\PIXEL.exe
```

O overlay usa o microfone padrão do Windows. O botão `Mic` silencia ou religa a conversa. Clique na esfera ou use `Ctrl+Shift+Space` para abrir o painel. A bandeja do sistema permite reabrir, configurar ou encerrar o PIXEL. A voz padrão é a Paulista. Diga "muda pra voz da Júlia", do Bruno, da Marina ou do Santa para trocar.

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

Componentes incluídos no executável: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Copyright (C) 2026 lucasfc26. O PIXEL é software livre sob a [GPL-3.0](LICENSE), sem garantia. Quem distribuir o programa ou uma versão modificada precisa oferecer o código-fonte sob a mesma licença. Os modelos têm licenças próprias.
