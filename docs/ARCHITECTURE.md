# Arquitectura de iPhoneBridge

iPhoneBridge tiene dos mitades que hablan un protocolo binario sencillo:

```
┌──────────────────────── iPhone ────────────────────────┐
│ App iPhoneBridge (SwiftUI)                             │
│   · muestra el código de emparejamiento Wi-Fi          │
│   · lanza la extensión de transmisión con ReplayKit    │
│                                                        │
│ Broadcast Upload Extension (ReplayKit)                 │
│   · captura TODA la pantalla (incluidas otras apps)    │
│   · VideoToolbox → H.264 por hardware                  │
│   · servidor TCP 5000 (USB, plaintext)                 │
│   · servidor TCP 5002 (Wi-Fi, auth + AES-256-GCM)      │
│   · respondedor UDP 5001 (descubrimiento LAN)          │
└────────────────────────────────────────────────────────┘
             │ USB (usbmuxd)              │ Wi-Fi (LAN)
             ▼                            ▼
┌──────────────────────── Windows ───────────────────────┐
│ iPhoneBridge.exe (PySide6 + PyAV)                      │
│   · UsbTunnel: forward 127.0.0.1:5000 → iPhone:5000    │
│   · VideoReceiver: lee tramas, decodifica H.264        │
│   · StatsTracker: FPS, bitrate, decode, latencia       │
│   · VideoView: pinta el último fotograma               │
│   · UsbHid: toques y teclado por CoreDevice/IndigoHID  │
│   · DeviceMonitor: lista de iPhones por usbmuxd        │
└────────────────────────────────────────────────────────┘
```

## Capa de presentación (1.2+)

La ventana está separada de la lógica de conexión:

- `pc/ui/theme.py` define la paleta negro/vino, la hoja de estilo y la
  `QPalette` oscura.
- `pc/ui/icons.py` pinta los iconos y el logotipo con `QPainter`; no hay
  recursos externos ni identidad de terceros.
- `pc/ui/widgets.py` contiene tarjetas, indicadores, métricas, botones y la
  superficie de vista previa.
- `pc/ui/pages.py` compone las siete secciones (**Inicio**, **Controles**,
  **Vídeo y audio**, **Pantalla**, **Conexión**, **Rendimiento** y
  **Ajustes**).
- `pc/app.py` navega, mantiene el estado de sesión y conecta cada acción con
  los módulos existentes.

Las páginas no abren sockets ni hablan con usbmuxd directamente: llaman a
métodos de `MainWindow`. Así el backend probado sigue siendo el mismo y la
interfaz puede cambiar sin tocar el protocolo.

## Por qué esta arquitectura

- **ReplayKit** es la única API pública de iOS que permite capturar la
  pantalla completa de otras apps. No requiere jailbreak.
- **VideoToolbox** codifica H.264 en el chip de vídeo del iPhone, con poca
  CPU y poca batería.
- **usbmuxd** (el servicio de Apple) permite abrir un puerto TCP contra el
  iPhone a través del cable. El vídeo nunca sale a Internet.
- **PyAV (FFmpeg)** decodifica en el PC y **PySide6** dibuja la ventana.
- El control usa **CoreDevice/IndigoHID** de `pymobiledevice3`: iOS recibe
  toques y pulsaciones como si vinieran de un dispositivo HID. Es la vía
  pública que usa Xcode/Appium; no requiere jailbreak, pero sí que el
  iPhone tenga montado el Developer Disk Image (ver `docs/USB.md`).

## Protocolo de vídeo

Cada mensaje lleva una cabecera de 5 bytes, big-endian:

```
[1 byte tipo][4 bytes longitud][payload]
  tipo 0x01 = fotograma H.264 Annex-B
  tipo 0x02 = JSON de configuración
```

El JSON de configuración (protocolo v2) incluye:

```json
{
  "magic": "ISB1",
  "proto": 2,
  "codec": "h264",
  "width": 1290,
  "height": 2796,
  "serverNowMs": 1760000000000
}
```

En el protocolo v2 cada fotograma empieza por **8 bytes** con la marca de
tiempo Unix en milisegundos. El PC calcula la latencia real comparando esa
marca con su propio reloj, corregida con `serverNowMs`. Si el flujo es v1
(IPA antigua) la latencia se muestra como «sin marca de tiempo»; nunca se
inventa un valor.

## Hilos y responsabilidad

| Hilo | Qué hace |
|---|---|
| UI (Qt) | Ventana, botones, temporizador de 16 ms que recoge el último fotograma. |
| `video-receiver` | Conecta, lee tramas, decodifica y guarda **solo el último** fotograma. |
| `usb-tunnel` | Ejecuta el forwarder de usbmux dentro del proceso. |
| `usb-hid` | Bucle asyncio con la conexión CoreDevice y una cola de órdenes. |
| `usb-devices` | Consulta usbmuxd cada 4 s para actualizar la lista de iPhones. |
| `device-info` | Lee modelo y versión de iOS por lockdown sin bloquear la UI. |
| `wifi-scan` | Descubrimiento UDP puntual al pulsar «Buscar en la red». |
| `diagnostics` | Comprobaciones locales lanzadas desde Ajustes. |

El receptor **no encola fotogramas**: si la UI está ocupada, el siguiente
fotograma sustituye al anterior. Así una pantalla rápida no acumula retraso.

## Reconexión

- USB: si el túnel o el flujo se cortan, el receptor reintenta con espera
  exponencial (0,25 s → 5 s) para no agotar los puertos efímeros de Windows.
- Wi-Fi: un fallo de autenticación no se reintenta en bucle; se avisa y se
  espera 2 s, para no bloquear la cuenta ni martillear el iPhone.
- Al reconectar se crea un decodificador nuevo para no arrastrar estado.
- La extensión guarda la última configuración y la reenvía a cada cliente
  nuevo, de modo que un PC que se conecta tarde recibe tamaño y códec.

## Seguridad

- USB: el cable y la confianza del iPhone protegen el canal; usbmuxd no
  expone ese puerto a la red.
- Wi-Fi: handshake mutuo con HMAC-SHA256, claves de sesión con HKDF-SHA256 y
  fotogramas AES-256-GCM con nonce de 96 bits (contador). Ver
  `docs/NETWORK.md`.
- El código de emparejamiento no se envía por la red; solo se usa para
  derivar claves. La contraseña del Wi-Fi de casa no se toca.

## Lo que no hace

- No inyecta toques por Wi-Fi: iOS no lo permite sin jailbreak.
- No promete latencia cero; mide la real y la muestra.
- No captura contenido protegido por DRM (se ve negro por diseño de iOS).
