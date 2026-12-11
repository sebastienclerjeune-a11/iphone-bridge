# iPhone → PC Bridge

Transmite la pantalla de tu **iPhone 13 Pro Max** a la **PC por USB** con baja
latencia y controla el iPhone con el **ratón y el teclado** del PC, **sin
jailbreak**.

```
 iPhone 13 Pro Max                          Windows
 ┌────────────────────────────┐            ┌──────────────────────────────┐
 │ ReplayKit Broadcast Ext.   │   USB      │ pymobiledevice3 (usbmux)     │
 │  captura toda la pantalla  │──TCP──────▶│   reenvía el puerto 5000      │
 │  H.264 por hardware (VT)   │  ~60–120ms │            │                 │
 └────────────────────────────┘            │            ▼                 │
                                            │ PySide6 + PyAV (decodifica)  │
 ┌────────────────────────────┐   serial   │  ventana de vídeo            │
 │ ESP32 = teclado+ratón BLE  │◀───────────│  captura ratón/teclado       │
 │  (HID nativo de iOS)       │            └──────────────────────────────┘
 └────────────────────────────┘
```

## Qué incluye

| Carpeta | Qué es |
|---|---|
| `ios/` | App + **Broadcast Upload Extension** en Swift (ReplayKit, VideoToolbox, Network). |
| `pc/` | Cliente de Windows: túnel USB, decodificador y UI (Python + PySide6 + PyAV). |
| `firmware/esp32_hid/` | Firmware que convierte un ESP32 en teclado+ratón Bluetooth HID. |
| `.github/workflows/ios.yml` | Compila el `.ipa` sin firmar en un runner macOS gratis. |
| `scripts/build_ipa.sh` | Mismo build para un Mac local. |
| `docs/` | Puesta en marcha y protocolos. |

## Inicio rápido

1. **Compila la app** sin Mac: sube el repo a GitHub → Actions →
   *Build unsigned IPA* → descarga el artefacto → instálalo con **GBox**
   (certificado de pago, sin caducidad) o **Sideloadly** (Apple ID gratis).
2. **Flashea el ESP32** (`firmware/esp32_hid/README.md`) y emparéjalo en
   iPhone → AssistiveTouch → Dispositivos Bluetooth.
3. **PC**:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r pc\requirements.txt
   python -m pc.main
   ```
4. iPhone: abre **iPhone Bridge**, toca el botón e inicia la transmisión.
5. En la PC: **Iniciar todo** y pulsa **F8** para controlar.

Detalle completo en [`docs/SETUP.md`](docs/SETUP.md).

## Latencia y límites (honestos)

- **~60–120 ms** de latencia de cristal a cristal por USB. «Cero delay» no es
  físicamente posible: siempre hay codificación, transporte y decodificación.
- **Sin jailbreak** no se puede inyectar HID global por software; por eso el
  control va por un **ESP32 HID** (cursor real + teclado).
- El texto por BLE es **ASCII**; acentos/emoji pueden fallar.
- Con Apple ID **gratis** la app caduca cada **7 días**.

## Configuración

Copia `pc/config.example.json` a `config.json` y ajústalo si hace falta:

```json
{
  "device_video_port": 5000,
  "local_video_port": 5000,
  "host": "127.0.0.1",
  "tunnel_command": ["pymobiledevice3", "usbmux", "forward", "{local}", "{device}"],
  "esp32_port": "COM5",
  "esp32_baud": 115200,
  "mouse_sensitivity": 1.0,
  "max_display_width": 900
}
```

`max_display_width` reduce el tamaño de vídeo en la ventana (más fluido).
Ponlo en `0` para resolución nativa.

Puedes usar `go-ios` en lugar de `pymobiledevice3`:

```json
"tunnel_command": ["go-ios", "forward", "{local}", "{device}"]
```

## Roadmap

- [ ] Selector de códec H.265/HEVC para aún menos bitrate.
- [ ] Audio del sistema (AAC/Opus de baja latencia).
- [ ] Ajustes de sensibilidad y aceleración del puntero en la UI.
- [ ] Reconexión automática del túnel.
- [ ] Teclas multimedia y combinaciones (Ctrl/Alt/Shift).
