# Flashes the pre-built ESP32 firmware onto a board connected by USB.
# No Arduino IDE needed: this uses esptool (installed automatically in the venv).
#
# Usage (repo root):
#   powershell -ExecutionPolicy Bypass -File scripts\flash_esp32.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\flash_esp32.ps1 -Port COM5
param(
    [string]$Port = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$bin = Join-Path $root "firmware\build\iPhoneBridge-esp32.bin"

if (-not (Test-Path $bin)) {
    throw "No encuentro el firmware '$bin'. Ejecuta antes scripts\build_firmware.ps1."
}

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }

# esptool is a tiny pure-Python package.
& $py -c "import esptool" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Instalando esptool..."
    & $py -m pip install --quiet esptool
}

function Get-Ports {
    $list = & $py -c "import serial.tools.list_ports as l; [print(p.device + '|' + (p.description or '')) for p in l.comports()]"
    return @($list | Where-Object { $_ -match "\|" })
}

if (-not $Port) {
    $ports = Get-Ports
    if ($ports.Count -eq 0) {
        throw "No hay ningún puerto serie. Conecta el ESP32 por USB (cable de datos)."
    }
    if ($ports.Count -eq 1) {
        $Port = ($ports[0] -split "\|")[0]
        Write-Host "Usando el único puerto encontrado: $Port"
    } else {
        Write-Host "Puertos disponibles:"
        foreach ($p in $ports) { Write-Host ("  " + ($p -replace "\|", "  ")) }
        throw "Hay varios puertos. Repite el comando con -Port COMx"
    }
}

Write-Host "Flasheando $bin en $Port ..."
& $py -m esptool --chip esp32 -p $Port -b 460800 --before default_reset --after hard_reset write_flash -z 0x0 $bin
if ($LASTEXITCODE -ne 0) {
    throw "esptool falló. Si dice 'Failed to connect', mantén pulsado BOOT al empezar a flashear."
}

Write-Host ""
Write-Host "Listo. El ESP32 ya tiene el firmware 'iPhone Bridge'."
Write-Host "Ahora empareja en el iPhone: Ajustes > Accesibilidad > Tocar >"
Write-Host "Asistencia táctil > Dispositivos > Bluetooth > iPhone Bridge."
