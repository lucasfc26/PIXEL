# Resultados da FASE 6

Data: 2026-12-30

## Entrega

O PIXEL fica pronto para uso diário:

- Overlay com estados coloridos e botão rápido de microfone.
- Configurações completas: geral, voz, inteligência, aparência, memória e segurança.
- Inicialização com o Windows, opcional.
- Painel de diagnóstico com CPU, RAM, GPU, VRAM, modelos, latência e microfone.
- Executável Windows em `dist/PIXEL/PIXEL.exe`, sem modelos.
- Pacote `dist/PIXEL.zip` com o executável e os arquivos de configuração.
- Instalador de atalho em `scripts/install_pixel.ps1`.

## Correções da revisão da FASE 5

A conversa ao vivo mostrou que o modelo dizia ter aberto a calculadora sem abrir, e inventava processos ao falar de RAM. Pedidos claros agora executam a ferramenta direto. A memória deixa de gravar processos inventados.

## Voz

A voz feminina autorizada `pt_BR-dii-high` foi baixada para `E:\PIXEL-models\piper` e validada no Piper. Licença: uso não comercial.

Na revisão, a voz padrão voltou a ser `pt_BR-faber-medium`. O PIXEL pode alternar entre Faber e Dii pelas ferramentas `list_voices` e `set_voice`, ou pela configuração de voz.

## Correções da revisão da FASE 6

A conversa ao vivo mostrou RAM inventada, troca de voz só no discurso e memória gravando medições falsas. O modelo agora recebe as ferramentas autorizadas em todo turno útil. A resposta falada usa os números reais da ferramenta. Pedidos truncados de RAM consultam o sistema. A memória ignora snapshots de RAM e alegações de troca de voz.

## Como revisar

```powershell
.\.venv\Scripts\python.exe main.py
.\dist\PIXEL\PIXEL.exe
```

Peça "abre a calculadora", "quanto de RAM está em uso?" e "volta para a voz do Faber". Abra Diagnóstico no painel ou na bandeja.
