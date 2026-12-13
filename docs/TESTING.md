# Pruebas

## Cómo ejecutar la suite

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest
```

Resultado esperado: toda la suite pasa y las pruebas de hardware se omiten.

`pytest.ini` fija `testpaths = tests` y el marcador `hardware`. El archivo
`tests/conftest.py`:

- añade la raíz del repo a `sys.path`;
- salta cualquier test marcado `hardware` salvo que exista
  `IPHONEBRIDGE_HARDWARE=1`;
- crea un `QApplication` con `QT_QPA_PLATFORM=offscreen` para las pruebas de
  interfaz.

## Qué cubre cada archivo

| Archivo | Comprueba |
|---|---|
| `test_protocol.py` | Cabecera de 5 bytes, tipos, límites y estabilidad del formato. |
| `test_decoder.py` | Entrada vacía/basura sin excepciones; downscale a BGRA. |
| `test_config.py` | Valores por defecto, carga, claves desconocidas, guardar/cargar. |
| `test_usb_tunnel.py` | Mensajes de error amigables de usbmuxd. |
| `test_video_receiver.py` | Lectura exacta, cierre, timeouts, config, fotogramas, límite de tamaño, «último fotograma», marcas de tiempo v2 y latencia. |
| `test_metrics.py` | FPS, bitrate, decode, drops, latencia, ventana deslizante y reinicio. |
| `test_input_mapping.py` | Transliteración, parser de combos, usos HID, Ctrl+C sin Shift, símbolos, F1–F12, cola que fusiona movimientos, informes atómicos, teclas mantenidas, `release_all`, teardown, repetición de Backspace y liberación al perder el foco. |
| `test_security.py` | Formato/normalización del código, rechazo de códigos cortos, handshake completo, vídeo cifrado, código incorrecto, fotograma manipulado, descubrimiento UDP y timeout. |
| `test_ui_smoke.py` | Construcción de la ventana real, navegación por las siete secciones, preferencias de presentación, iconos, F11, reinicio de métricas, lista de dispositivos, diálogo de configuración y carpeta de logs por usuario. |
| `test_hardware.py` | **Solo con hardware:** usbmuxd ve el iPhone, el canal IndigoHID abre y el flujo USB entrega una cabecera válida. |

Las pruebas de seguridad levantan un servidor TCP local que implementa el
mismo handshake que Swift (`ServerSession`) y comprueban que un fotograma
alterado se rechaza en lugar de dibujarse.

El informe de la entrega 1.2.0 está en
[`TEST_REPORT_1.2.0.md`](TEST_REPORT_1.2.0.md).

## Pruebas de hardware (opt-in)

```powershell
$env:IPHONEBRIDGE_HARDWARE = "1"
.\\.venv\\Scripts\\python.exe -m pytest tests\\test_hardware.py -v
```

Requisitos:

- iPhone conectado por USB, desbloqueado y confiado.
- Para `test_live_video_stream_produces_bytes`, la extensión de transmisión
  activa.
- Para `test_usb_control_channel_opens`, Developer Disk Image disponible (o
  modo de desarrollador activado).

Estas pruebas no envían toques ni pulsaciones: solo abren canales y leen una
cabecera. Así se pueden ejecutar sin cambiar nada en el iPhone.

## Lo que aún requiere una persona

La suite automática no puede demostrar por sí sola:

- Que un toque concreto abre la app correcta (necesita ojos en el iPhone).
- Que las combinaciones de teclado producen el efecto esperado en cada app.
- Que el handshake Swift ↔ Python funciona en un iPhone real (el test usa el
  servidor Python equivalente).
- Que la extensión compila y se firma en macOS.
- Que el descubrimiento funciona en un router concreto (broadcast, AP
  isolation).

Estas comprobaciones están listadas como pendientes en el informe de entrega
y deben hacerse con hardware y un Mac/GBox.

## Pruebas del ejecutable empaquetado

`scripts/build_exe.ps1` ejecuta automáticamente:

1. `pytest` completo antes de construir.
2. `iPhoneBridge.exe --selftest`, que importa dentro del `.exe` congelado:
   `pymobiledevice3`, el forwarder TCP, `pyimg4`, el decodificador,
   `pc.usb_tunnel`, `pc.usb_hid`, `cryptography`, `pc.security`, `pc.app` y
   el icono. Escribe `selftest.txt` con `RESULT: PASS`.
3. Arranque real de la interfaz durante 8 s y comprobación de que no genera
   `iPhoneBridge_error.log`.

El instalador se prueba aparte: instalación silenciosa, self-test del
ejecutable instalado, desinstalación silenciosa y comprobación del código de
salida. Ver `docs/BUILD.md`.
