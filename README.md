# iPhoneBridge

Ve y controla un **iPhone desde Windows** con **USB o Wi-Fi**, sin jailbreak.

- **USB:** vídeo de baja latencia + ratón y teclado.
- **Wi-Fi:** vídeo autenticado y cifrado (el control sigue necesitando USB,
  porque iOS no permite inyectar toques del sistema por red).
- **Portable:** `iPhoneBridge.exe` de doble clic, sin Python ni terminal.
- **Instalador:** `iPhoneBridge-Setup.exe` con accesos directos y
  desinstalador.

```
┌──────────────────────── iPhone ────────────────────────┐
│ ReplayKit captura toda la pantalla                     │
│ VideoToolbox codifica H.264 por hardware               │
│ TCP 5000 (USB) · TCP 5002 (Wi-Fi cifrado) · UDP 5001   │
└────────────────────────────────────────────────────────┘
             │ USB (usbmuxd)              │ Wi-Fi (LAN)
             ▼                            ▼
┌──────────────────────── Windows ───────────────────────┐
│ iPhoneBridge.exe                                       │
│ túnel USB · receptor PyAV · ventana PySide6            │
│ control CoreDevice/IndigoHID · métricas · registro     │
└────────────────────────────────────────────────────────┘
```

## Inicio rápido

### La app de Windows

1. Descarga `release\iPhoneBridge.exe` (o ejecuta
   `iPhoneBridge-Setup.exe`).
2. Instala **Apple Devices** o **iTunes** para que Windows reconozca el
   iPhone por USB.
3. Conecta el iPhone, desbloquéalo y acepta «Confiar en este equipo».
4. Abre la app, elige el iPhone y pulsa **Conectar por USB** o
   **Iniciar todo (USB)**.
5. En el iPhone abre **iPhoneBridge**, toca el botón de transmisión, elige
   **BroadcastExtension** y pulsa **Iniciar transmisión**.

El vídeo aparece en la ventana. El puntero del ratón se dibuja sobre la
imagen: clic = tocar, arrastrar = deslizar, clic derecho = pulsación larga,
rueda = desplazar. El teclado del PC escribe en el iPhone.

### El IPA

La app iOS 1.2.0 usa la misma identidad negro/vino que Windows: cabecera con
marca, estado honesto, tarjetas redondeadas, código de emparejamiento con
copiar y botón nativo de ReplayKit. El IPA se compila en macOS o en un CI
macOS; no se puede compilar en Windows. Pasos completos en
[`docs/BUILD.md`](docs/BUILD.md):

```bash
brew install xcodegen
bash scripts/build_ipa.sh
```

o usa GitHub Actions (`.github/workflows/ios.yml`) / Codemagic
(`codemagic.yaml`). El flujo de GitHub inyecta el código de emparejamiento
desde el secreto `IPHONEBRIDGE_PAIRING_CODE` y publica el IPA sin firmar como
artefacto temporal. Firma con **GBox** (pago) o **Sideloadly** (gratis, 7
días). La extensión debe quedar firmada o no aparecerá en el selector.

### Wi-Fi

1. iPhone y PC en la misma red.
2. Inicia la transmisión: la app muestra un código `IB-…`.
3. En el PC: **Conexión → Wi-Fi → Buscar en la red**, escribe el código y
   pulsa **Conectar por Wi-Fi**.

El canal Wi-Fi usa handshake mutuo HMAC-SHA256, claves HKDF-SHA256 y
AES-256-GCM. No se abre nada a Internet. Detalle en
[`docs/NETWORK.md`](docs/NETWORK.md).

## Interfaz

La app se organiza en siete secciones reales, con navegación lateral y un
tema oscuro negro/vino propio de iPhoneBridge. Cada control ejecuta la misma
lógica de conexión, vídeo y seguridad que la versión anterior.

- **Inicio:** estado de USB, control, Wi-Fi y vídeo, vista previa del
  fotograma, datos del iPhone y acciones rápidas.
- **Controles:** sensibilidad, estado del puntero y liberación de teclas.
- **Vídeo y audio:** vídeo real, calidad de renderizado, captura PNG y ajuste
  de la ventana al vídeo.
- **Pantalla:** pantalla completa, puntero dibujado y escalado.
- **Conexión:** lista de iPhones USB, botones de conexión/desconexión, panel
  Wi-Fi con IP/puerto/código, búsqueda en la red y estado honesto del
  handshake.
- **Rendimiento:** resolución, códec, FPS, bitrate, tiempo de decodificación,
  latencia real (si hay marca de tiempo), fotogramas, descartes y tiempo
  conectado.
- **Ajustes:** puerto local, ancho de vídeo, sensibilidad, apariencia,
  diagnóstico local y registro en vivo.

- **Registros:** `%LOCALAPPDATA%\iPhoneBridge\logs\iPhoneBridge.log`.
- **Configuración de usuario:** `%LOCALAPPDATA%\iPhoneBridge\config.json`
  (importa un `config.json` antiguo si existe).

Diseño, secciones, estados y atajos: [`docs/UI.md`](docs/UI.md).

## Límites honestos

- **Wi-Fi = solo vídeo.** El control por red no existe sin jailbreak.
- **Latencia:** unos 60–120 ms por USB; nunca «cero delay». La app mide y
  muestra la latencia real cuando el flujo lleva marcas de tiempo.
- **Control USB:** puede requerir Developer Disk Image y, según iOS, Modo de
  desarrollador. Es el mismo requisito que Xcode/Appium. El vídeo no lo
  necesita.
- **DRM:** el contenido protegido se ve negro por diseño de iOS.
- **Apple ID gratis:** la app caduca a los 7 días.
- **Código de emparejamiento:** si va dentro del IPA, trátalo como
  contraseña de la LAN, no como un secreto fuerte.
- **Audio:** esta versión es solo vídeo.

Detalle en [`docs/IOS_LIMITATIONS.md`](docs/IOS_LIMITATIONS.md).

## Estructura del repositorio

| Ruta | Qué es |
|---|---|
| `pc/` | Cliente Windows: UI, túnel USB, receptor, decodificador, seguridad, descubrimiento, entrada. |
| `ios/` | App SwiftUI + Broadcast Upload Extension (ReplayKit, VideoToolbox, Network). |
| `firmware/esp32_hid/` | Respaldo: ESP32 como teclado/ratón Bluetooth HID. |
| `tests/` | Suite de pruebas (las de hardware son opt-in). |
| `scripts/` | Compilación del `.exe`, del IPA, icono y código de emparejamiento. |
| `packaging/` | Script de Inno Setup, README de release y metadatos de versión. |
| `docs/` | Arquitectura, USB, red, límites de iOS, entrada, pruebas, build y cambios. |

## Desarrollo

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r pc\requirements.txt -r requirements-dev.txt
python -m pc.main
```

Pruebas:

```powershell
python -m pytest
$env:IPHONEBRIDGE_HARDWARE = "1"
python -m pytest tests\test_hardware.py -v   # requiere iPhone
```

Empaquetado completo (pruebas + `.exe` + instalador + hashes):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -InstallInno
```

Más detalle en [`docs/TESTING.md`](docs/TESTING.md) y
[`docs/BUILD.md`](docs/BUILD.md).

## Seguridad y privacidad

- El vídeo USB viaja por el cable a través de usbmuxd; no toca la red.
- El vídeo Wi-Fi exige autenticación mutua y va cifrado con AES-256-GCM.
- El código de emparejamiento nunca se envía por la red.
- No se pide la contraseña del Wi-Fi de casa.
- La app no abre puertos en el router ni usa servidores en la nube.
