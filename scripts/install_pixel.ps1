# Instala atalhos locais do PIXEL. Não baixa modelos.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Exe = Join-Path $Root "dist\PIXEL\PIXEL.exe"
$Python = Join-Path $Root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $Python)) {
    $Python = Join-Path $Root ".venv\Scripts\python.exe"
}

if (Test-Path $Exe) {
    $Target = $Exe
    $Arguments = ""
    $WorkDir = Split-Path -Parent $Exe
}
elseif (Test-Path $Python) {
    $Target = $Python
    $Arguments = "`"$Root\main.py`""
    $WorkDir = $Root
}
else {
    throw "Nem dist\PIXEL\PIXEL.exe nem .venv foram encontrados. Rode scripts\package_pixel.ps1 ou scripts\setup_dev.ps1."
}

$StartMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$ShortcutPath = Join-Path $StartMenu "PIXEL.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $Target
$Shortcut.Arguments = $Arguments
$Shortcut.WorkingDirectory = $WorkDir
$Shortcut.WindowStyle = 7
$Shortcut.Description = "PIXEL — assistente pessoal local"
$Shortcut.Save()

Write-Host "Atalho criado em $ShortcutPath"
Write-Host "Destino: $Target"
Write-Host "Os modelos não são baixados por este instalador. Use scripts\download_models.ps1."
