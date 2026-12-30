# Changelog

## [0.6.1] — 2026-12-30

### Fixed

- O PIXEL consulta o computador em todo turno que não seja cumprimento curto e só fala números depois do resultado real da ferramenta.
- Frases truncadas de RAM, como "quantidade de berrando o sistema", passam a consultar o estado verdadeiro da máquina.
- A troca de voz entre Faber e Dii agora recarrega o Piper de verdade.
- A memória deixa de gravar medições passageiras de RAM e afirmações falsas de troca de voz.
- A voz padrão voltou a ser `pt_BR-faber-medium`. A temperatura padrão caiu para 0.4.
- O PIXEL deixa de recitar as próprias permissões em conversa casual.

## [0.6.0] — 2026-12-30

### Added

- Configurações completas, diagnóstico, inicialização com o Windows, pacote e instalador de atalho.
- Voz feminina `pt_BR-dii-high`.

### Fixed

- Pedidos claros como abrir a calculadora e consultar RAM agora executam a ferramenta de verdade.
- A memória deixa de gravar processos inventados pelo modelo.

## [0.5.0] — 2026-12-30

### Added

- Tool Registry tipado com permissões automático, confirmação e bloqueado.
- Ferramentas de sistema, áudio, aplicativos, arquivos e produtividade.
- Botão rápido de microfone mudo/ligado no overlay.

### Changed

- O PIXEL consulta o computador por ferramentas em vez de inventar medições.
- Comandos irrestritos de terminal continuam bloqueados.

## [0.4.0] — 2026-12-30

### Added

- Memória persistente em SQLite com migração inicial.
- Histórico de conversas entre sessões.
- Extração de fatos duradouros e gravação explícita com "lembre que".
- Busca textual e semântica local, sem modelo extra.
- Inspeção e exclusão de memórias no painel e no chat de texto.

### Fixed

- O Whisper não usa mais um prompt inicial que vazava para a transcrição.
- O prompt de sistema impede o PIXEL de inventar estado do computador ou troca de voz.
- O barge-in ficou mais exigente para reduzir cortes acidentais.

## [0.3.0] — 2026-12-30

### Added

- Overlay desktop PySide6, sem bordas, sempre no topo, arrastável e redimensionável.
- Estados visuais IDLE, LISTENING, PROCESSING, SPEAKING e ERROR.
- Painel expandido com conversa atual, interrupção, microfone, histórico da sessão e configurações.
- System tray, atalho global `Ctrl+Shift+Space` e posição persistente.
- Configurações iniciais de aparência, volume e dispositivos de áudio.

### Changed

- O microfone padrão passa a ser o dispositivo padrão do Windows.
- A transcrição usa `beam_size` 5 e um prompt inicial em português.
- O barge-in exige fala sustentada para reduzir cortes acidentais.

## [0.2.0] — 2026-12-30

### Added

- Captura contínua de microfone com fila limitada e conversão para 16 kHz.
- Silero VAD em ONNX, sem PyTorch.
- Faster-Whisper `small` em CPU/INT8.
- Piper TTS com a voz `pt_BR-faber-medium`.
- Segmentação de texto para começar a falar antes do fim da resposta.
- Interrupção por voz (barge-in) e cancelamento de reprodução/geração.
- Proteção inicial contra eco por correlação com o áudio reproduzido.
- Interface provisória de voz (`python main.py`) e chat de texto (`python main.py --chat`).

## [0.1.0] — 2026-12-30

### Added

- Cliente local do Ollama com streaming, timeout e detecção de runtime/modelo.
- Personalidade configurável e prompt de sistema em `prompts/system_ptbr.md`.
- Contexto básico de sessão com limite de tokens.
- Interface provisória de texto (`python main.py`).
- Medição de latência, RAM, VRAM e velocidade (`python scripts/measure_llm.py`).
- Testes unitários com mock e teste de integração com o runtime local.

## [0.0.1] — 2026-12-30

### Added

- Fundação da FASE 0: estrutura do projeto, configuração, diagnóstico de ambiente e documentação inicial.
- Regras permanentes de desenvolvimento em `.cursor/rules/pixel-master.mdc`.
- `.gitignore` excluindo modelos, bancos locais e artefatos de runtime.
