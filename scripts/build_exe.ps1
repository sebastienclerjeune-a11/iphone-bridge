# Builds a single-file Windows .exe and, when Inno Setup is available, the
# iPhoneBridge-Setup.exe installer.
#
# Usage (from the repo root):
#   powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -SkipTests
#   powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -SkipInstaller
#   powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -InstallInno
#
# Output:
#   dist\iPhoneBridge.exe          portable executable
#   release\iPhoneBridge.exe       portable copy
#   release\iPhoneBridge-Setup.exe installer (if Inno Setup is installed)
#   release\README.txt
#   release\SHA256SUMS.txt

param(
    [switch]$SkipTests,
    [switch]$SkipInstaller,
    [switch]$InstallInno
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Write-Step([string]$text) {
    Write-Host ""
    Write-Host "=== $text ===" -ForegroundColor Cyan
}

function Get-ProjectVersion {
    $versionFile = Join-Path $root "pc\version.py"
    $match = Select-String -Path $versionFile -Pattern '__version__\s*=\s*"([^"]+)"'
    if (-not $match) { throw "No se encontro __version__ en pc\version.py" }
    return $match.Matches[0].Groups[1].Value
}

$version = Get-ProjectVersion

Write-Step "1/8 Comprobar Python"
if (-not (Test-Path ".venv")) {
    Write-Host "Creando entorno virtual .venv..."
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        & py -3 -m venv .venv
    } else {
        & python -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear .venv" }
}

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "No existe $py" }
& $py --version
Write-Host "Version de iPhoneBridge: $version"

Write-Step "2/8 Instalar dependencias"
& $py -m pip install --upgrade pip | Out-Null
& $py -m pip install -r pc\requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw "Fallo al instalar dependencias de la aplicacion" }
& $py -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Fallo al instalar dependencias de pruebas" }

Write-Step "3/8 Generar icono"
$env:QT_QPA_PLATFORM = "offscreen"
& $py scripts\make_icon.py
if ($LASTEXITCODE -ne 0) { throw "Fallo al generar el icono" }
$env:QT_QPA_PLATFORM = ""

Write-Step "4/8 Ejecutar pruebas"
if ($SkipTests) {
    Write-Host "Pruebas omitidas (-SkipTests)." -ForegroundColor Yellow
} else {
    & $py -m pytest
    if ($LASTEXITCODE -ne 0) {
        throw "Las pruebas fallaron. Build abortado para no distribuir un ejecutable roto."
    }
    Write-Host "Pruebas superadas." -ForegroundColor Green
}

Write-Step "5/8 Construir ejecutable portable"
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
    --icon "assets\iPhoneBridge.ico" `
    --version-file "packaging\version_info.txt" `
    --add-data "assets\iPhoneBridge.png;assets" `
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
if (-not (Test-Path $exe)) { throw "PyInstaller termino pero no genero $exe" }
$exeItem = Get-Item $exe
Write-Host ("Ejecutable: {0} ({1:N0} bytes)" -f $exeItem.FullName, $exeItem.Length)

Write-Step "6/8 Verificar el ejecutable (self-test + GUI)"
$selftest = Join-Path $root "dist\selftest.txt"
Remove-Item $selftest -ErrorAction SilentlyContinue
$proc = Start-Process -FilePath $exe -ArgumentList "--selftest" -Wait -PassThru
if ($proc.ExitCode -ne 0) { throw "El self-test del .exe termino con codigo $($proc.ExitCode)" }
if (-not (Test-Path $selftest)) { throw "El .exe no genero selftest.txt" }
$result = Get-Content $selftest
$result | ForEach-Object { Write-Host "  $_" }
if (-not ($result -match "RESULT: PASS")) {
    throw "El self-test del .exe no paso. Revisa dist\selftest.txt"
}

$gui = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 8
if ($gui.HasExited) { throw "La interfaz se cerro sola (codigo $($gui.ExitCode))." }
Stop-Process -Id $gui.Id -Force
Start-Sleep -Milliseconds 500
$errorLog = Join-Path $root "dist\iPhoneBridge_error.log"
if (Test-Path $errorLog) {
    Get-Content $errorLog | Write-Host
    throw "La interfaz genero un registro de error."
}
Write-Host "Self-test y arranque de la interfaz: OK" -ForegroundColor Green

Write-Step "7/8 Preparar carpeta release"
$release = Join-Path $root "release"
if (Test-Path $release) { Remove-Item $release -Recurse -Force }
New-Item -ItemType Directory -Path $release | Out-Null
Copy-Item $exe (Join-Path $release "iPhoneBridge.exe") -Force
Copy-Item (Join-Path $root "packaging\RELEASE_README.txt") (Join-Path $release "README.txt") -Force
Copy-Item (Join-Path $root "assets\iPhoneBridge.ico") (Join-Path $release "iPhoneBridge.ico") -Force
$docs = Join-Path $root "docs"
if (Test-Path $docs) {
    Copy-Item $docs (Join-Path $release "docs") -Recurse -Force
}

Write-Step "8/8 Crear instalador"
if ($SkipInstaller) {
    Write-Host "Instalador omitido (-SkipInstaller)." -ForegroundColor Yellow
} else {
    $isccCandidates = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    )
    $iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

    if (-not $iscc -and $InstallInno) {
        $winget = Get-Command winget -ErrorAction SilentlyContinue
        if ($winget) {
            Write-Host "Instalando Inno Setup con winget..."
            & winget install --id JRSoftware.InnoSetup -e --silent `
                --accept-package-agreements --accept-source-agreements --disable-interactivity
            $iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
        }
    }

    if ($iscc) {
        Write-Host "Inno Setup: $iscc"
        & $iscc "/DAppVersion=$version" "packaging\iPhoneBridge.iss"
        if ($LASTEXITCODE -ne 0) { throw "Inno Setup fallo con codigo $LASTEXITCODE" }
        $setup = Join-Path $release "iPhoneBridge-Setup.exe"
        if (-not (Test-Path $setup)) { throw "Inno Setup no genero $setup" }
        $setupItem = Get-Item $setup
        Write-Host ("Instalador: {0} ({1:N0} bytes)" -f $setupItem.FullName, $setupItem.Length)
    } else {
        $msg = "Inno Setup 6 no esta instalado. El .exe portable esta listo en release\, " +
               "pero no se genero el instalador. Ejecuta este script con -InstallInno " +
               "o instala Inno Setup 6 desde https://jrsoftware.org/isinfo.php"
        Write-Warning $msg
    }
}

Write-Step "Hasheando archivos de release"
$hashLines = @()
Get-ChildItem $release -File -Recurse | Where-Object { $_.Name -ne "SHA256SUMS.txt" } | Sort-Object FullName | ForEach-Object {
    $relative = $_.FullName.Substring($release.Length + 1).Replace("\", "/")
    $hash = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()
    $hashLines += "$hash  $relative"
}
$hashLines | Set-Content (Join-Path $release "SHA256SUMS.txt") -Encoding ascii

Write-Step "RESUMEN"
Write-Host "Version:    $version"
Write-Host "Portable:   $exe"
Write-Host "Release:    $release"
Get-ChildItem $release -File | Select-Object Name, Length | Format-Table -AutoSize
Write-Host ""
Write-Host "Listo." -ForegroundColor Green
