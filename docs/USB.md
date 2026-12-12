# Conexión USB (vídeo + control)

USB es la vía recomendada: es la única que permite **vídeo y control** a la
vez, y el vídeo no pasa por la red.

## Requisitos en Windows

1. Windows 10 u 11 de 64 bits.
2. **Apple Devices** (Microsoft Store) o **iTunes** instalado. Aporta
   `usbmuxd`, el servicio que habla con el iPhone por el cable.
3. Cable USB de datos (algunos cables solo cargan).
4. iPhone desbloqueado y con «Confiar en este equipo» aceptado.

No hace falta instalar Python ni iTunes si usas `iPhoneBridge.exe`.

## Cómo se abre el túnel

La app abre el puerto local `127.0.0.1:5000` y lo reenvía al puerto `5000`
dentro del iPhone, donde escucha la extensión de transmisión. Lo hace **en
el mismo proceso**, con la librería `pymobiledevice3`, así que el `.exe`
portable no necesita comandos externos.

Si esa librería no estuviera disponible, se usa el comando de
`tunnel_command` en `config.json` (por defecto
`pymobiledevice3 usbmux forward {local} {device}`). También sirve `go-ios`:

```json
"tunnel_command": ["go-ios", "forward", "{local}", "{device}"]
```

Puedes cambiar los puertos en **Configuración** si el 5000 está ocupado.

## Pasos

1. Conecta el iPhone por USB y confía en el equipo.
2. Abre `iPhoneBridge.exe`.
3. En la pestaña **Conexión**, elige tu iPhone y pulsa **Conectar por USB**
   (o **Iniciar todo (USB)**).
4. En el iPhone abre la app, toca el botón de transmisión, elige
   **BroadcastExtension** y pulsa **Iniciar transmisión**.
5. La pantalla aparece en el PC. Pasa el ratón sobre el vídeo para tocar y
   escribe con el teclado.

## Control: qué necesita el iPhone

El control absoluto usa los servicios **CoreDevice** del iPhone
(`IndigoHID`), los mismos que utiliza Xcode. Según la versión de iOS puede
ser necesario:

- Tener el iPhone desbloqueado.
- Aceptar «Confiar en este equipo».
- Tener el **Developer Disk Image (DDI)** montado. `pymobiledevice3` puede
  montarlo si el iPhone tiene **Modo de desarrollador** activado
  (Ajustes → Privacidad y seguridad → Modo de desarrollador). En iOS 16+
  Apple exige activarlo para varias herramientas de desarrollo.

El vídeo por USB **no** necesita Modo de desarrollador; el control sí puede
necesitarlo. La app muestra el estado y el motivo si falla.

Si el control no conecta:

- Comprueba que el iPhone sigue desbloqueado.
- Instala/abre Apple Devices una vez para que arranque `usbmuxd`.
- Prueba otro cable y otro puerto USB (evita hubs sin alimentación).
- Revisa el registro: `%LOCALAPPDATA%\iPhoneBridge\logs\iPhoneBridge.log`.

## Varios iPhones

El selector muestra todos los dispositivos de usbmuxd. También puedes fijar
un UDID en `config.json`:

```json
"device_serial": "00008110-0002785A0292801E"
```

Con `require_usb: true` se ignora cualquier iPhone conectado por Wi-Fi al
mismo usbmuxd. Es lo recomendado para que el túnel no elija la ruta lenta.

## Límites honestos

- El cable debe permanecer conectado durante toda la sesión.
- Si bloqueas el iPhone o se apaga la pantalla, el vídeo se pone negro;
  desbloquéalo y reinicia la transmisión.
- El control USB puede requerir DDI/Modo de desarrollador según iOS. No hay
  forma pública de evitarlo.
- El vídeo de apps con DRM (Netflix, etc.) se ve negro por diseño de iOS.
