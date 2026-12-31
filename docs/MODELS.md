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
| Principal | `qwen3.5:9b` | 6.6 GB |
| Reserva | `qwen2.5:7b-instruct-q4_K_M` | 4.7 GB |

Observações:

- `qwen3.5:9b` é multimodal e inclui projetor de visão. O PIXEL usa só texto.
- O modo thinking fica desligado nas chamadas do PIXEL, para a voz não esperar um raciocínio longo.
- Não executar os dois modelos ao mesmo tempo.
- Contexto inicial: 4096 tokens.

Instalação do modelo principal, com autorização:

```powershell
$env:OLLAMA_MODELS = "E:\PIXEL-models"
ollama pull qwen3.5:9b
```

Medição local em 2026-12-30: cerca de 7.5 GB de VRAM com o `qwen3.5:9b` carregado em contexto 4096. A RTX 5060 fica justa, com cerca de 0.4 GB livres.

O modelo fica na VRAM por `llm.keep_alive` (30 minutos) depois da última conversa, porque recarregar do disco levou cerca de 56 s. Diminua esse valor para liberar a placa mais cedo.

## STT

- Faster-Whisper `large-v3-turbo` na placa de vídeo, `int8_float16`, cerca de 1 GB de VRAM
- Reserva: `small` em CPU, INT8, com `stt.hotwords`
- As bibliotecas CUDA são as que o Ollama já instala, em `lib/ollama/cuda_v12`
- Idioma `pt`
- `stt.hotwords` com os nomes usados nos comandos
- Cache local: `E:/PIXEL-models/whisper`

Comparação em 2026-12-30, em CPU, com 40 áudios de voz sintetizada (metade com ruído) e `stt.hotwords` ligado:

| Modelo | Comandos | Tempo por frase | Só ruído |
| --- | --- | --- | --- |
| `small`, beam 5 | 19/24 | 1,98 s com threads padrão | texto vazio |
| `large-v3-turbo` na CPU, beam 1 | 22/24 | 5,85 s com 8 threads | inventa "E aí" |
| `large-v3-turbo` na placa, beam 5, sem hotwords | 18/24 | 0,21 s | inventa "E aí" ou "Obrigado." |

Em voz sintetizada o turbo não acertou mais comandos que o `small`; ele foi adotado na placa pela velocidade e aguarda avaliação com voz humana. Para caber, o LLM usa `gpu_layers: 27` de 33; com 24 camadas ele gerou cerca de 20 tokens/s, contra 66 inteiro na placa. O VAD evita enviar ruído puro ao Whisper. `stt.cpu_threads: 8` baixou uma frase curta no `small` de 1,8 s para 1,4 s.

Na FASE 2, a carga do modelo levou 1.59 s e a transcrição de 3.5 s de áudio levou 2.57 s.

## TTS

Voz atual: `supertonic-M2` (masculina), do [Supertonic 3](https://huggingface.co/Supertone/supertonic-3)

- Pasta: `E:/PIXEL-models/tts/supertonic-3`, cerca de 400 MB
- CPU, 8 threads, 8 passos: 0,5 a 1 s por frase, contra cerca de 0,1 s do Piper
- Em conversa com o LLM carregado, a fala começou entre 2,5 e 4,1 s depois da pergunta, sem pausas entre as frases
- Pacote `supertonic` MIT; pesos sob BigScience OpenRAIL-M, que proíbe imitar pessoas sem consentimento, entre outros usos
- `tts.steps` menor (mínimo 5) responde antes, com menos qualidade

Vozes que o usuário alterna pelo nome ("muda pra voz da Júlia"):

| Nome | Voz | Motor |
| --- | --- | --- |
| Paulista | M2 | Supertonic |
| Bruno | M4 | Supertonic |
| Júlia | F2 | Supertonic |
| Marina | F4 | Supertonic |
| Santa | pm_santa | [Kokoro 82M](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX), Apache-2.0, em `E:/PIXEL-models/tts/kokoro-82m-v1.0-onnx` |
| Faber, Dii | `pt_BR-faber-medium`, `pt_BR-dii-high` | Piper |

O Kokoro usa `phonemizer`, que é GPL-3.0, como o Piper.

Reserva: Piper `pt_BR-faber-medium` (masculina), usada se a voz escolhida não carregar

Arquivos da reserva:

- `E:/PIXEL-models/piper/pt_BR-faber-medium.onnx`
- `E:/PIXEL-models/piper/pt_BR-faber-medium.onnx.json`

Licença do dataset: CC0. O pacote `piper-tts` 1.9.3 é GPL-3.0-or-later.

Outras candidatas oficiais: `pt_BR-cadu-medium`, `pt_BR-jeff-medium`, `pt_BR-edresson-medium`. Todas as vozes `pt_BR` oficiais do Piper são masculinas.

O PIXEL não baixa modelos automaticamente.

## Embeddings

Candidato: `intfloat/multilingual-e5-small`, em CPU, sob demanda.

## VAD

Silero VAD v6 em ONNX: `E:/PIXEL-models/vad/silero_vad_v6.onnx`

A execução usa `onnxruntime` em CPU, sem PyTorch.
