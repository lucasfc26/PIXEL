# Changelog

## [0.6.6] — 2026-12-30

### Fixed

- O executável não abre mais terminais sem parar. O Diagnóstico media a placa de vídeo a cada 1,5 s mesmo escondido, e isso também travava as janelas. Agora mede só enquanto está aberto, fora da linha da interface.

### Added

- Licença GPL-3.0, válida também para a versão 0.6.5. Os próximos pacotes incluem o arquivo `LICENSE`.

## [0.6.5] — 2026-12-30

### Changed

- A voz padrão passou a ser a masculina M2 do Supertonic 3, escolhida pelo usuário entre 13 amostras. Roda na CPU.
- Quem ainda usava o Faber salvo passa para a voz nova uma única vez; escolher o Faber depois disso é respeitado.
- Se a voz escolhida não carregar, o PIXEL fala com o Faber.

### Fixed

- O log é gravado na pasta do PIXEL, e não na pasta de onde ele foi aberto.
- O executável mostra uma janela quando falta o Ollama ou um modelo, em vez de fechar calado.

### Added

- Vozes para alternar pedindo pelo nome: Paulista, Bruno, Júlia, Marina (Supertonic) e Santa (Kokoro), além de Faber e Dii. "Voz masculina" é o Paulista e "voz feminina" é a Júlia.
- `scripts/download_models.ps1` baixa os modelos em revisões fixas; vai no pacote como `baixar_modelos.ps1`.
- `config/local.yaml` guarda ajustes pessoais, fora do Git e do pacote.
- Os modelos podem ficar em `PIXEL_MODELS_DIR`, em `app.models_dir` ou na pasta `models` ao lado do programa.
- Endereços de site, preços, horas e decimais são escritos por extenso antes da fala.

## [0.6.4] — 2026-12-30

### Added

- "Entra no exemplo.com.br" abre o site no navegador. `web.favorite_sites` corrige endereços ouvidos com letras trocadas.
- "Muda o microfone pro USB" e "troca o fone pro Baseus" mudam o dispositivo padrão do Windows.
- "Fecha ela" fecha o último programa citado.

### Changed

- A escuta usa o `large-v3-turbo` na placa de vídeo, com volta automática ao `small` na CPU. O LLM cede cinco camadas para a RAM (`llm.gpu_layers`).
- O áudio acompanha o fone e o microfone padrão do Windows, sem reiniciar. Preferências antigas, salvas por número, são ignoradas porque o Windows muda esses números.
- Uma ordem clara de fechar um programa não pede mais confirmação. Verbo mal ouvido ou pedido vindo do modelo ainda pede.
- O silêncio que encerra a fala passou de 650 para 900 ms.

### Fixed

- O PIXEL não diz mais que abriu, fechou ou vai abrir algo sem uma ferramenta ter confirmado.
- "Não fechou não" deixou de ser entendido como resposta negativa.

## [0.6.3] — 2026-12-30

### Fixed

- "Fecha a calculadora" fecha, em vez de abrir outra. Fechar agora equivale a clicar no X, então o programa ainda pode pedir para salvar.
- "Sim." com pontuação e variações como "pode fechar" confirmam a ação. Uma confirmação antiga perde a validade se o assunto mudar.
- Palavras comuns como "fizeram" e "sombria" não disparam mais consulta de RAM ou volume.
- "Abre o Edge" não encontra mais o atualizador do Edge. Procurar um programa ausente não trava mais por segundos.
- A escuta guarda os 320 ms anteriores à fala, e a frase que interrompe o PIXEL não perde o começo.
- As frases são sintetizadas durante a reprodução, sem pausa entre elas.
- Uma falha do Ollama não encerra mais a escuta.

### Added

- Pesquisa no Google ou no YouTube, aberta no navegador do usuário e somente a pedido.
- Vocabulário de comandos para o Whisper em `stt.hotwords`.
- `stt.cpu_threads`, em 8, para transcrever mais rápido.
- `llm.keep_alive` e carga antecipada do modelo ao iniciar.

### Changed

- Personalidade mais solta, com exemplos de tom. Temperatura padrão 0.7; a escolha de ferramentas usa no máximo 0.2.
- Conversa casual usa uma única geração. Comandos simples respondem sem passar pelo LLM.
- A memória só extrai fatos de falas pessoais, em segundo plano, e ignora medições antigas já gravadas.

## [0.6.2] — 2026-12-30

### Added

- Executável Windows `dist/PIXEL/PIXEL.exe`, gerado por `scripts/package_pixel.ps1`, sem modelos.

### Changed

- O modelo principal passou a ser `qwen3.5:9b`. O Qwen2.5 7B permanece como reserva.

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
