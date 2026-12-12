# Builds a single-file Windows .exe with PyInstaller.
# Usage (from the repo root):  powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --upgrade pip | Out-Null
& $py -m pip install -r pc\requirements.txt pyinstaller

# Heavy Qt modules we never use (keeps the .exe much smaller).
$excludes = @(
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
    "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtQuick", "PySide6.QtQml",
    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.Qt3DCore",
    "tkinter", "IPython", "fastapi", "uvicorn", "matplotlib"
)
$excludeArgs = @()
foreach ($m in $excludes) { $excludeArgs += @("--exclude-module", $m) }

# Close any running copy; Windows locks the file and makes the build fail.
Get-Process -Name "iPhoneBridge" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1

& $py -m PyInstaller --noconfirm --clean `
    --name "iPhoneBridge" `
    --onefile `
    --windowed `
    --collect-all pymobiledevice3 `
    --collect-all pmd_pytcp `
    --collect-all pmd_net_addr `
    --collect-all pmd_net_proto `
    --collect-all av `
    --copy-metadata pyimg4 `
    --hidden-import "serial.tools.list_ports" `
    @excludeArgs `
    run_pc.py

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller fallo con codigo $LASTEXITCODE. Revisa el log de arriba."
}

$exe = Join-Path $root "dist\iPhoneBridge.exe"
if (-not (Test-Path $exe)) {
    throw "PyInstaller termino pero no genero $exe"
}

Write-Host ""
Write-Host "Listo. Ejecutable en: $exe"
