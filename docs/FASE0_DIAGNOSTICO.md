# Diagnóstico da FASE 0

Data: 2026-12-30

## Ambiente encontrado

| Item | Especificação mestre | Máquina real |
| --- | --- | --- |
| CPU | AMD Ryzen 7 5700X | AMD Ryzen 5 5600X, 6 núcleos / 12 threads |
| GPU | NVIDIA RTX 5060, 8 GB | NVIDIA GeForce RTX 5060, 8151 MiB |
| Driver | — | 621.47, CUDA UMD 13.5 |
| RAM | 16 GB DDR4 3600 | 15.89 GB visíveis |
| Sistema | Windows 11 64-bit | Windows 11 Pro 64-bit, build 26300 |
| Python | 3.12 | 3.12.10 disponível; `py` padrão é 3.13 |
| Ollama | necessário | não instalado |
| CUDA Toolkit (`nvcc`) | verificar | não instalado |
| Microfone | necessário | vários endpoints ativos, incluindo EMEET C960 e headsets USB/Baseus |
| Git | recomendado | 2.55.0; repositório local ainda não existia no início da fase |

No momento da medição:

- GPU: 1525 MiB usados, 6338 MiB livres, 60 °C
- RAM livre: cerca de 4.21 GB, com vários aplicativos abertos
- Disco C: 34.8 GB livres
- Disco D: 45.5 GB livres
- Disco E: 210.3 GB livres

## Riscos

1. **Ollama ausente.** A FASE 1 não conversa offline até o runtime ser instalado.
2. **CPU diferente da especificação.** O 5600X tem menos núcleos que o 5700X. Whisper em CPU pode ficar mais lento; isso será medido na FASE 2.
3. **16 GB de RAM.** LLM + Whisper INT8 + desktop + apps do usuário competem pela mesma memória. RAM livre baixa no diagnóstico reforça o risco.
4. **VRAM já parcialmente ocupada.** Overlay NVIDIA, navegador e outros apps usavam cerca de 1.5 GB. O 7B Q4_K_M cabe em tese, mas o contexto e o desktop precisam ser medidos juntos.
5. **Pouco espaço em C: e D:.** Modelos devem ir para `E:/PIXEL-models`.
6. **CUDA Toolkit ausente.** Não bloqueia o Ollama, que usa o runtime do driver. Não instalar toolkit sem necessidade.
7. **Eco e barge-in.** Há alto-falantes e headsets. A FASE 2 precisa tratar eco; fone de ouvido será o cenário mais seguro para os primeiros testes.
8. **Python 3.13 como padrão do launcher.** O projeto deve fixar 3.12.

## Incompatibilidades

- A especificação cita Ryzen 7 5700X; o hardware real é Ryzen 5 5600X. O plano segue o hardware real.
- `qwen3.5:4b` existe no Ollama, mas é multimodal. Serve como fallback só depois de teste local.
- ffmpeg não está no PATH. A FASE 2 deve capturar áudio por biblioteca Python, sem depender de ffmpeg no sistema.

## Comandos para preparar a FASE 1

Estes comandos **não** foram executados automaticamente.

```powershell
# Ambiente Python
cd D:\Workspace\PIXEL
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,llm]"

# Ollama — instalar o aplicativo oficial, depois:
# definir OLLAMA_MODELS=E:\PIXEL-models
ollama pull qwen2.5:7b-instruct-q4_K_M
```

## Próximo passo

Revisar esta arquitetura. Com aprovação, iniciar a FASE 1: cliente Ollama, streaming, personalidade e interface provisória de texto.
