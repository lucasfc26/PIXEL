# Empacota o código do PIXEL sem modelos, venv ou dados locais.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root "dist"
$Stage = Join-Path $Dist "PIXEL"
if (Test-Path $Stage) {
    Remove-Item $Stage -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $Stage | Out-Null

$Include = @(
    "ai", "core", "desktop", "integrations", "infrastructure",
    "config", "prompts", "docs", "scripts", "tests",
    "main.py", "pyproject.toml", "README.md", "CHANGELOG.md", "AGENTS.md"
)
foreach ($item in $Include) {
    $source = Join-Path $Root $item
    if (Test-Path $source) {
        Copy-Item $source -Destination (Join-Path $Stage $item) -Recurse -Force
    }
}

$Zip = Join-Path $Dist "PIXEL.zip"
if (Test-Path $Zip) {
    Remove-Item $Zip -Force
}
Compress-Archive -Path $Stage -DestinationPath $Zip
Write-Host "Pacote gerado em $Zip"
Write-Host "Modelos, .venv e data\pixel.db ficaram de fora."
