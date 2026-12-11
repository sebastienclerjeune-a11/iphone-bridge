# Protocolos

## 1. Vídeo (iPhone → PC, por USB)

- La **Broadcast Extension** abre un servidor TCP en el puerto `5000` dentro del
  iPhone.
- En la PC, `usbmuxd` (vía `pymobiledevice3` o `go-ios`) reenvía
  `127.0.0.1:5000` del PC al puerto `5000` del iPhone. Todo viaja por el cable.
- La PC se conecta como cliente y lee mensajes con este formato:

```
┌──────────┬───────────────────┬─────────────────┐
│ type u8  │ length u32 (BE)   │ payload         │
└──────────┴───────────────────┴─────────────────┘
```

| `type` | Contenido |
|-------:|-----------|
| `0x01` | Un *access unit* H.264 en **Annex-B** (`00 00 00 01` + NAL…). |
| `0x02` | JSON UTF-8 de configuración (una vez por conexión/cambio). |

JSON de configuración:

```json
{"magic":"ISB1","codec":"h264","width":1170,"height":2532}
```

Detalles:

- El codificador usa **H.264 Main**, sin B-frames, keyframe cada ~1 s.
- Los **SPS/PPS** se reinyectan antes de cada keyframe, así la PC puede
  engancharse en cualquier momento o reconectar sin reiniciar nada.
- Límite de seguridad del receptor: 16 MiB por mensaje.

## 2. Entrada (PC → ESP32, por serial USB)

JSON por línea, `115200` baudios:

| Mensaje | Efecto |
|---------|--------|
| `{"t":"m","dx":10,"dy":-4}` | Mueve el puntero (relativo, ±127). |
| `{"t":"b","b":1}` | Estado de botones. bit0=izq, bit1=der, bit2=central. |
| `{"t":"c","b":1}` | Clic rápido. |
| `{"t":"s","d":-1}` | Rueda/scroll. |
| `{"t":"k","txt":"hola"}` | Escribe texto ASCII. |
| `{"t":"key","k":"ENTER"}` | Tecla especial (`ENTER`, `ESC`, `TAB`, `BACKSPACE`, `UP`, `DOWN`, `LEFT`, `RIGHT`, `DELETE`, `HOME`, `END`, `PAGEUP`, `PAGEDOWN`). |

El ESP32 traduce cada mensaje a reportes **BLE HID** (ratón relativo + teclado),
que iOS acepta de forma nativa mediante AssistiveTouch.
