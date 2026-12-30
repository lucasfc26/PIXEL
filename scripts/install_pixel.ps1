# Instala atalhos locais do PIXEL. Não baixa modelos.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $Python)) {
    $Python = Join-Path $Root ".venv\Scripts\python.exe"
}
if (-not (Test-Path $Python)) {
    throw "Ambiente .venv não encontrado. Rode scripts\setup_dev.ps1 primeiro."
}

$StartMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$ShortcutPath = Join-Path $StartMenu "PIXEL.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $Python
$Shortcut.Arguments = "`"$Root\main.py`""
$Shortcut.WorkingDirectory = $Root
$Shortcut.WindowStyle = 7
$Shortcut.Description = "PIXEL — assistente pessoal local"
$Shortcut.Save()

Write-Host "Atalho criado em $ShortcutPath"
Write-Host "Os modelos continuam em E:\PIXEL-models e não são baixados por este instalador."
