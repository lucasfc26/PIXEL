# Gera o executável do PIXEL sem modelos, venv ou dados locais.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$PyInstaller = Join-Path $Root ".venv\Scripts\pyinstaller.exe"
$Dist = Join-Path $Root "dist"
$Stage = Join-Path $Dist "PIXEL"

if (-not (Test-Path $Python)) {
    throw "Ambiente .venv não encontrado. Rode scripts\setup_dev.ps1 primeiro."
}
if (-not (Test-Path $PyInstaller)) {
    & $Python -m pip install "pyinstaller>=6.11,<7"
}

# A memória e os ajustes de quem já usa este executável não entram no pacote, mas voltam depois.
$Keep = Join-Path $Dist "PIXEL-dados"
if (Test-Path (Join-Path $Stage "data")) {
    if (Test-Path $Keep) { throw "Já existe $Keep, de uma build interrompida. Guarde esses dados antes de continuar." }
    Move-Item (Join-Path $Stage "data") $Keep
}
if (Test-Path $Stage) {
    Remove-Item $Stage -Recurse -Force
}

Push-Location $Root
try {
    & $PyInstaller --noconfirm --clean (Join-Path $Root "pixel.spec")
}
finally {
    Pop-Location
}

if (-not (Test-Path (Join-Path $Stage "PIXEL.exe"))) {
    throw "A build não gerou dist\PIXEL\PIXEL.exe."
}

foreach ($item in @("config", "prompts")) {
    Copy-Item (Join-Path $Root $item) -Destination (Join-Path $Stage $item) -Recurse -Force
}
Get-ChildItem (Join-Path $Stage "config") -Filter "*local.yaml" | Remove-Item -Force
Copy-Item (Join-Path $Root "scripts\download_models.ps1") (Join-Path $Stage "baixar_modelos.ps1")
Copy-Item (Join-Path $Root "THIRD_PARTY_NOTICES.md") $Stage
Copy-Item (Join-Path $Root "LICENSE") $Stage
New-Item -ItemType Directory -Force -Path (Join-Path $Stage "data") | Out-Null

$Version = (Select-String -Path (Join-Path $Root "pyproject.toml") -Pattern '^version = "(.+)"').Matches[0].Groups[1].Value
$Zip = Join-Path $Dist "PIXEL-$Version-windows-x64.zip"
if (Test-Path $Zip) {
    Remove-Item $Zip -Force
}
& "$env:SystemRoot\System32\tar.exe" -a -c -f $Zip -C $Dist PIXEL
if ($LASTEXITCODE -ne 0) { throw "Falha ao gerar $Zip." }

if (Test-Path $Keep) {
    Remove-Item (Join-Path $Stage "data") -Recurse -Force
    Move-Item $Keep (Join-Path $Stage "data")
}
$Local = Join-Path $Root "config\local.yaml"
if (Test-Path $Local) { Copy-Item $Local (Join-Path $Stage "config\local.yaml") }
Write-Host "Executável gerado em $Stage\PIXEL.exe"
Write-Host "Pacote gerado em $Zip"
Write-Host "Modelos, .venv e data\pixel.db ficaram de fora."
