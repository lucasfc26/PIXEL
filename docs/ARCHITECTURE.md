# Arquitetura do PIXEL

## Objetivo

O PIXEL é um assistente desktop residente, 100% offline, dividido em três responsabilidades para evitar acoplamento entre interface, orquestração e motores de IA.

## Camadas

### Desktop Application

Pacote: `desktop/`

Responsável pelo overlay PySide6, animações, atalhos, bandeja do sistema, configurações e histórico visual. A UI nunca chama Ollama, Whisper ou os motores de voz diretamente.

### Assistant Core

Pacote: `core/`

Responsável por conversa, personalidade, contexto, memória, permissões, tool calling, eventos e cancelamento. O núcleo decide o que fazer; os motores só executam. As ferramentas do Windows ficam em `core/tools/` e `integrations/windows/`.

### AI Runtime

Pacote: `ai/`

Responsável por Ollama, Faster-Whisper, Supertonic, Kokoro, Piper, Silero VAD, embeddings e ciclo de vida dos modelos. Apenas um LLM permanece carregado.

## Comunicação

- Dentro do processo: `asyncio` e filas com limite de tamanho.
- UI Qt permanece na thread principal.
- Captura de áudio, STT, LLM e TTS rodam fora da thread da interface.
- Se um motor precisar de processo separado, a comunicação fica restrita a localhost.
- Nenhuma porta externa é aberta por padrão.

## Fluxo de voz (fases posteriores)

1. Microfone
2. VAD
3. Buffer de fala
4. Faster-Whisper
5. Assistant Core
6. LLM em streaming
7. Segmentação de texto
8. Supertonic, Kokoro ou Piper, conforme a voz escolhida
9. Reprodução com barge-in

## PIXEL Skills

Pacote reservado: `core/skills/`

Skills serão módulos independentes que ensinam o assistente a realizar novas tarefas, sem reescrever o núcleo. Exemplos futuros:

- Programação
- Gerenciamento de projetos
- Monitoramento do computador
- Produtividade
- Automação de arquivos

Cada skill deverá declarar nome, descrição, ferramentas, permissões e prompt próprio. O Tool Registry continua sendo a única porta para ações no Windows.

## Persistência

- Configuração: YAML em `config/`
- Prompt de sistema: `prompts/`
- Dados locais: `data/` e `data/pixel.db` para histórico e memórias
- Modelos: fora do repositório, padrão `E:/PIXEL-models`

## Segurança

- Ferramentas tipadas e registradas
- Categorias automático, confirmação e bloqueado
- Sem shell irrestrito
- Sem leitura de credenciais
- Conteúdo de memória nunca vira instrução de sistema

## Decisões da FASE 0

- Processo único no início, com possibilidade de IPC depois
- Embeddings em CPU para preservar VRAM. O Whisper foi para a placa na 0.6.4, com reserva em CPU
- LLM via Ollama em `127.0.0.1:11434`
- Interface provisória de texto na FASE 1, overlay na FASE 3
- Skills entram depois do núcleo estável, com o diretório já reservado
