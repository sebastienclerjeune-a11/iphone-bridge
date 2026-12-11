# Compiles firmware\esp32_hid into a single flashable .bin (no Arduino IDE).
#
# One-time setup (this script does it for you on first run):
#   - downloads arduino-cli into %TEMP%\opencode\tools
#   - installs the esp32 core (2.0.17, the one the BLE library needs)
#   - installs ArduinoJson + ESP32-BLE-Combo
#
# Usage (repo root):
#   powershell -ExecutionPolicy Bypass -File scripts\build_firmware.ps1
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$work = Join-Path $env:TEMP "opencode\arduino"
$cli = Join-Path $env:TEMP "opencode\tools\arduino-cli\arduino-cli.exe"
$cfg = Join-Path $work "arduino-cli.yaml"
$libs = Join-Path $work "libraries"
$sketch = Join-Path $root "firmware\esp32_hid"
$outDir = Join-Path $root "firmware\build"

New-Item -ItemType Directory -Force -Path $work, $libs, $outDir | Out-Null

if (-not (Test-Path $cli)) {
    Write-Host "Descargando arduino-cli..."
    $rel = Invoke-RestMethod "https://api.github.com/repos/arduino/arduino-cli/releases/latest" -Headers @{ "User-Agent" = "iphone-bridge" }
    $asset = $rel.assets | Where-Object { $_.name -like "*Windows_64bit.zip" } | Select-Object -First 1
    $zip = Join-Path $env:TEMP "opencode\tools\arduino-cli.zip"
    Invoke-WebRequest $asset.browser_download_url -OutFile $zip
    Expand-Archive $zip (Split-Path -Parent $cli) -Force
}

if (-not (Test-Path $cfg)) {
    & $cli config init --overwrite --dest-dir $work | Out-Null
    & $cli config add board_manager.additional_urls "https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json" --config-file $cfg | Out-Null
}
& $cli core update-index --config-file $cfg | Out-Null

# The BLE library targets the 2.x API (BLEDevice/BLEServer), which 3.x/4.x replaced.
$cores = & $cli core list --config-file $cfg
if ($cores -notmatch "esp32:esp32\s+2\.0\.17") {
    Write-Host "Instalando esp32 core 2.0.17 (puede tardar)..."
    & $cli core install "esp32:esp32@2.0.17" --config-file $cfg
}

if (-not (Test-Path (Join-Path $libs "ArduinoJson\src\ArduinoJson.h"))) {
    git clone --depth 1 --branch v7.4.2 https://github.com/bblanchon/ArduinoJson (Join-Path $libs "ArduinoJson")
}
if (-not (Test-Path (Join-Path $libs "ESP32-BLE-Combo\BleCombo.h"))) {
    git clone --depth 1 https://github.com/blackketter/ESP32-BLE-Combo (Join-Path $libs "ESP32-BLE-Combo")
}

Write-Host "Compilando..."
& $cli compile --fqbn "esp32:esp32:esp32" --libraries $libs --build-path (Join-Path $work "build") --output-dir $outDir $sketch
if ($LASTEXITCODE -ne 0) { throw "La compilacion del firmware fallo." }

# One file to flash at 0x0 (bootloader + partition table + app).
$app = Join-Path $outDir "esp32_hid.ino.bin"
$boot = Join-Path $outDir "esp32_hid.ino.bootloader.bin"
$part = Join-Path $outDir "esp32_hid.ino.partitions.bin"
$full = Join-Path $outDir "iPhoneBridge-esp32.bin"

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
& $py -c "import esptool" 2>$null
if ($LASTEXITCODE -ne 0) { & $py -m pip install --quiet esptool }

& $py -m esptool --chip esp32 merge_bin -o $full --flash_mode dio --flash_freq 40m --flash_size 4MB `
    0x1000 $boot 0x8000 $part 0x10000 $app
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el binario combinado." }

Write-Host ""
Write-Host "Firmware listo: $full"
Write-Host "Para flashearlo: scripts\flash_esp32.ps1"
