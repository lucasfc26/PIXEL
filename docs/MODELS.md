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

O modelo `small` em INT8 usa cerca de 1.5 GB de RAM em benchmarks públicos. Isso compete com o LLM em uma máquina de 16 GB e precisa ser medido no hardware real.

## TTS

Piper, vozes `pt_BR` candidatas:

- `pt_BR-faber-medium` (pré-selecionada, teste de escuta pendente)
- `pt_BR-cadu-medium`
- `pt_BR-jeff-medium`
- `pt_BR-edresson-medium`

Licença dos datasets: CC0, conforme model cards do repositório `rhasspy/piper-voices`. Piper 1.5+ é necessário para as vozes medium atuais.

## Embeddings

Candidato: `intfloat/multilingual-e5-small`, em CPU, sob demanda.

## VAD

Silero VAD.
