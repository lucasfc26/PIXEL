# Baixa os modelos do PIXEL (cerca de 3 GB, mais 6,6 GB do modelo de conversa).
# O PIXEL nunca baixa nada sozinho; só este script, quando você o executa.
param(
    [string]$Destino = "",
    [switch]$SemOllama
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Base = $PSScriptRoot
if (-not (Test-Path (Join-Path $Base "PIXEL.exe"))) { $Base = Split-Path -Parent $PSScriptRoot }
if (-not $Destino) { $Destino = Join-Path $Base "models" }

function Get-ModelFile([string]$Repo, [string]$Revision, [string]$File, [string]$Target) {
    if (Test-Path $Target) { Write-Host "Já existe: $Target"; return }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Target) | Out-Null
    Write-Host "Baixando $Repo/$File"
    # O nome .parte evita que um download interrompido pareça completo.
    & curl.exe -fL --retry 5 --retry-delay 10 -C - --progress-bar -o "$Target.parte" "https://huggingface.co/$Repo/resolve/$Revision/$File"
    if ($LASTEXITCODE -ne 0) { throw "Falha ao baixar $File. Rode o script de novo para continuar de onde parou." }
    Move-Item -Force "$Target.parte" $Target
}

function Get-Whisper([string]$Repo, [string]$Revision, [string[]]$Files) {
    $Cache = Join-Path $Destino ("whisper\models--" + $Repo.Replace("/", "--"))
    foreach ($File in $Files) { Get-ModelFile $Repo $Revision $File (Join-Path $Cache "snapshots\$Revision\$File") }
    New-Item -ItemType Directory -Force -Path (Join-Path $Cache "refs") | Out-Null
    [IO.File]::WriteAllText((Join-Path $Cache "refs\main"), $Revision)
}

$Destino = [IO.Path]::GetFullPath($Destino)
Write-Host "Modelos em: $Destino"

Get-Whisper "mobiuslabsgmbh/faster-whisper-large-v3-turbo" "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf" @("config.json", "preprocessor_config.json", "tokenizer.json", "vocabulary.json", "model.bin")
Get-Whisper "Systran/faster-whisper-small" "536b0662742c02347bc0e980a01041f333bce120" @("config.json", "tokenizer.json", "vocabulary.txt", "model.bin")

$Files = @("config.json", "LICENSE")
$Files += "duration_predictor.onnx", "text_encoder.onnx", "tts.json", "unicode_indexer.json", "vector_estimator.onnx", "vocoder.onnx" | ForEach-Object { "onnx/$_" }
$Files += "F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5" | ForEach-Object { "voice_styles/$_.json" }
foreach ($File in $Files) { Get-ModelFile "Supertone/supertonic-3" "3cadd1ee6394adea1bd021217a0e650ede09a323" $File (Join-Path $Destino "tts\supertonic-3\$File") }

foreach ($File in "config.json", "onnx/model_fp16.onnx", "voices/pm_santa.bin") {
    Get-ModelFile "onnx-community/Kokoro-82M-v1.0-ONNX" "1939ad2a8e416c0acfeecc08a694d14ef25f2231" $File (Join-Path $Destino "tts\kokoro-82m-v1.0-onnx\$File")
}
foreach ($File in "pt_BR-faber-medium.onnx", "pt_BR-faber-medium.onnx.json") {
    Get-ModelFile "rhasspy/piper-voices" "b35e8d70c72a6e090b48d2886a80bce91d8a9593" "pt/pt_BR/faber/medium/$File" (Join-Path $Destino "piper\$File")
}

if (-not $SemOllama) {
    if (Get-Command ollama -ErrorAction SilentlyContinue) {
        & ollama pull qwen3.5:9b
        if ($LASTEXITCODE -ne 0) { throw "O Ollama não baixou o modelo. Confira se ele está aberto." }
    }
    else {
        Write-Warning "Ollama não encontrado. Instale em https://ollama.com e rode: ollama pull qwen3.5:9b"
    }
}

if ($Destino -ne [IO.Path]::GetFullPath((Join-Path $Base "models"))) {
    Write-Host "Pasta diferente da padrão. Defina a variável PIXEL_MODELS_DIR como: $Destino"
}
Write-Host "Pronto."
