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

Salida: `ios/build/iPhoneBridge-unsigned.ipa`. Para la entrega se copia como
`iPhoneBridge-1.2.0-unsigned.ipa` y se añade a `SHA256SUMS.txt`.

El script genera el proyecto, compila con `CODE_SIGNING_ALLOWED=NO`, comprueba
que la app incluye `BroadcastExtension.appex` y empaqueta `Payload/`.

### Compilar con GitHub Actions

`.github/workflows/ios.yml` compila el IPA en un runner macOS y lo publica
como artefacto `iPhoneBridge-unsigned-ipa` (retención: 1 día).

1. Configura una vez el secreto del repositorio **sin imprimirlo ni
   escribirlo en Git**:

   ```powershell
   gh secret set IPHONEBRIDGE_PAIRING_CODE --repo <usuario>/<repo>
   ```

   Pega un código `IB-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XX` (base32). El flujo lo
   valida y escribe `ios/Shared/BuildSecret.swift` solo dentro del runner. El
   archivo versionado sigue con el valor de ejemplo.

2. Lanza el flujo manualmente o empuja un cambio en `ios/**`:

   ```powershell
   gh workflow run "Build unsigned IPA" --repo <usuario>/<repo>
   gh run watch --repo <usuario>/<repo>
   ```

3. Descarga y borra el artefacto cuando termines:

   ```powershell
   gh run download <run-id> -n iPhoneBridge-unsigned-ipa -D out
   gh run delete <run-id>
   ```

   **Importante:** en un repositorio público, cualquier persona con acceso de
   lectura puede descargar el artefacto mientras exista. Por eso la retención
   es de un día: descárgalo, compruébalo y elimina la ejecución. Si el código
   pudo exponerse, genera otro y actualiza el secreto.

También puedes usar `codemagic.yaml` (Codemagic, macOS M2, 500 min/mes
gratis), pero el flujo de GitHub ya inyecta el secreto automáticamente.

Después firma e instala el IPA con **GBox** (certificado de pago) o
**Sideloadly** (Apple ID gratis, caduca a los 7 días). GBox debe firmar
también la extensión; si no, «BroadcastExtension» no aparece en el selector.
La app y la extensión deben conservar sus identificadores
`com.example.iphonebridge` y `com.example.iphonebridge.broadcast`.

Características del IPA 1.2.0:

- App y extensión con versión `1.2.0` (build `2`).
- Nombre visible **iPhoneBridge** e icono 1024×1024 con la identidad vino.
- Interfaz SwiftUI oscura con tarjetas, estado honesto y botón nativo de
  ReplayKit (`RPSystemBroadcastPickerView`).
- `ios/project.yml` incluye `ios/Shared` en la app **y** en la extensión; los
  dos `Info.plist` declaran `NSLocalNetworkUsageDescription`.

### Código de emparejamiento

```powershell
powershell -ExecutionPolicy Bypass -File scripts\generate_ios_secret.ps1
```

- Genera 16 bytes aleatorios y escribe `IB-XXXX-…` en
  `ios/Shared/BuildSecret.swift`.
- Se niega a sobrescribir un código real sin `-Force`.
- **No subas un código real a un repositorio público**: cualquiera con el IPA
  puede leerlo. Trátalo como contraseña de la LAN.
- En CI, el valor llega desde el secreto `IPHONEBRIDGE_PAIRING_CODE` y nunca
  se imprime en el registro.
- Con App Groups y firma de pago, la app puede usar un código por instalación
  guardado en `UserDefaults`; el valor de compilación queda como respaldo.

## Limpieza

PyInstaller y Xcode dejan carpetas grandes. Para empezar de cero:

```powershell
Remove-Item -Recurse -Force build, dist, release, .venv
```

No borres `assets\iPhoneBridge.ico` ni `packaging\`: son fuentes, no salidas.
