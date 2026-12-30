# Changelog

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
