# Compilar y empaquetar

Se necesitan dos cadenas de compilación distintas:

- **Windows** → `iPhoneBridge.exe` y `iPhoneBridge-Setup.exe`.
- **macOS** → IPA de iOS (no se puede compilar en Windows).

## Requisitos en Windows

- Windows 10/11 de 64 bits.
- Python 3.11–3.13 recomendado (las ruedas de PySide6/PyAV suelen tardar en
  salir para versiones recién estrenadas).
- Conexión a Internet para instalar dependencias.
- **Inno Setup 6** para el instalador (gratis):
  `winget install --id JRSoftware.InnoSetup -e`
  o https://jrsoftware.org/isinfo.php

## Compilación completa (recomendada)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -InstallInno
```

El script hace 8 pasos y aborta si algo falla:

1. Comprueba/crea `.venv` y muestra la versión.
2. Instala `pc\requirements.txt` + PyInstaller + `requirements-dev.txt`.
3. Genera el icono (`scripts/make_icon.py`, Qt offscreen).
4. Ejecuta **toda** la suite de pruebas. Si una falla, no se distribuye nada.
5. Construye el `.exe` con PyInstaller:
   - `--onefile --windowed` (sin consola);
   - icono y recurso de versión;
   - `--collect-all` para `pymobiledevice3`, sus módulos `pmd_*` y `av`;
   - `--copy-metadata pyimg4`;
   - exclusiones de módulos Qt pesados que no se usan.
6. Verifica el ejecutable:
   - `iPhoneBridge.exe --selftest` debe escribir `RESULT: PASS`;
   - la interfaz debe seguir viva tras 8 s y no crear
     `iPhoneBridge_error.log`.
7. Prepara `release\` con el `.exe`, `README.txt` e icono.
8. Crea `iPhoneBridge-Setup.exe` con Inno Setup y genera
   `release\SHA256SUMS.txt`.

Resultado:

```
release\iPhoneBridge.exe
release\iPhoneBridge-Setup.exe
release\README.txt
release\iPhoneBridge.ico
release\docs\
release\SHA256SUMS.txt
```

Opciones útiles:

```powershell
# Solo el portable, sin instalador
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -SkipInstaller

# No repetir pruebas (solo para diagnosticar el empaquetado)
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -SkipTests
```

## El error histórico de pyimg4

Síntoma al abrir el `.exe` empaquetado:

```
No package metadata was found for pyimg4
```

Causa: `pymobiledevice3` consulta la versión instalada de `pyimg4` con
`importlib.metadata`, pero PyInstaller no copia los metadatos de paquetes por
defecto.

Solución aplicada en `scripts/build_exe.ps1`:

```powershell
--copy-metadata pyimg4
```

No se oculta el error ni se elimina `pyimg4` (lo necesita el montaje de la
imagen de desarrollador). El self-test del `.exe` comprueba explícitamente
`importlib.metadata.version("pyimg4")` y la importación de `pc.usb_hid`, que
es la cadena que antes rompía.

## Verificar el ejecutable a mano

```powershell
Start-Process .\dist\iPhoneBridge.exe -ArgumentList "--selftest" -Wait
Get-Content .\dist\selftest.txt
```

Debe terminar en `RESULT: PASS`. Después:

```powershell
Start-Process .\dist\iPhoneBridge.exe
```

La primera apertura de un `--onefile` tarda unos segundos (se descomprime en
`%TEMP%`). No interrumpas ese arranque.

## Probar el instalador

```powershell
# Instalación silenciosa
Start-Process .\release\iPhoneBridge-Setup.exe -ArgumentList "/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART" -Wait -PassThru

# El ejecutable instalado debe pasar el self-test
Start-Process "$env:LOCALAPPDATA\Programs\iPhoneBridge\iPhoneBridge.exe" -ArgumentList "--selftest" -Wait
Get-Content "$env:LOCALAPPDATA\Programs\iPhoneBridge\selftest.txt"

# Desinstalación silenciosa
Start-Process "$env:LOCALAPPDATA\Programs\iPhoneBridge\unins000.exe" -ArgumentList "/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART" -Wait -PassThru
```

Comprueba que el código de salida es 0 y que la carpeta desaparece (o queda
vacía).

## Comprobar en un Windows sin Python

Idealmente, copia `release\` a una máquina Windows limpia (sin Python, sin
`.venv`) y ejecuta el `.exe` y el instalador. Si no tienes una máquina así:

1. Crea un usuario local nuevo o una máquina virtual.
2. Asegúrate de que `PATH` no contiene Python.
3. Ejecuta `iPhoneBridge.exe --selftest` y la interfaz.
4. Instala con el Setup y repite.

El `.exe` es autocontenido; no debe pedir Python, pip ni una terminal.

## Compilar el IPA (macOS)

El proyecto usa **XcodeGen**. En un Mac:

```bash
brew install xcodegen

# 1. Genera un código de emparejamiento real (una vez)
pwsh scripts/generate_ios_secret.ps1 -Force

# 2. Compila el IPA sin firmar
bash scripts/build_ipa.sh
```

Salida: `ios/build/iPhoneBridge-unsigned.ipa`.

También puedes usar los flujos gratuitos del repo:

- `.github/workflows/ios.yml` → GitHub Actions, runner macOS.
- `codemagic.yaml` → Codemagic, macOS M2 (500 min/mes gratis).

Después firma e instala el IPA con **GBox** (certificado de pago) o
**Sideloadly** (Apple ID gratis, caduca a los 7 días). GBox debe firmar
también la extensión; si no, «BroadcastExtension» no aparece en el selector.

`ios/project.yml` incluye `ios/Shared` en la app **y** en la extensión, y los
dos `Info.plist` declaran `NSLocalNetworkUsageDescription` para el acceso a
la red local.

### Código de emparejamiento

```powershell
powershell -ExecutionPolicy Bypass -File scripts\generate_ios_secret.ps1
```

- Genera 16 bytes aleatorios y escribe `IB-XXXX-…` en
  `ios/Shared/BuildSecret.swift`.
- Se niega a sobrescribir un código real sin `-Force`.
- **No subas un código real a un repositorio público**: cualquiera con el IPA
  puede leerlo. Trátalo como contraseña de la LAN.
- Con App Groups y firma de pago, la app puede usar un código por instalación
  guardado en `UserDefaults`; el valor de compilación queda como respaldo.

## Limpieza

PyInstaller y Xcode dejan carpetas grandes. Para empezar de cero:

```powershell
Remove-Item -Recurse -Force build, dist, release, .venv
```

No borres `assets\iPhoneBridge.ico` ni `packaging\`: son fuentes, no salidas.
