# Modelos

O modelo principal foi baixado na FASE 1 para `E:\PIXEL-models`.

## Armazenamento

Padrão proposto: `E:/PIXEL-models`

Motivo: C: e D: têm pouco espaço livre. Modelos não entram no Git.

Variável opcional: `OLLAMA_MODELS` apontando para o mesmo diretório, depois da instalação do Ollama.

## LLM

Runtime: Ollama, somente localhost.

| Papel | Tag validada na biblioteca Ollama | Tamanho publicado |
| --- | --- | --- |
| Principal | `qwen2.5:7b-instruct-q4_K_M` | 4.7 GB |
| Alternativo | `qwen3.5:4b` | 3.3–4.0 GB |

Observações:

- `qwen2.5:7b` e `qwen2.5:7b-instruct` apontam para o mesmo digest Q4_K_M da tag explícita.
- `qwen3.5:4b` é multimodal e inclui projetor de visão. O PIXEL usará só texto, mas o consumo real precisa ser medido.
- Não executar os dois modelos ao mesmo tempo.
- Contexto inicial: 4096 tokens.

Instalação realizada na FASE 1:

```powershell
$env:OLLAMA_MODELS = "E:\PIXEL-models"
ollama pull qwen2.5:7b-instruct-q4_K_M
```

Medição local: cerca de 5.9 GB de VRAM com o modelo carregado em contexto 4096, 100% GPU.

## STT

- Faster-Whisper `small`
- CPU
- INT8
- Idioma `pt`
- Cache local: `E:/PIXEL-models/whisper`

Na FASE 2, a carga do modelo levou 1.59 s e a transcrição de 3.5 s de áudio levou 2.57 s.

## TTS

Voz atual: `pt_BR-dii-high` (feminina)

Arquivos:

- `E:/PIXEL-models/piper/pt_BR-dii-high.onnx`
- `E:/PIXEL-models/piper/pt_BR-dii-high.onnx.json`

A voz anterior `pt_BR-faber-medium` permanece em disco.

Licença do dataset: CC0. O pacote `piper-tts` 1.9.3 é GPL-3.0-or-later.

Outras candidatas oficiais: `pt_BR-cadu-medium`, `pt_BR-jeff-medium`, `pt_BR-edresson-medium`. Todas as vozes `pt_BR` oficiais do Piper são masculinas.

A voz feminina Dii (`pt_BR-dii`) existe fora do catálogo oficial e não está instalada em `E:\PIXEL-models`. O PIXEL não baixa modelos automaticamente.

## Embeddings

Candidato: `intfloat/multilingual-e5-small`, em CPU, sob demanda.

## VAD

Silero VAD v6 em ONNX: `E:/PIXEL-models/vad/silero_vad_v6.onnx`

A execução usa `onnxruntime` em CPU, sem PyTorch.
