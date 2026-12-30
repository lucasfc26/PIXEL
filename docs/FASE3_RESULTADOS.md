# Resultados da FASE 3

Data: 2026-12-30

## Entrega

O PIXEL passa a ser um assistente residente no Windows:

- Overlay PySide6 sem bordas, transparente, sempre no topo e arrastável.
- Estados IDLE, LISTENING, PROCESSING, SPEAKING e ERROR.
- Painel expandido com conversa atual, transcrição, interrupção, microfone, histórico da sessão e configurações.
- System tray, atalho `Ctrl+Shift+Space`, redimensionamento e posição persistente.
- Configurações iniciais de opacidade, tamanho, animações, volume, microfone e saída de áudio.

A interface não chama Ollama, Whisper ou Piper diretamente. O loop de voz roda fora da thread da UI.

## Ajustes de voz pedidos na revisão da FASE 2

- Microfone padrão do Windows: headset USB, device 1.
- Whisper com `beam_size` 5 e prompt inicial em português.
- Barge-in com limiar 0.78 e 4 blocos consecutivos de fala, para reduzir cortes acidentais.

## Verificação ao vivo

- Overlay visível no canto inferior direito, sempre no topo, com estados `Disponível`, `Escutando`, `Processando` e `Falando`.
- Microfone em uso: `Microfone do Headset (usb audio`, device 1.
- Transcrição com o headset: `Bem, tá tranquilo aí, cara?` e `Entendi, aí você vai ficar sempre nessa bolinha aí do meu lado aí, é?`
- Painel expandido mostrou transcrição, resposta, interrupção, microfone, histórico da sessão e configurações.
- Diálogo de configurações abriu na frente do painel, com microfone padrão do Windows.
- Ícone da bandeja apareceu com o tooltip `PIXEL`.

## Como testar

```powershell
python main.py
```

Clique na esfera para abrir o painel. Use a bandeja para reabrir o overlay ou encerrar o PIXEL.
