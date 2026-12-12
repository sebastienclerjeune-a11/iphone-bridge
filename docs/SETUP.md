# Puesta en marcha

Esta página es el índice. El detalle está en los documentos específicos.

## Si solo quieres usar la app (Windows)

1. Descarga la carpeta `release\`:
   `iPhoneBridge.exe`, `iPhoneBridge-Setup.exe` y `README.txt`.
2. Instala **Apple Devices** (Microsoft Store) o **iTunes** para que Windows
   reconozca el iPhone.
3. Conecta el iPhone por USB, desbloquéalo y acepta «Confiar en este equipo».
4. Abre `iPhoneBridge.exe` (o el acceso directo del instalador).
5. Elige tu iPhone y pulsa **Conectar por USB** o **Iniciar todo (USB)**.
6. En el iPhone abre la app, toca el botón de transmisión, elige
   **BroadcastExtension** y pulsa **Iniciar transmisión**.

El vídeo aparece en la ventana. El ratón y el teclado controlan el iPhone si
el canal de desarrollo está disponible; ver `docs/USB.md`.

## Si necesitas el IPA (iPhone)

1. Genera un código de emparejamiento:
   `powershell -ExecutionPolicy Bypass -File scripts\generate_ios_secret.ps1`
2. Compila en macOS o en un CI macOS:
   - `bash scripts/build_ipa.sh`, o
   - GitHub Actions (`Build unsigned IPA`), o
   - Codemagic (`codemagic.yaml`).
3. Firma e instala con **GBox** (pago, no caduca) o **Sideloadly** (gratis,
   caduca a los 7 días). La extensión debe quedar firmada; si no,
   «BroadcastExtension» no aparece.
4. Detalle: `docs/BUILD.md`.

## Wi-Fi (solo vídeo)

1. iPhone y PC en la misma red.
2. Inicia la transmisión en el iPhone y copia el código `IB-…`.
3. En el PC: **Conexión → Wi-Fi → Buscar en la red**, escribe el código y
   pulsa **Conectar por Wi-Fi**.
4. Detalle y seguridad: `docs/NETWORK.md`.

Recuerda: por Wi-Fi solo se ve la pantalla. El control necesita USB.

## Documentos

| Documento | Contenido |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Cómo encajan las piezas y el protocolo. |
| [`USB.md`](USB.md) | Túnel USB, requisitos, DDI y solución de problemas. |
| [`NETWORK.md`](NETWORK.md) | Puertos, descubrimiento, handshake y cifrado. |
| [`IOS_LIMITATIONS.md`](IOS_LIMITATIONS.md) | Qué permite y qué no permite iOS sin jailbreak. |
| [`INPUT.md`](INPUT.md) | Ratón, teclado, combinaciones y anti-atasco. |
| [`TESTING.md`](TESTING.md) | Qué se prueba y cómo ejecutar las pruebas. |
| [`BUILD.md`](BUILD.md) | Compilar el `.exe`, el instalador y el IPA. |
| [`CHANGELOG.md`](CHANGELOG.md) | Cambios por versión. |
