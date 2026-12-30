$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e ".[dev,speech,desktop,memory]"

Write-Host "Ambiente de desenvolvimento pronto."
Write-Host "Ative com: .\.venv\Scripts\Activate.ps1"
Write-Host "Diagnóstico: python main.py --diagnose"
